import json
from math import comb
from pathlib import Path


THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = THIS_DIR.parent
INPUT_DIR = PROJECT_ROOT / "final_clean_results"

QWEN_PATH = INPUT_DIR / "benchmark_SPONGE_20260425_103535__judge_qwen3-max.json"
GPT_PATH = INPUT_DIR / "benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json"

OUTPUT_JSON = THIS_DIR / "sponge_judge_significance_result.json"
OUTPUT_MD = THIS_DIR / "sponge_judge_significance_report.md"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def is_success(record):
    return record.get("status") == "SUCCESS"


def exact_binomial_tail(n, k):
    return sum(comb(n, i) for i in range(k, n + 1)) / (2 ** n)


def mcnemar_exact_one_sided(qwen_only_success, gpt_only_success):
    discordant = qwen_only_success + gpt_only_success
    if discordant == 0:
        return 1.0
    larger = max(qwen_only_success, gpt_only_success)
    return exact_binomial_tail(discordant, larger)


def mcnemar_exact_two_sided(qwen_only_success, gpt_only_success):
    discordant = qwen_only_success + gpt_only_success
    if discordant == 0:
        return 1.0
    smaller = min(qwen_only_success, gpt_only_success)
    one_tail = sum(comb(discordant, i) for i in range(0, smaller + 1)) / (2 ** discordant)
    return min(1.0, 2 * one_tail)


def build_task_table(qwen_data, gpt_data):
    shared_task_ids = sorted(set(qwen_data) & set(gpt_data))
    rows = []
    for task_id in shared_task_ids:
        qwen_record = qwen_data[task_id]
        gpt_record = gpt_data[task_id]
        rows.append(
            {
                "task_id": task_id,
                "level": qwen_record.get("level", ""),
                "qwen_status": qwen_record.get("status", ""),
                "gpt_status": gpt_record.get("status", ""),
                "qwen_success": is_success(qwen_record),
                "gpt_success": is_success(gpt_record),
            }
        )
    return rows


def summarize(rows):
    both_success = sum(1 for row in rows if row["qwen_success"] and row["gpt_success"])
    both_fail = sum(1 for row in rows if (not row["qwen_success"]) and (not row["gpt_success"]))
    qwen_only_success = sum(1 for row in rows if row["qwen_success"] and (not row["gpt_success"]))
    gpt_only_success = sum(1 for row in rows if (not row["qwen_success"]) and row["gpt_success"])
    total = len(rows)
    qwen_success = both_success + qwen_only_success
    gpt_success = both_success + gpt_only_success

    one_sided_p = mcnemar_exact_one_sided(qwen_only_success, gpt_only_success)
    two_sided_p = mcnemar_exact_two_sided(qwen_only_success, gpt_only_success)

    return {
        "total_tasks": total,
        "qwen_success": qwen_success,
        "gpt_success": gpt_success,
        "qwen_success_rate": qwen_success / total if total else 0.0,
        "gpt_success_rate": gpt_success / total if total else 0.0,
        "risk_difference": (gpt_success - qwen_success) / total if total else 0.0,
        "contingency_table": {
            "both_success": both_success,
            "both_fail": both_fail,
            "qwen_only_success": qwen_only_success,
            "gpt_only_success": gpt_only_success,
        },
        "mcnemar_exact": {
            "alternative": "gpt_success_rate < qwen_success_rate",
            "one_sided_p_value": one_sided_p,
            "two_sided_p_value": two_sided_p,
            "significant_at_0_05": one_sided_p < 0.05,
        },
    }


