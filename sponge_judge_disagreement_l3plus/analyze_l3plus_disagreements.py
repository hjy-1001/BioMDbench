import json
import re
from collections import Counter
from pathlib import Path


THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = THIS_DIR.parent
INPUT_DIR = PROJECT_ROOT / "final_clean_results"

QWEN_PATH = INPUT_DIR / "benchmark_SPONGE_20260425_103535__judge_qwen3-max.json"
GPT_PATH = INPUT_DIR / "benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json"

REPORT_PATH = THIS_DIR / "l3plus_qwen_pass_gpt_fail_report.md"
JSON_PATH = THIS_DIR / "l3plus_qwen_pass_gpt_fail_analysis.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def parse_reason(record):
    raw = record.get("judge_raw_output", "")
    if not raw:
        return record.get("error_message", "")
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        payload = json.loads(raw[start:end] if start != -1 and end > 0 else raw)
        return str(payload.get("reason", "")).strip()
    except Exception:
        return record.get("error_message", "")


def failed_targets(record):
    targets = []
    for item in record.get("checker_results", []):
        if isinstance(item, dict) and item.get("passed") is False:
            targets.append(str(item.get("file") or item.get("target") or item))
    return targets


def classify_gpt_reason(reason, targets):
    text = reason.lower()
    categories = []
    if targets:
        categories.append("输出文件或checker失败")
    if "custom cv" in text or "collective variable" in text:
        categories.append("缺少任务指定的 CV/专用指标")
    if "not provide a scientifically justified estimate" in text or "does not provide a scientifically justified estimate" in text:
        categories.append("生产时长缺少数据驱动依据")
    if "does not provide actual quantitative" in text or "not provide actual quantitative evidence" in text or "not adequately supported" in text:
        categories.append("缺少定量验证证据")
    if "explicitly required" in text or "requested workflow" in text or "required full completion" in text or "violates" in text:
        categories.append("未严格满足原始协议")
    if "anchored by" in text or "overstated" in text or "not sufficient" in text:
        categories.append("结论解释过强")
    if "not fully completed" in text or "final mandatory step" in text or "could not be completed" in text:
        categories.append("最终分析未完成")
    if not categories:
        categories.append("GPT 更强调完整性与严谨性")
    return categories


def shorten(text, limit=220):
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 3] + "..."


