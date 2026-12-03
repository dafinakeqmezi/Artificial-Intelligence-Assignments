"""
Torso Decompositions - ekzekutimi i te gjitha fazave me rend:

    0. baseline            (permutacion i rastit, min-degree)
    1. heuristika greedy + HILL CLIMBING
    2. GRASP               (ndertim greedy i randomizuar + hill climbing)
    3. SIMULATED ANNEALING
    4. ALGORITEM EVOLUTIV  (gjenetik me nisha dhe ishuj)
    5. NEUROEVOLUCION      (+ kerkim lokal i udhehequr nga rrjeti)

Arkivi (fronti Pareto) kalon nga nje faze te tjetra, dhe pas cdo faze shtypet
score-i zyrtar i ESA-s:  score = -hypervolume, pika e references (n, n), max 20 pika.
Score-i eshte NEGATIV; sa me i vogel, aq me mire.

Perdorimi:
    python run_all.py easy medium hard
    python run_all.py medium --scale 0.5        # buxhet kohor i pergjysmuar

Faza 6 (stage6_intensify.py) vazhdon nga rezultatet e ruajtura ketu.
"""

import argparse
import json
import multiprocessing as mp
import os
import time

import numpy as np

import common as cm
import construct as K
import stage1_hill_climbing as s1
import stage2_grasp as s2
import stage3_simulated_annealing as s3
import stage4_evolutionary as s4
import stage5_neuroevolution as s5
import torso_core as C

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")


def submit_and_verify(name, G, archive, log):
    """Shkruan dorezimin (20 vektore) dhe arkivin; e rivlereson me portin e kodit zyrtar."""
    n = G.n
    xs, n_front = archive.decision_vectors()
    pts, score = C.verify_submission(G, xs)
    expect = C.select_k(archive.points(), n)
    ok = (sorted(pts[:n_front]) == sorted(expect) and score == archive.score()
          and len(xs) <= C.MAX_SOLUTIONS)
    extra = len(xs) - n_front
    log(f"Dorezimi: {len(xs)} vektore vendimi"
        + (f" ({n_front} pikat e frontit + {extra} vektore te dominuar qe nuk e ndryshojne score-in)"
           if extra else "")
        + f". Verifikimi me portin e fitness-it zyrtar: {'OK' if ok else 'MOSPERPUTHJE'}")
    log(f"  pikat (width, t): {sorted(pts[:n_front])}")
    if extra:
        log(f"  vektoret shtese (te dominuar): {sorted(pts[n_front:])}")
    C.write_submission(xs, C.PROBLEM_IDS[name], os.path.join(OUT, f"submission_{name}.json"))
    archive.save(os.path.join(OUT, f"{name}_archive.json"))
    return {"final_score": int(score), "verified": bool(ok), "points": sorted(pts[:n_front]),
            "padding_points": sorted(pts[n_front:]), "n_vectors": len(xs)}


