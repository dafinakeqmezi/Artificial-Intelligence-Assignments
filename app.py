"""
Demonstrimi interaktiv i Detyrës së parë semestrale (Faza 1) - Teknikat e painformuara të kërkimit.

Ekzekutimi:
    pip install -r requirements.txt
    streamlit run app.py

Aplikacioni thërret drejtpërdrejt kodin e secilës detyrë (nuk e kopjon algoritmin):
    01_social_golfers/social_golfers_dfs.py   -> DFS me Backtracking
    02_sudoku/sudoku_bfs.py                   -> BFS me Backtracking
    03_latin_square/latin_square.py           -> IDDFS dhe Backtracking
    04_search_trees/*.py                      -> pemët e kërkimit + BFS/DFS/IDDFS
"""

from __future__ import annotations

import math
import sys
import time
from collections import Counter
from itertools import combinations
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
for folder in ("01_social_golfers", "02_sudoku", "03_latin_square", "04_search_trees"):
    p = str(ROOT / folder)
    if p not in sys.path:
        sys.path.insert(0, p)

import eight_puzzle as ep  # noqa: E402
import latin_square as ls  # noqa: E402
import missionaries_cannibals as mc  # noqa: E402
import rotating_workforce as rws  # noqa: E402
import search_tree as stree  # noqa: E402
import social_golfers_dfs as sg  # noqa: E402
import sudoku_bfs as sdk  # noqa: E402

st.set_page_config(page_title="IA - Faza 1: Kërkimi i painformuar", page_icon="🔎", layout="wide")

