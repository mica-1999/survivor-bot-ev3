#!/usr/bin/env pybricks-micropython
from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor, GyroSensor, ColorSensor, UltrasonicSensor, TouchSensor
from pybricks.parameters import Button, Color
from pybricks.robotics import DriveBase
from pybricks.tools import StopWatch, wait
import config
import brain                      # O QUE O ROBÔ SABE DO TABULEIRO (SÓ O QUE OS SENSORES DESCOBREM)
import os, time
import urandom as random

# =====================================================================
# ARRANQUE
# =====================================================================
ev3 = EV3Brick()
ev3.speaker.set_volume(100)
ev3.screen.clear()
ev3.screen.print("Survivor-Bot")
try:
    mtime = max(os.stat("main.py")[8], os.stat("config.py")[8])
    t = time.localtime(mtime)
    ev3.screen.print("Enviado {:02d}:{:02d}:{:02d}".format(t[3], t[4], t[5]))
except Exception:
    pass
ev3.speaker.beep()
wait(1500)

# =====================================================================
# HARDWARE (SE FALTAR ALGO NÃO CRASHA)
# =====================================================================
try:
    left_motor = Motor(config.LEFT_MOTOR_PORT, config.MOTOR_DIRECTION)
    right_motor = Motor(config.RIGHT_MOTOR_PORT, config.MOTOR_DIRECTION)
    robot = DriveBase(left_motor, right_motor, config.WHEEL_DIAMETER, config.AXLE_TRACK)
    robot.settings(config.STRAIGHT_SPEED, config.STRAIGHT_ACCEL, config.TURN_RATE, config.TURN_ACCEL)
    gyro = GyroSensor(config.GYRO_PORT) if config.USE_GYRO else None
    HARDWARE_OK = True
except OSError:
    HARDWARE_OK = False

# NAVALHA
machete = None
if config.USE_MACHETE:
    try:
        machete = Motor(config.MACHETE_PORT, config.MACHETE_DIRECTION)
        machete.reset_angle(0)
    except OSError:
        machete = None

# SENSOR DE COR
color = None
if config.USE_COLOR_ITEMS or config.USE_GRID_LINES:
    try:
        color = ColorSensor(config.COLOR_PORT)
    except OSError:
        color = None

# ULTRASSÓNICO
ultra = None
if config.USE_ULTRA:
    try:
        ultra = UltrasonicSensor(config.ULTRA_PORT)
    except OSError:
        ultra = None

# SENSOR DE TOQUE (BOTÃO PARA COMEÇAR O JOGO)
touch = None
try:
    touch = TouchSensor(config.TOUCH_PORT)
except Exception:
    touch = None

# =====================================================================
# MOVIMENTO BÁSICO
# =====================================================================
class PositionInterrupted(Exception):
    """A orientação ou a posição física precisa de ser confirmada de novo."""


def stop_drive():
    robot.stop()
    left_motor.brake()
    right_motor.brake()


def heading_error(target):
    return (target - gyro.angle() + 180) % 360 - 180


def steering_rate(target):
    if target is None:
        return 0
    return max(-20, min(20, heading_error(target) * 3))


def drive_distance(distance, heading, speed):
    if abs(distance) <= 2:
        return
    origin = robot.distance()
    clock = StopWatch()
    try:
        while clock.time() < config.MOVE_TIMEOUT_MS:
            remaining = distance - (robot.distance() - origin)
            if abs(remaining) <= 2:
                return
            rate = int(min(speed, max(15, 3 * abs(remaining))))
            robot.drive(rate if remaining > 0 else -rate, steering_rate(heading))
            wait(config.MOVE_POLL_MS)
    finally:
        stop_drive()
    raise PositionInterrupted("Tempo limite no avanco")


def find_grid_line(origin, expected, heading):
    # Lê a faixa toda e usa o meio entre as duas bordas como referência.
    edge = 3
    window = config.GRID_LINE_MARGIN + config.GRID_LINE_MAX_WIDTH / 2 + edge
    lower, upper = expected - window, expected + window
    if max(abs(lower), abs(upper)) >= config.SQUARE_SIZE / 2:
        raise PositionInterrupted("Ver offset do sensor")
    drive_distance(lower, heading, config.GRID_LINE_SPEED)
    start = end = None
    clock = StopWatch()
    try:
        while clock.time() < config.MOVE_TIMEOUT_MS:
            position = robot.distance() - origin
            if position > upper:
                return None
            if color.color() in config.GRID_LINE_COLORS:
                if start is None:
                    start = position
                end = position
            elif start is not None and position - end >= edge:
                middle = (start + end) / 2
                if (config.GRID_LINE_MIN_WIDTH <= end - start <= config.GRID_LINE_MAX_WIDTH
                        and abs(middle - expected) <= config.GRID_LINE_MARGIN):
                    return middle
                start = None
            robot.drive(config.GRID_LINE_SPEED, steering_rate(heading))
            wait(config.MOVE_POLL_MS)
    finally:
        stop_drive()
    raise PositionInterrupted("Tempo limite na procura da linha")

# =====================================================================
# VIRAR
# =====================================================================
# VIRA "angle" GRAUS (+ DIREITA / - ESQUERDA). O GYRO CORRIGE O ERRO NO FIM
def turn_degrees(angle):
    if not config.USE_GYRO:
        robot.turn(angle)
        robot.stop()
        return
    start = gyro.angle()
    robot.turn(angle)
    robot.stop()
    wait(300)
    measured = gyro.angle() - start
    print("VIRAR: pedido {}  gyro mediu {}".format(angle, measured))
    error = angle - measured
    if config.GYRO_TOLERANCE < abs(error) <= config.GYRO_MAX_FIX:   # ERRO ENORME = LEITURA ERRADA DO GYRO: IGNORA
        robot.turn(error)
        robot.stop()

def turn_to_heading(target):
    if abs(heading_error(target)) <= config.GYRO_TOLERANCE:
        return
    clock = StopWatch()
    try:
        while clock.time() < config.MOVE_TIMEOUT_MS:
            error = heading_error(target)
            if abs(error) <= config.GYRO_TOLERANCE:
                robot.drive(0, 0)
                wait(config.SCAN_SETTLE_MS)
                if abs(heading_error(target)) <= config.GYRO_TOLERANCE:
                    return
                continue
            rate = min(config.TURN_RATE, max(10, 2 * abs(error)))
            robot.drive(0, rate if error > 0 else -rate)
            wait(config.MOVE_POLL_MS)
    finally:
        stop_drive()
    raise PositionInterrupted("Tempo limite na viragem")

def turn_right():
    turn_degrees(90 - config.RIGHT_TURN_TRIM)

def turn_left():
    turn_degrees(-(90 - config.LEFT_TURN_TRIM))

