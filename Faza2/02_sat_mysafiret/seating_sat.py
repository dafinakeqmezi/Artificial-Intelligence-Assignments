"""
Detyra 2 (Faza 2) - SAT: ulja e 100 mysafirëve në 10 tavolina me nga 10 karriga
================================================================================
Të dhënat:
  * G mysafirë M1..MG (G = 100), T tavolina (T = 10), K karriga për tavolinë (K = 10), G = T·K
  * gjinia e çdo mysafiri (M = mashkull, F = femër)
  * N = lista e çifteve që NUK mund të ulen në të njëjtën tavolinë
  * P = lista e çifteve që DUHET të ulen në të njëjtën tavolinë
  * D = dallimi maksimal i lejuar |meshkuj - femra| në çdo tavolinë (D = 3)

Variablat propozicionale:
  x[i,t] = true  <=>  mysafiri i ulet në tavolinën t          (G·T = 1000 variabla)

Formula (CNF):
  C1  çdo mysafir në të paktën një tavolinë:   (x[i,1] v ... v x[i,T])                  për çdo i
  C2  çdo mysafir në më së shumti një tavolinë: (-x[i,t] v -x[i,t'])                     për çdo i, t < t'
  C3  më së shumti K mysafirë në tavolinë:      AtMost_K( x[1,t], ..., x[G,t] )          për çdo t
  C4  çiftet e ndaluara:                        (-x[a,t] v -x[b,t])                      për çdo (a,b) në N, t
  C5  çiftet e detyrueshme:                     (-x[a,t] v x[b,t]) ^ (x[a,t] v -x[b,t])  për çdo (a,b) në P, t
  C6  balanca gjinore:  AtMost_h( x[i,t] : i mashkull )  dhe  AtMost_h( x[i,t] : i femër ),
                        h = floor((K + D) / 2) = 6                                        për çdo t

Kufizimet e kardinalitetit AtMost_k kodohen me "sequential counter" (Sinz, CP 2005) me variabla
ndihmëse s[i,j] ("ndër i literalet e para, të paktën j janë true"), ose - për instanca të vogla -
me kodimin binomial pa variabla ndihmëse (një klauzolë për çdo nënbashkësi me k+1 literale).

Përdorimi:
    python seating_sat.py formula                              # statistikat e formulës për 100/10/10
    python seating_sat.py generate --seed 1 --cannot 300 --must 25 -o instances/aheng_1.json
    python seating_sat.py solve instances/aheng_1.json --dimacs output/aheng_1.cnf
    python seating_sat.py selftest                             # verifikim me brute force
    python seating_sat.py experiment                           # tabela e eksperimenteve
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import random
import sys
import time
from math import comb

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------------------
# Instanca
# ---------------------------------------------------------------------------
class Instance:
    def __init__(self, guests, tables, chairs, gender, cannot, must, max_gender_diff=3, name=""):
        self.G, self.T, self.K = guests, tables, chairs
        self.gender = list(gender)                       # 'M' / 'F', indeksi 0 = mysafiri M1
        self.cannot = [tuple(sorted(p)) for p in cannot]  # çifte (a, b), 1-based
        self.must = [tuple(sorted(p)) for p in must]
        self.D = max_gender_diff
        self.name = name
        assert len(self.gender) == guests, "gjatësia e listës së gjinive"
        assert all(g in "MF" for g in self.gender)
        assert guests == tables * chairs, "supozohet G = T·K (të gjitha karrigat zihen)"
        for a, b in self.cannot + self.must:
            assert 1 <= a < b <= guests, f"çift i pavlefshëm ({a}, {b})"

    @property
    def men(self):
        return [i + 1 for i, g in enumerate(self.gender) if g == "M"]

    @property
    def women(self):
        return [i + 1 for i, g in enumerate(self.gender) if g == "F"]

    def to_json(self):
        return {"guests": self.G, "tables": self.T, "chairs": self.K, "max_gender_diff": self.D,
                "gender": "".join(self.gender), "cannot": [list(p) for p in self.cannot],
                "must": [list(p) for p in self.must]}

    @staticmethod
    def load(path):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return Instance(d["guests"], d["tables"], d["chairs"], d["gender"], d["cannot"], d["must"],
                        d.get("max_gender_diff", 3), os.path.basename(path))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_json(), f, indent=1)


# ---------------------------------------------------------------------------
# Kodimi në CNF
# ---------------------------------------------------------------------------
class CNF:
    def __init__(self):
        self.nvars = 0
        self.clauses = []
        self.groups = {}                 # emri i grupit -> (numri i klauzolave, numri i variablave ndihmëse)

    def new_var(self):
        self.nvars += 1
        return self.nvars

    def add(self, group, clauses, aux=0):
        self.clauses.extend(clauses)
        c, a = self.groups.get(group, (0, 0))
        self.groups[group] = (c + len(clauses), a + aux)

    def to_dimacs(self, comments=()):
        lines = [f"c {c}" for c in comments]
        lines.append(f"p cnf {self.nvars} {len(self.clauses)}")
        lines += [" ".join(map(str, cl)) + " 0" for cl in self.clauses]
        return "\n".join(lines) + "\n"


def at_most_k_seq(lits, k, new_var):
    """Sequential counter LT_SEQ(n, k) i Sinz-it:  sum(lits) <= k.
    s[i][j] (i = 0..n-2, j = 0..k-1) = 'ndër literalet lits[0..i], të paktën j+1 janë true'.
    Numri i klauzolave: 2nk + n - 3k - 1;  variabla ndihmëse: (n - 1)·k."""
    n = len(lits)
    if k >= n:
        return [], 0
    if k == 0:
        return [[-l] for l in lits], 0
    s = [[new_var() for _ in range(k)] for _ in range(n - 1)]
    cl = [[-lits[0], s[0][0]]]
    cl += [[-s[0][j]] for j in range(1, k)]
    for i in range(1, n - 1):
        cl.append([-lits[i], s[i][0]])
        cl.append([-s[i - 1][0], s[i][0]])
        for j in range(1, k):
            cl.append([-lits[i], -s[i - 1][j - 1], s[i][j]])
            cl.append([-s[i - 1][j], s[i][j]])
        cl.append([-lits[i], -s[i - 1][k - 1]])
    cl.append([-lits[n - 1], -s[n - 2][k - 1]])
    return cl, (n - 1) * k


def at_most_k_binomial(lits, k):
    """Kodimi binomial (pa variabla ndihmëse): për çdo nënbashkësi me k+1 literale, jo të gjitha true."""
    if k >= len(lits):
        return []
    return [[-l for l in sub] for sub in itertools.combinations(lits, k + 1)]


def encode(inst: Instance, card: str = "seq", gender_mode: str = "simple", symmetry: bool = False):
    """Ndërton formulën CNF. Kthen (cnf, x) ku x(i, t) është numri i variablës (i, t 1-based).
    card:        'seq' (sequential counter) | 'binomial' (pa variabla ndihmëse; vetëm për instanca të vogla)
    gender_mode: 'simple'  -> AtMost_h(meshkujt), AtMost_h(femrat), h = floor((K + D)/2)   (vlen kur G = T·K)
                 'general' -> sum(x_m) + sum(-x_f) <= D + |F|  dhe simetrikja  (vlen gjithmonë)
    symmetry:    thyerja e simetrisë së tavolinave: mysafiri i mund të ulet vetëm në tavolinat 1..i."""
    G, T, K, D = inst.G, inst.T, inst.K, inst.D
    cnf = CNF()
    cnf.nvars = G * T

    def x(i, t):
        return (i - 1) * T + t

    def amk(group, lits, k):
        if card == "binomial":
            cnf.add(group, at_most_k_binomial(lits, k))
        else:
            cl, aux = at_most_k_seq(lits, k, cnf.new_var)
            cnf.add(group, cl, aux)

    # C1: çdo mysafir në të paktën një tavolinë
    cnf.add("C1 të paktën një tavolinë", [[x(i, t) for t in range(1, T + 1)] for i in range(1, G + 1)])
    # C2: çdo mysafir në më së shumti një tavolinë
    cnf.add("C2 më së shumti një tavolinë",
            [[-x(i, t), -x(i, u)] for i in range(1, G + 1) for t in range(1, T + 1) for u in range(t + 1, T + 1)])
    # C3: më së shumti K mysafirë në çdo tavolinë (me C1, C2 dhe G = T·K rrjedh: saktësisht K)
    for t in range(1, T + 1):
        amk("C3 kapaciteti i tavolinës", [x(i, t) for i in range(1, G + 1)], K)
    # C4: çiftet që nuk mund të ulen bashkë
    cnf.add("C4 çiftet e ndaluara", [[-x(a, t), -x(b, t)] for a, b in inst.cannot for t in range(1, T + 1)])
    # C5: çiftet që duhet të ulen bashkë  (x[a,t] <-> x[b,t])
    cnf.add("C5 çiftet e detyrueshme",
            [cl for a, b in inst.must for t in range(1, T + 1)
             for cl in ([-x(a, t), x(b, t)], [x(a, t), -x(b, t)])])
    # C6: balanca gjinore |meshkuj - femra| <= D në çdo tavolinë
    men, women = inst.men, inst.women
    for t in range(1, T + 1):
        if gender_mode == "simple":
            h = (K + D) // 2
            amk("C6 balanca gjinore", [x(i, t) for i in men], h)
            amk("C6 balanca gjinore", [x(i, t) for i in women], h)
        else:
            amk("C6 balanca gjinore", [x(i, t) for i in men] + [-x(i, t) for i in women], D + len(women))
            amk("C6 balanca gjinore", [x(i, t) for i in women] + [-x(i, t) for i in men], D + len(men))
    if symmetry:
        cnf.add("S thyerja e simetrisë", [[-x(i, t)] for i in range(1, min(G, T) + 1) for t in range(i + 1, T + 1)])
    return cnf, x


# ---------------------------------------------------------------------------
# Zgjidhja dhe verifikimi
# ---------------------------------------------------------------------------
def solve_cnf(cnf: CNF, solver_name: str = "cadical153", time_limit: float | None = None):
    """Kthen (status, model, koha): status = 'SAT' | 'UNSAT' | 'TIMEOUT'."""
    try:
        from pysat.solvers import Solver
    except ImportError:
        if cnf.nvars <= 400:
            t0 = time.perf_counter()
            model = dpll(cnf.clauses, cnf.nvars)
            return ("SAT" if model else "UNSAT"), model, time.perf_counter() - t0
        raise SystemExit("Nevojitet PySAT:  pip install python-sat")
    if time_limit and solver_name.startswith("cadical"):
        solver_name = "glucose4"          # në PySAT, interrupt() mbështetet vetëm nga solverët e familjes MiniSat
    t0 = time.perf_counter()
    with Solver(name=solver_name, bootstrap_with=cnf.clauses) as s:
        if time_limit:
            import threading
            timer = threading.Timer(time_limit, s.interrupt)
            timer.start()
            try:
                res = s.solve_limited(expect_interrupt=True)
            finally:
                timer.cancel()
        else:
            res = s.solve()
        el = time.perf_counter() - t0
        if res is None:
            return "TIMEOUT", None, el
        if not res:
            return "UNSAT", None, el
        return "SAT", s.get_model(), el


def dpll(clauses, nvars):
    """DPLL minimal (unit propagation + degëzim) - përdoret vetëm si rezervë për formula të vogla."""
    assign = {}

    def simplify(cls, lit):
        out = []
        for c in cls:
            if lit in c:
                continue
            if -lit in c:
                c = [l for l in c if l != -lit]
                if not c:
                    return None
            out.append(c)
        return out

    def rec(cls, trail):
        while True:
            unit = next((c[0] for c in cls if len(c) == 1), None)
            if unit is None:
                break
            trail.append(unit)
            cls = simplify(cls, unit)
            if cls is None:
                return None
        if not cls:
            return trail
        lit = min(cls, key=len)[0]
        for choice in (lit, -lit):
            c2 = simplify(cls, choice)
            if c2 is not None:
                r = rec(c2, trail + [choice])
                if r is not None:
                    return r
        return None

    trail = rec([list(c) for c in clauses], [])
    if trail is None:
        return None
    for l in trail:
        assign[abs(l)] = l > 0
    return [v if assign.get(v, False) else -v for v in range(1, nvars + 1)]


def decode(inst: Instance, model, x):
    """Modeli -> lista e tavolinave (tavolina t -> lista e mysafirëve)."""
    true = set(l for l in model if l > 0)
    tables = [[] for _ in range(inst.T)]
    for i in range(1, inst.G + 1):
        for t in range(1, inst.T + 1):
            if x(i, t) in true:
                tables[t - 1].append(i)
    return tables


def check_seating(inst: Instance, tables):
    """Verifikues i pavarur nga formula: kthen listën e shkeljeve (bosh <=> ulje valide)."""
    errs = []
    seat = {}
    for t, members in enumerate(tables, 1):
        for i in members:
            if i in seat:
                errs.append(f"M{i} është në dy tavolina ({seat[i]} dhe {t})")
            seat[i] = t
        if len(members) != inst.K:
            errs.append(f"tavolina {t} ka {len(members)} mysafirë (duhen {inst.K})")
        m = sum(1 for i in members if inst.gender[i - 1] == "M")
        f = len(members) - m
        if abs(m - f) > inst.D:
            errs.append(f"tavolina {t}: {m} meshkuj, {f} femra (dallimi > {inst.D})")
    for i in range(1, inst.G + 1):
        if i not in seat:
            errs.append(f"M{i} nuk është ulur")
    for a, b in inst.cannot:
        if seat.get(a) is not None and seat.get(a) == seat.get(b):
            errs.append(f"çifti i ndaluar (M{a}, M{b}) është në tavolinën {seat[a]}")
    for a, b in inst.must:
        if seat.get(a) != seat.get(b):
            errs.append(f"çifti i detyrueshëm (M{a}, M{b}) është i ndarë")
    return errs


def precheck(inst: Instance):
    """Kushte të domosdoshme që kontrollohen me numërim (pa SAT). Kthen listën e arsyeve të pamundësisë.
    Këto janë argumente të tipit 'pigeonhole', për të cilat vërtetimet me rezolucion janë eksponenciale,
    prandaj ia vlen të kontrollohen para se formula t'i jepet solverit."""
    reasons = []
    h = (inst.K + inst.D) // 2
    if len(inst.men) > inst.T * h:
        reasons.append(f"{len(inst.men)} meshkuj > T·h = {inst.T}·{h} = {inst.T * h} vende të lejuara për meshkuj")
    if len(inst.women) > inst.T * h:
        reasons.append(f"{len(inst.women)} femra > T·h = {inst.T}·{h} = {inst.T * h} vende të lejuara për femra")
    parent = list(range(inst.G + 1))                     # union-find mbi çiftet e detyrueshme

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in inst.must:
        parent[find(a)] = find(b)
    groups = {}
    for i in range(1, inst.G + 1):
        groups.setdefault(find(i), []).append(i)
    for members in groups.values():
        if len(members) == 1:
            continue
        m = sum(1 for i in members if inst.gender[i - 1] == "M")
        if len(members) > inst.K:
            reasons.append(f"grup i detyrueshëm me {len(members)} mysafirë > {inst.K} karriga (M{members[0]}, ...)")
        if m > h or len(members) - m > h:
            reasons.append(f"grup i detyrueshëm me {m} meshkuj dhe {len(members) - m} femra (max {h} për gjini)")
    for a, b in inst.cannot:
        if find(a) == find(b):
            reasons.append(f"(M{a}, M{b}) janë njëkohësisht të ndaluar dhe në të njëjtin grup të detyrueshëm")
    return reasons


