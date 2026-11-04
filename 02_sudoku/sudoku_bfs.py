"""
Detyra 2 - Sudoku Solver
========================
Teknika: Breadth First Search (BFS) me Backtracking (kërkim i painformuar).

Pema e kërkimit:
  * nyja (state)  = tabela 9x9 e mbushur pjesërisht
  * rrënja        = enigma fillestare
  * niveli d      = qeliza e d-të bosh (rend fiks: rresht pas rreshti) merr vlerë
  * veprimet      = vendos vlerën v ∈ {1..9} në qelinë e radhës
  * goal test     = s'ka më qeli bosh (dhe asnjë constraint nuk shkelet -> f(s) = 0)

"Backtracking" në BFS: para se të krijohet fëmija, kontrollohet konsistenca
(rreshti, kolona, kutia 3x3). Fëmijët që shkelin një constraint nuk futen në
radhë (queue) - dega braktiset menjëherë. Nyjet pa asnjë fëmijë të vlefshëm
janë "dead ends" (rrugë pa dalje) dhe nuk vazhdohen më.

Përdorimi:
    python sudoku_bfs.py                         # zgjidh të gjitha nivelet (easy, medium, hard)
    python sudoku_bfs.py --level hard            # vetëm një nivel
    python sudoku_bfs.py --puzzle 53..7....6..195...  (81 karaktere)
    python sudoku_bfs.py --compare               # krahaso BFS me DFS-backtracking
    python sudoku_bfs.py --landscape             # llogarit landscape për secilën enigmë
    python sudoku_bfs.py --analyze               # uniciteti + niveli (counting/cross-hatching)
    python sudoku_bfs.py --variant x             # X-Sudoku (zgjerim; edhe: --variant hyper)
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from collections import deque
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
LEVELS = ("easy", "medium", "hard")
DIGITS = range(1, 10)

# UNITS = njësitë AllDifferent; PEERS[c] = qelitë që ndajnë të paktën një njësi me c.
# Klasike: 9 rreshta + 9 kolona + 9 kuti = 27 njësi (20 peers për qeli).
# Variantet nga sudoku-space.com (zgjerim, opsioni --variant):
#   x     : + 2 diagonalet kryesore                      (X-Sudoku)
#   hyper : + 4 kuti shtesë 3x3 me fillim në (1,1), (1,5), (5,1), (5,5)   (Hyper Sudoku)
VARIANTS = ("classic", "x", "hyper")
PEERS: list[tuple[int, ...]] = []
UNITS: list[list[int]] = []


def set_variant(variant: str = "classic") -> None:
    """Ndërton UNITS dhe PEERS për variantin e dhënë (ndryshon listat në vend)."""
    units = [[r * 9 + k for k in range(9)] for r in range(9)]
    units += [[r * 9 + k for r in range(9)] for k in range(9)]
    units += [[(br + r) * 9 + bk + k for r in range(3) for k in range(3)]
              for br in (0, 3, 6) for bk in (0, 3, 6)]
    if variant == "x":
        units += [[i * 9 + i for i in range(9)], [i * 9 + 8 - i for i in range(9)]]
    elif variant == "hyper":
        units += [[(br + r) * 9 + bk + k for r in range(3) for k in range(3)]
                  for br in (1, 5) for bk in (1, 5)]
    elif variant != "classic":
        raise ValueError(variant)
    UNITS[:] = units
    PEERS[:] = [tuple(sorted({j for u in units if c in u for j in u} - {c})) for c in range(81)]


set_variant("classic")


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------

def parse(text: str) -> bytes:
    cells = [ch for ch in text.strip() if ch.isdigit() or ch == "."]
    if len(cells) != 81:
        raise ValueError(f"Enigma duhet të ketë 81 qeli, ka {len(cells)}")
    return bytes(0 if ch in ".0" else int(ch) for ch in cells)


def load_level(level: str) -> list[tuple[str, bytes]]:
    path = HERE / "puzzles" / f"{level}.txt"
    puzzles, comment = [], ""
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            comment = line.lstrip("# ")
            continue
        puzzles.append((comment, parse(line)))
    return puzzles


def show(grid: bytes) -> str:
    out = []
    for r in range(9):
        if r and r % 3 == 0:
            out.append("------+-------+------")
        row = [str(grid[r * 9 + k]) if grid[r * 9 + k] else "." for k in range(9)]
        out.append(" ".join(row[0:3]) + " | " + " ".join(row[3:6]) + " | " + " ".join(row[6:9]))
    return "\n".join(out)


def side_by_side(a: str, b: str, gap: str = "      ") -> str:
    return "\n".join(x + gap + y for x, y in zip(a.splitlines(), b.splitlines()))


# ---------------------------------------------------------------------------
# Objective function
# ---------------------------------------------------------------------------

def objective(grid: bytes) -> int:
    """f(s) = Σ_{u ∈ 27 njësi} (9 - |vlerat e ndryshme në u|)  +  #qelizat bosh

    Për tabelë të plotë: f(s) = numri i "përsëritjeve" në rreshta/kolona/kuti.
    f(s) = 0  <=>  s është zgjidhje e Sudoku-s.
    """
    empty = grid.count(0)
    dup = 0
    for unit in UNITS:
        vals = [grid[c] for c in unit if grid[c]]
        dup += len(vals) - len(set(vals))
    return dup + empty


def is_consistent(grid: bytes) -> bool:
    """Asnjë vlerë e përsëritur në asnjë njësi (vlen edhe për tabela të pjesshme)."""
    for unit in UNITS:
        vals = [grid[c] for c in unit if grid[c]]
        if len(vals) != len(set(vals)):
            return False
    return True


def respects_givens(puzzle: bytes, solution: bytes) -> bool:
    return all(p == 0 or p == s for p, s in zip(puzzle, solution))


# ---------------------------------------------------------------------------
# BFS me Backtracking
# ---------------------------------------------------------------------------

class SearchStats:
    def __init__(self):
        self.generated = 1      # nyjet e krijuara (përfshirë rrënjën)
        self.expanded = 0       # nyjet e zgjeruara (të nxjerra nga queue dhe të zhvilluara)
        self.pruned = 0         # fëmijë të refuzuar sepse shkelin constraints (backtracking)
        self.dead_ends = 0      # nyje pa asnjë fëmijë të vlefshëm
        self.max_frontier = 1   # madhësia maksimale e queue (memoria)
        self.time = 0.0
        self.nodes_per_level: list[int] = []

    def row(self) -> str:
        return (f"gjeneruar={self.generated:,}  zgjeruar={self.expanded:,}  "
                f"prerë={self.pruned:,}  dead-ends={self.dead_ends:,}  "
                f"max_frontier={self.max_frontier:,}  koha={self.time:.3f}s")


class FrontierLimit(Exception):
    pass


def bfs_solve(puzzle: bytes, max_frontier: int = 6_000_000) -> tuple[bytes | None, SearchStats]:
    """BFS klasik me radhë FIFO. Rendi i qelizave: rresht pas rreshti (statik)."""
    stats = SearchStats()
    t0 = time.perf_counter()
    if not is_consistent(puzzle):
        stats.time = time.perf_counter() - t0
        return None, stats

    empties = [c for c in range(81) if puzzle[c] == 0]   # variablat, në rend fiks
    depth_goal = len(empties)
    if depth_goal == 0:
        return puzzle, stats

    frontier: deque[tuple[bytes, int]] = deque([(puzzle, 0)])
    stats.nodes_per_level = [1] + [0] * depth_goal

    while frontier:
        state, depth = frontier.popleft()                 # FIFO -> breadth first
        stats.expanded += 1
        cell = empties[depth]
        used = {state[p] for p in PEERS[cell]}
        children = 0
        for v in DIGITS:                                  # domain {1..9}
            if v in used:                                 # shkelet një constraint ->
                stats.pruned += 1                         #   backtrack (dega nuk krijohet)
                continue
            child = bytearray(state)
            child[cell] = v
            child = bytes(child)
            stats.generated += 1
            stats.nodes_per_level[depth + 1] += 1
            children += 1
            if depth + 1 == depth_goal:                   # goal test në gjenerim (AIMA)
                stats.time = time.perf_counter() - t0
                return child, stats
            frontier.append((child, depth + 1))
        if children == 0:
            stats.dead_ends += 1
        if len(frontier) > stats.max_frontier:
            stats.max_frontier = len(frontier)
            if stats.max_frontier > max_frontier:
                stats.time = time.perf_counter() - t0
                raise FrontierLimit(stats)

    stats.time = time.perf_counter() - t0
    return None, stats


# ---------------------------------------------------------------------------
# DFS me Backtracking (vetëm për krahasim me BFS)
# ---------------------------------------------------------------------------

def dfs_solve(puzzle: bytes) -> tuple[bytes | None, SearchStats]:
    stats = SearchStats()
    t0 = time.perf_counter()
    grid = bytearray(puzzle)
    empties = [c for c in range(81) if puzzle[c] == 0]

    def rec(depth: int) -> bool:
        if depth == len(empties):
            return True
        stats.expanded += 1
        cell = empties[depth]
        used = {grid[p] for p in PEERS[cell]}
        children = 0
        for v in DIGITS:
            if v in used:
                stats.pruned += 1
                continue
            grid[cell] = v
            stats.generated += 1
            children += 1
            if rec(depth + 1):
                return True
            grid[cell] = 0
        if children == 0:
            stats.dead_ends += 1
        return False

    stats.max_frontier = len(empties)       # memoria O(d): vetëm shtegu aktual
    ok = rec(0) if is_consistent(puzzle) else False
    stats.time = time.perf_counter() - t0
    return (bytes(grid) if ok else None), stats


# ---------------------------------------------------------------------------
# Analiza e vështirësisë (kriteri i niveleve)
# ---------------------------------------------------------------------------
# sudoku-space.com (linku në tekstin e detyrës) përshkruan dy teknika bazë:
#   * counting       - një qeli ka vetëm një numër të mundshëm      ("naked single")
#   * cross-hatching - një numër ka vetëm një vend të mundshëm në një
#                      rresht/kolonë/rajon                          ("hidden single")
# Kriteri i niveleve:
#   EASY   - zgjidhet plotësisht me këto dy teknika, >= 30 numra të dhënë
#   MEDIUM - zgjidhet plotësisht me këto dy teknika, 22-29 numra të dhënë
#   HARD   - NUK zgjidhet me këto dy teknika (kërkon kërkim / provë-gabim)

def logic_solve(puzzle: bytes) -> tuple[int, int, int]:
    """Zbaton vetëm 'counting' dhe 'cross-hatching'.
    Kthen (qelitë që mbeten bosh, hapa counting, hapa cross-hatching)."""
    g = bytearray(puzzle)
    counting = hatching = 0
    progress = True
    while progress:
        progress = False
        for c in range(81):
            if g[c] == 0:
                cand = set(DIGITS) - {g[p] for p in PEERS[c]}
                if len(cand) == 1:
                    g[c] = cand.pop()
                    counting += 1
                    progress = True
        for unit in UNITS:
            present = {g[c] for c in unit}
            for v in DIGITS:
                if v in present:
                    continue
                spots = [c for c in unit if g[c] == 0 and v not in {g[p] for p in PEERS[c]}]
                if len(spots) == 1:
                    g[spots[0]] = v
                    present.add(v)
                    hatching += 1
                    progress = True
    return g.count(0), counting, hatching


def count_solutions(puzzle: bytes, limit: int = 2) -> int:
    """Numëron zgjidhjet (ndalon te 'limit'); përdoret për të verifikuar unicitetin."""
    g = bytearray(puzzle)
    found = 0

    def rec():
        nonlocal found
        best = None
        for c in range(81):
            if g[c] == 0:
                cand = [v for v in DIGITS if v not in {g[p] for p in PEERS[c]}]
                if best is None or len(cand) < len(best[1]):
                    best = (c, cand)
        if best is None:
            found += 1
            return
        for v in best[1]:
            g[best[0]] = v
            rec()
            g[best[0]] = 0
            if found >= limit:
                return

    rec()
    return found


def classify(puzzle: bytes) -> str:
    left, _, _ = logic_solve(puzzle)
    if left:
        return "hard"
    return "easy" if 81 - puzzle.count(0) >= 30 else "medium"


# ---------------------------------------------------------------------------
# Landscape
# ---------------------------------------------------------------------------

def sci(x: int) -> str:
    if x < 10**6:
        return f"{x:,}"
    e = len(str(x)) - 1
    return f"{x / 10**e:.3f}e{e}"


def landscape(puzzle: bytes) -> dict[str, int]:
    k = puzzle.count(0)
    rows_perm = 1
    for r in range(9):
        missing = sum(1 for c in range(r * 9, r * 9 + 9) if puzzle[c] == 0)
        rows_perm *= math.factorial(missing)
    return {
        "Qeliza bosh k (variablat)": k,
        "R1: 9^k  (çdo qeli bosh 1..9)": 9 ** k,
        "R2: Π (m_r)!  (çdo rresht = permutacion)": rows_perm,
        "Nyjet e pemës së plotë Σ_{i=0..k} 9^i": (9 ** (k + 1) - 1) // 8,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def solve_and_report(name: str, puzzle: bytes, algo: str = "bfs", max_frontier: int = 6_000_000,
                     verbose: bool = True):
    givens = 81 - puzzle.count(0)
    try:
        sol, st = (bfs_solve(puzzle, max_frontier) if algo == "bfs" else dfs_solve(puzzle))
        status = "ZGJIDHUR" if sol else "PA ZGJIDHJE"
    except FrontierLimit as e:
        sol, st, status = None, e.args[0], "MEMORIA (frontier) E TEJKALUAR"
    if verbose:
        print(f"\n--- {name}  ({givens} të dhëna, {81 - givens} qeli bosh) [{algo.upper()}] ---")
        if sol:
            print(side_by_side(show(puzzle), show(sol)))
            print(f"Objective f(s) = {objective(sol)}  | valid = "
                  f"{objective(sol) == 0 and respects_givens(puzzle, sol)}")
        print(f"Statusi: {status}")
        print("Statistika: " + st.row())
    return sol, st, status


def main():
    ap = argparse.ArgumentParser(description="Sudoku Solver - BFS me Backtracking")
    ap.add_argument("--level", choices=[*LEVELS, "all"], default="all")
    ap.add_argument("--variant", choices=VARIANTS, default="classic",
                    help="classic (default) | x (X-Sudoku) | hyper (Hyper Sudoku) - "
                         "variantet nga sudoku-space.com; lexohen nga puzzles/variant_<v>.txt")
    ap.add_argument("--puzzle", help="enigmë si string me 81 karaktere (0 ose . = bosh)")
    ap.add_argument("--max-frontier", type=int, default=6_000_000,
                    help="kufiri i memories për queue-n e BFS (default 6,000,000 nyje)")
    ap.add_argument("--compare", action="store_true", help="krahaso BFS me DFS-backtracking")
    ap.add_argument("--landscape", action="store_true", help="llogarit landscape-in")
    ap.add_argument("--analyze", action="store_true",
                    help="verifiko unicitetin dhe nivelin (counting + cross-hatching)")
    args = ap.parse_args()

    set_variant(args.variant)
    if args.puzzle:
        items = [("custom", "Enigmë nga përdoruesi", parse(args.puzzle))]
    elif args.variant != "classic":
        items = [(args.variant, c, p) for c, p in load_level(f"variant_{args.variant}")]
    else:
        levels = LEVELS if args.level == "all" else (args.level,)
        items = [(lvl, c, p) for lvl in levels for c, p in load_level(lvl)]

    if args.analyze:
        print(f"{'Niveli':<8}{'të dh.':>7}{'zgjidhje':>10}{'counting':>10}{'cross-h.':>10}"
              f"{'mbeten':>8}   {'klasifikimi':<12} burimi")
        print("-" * 100)
        for lvl, comment, pz in items:
            left, cnt, hatch = logic_solve(pz)
            nsol = count_solutions(pz)
            cls = classify(pz)
            flag = "✓" if cls == lvl or lvl not in LEVELS else "✗"
            print(f"{lvl:<8}{81 - pz.count(0):>7}{('1 (unike)' if nsol == 1 else '>1'):>10}"
                  f"{cnt:>10}{hatch:>10}{left:>8}   {cls:<10}{flag}  {comment[:40]}")
        return

    if args.landscape:
        for lvl, comment, pz in items:
            print(f"\n[{lvl.upper()}] {comment}")
            for k, v in landscape(pz).items():
                print(f"   {k:<45} {sci(v)}")
        print("\nReferencë: numri i të gjitha tabelave valide 9x9 = 6,670,903,752,021,072,936,960 "
              "≈ 6.671e21 (Felgenhauer & Jarvis, 2005)")
        return

    if args.compare:
        print(f"{'Niveli':<8}{'të dh.':>7} | {'BFS gjeneruar':>14}{'BFS max_frontier':>18}{'BFS koha':>10}"
              f" | {'DFS gjeneruar':>14}{'DFS koha':>10}")
        print("-" * 90)
        for lvl, comment, pz in items:
            _, sb, stat_b = solve_and_report(comment, pz, "bfs", args.max_frontier, verbose=False)
            _, sd, _ = solve_and_report(comment, pz, "dfs", verbose=False)
            flag = "" if stat_b == "ZGJIDHUR" else " *"
            print(f"{lvl:<8}{81 - pz.count(0):>7} | {sb.generated:>14,}{sb.max_frontier:>18,}"
                  f"{sb.time:>9.3f}s{flag} | {sd.generated:>14,}{sd.time:>9.3f}s")
        return

    for lvl, comment, pz in items:
        solve_and_report(f"[{lvl.upper()}] {comment}", pz, "bfs", args.max_frontier)


if __name__ == "__main__":
    main()