def turn_around():
    turn_degrees(180 - 2 * config.RIGHT_TURN_TRIM)

# =====================================================================
# NAVALHA (ATAQUE) E ANIMAÇÃO DE APANHAR
# =====================================================================
def machete_attack():
    if machete is None:
        ev3.screen.clear()
        ev3.screen.print("Navalha nao")
        ev3.screen.print("encontrada")
        ev3.speaker.beep(200, 300)
        wait(1500)
        return
    for _ in range(config.MACHETE_HITS):
        machete.run_target(config.MACHETE_SPEED, config.MACHETE_ANGLE)   # SOBE
        ev3.speaker.beep(1000, 30)                                       # BOOM
        machete.run_target(config.MACHETE_SPEED, 0)                      # DESCE (GOLPE)

# ATAQUE NO JOGO: AVANÇA PARA A CASA DO ZOMBIE, VÊ SE ELE TEM PEÇA (CARTOLINA VERDE DEBAIXO DELE),
# ATACA (NAVALHA OU PISTOLA) E VOLTA AO CENTRO DA CASA. DEVOLVE True SE O ZOMBIE TINHA PEÇA
def attack_lunge(use_pistol, heading=None):
    origin = robot.distance()
    drive_distance(config.ATTACK_LUNGE, heading, config.GRID_DRIVE_SPEED)
    had_part = floor_object() == "part"     # VERDE DEBAIXO DO ZOMBIE = ELE TEM UMA PEÇA
    if use_pistol:
        pistol_shot()
    else:
        machete_attack()
    drive_distance(origin - robot.distance(), heading, config.GRID_DRIVE_SPEED)
    return had_part

# APANHAR PEÇA/BALA: BRAÇO SOBE DEVAGAR E VOLTA + SONS (DIFERENTE DO ATAQUE)
def pickup_animation():
    ev3.speaker.beep(600, 80)
    ev3.speaker.beep(900, 80)
    if machete is not None:
        machete.run_target(config.PICKUP_SPEED, config.PICKUP_ANGLE)          # SOBE
        wait(300)
        machete.run_target(config.PICKUP_RETURN_SPEED, 0)                     # VOLTA
    ev3.speaker.beep(1200, 150)

# TIRO DE PISTOLA (NÃO HÁ PISTOLA FÍSICA: SÓ SOM)
def pistol_shot():
    ev3.speaker.beep(1500, 80)
    ev3.speaker.beep(300, 200)

# =====================================================================
# SENSORES DO JOGO
# =====================================================================
B = None    # CÉREBRO DO JOGO ATUAL (CRIADO NO INÍCIO DE CADA DEMO)

# NOME DE UMA COR (PARA O ECRÃ / PC)
COLOR_NAMES = [(Color.RED, "VERMELHO"), (Color.BLUE, "AZUL"), (Color.BLACK, "PRETO"),
               (Color.WHITE, "BRANCO"), (Color.GREEN, "VERDE"), (Color.YELLOW, "AMARELO"),
               (Color.BROWN, "CASTANHO"), (None, "SEM COR")]

def color_name(c):
    for value, name in COLOR_NAMES:
        if c == value:
            return name
    return "OUTRA"

# LÊ A COR DO CHÃO VÁRIAS VEZES E FICA COM A MAIS VOTADA
def read_floor_color():
    votes = []                      # [[COR, Nº DE VEZES], ...]
    for _ in range(config.COLOR_SAMPLES):
        c = color.color()
        for v in votes:
            if v[0] == c:
                v[1] += 1
                break
        else:
            votes.append([c, 1])
        wait(config.COLOR_SAMPLE_MS)
    best = votes[0]
    for v in votes:
        if v[1] > best[1]:
            best = v
    if best[1] < config.COLOR_MIN_VOTES:
        return None                 # INSTÁVEL: NÃO CONFIA
    return best[0]

# O QUE ESTÁ NO CHÃO DESTA CASA: "part" (VERDE) / "bullet" (AZUL) / None
def floor_object():
    if not config.USE_COLOR_ITEMS or color is None:
        return None
    c = read_floor_color()
    if c == config.PART_COLOR:
        return "part"
    if c == config.BULLET_COLOR:
        confirmation = read_floor_color()
        if confirmation == c:
            return "bullet"
        log("Azul descartado: segunda leitura {}".format(color_name(confirmation)))
    return None

# O CHEIRO USA UM ZERO LOCAL SEM APAGAR A REFERÊNCIA DO TABULEIRO.
def spin_angle():
    return gyro.angle() if gyro is not None else robot.angle()

class ScanInterrupted(Exception):
    """A orientação do robô pode ter mudado sem completar o cheiro."""


# CHEIRO: 4 VIRAGENS DE 90º A LER O ULTRASSÓNICO -> [(ÂNGULO, DISTÂNCIA), ...]
def spin_scan():
    readings = []
    if ultra is None:
        return readings

    turn_limit = int(90 * 1000 / config.SCAN_RATE * 2) + config.SCAN_SETTLE_MS + 1000
    clock = StopWatch()
    try:
        start_angle = spin_angle()
        # Os alvos partilham o mesmo zero para não acumular desvios entre viragens.
        for target in (90, 180, 270, 360):
            clock.reset()
            while clock.time() < turn_limit:
                remaining = target - abs(spin_angle() - start_angle)
                if abs(remaining) <= config.GYRO_TOLERANCE:
                    robot.drive(0, 0)
                    wait(config.SCAN_SETTLE_MS)
                    settled_angle = spin_angle() - start_angle
                    if abs(target - abs(settled_angle)) <= config.GYRO_TOLERANCE:
                        if config.SCAN_DEBUG:
                            source = "GIRO" if gyro is not None else "RODAS"
                            print("CHEIRO {}: alvo {} graus, medido {} graus".format(
                                source, target, settled_angle))
                        break
                    continue
                if remaining < -config.GYRO_MAX_FIX:
                    raise ScanInterrupted("Angulo fora do limite")

                # Abranda perto do alvo. Se passar dele, corrige neste quarto de volta.
                rate = min(config.SCAN_RATE, max(10, abs(remaining) * 2))
                robot.drive(0, rate if remaining > 0 else -rate)
                if remaining > 0:
                    distance = ultra.distance()
                    if distance < config.SCAN_MAX_MM:
                        readings.append((abs(spin_angle() - start_angle), distance))
                wait(config.SCAN_POLL_MS)
            else:
                raise ScanInterrupted("Tempo limite na viragem")
    except OSError:
        raise ScanInterrupted("Erro de hardware")
    finally:
        stop_drive()
    return readings

HEADING_DEG = {"NORTH": 0, "EAST": 90, "SOUTH": 180, "WEST": 270}

