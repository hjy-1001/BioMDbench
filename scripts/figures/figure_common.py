import csv
import json
import math
import os
import tempfile
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "sponge_benchmark_matplotlib"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np


DATA_DIR = ROOT / "server_results"
OUT_DIR = ROOT / "figures"
PANEL_DIR = OUT_DIR / "panels"
LEVELS = [f"L{i}" for i in range(7)]
JUDGES = ["openai-gpt-5.4", "qwen3-max"]
MODEL_ORDER = ["SPONGE", "SPONGE_low", "SPONGE_lowest"]

SERIES_CONFIG = {
    "SPONGE": {
        "label": "Qwen3-Max",
        "sources": [
            {
                "levels": LEVELS,
                "files": {
                    "qwen3-max": "main_benchmark/qwen3_max/benchmark_final__judge_qwen3-max.json",
                    "openai-gpt-5.4": "main_benchmark/qwen3_max/benchmark_final__judge_openai-gpt-5.4.json",
                },
            },
        ],
    },
    "SPONGE_low": {
        "label": "Qwen3-235B",
        "sources": [
            {
                "levels": LEVELS,
                "files": {
                    "qwen3-max": "main_benchmark/qwen3_235b/benchmark_final__judge_qwen3-max.json",
                    "openai-gpt-5.4": "main_benchmark/qwen3_235b/benchmark_final__judge_openai-gpt-5.4.json",
                },
            },
        ],
    },
    "SPONGE_lowest": {
        "label": "Qwen3-32B",
        "sources": [
            {
                "levels": LEVELS,
                "files": {
                    "qwen3-max": "main_benchmark/qwen3_32b/benchmark_final__judge_qwen3-max.json",
                    "openai-gpt-5.4": "main_benchmark/qwen3_32b/benchmark_final__judge_openai-gpt-5.4.json",
                },
            },
        ],
    },
}

FAILURE_LABELS = {
    "Protocol or step requirements unmet": "Protocol or step\nrequirements unmet",
    "Incomplete post-processing": "Incomplete\npost-processing",
    "Missing outputs or checker failure": "Missing outputs or\nchecker failure",
    "Infrastructure or API error": "Infrastructure or\nAPI error",
    "Insufficient quantitative evidence": "Insufficient\nquantitative evidence",
    "Required custom analysis missing": "Required custom\nanalysis missing",
    "Missing or invalid final report": "Missing or invalid\nfinal report",
    "Incomplete workflow closure": "Incomplete workflow\nclosure",
    "Stopped after feasibility assessment": "Stopped after\nfeasibility assessment",
}


def setup_plot_style():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PANEL_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 6.4,
            "axes.linewidth": 0.55,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def load_json(relative_path):
    return json.loads((DATA_DIR / relative_path).read_text(encoding="utf-8"))


def wilson_interval(successes, total, z=1.96):
    if total == 0:
        return 0.0, 0.0, 0.0
    phat = successes / total
    denom = 1 + z**2 / total
    center = (phat + z**2 / (2 * total)) / denom
    spread = z * math.sqrt((phat * (1 - phat) + z**2 / (4 * total)) / total) / denom
    low = max(0.0, center - spread)
    high = min(1.0, center + spread)
    rate = phat * 100
    return rate, min(rate, low * 100), max(rate, high * 100)


def summarize_records(records, allowed_levels):
    stats = {level: {"total": 0, "success": 0} for level in allowed_levels}
    for record in records.values():
        level = record.get("level")
        if level not in stats:
            continue
        stats[level]["total"] += 1
        if record.get("status") == "SUCCESS":
            stats[level]["success"] += 1
    return stats


