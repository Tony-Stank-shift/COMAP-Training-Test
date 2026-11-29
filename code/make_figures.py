"""Generate the three figures of the paper from the actual result artefacts.

Writes PDF into paper/figs/. Run:  python code/make_figures.py
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = os.path.join("paper", "figs")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9,
    "axes.linewidth": 0.6,
    "pdf.fonttype": 42,
})


# ---------------------------------------------------------------- Figure 1
def fig_pipeline():
    fig, ax = plt.subplots(figsize=(6.2, 1.9))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3)
    ax.axis("off")

    boxes = [
        (0.2, "Morning layer", "Criterion 1\n30 codewords\nof a Latin square", "#dbe9f6"),
        (3.5, "In-house layer", "Criterion 2\ndecomposition of\n$K_9$ minus a 3-matching", "#e6f0dc"),
        (6.8, "Afternoon layer", "Criterion 3\nSingleton obstruction\n+ residual assignment", "#fbe6d6"),
    ]
    for x, title, body, color in boxes:
        ax.add_patch(FancyBboxPatch((x, 0.75), 2.9, 1.75,
                                    boxstyle="round,pad=0.06,rounding_size=0.12",
                                    linewidth=0.8, edgecolor="#333333", facecolor=color))
        ax.text(x + 1.45, 2.22, title, ha="center", va="center",
                fontsize=9.5, fontweight="bold")
        ax.text(x + 1.45, 1.42, body, ha="center", va="center", fontsize=7.6,
                linespacing=1.35)

    for x in (3.12, 6.42):
        ax.add_patch(FancyArrowPatch((x, 1.62), (x + 0.36, 1.62),
                                     arrowstyle="-|>", mutation_scale=11,
                                     linewidth=0.9, color="#333333"))

    ax.text(5.0, 0.32,
            r"pools:  $S_{IH}=33$,  $S_{EE}=232+t$,  $S_{X}=267-t$"
            r"   $\Rightarrow$   $790 \leq \Sigma M^2 \leq 846$",
            ha="center", va="center", fontsize=8.2)
    fig.tight_layout(pad=0.1)
    fig.savefig(os.path.join(OUT, "fig1_pipeline.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT, "fig1_pipeline.png"), bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("wrote fig1_pipeline.pdf")


# ---------------------------------------------------------------- Figure 2
def fig_sweep():
    with open(os.path.join("results", "skeleton_sweep.json"), encoding="utf-8") as f:
        data = json.load(f)

    # 兼容几种可能的字段名
    vals = None
    for key in ("values", "best", "sum_sq", "results"):
        if isinstance(data, dict) and key in data:
            raw = data[key]
            if isinstance(raw, list):
                vals = [v if isinstance(v, (int, float)) else
                        (v.get("sum_sq") or v.get("best_sum_sq") or v.get("best"))
                        for v in raw]
                break
    if vals is None and isinstance(data, list):
        vals = [v if isinstance(v, (int, float)) else
                (v.get("sum_sq") or v.get("best_sum_sq") or v.get("best"))
                for v in data]
    vals = [v for v in vals if isinstance(v, (int, float))]
    vals.sort()
    print(f"  sweep: {len(vals)} values, min {min(vals)}, max {max(vals)}")

    fig, ax = plt.subplots(figsize=(6.2, 2.5))
    xs = range(1, len(vals) + 1)
    ax.scatter(list(xs), vals, s=26, zorder=3, color="#2c6fbb",
               edgecolor="white", linewidth=0.6)

    ax.axhline(790, color="#c0392b", linewidth=1.1, linestyle="--", zorder=2)
    ax.axhline(846, color="#27ae60", linewidth=1.1, linestyle=":", zorder=2)
    ax.text(len(vals) + 0.4, 790, "proved bound 790", va="center",
            fontsize=7.6, color="#c0392b")
    ax.text(len(vals) + 0.4, 846, "best found 846", va="center",
            fontsize=7.6, color="#27ae60")

    ax.set_xlabel("skeleton (sorted by best $\\Sigma M^2$ attained)")
    ax.set_ylabel("best $\\Sigma M^2$")
    ax.set_xlim(0, len(vals) + 5.5)
    ax.set_ylim(770, 870)
    ax.grid(axis="y", linewidth=0.4, alpha=0.45)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT, "fig2_sweep.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT, "fig2_sweep.png"), bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("wrote fig2_sweep.pdf")


# ---------------------------------------------------------------- Figure 3
def fig_gap():
    with open(os.path.join("results", "refined_best.json"), encoding="utf-8") as f:
        d = json.load(f)
    M = d.get("M") or d.get("multiplicities") or {}
    pools = d.get("pools") or {}

    # 从多重表重算三池 excess，避免信任任何手抄数字
    def key(a, b):
        return f"{min(a,b)},{max(a,b)}"

    excess = {"in-house": 0, "cross": 0, "external": 0}
    counts = {"in-house": {}, "cross": {}, "external": {}}
    for k, v in M.items():
        a, b = (int(t) for t in k.split(","))
        if a <= 9 and b <= 9:
            p = "in-house"
        elif a > 9 and b > 9:
            p = "external"
        else:
            p = "cross"
        excess[p] += v * (v - 1)
        counts[p][v] = counts[p].get(v, 0) + 1
    print("  excess:", excess, "total", sum(excess.values()))

    labels = ["in-house\n(36 pairs)", "cross\n(180 pairs)", "external\n(190 pairs)"]
    keys = ["in-house", "cross", "external"]
    vals = [excess[k] for k in keys]

    # 理想份额：按 790 的形态分配到各池
    ideal = {"in-house": 0, "cross": 174, "external": 84}
    ideals = [ideal[k] for k in keys]

    fig, ax = plt.subplots(figsize=(6.2, 2.5))
    xpos = range(len(labels))
    w = 0.36
    b1 = ax.bar([x - w / 2 for x in xpos], ideals, w, label="ideal shape (total 258)",
                color="#bdc3c7", edgecolor="#7f8c8d", linewidth=0.6)
    b2 = ax.bar([x + w / 2 for x in xpos], vals, w, label="our schedule (total 314)",
                color="#2c6fbb", edgecolor="#1b4f88", linewidth=0.6)
    for bars in (b1, b2):
        for r in bars:
            h = r.get_height()
            ax.text(r.get_x() + r.get_width() / 2, h + 4, f"{int(h)}",
                    ha="center", va="bottom", fontsize=7.6)
    ax.set_xticks(list(xpos))
    ax.set_xticklabels(labels)
    ax.set_ylabel("excess  $\\sum_p m_p(m_p-1)$")
    ax.set_ylim(0, max(max(vals), max(ideals)) * 1.32)
    ax.legend(frameon=False, fontsize=7.6, loc="upper left")
    ax.grid(axis="y", linewidth=0.4, alpha=0.45)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT, "fig3_gap.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT, "fig3_gap.png"), bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("wrote fig3_gap.pdf")


if __name__ == "__main__":
    fig_pipeline()
    fig_sweep()
    fig_gap()
