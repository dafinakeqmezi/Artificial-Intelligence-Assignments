"""
Search Tree - Rotating Workforce Scheduling (RWS)
=================================================
Problemi (Musliu, Gärtner & Slany, 2002): gjej një orar ciklik javor për n punëtorë.
Orari është matricë n x 7; rreshti i i-të është java e i-të e ciklit. Punëtori që
sot punon sipas rreshtit i, javën tjetër punon sipas rreshtit i+1 (dhe pas rreshtit
të fundit kthehet te i pari). Pra i gjithë orari lexohet si një varg ciklik me 7n ditë.

Instanca e vogël (e zgjedhur që pema të mund të vizatohet):
  * n = 3 punëtorë (cikël 3-javor), ndërrimet: D (ditë), N (natë), - (pushim)
  * Kërkesat (temporal requirements): çdo ditë 1 x D dhe 1 x N  -> 1 punëtor pushon
  * Blloqet e punës (ditë pune rresht):   3 .. 5
  * Blloqet e pushimit:                   1 .. 2
  * Maksimum 3 net rresht (N)
  * Sekuencë e ndaluar: N -> D (pas natës nuk fillohet ndërrimi i ditës)

Reprezentimi i përdorur për pemën:
  * nivel d = dita d e javës (E hënë .. E diel), d = 1..7
  * veprim  = caktimi i kolonës d: një permutacion i {D, N, -} për 3 rreshtat
              (kërkesat ditore plotësohen automatikisht nga reprezentimi)
  * nyjet që shkelin një constraint (të kontrollueshëm në atë moment) priten

Përdorimi:  python rotating_workforce.py [--render-depth 2]
"""

from __future__ import annotations

import argparse
import math
from itertools import permutations
from pathlib import Path

from search_tree import (INVALID, Problem, build_tree, tree_bfs, tree_dfs, tree_iddfs,
                         tree_stats, write_outputs)

DAYS = ("Hë", "Ma", "Më", "En", "Pr", "Sh", "Di")
SHIFTS = "DN-"
COLUMNS = sorted({"".join(p) for p in permutations(SHIFTS)})   # 6 permutacione


class RotatingWorkforce(Problem):
    name = "Rotating Workforce Scheduling"

    def __init__(self, employees=3, work=(3, 5), off=(1, 2), max_nights=3,
                 forbidden=("ND",)):
        self.n = employees
        self.work_min, self.work_max = work
        self.off_min, self.off_max = off
        self.max_nights = max_nights
        self.forbidden = set(forbidden)

    def initial_state(self):
        return ()                                    # asnjë ditë e caktuar

    def rows(self, state) -> list[str]:
        return ["".join(col[e] for col in state) for e in range(self.n)]

    # ---------------------------------------------------------- constraints
    def _prefix_ok(self, row: str) -> bool:
        """Kontrollet që mund të bëhen në një rresht të pjesshëm (prefiks)."""
        for a, b in zip(row, row[1:]):
            if a + b in self.forbidden:
                return False
        blocks = _blocks(row)
        for k, blk in enumerate(blocks):
            is_off = blk[0] == "-"
            hi = self.off_max if is_off else self.work_max
            lo = self.off_min if is_off else self.work_min
            if len(blk) > hi:
                return False
            # blloku i parë mund të vazhdojë nga java paraprake, i fundit mund të
            # vazhdojë më tej -> kufiri i poshtëm kontrollohet vetëm te blloqet e mbyllura
            if 0 < k < len(blocks) - 1 and len(blk) < lo:
                return False
            if not is_off and _max_run(blk, "N") > self.max_nights:
                return False
        return True

    def cyclic_ok(self, seq: str) -> bool:
        """Kontrolli i plotë i vargut ciklik (kur të 7 ditët janë caktuar)."""
        L = len(seq)
        if any(seq[i] + seq[(i + 1) % L] in self.forbidden for i in range(L)):
            return False
        if "-" not in seq or set(seq) == {"-"}:
            return False
        s = next(i for i in range(L) if (seq[i] == "-") != (seq[i - 1] == "-"))
        for blk in _blocks(seq[s:] + seq[:s]):
            if blk[0] == "-":
                if not self.off_min <= len(blk) <= self.off_max:
                    return False
            elif not (self.work_min <= len(blk) <= self.work_max) or \
                    _max_run(blk, "N") > self.max_nights:
                return False
        return True

    def consistent(self, state) -> bool:
        rows = self.rows(state)
        if not all(self._prefix_ok(r) for r in rows):
            return False
        if len(state) == 7:
            return self.cyclic_ok("".join(rows))
        return True

    # ------------------------------------------------------------- problem
    def successors(self, state):
        if len(state) == 7:
            return
        for col in COLUMNS:
            new = state + (col,)
            yield col, new, self.consistent(new)

    def goal_test(self, state):
        return len(state) == 7 and self.consistent(state)

    def label(self, state):
        return "\n".join(r.ljust(7, ".") for r in self.rows(state))

    def objective(self, state) -> int:
        """f(s) = numri i shkeljeve të constraints (0 <=> orar valid)."""
        rows = self.rows(state)
        seq = "".join(rows)
        L = len(seq)
        v = sum(seq[i] + seq[(i + 1) % L] in self.forbidden for i in range(L))
        s = next((i for i in range(L) if (seq[i] == "-") != (seq[i - 1] == "-")), 0)
        for blk in _blocks(seq[s:] + seq[:s]):
            lo, hi = ((self.off_min, self.off_max) if blk[0] == "-"
                      else (self.work_min, self.work_max))
            v += max(0, lo - len(blk)) + max(0, len(blk) - hi)
            if blk[0] != "-":
                v += max(0, _max_run(blk, "N") - self.max_nights)
        for d in range(7):                           # kërkesat ditore
            col = [r[d] for r in rows]
            v += abs(col.count("D") - 1) + abs(col.count("N") - 1)
        return v


