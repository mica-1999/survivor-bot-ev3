from pybricks.parameters import Port, Direction

# ---------- MOTORES ----------
LEFT_MOTOR_PORT = Port.B
RIGHT_MOTOR_PORT = Port.C

# MUDAR SE MOVIMENTO AO CONTRARIO PARA CLOCKWISE
MOTOR_DIRECTION = Direction.CLOCKWISE

# ---------- MEDIDAS EM (mm) ----------
WHEEL_DIAMETER = 70     # O NORMAL
AXLE_TRACK = 90        # DISTANCIA ENTRE RODAS
SQUARE_SIZE = 250       # TAMANHO DO QUADRADO (MM)

# ---------- VELOCIDADES (EXPERIMENTAR VALORES) ----------
STRAIGHT_SPEED = 150    # mm/s
STRAIGHT_ACCEL = 300    # mm/s^2
TURN_RATE = 60          # º/s
TURN_ACCEL = 120        # º/s^2

# ----------- GYRO (EXPERIMENTAR VALORES) --------------
USE_GYRO = True      
GYRO_PORT = Port.S4
GYRO_TOLERANCE = 1      # ERRO TOLERADO (º)

# ---------- GRID ----------
GRID_SIZE = 6
START_POS = (1, 1)
START_HEADING = "SOUTH"  # DIREÇÃO DO ROBO EM (1,1)
MAX_STEP = 2             # (EXPERIMENTAR DPS com 0 e 1)

# ---------- CORREÇÕES  ----------
GYRO_MAX_CORRECTIONS = 1    # nº de correções depois de virar

# ---------- AJUSTE FINO DAS VIRAGENS ----------
LEFT_TURN_TRIM = -1      # graus a menos na viragem à esquerda
RIGHT_TURN_TRIM = -1    # graus a menos na viragem à direita

# ---------- NAVALHA (motor médio) ----------
USE_MACHETE = True
MACHETE_PORT = Port.D          # entrada do motor médio
MACHETE_DIRECTION = Direction.CLOCKWISE   # trocar se a navalha subir em vez de descer
MACHETE_SPEED = 1200             # º/s - velocidade do golpe
MACHETE_ANGLE = 90              # º que o motor roda para baixo (ajustar ao braço)
MACHETE_HITS = 3               # nº de golpes por ataque

# ---------- POSIÇÕES ----------
LIVE_UPDATE = True       # True = anda casa a casa e atualiza o ecrã; False = anda tudo de uma vez
BIKE_POS = (6, 6)        # posição da mota (desenhada no ecrã)
ZOMBIE_POS = [(1, 6), (6, 1)]     # posições iniciais dos zombies (enunciado)
NUM_PARTS = 2                     # peças da mota
RANDOM_ITEMS = True               # True = peças/bala aleatórias (dados); False = usar as fixas
FIXED_PARTS = [(3, 4), (5, 2)]    # usadas se RANDOM_ITEMS = False
FIXED_BULLET = (2, 5)