def main():
    qwen_data = load_json(QWEN_PATH)
    gpt_data = load_json(GPT_PATH)

    rows = []
    category_counter = Counter()
    level_counter = Counter()

    for task_id in sorted(set(qwen_data) & set(gpt_data)):
        qwen_record = qwen_data[task_id]
        gpt_record = gpt_data[task_id]
        level = qwen_record.get("level", "")

        if not (level.startswith("L") and int(level[1:]) >= 3):
            continue
        if qwen_record.get("status") != "SUCCESS":
            continue
        if gpt_record.get("status") == "SUCCESS":
            continue

        qwen_reason = parse_reason(qwen_record)
        gpt_reason = parse_reason(gpt_record)
        gpt_failed_targets = failed_targets(gpt_record)
        categories = classify_gpt_reason(gpt_reason, gpt_failed_targets)

        level_counter[level] += 1
        for category in categories:
            category_counter[category] += 1

        rows.append(
            {
                "task_id": task_id,
                "level": level,
                "task_path": qwen_record.get("task_path", ""),
                "qwen_status": qwen_record.get("status", ""),
                "gpt_status": gpt_record.get("status", ""),
                "qwen_reason": qwen_reason,
                "gpt_reason": gpt_reason,
                "gpt_failed_targets": gpt_failed_targets,
                "categories": categories,
            }
        )

    payload = {
        "input_files": {
            "qwen": str(QWEN_PATH.relative_to(PROJECT_ROOT)),
            "gpt": str(GPT_PATH.relative_to(PROJECT_ROOT)),
        },
        "summary": {
            "discordant_task_count": len(rows),
            "by_level": dict(sorted(level_counter.items())),
            "reason_categories": dict(category_counter.most_common()),
        },
        "tasks": rows,
    }
    JSON_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# L3 以上 qwen 通过但 GPT-5.4 未通过的 SPONGE 任务分析",
        "",
        "## 数据范围",
        "",
        f"- `qwen` 结果：`{QWEN_PATH.relative_to(PROJECT_ROOT)}`",
        f"- `GPT-5.4` 结果：`{GPT_PATH.relative_to(PROJECT_ROOT)}`",
        f"- 分析对象：`level >= L3` 且 `qwen = SUCCESS`、`GPT != SUCCESS` 的任务",
        f"- 任务数：`{len(rows)}`",
        "",
        "## 总体结论",
        "",
    ]

    if rows:
        lines.append(
            "- 这些不一致任务的共同点是：`qwen3-max` 更容易接受“workflow 基本合理且文件大体齐全”的结果，而 `GPT-5.4` 更强调任务协议是否被严格满足、是否完成了最终指定分析、以及结论是否有足够定量证据支撑。"
        )
        lines.append("")
        lines.append("## 数量分布")
        lines.append("")
        lines.append("| 维度 | 数量 |")
        lines.append("| --- | ---: |")
        for level, count in sorted(level_counter.items()):
            lines.append(f"| {level} | {count} |")
        for category, count in category_counter.most_common():
            lines.append(f"| {category} | {count} |")

        lines.extend(
            [
                "",
                "## 任务逐条分析",
                "",
                "| 任务 | Level | GPT 判失败的直接原因 | 反映出的 Judge 差异 |",
                "| --- | --- | --- | --- |",
            ]
        )

        for row in rows:
            direct_reason_parts = []
            if row["gpt_failed_targets"]:
                direct_reason_parts.append(f"未通过目标：{', '.join(row['gpt_failed_targets'])}")
            direct_reason_parts.append(shorten(row["gpt_reason"]))
            judge_diff = "；".join(row["categories"])
            lines.append(
                f"| `{row['task_id']}` | {row['level']} | {'；'.join(direct_reason_parts)} | {judge_diff} |"
            )

        lines.extend(["", "## 逐任务详细对比", ""])
        for row in rows:
            lines.extend(
                [
                    f"### `{row['task_id']}`",
                    "",
                    f"- `Level`：`{row['level']}`",
                    f"- `任务目录`：`{row['task_path']}`",
                    f"- `qwen` 结果：`{row['qwen_status']}`",
                    f"- `GPT-5.4` 结果：`{row['gpt_status']}`",
                    f"- `GPT 失败标签`：`{' / '.join(row['categories'])}`",
                    f"- `GPT 未通过目标`：`{', '.join(row['gpt_failed_targets']) if row['gpt_failed_targets'] else '无'}`",
                    f"- `qwen 通过理由`：{shorten(row['qwen_reason'], 420)}",
                    f"- `GPT 失败理由`：{shorten(row['gpt_reason'], 620)}",
                    "",
                ]
            )

        lines.extend(
            [
                "## 为什么二者判断不同",
                "",
                "- `qwen3-max` 更偏向整体可行性判断：只要 workflow 看起来科学合理、主要文件存在、结果叙述基本自洽，就更容易给出成功。",
                "- `GPT-5.4` 更强调严格完成度：它会额外检查任务是否完整做完，尤其是最后指定的分析步骤、`custom CV`、生产时长估计依据、以及是否严格遵循 staged workflow。",
                "- `GPT-5.4` 对过强结论更敏感：如果报告把有限证据夸大成“tight binding”或“稳定收敛”，GPT 更容易判失败。",
                "- `GPT-5.4` 也更在意显式证据：如果只说“分析了 potential energy/temperature”但没有给出足够数据支撑，它会认为验证链不完整。",
                "- 在这些不一致任务中，`GPT-5.4` 不是更关注领域常识本身，而是更关注“是否严格交付了用户要求的科学证据链”。",
            ]
        )

    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote: {JSON_PATH}")
    print(f"wrote: {REPORT_PATH}")


if __name__ == "__main__":
    main()
