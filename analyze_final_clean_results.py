import json
import re
from collections import Counter
from pathlib import Path


ROOT = Path("/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark")
DATA_DIR = ROOT / "final_clean_results"
OUTPUT_MD = DATA_DIR / "failure_and_judge_analysis.md"

DATASETS = [
    {
        "label": "SPONGE_legacy_converted",
        "toolbox": "SPONGE",
        "agent_model": "qwen",
        "qwen": "benchmark_test_results_20260421_200116__converted_SPONGE__judge_qwen3-max.json",
        "gpt": "benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json",
    },
    {
        "label": "SPONGE_L4_L5",
        "toolbox": "SPONGE",
        "agent_model": "qwen",
        "qwen": "benchmark_SPONGE_20260425_103535__judge_qwen3-max.json",
        "gpt": "benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json",
    },
    {
        "label": "SPONGE_low_L0_L3",
        "toolbox": "SPONGE_low",
        "agent_model": "qwen-235b",
        "qwen": "benchmark_SPONGE_low_20260425_103535__judge_qwen3-max.json",
        "gpt": "benchmark_SPONGE_low_20260425_103535__judge_openai-gpt-5.4.json",
    },
    {
        "label": "SPONGE_low_L4_L6",
        "toolbox": "SPONGE_low",
        "agent_model": "qwen-235b",
        "qwen": "benchmark_SPONGE_low_20260427_105939__judge_qwen3-max.json",
        "gpt": "benchmark_SPONGE_low_20260427_105939__judge_openai-gpt-5.4.json",
    },
    {
        "label": "SPONGE_lowest_L0_L3",
        "toolbox": "SPONGE_lowest",
        "agent_model": "qwen-32b",
        "qwen": "benchmark_SPONGE_lowest_20260425_103535__judge_qwen3-max.json",
        "gpt": "benchmark_SPONGE_lowest_20260425_103535__judge_openai-gpt-5.4.json",
    },
    {
        "label": "SPONGE_lowest_L4_L6",
        "toolbox": "SPONGE_lowest",
        "agent_model": "qwen-32b",
        "qwen": "benchmark_SPONGE_lowest_20260427_105939__judge_qwen3-max.json",
        "gpt": "benchmark_SPONGE_lowest_20260427_105939__judge_openai-gpt-5.4.json",
    },
]

STOPWORDS = {
    "the", "and", "that", "this", "with", "from", "were", "was", "are", "for", "not", "but", "has",
    "have", "had", "its", "into", "their", "they", "than", "then", "them", "which", "would", "could",
    "should", "there", "about", "because", "while", "only", "also", "does", "did", "been", "being",
    "after", "before", "over", "under", "such", "more", "most", "some", "any", "all", "one", "two",
    "three", "into", "onto", "upon", "task", "report", "results", "result", "output", "outputs",
    "files", "file", "generated", "successful", "success", "failure", "failed", "judge", "system",
    "workflow", "scientifically", "sound", "self", "consistent", "process", "because", "based",
}


def load_json(name: str):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def is_success(record):
    return record.get("status") == "SUCCESS"


def bool_or_false(value):
    return bool(value) if isinstance(value, bool) else False


def extract_reason(record):
    reason = record.get("judge_reason")
    if reason:
        return str(reason).strip()

    raw = record.get("judge_raw_output", "")
    if not raw:
        return ""

    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        payload = json.loads(raw[start:end] if start != -1 and end > 0 else raw)
        return str(payload.get("reason", "")).strip()
    except Exception:
        return ""


def reason_tags(reason_text: str):
    text = reason_text.lower()
    tags = []
    if any(word in text for word in ["missing", "not provide", "no evidence", "lack", "absent", "not include"]):
        tags.append("缺少关键证据/文件")
    if any(word in text for word in ["incomplete", "partial", "not fully", "intermediate", "partially"]):
        tags.append("流程只完成部分步骤")
    if any(word in text for word in ["error", "failed", "unable", "could not", "invalid", "exception"]):
        tags.append("执行或参数错误")
    if any(word in text for word in ["contradiction", "inconsistent", "not self-consistent"]):
        tags.append("报告自洽性不足")
    if any(word in text for word in ["scientific", "unsound", "not appropriate", "not reasonable"]):
        tags.append("科学合理性存疑")
    return tags or ["其它/描述不足"]


