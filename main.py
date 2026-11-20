#!/usr/bin/env pybricks-micropython
from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor, GyroSensor
from pybricks.parameters import Button
from pybricks.robotics import DriveBase
from pybricks.tools import wait
import config

# =====================================================================
# SETUP (config)
# =====================================================================
ev3 = EV3Brick()
ev3.screen.clear()
ev3.screen.print("Survivor-Bot " + config.VERSION)
ev3.speaker.beep()
wait(1500)

# Se faltar um motor/sensor nas portas do config, não crasha: avisa no ecrã
try:
    left_motor = Motor(config.LEFT_MOTOR_PORT, config.MOTOR_DIRECTION)
    right_motor = Motor(config.RIGHT_MOTOR_PORT, config.MOTOR_DIRECTION)
    robot = DriveBase(left_motor, right_motor, config.WHEEL_DIAMETER, config.AXLE_TRACK)
    robot.settings(config.STRAIGHT_SPEED, config.STRAIGHT_ACCEL, config.TURN_RATE, config.TURN_ACCEL)
    gyro = GyroSensor(config.GYRO_PORT) if config.USE_GYRO else None
    HARDWARE_OK = True
except OSError:
    HARDWARE_OK = False

# =====================================================================
# MOVIMENTO BÁSICO
# =====================================================================
def drive_squares(n=1):
    """Avança n quadrados para a frente ou trás se negativo"""
    robot.straight(n * config.SQUARE_SIZE)
    robot.stop()

def turn_degrees(angle):
    """Vira em relógio ou antirelógio"""
    if not config.USE_GYRO:
        robot.turn(angle)
        robot.stop()
        return

    # Com Sensor Gyro para correção de ângulos
    gyro.reset_angle(0)
    robot.turn(angle)
    robot.stop()
    wait(150)
    # Correção de angulo com o sensor
    for _ in range(10):
        error = angle - gyro.angle()
        if abs(error) <= config.GYRO_TOLERANCE:
            break
        robot.turn(error)
        robot.stop()
        wait(150)

    # DEBUG: mostra o alvo e o que o gyro mediu
    ev3.screen.clear()
    ev3.screen.print("Alvo:{} Gyro:{}".format(angle, gyro.angle()))
    wait(2000)                

def turn_right():
    turn_degrees(90 - config.RIGHT_TURN_TRIM)

def turn_left():
    turn_degrees(-(90 - config.LEFT_TURN_TRIM))

def turn_around():
    turn_degrees(180 - 2 * config.RIGHT_TURN_TRIM)

# =====================================================================
# ROBÔ COORDENADAS/MOVIMENTOS
# =====================================================================
HEADINGS = ["NORTH", "EAST", "SOUTH", "WEST"]
DELTA = {"NORTH": (-1, 0), "EAST": (0, 1), "SOUTH": (1, 0), "WEST": (0, -1)}  # O que somar para atualizar as coordenadas atuais

class GridBot:
    def __init__(self, pos=config.START_POS, heading=config.START_HEADING):
        self.row, self.col = pos
        self.heading = heading

    # POSIÇÃO ATUAL 
    def pos(self):
        return (self.row, self.col)

    # VERIFICA SE PRÓXIMO MOVIMENTO É VALIDO 
    def inside(self, row, col):
        return 1 <= row <= config.GRID_SIZE and 1 <= col <= config.GRID_SIZE

    # MOSTRA NO ECRÂ ROBÔ
    def show(self):
        ev3.screen.clear()
        ev3.screen.print("Pos: ({},{})".format(self.row, self.col))
        ev3.screen.print("Facing: " + self.heading)
        print("pos=({},{}) heading={}".format(self.row, self.col, self.heading))

    # VIRANDO ROBÔ
    def face(self, target):
        cur = HEADINGS.index(self.heading)
        tgt = HEADINGS.index(target)
        diff = (tgt - cur) % 4  # nº a virar à direita (0 = já está virado, não faz nada)
        if diff == 1:
            turn_right()
        elif diff == 2:
            turn_around()
        elif diff == 3:        # Virar 3x direita = Virar esquerda
            turn_left()
        self.heading = target

    # MOVER ROBÔ
    def step(self, direction, n=1):
        if not 1 <= n <= config.MAX_STEP:  # regras: [0,2] movimentos
            ev3.speaker.beep(200, 300)
            print("Refused: can only move 1 or 2 squares, got", n)
            return False
        dr, dc = DELTA[direction]
        new_r, new_c = self.row + dr * n, self.col + dc * n    # calcula as coordenadas destino
        if not self.inside(new_r, new_c):
            ev3.speaker.beep(200, 300)
            print("Refused: ({},{}) is off the grid".format(new_r, new_c))
            return False
        self.face(direction)    # Se n ≠ 0 e dentro da grid começa o movimento e atualiza coordenadas
        drive_squares(n)
        self.row, self.col = new_r, new_c
        self.show()
        return True

    # MOVIMENTO L (1 frente 1 ao lado)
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

    # PARA TESTAR E VER SE O ROBÔ VAI PARA ESSA COORDENADA
    def go_to(self, row, col):
        if not self.inside(row, col):
            return False
        while self.row != row: # eixo vertical: vai NORTE se o alvo está acima, SUL se está abaixo
            d = "SOUTH" if row > self.row else "NORTH"
            n = min(config.MAX_STEP, abs(row - self.row))
            if not self.step(d, n):
                return False
        while self.col != col: # eixo horizontal: mesma coisa, ESTE se o alvo está à direita, OESTE se está à esquerda
            d = "EAST" if col > self.col else "WEST"
            n = min(config.MAX_STEP, abs(col - self.col))
            if not self.step(d, n):
                return False
        return True

# =====================================================================
# TESTANDO: 1) Frente / 2) Virando / 3) Juntos / 4) Teste real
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
    bot = GridBot()
    bot.show()
    wait(1000)
    bot.go_to(3, 4)               # muda para a casa que quiseres testar
    ev3.speaker.beep(800, 500)
    # bot.step("NORTH", 3)          # deve recusar com n = 3 (faz beep)
    # bot.go_to(1, 1)               # verifica se volta a casa
    # ev3.speaker.beep(800, 500)

# Necessário para testar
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
        ev3.screen.print("UP: 1 square")
        ev3.screen.print("DOWN: 4x turn")
        ev3.screen.print("LEFT: box")
        ev3.screen.print("RIGHT: demo")
        ev3.screen.print("CENTER: exit")
        btn = wait_for_button()
        wait(500) 
        # Ao carregar nos botões diferentes ele faz os testes diferentes ali de cima
        if btn == Button.UP:
            test_one_square()
        elif btn == Button.DOWN:
            test_turns()
        elif btn == Button.LEFT:
            test_box()
        elif btn == Button.RIGHT:
            test_demo_route()
        elif btn == Button.CENTER:
            break
        ev3.speaker.beep()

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

if HARDWARE_OK:
    menu()
else:
    no_hardware_screen()