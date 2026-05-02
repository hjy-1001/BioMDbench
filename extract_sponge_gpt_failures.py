import json
from pathlib import Path


INPUT_PATH = Path(
    "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json"
)


def extract_reason(record):
    raw = record.get("judge_raw_output", "")
    if not raw:
        return ""
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        payload = json.loads(raw[start:end] if start != -1 and end > 0 else raw)
        return payload.get("reason", "")
    except Exception:
        return ""


def main():
    data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    for task_id, record in data.items():
        if record.get("status") not in {"FAILED", "ERROR"}:
            continue

        failed_targets = []
        for item in record.get("checker_results", []):
            if isinstance(item, dict) and item.get("passed") is False:
                failed_targets.append(item.get("file") or item.get("target") or str(item))

        print(f"TASK: {task_id}")
        print(f"STATUS: {record.get('status')}")
        print(f"LEVEL: {record.get('level')}")
        print(f"JUDGE_SUCCESS: {record.get('judge_success')}")
        print(f"CHECKER_ALL_PASSED: {record.get('checker_all_passed')}")
        print(f"FAILED_TARGETS: {failed_targets}")
        print(f"REASON: {extract_reason(record)}")
        print("---")


if __name__ == "__main__":
    main()
