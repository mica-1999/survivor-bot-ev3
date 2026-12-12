# =====================================================================
# SURVIVOR-BOT - CÉREBRO (O QUE O ROBÔ SABE E COMO DECIDE)
# SÓ SABE ONDE ESTÁ, ONDE ESTÁ A MOTA E ONDE OS ZOMBIES COMEÇAM. O RESTO DESCOBRE COM OS SENSORES:
#   SENSOR DE COR  -> PEÇA (VERDE) / BALA (AZUL) NA CASA ONDE ESTÁ E NAS DO LADO (BINÓCULOS)
#   ULTRASSÓNICO   -> ZOMBIES À VOLTA (VOLTA DE 360º = CHEIRO, ATÉ 2 CASAS)
#
# COMO PENSA (LIGAÇÃO À MATÉRIA):
#   1) CRENÇAS: PARA CADA ZOMBIE GUARDA AS CASAS ONDE ELE *PODE* ESTAR (COMO O W? DO WUMPUS).
#      O CHEIRO ELIMINA HIPÓTESES; QUANDO OS ZOMBIES SE MEXEM AS HIPÓTESES CRESCEM
#      (CONCLUSÕES REVISÁVEIS = RACIOCÍNIO NÃO MONÓTONO / REVISÃO DE CRENÇAS).
#   2) OBJETIVOS: MOTA, PEÇAS, BALA, EXPLORAR. CADA UM TEM UM VALOR (UTILIDADE).
#   3) DECISÃO: PARA CADA MOVIMENTO POSSÍVEL (0, 1, 2 CASAS OU L) CALCULA
#      UTILIDADE = VALOR DO OBJETIVO - CUSTO DO CAMINHO (DIJKSTRA) - RISCO DE SER APANHADO
#      E ESCOLHE O MELHOR (AGENTE BASEADO EM UTILIDADE).
# =====================================================================
import math

# 8 DIREÇÕES DO CHEIRO A CADA 45º (↑ ↗ → ↘ ↓ ↙ ← ↖): ÂNGULO -> CASA RETA OU DIAGONAL
DIRS8 = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]

# 4 DIREÇÕES DE MOVIMENTO (IGUAIS ÀS DO main.py)
DIRS4 = [("NORTH", (-1, 0)), ("EAST", (0, 1)), ("SOUTH", (1, 0)), ("WEST", (0, -1))]
DELTA4 = dict(DIRS4)
# COM ALARME, OS ZOMBIES VÃO PARA O SB COM ESTA PRIORIDADE (ENUNCIADO): ←, ↑, →, ↓
CHASE_ORDER = ["WEST", "NORTH", "EAST", "SOUTH"]

# ---------------------------------------------------------------------
# PESOS DA FUNÇÃO DE UTILIDADE (AFINAR AQUI)
# ---------------------------------------------------------------------
TURN_COST = 4       # CADA TURNO GASTO
FUTURE = 1.2        # O FUTURO PESA UM POUCO MAIS (PREFERE AVANÇAR JÁ A ADIAR)
STEP_RISK = 40      # PASSAR NUMA CASA ONDE PODE HAVER UM ZOMBIE (x PROBABILIDADE)
END_RISK = 600      # ACABAR O TURNO ONDE UM ZOMBIE PODE CHEGAR NO TURNO DELES (x PROBABILIDADE)
RANDOM_HIT = 0.3    # SEM ALARME, UM ZOMBIE AO LADO ENTRA NA CASA DO SB COM ESTA PROBABILIDADE (~1/4)
DEATH = 1000        # ENTRAR NUMA CASA ONDE HÁ CERTAMENTE UM ZOMBIE
V_DELIVER = 120     # POR CADA PEÇA ENTREGUE NA MOTA
V_PART = 70         # APANHAR UMA PEÇA
V_BULLET = 30       # APANHAR A BALA (+ MAIS SE HÁ ZOMBIES PERTO)
V_EXPLORE = 8       # EXPLORAR UMA CASA DESCONHECIDA (+ O QUE CONSEGUE VER DE LÁ)
V_HUNT = 35         # IR ATACAR UM ZOMBIE QUE PODE TER UMA PEÇA
NEW_SQUARE = 3      # BÓNUS POR CADA CASA NOVA QUE O MOVIMENTO ATRAVESSA (LÊ O CHÃO)
COMMIT = 12         # BÓNUS DE MANTER A INTENÇÃO ATUAL (BDI: NEM VOLÚVEL, NEM TEIMOSO)


