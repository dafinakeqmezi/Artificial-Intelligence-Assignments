"""
Torso Decompositions (ESA SpOC-3, Challenge 1) - berthama e problemit.

PROBLEMI
    Hyrja: graf i padrejtuar G me nyjet 0..n-1.
    Zgjidhja: x = [p_1, ..., p_n, t] (permutacion i nyjeve + pragu t).
    Nyjet eliminohen sipas permutacionit. Kur eliminohet nyja u, fqinjet e saj
    te mbetur lidhen mes vete (fill-in) dhe "shkalla e eliminimit" d(u) eshte
    numri i fqinjeve te mbetur ne ate cast.
        torso  = n - t nyjet e fundit,
        width  = max d(u) per nyjet e torsos.
    Objektivat: max madhesia e torsos (min t), min width.

VLERESIMI ZYRTAR (kodi i ESA-s, i portuar ketu ne `official_fitness`)
    fitness(x) = [width, t]; nese NDONJE nyje e permutacionit (edhe para t) ka
    d > 500, atehere width = 501. Score-i i leaderboard-it eshte
        score = - hypervolume({(width, t)}, pika e references (n, n))
    pra numer NEGATIV; sa me i vogel (me negativ), aq me mire.

TEOREMA E FRONTIT (pse nje permutacion jep nje front te tere)
    Le te jete parent(u) fqinji i pare i u-se pas saj ne grafin e mbushur
    (pema e eliminimit). Cdo renditje topologjike e pemes (femija para prindit)
    jep te njejtin graf te mbushur, pra te njejtat d(u). Per
        a(u) = max d(v) per v ne shtegun u -> rrenje,
    bashkesia {u : a(u) <= w} eshte e mbyllur nga lart, prandaj mund te vihet ne
    fund te permutacionit. Renditja sipas a(u) zbritese eshte topologjike dhe jep
    njekohesisht, per CDO gjeresi w:
        t(w) = #{u : a(u) > w}.
    Rrjedhimisht siperfaqja nen shkalle eshte  sum_u a(u)  dhe
        score i plote i nje permutacioni = -(n^2 - sum_u a(u)).
    Kjo e kthen problemin dy-objektivesh ne nje objektiv skalar mbi renditje.
"""

import json
import os

import numpy as np

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
MAX_TW = 500                     # d > 500 kudo ne permutacion -> width = 501
PROBLEM_IDS = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}
MAX_SOLUTIONS = 20


# ======================= Grafi =======================

class Graph:
    def __init__(self, n, edges, name=""):
        self.name = name
        self.n = n
        e = np.asarray(edges, dtype=np.int64).reshape(-1, 2)
        e = e[e[:, 0] != e[:, 1]]
        e = np.unique(np.sort(e, axis=1), axis=0)
        self.eu, self.ev = e[:, 0].copy(), e[:, 1].copy()
        self.m = len(e)
        self.nbrs = [[] for _ in range(n)]
        for u, v in e.tolist():
            self.nbrs[u].append(v)
            self.nbrs[v].append(u)
        self.deg = np.array([len(x) for x in self.nbrs], dtype=np.int64)
        self.adj_bits = [sum(1 << v for v in self.nbrs[u]) for u in range(n)]
        self._buf = np.zeros((n, n), dtype=bool)
        self._nbytes = (n + 7) // 8

    @staticmethod
    def load(name):
        path = name if os.path.exists(name) else os.path.join(DATA_DIR, name + ".gr")
        edges = []
        with open(path) as f:
            for line in f:
                s = line.split()
                if len(s) >= 2 and s[0].isdigit():
                    edges.append((int(s[0]), int(s[1])))
        n = max(max(e) for e in edges) + 1
        return Graph(n, edges, os.path.splitext(os.path.basename(path))[0])


# ======================= Vleresimi i shpejte =======================

def eliminate(G, perm):
    """
    Kthen (d, par) sipas POZICIONIT: d[i] = shkalla e eliminimit e nyjes ne
    pozicionin i, par[i] = pozicioni i prindit ne pemen e eliminimit (-1 = rrenje).

    N+(i) = fqinjet origjinale pas i  ∪  (N+(c) minus {i}) per cdo femije c.
    Cdo bashkesi bashkohet vetem te prindi: n operacione OR mbi bitset-e.
    """
    n = G.n
    pos = np.empty(n, dtype=np.int64)
    pos[np.asarray(perm)] = np.arange(n)
    a, b = pos[G.eu], pos[G.ev]
    P = G._buf
    P[:] = False
    P[np.minimum(a, b), np.maximum(a, b)] = True      # vetem fqinjet e mevonshem
    data = np.packbits(P, axis=1, bitorder="little").tobytes()
    L = G._nbytes
    frm = int.from_bytes
    merged = [0] * n
    d = [0] * n
    par = [-1] * n
    for i in range(n):
        h = frm(data[i * L:(i + 1) * L], "little") | merged[i]
        if h:
            d[i] = h.bit_count()
            low = h & -h
            p = low.bit_length() - 1
            par[i] = p
            merged[p] |= h ^ low
    return d, par


