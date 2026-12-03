"""
Verifikim i pavarur i berthames dhe i dorezimeve.

    python selftest.py

1. Shembulli i faqes se detyres: x = [0,1,2,4,5,3,6,8,9,7,6] -> torso 4, gjeresi 2.
2. Vleresuesi i shpejte (bitset + pema e eliminimit) kundrejt portit te kodit zyrtar
   te ESA-s, ne grafe te rastit, per cdo prag t.
3. Teorema e frontit: permutacioni i normalizuar e arrin t(w) = #{a > w} per cdo w
   (e kontrolluar me kodin zyrtar) dhe ka te njejtat vlera a.
4. Hypervolume kundrejt numerimit te drejtperdrejte te qelizave.
5. Zgjedhja e k pikave (DP) kundrejt kerkimit te plote.
6. Fshirja nga rrenja kthen permutacion; rifillimi nga nje pjese e saj jep te njejtin rend.
7. Dorezimet ne results/: saktesisht 20 vektore, te rivleresuar me kodin zyrtar dhe te
   krahasuar me score-in e ruajtur.
"""

import itertools
import json
import os

import numpy as np

import construct as K
import torso_core as C

HERE = os.path.dirname(os.path.abspath(__file__))


def random_graph(rng, n):
    p = rng.uniform(0.05, 0.5)
    edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < p]
    edges += [(i, i + 1) for i in range(n - 1)]             # i lidhur
    return C.Graph(n, edges)


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'GABIM'}] {name} {detail}")
    assert ok, name


def main():
    rng = np.random.default_rng(7)

    print("1. Shembulli i faqes se detyres")
    G = C.Graph(10, [(0, 1), (0, 2), (1, 6), (2, 8), (3, 8), (3, 9), (4, 5), (4, 6), (4, 7)])
    w, t = C.official_fitness(G, [0, 1, 2, 4, 5, 3, 6, 8, 9, 7, 6])
    check("torso 4, gjeresi 2", (G.n - t, w) == (4, 2), f"-> torso {G.n - t}, gjeresi {w}")

    print("2. Vleresuesi i shpejte kundrejt kodit zyrtar")
    cases = 0
    for _ in range(150):
        G = random_graph(rng, int(rng.integers(5, 45)))
        perm = rng.permutation(G.n)
        d, _ = C.eliminate(G, perm)
        for t in range(G.n):
            assert C.official_fitness(G, list(perm) + [t])[0] == max(d[t:])
            cases += 1
    check("d(u) dhe width per cdo t", True, f"({cases} vleresime ne 150 grafe)")

    print("3. Teorema e frontit")
    cases = 0
    for _ in range(150):
        G = random_graph(rng, int(rng.integers(5, 45)))
        perm = rng.permutation(G.n)
        a, valid = C.evaluate(G, perm)
        p2, a2 = C.normalize(perm, a)
        a3, _ = C.evaluate(G, p2)
        assert (a3 == a2).all()
        tw = C.t_of_width(a2)
        for w in range(G.n):
            t = int(tw[w])
            if t < G.n:
                assert C.official_fitness(G, list(p2) + [t])[0] <= w
                cases += 1
            # asnje prag me i vogel i permutacionit origjinal nuk eshte me i mire
            d, _ = C.eliminate(G, perm)
            raw = min((tt for tt in range(G.n) if max(d[tt:]) <= w), default=G.n)
            assert t <= raw
    check("renditja sipas a(u) arrin t(w) = #{a > w}", True, f"({cases} pika)")

    print("4. Hypervolume")
    for _ in range(200):
        n = int(rng.integers(4, 30))
        pts = [(int(rng.integers(0, n)), int(rng.integers(0, n))) for _ in range(int(rng.integers(1, 8)))]
        brute = sum(1 for w in range(n) for t in range(n) if any(pw <= w and pt <= t for pw, pt in pts))
        assert C.hypervolume(pts, n) == brute
    check("hypervolume = numri i qelizave te dominuara", True)

    print("5. Zgjedhja e k pikave")
    for _ in range(60):
        n = int(rng.integers(12, 40))
        ws = sorted(rng.choice(n, size=int(rng.integers(4, 10)), replace=False).tolist())
        ts = sorted(rng.choice(n, size=len(ws), replace=False).tolist(), reverse=True)
        pts = list(zip(ws, ts))
        k = int(rng.integers(1, 4))
        best = max(C.hypervolume(c, n) for c in itertools.combinations(pts, min(k, len(pts))))
        assert C.hypervolume(C.select_k(pts, n, k), n) == best
    check("DP = kerkimi i plote", True)

    print("6. Fshirja nga rrenja")
    G = C.Graph.load("easy")
    sw = K.Sweeper(G)
    perm = sw.run(K.RULE_FRONTIER, rng=np.random.default_rng(0))
    check("permutacion i vlefshem", sorted(perm.tolist()) == list(range(G.n)))
    sig = perm[::-1]
    again = sw.run(K.RULE_FRONTIER, rng=np.random.default_rng(0), start=sig[:G.n // 3])
    check("rifillimi nga 1/3 e fshirjes jep te njejtin rend", bool((again == perm).all()))

    print("7. Dorezimet")
    found = False
    for name in ("easy", "medium", "hard"):
        sub = os.path.join(HERE, "results", f"submission_{name}.json")
        if not os.path.exists(sub):
            continue
        found = True
        G = C.Graph.load(name)
        with open(sub) as f:
            data = json.load(f)[0]
        xs = data["decisionVector"]
        pts, score = C.verify_submission(G, xs)
        with open(os.path.join(HERE, "results", f"{name}_stats.json")) as f:
            saved = json.load(f)["final_score"]
        ok = (score == saved and len(xs) == C.MAX_SOLUTIONS and data["problem"] == C.PROBLEM_IDS[name]
              and all(len(x) == G.n + 1 and sorted(x[:-1]) == list(range(G.n)) for x in xs)
              and all(w <= C.MAX_TW or t == 0 for w, t in pts))
        check(f"{name}: {len(xs)} vektore, score zyrtar {score:,}", ok)
    if not found:
        print("  (nuk ka dorezime ne results/ - ekzekuto run_all.py)")
    print("Te gjitha kontrollet kaluan.")


if __name__ == "__main__":
    main()
