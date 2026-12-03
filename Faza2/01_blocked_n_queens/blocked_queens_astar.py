"""
Detyra 1 (Faza 2) - Blocked N-Queens me A*
==========================================
Problemi (ASP Competition 2009, Namasivayam & Truszczynski):
  Në një tabelë N x N disa fusha janë të bllokuara (block(r,c)). Duhen vendosur
  N mbretëresha në fusha të pabllokuara ashtu që asnjë çift të mos sulmohet
  (asnjë rresht, kolonë ose diagonale me dy mbretëresha).

Dy formulime si problem kërkimi (shih README.md):

  F1 - Formulimi me gjendje të plota (complete-state), ai kryesor:
     * gjendja  = tuple q me N kolona, q[r] = kolona e mbretëreshës së rreshtit r
     * veprimi  = lëvizja e një mbretëreshe brenda rreshtit të saj në një fushë
                  të pabllokuar (kosto 1)
     * goal     = asnjë mbretëreshë në fushë të bllokuar dhe asnjë çift sulmues
     * A* gjen numrin MINIMAL të lëvizjeve nga konfigurimi fillestar.
     Heuristikat: h1 (çiftet sulmuese), h2 (mbretëreshat problematike),
     h3 (teprica maksimale në një vijë), h4 (vertex cover - admissible, e propozuar),
     h5 (matching - admissible, variant i lirë).

  F2 - Formulimi konstruktiv me kosto "shkeljesh":
     * gjendja  = vendosje e pjesshme pa sulme (mbretëreshat e vendosura deri tani)
     * veprimi  = vendos një mbretëreshë në rreshtin ose kolonën më të kufizuar (MRV), në një
                  fushë të pasulmuar; kosto 1 nëse fusha është e bllokuar, 0 përndryshe
     * A* gjen vendosjen me numrin minimal të fushave të bllokuara të përdorura;
       kosto 0 <=> instanca është e zgjidhshme, kosto > 0 <=> e pazgjidhshme.
     Heuristika: (rreshta të pavendosur) - (matching maksimal rresht-kolonë me fusha të lira),
     pra kostoja optimale e problemit të relaksuar pa diagonale (admissible dhe konsistente).

Përdorimi:
    python blocked_queens_astar.py demo                                  # shembulli zyrtar 4x4
    python blocked_queens_astar.py solve instances/example_4x4.lp --board   # instancë ASP (F2)
    python blocked_queens_astar.py solve instances/gen_n12_k3.lp --mode repair --heuristic cover
    python blocked_queens_astar.py solve instances/gen_n12_k3.lp --mode repair --heuristic cover --weight 2
    python blocked_queens_astar.py random --n 12 --blocked 12 --moves 3 --seed 1
    python blocked_queens_astar.py experiment all                        # të gjitha eksperimentet
    python blocked_queens_astar.py experiment selftest                   # verifikim shterues
"""

from __future__ import annotations

import argparse
import heapq
import itertools
import os
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
INF = float("inf")


# ---------------------------------------------------------------------------
# Instanca: formati i ASP Competition  (num(i).  block(r,c).  koordinata 1-based)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Instance:
    n: int
    blocked: frozenset           # bashkësi fushash (r, c), 0-based
    name: str = ""
    init: tuple | None = None    # konfigurimi fillestar opsional (init(r,c). në skedar)

    def blocked_in_row(self, r: int) -> int:
        return sum(1 for (rr, _) in self.blocked if rr == r)


def parse_asp(text: str, name: str = "") -> Instance:
    """Lexon faktet num(i). block(r,c). dhe opsionalisht init(r,c)."""
    nums = [int(x) for x in re.findall(r"num\(\s*(\d+)\s*\)", text)]
    blocks = [(int(r) - 1, int(c) - 1) for r, c in re.findall(r"block\(\s*(\d+)\s*,\s*(\d+)\s*\)", text)]
    inits = [(int(r) - 1, int(c) - 1) for r, c in re.findall(r"init\(\s*(\d+)\s*,\s*(\d+)\s*\)", text)]
    if nums:
        n = max(nums)
    elif blocks:
        n = max(max(r, c) for r, c in blocks) + 1
    else:
        raise ValueError("instanca nuk ka fakte num(.) ose block(.,.)")
    init = None
    if inits:
        q = [-1] * n
        for r, c in inits:
            q[r] = c
        init = tuple(q)
    return Instance(n, frozenset(blocks), name, init)


def load_instance(path: str) -> Instance:
    with open(path, encoding="utf-8") as f:
        return parse_asp(f.read(), os.path.basename(path))


def instance_to_asp(inst: Instance, start: tuple | None = None) -> str:
    lines = [" ".join(f"num({i})." for i in range(1, inst.n + 1))]
    lines += [f"block({r + 1},{c + 1})." for r, c in sorted(inst.blocked)]
    if start is not None:
        lines.append("% konfigurimi fillestar për formulimin F1 (jo pjesë e formatit zyrtar)")
        lines += [f"init({r + 1},{c + 1})." for r, c in enumerate(start)]
    return "\n".join(lines) + "\n"


def solution_to_asp(q) -> str:
    return " ".join(f"queen({r + 1},{c + 1})." for r, c in enumerate(q) if c is not None and c >= 0)


def board_str(inst: Instance, q=None) -> str:
    rows = []
    for r in range(inst.n):
        cells = []
        for c in range(inst.n):
            if q is not None and q[r] == c:
                cells.append("Q" if (r, c) not in inst.blocked else "X")   # X = mbretëreshë mbi fushë të bllokuar
            elif (r, c) in inst.blocked:
                cells.append("#")
            else:
                cells.append(".")
        rows.append(" ".join(cells))
    return "\n".join(rows)


# ---------------------------------------------------------------------------
# F1: gjendje të plota.  q = (c_0, ..., c_{N-1}), q[r] = kolona e rreshtit r
# ---------------------------------------------------------------------------
def line_groups(q):
    """Grupet e rreshtave që ndajnë një vijë (kolonë, diagonale r-c, antidiagonale r+c)
    me të paktën dy mbretëresha. Çdo grup është një klikë në grafin e konflikteve."""
    cols, d1, d2 = defaultdict(list), defaultdict(list), defaultdict(list)
    for r, c in enumerate(q):
        cols[c].append(r)
        d1[r - c].append(r)
        d2[r + c].append(r)
    return [g for d in (cols, d1, d2) for g in d.values() if len(g) > 1]