def ancestor_max(d, par):
    """a[i] = max d ne shtegun nga pozicioni i deri te rrenja."""
    n = len(d)
    a = [0] * n
    for i in range(n - 1, -1, -1):
        p = par[i]
        x = d[i]
        if p >= 0 and a[p] > x:
            x = a[p]
        a[i] = x
    return a


def evaluate(G, perm):
    """Kthen (a, valid): a si numpy array sipas pozicionit; valid = max d <= 500."""
    d, par = eliminate(G, perm)
    a = np.array(ancestor_max(d, par), dtype=np.int64)
    return a, max(d) <= MAX_TW


def normalize(perm, a):
    """Renditje topologjike sipas a zbritese: e njejta peme, front optimal per te."""
    order = np.lexsort((np.arange(len(a)), -a))
    return np.asarray(perm)[order], a[order]


def t_of_width(a):
    """t[w] = #{u : a(u) > w} per w = 0..MAX_TW."""
    cnt = np.bincount(np.minimum(a, MAX_TW + 1), minlength=MAX_TW + 2)
    return len(a) - np.cumsum(cnt)[:MAX_TW + 1]


def deficit(a):
    """Siperfaqja nen shkalle = sum a(u). Score i plote = -(n^2 - deficit)."""
    return int(a.sum())


# ======================= Vleresimi zyrtar (port i kodit te ESA-s) =======================

def official_fitness(G, x):
    """
    Port i drejtperdrejte i `graph_torso_udp.fitness` (pa PyTorch): kthen [width, t].
    Perdoret vetem per verifikim; eshte O(n * d^2).
    """
    x = [int(v) for v in x]
    perm, t = x[:-1], x[-1]
    if len(set(perm)) != len(perm):
        return [MAX_TW + 1, G.n]
    adj = [set(nb) for nb in G.nbrs]
    max_degree = 0
    for step, v in enumerate(perm):
        nz = adj[v]
        degree = len(nz)
        if step >= t and degree > max_degree:
            max_degree = degree
        if degree > MAX_TW:
            max_degree = MAX_TW + 1
            break
        for u in nz:
            s = adj[u]
            s |= nz
            s.discard(u)
            s.discard(v)
        adj[v] = set()
    return [max_degree, t]


def hypervolume(points, n):
    """HV 2D (minimizim) i pikave (width, t) me pike reference (n, n)."""
    hv, best_t = 0, n
    for w, t in sorted(set((int(w), int(t)) for w, t in points)):
        if w < n and t < best_t:
            hv += (n - w) * (best_t - t)
            best_t = t
    return hv


def official_score(points, n):
    """Score i leaderboard-it: -hypervolume (negativ)."""
    return -hypervolume(points, n) if len(points) else 0


# ======================= Zgjedhja e 20 pikave =======================

def pareto(points):
    res, best_t = [], None
    for w, t in sorted(set(points)):
        if best_t is None or t < best_t:
            res.append((w, t))
            best_t = t
    return res


def select_k(points, n, k=MAX_SOLUTIONS):
    """Zgjedh <= k pika me HV maksimal (programim dinamik ekzakt, O(k N^2))."""
    pts = pareto(points)                       # w rritet, t zvogelohet
    N = len(pts)
    if N <= k:
        return pts
    W = np.array([p[0] for p in pts] + [n], dtype=np.int64)
    S = np.array([n - p[1] for p in pts], dtype=np.int64)       # madhesia e torsos
    # g[j][i] = HV maks. me j pika nga {i..N-1} ku i eshte e para (w me e vogel);
    # pika i mbulon gjeresite [w_i, w_next) me lartesi S_i.
    g = np.full((k + 1, N), -1, dtype=np.int64)
    nxt = np.full((k + 1, N), -1, dtype=np.int64)
    g[1] = (n - W[:N]) * S
    for j in range(2, k + 1):
        for i in range(N - 1):
            l = np.arange(i + 1, N)
            ok = g[j - 1][l] >= 0
            if not ok.any():
                continue
            vals = np.where(ok, (W[l] - W[i]) * S[i] + g[j - 1][l], -1)
            b = int(np.argmax(vals))
            g[j][i], nxt[j][i] = vals[b], l[b]
    j = int(np.argmax(g.max(axis=1)))
    i = int(np.argmax(g[j]))
    sel = []
    while i != -1 and j >= 1:
        sel.append(pts[i])
        i, j = int(nxt[j][i]), j - 1
    return sel


