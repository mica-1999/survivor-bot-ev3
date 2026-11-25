from pybricks.parameters import Port, Direction

# =====================================================================
# MOTORES DAS RODAS
# =====================================================================
LEFT_MOTOR_PORT = Port.B
RIGHT_MOTOR_PORT = Port.C
MOTOR_DIRECTION = Direction.CLOCKWISE

# =====================================================================
# MEDIDAS (mm)
# =====================================================================
WHEEL_DIAMETER = 70     # DIÂMETRO DA RODA
AXLE_TRACK = 90         # DISTANCIA ENTRE RODAS
SQUARE_SIZE = 250       # TAMANHO DO QUADRADO (MM)

# =====================================================================
# VELOCIDADES
# =====================================================================
STRAIGHT_SPEED = 150    # mm/s
STRAIGHT_ACCEL = 300    # mm/s²
TURN_RATE = 60          # º/s
TURN_ACCEL = 120        # º/s²

# =====================================================================
# GYRO (correção das viragens)
# =====================================================================
USE_GYRO = True      
GYRO_PORT = Port.S4
GYRO_TOLERANCE = 1          # ERRO TOLERADO (º)
GYRO_MAX_CORRECTIONS = 1    # Nº CORREÇÕES
LEFT_TURN_TRIM = -1         # GRAUS A MENOS (VIRA ESQUERDA)
RIGHT_TURN_TRIM = -1        # GRAUS A MENOS (VIRA DIREITA)

# =====================================================================
# SENSOR DE COR (alinhar linhas pretas)
# =====================================================================
USE_COLOR_ALIGN = False
COLOR_PORT = Port.S1
COLOR_SENSOR_OFFSET = 95    # DISTANCIA RODA-COLORSENSOR
BLACK_THRESHOLD = 20        # REFLEXÃO = LINHA PRETA (CALIBRAR DEPOIS)
SEARCH_SPEED = 80           # VELOCIDADE PROCURA LINHA

# =====================================================================
# NAVALHA
# =====================================================================
USE_MACHETE = True
MACHETE_PORT = Port.D
MACHETE_DIRECTION = Direction.CLOCKWISE     # DIREÇÃO CIMA-BAIXO / BAIXO-CIMA
MACHETE_SPEED = 1200                        # VELOCIDADE DA NAVALHA
MACHETE_ANGLE = 90                          # AJUSTE DO BRAÇO (º)
MACHETE_HITS = 3                            # Nº DE VEZES / GOLPE
ATTACK_LUNGE = 100                          # AVANÇA ANTES DO GOLPE E VOLTA (MM)

# =====================================================================
# GRELHA
# =====================================================================
GRID_SIZE = 6
START_POS = (1, 1)
START_HEADING = "SOUTH"     # SENTIDO ROBÔ INICIALMENTE
MAX_STEP = 2                # MÁX CASAS / MOVIMENTO
LIVE_UPDATE = True          # ATUALIZA CASAS NO ECRÃ
TURN_DELAY = 3000           # ESPERA ENTRE TURNOS (MS)

# =====================================================================
# POSIÇÕES
# =====================================================================
BIKE_POS = (6, 6)                  
ZOMBIE_POS = [(1, 6), (6, 1)]       
NUM_PARTS = 2                       # Nº PEÇAS
RANDOM_ITEMS = True                 # RANDOMIZE PARTES/BALAS
FIXED_PARTS = [(3, 4), (5, 2)]      # SE NÃO USAR RANDOM USA POS FIXAS
FIXED_BULLET = (2, 5)               # BALA SE NÃO USAR RANDOM