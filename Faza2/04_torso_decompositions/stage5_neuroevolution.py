"""
FAZA 5 - Neuroevolucion.

Ne vend te permutacionit (hapesire n!) evoluohen PESHAT e nje rrjeti neural te
vogel qe sherben si rregull prioriteti i fshirjes nga rrenja (construct.Sweeper):

    pika(u) = F(u)·w_lin + MLP(F(u)),     MLP: 8 -> 8 (tanh) -> 1,   88 parametra

ku F(u) jane 8 vecorite lokale te nyjes. Peshat lineare nisen nga rregulli i dores
dhe shtresa dalese e MLP-se nga zero, prandaj individi i pare e riprodhon
heuristiken e Fazes 1 dhe evolucioni vetem mund ta permiresoje.

Strategjia evolucionare: (mu + lambda)-ES me rikombinim intermediar, mutacion
gausian dhe vetepershtatje log-normale te hapit sigma.

Fitness-i i nje rrjeti = siperfaqja nen shkallen e frontit qe jep permutacioni i
ndertuar prej tij, brenda nje BREZI gjeresish [lo, hi]:
        f = sum_{w = lo..hi} t(w)        (minimizohet).
Cdo ishull (proces) specializohet per nje brez, sepse rregulli me i mire per torso
te ngushta nuk eshte i njejti me ate per torso te gjera.

5b. Rrjetet e evoluara zevendesojne rregullin e dores brenda levizjes
    "ruin & recreate" te simulated annealing-ut (faza 3) (kerkim lokal i udhehequr nga rrjeti).
"""

import math
import time

import numpy as np

import common as cm
import construct as K
import torso_core as C

MU, LAMBDA = 3, 9
SIGMA0 = 0.12


def initial_theta(rule, rng):
    th = np.zeros(K.N_PARAMS)
    th[:K.N_LIN] = rule
    th[K.N_LIN:K.N_LIN + K.N_FEAT * K.HIDDEN] = 0.3 * rng.standard_normal(K.N_FEAT * K.HIDDEN)
    return th                                     # b1 = 0, W2 = 0 -> MLP(F) = 0


def ne_job(args):
    lo, hi, rule, secs, seed, best, init = args
    rng = np.random.default_rng(seed)
    n = cm.G.n
    arc = cm.local_archive(n, best)
    tau = 1.0 / math.sqrt(2 * K.N_PARAMS)
    evals = 0

    def fitness(theta):
        nonlocal evals
        evals += 1
        perm = cm.SW.run(theta, rng=np.random.default_rng(seed))      # ndertim determinist
        p, a, valid = cm.evaluate(perm)
        cm.offer(arc, p, a, valid)
        f = float(C.t_of_width(a)[lo:hi + 1].sum())
        return f if valid else f * 1.02 + 1.0

    th0 = initial_theta(rule, rng) if init is None else np.array(init, dtype=np.float64)
    parents = [(fitness(th0), th0, SIGMA0)]
    f_start = parents[0][0]
    history = [f_start]
    t0 = time.time()
    gens = 0
    while time.time() - t0 < secs:
        children = []
        for _ in range(LAMBDA):
            i, j = rng.integers(len(parents)), rng.integers(len(parents))
            th = 0.5 * (parents[i][1] + parents[j][1])                 # rikombinim intermediar
            sg = math.sqrt(parents[i][2] * parents[j][2])
            sg = min(max(sg * math.exp(tau * rng.standard_normal()), 0.01), 1.0)
            th = th + sg * rng.standard_normal(K.N_PARAMS)             # mutacion gausian
            children.append((fitness(th), th, sg))
            if time.time() - t0 >= secs:
                break
        parents = sorted(parents + children, key=lambda z: z[0])[:MU]   # (mu + lambda)
        history.append(parents[0][0])
        gens += 1
    return (lo, hi), f_start, parents[0][0], parents[0][1], gens, evals, history, arc


def bands(archive):
    """Tre breza gjeresish (te ulet / te mesme / te larta) + brezi i plote."""
    full = int(np.flatnonzero(archive.best == 0)[0]) if (archive.best == 0).any() else C.MAX_TW
    full = max(full, 3)
    a, b = full // 4, full // 2
    return [(0, a), (a + 1, b), (b + 1, full), (0, full)]


def run_islands(pool, archive, rules, secs, n_proc, seed, log, init=None, verbose=True):
    """
    Kthen listen [(brezi, theta)] te rrjeteve me te mira.
    init: lista [(brezi, theta)] nga nje ekzekutim i meparshem - evolucioni vazhdon prej tyre.
    """
    bs = bands(archive) if init is None else [b for b, _ in init]
    start = dict(init) if init is not None else {}
    jobs = []
    for i in range(n_proc):
        lo, hi = bs[i % len(bs)]
        rule = rules[(i // len(bs)) % len(rules)]
        jobs.append((lo, hi, rule, secs, seed * 104729 + i, archive.best.copy(), start.get((lo, hi))))
    best = {}
    hist = {}
    for band, f0, f1, theta, gens, evals, history, arc in pool.imap_unordered(ne_job, jobs):
        archive.merge(arc)
        if verbose:
            log(f"    brezi w={band[0]:3d}..{band[1]:3d}: fitness {f0:10.0f} -> {f1:10.0f}  "
                f"({gens} gjenerata, {evals} rrjete te vleresuara)")
        if band not in best or f1 < best[band][0]:
            best[band] = (f1, theta)
            hist[band] = history
    log(f"  [NE] {n_proc} ishuj x {secs:.0f}s  ->  score {archive.score():,}")
    return [(band, best[band][1]) for band in bs if band in best], hist


def theta_for(nets, default):
    """Zgjedh rrjetin e brezit qe permban gjeresine w (brezat e ngushte kane perparesi)."""
    def pick(w):
        for (lo, hi), theta in nets[:-1]:
            if lo <= w <= hi:
                return theta
        return nets[-1][1] if nets else default
    return pick
