import json
import re
from collections import Counter
from pathlib import Path


INPUT_PATH = Path(
    "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json"
)
OUTPUT_PATH = Path(
    "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/legacy_sponge_gpt_failure_table.md"
)


def extract_reason(record):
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


def classify_failure(record, reason):
    text = f"{record.get('agent_response', '')}\n{reason}".lower()
    failed_targets = []
    for item in record.get("checker_results", []):
        if isinstance(item, dict) and item.get("passed") is False:
            failed_targets.append(str(item.get("file") or item.get("target") or item))
    target_text = " ".join(failed_targets).lower()

    if record.get("status") == "ERROR":
        return "工程/接口报错", "任务执行链路不稳定，缺少异常恢复与失败后重试能力"
    if "task report content is missing" in text or "no evidence to evaluate" in text or "meta note" in text:
        return "最终报告缺失", "长链任务末端的结果汇总与结构化交付不稳定"
    if "tool execution failed" in text or "hard failure" in text:
        return "工具执行失败", "工具调用鲁棒性不足，遇到异常后无法恢复并继续推进"
    if "feasibility assessment" in text or "not feasible" in text or "fallback" in text or "would not satisfy the original" in text:
        return "可行性判断后中止", "能识别问题，但缺少在约束下继续完成任务的重规划能力"
    if "membrane" in text and ("physically inappropriate" in text or "orientation" in text or "topology" in text):
        return "体系设定不匹配", "缺少将生物物理先验转化为可执行替代方案的能力"
    if "radius of gyration analysis could not be completed" in text or "final analysis could not be completed" in text:
        return "后处理分析未完成", "前处理和模拟能推进，但分析链路与数据接口验证不足"
    if "custom cv" in text or "collective variable" in text:
        return "方法学要求未满足", "能完成通用流程，但难以落实任务指定的专用分析指标"
    if "not sufficiently rigorous" in text or "not independently substantiated" in text or "not sufficiently verified" in text:
        return "证据链不足", "会生成结论，但缺少定量证据、验证细节和可复核论证"
    if "production" in text and ("could not be independently verified" in text or "stage recognition" in text):
        return "生产阶段验证不足", "长流程状态跟踪与产物核验能力不足"
    if "[]" in target_text:
        return "无有效产物", "能够解释失败，但没有形成可交付的有效结果文件"
    return "综合性失败", "多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求"


def shorten(text, limit=140):
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 3] + "..."


def main():
    data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    failed_rows = []

    for task_id, record in data.items():
        if record.get("status") not in {"FAILED", "ERROR"}:
            continue
        reason = extract_reason(record)
        failure_type, weakness = classify_failure(record, reason)
        level = record.get("level", "UNKNOWN")
        failed_rows.append(
            {
                "task_id": task_id,
                "level": level,
                "failure_type": failure_type,
                "weakness": weakness,
                "reason": shorten(reason or record.get("error_message", "无详细原因")),
            }
        )

    failed_rows.sort(key=lambda item: (int(item["level"][1:]) if item["level"].startswith("L") else 99, item["task_id"]))
    counts = Counter(row["failure_type"] for row in failed_rows)

    lines = [
        "# Legacy SPONGE + GPT-5.4 失败任务表",
        "",
        f"- 数据源：`{INPUT_PATH}`",
        f"- 失败/报错任务数：`{len(failed_rows)}`",
        "",
        "## 类型统计",
        "",
        "| 失败类型 | 数量 |",
        "| --- | ---: |",
    ]
    for failure_type, count in counts.most_common():
        lines.append(f"| {failure_type} | {count} |")

    lines.extend([
        "",
        "## 全部失败任务表",
        "",
        "| 失败类型 | 代表任务 | 暴露能力短板 |",
        "| --- | --- | --- |",
    ])

    for row in failed_rows:
        task_ref = f"`{row['task_id']}` ({row['level']})"
        weakness = f"{row['weakness']}；示例原因：{row['reason']}"
        lines.append(f"| {row['failure_type']} | {task_ref} | {weakness} |")

    OUTPUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"output: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
