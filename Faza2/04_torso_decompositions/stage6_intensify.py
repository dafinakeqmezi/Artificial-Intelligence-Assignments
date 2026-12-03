"""
FAZA 6 - Intensifikim: vazhdim nga rezultatet e ruajtura.

Fazat 1-5 kane buxhet te fiksuar kohor. Kjo faze ngarkon frontin dhe rrjetet e
ruajtura ne results/ dhe perserit ne CIKLE tri metodat qe dhane fitimet me te
medha, tani te gjitha te udhehequra nga rrjetet e evoluara:

    1. algoritmi evolutiv (faza 4): ishujt cift perdorin rrjetet ne levizjen
       "ruin & recreate", ishujt tek rregullin e dores (larmi);
    2. neuroevolucioni (faza 5a): evolucioni VAZHDON nga rrjetet e ruajtura,
       jo nga rregulli i dores;
    3. simulated annealing me rrjetet (faza 5b).

Pas cdo cikli ruhet nje pike kontrolli (arkivi + rrjetet), prandaj ekzekutimi
mund te nderpritet dhe te vazhdohet me vone.

    python stage6_intensify.py medium hard --cycles 8
"""

import argparse
import json
import multiprocessing as mp
import os
import time

import numpy as np

import common as cm
import construct as K
import run_all
import stage1_hill_climbing as s1
import stage3_simulated_annealing as s3
import stage4_evolutionary as s4
import stage5_neuroevolution as s5
import torso_core as C

OUT = run_all.OUT
RULES = {"frontier": K.RULE_FRONTIER, "sparse": K.RULE_SPARSE}


def run(name, args):
    with open(os.path.join(OUT, f"{name}_stats.json")) as f:
        stats = json.load(f)
    G = C.Graph.load(name)
    n = G.n
    archive = C.Archive.load(os.path.join(OUT, f"{name}_archive.json"))
    thetas = np.load(os.path.join(OUT, f"{name}_networks.npy"))
    nets = [(tuple(b), th) for b, th in zip(stats["bands"], thetas)]
    rule = RULES[stats["rule"]]
    assert archive.score() == stats["final_score"], "arkivi nuk perputhet me score-in e ruajtur"

    logf = open(os.path.join(OUT, f"{name}_log.txt"), "a", encoding="utf-8")

    def log(msg=""):
        print(msg, flush=True)
        logf.write(msg + "\n")
        logf.flush()

    sc, P = args.scale, args.procs
    seed = args.seed + 1000 * len(stats["stages"])
    start = archive.score()
    t_all = time.time()
    log()
    log(f"[6] Intensifikim ({name}): {args.cycles} cikle EA -> neuroevolucion -> SA, nisur nga score {start:,}")
    pool = mp.Pool(P, initializer=cm.init_worker, initargs=(name,))
    cm.init_worker(name)
    quiet = lambda msg="": None
    done = 0
    for c in range(args.cycles):
        tc = time.time()
        before = archive.score()
        pick = s5.theta_for(nets, rule)
        s4.run_islands(pool, archive, pick, 2, 30 * sc, P, seed + 10 * c + 1, quiet, alt=rule)
        after_ea = archive.score()
        nets, _ = s5.run_islands(pool, archive, [rule], 45 * sc, P, seed + 10 * c + 2, quiet,
                                 init=nets, verbose=False)
        after_ne = archive.score()
        s1.run_targeted(pool, archive, s3.sa_job, s5.theta_for(nets, rule), 1, 30 * sc, P,
                        seed + 10 * c + 3, quiet, "NE+SA")
        done += 1
        log(f"  cikli {c + 1}/{args.cycles}: EA {after_ea - before:+,}  NE {after_ne - after_ea:+,}  "
            f"SA {archive.score() - after_ne:+,}   ->  score {archive.score():,}   [{time.time() - tc:.0f}s]")
        archive.save(os.path.join(OUT, f"{name}_archive.json"))            # pike kontrolli
        np.save(os.path.join(OUT, f"{name}_networks.npy"), np.array([th for _, th in nets]))
    pool.close()
    pool.join()

    label = f"6 intensifikim ({done} cikle)"
    stats["stages"].append({"stage": label, "score": int(archive.score()),
                            "score_all_points": int(archive.score_all()),
                            "seconds": round(time.time() - t_all, 1),
                            "front_t": archive.best.tolist()})
    log(f">>> pas [{label}]: score = {archive.score():,}   "
        f"(me te gjitha pikat e frontit: {archive.score_all():,})   [{time.time() - t_all:.0f}s]")
    log()
    out = run_all.submit_and_verify(name, G, archive, log)
    log(f"SCORE FINAL {name} ({C.PROBLEM_IDS[name]}): {out['final_score']:,}")
    stats.update(out)
    stats["bands"] = [list(b) for b, _ in nets]
    stats["seconds"] = round(stats.get("seconds", 0) + time.time() - t_all, 1)
    with open(os.path.join(OUT, f"{name}_stats.json"), "w") as f:
        json.dump(stats, f)
    logf.close()
    return start, out["final_score"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("instances", nargs="*", default=["medium", "hard"])
    ap.add_argument("--cycles", type=int, default=8)
    ap.add_argument("--scale", type=float, default=1.0, help="shumezues i buxhetit kohor te nje cikli")
    ap.add_argument("--procs", type=int, default=min(16, os.cpu_count() or 4))
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    res = {name: run(name, a) for name in a.instances}
    print("\n=== PERMBLEDHJE (score zyrtar, negativ) ===")
    for name, (s0, s1_) in res.items():
        print(f"  {name:7s} {C.PROBLEM_IDS[name]:13s} {s0:,}  ->  {s1_:,}")
