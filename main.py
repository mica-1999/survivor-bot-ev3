#!/usr/bin/env pybricks-micropython
from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor, GyroSensor, ColorSensor
from pybricks.parameters import Button, Color
from pybricks.robotics import DriveBase
from pybricks.tools import wait
import config
import os, time
try:
    import urandom as random      # MICROPYTHON (EV3)
except ImportError:
    import random                 # PYTHON NORMAL (PC)

# =====================================================================
# ARRANQUE
# =====================================================================
ev3 = EV3Brick()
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

# ANDA N CASAS (NEGATIVO = TRÁS). COM SENSOR DE COR, ALINHA EM CADA LINHA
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

# =====================================================================
# MUNDO DO JOGO (ZOMBIES, PEÇAS, BALA)
# =====================================================================

# LANÇA 2 DADOS -> (LINHA, COLUNA)
def roll_dice():
    return (random.randint(1, config.GRID_SIZE), random.randint(1, config.GRID_SIZE))

# ZOMBIES FIXOS; PEÇAS E BALA ALEATÓRIAS, SEM SOBREPOSIÇÕES
def generate_world():
    taken = {config.START_POS, config.BIKE_POS}
    for z in config.ZOMBIE_POS:
        taken.add(z)

    if not config.RANDOM_ITEMS:
        return {"zombies": list(config.ZOMBIE_POS),
                "parts": list(config.FIXED_PARTS),
                "bullet": config.FIXED_BULLET}

    try:
        random.seed(int(time.time()))           # JOGO DIFERENTE A CADA ARRANQUE
    except Exception:
        pass

    parts = []
    while len(parts) < config.NUM_PARTS:
        p = roll_dice()
        if p not in taken:                      # CASA OCUPADA = LANÇA OUTRA VEZ
            parts.append(p)
            taken.add(p)

    bullet = roll_dice()
    while bullet in taken:
        bullet = roll_dice()

    return {"zombies": list(config.ZOMBIE_POS), "parts": parts, "bullet": bullet}

world = None    # CRIADO NO INÍCIO DE CADA DEMO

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

    # VERIFICA SE A CASA EXISTE NA GRELHA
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

        # ZOMBIES (Z), PEÇAS (P) E BALA (B)
        if world is not None:
            for (r, c) in world["zombies"]:
                x, y = center(r, c)
                ev3.screen.draw_text(x - 4, y - 7, "Z")
            for (r, c) in world["parts"]:
                x, y = center(r, c)
                ev3.screen.draw_text(x - 4, y - 7, "P")
            if world["bullet"] is not None:
                x, y = center(*world["bullet"])
                ev3.screen.draw_text(x - 4, y - 7, "B")

        # ROBÔ: CÍRCULO CHEIO + LINHA PARA ONDE ESTÁ VIRADO
        cx, cy = center(self.row, self.col)
        ev3.screen.draw_circle(cx, cy, 4, fill=True, color=Color.BLACK)
        dr, dc = DELTA[self.heading]
        ev3.screen.draw_line(cx, cy, cx + dc * 9, cy + dr * 9, width=2)

        # INFO À DIREITA
        ev3.screen.draw_text(X0 + size + 6, 10, "({},{})".format(self.row, self.col))
        ev3.screen.draw_text(X0 + size + 6, 35, self.heading[0])   # N / E / S / W

        print("pos=({},{}) heading={}".format(self.row, self.col, self.heading))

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
            ev3.speaker.beep(200, 300)
            print("Refused: can only move 1 or 2 squares, got", n)
            return False
        dr, dc = DELTA[direction]
        new_r, new_c = self.row + dr * n, self.col + dc * n     # CALCULA O DESTINO
        if not self.inside(new_r, new_c):
            ev3.speaker.beep(200, 300)
            print("Refused: ({},{}) is off the grid".format(new_r, new_c))
            return False
        self.face(direction)
        if config.LIVE_UPDATE:
            for _ in range(n):              # ANDA CASA A CASA E ATUALIZA O ECRÃ
                drive_squares(1)
                self.row += dr
                self.col += dc
                self.show()
        else:
            drive_squares(n)                # ANDA TUDO DE UMA VEZ
            self.row, self.col = new_r, new_c
            self.show()
        return True                         # AVISA O GO_TO QUE CORREU BEM

    # MOVIMENTO EM L (1 EM FRENTE + 1 AO LADO)
    def l_move(self, first_dir, second_dir):
        dr1, dc1 = DELTA[first_dir]
        dr2, dc2 = DELTA[second_dir]
        end_r = self.row + dr1 + dr2
        end_c = self.col + dc1 + dc2
        if not self.inside(self.row + dr1, self.col + dc1) or not self.inside(end_r, end_c):
            ev3.speaker.beep(200, 300)
            print("Refused L-move: ends off the grid")
            return False
        self.step(first_dir, 1)
        self.step(second_dir, 1)
        return True

    # VAI ATÉ UMA CASA (PRIMEIRO A LINHA, DEPOIS A COLUNA)
    def go_to(self, row, col):
        if not self.inside(row, col):
            return False
        while self.row != row:      # EIXO VERTICAL: NORTE SE O ALVO ESTÁ ACIMA, SUL SE ESTÁ ABAIXO
            d = "SOUTH" if row > self.row else "NORTH"
            n = min(config.MAX_STEP, abs(row - self.row))
            if not self.step(d, n):
                return False
        while self.col != col:      # EIXO HORIZONTAL: ESTE SE O ALVO ESTÁ À DIREITA, OESTE SE ESTÁ À ESQUERDA
            d = "EAST" if col > self.col else "WEST"
            n = min(config.MAX_STEP, abs(col - self.col))
            if not self.step(d, n):
                return False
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

def test_box():
    for _ in range(4):
        drive_squares(1)
        turn_right()
        wait(300)

def test_demo_route():
    global world
    world = generate_world()      # NOVAS POSIÇÕES A CADA DEMO  
    bot = GridBot()
    bot.show()
    wait(1000)
    bot.go_to(6,6)             
    ev3.speaker.beep(800, 500)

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
    """Sem motores ligados: só mostra que o código chegou ao bloco."""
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