def print_seating(inst: Instance, tables, out=print):
    for t, members in enumerate(tables, 1):
        m = sum(1 for i in members if inst.gender[i - 1] == "M")
        names = " ".join(f"M{i}{inst.gender[i - 1].lower()}" for i in members)
        out(f"  Tavolina {t:>2} ({m} M, {len(members) - m} F, dallimi {abs(2 * m - len(members))}): {names}")


# ---------------------------------------------------------------------------
# Gjenerimi i instancave
# ---------------------------------------------------------------------------
def generate(G=100, T=10, K=10, D=3, n_cannot=300, n_must=25, seed=1, planted=True, men=None):
    """planted = True: instancë e garantuar e zgjidhshme (ndërtohet rreth një uljeje të fshehur valide).
    planted = False: gjini dhe çifte krejt të rastësishme (statusi nuk dihet paraprakisht)."""
    rng = random.Random(seed)
    guests = list(range(1, G + 1))
    if planted:
        rng.shuffle(guests)
        hidden = [guests[t * K:(t + 1) * K] for t in range(T)]
        gender = [""] * G
        lo, hi = (K - D + 1) // 2, (K + D) // 2          # numri i lejuar i meshkujve në tavolinë
        for members in hidden:
            m = rng.randint(lo, hi)
            for idx, i in enumerate(members):
                gender[i - 1] = "M" if idx < m else "F"
        table_of = {i: t for t, members in enumerate(hidden) for i in members}
        same = [(a, b) for members in hidden for a, b in itertools.combinations(sorted(members), 2)]
        diff = [(a, b) for a, b in itertools.combinations(range(1, G + 1), 2) if table_of[a] != table_of[b]]
        must = rng.sample(same, min(n_must, len(same)))
        cannot = rng.sample(diff, min(n_cannot, len(diff)))
    else:
        n_men = G // 2 if men is None else men
        gender = ["M"] * n_men + ["F"] * (G - n_men)
        rng.shuffle(gender)
        pairs = list(itertools.combinations(range(1, G + 1), 2))
        chosen = rng.sample(pairs, n_cannot + n_must)
        cannot, must = chosen[:n_cannot], chosen[n_cannot:]
    return Instance(G, T, K, gender, cannot, must, D)


