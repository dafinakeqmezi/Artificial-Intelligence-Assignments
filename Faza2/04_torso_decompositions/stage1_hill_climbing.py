"""
FAZA 1 - Heuristikat konstruktive dhe Hill Climbing.

1a. Heuristika konstruktive (pika e nisjes):
      - min-degree (baseline klasik per treewidth),
      - fshirja greedy nga rrenja (construct.Sweeper) me dy rregulla dore dhe
        me shume fillime te randomizuara (zhurme ne prioritet).
1b. Hill climbing per cdo gjeresi te synuar w (njera nga 20 pikat e frontit):
      gjendja    = permutacioni,
      objektivi  = key_w (shih common.py),
      fqinjesia  = R / I / B (shih common.py),
      pranimi    = fqinji i pare qe nuk eshte me i keq (first improvement me
                   levizje anesore ne pllaja),
      operatori zgjidhet me probabilitet proporcional me sukseset e tij.
"""

import time

import numpy as np

import common as cm
import construct as K
import torso_core as C


# ---------------- 1a: ndertimi ----------------

def construct_job(args):
    """Shume ndertime te randomizuara me nje rregull; kthen arkivin lokal."""
    kind, theta, noise, secs, seed, best = args
    rng = np.random.default_rng(seed)
    arc = cm.local_archive(cm.G.n, best)
    t0 = time.time()
    count, top = 0, None
    while time.time() - t0 < secs:
        if kind == "mindeg":
            perm = K.min_degree_order(cm.G, rng=rng, score_noise=noise)
        else:
            perm = cm.SW.run(theta, rng=rng, noise=noise if count else 0.0)
        p, a, valid = cm.evaluate(perm)
        cm.offer(arc, p, a, valid)
        count += 1
        if valid:
            full = -(cm.G.n ** 2 - C.deficit(a))
            top = full if top is None else min(top, full)
    return kind, count, top, arc


# ---------------- 1b: hill climbing ----------------

def hill_climb(perm, a, w, secs, rng, theta, arc):
    """
    Hill climbing nga (perm, a) per gjeresine w, deri ne `secs` sekonda.
    Kthen (perm, a, vleresime, permiresime). Perdoret edhe si kerkim lokal i GRASP-it.
    """
    key = cm.make_key(w, cm.G.n)
    cur = key(a)
    weights = {m: 1.0 for m in cm.MOVES}
    iters = improved = 0
    t0 = time.time()
    while time.time() - t0 < secs:
        m = cm.pick_move(weights, rng)
        p2, a2, valid = cm.evaluate(cm.neighbour(perm, a, w, rng, theta, m))
        iters += 1
        k2 = key(a2)
        if not valid:
            if k2 >= cur:
                continue
            r = cm.repair(p2, a2)
            if r is None:
                continue
            p2, a2 = r
            k2 = key(a2)
        arc.add(p2, a2)
        if k2 <= cur:                      # hill climbing: kurre me keq
            if k2 < cur:
                improved += 1
                weights[m] += 1.0
            perm, a, cur = p2, a2, k2
    return perm, a, iters, improved


def hc_job(args):
    perm, w, secs, seed, theta, best = args
    rng = np.random.default_rng(seed)
    arc = cm.local_archive(cm.G.n, best)
    perm, a, _ = cm.evaluate(np.asarray(perm))
    t_start = int((a > w).sum())
    perm, a, iters, improved = hill_climb(perm, a, w, secs, rng, theta, arc)
    return w, t_start, int((a > w).sum()), iters, improved, arc


def run_targeted(pool, archive, job, thetas, rounds, secs, n_proc, seed, log, label):
    """Ekzekuton `job` per gjeresite e synuara, ne raunde; arkivi perditesohet pas cdo raundi."""
    rng = np.random.default_rng(seed)
    for r in range(rounds):
        tw = [w for w in cm.targets(archive, extra=4, rng=rng) if w > 0]
        if not tw:
            return
        n_jobs = n_proc * max(1, -(-len(tw) // n_proc))
        jobs = []
        for i in range(n_jobs):
            w = tw[i % len(tw)]
            theta = thetas(w) if callable(thetas) else thetas
            jobs.append((archive.perm[w], w, secs, seed * 100003 + r * 1009 + i, theta,
                         archive.best.copy()))
        gains = []
        for w, ts, te, iters, imp, arc in pool.imap_unordered(job, jobs):
            archive.merge(arc)
            gains.append((w, ts, te, iters, imp))
        n = archive.n
        better = [g for g in gains if g[2] < g[1]]
        log(f"  [{label}] raundi {r + 1}/{rounds}: {len(jobs)} kerkime x {secs:.0f}s, "
            f"{sum(g[3] for g in gains)} vleresime, {len(better)} kerkime e rriten torson"
            f"  ->  score {archive.score():,}")
        for w, ts, te, iters, imp in sorted(better)[:6]:
            log(f"        w={w:3d}: torso {n - ts:5d} -> {n - te:5d}")
