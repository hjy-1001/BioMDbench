import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy import optimize, stats


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "server_results"
OUT_DIR = ROOT / "server_results" / "methodology_validation"
LEVELS = [f"L{i}" for i in range(7)]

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


def load_json(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def source_list(series, judge):
    return SERIES_CONFIG[series]["sources"]


def base_task_id(record_key):
    return record_key.split("__", 1)[1] if "__" in record_key else record_key


def level_number(level):
    return int(str(level).replace("L", ""))


def merge_records(series, judge):
    config = SERIES_CONFIG[series]
    merged = {}
    for source in source_list(series, judge):
        allowed = set(source["levels"])
        records = load_json(source["files"][judge])
        for key, record in records.items():
            if record.get("level") in allowed:
                merged[base_task_id(key)] = record
    return merged


def bool_success(record):
    return record.get("status") == "SUCCESS"


def exact_mcnemar(a_success, b_success):
    both_ids = sorted(set(a_success) & set(b_success))
    a_only = sum(1 for key in both_ids if a_success[key] and not b_success[key])
    b_only = sum(1 for key in both_ids if b_success[key] and not a_success[key])
    discordant = a_only + b_only
    p_value = 1.0 if discordant == 0 else stats.binomtest(min(a_only, b_only), discordant, 0.5).pvalue
    return {"n": len(both_ids), "a_only": a_only, "b_only": b_only, "p_value": p_value}


def cohen_kappa(a_success, b_success):
    keys = sorted(set(a_success) & set(b_success))
    if not keys:
        return float("nan"), 0.0
    agree = sum(1 for key in keys if a_success[key] == b_success[key])
    p_o = agree / len(keys)
    a_pos = sum(1 for key in keys if a_success[key]) / len(keys)
    b_pos = sum(1 for key in keys if b_success[key]) / len(keys)
    p_e = a_pos * b_pos + (1 - a_pos) * (1 - b_pos)
    kappa = (p_o - p_e) / (1 - p_e) if p_e < 1 else float("nan")
    return kappa, p_o


def trend_analysis():
    rows = []
    for series, config in SERIES_CONFIG.items():
        for judge in ["openai-gpt-5.4", "qwen3-max"]:
            records = merge_records(series, judge)
            x = [level_number(record["level"]) for record in records.values()]
            y = [1 if bool_success(record) else 0 for record in records.values()]
            if not y:
                continue
            successes = sum(y)
            if len(set(y)) > 1 and len(set(x)) > 1:
                rho, spearman_p = stats.spearmanr(x, y)
            else:
                rho, spearman_p = "", ""
            row = {
                "series": series,
                "agent_llm": config["label"],
                "judge": judge,
                "n": len(y),
                "successes": successes,
                "success_rate": successes / len(y) if y else 0.0,
                "spearman_rho_level_vs_success": rho,
                "spearman_p": spearman_p,
                "logit_slope_per_level": "",
                "odds_ratio_per_level": "",
                "logit_p": "",
            }
            if len(set(y)) > 1:
                slope, p_value = fit_logistic_slope(x, y)
                row.update(
                    {
                        "logit_slope_per_level": slope,
                        "odds_ratio_per_level": math.exp(slope),
                        "logit_p": p_value,
                    }
                )
            rows.append(row)
    return rows


def fit_logistic_slope(x, y):
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    design = np.column_stack([np.ones_like(x_arr), x_arr])

    def objective(beta):
        eta = design @ beta
        return -float(np.sum(y_arr * eta - np.logaddexp(0, eta)))

    result = optimize.minimize(objective, x0=np.zeros(2), method="BFGS")
    if not result.success:
        raise RuntimeError(result.message)
    beta = result.x
    eta = design @ beta
    p = 1 / (1 + np.exp(-eta))
    weights = p * (1 - p)
    fisher = design.T @ (weights[:, None] * design)
    cov = np.linalg.pinv(fisher)
    se_slope = math.sqrt(float(cov[1, 1]))
    z_score = float(beta[1] / se_slope) if se_slope else float("nan")
    p_value = 2 * stats.norm.sf(abs(z_score)) if math.isfinite(z_score) else float("nan")
    return float(beta[1]), float(p_value)


def judge_agreement():
    rows = []
    for series, config in SERIES_CONFIG.items():
        gpt = {key: bool_success(record) for key, record in merge_records(series, "openai-gpt-5.4").items()}
        qwen = {key: bool_success(record) for key, record in merge_records(series, "qwen3-max").items()}
        if not gpt or not qwen:
            continue
        kappa, agreement = cohen_kappa(gpt, qwen)
        mcnemar = exact_mcnemar(qwen, gpt)
        rows.append(
            {
                "series": series,
                "agent_llm": config["label"],
                "n": mcnemar["n"],
                "agreement": agreement,
                "cohen_kappa": kappa,
                "qwen_only_success": mcnemar["a_only"],
                "gpt_only_success": mcnemar["b_only"],
                "mcnemar_p": mcnemar["p_value"],
            }
        )
    return rows


def model_comparisons():
    rows = []
    comparisons = [("SPONGE", "SPONGE_low"), ("SPONGE", "SPONGE_lowest"), ("SPONGE_low", "SPONGE_lowest")]
    for judge in ["openai-gpt-5.4", "qwen3-max"]:
        outcomes = {
            series: {key: bool_success(record) for key, record in merge_records(series, judge).items()}
            for series in SERIES_CONFIG
        }
        for a, b in comparisons:
            if not outcomes[a] or not outcomes[b]:
                continue
            result = exact_mcnemar(outcomes[a], outcomes[b])
            rows.append(
                {
                    "judge": judge,
                    "model_a": SERIES_CONFIG[a]["label"],
                    "model_b": SERIES_CONFIG[b]["label"],
                    "n": result["n"],
                    "model_a_only_success": result["a_only"],
                    "model_b_only_success": result["b_only"],
                    "mcnemar_p": result["p_value"],
                }
            )
    return rows


def evaluation_ablation():
    rows = []
    for series, config in SERIES_CONFIG.items():
        for judge in ["openai-gpt-5.4", "qwen3-max"]:
            records = merge_records(series, judge)
            n = len(records)
            if n == 0:
                continue
            hybrid = sum(1 for record in records.values() if bool_success(record))
            judge_only = sum(1 for record in records.values() if record.get("judge_success") is True)
            checker_only = sum(1 for record in records.values() if record.get("checker_all_passed") is True)
            judge_pass_checker_fail = sum(
                1
                for record in records.values()
                if record.get("judge_success") is True and record.get("checker_all_passed") is not True
            )
            checker_pass_judge_fail = sum(
                1
                for record in records.values()
                if record.get("checker_all_passed") is True and record.get("judge_success") is not True
            )
            rows.append(
                {
                    "series": series,
                    "agent_llm": config["label"],
                    "judge": judge,
                    "n": n,
                    "hybrid_success": hybrid,
                    "hybrid_rate": hybrid / n if n else 0.0,
                    "judge_only_success": judge_only,
                    "judge_only_rate": judge_only / n if n else 0.0,
                    "checker_only_success": checker_only,
                    "checker_only_rate": checker_only / n if n else 0.0,
                    "judge_pass_checker_fail": judge_pass_checker_fail,
                    "checker_pass_judge_fail": checker_pass_judge_fail,
                }
            )
    return rows


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def clean_value(value):
    if isinstance(value, float) and not math.isfinite(value):
        return ""
    return value


def clean_rows(rows):
    return [{key: clean_value(value) for key, value in row.items()} for row in rows]


def fmt(value, digits=3):
    if value == "":
        return ""
    if isinstance(value, float):
        return f"{value:.{digits}g}"
    return str(value)


def markdown_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(fmt(row.get(header, "")) for header in headers) + " |")
    return "\n".join(lines)


