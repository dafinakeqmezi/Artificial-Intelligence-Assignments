"""
Grafiket e raportit (results/fronts_and_stages.png):
  rreshti 1: fronti Pareto (gjeresia -> madhesia e torsos) ne tri momente te kerkimit
             + 20 pikat e dorezuara,
  rreshti 2: siperfaqja e humbur (n^2 + score) pas cdo faze - sa me e vogel, aq me mire.

    python plots.py
"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
RAMP = ["#84b9f3", "#338ced", "#0e3d7e"]          # nje ngjyre, e hapur -> e erret (rend kohor)
BAR = "#257de0"
TITLES = {"easy": "small-graph (easy)", "medium": "medium-graph (medium)", "hard": "large-graph (hard)"}
SHORT = {"0 baseline: min-degree": "0  min-degree",
         "1a greedy (fshirje nga rrenja)": "1a greedy",
         "1b hill climbing": "1b hill climbing",
         "2 GRASP": "2  GRASP",
         "3 simulated annealing": "3  simulated annealing",
         "4 algoritem evolutiv": "4  algoritem evolutiv",
         "5a neuroevolucion": "5a neuroevolucion",
         "5b neuroevolucion + kerkim lokal": "5b NE + kerkim lokal"}


def front_xy(front_t, n):
    t = np.array(front_t)
    w = np.arange(len(t))
    keep = t < n
    return w[keep], n - t[keep]


def main():
    names = [x for x in ("easy", "medium", "hard")
             if os.path.exists(os.path.join(OUT, f"{x}_stats.json"))]
    if not names:
        print("nuk ka rezultate ne results/")
        return
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                         "axes.edgecolor": GRID})
    fig, axes = plt.subplots(2, len(names), figsize=(5.2 * len(names), 8.6),
                             gridspec_kw={"height_ratios": [1.15, 1]}, squeeze=False)
    for c, name in enumerate(names):
        with open(os.path.join(OUT, f"{name}_stats.json")) as f:
            st = json.load(f)
        n, stages = st["n"], st["stages"]

        ax = axes[0][c]
        shown = [(stages[0], "min-degree (baseline)"), (stages[1], "pas greedy (1a)"),
                 (stages[-1], "fronti final (pas fazes 5)")]
        for (stg, label), col in zip(shown, RAMP):
            x, y = front_xy(stg["front_t"], n)
            ax.step(x, y, where="post", color=col, lw=2, label=label)
        pw = [p[0] for p in st["points"]]
        ps = [n - p[1] for p in st["points"]]
        ax.scatter(pw, ps, s=34, color=RAMP[2], edgecolor="white", linewidth=1.2, zorder=5,
                   label=f"pikat e frontit ne dorezim ({len(pw)})")
        ax.set_title(f"{TITLES[name]}   n = {n}", loc="left", fontsize=10.5, color=INK, pad=10)
        ax.set_xlabel("gjeresia e torsos  w")
        ax.set_ylabel("madhesia e torsos  n - t")
        ax.grid(color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        full = [int(np.flatnonzero(np.array(s["front_t"]) == 0)[0]) for s, _ in shown]
        ax.set_xlim(-0.02 * max(full), max(full) * 1.06)
        if name == "easy":
            ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1.0, 0.08), fontsize=8.5)
        elif name == "hard":
            ax.legend(frameon=False, loc="center right", bbox_to_anchor=(1.0, 0.42), fontsize=8.5)
        else:
            ax.legend(frameon=False, loc="upper left", fontsize=8.5)

        ax = axes[1][c]
        labels = [SHORT.get(s["stage"], s["stage"]) for s in stages]
        lost = [n * n + s["score"] for s in stages]
        ypos = np.arange(len(stages))[::-1]
        ax.barh(ypos, lost, color=BAR, height=0.62)
        for y, v, s in zip(ypos, lost, stages):
            ax.text(v + max(lost) * 0.015, y, f"{s['score']:,}", va="center", fontsize=8.5, color=INK)
        ax.set_yticks(ypos)
        ax.set_yticklabels(labels)
        ax.set_xlim(0, max(lost) * 1.32)
        ax.set_xlabel("siperfaqja e humbur  n² + score   (me e vogel = me mire)")
        ax.set_title("score zyrtar pas cdo faze", loc="left", fontsize=10, color=INK, pad=8)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
        ax.xaxis.set_major_locator(plt.MaxNLocator(5))
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.tick_params(axis="y", length=0)
    fig.tight_layout(h_pad=2.2, w_pad=2.0)
    path = os.path.join(OUT, "fronts_and_stages.png")
    fig.savefig(path, dpi=150, facecolor="white")
    print("u ruajt", path)


if __name__ == "__main__":
    main()