def run(name, args):
    os.makedirs(OUT, exist_ok=True)
    logf = open(os.path.join(OUT, f"{name}_log.txt"), "w", encoding="utf-8")

    def log(msg=""):
        print(msg, flush=True)
        logf.write(msg + "\n")
        logf.flush()

    G = C.Graph.load(name)
    n = G.n
    sc = args.scale
    P = args.procs
    t_all = time.time()
    log(f"=== {name} ({C.PROBLEM_IDS[name]}): n={n}, m={G.m}, shkalla max={int(G.deg.max())} ===")
    log(f"score = -hypervolume, referenca ({n}, {n}), max {C.MAX_SOLUTIONS} pika; kufiri teorik -{n * n:,}")

    archive = C.Archive(n)
    stages = []

    def record(label, t0):
        stages.append({"stage": label, "score": int(archive.score()),
                       "score_all_points": int(archive.score_all()),
                       "seconds": round(time.time() - t0, 1),
                       "front_t": archive.best.tolist()})
        log(f">>> pas [{label}]: score = {archive.score():,}   "
            f"(me te gjitha pikat e frontit: {archive.score_all():,})   [{time.time() - t0:.0f}s]")
        log()

    pool = mp.Pool(P, initializer=cm.init_worker, initargs=(name,))
    cm.init_worker(name)
    rng = np.random.default_rng(args.seed)

    # ---------------- 0. baseline ----------------
    t0 = time.time()
    log("[0] Baseline")
    p, a, valid = cm.evaluate(rng.permutation(n))
    rnd = C.Archive(n)
    rnd.add(p, a, valid)
    log(f"  permutacion i rastit: {'i vlefshem' if valid else 'i pavlefshem (d > 500), vlen vetem pika (501, 0)'}"
        f"  ->  score {rnd.score():,}")
    p, a, valid = cm.evaluate(K.min_degree_order(G))
    cm.offer(archive, p, a, valid)
    log(f"  min-degree: gjeresia e plote {int(a.max())}  ->  score {archive.score():,}")
    record("0 baseline: min-degree", t0)

    # ---------------- 1a. heuristika konstruktive ----------------
    t0 = time.time()
    log("[1a] Heuristika greedy: fshirja nga rrenja, shume fillime te randomizuara")
    rules = {"frontier": K.RULE_FRONTIER, "sparse": K.RULE_SPARSE}
    jobs = []
    for i in range(P):
        if i < 2:
            jobs.append(("mindeg", None, 1.0 + i, 8 * sc, args.seed + i, archive.best.copy()))
        else:
            rname = ("frontier", "sparse")[i % 2]
            noise = (0.02, 0.1, 0.3, 0.6)[(i // 2) % 4]
            jobs.append((rname, rules[rname], noise, 8 * sc, args.seed + i, archive.best.copy()))
    top = {}
    for kind, count, best_full, arc in pool.imap_unordered(s1.construct_job, jobs):
        archive.merge(arc)
        if best_full is not None:
            top[kind] = min(top.get(kind, 0), best_full)
        top.setdefault(kind + "_n", 0)
        top[kind + "_n"] += count
    for kind in ("mindeg", "frontier", "sparse"):
        if kind in top:
            log(f"  {kind:9s}: {top[kind + '_n']:5d} ndertime, score i plote me i mire i nje permutacioni {top[kind]:,}")
    rule_name = min(("frontier", "sparse"), key=lambda k: top.get(k, 0))
    rule = rules[rule_name]
    log(f"  rregulli i zgjedhur per 'ruin & recreate': {rule_name}")
    record("1a greedy (fshirje nga rrenja)", t0)

    # ---------------- 1b. hill climbing ----------------
    t0 = time.time()
    log("[1b] Hill climbing per gjeresite e synuara")
    s1.run_targeted(pool, archive, s1.hc_job, rule, args.rounds, 20 * sc, P, args.seed + 1, log, "HC")
    record("1b hill climbing", t0)

    # ---------------- 2. GRASP ----------------
    t0 = time.time()
    log("[2] GRASP (reactive): ndertim greedy i randomizuar me RCL + hill climbing")
    s2.run(pool, archive, rule, args.rounds, 30 * sc, 5 * sc, P, args.seed + 6, log)
    record("2 GRASP", t0)

    # ---------------- 3. simulated annealing ----------------
    t0 = time.time()
    log("[3] Simulated annealing per gjeresite e synuara")
    s1.run_targeted(pool, archive, s3.sa_job, rule, args.rounds, 25 * sc, P, args.seed + 2, log, "SA")
    record("3 simulated annealing", t0)

    # ---------------- 4. algoritem evolutiv ----------------
    t0 = time.time()
    log("[4] Algoritem evolutiv (gjenetik me nisha, modeli me ishuj)")
    s4.run_islands(pool, archive, rule, args.rounds + 1, 30 * sc, P, args.seed + 3, log)
    record("4 algoritem evolutiv", t0)

    # ---------------- 5. neuroevolucion ----------------
    t0 = time.time()
    log("[5a] Neuroevolucion: (mu+lambda)-ES mbi peshat e rrjetit te prioritetit")
    nets, hist = s5.run_islands(pool, archive, [K.RULE_FRONTIER, K.RULE_SPARSE], 90 * sc, P,
                                args.seed + 4, log)
    record("5a neuroevolucion", t0)
    t0 = time.time()
    log("[5b] Simulated annealing i udhehequr nga rrjetet e evoluara")
    s1.run_targeted(pool, archive, s3.sa_job, s5.theta_for(nets, rule), args.rounds, 25 * sc, P,
                    args.seed + 5, log, "NE+SA")
    record("5b neuroevolucion + kerkim lokal", t0)
    pool.close()
    pool.join()

    # ---------------- dorezimi + verifikimi me kodin zyrtar ----------------
    out = submit_and_verify(name, G, archive, log)
    log(f"SCORE FINAL {name} ({C.PROBLEM_IDS[name]}): {out['final_score']:,}     [{time.time() - t_all:.0f}s gjithsej]")
    np.save(os.path.join(OUT, f"{name}_networks.npy"), np.array([th for _, th in nets]))
    stats = {"instance": name, "problem": C.PROBLEM_IDS[name], "n": n, "m": G.m,
             "random_score": int(rnd.score()), "rule": rule_name, "stages": stages,
             "bands": [list(b) for b, _ in nets],
             "ne_history": {f"{b[0]}-{b[1]}": h for b, h in hist.items()},
             "seconds": round(time.time() - t_all, 1)}
    stats.update(out)
    with open(os.path.join(OUT, f"{name}_stats.json"), "w") as f:
        json.dump(stats, f)
    logf.close()
    return out["final_score"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("instances", nargs="*", default=["easy", "medium", "hard"])
    ap.add_argument("--scale", type=float, default=1.0, help="shumezues i buxhetit kohor te cdo faze")
    ap.add_argument("--rounds", type=int, default=2, help="raunde per faze")
    ap.add_argument("--procs", type=int, default=min(16, os.cpu_count() or 4))
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    final = {name: run(name, a) for name in a.instances}
    print("\n=== PERMBLEDHJE (score zyrtar, negativ) ===")
    for name, s in final.items():
        print(f"  {name:7s} {C.PROBLEM_IDS[name]:13s} {s:,}")
