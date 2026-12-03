"""
Heuristikat konstruktive per Torso Decompositions.

FSHIRJA NGA RRENJA (top-down sweep)
    Permutacionin e ndertojme nga FUNDI (nga rrenja e pemes se eliminimit):
    T = nyjet e vendosura (fundi i permutacionit), U = V minus T.
    Lema "fill path": nyja u e vendosur menjehere para T ka
        d(u) = |N(C_u) ∩ T|,   C_u = komponenta e u ne G[U],
    pra kostoja e saj eshte madhesia e KUFIRIT (frontier) te komponentes se saj.
    Nje torso e madhe me gjeresi te vogel = nje fshirje e grafit qe e mban
    kufirin te vogel sa me gjate. Rregulli greedy: vendos nyjen qe e rrit kufirin
    me se paku,
        Δ(u) = [u ka fqinje ne U] - priv(u),
    ku priv(u) = numri i nyjeve te kufirit qe e kane u fqinjin e vetem ne U
    (ato "mbyllen" kur vendoset u).

    Rendi mes komponenteve te ndryshme nuk ndikon ne peme, prandaj nuk kemi
    nevoje t'i ndjekim komponentet gjate ndertimit: mjafton rendi, dhe kostot
    e sakta i jep `torso_core.evaluate` (1-8 ms).

POLITIKA
    Pika e nje kandidati eshte funksion i vecorive lokale (N_FEAT = 8):
        0 priv            1 [cntU > 0]       2 [cntU > 1]      3 tcount/deg
        4 log(1+cntU)     5 log(1+tcount)    6 log(1+deg)      7 core/max core
    (tcount = fqinje ne T, cntU = fqinje ne U).
      - rregull linear:  s = F·w                      (heuristike e dores)
      - rrjet neural:    s = F·w + MLP(F)             (neuroevolucioni, faza 5)
    plus nje zhvendosje z[u] per nyje (zhurma e ndertimit).
    Me `alpha` zgjedhja behet nga lista e kufizuar e kandidateve (GRASP, faza 2).
"""

import numpy as np

from torso_core import Graph

N_FEAT = 8
HIDDEN = 8
N_LIN = N_FEAT
N_MLP = N_FEAT * HIDDEN + HIDDEN + HIDDEN
N_PARAMS = N_LIN + N_MLP

# rregulli i dores: Δ kufiri (priv - [ka fqinje ne U]) + barazimet sipas tcount/deg
RULE_FRONTIER = np.array([1.0, -1.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0])
RULE_SPARSE = np.array([1.0, -1.0, 0.0, 0.01, -0.02, 0.0, 0.0, 0.0])


def core_numbers(G):
    """k-core i cdo nyjeje (algoritmi i qerimit, O(m))."""
    n = G.n
    deg = G.deg.copy()
    core = np.zeros(n, dtype=np.int64)
    alive = np.ones(n, dtype=bool)
    buckets = {}
    for v in range(n):
        buckets.setdefault(int(deg[v]), set()).add(v)
    k = 0
    for _ in range(n):
        dmin = min(d for d, s in buckets.items() if s)
        k = max(k, dmin)
        v = buckets[dmin].pop()
        core[v] = k
        alive[v] = False
        for u in G.nbrs[v]:
            if alive[u]:
                buckets[int(deg[u])].discard(u)
                deg[u] -= 1
                buckets.setdefault(int(deg[u]), set()).add(u)
    return core


