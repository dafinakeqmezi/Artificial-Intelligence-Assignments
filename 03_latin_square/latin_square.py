"""
Detyra 3 - Latin Square
=======================
Teknika: Iterative Deepening Depth First Search (IDDFS) dhe Backtracking.

Një katror latin i rendit n është matricë n x n me numrat 1..n, ku çdo numër
shfaqet saktësisht një herë në çdo rresht dhe në çdo kolonë.

Pema e kërkimit:
  * nyja        = matricë e mbushur pjesërisht (qelitë mbushen rresht pas rreshti)
  * thellësia d = numri i qelive të mbushura nga kërkimi
  * veprimet    = vendos v ∈ {1..n} në qelinë e radhës
  * goal test   = të gjitha qelitë e mbushura dhe f(s) = 0

Përdorimi:
    python latin_square.py 5                          # IDDFS + Backtracking për n = 5
    python latin_square.py 5 --algo iddfs --symmetry row
    python latin_square.py 12 --algo backtracking
    python latin_square.py 30 --algo backtracking --value-order cyclic
    python latin_square.py 4 --landscape
    python latin_square.py --benchmark                # tabela krahasuese për n = 2..8
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from collections import Counter
from itertools import permutations, product

sys.setrecursionlimit(100_000)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CUTOFF = "cutoff"
FAILURE = "failure"


class TimeLimitReached(Exception):
    pass


# ---------------------------------------------------------------------------
# Reprezentimi
# ---------------------------------------------------------------------------
# Variablat: x[i][j], i, j ∈ {0..n-1}   (n² variabla)
# Domain:    D = {1, ..., n}
# Constraints:
#   C1 (rreshtat):  x[i][j] != x[i][k]   për j != k
#   C2 (kolonat):   x[i][j] != x[k][j]   për i != k
#
# Thyerja opsionale e simetrisë (--symmetry):
#   none     : asgjë nuk fiksohet
#   row      : rreshti i parë = 1 2 ... n  (riemërtim i simboleve -> pa humbje zgjidhjesh)
#   reduced  : rreshti i parë dhe kolona e parë = 1 2 ... n  (forma e reduktuar;
#              çdo katror latin bëhet i tillë me permutim kolonash dhe rreshtash)
# ---------------------------------------------------------------------------


class LatinSquareSearch:
    def __init__(self, n: int, symmetry: str = "row", value_order: str = "natural",
                 time_limit: float | None = None):
        self.n = n
        self.symmetry = symmetry
        self.value_order = value_order
        self.time_limit = time_limit
        self.grid = [[0] * n for _ in range(n)]
        self.row_used = [0] * n          # bitmask: vlerat e përdorura në rreshtin i
        self.col_used = [0] * n          # bitmask: vlerat e përdorura në kolonën j

        fixed = set()
        if symmetry in ("row", "reduced"):
            for j in range(n):
                self._place(0, j, j + 1)
                fixed.add((0, j))
        if symmetry == "reduced":
            for i in range(1, n):
                self._place(i, 0, i + 1)
                fixed.add((i, 0))
        # rendi statik i variablave: rresht pas rreshti
        self.order = [(i, j) for i in range(n) for j in range(n) if (i, j) not in fixed]

        self.nodes = 0
        self.backtracks = 0
        self.iterations: list[tuple[int, int]] = []   # (limiti, nyjet në atë iteracion)

    # ------------------------------------------------------------------ util
    def _place(self, i, j, v):
        self.grid[i][j] = v
        b = 1 << v
        self.row_used[i] |= b
        self.col_used[j] |= b

    def _remove(self, i, j, v):
        self.grid[i][j] = 0
        b = ~(1 << v)
        self.row_used[i] &= b
        self.col_used[j] &= b

    def _values(self, i, j):
        n = self.n
        if self.value_order == "cyclic":
            # renditje statike e vlerave: fillo nga (i + j) mod n + 1
            return [((i + j + t) % n) + 1 for t in range(n)]
        return range(1, n + 1)

    def _check_time(self):
        if self.time_limit is not None and (self.nodes & 0xFFFF) == 0:
            if time.perf_counter() - self._t0 > self.time_limit:
                raise TimeLimitReached

    # ------------------------------------------------------------ Backtracking
    def backtracking(self) -> bool:
        """DFS me backtracking (rekurziv). Kthehet mbrapa sapo një caktim shkel C1/C2."""
        self._t0 = time.perf_counter()
        return self._bt(0)

    def _bt(self, depth: int) -> bool:
        self.nodes += 1
        self._check_time()
        if depth == len(self.order):                 # goal test
            return True
        i, j = self.order[depth]
        for v in self._values(i, j):
            b = 1 << v
            if self.row_used[i] & b or self.col_used[j] & b:
                continue                             # constraint i shkelur -> provo vlerën tjetër
            self._place(i, j, v)
            if self._bt(depth + 1):
                return True
            self._remove(i, j, v)
            self.backtracks += 1
        return False

    # ------------------------------------------------------------------ IDDFS
    def iddfs(self, verbose: bool = False) -> bool:
        """Iterative Deepening DFS (AIMA, Fig. 3.18):
            for limit = 0, 1, 2, ...:
                result = DEPTH-LIMITED-SEARCH(problem, limit)
                if result != cutoff: return result
        Brenda DLS përdoret backtracking: fëmijët jo-konsistentë nuk gjenerohen.
        """
        self._t0 = time.perf_counter()
        max_depth = len(self.order)
        for limit in range(max_depth + 1):
            before = self.nodes
            result = self._dls(0, limit)
            self.iterations.append((limit, self.nodes - before))
            if verbose:
                print(f"   limit = {limit:>3}: nyje në këtë iteracion = {self.nodes - before:>12,}"
                      f"   (gjithsej {self.nodes:,})")
            if result is True:
                return True
            if result == FAILURE:                    # asnjë cutoff -> pema u shterua
                return False
        return False

    def _dls(self, depth: int, limit: int):
        self.nodes += 1
        self._check_time()
        if depth == len(self.order):                 # goal test
            return True
        if depth == limit:
            return CUTOFF
        i, j = self.order[depth]
        cutoff_occurred = False
        for v in self._values(i, j):
            b = 1 << v
            if self.row_used[i] & b or self.col_used[j] & b:
                continue                             # backtracking: dega pritet
            self._place(i, j, v)
            result = self._dls(depth + 1, limit)
            if result is True:
                return True
            self._remove(i, j, v)
            self.backtracks += 1
            if result == CUTOFF:
                cutoff_occurred = True
        return CUTOFF if cutoff_occurred else FAILURE


# ---------------------------------------------------------------------------
# Objective function
# ---------------------------------------------------------------------------

def objective(grid: list[list[int]]) -> int:
    """f(s) = Σ_i (n - |{x[i][j]}_j|) + Σ_j (n - |{x[i][j]}_i|)

    Numëron sa vlera mungojnë (= sa përsëritje ka) në çdo rresht dhe kolonë.
    f(s) = 0  <=>  s është katror latin.
    """
    n = len(grid)
    rows = sum(n - len(set(r)) for r in grid)
    cols = sum(n - len({grid[i][j] for i in range(n)}) for j in range(n))
    return rows + cols


def is_latin(grid: list[list[int]]) -> bool:
    n = len(grid)
    ok_vals = all(1 <= v <= n for r in grid for v in r)
    return ok_vals and objective(grid) == 0


# ---------------------------------------------------------------------------
# Landscape
# ---------------------------------------------------------------------------

# Numri i katrorëve latinë të reduktuar R(n) (OEIS A000315). L(n) = n!(n-1)! R(n).
REDUCED = {1: 1, 2: 1, 3: 1, 4: 4, 5: 56, 6: 9408, 7: 16942080, 8: 535281401856,
           9: 377597570964258816, 10: 7580721483160132811489280,
           11: 5363937773277371298119673540771840}


def latin_count(n: int) -> int | None:
    if n not in REDUCED:
        return None
    return math.factorial(n) * math.factorial(n - 1) * REDUCED[n]


def sci(x: int) -> str:
    if x < 10**6:
        return f"{x:,}"
    e = len(str(x)) - 1
    return f"{x / 10**e:.3f}e{e}" if e < 300 else f"10^{math.log10(x):.1f}"


def landscape(n: int) -> dict[str, int | None]:
    d = n * n
    return {
        "R1: n^(n²)  (çdo qeli 1..n)": n ** d,
        "R2: (n!)^n  (çdo rresht permutacion)": math.factorial(n) ** n,
        "R2 + rreshti i parë fiks: (n!)^(n-1)": math.factorial(n) ** (n - 1),
        "Nyjet e pemës së plotë (b=n, d=n²): Σ n^i": (n ** (d + 1) - 1) // (n - 1) if n > 1 else 2,
        "Nyjet që IDDFS gjeneron pa prerje: Σ (d+1-i)·n^i": sum((d + 1 - i) * n ** i
                                                                 for i in range(d + 1)),
        "Zgjidhje (katrorë latinë) L(n)": latin_count(n),
        "Katrorë latinë të reduktuar R(n)": REDUCED.get(n),
    }


def exact_small_landscape(n: int) -> Counter:
    """Shpërndarja e f(s) mbi gjithë hapësirën R2 ((n!)^n gjendje), për n <= 4."""
    perms = list(permutations(range(1, n + 1)))
    dist: Counter = Counter()
    for rows in product(perms, repeat=n):
        dist[objective([list(r) for r in rows])] += 1
    return dist


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def print_grid(grid):
    w = len(str(len(grid)))
    for row in grid:
        print("   " + " ".join(str(v).rjust(w) for v in row))


def run(n, algo, symmetry, value_order, time_limit, verbose=True):
    s = LatinSquareSearch(n, symmetry, value_order, time_limit)
    t0 = time.perf_counter()
    try:
        ok = s.iddfs(verbose=verbose) if algo == "iddfs" else s.backtracking()
        status = "U GJET" if ok else "NUK KA ZGJIDHJE"
    except TimeLimitReached:
        ok, status = False, "TIME-LIMIT"
    dt = time.perf_counter() - t0
    if verbose:
        print(f"Statusi: {status} | nyje = {s.nodes:,} | backtracks = {s.backtracks:,} | koha = {dt:.3f}s")
        if ok:
            print_grid(s.grid)
            print(f"   Objective f(s) = {objective(s.grid)} | katror latin valid = {is_latin(s.grid)}")
    return ok, status, s, dt


def benchmark(time_limit):
    print(f"{'n':>3} | {'algoritmi':<13}{'simetria':<10}| {'statusi':<11}{'nyje':>14}{'koha (s)':>10}")
    print("-" * 66)
    for n in range(2, 9):
        for algo, sym in (("iddfs", "none"), ("iddfs", "row"), ("iddfs", "reduced"),
                          ("backtracking", "none")):
            ok, status, s, dt = run(n, algo, sym, "natural", time_limit, verbose=False)
            print(f"{n:>3} | {algo:<13}{sym:<10}| {status:<11}{s.nodes:>14,}{dt:>10.3f}")
        print("-" * 66)


def main():
    ap = argparse.ArgumentParser(description="Latin Square - IDDFS dhe Backtracking")
    ap.add_argument("n", type=int, nargs="?", default=5, help="rendi i katrorit (default 5)")
    ap.add_argument("--algo", choices=["iddfs", "backtracking", "both"], default="both")
    ap.add_argument("--symmetry", choices=["none", "row", "reduced"], default="reduced",
                    help="thyerja e simetrisë (default: reduced = rreshti dhe kolona e parë 1..n)")
    ap.add_argument("--value-order", choices=["natural", "cyclic"], default="natural",
                    help="renditja statike e vlerave: natural (1..n) ose cyclic")
    ap.add_argument("--time-limit", type=float, default=120.0)
    ap.add_argument("--landscape", action="store_true")
    ap.add_argument("--benchmark", action="store_true")
    args = ap.parse_args()
    n = args.n

    if args.benchmark:
        benchmark(args.time_limit)
        return

    if args.landscape:
        print(f"Landscape për n = {n}:")
        for k, v in landscape(n).items():
            print(f"   {k:<52} {sci(v) if v is not None else 'i panjohur'}")
        if n <= 4:
            print(f"\nLandscape ekzakt mbi R2 ((n!)^n = {math.factorial(n) ** n:,} gjendje):")
            dist = exact_small_landscape(n)
            total = sum(dist.values())
            for f_val in sorted(dist):
                print(f"   f = {f_val:>2}: {dist[f_val]:>8,} ({100 * dist[f_val] / total:6.3f}%)")
        return

    algos = ["iddfs", "backtracking"] if args.algo == "both" else [args.algo]
    for algo in algos:
        print(f"\n=== {algo.upper()}  n = {n}, simetria = {args.symmetry}, "
              f"renditja e vlerave = {args.value_order} ===")
        run(n, algo, args.symmetry, args.value_order, args.time_limit, verbose=True)


if __name__ == "__main__":
    main()
