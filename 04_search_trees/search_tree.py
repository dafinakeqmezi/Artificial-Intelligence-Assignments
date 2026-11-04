"""
Moduli i përbashkët për ndërtimin, kërkimin dhe vizatimin e pemëve të kërkimit.

  * Problem       - ndërfaqja (initial state, successors, goal test, label)
  * build_tree    - ndërton pemën e kërkimit (zgjerim nivel pas niveli)
  * tree_bfs / tree_dfs / tree_iddfs - përshkojnë pemën dhe kthejnë rendin e vizitave
  * to_text / to_dot / render_png    - eksportet (ASCII, Graphviz DOT, PNG me matplotlib)
"""

from __future__ import annotations

import sys
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Hashable, Iterable

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Statuset e nyjeve në pemë
EXPANDED = "expanded"    # nyje e zgjeruar (ka fëmijë)
GOAL = "goal"            # gjendje përfundimtare (goal test = true)
INVALID = "invalid"      # gjendje ilegale (shkel një constraint) -> nuk zgjerohet
REPEATED = "repeated"    # gjendje e përsëritur -> nuk zgjerohet
DEAD = "dead"            # gjendje legale pa asnjë pasardhës të vlefshëm
FRONTIER = "frontier"    # nuk u zgjerua sepse arriti kufirin e thellësisë së vizatimit

STATUS_TEXT = {
    EXPANDED: "e zgjeruar", GOAL: "GOAL", INVALID: "ilegale", REPEATED: "e përsëritur",
    DEAD: "rrugë pa dalje", FRONTIER: "e pazgjeruar (kufiri i thellësisë)",
}


class Problem:
    """Formulimi i problemit sipas AIMA (Kap. 3.1)."""

    name = "problem"

    def initial_state(self) -> Hashable:
        raise NotImplementedError

    def successors(self, state) -> Iterable[tuple[str, Hashable, bool]]:
        """Kthen (veprimi, gjendja e re, a është e vlefshme)."""
        raise NotImplementedError

    def goal_test(self, state) -> bool:
        raise NotImplementedError

    def label(self, state) -> str:
        return str(state)


@dataclass(eq=False)
class Node:
    id: int
    state: Hashable
    parent: "Node | None"
    action: str | None
    depth: int
    status: str = FRONTIER
    children: list["Node"] = field(default_factory=list)

    def path(self) -> list["Node"]:
        node, out = self, []
        while node is not None:
            out.append(node)
            node = node.parent
        return out[::-1]


# ---------------------------------------------------------------------------
# Ndërtimi i pemës
# ---------------------------------------------------------------------------

def build_tree(problem: Problem, max_depth: int, dup_check: str = "path",
               max_nodes: int = 2_000_000) -> tuple[Node, list[Node]]:
    """Ndërton pemën e kërkimit deri në thellësinë max_depth.

    dup_check:
        "none"  - asnjë eliminim (pema e plotë, me cikle të mundshme)
        "path"  - eliminohen gjendjet që përsëriten në shtegun nga rrënja (ancestors)
        "graph" - eliminohen gjendjet e para më herët kudo në pemë (graph search)
    Nyjet numërohen në rendin e gjenerimit (breadth-first).
    """
    root = Node(0, problem.initial_state(), None, None, 0)
    nodes = [root]
    seen = {root.state}
    queue = deque([root])
    if problem.goal_test(root.state):
        root.status = GOAL
        return root, nodes

    while queue:
        node = queue.popleft()
        if node.depth >= max_depth:
            node.status = FRONTIER
            continue
        ancestors = {n.state for n in node.path()} if dup_check == "path" else set()
        valid_children = 0
        for action, child_state, valid in problem.successors(node.state):
            if len(nodes) >= max_nodes:
                raise RuntimeError("Pema është shumë e madhe (max_nodes)")
            child = Node(len(nodes), child_state, node, action, node.depth + 1)
            nodes.append(child)
            node.children.append(child)
            if not valid:
                child.status = INVALID
                continue
            if (dup_check == "path" and child_state in ancestors) or \
               (dup_check == "graph" and child_state in seen):
                child.status = REPEATED
                continue
            seen.add(child_state)
            valid_children += 1
            if problem.goal_test(child_state):
                child.status = GOAL
            else:
                queue.append(child)
        node.status = EXPANDED if valid_children else DEAD
    return root, nodes


def tree_stats(nodes: list[Node]) -> dict:
    by_depth: dict[int, int] = {}
    by_status: dict[str, int] = {}
    for n in nodes:
        by_depth[n.depth] = by_depth.get(n.depth, 0) + 1
        by_status[n.status] = by_status.get(n.status, 0) + 1
    expanded = [n for n in nodes if n.children]
    b = sum(len(n.children) for n in expanded) / len(expanded) if expanded else 0
    return {"nodes": len(nodes), "by_depth": by_depth, "by_status": by_status,
            "avg_branching": b, "goals": [n for n in nodes if n.status == GOAL]}