# ANTES DE ANDAR CADA CASA: HÁ ALGUMA COISA MESMO EM FRENTE, NA PRÓXIMA CASA? (NÃO BATE NOS ZOMBIES)
def front_blocked():
    if ultra is None:
        return False
    hits = 0
    for _ in range(3):
        d = ultra.distance() + config.ULTRA_OFFSET
        if d <= config.SQUARE_SIZE + config.SCAN_TOL:
            hits += 1
        wait(20)
    return hits >= 2

# RECONHECIMENTO DO TURNO: CHEIRO E ATUALIZAÇÃO DOS ZOMBIES NO CÉREBRO
def scan_zombies(bot):
    if ultra is None:
        log("SEM ULTRASSONICO: nao sabe onde estao os zombies")
        B.set_scan(bot.pos(), set())
        return
    ev3.screen.draw_text(126, 108, "SCAN")
    readings = spin_scan()
    found = B.zombies_from_scan(bot.pos(), HEADING_DEG[bot.heading], readings,
                                config.SQUARE_SIZE, config.ULTRA_OFFSET, config.SCAN_WINDOW,
                                config.SCAN_TOL, config.SCAN_MIN_HITS)
    B.set_scan(bot.pos(), found)
    if config.SCAN_DEBUG:
        print("SCAN em {}: {} leituras -> {}".format(bot.pos(), len(readings),
              ["{}:{}".format(int(a), int(d)) for a, d in readings]))
    log("CHEIRO: {} zombie(s) a 1 casa, {} a 2 casas".format(B.smell[0], B.smell[1]))
    for z in B.zombies:
        log("Zombie em {}".format(z))

# RECONHECIMENTO (BINÓCULOS): ESPREITA AS CASAS AO LADO (CIMA/BAIXO/ESQ/DIR) À PROCURA DE PEÇAS/BALA
# SÓ ESPREITA CASAS DENTRO DA GRELHA, SEM ZOMBIE E AINDA NÃO VISTAS (PEEK_ALL = True: TAMBÉM AS JÁ VISTAS)
# INCLINA-SE COMO NO ATAQUE (O SENSOR DE COR FICA POR CIMA DA CASA AO LADO) E VOLTA AO CENTRO
def peek_around(bot):
    if color is None:
        return
    start = HEADINGS.index(bot.heading)
    for k in range(4):                          # SENTIDO HORÁRIO A PARTIR DE ONDE ESTÁ VIRADO
        d = HEADINGS[(start + k) % 4]
        sq = (bot.row + DELTA[d][0], bot.col + DELTA[d][1])
        if not bot.inside(*sq) or sq in B.zombies:
            continue
        if sq in B.visited and not config.PEEK_ALL:
            continue
        bot.face(d)
        if front_blocked():                     # ZOMBIE QUE A VOLTA NÃO VIU: NÃO SE INCLINA
            B.zombies.add(sq)
            log("Zombie em frente em {}: nao espreitou".format(sq))
            continue
        obj = lean_read(bot.target_angle(d))
        B.see_floor(sq, obj, stop=False)
        if obj is not None:
            log("Binoculos: {} em {}".format("PECA" if obj == "part" else "BALA", sq))
    bot.show()

# INCLINA-SE PARA A CASA DA FRENTE, LÊ A COR E VOLTA
def lean_read(heading):
    origin = robot.distance()
    drive_distance(config.ATTACK_LUNGE, heading, config.GRID_DRIVE_SPEED)
    obj = floor_object()
    drive_distance(origin - robot.distance(), heading, config.GRID_DRIVE_SPEED)
    return obj

# =====================================================================
# ROBÔ COORDENADAS/MOVIMENTOS
# =====================================================================
HEADINGS = ["NORTH", "EAST", "SOUTH", "WEST"]                                 # ORDEM HORÁRIA (IMPORTANTE)
DELTA = {"NORTH": (-1, 0), "EAST": (0, 1), "SOUTH": (1, 0), "WEST": (0, -1)}  # O QUE SOMAR ÀS COORDENADAS

