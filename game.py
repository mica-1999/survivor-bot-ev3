# =====================================================================
# SURVIVOR-BOT - LÓGICA DO JOGO
# =====================================================================

# DIREÇÕES NA GRELHA PARA O ZOMBIE
N = (-1, 0)     # ↑
E = (0, 1)      # →
S = (1, 0)      # ↓
W = (0, -1)     # ←

CLOCKWISE = [N, E, S, W]        # ZOMBIE COMEÇA DIREÇÃO ALEATORIA, SE NESSA DIREÇÃO TÁ BLOQUEADO ELE SEGUE ESTA ORDEM
ALARM_PRIORITY = [W, N, E, S]   # COM ALARME: SE VÁRIAS DIREÇÕES APROXIMAM DO SB, ESCOLHE A 1ª NESTA ORDEM (← ↑ → ↓)

class Game:
    # -----------------------------------------------------------------
    # CRIAR O JOGO
    # -----------------------------------------------------------------
    def __init__(self, rng, grid_size=6, sb_pos=(1, 1), bike_pos=(6, 6),
                 zombie_pos=((1, 6), (6, 1)), num_parts=2,
                 fixed_parts=None, fixed_bullet=None):
        self.rng = rng                  # MÓDULO random (urandom NO EV3)
        self.size = grid_size
        self.sb = sb_pos    
        self.bike = bike_pos

        # LISTA DE ZOMBIES: CADA UM GUARDA {POSIÇÃO, TURNOS ATORDOADO E PEÇA QUE TRAZ}
        self.zombies = [{"pos": z, "stun": 0, "part": None} for z in zombie_pos]

        # POSIÇÕES FIXAS (VEM DO CONFIG, RANDOM_ITEMS = False) - ALTERAR NO CONFIG SE O PROF PEDIR (COORDENADAS PEÇAS DIFERENTES)
        if fixed_parts is not None:
            self.parts = list(fixed_parts)
            self.bullet = fixed_bullet
        else:
            # CASAS OCUPADAS (ONDE NÃO PODEM CAIR PEÇAS NEM A BALA): INÍCIO DO SB, MOTA E ZOMBIES
            taken = {sb_pos, bike_pos}
            for z in zombie_pos:
                taken.add(z)

            # LANÇA 2 DADOS (LINHA, COLUNA) PARA CADA PEÇA E PARA A BALA; SE A CASA ESTIVER OCUPADA, LANÇA OUTRA VEZ
            self.parts = []                     
            while len(self.parts) < num_parts:
                p = self.roll_dice()
                if p not in taken:
                    self.parts.append(p)
                    taken.add(p)
            self.bullet = self.roll_dice()
            while self.bullet in taken:
                self.bullet = self.roll_dice()

        # ESTADOS DO JOGO
        self.alarm = False              # LIGA QUANDO O SB PEGA NUMA PEÇA
        self.turn = 0
        self.lost = False
        self.won = False

        # INVENTÁRIO DO SB E DA MOTA
        self.num_parts = len(self.parts)    # PEÇAS PRECISAS PARA CONSERTAR A MOTA
        self.sb_parts = 0                   # PEÇAS QUE O SB TRAZ
        self.bike_parts = 0                 # PEÇAS JÁ ENTREGUES NA MOTA
        self.has_bullet = False             # PISTOLA CARREGADA?

    # -----------------------------------------------------------------
    # AJUDAS
    # -----------------------------------------------------------------

    # LANÇA 2 DADOS -> (LINHA, COLUNA)
    def roll_dice(self):
        return (self.rng.randint(1, self.size), self.rng.randint(1, self.size))

    # VERIFICA SE A CASA ESTÁ DENTRO DA GRELHA (1 = DENTRO, 0 = FORA). USADO ANTES DE UM ZOMBIE SE MOVER
    def inside(self, pos):
        return 1 <= pos[0] <= self.size and 1 <= pos[1] <= self.size

    # DIZ SE HÁ UM ZOMBIE NUMA CASA (DEVOLVE ESSE ZOMBIE OU None). EX.: ANTES DE MOVER, VER SE A CASA DE DESTINO ESTÁ OCUPADA
    def zombie_at(self, pos):
        for z in self.zombies:
            if z["pos"] == pos:
                return z
        return None

    # O ZOMBIE PODE IR PARA ESTA CASA? SÓ SE ESTIVER DENTRO DA GRELHA E SEM OUTRO ZOMBIE
    def free_for_zombie(self, pos):
        return self.inside(pos) and self.zombie_at(pos) is None

    @staticmethod
    def add(pos, d):
        return (pos[0] + d[0], pos[1] + d[1])

    @staticmethod
    def dist(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    # -----------------------------------------------------------------
    # AÇÕES DO SB (PEÇAS, BALA, MOTA)
    # -----------------------------------------------------------------
    # HÁ UMA PEÇA NO CHÃO NA CASA DO SB?
    def part_here(self):
        return self.sb in self.parts

    # PEGA NA PEÇA DA CASA ATUAL -> LIGA O ALARME
    def pick_part(self):
        if not self.part_here():
            return False
        self.parts.remove(self.sb)
        self.sb_parts += 1
        self.alarm = True
        return True

    # LARGA UMA PEÇA NO CHÃO -> DESLIGA O ALARME (SE NÃO TROUXER MAIS NENHUMA)
    def drop_part(self):
        if self.sb_parts == 0:
            return False
        self.sb_parts -= 1
        self.parts.append(self.sb)
        self.alarm = self.sb_parts > 0
        return True

    # DEPOIS DO MOVIMENTO DO SB: VÊ O QUE HÁ NA CASA ONDE CHEGOU
    def sb_arrived(self, take_part=True, take_bullet=True):
        # ENTROU NA CASA DE UM ZOMBIE: APANHADO
        if self.zombie_at(self.sb) is not None:
            self.lost = True
            return
        # BALA: SÓ O SB A APANHA (OS ZOMBIES IGNORAM)
        if take_bullet and self.bullet is not None and self.sb == self.bullet:
            self.bullet = None
            self.has_bullet = True
        # PEÇA: LEVA OU IGNORA (FASE 1 LEVA SEMPRE)
        if take_part:
            self.pick_part()
        # NA MOTA: ENTREGA AS PEÇAS -> DESLIGA O ALARME
        if self.sb == self.bike and self.sb_parts > 0:
            self.bike_parts += self.sb_parts
            self.sb_parts = 0
            self.alarm = False
            if self.bike_parts >= self.num_parts:
                self.won = True             # MOTA CONSERTADA: GANHOU

    # -----------------------------------------------------------------
    # ATAQUES DO SB (SÓ A ZOMBIES NUMA CASA AO LADO: ↑ → ↓ ←)
    # -----------------------------------------------------------------
    # ZOMBIES AO LADO DO SB
    def adjacent_zombies(self):
        return [z for z in self.zombies if self.dist(z["pos"], self.sb) == 1]

    # SE O ZOMBIE TRAZ UMA PEÇA, PASSA PARA O SB -> LIGA O ALARME
    def take_zombie_part(self, z):
        if z["part"] is not None:
            z["part"] = None
            self.sb_parts += 1
            self.alarm = True

    # NAVALHA: ATORDOA 2 TURNOS (SE JÁ ESTIVER ATORDOADO, VOLTA A 2)
    def machete(self, z):
        if self.dist(z["pos"], self.sb) != 1:
            return False
        z["stun"] = 2
        self.take_zombie_part(z)
        return True

    # PISTOLA: MATA O ZOMBIE (SÓ COM BALA, GASTA-A)
    def pistol(self, z):
        if not self.has_bullet or self.dist(z["pos"], self.sb) != 1:
            return False
        self.has_bullet = False
        self.take_zombie_part(z)
        self.zombies.remove(z)          # SAI DO JOGO
        return True

    # -----------------------------------------------------------------
    # MOVIMENTO DE UM ZOMBIE
    # -----------------------------------------------------------------
    # SEM ALARME: DEVOLVE A CASA DESTINO (ALEATÓRIA; BLOQUEADA = PRÓXIMA NO SENTIDO HORÁRIO)
    def random_move(self, z):
        start = self.rng.randint(0, 3)
        for i in range(4):
            d = CLOCKWISE[(start + i) % 4]
            target = self.add(z["pos"], d)
            if self.free_for_zombie(target):
                return target
        return z["pos"]                         # NENHUMA POSSÍVEL: FICA QUIETO

    # COM ALARME: APROXIMA-SE DO SB, PRIORIDADE ← ↑ → ↓
    def alarm_move(self, z):
        here = self.dist(z["pos"], self.sb)
        for d in ALARM_PRIORITY:
            target = self.add(z["pos"], d)
            if self.free_for_zombie(target) and self.dist(target, self.sb) < here:
                return target
        return self.random_move(z)              # NÃO CONSEGUE APROXIMAR-SE: REGRA NORMAL

    # -----------------------------------------------------------------
    # TURNO DOS ZOMBIES
    # -----------------------------------------------------------------
    def zombies_turn(self):
        for z in self.zombies:
            # ATORDOADO: NÃO SE MEXE, DESCONTA UM TURNO
            if z["stun"] > 0:
                z["stun"] -= 1
                continue

            # MOVE O ZOMBIE (COM ALARME VAI ATRÁS DO SB, SENÃO ALEATÓRIO)
            z["pos"] = self.alarm_move(z) if self.alarm else self.random_move(z)

            # APANHOU O SB?
            if z["pos"] == self.sb:
                self.lost = True

            # PEÇA NO CHÃO? FICA COM ELA (SÓ CONSEGUE LEVAR UMA)
            if z["pos"] in self.parts and z["part"] is None:
                self.parts.remove(z["pos"])
                z["part"] = z["pos"]
        self.turn += 1
