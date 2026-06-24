import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from figure_common import (  # noqa: E402
    LEVELS,
    MODEL_ORDER,
    OUT_DIR,
    merged_stats,
    mtick,
    np,
    plt,
    save_panel,
    setup_plot_style,
    style_axes,
    write_figure3_data,
)


MODEL_COLORS = {"SPONGE": "#0072B2", "SPONGE_low": "#009E73", "SPONGE_lowest": "#D55E00"}
MODEL_MARKERS = {"SPONGE": "o", "SPONGE_low": "s", "SPONGE_lowest": "^"}
MODEL_OFFSETS = {"SPONGE": -0.08, "SPONGE_low": 0.0, "SPONGE_lowest": 0.08}
JUDGE_LABELS = {"openai-gpt-5.4": "GPT-5.4 judge", "qwen3-max": "Qwen3-Max judge"}


def plot_success_panel(ax, stats, judge, title):
    x = np.arange(len(LEVELS))
    for series in MODEL_ORDER:
        values = stats[judge][series]["levels"]
        rates = np.array([values[level]["rate"] for level in LEVELS])
        lows = np.array([values[level]["low"] for level in LEVELS])
        highs = np.array([values[level]["high"] for level in LEVELS])
        yerr = np.vstack([rates - lows, highs - rates])
        ax.errorbar(
            x + MODEL_OFFSETS[series],
            rates,
            yerr=yerr,
            color=MODEL_COLORS[series],
            marker=MODEL_MARKERS[series],
            markersize=3.8,
            linewidth=0.85,
            elinewidth=0.6,
            capsize=2.2,
            capthick=0.6,
            label=stats[judge][series]["label"],
        )

    counts = [stats[judge]["SPONGE"]["levels"][level]["total"] for level in LEVELS]
    ax.set_xticks(x)
    ax.set_xticklabels([f"{level}\nn={count}" for level, count in zip(LEVELS, counts)])
    ax.set_ylim(-2, 104)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(100))
    ax.set_ylabel("Success rate")
    ax.set_title(title, loc="left", fontsize=7.2, fontweight="bold", pad=3)
    style_axes(ax)


def plot_overall_model_panel(ax, stats):
    judge_colors = {"openai-gpt-5.4": "#CC79A7", "qwen3-max": "#56B4E9"}
    x = np.arange(len(MODEL_ORDER))
    width = 0.32

    for offset, judge in [(-width / 2, "openai-gpt-5.4"), (width / 2, "qwen3-max")]:
        rates = [stats[judge][series]["overall"]["rate"] for series in MODEL_ORDER]
        lows = [stats[judge][series]["overall"]["low"] for series in MODEL_ORDER]
        highs = [stats[judge][series]["overall"]["high"] for series in MODEL_ORDER]
        yerr = np.vstack([np.array(rates) - np.array(lows), np.array(highs) - np.array(rates)])
        bars = ax.bar(
            x + offset,
            rates,
            width=width,
            color=judge_colors[judge],
            edgecolor="black",
            linewidth=0.5,
            label=JUDGE_LABELS[judge],
            yerr=yerr,
            error_kw={"elinewidth": 0.55, "capsize": 2.0, "capthick": 0.55},
        )
        for bar, value in zip(bars, rates):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                value + 2.4,
                f"{value:.1f}%",
                ha="center",
                va="bottom",
                fontsize=5.7,
            )

    ax.set_xticks(x)
    ax.set_xticklabels([stats["openai-gpt-5.4"][series]["label"] for series in MODEL_ORDER])
    ax.set_ylim(0, 86)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(100))
    ax.set_ylabel("Overall success rate")
    ax.set_title("(c) Overall model-scale comparison", loc="left", fontsize=7.2, fontweight="bold", pad=3)
    ax.legend(loc="upper right", frameon=False, fontsize=6.0)
    style_axes(ax)


def export_figure3_panels(stats):
    panel_jobs = [
        ("figure3a_success_gpt54", (3.33, 2.35), lambda ax: plot_success_panel(ax, stats, "openai-gpt-5.4", "(a) GPT-5.4 judge")),
        ("figure3b_success_qwenmax_judge", (3.33, 2.35), lambda ax: plot_success_panel(ax, stats, "qwen3-max", "(b) Qwen3-Max judge")),
        ("figure3c_overall_model_scale_singlecol", (3.33, 2.25), lambda ax: plot_overall_model_panel(ax, stats)),
        ("figure3c_overall_model_scale_wide", (6.85, 2.25), lambda ax: plot_overall_model_panel(ax, stats)),
    ]

    for stem, size, plotter in panel_jobs:
        fig, ax = plt.subplots(figsize=size, dpi=600)
        plotter(ax)
        if stem in {"figure3a_success_gpt54", "figure3b_success_qwenmax_judge"}:
            ax.legend(loc="upper right", frameon=False, fontsize=5.8, handlelength=1.4)
        if stem == "figure3c_overall_model_scale_wide":
            fig.subplots_adjust(left=0.09, right=0.985, top=0.86, bottom=0.24)
            save_panel(fig, stem, tight=False)
        else:
            fig.subplots_adjust(left=0.18, right=0.98, top=0.88, bottom=0.20)
            save_panel(fig, stem)


def make_figure3(export_panels=True):
    setup_plot_style()
    stats = merged_stats()
    write_figure3_data(stats)

    fig = plt.figure(figsize=(7.0, 4.15), dpi=600)
    grid = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.92], hspace=0.43, wspace=0.30)
    ax_a = fig.add_subplot(grid[0, 0])
    ax_b = fig.add_subplot(grid[0, 1])
    ax_c = fig.add_subplot(grid[1, :])

    plot_success_panel(ax_a, stats, "openai-gpt-5.4", "(a) GPT-5.4 judge")
    plot_success_panel(ax_b, stats, "qwen3-max", "(b) Qwen3-Max judge")
    plot_overall_model_panel(ax_c, stats)

    handles, labels = ax_a.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.995),
        ncol=3,
        frameon=False,
        columnspacing=1.6,
        handlelength=1.5,
    )
    fig.subplots_adjust(top=0.86, bottom=0.12, left=0.082, right=0.985)

    base = OUT_DIR / "figure3"
    fig.savefig(base.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(base.with_suffix(".svg"), bbox_inches="tight")
    fig.savefig(base.with_suffix(".png"), dpi=600, bbox_inches="tight")
    plt.close(fig)

    if export_panels:
        export_figure3_panels(stats)
    return base


if __name__ == "__main__":
    output = make_figure3(export_panels=True)
    print(output.with_suffix(".pdf"))
    print(output.with_suffix(".svg"))
    print(output.with_suffix(".png"))