class Sweeper:
    """Nderton permutacione me fshirje nga rrenja sipas nje politike."""

    def __init__(self, G):
        self.G = G
        self.n = G.n
        self.nb = [np.array(x, dtype=np.int64) for x in G.nbrs]
        self.deg = G.deg.astype(np.float64)
        self.f_deg = np.log1p(self.deg)
        core = core_numbers(G).astype(np.float64)
        self.f_core = core / core.max()

    # ---- politika ----
    def _unpack(self, theta):
        theta = np.asarray(theta, dtype=np.float64)
        wlin = theta[:N_LIN]
        if len(theta) == N_LIN:
            return wlin, None
        i = N_LIN
        W1 = theta[i:i + N_FEAT * HIDDEN].reshape(N_FEAT, HIDDEN); i += N_FEAT * HIDDEN
        b1 = theta[i:i + HIDDEN]; i += HIDDEN
        W2 = theta[i:i + HIDDEN]
        return wlin, (W1, b1, W2)

    def run(self, theta=RULE_FRONTIER, z=None, rng=None, noise=0.0,
            start=None, steps=None, tail=None, alpha=None):
        """
        Kthen permutacionin (rendi i eliminimit; fshirja eshte e kunderta e tij).
        theta : N_LIN pesha (rregull linear) ose N_PARAMS (linear + MLP)
        z     : zhvendosje per nyje (shtohet te pika)
        noise : zhurme gausiane per nyje (randomizim i ndertimit)
        start : nyjet e para te fshirjes (mbahen fikse, ne kete rend)
        steps : sa nyje te fshihen pas `start`; pjesa tjeter merr rendin `tail`
        alpha : GRASP - ne cdo hap zgjidhet rastesisht nje nyje nga lista e kufizuar
                e kandidateve  RCL = {u : s(u) >= s_max - alpha * (s_max - s_min)}
                (alpha = 0: greedy i paster, alpha = 1: krejt i rastit)
        """
        n, nb, deg = self.n, self.nb, self.deg
        wlin, mlp = self._unpack(theta)
        off = np.zeros(n) if z is None else np.array(z, dtype=np.float64)
        if noise > 0:
            off = off + noise * rng.standard_normal(n)
        if rng is not None:
            off = off + 1e-9 * rng.random(n)              # thyerje e rastit e barazimeve

        inU = np.ones(n, dtype=bool)
        tcount = np.zeros(n, dtype=np.int64)
        priv = np.zeros(n, dtype=np.int64)
        order = []
        if start is not None and len(start):
            start = np.asarray(start, dtype=np.int64)
            inU[start] = False
            G = self.G
            tcount = (np.bincount(G.eu, weights=~inU[G.ev], minlength=n)
                      + np.bincount(G.ev, weights=~inU[G.eu], minlength=n)).astype(np.int64)
            order = start.tolist()
        cntU = self.G.deg - tcount
        if start is not None and len(start):
            for y in start[cntU[start] == 1].tolist():
                c = nb[y]
                priv[c[inU[c]][0]] += 1

        f_deg, f_core = self.f_deg, self.f_core
        F = np.empty((n, N_FEAT))

        def score(idx):
            k = len(idx)
            X = F[:k]
            cu = cntU[idx]
            tc = tcount[idx]
            X[:, 0] = priv[idx]
            X[:, 1] = cu > 0
            X[:, 2] = cu > 1
            X[:, 3] = tc / deg[idx]
            X[:, 4] = np.log1p(cu)
            X[:, 5] = np.log1p(tc)
            X[:, 6] = f_deg[idx]
            X[:, 7] = f_core[idx]
            s = X @ wlin
            if mlp is not None:
                s = s + np.tanh(X @ mlp[0] + mlp[1]) @ mlp[2]
            return s + off[idx]

        S = np.full(n, -np.inf)
        iu = np.flatnonzero(inU)
        S[iu] = score(iu)
        todo = len(iu) if steps is None else min(steps, len(iu))
        for _ in range(todo):
            if alpha:
                smax = S.max()
                rcl = np.flatnonzero(S >= smax - alpha * (smax - S[inU].min()))
                u = int(rcl[rng.integers(len(rcl))])
            else:
                u = int(S.argmax())
            S[u] = -np.inf
            inU[u] = False
            order.append(u)
            c = nb[u]
            cntU[c] -= 1
            m = inU[c]
            ys = c[m]
            tcount[ys] += 1
            changed = ys
            ts = c[~m]
            crit = ts[cntU[ts] == 1]
            if len(crit):
                extra = []
                for y in crit.tolist():
                    cy = nb[y]
                    v = cy[inU[cy]][0]
                    priv[v] += 1
                    extra.append(v)
                changed = np.concatenate([ys, extra])
            if len(ys) == 1:
                priv[ys[0]] += 1
            if len(changed):
                S[changed] = score(changed)
        if todo < len(iu):
            rest = np.flatnonzero(inU)
            if tail is not None:
                tail = np.asarray(tail)
                rest = tail[inU[tail]]
            order.extend(rest.tolist())
        return np.array(order[::-1], dtype=np.int64)


def min_degree_order(G, rng=None, nodes=None, score_noise=0.0):
    """
    Eliminim me shkallen minimale (heuristika klasike per treewidth).
    nodes != None: eliminohen vetem keto nyje (te tjerat mbeten deri ne fund) -
    perdoret per te rirenditur prefiksin pa e prekur torson.
    """
    rng = rng or np.random.default_rng(0)
    n = G.n
    adj = list(G.adj_bits)
    alive = (1 << n) - 1
    todo = np.ones(n, dtype=bool)
    if nodes is not None:
        todo[:] = False
        todo[np.asarray(nodes, dtype=np.int64)] = True
    cur = G.deg.astype(np.float64) + rng.random(n) * (0.5 + score_noise)
    frac = cur - G.deg
    cur[~todo] = np.inf
    order = []
    for _ in range(int(todo.sum())):
        u = int(cur.argmin())
        cur[u] = np.inf
        alive &= ~(1 << u)
        nb = adj[u] & alive
        x = nb
        while x:
            low = x & -x
            v = low.bit_length() - 1
            adj[v] = (adj[v] | nb) & ~low & alive
            if todo[v] and cur[v] != np.inf:
                cur[v] = adj[v].bit_count() + frac[v]
            x ^= low
        order.append(u)
    return np.array(order, dtype=np.int64)