def attacking_pairs(q) -> int:
    return sum(len(g) * (len(g) - 1) // 2 for g in line_groups(q))


def conflict_edges(q) -> set:
    edges = set()
    for g in line_groups(q):
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                edges.add((g[i], g[j]) if g[i] < g[j] else (g[j], g[i]))
    return edges


def blocked_rows(q, inst: Instance) -> list:
    return [r for r, c in enumerate(q) if (r, c) in inst.blocked]


def objective(q, inst: Instance) -> int:
    """f(s) = çiftet sulmuese + mbretëreshat në fusha të bllokuara. f(s) = 0 <=> zgjidhje."""
    return attacking_pairs(q) + len(blocked_rows(q, inst))


def is_goal(q, inst: Instance) -> bool:
    return objective(q, inst) == 0


# ---- minimum vertex cover (ekzakt) për grafe të vogla konfliktesh -----------
_VC_CACHE: dict = {}


def _remove(adj: dict, vs) -> dict:
    vs = set(vs)
    new = {}
    for u, nb in adj.items():
        if u in vs:
            continue
        nb2 = nb - vs
        if nb2:
            new[u] = nb2
    return new


def _vc(adj: dict) -> int:
    """Branch & reduce: tau(G) = min(1 + tau(G - v), deg(v) + tau(G - N(v)))."""
    if not adj:
        return 0
    for v, nb in adj.items():            # reduktimi: kulm me shkallë 1 -> merr fqinjin
        if len(nb) == 1:
            (u,) = tuple(nb)
            return 1 + _vc(_remove(adj, [u]))
    v = max(adj, key=lambda x: len(adj[x]))
    return min(1 + _vc(_remove(adj, [v])), len(adj[v]) + _vc(_remove(adj, adj[v])))


def min_vertex_cover(edges) -> int:
    key = frozenset(edges)
    if key in _VC_CACHE:
        return _VC_CACHE[key]
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    res = _vc(dict(adj))
    _VC_CACHE[key] = res
    return res


def maximal_matching(edges) -> int:
    """Matching maksimal (greedy). |M| <= nu(G) <= tau(G) -> kufi i poshtëm admissible."""
    used, m = set(), 0
    for a, b in sorted(edges):
        if a not in used and b not in used:
            used.add(a)
            used.add(b)
            m += 1
    return m


# ---- Heuristikat e F1 -------------------------------------------------------
def h0_zero(q, inst):
    return 0


def h1_pairs(q, inst):
    """h1 = numri i çifteve sulmuese + mbretëreshat e bllokuara (JO admissible)."""
    return attacking_pairs(q) + len(blocked_rows(q, inst))


def h2_queens(q, inst):
    """h2 = numri i mbretëreshave 'problematike' (në konflikt ose të bllokuara) (JO admissible)."""
    bad = set(blocked_rows(q, inst))
    for g in line_groups(q):
        bad.update(g)
    return len(bad)


def h3_maxline(q, inst):
    """h3 = max( max_vijë (m_vijë - 1), |B_q| )  (admissible, konsistente, e dobët)."""
    excess = max((len(g) - 1 for g in line_groups(q)), default=0)
    return max(excess, len(blocked_rows(q, inst)))


def h4_cover(q, inst):
    """h4 = |B_q| + tau(G[V \\ B_q])  - PROPOZIMI: admissible dhe konsistente."""
    B = set(blocked_rows(q, inst))
    edges = {(a, b) for (a, b) in conflict_edges(q) if a not in B and b not in B}
    return len(B) + min_vertex_cover(edges)


def h5_matching(q, inst):
    """h5 = |B_q| + |M|, M matching maksimal (greedy) në G[V \\ B_q]  (admissible, më e lirë)."""
    B = set(blocked_rows(q, inst))
    edges = {(a, b) for (a, b) in conflict_edges(q) if a not in B and b not in B}
    return len(B) + maximal_matching(edges)


HEURISTICS = {
    "zero": h0_zero,       # A* me h = 0  ==  Uniform-Cost Search / BFS (kosto njësi)
    "pairs": h1_pairs,
    "queens": h2_queens,
    "maxline": h3_maxline,
    "cover": h4_cover,
    "matching": h5_matching,
}
HEUR_LABEL = {
    "zero": "h0 = 0 (UCS)", "pairs": "h1 çiftet", "queens": "h2 mbretëreshat",
    "maxline": "h3 max-vijë", "cover": "h4 vertex-cover", "matching": "h5 matching",
}


@dataclass
class SearchResult:
    status: str                      # "found" | "exhausted" | "limit"
    cost: int | None
    path: list = field(default_factory=list)   # lista e (gjendje, lëvizje)
    expanded: int = 0
    generated: int = 0
    reopened: int = 0
    max_frontier: int = 0
    time: float = 0.0
    h_start: int = 0
    goal: tuple | None = None


def successors_repair(q, inst: Instance):
    n = len(q)
    for r in range(n):
        cur = q[r]
        head, tail = q[:r], q[r + 1:]
        for c in range(n):
            if c != cur and (r, c) not in inst.blocked:
                yield (r, cur, c), head + (c,) + tail


def astar_repair(inst: Instance, start: tuple, heuristic: str = "cover",
                 max_expanded: int = 200_000, time_limit: float = 60.0, weight: float = 1.0) -> SearchResult:
    """A* (graph search me ri-hapje) mbi F1:  f(n) = g(n) + W·h(n).
    W = 1: A* klasik - kthen numrin MINIMAL të lëvizjeve nëse h është admissible.
    W > 1: Weighted A* - më i shpejtë; për h admissible kostoja është <= W · optimumi."""
    h = HEURISTICS[heuristic]
    h_cache: dict = {}

    def H(s):
        v = h_cache.get(s)
        if v is None:
            v = h(s, inst)
            h_cache[s] = v
        return v

    t0 = time.perf_counter()
    counter = itertools.count()
    hs = H(start)
    open_heap = [(weight * hs, hs, next(counter), 0, start)]
    g_best = {start: 0}
    parent = {start: None}
    closed = set()
    expanded = generated = reopened = 0
    max_frontier = 1

    def build(res: SearchResult, goal):
        path, s = [], goal
        while s is not None:
            p = parent[s]
            path.append((s, p[1] if p else None))
            s = p[0] if p else None
        res.path = path[::-1]
        res.goal = goal
        res.cost = g_best[goal]
        return res

    while open_heap:
        f, hv, _, g, q = heapq.heappop(open_heap)
        if g != g_best[q] or q in closed:     # hyrje e vjetruar ose e mbyllur tashmë
            continue
        if is_goal(q, inst):
            res = SearchResult("found", None, expanded=expanded, generated=generated, reopened=reopened,
                               max_frontier=max_frontier, time=time.perf_counter() - t0, h_start=hs)
            return build(res, q)
        closed.add(q)
        expanded += 1
        if expanded >= max_expanded or time.perf_counter() - t0 > time_limit:
            return SearchResult("limit", None, expanded=expanded, generated=generated, reopened=reopened,
                                max_frontier=max_frontier, time=time.perf_counter() - t0, h_start=hs)
        g2 = g + 1
        for move, child in successors_repair(q, inst):
            generated += 1
            if g2 < g_best.get(child, INF):
                if child in closed:               # ri-hapje (nevojitet vetëm për h jo-konsistente)
                    closed.discard(child)
                    reopened += 1
                g_best[child] = g2
                parent[child] = (q, move)
                hc = H(child)
                heapq.heappush(open_heap, (g2 + weight * hc, hc, next(counter), g2, child))
        if len(open_heap) > max_frontier:
            max_frontier = len(open_heap)
    return SearchResult("exhausted", None, expanded=expanded, generated=generated, reopened=reopened,
                        max_frontier=max_frontier, time=time.perf_counter() - t0, h_start=hs)


# ---------------------------------------------------------------------------
# F2: formulimi konstruktiv me kosto shkeljesh
# ---------------------------------------------------------------------------
class ConstructiveModel:
    """Modeli dual rresht/kolonë me bitmask: çdo rresht DHE çdo kolonë duhet të marrë saktësisht
    një mbretëreshë. Kandidatët e një rreshti/kolone = fushat e pasulmuara; 'të lira' nëse nuk janë
    të bllokuara (kosto 0), 'të bllokuara' (kosto 1)."""

    def __init__(self, inst: Instance):
        n = inst.n
        self.inst, self.n, self.FULL = inst, n, (1 << n) - 1
        self.row_free = [0] * n
        self.row_blk = [0] * n
        self.col_free = [0] * n
        self.col_blk = [0] * n
        for r in range(n):
            for c in range(n):
                if (r, c) in inst.blocked:
                    self.row_blk[r] |= 1 << c
                    self.col_blk[c] |= 1 << r
                else:
                    self.row_free[r] |= 1 << c
                    self.col_free[c] |= 1 << r

    def analyze(self, q, heuristic: str = "matching"):
        """Kthen (rows_info, cols_info, h).
        heuristic = 'dead':     h = max(#rreshta 'të vdekur', #kolona 'të vdekura'), 'i vdekur' = pa
                                kandidat të lirë (duhet fushë e bllokuar => kosto >= 1).
        heuristic = 'matching': h = (#rreshta të pavendosur) - nu_free, ku nu_free = matching maksimal
                                rresht-kolonë vetëm me fusha të lira (problemi i relaksuar pa diagonale
                                = assignment). Dominon 'dead'. Gjithashtu: nëse nuk ekziston matching
                                i përsosur me të gjithë kandidatët (të lirë + të bllokuar) => dead end.
        h = inf nëse një rresht/kolonë nuk ka asnjë kandidat. Të dyja admissible + konsistente."""
        n, FULL = self.n, self.FULL
        cols_used = rows_used = D1 = E1 = D2 = 0
        for r, c in enumerate(q):
            if c >= 0:
                rows_used |= 1 << r
                cols_used |= 1 << c
                D1 |= 1 << (c - r + n - 1)      # diagonalet, indeksuar për rreshtat
                E1 |= 1 << (r - c + n - 1)      # diagonalet, indeksuar për kolonat
                D2 |= 1 << (r + c)              # antidiagonalet
        rows_info, dead_rows = {}, 0
        for r in range(n):
            if q[r] >= 0:
                continue
            att = cols_used | ((D1 >> (n - 1 - r)) & FULL) | ((D2 >> r) & FULL)
            free, blk = self.row_free[r] & ~att, self.row_blk[r] & ~att
            if not free:
                if not blk:
                    return None, None, INF
                dead_rows += 1
            rows_info[r] = (free, blk)
        cols_info, dead_cols = {}, 0
        for c in range(n):
            if (cols_used >> c) & 1:
                continue
            att = rows_used | ((E1 >> (n - 1 - c)) & FULL) | ((D2 >> c) & FULL)
            free, blk = self.col_free[c] & ~att, self.col_blk[c] & ~att
            if not free:
                if not blk:
                    return None, None, INF
                dead_cols += 1
            cols_info[c] = (free, blk)
        if heuristic == "dead":
            return rows_info, cols_info, max(dead_rows, dead_cols)
        # matching maksimal (algoritmi i Kuhn-it me shtigje zmadhuese) mbi fushat e lira
        nu_free, match_col = _max_matching({r: fr for r, (fr, bl) in rows_info.items()})
        # a ekziston matching i përsosur me të gjithë kandidatët?  (zmadhojmë matching-un e lirë)
        nu_all, _ = _max_matching({r: fr | bl for r, (fr, bl) in rows_info.items()}, dict(match_col))
        if nu_all < len(rows_info):
            return None, None, INF
        return rows_info, cols_info, len(rows_info) - nu_free


def _max_matching(adj: dict, match_col: dict | None = None):
    """Matching maksimal në grafin bipartit rreshta -> kolona (bitmask). Kthen (|M|, match_col)."""
    match_col = {} if match_col is None else match_col
    match_row = {r: c for c, r in match_col.items()}

    def augment(r, seen):
        m = adj[r] & ~seen[0]
        while m:
            low = m & -m
            c = low.bit_length() - 1
            m ^= low
            seen[0] |= low
            if c not in match_col or augment(match_col[c], seen):
                match_col[c] = r
                match_row[r] = c
                return True
        return False

    for r in adj:
        if r not in match_row:
            augment(r, [0])
    return len(match_col), match_col


def _bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def astar_constructive(inst: Instance, heuristic: str = "matching",
                       max_expanded: int = 300_000, time_limit: float = 120.0) -> SearchResult:
    """A* mbi vendosjet e pjesshme: kosto = fushat e bllokuara të përdorura.
    Variabla e radhës = rreshti ose kolona me më pak kandidatë (MRV, AIMA 6.3.1).
    heuristic: 'zero' (UCS), 'dead', 'matching' (shih ConstructiveModel.analyze).
    Zgjerim i pjesshëm (Partial Expansion A*): fëmijët me kosto 1 (fusha të bllokuara) gjenerohen
    vetëm kur frontier-i arrin te f = g + 1, përmes një hyrjeje 'të shtyrë' me f = g + 1."""
    t0 = time.perf_counter()
    model = ConstructiveModel(inst)
    n = inst.n
    use_heuristic = heuristic != "zero"
    hmode = "matching" if heuristic == "zero" else heuristic   # edhe me h = 0 ruajmë dead-end test-in
    start = tuple([-1] * n)
    counter = itertools.count()
    _, _, hs = model.analyze(start, hmode)
    if hs == INF:
        return SearchResult("exhausted", None, [], 0, 0, 0, 0, time.perf_counter() - t0, hs)
    if not use_heuristic:
        hs = 0
    # hyrja: (f, -thellësia, -slack (LCV), counter, gjendja, deferred)
    open_heap = [(hs, 0, 0, next(counter), start, False)]
    g_best = {start: 0}
    parent = {start: None}
    closed = set()
    expanded = generated = 0
    max_frontier = 1

    def push_children(q, g, depth, children):
        nonlocal generated
        for (r, c), cost in children:
            child = q[:r] + (c,) + q[r + 1:]
            generated += 1
            g2 = g + cost
            if g2 < g_best.get(child, INF):
                rows_i, cols_i, hc = model.analyze(child, hmode)
                if hc == INF:                                # dead end: nuk futet në frontier
                    continue
                slack = sum((fr | bl).bit_count() for fr, bl in rows_i.values())
                g_best[child] = g2
                parent[child] = (q, (r, c))
                heapq.heappush(open_heap, (g2 + (hc if use_heuristic else 0), -depth, -slack,
                                           next(counter), child, False))

    while open_heap:
        f, negdepth, _, _, q, deferred = heapq.heappop(open_heap)
        g = g_best[q]
        if deferred:
            # zgjerimi i shtyrë: fëmijët me kosto 1 të nyjes q (q është tashmë e mbyllur)
            rows_info, cols_info, _ = model.analyze(q, hmode)
            kind, idx, fr, bl = _mrv(rows_info, cols_info)
            depth = -negdepth + 1
            if kind == "row":
                children = [((idx, c), 1) for c in _bits(bl)]
            else:
                children = [((r, idx), 1) for r in _bits(bl)]
            push_children(q, g, depth, children)
            continue
        if q in closed:
            continue
        if negdepth == -n:                                   # të gjitha rreshtat e vendosur
            path, s = [], q
            while s is not None:
                p = parent[s]
                path.append((s, p[1] if p else None))
                s = p[0] if p else None
            return SearchResult("found", g, path[::-1], expanded, generated, 0, max_frontier,
                                time.perf_counter() - t0, hs, q)
        closed.add(q)
        expanded += 1
        if expanded >= max_expanded or time.perf_counter() - t0 > time_limit:
            return SearchResult("limit", None, [], expanded, generated, 0, max_frontier,
                                time.perf_counter() - t0, hs)
        rows_info, cols_info, _ = model.analyze(q, hmode)
        kind, idx, fr, bl = _mrv(rows_info, cols_info)
        depth = -negdepth + 1
        if kind == "row":
            children = [((idx, c), 0) for c in _bits(fr)]
        else:
            children = [((r, idx), 0) for r in _bits(fr)]
        push_children(q, g, depth, children)
        if bl:                                               # fëmijët me kosto 1: hyrje e shtyrë
            heapq.heappush(open_heap, (g + 1, negdepth, 0, next(counter), q, True))
        if len(open_heap) > max_frontier:
            max_frontier = len(open_heap)
    return SearchResult("exhausted", None, [], expanded, generated, 0, max_frontier,
                        time.perf_counter() - t0, hs)


def _mrv(rows_info, cols_info):
    """Variabla (rresht ose kolonë) me më pak kandidatë të lirë (pastaj të bllokuar) - MRV / fail-first."""
    best, best_key = None, None
    for r, (fr, bl) in rows_info.items():
        key = (fr.bit_count(), bl.bit_count())          # fail-first: më pak fusha të lira
        if best_key is None or key < best_key:
            best, best_key = ("row", r, fr, bl), key
    for c, (fr, bl) in cols_info.items():
        key = (fr.bit_count(), bl.bit_count())
        if key < best_key:
            best, best_key = ("col", c, fr, bl), key
    return best


# ---------------------------------------------------------------------------
# Gjenerimi i instancave
# ---------------------------------------------------------------------------
def explicit_solution(n: int) -> tuple:
    """Zgjidhja eksplicite e N-Queens (Bernhardsson 1991 / Wikipedia 'Explicit solutions')."""
    if n < 4:
        raise ValueError("n >= 4")
    evens = list(range(2, n + 1, 2))
    odds = list(range(1, n + 1, 2))
    r = n % 6
    if r == 2:
        odds[0], odds[1] = odds[1], odds[0]          # 3, 1, 5, 7, ...
        odds.remove(5)
        odds.append(5)                               # ... dhe 5 në fund
    elif r == 3:
        evens.remove(2)
        evens.append(2)
        odds.remove(1)
        odds.remove(3)
        odds += [1, 3]
    cols = evens + odds                              # kolona (1-based) për rreshtin i
    q = tuple(c - 1 for c in cols)
    assert attacking_pairs(q) == 0, "konstruksioni eksplicit dështoi"
    return q


def random_solution(n: int, rng: random.Random) -> tuple:
    """Zgjidhje e rastësishme e N-Queens: min-conflicts me rinisje (AIMA, Fig. 6.8), DFS për n të vogël."""
    if n < 8:
        def dfs(r, q, cols, d1, d2):
            if r == n:
                return tuple(q)
            cs = list(range(n))
            rng.shuffle(cs)
            for c in cs:
                if c in cols or (r - c) in d1 or (r + c) in d2:
                    continue
                q.append(c)
                cols.add(c); d1.add(r - c); d2.add(r + c)
                res = dfs(r + 1, q, cols, d1, d2)
                if res:
                    return res
                q.pop(); cols.discard(c); d1.discard(r - c); d2.discard(r + c)
            return None
        res = dfs(0, [], set(), set(), set())
        if res is None:
            raise ValueError(f"nuk ka zgjidhje për n = {n}")
        return res
    while True:
        q = [rng.randrange(n) for _ in range(n)]
        for _ in range(50 * n):
            groups = line_groups(q)
            if not groups:
                return tuple(q)
            bad = sorted({r for g in groups for r in g})
            r = rng.choice(bad)
            best, best_c = None, []
            for c in range(n):
                q[r] = c
                conf = sum(1 for rr in range(n) if rr != r and (q[rr] == c or abs(q[rr] - c) == abs(rr - r)))
                if best is None or conf < best:
                    best, best_c = conf, [c]
                elif conf == best:
                    best_c.append(c)
            q[r] = rng.choice(best_c)


def random_instance(n: int, n_blocked: int, k_moves: int, seed: int, start_kind: str = "perturbed"):
    """Instancë e zgjidhshme: zgjidhja referuese S mbetet e pabllokuar.
    start_kind = 'perturbed' (S me k lëvizje të rastësishme), 'formula' (zgjidhja eksplicite),
    'column' (të gjitha në kolonën 0)."""
    rng = random.Random(seed)
    S = random_solution(n, rng)
    cells = [(r, c) for r in range(n) for c in range(n) if S[r] != c]
    blocked = frozenset(rng.sample(cells, min(n_blocked, len(cells))))
    name = f"gen_n{n}_b{len(blocked)}_k{k_moves}_s{seed}"
    inst = Instance(n, blocked, name)
    if start_kind == "formula":
        start = explicit_solution(n)
    elif start_kind == "column":
        start = tuple([0] * n)
    else:
        start = list(S)
        for r in rng.sample(range(n), k_moves):
            options = [c for c in range(n) if c != S[r] and (r, c) not in blocked]
            start[r] = rng.choice(options)
        start = tuple(start)
    return inst, start, S


def dense_instance(n: int, density: float, seed: int) -> Instance:
    """Instancë në stilin e garës ASP: çdo fushë bllokohet me probabilitet 'density' (pa zgjidhje të
    garantuar - mund të jetë e zgjidhshme ose jo)."""
    rng = random.Random(seed)
    blocked = frozenset((r, c) for r in range(n) for c in range(n) if rng.random() < density)
    return Instance(n, blocked, f"dense_n{n}_d{int(density * 100)}_s{seed}")


def reference_status(inst: Instance, time_limit: float = 60.0):
    """Statusi i instancës nga një zgjidhës i pavarur (OR-Tools CP-SAT), nëse është i instaluar."""
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return "?"
    n = inst.n
    m = cp_model.CpModel()
    q = [m.NewIntVar(0, n - 1, f"q{r}") for r in range(n)]
    for r, c in inst.blocked:
        m.Add(q[r] != c)
    m.AddAllDifferent(q)
    m.AddAllDifferent([q[r] + r for r in range(n)])
    m.AddAllDifferent([q[r] - r for r in range(n)])
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = time_limit
    st = s.Solve(m)
    return {cp_model.OPTIMAL: "SAT", cp_model.FEASIBLE: "SAT", cp_model.INFEASIBLE: "UNSAT"}.get(st, "?")


# ---------------------------------------------------------------------------
# Raportimi
# ---------------------------------------------------------------------------
class Tee:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, *args):
        s = " ".join(str(a) for a in args)
        print(s)
        self.f.write(s + "\n")
        self.f.flush()

    def close(self):
        self.f.close()


