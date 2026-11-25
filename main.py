#!/usr/bin/env pybricks-micropython
from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor, GyroSensor, ColorSensor
from pybricks.parameters import Button, Color
from pybricks.robotics import DriveBase
from pybricks.tools import wait
import config
import game                       # LÓGICA DO JOGO (ZOMBIES, PEÇAS, BALA...)
import os, time
import urandom as random          # NÚMEROS ALEATÓRIOS (MICROPYTHON DO EV3)

# =====================================================================
# ARRANQUE
# =====================================================================
ev3 = EV3Brick()
ev3.speaker.set_volume(100)       # VOLUME NO MÁXIMO (0-100)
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

# NAVALHA (À PARTE: O ROBÔ ANDA MESMO SEM ELA)
machete = None
if config.USE_MACHETE:
    try:
        machete = Motor(config.MACHETE_PORT, config.MACHETE_DIRECTION)
        machete.reset_angle(0)
    except OSError:
        machete = None

# SENSOR DE COR (SE NÃO ESTIVER LIGADO, DESLIGA O ALINHAMENTO)
color = None
if config.USE_COLOR_ALIGN:
    try:
        color = ColorSensor(config.COLOR_PORT)
    except OSError:
        color = None

# =====================================================================
# MOVIMENTO BÁSICO
# =====================================================================

