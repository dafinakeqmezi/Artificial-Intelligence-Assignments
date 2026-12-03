"""
FAZA 4 - Algoritem evolutiv (algoritem gjenetik me nisha, modeli me ishuj).

Problemi eshte dy-objektivesh, prandaj popullata mbahet e larmishme me NISHA:
nje nishe per cdo gjeresi te synuar w, dhe ne te jeton individi me key_w me te mire
(si ne MAP-Elites / GSEMO, ku popullata eshte vete fronti).

    individi    = permutacion (kromozomi) + vlerat a(u),
    seleksioni  = nje nishe e rastit jep prindin A; prindi B vjen nga nje nishe fqinje,
    kryqezimi   = "one-point order crossover" ne rendin e fshirjes: femija merr
                  pjesen e siperme te pemes nga A (sigma_A[:k]) dhe nyjet e mbetura
                  ne rendin e B-se. Keshtu trashegohet torso e njerit prind dhe
                  struktura e pjeses tjeter nga prindi tjeter,
    mutacioni   = nje levizje R / I / B (common.neighbour),
    zevendesimi = femija hyn ne CDO nishe ku eshte me i mire se banori (elitizem).

Cdo proces eshte nje ISHULL me popullaten e vet; pas cdo epoke ishujt bashkohen
ne arkivin e perbashket (migrim) dhe epoka tjeter nis nga fronti i ri.
"""

import time

import numpy as np

import common as cm

P_CROSS = 0.6
P_MUT = 0.7


def crossover(pa, aa, pb, w, rng):
    """Femija: sigma_A[:k] + nyjet e tjera sipas rendit te B-se."""
    n = len(pa)
    sa, sb = pa[::-1], pb[::-1]
    s = n - int((aa > w).sum())
    if rng.random() < 0.5:
        k = int(rng.integers(1, max(2, s + 1)))
    else:
        k = max(1, s - int(rng.integers(0, 31)))
    taken = np.zeros(n, dtype=bool)
    taken[sa[:k]] = True
    child = np.concatenate([sa[:k], sb[~taken[sb]]])
    return child[::-1]


def ea_job(args):
    perms, secs, seed, theta, best = args
    rng = np.random.default_rng(seed)
    n = cm.G.n
    arc = cm.local_archive(n, best)
    cells = sorted(perms)
    keys = {w: cm.make_key(w, n) for w in cells}
    pop = {}
    for w in cells:
        p, a, _ = cm.evaluate(np.asarray(perms[w]))
        pop[w] = (p, a, keys[w](a))
    t_start = {w: int((pop[w][1] > w).sum()) for w in cells}
    weights = {m: 1.0 for m in cm.MOVES}
    births = replaced = 0
    t0 = time.time()

    def settle(p, a, valid):
        """Zevendesimi: femija merr cdo nishe ku eshte me i mire."""
        nonlocal replaced
        won = False
        need = [c for c in cells if keys[c](a) < pop[c][2]]
        if need and not valid:
            r = cm.repair(p, a)
            if r is None:
                return False
            p, a = r
            need = [c for c in cells if keys[c](a) < pop[c][2]]
        if valid or need:
            arc.add(p, a)
        for c in need:
            pop[c] = (p, a, keys[c](a))
            replaced += 1
            won = True
        return won

    while time.time() - t0 < secs:
        i = int(rng.integers(len(cells)))
        w = cells[i]
        p, a, _ = pop[w]
        births += 1
        if len(cells) > 1 and rng.random() < P_CROSS:
            j = int(np.clip(i + rng.choice((-3, -2, -1, 1, 2, 3)), 0, len(cells) - 1))
            if j != i:
                p, a, valid = cm.evaluate(crossover(p, a, pop[cells[j]][0], w, rng))
                settle(p, a, valid)
                if rng.random() >= P_MUT:
                    continue
        m = cm.pick_move(weights, rng)
        th = theta[w] if isinstance(theta, dict) else theta
        p, a, valid = cm.evaluate(cm.neighbour(p, a, w, rng, th, m))
        if settle(p, a, valid):
            weights[m] += 1.0
    t_end = {w: int((pop[w][1] > w).sum()) for w in cells}
    return t_start, t_end, births, replaced, arc


def run_islands(pool, archive, theta, epochs, secs, n_proc, seed, log, alt=None):
    """
    theta: rregulli i levizjes R - vektor peshash, ose funksion w -> peshat (rrjetet e
    evoluara). alt: nese jepet, ishujt tek e perdorin kete rregull ne vend te theta.
    """
    rng = np.random.default_rng(seed)
    n = archive.n
    for e in range(epochs):
        cells = sorted(set(w for w in cm.targets(archive, extra=4, rng=rng) if w > 0))
        if not cells:
            return
        perms = {w: archive.perm[w] for w in cells}
        th = {w: theta(w) for w in cells} if callable(theta) else theta
        jobs = [(perms, secs, seed * 7919 + e * 131 + i, alt if (alt is not None and i % 2) else th,
                 archive.best.copy()) for i in range(n_proc)]
        births = repl = 0
        gain = {}
        for ts, te, b, r, arc in pool.imap_unordered(ea_job, jobs):
            archive.merge(arc)
            births += b
            repl += r
            for w in ts:
                gain[w] = max(gain.get(w, 0), ts[w] - te[w])
        log(f"  [EA] epoka {e + 1}/{epochs}: {n_proc} ishuj x {secs:.0f}s, {len(cells)} nisha, "
            f"{births} femije, {repl} zevendesime  ->  score {archive.score():,}")
        for w in sorted(w for w in gain if gain[w] > 0)[:6]:
            log(f"        w={w:3d}: torso +{gain[w]}")