# ---------------------------------------------------------------------------
# Komandat
# ---------------------------------------------------------------------------
def formula_stats(inst: Instance, cnf: CNF, out=print):
    G, T = inst.G, inst.T
    out(f"Instanca: G = {G} mysafirë ({len(inst.men)} M, {len(inst.women)} F), T = {T} tavolina, "
        f"K = {inst.K} karriga, |N| = {len(inst.cannot)} çifte të ndaluara, |P| = {len(inst.must)} çifte të "
        f"detyrueshme, D = {inst.D}")
    out(f"Variabla kryesore x[i,t]: {G * T};  variabla ndihmëse: {cnf.nvars - G * T};  gjithsej: {cnf.nvars}")
    out(f"{'Grupi i klauzolave':<34}{'klauzola':>10}{'var. ndihmëse':>16}")
    for name, (c, a) in cnf.groups.items():
        out(f"{name:<34}{c:>10,}{a:>16,}")
    out(f"{'GJITHSEJ':<34}{len(cnf.clauses):>10,}{cnf.nvars - G * T:>16,}")


def cmd_formula(args):
    inst = generate(seed=1, n_cannot=args.cannot, n_must=args.must)
    for mode in ("simple", "general"):
        cnf, _ = encode(inst, "seq", mode)
        print(f"\n=== Kodimi 'sequential counter', balanca gjinore = '{mode}' ===")
        formula_stats(inst, cnf)
    G, T, K = inst.G, inst.T, inst.K
    h = (K + inst.D) // 2
    print("\n=== Kodimi binomial (pa variabla ndihmëse) - vetëm numërim, nuk gjenerohet ===")
    print(f"C3: T·C(G, K+1) = {T}·C({G},{K + 1}) = {T * comb(G, K + 1):,} klauzola")
    print(f"C6: T·[C(|M|, h+1) + C(|F|, h+1)] = {T * (comb(len(inst.men), h + 1) + comb(len(inst.women), h + 1)):,} "
          f"klauzola (h = {h})")