class GridBot:
    def __init__(self, pos=config.START_POS, heading=config.START_HEADING):
        self.row, self.col = pos
        self.heading = heading
        self.gyro_reference = None

    # POSIÇÃO ATUAL
    def pos(self):
        return (self.row, self.col)

    # QUANTAS CASAS PODE ANDAR NUMA DIREÇÃO SEM ENTRAR NA CASA DE UM ZOMBIE (QUE ELE CONHEÇA)
    def free_steps(self, direction, n):
        dr, dc = DELTA[direction]
        for i in range(1, n + 1):
            if B is not None and (self.row + dr * i, self.col + dc * i) in B.blocked():
                return i - 1                # PÁRA ANTES DO ZOMBIE
        return n

    # UM MOVIMENTO (1 TURNO) EM DIREÇÃO A UMA CASA (ATÉ MAX_STEP CASAS)
    # VAI PELO EIXO QUE FALTA MAIS -> CAMINHO EM "ESCADA" PELO MEIO DA GRELHA
    # ZOMBIE NO CAMINHO: ANDA MENOS OU TENTA O OUTRO EIXO; SE NÃO DER, FICA PARADO
    def step_toward(self, row, col):
        dr, dc = row - self.row, col - self.col
        if dr == 0 and dc == 0:
            return False                    # JÁ ESTÁ LÁ
        # ALVO NA DIAGONAL (1 + 1): MOVIMENTO EM L NUM SÓ TURNO
        if abs(dr) == 1 and abs(dc) == 1:
            vert = "SOUTH" if dr > 0 else "NORTH"
            horiz = "EAST" if dc > 0 else "WEST"
            orders = [(vert, horiz), (horiz, vert)]
            if random.randint(0, 1):
                orders.reverse()            # EMPATE: À SORTE
            # PREFERE A ESQUINA QUE AINDA NÃO VIU (MESMO MOVIMENTO, VÊ MAIS UMA CASA NOVA)
            if B is not None:
                first_corner = (self.row + DELTA[orders[0][0]][0], self.col + DELTA[orders[0][0]][1])
                if first_corner in B.visited:
                    orders.reverse()
            for first, second in orders:
                if self.l_move(first, second):
                    return True
        moves = []
        if dr != 0:
            moves.append(("SOUTH" if dr > 0 else "NORTH", abs(dr)))
        if dc != 0:
            moves.append(("EAST" if dc > 0 else "WEST", abs(dc)))
        if abs(dc) > abs(dr):
            moves.reverse()                 # EIXO QUE FALTA MAIS PRIMEIRO
        for d, dist in moves:
            n = self.free_steps(d, min(config.MAX_STEP, dist))
            if n > 0 and self.step(d, n):
                return True
        # ALVO NA MESMA LINHA/COLUNA MAS ZOMBIE NO MEIO: DÁ 1 PASSO PARA O LADO (CONTORNA)
        if B is not None and abs(dr) + abs(dc) >= 2 and (row, col) not in B.zombies:
            side = ["NORTH", "SOUTH"] if dr == 0 else ["EAST", "WEST"] if dc == 0 else []
            for d in side:
                dr_side, dc_side = DELTA[d]
                if (self.inside(self.row + dr_side, self.col + dc_side)
                        and self.free_steps(d, 1) == 1 and self.step(d, 1)):
                    return True
        return False                        # BLOQUEADO (OU JÁ AO LADO DO ZOMBIE ALVO)

    # VERIFICA SE A CASA ESTÁ DENTRO DA GRELHA (1 = DENTRO, 0 = FORA).
    def inside(self, row, col):
        return 1 <= row <= config.GRID_SIZE and 1 <= col <= config.GRID_SIZE

    # DESENHA NO ECRÃ O QUE O ROBÔ SABE (NÃO O TABULEIRO REAL)
    def show(self):
        CELL = 20                     # TAMANHO DE CADA CASA NO ECRÃ (PX)
        X0, Y0 = 2, 4                 # CANTO SUPERIOR ESQUERDO DA GRELHA
        n = config.GRID_SIZE
        size = n * CELL

        def center(row, col):         # CENTRO DE UMA CASA NO ECRÃ
            return X0 + (col - 1) * CELL + CELL // 2, Y0 + (row - 1) * CELL + CELL // 2

        ev3.screen.clear()
        # LINHAS DA GRELHA
        for i in range(n + 1):
            ev3.screen.draw_line(X0 + i * CELL, Y0, X0 + i * CELL, Y0 + size)
            ev3.screen.draw_line(X0, Y0 + i * CELL, X0 + size, Y0 + i * CELL)

        # MOTA: QUADRADO VAZIO
        bx, by = center(*config.BIKE_POS)
        ev3.screen.draw_box(bx - 5, by - 5, bx + 5, by + 5, fill=False, color=Color.BLACK)

        if B is not None:
            # CASAS JÁ VISTAS: PONTO PEQUENO
            for (r, c) in B.visited:
                x, y = center(r, c)
                ev3.screen.draw_circle(x, y, 1, fill=True, color=Color.BLACK)
            # PEÇAS (P) E BALA (B) VISTAS, ZOMBIES (Z = NORMAL, z = ATORDOADO)
            for (r, c) in B.parts_seen:
                x, y = center(r, c)
                ev3.screen.draw_text(x - 4, y - 7, "P")
            if B.bullet_seen is not None:
                x, y = center(*B.bullet_seen)
                ev3.screen.draw_text(x - 4, y - 7, "B")
            for z in B.zombies:
                x, y = center(*z)
                ev3.screen.draw_text(x - 4, y - 7, "z" if z in B.stunned else "Z")

        # ROBÔ: CÍRCULO CHEIO + LINHA PARA ONDE ESTÁ VIRADO
        cx, cy = center(self.row, self.col)
        ev3.screen.draw_circle(cx, cy, 4, fill=True, color=Color.BLACK)
        dr, dc = DELTA[self.heading]
        ev3.screen.draw_line(cx, cy, cx + dc * 9, cy + dr * 9, width=2)

        # INFO À DIREITA
        ev3.screen.draw_text(X0 + size + 6, 10, "({},{})".format(self.row, self.col))
        ev3.screen.draw_text(X0 + size + 6, 30, self.heading[0])   # N / E / S / W
        if B is not None:
            ev3.screen.draw_text(X0 + size + 6, 50, "T{}".format(B.turn))   # TURNO
            # PEÇAS QUE TRAZ (P) + BALA (B). EX.: "P1B"
            ev3.screen.draw_text(X0 + size + 6, 70, "P{}{}".format(B.sb_parts, "B" if B.has_bullet else ""))
            if B.alarm:
                ev3.screen.draw_text(X0 + size + 6, 90, "ALARM")      # ALARME LIGADO

    def set_heading_reference(self):
        if gyro is not None:
            self.gyro_reference = gyro.angle() - HEADING_DEG[self.heading]

    def target_angle(self, direction):
        if self.gyro_reference is None:
            return None
        return self.gyro_reference + HEADING_DEG[direction]

    def recenter(self):
        original = self.heading
        if not config.USE_GRID_LINES:
            self.face(original)
            return
        if color is None:
            raise PositionInterrupted("Sensor S1 indisponivel")

        expected = config.SQUARE_SIZE / 2 - config.COLOR_SENSOR_OFFSET
        start = HEADINGS.index(original)
        for axis in (start, start + 1):
            direction = HEADINGS[axis % 4]
            dr, dc = DELTA[direction]
            if not self.inside(self.row + dr, self.col + dc):
                direction = HEADINGS[(axis + 2) % 4]
            self.face(direction)
            heading = self.target_angle(direction)
            origin = robot.distance()
            line = find_grid_line(origin, expected, heading)
            correction = line - expected if line is not None else 0
            drive_distance(origin + correction - robot.distance(), heading, config.GRID_LINE_SPEED)
            if line is None:
                log("Sem linha {}: posicao pelas rodas".format(direction))
            elif abs(correction) > 2:
                log("Alinhou {}: {:+.0f} mm".format(direction, correction))
        self.face(original)

    # VIRA PARA UMA DIREÇÃO (PELO CAMINHO MAIS CURTO)
    def face(self, target):
        heading = self.target_angle(target)
        if heading is not None:
            turn_to_heading(heading)
            self.heading = target
            return
        cur = HEADINGS.index(self.heading)
        tgt = HEADINGS.index(target)
        diff = (tgt - cur) % 4      # Nº DE VIRAGENS À DIREITA (0 = JÁ ESTÁ VIRADO)
        if diff == 1:
            turn_right()
        elif diff == 2:
            turn_around()
        elif diff == 3:             # 3x DIREITA = 1x ESQUERDA
            turn_left()
        self.heading = target

    # MOVE N CASAS NUMA DIREÇÃO (1 OU 2), CASA A CASA:
    # ANTES DE CADA CASA OLHA EM FRENTE (PARA-CHOQUES); NA CASA DO MEIO LÊ O CHÃO (SÓ FICA A SABER)
    def step(self, direction, n=1):
        if not 1 <= n <= config.MAX_STEP:
            ev3.speaker.beep(200, 300)      # RECUSADO: BEEP GRAVE
            return False
        dr, dc = DELTA[direction]
        if not self.inside(self.row + dr * n, self.col + dc * n):
            ev3.speaker.beep(200, 300)      # FORA DA GRELHA: BEEP GRAVE
            return False
        for i in range(n):
            self.face(direction)
            ahead = (self.row + dr, self.col + dc)
            if B is not None and front_blocked():
                B.zombies.add(ahead)        # ZOMBIE MESMO EM FRENTE: PÁRA AQUI
                log("Zombie em frente em {}: parou".format(ahead))
                self.show()
                return i > 0
            drive_distance(config.SQUARE_SIZE, self.target_angle(direction), config.GRID_DRIVE_SPEED)
            self.row += dr
            self.col += dc
            self.face(direction)
            if i < n - 1 and B is not None:
                obj = floor_object()        # CASA DO MEIO: SÓ OLHA
                B.see_floor(self.pos(), obj, stop=False)
                if obj is not None:
                    log("Viu {} em {} (sem parar)".format("PECA" if obj == "part" else "BALA", self.pos()))
            self.show()
        return True                         # MOVIMENTO FEITO

    # MOVIMENTO EM L (1 NUMA DIREÇÃO + 1 NOUTRA). NÃO ENTRA EM CASAS COM ZOMBIES QUE CONHEÇA
    # NA ESQUINA LÊ O CHÃO (FICA A SABER, NÃO APANHA)
    def l_move(self, first_dir, second_dir):
        dr1, dc1 = DELTA[first_dir]
        dr2, dc2 = DELTA[second_dir]
        corner = (self.row + dr1, self.col + dc1)
        end = (self.row + dr1 + dr2, self.col + dc1 + dc2)
        if not self.inside(*corner) or not self.inside(*end):
            return False                    # FORA DA GRELHA
        if B is not None and (corner in B.blocked() or end in B.blocked()):
            return False                    # ZOMBIE NO CAMINHO
        if not self.step(first_dir, 1):
            return False                    # A outra ordem ainda pode estar livre.
        if B is not None:
            obj = floor_object()            # ESQUINA DO L: SÓ OLHA
            B.see_floor(self.pos(), obj, stop=False)
            if obj is not None:
                log("Viu {} em {} (sem parar)".format("PECA" if obj == "part" else "BALA", self.pos()))
        self.step(second_dir, 1)
        return True