def fmt(x):
    if isinstance(x, float):
        return f"{x:.3f}"
    if isinstance(x, int):
        return f"{x:,}"
    return str(x)


def table(out, headers, rows):
    widths = [max(len(str(h)), *(len(fmt(r[i])) for r in rows)) for i, h in enumerate(headers)]
    out("| " + " | ".join(str(h).ljust(w) for h, w in zip(headers, widths)) + " |")
    out("|" + "|".join("-" * (w + 2) for w in widths) + "|")
    for r in rows:
        out("| " + " | ".join(fmt(v).rjust(w) if isinstance(v, (int, float)) else fmt(v).ljust(w)
                             for v, w in zip(r, widths)) + " |")


def describe_path(res: SearchResult, inst: Instance, out):
    for i, (s, mv) in enumerate(res.path):
        if mv is None:
            out(f"  hapi 0 (fillimi): f = {objective(s, inst)}  q = {[c + 1 for c in s]}")
        else:
            r, a, b = mv
            out(f"  hapi {i}: rreshti {r + 1}: kolona {a + 1} -> {b + 1}   (f = {objective(s, inst)})")


# ---------------------------------------------------------------------------
# Eksperimentet
# ---------------------------------------------------------------------------
ALL_H = ["zero", "pairs", "queens", "maxline", "cover", "matching"]