def cmd_generate(args):
    inst = generate(args.guests, args.tables, args.chairs, args.diff, args.cannot, args.must, args.seed,
                    not args.random, args.men)
    inst.save(args.output)
    print(f"U ruajt {args.output}: {len(inst.men)} M, {len(inst.women)} F, {len(inst.cannot)} çifte të ndaluara, "
          f"{len(inst.must)} çifte të detyrueshme ({'e rastësishme' if args.random else 'planted'})")


def solve_instance(inst: Instance, solver="cadical153", symmetry=False, gender_mode="simple", time_limit=None):
    t0 = time.perf_counter()
    cnf, x = encode(inst, "seq", gender_mode, symmetry)
    t_enc = time.perf_counter() - t0
    status, model, t_solve = solve_cnf(cnf, solver, time_limit)
    tables = decode(inst, model, x) if model else None
    errs = check_seating(inst, tables) if tables else None
    return {"cnf": cnf, "status": status, "tables": tables, "errors": errs, "t_encode": t_enc, "t_solve": t_solve}


def cmd_solve(args):
    inst = Instance.load(args.file)
    pre = precheck(inst)
    if pre:
        print("Para-kontrolli numërues: instanca është e PAZGJIDHSHME:")
        for reason in pre:
            print("  -", reason)
    r = solve_instance(inst, args.solver, args.symmetry, args.gender_mode, args.time_limit)
    formula_stats(inst, r["cnf"])
    print(f"\nKodimi: {r['t_encode']:.3f}s;  zgjidhja ({args.solver}): {r['t_solve']:.3f}s;  statusi: {r['status']}")
    if r["tables"]:
        print_seating(inst, r["tables"])
        print("Verifikimi i pavarur i uljes:", "VALIDE (0 shkelje)" if not r["errors"] else r["errors"])
    if args.dimacs:
        with open(args.dimacs, "w", encoding="utf-8") as f:
            f.write(r["cnf"].to_dimacs([f"Detyra 2 - SAT, instanca {inst.name}",
                                        "x[i,t] = (i-1)*T + t  (mysafiri i ne tavolinen t)"]))
        print(f"DIMACS u ruajt në {args.dimacs}")


