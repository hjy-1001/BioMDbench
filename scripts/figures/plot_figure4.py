import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from figure_common import (  # noqa: E402
    FAILURE_LABELS,
    LEVELS,
    OUT_DIR,
    build_figure4_ablation_rows,
    failure_counts,
    merged_stats,
    mtick,
    np,
    plt,
    save_panel,
    setup_plot_style,
    style_axes,
    write_figure4_data,
)


JUDGE_COLORS = {"openai-gpt-5.4": "#CC79A7", "qwen3-max": "#56B4E9"}
JUDGE_MARKERS = {"openai-gpt-5.4": "D", "qwen3-max": "o"}
JUDGE_LABELS = {"openai-gpt-5.4": "GPT-5.4 judge", "qwen3-max": "Qwen3-Max judge"}


def plot_ablation_panel(ax, rows, judge, title):
    judge_rows = [row for row in rows if row["judge"] == judge]
    models = [row["agent_llm"] for row in judge_rows]
    x = np.arange(len(judge_rows))
    width = 0.24
    metrics = [
        ("hybrid_rate_percent", "Hybrid", "#4D4D4D"),
        ("judge_only_rate_percent", "Judge only", "#E69F00"),
        ("checker_only_rate_percent", "Checker only", "#009E73"),
    ]

    for idx, (key, label, color) in enumerate(metrics):
        values = [float(row[key]) for row in judge_rows]
        bars = ax.bar(
            x + (idx - 1) * width,
            values,
            width=width,
            color=color,
            edgecolor="black",
            linewidth=0.5,
            label=label,
        )
        for bar, value in zip(bars, values):
            if value >= 8:
                ax.text(bar.get_x() + bar.get_width() / 2, value + 1.6, f"{value:.0f}", ha="center", va="bottom", fontsize=5.4)

    ax.set_xticks(x)
    ax.set_xticklabels(models)
    ax.set_ylim(0, 96)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(100))
    ax.set_ylabel("Pass rate")
    ax.set_title(title, loc="left", fontsize=7.2, fontweight="bold", pad=3)
    style_axes(ax)


def plot_judge_panel(ax, stats):
    x = np.arange(len(LEVELS))
    for judge in ["openai-gpt-5.4", "qwen3-max"]:
        values = stats[judge]["SPONGE"]["levels"]
        rates = [values[level]["rate"] for level in LEVELS]
        ax.plot(
            x,
            rates,
            color=JUDGE_COLORS[judge],
            marker=JUDGE_MARKERS[judge],
            linewidth=0.95,
            markersize=3.8,
            label=JUDGE_LABELS[judge],
        )

    qwen = stats["qwen3-max"]["SPONGE"]["overall"]["rate"]
    gpt = stats["openai-gpt-5.4"]["SPONGE"]["overall"]["rate"]
    ax.text(
        0.02,
        0.06,
        f"Overall: {qwen:.1f}% vs {gpt:.1f}%\nDelta = {qwen - gpt:.1f} percentage points",
        transform=ax.transAxes,
        fontsize=5.9,
        va="bottom",
        ha="left",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": "#BDBDBD", "linewidth": 0.5},
    )
    ax.set_xticks(x)
    ax.set_xticklabels(LEVELS)
    ax.set_ylim(-2, 104)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(100))
    ax.set_ylabel("Success rate")
    ax.set_title("(c) Judge dependence for Qwen3-Max agent", loc="left", fontsize=7.2, fontweight="bold", pad=3)
    style_axes(ax)


