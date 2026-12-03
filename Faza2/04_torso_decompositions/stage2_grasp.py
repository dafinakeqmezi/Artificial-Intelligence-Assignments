"""
FAZA 2 - GRASP (Greedy Randomized Adaptive Search Procedure).

Metaheuristike me shume fillime. Cdo iteracion ka dy faza:

  1. NDERTIM GREEDY I RANDOMIZUAR. Permutacioni ndertohet nga e para me fshirjen nga
     rrenja, por ne cdo hap nuk merret kandidati me i mire: zgjidhet rastesisht nje
     nga LISTA E KUFIZUAR E KANDIDATEVE
         RCL = { u : s(u) >= s_max - alpha * (s_max - s_min) },
     ku s(u) eshte vlera greedy e rregullit te dores. alpha = 0 jep greedy te paster,
     alpha = 1 ndertim krejt te rastit.
     Filtrim: ndertohen disa zgjidhje dhe vetem me e mira per gjeresine e synuar
     kalon ne fazen e dyte (kerkimi lokal eshte shume me i shtrenjte se ndertimi).

  2. KERKIM LOKAL. Zgjidhja e ndertuar permiresohet me hill climbing (i fazes 1)
     per gjeresine e synuar w.

REACTIVE GRASP (Prais & Ribeiro): alpha nuk eshte fikse. Zgjidhet nga nje bashkesi
vlerash me probabilitet
         p_i  ∝  (D_min / D_i) ^ 10,
ku D_i eshte mesatarja e siperfaqes nen shkalle (sum a(u), me e vogel = me mire)
e zgjidhjeve te ndertuara me alpha_i. Vlerat qe ndertojne me mire zgjidhen me shpesh.

Ndryshimi nga hill climbing i fazes 1: aty kerkimi nis nga zgjidhja me e mire e
arkivit; ketu nis nga zgjidhje te reja, prandaj GRASP sjell larmi (shmang optimumet
lokale ku ka ngecur faza 1), ndersa arkivi ruan me te miren e te dyjave.
"""

import time

import numpy as np

import common as cm
import stage1_hill_climbing as s1
import torso_core as C

ALPHAS = (0.0, 0.01, 0.02, 0.05, 0.1, 0.2)
DELTA = 10
BUILD_SHARE = 0.2            # pjesa e nje iteracioni qe shkon per ndertim
MAX_BUILDS = 12


def grasp_job(args):
    targets, secs, ls_secs, seed, theta, best, offset = args
    rng = np.random.default_rng(seed)
    n = cm.G.n
    arc = cm.local_archive(n, best)
    d_sum = np.zeros(len(ALPHAS))
    d_cnt = np.zeros(len(ALPHAS))
    used = np.zeros(len(ALPHAS), dtype=np.int64)
    prob = np.full(len(ALPHAS), 1.0 / len(ALPHAS))
    iters = builds = evals = from_build = from_ls = 0
    t0 = time.time()
    while time.time() - t0 < secs:
        w = targets[(offset + iters) % len(targets)]
        key = cm.make_key(w, n)
        i = int(rng.choice(len(ALPHAS), p=prob))
        used[i] += 1

        # ---- faza 1: ndertim greedy i randomizuar me RCL (+ filtrim) ----
        cand = None
        tb = time.time()
        k = 0
        while k < MAX_BUILDS and (k < 2 or time.time() - tb < BUILD_SHARE * ls_secs):
            k += 1
            builds += 1
            p, a, valid = cm.evaluate(cm.SW.run(theta, rng=rng, alpha=ALPHAS[i]))
            kv = key(a)
            if not valid:
                if cand is not None and kv >= cand[2]:
                    continue
                r = cm.repair(p, a)
                if r is None:
                    continue
                p, a = r
                kv = key(a)
            d_sum[i] += C.deficit(a)
            d_cnt[i] += 1
            from_build += arc.add(p, a) > 0
            if cand is None or kv < cand[2]:
                cand = (p, a, kv)
        iters += 1
        if cand is None:
            continue

        # ---- faza 2: kerkim lokal (hill climbing) ----
        left = secs - (time.time() - t0)
        if left > 0.2:
            snap = arc.best.copy()
            _, _, ev, _ = s1.hill_climb(cand[0], cand[1], w, min(ls_secs, left), rng, theta, arc)
            evals += ev
            from_ls += bool((arc.best < snap).any())

        # ---- reactive: perditeso probabilitetet e alpha ----
        if iters % len(ALPHAS) == 0 and (d_cnt > 0).all():
            mean = d_sum / d_cnt
            q = (mean.min() / mean) ** DELTA
            prob = np.maximum(q / q.sum(), 0.03)
            prob /= prob.sum()
    return iters, builds, evals, from_build, from_ls, used, arc


def run(pool, archive, theta, rounds, secs, ls_secs, n_proc, seed, log):
    rng = np.random.default_rng(seed)
    for r in range(rounds):
        tw = [w for w in cm.targets(archive, extra=4, rng=rng) if w > 0]
        if not tw:
            return
        jobs = [(tw, secs, ls_secs, seed * 15485863 + r * 6151 + i, theta, archive.best.copy(),
                 (i * len(tw)) // n_proc) for i in range(n_proc)]
        tot = np.zeros(5, dtype=np.int64)
        used = np.zeros(len(ALPHAS), dtype=np.int64)
        for iters, builds, evals, fb, fl, u, arc in pool.imap_unordered(grasp_job, jobs):
            archive.merge(arc)
            tot += (iters, builds, evals, fb, fl)
            used += u
        log(f"  [GRASP] raundi {r + 1}/{rounds}: {n_proc} procese x {secs:.0f}s, {tot[0]} iteracione "
            f"({tot[1]} ndertime, {tot[2]} vleresime te kerkimit lokal)")
        log(f"        permiresime te frontit: {tot[3]} nga ndertimi, {tot[4]} nga kerkimi lokal"
            f"  ->  score {archive.score():,}")
        log("        perdorimi i alpha: " + "  ".join(f"{a:g}: {c}x" for a, c in zip(ALPHAS, used)))