def exp_admissibility(out, seeds=range(1, 11), max_expanded=150_000, time_limit=60.0):
    """N i vogël: krahasim me UCS (h = 0) si e vërteta bazë për optimalitetin."""
    out("=" * 110)
    out("EKSPERIMENTI 1: Admissibility dhe optimaliteti (N = 6, 7, 8; N fusha të bllokuara; fillimi = zgjidhje e")
    out("               prishur me k = 1..3 lëvizje; 10 instanca për çdo (N, k); UCS = referenca optimale)")
    out("=" * 110)
    agg = {h: {"opt": 0, "runs": 0, "exp": [], "time": [], "excess": [], "over": 0, "maxover": 0} for h in ALL_H}
    detail = []
    for n in (6, 7, 8):
        for k in (1, 2, 3):
            for seed in seeds:
                inst, start, S = random_instance(n, n, k, seed)
                res = {h: astar_repair(inst, start, h, max_expanded, time_limit) for h in ALL_H}
                opt = res["zero"].cost
                assert opt is not None and opt <= k
                for h in ALL_H:
                    r, a = res[h], agg[h]
                    assert r.status == "found" and is_goal(r.goal, inst) and r.cost >= opt
                    a["runs"] += 1
                    a["exp"].append(r.expanded)
                    a["time"].append(r.time)
                    a["excess"].append(r.cost - opt)
                    a["opt"] += r.cost == opt
                    if r.h_start > opt:
                        a["over"] += 1
                        a["maxover"] = max(a["maxover"], r.h_start - opt)
                detail.append((n, k, seed, opt, *(res[h].cost for h in ALL_H[1:]),
                               *(res[h].h_start for h in ALL_H[1:])))
    out("\nDetaje (çdo e 5-ta instancë): kostoja e gjetur c(h) dhe vlera fillestare h(s0); opt = kostoja optimale")
    table(out, ["N", "k", "seed", "opt", "c(h1)", "c(h2)", "c(h3)", "c(h4)", "c(h5)",
                "h1(s0)", "h2(s0)", "h3(s0)", "h4(s0)", "h5(s0)"], detail[::5])
    out("\nPërmbledhje mbi 90 instanca:")
    rows = []
    for h in ALL_H:
        a = agg[h]
        rows.append((HEUR_LABEL[h], f"{a['opt']}/{a['runs']}", f"{statistics.mean(a['excess']):.2f}",
                     max(a["excess"]), f"{a['over']}/{a['runs']}", a["maxover"],
                     int(statistics.mean(a["exp"])), max(a["exp"]), statistics.mean(a["time"])))
    table(out, ["Heuristika", "zgjidhje optimale", "tepricë mes.", "tepricë max", "h(s0) > h*(s0)",
                "mbivlerësim max", "nyje mes.", "nyje max", "koha mes. (s)"], rows)
    out("\nh(s0) > h*(s0) do të thotë që heuristika e mbivlerëson koston e vërtetë (shkelje e admissibility).")