# =====================================================================
# MOSTRA NO PC O QUE O ROBÔ SABE (OUTPUT DO VS CODE, VIA BLUETOOTH)
# R = ROBÔ, ? = AINDA NÃO VISTA, (VAZIO) = VISTA SEM NADA, P = PEÇA VISTA, B = BALA VISTA,
# Z/z = ZOMBIE DETETADO (NORMAL/ATORDOADO), M = MOTA
# =====================================================================
events = []         # MENSAGENS DO TURNO (MOSTRADAS NO PRÓXIMO TABULEIRO)

def print_board(bot, title=""):
    global events
    n = config.GRID_SIZE
    sep = "     " + "+-----" * n + "+"

    # LINHAS DA GRELHA
    grid = ["      " + "".join("   {}  ".format(c) for c in range(1, n + 1)), sep]
    for r in range(1, n + 1):
        line = "  {}  |".format(r)
        for c in range(1, n + 1):
            pos = (r, c)
            ch = " " if pos in B.visited else "?"
            if pos == config.BIKE_POS:
                ch = "M"
            if pos in B.parts_seen:
                ch = "P"
            if pos == B.bullet_seen:
                ch = "B"
            if pos in B.zombies:
                ch = "z" if pos in B.stunned else "Z"
            if pos == bot.pos():
                ch = "R"
            line += "  {}  |".format(ch)
        grid.append(line)
        grid.append(sep)

    # PAINEL À DIREITA
    info = [
        "TURNO {}".format(B.turn),
        "",
        "SB:      ({},{})".format(bot.row, bot.col),
        "VIRADO:  {}".format(bot.heading),
        "PECAS:   {}".format(B.sb_parts),
        "MOTA:    {}/{}".format(B.bike_parts, B.num_parts),
        "BALA:    {}".format("SIM" if B.has_bullet else "NAO"),
        "ALARME:  {}".format("LIGADO (zombies vao atras do SB!)" if B.alarm else "-"),
        "CHEIRO:  {} a 1 casa, {} a 2 casas".format(B.smell[0], B.smell[1]),
        "",
    ]
    info += ["> " + e for e in events]
    events = []

    print()
    print("=" * 20 + " {} ".format(title if title else "TURNO {}".format(B.turn)) + "=" * 20)
    for i in range(max(len(grid), len(info))):
        left = grid[i] if i < len(grid) else ""
        right = info[i] if i < len(info) else ""
        print(left + " " * (50 - len(left)) + right)

# GUARDA UMA MENSAGEM DO TURNO (APARECE À DIREITA DO PRÓXIMO TABULEIRO)
def log(msg):
    events.append(msg)

# =====================================================================
# JOGO
# =====================================================================
# A CONFIRMAÇÃO DO TABULEIRO SÓ ACONTECE AO INICIAR O JOGO.
def wait_for_start(bot):
    print_board(bot)
    if touch is not None:
        print("  >>> Preparem o tabuleiro. TOQUE = iniciar, DOWN = cancelar.")
        ev3.screen.draw_text(126, 108, "TOQUE")
    else:
        print("  >>> Preparem o tabuleiro. Inicio automatico, DOWN = cancelar.")
    ev3.speaker.beep(500, 100)
    waited = 0
    while True:
        if Button.DOWN in ev3.buttons.pressed():
            while ev3.buttons.pressed():
                wait(10)
            return False
        if touch is not None and touch.pressed():
            while touch.pressed():
                wait(10)
            ev3.speaker.beep(800, 100)          # BEEP: ROBÔ CONTINUA
            return True
        if touch is None and waited >= config.START_DELAY:
            return True
        wait(50)
        waited += 50

# TURNO DOS ZOMBIES: BEEP GRAVE = PODEM MEXER OS ZOMBIES. TOQUE = CONTINUAR, DOWN = SB APANHADO
# (SEM SENSOR DE TOQUE: ESPERA START_DELAY)
def zombie_turn(bot):
    print_board(bot)
    print("  >>> MEXAM OS ZOMBIES{}. TOQUE = continuar, DOWN = SB apanhado.".format(
          " (ALARME: vao atras do SB)" if B.alarm else ""))
    ev3.screen.draw_text(126, 108, "ZOMB")
    ev3.speaker.beep(500, 100)                  # BEEP GRAVE: PODEM MEXER OS ZOMBIES
    waited = 0
    while True:
        if Button.DOWN in ev3.buttons.pressed():
            while ev3.buttons.pressed():
                wait(10)
            return False
        if touch is not None and touch.pressed():
            while touch.pressed():
                wait(10)
            bot.set_heading_reference()         # SE O ENDIREITARAM À MÃO, ESTA PASSA A SER A DIREÇÃO CERTA
            ev3.speaker.beep(800, 100)          # BEEP AGUDO: ROBÔ CONTINUA
            return True
        if touch is None and waited >= config.START_DELAY:
            return True
        wait(50)
        waited += 50