# ANDA 1 CASA USANDO A LINHA PRETA COMO REFERÊNCIA
def drive_one_square_aligned():
    robot.reset()
    robot.drive(config.SEARCH_SPEED, 0)

    # SE JÁ ESTIVER EM CIMA DO PRETO, SAI PRIMEIRO DA LINHA
    while color.reflection() < config.BLACK_THRESHOLD and robot.distance() < config.SQUARE_SIZE:
        wait(5)

    # ANDA ATÉ VER A LINHA PRETA
    while color.reflection() >= config.BLACK_THRESHOLD and robot.distance() < config.SQUARE_SIZE:
        wait(5)
    robot.stop()

    if robot.distance() < config.SQUARE_SIZE:
        # VIU A LINHA: DAQUI ATÉ AO CENTRO DA PRÓXIMA CASA
        robot.straight(config.SQUARE_SIZE // 2 + config.COLOR_SENSOR_OFFSET)
    else:
        # NÃO VIU A LINHA (SEGURANÇA): COMPLETA A CASA SÓ PELA DISTÂNCIA
        robot.straight(config.SQUARE_SIZE - robot.distance())
    robot.stop()

# ANDA N CASAS (NEGATIVO = TRÁS). COM SENSOR DE COR, ALINHA EM CADA LINHA EM CADA CASA
def drive_squares(n=1):
    if color is None or n <= 0:
        robot.straight(n * config.SQUARE_SIZE)
        robot.stop()
        return
    for _ in range(n):
        drive_one_square_aligned()

# =====================================================================
# VIRAR
# =====================================================================

# VIRA "angle" GRAUS (+ DIREITA / - ESQUERDA), COM CORREÇÃO DO GYRO
def turn_degrees(angle):
    if not config.USE_GYRO:
        robot.turn(angle)
        robot.stop()
        return
    gyro.reset_angle(0)
    robot.turn(angle)
    robot.stop()
    
    # CORREÇÃO COM O GYRO (Nº DE CORREÇÕES NO CONFIG)
    for _ in range(config.GYRO_MAX_CORRECTIONS):
        wait(300)                   
        error = angle - gyro.angle()
        if abs(error) <= config.GYRO_TOLERANCE:
            break
        robot.turn(error)
        robot.stop()

def turn_right():
    turn_degrees(90 - config.RIGHT_TURN_TRIM)

def turn_left():
    turn_degrees(-(90 - config.LEFT_TURN_TRIM))

def turn_around():
    turn_degrees(180 - 2 * config.RIGHT_TURN_TRIM)

# =====================================================================
# NAVALHA (ATAQUE)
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
        machete.run_target(config.MACHETE_SPEED, config.MACHETE_ANGLE)   # DESCE
        ev3.speaker.beep(1000, 30)                                       # BOOM
        machete.run_target(config.MACHETE_SPEED, 0)                      # SOBE

# ATAQUE NO JOGO: AVANÇA ATÉ PERTO DA LINHA, GOLPE, VOLTA AO CENTRO DA CASA
def machete_lunge():
    robot.straight(config.ATTACK_LUNGE)
    robot.stop()
    machete_attack()
    robot.straight(-config.ATTACK_LUNGE)
    robot.stop()

# =====================================================================
# JOGO
# =====================================================================
g = None    # JOGO ATUAL (CRIADO NO INÍCIO DE CADA DEMO)

# CRIA UM JOGO NOVO COM OS VALORES DO CONFIG
def new_game():
    try:
        random.seed(int(time.time()))           # JOGO DIFERENTE A CADA ARRANQUE
    except Exception:
        pass
    fixed = not config.RANDOM_ITEMS
    return game.Game(random,
                     grid_size=config.GRID_SIZE,
                     sb_pos=config.START_POS,
                     bike_pos=config.BIKE_POS,
                     zombie_pos=config.ZOMBIE_POS,
                     num_parts=config.NUM_PARTS,
                     fixed_parts=config.FIXED_PARTS if fixed else None,
                     fixed_bullet=config.FIXED_BULLET if fixed else None)

# =====================================================================
# ROBÔ COORDENADAS/MOVIMENTOS
# =====================================================================
HEADINGS = ["NORTH", "EAST", "SOUTH", "WEST"]                                 # ORDEM HORÁRIA (IMPORTANTE)
DELTA = {"NORTH": (-1, 0), "EAST": (0, 1), "SOUTH": (1, 0), "WEST": (0, -1)}  # O QUE SOMAR ÀS COORDENADAS

class GridBot:
    def __init__(self, pos=config.START_POS, heading=config.START_HEADING):
        self.row, self.col = pos
        self.heading = heading

    # POSIÇÃO ATUAL 
    def pos(self):
        return (self.row, self.col)

    # PASSA A POSIÇÃO DO ROBÔ PARA O JOGO
    def sync(self):
        if g is not None:
            g.sb = (self.row, self.col)

    # QUANTAS CASAS PODE ANDAR NUMA DIREÇÃO SEM ENTRAR NA CASA DE UM ZOMBIE (NÃO BATE NOS BLOCOS)
    def free_steps(self, direction, n):
        dr, dc = DELTA[direction]
        for i in range(1, n + 1):
            if g is not None and g.zombie_at((self.row + dr * i, self.col + dc * i)) is not None:
                return i - 1                # PÁRA ANTES DO ZOMBIE
        return n

    # UM MOVIMENTO (1 TURNO) EM DIREÇÃO A UMA CASA (ATÉ MAX_STEP CASAS)
    # VAI PELO EIXO QUE FALTA MAIS -> CAMINHO EM "ESCADA" PELO MEIO DA GRELHA
    # ZOMBIE NO CAMINHO: ANDA MENOS OU TENTA O OUTRO EIXO; SE NÃO DER, FICA PARADO
    def step_toward(self, row, col):
        dr, dc = row - self.row, col - self.col
        if dr == 0 and dc == 0:
            return False                    # JÁ ESTÁ LÁ
        moves = []
        if dr != 0:
            moves.append(("SOUTH" if dr > 0 else "NORTH", abs(dr)))
        if dc != 0:
            moves.append(("EAST" if dc > 0 else "WEST", abs(dc)))
        if abs(dc) > abs(dr):
            moves.reverse()                 # EIXO QUE FALTA MAIS PRIMEIRO
        for d, dist in moves:
            n = self.free_steps(d, min(config.MAX_STEP, dist))
            if n > 0:
                return self.step(d, n)
        return False                        # BLOQUEADO (OU JÁ AO LADO DO ZOMBIE ALVO)

    # VERIFICA SE A CASA ESTÁ DENTRO DA GRELHA (1 = DENTRO, 0 = FORA).
    def inside(self, row, col):
        return 1 <= row <= config.GRID_SIZE and 1 <= col <= config.GRID_SIZE

    # DESENHA A GRELHA NO ECRÃ DO ROBÔ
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

        # PEÇAS (P), BALA (B) E ZOMBIES (Z = NORMAL, z = ATORDOADO)
        if g is not None:
            for (r, c) in g.parts:
                x, y = center(r, c)
                ev3.screen.draw_text(x - 4, y - 7, "P")
            if g.bullet is not None:
                x, y = center(*g.bullet)
                ev3.screen.draw_text(x - 4, y - 7, "B")
            for z in g.zombies:
                x, y = center(*z["pos"])
                ev3.screen.draw_text(x - 4, y - 7, "z" if z["stun"] > 0 else "Z")

        # ROBÔ: CÍRCULO CHEIO + LINHA PARA ONDE ESTÁ VIRADO
        cx, cy = center(self.row, self.col)
        ev3.screen.draw_circle(cx, cy, 4, fill=True, color=Color.BLACK)
        dr, dc = DELTA[self.heading]
        ev3.screen.draw_line(cx, cy, cx + dc * 9, cy + dr * 9, width=2)

        # INFO À DIREITA
        ev3.screen.draw_text(X0 + size + 6, 10, "({},{})".format(self.row, self.col))
        ev3.screen.draw_text(X0 + size + 6, 30, self.heading[0])   # N / E / S / W
        if g is not None:
            ev3.screen.draw_text(X0 + size + 6, 50, "T{}".format(g.turn))   # TURNO
            # PEÇAS QUE TRAZ (P) + BALA (B). EX.: "P1B"
            ev3.screen.draw_text(X0 + size + 6, 70, "P{}{}".format(g.sb_parts, "B" if g.has_bullet else ""))
            if g.alarm:
                ev3.screen.draw_text(X0 + size + 6, 90, "ALARM")      # ALARME LIGADO

    # VIRA PARA UMA DIREÇÃO (PELO CAMINHO MAIS CURTO)
    def face(self, target):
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

    # MOVE N CASAS NUMA DIREÇÃO (SÓ ACEITA 1..MAX_STEP)
    def step(self, direction, n=1):
        if not 1 <= n <= config.MAX_STEP:
            ev3.speaker.beep(200, 300)      # RECUSADO: BEEP GRAVE
            return False
        dr, dc = DELTA[direction]
        new_r, new_c = self.row + dr * n, self.col + dc * n     # CALCULA O DESTINO
        if not self.inside(new_r, new_c):
            ev3.speaker.beep(200, 300)      # FORA DA GRELHA: BEEP GRAVE
            return False
        self.face(direction)
        if config.LIVE_UPDATE:
            for _ in range(n):              # ANDA CASA A CASA E ATUALIZA O ECRÃ
                drive_squares(1)
                self.row += dr
                self.col += dc
                self.sync()
                self.show()
        else:
            drive_squares(n)                # ANDA TUDO DE UMA VEZ
            self.row, self.col = new_r, new_c
            self.sync()
            self.show()
        return True                         # MOVIMENTO FEITO

    # MOVIMENTO EM L (1 EM FRENTE + 1 AO LADO)
    def l_move(self, first_dir, second_dir):
        dr1, dc1 = DELTA[first_dir]
        dr2, dc2 = DELTA[second_dir]
        end_r = self.row + dr1 + dr2
        end_c = self.col + dc1 + dc2
        if not self.inside(self.row + dr1, self.col + dc1) or not self.inside(end_r, end_c):
            ev3.speaker.beep(200, 300)      # FORA DA GRELHA: BEEP GRAVE
            return False
        self.step(first_dir, 1)
        self.step(second_dir, 1)
        return True

# =====================================================================
# TESTES
# =====================================================================
def test_one_square():
    drive_squares(5)

def test_turns():
    ev3.screen.clear()
    for _ in range(4):
        ev3.screen.print("Virando")
        turn_right()
        wait(300)

# CASA MAIS PERTO DO SB NUMA LISTA (None SE A LISTA ESTIVER VAZIA)
def closest(positions):
    best = None
    for p in positions:
        if best is None or g.dist(p, g.sb) < g.dist(best, g.sb):
            best = p
    return best

# OBJETIVO DO SB: 1) PEÇA NO CHÃO MAIS PERTO  2) ZOMBIE COM PEÇA  3) MOTA
def next_target():
    p = closest(g.parts)
    if p is not None:
        return p
    z = closest([z["pos"] for z in g.zombies if z["part"] is not None])
    if z is not None:
        return z                    # step_toward PÁRA AO LADO DELE
    return config.BIKE_POS

# MOSTRA A GRELHA NO PC (OUTPUT DO VS CODE, VIA BLUETOOTH)
# R = ROBÔ, Z/z = ZOMBIE (NORMAL/ATORDOADO), P = PEÇA, B = BALA, M = MOTA
# À DIREITA: ESTADO DO JOGO + O QUE ACONTECEU NO TURNO (COMO NO ECRÃ DO EV3)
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
            ch = " "
            if pos == config.BIKE_POS:
                ch = "M"
            if pos in g.parts:
                ch = "P"
            if pos == g.bullet:
                ch = "B"
            z = g.zombie_at(pos)
            if z is not None:
                ch = "z" if z["stun"] > 0 else "Z"
            if pos == bot.pos():
                ch = "R"
            line += "  {}  |".format(ch)
        grid.append(line)
        grid.append(sep)

    # PAINEL À DIREITA
    info = [
        "TURNO {}".format(g.turn),
        "",
        "SB:      ({},{})".format(bot.row, bot.col),
        "VIRADO:  {}".format(bot.heading),
        "PECAS:   {}".format(g.sb_parts),
        "MOTA:    {}/{}".format(g.bike_parts, g.num_parts),
        "BALA:    {}".format("SIM" if g.has_bullet else "NAO"),
        "ALARME:  {}".format("LIGADO" if g.alarm else "-"),
        "",
    ]
    info += ["> " + e for e in events]
    events = []

    print()
    print("=" * 20 + " {} ".format(title if title else "TURNO {}".format(g.turn)) + "=" * 20)
    for i in range(max(len(grid), len(info))):
        left = grid[i] if i < len(grid) else ""
        right = info[i] if i < len(info) else ""
        print(left + " " * (50 - len(left)) + right)

# GUARDA UMA MENSAGEM DO TURNO (APARECE À DIREITA DO PRÓXIMO TABULEIRO)
def log(msg):
    events.append(msg)

# ESPERA ENTRE TURNOS (TEMPO PARA MEXER OS BLOCOS NA GRELHA)
def pause(bot):
    print_board(bot)
    wait(config.TURN_DELAY)

# TIRO DE PISTOLA (NÃO HÁ PISTOLA FÍSICA: SÓ SOM)
def pistol_shot():
    ev3.speaker.beep(1500, 80)
    ev3.speaker.beep(300, 200)

# ATAQUE DO SB (1 POR TURNO): ZOMBIE AO LADO
# PREFERE O QUE TRAZ PEÇA; IGNORA ATORDOADOS SEM PEÇA (JÁ NÃO SE MEXEM)
def sb_attack(bot):
    target = None
    for z in g.adjacent_zombies():
        if z["part"] is None and z["stun"] > 0:
            continue
        if target is None or (z["part"] is not None and target["part"] is None):
            target = z
    if target is None:
        return False

    # VIRA-SE PARA O ZOMBIE
    d = (target["pos"][0] - bot.row, target["pos"][1] - bot.col)
    for name in HEADINGS:
        if DELTA[name] == d:
            bot.face(name)
    bot.show()

    # PISTOLA SE O ZOMBIE TRAZ PEÇA E HÁ BALA; SENÃO NAVALHA
    if target["part"] is not None and g.has_bullet:
        log("PISTOLA no zombie em {}{}".format(target["pos"], " (tinha peca)" if target["part"] else ""))
        pistol_shot()
        g.pistol(target)
    else:
        log("NAVALHA no zombie em {}{}".format(target["pos"], " (tinha peca)" if target["part"] else ""))
        machete_lunge()
        g.machete(target)
    bot.show()
    return True

# DEMO: JOGO POR TURNOS (APANHA AS PEÇAS, LEVA À MOTA, ZOMBIES MEXEM-SE A SEGUIR)
def test_demo_route():
    global g
    g = new_game()                # NOVAS POSIÇÕES A CADA DEMO
    bot = GridBot()
    bot.sync()
    bot.show()
    pause(bot)                    # TEMPO PARA POR OS BLOCOS/PAPÉIS NA GRELHA
    max_turns = getattr(config, "GAME_MAX_TURNS", 30)

    while g.turn < max_turns:
        # 1) TURNO DO ROBÔ: UM MOVIMENTO EM DIREÇÃO AO OBJETIVO + UM ATAQUE
        before = (bot.pos(), g.sb_parts, g.has_bullet, g.bike_parts)
        bot.step_toward(*next_target())
        log("SB moveu-se {} -> {}".format(before[0], bot.pos()) if bot.pos() != before[0] else "SB ficou parado")
        g.sb_arrived()                # ZOMBIE? BALA? PEÇA? MOTA?
        if g.has_bullet and not before[2]:
            log("Apanhou a BALA")
        if g.sb_parts > before[1]:
            log("Apanhou uma PECA -> ALARME LIGADO")
        if g.bike_parts > before[3]:
            log("Entregou pecas na MOTA ({}/{})".format(g.bike_parts, g.num_parts))
        bot.show()
        if g.lost or g.won:
            break
        sb_attack(bot)                # ZOMBIE AO LADO? ATACA

        # 2) TURNO DOS ZOMBIES
        zparts = [z["part"] for z in g.zombies]
        g.zombies_turn()
        for z, had in zip(g.zombies, zparts):
            if z["part"] is not None and had is None:
                log("Zombie em {} apanhou uma PECA".format(z["pos"]))
        bot.show()
        if g.lost:
            break
        pause(bot)

    end_screen(bot)

# ECRÃ DO FIM DO JOGO (CENTER PARA VOLTAR AO MENU)
def end_screen(bot):
    bot.show()
    print_board(bot, "APANHADO" if g.lost else "MOTA CONSERTADA!" if g.won else "FIM")
    if g.lost:
        ev3.screen.draw_text(126, 108, "APANHADO")
        ev3.speaker.beep(200, 800)
    elif g.won:
        ev3.screen.draw_text(126, 108, "MOTA!")
        ev3.speaker.beep(800, 500)
    else:
        ev3.screen.draw_text(126, 108, "FIM")
    while wait_for_button() != Button.CENTER:
        pass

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

def menu():
    while True:
        ev3.screen.clear()
        ev3.screen.print("UP: 5 squares")
        ev3.screen.print("DOWN: 4x turn")
        ev3.screen.print("LEFT: navalha")
        ev3.screen.print("RIGHT: demo")
        ev3.screen.print("CENTER: exit")
        btn = wait_for_button()
        wait(500) 
        if btn == Button.UP:
            test_one_square()
        elif btn == Button.DOWN:
            test_turns()
        elif btn == Button.LEFT:
            machete_attack()
        elif btn == Button.RIGHT:
            test_demo_route()
        elif btn == Button.CENTER:
            break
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
if HARDWARE_OK:
    menu()
else:
    no_hardware_screen()