def brute_force(inst: Instance):
    """Të gjitha uljet valide (si tuple tavolinash për mysafirët 1..G) me numërim të plotë."""
    sols = set()
    for assign in itertools.product(range(inst.T), repeat=inst.G):
        tables = [[] for _ in range(inst.T)]
        for i, t in enumerate(assign, 1):
            tables[t].append(i)
        if not check_seating(inst, tables):
            sols.add(assign)
    return sols


def all_models(inst: Instance, card, gender_mode):
    """Të gjitha modelet e formulës, të projektuara në variablat x (me klauzola bllokuese)."""
    from pysat.solvers import Solver
    cnf, x = encode(inst, card, gender_mode)
    xs = [x(i, t) for i in range(1, inst.G + 1) for t in range(1, inst.T + 1)]
    sols = set()
    with Solver(name="glucose4", bootstrap_with=cnf.clauses) as s:
        while s.solve():
            model = set(l for l in s.get_model() if l > 0)
            assign = tuple(next(t for t in range(inst.T) if x(i, t + 1) in model) for i in range(1, inst.G + 1))
            sols.add(assign)
            s.add_clause([-v if v in model else v for v in xs])
    return sols


def cmd_selftest(args):
    """Formula kundrejt brute force: bashkësia e modeleve (në x) == bashkësia e uljeve valide."""
    rng = random.Random(7)
    total = 0
    for trial in range(40):
        T, K = rng.choice([(2, 3), (2, 4), (3, 2), (3, 3), (2, 5), (4, 2)])
        G = T * K
        D = rng.choice([0, 1, 2, 3])
        gender = [rng.choice("MF") for _ in range(G)]
        pairs = list(itertools.combinations(range(1, G + 1), 2))
        rng.shuffle(pairs)
        nc, nm = rng.randrange(0, 5), rng.randrange(0, 3)
        inst = Instance(G, T, K, gender, pairs[:nc], pairs[nc:nc + nm], D)
        truth = brute_force(inst)
        for card in ("seq", "binomial"):
            for mode in ("simple", "general"):
                got = all_models(inst, card, mode)
                assert got == truth, f"mospërputhje: trial {trial}, {card}/{mode}: {len(got)} vs {len(truth)}"
        total += len(truth)
        # numri i klauzolave të sequential counter-it: 2nk + n - 3k - 1
        for n, k in ((G, K), (7, 3), (9, 1)):
            cnt = [0]

            def nv():
                cnt[0] += 1
                return 1000 + cnt[0]
            cl, aux = at_most_k_seq(list(range(1, n + 1)), k, nv)
            assert len(cl) == 2 * n * k + n - 3 * k - 1 and aux == (n - 1) * k
    print(f"selftest OK: 40 instanca të vogla, 4 kodime secila, gjithsej {total} ulje valide - "
          f"modelet e formulës përputhen saktësisht me brute force")


