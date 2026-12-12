"""Plot the five configurations in Figures 3 and 4 from the JCIM summary tables."""

import csv
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import PercentFormatter


OUT = Path(__file__).resolve().parents[2] / "figures" / "jcim"
LABELS = {
    "qwen3_32b": "Qwen3-32B",
    "qwen3_235b": "Qwen3-235B",
    "qwen3_max": "Qwen3-Max",
    "codex_sponge": "GPT-6.1 Sol\n(SPONGE)",
    "codex_gromacs": "GPT-6.1 Sol\n(GROMACS)",
}
JUDGES = {"openai-gpt-5.4": "GPT-5.4", "qwen3-max": "Qwen3-Max"}
LEVELS = [f"L{i}" for i in range(7)]
INK, PURPLE, TEAL = "#263A3F", "#9B6687", "#287B7B"
POSITIONS = (0, 1, 2, 3.4, 4.4)


def read(name):
    with (OUT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def heatmap(ax, columns, data, palette, limit, show_labels=True, diff=False):
    for i, config in enumerate(LABELS):
        y = i + (0.22 if i >= 3 else 0)
        if show_labels:
            label = LABELS[config].replace("\n", " ")
            ax.text(-0.13, y + 0.5, label, ha="right", va="center")
        for x, column in enumerate(columns):
            value = data[config, column]
            label = f"{value:.1f}%"
            if diff:
                label = f"{value:+.1f}" if value else "0"
            dark = abs(value) > 30 if diff else value >= 65
            ax.add_patch(plt.Rectangle((x + 0.015, y + 0.02), 0.97, 0.96,
                                       color=palette(limit(value)), linewidth=0))
            ax.text(x + 0.5, y + 0.5, label, ha="center", va="center", color="white" if dark else INK)
    ax.set(xlim=(0, len(columns)), ylim=(5.24, 0), yticks=[],
           xticks=[i + 0.5 for i in range(len(columns))], xticklabels=columns)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)


