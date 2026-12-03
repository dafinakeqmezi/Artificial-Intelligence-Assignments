"""
Pjeset e perbashketa te te gjitha fazave: objektivi per nje gjeresi te synuar,
fqinjesia (levizjet), riparimi i prefiksit dhe inicializimi i proceseve.

OBJEKTIVI PER GJERESINE E SYNUAR w
    Score-i zyrtar me 20 pika eshte  sum_i (w_{i+1} - w_i) * (n - t(w_i)),
    prandaj per cdo gjeresi te zgjedhur w duam torson me te madhe, pra
        min t(w) = #{u : a(u) > w}.
    Qe kerkimi te mos ngece ne pllaja, shtohet nje term i bute (< 1):
        key_w = t(w) + sum_u min(max(a(u) - w, 0), K) / (K * (n + 1)),
    i cili shperblen afrimin e nyjeve drejt kufirit w.

FQINJESIA (e njejte per hill climbing, GRASP, simulated annealing dhe mutacionin e EA-se)
    Punohet ne rendin e fshirjes sigma (nga rrenja; e kunderta e permutacionit).
    Torso per w eshte fillimi sigma[:s], s = n - t(w) ("muri" eshte ne poziten s).
      R  "ruin & recreate": mbahet sigma[:k] me k pak para murit, fshihen
         serish L nyje me rregullin greedy + zhurme, pjesa tjeter ruan rendin.
      I  "insert": nje nyje afer murit zhvendoset ne nje pozite tjeter afer murit
         (futje ne torso / nxjerrje nga torso).
      B  "block": nje bllok nyjesh fqinje ne rend zhvendoset si njesi.
"""

import numpy as np

import construct as K
import torso_core as C

G = None          # grafi (ne cdo proces)
SW = None         # Sweeper


def init_worker(name):
    global G, SW
    G = C.Graph.load(name)
    SW = K.Sweeper(G)


def make_key(w, n):
    ks = max(3, w // 5)
    scale = 1.0 / (ks * (n + 1))

    def key(a):
        over = a - w
        return float((over > 0).sum()) + float(np.clip(over, 0, ks).sum()) * scale

    return key


def repair(perm, a):
    """
    Permutacion i normalizuar me ndonje d > 500. Rendi i nyjeve PARA nje bashkesie
    te mbyllur nga lart nuk ndikon tek ajo, prandaj rirendisim me min-degree
    nyjet {a > L} per nivelin me te larte L qe jep permutacion te vlefshem.
    Kthen (perm, a) te normalizuara, ose None.
    """
    for L in (C.MAX_TW, 400, 300, 220, 160, 110, 70, 40, 20, 8):
        k = int((a > L).sum())
        if k == 0:
            continue
        head = K.min_degree_order(G, nodes=perm[:k])
        p = np.concatenate([head, perm[k:]])
        a2, valid = C.evaluate(G, p)
        if valid:
            return C.normalize(p, a2)
    return None


def evaluate(perm):
    """Kthen (perm, a, valid) te normalizuara."""
    a, valid = C.evaluate(G, perm)
    p, a = C.normalize(perm, a)
    return p, a, valid


def offer(archive, perm, a, valid):
    """Shton ne arkiv; nese permutacioni eshte i pavlefshem por do ta permiresonte
    frontin, provohet riparimi i prefiksit."""
    if valid:
        return archive.add(perm, a)
    if (C.t_of_width(a) < archive.best).any():
        r = repair(perm, a)
        if r is not None:
            return archive.add(r[0], r[1])
    return 0


MOVES = ("R", "I", "B")


def neighbour(perm, a, w, rng, theta, kind):
    """Nje fqinj i permutacionit (te normalizuar) per gjeresine e synuar w."""
    n = len(perm)
    sig = perm[::-1]
    s = n - int((a > w).sum())                 # madhesia e torsos = pozita e murit
    if kind == "R":
        back = int(rng.choice((0, 2, 5, 10, 20, 50, 100)))
        k = max(0, s - int(rng.integers(0, back + 1)))
        steps = int(rng.choice((10, 30, 100, 300)))
        noise = float(rng.choice((0.05, 0.2, 0.5, 1.0)))
        return SW.run(theta, rng=rng, noise=noise, start=sig[:k], steps=steps, tail=sig)
    lo, hi = max(0, s - 80), min(n - 1, s + 80)
    lst = sig.tolist()
    if kind == "I":
        i, j = int(rng.integers(lo, hi + 1)), int(rng.integers(lo, hi + 1))
        lst.insert(j, lst.pop(i))
    else:
        ln = int(rng.integers(2, 9))
        i = int(rng.integers(lo, max(lo + 1, hi - ln + 1)))
        blk = lst[i:i + ln]
        del lst[i:i + ln]
        j = int(rng.integers(lo, max(lo + 1, hi - ln + 1)))
        lst[j:j] = blk
    return np.array(lst[::-1], dtype=np.int64)


def pick_move(weights, rng):
    p = np.array([weights[m] for m in MOVES])
    return MOVES[int(rng.choice(len(MOVES), p=p / p.sum()))]


def local_archive(n, best):
    """Arkiv lokal qe nis nga fronti global: ruan vetem permiresimet e reja."""
    arc = C.Archive(n)
    arc.best = np.array(best, dtype=np.int64)
    return arc


def targets(archive, extra=0, rng=None):
    """Gjeresite e synuara: ato te 20 pikave te zgjedhura nga DP (+ disa fqinje)."""
    sel = [w for w, t in C.select_k(archive.points(), archive.n) if w <= C.MAX_TW and w in archive.perm]
    out = list(sel)
    if extra and rng is not None and len(sel) > 1:
        lo, hi = min(sel), max(sel)
        for _ in range(extra):
            w = int(rng.integers(lo, hi + 1))
            if w in archive.perm:
                out.append(w)
    return out
