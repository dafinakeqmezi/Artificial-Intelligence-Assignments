"""
Detyra 1 - Social Golfers 8-4-10: DFS me Backtracking mbi reprezentimin simetrik
==============================================================================

DFS i drejtpërdrejtë (social_golfers_dfs.py) gjen 9 javë menjëherë, por jo 10.
Ky skedar e zgjidh instancën 8-4-10 (optimumi) me DFS + backtracking, duke
ndryshuar REPREZENTIMIN, jo algoritmin:

1. Vëzhgim (i verifikueshëm me --automorphisms): orari i publikuar i Aguado-s (2004)
   ka grup automorfizmash G ≅ (Z2)^3 me rend 8, ku çdo element jo-identik është
   involucion pa pika fikse.
2. Prandaj kërkojmë vetëm orare që janë INVARIANTE nën G
   (teknika e "grupit të automorfizmave të përshkruar", Kramer-Mesner):
     * lojtari  = (r, g),  r ∈ {0,1,2,3} (rreshti/orbita),  g ∈ (Z2)^3 = {0..7}
                  id = 8r + g
     * G vepron:  (r, g) -> (r, g XOR t),  t ∈ (Z2)^3
     * çiftet që nuk takohen kurrë (leave): {(r,g), (r, g XOR 4)}   (16 çifte)
     * çdo javë duhet të jetë invariante nën G
3. Çiftet e lojtarëve grupohen në ORBITA nën G: 496 çifte -> 76 orbita,
   prej tyre 4 janë "leave", pra 72 orbita duhet të mbulohen SAKTËSISHT një herë.
4. Javët G-invariante enumerohen paraprakisht (4,800 java kandidate).

Kërkimi (DFS me backtracking, rend statik):
    nyja      = bashkësia e javëve të zgjedhura deri tani (thellësia = nr. i javëve)
    variabla  = orbita e parë e pambuluar sipas një renditjeje STATIKE
    vlerat    = javët kandidate që e mbulojnë këtë orbitë
    backtrack = kur java mbulon një orbitë që është mbuluar më parë (C2 shkelet)
    goal      = 10 javë, të gjitha 72 orbitat të mbuluara  ->  f(s) = 0

Kufizim: kërkimi është i plotë VETËM brenda orareve G-invariante. Mund të gjejë
zgjidhje, por nuk mund të provojë mosekzistencën e zgjidhjeve të përgjithshme.

Përdorimi:
    python social_golfers_orbit_dfs.py                       # gjen orarin 10-javor (~3-4 min)
    python social_golfers_orbit_dfs.py --automorphisms literatura_aguado_2004.txt
"""

from __future__ import annotations

import argparse
import sys
import time
from itertools import combinations
from pathlib import Path

import social_golfers_dfs as base

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
sys.setrecursionlimit(10_000)

ROWS = 4                 # 4 orbita lojtarësh me nga 8 lojtarë
GROUP = range(8)         # (Z2)^3, veprimi = XOR
LEAVE_T = 4              # leave: {(r,g), (r,g^4)}
WEEKS = 10


def pid(r: int, g: int) -> int:
    return 8 * r + g


def pair_orbit(x: int, y: int) -> tuple[int, int, int]:
    """Orbita e çiftit {x, y} nën G: (r, s, g XOR h) me r <= s."""
    (r, g), (s, h) = divmod(x, 8), divmod(y, 8)
    if r > s:
        r, s = s, r
    return (r, s, g ^ h)


def block_orbit(points) -> frozenset:
    """Të gjitha imazhet e një blloku nën G (blloqet e një komponenti të javës)."""
    return frozenset(frozenset(pid(r, g ^ t) for r, g in points) for t in GROUP)