# ALGO CORREU MAL (VIRAGEM/CHEIRO): MOSTRA ONDE O ROBÔ ACHA QUE ESTÁ E ESPERA QUE O AJUSTEM À MÃO
# TOQUE (OU CENTER) = CONTINUAR. A DIREÇÃO ATUAL PASSA A SER A REFERÊNCIA
def wait_adjust(bot, error):
    log("INTERROMPIDO: {} -> ajustar robo em {} virado {}".format(error, bot.pos(), bot.heading))
    print_board(bot)
    print("  >>> AJUSTEM O ROBO: casa {}, virado {}. TOQUE (ou CENTER) = continuar.".format(
          bot.pos(), bot.heading))
    ev3.speaker.beep(300, 300)
    ev3.speaker.beep(300, 300)
    ev3.screen.clear()
    ev3.screen.print("AJUSTAR ROBO")
    ev3.screen.print(str(error))
    ev3.screen.print("Casa {}".format(bot.pos()))
    ev3.screen.print("Virado {}".format(bot.heading))
    ev3.screen.print("TOQUE: continuar")
    while True:
        if touch is not None and touch.pressed():
            while touch.pressed():
                wait(10)
            break
        if Button.CENTER in ev3.buttons.pressed():
            while ev3.buttons.pressed():
                wait(10)
            break
        wait(50)
    bot.set_heading_reference()
    ev3.speaker.beep(800, 100)
    bot.show()

# APANHOU ALGO: ESPERA QUE TIREM A CARTOLINA DE BAIXO DO ROBÔ (ATRAPALHA A VIRAGEM DO CHEIRO)
# TOQUE (OU CENTER) = CONTINUAR. A DIREÇÃO ATUAL PASSA A SER A REFERÊNCIA (PODEM ENDIREITÁ-LO)
def wait_card(bot, cor):
    print("  >>> TIREM A CARTOLINA {} DE BAIXO DO ROBO. TOQUE (ou CENTER) = continuar.".format(cor))
    ev3.speaker.beep(500, 150)
    ev3.screen.clear()
    ev3.screen.print("TIRA A CARTOLINA")
    ev3.screen.print(cor)
    ev3.screen.print("TOQUE: continuar")
    while True:
        if touch is not None and touch.pressed():
            while touch.pressed():
                wait(10)
            break
        if Button.CENTER in ev3.buttons.pressed():
            while ev3.buttons.pressed():
                wait(10)
            break
        wait(50)
    bot.set_heading_reference()
    ev3.speaker.beep(800, 100)
    bot.show()

# CHEGOU A UMA CASA (FIM DO MOVIMENTO): LÊ O CHÃO, APANHA, ENTREGA NA MOTA
def arrive(bot):
    pos = bot.pos()
    remembered = pos in B.parts_seen or B.bullet_seen == pos
    obj = floor_object()
    if obj is None and remembered:
        log("Objeto em {} deixou de ser confirmado".format(pos))
    got = B.see_floor(pos, obj, stop=True)
    if got == "PECA":
        log("Apanhou uma PECA em {} -> ALARME LIGADO (retirar cartolina verde)".format(bot.pos()))
        pickup_animation()
        wait_card(bot, "VERDE")
    elif got == "PECA_IGNORADA":
        log("Deixou a PECA em {} para evitar ligar o alarme (manter cartolina verde)".format(pos))
    elif got == "BALA":
        log("Apanhou a BALA em {} (retirar cartolina azul)".format(bot.pos()))
        pickup_animation()
        wait_card(bot, "AZUL")
    delivered = B.at_bike(bot.pos())
    if delivered:
        log("Entregou {} peca(s) na MOTA ({}/{}) -> alarme desligado".format(
            delivered, B.bike_parts, B.num_parts))
    bot.show()

# ATAQUE DO SB (1 POR TURNO): ZOMBIE DETETADO AO LADO
# COM BALA: PISTOLA (MATA). SEM BALA: NAVALHA (ATORDOA 2 TURNOS)
def sb_attack(bot):
    targets = B.attack_targets(bot.pos())
    if not targets:
        return False
    target = targets[0]
    renewing = target in B.stunned

    # VIRA-SE PARA O ZOMBIE
    d = (target[0] - bot.row, target[1] - bot.col)
    for name in HEADINGS:
        if DELTA[name] == d:
            bot.face(name)
    bot.show()

    if B.has_bullet:
        log("PISTOLA no zombie em {} (retirar o bloco)".format(target))
        had_part = attack_lunge(True, bot.target_angle(bot.heading))
        B.kill(target)
    else:
        if renewing:
            log("NAVALHA em {}: renovou o atordoamento para 2 turnos".format(target))
        else:
            log("NAVALHA no zombie em {} (fica 2 turnos parado)".format(target))
        had_part = attack_lunge(False, bot.target_angle(bot.heading))
        B.stun(target)
    if had_part and not renewing:            # A PEÇA JÁ FOI VERIFICADA NO PRIMEIRO GOLPE
        B.take_part_from_zombie(target)
        log("O zombie tinha uma PECA -> recuperou-a, ALARME LIGADO (retirar cartolina verde)")
        pickup_animation()
    bot.show()
    return True

# DEMO: JOGO COMPLETO. O ROBÔ NÃO SABE ONDE ESTÃO AS PEÇAS, A BALA NEM OS ZOMBIES
def test_demo_route():
    global B
    try:
        random.seed(int(time.time()))           # EXPLORAÇÃO DIFERENTE A CADA JOGO
    except Exception:
        pass
    B = brain.Brain(config.GRID_SIZE, config.BIKE_POS, config.NUM_PARTS, random,
                    always_pick_up_parts=config.ALWAYS_PICK_UP_PARTS)
    bot = GridBot()
    bot.show()
    if not wait_for_start(bot):
        B.lost = True
        end_screen(bot)
        return
    try:
        bot.set_heading_reference()
        play_turns(bot)
    except (PositionInterrupted, OSError) as error:
        print("ALINHAMENTO INTERROMPIDO em {}: {}".format(bot.pos(), error))
        ev3.screen.clear()
        ev3.screen.print("Ver alinhamento")
        ev3.screen.print(str(error))
        ev3.screen.print("Casa {}".format(bot.pos()))
        ev3.screen.print("CENTER: sair")
        while wait_for_button() != Button.CENTER:
            pass
        return
    end_screen(bot)