def exp_scalability(out, ns=(10, 15, 20, 30), ks=(2, 3, 4, 5), seeds=range(1, 4),
                    max_expanded=50_000, time_limit=10.0):
    out("=" * 110)
    out("EKSPERIMENTI 2: Shkallëzimi (N = 10..30, k = 2..5 lëvizje, N fusha të bllokuara, 3 instanca për çdo çift;")
    out(f"               limit {time_limit:.0f}s / {max_expanded:,} nyje për ekzekutim; kostoja e h4 = referenca optimale)")
    out("=" * 110)
    heuristics = ["pairs", "queens", "maxline", "cover", "matching"]
    summary = []
    tot = {h: {"solved": 0, "opt": 0, "n": 0} for h in heuristics}
    for n in ns:
        for k in ks:
            stats = {h: {"solved": 0, "opt": 0, "exp": [], "time": [], "cost": []} for h in heuristics}
            for seed in seeds:
                inst, start, S = random_instance(n, n, k, seed)
                res = {h: astar_repair(inst, start, h, max_expanded, time_limit) for h in heuristics}
                ref = res["cover"].cost
                for h in heuristics:
                    r, s = res[h], stats[h]
                    tot[h]["n"] += 1
                    if r.status == "found":
                        assert is_goal(r.goal, inst)
                        s["solved"] += 1
                        s["exp"].append(r.expanded)
                        s["time"].append(r.time)
                        s["cost"].append(r.cost)
                        tot[h]["solved"] += 1
                        if ref is not None and r.cost == ref:
                            s["opt"] += 1
                            tot[h]["opt"] += 1
            for h in heuristics:
                s = stats[h]
                summary.append((n, k, HEUR_LABEL[h], f"{s['solved']}/{len(seeds)}",
                                f"{s['opt']}/{s['solved']}" if s["solved"] else "-",
                                f"{statistics.mean(s['cost']):.2f}" if s["cost"] else "-",
                                int(statistics.mean(s["exp"])) if s["exp"] else "-",
                                f"{statistics.mean(s['time']):.3f}" if s["time"] else "-"))
    table(out, ["N", "k", "Heuristika", "zgjidhur", "optimale", "kosto mes.", "nyje mes.", "koha mes. (s)"], summary)
    out("\nGjithsej:")
    table(out, ["Heuristika", "zgjidhur", "optimale (ndër të zgjidhurat)"],
          [(HEUR_LABEL[h], f"{t['solved']}/{t['n']}", f"{t['opt']}/{t['solved']}") for h, t in tot.items()])


