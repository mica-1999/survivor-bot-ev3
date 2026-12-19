# =====================================================================
# SURVIVOR-BOT - CÉREBRO (O QUE O ROBÔ SABE DO TABULEIRO)
# SÓ SABE ONDE ESTÁ E ONDE ESTÁ A MOTA. O RESTO DESCOBRE COM OS SENSORES:
#   SENSOR DE COR  -> PEÇA (VERDE) / BALA (AZUL) NA CASA ONDE ESTÁ E NAS DO LADO
#   ULTRASSÓNICO   -> ZOMBIES À VOLTA (VOLTA DE 360º = CHEIRO)
# =====================================================================
import math

# 8 DIREÇÕES DO CHEIRO A CADA 45º (↑ ↗ → ↘ ↓ ↙ ← ↖): ÂNGULO -> CASA RETA OU DIAGONAL
DIRS8 = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]

class Brain:
    # -----------------------------------------------------------------
    # INÍCIO: NÃO SABE NADA ALÉM DA SUA CASA E DA MOTA
    # -----------------------------------------------------------------
    def __init__(self, grid_size=6, bike=(6, 6), num_parts=2, rng=None, always_pick_up_parts=True):
        self.size = grid_size

        # EXPLORAÇÃO: NO INÍCIO SORTEIA SE VARRE O TABULEIRO "POR LINHAS" OU "POR COLUNAS"
        # E DEPOIS MANTÉM (À SORTE A CADA CASA DEIXA BURACOS PARA TRÁS E PERDE MAIS JOGOS)
        self.rows_first = True if rng is None else rng.randint(0, 1) == 1
        self.explore_far = True         # True = EXPLORA 2 CASAS POR TURNO (RETO OU L)
        self.scan_stale = False         # True = A INFO DOS ZOMBIES É DO TURNO ANTERIOR
        self.bike = bike
        self.num_parts = num_parts
        self.always_pick_up_parts = always_pick_up_parts

        # MAPA QUE ELE VAI CONSTRUINDO
        self.visited = set()            # CASAS ONDE O SENSOR DE COR JÁ OLHOU
        self.parts_seen = set()         # PEÇAS VISTAS QUE FICARAM NO CHÃO
        self.bullet_seen = None         # BALA VISTA SEM PARAR -> VOLTA PARA A APANHAR (DEPOIS DAS PEÇAS)
        self.zombies = set()            # ZOMBIES DA ÚLTIMA VOLTA DE 360º (+ ATORDOADOS)
        self.stunned = {}               # CASA -> TURNOS QUE AINDA FICA ATORDOADO
        self.renewed_stuns = set()      # ATORDOAMENTOS JÁ PROLONGADOS UMA VEZ
        self.just_recovered = set()     # ZOMBIES QUE COMPLETARAM OS DOIS TURNOS NA ÚLTIMA VEZ DOS ZOMBIES
        self.smell = (0, 0)             # CHEIRO DO ENUNCIADO: (ZOMBIES A 1 CASA, A 2 CASAS) -> SÓ PARA MOSTRAR NO OUTPUT

        # INVENTÁRIO E ESTADO
        self.sb_parts = 0               # PEÇAS QUE TRAZ
        self.bike_parts = 0             # PEÇAS JÁ ENTREGUES NA MOTA
        self.has_bullet = False
        self.alarm = False              # LIGADO = OS ZOMBIES VÃO ATRÁS DELE
        self.turn = 0
        self.won = False
        self.lost = False

    # -----------------------------------------------------------------
    # AJUDAS
    # -----------------------------------------------------------------
    def inside(self, pos):
        return 1 <= pos[0] <= self.size and 1 <= pos[1] <= self.size

    @staticmethod
    def dist(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    # CASA MAIS PERTO DA LISTA. EMPATE: DESEMPATA POR LINHAS OU COLUNAS (SORTEADO NO INÍCIO)
    def closest(self, pos, squares):
        best = None
        for sq in squares:
            if best is None:
                best = sq
                continue
            d, bd = self.dist(pos, sq), self.dist(pos, best)
            if d < bd:
                best = sq
            elif d == bd:
                key = sq if self.rows_first else (sq[1], sq[0])
                bkey = best if self.rows_first else (best[1], best[0])
                if key < bkey:
                    best = sq
        return best

    # -----------------------------------------------------------------
    # SENSOR DE COR: O QUE ESTÁ NO CHÃO DESTA CASA
    # obj = "part" / "bullet" / None ; stop = True SE O MOVIMENTO ACABOU AQUI
    # SÓ APANHA NA CASA ONDE PÁRA (NA CASA DO MEIO SÓ FICA A SABER)
    # DEVOLVE "PECA" / "BALA" SE APANHOU ALGO, OU "PECA_IGNORADA" SE A DEIXOU NO CHÃO
    # -----------------------------------------------------------------
    def see_floor(self, pos, obj, stop):
        self.visited.add(pos)
        if stop:
            # Uma leitura no destino confirma ou corrige o que foi visto de passagem.
            self.parts_seen.discard(pos)
            if self.bullet_seen == pos:
                self.bullet_seen = None
        if obj == "part":
            if stop and self.should_pick_up_part(pos):
                self.sb_parts += 1
                self.alarm = True               # PEGOU NUMA PEÇA -> ALARME
                return "PECA"
            self.parts_seen.add(pos)
            return "PECA_IGNORADA" if stop else None
        if obj == "bullet":
            if stop and not self.has_bullet:
                self.has_bullet = True
                self.bullet_seen = None
                return "BALA"
            if not self.has_bullet:
                self.bullet_seen = pos
            return None

    def should_pick_up_part(self, pos):
        if self.always_pick_up_parts or self.alarm or pos == self.bike:
            return True
        # Com o alarme desligado, evita atrair dois zombies de uma vez.
        # Se a leitura é do turno anterior, cada um já pode ter avançado uma casa.
        reach = 2 if self.scan_stale else 1
        threats = sum(1 for z in self.zombies if z not in self.stunned and self.dist(pos, z) <= reach)
        return threats < 2

    # NA MOTA COM PEÇAS: ENTREGA -> DESLIGA O ALARME. DEVOLVE QUANTAS ENTREGOU
    def at_bike(self, pos):
        if pos != self.bike or self.sb_parts == 0:
            return 0
        n = self.sb_parts
        self.bike_parts += n
        self.sb_parts = 0
        self.alarm = False
        if self.bike_parts >= self.num_parts:
            self.won = True                     # MOTA CONSERTADA
        return n

    # -----------------------------------------------------------------
    # CHEIRO: TRADUZ AS LEITURAS DA VOLTA DE 360º EM CASAS COM ZOMBIES
    # CADA LEITURA (ÂNGULO, DISTÂNCIA) -> DIREÇÃO (8) + Nº DE CASAS (1, 2 OU DIAGONAL) -> 1 VOTO NESSA CASA
    # IGNORA LEITURAS FORA DAS 8 DIREÇÕES, À DISTÂNCIA ERRADA OU FORA DO TABULEIRO
    # SÓ É ZOMBIE SE A CASA TIVER >= min_hits VOTOS (1 OU 2 = ECO/RUÍDO)
    # -----------------------------------------------------------------
    def zombies_from_scan(self, pos, heading_deg, readings, square=250, offset=100,
                          window=15, tol=70, min_hits=2):
        hits = {}
        for angle, d in readings:
            world = (heading_deg + angle) % 360
            k = int(math.floor(world / 45.0 + 0.5)) % 8
            off = (world - k * 45 + 180) % 360 - 180
            if abs(off) > window:
                continue                        # ENTRE DUAS DIREÇÕES: IGNORA
            real = d + offset                   # DISTÂNCIA DESDE O CENTRO DO ROBÔ
            dr, dc = DIRS8[k]
            if k % 2 == 0:                      # RETO
                if abs(real - square) <= tol:
                    steps = 1
                elif abs(real - 2 * square) <= tol:
                    steps = 2
                else:
                    continue
                dr, dc = dr * steps, dc * steps
            elif abs(real - square * 1.414) > tol:
                continue                        # DIAGONAL À DISTÂNCIA ERRADA
            sq = (pos[0] + dr, pos[1] + dc)
            if not self.inside(sq):
                continue                        # FORA DO TABULEIRO (PESSOAS, PAREDES...)
            hits[sq] = hits.get(sq, 0) + 1
        return set(sq for sq in hits if hits[sq] >= min_hits)

    # GUARDA O RESULTADO DA VOLTA (OS ZOMBIES MEXEM-SE, POR ISSO SUBSTITUI O ANTERIOR)
    def set_scan(self, pos, found):
        self.zombies = set(found)
        for sq in self.stunned:                 # ATORDOADOS NÃO SE MEXEM: CONTINUAM LÁ
            self.zombies.add(sq)
        near1 = 0
        near2 = 0
        for z in self.zombies:
            if self.dist(z, pos) == 1:
                near1 += 1
            elif self.dist(z, pos) == 2:
                near2 += 1
        self.smell = (near1, near2)

    # CASAS ONDE NÃO PODE ENTRAR. SE A VOLTA DE 360º FOI NO TURNO ANTERIOR (OS ZOMBIES JÁ SE
    # MEXERAM 1 CASA), EVITA TAMBÉM AS CASAS À VOLTA DELES
    def blocked(self):
        if not self.scan_stale:
            return self.zombies
        out = set(self.zombies)
        for z in self.zombies:
            if z in self.stunned:
                continue                        # ATORDOADO: NÃO SE MEXEU
            for d in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                out.add((z[0] + d[0], z[1] + d[1]))
        return out

    # -----------------------------------------------------------------
    # ATAQUES
    # -----------------------------------------------------------------

    # SE AINDA PUDER FUGIR, EVITA PRENDER O MESMO ZOMBIE NA CASA QUE QUER OCUPAR.
    def should_evade_recovered(self, pos):
        return not self.has_bullet and any(
            z in self.zombies and self.dist(z, pos) == 1 for z in self.just_recovered)

    def attack_targets(self, pos):
        awake = [z for z in self.zombies if z not in self.stunned]
        targets = [z for z in awake if self.dist(z, pos) == 1]
        if self.has_bullet:
            return targets
        if targets:
            targets.sort(key=lambda z: z not in self.just_recovered)
            return targets

        # RENOVA SÓ SE OUTRO ZOMBIE PUDER CHEGAR AO LADO NO PRÓXIMO TURNO.
        # DEIXA O ZOMBIE DA MOTA ACORDAR PARA PODER SAIR DE LÁ.
        if not any(self.dist(z, pos) == 2 for z in awake):
            return []
        return [z for z, turns in self.stunned.items()
                if turns == 1 and self.dist(z, pos) == 1
                and z != self.bike and z not in self.renewed_stuns]

    # NAVALHA: ATORDOADO 2 TURNOS (SE JÁ ESTAVA, VOLTA A 2)
    def stun(self, z):
        if z in self.stunned:
            self.renewed_stuns.add(z)
        self.stunned[z] = 2

    # PISTOLA: MATA (GASTA A BALA)
    def kill(self, z):
        self.has_bullet = False
        self.zombies.discard(z)
        self.renewed_stuns.discard(z)
        self.just_recovered.discard(z)
        self.stunned.pop(z, None)       # SE ESTAVA ATORDOADO, SAI TAMBÉM

    # O ZOMBIE ATACADO TINHA UMA PEÇA -> PASSA PARA O SB (ALARME LIGA)
    def take_part_from_zombie(self, z):
        self.sb_parts += 1
        self.alarm = True
        self.parts_seen.discard(z)      # A PEÇA QUE TINHA VISTO NESTA CASA ERA ESTA

    # FIM DO TURNO (DEPOIS DOS ZOMBIES): DESCONTA O ATORDOAMENTO
    def end_turn(self):
        self.turn += 1
        self.just_recovered.clear()
        for z in list(self.stunned.keys()):
            self.stunned[z] -= 1
            if self.stunned[z] <= 0:
                del self.stunned[z]
                self.renewed_stuns.discard(z)
                self.just_recovered.add(z)

    # EXPLORAR 2 CASAS NUM TURNO (RETO OU L), SEM ZOMBIES NO CAMINHO
    # best = O CAMINHO TAMBÉM PASSA POR CASA NOVA (DESCOBRE 2) | ok = SÓ O DESTINO É NOVO (DESCOBRE 1)
    # DEVOLVE best SE HOUVER, SENÃO ok, SENÃO [] (AÍ VAI À CASA DESCONHECIDA MAIS PERTO)
    def two_step_targets(self, pos, unknown):
        blk = self.blocked()                                  # CASAS PROIBIDAS (UMA VEZ SÓ)
        best = []                                             # DESCOBRE 2 CASAS NOVAS
        ok = []                                               # DESCOBRE 1 CASA NOVA
        for end in unknown:
            dr, dc = end[0] - pos[0], end[1] - pos[1]
            if abs(dr) + abs(dc) != 2:
                continue
            if abs(dr) == 2 or abs(dc) == 2:                  # RETO: 1 CASA DO MEIO
                mids = [(pos[0] + dr // 2, pos[1] + dc // 2)]
            else:                                             # L: 2 ESQUINAS POSSÍVEIS
                mids = [(pos[0] + dr, pos[1]), (pos[0], pos[1] + dc)]
            free = [m for m in mids if m not in blk]
            if not free:
                continue
            ok.append(end)
            if any(m not in self.visited for m in free):
                best.append(end)
        return best if best else ok

    # -----------------------------------------------------------------
    # PARA ONDE IR (FASE 1: REGRAS SIMPLES, SÓ COM O QUE ELE SABE)
    # 1) JÁ TEM AS PEÇAS QUE FALTAM -> MOTA
    # 2) VIU UMA PEÇA NO CHÃO -> VAI BUSCÁ-LA
    # 3) VIU A BALA -> VAI BUSCÁ-LA
    # 4) EXPLORA A CASA DESCONHECIDA MAIS PERTO (SEM ZOMBIE)
    # 5) TABULEIRO TODO VISTO: TRAZ PEÇA -> MOTA; SENÃO VAI AO ZOMBIE ACORDADO MAIS PERTO
    #    (UM ZOMBIE PODE TER APANHADO A PEÇA)
    # -----------------------------------------------------------------
    def next_target(self, pos):
        if self.sb_parts > 0 and self.sb_parts + self.bike_parts >= self.num_parts:
            return self.bike
        parts = [p for p in self.parts_seen if p not in self.stunned and self.should_pick_up_part(p)]
        if parts:
            return self.closest(pos, parts)
        if self.bullet_seen is not None and not self.has_bullet and self.bullet_seen not in self.zombies:
            return self.bullet_seen                 # ZOMBIE EM CIMA DA BALA: ESPERA QUE SAIA
        blk = self.blocked()                    # CASAS PROIBIDAS (UMA VEZ SÓ)
        unknown = []
        for r in range(1, self.size + 1):
            for c in range(1, self.size + 1):
                sq = (r, c)
                if sq not in self.visited and sq not in blk and sq != pos:
                    unknown.append(sq)
        if unknown:
            if self.explore_far:
                # EXPLORA 2 CASAS POR TURNO (RETO OU L), DE PREFERÊNCIA POR CIMA DE CASAS NOVAS
                far = self.two_step_targets(pos, unknown)
                if far:
                    return self.closest(pos, far)
            return self.closest(pos, unknown)
        if self.sb_parts > 0:
            return self.bike
        awake = [z for z in self.zombies if z not in self.stunned]   # ATORDOADOS: JÁ OS ATACOU, NÃO TINHAM PEÇA
        if awake:
            return self.closest(pos, awake)
        # NADA PARA FAZER: ESQUECE O QUE VIU E VOLTA A EXPLORAR (PEÇAS PODEM TER MUDADO DE SÍTIO)
        self.visited = set([pos])
        return self.bike