def normalize_target(item):
    if not isinstance(item, dict):
        return str(item)
    for key in ["target", "path", "file", "file_path", "expected_target", "name"]:
        if item.get(key):
            return str(item[key])
    return json.dumps(item, ensure_ascii=False)


def is_checker_failed(item):
    if not isinstance(item, dict):
        return False
    if "passed" in item:
        return not bool(item["passed"])
    status = str(item.get("status", "")).upper()
    return "FAIL" in status or "ERROR" in status


def usable_generated_files(record):
    files = record.get("generated_files", [])
    if not isinstance(files, list):
        return []
    cleaned = []
    for item in files:
        text = str(item).strip()
        if text and text not in {"[]", "[ ]"}:
            cleaned.append(text)
    return cleaned


def shorten(text: str, limit: int = 180):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[: limit - 3] + "..."


def top_keywords(texts, limit=10):
    counter = Counter()
    for text in texts:
        words = re.findall(r"[a-zA-Z][a-zA-Z_-]{3,}", text.lower())
        for word in words:
            if word not in STOPWORDS:
                counter[word] += 1
    return counter.most_common(limit)


def build_pairs():
    pairs = []
    for dataset in DATASETS:
        qwen_records = load_json(dataset["qwen"])
        gpt_records = load_json(dataset["gpt"])
        for key in sorted(set(qwen_records) | set(gpt_records)):
            q = qwen_records.get(key, {})
            g = gpt_records.get(key, {})
            level = q.get("level") or g.get("level") or "UNKNOWN"
            pair = {
                "id": key,
                "dataset": dataset["label"],
                "toolbox": dataset["toolbox"],
                "agent_model": dataset["agent_model"],
                "level": level,
                "task_path": q.get("task_path") or g.get("task_path") or "",
                "qwen": q,
                "gpt": g,
            }
            pairs.append(pair)
    return pairs


def summarize_failures(pairs):
    robust_failures = [pair for pair in pairs if not is_success(pair["qwen"]) and not is_success(pair["gpt"])]
    by_toolbox = Counter(pair["toolbox"] for pair in robust_failures)
    by_level = Counter(pair["level"] for pair in robust_failures)
    tag_counter = Counter()
    checker_target_counter = Counter()
    reason_texts = []
    failure_modes = Counter()

    for pair in robust_failures:
        q, g = pair["qwen"], pair["gpt"]
        q_judge = bool_or_false(q.get("judge_success"))
        g_judge = bool_or_false(g.get("judge_success"))
        q_checker = bool_or_false(q.get("checker_all_passed"))
        g_checker = bool_or_false(g.get("checker_all_passed"))

        if q.get("status") in {"ERROR", "PENDING"} or g.get("status") in {"ERROR", "PENDING"}:
            failure_modes["存在 ERROR/PENDING"] += 1
        elif not q_judge and not g_judge:
            failure_modes["两个 Judge 都直接判失败"] += 1
        elif (q_judge or g_judge) and not (q_checker or g_checker):
            failure_modes["Judge 有成功判定，但 hard_checker 卡住"] += 1
        else:
            failure_modes["Judge/Checker 混合因素"] += 1

        for record in [q, g]:
            reason = extract_reason(record)
            if reason:
                reason_texts.append(reason)
                for tag in reason_tags(reason):
                    tag_counter[tag] += 1
            for item in record.get("checker_results", []):
                if is_checker_failed(item):
                    checker_target_counter[normalize_target(item)] += 1

    return {
        "robust_failures": robust_failures,
        "by_toolbox": by_toolbox,
        "by_level": by_level,
        "tag_counter": tag_counter,
        "checker_target_counter": checker_target_counter,
        "reason_keywords": top_keywords(reason_texts),
        "failure_modes": failure_modes,
    }