def bar_style(ax, axis="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color="#D7DFDE", linewidth=0.6)


def figure3(scores):
    fig = plt.figure(figsize=(12, 7))
    colors = LinearSegmentedColormap.from_list("success", ["#F3F6F6", "#B2D2CF", "#5D9F9B", "#205B62"])
    norm = Normalize(0, 100)
    bars = fig.add_axes([0.075, 0.114, 0.9, 0.27])
    for j, (judge, name) in enumerate(JUDGES.items()):
        ax = fig.add_axes([0.198 + j * 0.399, 0.555, 0.385, 0.35])
        ax.set_title(f"({'ab'[j]})  {name} judge", loc="left", weight="bold", pad=8)
        rates = {(c, l): float(scores[c, judge, l]["hybrid_pct"]) for c in LABELS for l in LEVELS}
        heatmap(ax, LEVELS, rates, colors, norm, show_labels=j == 0)
        if j == 0:
            for y, title in [(1.5, "SPONGE Agent"), (4.22, "Codex")]:
                ax.text(-3.1, y, title, rotation=90, weight="bold", ha="center", va="center")
        for i, (config, x) in enumerate(zip(LABELS, POSITIONS)):
            row = scores[config, judge, "All"]
            p, lo, hi = [float(row[key]) for key in ("hybrid_pct", "wilson_low_pct", "wilson_high_pct")]
            x += (-0.185, 0.185)[j]
            bars.bar(x, p, 0.335, color=(PURPLE, TEAL)[j], label=f"{name} judge" if i == 0 else None)
            bars.errorbar(x, p, yerr=[[p - lo], [hi - p]], fmt="none", color=INK, capsize=2, lw=0.8)
            bars.text(x, hi + 2, f"{p:.1f}%", ha="center")
    key = fig.add_axes([0.55, 0.475, 0.21, 0.014])
    fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=colors), cax=key, orientation="horizontal",
                 ticks=[0, 50, 100]).outline.set_visible(False)
    fig.text(0.54, 0.482, "Success rate (%)", ha="right", va="center")
    bars.set(xticks=POSITIONS, xticklabels=list(LABELS.values()), ylim=(0, 106), ylabel="Overall success rate")
    bars.set_title("(c)  Overall success rates across 96 tasks", loc="left", weight="bold", pad=8)
    bars.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    bars.axvline(2.7, color="#BBC5C7", lw=0.8)
    bars.legend(loc="lower right", bbox_to_anchor=(1, 1.013), ncol=2, frameon=False)
    bar_style(bars)
    fig.text(0.335, 0.02, "SPONGE Agent", ha="center", weight="bold")
    fig.text(0.801, 0.02, "Codex", ha="center", weight="bold")
    fig.savefig(OUT / "figure3.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def figure4(scores):
    fig = plt.figure(figsize=(13, 8.7))
    metrics = [("hybrid", "Hybrid", "#59656A"), ("judge_only", "Judge only", "#C39852"),
               ("checker_only", "Checker only", "#7399AD")]
    for j, (judge, name) in enumerate(JUDGES.items()):
        ax = fig.add_axes([0.065 + j * 0.5, 0.596, 0.415, 0.278])
        ax.set_title(f"({'ab'[j]})  {name} evaluation ablation", loc="left", weight="bold", pad=26)
        for i, (key, label, color) in enumerate(metrics):
            rates = [float(scores[c, judge, "All"][key + "_pct"]) for c in LABELS]
            xs = [x + (i - 1) * 0.26 for x in POSITIONS]
            rects = ax.bar(xs, rates, 0.25, color=color, label=label)
            ax.bar_label(rects, fmt="%.0f%%", padding=2, fontsize=7.5)
        ax.legend(loc="lower right", bbox_to_anchor=(1, 1.01), frameon=False, ncol=3)
        ax.set(ylim=(0, 105), xticks=POSITIONS, xticklabels=list(LABELS.values()), ylabel="Pass rate")
        ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        bar_style(ax)
    fig.text(0.012, 0.47, "(c)  Difference between judge pass rates", weight="bold", fontsize=11)
    fig.text(0.012, 0.44, "Qwen3-Max minus GPT-5.4 (percentage points)")
    delta = {(r["configuration"], r["level"]): float(r["qwen_minus_gpt_pp"])
             for r in read("judge_differences.csv")}
    palette = LinearSegmentedColormap.from_list("change", [PURPLE, "#F4F6F6", TEAL])
    norm = Normalize(-40, 40)
    ax = fig.add_axes([0.155, 0.123, 0.33, 0.277])
    heatmap(ax, LEVELS + ["All"], delta, palette, norm, diff=True)
    ax.axvline(7, color="#869A9B", lw=0.9)
    key = fig.add_axes([0.235, 0.065, 0.17, 0.012])
    fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=palette), cax=key, orientation="horizontal",
                 ticks=[-40, 0, 40]).outline.set_visible(False)
    fig.text(0.515, 0.47, "(d)  Primary failure reasons by configuration", weight="bold", fontsize=11)
    ax = fig.add_axes([0.75, 0.07, 0.225, 0.328])
    rows = read("failure_counts.csv")
    for dy, config, label, color in [(-0.18, "qwen3_max", "SPONGE Agent", "#59656A"),
                                     (0.18, "codex_sponge", "Codex + SPONGE", TEAL)]:
        counts = [int(r[config]) for r in rows]
        rects = ax.barh([y + dy for y in range(len(rows))], counts, 0.31, color=color,
                        label=f"{label} ({sum(counts)})")
        ax.bar_label(rects, labels=[str(v) if v else "" for v in counts], padding=3, fontsize=8)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.51, 0.46),
               ncol=2, frameon=False)
    ax.set(yticks=range(len(rows)), yticklabels=[textwrap.fill(r["primary_reason"], 30) for r in rows],
           xlim=(0, 11), ylim=(len(rows) - 0.5, -0.5), xlabel="Number of unsuccessful tasks")
    ax.tick_params(axis="y", length=0, labelsize=8.3)
    bar_style(ax, "x")
    fig.savefig(OUT / "figure4.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    plt.rcParams.update({"font.family": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 9,
                         "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": INK,
                         "xtick.color": INK, "ytick.color": INK})
    data = {(r["configuration"], r["judge"], r["level"]): r for r in read("success_rates.csv")}
    figure3(data)
    figure4(data)
