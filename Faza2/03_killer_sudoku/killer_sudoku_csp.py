"""
Detyra 3 (Faza 2) - Killer Sudoku si Constraint Satisfaction Problem (CSP)
==========================================================================
Rregullat (https://sudoku.com/killer):
  * çdo rresht, kolonë dhe bllok 3x3 përmban numrat 1..9 saktësisht një herë
  * fusha është e ndarë në "kafaze" (cages); shuma e numrave të një kafazi është e barabartë
    me numrin e shënuar në këndin e tij
  * asnjë numër nuk përsëritet brenda një kafazi

Modeli CSP:
  Variablat:   X[r][c], r, c ∈ {1..9}                         (81 variabla)
  Domain-et:   D(X[r][c]) = {1, ..., 9}
  Constraints: C1  AllDifferent(rreshti r)                     9 constraints
               C2  AllDifferent(kolona c)                      9 constraints
               C3  AllDifferent(blloku b)                      9 constraints
               C4  sum(X[q] : q ∈ kafazi k) = s_k              një për çdo kafaz
               C5  AllDifferent(kafazi k)                      një për çdo kafaz
               C6  X[q] = v për çdo numër të dhënë (opsionale)

Zgjidhësi (AIMA, kap. 6): backtracking search me
  * renditjen e variablave: statike ose MRV (minimum remaining values)
  * inferencën:  none  - vetëm kontroll i konsistencës së vlerës së re
                 fc    - forward checking (≠ me fqinjët + kufijtë e shumës së kafazit)
                 mac   - ruajtja e arc-consistency deri në pikë fikse: ≠ (AC-3 për AllDifferent
                         binar) + GAC e plotë për constraint-in e kafazit (shuma + AllDifferent)
                 mac+  - mac + "hidden singles" (inferencë shtesë nga AllDifferent global)
                 mac45 - mac+ + constraints të nënkuptuara nga "rregulli i 45-shit": çdo rresht,
                         kolonë ose bllok ka shumën 45, prandaj qelitë që "teprojnë" jashtë kafazeve
                         të mbyllura brenda një rajoni (innies/outies) kanë shumë të njohur
Krahasimi me një CP solver industrial: i njëjti model në Google OR-Tools CP-SAT (opsional).

Përdorimi:
    python killer_sudoku_csp.py solve puzzles/wikipedia.txt
    python killer_sudoku_csp.py solve puzzles/expert_1.txt --level mac --no-mrv --count
    python killer_sudoku_csp.py solve puzzles/wikipedia.txt --ortools
    python killer_sudoku_csp.py generate --level hard --seed 3 -o puzzles/hard_3.txt
    python killer_sudoku_csp.py experiment
    python killer_sudoku_csp.py selftest
    python killer_sudoku_csp.py render puzzles/wikipedia.txt -o figures/wikipedia.png
"""

from __future__ import annotations

import argparse
import os
import random
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
sys.setrecursionlimit(10_000)

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = 0b111111111                      # domain-i {1..9} si bitmask (biti v-1 <-> vlera v)
LABELS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


class LimitReached(Exception):
    pass


def popcount(d: int) -> int:
    return d.bit_count()


def values_of(d: int):
    return [v for v in range(1, 10) if d >> (v - 1) & 1]


# ---------------------------------------------------------------------------
# Enigma
# ---------------------------------------------------------------------------
class Puzzle:
    def __init__(self, cages, givens=None, solution=None, name="", comment=""):
        """cages: listë (shuma, [qeli]) ku qelia = indeksi 0..80 (rreshti*9 + kolona)."""
        self.cages = [(int(s), list(cells)) for s, cells in cages]
        self.givens = dict(givens or {})            # qelia -> vlera
        self.solution = solution                    # listë me 81 vlera ose None
        self.name = name
        self.comment = comment

    def validate(self):
        """Kontrollon që kafazet formojnë një ndarje të fushës dhe që janë të lidhura."""
        seen = {}
        for k, (s, cells) in enumerate(self.cages):
            assert 1 <= len(cells) <= 9, f"kafazi {k}: madhësi e pavlefshme"
            for q in cells:
                assert 0 <= q < 81 and q not in seen, f"qelia {divmod(q, 9)} në dy kafaze ose jashtë fushës"
                seen[q] = k
            comp, stack = {cells[0]}, [cells[0]]           # lidhshmëria (4 fqinjësi)
            while stack:
                q = stack.pop()
                r, c = divmod(q, 9)
                for r2, c2 in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                    q2 = r2 * 9 + c2
                    if 0 <= r2 < 9 and 0 <= c2 < 9 and q2 in cells and q2 not in comp:
                        comp.add(q2)
                        stack.append(q2)
            assert len(comp) == len(cells), f"kafazi {k} nuk është i lidhur"
        if self.cages:
            assert len(seen) == 81, f"kafazet mbulojnë {len(seen)} nga 81 qeli"
            assert sum(s for s, _ in self.cages) == 405, "shuma e kafazeve duhet të jetë 405 (= 9·45)"
        return True

    # ---- formati tekstual --------------------------------------------------
    @staticmethod
    def parse(text, name=""):
        cages, givens, solution, comment = [], {}, None, []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                comment.append(line[1:].strip())
                continue
            parts = line.split()
            if parts[0] == "given":
                r, c = map(int, parts[1].split(","))
                givens[(r - 1) * 9 + (c - 1)] = int(parts[2])
            elif parts[0] == "solution":
                digits = "".join(parts[1:])
                assert len(digits) == 81
                solution = [int(ch) for ch in digits]
            else:
                cells = []
                for p in parts[1:]:
                    r, c = map(int, p.split(","))
                    cells.append((r - 1) * 9 + (c - 1))
                cages.append((int(parts[0]), cells))
        return Puzzle(cages, givens, solution, name, "\n".join(comment))

    @staticmethod
    def load(path):
        with open(path, encoding="utf-8") as f:
            p = Puzzle.parse(f.read(), os.path.basename(path))
        p.validate()
        return p

    def dumps(self):
        lines = [f"# {ln}" for ln in self.comment.splitlines()]
        lines.append("# format: <shuma> <rreshti,kolona> ...   (indekset 1..9);  given <r,k> <vlera>;  solution <81 shifra>")
        for s, cells in self.cages:
            lines.append(f"{s} " + " ".join(f"{q // 9 + 1},{q % 9 + 1}" for q in cells))
        for q, v in sorted(self.givens.items()):
            lines.append(f"given {q // 9 + 1},{q % 9 + 1} {v}")
        if self.solution:
            lines.append("solution " + " ".join("".join(map(str, self.solution[r * 9:r * 9 + 9])) for r in range(9)))
        return "\n".join(lines) + "\n"

    def cage_map(self):
        m = [-1] * 81
        for k, (_, cells) in enumerate(self.cages):
            for q in cells:
                m[q] = k
        return m

    def render(self):
        """Harta e kafazeve me etiketa + lista e shumave."""
        m = self.cage_map()
        lines = []
        for r in range(9):
            if r % 3 == 0 and r:
                lines.append("------+-------+------")
            row = []
            for c in range(9):
                if c % 3 == 0 and c:
                    row.append("|")
                row.append(LABELS[m[r * 9 + c]] if m[r * 9 + c] >= 0 else ".")
            lines.append(" ".join(row))
        sums = "  ".join(f"{LABELS[k]}={s}" for k, (s, _) in enumerate(self.cages))
        out = "\n".join(lines) + "\nShumat e kafazeve: " + sums
        if self.givens:
            out += "\nNumrat e dhënë: " + ", ".join(f"({q // 9 + 1},{q % 9 + 1})={v}" for q, v in sorted(self.givens.items()))
        return out


