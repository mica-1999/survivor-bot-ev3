# =====================================================================
# SIMULADOR DO SURVIVOR-BOT (CORRE NO PC, NÃO NO EV3)
# JOGA MUITOS JOGOS SEGUNDO AS REGRAS DO ENUNCIADO PARA TESTAR O CÉREBRO SEM O ROBÔ.
# USO:  python simulador.py            -> 1000 jogos, mostra a taxa de vitórias
#       python simulador.py 1 --ver    -> 1 jogo com o tabuleiro turno a turno
# OS SENSORES SÃO PERFEITOS AQUI (NO ROBÔ PODEM FALHAR).
# =====================================================================
import random
import sys

import brain

N = 6
START, BIKE = (1, 1), (6, 6)
Z_STARTS = [(1, 6), (6, 1)]
DELTA = {"NORTH": (-1, 0), "EAST": (0, 1), "SOUTH": (1, 0), "WEST": (0, -1)}
CLOCKWISE = ["NORTH", "EAST", "SOUTH", "WEST"]
MAX_TURNS = 60


def inside(p):
    return 1 <= p[0] <= N and 1 <= p[1] <= N


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class World:
    def __init__(self, rng):
        self.rng = rng
        self.zombies = [list(z) for z in Z_STARTS]   # POSIÇÕES REAIS
        self.zalive = [True, True]
        self.zstun = [0, 0]
        self.zparts = [0, 0]
        banned = {START, BIKE} | set(Z_STARTS)
        self.parts = []
        while len(self.parts) < 2:
            p = (rng.randint(1, 6), rng.randint(1, 6))
            if p not in banned:
                self.parts.append(p)
        b = (rng.randint(1, 6), rng.randint(1, 6))
        while b in banned:
            b = (rng.randint(1, 6), rng.randint(1, 6))
        self.bullet = b
        self.sb = START

    def zombie_at(self, sq):
        for k in range(2):
            if self.zalive[k] and tuple(self.zombies[k]) == sq:
                return k
        return None

    def floor(self, sq):
        if sq in self.parts:
            return "part"
        if sq == self.bullet:
            return "bullet"
        return None

    def zombies_turn(self, alarm):
        for k in range(2):
            if not self.zalive[k]:
                continue
            if self.zstun[k] > 0:
                continue
            z = tuple(self.zombies[k])
            other = [tuple(self.zombies[j]) for j in range(2) if j != k and self.zalive[j]]
            new = z
            if alarm:
                for name in brain.CHASE_ORDER:
                    sq = (z[0] + DELTA[name][0], z[1] + DELTA[name][1])
                    if inside(sq) and dist(sq, self.sb) < dist(z, self.sb) and sq not in other:
                        new = sq
                        break
            else:
                i = self.rng.randint(0, 3)
                for t in range(4):           # MOVIMENTO INVÁLIDO -> SENTIDO HORÁRIO
                    name = CLOCKWISE[(i + t) % 4]
                    sq = (z[0] + DELTA[name][0], z[1] + DELTA[name][1])
                    if inside(sq) and sq not in other:
                        new = sq
                        break
            self.zombies[k] = list(new)
            if new in self.parts:            # ZOMBIE APANHA A PEÇA
                self.parts.remove(new)
                self.zparts[k] += 1
            if new == self.sb:
                return False
        for k in range(2):
            if self.zstun[k] > 0:
                self.zstun[k] -= 1
        return True


def play(rng, verbose=False):
    w = World(rng)
    B = brain.Brain(N, BIKE, 2, rng)
    pos = START
    B.see_floor(pos, w.floor(pos), stop=True)
    for turn in range(MAX_TURNS):
        # 1) CHEIRO (VOLTA DE 360º): ZOMBIES ATÉ 2 CASAS
        found = set(tuple(w.zombies[k]) for k in range(2)
                    if w.zalive[k] and dist(w.zombies[k], pos) <= 2)
        B.set_scan(pos, found)
        # 2) BINÓCULOS: AS 4 CASAS AO LADO
        for sq in B.neighbors(pos):
            if sq in B.zombies:
                continue
            if w.zombie_at(sq) is not None:
                B.note_zombie(sq)
                continue
            B.see_floor(sq, w.floor(sq), stop=False)
        # 3) ATAQUE ANTES DE SE MEXER (SE HOUVER ZOMBIE AO LADO)
        attacked = attack(w, B, pos)
        # 4) MOVIMENTO
        m = B.next_move(pos, can_attack=not attacked)
        for i, sq in enumerate(m[3]):
            if w.zombie_at(sq) is not None:  # PARA-CHOQUES: PÁRA ANTES DO ZOMBIE
                B.note_zombie(sq)
                break
            pos = sq
            w.sb = pos
            if i < len(m[3]) - 1:
                B.see_floor(pos, w.floor(pos), stop=False)
        got = B.see_floor(pos, w.floor(pos), stop=True)
        if got == "PECA":
            w.parts.remove(pos)
        elif got == "BALA":
            w.bullet = None
        B.at_bike(pos)
        if verbose:
            print("T{:2d} {} -> {}  {}".format(turn + 1, m[0], pos, B.reason))
        if B.won:
            return "VITORIA", turn + 1
        # 5) ATAQUE DEPOIS DE SE MEXER
        if not attacked:
            attack(w, B, pos)
        # 6) ZOMBIES
        if not w.zombies_turn(B.alarm):
            if verbose:
                print("   APANHADO em", pos)
            return "APANHADO", turn + 1
        B.end_turn(pos)
    return "TEMPO", MAX_TURNS


def attack(w, B, pos):
    targets = B.attack_targets(pos)
    if not targets:
        return False
    z = targets[0]
    k = w.zombie_at(z)
    if k is None:
        return False                          # NO ROBÔ: ATACAVA O AR
    if B.has_bullet:
        B.kill(z)
        w.zalive[k] = False
    else:
        B.stun(z)
        w.zstun[k] = 2
    if w.zparts[k] > 0:
        w.zparts[k] -= 1
        B.take_part_from_zombie(z)
    return True


if __name__ == "__main__":
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    verbose = "--ver" in sys.argv
    res = {}
    turns = []
    for g in range(games):
        r, t = play(random.Random(g), verbose)
        res[r] = res.get(r, 0) + 1
        if r == "VITORIA":
            turns.append(t)
    for r in sorted(res):
        print("{:9s} {:5d}  ({:.1f}%)".format(r, res[r], 100.0 * res[r] / games))
    if turns:
        print("Turnos médios até vencer: {:.1f}".format(sum(turns) / len(turns)))
