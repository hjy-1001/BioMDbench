import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np


ROOT = Path("/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark")
DATA_DIR = ROOT / "final_clean_results"
OUTPUT_DIR = ROOT / "Figures"
LEVELS = [f"L{i}" for i in range(7)]


SERIES_CONFIG = {
    "SPONGE": {
        "label": "SPONGE (agent: qwen)",
        "agent_model": "qwen",
        "sources": [
            {
                "levels": ["L0", "L1", "L2", "L3", "L6"],
                "files": {
                    "qwen3-max": "benchmark_test_results_20260421_200116__converted_SPONGE__judge_qwen3-max.json",
                    "openai/gpt-5.4": "benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json",
                },
            },
            {
                "levels": ["L4", "L5"],
                "files": {
                    "qwen3-max": "benchmark_SPONGE_20260425_103535__judge_qwen3-max.json",
                    "openai/gpt-5.4": "benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json",
                },
            },
        ],
    },
    "SPONGE_low": {
        "label": "SPONGE_low (agent: qwen-235b)",
        "agent_model": "qwen-235b",
        "sources": [
            {
                "levels": ["L0", "L1", "L2", "L3"],
                "files": {
                    "qwen3-max": "benchmark_SPONGE_low_20260425_103535__judge_qwen3-max.json",
                    "openai/gpt-5.4": "benchmark_SPONGE_low_20260425_103535__judge_openai-gpt-5.4.json",
                },
            },
            {
                "levels": ["L4", "L5", "L6"],
                "files": {
                    "qwen3-max": "benchmark_SPONGE_low_20260427_105939__judge_qwen3-max.json",
                    "openai/gpt-5.4": "benchmark_SPONGE_low_20260427_105939__judge_openai-gpt-5.4.json",
                },
            },
        ],
    },
    "SPONGE_lowest": {
        "label": "SPONGE_lowest (agent: qwen-32b)",
        "agent_model": "qwen-32b",
        "sources": [
            {
                "levels": ["L0", "L1", "L2", "L3"],
                "files": {
                    "qwen3-max": "benchmark_SPONGE_lowest_20260425_103535__judge_qwen3-max.json",
                    "openai/gpt-5.4": "benchmark_SPONGE_lowest_20260425_103535__judge_openai-gpt-5.4.json",
                },
            },
            {
                "levels": ["L4", "L5", "L6"],
                "files": {
                    "qwen3-max": "benchmark_SPONGE_lowest_20260427_105939__judge_qwen3-max.json",
                    "openai/gpt-5.4": "benchmark_SPONGE_lowest_20260427_105939__judge_openai-gpt-5.4.json",
                },
            },
        ],
    },
}


def load_json(file_name: str):
    return json.loads((DATA_DIR / file_name).read_text(encoding="utf-8"))


def wilson_ci(successes: int, total: int, z: float = 1.96) -> float:
    if total <= 0:
        return 0.0
    p = successes / total
    denom = 1 + z**2 / total
    margin = z * math.sqrt((p * (1 - p) + z**2 / (4 * total)) / total) / denom
    return margin * 100


def summarize_records(records, allowed_levels):
    stats = {level: {"total": 0, "success": 0, "failed": 0, "pending": 0, "error": 0} for level in allowed_levels}
    for record in records.values():
        level = record.get("level")
        if level not in stats:
            continue
        status = record.get("status", "")
        stats[level]["total"] += 1
        if status == "SUCCESS":
            stats[level]["success"] += 1
        elif status == "FAILED":
            stats[level]["failed"] += 1
        elif status == "PENDING":
            stats[level]["pending"] += 1
        elif status == "ERROR":
            stats[level]["error"] += 1
        else:
            stats[level]["failed"] += 1
    return stats


def merge_toolbox_stats():
    merged = {}
    for judge in ["qwen3-max", "openai/gpt-5.4"]:
        merged[judge] = {}
        for toolbox, config in SERIES_CONFIG.items():
            level_stats = {
                level: {"total": 0, "success": 0, "failed": 0, "pending": 0, "error": 0}
                for level in LEVELS
            }
            for source in config["sources"]:
                records = load_json(source["files"][judge])
                source_stats = summarize_records(records, source["levels"])
                for level in source["levels"]:
                    level_stats[level] = source_stats[level]

            total = sum(item["total"] for item in level_stats.values())
            success = sum(item["success"] for item in level_stats.values())
            failed = sum(item["failed"] for item in level_stats.values())
            pending = sum(item["pending"] for item in level_stats.values())
            error = sum(item["error"] for item in level_stats.values())

            for level, item in level_stats.items():
                item["success_rate"] = (item["success"] / item["total"] * 100) if item["total"] else 0.0
                item["ci95"] = wilson_ci(item["success"], item["total"])

            merged[judge][toolbox] = {
                "label": config["label"],
                "agent_model": config["agent_model"],
                "levels": level_stats,
                "overall": {
                    "total": total,
                    "success": success,
                    "failed": failed,
                    "pending": pending,
                    "error": error,
                    "success_rate": (success / total * 100) if total else 0.0,
                    "ci95": wilson_ci(success, total),
                },
            }
    return merged