# ---------------------------------------------------------------------------
# Kërkimet e painformuara mbi pemën e ndërtuar
# (goal test kryhet kur nyja vizitohet, d.m.th. kur hiqet nga frontier)
# ---------------------------------------------------------------------------

def tree_bfs(root: Node) -> tuple[list[int], Node | None, int]:
    frontier, order, max_mem = deque([root]), [], 1
    while frontier:
        node = frontier.popleft()                      # FIFO
        order.append(node.id)
        if node.status == GOAL:
            return order, node, max_mem
        if node.status == EXPANDED:
            frontier.extend(node.children)
        max_mem = max(max_mem, len(frontier))
    return order, None, max_mem


def tree_dfs(root: Node, limit: int | None = None) -> tuple[list[int], Node | None, int]:
    frontier, order, max_mem = [root], [], 1
    while frontier:
        node = frontier.pop()                          # LIFO
        order.append(node.id)
        if node.status == GOAL:
            return order, node, max_mem
        if node.status == EXPANDED and (limit is None or node.depth < limit):
            frontier.extend(reversed(node.children))   # fëmija i parë vizitohet i pari
        max_mem = max(max_mem, len(frontier))
    return order, None, max_mem


def tree_iddfs(root: Node, max_limit: int) -> tuple[list[tuple[int, list[int]]], Node | None]:
    iterations = []
    for limit in range(max_limit + 1):
        order, goal, _ = tree_dfs(root, limit)
        iterations.append((limit, order))
        if goal is not None:
            return iterations, goal
    return iterations, None


def report_searches(root: Node, max_limit: int, show_order: bool = True) -> str:
    lines = []
    order, goal, mem = tree_bfs(root)
    lines.append(f"BFS  : vizitohen {len(order)} nyje, max frontier = {mem}"
                 + (f", goal = #{goal.id} në thellësinë {goal.depth}" if goal else ", pa goal"))
    if show_order:
        lines.append("       rendi: " + " ".join(f"#{i}" for i in order))
    order, goal, mem = tree_dfs(root)
    lines.append(f"DFS  : vizitohen {len(order)} nyje, max frontier = {mem}"
                 + (f", goal = #{goal.id} në thellësinë {goal.depth}" if goal else ", pa goal"))
    if show_order:
        lines.append("       rendi: " + " ".join(f"#{i}" for i in order))
    its, goal = tree_iddfs(root, max_limit)
    total = sum(len(o) for _, o in its)
    lines.append(f"IDDFS: {len(its)} iteracione, gjithsej {total} vizita"
                 + (f", goal = #{goal.id} në thellësinë {goal.depth}" if goal else ", pa goal"))
    if show_order:
        for limit, o in its:
            lines.append(f"       limit={limit}: " + " ".join(f"#{i}" for i in o))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Eksportet
# ---------------------------------------------------------------------------

def to_text(root: Node, problem: Problem, include: Callable[[Node], bool] | None = None) -> str:
    out = []

    def one_line(n: Node) -> str:
        lab = problem.label(n.state).replace("\n", " / ")
        act = f"[{n.action}] → " if n.action else ""
        tag = "" if n.status == EXPANDED else f"  [{STATUS_TEXT[n.status]}]"
        return f"{act}#{n.id} {lab}{tag}"

    def rec(n: Node, prefix: str, last: bool, is_root: bool):
        out.append(one_line(n) if is_root else prefix + ("└── " if last else "├── ") + one_line(n))
        kids = [c for c in n.children if include is None or include(c)]
        for k, c in enumerate(kids):
            rec(c, "" if is_root else prefix + ("    " if last else "│   "), k == len(kids) - 1, False)

    rec(root, "", True, True)
    return "\n".join(out)


def to_dot(root: Node, problem: Problem, include: Callable[[Node], bool] | None = None) -> str:
    colors = {EXPANDED: "#dbeafe", GOAL: "#bbf7d0", INVALID: "#fecaca", REPEATED: "#e5e7eb",
              DEAD: "#fde68a", FRONTIER: "#ffffff"}
    out = ["digraph SearchTree {", '  node [shape=box, style="rounded,filled", fontname="Courier"];']
    stack = [root]
    while stack:
        n = stack.pop()
        lab = f"#{n.id}\\n" + problem.label(n.state).replace("\n", "\\n")
        out.append(f'  n{n.id} [label="{lab}", fillcolor="{colors[n.status]}"];')
        for c in n.children:
            if include is None or include(c):
                out.append(f'  n{n.id} -> n{c.id} [label="{c.action}"];')
                stack.append(c)
    out.append("}")
    return "\n".join(out)