# ======================= Arkivi =======================

class Archive:
    """
    Per cdo gjeresi w = 0..500 mban t-ne me te vogel te gjetur dhe permutacionin
    (te normalizuar) qe e arrin. Pranohen vetem permutacione te vlefshme (max d <= 500).
    Pika (501, 0) eshte gjithmone e disponueshme (cdo permutacion e jep).
    """

    def __init__(self, n):
        self.n = n
        self.best = np.full(MAX_TW + 1, n, dtype=np.int64)     # t per cdo w (n = asnje)
        self.perm = {}                                          # w -> permutacioni
        self.any_perm = None

    def add(self, perm, a, valid=True):
        """perm, a duhet te jene te normalizuara. Kthen sa nivele u permiresuan."""
        if self.any_perm is None:
            self.any_perm = np.array(perm)
        if not valid:
            return 0
        t = t_of_width(a)
        imp = np.flatnonzero(t < self.best)
        if len(imp):
            p = np.array(perm)
            self.best[imp] = t[imp]
            for w in imp.tolist():
                self.perm[w] = p
        return len(imp)

    def merge(self, other):
        imp = np.flatnonzero(other.best < self.best)
        self.best[imp] = other.best[imp]
        for w in imp.tolist():
            self.perm[w] = other.perm[w]
        if self.any_perm is None:
            self.any_perm = other.any_perm
        return len(imp)

    def points(self):
        pts = [(w, int(t)) for w, t in enumerate(self.best) if t < self.n]
        pts.append((MAX_TW + 1, 0))
        return pareto(pts)

    def score(self, k=MAX_SOLUTIONS):
        """Score zyrtar (negativ) me me se shumti k pika."""
        return official_score(select_k(self.points(), self.n, k), self.n)

    def score_all(self):
        """Score sikur te lejoheshin te gjitha pikat e frontit."""
        return official_score(self.points(), self.n)

    def decision_vectors(self, k=MAX_SOLUTIONS):
        """
        Saktesisht k vektore vendimi (kur eshte e mundur). Se pari pikat e zgjedhura
        nga DP. Nese fronti ka me pak se k pika, plotesohet me vektore te DOMINUAR:
        i njejti permutacion me prag t + 1 jep piken (w' <= w, t + 1), e cila nuk e
        ndryshon hypervolume-in. Kthen (vektoret, numri i pikave te frontit).
        """
        sel = select_k(self.points(), self.n, k)
        xs = []
        for w, t in sel:
            if w > MAX_TW:
                p = self.any_perm if self.any_perm is not None else np.arange(self.n)
            else:
                p = self.perm[w]
            xs.append([int(v) for v in p] + [int(t)])
        base = [(w, t) for w, t in sel if w <= MAX_TW and t + 1 < self.n]
        need = min(k - len(xs), len(base))
        if need > 0:
            for i in np.linspace(0, len(base) - 1, need).round().astype(int).tolist():
                w, t = base[i]
                xs.append([int(v) for v in self.perm[w]] + [int(t) + 1])
        return xs, len(sel)

    def save(self, path):
        uniq, levels = {}, {}
        for w, p in self.perm.items():
            key = id(p)
            if key not in uniq:
                uniq[key] = (len(uniq), [int(v) for v in p])
            levels[str(w)] = [int(self.best[w]), uniq[key][0]]
        perms = [None] * len(uniq)
        for i, p in uniq.values():
            perms[i] = p
        with open(path, "w") as f:
            json.dump({"n": self.n, "levels": levels, "perms": perms}, f)

    @staticmethod
    def load(path):
        with open(path) as f:
            d = json.load(f)
        arc = Archive(d["n"])
        perms = [np.array(p) for p in d["perms"]]
        for w, (t, i) in d["levels"].items():
            arc.best[int(w)] = t
            arc.perm[int(w)] = perms[i]
        if perms:
            arc.any_perm = perms[0]
        return arc


def write_submission(xs, problem_id, path):
    with open(path, "w") as f:
        json.dump([{"decisionVector": xs, "problem": problem_id,
                    "challenge": "spoc-3-torso-decompositions"}], f)


def verify_submission(G, xs):
    """Rivlereson cdo vektor me portin e kodit zyrtar; kthen (pikat, score)."""
    pts = [tuple(official_fitness(G, x)) for x in xs]
    return pts, official_score(pts, G.n)
