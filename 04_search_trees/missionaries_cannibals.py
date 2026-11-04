"""
Search Tree - Missionaries and Cannibals
========================================
Gjendja:   (M, C, B) = numri i misionarëve dhe kanibalëve në bregun e MAJTË,
           B = 1 nëse barka është në bregun e majtë, 0 nëse në të djathtin.
Fillimi:   (3, 3, 1)         Goal: (0, 0, 0)
Veprimet:  barka bart 1 ose 2 persona:  1M, 2M, 1C, 2C, 1M1C
Constraint: në asnjë breg misionarët (nëse ka) nuk guxojnë të jenë më pak se kanibalët.
Kosto:     1 për çdo kalim të lumit

Përdorimi:  python missionaries_cannibals.py [--dup graph|path] [--depth 11]
"""

from __future__ import annotations

import argparse
from pathlib import Path

from search_tree import Problem, build_tree, report_searches, tree_stats, write_outputs

BOAT_LOADS = ((1, 0, "1M"), (2, 0, "2M"), (0, 1, "1C"), (0, 2, "2C"), (1, 1, "1M1C"))


class MissionariesCannibals(Problem):
    name = "Missionaries and Cannibals"

    def __init__(self, m=3, c=3):
        self.M, self.C = m, c

    def initial_state(self):
        return (self.M, self.C, 1)

    def safe(self, m, c) -> bool:
        left_ok = m == 0 or m >= c
        right_ok = (self.M - m) == 0 or (self.M - m) >= (self.C - c)
        return left_ok and right_ok

    def successors(self, s):
        m, c, b = s
        sign = -1 if b == 1 else 1           # barka largohet nga bregu ku ndodhet
        for dm, dc, name in BOAT_LOADS:
            nm, nc = m + sign * dm, c + sign * dc
            if 0 <= nm <= self.M and 0 <= nc <= self.C:      # ka mjaft persona për t'u nisur
                yield name, (nm, nc, 1 - b), self.safe(nm, nc)

    def goal_test(self, s):
        return s == (0, 0, 0)

    def label(self, s):
        m, c, b = s
        return f"({m},{c},{b})\n{'B' if b else ' '}{m}M{c}C|{self.M - m}M{self.C - c}C{' ' if b else 'B'}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dup", choices=["graph", "path"], default="graph")
    ap.add_argument("--depth", type=int, default=11)
    args = ap.parse_args()

    pb = MissionariesCannibals()
    root, nodes = build_tree(pb, args.depth, args.dup)
    st = tree_stats(nodes)
    out = Path(__file__).resolve().parent / "output"
    stem = "missionaries_cannibals_tree" + ("" if args.dup == "graph" else f"_{args.dup}")
    files = write_outputs(root, pb, out, stem,
                          f"Missionaries & Cannibals: pema e kërkimit (eliminim: {args.dup})",
                          ) if st["nodes"] <= 400 else []

    print("=" * 70)
    print("MISSIONARIES AND CANNIBALS - Search Tree")
    print("=" * 70)
    print("Notacioni: (M,C,B) në bregun e majtë; 'B' tregon anën ku është barka.")
    print(f"Eliminimi i gjendjeve të përsëritura: {args.dup}")
    print(f"Nyje në pemë: {st['nodes']}  | sipas thellësisë: {st['by_depth']}")
    print(f"Sipas statusit: {st['by_status']}  | b mesatar = {st['avg_branching']:.2f}")
    for g in st["goals"][:3]:
        path = g.path()
        print(f"Goal #{g.id} në thellësinë {g.depth}:")
        print("   " + " -> ".join(f"({n.state[0]},{n.state[1]},{n.state[2]})" for n in path))
        print("   veprimet: " + ", ".join(n.action for n in path[1:]))
    if len(st["goals"]) > 3:
        print(f"... gjithsej {len(st['goals'])} nyje goal")
    print("\n" + report_searches(root, args.depth, show_order=st["nodes"] <= 80))

    legal = [(m, c, b) for m in range(4) for c in range(4) for b in (0, 1) if pb.safe(m, c)]
    print("\nLandscape:")
    print(f"   Gjendje sintaksore (M,C,B): 4·4·2 = 32")
    print(f"   Gjendje legale (pa ngrënie):        {len(legal)}")
    reach, stack = {pb.initial_state()}, [pb.initial_state()]
    while stack:
        for _, t, ok in pb.successors(stack.pop()):
            if ok and t not in reach:
                reach.add(t)
                stack.append(t)
    print(f"   Gjendje legale të arritshme nga (3,3,1): {len(reach)}")
    print(f"   Pema e plotë pa eliminim, b<=5, d=11: <= {sum(5 ** i for i in range(12)):,} nyje")
    if files:
        print("\nFajllat: " + ", ".join(str(f.relative_to(out.parent)) for f in files))


if __name__ == "__main__":
    main()