class Brain:
    # -----------------------------------------------------------------
    # INÍCIO: SABE A SUA CASA, A MOTA E ONDE OS ZOMBIES COMEÇAM (ENUNCIADO)
    # -----------------------------------------------------------------
    def __init__(self, grid_size=6, bike=(6, 6), num_parts=2, rng=None, always_pick_up_parts=True,
                 zombie_starts=None):
        self.size = grid_size
        self.bike = bike
        self.num_parts = num_parts
        self.rng = rng
        self.always_pick_up_parts = always_pick_up_parts
        self.cells = [(r, c) for r in range(1, grid_size + 1) for c in range(1, grid_size + 1)]

        # MAPA QUE ELE VAI CONSTRUINDO
        self.visited = set()            # CASAS ONDE O SENSOR DE COR JÁ OLHOU
        self.parts_seen = set()         # PEÇAS VISTAS QUE FICARAM NO CHÃO
        self.bullet_seen = None         # BALA VISTA (AINDA NO CHÃO)
        self.zombies = set()            # ZOMBIES DETETADOS AGORA (ÚLTIMA VOLTA + ATORDOADOS)
        self.stunned = {}               # CASA -> TURNOS QUE AINDA FICA ATORDOADO
        self.just_recovered = set()     # ZOMBIES QUE ACABARAM DE ACORDAR (A NAVALHA DÁ-LHES PRIORIDADE)
        self.smell = (0, 0)             # CHEIRO DO ENUNCIADO: (ZOMBIES A 1 CASA, A 2 CASAS)

        # CRENÇAS SOBRE CADA ZOMBIE: CASAS ONDE PODE ESTAR (W? DO WUMPUS). 1 CASA = POSIÇÃO CERTA (W!)
        if zombie_starts is None:
            zombie_starts = [(1, grid_size), (grid_size, 1)]
        self.zbel = [set([s]) for s in zombie_starts]
        self.zstun = [0 for _ in zombie_starts]     # TURNOS QUE CADA ZOMBIE AINDA FICA PARADO
        self.zdead = [False for _ in zombie_starts]

        # INVENTÁRIO E ESTADO
        self.sb_parts = 0               # PEÇAS QUE TRAZ
        self.bike_parts = 0             # PEÇAS JÁ ENTREGUES NA MOTA
        self.has_bullet = False
        self.alarm = False              # LIGADO = OS ZOMBIES VÃO ATRÁS DELE
        self.turn = 0
        self.won = False
        self.lost = False
        self.reason = ""                # PORQUE ESCOLHEU O ÚLTIMO MOVIMENTO (PARA O OUTPUT)
        self.intention = None           # OBJETIVO A QUE SE COMPROMETEU (CASA)

    # -----------------------------------------------------------------
    # AJUDAS
    # -----------------------------------------------------------------
    def inside(self, pos):
        return 1 <= pos[0] <= self.size and 1 <= pos[1] <= self.size

    @staticmethod
    def dist(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def neighbors(self, pos):
        out = []
        for _, (dr, dc) in DIRS4:
            sq = (pos[0] + dr, pos[1] + dc)
            if self.inside(sq):
                out.append(sq)
        return out

    def alive(self):
        return [k for k in range(len(self.zbel)) if not self.zdead[k]]

    # =================================================================
    # PERCEÇÕES
    # =================================================================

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
            if stop and self.parts_missing() > 0 and self.should_pick_up_part(pos):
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

    def parts_missing(self):
        return self.num_parts - self.bike_parts - self.sb_parts

    def should_pick_up_part(self, pos):
        if self.always_pick_up_parts or self.alarm or pos == self.bike:
            return True
        # Com o alarme desligado, evita atrair dois zombies de uma vez.
        threats = sum(1 for k in self.awake() if self.min_dist(k, pos) <= 2)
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

    # GUARDA O RESULTADO DA VOLTA E ATUALIZA AS CRENÇAS
    def set_scan(self, pos, found):
        self.update_beliefs(pos, found)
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

    # ZOMBIE VISTO MESMO EM FRENTE (PARA-CHOQUES / BINÓCULOS) SEM TER APARECIDO NA VOLTA
    def note_zombie(self, sq):
        self.zombies.add(sq)
        if any(sq in self.zbel[k] and len(self.zbel[k]) == 1 for k in self.alive()):
            return
        k = self.closest_zombie(sq)
        if k is not None:
            self.zbel[k] = set([sq])            # REVÊ A CRENÇA: AFINAL ESTÁ AQUI
            self.unique_positions()

    # =================================================================
    # CRENÇAS SOBRE OS ZOMBIES (WUMPUS + REVISÃO DE CRENÇAS)
    # =================================================================

    # A VOLTA DE 360º VÊ TODAS AS CASAS ATÉ 2 DE DISTÂNCIA:
    #   - CASA VISTA SEM ZOMBIE -> NENHUM ZOMBIE PODE ESTAR LÁ (ELIMINA HIPÓTESES)
    #   - CASA COM ZOMBIE       -> FICA SÓ COM AS HIPÓTESES COMPATÍVEIS
    def update_beliefs(self, pos, found):
        covered = set(sq for sq in self.cells if self.dist(sq, pos) <= 2)
        found = set(found)
        for k in self.alive():
            self.zbel[k] = (self.zbel[k] - covered) | (self.zbel[k] & found)
        # ZOMBIE ONDE NENHUMA CRENÇA O ESPERAVA -> REVÊ A CRENÇA DO ZOMBIE MAIS PROVÁVEL
        for f in found:
            if not any(f in self.zbel[k] for k in self.alive()):
                k = self.closest_zombie(f)
                if k is not None:
                    self.zbel[k] = set([f])
        # CRENÇA VAZIA (O SCAN NÃO O VIU ONDE DEVIA): PODE ESTAR EM QUALQUER CASA FORA DO ALCANCE
        for k in self.alive():
            if not self.zbel[k]:
                self.zbel[k] = set(sq for sq in self.cells if sq not in covered and sq != pos)
        self.unique_positions()

    # DOIS ZOMBIES NÃO PODEM ESTAR NA MESMA CASA: SE UM TEM POSIÇÃO CERTA, O OUTRO NÃO ESTÁ LÁ
    def unique_positions(self):
        for k in self.alive():
            if len(self.zbel[k]) != 1:
                continue
            sq = list(self.zbel[k])[0]
            for j in self.alive():
                if j == k or sq not in self.zbel[j]:
                    continue
                if len(self.zbel[j]) > 1:
                    self.zbel[j].discard(sq)
                elif j > k:
                    # OS DOIS "CERTOS" NA MESMA CASA: O SEGUNDO AFINAL NÃO SE SABE ONDE ESTÁ
                    self.zbel[j] = set(c for c in self.cells if c != sq)

    def closest_zombie(self, sq):
        best = None
        best_d = 99
        for k in self.alive():
            d = self.min_dist(k, sq)
            if d < best_d:
                best, best_d = k, d
        return best

    def min_dist(self, k, sq):
        if not self.zbel[k]:
            return 99
        return min(self.dist(c, sq) for c in self.zbel[k])

    def awake(self):
        return [k for k in self.alive() if self.zstun[k] == 0]

    # PRÓXIMA CASA DE UM ZOMBIE ATRAÍDO PELO ALARME (PRIORIDADE ←, ↑, →, ↓)
    def chase_step(self, z, target):
        for name in CHASE_ORDER:
            dr, dc = DELTA4[name]
            sq = (z[0] + dr, z[1] + dc)
            if self.inside(sq) and self.dist(sq, target) < self.dist(z, target):
                return sq
        return z

    # DEPOIS DO TURNO DOS ZOMBIES: AS HIPÓTESES CRESCEM (CADA UM ANDOU 1 CASA)
    # COM ALARME O MOVIMENTO É PREVISÍVEL: VÃO DIRETOS AO SB
    def zombies_moved(self, sb_pos):
        for k in self.alive():
            if self.zstun[k] > 0:
                continue                        # ATORDOADO: FICOU NO SÍTIO
            new = set()
            for z in self.zbel[k]:
                if self.alarm and sb_pos is not None:
                    new.add(self.chase_step(z, sb_pos))
                else:
                    for sq in self.neighbors(z):
                        new.add(sq)
            if new:
                self.zbel[k] = new

    # PROBABILIDADE DE HAVER UM ZOMBIE NESTA CASA AGORA
    def p_here(self, sq):
        p = 0.0
        for k in self.alive():
            if sq in self.zbel[k]:
                p += 1.0 / len(self.zbel[k])
        return min(p, 1.0)

    # PROBABILIDADE DE UM ZOMBIE CHEGAR A ESTA CASA NO PRÓXIMO TURNO DELES
    # (SE O SB ACABAR O TURNO AQUI). ignore = ZOMBIE QUE VAI SER ATORDOADO ANTES
    def p_reach(self, sq, ignore=None):
        p = 0.0
        for k in self.alive():
            if k == ignore:
                continue
            cells = self.zbel[k]
            if self.zstun[k] > 0:
                n = 1.0 if sq in cells else 0.0
            elif self.alarm:
                n = sum(1.0 for z in cells if self.dist(z, sq) <= 1)     # VAI DIRETO AO SB
            else:
                n = sum(1.0 if self.dist(z, sq) == 0 else RANDOM_HIT
                        for z in cells if self.dist(z, sq) <= 1)
            p += n / len(cells)
        return min(p, 1.0)

    # CASAS ONDE NÃO PODE ENTRAR: ZOMBIES DETETADOS + ZOMBIES COM POSIÇÃO CERTA
    def blocked(self):
        out = set(self.zombies)
        for k in self.alive():
            if len(self.zbel[k]) == 1:
                out.add(list(self.zbel[k])[0])
        return out

    # ZOMBIE COM POSIÇÃO CERTA, ACORDADO E AO LADO DESTA CASA (PODE SER ATACADO)
    def sure_adjacent(self, sq):
        out = []
        for k in self.awake():
            if len(self.zbel[k]) == 1 and self.dist(list(self.zbel[k])[0], sq) == 1:
                out.append(k)
        return out

    # =================================================================
    # ATAQUES
    # =================================================================

    # ZOMBIES AO LADO QUE VALE A PENA ATACAR. COM A NAVALHA, PRIMEIRO O QUE ACABOU DE ACORDAR
    def attack_targets(self, pos):
        out = []
        for z in self.blocked():                # DETETADOS + OS QUE TEM A CERTEZA ONDE ESTÃO (W!)
            if self.dist(z, pos) == 1 and self.stunned.get(z, 0) == 0:
                out.append(z)
        if not self.has_bullet:
            out.sort(key=lambda z: z not in self.just_recovered)
        return out

    # NAVALHA: ATORDOADO 2 TURNOS (SE JÁ ESTAVA, VOLTA A 2)
    def stun(self, z):
        self.stunned[z] = 2
        k = self.zombie_at(z)
        if k is not None:
            self.zbel[k] = set([z])
            self.zstun[k] = 2
            self.unique_positions()

    # PISTOLA: MATA (GASTA A BALA)
    def kill(self, z):
        self.has_bullet = False
        self.zombies.discard(z)
        self.just_recovered.discard(z)
        self.stunned.pop(z, None)       # SE ESTAVA ATORDOADO, SAI TAMBÉM
        k = self.zombie_at(z)
        if k is not None:
            self.zdead[k] = True

    def zombie_at(self, z):
        for k in self.alive():
            if self.zbel[k] == set([z]):
                return k
        return self.closest_zombie(z)

    # O ZOMBIE ATACADO TINHA UMA PEÇA -> PASSA PARA O SB (ALARME LIGA)
    def take_part_from_zombie(self, z):
        self.sb_parts += 1
        self.alarm = True
        self.parts_seen.discard(z)      # A PEÇA QUE TINHA VISTO NESTA CASA ERA ESTA

    # FIM DO TURNO (DEPOIS DOS ZOMBIES): ATUALIZA CRENÇAS E DESCONTA O ATORDOAMENTO
    def end_turn(self, sb_pos=None):
        self.turn += 1
        self.zombies_moved(sb_pos)
        for k in self.alive():
            if self.zstun[k] > 0:
                self.zstun[k] -= 1
        self.just_recovered.clear()
        for z in list(self.stunned.keys()):
            self.stunned[z] -= 1
            if self.stunned[z] <= 0:
                del self.stunned[z]
                self.just_recovered.add(z)
        # OS ZOMBIES ACORDADOS MEXERAM-SE: A ÚLTIMA VOLTA JÁ NÃO VALE
        self.zombies = set(self.stunned.keys())

    # =================================================================
    # DECISÃO
    # =================================================================

    # MOVIMENTOS POSSÍVEIS NUM TURNO: (TIPO, A, B, CASAS ATRAVESSADAS, DESTINO)
    #   ("stay", None, None)       -> FICA
    #   ("line", DIREÇÃO, N)       -> 1 OU 2 CASAS EM LINHA RETA
    #   ("L", DIREÇÃO1, DIREÇÃO2)  -> 1 CASA + 1 CASA NOUTRA DIREÇÃO (ESQUINA = PRIMEIRA CASA)
    def moves(self, pos):
        out = [("stay", None, None, [], pos)]
        for name, (dr, dc) in DIRS4:
            a = (pos[0] + dr, pos[1] + dc)
            if not self.inside(a):
                continue
            out.append(("line", name, 1, [a], a))
            b = (a[0] + dr, a[1] + dc)
            if self.inside(b):
                out.append(("line", name, 2, [a, b], b))
            for name2, (er, ec) in DIRS4:
                if (er, ec) == (dr, dc) or (er, ec) == (-dr, -dc):
                    continue                    # SÓ PERPENDICULAR
                e = (a[0] + er, a[1] + ec)
                if self.inside(e):
                    out.append(("L", name, name2, [a, e], e))
        return out

    # CUSTO DE ENTRAR NESTAS CASAS (PERIGO DE HAVER LÁ UM ZOMBIE)
    def path_risk(self, squares):
        r = 0.0
        for sq in squares:
            p = self.ph[sq]
            r += DEATH if p >= 0.99 else STEP_RISK * p
        return r

    # DIJKSTRA (PDF 07): CUSTO MÍNIMO (TURNOS + PERIGO) DESDE start ATÉ TODAS AS CASAS
    # (PRECISA DOS CUSTOS PARA VÁRIOS OBJETIVOS DE UMA VEZ -> DIJKSTRA EM VEZ DE UM A* POR OBJETIVO)
    def cost_map(self, start):
        cost = {start: 0.0}
        done = set()
        frontier = [(0.0, start)]
        while frontier:
            i = 0
            for j in range(1, len(frontier)):   # RETIRA O DE MENOR CUSTO (FILA DE PRIORIDADE)
                if frontier[j][0] < frontier[i][0]:
                    i = j
            c, sq = frontier.pop(i)
            if sq in done:
                continue
            done.add(sq)
            for m in self.moves(sq):
                if m[0] == "stay":
                    continue
                nc = c + TURN_COST + self.path_risk(m[3])
                if nc < cost.get(m[4], 1e9):
                    cost[m[4]] = nc
                    frontier.append((nc, m[4]))
        return cost

    # OBJETIVOS POSSÍVEIS AGORA: (VALOR, CASA, NOME)
    def goals(self, pos):
        out = []
        missing = self.parts_missing()
        if self.sb_parts > 0:
            out.append((V_DELIVER * self.sb_parts, self.bike, "MOTA"))
        if missing > 0:
            for p in self.parts_seen:
                if p in self.stunned or not self.should_pick_up_part(p):
                    continue
                # APANHAR LIGA O ALARME: VALE MENOS SE HÁ ZOMBIES ACORDADOS PERTO
                near = sum(1 for k in self.awake() if self.min_dist(k, p) <= 3)
                out.append((V_PART - 15 * near, p, "PECA"))
        if self.bullet_seen is not None and not self.has_bullet:
            near = sum(1 for k in self.awake() if self.min_dist(k, pos) <= 3)
            out.append((V_BULLET + 15 * near, self.bullet_seen, "BALA"))
        unknown = [sq for sq in self.cells if sq not in self.visited]
        for u in unknown:
            gain = 1 + sum(1 for sq in self.neighbors(u) if sq not in self.visited)
            out.append((V_EXPLORE + 2 * gain, u, "EXPLORAR"))
        if missing > 0 and not self.parts_seen:
            # OS ZOMBIES PODEM TER APANHADO PEÇAS: IR AO LADO DE UM ZOMBIE BEM LOCALIZADO PARA O ATACAR
            for k in self.awake():
                if len(self.zbel[k]) <= 2:
                    for z in self.zbel[k]:
                        for sq in self.neighbors(z):
                            out.append((V_HUNT if not unknown else V_HUNT // 2, sq, "ATACAR"))
        return out

    # ESCOLHE O MOVIMENTO DESTE TURNO: MAIOR UTILIDADE
    # can_attack = AINDA PODE ATACAR NESTE TURNO (DEPOIS DE SE MEXER)
    def next_move(self, pos, can_attack=True):
        self.ph = {}
        for sq in self.cells:
            self.ph[sq] = self.p_here(sq)
        goals = self.goals(pos)
        if not goals:
            # TUDO VISTO E NADA PARA FAZER: AS PEÇAS PODEM TER MUDADO -> VOLTA A EXPLORAR
            self.visited = set([pos])
            goals = self.goals(pos)
        best = None
        for m in self.moves(pos):
            end = m[4]
            # SE ACABAR AO LADO DE UM ZOMBIE CERTO E AINDA PUDER ATACAR, ESSE VAI FICAR ATORDOADO
            adj = self.sure_adjacent(end) if can_attack else []
            ignore = adj[0] if len(adj) == 1 else None
            now = (TURN_COST if m[0] != "stay" else 0) + self.path_risk(m[3])
            now += END_RISK * self.p_reach(end, ignore)
            now -= NEW_SQUARE * sum(1 for sq in m[3] if sq not in self.visited)
            cmap = self.cost_map(end)
            for value, target, name in goals:
                if target not in cmap:
                    continue
                u = value - now - FUTURE * cmap[target]
                if target == self.intention:
                    u += COMMIT                 # SÓ MUDA DE OBJETIVO SE O NOVO FOR CLARAMENTE MELHOR
                if best is None or u > best[0]:
                    best = (u, m, target, name)
        u, m, target, name = best
        self.intention = target if m[4] != target else None    # CHEGA LÁ NESTE TURNO: INTENÇÃO CUMPRIDA
        self.reason = "{} {} (utilidade {}, risco {}%)".format(
            name, target, int(u), int(100 * self.p_reach(m[4])))
        return m