def _blocks(s: str) -> list[str]:
    out, cur = [], ""
    for ch in s:
        if cur and (ch == "-") != (cur[-1] == "-"):
            out.append(cur)
            cur = ""
        cur += ch
    if cur:
        out.append(cur)
    return out


def _max_run(s: str, ch: str) -> int:
    best = run = 0
    for c in s:
        run = run + 1 if c == ch else 0
        best = max(best, run)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render-depth", type=int, default=2,
                    help="thellësia deri ku vizatohet pema e plotë (default 2)")
    args = ap.parse_args()

    pb = RotatingWorkforce()
    root, nodes = build_tree(pb, 7, "none")
    st = tree_stats(nodes)
    out = Path(__file__).resolve().parent / "output"

    files = write_outputs(root, pb, out, "rotating_workforce_tree_top",
                          f"RWS: pema e kërkimit, nivelet 0-{args.render_depth} "
                          f"(veprimi = kolona e ditës: rreshti1 rreshti2 rreshti3)",
                          include=lambda n: n.depth <= args.render_depth)
    # Pema e PLOTË (të gjitha 3,931 nyjet, përfshirë ato të prera) - TXT dhe DOT.
    # Figura PNG do të ishte e palexueshme me kaq shumë nyje.
    files += write_outputs(root, pb, out, "rotating_workforce_tree_full",
                           "RWS: pema e plotë e kërkimit", png=False)
    # Pema e zgjidhjeve: vetëm nyjet që ndodhen në një shteg nga rrënja te një goal.
    on_goal_path = set()
    for g in st["goals"]:
        on_goal_path.update(n.id for n in g.path())
    files += write_outputs(root, pb, out, "rotating_workforce_tree_solutions",
                           f"RWS: nëntema e pemës që përmban të gjitha {len(st['goals'])} zgjidhjet",
                           include=lambda n: n.id in on_goal_path, font=8)

    dfs_order, dfs_goal, _ = tree_dfs(root)
    visited = set(dfs_order)
    files += write_outputs(root, pb, out, "rotating_workforce_tree_dfs",
                           "RWS: pjesa e pemës që DFS (me backtracking) viziton deri te zgjidhja e parë",
                           include=lambda n: n.id in visited)

    print("=" * 70)
    print("ROTATING WORKFORCE SCHEDULING - Search Tree")
    print("=" * 70)
    print(f"Instanca: {pb.n} punëtorë, ndërrime D/N, kërkesa 1D + 1N në ditë, "
          f"punë {pb.work_min}-{pb.work_max}, pushim {pb.off_min}-{pb.off_max}, "
          f"max {pb.max_nights} net, ndalohet {', '.join(pb.forbidden)}")
    print(f"Veprimet (kolonat e mundshme): {COLUMNS}")
    print(f"\nPema e plotë (me prerje): {st['nodes']:,} nyje")
    print("   sipas thellësisë:", st["by_depth"])
    print("   sipas statusit:  ", st["by_status"])
    print(f"   zgjidhje (goal):  {len(st['goals'])}  "
          f"(= {len(st['goals']) // pb.n} të ndryshme pa rrotullimet e ciklit)")

    g = dfs_goal
    print(f"\nZgjidhja e parë e DFS (nyja #{g.id}), f(s) = {pb.objective(g.state)}:")
    print("          " + "  ".join(DAYS))
    for e, r in enumerate(pb.rows(g.state)):
        print(f"   Java {e + 1}: " + "   ".join(r))

    bfs_order, bfs_goal, bfs_mem = tree_bfs(root)
    its, _ = tree_iddfs(root, 7)
    print("\nKërkimet e painformuara mbi këtë pemë:")
    print(f"   BFS  : {len(bfs_order):,} vizita, max frontier = {bfs_mem:,}")
    print(f"   DFS  : {len(dfs_order):,} vizita")
    print(f"   IDDFS: {len(its)} iteracione, {sum(len(o) for _, o in its):,} vizita")

    print("\nLandscape:")
    print(f"   R1: çdo qeli ∈ {{D,N,-}}:  3^(7n) = 3^21 = {3 ** 21:,}")
    print(f"   R2: çdo kolonë permutacion: 6^7 = {6 ** 7:,}")
    print(f"   Pema e plotë pa prerje (b=6, d=7): Σ 6^i = {sum(6 ** i for i in range(8)):,} nyje")
    pruned = st["by_status"].get(INVALID, 0)
    print(f"   Pema me backtracking: {st['nodes']:,} nyje ({pruned:,} të prera si ilegale)")
    print("\nFajllat: " + ", ".join(str(f.relative_to(out.parent)) for f in files))


if __name__ == "__main__":
    main()