def summarize_disagreements(pairs):
    final_disagreements = []
    masked_judge_disagreements = []
    by_toolbox = Counter()
    by_level = Counter()
    cause_counter = Counter()

    for pair in pairs:
        q, g = pair["qwen"], pair["gpt"]
        q_success = is_success(q)
        g_success = is_success(g)
        q_judge = bool_or_false(q.get("judge_success"))
        g_judge = bool_or_false(g.get("judge_success"))
        q_checker = bool_or_false(q.get("checker_all_passed"))
        g_checker = bool_or_false(g.get("checker_all_passed"))

        if q_success != g_success:
            by_toolbox[pair["toolbox"]] += 1
            by_level[pair["level"]] += 1
            if q_judge != g_judge and q_checker == g_checker:
                cause = "Judge 严格度差异"
            elif q_judge == g_judge and q_checker != g_checker:
                cause = "generated_files 列表不同，导致 hard_checker 结果不同"
            elif q_judge != g_judge and q_checker != g_checker:
                cause = "Judge 与 hard_checker 都有分歧"
            else:
                cause = "状态差异，但直接原因不单一"
            cause_counter[cause] += 1
            final_disagreements.append({
                "id": pair["id"],
                "toolbox": pair["toolbox"],
                "agent_model": pair["agent_model"],
                "level": pair["level"],
                "cause": cause,
                "qwen_status": q.get("status", ""),
                "gpt_status": g.get("status", ""),
                "qwen_judge_success": q_judge,
                "gpt_judge_success": g_judge,
                "qwen_checker_all_passed": q_checker,
                "gpt_checker_all_passed": g_checker,
                "qwen_reason": shorten(extract_reason(q)),
                "gpt_reason": shorten(extract_reason(g)),
            })
        elif q_judge != g_judge:
            masked_judge_disagreements.append({
                "id": pair["id"],
                "toolbox": pair["toolbox"],
                "agent_model": pair["agent_model"],
                "level": pair["level"],
                "qwen_status": q.get("status", ""),
                "gpt_status": g.get("status", ""),
                "qwen_judge_success": q_judge,
                "gpt_judge_success": g_judge,
                "qwen_checker_all_passed": q_checker,
                "gpt_checker_all_passed": g_checker,
            })

    return {
        "final_disagreements": final_disagreements,
        "masked_judge_disagreements": masked_judge_disagreements,
        "by_toolbox": by_toolbox,
        "by_level": by_level,
        "cause_counter": cause_counter,
    }