# FUGA: SE HÁ UM ZOMBIE ACORDADO AO LADO, VAI PARA UMA CASA AO LADO ONDE NENHUM ZOMBIE ACORDADO
# CONSEGUE CHEGAR NO TURNO DELES (A MAIS DE 1 CASA DE TODOS). SE NÃO HOUVER, FICA
def flee(bot):
    pos = bot.pos()
    awake = [z for z in B.zombies if z not in B.stunned]
    if not any(B.dist(z, pos) == 1 for z in awake):
        return False
    best = None
    for d in HEADINGS:
        sq = (pos[0] + DELTA[d][0], pos[1] + DELTA[d][1])
        if not bot.inside(*sq) or sq in B.zombies:
            continue
        if any(B.dist(z, sq) <= 1 for z in awake):
            continue                            # UM ZOMBIE ACORDADO CHEGAVA LÁ
        if best is None or B.dist(sq, B.bike) < B.dist(best[1], B.bike):
            best = (d, sq)                      # EMPATE: A MAIS PERTO DA MOTA
    if best is None:
        log("Zombie acordado ao lado mas sem casa segura para fugir")
        return False
    if bot.step(best[0], 1):
        log("FUGIU de {} para {} (zombie acordado ao lado)".format(pos, bot.pos()))
        arrive(bot)
        return True
    return False

def play_turns(bot):
    bot.recenter()
    arrive(bot)
    max_turns = config.GAME_MAX_TURNS

    while not B.lost and B.turn < max_turns:
        print()
        print("-" * 15 + " VEZ DO ROBO (turno {}) ".format(B.turn + 1) + "-" * 15)
        # 1) MOVIMENTO (0, 1 OU 2 CASAS, RETO OU L). USA A VOLTA DE 360º DO TURNO ANTERIOR:
        #    OS ZOMBIES PODEM TER MUDADO DE CASA DESDE A ÚLTIMA LEITURA
        # SE ALGO CORRER MAL NA VEZ DO ROBÔ (VIRAGEM/CHEIRO): NÃO ACABA O JOGO, ESPERA QUE O AJUSTEM À MÃO
        try:
            B.scan_stale = True
            before = bot.pos()
            target = B.next_target(bot.pos())
            bot.step_toward(target[0], target[1])
            log("Objetivo {}: moveu-se {} -> {}".format(target, before, bot.pos())
                if bot.pos() != before else "Objetivo {}: ficou parado".format(target))

            # 2) O QUE HÁ NESTA CASA? (SENSOR DE COR)
            bot.recenter()
            arrive(bot)
            if B.won:
                break

            # 3) RECONHECIMENTO NA CASA NOVA: VOLTA DE 360º (ONDE ESTÃO OS ZOMBIES AGORA?)
            scan_zombies(bot)
            B.scan_stale = False
            bot.show()

            # 4) RECONHECIMENTO (BINÓCULOS): PEÇAS/BALA NAS CASAS AO LADO
            if config.USE_PEEK:
                peek_around(bot)

            # 5) SE O ZOMBIE ACABOU DE ACORDAR, TENTA SAIR DO CICLO DE ATAQUES.
            # SE JÁ ANDOU OU NÃO HÁ SAÍDA SEGURA, AINDA SE PODE DEFENDER.
            escaped = bot.pos() == before and B.should_evade_recovered(before) and flee(bot)
            if not escaped:
                sb_attack(bot)

            # 6) AINDA NÃO SE MEXEU E CONTINUA COM UM ZOMBIE ACORDADO AO LADO: FOGE 1 CASA
            #    (PERMITIDO: É O ÚNICO MOVIMENTO DO TURNO, NÃO É DIVIDIDO)
            if bot.pos() == before:
                flee(bot)
            if B.won:
                break
        except (PositionInterrupted, ScanInterrupted) as error:
            wait_adjust(bot, error)

        # 7) TURNO DOS ZOMBIES (VOCÊS MEXEM OS BLOCOS E CARREGAM NO TOQUE)
        bot.show()
        if not zombie_turn(bot):
            B.lost = True
        B.end_turn()                    # FIM DO TURNO: DESCONTA O ATORDOAMENTO

# ECRÃ DO FIM DO JOGO (CENTER PARA VOLTAR AO MENU)
def end_screen(bot):
    bot.show()
    print_board(bot, "APANHADO" if B.lost else "MOTA CONSERTADA!" if B.won else "FIM")
    if B.lost:
        ev3.speaker.beep(200, 800)
        ev3.screen.draw_text(126, 100, "APANHADO")
    elif B.won:
        ev3.speaker.beep(800, 500)
        ev3.screen.draw_text(126, 100, "MOTA!")
    else:
        ev3.screen.draw_text(126, 100, "FIM")
    while wait_for_button() != Button.CENTER:
        pass

# =====================================================================
# TESTES
# =====================================================================
# TESTE DO ATAQUE: ZOMBIE NA CASA DA FRENTE. INCLINA-SE, VÊ SE TEM PEÇA, ATACA E VOLTA
def test_attack():
    ev3.screen.clear()
    ev3.screen.print("Ataque...")
    had_part = attack_lunge(False)              # False = NAVALHA (True = PISTOLA)
    print("TESTE ATAQUE: zombie {}".format("TINHA PECA (verde)" if had_part else "sem peca"))
    if had_part:
        pickup_animation()
    ev3.screen.clear()
    ev3.screen.print("Tinha peca!" if had_part else "Sem peca")
    ev3.screen.print("CENTER: sair")
    while wait_for_button() != Button.CENTER:
        pass

# TESTE DO CHEIRO: 4 VIRAGENS DE 90º A PARTIR DE SCAN_TEST_POS. MOSTRA TUDO NO PC
def test_scan():
    global B
    B = brain.Brain(config.GRID_SIZE, config.BIKE_POS, config.NUM_PARTS)
    bot = GridBot(pos=getattr(config, "SCAN_TEST_POS", config.START_POS))   # FINGE QUE ESTÁ NO MEIO
    if ultra is None:
        ev3.screen.clear()
        ev3.screen.print("SEM ULTRASSONICO")
        ev3.screen.print("ver porta no config")
        wait(2000)
        return
    scan_zombies(bot)
    bot.show()
    print_board(bot, "TESTE CHEIRO")
    while wait_for_button() != Button.CENTER:
        pass