def grid_str(vals):
    lines = []
    for r in range(9):
        if r % 3 == 0 and r:
            lines.append("------+-------+------")
        row = []
        for c in range(9):
            if c % 3 == 0 and c:
                row.append("|")
            row.append(str(vals[r * 9 + c]) if vals[r * 9 + c] else ".")
        lines.append(" ".join(row))
    return "\n".join(lines)


def objective(puzzle: Puzzle, vals) -> int:
    """f(s) = numri i shkeljeve (0 <=> zgjidhje valide). Verifikues i pavarur nga zgjidhësi."""
    f = 0
    units = [[r * 9 + c for c in range(9)] for r in range(9)]
    units += [[r * 9 + c for r in range(9)] for c in range(9)]
    units += [[(br + i) * 9 + bc + j for i in range(3) for j in range(3)] for br in (0, 3, 6) for bc in (0, 3, 6)]
    for u in units:
        f += 9 - len({vals[q] for q in u if 1 <= vals[q] <= 9})
    for s, cells in puzzle.cages:
        f += abs(sum(vals[q] for q in cells) - s)
        f += len(cells) - len({vals[q] for q in cells})
    f += sum(1 for q, v in puzzle.givens.items() if vals[q] != v)
    return f


# ---------------------------------------------------------------------------
# Zgjidhësi CSP
# ---------------------------------------------------------------------------
class Stats:
    def __init__(self):
        self.nodes = 0            # vlera të provuara (nyje të pemës së kërkimit)
        self.backtracks = 0       # vlera që çuan në dështim
        self.max_depth = 0
        self.cage_revisions = 0   # thirrje të GAC-së së kafazit
        self.prunings = 0         # vlera të hequra nga domain-et prej inferencës
        self.time = 0.0
        self.root_assigned = 0    # qeli të përcaktuara vetëm nga propagimi fillestar


