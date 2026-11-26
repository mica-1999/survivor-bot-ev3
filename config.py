from pybricks.parameters import Port, Direction, Color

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
TURN_RATE = 40          # º/s
TURN_ACCEL = 80        # º/s²

# =====================================================================
# GYRO (correção das viragens)
# =====================================================================
USE_GYRO = True
GYRO_PORT = Port.S4
GYRO_TOLERANCE = 1          # ERRO TOLERADO (º)
GYRO_MAX_CORRECTIONS = 1    # Nº CORREÇÕES
LEFT_TURN_TRIM = -2     # GRAUS A MENOS (VIRA ESQUERDA)
RIGHT_TURN_TRIM = -2       # GRAUS A MENOS (VIRA DIREITA)

# =====================================================================
# SENSOR DE COR (alinhar linhas pretas + ver peças/bala no chão)
# =====================================================================
USE_COLOR_ALIGN = False
COLOR_PORT = Port.S1
COLOR_SENSOR_OFFSET = 95    # DISTANCIA RODA-COLORSENSOR
BLACK_THRESHOLD = 50        # REFLEXÃO = LINHA PRETA (CALIBRAR DEPOIS)
SEARCH_SPEED = 80           # VELOCIDADE PROCURA LINHA
LINE_PAUSE = 1000           # PARAGEM NA LINHA PRETA (MS)

USE_COLOR_ITEMS = True      # LÊ O CHÃO EM CADA CASA (PEÇAS / BALA)
PART_COLOR = Color.RED      # CARTOLINA VERMELHA = PEÇA
BULLET_COLOR = Color.BLUE   # CARTOLINA AZUL = BALA
COLOR_SAMPLES = 5           # LEITURAS POR CASA
COLOR_MIN_VOTES = 3         # A COR TEM DE APARECER EM 3 DAS 5
COLOR_SAMPLE_MS = 30        # ESPERA ENTRE LEITURAS (MS)

# =====================================================================
# ULTRASSÓNICO (CHEIRO: VOLTA DE 360º À PROCURA DE ZOMBIES)
# =====================================================================
USE_ULTRA = True
ULTRA_PORT = Port.S3
ULTRA_OFFSET = 175          # CENTRO DO ROBÔ -> FACE DO SENSOR + METADE DO ZOMBIE (MM)
SCAN_RATE = 45              # VELOCIDADE DA VOLTA (º/s)
SCAN_POLL_MS = 30           # ESPERA ENTRE LEITURAS NA VOLTA (MS)
SCAN_MAX_MM = 700           # IGNORA TUDO MAIS LONGE QUE ISTO
SCAN_WINDOW = 15            # ACEITA ±15º À VOLTA DE CADA UMA DAS 8 DIREÇÕES
SCAN_TOL = 70               # ACEITA ±70 MM À VOLTA DA DISTÂNCIA ESPERADA DE CADA CASA
SCAN_MIN_HITS = 4           # LEITURAS NECESSÁRIAS PARA DIZER "HÁ ZOMBIE NESTA CASA"
SCAN_DEBUG = False           # MOSTRA TODAS AS LEITURAS NO PC (PARA CALIBRAR)
SCAN_TEST_POS = (3, 3)      # ONDE O TESTE DO CHEIRO (LEFT) FINGE QUE O ROBÔ ESTÁ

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

# ANIMAÇÃO DE APANHAR (USA O MOTOR DA NAVALHA, DEVAGAR)
PICKUP_ANGLE = 75           # SOBE (POSITIVO = PARA CIMA NESTE ROBÔ) E VOLTA
PICKUP_SPEED = 300          # DEVAGAR (DIFERENTE DO ATAQUE)

# =====================================================================
# GRELHA
# =====================================================================
GRID_SIZE = 6
START_POS = (1, 1)
START_HEADING = "SOUTH"     # SENTIDO ROBÔ INICIALMENTE
MAX_STEP = 2                # MÁX CASAS / MOVIMENTO
LIVE_UPDATE = True          # ATUALIZA CASAS NO ECRÃ (E LÊ O CHÃO DA CASA DO MEIO)
TURN_DELAY = 5000           # ESPERA ENTRE TURNOS PARA MEXER OS ZOMBIES (MS)

# =====================================================================
# JOGO (O ROBÔ SÓ SABE ISTO NO INÍCIO)
# =====================================================================
BIKE_POS = (6, 6)
NUM_PARTS = 2                       # Nº PEÇAS PARA CONSERTAR A MOTA
GAME_MAX_TURNS = 60                 # LIMITE DE TURNOS DA DEMO
ZOMBIE_PART_ASK_MS = 3000           # DEPOIS DE ATACAR: TEMPO PARA CARREGAR UP SE O ZOMBIE TINHA PEÇA