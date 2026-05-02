import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = THIS_DIR.parent

INPUT_PATH = PROJECT_ROOT / "final_clean_results" / "benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json"
OUTPUT_FIGURE = THIS_DIR / "legacy_sponge_gpt_failure_reasons_pie.png"
OUTPUT_MD = THIS_DIR / "legacy_sponge_gpt_failure_reasons_refined.md"
OUTPUT_JSON = THIS_DIR / "legacy_sponge_gpt_failure_reasons_refined.json"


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


def get_failed_targets(record):
    failed_targets = []
    for item in record.get("checker_results", []):
        if isinstance(item, dict) and item.get("passed") is False:
            failed_targets.append(str(item.get("file") or item.get("target") or item))
    return failed_targets


def classify_failure(record, reason, failed_targets):
    text = f"{record.get('agent_response', '')}\n{reason}".lower()
    target_text = " ".join(failed_targets).lower()

    if record.get("status") == "ERROR" or "httpsconnectionpool" in text or "no agent response" in text:
        return "工程/接口错误"
    if failed_targets and any(target != "[]" for target in failed_targets):
        return "输出文件缺失或未通过检查"
    if "not an actual task report" in text or "no actual molecular dynamics workflow details" in text:
        return "最终报告缺失或内容失真"
    if "no evidence" in text or "not independently substantiated" in text or "not sufficiently verified" in text:
        return "定量证据与结果验证不足"
    if "custom cv" in text or "collective variable" in text or "transition path" in text:
        return "专用分析指标未落实"
    if "radius of gyration" in text or "rmsd" in text or "hbond" in text:
        return "后处理分析不完整"
    if "feasibility assessment" in text or "does not constitute a completed" in text or "would not satisfy the original" in text:
        return "可行性判断后中止"
    if "membrane" in text and (
        "physically inappropriate" in text
        or "orientation" in text
        or "topology" in text
        or "parser capability" in text
        or "force-field limitation" in text
    ):
        return "体系设定或参数化不匹配"
    if "required" in text or "violates the explicit simulation protocol" in text or "does not fully satisfy the requested task" in text:
        return "任务协议或步骤要求未满足"
    if "[]" in target_text or "was not carried out" in text:
        return "无有效产物或任务未实际完成"
    return "流程闭环不完整"


def shorten(text, limit=120):
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 3] + "..."


def build_records():
    data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    rows = []
    for task_id, record in data.items():
        if record.get("status") not in {"FAILED", "ERROR"}:
            continue
        reason = extract_reason(record)
        failed_targets = get_failed_targets(record)
        category = classify_failure(record, reason, failed_targets)
        rows.append(
            {
                "task_id": task_id,
                "level": record.get("level", "UNKNOWN"),
                "status": record.get("status", ""),
                "judge_success": record.get("judge_success"),
                "checker_all_passed": record.get("checker_all_passed"),
                "failed_targets": failed_targets,
                "category": category,
                "reason": reason,
            }
        )
    return rows


def write_markdown(rows, counts):
    by_category = defaultdict(list)
    for row in rows:
        by_category[row["category"]].append(row)

    lines = [
        "# Legacy SPONGE + GPT-5.4 细化失败原因",
        "",
        f"- 数据源：`{INPUT_PATH.relative_to(PROJECT_ROOT)}`",
        f"- 失败/报错任务数：`{len(rows)}`",
        f"- 饼图：`{OUTPUT_FIGURE.name}`",
        "",
        "## 细化类型统计",
        "",
        "| 失败原因 | 数量 | 代表任务 |",
        "| --- | ---: | --- |",
    ]

    for category, count in counts.most_common():
        examples = ", ".join(f"`{row['task_id']}`" for row in by_category[category][:3])
        lines.append(f"| {category} | {count} | {examples} |")

    lines.extend(
        [
            "",
            "## 全部任务归类",
            "",
            "| 任务 | Level | 细化失败原因 | 说明 |",
            "| --- | --- | --- | --- |",
        ]
    )

    def level_key(value):
        return int(value[1:]) if value.startswith("L") else 99

    for row in sorted(rows, key=lambda item: (level_key(item["level"]), item["task_id"])):
        lines.append(
            f"| `{row['task_id']}` | {row['level']} | {row['category']} | {shorten(row['reason'] or '无详细原因')} |"
        )

    OUTPUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot_pie(counts):
    plt.style.use("seaborn-v0_8-whitegrid")
    labels = list(counts.keys())
    sizes = [counts[label] for label in labels]
    label_map = {
        "工程/接口错误": "Infrastructure or API Errors",
        "输出文件缺失或未通过检查": "Output Files Missing or Failed Checker",
        "最终报告缺失或内容失真": "Missing or Invalid Final Report",
        "定量证据与结果验证不足": "Insufficient Quantitative Evidence",
        "专用分析指标未落实": "Required Analysis Not Implemented",
        "后处理分析不完整": "Incomplete Post-processing",
        "可行性判断后中止": "Stopped After Feasibility Assessment",
        "体系设定或参数化不匹配": "System Setup or Parameterization Mismatch",
        "任务协议或步骤要求未满足": "Protocol or Step Requirements Unmet",
        "无有效产物或任务未实际完成": "No Valid Deliverables",
        "流程闭环不完整": "Workflow Not Fully Closed",
    }
    plot_labels = [label_map.get(label, label) for label in labels]
    colors = [
        "#4C78A8",
        "#F58518",
        "#54A24B",
        "#E45756",
        "#72B7B2",
        "#B279A2",
        "#FF9DA6",
        "#9D755D",
        "#BAB0AC",
    ][: len(labels)]

    fig, ax = plt.subplots(figsize=(12, 8))
    _, _, autotexts = ax.pie(
        sizes,
        labels=plot_labels,
        autopct=lambda pct: f"{pct:.1f}%\n(n={round(pct * sum(sizes) / 100)})",
        startangle=90,
        counterclock=False,
        colors=colors,
        wedgeprops={"edgecolor": "white", "linewidth": 1.2},
        textprops={"fontsize": 10},
        pctdistance=0.75,
        labeldistance=1.08,
    )

    for text in autotexts:
        text.set_fontsize(9)
        text.set_weight("bold")

    ax.set_title(
        "Legacy SPONGE Failures Under GPT-5.4 Judge\nRefined Failure Reasons",
        fontsize=16,
        fontweight="bold",
        pad=18,
    )
    ax.axis("equal")
    fig.tight_layout()
    fig.savefig(OUTPUT_FIGURE, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    rows = build_records()
    counts = Counter(row["category"] for row in rows)
    OUTPUT_JSON.write_text(
        json.dumps({"counts": counts, "rows": rows}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_markdown(rows, counts)
    plot_pie(counts)
    print(f"wrote: {OUTPUT_FIGURE.relative_to(PROJECT_ROOT)}")
    print(f"wrote: {OUTPUT_MD.relative_to(PROJECT_ROOT)}")
    print(f"wrote: {OUTPUT_JSON.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