def plot_success_by_level(merged_stats, judge: str, output_name: str):
    judge_stats = merged_stats[judge]

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(15, 7.5))

    x = np.arange(len(LEVELS))
    width = 0.24
    colors = {
        "SPONGE": "#4C72B0",
        "SPONGE_low": "#55A868",
        "SPONGE_lowest": "#C44E52",
    }

    for idx, toolbox in enumerate(["SPONGE", "SPONGE_low", "SPONGE_lowest"]):
        series = judge_stats[toolbox]
        rates = [series["levels"][level]["success_rate"] for level in LEVELS]
        errors = [series["levels"][level]["ci95"] for level in LEVELS]
        counts = [series["levels"][level]["total"] for level in LEVELS]
        positions = x + (idx - 1) * width

        bars = ax.bar(
            positions,
            rates,
            width=width,
            yerr=errors,
            capsize=5,
            color=colors[toolbox],
            edgecolor="black",
            linewidth=1.0,
            alpha=0.85,
            label=series["label"],
            error_kw={"elinewidth": 1.8, "capthick": 1.8},
        )

        for bar, rate, err, count in zip(bars, rates, errors, counts):
            y = min(rate + err + 2, 114)
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                y,
                f"{rate:.1f}%\n(N={count})",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
            )

    judge_title = "qwen3-max" if judge == "qwen3-max" else "openai/gpt-5.4"
    ax.set_title(
        f"Final Clean Results: Success Rates by Level\nJudge: {judge_title} (95% CI)",
        fontsize=18,
        fontweight="bold",
        pad=16,
    )
    ax.set_xlabel("Difficulty Level", fontsize=14, fontweight="bold")
    ax.set_ylabel("Success Rate (%)", fontsize=14, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(LEVELS, fontsize=12)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(100))
    ax.set_ylim(0, 120)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.legend(title="Bars with 95% CI", loc="upper right", fontsize=11, frameon=True)

    output_path = OUTPUT_DIR / output_name
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


def plot_judge_impact(merged_stats):
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(12, 7))

    toolboxes = ["SPONGE", "SPONGE_low", "SPONGE_lowest"]
    judges = ["qwen3-max", "openai/gpt-5.4"]
    judge_labels = {"qwen3-max": "Judge: qwen3-max", "openai/gpt-5.4": "Judge: openai/gpt-5.4"}
    judge_colors = {"qwen3-max": "#4C72B0", "openai/gpt-5.4": "#DD8452"}
    x = np.arange(len(toolboxes))
    width = 0.32

    for idx, judge in enumerate(judges):
        rates = [merged_stats[judge][toolbox]["overall"]["success_rate"] for toolbox in toolboxes]
        errors = [merged_stats[judge][toolbox]["overall"]["ci95"] for toolbox in toolboxes]
        totals = [merged_stats[judge][toolbox]["overall"]["total"] for toolbox in toolboxes]
        successes = [merged_stats[judge][toolbox]["overall"]["success"] for toolbox in toolboxes]
        positions = x + (idx - 0.5) * width

        bars = ax.bar(
            positions,
            rates,
            width=width,
            yerr=errors,
            capsize=6,
            color=judge_colors[judge],
            edgecolor="black",
            linewidth=1.0,
            alpha=0.9,
            label=judge_labels[judge],
            error_kw={"elinewidth": 1.8, "capthick": 1.8},
        )

        for bar, rate, total, success in zip(bars, rates, totals, successes):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                min(rate + 4, 114),
                f"{rate:.1f}%\n({success}/{total})",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

    ax.set_title("Judge Impact on Overall Success Rate (95% CI)", fontsize=18, fontweight="bold", pad=16)
    ax.set_xlabel("Toolbox / Agent Model", fontsize=14, fontweight="bold")
    ax.set_ylabel("Success Rate (%)", fontsize=14, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(
        [
            "SPONGE\n(qwen)",
            "SPONGE_low\n(qwen-235b)",
            "SPONGE_lowest\n(qwen-32b)",
        ],
        fontsize=12,
    )
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(100))
    ax.set_ylim(0, 120)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.legend(title="Bars with 95% CI", loc="upper right", fontsize=11, frameon=True)

    output_path = OUTPUT_DIR / "final_clean_judge_impact.png"
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    merged_stats = merge_toolbox_stats()

    merged_output = OUTPUT_DIR / "final_clean_results_merged_level_stats.json"
    with merged_output.open("w", encoding="utf-8") as file:
        json.dump(merged_stats, file, indent=4, ensure_ascii=False)

    qwen_level_plot = plot_success_by_level(
        merged_stats,
        judge="qwen3-max",
        output_name="final_clean_success_rates_by_level_qwen3-max.png",
    )
    gpt_level_plot = plot_success_by_level(
        merged_stats,
        judge="openai/gpt-5.4",
        output_name="final_clean_success_rates_by_level_openai-gpt-5.4.png",
    )
    judge_plot = plot_judge_impact(merged_stats)

    print(f"stats: {merged_output}")
    print(f"qwen_level_plot: {qwen_level_plot}")
    print(f"gpt_level_plot: {gpt_level_plot}")
    print(f"judge_plot: {judge_plot}")


if __name__ == "__main__":
    main()