def candidate_weeks(orbit_index):
    """Enumeron të gjitha javët G-invariante që nuk përmbajnë asnjë çift leave.

    Një bllok me stabilizator H ≤ G ka orbitë me |G|/|H| blloqe:
      |H| = 4: bllok = kosetë e H në një rresht   -> 2 blloqe, mbulon 1 rresht
      |H| = 2: {(r,0),(r,h),(s,k),(s,k^h)}        -> 4 blloqe, mbulon 2 rreshta
      |H| = 1: {(0,0),(1,b),(2,c),(3,d)}          -> 8 blloqe, mbulon 4 rreshta
    Një javë = bashkim komponentesh që mbulojnë 4 rreshtat pa mbivendosje.
    """
    subgroups = {frozenset({0, a, b, a ^ b}) for a in range(1, 8) for b in range(a + 1, 8)}
    raw = []
    for r in range(ROWS):
        for H in subgroups:
            raw.append((frozenset([r]), block_orbit([(r, h) for h in H])))
    for r, s in combinations(range(ROWS), 2):
        for h in range(1, 8):
            for k in range(8):
                raw.append((frozenset([r, s]), block_orbit([(r, 0), (r, h), (s, k), (s, k ^ h)])))
    for b in range(8):
        for c in range(8):
            for d in range(8):
                raw.append((frozenset(range(ROWS)), block_orbit([(0, 0), (1, b), (2, c), (3, d)])))

    comps = {}
    for rows, blocks in raw:
        if blocks in comps:
            continue
        mask = 0
        for B in blocks:
            for x, y in combinations(sorted(B), 2):
                o = pair_orbit(x, y)
                if o not in orbit_index:           # përmban çift leave -> e pavlefshme
                    mask = None
                    break
                mask |= 1 << orbit_index[o]
            if mask is None:
                break
        if mask is not None:
            comps[blocks] = (rows, mask)
    comps = [(rows, mask, blocks) for blocks, (rows, mask) in comps.items()]

    weeks = {}

    def build(covered, mask, parts):
        if len(covered) == ROWS:
            blocks = frozenset(b for p in parts for b in p)
            weeks[blocks] = mask
            return
        r = min(set(range(ROWS)) - covered)
        for rows, cmask, blocks in comps:
            if r in rows and not (rows & covered) and not (cmask & mask):
                build(covered | rows, mask | cmask, parts + [blocks])

    build(frozenset(), 0, [])
    ordered = sorted(weeks.items(), key=lambda kv: sorted(sorted(b) for b in kv[0]))
    return [(mask, blocks) for blocks, mask in ordered]


class OrbitDFS:
    def __init__(self, progress: int = 0):
        all_orbits = {pair_orbit(x, y) for x, y in combinations(range(32), 2)}
        leave = {(r, r, LEAVE_T) for r in range(ROWS)}
        self.orbits = sorted(all_orbits - leave)
        self.index = {o: i for i, o in enumerate(self.orbits)}
        self.full = (1 << len(self.orbits)) - 1
        self.weeks = candidate_weeks(self.index)
        self.cover = [[] for _ in self.orbits]
        for wi, (mask, _) in enumerate(self.weeks):
            for i in range(len(self.orbits)):
                if mask >> i & 1:
                    self.cover[i].append(wi)
        # renditje STATIKE e variablave (llogaritet një herë, para kërkimit)
        self.static_order = sorted(range(len(self.orbits)), key=lambda j: len(self.cover[j]))
        self.nodes = 0
        self.backtracks = 0
        self.solution: list[int] = []
        self.progress = progress

    def solve(self) -> bool:
        self.t0 = time.perf_counter()
        return self._dfs(0, 0)

    def _dfs(self, covered: int, depth: int) -> bool:
        self.nodes += 1
        if self.progress and self.nodes % self.progress == 0:
            print(f"   ... {self.nodes:,} nyje, thellësia {depth}, "
                  f"{time.perf_counter() - self.t0:.0f}s", flush=True)
        if covered == self.full:                       # goal test
            return depth == WEEKS
        if depth == WEEKS:
            return False
        i = next(j for j in self.static_order if not covered >> j & 1)
        for wi in self.cover[i]:
            wmask = self.weeks[wi][0]
            if wmask & covered:                        # një çift do të takohej 2 herë
                continue
            self.solution.append(wi)
            if self._dfs(covered | wmask, depth + 1):
                return True
            self.solution.pop()
            self.backtracks += 1
        return False

    def schedule(self) -> list[list[list[int]]]:
        sched = [sorted(sorted(b) for b in self.weeks[wi][1]) for wi in self.solution]
        # renditje për lexim: java që përmban grupin {0,1,...} e para, etj.
        return sorted(sched)


# ---------------------------------------------------------------------------
# Automorfizmat e një orari (për të verifikuar vëzhgimin mbi orarin e Aguado-s)
# ---------------------------------------------------------------------------