def exp_column_start(out, ns=(6, 7, 8, 9, 10), max_expanded=200_000, time_limit=60.0):
    out("=" * 110)
    out("EKSPERIMENTI 3: Fillimi 'kolonë' (të gjitha mbretëreshat në kolonën 1; pa fusha të bllokuara)")
    out("=" * 110)
    heuristics = ["pairs", "queens", "maxline", "cover", "matching"]
    rows = []
    for n in ns:
        inst = Instance(n, frozenset(), f"column_n{n}")
        start = tuple([0] * n)
        for h in heuristics:
            r = astar_repair(inst, start, h, max_expanded, time_limit)
            rows.append((n, HEUR_LABEL[h], r.h_start, r.status, r.cost if r.cost is not None else "-",
                         r.expanded, r.generated, r.reopened, r.time))
    table(out, ["N", "Heuristika", "h(s0)", "statusi", "kosto", "nyje", "gjeneruar", "ri-hapur", "koha (s)"], rows)
    out("Shënim: grafi i konflikteve në s0 është klika K_N, prandaj h4(s0) = N - 1 = h*(s0): heuristika është")
    out("ekzakte në gjendjen fillestare, kurse h1(s0) = N(N-1)/2 dhe h2(s0) = N e mbivlerësojnë koston.")


def exp_formula_start(out, ns=(8, 12, 16, 20), frac=0.10, seeds=range(1, 4),
                      max_expanded=60_000, time_limit=20.0):
    out("=" * 110)
    out("EKSPERIMENTI 4: Zgjidhja e një instance pa konfigurim fillestar: fillimi = zgjidhja eksplicite e")
    out("               N-Queens (pa fusha të bllokuara), 10% e fushave të bllokuara rastësisht")
    out("=" * 110)
    rows = []
    for n in ns:
        for seed in seeds:
            inst, start, S = random_instance(n, int(frac * n * n), 0, seed, start_kind="formula")
            nb = len(blocked_rows(start, inst))
            for h, w in (("cover", 1.0), ("matching", 1.0), ("cover", 2.0), ("pairs", 1.0)):
                r = astar_repair(inst, start, h, max_expanded, time_limit, w)
                if r.status == "found":
                    assert is_goal(r.goal, inst)
                rows.append((n, seed, len(inst.blocked), nb, HEUR_LABEL[h] + (f", W={w:g}" if w != 1 else ""),
                             r.h_start, r.status, r.cost if r.cost is not None else "-", r.expanded, r.time))
    table(out, ["N", "seed", "|B|", "mbret. të bllokuara", "Heuristika", "h(s0)", "statusi", "kosto",
                "nyje", "koha (s)"], rows)


def exp_weighted(out, ns=(20, 30), ks=(5, 6, 7), seeds=range(1, 4), max_expanded=60_000, time_limit=20.0):
    out("=" * 110)
    out("EKSPERIMENTI 5: Weighted A*  f = g + W·h4  (h4 admissible => kostoja <= W · optimumi)")
    out("=" * 110)
    rows = []
    for n in ns:
        for k in ks:
            for w in (1.0, 1.5, 2.0, 3.0):
                solved, costs, exps, times = 0, [], [], []
                for seed in seeds:
                    inst, start, S = random_instance(n, n, k, seed)
                    r = astar_repair(inst, start, "cover", max_expanded, time_limit, w)
                    if r.status == "found":
                        assert is_goal(r.goal, inst) and r.cost <= k * w + 1e-9
                        solved += 1
                        costs.append(r.cost)
                        exps.append(r.expanded)
                        times.append(r.time)
                rows.append((n, k, f"{w:g}", f"{solved}/{len(seeds)}",
                             f"{statistics.mean(costs):.2f}" if costs else "-",
                             int(statistics.mean(exps)) if exps else "-",
                             f"{statistics.mean(times):.3f}" if times else "-"))
    table(out, ["N", "k (kufi i sipërm i optimumit)", "W", "zgjidhur", "kosto mes.", "nyje mes.", "koha mes. (s)"], rows)


def exp_dense(out, ns=(8, 10, 12, 14, 16), densities=(0.4, 0.5, 0.6, 0.7), seeds=range(1, 4),
              max_expanded=200_000, time_limit=30.0):
    out("=" * 110)
    out("EKSPERIMENTI 6: Formulimi konstruktiv F2 në instanca të dendura në stilin e garës ASP")
    out("               (çdo fushë e bllokuar me probabilitet p; statusi referues nga OR-Tools CP-SAT)")
    out("=" * 110)
    rows = []
    agree = total = 0
    for n in ns:
        for p in densities:
            for seed in seeds:
                inst = dense_instance(n, p, seed)
                ref = reference_status(inst)
                r = astar_constructive(inst, "matching", max_expanded, time_limit)
                if r.status == "found":
                    assert attacking_pairs(r.goal) == 0 and len(blocked_rows(r.goal, inst)) == r.cost
                    mine = "SAT" if r.cost == 0 else "UNSAT"
                elif r.status == "exhausted":
                    mine = "UNSAT"
                else:
                    mine = "limit"
                if ref in ("SAT", "UNSAT") and mine != "limit":
                    total += 1
                    agree += ref == mine
                rows.append((n, f"{p:.1f}", seed, len(inst.blocked), ref, mine,
                             r.cost if r.cost is not None else "-", r.expanded, r.generated, r.time))
    table(out, ["N", "p", "seed", "|B|", "referenca", "A* (F2)", "kosto min.", "nyje", "gjeneruar", "koha (s)"], rows)
    out(f"\nPajtimi me referencën: {agree}/{total}. kosto min. = numri minimal i fushave të bllokuara që duhen")
    out("përdorur; 0 <=> instanca është e zgjidhshme (SAT), > 0 <=> e pazgjidhshme (A* e vërteton pasi shteron")
    out("të gjitha nyjet me f = 0).")


