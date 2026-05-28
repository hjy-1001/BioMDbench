import json
import math
from pathlib import Path


THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = THIS_DIR.parent
INPUT_DIR = PROJECT_ROOT / "final_clean_results"

SPONGE_LEGACY = INPUT_DIR / "benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json"
SPONGE_L45 = INPUT_DIR / "benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json"
SPONGE_LOW_L03 = INPUT_DIR / "benchmark_SPONGE_low_20260425_103535__judge_openai-gpt-5.4.json"
SPONGE_LOW_L46 = INPUT_DIR / "benchmark_SPONGE_low_20260427_105939__judge_openai-gpt-5.4.json"

OUTPUT_JSON = THIS_DIR / "gpt_judge_llm_intelligence_significance.json"
OUTPUT_MD = THIS_DIR / "gpt_judge_llm_intelligence_significance.md"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_task_id(record_key, record):
    if record.get("base_task_id"):
        return record["base_task_id"]
    if record.get("task_id"):
        return record["task_id"]
    if "__" in record_key:
        return record_key.split("__", 1)[1]
    return record_key


def is_success(record):
    return record.get("status") == "SUCCESS"


def collect_subset(data, allowed_levels):
    mapping = {}
    for key, record in data.items():
        level = record.get("level", "")
        if level not in allowed_levels:
            continue
        task_id = normalize_task_id(key, record)
        mapping[task_id] = {
            "task_id": task_id,
            "level": level,
            "status": record.get("status", ""),
            "success": is_success(record),
            "record_key": key,
        }
    return mapping


def combine_mappings(*parts):
    merged = {}
    for part in parts:
        overlap = set(merged) & set(part)
        if overlap:
            raise ValueError(f"Overlapping task ids encountered: {sorted(overlap)[:5]}")
        merged.update(part)
    return merged


def binom_tail_at_least(k, n, p=0.5):
    return sum(math.comb(n, i) * (p ** i) * ((1 - p) ** (n - i)) for i in range(k, n + 1))


def build_task_pairs():
    sponge = combine_mappings(
        collect_subset(load_json(SPONGE_LEGACY), {"L0", "L1", "L2", "L3", "L6"}),
        collect_subset(load_json(SPONGE_L45), {"L4", "L5"}),
    )
    sponge_low = combine_mappings(
        collect_subset(load_json(SPONGE_LOW_L03), {"L0", "L1", "L2", "L3"}),
        collect_subset(load_json(SPONGE_LOW_L46), {"L4", "L5", "L6"}),
    )

    common = sorted(set(sponge) & set(sponge_low), key=lambda x: (int(x[1]), x))
    if len(common) == 0:
        raise ValueError("No overlapping tasks found between SPONGE and SPONGE_low.")

    rows = []
    for task_id in common:
        rows.append(
            {
                "task_id": task_id,
                "level": sponge[task_id]["level"],
                "sponge_status": sponge[task_id]["status"],
                "sponge_success": sponge[task_id]["success"],
                "sponge_low_status": sponge_low[task_id]["status"],
                "sponge_low_success": sponge_low[task_id]["success"],
            }
        )
    return rows


def mcnemar_test(rows):
    both_success = both_fail = sponge_only = sponge_low_only = 0
    discordant_tasks = []

    for row in rows:
        s = row["sponge_success"]
        l = row["sponge_low_success"]
        if s and l:
            both_success += 1
        elif (not s) and (not l):
            both_fail += 1
        elif s and (not l):
            sponge_only += 1
            discordant_tasks.append({**row, "discordance": "SPONGE success only"})
        else:
            sponge_low_only += 1
            discordant_tasks.append({**row, "discordance": "SPONGE_low success only"})

    n = sponge_only + sponge_low_only
    if n == 0:
        one_sided = 1.0
        two_sided = 1.0
    else:
        # Alternative hypothesis: SPONGE succeeds more often than SPONGE_low
        one_sided = binom_tail_at_least(sponge_only, n, 0.5)
        smaller_tail = min(
            sum(math.comb(n, i) * (0.5 ** n) for i in range(0, min(sponge_only, sponge_low_only) + 1)),
            sum(math.comb(n, i) * (0.5 ** n) for i in range(max(sponge_only, sponge_low_only), n + 1)),
        )
        two_sided = min(1.0, 2 * smaller_tail)

    return {
        "both_success": both_success,
        "both_fail": both_fail,
        "sponge_only_success": sponge_only,
        "sponge_low_only_success": sponge_low_only,
        "discordant_total": n,
        "one_sided_p_value": one_sided,
        "two_sided_p_value": two_sided,
        "discordant_tasks": discordant_tasks,
    }


