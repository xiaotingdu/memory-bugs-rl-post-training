"""Draw the four data figures of the paper from data/labels.csv.

figures/fig_root_bars.pdf      Figure 4, root causes by framework
figures/fig_symptoms.pdf       Figure 5, symptoms by framework
figures/fig_stage_stacked.pdf  Figure 6, stages by framework
figures/fig_root_pattern.pdf   Figure 7, root causes by bug pattern

The colors differ from the gray scale of the paper; the counts are the same.
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
INK, MUTED = "#0b0b0b", "#52514e"
TW = 5.4  # text width of the acmsmall template, in inches
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 7,
                     "axes.edgecolor": MUTED, "axes.linewidth": 0.5, "xtick.color": MUTED, "ytick.color": MUTED,
                     "xtick.major.width": 0.5, "ytick.major.width": 0.5, "axes.labelcolor": INK,
                     "pdf.fonttype": 42})

FRAMEWORKS = ["veRL", "NeMo-RL", "TRL"]
FW_FILL = ["#6e6e6e", "#a8a8a8", "#dcdcdc"]
FW_HATCH = ["", "////", "...."]
ROOT_CAUSES = ["Incorrect algorithm implementation", "API misuse", "Misconfiguration", "Dependency defect",
               "Environment incompatibility", "API incompatibility", "Type issue", "Concurrency issue", "Other", "Unknown"]
SYMPTOMS = ["Out of memory", "High memory usage", "Memory retained after use", "Ineffective mitigation", "Limited functionality",
            "Memory leak", "Memory spike", "Interrupted run", "Workload-dependent growth", "Other", "Unknown"]
STAGES = ["Initialization", "Generation", "Training", "Handoff", "Checkpointing", "Tests", "Other", "Unknown"]
STAGE_FILL = ["#f9c89b", "#a8dba8", "#c9b8e0", "#fbf3a0", "#b5cdf2", "#e6a8cf", "#e8e8e8", "#ffffff"]
STAGE_HATCH = ["", "////", "\\\\\\\\", "xxxx", "....", "++++", "", "----"]


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("wrote", name)


def fig_root_bars(bugs):
    fig, ax = plt.subplots(figsize=(TW, 3.3))
    h = 0.27
    for j, f in enumerate(FRAMEWORKS):
        rs = [r for r in bugs if r["framework"] == f]
        for i, k in enumerate(ROOT_CAUSES):
            n = sum(r["root_cause"] == k for r in rs)
            w = 100 * n / len(rs)
            y = i + (j - 1) * h
            ax.barh(y, w, height=h, color=FW_FILL[j], hatch=FW_HATCH[j], edgecolor=INK, linewidth=0.4)
            ax.text(w + 0.6, y, f"{n} ({w:.1f}%)" if n else "0", va="center", fontsize=5.4)
    ax.set_yticks(range(len(ROOT_CAUSES)), ROOT_CAUSES, fontsize=6.3)
    ax.set_ylim(len(ROOT_CAUSES) - 0.5, -0.6)
    ax.set_xlim(0, 70)
    ax.set_xticks([0, 20, 40, 60], ["0%", "20%", "40%", "60%"])
    ax.tick_params(axis="x", labelsize=6)
    ax.set_xlabel("Share of the memory bugs of the framework", fontsize=6.3)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    handles = [Rectangle((0, 0), 1, 1, facecolor=FW_FILL[j], hatch=FW_HATCH[j], edgecolor=INK, linewidth=0.5)
               for j in range(3)]
    ax.legend(handles, [f"{f} ({sum(r['framework'] == f for r in bugs)})" for f in FRAMEWORKS], loc="lower center",
              bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False, fontsize=6.5, handlelength=1.6, columnspacing=1.5)
    save(fig, "fig_root_bars.pdf")


def fig_symptoms(bugs):
    fig, ax = plt.subplots(figsize=(TW, 2.3))
    for i, k in enumerate(SYMPTOMS):
        left = 0
        for j, f in enumerate(FRAMEWORKS):
            n = sum(k in r["symptoms"].split("; ") for r in bugs if r["framework"] == f)
            if n:
                ax.barh(i, n, left=left, height=0.6, color=FW_FILL[j], hatch=FW_HATCH[j], edgecolor=INK,
                        linewidth=0.5)
            left += n
        ax.text(left + 0.8, i, f"{left} ({100 * left / len(bugs):.1f}%)", va="center", fontsize=6)
    ax.set_yticks(range(len(SYMPTOMS)), SYMPTOMS, fontsize=6.3)
    ax.set_ylim(len(SYMPTOMS) - 0.4, -0.6)
    ax.set_xlim(0, 90)
    ax.set_xticks([0, 25, 50, 75])
    ax.tick_params(axis="x", labelsize=6)
    ax.set_xlabel("Number of memory bugs", fontsize=6.3)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    handles = [Rectangle((0, 0), 1, 1, facecolor=FW_FILL[j], hatch=FW_HATCH[j], edgecolor=INK, linewidth=0.5)
               for j in range(3)]
    ax.legend(handles, FRAMEWORKS, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False,
              fontsize=6.5, handlelength=1.6, columnspacing=1.5)
    save(fig, "fig_symptoms.pdf")


def fig_stage_stacked(bugs):
    groups = [(f, [r for r in bugs if r["framework"] == f]) for f in FRAMEWORKS] + [("All", bugs)]
    fig, ax = plt.subplots(figsize=(TW, 1.4))
    for i, (_, rs) in enumerate(groups):
        left, prev_end = 0, -100.0
        for j, s in enumerate(STAGES):
            k = sum(r["stage"] == s for r in rs)
            w = 100 * k / len(rs)
            if k:
                ax.barh(i, w, left=left, height=0.5, color=STAGE_FILL[j], hatch=STAGE_HATCH[j], edgecolor=INK, linewidth=0.5)
                label = f"{k} ({w:.1f}%)"
                half = 0.35 * len(label)  # estimated half width of the label, in percent of the axis
                x = max(left + w / 2, prev_end + 0.8 + half, half)  # nudge right only to avoid an overlap or the axis
                ax.text(x, i - 0.29, label, ha="center", va="bottom", fontsize=4.6)
                prev_end = x + half
            left += w
    ax.set_yticks(range(len(groups)), [n for n, _ in groups])
    ax.set_ylim(len(groups) - 0.5, -0.85)
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    for s in ("top", "right", "bottom"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    handles = [Rectangle((0, 0), 1, 1, facecolor=STAGE_FILL[j], hatch=STAGE_HATCH[j], edgecolor=INK, linewidth=0.5)
               for j in range(len(STAGES))]
    ax.legend(handles, ["Transition" if s == "Handoff" else s for s in STAGES], loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=8,
              frameon=False, fontsize=6.5, handlelength=1.6, columnspacing=0.8)
    save(fig, "fig_stage_stacked.pdf")


PATTERNS = ["Untimely release", "Unnecessary allocation", "Oversized allocation", "Disabled memory saving"]
HEAT_ROOTS = ["API misuse", "Incorrect algorithm implementation", "Misconfiguration", "Environment incompatibility",
              "API incompatibility", "Type issue", "Concurrency issue", "Dependency defect", "Unknown"]


def fig_root_pattern(bugs):
    cols = PATTERNS + ["Other or unknown"]
    pat = lambda r: r["fault_pattern"] if r["fault_pattern"] in PATTERNS else "Other or unknown"
    m = [[sum(r["root_cause"] == c and pat(r) == p for r in bugs) for p in cols] for c in HEAT_ROOTS]
    assert sum(map(sum, m)) == len(bugs)
    cmap = LinearSegmentedColormap.from_list("heat", ["#FFFFFF", "#7EBAB4", "#265873"])
    fig, ax = plt.subplots(figsize=(TW, 2.6))
    ax.pcolormesh([x - .5 for x in range(len(cols) + 1)], [y - .5 for y in range(len(HEAT_ROOTS) + 1)], m, cmap=cmap,
                  vmin=0, vmax=max(map(max, m)), edgecolors="white", linewidth=1.2)
    ax.set_xlim(-.5, len(cols) - .5)
    ax.set_ylim(len(HEAT_ROOTS) - .5, -.5)
    for i, row in enumerate(m):
        for j, n in enumerate(row):
            ax.text(j, i, str(n), ha="center", va="center", fontsize=7, color="white" if n >= 9 else INK)
    tot = [sum(row[j] for row in m) for j in range(len(cols))]
    ax.set_xticks(range(len(cols)), [p.replace(" ", "\n", 1) + f" ({t})" for p, t in zip(cols, tot)])
    ax.set_yticks(range(len(HEAT_ROOTS)), [f"{c} ({sum(row)})" for c, row in zip(HEAT_ROOTS, m)])
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    save(fig, "fig_root_pattern.pdf")


def main():
    with (ROOT / "data" / "labels.csv").open(encoding="utf-8-sig", newline="") as f:
        bugs = list(csv.DictReader(f))
    assert len(bugs) == 91
    fig_root_bars(bugs)
    fig_symptoms(bugs)
    fig_stage_stacked(bugs)
    fig_root_pattern(bugs)


if __name__ == "__main__":
    main()