def write_markdown(path, payload):
    lines = [
        "# Methodology Validation Analyses",
        "",
        "These analyses use the current `server_results/` files and quantify whether BioMDbench levels, judge selection, and the hybrid judge-plus-checker protocol behave as intended.",
        "",
        "## Difficulty-Level Trend",
        "",
        markdown_table(
            [
                "agent_llm",
                "judge",
                "n",
                "successes",
                "success_rate",
                "spearman_rho_level_vs_success",
                "spearman_p",
                "odds_ratio_per_level",
                "logit_p",
            ],
            payload["difficulty_trend"],
        ),
        "",
        "## Judge Agreement",
        "",
        markdown_table(
            [
                "agent_llm",
                "n",
                "agreement",
                "cohen_kappa",
                "qwen_only_success",
                "gpt_only_success",
                "mcnemar_p",
            ],
            payload["judge_agreement"],
        ),
        "",
        "## Model Comparisons",
        "",
        markdown_table(
            ["judge", "model_a", "model_b", "n", "model_a_only_success", "model_b_only_success", "mcnemar_p"],
            payload["model_comparisons"],
        ),
        "",
        "## Evaluation-Protocol Ablation",
        "",
        markdown_table(
            [
                "agent_llm",
                "judge",
                "n",
                "hybrid_success",
                "hybrid_rate",
                "judge_only_success",
                "judge_only_rate",
                "checker_only_success",
                "checker_only_rate",
                "judge_pass_checker_fail",
                "checker_pass_judge_fail",
            ],
            payload["evaluation_ablation"],
        ),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "difficulty_trend": clean_rows(trend_analysis()),
        "judge_agreement": clean_rows(judge_agreement()),
        "model_comparisons": clean_rows(model_comparisons()),
        "evaluation_ablation": clean_rows(evaluation_ablation()),
    }
    (OUT_DIR / "methodology_validation.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False),
        encoding="utf-8",
    )
    write_csv(OUT_DIR / "difficulty_trend.csv", payload["difficulty_trend"])
    write_csv(OUT_DIR / "judge_agreement.csv", payload["judge_agreement"])
    write_csv(OUT_DIR / "model_comparisons.csv", payload["model_comparisons"])
    write_csv(OUT_DIR / "evaluation_ablation.csv", payload["evaluation_ablation"])
    write_markdown(OUT_DIR / "methodology_validation.md", payload)
    print(OUT_DIR / "methodology_validation.md")


if __name__ == "__main__":
    main()