def merged_stats():
    merged = {}
    for judge in JUDGES:
        merged[judge] = {}
        for series, config in SERIES_CONFIG.items():
            level_stats = {level: {"total": 0, "success": 0} for level in LEVELS}
            for source in config["sources"]:
                source_stats = summarize_records(load_json(source["files"][judge]), source["levels"])
                for level in source["levels"]:
                    level_stats[level] = source_stats[level]
            total = sum(item["total"] for item in level_stats.values())
            success = sum(item["success"] for item in level_stats.values())
            for item in level_stats.values():
                rate, low, high = wilson_interval(item["success"], item["total"])
                item.update({"rate": rate, "low": low, "high": high})
            rate, low, high = wilson_interval(success, total)
            merged[judge][series] = {
                "label": config["label"],
                "levels": level_stats,
                "overall": {"total": total, "success": success, "rate": rate, "low": low, "high": high},
            }
    return merged


def iter_records(series, judge):
    for source in SERIES_CONFIG[series]["sources"]:
        allowed = set(source["levels"])
        for record in load_json(source["files"][judge]).values():
            if record.get("level") in allowed:
                yield record


def failure_counts():
    data = load_json("failure_analysis/sponge_gpt_failure_reasons_current.json")
    return Counter(data["counts"])


def write_figure3_data(stats):
    rows = []
    for judge, judge_stats in stats.items():
        for series, series_stats in judge_stats.items():
            for level in LEVELS:
                item = series_stats["levels"][level]
                rows.append(
                    {
                        "panel": "a" if judge == "openai-gpt-5.4" else "b",
                        "judge": judge,
                        "agent_llm": series_stats["label"],
                        "level": level,
                        "success": item["success"],
                        "total": item["total"],
                        "success_rate_percent": f"{item['rate']:.3f}",
                        "wilson_low_percent": f"{item['low']:.3f}",
                        "wilson_high_percent": f"{item['high']:.3f}",
                    }
                )
    with (OUT_DIR / "figure3_plotted_data.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build_figure4_ablation_rows():
    rows = []
    for judge in JUDGES:
        for series, config in SERIES_CONFIG.items():
            records = list(iter_records(series, judge))
            n = len(records)
            hybrid_success = sum(record.get("status") == "SUCCESS" for record in records)
            judge_only_success = sum(bool(record.get("judge_success")) for record in records)
            checker_only_success = sum(bool(record.get("checker_all_passed")) for record in records)
            rows.append(
                {
                    "judge": judge,
                    "agent_llm": config["label"],
                    "n": n,
                    "hybrid_success": hybrid_success,
                    "hybrid_rate_percent": f"{100 * hybrid_success / n:.3f}",
                    "judge_only_success": judge_only_success,
                    "judge_only_rate_percent": f"{100 * judge_only_success / n:.3f}",
                    "checker_only_success": checker_only_success,
                    "checker_only_rate_percent": f"{100 * checker_only_success / n:.3f}",
                    "judge_pass_checker_fail": sum(
                        bool(record.get("judge_success")) and not bool(record.get("checker_all_passed"))
                        for record in records
                    ),
                    "checker_pass_judge_fail": sum(
                        bool(record.get("checker_all_passed")) and not bool(record.get("judge_success"))
                        for record in records
                    ),
                }
            )
    return rows


def write_figure4_data(rows):
    with (OUT_DIR / "figure4_ablation_data.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def style_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", width=0.5, length=3)
    ax.grid(axis="y", color="#D9D9D9", linewidth=0.5, alpha=0.8)
    ax.set_axisbelow(True)


def save_panel(fig, stem, tight=True):
    base = PANEL_DIR / stem
    if tight:
        fig.savefig(base.with_suffix(".pdf"), bbox_inches="tight")
        fig.savefig(base.with_suffix(".svg"), bbox_inches="tight")
        fig.savefig(base.with_suffix(".png"), dpi=600, bbox_inches="tight")
    else:
        fig.savefig(base.with_suffix(".pdf"))
        fig.savefig(base.with_suffix(".svg"))
        fig.savefig(base.with_suffix(".png"), dpi=600)
    plt.close(fig)
