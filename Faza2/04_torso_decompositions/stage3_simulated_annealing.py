"""
FAZA 3 - Simulated Annealing.

E njejta gjendje, objektiv dhe fqinjesi si hill climbing, por pranimi ndjek
kriterin e Metropolis-it: nje fqinj me i keq per Δ pranohet me probabilitet
exp(-Δ / T). Temperatura ftohet gjeometrikisht nga T0 ne T_fund gjate kohes se
dhene, pra kerkimi fillon si eksplorim dhe mbaron si hill climbing.

Njesia e Δ eshte "nyje te torsos" (key_w = t(w) + term i bute < 1), prandaj
T0 = 1.5 do te thote: humbja e nje nyjeje pranohet ne fillim me p ≈ 0.5.
Zgjidhja me e mire e pare ruhet ne arkiv (asgje nuk humbet nga levizjet perpjete).
"""

import math
import time

import numpy as np

import common as cm

T_START = 1.5
T_END = 0.02


def sa_job(args):
    perm, w, secs, seed, theta, best = args
    rng = np.random.default_rng(seed)
    n = cm.G.n
    arc = cm.local_archive(n, best)
    key = cm.make_key(w, n)
    perm, a, _ = cm.evaluate(np.asarray(perm))
    cur = key(a)
    t_start = t_best = int((a > w).sum())
    weights = {m: 1.0 for m in cm.MOVES}
    iters = improved = 0
    t0 = time.time()
    while True:
        frac = (time.time() - t0) / secs
        if frac >= 1.0:
            break
        temp = T_START * (T_END / T_START) ** frac          # ftohje gjeometrike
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
        delta = k2 - cur
        if delta <= 0 or rng.random() < math.exp(-delta / temp):   # Metropolis
            if delta < 0:
                weights[m] += 1.0
            perm, a, cur = p2, a2, k2
            t_now = int((a > w).sum())
            if t_now < t_best:
                t_best = t_now
                improved += 1
    return w, t_start, t_best, iters, improved, arc