# TESTE DO SCAN AO DETALHE: VOLTA DE 360º E MOSTRA NO PC QUE LEITURAS CAÍRAM EM QUE CASA (VOTOS)
def test_scan_detail():
    global B
    B = brain.Brain(config.GRID_SIZE, config.BIKE_POS, config.NUM_PARTS)
    bot = GridBot(pos=getattr(config, "SCAN_TEST_POS", config.START_POS))
    if ultra is None:
        ev3.screen.clear()
        ev3.screen.print("SEM ULTRASSONICO")
        wait(2000)
        return
    ev3.screen.clear()
    ev3.screen.print("A fazer scan...")
    readings = spin_scan()
    heading = HEADING_DEG[bot.heading]
    votes = {}
    print()
    print("===== SCAN AO DETALHE em {} ({} leituras) =====".format(bot.pos(), len(readings)))
    for a, d in readings:
        sq = B.zombies_from_scan(bot.pos(), heading, [(a, d)], config.SQUARE_SIZE,
                                 config.ULTRA_OFFSET, config.SCAN_WINDOW, config.SCAN_TOL, 1)
        if sq:
            sq = list(sq)[0]
            votes[sq] = votes.get(sq, 0) + 1
            print("  ang {:4d}  centro {:4d}mm -> casa {}".format(int((heading + a) % 360), int(d + config.ULTRA_OFFSET), sq))
    print("----- VOTOS (precisa de {}) -----".format(config.SCAN_MIN_HITS))
    for sq in sorted(votes):
        print("  {}: {} votos {}".format(sq, votes[sq], "-> ZOMBIE" if votes[sq] >= config.SCAN_MIN_HITS else ""))
    found = set(sq for sq in votes if votes[sq] >= config.SCAN_MIN_HITS)
    B.set_scan(bot.pos(), found)
    bot.show()
    print_board(bot, "SCAN AO DETALHE")
    while wait_for_button() != Button.CENTER:
        pass

# TESTE DOS BINÓCULOS: ESPREITA AS 4 CASAS AO LADO DE SCAN_TEST_POS (SEM VOLTA DE 360º)
def test_peek():
    global B
    B = brain.Brain(config.GRID_SIZE, config.BIKE_POS, config.NUM_PARTS)
    bot = GridBot(pos=getattr(config, "SCAN_TEST_POS", config.START_POS))   # FINGE QUE ESTÁ NO MEIO
    peek_around(bot)
    print_board(bot, "TESTE BINOCULOS")
    while wait_for_button() != Button.CENTER:
        pass

# TESTE DA COR: MOSTRA O QUE O SENSOR VÊ (CENTER PARA SAIR)
def test_color():
    if color is None:
        ev3.screen.clear()
        ev3.screen.print("SEM SENSOR DE COR")
        wait(2000)
        return
    last = None
    while Button.CENTER not in ev3.buttons.pressed():
        c = read_floor_color()
        obj = "part" if c == config.PART_COLOR else "bullet" if c == config.BULLET_COLOR else None
        ev3.screen.clear()
        ev3.screen.print("Cor: " + color_name(c))
        ev3.screen.print("Reflexao: {}".format(color.reflection()))
        ev3.screen.print({"part": "PECA", "bullet": "BALA"}.get(obj, "nada"))
        ev3.screen.print("CENTER: sair")
        if color_name(c) != last:
            print("COR: {} -> {}".format(color_name(c), {"part": "PECA", "bullet": "BALA"}.get(obj, "nada")))
            last = color_name(c)
        wait(150)
    while ev3.buttons.pressed():
        wait(10)

# TESTE DO ULTRASSÓNICO PARADO: MOSTRA A DISTÂNCIA AO VIVO (CENTER PARA SAIR)
def test_distance():
    if ultra is None:
        ev3.screen.clear()
        ev3.screen.print("SEM ULTRASSONICO")
        ev3.screen.print("ver porta no config")
        wait(2000)
        return
    while Button.CENTER not in ev3.buttons.pressed():
        d = ultra.distance()
        real = d + config.ULTRA_OFFSET
        ev3.screen.clear()
        ev3.screen.print("Sensor: {} mm".format(d))
        ev3.screen.print("Centro: {} mm".format(real))
        ev3.screen.print("= {:.1f} casas".format(real / config.SQUARE_SIZE))
        ev3.screen.print("CENTER: sair")
        print("ULTRA: sensor={}mm  centro={}mm  ({:.1f} casas)".format(d, real, real / config.SQUARE_SIZE))
        wait(300)
    while ev3.buttons.pressed():
        wait(10)

# =====================================================================
# MENU (BOTÕES DO EV3)
# =====================================================================
def wait_for_button():
    while True:
        pressed = ev3.buttons.pressed()
        if pressed:
            btn = pressed[0]
            while ev3.buttons.pressed():
                wait(10)
            return btn
        wait(20)

# MAIS TESTES (CENTER NO MENU PRINCIPAL). CENTER VOLTA AO MENU PRINCIPAL
def more_menu():
    while True:
        ev3.screen.clear()
        ev3.screen.print("UP: teste cor")
        ev3.screen.print("LEFT: apanhar")
        ev3.screen.print("RIGHT: distancia")
        ev3.screen.print("DOWN: ataque")
        ev3.screen.print("CENTER: voltar")
        btn = wait_for_button()
        if btn == Button.UP:
            test_color()
        elif btn == Button.LEFT:
            pickup_animation()
        elif btn == Button.RIGHT:
            test_distance()
        elif btn == Button.DOWN:
            test_attack()
        elif btn == Button.CENTER:
            return

def menu():
    while True:
        ev3.screen.clear()
        ev3.screen.print("UP: binoculos")
        ev3.screen.print("DOWN: scan detalhe")
        ev3.screen.print("LEFT: cheiro 4x90")
        ev3.screen.print("RIGHT: jogo")
        ev3.screen.print("CENTER: mais")
        ev3.screen.print("TOQUE: jogo")
        btn = None
        while btn is None:                      # ESPERA: BOTÃO DO EV3 OU SENSOR DE TOQUE
            if touch is not None and touch.pressed():
                while touch.pressed():
                    wait(10)
                btn = Button.RIGHT              # TOQUE = MESMO QUE RIGHT (JOGO)
            elif ev3.buttons.pressed():
                btn = wait_for_button()
            wait(20)
        wait(500)
        try:
            if btn == Button.UP:
                test_peek()
            elif btn == Button.DOWN:
                test_scan_detail()
            elif btn == Button.LEFT:
                test_scan()
            elif btn == Button.RIGHT:
                test_demo_route()
            elif btn == Button.CENTER:
                more_menu()
        except ScanInterrupted as error:
            log("Cheiro interrompido: {}".format(error))
            ev3.screen.clear()
            ev3.screen.print("Cheiro interrompido")
            ev3.screen.print(str(error))
            ev3.screen.print("Reposicionar robo")
            ev3.screen.print("CENTER: voltar")
            while wait_for_button() != Button.CENTER:
                pass
        ev3.speaker.beep()

# SEM MOTORES: SÓ MOSTRA QUE O CÓDIGO CHEGOU AO BLOCO
def no_hardware_screen():
    ev3.screen.clear()
    ev3.screen.print("Programa recebido!")
    ev3.screen.print("Motores nao")
    ev3.screen.print("encontrados")
    ev3.screen.print("(ver portas config)")
    ev3.screen.print("CENTER: sair")
    while wait_for_button() != Button.CENTER:
        pass

# =====================================================================
# MAIN
# =====================================================================
if __name__ == "__main__":
    if HARDWARE_OK:
        menu()
    else:
        no_hardware_screen()