st.markdown(
    """
<style>
table.grid {border-collapse: collapse; margin: 0.25rem 0 0.75rem 0;}
table.grid td {width: 2.1em; height: 2.1em; text-align: center; vertical-align: middle;
               border: 1px solid rgba(128,128,128,.45); font-size: 1.05em; padding: 0;}
table.sdk {border: 2px solid currentColor;}
table.sdk td.r {border-right: 2px solid currentColor;}
table.sdk td.b {border-bottom: 2px solid currentColor;}
table.sdk td.g {font-weight: 700;}
table.sdk td.s {color: #2563eb; }
table.lat td {color: #111; font-weight: 600;}
table.lat td.fx {outline: 2px solid #111; outline-offset: -3px;}
.mwrap {overflow-x: auto;}
table.meet {border-collapse: collapse; font-size: 10px; margin: 0.25rem 0;}
table.meet th {font-weight: 400; opacity: .7; padding: 0 3px; text-align: center; min-width: 16px;}
table.meet td {width: 16px; height: 16px; padding: 0; text-align: center; color: #fff; font-weight: 700;
               border: 1px solid rgba(128,128,128,.25);}
table.meet td.z, .mleg span.z {background: rgba(128,128,128,.15);}
table.meet td.o, .mleg span.o {background: #22c55e;}
table.meet td.x, .mleg span.x {background: #dc2626;}
table.meet td.d {background: transparent;}
.mleg {font-size: .85em; margin-bottom: .5rem;}
.mleg span {display: inline-block; width: 12px; height: 12px; vertical-align: middle; border-radius: 2px;}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Ndihmëse të përbashkëta
# ---------------------------------------------------------------------------

def readme(folder: str) -> None:
    path = ROOT / folder / "README.md"
    if path.exists():
        with st.expander("📄 Dokumentimi i plotë i detyrës (README: modelimi, pseudokodi, analiza)"):
            st.markdown(path.read_text(encoding="utf-8"))


def landscape_df(d: dict, sci) -> pd.DataFrame:
    rows = []
    for k, v in d.items():
        if v is None:
            rows.append((k, "i panjohur", ""))
        else:
            rows.append((k, sci(v), f"10^{math.log10(v):.1f}" if v > 0 else "0"))
    return pd.DataFrame(rows, columns=["Madhësia", "Vlera", "Rendi i madhësisë"])


def dist_df(dist: Counter) -> pd.DataFrame:
    total = sum(dist.values())
    return pd.DataFrame(
        [(f, dist[f], 100 * dist[f] / total) for f in sorted(dist)],
        columns=["f(s)", "Numri i gjendjeve", "Përqindja (%)"],
    )


# ---------------------------------------------------------------------------
# Pemët e kërkimit: DOT me statuset, rendin e vizitave dhe shtegun e zgjidhjes
# ---------------------------------------------------------------------------

STATUS_COLORS = {
    stree.EXPANDED: "#dbeafe", stree.GOAL: "#86efac", stree.INVALID: "#fca5a5",
    stree.REPEATED: "#d1d5db", stree.DEAD: "#fde68a", stree.FRONTIER: "#ffffff",
}


def tree_dot(root, problem, include=None, visits=None, path_ids=frozenset()) -> str:
    rank = {nid: k + 1 for k, nid in enumerate(visits or [])}
    out = [
        "digraph T {",
        '  graph [ordering=out, nodesep=0.12, ranksep=0.35, bgcolor="transparent"];',
        '  node [shape=box, style="rounded,filled", fontname="Courier", fontsize=10, color="#374151"];',
        '  edge [fontname="Helvetica", fontsize=9, color="#6b7280", fontcolor="#1e3a8a"];',
    ]
    stack = [root]
    while stack:
        n = stack.pop()
        head = f"#{n.id}" + (f"  [vizita {rank[n.id]}]" if n.id in rank else "")
        lab = head + "\\n" + problem.label(n.state).replace("\n", "\\n")
        style = "rounded,filled,dashed" if n.status == stree.FRONTIER else "rounded,filled"
        extra = ', penwidth=3, color="#7c3aed"' if n.id in rank else ""
        out.append(f'  n{n.id} [label="{lab}", fillcolor="{STATUS_COLORS[n.status]}", style="{style}"{extra}];')
        kids = [c for c in n.children if include is None or include(c)]
        for c in kids:
            e = ', color="#dc2626", penwidth=2.5' if (n.id in path_ids and c.id in path_ids) else ""
            out.append(f'  n{n.id} -> n{c.id} [label="{c.action}"{e}];')
        stack.extend(reversed(kids))
    out.append("}")
    return "\n".join(out)


def legend() -> None:
    items = [(STATUS_COLORS[s], stree.STATUS_TEXT[s]) for s in
             (stree.EXPANDED, stree.GOAL, stree.INVALID, stree.REPEATED, stree.DEAD, stree.FRONTIER)]
    html = " ".join(
        f'<span style="display:inline-block;padding:2px 8px;margin:2px;border-radius:6px;'
        f'background:{c};color:#111;border:1px solid #374151;font-size:0.85em">{t}</span>'
        for c, t in items)
    html += (' <span style="display:inline-block;padding:2px 8px;margin:2px;border-radius:6px;'
             'border:3px solid #7c3aed;font-size:0.85em">nyje e vizituar</span>'
             ' <span style="color:#dc2626;font-weight:700;font-size:0.85em">━ shtegu i zgjidhjes</span>')
    st.markdown(html, unsafe_allow_html=True)


def count_included(root, include) -> int:
    k, stack = 0, [root]
    while stack:
        n = stack.pop()
        k += 1
        stack.extend(c for c in n.children if include is None or include(c))
    return k


def search_comparison(root, max_limit: int) -> pd.DataFrame:
    rows = []
    order, goal, mem = stree.tree_bfs(root)
    rows.append(("BFS", len(order), mem, goal.id if goal else "-", goal.depth if goal else "-"))
    order, goal, mem = stree.tree_dfs(root)
    rows.append(("DFS", len(order), mem, goal.id if goal else "-", goal.depth if goal else "-"))
    its, goal = stree.tree_iddfs(root, max_limit)
    rows.append((f"IDDFS ({len(its)} iteracione)", sum(len(o) for _, o in its), "-",
                 goal.id if goal else "-", goal.depth if goal else "-"))
    rows = [tuple(f"{v:,}" if isinstance(v, int) else v for v in r) for r in rows]
    return pd.DataFrame(rows, columns=["Algoritmi", "Vizita", "Max frontier", "Goal #", "Thellësia e goal"])


def search_explorer(root, problem, nodes, key: str, max_limit: int, max_render: int = 400) -> None:
    """Zgjedh algoritmin dhe hapin; vizaton pemën me nyjet e vizituara deri në atë hap."""
    st.markdown("##### Krahasimi i BFS, DFS dhe IDDFS mbi këtë pemë")
    st.dataframe(search_comparison(root, max_limit), hide_index=True)

    st.markdown("##### Simulimi hap pas hapi")
    c1, c2 = st.columns([1, 2])
    algo = c1.radio("Algoritmi", ["BFS", "DFS", "IDDFS"], horizontal=True, key=f"{key}_algo")
    lim = ""
    if algo == "BFS":
        order, goal, mem = stree.tree_bfs(root)
    elif algo == "DFS":
        order, goal, mem = stree.tree_dfs(root)
    else:
        its, _ = stree.tree_iddfs(root, max_limit)
        limits = [lim for lim, _ in its]
        lim = c1.select_slider("Iteracioni i IDDFS (limiti i thellësisë)", options=limits,
                               value=limits[-1], key=f"{key}_lim")
        order, goal, mem = stree.tree_dfs(root, lim)
    step = c2.slider("Numri i vizitave të shfaqura", 1, len(order), len(order), key=f"{key}_step_{algo}{lim}")
    shown = order[:step]
    reached = goal is not None and goal.id in shown
    path_ids = frozenset(n.id for n in goal.path()) if reached else frozenset()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Vizita", f"{step} / {len(order)}")
    m2.metric("Max frontier (memoria)", mem)
    m3.metric("Goal", f"#{goal.id}" if reached else "-")
    m4.metric("Thellësia e zgjidhjes", goal.depth if reached else "-")
    st.caption("Rendi i vizitave: " + " → ".join(f"#{i}" for i in shown))
    if reached:
        st.success("Veprimet e zgjidhjes: " + " → ".join(n.action for n in goal.path()[1:]))

    legend()
    if len(nodes) <= max_render:
        st.graphviz_chart(tree_dot(root, problem, visits=shown, path_ids=path_ids), width="stretch")
    else:
        st.info(f"Pema ka {len(nodes):,} nyje - shumë e madhe për t'u vizatuar; po shfaqet si tekst.")
        st.code(stree.to_text(root, problem)[:60_000], language=None)


# ---------------------------------------------------------------------------
# Faqja kryesore
# ---------------------------------------------------------------------------

def page_home() -> None:
    st.title("🔎 Inteligjenca Artificiale - Faza 1")
    st.subheader("Teknikat e painformuara të kërkimit (Uninformed Search)")
    st.markdown(
        "Ky aplikacion demonstron interaktivisht të katër detyrat. Çdo faqe thërret **kodin origjinal** "
        "të detyrës, kështu që numrat (nyjet, backtracks, koha, f(s)) janë rezultate reale të ekzekutimit."
    )
    st.dataframe(pd.DataFrame([
        ("1", "Social Golfers Problem (32 lojtarë, grupe me 4)", "DFS me Backtracking",
         "10 javë (kufiri teorik ⌊31/3⌋), f(s) = 0"),
        ("2", "Sudoku Solver (Easy, Medium, Hard)", "BFS me Backtracking",
         "11/11 enigma të zgjidhura; Hard: ~2 milion nyje"),
        ("3", "Latin Square (n × n)", "IDDFS dhe Backtracking",
         "IDDFS: n ≤ 6; Backtracking: n = 50 me 2,402 nyje"),
        ("4", "Search Trees: 8-Puzzle, Missionaries & Cannibals, RWS", "Pema + BFS / DFS / IDDFS",
         "M&C: 11 kalime; 8-Puzzle: thellësia 4; RWS: 63 orare"),
    ], columns=["#", "Problemi", "Teknika", "Rezultati kryesor"]), hide_index=True)
    st.markdown(
        """
**Për çdo detyrë:** modelimi (gjendja, veprimet, goal test, CSP), reprezentimi,
objective function (`f(s) = 0` ⇔ zgjidhje valide), landscape (madhësia e hapësirës së kërkimit)
dhe implementimi me rezultatet e matura.

Zgjidhni detyrën në menunë anësore. 👈

**Përfundimi i përgjithshëm**
- Zgjedhja e reprezentimit dhe thyerja e simetrive e zvogëlojnë hapësirën e kërkimit me shumë rende madhësie.
- Backtracking-u (prerja e degëve që shkelin constraints) i bën të zgjidhshme problemet me hapësira astronomike.
- Kur të gjitha zgjidhjet janë në thellësinë maksimale (Sudoku, Latin Square, Golfers, RWS), DFS me backtracking
  është zgjedhja më e mirë; BFS/IDDFS janë më të përshtatshëm kur zgjidhja është e cekët (8-Puzzle, M&C).
"""
    )


# ---------------------------------------------------------------------------
# Detyra 1 - Social Golfers
# ---------------------------------------------------------------------------

def schedule_df(sched) -> pd.DataFrame:
    g = len(sched[0])
    return pd.DataFrame(
        [[", ".join(map(str, grp)) for grp in week] for week in sched],
        columns=[f"Grupi {k + 1}" for k in range(g)],
        index=[f"Java {w + 1}" for w in range(len(sched))],
    )


def meetings_matrix(sched, n) -> pd.DataFrame:
    m = [[0] * n for _ in range(n)]
    for week in sched:
        for grp in week:
            for a, b in combinations(grp, 2):
                m[a][b] += 1
                m[b][a] += 1
    return pd.DataFrame(m)


def meetings_html(mm) -> str:
    """Heatmap kompakt n×n: gri = nuk janë takuar, jeshile = një herë, e kuqe = > 1 (shkelje)."""
    n = len(mm)
    head = '<th></th>' + "".join(f'<th>{j}</th>' for j in range(n))
    rows = []
    for i in range(n):
        tds = []
        for j in range(n):
            v = mm[i][j]
            if i == j:
                tds.append('<td class="d"></td>')
            else:
                cls = "z" if v == 0 else ("o" if v == 1 else "x")
                tds.append(f'<td class="{cls}" title="{i} - {j}: {v}">{v if v > 1 else ""}</td>')
        rows.append(f"<tr><th>{i}</th>{''.join(tds)}</tr>")
    leg = ('<div class="mleg"><span class="z"></span> nuk janë takuar &nbsp; '
           '<span class="o"></span> takuar 1 herë &nbsp; '
           '<span class="x"></span> takuar &gt; 1 herë (shkel constraint-in)</div>')
    return (f'<div class="mwrap"><table class="meet"><tr>{head}</tr>{"".join(rows)}</table></div>{leg}')


def show_schedule(sched, g, p) -> None:
    n = g * p
    f = sg.objective(sched, p)
    valid = sg.validate(sched, g, p)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Javë", len(sched))
    c2.metric("Objective f(s)", f)
    c3.metric("Valid", "✅ po" if valid else "❌ jo")
    met = sum(1 for a, b in combinations(range(n), 2)
              if any(a in grp and b in grp for week in sched for grp in week))
    per_week = g * math.comb(p, 2)
    c4.metric("Çifte lojtarësh të takuara", f"{met} / {math.comb(n, 2)}",
              help=f"Sa çifte të ndryshme lojtarësh kanë luajtur bashkë, nga C({n}, 2) = {math.comb(n, 2)} "
                   f"çifte të mundshme. Çdo javë krijon {g} grupe × C({p}, 2) = {per_week} çifte; "
                   f"{len(sched)} javë × {per_week} = {len(sched) * per_week}. Numri është saktë "
                   f"{len(sched) * per_week} vetëm nëse asnjë çift nuk përsëritet (f(s) = 0).")
    st.dataframe(schedule_df(sched))
    with st.expander("Matrica e takimeve (sa herë ka luajtur lojtari i me lojtarin j)"):
        mm = meetings_matrix(sched, n).values.tolist()
        st.markdown(meetings_html(mm), unsafe_allow_html=True)
        over = sum(1 for a in range(n) for b in range(a + 1, n) if mm[a][b] > 1)
        per_player = [sum(1 for b in range(n) if b != a and mm[a][b]) for a in range(n)]
        st.caption(
            f"f(s) = 0 ⇔ asnjë qeli e kuqe. Çifte të takuara më shumë se një herë: **{over}**. "
            f"Çdo lojtar takon p-1 = {p - 1} të rinj në javë → pas {len(sched)} javësh "
            f"{min(per_player)}–{max(per_player)} nga {n - 1} lojtarët e tjerë."
        )


def load_ten_weeks():
    sched = []
    text = (ROOT / "01_social_golfers" / "rezultatet_10_java.txt").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("Week"):
            sched.append([sorted(map(int, c.strip().split(","))) for c in line.split("|")[1:]])
    return sched


@st.cache_data(show_spinner=False)
def golfers_exact(g, p, w):
    return sg.exact_small_landscape(g, p, w)


def page_golfers() -> None:
    st.title("⛳ Detyra 1 - Social Golfers Problem")
    st.markdown(
        "**Teknika:** DFS me Backtracking. **Pyetja:** sa javë mund të luajnë `n = g·p` lojtarë në `g` grupe me "
        "`p` lojtarë, ashtu që asnjë çift të mos jetë në të njëjtin grup më shumë se një herë?"
    )
    st.latex(r"f(s)=\sum_{i<j}\max(0,\,m_{ij}-1)+\sum_{w,k}\big|\,|G_{wk}|-p\,\big|,\qquad f(s)=0 \iff s \text{ valide}")
    readme("01_social_golfers")

    t1, t2, t3, t4 = st.tabs(["🔍 Kërko w maksimal", "▶️ Një instancë", "🏆 Zgjidhja 10-javore", "🗺️ Landscape"])

    with t1:
        c1, c2, c3, c4 = st.columns(4)
        g = c1.number_input("g (grupe)", 2, 10, 8, key="gm_g")
        p = c2.number_input("p (lojtarë/grup)", 2, 6, 4, key="gm_p")
        tl = c3.number_input("Kufiri kohor për çdo w (s)", 0.5, 120.0, 5.0, step=0.5, key="gm_tl")
        order = c4.selectbox("Renditja e variablave", ["player", "week"], key="gm_o",
                             help="player = lojtar pas lojtari (shmang thrashing-un); week = javë pas jave")
        sym = st.checkbox("Thyerja e simetrive", True, key="gm_sym")
        ub = sg.upper_bound_weeks(g, p)
        st.caption(f"n = {g * p} lojtarë; kufiri i sipërm teorik ⌊(n-1)/(p-1)⌋ = **{ub}** javë.")
        if st.button("Nis DFS për w = 1, 2, …", type="primary", key="gm_run"):
            rows, best = [], None
            prog = st.progress(0.0)
            table = st.empty()
            for w in range(1, ub + 1):
                found, status, solver, dt = sg.run_instance(g, p, w, sym, tl, order, verbose=False)
                rows.append((w, status, solver.nodes, solver.backtracks, round(dt, 4)))
                table.dataframe(pd.DataFrame(rows, columns=["w", "Statusi", "Nyje", "Backtracks", "Koha (s)"]),
                                hide_index=True)
                prog.progress(w / ub)
                if not found:
                    break
                best = solver
            prog.empty()
            if best is not None:
                st.success(f"Orari më i gjatë i gjetur me DFS (reprezentimi bazë): **{best.w} javë**")
                show_schedule(best.as_groups(), g, p)
                if g == 8 and p == 4 and best.w < 10:
                    st.info("Për 8-4 kufiri teorik është 10. Orari 10-javor gjendet me reprezentimin simetrik "
                            "(javë G-invariante nën (Z₂)³) - shih tab-in **Zgjidhja 10-javore**.")

    with t2:
        c1, c2, c3, c4 = st.columns(4)
        g = c1.number_input("g", 2, 10, 8, key="g1_g")
        p = c2.number_input("p", 2, 6, 4, key="g1_p")
        w = c3.number_input("w (javë)", 1, 15, 5, key="g1_w")
        tl = c4.number_input("Kufiri kohor (s)", 0.5, 300.0, 10.0, key="g1_tl")
        c5, c6 = st.columns(2)
        order = c5.selectbox("Renditja", ["player", "week"], key="g1_o")
        sym = c6.checkbox("Thyerja e simetrive", True, key="g1_sym")
        if st.button("Zgjidh", type="primary", key="g1_run"):
            with st.spinner("DFS me backtracking…"):
                found, status, solver, dt = sg.run_instance(g, p, w, sym, tl, order, verbose=False)
            a, b, c, d = st.columns(4)
            a.metric("Statusi", status)
            b.metric("Nyje", f"{solver.nodes:,}")
            c.metric("Backtracks", f"{solver.backtracks:,}")
            d.metric("Koha", f"{dt:.3f} s")
            if found:
                show_schedule(solver.as_groups(), g, p)

    with t3:
        st.markdown(
            "Me DFS në reprezentimin bazë arrihen 9 javë. Për 10 javë përdoret reprezentimi simetrik "
            "(`social_golfers_orbit_dfs.py`): javët kërkohen invariante nën grupin (Z₂)³, gjë që e zvogëlon "
            "hapësirën nga ~10^481 në ~10^172. DFS e gjen orarin pas **9,587,979 nyjeve (~203 s)**. "
            "Më poshtë është orari i ruajtur, i **verifikuar live** me objective function të detyrës."
        )
        show_schedule(load_ten_weeks(), 8, 4)
        st.code("python 01_social_golfers/social_golfers_orbit_dfs.py   # ~200 s", language="bash")

    with t4:
        c1, c2, c3 = st.columns(3)
        g = c1.number_input("g", 2, 10, 8, key="gl_g")
        p = c2.number_input("p", 2, 6, 4, key="gl_p")
        w = c3.number_input("w", 1, 15, sg.upper_bound_weeks(8, 4), key="gl_w")
        st.dataframe(landscape_df(sg.landscape(g, p, w), sg.sci), hide_index=True)
        st.markdown("##### Shpërndarja ekzakte e f(s) për instanca të vogla (enumerim i plotë i R4)")
        choice = st.selectbox("Instanca", ["g=2, p=2 (n=4)", "g=2, p=3 (n=6)", "g=3, p=2 (n=6)"], key="gl_small")
        gs, ps = {"g=2, p=2 (n=4)": (2, 2), "g=2, p=3 (n=6)": (2, 3), "g=3, p=2 (n=6)": (3, 2)}[choice]
        parts = math.factorial(gs * ps) // (math.factorial(ps) ** gs * math.factorial(gs))
        wmax = max(1, max(k for k in range(1, 8) if parts ** k <= 300_000))
        ws = st.slider("w", 1, wmax, min(wmax, sg.upper_bound_weeks(gs, ps)), key="gl_ws")
        with st.spinner("Enumerim…"):
            dist = golfers_exact(gs, ps, ws)
        df = dist_df(dist)
        c1, c2 = st.columns([1, 2])
        c1.dataframe(df, hide_index=True)
        c2.bar_chart(df, x="f(s)", y="Numri i gjendjeve")
        st.caption(f"P = {parts} ndarje për javë → P^w = {parts ** ws:,} gjendje. "
                   f"Gjendjet me f = 0 janë zgjidhjet.")


# ---------------------------------------------------------------------------
# Detyra 2 - Sudoku
# ---------------------------------------------------------------------------

def sudoku_html(puzzle: bytes, grid: bytes | None = None) -> str:
    grid = grid or puzzle
    rows = []
    for r in range(9):
        tds = []
        for c in range(9):
            i = r * 9 + c
            cls = ["g" if puzzle[i] else "s"]
            if c in (2, 5):
                cls.append("r")
            if r in (2, 5):
                cls.append("b")
            v = grid[i]
            tds.append(f'<td class="{" ".join(cls)}">{v if v else ""}</td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return '<table class="grid sdk">' + "".join(rows) + "</table>"


@st.cache_data(show_spinner=False)
def sudoku_run(puzzle: bytes, algo: str, max_frontier: int):
    try:
        sol, s = sdk.bfs_solve(puzzle, max_frontier) if algo == "bfs" else sdk.dfs_solve(puzzle)
        status = "ZGJIDHUR" if sol else "PA ZGJIDHJE"
    except sdk.FrontierLimit as e:
        sol, s, status = None, e.args[0], "MEMORIA (frontier) E TEJKALUAR"
    return sol, status, {"generated": s.generated, "expanded": s.expanded, "pruned": s.pruned,
                         "dead_ends": s.dead_ends, "max_frontier": s.max_frontier, "time": s.time,
                         "per_level": list(s.nodes_per_level)}


@st.cache_data(show_spinner=False)
def sudoku_analysis(puzzle: bytes):
    left, cnt, hatch = sdk.logic_solve(puzzle)
    return left, cnt, hatch, sdk.count_solutions(puzzle), sdk.classify(puzzle)


def page_sudoku() -> None:
    st.title("🔢 Detyra 2 - Sudoku Solver")
    st.markdown(
        "**Teknika:** BFS me Backtracking (radhë FIFO, rendi statik i qelive rresht pas rreshti). "
        "Fëmijët që shkelin rreshtin/kolonën/kutinë nuk gjenerohen (backtracking)."
    )
    st.latex(r"f(s)=\sum_{u\in 27\text{ njësi}}\big(|u_{\neq 0}|-|\text{vlerat e ndryshme në }u|\big)+\#\text{qeli bosh},"
             r"\qquad f(s)=0\iff\text{zgjidhje}")
    readme("02_sudoku")

    t1, t2 = st.tabs(["▶️ Zgjidh një enigmë", "📊 Krahasimi BFS vs DFS (të gjitha enigmat)"])
    with t1:
        c1, c2 = st.columns([1, 2])
        src = c1.radio("Burimi", ["Nga lista e detyrës", "Enigmë e re"], key="sd_src")
        if src == "Nga lista e detyrës":
            lvl = c1.selectbox("Niveli", sdk.LEVELS, format_func=str.upper, key="sd_lvl")
            items = sdk.load_level(lvl)
            idx = c2.selectbox("Enigma", range(len(items)), format_func=lambda i: f"{i + 1}. {items[i][0]}",
                               key="sd_idx")
            puzzle = items[idx][1]
        else:
            txt = c2.text_area("81 karaktere, rresht pas rreshti (0 ose . = bosh)",
                               "530070000600195000098000060800060003400802001700030004000419005000080079",
                               key="sd_txt")
            try:
                puzzle = sdk.parse(txt)
            except ValueError as e:
                st.error(str(e))
                return

        left, cnt, hatch, nsol, cls = sudoku_analysis(puzzle)
        m = st.columns(5)
        m[0].metric("Të dhëna", 81 - puzzle.count(0))
        m[1].metric("Qeli bosh (variabla)", puzzle.count(0))
        m[2].metric("Zgjidhje", "1 (unike)" if nsol == 1 else (">1" if nsol > 1 else "0"))
        m[3].metric("Counting / Cross-hatching", f"{cnt} / {hatch}")
        m[4].metric("Klasifikimi", cls.upper())
        st.caption("Kriteri i niveleve (sudoku-space.com): EASY/MEDIUM zgjidhen vetëm me counting + cross-hatching "
                   f"(≥30 / 22-29 të dhëna); HARD kërkon kërkim. Mbeten pa u zgjidhur me logjikë: {left} qeli.")

        c1, c2 = st.columns(2)
        algo = c1.radio("Algoritmi", ["BFS", "DFS (krahasim)"], horizontal=True, key="sd_algo")
        mf = c2.number_input("Kufiri i memories së BFS (max frontier)", 10_000, 20_000_000, 6_000_000,
                             step=500_000, key="sd_mf")
        go = st.button("Zgjidh", type="primary", key="sd_go")

        g1, g2 = st.columns(2)
        g1.markdown("**Enigma**")
        g1.markdown(sudoku_html(puzzle), unsafe_allow_html=True)
        if go:
            with st.spinner("Duke kërkuar…"):
                sol, status, s = sudoku_run(puzzle, "bfs" if algo == "BFS" else "dfs", int(mf))
            g2.markdown(f"**Zgjidhja ({algo.split()[0]})** - {status}")
            if sol:
                g2.markdown(sudoku_html(puzzle, sol), unsafe_allow_html=True)
                valid = sdk.objective(sol) == 0 and sdk.respects_givens(puzzle, sol)
                g2.caption(f"f(s) = {sdk.objective(sol)} | valid = {valid}  (blu = qelitë e plotësuara nga kërkimi)")
            k = st.columns(6)
            k[0].metric("Gjeneruar", f"{s['generated']:,}")
            k[1].metric("Zgjeruar", f"{s['expanded']:,}")
            k[2].metric("Prerë (backtracking)", f"{s['pruned']:,}")
            k[3].metric("Dead-ends", f"{s['dead_ends']:,}")
            k[4].metric("Max frontier", f"{s['max_frontier']:,}")
            k[5].metric("Koha", f"{s['time']:.3f} s")
            if s["per_level"]:
                st.markdown("##### Nyjet e gjeneruara sipas nivelit të pemës (BFS)")
                st.bar_chart(pd.DataFrame({"Niveli": range(len(s["per_level"])), "Nyje": s["per_level"]}),
                             x="Niveli", y="Nyje")

        st.markdown("##### Landscape")
        st.dataframe(landscape_df(sdk.landscape(puzzle), sdk.sci), hide_index=True)
        st.caption("Referencë: numri i të gjitha tabelave valide 9×9 ≈ 6.671e21 (Felgenhauer & Jarvis, 2005).")

    with t2:
        st.markdown("Ekzekuton BFS dhe DFS mbi të 11 enigmat (~15 s).")
        if st.button("Nis krahasimin", type="primary", key="sd_cmp"):
            rows = []
            prog = st.progress(0.0)
            all_items = [(lvl, c, p) for lvl in sdk.LEVELS for c, p in sdk.load_level(lvl)]
            for k, (lvl, comment, pz) in enumerate(all_items):
                _, sb, b = sudoku_run(pz, "bfs", 6_000_000)
                _, sd_, d = sudoku_run(pz, "dfs", 6_000_000)
                rows.append((lvl.upper(), 81 - pz.count(0), b["generated"], b["max_frontier"], round(b["time"], 3),
                             d["generated"], round(d["time"], 3), sb, comment[:60]))
                prog.progress((k + 1) / len(all_items))
            prog.empty()
            df = pd.DataFrame(rows, columns=["Niveli", "Të dhëna", "BFS gjeneruar", "BFS max frontier",
                                             "BFS koha (s)", "DFS gjeneruar", "DFS koha (s)", "BFS statusi",
                                             "Burimi"])
            st.dataframe(df, hide_index=True)
            df["Enigma"] = [f"{i + 1}. {r}" for i, r in enumerate(df["Niveli"])]
            st.bar_chart(df, x="Enigma", y=["BFS gjeneruar", "DFS gjeneruar"], stack=False)
            st.caption("DFS është zakonisht më efikas, sepse të gjitha zgjidhjet janë në nivelin e fundit të pemës.")


# ---------------------------------------------------------------------------
# Detyra 3 - Latin Square
# ---------------------------------------------------------------------------

def latin_html(grid, symmetry: str) -> str:
    n = len(grid)
    rows = []
    for i, row in enumerate(grid):
        tds = []
        for j, v in enumerate(row):
            fixed = (symmetry in ("row", "reduced") and i == 0) or (symmetry == "reduced" and j == 0)
            bg = f"hsl({int(360 * (v - 1) / max(n, 1))}, 70%, 78%)" if v else "transparent"
            tds.append(f'<td class="{"fx" if fixed else ""}" style="background:{bg}">{v or ""}</td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return '<table class="grid lat">' + "".join(rows) + "</table>"


@st.cache_data(show_spinner=False)
def latin_exact(n):
    return ls.exact_small_landscape(n)


def page_latin() -> None:
    st.title("🟦 Detyra 3 - Latin Square")
    st.markdown("**Teknika:** IDDFS dhe Backtracking. Mbush një katror `n × n` me simbolet `1..n` ashtu që "
                "çdo simbol të shfaqet saktësisht një herë në çdo rresht dhe kolonë.")
    st.latex(r"f(s)=\sum_i\big(n-|\{x_{ij}\}_j|\big)+\sum_j\big(n-|\{x_{ij}\}_i|\big),\qquad f(s)=0\iff\text{katror latin}")
    readme("03_latin_square")

    t1, t2, t3 = st.tabs(["▶️ Zgjidh", "⏱️ Benchmark", "🗺️ Landscape"])
    with t1:
        c1, c2, c3, c4, c5 = st.columns(5)
        n = c1.number_input("n", 2, 40, 5, key="ls_n")
        algo = c2.selectbox("Algoritmi", ["të dy", "iddfs", "backtracking"], key="ls_a")
        sym = c3.selectbox("Simetria", ["reduced", "row", "none"], key="ls_s",
                           help="reduced: rreshti dhe kolona e parë = 1..n; row: vetëm rreshti i parë")
        vo = c4.selectbox("Renditja e vlerave", ["natural", "cyclic"], key="ls_v")
        tl = c5.number_input("Kufiri kohor (s)", 0.5, 300.0, 10.0, key="ls_tl")
        if n >= 7 and algo != "backtracking":
            st.warning("IDDFS për n ≥ 7 zakonisht arrin kufirin kohor (të gjitha zgjidhjet janë në thellësinë n²).")
        if st.button("Zgjidh", type="primary", key="ls_go"):
            algos = ["iddfs", "backtracking"] if algo == "të dy" else [algo]
            cols = st.columns(len(algos))
            for col, a in zip(cols, algos):
                with col, st.spinner(f"{a.upper()}…"):
                    ok, status, s, dt = ls.run(n, a, sym, vo, tl, verbose=False)
                    st.markdown(f"#### {a.upper()}")
                    m = st.columns(3)
                    m[0].metric("Statusi", status)
                    m[1].metric("Nyje", f"{s.nodes:,}")
                    m[2].metric("Koha", f"{dt:.3f} s")
                    st.caption(f"Backtracks: {s.backtracks:,}")
                    if ok:
                        st.markdown(latin_html(s.grid, sym), unsafe_allow_html=True)
                        st.caption(f"f(s) = {ls.objective(s.grid)} | katror latin valid = {ls.is_latin(s.grid)} "
                                   "(kornizë e zezë = qeli e fiksuar nga thyerja e simetrisë)")
                    if a == "iddfs" and s.iterations:
                        df = pd.DataFrame(s.iterations, columns=["Limiti", "Nyje në iteracion"])
                        st.markdown("Nyjet për çdo iteracion të IDDFS")
                        st.bar_chart(df, x="Limiti", y="Nyje në iteracion")

    with t2:
        c1, c2 = st.columns(2)
        nmax = c1.slider("n maksimal", 3, 8, 6, key="lb_n")
        tl = c2.number_input("Kufiri kohor për ekzekutim (s)", 0.2, 60.0, 2.0, key="lb_tl")
        if st.button("Nis benchmark-un", type="primary", key="lb_go"):
            rows = []
            configs = (("iddfs", "none"), ("iddfs", "row"), ("iddfs", "reduced"), ("backtracking", "none"))
            prog = st.progress(0.0)
            total = (nmax - 1) * len(configs)
            k = 0
            for n in range(2, nmax + 1):
                for a, s_ in configs:
                    ok, status, s, dt = ls.run(n, a, s_, "natural", tl, verbose=False)
                    rows.append((n, a, s_, status, s.nodes, round(dt, 4)))
                    k += 1
                    prog.progress(k / total)
            prog.empty()
            st.dataframe(pd.DataFrame(rows, columns=["n", "Algoritmi", "Simetria", "Statusi", "Nyje", "Koha (s)"]),
                         hide_index=True)

    with t3:
        n = st.number_input("n", 2, 11, 5, key="ll_n")
        st.dataframe(landscape_df(ls.landscape(n), ls.sci), hide_index=True)
        st.markdown("##### Shpërndarja ekzakte e f(s) mbi R2 ((n!)^n gjendje)")
        ns = st.select_slider("n (i vogël)", [2, 3, 4], 3, key="ll_ns")
        with st.spinner("Enumerim…"):
            df = dist_df(latin_exact(ns))
        c1, c2 = st.columns([1, 2])
        c1.dataframe(df, hide_index=True)
        c2.bar_chart(df, x="f(s)", y="Numri i gjendjeve")


# ---------------------------------------------------------------------------
# Detyra 4 - Search Trees
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def rws_tree(work, off, max_nights, forbid_nd):
    pb = rws.RotatingWorkforce(work=work, off=off, max_nights=max_nights,
                               forbidden=("ND",) if forbid_nd else ())
    root, nodes = stree.build_tree(pb, 7, "none")
    return pb, root, nodes


def page_trees() -> None:
    st.title("🌳 Detyra 4 - Search Trees")
    st.markdown("Ndërtimi i pemës së kërkimit dhe përshkimi i saj me **BFS, DFS dhe IDDFS**. "
                "Ngjyrat tregojnë statusin e çdo nyjeje; simulimi tregon rendin e vizitave hap pas hapi.")
    readme("04_search_trees")
    t1, t2, t3 = st.tabs(["🧩 8-Puzzle", "🚣 Missionaries & Cannibals", "📅 Rotating Workforce Scheduling"])

    with t1:
        c1, c2, c3 = st.columns(3)
        start = c1.text_input("Gjendja fillestare (9 shifra, 0 = bosh)", "152403786", key="ep_s")
        depth = c2.slider("Thellësia e pemës", 1, 8, 4, key="ep_d")
        dup = c3.selectbox("Eliminimi i gjendjeve të përsëritura", ["path", "graph", "none"], key="ep_dup",
                           help="path: paraardhësit në shteg; graph: kudo në pemë; none: pema e plotë")
        if sorted(start) != list("012345678"):
            st.error("Gjendja duhet të jetë një permutacion i shifrave 0-8.")
        else:
            s = tuple(int(ch) for ch in start)
            pb = ep.EightPuzzle(start=s)
            if not ep.solvable(s):
                st.warning("Kjo gjendje NUK është e zgjidhshme (numër tek inversionesh) - goal nuk do të gjendet.")
            try:
                root, nodes = stree.build_tree(pb, depth, dup, max_nodes=200_000)
            except RuntimeError as e:
                st.error(str(e))
            else:
                ts = stree.tree_stats(nodes)
                m = st.columns(4)
                m[0].metric("Nyje në pemë", f"{ts['nodes']:,}")
                m[1].metric("b mesatar", f"{ts['avg_branching']:.2f}")
                m[2].metric("Goal", len(ts["goals"]))
                m[3].metric("Pema pa eliminim ≤", f"{sum(4 ** i for i in range(depth + 1)):,}")
                st.caption(f"Landscape: 9! = {math.factorial(9):,} gjendje, nga të cilat 9!/2 = "
                           f"{math.factorial(9) // 2:,} të arritshme. Sipas statusit: {ts['by_status']}")
                search_explorer(root, pb, nodes, "ep", depth, max_render=300)

    with t2:
        c1, c2 = st.columns(2)
        dup = c1.selectbox("Eliminimi i gjendjeve të përsëritura", ["graph", "path"], key="mc_dup")
        depth = c2.slider("Thellësia maksimale", 1, 15, 11, key="mc_d")
        pb = mc.MissionariesCannibals()
        root, nodes = stree.build_tree(pb, depth, dup)
        ts = stree.tree_stats(nodes)
        st.markdown("Gjendja **(M, C, B)** = misionarët dhe kanibalët në bregun e majtë, B = 1 nëse barka është "
                    "majtas. Fillimi (3,3,1), goal (0,0,0). Nyjet e kuqe = kanibalët hanë misionarët (ilegale).")
        m = st.columns(4)
        m[0].metric("Nyje në pemë", ts["nodes"])
        m[1].metric("Ilegale", ts["by_status"].get(stree.INVALID, 0))
        m[2].metric("Të përsëritura", ts["by_status"].get(stree.REPEATED, 0))
        m[3].metric("Goal", len(ts["goals"]))
        st.caption("Landscape: 32 gjendje sintaksore, 20 legale, 16 të arritshme; pema e plotë pa eliminim "
                   f"(b ≤ 5, d = 11) ≤ {sum(5 ** i for i in range(12)):,} nyje.")
        search_explorer(root, pb, nodes, "mc", depth, max_render=400)

    with t3:
        st.markdown(
            "Orar ciklik për **3 punëtorë** (ndërrime D = ditë, N = natë, - = pushim), çdo ditë 1×D dhe 1×N. "
            "Niveli d i pemës = dita d; veprimi = kolona e ditës (permutacion i {D, N, -} për 3 rreshtat)."
        )
        c1, c2, c3, c4 = st.columns(4)
        work = c1.slider("Blloqet e punës (ditë)", 1, 7, (3, 5), key="rw_w")
        off = c2.slider("Blloqet e pushimit (ditë)", 1, 7, (1, 2), key="rw_o")
        mn = c3.slider("Max net rresht", 1, 7, 3, key="rw_n")
        fnd = c4.checkbox("Ndalo N → D", True, key="rw_f")
        with st.spinner("Ndërtimi i pemës…"):
            pb, root, nodes = rws_tree(tuple(work), tuple(off), mn, fnd)
        ts = stree.tree_stats(nodes)
        m = st.columns(5)
        m[0].metric("Nyje (me backtracking)", f"{ts['nodes']:,}")
        m[1].metric("Pa prerje Σ6^i", f"{sum(6 ** i for i in range(8)):,}")
        m[2].metric("Të prera (ilegale)", f"{ts['by_status'].get(stree.INVALID, 0):,}")
        m[3].metric("Orare valide (goal)", len(ts["goals"]))
        m[4].metric("Pa rrotullimet e ciklit", len(ts["goals"]) // pb.n)
        st.bar_chart(pd.DataFrame({"Thellësia (dita)": list(ts["by_depth"]),
                                   "Nyje": list(ts["by_depth"].values())}), x="Thellësia (dita)", y="Nyje")
        st.dataframe(search_comparison(root, 7), hide_index=True)

        dfs_order, dfs_goal, _ = stree.tree_dfs(root)
        if dfs_goal is None:
            st.warning("Me këto kufizime nuk ekziston asnjë orar valid.")
        else:
            st.markdown(f"##### Zgjidhja e parë e DFS (nyja #{dfs_goal.id}), f(s) = {pb.objective(dfs_goal.state)}")
            st.dataframe(pd.DataFrame([list(r) for r in pb.rows(dfs_goal.state)], columns=list(rws.DAYS),
                                      index=[f"Java {e + 1}" for e in range(pb.n)]))
            with st.expander(f"Të gjitha {len(ts['goals'])} oraret valide (vargu ciklik 21-ditor)"):
                st.dataframe(pd.DataFrame(
                    [(f"#{g.id}", " | ".join(pb.rows(g.state)), pb.objective(g.state)) for g in ts["goals"]],
                    columns=["Nyja", "Java 1 | Java 2 | Java 3", "f(s)"]), hide_index=True)

        st.markdown("##### Vizatimi i pemës")
        view = st.radio("Pjesa e pemës", ["Nivelet e para", "Pjesa që viziton DFS", "Nëntema e zgjidhjeve"],
                        horizontal=True, key="rw_v")
        if view == "Nivelet e para":
            k = st.slider("Deri në thellësinë", 1, 3, 2, key="rw_k")
            include, visits = (lambda n: n.depth <= k), None
        elif view == "Pjesa që viziton DFS":
            vis = set(dfs_order)
            include, visits = (lambda n: n.id in vis), dfs_order
        else:
            on_path = {n.id for g in ts["goals"] for n in g.path()}
            include, visits = (lambda n: n.id in on_path), None
        cnt = count_included(root, include)
        path_ids = frozenset(n.id for n in dfs_goal.path()) if dfs_goal and view != "Nivelet e para" else frozenset()
        legend()
        if cnt <= 600:
            st.caption(f"{cnt} nyje të vizatuara")
            st.graphviz_chart(tree_dot(root, pb, include, visits, path_ids), width="stretch")
        else:
            st.info(f"{cnt:,} nyje - shumë për t'u vizatuar; po shfaqet si tekst.")
            st.code(stree.to_text(root, pb, include)[:60_000], language=None)


# ---------------------------------------------------------------------------
# Navigimi
# ---------------------------------------------------------------------------

PAGES = {
    "🏠 Hyrje": page_home,
    "⛳ 1. Social Golfers (DFS)": page_golfers,
    "🔢 2. Sudoku (BFS)": page_sudoku,
    "🟦 3. Latin Square (IDDFS)": page_latin,
    "🌳 4. Search Trees": page_trees,
}

with st.sidebar:
    st.header("Faza 1")
    choice = st.radio("Detyra", list(PAGES), label_visibility="collapsed")
    st.divider()
    st.caption("Literatura: Russell & Norvig (AIMA) kap. 3 & 6; Michalewicz & Fogel, *How to Solve It: "
               "Modern Heuristics*; N. Musliu, sllajdet *Uninformed Search* (TU Wien).")

PAGES[choice]()
