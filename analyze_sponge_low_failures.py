import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path("/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results")
FILES = [
    ROOT / "benchmark_SPONGE_low_20260425_103535__judge_openai-gpt-5.4.json",
    ROOT / "benchmark_SPONGE_low_20260427_105939__judge_openai-gpt-5.4.json",
    ROOT / "benchmark_SPONGE_low_20260425_103535__judge_qwen3-max.json",
    ROOT / "benchmark_SPONGE_low_20260427_105939__judge_qwen3-max.json",
]


def parse_reason(record):
    raw = record.get("judge_raw_output", "")
    if not raw:
        return record.get("error_message", "")
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        payload = json.loads(raw[start:end] if start != -1 and end > 0 else raw)
        return str(payload.get("reason", ""))
    except Exception:
        return record.get("error_message", "")


def failed_targets(record):
    targets = []
    for item in record.get("checker_results", []):
        if isinstance(item, dict) and item.get("passed") is False:
            targets.append(str(item.get("file") or item.get("target") or item))
    return targets


def classify(text, targets):
    t = (text or "").lower()
    target_text = " ".join(targets).lower()
    if "httpsconnectionpool" in t or "ssl" in t or "no agent response" in t:
        return "工程/接口错误"
    if targets and any(target != "[]" for target in targets):
        return "输出文件缺失或hard_checker失败"
    if "not an actual task report" in t or "no actual molecular dynamics workflow details" in t:
        return "最终报告缺失或证据不足"
    if "custom cv" in t or "transition path" in t or "free energy" in t:
        return "专用分析指标未落实"
    if "radius of gyration" in t or "rmsd" in t or "hbond" in t or "potential energy" in t or "temperature" in t:
        return "后处理分析或验证不足"
    if "water environment" in t or "aqueous system" in t or "membrane environment was not actually modeled" in t:
        return "关键环境约束未满足"
    if "force-field limitation" in t or "non-standard residue" in t or "parameterization" in t or "phosphorylated" in t:
        return "参数化或体系建模失败"
    if "required" in t or "does not fulfill the original task" in t or "not fully satisfy the requested task" in t or "violates" in t:
        return "任务协议或步骤要求未满足"
    if "[]" in target_text:
        return "无有效产物"
    return "其他流程闭环失败"


def main():
    for path in FILES:
        data = json.loads(path.read_text(encoding="utf-8"))
        category_counter = Counter()
        level_counter = Counter()
        failed_targets_counter = Counter()
        checker_fail_tasks = 0
        judge_true_checker_false = 0
        examples = defaultdict(list)

        for task_id, record in data.items():
            if record.get("status") not in {"FAILED", "ERROR"}:
                continue

            level = record.get("level", "UNKNOWN")
            level_counter[level] += 1

            targets = failed_targets(record)
            for target in targets:
                failed_targets_counter[target] += 1
            if targets:
                checker_fail_tasks += 1
            if record.get("judge_success") is True and record.get("checker_all_passed") is False:
                judge_true_checker_false += 1

            reason = parse_reason(record)
            category = classify(reason, targets)
            category_counter[category] += 1
            if len(examples[category]) < 4:
                examples[category].append(task_id)

        print(f"FILE: {path.name}")
        print(f"failed_by_level: {dict(sorted(level_counter.items()))}")
        print(f"checker_fail_tasks: {checker_fail_tasks}")
        print(f"judge_true_checker_false: {judge_true_checker_false}")
        print("categories:")
        for category, count in category_counter.most_common():
            print(f"  - {category}: {count} | examples={examples[category]}")
        print("top_failed_targets:")
        for target, count in failed_targets_counter.most_common(8):
            print(f"  - {target}: {count}")
        print("---")


if __name__ == "__main__":
    main()
