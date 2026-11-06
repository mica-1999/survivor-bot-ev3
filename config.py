from pybricks.parameters import Port, Direction

# ---------- MOTORES ----------
LEFT_MOTOR_PORT = Port.B
RIGHT_MOTOR_PORT = Port.C

# MUDAR SE MOVIMENTO AO CONTRARIO PARA CLOCKWISE
MOTOR_DIRECTION = Direction.COUNTERCLOCKWISE

# ---------- MEDIDAS EM (mm) ----------
WHEEL_DIAMETER = 56     # O NORMAL É 56 (MEDIR)
AXLE_TRACK = 114        # DISTANCIA ENTRE RODAS
SQUARE_SIZE = 200       # TAMANHO DO QUADRADO (MM) (MEDIR O TAMANHO DOS QUADRADOS)

# ---------- VELOCIDADES (EXPERIMENTAR VALORES) ----------
STRAIGHT_SPEED = 150    # mm/s
STRAIGHT_ACCEL = 300    # mm/s^2
TURN_RATE = 90          # º/s
TURN_ACCEL = 180        # º/s^2

# ----------- GYRO (EXPERIMENTAR VALORES) --------------
USE_GYRO = False        # (TRUE) se tiver sensor gyro para os angulos certos
GYRO_PORT = Port.S2
GYRO_TOLERANCE = 1      # ERRO TOLERADO (º)

# ---------- GRID ----------
GRID_SIZE = 6
START_POS = (1, 1)
START_HEADING = "SOUTH"  # DIREÇÃO DO ROBO EM (1,1)
MAX_STEP = 2             # (EXPERIMENTAR DPS com 0 e 1)