def summarize(rows):
    sponge_success = sum(1 for row in rows if row["sponge_success"])
    sponge_low_success = sum(1 for row in rows if row["sponge_low_success"])
    total = len(rows)
    by_level = {}
    for level in sorted({row["level"] for row in rows}, key=lambda x: int(x[1:])):
        level_rows = [row for row in rows if row["level"] == level]
        by_level[level] = {
            "total": len(level_rows),
            "sponge_success": sum(1 for row in level_rows if row["sponge_success"]),
            "sponge_low_success": sum(1 for row in level_rows if row["sponge_low_success"]),
        }
    return {
        "total_tasks": total,
        "sponge_success": sponge_success,
        "sponge_low_success": sponge_low_success,
        "sponge_success_rate": sponge_success / total * 100,
        "sponge_low_success_rate": sponge_low_success / total * 100,
        "success_rate_gap": (sponge_success - sponge_low_success) / total * 100,
        "by_level": by_level,
    }


def format_p_value(value):
    if value == 0:
        return "0"
    if value < 1e-4:
        return f"{value:.3e}"
    return f"{value:.6f}"


def write_report(summary, test_result):
    alpha = 0.05
    significant = test_result["one_sided_p_value"] < alpha
    lines = [
        "# GPT-5.4 Judge 下 LLM 智力对成功率影响的显著性检验",
        "",
        "## 检验设置",
        "",
        "- 比较对象：`SPONGE` vs `SPONGE_low`",
        "- Judge：`openai/gpt-5.4`",
        "- 任务对齐方式：按相同 benchmark `task_id` 成对比较",
        "- 统计方法：`McNemar exact test`",
        "- 原假设：两种 agent 在同一任务上的成功概率相同",
        "- 备择假设：`SPONGE_low` 的成功率低于 `SPONGE`",
        "",
        "## 数据来源",
        "",
        f"- `SPONGE (L0-L3, L6)`：`{SPONGE_LEGACY.relative_to(PROJECT_ROOT)}`",
        f"- `SPONGE (L4-L5)`：`{SPONGE_L45.relative_to(PROJECT_ROOT)}`",
        f"- `SPONGE_low (L0-L3)`：`{SPONGE_LOW_L03.relative_to(PROJECT_ROOT)}`",
        f"- `SPONGE_low (L4-L6)`：`{SPONGE_LOW_L46.relative_to(PROJECT_ROOT)}`",
        "",
        "## 总体结果",
        "",
        f"- 成对任务数：`{summary['total_tasks']}`",
        f"- `SPONGE` 成功数：`{summary['sponge_success']}/{summary['total_tasks']} = {summary['sponge_success_rate']:.2f}%`",
        f"- `SPONGE_low` 成功数：`{summary['sponge_low_success']}/{summary['total_tasks']} = {summary['sponge_low_success_rate']:.2f}%`",
        f"- 成功率差值：`{summary['success_rate_gap']:.2f}` 个百分点",
        "",
        "## McNemar 列联表",
        "",
        f"- 两者都成功：`{test_result['both_success']}`",
        f"- 两者都失败：`{test_result['both_fail']}`",
        f"- 仅 `SPONGE` 成功：`{test_result['sponge_only_success']}`",
        f"- 仅 `SPONGE_low` 成功：`{test_result['sponge_low_only_success']}`",
        "",
        "## 显著性检验",
        "",
        f"- 单侧 `p` 值：`{format_p_value(test_result['one_sided_p_value'])}`",
        f"- 双侧 `p` 值：`{format_p_value(test_result['two_sided_p_value'])}`",
        f"- 在 `alpha = {alpha}` 下，单侧检验结果：`{'显著' if significant else '不显著'}`",
        "",
        "## 结论",
        "",
        (
            "- 结果支持：在 `GPT-5.4` 作为 Judge 时，`SPONGE_low` 的成功率显著低于 `SPONGE`，说明更高能力的底层 LLM 在这组分子模拟 benchmark 上带来了显著更高的任务完成率。"
            if significant
            else "- 结果尚不足以支持：在 `GPT-5.4` 作为 Judge 时，`SPONGE_low` 的成功率显著低于 `SPONGE`。"
        ),
        "",
        "## 分 Level 成功数",
        "",
        "| Level | 任务数 | SPONGE 成功 | SPONGE_low 成功 |",
        "| --- | ---: | ---: | ---: |",
    ]

    for level, stats in summary["by_level"].items():
        lines.append(
            f"| {level} | {stats['total']} | {stats['sponge_success']} | {stats['sponge_low_success']} |"
        )

    lines.extend(["", "## 不一致任务", "", "| 任务 | Level | 不一致类型 |", "| --- | --- | --- |"])
    for row in test_result["discordant_tasks"]:
        lines.append(f"| `{row['task_id']}` | {row['level']} | {row['discordance']} |")

    OUTPUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    rows = build_task_pairs()
    summary = summarize(rows)
    test_result = mcnemar_test(rows)

    payload = {
        "summary": summary,
        "test_result": test_result,
        "task_pairs": rows,
    }
    OUTPUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_report(summary, test_result)
    print(f"wrote: {OUTPUT_JSON.relative_to(PROJECT_ROOT)}")
    print(f"wrote: {OUTPUT_MD.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
