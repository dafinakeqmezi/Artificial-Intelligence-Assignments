"""
Search Tree - 8-Puzzle
======================
Gjendja:   tuple me 9 elemente (rresht pas rreshti), 0 = hapësira bosh
Veprimet:  lëvizja e hapësirës bosh: U (lart), D (poshtë), L (majtas), R (djathtas)
Goal:      1 2 3 / 4 5 6 / 7 8 _
Kosto:     1 për çdo lëvizje

Përdorimi:  python eight_puzzle.py [--depth 4] [--dup path|graph|none]
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from search_tree import Problem, build_tree, report_searches, tree_stats, write_outputs

MOVES = (("U", -1, 0), ("D", 1, 0), ("L", 0, -1), ("R", 0, 1))


class EightPuzzle(Problem):
    name = "8-Puzzle"

    def __init__(self, start=(1, 5, 2, 4, 0, 3, 7, 8, 6), goal=(1, 2, 3, 4, 5, 6, 7, 8, 0)):
        self.start, self.goal = tuple(start), tuple(goal)

    def initial_state(self):
        return self.start

    def successors(self, s):
        z = s.index(0)
        r, c = divmod(z, 3)
        for name, dr, dc in MOVES:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 3 and 0 <= nc < 3:          # veprimi është i aplikueshëm
                t = list(s)
                nz = nr * 3 + nc
                t[z], t[nz] = t[nz], t[z]
                yield name, tuple(t), True

    def goal_test(self, s):
        return s == self.goal

    def label(self, s):
        cell = lambda v: "_" if v == 0 else str(v)
        return "\n".join(" ".join(cell(v) for v in s[r * 3:r * 3 + 3]) for r in range(3))


def solvable(s) -> bool:
    tiles = [v for v in s if v]
    inv = sum(1 for i in range(8) for j in range(i + 1, 8) if tiles[i] > tiles[j])
    return inv % 2 == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--depth", type=int, default=4)
    ap.add_argument("--dup", choices=["none", "path", "graph"], default="path")
    args = ap.parse_args()

    pb = EightPuzzle()
    root, nodes = build_tree(pb, args.depth, args.dup)
    st = tree_stats(nodes)
    out = Path(__file__).resolve().parent / "output"
    files = write_outputs(root, pb, out, "eight_puzzle_tree",
                          f"8-Puzzle: pema e kërkimit deri në thellësinë {args.depth} "
                          f"(eliminim: {args.dup})")

    print("=" * 70)
    print("8-PUZZLE - Search Tree")
    print("=" * 70)
    print("Gjendja fillestare:            Goal:")
    for a, b in zip(pb.label(pb.start).splitlines(), pb.label(pb.goal).splitlines()):
        print(f"   {a}                        {b}")
    print(f"E zgjidhshme (inversione çift): {solvable(pb.start)}")
    print(f"\nNyje në pemë: {st['nodes']}  | sipas thellësisë: {st['by_depth']}")
    print(f"Sipas statusit: {st['by_status']}  | b mesatar = {st['avg_branching']:.2f}")
    for g in st["goals"]:
        print(f"Goal #{g.id} në thellësinë {g.depth}, veprimet: "
              f"{' '.join(n.action for n in g.path()[1:])}")
    print("\n" + report_searches(root, args.depth))
    print("\nLandscape:")
    print(f"   Gjendje të mundshme 9!            = {math.factorial(9):,}")
    print(f"   Gjendje të arritshme 9!/2          = {math.factorial(9) // 2:,}")
    print(f"   Pema pa eliminim (b<=4) deri d={args.depth}: <= {sum(4 ** i for i in range(args.depth + 1)):,} nyje")
    print("\nFajllat: " + ", ".join(str(f.relative_to(out.parent)) for f in files))


if __name__ == "__main__":
    main()