def cmd_experiment(args):
    out_lines = []

    def out(*a):
        s = " ".join(str(v) for v in a)
        print(s, flush=True)
        out_lines.append(s)

    os.makedirs(os.path.join(HERE, "instances"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)

    out("=" * 96)
    out("EKSPERIMENTI 1: instanca kryesore (100 mysafirë, 10 tavolina, 300 çifte të ndaluara, 25 të detyrueshme)")
    out("=" * 96)
    inst = generate(seed=1, n_cannot=300, n_must=25)
    inst.save(os.path.join(HERE, "instances", "aheng_1.json"))
    r = solve_instance(inst)
    formula_stats(inst, r["cnf"], out)
    out(f"\nKodimi: {r['t_encode']:.3f}s;  zgjidhja (CaDiCaL): {r['t_solve']:.3f}s;  statusi: {r['status']}")
    print_seating(inst, r["tables"], out)
    out("Verifikimi i pavarur i uljes:", "VALIDE (0 shkelje)" if not r["errors"] else r["errors"])
    with open(os.path.join(HERE, "output", "aheng_1.cnf"), "w", encoding="utf-8") as f:
        f.write(r["cnf"].to_dimacs(["Detyra 2 - SAT, instanca aheng_1", "x[i,t] = (i-1)*10 + t"]))

    out("\n" + "=" * 96)
    out("EKSPERIMENTI 2: instanca të pazgjidhshme (UNSAT) - formula e dallon pamundësinë")
    out("=" * 96)
    base = generate(seed=2, n_cannot=100, n_must=0)
    men, women = base.men, base.women
    grp = sorted(men[:5] + women[:6])                    # 11 mysafirë (5 M + 6 F): vetëm madhësia shkelet
    in_grp = set(grp)
    cases = {
        "aheng_unsat_grup11.json": ("11 mysafirë (5 M + 6 F) që duhet të ulen bashkë > 10 karriga",
                                    Instance(100, 10, 10, base.gender,
                                             [p for p in base.cannot if not (p[0] in in_grp and p[1] in in_grp)],
                                             [(grp[i], grp[i + 1]) for i in range(10)])),
        "aheng_unsat_gjinia.json": ("7 meshkuj që duhet të ulen bashkë -> 7 M + 3 F, dallimi 4 > 3",
                                    Instance(100, 10, 10, base.gender, [],
                                             [(men[i], men[i + 1]) for i in range(6)])),
        "aheng_unsat_kontradikte.json": ("çifti (M1, M2) është njëkohësisht i ndaluar dhe i detyrueshëm",
                                         Instance(100, 10, 10, base.gender, base.cannot + [(1, 2)], [(1, 2)])),
        "aheng_unsat_70_meshkuj.json": ("70 meshkuj dhe 30 femra: 10 tavolina x max 6 M = 60 < 70",
                                        generate(seed=3, n_cannot=0, n_must=0, planted=False, men=70)),
    }
    out(f"{'instanca':<32}{'SAT solver (limit 60s)':<24}{'para-kontrolli numërues':<26}përshkrimi")
    for fname, (desc, inst2) in cases.items():
        inst2.save(os.path.join(HERE, "instances", fname))
        pre = precheck(inst2)
        r2 = solve_instance(inst2, time_limit=60)
        st2 = f"{r2['status']} ({r2['t_solve']:.3f}s)"
        out(f"{fname:<32}{st2:<24}{('UNSAT' if pre else 'kalon'):<26}{desc}")
        for reason in pre:
            out(f"{'':<32}  -> {reason}")

    out("\n" + "=" * 96)
    out("EKSPERIMENTI 3: çifte të ndaluara krejt të rastësishme (50 M / 50 F, pa çifte të detyrueshme)")
    out("              vështirësia me rritjen e |N|; 5 instanca për çdo |N|, limit 20s (Glucose 4)")
    out("=" * 96)
    out(f"{'|N|':>6} {'dendësia':>9} {'SAT':>4} {'UNSAT':>6} {'TIMEOUT':>8} {'koha mes. (s)':>14} {'koha max (s)':>13}")
    for nc in (0, 250, 500, 750, 1000, 1100, 1200, 1300, 1400, 1500, 2000):
        res, times = {"SAT": 0, "UNSAT": 0, "TIMEOUT": 0}, []
        for seed in range(1, 6):
            inst3 = generate(seed=100 + seed, n_cannot=nc, n_must=0, planted=False)
            r3 = solve_instance(inst3, time_limit=20)
            res[r3["status"]] += 1
            times.append(r3["t_solve"])
            if r3["tables"]:
                assert not r3["errors"], r3["errors"]
        out(f"{nc:>6} {nc / comb(100, 2):>9.3f} {res['SAT']:>4} {res['UNSAT']:>6} {res['TIMEOUT']:>8} "
            f"{sum(times) / len(times):>14.3f} {max(times):>13.3f}")

    out("\n" + "=" * 96)
    out("EKSPERIMENTI 4: ndikimi i kodimit (instanca aheng_1)")
    out("=" * 96)
    inst = Instance.load(os.path.join(HERE, "instances", "aheng_1.json"))
    out(f"{'kodimi':<44}{'variabla':>10}{'klauzola':>10}{'statusi':>9}{'koha (s)':>10}")
    for label, kw in (("seq + gjinia 'simple'", dict()),
                      ("seq + gjinia 'general'", dict(gender_mode="general")),
                      ("seq + 'simple' + thyerje simetrie", dict(symmetry=True)),
                      ("seq + 'simple', solver Glucose 4", dict(solver="glucose4")),
                      ("seq + 'simple', solver MiniSat 2.2", dict(solver="minisat22"))):
        r4 = solve_instance(inst, **kw)
        assert r4["status"] == "SAT" and not r4["errors"]
        out(f"{label:<44}{r4['cnf'].nvars:>10,}{len(r4['cnf'].clauses):>10,}{r4['status']:>9}{r4['t_solve']:>10.3f}")

    with open(os.path.join(HERE, "rezultatet_sat.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines) + "\n")


def main():
    ap = argparse.ArgumentParser(description="SAT: ulja e mysafirëve në tavolina (Faza 2, Detyra 2)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("formula", help="statistikat e formulës")
    p.add_argument("--cannot", type=int, default=300)
    p.add_argument("--must", type=int, default=25)
    p = sub.add_parser("generate", help="gjenero një instancë")
    p.add_argument("--guests", type=int, default=100)
    p.add_argument("--tables", type=int, default=10)
    p.add_argument("--chairs", type=int, default=10)
    p.add_argument("--diff", type=int, default=3)
    p.add_argument("--cannot", type=int, default=300)
    p.add_argument("--must", type=int, default=25)
    p.add_argument("--men", type=int, default=None, help="numri i meshkujve (vetëm me --random)")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--random", action="store_true", help="pa zgjidhje të fshehur (statusi i panjohur)")
    p.add_argument("-o", "--output", required=True)
    p = sub.add_parser("solve", help="kodo dhe zgjidh një instancë")
    p.add_argument("file")
    p.add_argument("--solver", default="cadical153")
    p.add_argument("--symmetry", action="store_true")
    p.add_argument("--gender-mode", choices=["simple", "general"], default="simple")
    p.add_argument("--time-limit", type=float, default=None)
    p.add_argument("--dimacs", default=None, help="ruaj formulën në format DIMACS")
    sub.add_parser("selftest", help="formula kundrejt brute force në instanca të vogla")
    sub.add_parser("experiment", help="eksperimentet e README-së")
    args = ap.parse_args()
    {"formula": cmd_formula, "generate": cmd_generate, "solve": cmd_solve,
     "selftest": cmd_selftest, "experiment": cmd_experiment}[args.cmd](args)


if __name__ == "__main__":
    main()