def summarize_lowest(pairs):
    lowest_pairs = [pair for pair in pairs if pair["toolbox"] == "SPONGE_lowest"]
    reason_texts = []
    reason_tag_counter = Counter()
    checker_target_counter = Counter()
    level_counter = Counter()
    q_judge_true = 0
    g_judge_true = 0
    q_effective_checker_true = 0
    g_effective_checker_true = 0
    q_placeholder_checker_pass = 0
    g_placeholder_checker_pass = 0
    pending_or_error = 0

    examples = []
    for pair in lowest_pairs:
        q, g = pair["qwen"], pair["gpt"]
        level_counter[pair["level"]] += 1
        q_judge_true += int(bool_or_false(q.get("judge_success")))
        g_judge_true += int(bool_or_false(g.get("judge_success")))
        q_usable = usable_generated_files(q)
        g_usable = usable_generated_files(g)
        q_effective_checker_true += int(bool_or_false(q.get("checker_all_passed")) and bool(q_usable))
        g_effective_checker_true += int(bool_or_false(g.get("checker_all_passed")) and bool(g_usable))
        q_placeholder_checker_pass += int(bool_or_false(q.get("checker_all_passed")) and not q_usable)
        g_placeholder_checker_pass += int(bool_or_false(g.get("checker_all_passed")) and not g_usable)
        if q.get("status") in {"ERROR", "PENDING"} or g.get("status") in {"ERROR", "PENDING"}:
            pending_or_error += 1

        for record in [q, g]:
            reason = extract_reason(record)
            if reason:
                reason_texts.append(reason)
                for tag in reason_tags(reason):
                    reason_tag_counter[tag] += 1
            for item in record.get("checker_results", []):
                if is_checker_failed(item):
                    checker_target_counter[normalize_target(item)] += 1

        if len(examples) < 6:
            examples.append({
                "id": pair["id"],
                "level": pair["level"],
                "qwen_reason": shorten(extract_reason(q)),
                "gpt_reason": shorten(extract_reason(g)),
            })

    return {
        "count": len(lowest_pairs),
        "level_counter": level_counter,
        "q_judge_true": q_judge_true,
        "g_judge_true": g_judge_true,
        "q_effective_checker_true": q_effective_checker_true,
        "g_effective_checker_true": g_effective_checker_true,
        "q_placeholder_checker_pass": q_placeholder_checker_pass,
        "g_placeholder_checker_pass": g_placeholder_checker_pass,
        "pending_or_error": pending_or_error,
        "reason_tag_counter": reason_tag_counter,
        "reason_keywords": top_keywords(reason_texts),
        "checker_target_counter": checker_target_counter,
        "examples": examples,
    }


def format_counter_table(counter, headers):
    lines = [f"| {headers[0]} | {headers[1]} |", f"| --- | ---: |"]
    for key, value in counter:
        lines.append(f"| {key} | {value} |")
    return "\n".join(lines)