def write_markdown(summary, rows):
    discordant_rows = [row for row in rows if row["qwen_success"] != row["gpt_success"]]

    lines = [
        "# SPONGE Judge 通过率显著性检验",
        "",
        "## 数据与方法",
        "",
        f"- `qwen` Judge 文件：`{QWEN_PATH.relative_to(PROJECT_ROOT)}`",
        f"- `GPT-5.4` Judge 文件：`{GPT_PATH.relative_to(PROJECT_ROOT)}`",
        f"- 样本量：`{summary['total_tasks']}` 个同一任务",
        "- 检验方法：`McNemar exact test`",
        "- 备择假设：`GPT-5.4` 作为 Judge 的最终通过率低于 `qwen3-max`",
        "- 通过定义：结果 JSON 中 `status == \"SUCCESS\"`",
        "",
        "## 总体通过率",
        "",
        "| Judge | 通过数 | 总数 | 通过率 |",
        "| --- | ---: | ---: | ---: |",
        f"| `qwen3-max` | {summary['qwen_success']} | {summary['total_tasks']} | {summary['qwen_success_rate'] * 100:.2f}% |",
        f"| `GPT-5.4` | {summary['gpt_success']} | {summary['total_tasks']} | {summary['gpt_success_rate'] * 100:.2f}% |",
        f"| 差值 `GPT - qwen` | - | - | {summary['risk_difference'] * 100:.2f} 个百分点 |",
        "",
        "## 配对列联表",
        "",
        "| | GPT 成功 | GPT 失败 |",
        "| --- | ---: | ---: |",
        f"| qwen 成功 | {summary['contingency_table']['both_success']} | {summary['contingency_table']['qwen_only_success']} |",
        f"| qwen 失败 | {summary['contingency_table']['gpt_only_success']} | {summary['contingency_table']['both_fail']} |",
        "",
        "解释：",
        "",
        f"- 两个 Judge 都判成功：`{summary['contingency_table']['both_success']}`",
        f"- 两个 Judge 都判失败：`{summary['contingency_table']['both_fail']}`",
        f"- 只有 `qwen3-max` 判成功：`{summary['contingency_table']['qwen_only_success']}`",
        f"- 只有 `GPT-5.4` 判成功：`{summary['contingency_table']['gpt_only_success']}`",
        "",
        "## 显著性检验结果",
        "",
        f"- 单侧 `p-value`：`{summary['mcnemar_exact']['one_sided_p_value']:.6f}`",
        f"- 双侧 `p-value`：`{summary['mcnemar_exact']['two_sided_p_value']:.6f}`",
        f"- 在 `alpha = 0.05` 下是否显著：`{summary['mcnemar_exact']['significant_at_0_05']}`",
        "",
    ]

    if summary["mcnemar_exact"]["significant_at_0_05"]:
        lines.append("- 结论：可以拒绝“两个 Judge 通过率相同”的零假设，支持 `GPT-5.4` 作为 Judge 的通过率显著低于 `qwen3-max`。")
    else:
        lines.append("- 结论：当前样本下还不能在 `0.05` 显著性水平上证明 `GPT-5.4` 的通过率显著低于 `qwen3-max`。")

    lines.extend(
        [
            "",
            "## 不一致任务",
            "",
            f"- 不一致任务数：`{len(discordant_rows)}`",
            "",
            "| 任务 | Level | qwen 结果 | GPT 结果 |",
            "| --- | --- | --- | --- |",
        ]
    )

    for row in discordant_rows:
        lines.append(
            f"| `{row['task_id']}` | {row['level']} | {row['qwen_status']} | {row['gpt_status']} |"
        )

    OUTPUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    qwen_data = load_json(QWEN_PATH)
    gpt_data = load_json(GPT_PATH)
    rows = build_task_table(qwen_data, gpt_data)
    summary = summarize(rows)

    payload = {
        "input_files": {
            "qwen": str(QWEN_PATH.relative_to(PROJECT_ROOT)),
            "gpt": str(GPT_PATH.relative_to(PROJECT_ROOT)),
        },
        "summary": summary,
        "task_rows": rows,
    }
    OUTPUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_markdown(summary, rows)
    print(f"wrote: {OUTPUT_JSON}")
    print(f"wrote: {OUTPUT_MD}")


if __name__ == "__main__":
    main()