def load_schedule(path: Path) -> list[list[list[int]]]:
    sched = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            sched.append([sorted(map(int, g.split(","))) for g in line.split()])
    return sched


def automorphisms(sched) -> list[tuple[int, ...]]:
    """Të gjitha permutacionet e lojtarëve që e ruajnë orarin (blloqet dhe javët)."""
    n = sum(len(g) for g in sched[0])
    blk = [[-1] * n for _ in range(n)]
    wk = [[-1] * n for _ in range(n)]
    bid = 0
    for w, week in enumerate(sched):
        for g in week:
            for x in g:
                for y in g:
                    if x != y:
                        blk[x][y], wk[x][y] = bid, w
            bid += 1
    f, used, found = [-1] * n, [False] * n, []
    wmap, winv, bmap = {}, {}, {}

    def rec(x):
        if x == n:
            found.append(tuple(f))
            return
        for y in range(n):
            if used[y]:
                continue
            ok, new_w, new_b = True, [], []
            for z in range(x):
                fz = f[z]
                if (blk[z][x] == -1) != (blk[fz][y] == -1):
                    ok = False
                    break
                if blk[z][x] == -1:
                    continue
                w1, w2 = wk[z][x], wk[fz][y]
                if wmap.get(w1, w2) != w2 or winv.get(w2, w1) != w1:
                    ok = False
                    break
                if w1 not in wmap:
                    wmap[w1], winv[w2] = w2, w1
                    new_w.append(w1)
                b1, b2 = blk[z][x], blk[fz][y]
                if bmap.get(b1, b2) != b2:
                    ok = False
                    break
                if b1 not in bmap:
                    bmap[b1] = b2
                    new_b.append(b1)
            if ok:
                f[x], used[y] = y, True
                rec(x + 1)
                f[x], used[y] = -1, False
            for w1 in new_w:
                del winv[wmap.pop(w1)]
            for b1 in new_b:
                del bmap[b1]

    rec(0)
    return found


def cycle_type(perm) -> str:
    seen, lens = [False] * len(perm), []
    for i in range(len(perm)):
        if not seen[i]:
            c, j = 0, i
            while not seen[j]:
                seen[j], j, c = True, perm[j], c + 1
            lens.append(c)
    return "identitet" if max(lens) == 1 else f"{len(lens)} cikle me gjatësi {max(lens)}"


def main():
    ap = argparse.ArgumentParser(description="Social Golfers 8-4-10 - DFS mbi reprezentimin simetrik")
    ap.add_argument("--automorphisms", metavar="FILE",
                    help="verifiko një orar (f(s)) dhe numëro automorfizmat e tij")
    ap.add_argument("--progress", type=int, default=1_000_000,
                    help="printo progresin çdo N nyje (0 = pa progres)")
    args = ap.parse_args()

    if args.automorphisms:
        sched = load_schedule(Path(args.automorphisms))
        print(f"Orari: {len(sched)} javë | f(s) = {base.objective(sched, 4)} | "
              f"valid = {base.validate(sched, 8, 4)}")
        auts = automorphisms(sched)
        print(f"Grupi i automorfizmave ka rend {len(auts)}:")
        for a in auts:
            print(f"   {cycle_type(a):<28} {a[:8]}...")
        return

    t0 = time.perf_counter()
    s = OrbitDFS(progress=args.progress)
    print(f"Reprezentimi simetrik: {len(s.orbits)} orbita çiftesh për t'u mbuluar, "
          f"{len(s.weeks):,} java kandidate G-invariante "
          f"(përgatitja {time.perf_counter() - t0:.1f}s)")
    print("DFS me backtracking ...", flush=True)
    ok = s.solve()
    dt = time.perf_counter() - t0
    print(f"\nStatusi: {'ZGJIDHJE' if ok else 'NUK KA ZGJIDHJE G-INVARIANTE'} | "
          f"nyje = {s.nodes:,} | backtracks = {s.backtracks:,} | koha = {dt:.1f}s")
    if ok:
        sched = s.schedule()
        base.print_schedule(sched, 8)
        print(f"Objective f(s) = {base.objective(sched, 4)}  | valid = {base.validate(sched, 8, 4)}")


if __name__ == "__main__":
    main()