def build_markdown(pairs, failure_summary, disagreement_summary, lowest_summary):
    total_pairs = len(pairs)
    both_success = sum(1 for pair in pairs if is_success(pair["qwen"]) and is_success(pair["gpt"]))
    robust_failures = len(failure_summary["robust_failures"])
    final_disagreements = disagreement_summary["final_disagreements"]
    masked_disagreements = disagreement_summary["masked_judge_disagreements"]

    lines = [
        "# Final Clean Results Analysis",
        "",
        f"- 分析对象：`final_clean_results` 中 6 组结果文件，两位 Judge 分别为 `qwen3-max` 和 `openai/gpt-5.4`。",
        f"- 任务配对总数：`{total_pairs}`",
        f"- 两个 Judge 都判成功的任务数：`{both_success}`",
        f"- 两个 Judge 都未给出成功结果的任务数：`{robust_failures}`",
        f"- 最终结论不一致的任务数：`{len(final_disagreements)}`",
        f"- 仅 Judge 结论不一致但最终都没过的任务数：`{len(masked_disagreements)}`",
        "",
        "## 1. 失败任务的特点和共性",
        "",
        "### 1.1 两个 Judge 都失败的任务分布",
        "",
        format_counter_table(failure_summary["by_toolbox"].most_common(), ("Toolbox", "Count")),
        "",
        format_counter_table(
            sorted(failure_summary["by_level"].items(), key=lambda item: int(item[0][1:])),
            ("Level", "Count"),
        ),
        "",
        "### 1.2 主要失败模式",
        "",
        format_counter_table(failure_summary["failure_modes"].most_common(), ("Failure Mode", "Count")),
        "",
        "### 1.3 高频失败标签",
        "",
        format_counter_table(failure_summary["tag_counter"].most_common(), ("Tag", "Count")),
        "",
        "### 1.4 失败原因中的高频关键词",
        "",
        format_counter_table(failure_summary["reason_keywords"], ("Keyword", "Count")),
        "",
        "### 1.5 hard_checker 最常卡住的目标",
        "",
        format_counter_table(failure_summary["checker_target_counter"].most_common(12), ("Target", "Count")),
        "",
        "### 1.6 归纳结论",
        "",
        "- 失败任务最集中在 `SPONGE_lowest`，其次是 `SPONGE_low`，说明 agent 模型能力下降后，Judge 和 hard_checker 都更难同时放行。",
        "- 从 level 分布看，失败并不只出现在高难度任务；低模型能力下，`L0-L3` 这类本应更基础的任务也会稳定失败，说明问题不只是难度提升，而是整体执行质量下降。",
        "- 两个 Judge 都失败的任务里，最高频模式是“两个 Judge 直接判失败”，说明很多任务在文本报告层面就已经无法证明任务完成，而不是仅仅被 hard_checker 补刀。",
        "- 高频失败标签集中在“缺少关键证据/文件”“流程只完成部分步骤”“执行或参数错误”，表明常见问题是：报告只描述了计划或中间步骤，没有交付足够可信的最终产物。",
        "- hard_checker 的失败目标往往是目录、通配符路径或额外辅助文件，这说明部分任务即使主流程完成，Judge 产出的 `generated_files` 也可能写得过宽、过窄或包含并不存在的目标。",
        "",
        "## 2. GPT-5.4 和 qwen3-max 不一致的任务",
        "",
        "### 2.1 最终结论不一致的分布",
        "",
        format_counter_table(disagreement_summary["by_toolbox"].most_common(), ("Toolbox", "Count")),
        "",
        format_counter_table(
            sorted(disagreement_summary["by_level"].items(), key=lambda item: int(item[0][1:])),
            ("Level", "Count"),
        ),
        "",
        "### 2.2 分歧原因分类",
        "",
        format_counter_table(disagreement_summary["cause_counter"].most_common(), ("Cause", "Count")),
        "",
    ]

    if final_disagreements:
        lines.extend([
            "### 2.3 具体不一致任务",
            "",
            "| Task | Toolbox | Level | qwen3-max | GPT-5.4 | Cause |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for item in final_disagreements:
            lines.append(
                f"| {item['id']} | {item['toolbox']} | {item['level']} | {item['qwen_status']} | {item['gpt_status']} | {item['cause']} |"
            )
        lines.extend([
            "",
            "### 2.4 这些分歧任务的特性",
            "",
            "- 最常见的情况是 `qwen3-max` 给出 `SUCCESS`，但 `GPT-5.4` 给出 `FAILED/ERROR`，说明 GPT-5.4 整体更严格，尤其对“报告是否真的证明完成任务”更敏感。",
            "- 分歧多数集中在 `SPONGE` 和 `SPONGE_low`，而不是 `SPONGE_lowest`；后者通常两个 Judge 都直接失败，没有太多“可争议”的边界案例。",
            "- 这类任务往往不是完全没有结果，而是处在“有一定产物、但证据链不够扎实”的灰区，例如：报告声称完成了复杂流程，但没有充分展示关键检查点，或者 `generated_files` 选择与实际产物不完全对齐。",
            "- 如果分歧原因是 `generated_files` 列表不同，说明两个 Judge 对“哪些文件才算最终交付物”的理解不同，这会进一步放大 hard_checker 的差异。",
        ])

    if masked_disagreements:
        lines.extend([
            "",
            "### 2.5 被 hard_checker 掩盖的 Judge 分歧",
            "",
            f"- 还有 `{len(masked_disagreements)}` 个任务虽然最终都没过，但两位 Judge 的 `judge_success` 已经不同，说明文本判断层面已经存在明显差异，只是最后都被 checker 拦住了。",
        ])

    lines.extend([
        "",
        "## 3. 为什么所有 SPONGE_lowest 都失败",
        "",
        f"- `SPONGE_lowest` 总任务数：`{lowest_summary['count']}`",
        f"- `qwen3-max` 给出 `judge_success=True` 的次数：`{lowest_summary['q_judge_true']}`",
        f"- `GPT-5.4` 给出 `judge_success=True` 的次数：`{lowest_summary['g_judge_true']}`",
        f"- `qwen3-max` 在“有实际 generated_files”前提下 `checker_all_passed=True` 的次数：`{lowest_summary['q_effective_checker_true']}`",
        f"- `GPT-5.4` 在“有实际 generated_files”前提下 `checker_all_passed=True` 的次数：`{lowest_summary['g_effective_checker_true']}`",
        f"- `qwen3-max` 出现“checker 通过但 generated_files 为空/占位符”的次数：`{lowest_summary['q_placeholder_checker_pass']}`",
        f"- `GPT-5.4` 出现“checker 通过但 generated_files 为空/占位符”的次数：`{lowest_summary['g_placeholder_checker_pass']}`",
        f"- 含 `ERROR/PENDING` 的任务数：`{lowest_summary['pending_or_error']}`",
        "",
        "### 3.1 失败标签",
        "",
        format_counter_table(lowest_summary["reason_tag_counter"].most_common(), ("Tag", "Count")),
        "",
        "### 3.2 原因高频关键词",
        "",
        format_counter_table(lowest_summary["reason_keywords"], ("Keyword", "Count")),
        "",
        "### 3.3 hard_checker 常见失败目标",
        "",
        format_counter_table(lowest_summary["checker_target_counter"].most_common(10), ("Target", "Count")),
        "",
        "### 3.4 level 分布",
        "",
        format_counter_table(
            sorted(lowest_summary["level_counter"].items(), key=lambda item: int(item[0][1:])),
            ("Level", "Count"),
        ),
        "",
        "### 3.5 解释",
        "",
        "- `SPONGE_lowest` 的问题不是“Judge 太严格”，因为两位 Judge 对它都几乎没有放行；也就是说，失败是 agent 质量本身导致的，不是评委口味问题。",
        "- 表面上一些记录会出现 `checker_all_passed=True`，但追到原始字段会发现它们往往没有任何有效 `generated_files`，甚至只返回了占位符 `[]`。这类“checker 通过”只是因为没有实际可检目标，不代表任务真的完成。",
        "- 它的典型特征是：报告内容更像流程描述或模糊总结，缺少足够可信的完成证据；即使有输出，也经常是中间产物，难以支撑完整任务完成的结论。",
        "- 这类结果经常伴随“流程不完整”“关键文件/证据缺失”“执行细节或参数错误”等标签，说明 `qwen-32b` 在这批任务上更容易在复杂多步骤流程中掉链子。",
        "- 和 `SPONGE_low` 相比，`SPONGE_lowest` 几乎没有形成可争议的边界样本，而是稳定地落在‘两个 Judge 都不买账’的区间，因此整体成功率被压到 0%。",
        "",
        "### 3.6 示例任务",
        "",
    ])

    for item in lowest_summary["examples"]:
        lines.extend([
            f"- `{item['id']}` ({item['level']})",
            f"  - qwen3-max: {item['qwen_reason'] or '无 reason'}",
            f"  - GPT-5.4: {item['gpt_reason'] or '无 reason'}",
        ])

    lines.extend([
        "",
        "## 4. 总结",
        "",
        "- `SPONGE` 仍然是三组里最稳定的 agent，尤其在 `qwen3-max` Judge 下表现最好。",
        "- `SPONGE_low` 处在边界区：有一部分任务能过，但对 Judge 的严格程度非常敏感。",
        "- `SPONGE_lowest` 不是“差一点”，而是整体证据链、执行完整性和结果可验证性都明显不足，因此在两位 Judge 下都全败。",
    ])

    return "\n".join(lines) + "\n"


def main():
    pairs = build_pairs()
    failure_summary = summarize_failures(pairs)
    disagreement_summary = summarize_disagreements(pairs)
    lowest_summary = summarize_lowest(pairs)

    markdown = build_markdown(pairs, failure_summary, disagreement_summary, lowest_summary)
    OUTPUT_MD.write_text(markdown, encoding="utf-8")
    print(f"report: {OUTPUT_MD}")


if __name__ == "__main__":
    main()
