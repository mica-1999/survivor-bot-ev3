from pybricks.parameters import Port, Direction

# ---------- VERSÃO ----------
VERSION = "v2"

# ---------- MOTORES ----------
LEFT_MOTOR_PORT = Port.B
RIGHT_MOTOR_PORT = Port.C

# MUDAR SE MOVIMENTO AO CONTRARIO PARA CLOCKWISE
MOTOR_DIRECTION = Direction.CLOCKWISE

# ---------- MEDIDAS EM (mm) ----------
WHEEL_DIAMETER = 70     # O NORMAL
AXLE_TRACK = 90        # DISTANCIA ENTRE RODAS
SQUARE_SIZE = 245       # TAMANHO DO QUADRADO (MM)

# ---------- VELOCIDADES (EXPERIMENTAR VALORES) ----------
STRAIGHT_SPEED = 150    # mm/s
STRAIGHT_ACCEL = 300    # mm/s^2
TURN_RATE = 60          # º/s
TURN_ACCEL = 120        # º/s^2

# ----------- GYRO (EXPERIMENTAR VALORES) --------------
USE_GYRO = True        # (TRUE) se tiver sensor gyro para os angulos certos
GYRO_PORT = Port.S4
GYRO_TOLERANCE = 1      # ERRO TOLERADO (º)

# ---------- GRID ----------
GRID_SIZE = 6
START_POS = (1, 1)
START_HEADING = "SOUTH"  # DIREÇÃO DO ROBO EM (1,1)
MAX_STEP = 2             # (EXPERIMENTAR DPS com 0 e 1)

# ---------- AJUSTE FINO DAS VIRAGENS ----------
LEFT_TURN_TRIM = 2      # graus a menos na viragem à esquerda (aumentar se ainda passar)
RIGHT_TURN_TRIM = 0     # graus a menos na viragem à direita