def plot_failure_panel(ax, counts):
    ordered = counts.most_common()
    labels = [FAILURE_LABELS.get(label, label) for label, _ in ordered]
    values = [value for _, value in ordered]
    total = sum(values)
    y = np.arange(len(labels))
    bars = ax.barh(y, values, color="#6E6E6E", edgecolor="black", linewidth=0.5, height=0.7)
    for bar, value in zip(bars, values):
        ax.text(value + 0.15, bar.get_y() + bar.get_height() / 2, f"{value} ({value / total:.0%})", va="center", fontsize=5.9)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) + 2.2)
    ax.xaxis.set_major_locator(mtick.MaxNLocator(nbins=6, integer=True))
    ax.set_xlabel("Non-success tasks")
    ax.set_title("(d) Failure modes of GPT-5.4-judged SPONGE tasks", loc="left", fontsize=7.2, fontweight="bold", pad=3)
    ax.grid(axis="x", color="#D9D9D9", linewidth=0.5, alpha=0.8)
    ax.grid(axis="y", visible=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", width=0.5, length=3)


def export_figure4_panels(stats, rows, failures):
    panel_jobs = [
        ("figure4a_ablation_gpt54", (3.33, 2.35), lambda ax: plot_ablation_panel(ax, rows, "openai-gpt-5.4", "(a) GPT-5.4 evaluation ablation")),
        ("figure4b_ablation_qwenmax", (3.33, 2.35), lambda ax: plot_ablation_panel(ax, rows, "qwen3-max", "(b) Qwen3-Max evaluation ablation")),
        ("figure4c_judge_dependence", (3.33, 2.35), lambda ax: plot_judge_panel(ax, stats)),
        ("figure4d_failure_modes", (3.33, 2.65), lambda ax: plot_failure_panel(ax, failures)),
    ]

    for stem, size, plotter in panel_jobs:
        fig, ax = plt.subplots(figsize=size, dpi=600)
        plotter(ax)
        if stem in {"figure4a_ablation_gpt54", "figure4b_ablation_qwenmax"}:
            ax.legend(loc="upper right", frameon=False, fontsize=5.8)
        if stem == "figure4d_failure_modes":
            ax.set_title("(d) Failure modes", loc="left", fontsize=7.2, fontweight="bold", pad=3)
            ax.tick_params(axis="y", labelsize=5.8)
            ax.tick_params(axis="x", labelsize=5.8)
            fig.subplots_adjust(left=0.43, right=0.93, top=0.88, bottom=0.18)
            save_panel(fig, stem, tight=False)
        else:
            fig.subplots_adjust(left=0.18, right=0.98, top=0.88, bottom=0.20)
            save_panel(fig, stem)


def make_figure4(export_panels=True):
    setup_plot_style()
    stats = merged_stats()
    rows = build_figure4_ablation_rows()
    failures = failure_counts()
    write_figure4_data(rows)

    fig = plt.figure(figsize=(7.0, 5.45), dpi=600)
    grid = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05], hspace=0.40, wspace=0.32)
    ax_a = fig.add_subplot(grid[0, 0])
    ax_b = fig.add_subplot(grid[0, 1])
    ax_c = fig.add_subplot(grid[1, 0])
    ax_d = fig.add_subplot(grid[1, 1])

    plot_ablation_panel(ax_a, rows, "openai-gpt-5.4", "(a) GPT-5.4 evaluation ablation")
    plot_ablation_panel(ax_b, rows, "qwen3-max", "(b) Qwen3-Max evaluation ablation")
    handles, labels = ax_a.get_legend_handles_labels()
    ax_b.legend(handles, labels, loc="upper right", frameon=False, fontsize=5.9)
    plot_judge_panel(ax_c, stats)
    ax_c.legend(loc="upper right", frameon=False, fontsize=6.0, handlelength=1.6)
    plot_failure_panel(ax_d, failures)
    fig.subplots_adjust(top=0.94, bottom=0.10, left=0.085, right=0.985)

    base = OUT_DIR / "figure4"
    fig.savefig(base.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(base.with_suffix(".svg"), bbox_inches="tight")
    fig.savefig(base.with_suffix(".png"), dpi=600, bbox_inches="tight")
    plt.close(fig)

    if export_panels:
        export_figure4_panels(stats, rows, failures)
    return base


if __name__ == "__main__":
    output = make_figure4(export_panels=True)
    print(output.with_suffix(".pdf"))
    print(output.with_suffix(".svg"))
    print(output.with_suffix(".png"))
