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
SQUARE_SIZE = 242       # TAMANHO DO QUADRADO (MM)

# =====================================================================
# VELOCIDADES
# =====================================================================
STRAIGHT_SPEED = 150    # mm/s
STRAIGHT_ACCEL = 300    # mm/s²
TURN_RATE = 65          # º/s
TURN_ACCEL = 80         # º/s²

# =====================================================================
# GYRO (correção das viragens)
# =====================================================================
USE_GYRO = True
GYRO_PORT = Port.S4
GYRO_TOLERANCE = 1          # ERRO TOLERADO (º)
LEFT_TURN_TRIM = -2     # GRAUS A MENOS (VIRA ESQUERDA)
RIGHT_TURN_TRIM = -2    # GRAUS A MENOS (VIRA DIREITA)
GYRO_MAX_FIX = 45       # CORREÇÃO MÁXIMA (º): MAIS QUE ISTO = LEITURA ERRADA, NÃO CORRIGE (NUNCA DÁ VOLTAS A MAIS)

# =====================================================================
# SENSOR DE COR (PEÇAS / BALA NO CHÃO)
# =====================================================================
COLOR_PORT = Port.S1
USE_COLOR_ITEMS = True      # LÊ O CHÃO EM CADA CASA (PEÇAS / BALA)
PART_COLOR = Color.GREEN    # CARTOLINA VERDE = PEÇA
BULLET_COLOR = Color.BLUE   # CARTOLINA AZUL = BALA
COLOR_SAMPLES = 5           # LEITURAS POR CASA
COLOR_MIN_VOTES = 3         # A COR TEM DE APARECER EM 3 DAS 5
COLOR_SAMPLE_MS = 30        # ESPERA ENTRE LEITURAS (MS)

# =====================================================================
# ALINHAMENTO NO TABULEIRO
# =====================================================================
USE_GRID_LINES = False      # O MODO CONTÍNUO USA O GIRO E AS RODAS
GRID_LINE_COLORS = (Color.BLACK, Color.RED)
COLOR_SENSOR_OFFSET = 95    # MM DO EIXO DAS RODAS AO SENSOR, PARA A FRENTE
GRID_LINE_MARGIN = 35       # DESVIO MÁXIMO DO CENTRO ESPERADO DA LINHA (MM)
GRID_LINE_MIN_WIDTH = 4     # LARGURA MÍNIMA DA LINHA (MM)
GRID_LINE_MAX_WIDTH = 32    # LARGURA MÁXIMA DA LINHA (MM)
GRID_LINE_SPEED = 30        # VELOCIDADE DA PROCURA DA LINHA (MM/S)
GRID_DRIVE_SPEED = 120      # VELOCIDADE DE AVANÇO NO TABULEIRO (MM/S)
MOVE_POLL_MS = 20
MOVE_TIMEOUT_MS = 9000

# =====================================================================
# ULTRASSÓNICO (CHEIRO: 4 VIRAGENS DE 90º À PROCURA DE ZOMBIES)
# =====================================================================
USE_ULTRA = True
ULTRA_PORT = Port.S3
ULTRA_OFFSET = 114           # CENTRO DO ROBÔ -> FACE DO SENSOR + METADE DO ZOMBIE (MM)
SCAN_RATE = 45              # VELOCIDADE MÁXIMA DA VIRAGEM (º/s)
SCAN_POLL_MS = 15           # ESPERA ENTRE LEITURAS NA VIRAGEM (MS)
SCAN_SETTLE_MS = 300        # PAUSA EM CADA ALVO PARA CONFIRMAR O ÂNGULO (MS)
SCAN_MAX_MM = 700           # IGNORA TUDO MAIS LONGE QUE ISTO
SCAN_WINDOW = 15            # ACEITA ±15º À VOLTA DE CADA UMA DAS 8 DIREÇÕES
SCAN_TOL = 35               # ACEITA ±35 MM À VOLTA DA DISTÂNCIA ESPERADA DE CADA CASA
SCAN_MIN_HITS = 6           # LEITURAS NECESSÁRIAS PARA DIZER "HÁ ZOMBIE NESTA CASA"
SCAN_DEBUG = False          # MOSTRA TODAS AS LEITURAS NO PC (PARA CALIBRAR)
SCAN_TEST_POS = (3, 3)      # ONDE OS TESTES (CHEIRO / SCAN / BINÓCULOS) FINGEM QUE O ROBÔ ESTÁ

# =====================================================================
# NAVALHA
# =====================================================================
USE_MACHETE = True
MACHETE_PORT = Port.D
MACHETE_DIRECTION = Direction.CLOCKWISE     # DIREÇÃO CIMA-BAIXO / BAIXO-CIMA
MACHETE_SPEED = 1200                        # VELOCIDADE DA NAVALHA
MACHETE_ANGLE = 45                          # AJUSTE DO BRAÇO (º)
MACHETE_HITS = 3                            # Nº DE VEZES / GOLPE
ATTACK_LUNGE = 100                          # AVANÇA ANTES DO GOLPE E VOLTA (MM)

# RECONHECIMENTO (BINÓCULOS): INCLINA-SE PARA AS CASAS AO LADO E LÊ A COR
USE_PEEK = True             # False = SÓ VÊ A COR DA CASA ONDE ESTÁ
PEEK_ALL = False            # True = ESPREITA TAMBÉM CASAS JÁ VISTAS (MAIS LENTO, MOSTRA MELHOR)

# ANIMAÇÃO DE APANHAR (USA O MOTOR DA NAVALHA, DEVAGAR)
PICKUP_ANGLE = 50           # SOBE (POSITIVO = PARA CIMA NESTE ROBÔ) E VOLTA
PICKUP_SPEED = 150          # SOBE DEVAGAR
PICKUP_RETURN_SPEED = 300   # VELOCIDADE A VOLTAR À POSIÇÃO INICIAL

# =====================================================================
# SENSOR DE TOQUE
# =====================================================================
TOUCH_PORT = Port.S2        # CARREGAR = COMEÇA O JOGO / ACABA O TURNO DOS ZOMBIES

# =====================================================================
# GRELHA
# =====================================================================
GRID_SIZE = 6
START_POS = (1, 1)
START_HEADING = "SOUTH"     # SENTIDO ROBÔ INICIALMENTE
MAX_STEP = 2                # MÁX CASAS / MOVIMENTO
START_DELAY = 15000         # TEMPO DE PREPARAÇÃO INICIAL SEM SENSOR DE TOQUE (MS)

# =====================================================================
# JOGO (O ROBÔ SÓ SABE ISTO NO INÍCIO)
# =====================================================================
BIKE_POS = (6, 6)
NUM_PARTS = 2                       # Nº PEÇAS PARA CONSERTAR A MOTA
ALWAYS_PICK_UP_PARTS = True         # False permite adiar a recolha se os dois zombies puderem chegar à casa.
GAME_MAX_TURNS = 60                 # LIMITE DE TURNOS DA DEMO