def exact_distances(inst: Instance):
    """h*(s) për TË GJITHA gjendjet e F1 (N^N gjendje): BFS mbrapsht nga të gjitha gjendjet goal.
    Paraardhësit e s' janë gjendjet s që ndryshojnë në një rresht r, ku fusha (r, s'[r]) është e pabllokuar."""
    n = inst.n
    dist = {}
    frontier = [q for q in itertools.product(range(n), repeat=n) if is_goal(q, inst)]
    for q in frontier:
        dist[q] = 0
    d = 0
    while frontier:
        d += 1
        nxt = []
        for q in frontier:
            for r in range(n):
                if (r, q[r]) in inst.blocked:
                    continue
                head, tail = q[:r], q[r + 1:]
                for c in range(n):
                    if c != q[r]:
                        p = head + (c,) + tail
                        if p not in dist:
                            dist[p] = d
                            nxt.append(p)
        frontier = nxt
    return dist


def exp_selftest(out):
    """Verifikim shterues në tabela të vogla: admissibility dhe konsistenca e çdo heuristike,
    optimaliteti i A* dhe i formulimit F2 kundrejt numërimit të plotë."""
    out("=" * 110)
    out("VERIFIKIM SHTERUES (të gjitha N^N gjendjet e F1; h* = distanca ekzakte me BFS mbrapsht nga goal-et)")
    out("=" * 110)
    names = ["pairs", "queens", "maxline", "cover", "matching"]
    rows = []
    rng = random.Random(3)
    for n, n_blocked, seed in ((4, 3, 0), (5, 4, 1), (5, 6, 2), (6, 6, 3), (6, 9, 4)):
        if seed == 0:
            inst = parse_asp("num(1). num(2). num(3). num(4). block(1,1). block(2,2). block(4,3).", "zyrtare 4x4")
        else:
            inst, _, _ = random_instance(n, n_blocked, 0, seed)
        dist = exact_distances(inst)
        states = list(dist)
        assert len(states) == n ** n, "ka gjendje nga të cilat goal-i është i paarritshëm"
        stat = {h: {"over": 0, "maxover": 0, "incons": 0, "sum": 0} for h in names}
        hval = {h: {} for h in names}
        for q in states:
            for h in names:
                v = HEURISTICS[h](q, inst)
                hval[h][q] = v
                stat[h]["sum"] += v
                if v > dist[q]:
                    stat[h]["over"] += 1
                    stat[h]["maxover"] = max(stat[h]["maxover"], v - dist[q])
        for q in states:                                   # konsistenca: h(s) <= 1 + h(s') për çdo lëvizje
            for _, child in successors_repair(q, inst):
                for h in names:
                    if hval[h][q] > 1 + hval[h][child]:
                        stat[h]["incons"] += 1
        hstar_mean = sum(dist.values()) / len(states)
        for h in names:
            s = stat[h]
            rows.append((inst.name or f"N={n}", n, len(inst.blocked), f"{len(states):,}", f"{hstar_mean:.2f}",
                         HEUR_LABEL[h], f"{s['sum'] / len(states):.2f}",
                         f"{s['over']:,} ({100 * s['over'] / len(states):.1f}%)", s["maxover"], f"{s['incons']:,}"))
        # A* me heuristikat admissible kthen saktësisht h*(s0) për fillime të rastësishme
        for _ in range(15):
            s0 = rng.choice(states)
            for h in ("maxline", "cover", "matching"):
                r = astar_repair(inst, s0, h)
                assert r.status == "found" and r.cost == dist[s0], (h, s0, r.cost, dist[s0])
    table(out, ["instanca", "N", "|B|", "gjendje", "h* mes.", "Heuristika", "h mes.", "h > h* (gjendje)",
                "mbivlerësim max", "shkelje konsistence"], rows)
    out("\nA* me h3, h4, h5 ktheu saktësisht h*(s0) në 75 fillime të rastësishme (15 për instancë).")
    out("h > h*  = shkelje e admissibility;  shkelje konsistence = çifte (s, s') me h(s) > 1 + h(s').")

    out("\nF2 (konstruktiv): kostoja minimale kundrejt numërimit të plotë të të gjitha vendosjeve pa sulme")
    checked = 0
    for n in (5, 6, 7, 8):
        sols = []

        def rec(r, q, cols, d1, d2):
            if r == n:
                sols.append(tuple(q))
                return
            for c in range(n):
                if c not in cols and (r - c) not in d1 and (r + c) not in d2:
                    rec(r + 1, q + [c], cols | {c}, d1 | {r - c}, d2 | {r + c})
        rec(0, [], frozenset(), frozenset(), frozenset())
        for p in (0.3, 0.5, 0.7):
            for seed in range(1, 6):
                inst = dense_instance(n, p, seed)
                truth = min(len(blocked_rows(q, inst)) for q in sols)
                for hname in ("zero", "dead", "matching"):
                    r = astar_constructive(inst, hname)
                    assert r.status == "found" and r.cost == truth, (n, p, seed, hname, r.cost, truth)
                    assert attacking_pairs(r.goal) == 0 and len(blocked_rows(r.goal, inst)) == truth
                checked += 1
    out(f"  {checked} instanca (N = 5..8, p = 0.3/0.5/0.7): kostoja e A* = minimumi ekzakt për h = 0, 'dead', 'matching'.")


