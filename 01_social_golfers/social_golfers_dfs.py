"""
Detyra 1 - Social Golfers Problem
=================================
Teknika: Depth First Search (DFS) me Backtracking (kërkim i painformuar).

Instanca bazë:  n = g * p = 8 * 4 = 32 lojtarë, w javë.
Pyetja: a mund të planifikohen n lojtarë në g grupe me p lojtarë për w javë,
        ashtu që asnjë çift lojtarësh të mos luajë në të njëjtin grup më shumë
        se një herë?

Përdorimi:
    python social_golfers_dfs.py                       # 8-4-w, kërkon w maksimal (me time-limit)
    python social_golfers_dfs.py -g 8 -p 4 -w 5        # një instancë konkrete
    python social_golfers_dfs.py -g 3 -p 2 -w 5 --no-symmetry
    python social_golfers_dfs.py --order week          # renditje javë-pas-jave (krahasim)
    python social_golfers_dfs.py --landscape           # llogarit landscape-in
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from collections import Counter
from itertools import combinations

sys.setrecursionlimit(10_000)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------------------
# Reprezentimi i zgjidhjes
# ---------------------------------------------------------------------------
# Variablat:   x[w][i] ∈ {0, ..., g-1}  = grupi në të cilin luan lojtari i në javën w
# Domain:      D = {0, 1, ..., g-1}       (|D| = g)
# Constraints:
#   C1 (madhësia e grupit):  |{ i : x[w][i] = k }| = p        për çdo javë w dhe grup k
#   C2 (socializimi):        |{ w : x[w][i] = x[w][j] }| <= 1  për çdo çift i < j
#
# Në kod, për efikasitet, mbajmë edhe:
#   schedule[w][k]  = lista e lojtarëve në grupin k të javës w
#   met[i]          = bitmask i lojtarëve me të cilët i ka luajtur deri tani
# ---------------------------------------------------------------------------


class TimeLimitReached(Exception):
    pass


class SocialGolfersDFS:
    """DFS me backtracking mbi pemën e caktimeve të pjesshme.

    Çdo nyje e pemës = caktim i pjesshëm; çdo nivel i pemës = një variabël x[w][i].
    Rendi i vlerave:  grupet 0..g-1 (rend fiks -> kërkim i painformuar).
    Rendi i variablave (statik, zgjidhet me --order):
        "player": x[1][0], x[2][0], ..., x[w-1][0], x[1][1], ...   (lojtar pas lojtari)
        "week"  : x[1][0], x[1][1], ..., x[1][n-1], x[2][0], ...   (javë pas jave)

    Backtracking: sa herë që caktimi x[w][i] = k shkel C1 ose C2, dega
    ndërpritet menjëherë (nuk zgjerohet më) dhe provohet vlera tjetër; nëse
    asnjë vlerë nuk vlen, kthehemi te variabla paraprake.
    """

    def __init__(self, g: int, p: int, w: int, symmetry: bool = True,
                 order: str = "player", time_limit: float | None = None):
        self.g, self.p, self.w = g, p, w
        self.n = g * p
        self.symmetry = symmetry
        self.order_name = order
        self.time_limit = time_limit

        self.schedule = [[[] for _ in range(g)] for _ in range(w)]
        self.group_mask = [[0] * g for _ in range(w)]
        self.met = [0] * self.n

        # statistika
        self.nodes = 0          # nyjet e vizituara në pemën e kërkimit
        self.backtracks = 0     # sa herë është kthyer mbrapa algoritmi
        self.max_depth = 0

    # ------------------------------------------------------------------ util
    def _assign(self, wk: int, i: int, k: int) -> None:
        bit_i = 1 << i
        for m in self.schedule[wk][k]:
            self.met[i] |= 1 << m
            self.met[m] |= bit_i
        self.schedule[wk][k].append(i)
        self.group_mask[wk][k] |= bit_i

    def _unassign(self, wk: int, i: int, k: int) -> None:
        self.schedule[wk][k].pop()
        self.group_mask[wk][k] &= ~(1 << i)
        bit_i = 1 << i
        for m in self.schedule[wk][k]:
            self.met[i] &= ~(1 << m)
            self.met[m] &= ~bit_i

    def _partner_of_zero(self, wk: int) -> int:
        """Lojtari i dytë (më i vogli pas 0) në grupin e lojtarit 0 në javën wk."""
        grp = self.schedule[wk][0]
        return grp[1] if len(grp) > 1 else -1

    # ------------------------------------------------------------------ DFS
    def solve(self) -> bool:
        self._start = time.perf_counter()
        first_week = 0
        if self.symmetry:
            # Thyerja e simetrisë 1: java e parë fiksohet (0..p-1 | p..2p-1 | ...).
            # Çdo zgjidhje mund të riemërtohet (permutim i lojtarëve) që java e
            # parë të duket kështu -> nuk humbet asnjë zgjidhje.
            for i in range(self.n):
                self._assign(0, i, i // self.p)
            first_week = 1
        weeks = range(first_week, self.w)
        if self.order_name == "player":
            self.order = [(wk, i) for i in range(self.n) for wk in weeks]
        else:
            self.order = [(wk, i) for wk in weeks for i in range(self.n)]
        return self._dfs(0)

    def _dfs(self, depth: int) -> bool:
        self.nodes += 1
        if depth > self.max_depth:
            self.max_depth = depth
        if self.time_limit is not None and (self.nodes & 0x3FFF) == 0:
            if time.perf_counter() - self._start > self.time_limit:
                raise TimeLimitReached

        # Goal test: të gjitha variablat janë caktuar pa shkelur asnjë constraint
        if depth == len(self.order):
            return True

        wk, i = self.order[depth]
        groups = self.schedule[wk]
        masks = self.group_mask[wk]
        met_i = self.met[i]
        tried_empty = False

        for k in range(self.g):                      # domain: grupet 0..g-1
            size = len(groups[k])
            if size == self.p:                       # C1: grupi është plot
                continue
            if self.symmetry and size == 0:
                # Thyerja e simetrisë 2: grupet renditen sipas lojtarit më të
                # vogël -> lojtari i ri mund të hapë vetëm grupin e parë bosh.
                if tried_empty:
                    break
                tried_empty = True
            if met_i & masks[k]:                     # C2: janë takuar më herët
                continue
            if self.symmetry and k == 0 and size == 1 and not self._week_order_ok(wk, i):
                continue

            self._assign(wk, i, k)
            if self._dfs(depth + 1):
                return True
            self._unassign(wk, i, k)
            self.backtracks += 1
        return False

    def _week_order_ok(self, wk: int, i: int) -> bool:
        """Thyerja e simetrisë 3: javët renditen sipas partnerit të lojtarit 0.

        Javët janë të ndërrueshme, ndërsa partneri i lojtarit 0 është i ndryshëm
        çdo javë -> mund të kërkojmë partner(1) < partner(2) < ... < partner(w-1).
        """
        if wk > 1:
            prev = self._partner_of_zero(wk - 1)
            if prev != -1 and i <= prev:
                return False
        if wk + 1 < self.w:
            nxt = self._partner_of_zero(wk + 1)
            if nxt != -1 and i >= nxt:
                return False
        return True

    # ------------------------------------------------------------- rezultati
    def as_groups(self) -> list[list[list[int]]]:
        return [[sorted(gr) for gr in week] for week in self.schedule]


# ---------------------------------------------------------------------------
# Objective function
# ---------------------------------------------------------------------------

def objective(schedule: list[list[list[int]]], p: int) -> int:
    """f(s) = Σ_{i<j} max(0, m_ij - 1)  +  Σ_{w,k} | |G_wk| - p |

    m_ij = numri i javëve në të cilat i dhe j janë në të njëjtin grup.
    f(s) = 0  <=>  s është zgjidhje e vlefshme (të gjitha constraints plotësohen).
    """
    meetings: Counter = Counter()
    size_penalty = 0
    for week in schedule:
        for grp in week:
            size_penalty += abs(len(grp) - p)
            for a, b in combinations(sorted(grp), 2):
                meetings[(a, b)] += 1
    repeat_penalty = sum(m - 1 for m in meetings.values() if m > 1)
    return repeat_penalty + size_penalty


def validate(schedule: list[list[list[int]]], g: int, p: int) -> bool:
    n = g * p
    for week in schedule:
        if len(week) != g or sorted(x for grp in week for x in grp) != list(range(n)):
            return False
    return objective(schedule, p) == 0


# ---------------------------------------------------------------------------
# Landscape (madhësia e hapësirës së kërkimit)
# ---------------------------------------------------------------------------

def sci(x: int) -> str:
    if x < 10**6:
        return f"{x:,}"
    e = len(str(x)) - 1
    return f"{x / 10**e:.3f}e{e}" if e < 300 else f"10^{math.log10(x):.1f}"


def landscape(g: int, p: int, w: int) -> dict[str, int]:
    n = g * p
    partitions = math.factorial(n) // (math.factorial(p) ** g * math.factorial(g))
    return {
        "R1: slot -> lojtar (n^(n*w))": n ** (n * w),
        "R2: permutacion për javë ((n!)^w)": math.factorial(n) ** w,
        "R3: lojtar -> grup (g^(n*w))": g ** (n * w),
        "R4: ndarje e pa-renditur për javë (P^w)": partitions ** w,
        "R4 + java 1 fikse + javët pa rend (C(P-1, w-1))": math.comb(partitions - 1, w - 1)
        if w >= 1 else 1,
        "P = n!/((p!)^g * g!)  (ndarje për një javë)": partitions,
    }


def upper_bound_weeks(g: int, p: int) -> int:
    """Kufiri i sipërm: lojtari takon p-1 të rinj në javë, gjithsej n-1 lojtarë."""
    return (g * p - 1) // (p - 1)


def exact_small_landscape(g: int, p: int, w: int) -> Counter:
    """Numëron (eksplicit) shpërndarjen e f(s) mbi TË GJITHA gjendjet e
    reprezentimit R4 (ndarje për javë) për instanca të vogla."""
    n = g * p

    def partitions(players):
        if not players:
            yield []
            return
        first, rest = players[0], players[1:]
        for others in combinations(rest, p - 1):
            grp = [first, *others]
            remaining = [x for x in rest if x not in others]
            for tail in partitions(remaining):
                yield [grp, *tail]

    all_parts = list(partitions(list(range(n))))
    dist: Counter = Counter()

    def rec(week_idx, current):
        if week_idx == w:
            dist[objective(current, p)] += 1
            return
        for part in all_parts:
            current.append(part)
            rec(week_idx + 1, current)
            current.pop()

    rec(0, [])
    return dist


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def print_schedule(schedule, g):
    width = max(len(",".join(map(str, grp))) for week in schedule for grp in week)
    width = max(width, len(f"Group {g}"))
    header = "        | " + " | ".join(f"Group {k + 1}".ljust(width) for k in range(g))
    print(header)
    print("-" * len(header))
    for wi, week in enumerate(schedule):
        cells = " | ".join(",".join(map(str, grp)).ljust(width) for grp in week)
        print(f"Week {wi + 1:<2} | {cells}")


def run_instance(g, p, w, symmetry, time_limit, order="player", verbose=True):
    solver = SocialGolfersDFS(g, p, w, symmetry=symmetry, order=order, time_limit=time_limit)
    t0 = time.perf_counter()
    try:
        found = solver.solve()
        status = "ZGJIDHJE" if found else "NUK KA ZGJIDHJE"
    except TimeLimitReached:
        found, status = False, "TIME-LIMIT"
    dt = time.perf_counter() - t0
    if verbose:
        print(f"\n=== Instanca g={g}, p={p}, w={w} (n={g * p}), simetri={'po' if symmetry else 'jo'}, renditja={order} ===")
        print(f"Statusi: {status} | nyje: {solver.nodes:,} | backtracks: {solver.backtracks:,} "
              f"| koha: {dt:.3f}s")
        if found:
            sched = solver.as_groups()
            print_schedule(sched, g)
            print(f"Objective f(s) = {objective(sched, p)}  | valid = {validate(sched, g, p)}")
    return found, status, solver, dt


def main():
    ap = argparse.ArgumentParser(description="Social Golfers Problem - DFS me Backtracking")
    ap.add_argument("-g", type=int, default=8, help="numri i grupeve (default 8)")
    ap.add_argument("-p", type=int, default=4, help="lojtarë për grup (default 4)")
    ap.add_argument("-w", type=int, default=None,
                    help="numri i javëve; nëse mungon kërkohet w maksimal")
    ap.add_argument("--time-limit", type=float, default=60.0,
                    help="kufiri kohor (sekonda) për çdo instancë (default 60)")
    ap.add_argument("--no-symmetry", action="store_true",
                    help="çaktivizo thyerjen e simetrive (DFS i pastër)")
    ap.add_argument("--order", choices=["player", "week"], default="player",
                    help="renditja statike e variablave: player (default) ose week")
    ap.add_argument("--landscape", action="store_true", help="printo llogaritjen e landscape")
    args = ap.parse_args()

    g, p = args.g, args.p
    symmetry = not args.no_symmetry

    if args.landscape:
        w = args.w or upper_bound_weeks(g, p)
        print(f"Landscape për g={g}, p={p}, w={w} (n={g * p}):")
        for k, v in landscape(g, p, w).items():
            print(f"  {k:<50} {sci(v)}")
        print(f"  Kufiri i sipërm i javëve floor((n-1)/(p-1)) = {upper_bound_weeks(g, p)}")
        if g * p <= 6:
            print(f"\nLandscape ekzakt (enumerim i plotë) për g={g}, p={p}, w={w}:")
            dist = exact_small_landscape(g, p, w)
            total = sum(dist.values())
            for f_val in sorted(dist):
                print(f"  f = {f_val:>2}: {dist[f_val]:>10,} gjendje ({100 * dist[f_val] / total:6.3f}%)")
            print(f"  Gjithsej: {total:,}")
        return

    if args.w is not None:
        run_instance(g, p, args.w, symmetry, args.time_limit, args.order)
        return

    # Kërko w maksimal: w = 1, 2, ... deri sa DFS dështon ose kalon kufirin kohor.
    ub = upper_bound_weeks(g, p)
    print(f"Kërkimi i numrit maksimal të javëve për {g * p} lojtarë "
          f"({g} grupe x {p}); kufiri i sipërm teorik = {ub}; renditja = {args.order}")
    best = None
    for w in range(1, ub + 1):
        found, status, solver, dt = run_instance(g, p, w, symmetry, args.time_limit, args.order, verbose=False)
        print(f"  w = {w:>2}: {status:<16} nyje = {solver.nodes:>12,}  "
              f"backtracks = {solver.backtracks:>12,}  koha = {dt:8.3f}s")
        if found:
            best = solver
        else:
            break
    if best is not None:
        print(f"\nOrari më i gjatë i gjetur me DFS: {best.w} javë")
        sched = best.as_groups()
        print_schedule(sched, g)
        print(f"Objective f(s) = {objective(sched, p)}  | valid = {validate(sched, g, p)}")


if __name__ == "__main__":
    main()