class KillerCSP:
    def __init__(self, puzzle: Puzzle):
        self.p = puzzle
        self.rows = [[r * 9 + c for c in range(9)] for r in range(9)]
        self.cols = [[r * 9 + c for r in range(9)] for c in range(9)]
        self.boxes = [[(br + i) * 9 + bc + j for i in range(3) for j in range(3)]
                      for br in (0, 3, 6) for bc in (0, 3, 6)]
        self.units = self.rows + self.cols + self.boxes
        self.units_of = [[k for k, u in enumerate(self.units) if q in u] for q in range(81)]
        self.cage_of = puzzle.cage_map()
        self.cages = puzzle.cages
        self.peers = []
        for q in range(81):
            ps = set()
            for k in self.units_of[q]:
                ps.update(self.units[k])
            if self.cage_of[q] >= 0:
                ps.update(self.cages[self.cage_of[q]][1])
            ps.discard(q)
            self.peers.append(sorted(ps))
        self.n_binary = sum(len(p) for p in self.peers) // 2      # numri i constraints binare ≠
        # constraints e shumës: kafazet (me AllDifferent) + constraints e nënkuptuara (rregulli i 45-shit)
        self.sums = [(s, cells, True) for s, cells in self.cages]
        self.n_cages = len(self.sums)
        self.sums += self._implied()
        self.sums_of = [[] for _ in range(81)]
        for k, (_, cells, _) in enumerate(self.sums):
            for q in cells:
                self.sums_of[q].append(k)

    def _implied(self, max_cells: int = 6):
        """Constraints të nënkuptuara (redundante): për çdo rajon R të përbërë nga k njësi të plota
        (rreshta ose kolona fqinje, ose një bllok) shuma e qelive është 45·k. Nëse S_in është shuma e
        kafazeve plotësisht brenda R, atëherë
            innies (qelitë e R jashtë atyre kafazeve)            kanë shumën  45·k − S_in
            outies (qelitë jashtë R të kafazeve që e presin R)   kanë shumën  S_in + S_cross − 45·k
        Mbahen vetëm bashkësitë me më së shumti max_cells qeli."""
        if not self.cages:
            return []
        cage_cells = [set(c) for _, c in self.cages]
        regions = []
        for i in range(9):
            for j in range(i, min(9, i + 8)):
                regions.append((j - i + 1, {r * 9 + c for r in range(i, j + 1) for c in range(9)}))
                regions.append((j - i + 1, {r * 9 + c for c in range(i, j + 1) for r in range(9)}))
        regions += [(1, set(b)) for b in self.boxes]
        found = {}
        for k, R in regions:
            inside = [i for i, cs in enumerate(cage_cells) if cs <= R]
            crossing = [i for i, cs in enumerate(cage_cells) if (cs & R) and not cs <= R]
            s_in = sum(self.cages[i][0] for i in inside)
            innies = set(R)
            for i in inside:
                innies -= cage_cells[i]
            if 1 <= len(innies) <= max_cells:
                found.setdefault(frozenset(innies), 45 * k - s_in)
            outies = set()
            for i in crossing:
                outies |= cage_cells[i] - R
            if 1 <= len(outies) <= max_cells:
                found.setdefault(frozenset(outies), s_in + sum(self.cages[i][0] for i in crossing) - 45 * k)
        out = []
        for cells, target in found.items():
            if any(cells == cs for cs in cage_cells) or not len(cells) <= target <= 9 * len(cells):
                continue
            cells = sorted(cells)
            distinct = any(all(q in u for q in cells) for u in self.units)   # brenda një njësie: AllDifferent
            out.append((target, cells, distinct))
        return out

    def initial_domains(self):
        dom = [FULL] * 81
        for q, v in self.p.givens.items():
            dom[q] = 1 << (v - 1)
        return dom

    # ---- GAC për kafazin: shuma = s dhe vlera të ndryshme --------------------
    def revise_cage(self, dom, k, st: Stats):
        """Heq nga domain-et e constraint-it të shumës k çdo vlerë pa mbështetje (generalized arc
        consistency). Për kafazet (dhe constraints e nënkuptuara brenda një njësie) vlerat duhet të
        jenë edhe të ndryshme. Kthen listën e qelive të ndryshuara ose None nëse është i paplotësueshëm."""
        target, cells, distinct = self.sums[k]
        st.cage_revisions += 1
        order = sorted(cells, key=lambda q: popcount(dom[q]))
        doms = [dom[q] for q in order]
        n = len(order)
        smin = [0] * (n + 1)                 # kufijtë e shumës së qelive idx..n-1 (pa AllDifferent)
        smax = [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            d = doms[i]
            smin[i] = smin[i + 1] + (d & -d).bit_length()
            smax[i] = smax[i + 1] + d.bit_length()
        supports = [0] * n
        memo = {}

        def dfs(idx, used, rem):
            if idx == n:
                return rem == 0
            if rem < smin[idx] or rem > smax[idx]:
                return False
            key = (idx, used, rem)
            hit = memo.get(key)
            if hit is not None:
                return hit
            ok = False
            d = doms[idx] & ~used
            while d:
                low = d & -d
                d ^= low
                v = low.bit_length()
                if v > rem:
                    break
                if dfs(idx + 1, (used | low) if distinct else 0, rem - v):
                    supports[idx] |= low
                    ok = True
            memo[key] = ok
            return ok

        if not dfs(0, 0, target):
            return None
        changed = []
        for i, q in enumerate(order):
            if supports[i] != doms[i]:
                st.prunings += popcount(doms[i]) - popcount(supports[i])
                dom[q] = supports[i]
                changed.append(q)
        return changed

    def hidden_singles(self, dom, u, st: Stats):
        """Nëse një vlerë ka vetëm një qeli të mundshme në njësinë u, ajo qeli merr atë vlerë."""
        changed = []
        cells = self.units[u]
        for v in range(9):
            bit = 1 << v
            where = [q for q in cells if dom[q] & bit]
            if not where:
                return None
            if len(where) == 1 and dom[where[0]] != bit:
                st.prunings += popcount(dom[where[0]]) - 1
                dom[where[0]] = bit
                changed.append(where[0])
        return changed

    # ---- inferenca -----------------------------------------------------------
    def propagate(self, dom, start, st: Stats, hidden: bool, extra: bool = False):
        """MAC: propagim deri në pikë fikse. Kthen False nëse një domain zbrazet.
        hidden = hidden singles;  extra = edhe constraints e nënkuptuara (rregulli i 45-shit)."""
        sums_of = self.sums_of
        queue = list(start)
        inq = set(queue)
        dirty_cages, dirty_units = set(), set()
        peers, cage_of, units_of = self.peers, self.cage_of, self.units_of
        while True:
            while queue:
                q = queue.pop()
                inq.discard(q)
                d = dom[q]
                if d == 0:
                    return False
                if extra:
                    dirty_cages.update(sums_of[q])
                elif cage_of[q] >= 0:
                    dirty_cages.add(cage_of[q])
                if hidden:
                    dirty_units.update(units_of[q])
                if d & (d - 1) == 0:                       # singleton: hiqe vlerën nga fqinjët (≠)
                    for p in peers[q]:
                        if dom[p] & d:
                            dom[p] &= ~d
                            st.prunings += 1
                            if dom[p] == 0:
                                return False
                            if p not in inq:
                                queue.append(p)
                                inq.add(p)
            while dirty_cages and not queue:
                changed = self.revise_cage(dom, dirty_cages.pop(), st)
                if changed is None:
                    return False
                for q in changed:
                    if q not in inq:
                        queue.append(q)
                        inq.add(q)
            if queue:
                continue
            while dirty_units and not queue:
                changed = self.hidden_singles(dom, dirty_units.pop(), st)
                if changed is None:
                    return False
                for q in changed:
                    if q not in inq:
                        queue.append(q)
                        inq.add(q)
            if not queue and not dirty_cages and not dirty_units:
                return True

    def forward_check(self, dom, q, st: Stats):
        """FC: shikon vetëm constraints që përmbajnë variablën e sapo caktuar q (pa zinxhir)."""
        d = dom[q]
        for p in self.peers[q]:
            if dom[p] & d:
                dom[p] &= ~d
                st.prunings += 1
                if dom[p] == 0:
                    return False
        k = self.cage_of[q]
        if k >= 0:
            target, cells = self.cages[k]
            rem = target
            free = []
            for c in cells:
                dc = dom[c]
                if dc & (dc - 1) == 0:
                    rem -= dc.bit_length()
                else:
                    free.append(c)
            if not free:
                return rem == 0
            lo = [(dom[c] & -dom[c]).bit_length() for c in free]
            hi = [dom[c].bit_length() for c in free]
            slo, shi = sum(lo), sum(hi)
            for i, c in enumerate(free):
                vmin = rem - (shi - hi[i])               # vlera më e vogël që lejon të tjerët të arrijnë shumën
                vmax = rem - (slo - lo[i])
                nd = 0
                for v in values_of(dom[c]):
                    if vmin <= v <= vmax:
                        nd |= 1 << (v - 1)
                if nd != dom[c]:
                    st.prunings += popcount(dom[c]) - popcount(nd)
                    dom[c] = nd
                    if nd == 0:
                        return False
        return True

    # ---- kërkimi ---------------------------------------------------------------
    def solve(self, level="mac+", mrv=True, max_solutions=1, node_limit=None, time_limit=None,
              rng: random.Random | None = None):
        """Kthen (zgjidhjet, stats). level ∈ {'none', 'fc', 'mac', 'mac+', 'mac45'}."""
        st = Stats()
        t0 = time.perf_counter()
        sols = []
        try:
            if level == "none":
                self._plain(st, sols, max_solutions, node_limit, time_limit, t0)
            else:
                dom = self.initial_domains()
                ok = True
                if level in ("mac", "mac+", "mac45"):
                    ok = self.propagate(dom, range(81), st, level != "mac", level == "mac45")
                else:
                    for q in self.p.givens:
                        ok = ok and self.forward_check(dom, q, st)
                st.root_assigned = sum(1 for d in dom if d and d & (d - 1) == 0)
                assigned = 0
                for q in self.p.givens:
                    assigned |= 1 << q
                if ok:
                    self._search(dom, assigned, 0, level, mrv, st, sols, max_solutions, node_limit,
                                 time_limit, t0, rng)
        except LimitReached:
            st.limit = True
        st.time = time.perf_counter() - t0
        return sols, st

    def _search(self, dom, assigned, depth, level, mrv, st, sols, max_solutions, node_limit, time_limit,
                t0, rng):
        best, bestc = -1, 10
        if level == "fc":
            # FC nuk propagon zinxhir: një domain me një vlerë NUK është ende variabël e caktuar,
            # prandaj mbahet shënim eksplicit i variablave të caktuara (maska 'assigned').
            for q in range(81):
                if not (assigned >> q) & 1:
                    c = popcount(dom[q])
                    if not mrv:
                        best = q
                        break
                    if c < bestc:
                        best, bestc = q, c
                        if c == 1:
                            break
        else:
            # MAC propagon çdo singleton deri në pikë fikse: domain me një vlerë = variabël e caktuar
            for q in range(81):
                c = popcount(dom[q])
                if c > 1:
                    if not mrv:
                        best = q
                        break
                    if c < bestc:
                        best, bestc = q, c
                        if c == 2:
                            break
        if best < 0:
            sols.append([d.bit_length() for d in dom])
            return len(sols) >= max_solutions
        if depth > st.max_depth:
            st.max_depth = depth
        vals = values_of(dom[best])
        if rng:
            rng.shuffle(vals)
        for v in vals:
            st.nodes += 1
            if node_limit and st.nodes > node_limit:
                raise LimitReached
            if time_limit and (st.nodes & 255) == 0 and time.perf_counter() - t0 > time_limit:
                raise LimitReached
            d2 = dom[:]
            d2[best] = 1 << (v - 1)
            if level == "fc":
                ok = self.forward_check(d2, best, st)
            else:
                ok = self.propagate(d2, [best], st, level != "mac", level == "mac45")
            if ok and self._search(d2, assigned | (1 << best), depth + 1, level, mrv, st, sols,
                                   max_solutions, node_limit, time_limit, t0, rng):
                return True
            st.backtracks += 1
        return False

    def _plain(self, st, sols, max_solutions, node_limit, time_limit, t0):
        """Backtracking kronologjik pa inferencë: renditje statike, kontroll vetëm i vlerës së re."""
        vals = [0] * 81
        for q, v in self.p.givens.items():
            vals[q] = v
        order = [q for q in range(81) if not vals[q]]
        peers, cage_of, cages = self.peers, self.cage_of, self.cages

        def consistent(q, v):
            for p in peers[q]:
                if vals[p] == v:
                    return False
            k = cage_of[q]
            if k >= 0:
                target, cells = cages[k]
                s, free = v, 0
                for c in cells:
                    if c != q:
                        if vals[c]:
                            s += vals[c]
                        else:
                            free += 1
                if free == 0:
                    return s == target
                return s + free <= target <= s + 9 * free
            return True

        def rec(i):
            if i == len(order):
                sols.append(vals[:])
                return len(sols) >= max_solutions
            if i > st.max_depth:
                st.max_depth = i
            q = order[i]
            for v in range(1, 10):
                st.nodes += 1
                if node_limit and st.nodes > node_limit:
                    raise LimitReached
                if time_limit and (st.nodes & 1023) == 0 and time.perf_counter() - t0 > time_limit:
                    raise LimitReached
                if consistent(q, v):
                    vals[q] = v
                    if rec(i + 1):
                        return True
                    vals[q] = 0
                st.backtracks += 1
            return False

        rec(0)


# ---------------------------------------------------------------------------
# I njëjti model në OR-Tools CP-SAT (opsional)
# ---------------------------------------------------------------------------
def solve_ortools(puzzle: Puzzle, max_solutions=2, time_limit=30.0):
    """Kthen (lista e zgjidhjeve (deri në max_solutions), koha) ose None nëse OR-Tools mungon."""
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return None
    m = cp_model.CpModel()
    x = [m.NewIntVar(1, 9, f"x{q}") for q in range(81)]
    csp = KillerCSP(puzzle)
    for u in csp.units:
        m.AddAllDifferent([x[q] for q in u])
    for s, cells in puzzle.cages:
        m.Add(sum(x[q] for q in cells) == s)
        if len(cells) > 1:
            m.AddAllDifferent([x[q] for q in cells])
    for q, v in puzzle.givens.items():
        m.Add(x[q] == v)

    class Collector(cp_model.CpSolverSolutionCallback):
        def __init__(self):
            super().__init__()
            self.sols = []

        def on_solution_callback(self):
            self.sols.append([self.Value(v) for v in x])
            if len(self.sols) >= max_solutions:
                self.StopSearch()

    solver = cp_model.CpSolver()
    solver.parameters.enumerate_all_solutions = True
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 1
    cb = Collector()
    t0 = time.perf_counter()
    solver.Solve(m, cb)
    return cb.sols, time.perf_counter() - t0


# ---------------------------------------------------------------------------
# Gjeneruesi i enigmave (në stilin e sudoku.com: nivelet easy / medium / hard / expert)
# ---------------------------------------------------------------------------
LEVELS = {
    #          shpërndarja e madhësive të kafazeve          numra të dhënë
    "easy":   ({1: 0.10, 2: 0.50, 3: 0.30, 4: 0.10},         8),
    "medium": ({2: 0.40, 3: 0.40, 4: 0.20},                  0),
    "hard":   ({2: 0.20, 3: 0.40, 4: 0.30, 5: 0.10},         0),
    "expert": ({2: 0.10, 3: 0.30, 4: 0.35, 5: 0.25},         0),
}


def random_solution(rng: random.Random):
    """Sudoku i plotë i rastësishëm: CSP pa kafaze, vlera në renditje të rastësishme."""
    sols, _ = KillerCSP(Puzzle([])).solve("mac", True, 1, rng=rng)
    return sols[0]


def random_cages(sol, sizes, rng: random.Random):
    """Ndarje e rastësishme në kafaze të lidhura pa shifra të përsëritura."""
    cage = [-1] * 81
    cages = []
    cells = list(range(81))
    rng.shuffle(cells)
    ks, ws = list(sizes), list(sizes.values())
    for q0 in cells:
        if cage[q0] >= 0:
            continue
        want = rng.choices(ks, ws)[0]
        members = [q0]
        cage[q0] = len(cages)
        digits = {sol[q0]}
        while len(members) < want:
            cand = []
            for q in members:
                r, c = divmod(q, 9)
                for r2, c2 in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                    q2 = r2 * 9 + c2
                    if 0 <= r2 < 9 and 0 <= c2 < 9 and cage[q2] < 0 and sol[q2] not in digits:
                        cand.append(q2)
            if not cand:
                break
            q2 = rng.choice(cand)
            members.append(q2)
            cage[q2] = len(cages)
            digits.add(sol[q2])
        cages.append(members)
    min_size = min(ks)
    if min_size > 1:                    # bashko kafazet një-qelishe me një fqinj (kur shifrat mbeten të ndryshme)
        for k, members in enumerate(cages):
            if len(members) == 1:
                q = members[0]
                r, c = divmod(q, 9)
                opts = []
                for r2, c2 in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                    q2 = r2 * 9 + c2
                    if 0 <= r2 < 9 and 0 <= c2 < 9:
                        k2 = cage[q2]
                        if k2 != k and cages[k2] and len(cages[k2]) < 6 and \
                                sol[q] not in {sol[x] for x in cages[k2]}:
                            opts.append(k2)
                if opts:
                    k2 = rng.choice(opts)
                    cages[k2].append(q)
                    cage[q] = k2
                    cages[k] = []
    cages = [sorted(m) for m in cages if m]
    cages.sort(key=lambda m: m[0])
    return [(sum(sol[q] for q in m), m) for m in cages]


def generate(level: str, seed: int, max_tries: int = 400):
    """Gjeneron një enigmë me zgjidhje UNIKE (e verifikuar me kërkim të plotë deri në 2 zgjidhje)."""
    sizes, n_givens = LEVELS[level]
    rng = random.Random(seed)
    for attempt in range(1, max_tries + 1):
        sol = random_solution(rng)
        cages = random_cages(sol, sizes, rng)
        givens = {}
        if n_givens:
            multi = [q for _, m in cages if len(m) > 1 for q in m]
            for q in rng.sample(multi, n_givens):
                givens[q] = sol[q]
        puzzle = Puzzle(cages, givens, sol)
        sols, st = KillerCSP(puzzle).solve("mac+", True, 2, node_limit=20_000)
        if len(sols) == 1 and not getattr(st, "limit", False):
            puzzle.comment = (f"Killer Sudoku i gjeneruar (stili sudoku.com), niveli = {level}, seed = {seed}, "
                              f"tentativa = {attempt}\n{len(cages)} kafaze, {len(givens)} numra të dhënë, "
                              f"zgjidhje unike (e verifikuar)")
            return puzzle
    raise RuntimeError("nuk u gjet enigmë me zgjidhje unike")


# ---------------------------------------------------------------------------
# Komandat
# ---------------------------------------------------------------------------
def describe(puzzle: Puzzle, csp: KillerCSP, out=print):
    sizes = [len(c) for _, c in puzzle.cages]
    hist = {k: sizes.count(k) for k in sorted(set(sizes))}
    out(f"Enigma {puzzle.name}: {len(puzzle.cages)} kafaze (madhësia: numri = {hist}), "
        f"{len(puzzle.givens)} numra të dhënë")
    out(f"CSP: 81 variabla, domain {{1..9}}, {27 + 2 * len(puzzle.cages)} constraints globale "
        f"(27 AllDifferent + {len(puzzle.cages)} shuma + {len(puzzle.cages)} AllDifferent kafazesh); "
        f"në formë binare: {csp.n_binary} constraints ≠; "
        f"constraints të nënkuptuara (rregulli i 45-shit): {len(csp.sums) - csp.n_cages}")


def report(st: Stats, label, out=print):
    lim = "  [LIMIT]" if getattr(st, "limit", False) else ""
    out(f"{label:<22} nyje = {st.nodes:>9,}  backtracks = {st.backtracks:>9,}  thellësia max = {st.max_depth:>2}  "
        f"GAC kafazesh = {st.cage_revisions:>7,}  vlera të hequra = {st.prunings:>7,}  koha = {st.time:8.3f}s{lim}")


def cmd_solve(args):
    puzzle = Puzzle.load(args.file)
    csp = KillerCSP(puzzle)
    describe(puzzle, csp)
    print(puzzle.render())
    sols, st = csp.solve(args.level, not args.no_mrv, 2 if args.count else 1, args.node_limit, args.time_limit)
    report(st, f"{args.level}{'' if args.no_mrv else ' + MRV'}")
    if not sols:
        print("Nuk u gjet zgjidhje." + (" (u arrit limiti)" if getattr(st, "limit", False) else ""))
        return
    print("\nZgjidhja:")
    print(grid_str(sols[0]))
    print(f"Objective f(s) = {objective(puzzle, sols[0])}  (0 = të gjitha constraints plotësohen)")
    if puzzle.solution:
        print("Përputhet me zgjidhjen e njohur:", sols[0] == puzzle.solution)
    if args.count:
        print("Zgjidhje unike:", len(sols) == 1)
    if args.ortools:
        r = solve_ortools(puzzle)
        if r is None:
            print("OR-Tools nuk është i instaluar (pip install ortools).")
        else:
            osols, tm = r
            print(f"OR-Tools CP-SAT: {len(osols)} zgjidhje (kërkuar deri në 2), koha = {tm:.3f}s, "
                  f"e njëjta zgjidhje: {bool(osols) and osols[0] == sols[0]}")


def cmd_generate(args):
    puzzle = generate(args.level, args.seed)
    puzzle.name = os.path.basename(args.output)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(puzzle.dumps())
    print(puzzle.comment)
    print(puzzle.render())
    print(f"U ruajt në {args.output}")


# ---------------------------------------------------------------------------
# Figura PNG (kërkon matplotlib)
# ---------------------------------------------------------------------------
def render_png(puzzle: Puzzle, path: str, solution=None):
    """Vizaton enigmën (kafazet me vija të ndërprera dhe shumat) dhe, nëse jepet, zgjidhjen përbri."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    surface, ink, ink2, hair = "#fcfcfb", "#0b0b0b", "#52514e", "#e1e0d9"
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    cage = puzzle.cage_map()
    panels = [("Enigma", None)] + ([("Zgjidhja", solution)] if solution else [])
    fig, axes = plt.subplots(1, len(panels), figsize=(5.2 * len(panels), 5.5), facecolor=surface)
    if len(panels) == 1:
        axes = [axes]
    inset = 0.07

    def same(r, c, r2, c2):
        return 0 <= r2 < 9 and 0 <= c2 < 9 and cage[r * 9 + c] == cage[r2 * 9 + c2]

    for ax, (title, vals) in zip(axes, panels):
        ax.set_facecolor(surface)
        ax.set_xlim(-0.05, 9.05)
        ax.set_ylim(9.05, -0.05)
        ax.set_aspect("equal")
        ax.axis("off")
        for i in range(10):                                   # rrjeta: vija të holla, blloqet më të trasha
            lw, col = (1.8, ink) if i % 3 == 0 else (0.8, hair)
            ax.plot([i, i], [0, 9], color=col, linewidth=lw, zorder=2 if i % 3 == 0 else 1)
            ax.plot([0, 9], [i, i], color=col, linewidth=lw, zorder=2 if i % 3 == 0 else 1)
        for r in range(9):                                    # konturat e kafazeve
            for c in range(9):
                if cage[r * 9 + c] < 0:
                    continue
                # (dr, dc) = drejtimi i anës; (pr, pc) = drejtimi përgjatë anës
                for dr, dc, pr, pc in ((-1, 0, 0, 1), (1, 0, 0, 1), (0, -1, 1, 0), (0, 1, 1, 0)):
                    if same(r, c, r + dr, c + dc):
                        continue
                    ends = []
                    for sgn in (-1, 1):                       # dy skajet e segmentit
                        nr, nc = r + sgn * pr, c + sgn * pc
                        if not same(r, c, nr, nc):
                            ends.append(sgn * (0.5 - inset))  # kënd i jashtëm
                        elif same(r, c, nr + dr, nc + dc):
                            ends.append(sgn * (0.5 + inset))  # kënd i brendshëm
                        else:
                            ends.append(sgn * 0.5)            # vija vazhdon drejt
                    cx, cy = c + 0.5 + dc * (0.5 - inset), r + 0.5 + dr * (0.5 - inset)
                    xs = [cx + ends[0] * pc, cx + ends[1] * pc]
                    ys = [cy + ends[0] * pr, cy + ends[1] * pr]
                    ax.plot(xs, ys, color=ink2, linewidth=1.0, linestyle=(0, (3, 2.2)), zorder=3)
        for s, cells in puzzle.cages:                         # shuma në këndin lart-majtas të kafazit
            q = min(cells)
            ax.text(q % 9 + inset + 0.05, q // 9 + inset + 0.04, str(s), fontsize=7.5, color=ink2,
                    ha="left", va="top", zorder=4)
        for q in range(81):
            v = vals[q] if vals else puzzle.givens.get(q)
            if v:
                given = q in puzzle.givens
                ax.text(q % 9 + 0.5, q // 9 + 0.56, str(v), fontsize=17, color=ink, ha="center", va="center",
                        fontweight="bold" if given else "normal", zorder=4)
        ax.set_title(title, fontsize=12, color=ink, loc="left", pad=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=surface)
    plt.close(fig)


def cmd_render(args):
    puzzle = Puzzle.load(args.file)
    sol = puzzle.solution
    if sol is None:
        sols, _ = KillerCSP(puzzle).solve("mac45", True, 1)
        sol = sols[0] if sols else None
    render_png(puzzle, args.output, sol)
    print(f"Figura u ruajt në {args.output}")



CONFIGS = [("none", False, "BT (pa inferencë)"), ("fc", False, "BT + FC"), ("fc", True, "BT + FC + MRV"),
           ("mac", False, "MAC"), ("mac", True, "MAC + MRV"), ("mac+", True, "MAC+ + MRV"),
           ("mac45", True, "MAC45 + MRV")]


def cmd_experiment(args):
    lines = []

    def out(*a):
        s = " ".join(str(v) for v in a)
        print(s, flush=True)
        lines.append(s)

    pdir = os.path.join(HERE, "puzzles")
    files = sorted(f for f in os.listdir(pdir) if f.endswith(".txt"))
    order = {"wikipedia": 0, "easy": 1, "medium": 2, "hard": 3, "expert": 4}
    files.sort(key=lambda f: (order.get(f.split("_")[0].split(".")[0], 9), f))
    summary = []
    for fname in files:
        puzzle = Puzzle.load(os.path.join(pdir, fname))
        csp = KillerCSP(puzzle)
        out("=" * 118)
        describe(puzzle, csp, out)
        ref = None
        for level, mrv, label in CONFIGS:
            sols, st = csp.solve(level, mrv, 1, node_limit=args.node_limit, time_limit=args.time_limit)
            report(st, label, out)
            status = "LIMIT" if getattr(st, "limit", False) else ("OK" if sols else "PA ZGJIDHJE")
            if sols:
                assert objective(puzzle, sols[0]) == 0, "zgjidhje e pavlefshme!"
                if puzzle.solution:
                    assert sols[0] == puzzle.solution, "ndryshon nga zgjidhja e njohur!"
                ref = ref or sols[0]
                assert sols[0] == ref
            summary.append((fname, label, status, st.nodes, st.backtracks, st.time))
        sols2, st2 = csp.solve("mac45", True, 2)
        dom = csp.initial_domains()
        st0 = Stats()
        csp.propagate(dom, range(81), st0, False)
        solved_mac = sum(1 for d in dom if d & (d - 1) == 0)
        dom = csp.initial_domains()
        csp.propagate(dom, range(81), Stats(), True)
        solved_macp = sum(1 for d in dom if d & (d - 1) == 0)
        dom = csp.initial_domains()
        csp.propagate(dom, range(81), Stats(), True, True)
        solved_45 = sum(1 for d in dom if d & (d - 1) == 0)
        out(f"Zgjidhje unike: {len(sols2) == 1};  qeli të përcaktuara vetëm nga propagimi në rrënjë: "
            f"MAC = {solved_mac}/81, MAC+ = {solved_macp}/81, MAC45 = {solved_45}/81")
        r = solve_ortools(puzzle)
        if r is not None:
            osols, tm = r
            out(f"OR-Tools CP-SAT: {len(osols)} zgjidhje (kërkuar deri në 2), koha = {tm:.3f}s, "
                f"përputhet me zgjidhësin tonë: {bool(osols) and osols[0] == ref}")
    out("\n" + "=" * 118)
    out("PËRMBLEDHJE: nyjet e kërkimit sipas konfigurimit (LIMIT = u ndal nga limiti i nyjeve/kohës)")
    out("=" * 118)
    labels = [c[2] for c in CONFIGS]
    out(f"{'enigma':<16}" + "".join(f"{lb:>18}" for lb in labels))
    for fname in files:
        row = f"{fname:<16}"
        for lb in labels:
            rec = next(s for s in summary if s[0] == fname and s[1] == lb)
            row += f"{('>' if rec[2] == 'LIMIT' else '') + format(rec[3], ','):>18}"
        out(row)
    out(f"\n{'enigma':<16}" + "".join(f"{lb + ' (s)':>18}" for lb in labels))
    for fname in files:
        row = f"{fname:<16}"
        for lb in labels:
            rec = next(s for s in summary if s[0] == fname and s[1] == lb)
            row += f"{('>' if rec[2] == 'LIMIT' else '') + format(rec[5], '.3f'):>18}"
        out(row)
    with open(os.path.join(HERE, "rezultatet_krahasimi.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def cmd_selftest(args):
    rng = random.Random(5)
    # 1) sudoku i plotë i rastësishëm është valid
    for _ in range(5):
        sol = random_solution(rng)
        assert objective(Puzzle([]), sol) == 0
    # 2) enigma të gjeneruara: të gjitha konfigurimet me inferencë japin të njëjtën zgjidhje unike;
    #    OR-Tools konfirmon unicitetin
    n = 0
    for level in ("easy", "medium", "hard"):
        for seed in (11, 12):
            puzzle = generate(level, seed)
            puzzle.validate()
            csp = KillerCSP(puzzle)
            for lv, mrv, label in CONFIGS[1:]:
                sols, st = csp.solve(lv, mrv, 2, node_limit=300_000)
                if getattr(st, "limit", False):
                    continue
                assert len(sols) == 1 and sols[0] == puzzle.solution, f"{level}/{seed}/{label}"
                n += 1
            r = solve_ortools(puzzle)
            if r is not None:
                assert len(r[0]) == 1 and r[0][0] == puzzle.solution, "OR-Tools nuk pajtohet"
    # 3) GAC e kafazit kundrejt numërimit të plotë
    import itertools
    for _ in range(300):
        k = rng.randrange(1, 5)
        cells = list(range(k))                               # k qeli në rreshtin e parë
        doms = [rng.randrange(1, 512) for _ in range(k)]
        target = rng.randrange(1, 31)
        csp = KillerCSP(Puzzle([]))
        distinct = rng.random() < 0.5
        csp.sums = [(target, cells, distinct)]
        dom = doms + [FULL] * (81 - k)
        res = csp.revise_cage(dom, 0, Stats())
        sup = [0] * k
        for combo in itertools.product(*[values_of(d) for d in doms]):
            if sum(combo) == target and (not distinct or len(set(combo)) == k):
                for i, v in enumerate(combo):
                    sup[i] |= 1 << (v - 1)
        if not any(sup) and k > 0:
            assert res is None, "GAC duhej të dështonte"
        else:
            assert res is not None and dom[:k] == sup, "GAC e kafazit nuk përputhet me brute force"
    # 4) constraints e nënkuptuara plotësohen nga zgjidhja e njohur e çdo enigme të ruajtur
    pdir = os.path.join(HERE, "puzzles")
    n_impl = 0
    for fname in sorted(os.listdir(pdir)):
        if fname.endswith(".txt"):
            puzzle = Puzzle.load(os.path.join(pdir, fname))
            csp = KillerCSP(puzzle)
            for target, cells, distinct in csp.sums[csp.n_cages:]:
                vals = [puzzle.solution[q] for q in cells]
                assert sum(vals) == target and (not distinct or len(set(vals)) == len(vals)), fname
                n_impl += 1
            sols, _ = csp.solve("mac45", True, 2)
            assert len(sols) == 1 and sols[0] == puzzle.solution, fname
    print(f"selftest OK: sudoku të rastësishëm validë, {n} zgjidhje identike nga konfigurime të ndryshme, "
          f"uniciteti i konfirmuar, GAC e shumës == brute force (300 raste), "
          f"{n_impl} constraints të nënkuptuara të verifikuara")


def main():
    ap = argparse.ArgumentParser(description="Killer Sudoku si CSP (Faza 2, Detyra 3)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("solve")
    p.add_argument("file")
    p.add_argument("--level", choices=["none", "fc", "mac", "mac+", "mac45"], default="mac45")
    p.add_argument("--no-mrv", action="store_true", help="renditje statike e variablave")
    p.add_argument("--count", action="store_true", help="kontrollo unicitetin (kërko deri në 2 zgjidhje)")
    p.add_argument("--ortools", action="store_true", help="krahaso me OR-Tools CP-SAT")
    p.add_argument("--node-limit", type=int, default=None)
    p.add_argument("--time-limit", type=float, default=None)
    p = sub.add_parser("generate")
    p.add_argument("--level", choices=list(LEVELS), default="medium")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("-o", "--output", required=True)
    p = sub.add_parser("experiment")
    p.add_argument("--node-limit", type=int, default=None)
    p.add_argument("--time-limit", type=float, default=60.0, help="limiti për çdo konfigurim (s)")
    sub.add_parser("selftest")
    p = sub.add_parser("render", help="figura PNG e enigmës dhe e zgjidhjes")
    p.add_argument("file")
    p.add_argument("-o", "--output", required=True)
    args = ap.parse_args()
    {"solve": cmd_solve, "generate": cmd_generate, "experiment": cmd_experiment,
     "selftest": cmd_selftest, "render": cmd_render}[args.cmd](args)


if __name__ == "__main__":
    main()