def demo(out):
    out("=" * 110)
    out("DEMO: shembulli zyrtar nga faqja e ASP Competition (N = 4, block(1,1), block(2,2), block(4,3))")
    out("=" * 110)
    text = "num(1). num(2). num(3). num(4).\nblock(1,1). block(2,2). block(4,3).\n"
    inst = parse_asp(text, "example_4x4")
    out(text.strip())
    out("\nTabela (# = e bllokuar):")
    out(board_str(inst))
    out("\n-- F2: A* konstruktiv (kosto = fusha të bllokuara të përdorura) --")
    r = astar_constructive(inst)
    out(f"statusi = {r.status}, kosto = {r.cost}, nyje të zgjeruara = {r.expanded}, gjeneruar = {r.generated}")
    out("zgjidhja: " + solution_to_asp(r.goal))
    out(board_str(inst, r.goal))
    out("\n-- F1: A* me gjendje të plota nga fillimi 'kolonë' (të gjitha në kolonën 1) --")
    start = (0, 0, 0, 0)
    out(f"s0 = {[c + 1 for c in start]}, f(s0) = {objective(start, inst)} (6 çifte sulmuese + 1 mbretëreshë e bllokuar)")
    for h in ALL_H:
        r = astar_repair(inst, start, h)
        out(f"{HEUR_LABEL[h]:<20} h(s0) = {r.h_start}  kosto = {r.cost}  nyje = {r.expanded:>3}  "
            f"gjeneruar = {r.generated:>4}  ri-hapur = {r.reopened}")
    r = astar_repair(inst, start, "cover")
    out("\nShtegu optimal me h4 (vertex cover):")
    describe_path(r, inst, out)
    out("zgjidhja: " + solution_to_asp(r.goal))
    out(board_str(inst, r.goal))
    out("\nTë gjitha zgjidhjet e instancës (numërim i plotë): " +
        "; ".join(solution_to_asp(q) for q in itertools.product(range(4), repeat=4) if is_goal(q, inst)))


def cmd_solve(args):
    inst = load_instance(args.file)
    print(f"Instanca {inst.name}: N = {inst.n}, fusha të bllokuara = {len(inst.blocked)}")
    if args.mode == "constructive":
        r = astar_constructive(inst, args.heuristic_f2, args.max_expanded, args.time_limit)
        print(f"F2 A* konstruktiv: statusi = {r.status}, kosto = {r.cost}, nyje = {r.expanded:,}, "
              f"gjeneruar = {r.generated:,}, koha = {r.time:.3f}s")
        if r.status == "found":
            print("E zgjidhshme." if r.cost == 0 else
                  f"E pazgjidhshme: çdo vendosje përdor të paktën {r.cost} fushë(a) të bllokuar(a).")
            print(solution_to_asp(r.goal))
            if args.board:
                print(board_str(inst, r.goal))
    else:
        start = inst.init
        if start is None or any(c < 0 for c in start):
            start = explicit_solution(inst.n) if args.start == "formula" else tuple([0] * inst.n)
        print(f"fillimi: {[c + 1 for c in start]}  (f = {objective(start, inst)})")
        r = astar_repair(inst, start, args.heuristic, args.max_expanded, args.time_limit, args.weight)
        print(f"F1 A* ({HEUR_LABEL[args.heuristic]}, W = {args.weight:g}): statusi = {r.status}, kosto = {r.cost}, "
              f"nyje = {r.expanded:,}, gjeneruar = {r.generated:,}, ri-hapur = {r.reopened}, koha = {r.time:.3f}s")
        if r.status == "found":
            describe_path(r, inst, print)
            print(solution_to_asp(r.goal))
            if args.board:
                print(board_str(inst, r.goal))


def cmd_random(args):
    inst, start, S = random_instance(args.n, args.blocked, args.moves, args.seed, args.start)
    print(instance_to_asp(inst, start))
    print(board_str(inst, start))
    print(f"\nfillimi f = {objective(start, inst)}; zgjidhja referuese S = {[c + 1 for c in S]}")
    for h in ALL_H:
        if h == "zero" and args.n > 9:
            continue
        r = astar_repair(inst, start, h, args.max_expanded, args.time_limit)
        print(f"{HEUR_LABEL[h]:<20} h(s0) = {r.h_start:>2}  statusi = {r.status:<9} kosto = {str(r.cost):<4} "
              f"nyje = {r.expanded:>8,}  gjeneruar = {r.generated:>10,}  koha = {r.time:.3f}s")
    if args.save:
        with open(args.save, "w", encoding="utf-8") as f:
            f.write(instance_to_asp(inst, start))
        print(f"u ruajt në {args.save}")


EXPERIMENTS = {
    "demo": ("rezultatet_0_demo.txt", demo),
    "admissibility": ("rezultatet_1_admissibility.txt", exp_admissibility),
    "scalability": ("rezultatet_2_shkallezimi.txt", exp_scalability),
    "column": ("rezultatet_3_kolona.txt", exp_column_start),
    "formula": ("rezultatet_4_formula.txt", exp_formula_start),
    "weighted": ("rezultatet_5_weighted.txt", exp_weighted),
    "dense": ("rezultatet_6_dense_f2.txt", exp_dense),
    "selftest": ("rezultatet_7_verifikimi.txt", exp_selftest),
}


def cmd_experiment(args):
    names = list(EXPERIMENTS) if args.name == "all" else [args.name]
    for name in names:
        fname, fn = EXPERIMENTS[name]
        out = Tee(os.path.join(HERE, fname))
        fn(out)
        out.close()


def main():
    ap = argparse.ArgumentParser(description="Blocked N-Queens me A* (Faza 2, Detyra 1)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo", help="shembulli zyrtar 4x4")

    p = sub.add_parser("solve", help="zgjidh një instancë nga skedari (format ASP)")
    p.add_argument("file")
    p.add_argument("--mode", choices=["constructive", "repair"], default="constructive")
    p.add_argument("--heuristic", choices=ALL_H, default="cover")
    p.add_argument("--weight", type=float, default=1.0, help="pesha W e Weighted A* (F1)")
    p.add_argument("--start", choices=["formula", "column"], default="formula",
                   help="konfigurimi fillestar për --mode repair kur skedari nuk ka init(.,.)")
    p.add_argument("--heuristic-f2", choices=["zero", "dead", "matching"], default="matching",
                   help="heuristika e formulimit konstruktiv F2")
    p.add_argument("--max-expanded", type=int, default=300_000)
    p.add_argument("--time-limit", type=float, default=120.0)
    p.add_argument("--board", action="store_true")

    p = sub.add_parser("random", help="gjenero dhe zgjidh një instancë të rastësishme (F1)")
    p.add_argument("--n", type=int, default=12)
    p.add_argument("--blocked", type=int, default=12)
    p.add_argument("--moves", type=int, default=3)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--start", choices=["perturbed", "formula", "column"], default="perturbed")
    p.add_argument("--max-expanded", type=int, default=200_000)
    p.add_argument("--time-limit", type=float, default=60.0)
    p.add_argument("--save", default=None)

    p = sub.add_parser("experiment", help="eksperimentet e README-së")
    p.add_argument("name", choices=list(EXPERIMENTS) + ["all"])

    args = ap.parse_args()
    if args.cmd == "demo":
        demo(print)
    elif args.cmd == "solve":
        cmd_solve(args)
    elif args.cmd == "random":
        cmd_random(args)
    elif args.cmd == "experiment":
        cmd_experiment(args)


if __name__ == "__main__":
    main()