def render_png(root: Node, problem: Problem, path: Path, title: str,
               include: Callable[[Node], bool] | None = None, box_w: float = 1.0,
               box_h: float = 1.0, font: float = 9.0) -> bool:
    """Vizaton pemën me matplotlib (layout: gjethet në rend, prindi në mes)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch, Patch
    except ImportError:
        return False

    kids = {}
    stack = [root]
    while stack:
        n = stack.pop()
        kids[n.id] = [c for c in n.children if include is None or include(c)]
        stack.extend(kids[n.id])

    pos: dict[int, tuple[float, float]] = {}
    nxt = [0.0]

    def layout(n: Node):
        if not kids[n.id]:
            pos[n.id] = (nxt[0], -n.depth)
            nxt[0] += 1
            return
        for c in kids[n.id]:
            layout(c)
        xs = [pos[c.id][0] for c in kids[n.id]]
        pos[n.id] = ((xs[0] + xs[-1]) / 2, -n.depth)

    layout(root)
    n_leaves = max(1, int(nxt[0]))
    depth = max(-y for _, y in pos.values())

    labels = {n.id: f"#{n.id}" + chr(10) + problem.label(n.state) for n in _iter(root, kids)}
    max_chars = max(len(line) for lab in labels.values() for line in lab.splitlines())
    max_lines = max(lab.count(chr(10)) + 1 for lab in labels.values())
    text_w_in = max_chars * font * 0.62 / 72 + 0.12       # gjerësia e kutisë (inch)
    text_h_in = max_lines * font * 1.25 / 72 + 0.10       # lartësia e kutisë (inch)
    x_unit = max(box_w, text_w_in + 0.18)                 # inch për një njësi x
    y_unit = text_h_in * 2.3 * box_h + 0.35               # inch për një nivel
    fig_w = max(8.0, n_leaves * x_unit + 0.6)
    fig_h = (depth + 1) * y_unit + 1.0
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    bw = text_w_in / x_unit
    bh = text_h_in / y_unit

    colors = {EXPANDED: "#dbeafe", GOAL: "#86efac", INVALID: "#fca5a5", REPEATED: "#d1d5db",
              DEAD: "#fde68a", FRONTIER: "#ffffff"}

    def draw(n: Node):
        x, y = pos[n.id]
        for c in kids[n.id]:
            cx, cy = pos[c.id]
            x0, y0, x1, y1 = x, y - bh / 2, cx, cy + bh / 2
            ax.plot([x0, x1], [y0, y1], color="#6b7280", lw=0.8, zorder=1)
            t = 0.72                                       # etiketa afër fëmijës
            ax.text(x0 + t * (x1 - x0), y0 + t * (y1 - y0), c.action, fontsize=font - 1,
                    ha="center", va="center", color="#1e3a8a", zorder=3,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))
            draw(c)
        style = dict(boxstyle="round,pad=0.02,rounding_size=0.04",
                     fc=colors[n.status], ec="#374151", lw=0.8)
        if n.status == FRONTIER:
            style["linestyle"] = "--"
        ax.add_patch(FancyBboxPatch((x - bw / 2, y - bh / 2), bw, bh, zorder=2, **style))
        ax.text(x, y, labels[n.id], ha="center", va="center", family="monospace",
                fontsize=font, zorder=4, linespacing=1.15)

    draw(root)
    ax.set_xlim(-0.6, n_leaves - 0.4)
    ax.set_ylim(-depth - 0.5, 0.75)
    ax.axis("off")
    legend = [Patch(fc=colors[s], ec="#374151", label=STATUS_TEXT[s])
              for s in (EXPANDED, GOAL, INVALID, REPEATED, DEAD, FRONTIER)]
    ax.legend(handles=legend, loc="upper left", fontsize=9, frameon=False, ncol=3)
    ax.set_title(title, fontsize=14)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


def _iter(root: Node, kids: dict[int, list[Node]]):
    stack = [root]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(kids[n.id])


def write_outputs(root: Node, problem: Problem, out_dir: Path, stem: str, title: str,
                  include: Callable[[Node], bool] | None = None, png: bool = True,
                  **render_kw) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    p = out_dir / f"{stem}.txt"
    p.write_text(to_text(root, problem, include), encoding="utf-8")
    files.append(p)
    p = out_dir / f"{stem}.dot"
    p.write_text(to_dot(root, problem, include), encoding="utf-8")
    files.append(p)
    p = out_dir / f"{stem}.png"
    if png and render_png(root, problem, p, title, include, **render_kw):
        files.append(p)
    return files
