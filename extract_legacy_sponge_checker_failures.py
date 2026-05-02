import json
from pathlib import Path


INPUT_PATH = Path(
    "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json"
)
OUTPUT_PATH = Path(
    "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/legacy_sponge_gpt_checker_failures.md"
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


def shorten(text, limit=200):
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def main():
    data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    rows = []

    for task_id, record in data.items():
        checker_results = record.get("checker_results", [])
        failed_targets = []
        for item in checker_results:
            if isinstance(item, dict) and item.get("passed") is False:
                failed_targets.append(str(item.get("file") or item.get("target") or item))

        if failed_targets:
            rows.append(
                {
                    "task_id": task_id,
                    "level": record.get("level", "UNKNOWN"),
                    "status": record.get("status", ""),
                    "judge_success": record.get("judge_success"),
                    "failed_targets": failed_targets,
                    "reason": extract_reason(record),
                }
            )

    rows.sort(key=lambda item: (int(item["level"][1:]) if item["level"].startswith("L") else 99, item["task_id"]))

    lines = [
        "# Legacy SPONGE + GPT-5.4 hard_checker 失败任务",
        "",
        f"- 数据源：`{INPUT_PATH}`",
        f"- 含 hard_checker 失败目标的任务数：`{len(rows)}`",
        "",
        "| 任务 | Level | 最终状态 | Judge 是否认为成功 | 未通过的目标 | 失败细节 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for row in rows:
        lines.append(
            f"| `{row['task_id']}` | {row['level']} | {row['status']} | {row['judge_success']} | "
            f"{'<br>'.join(row['failed_targets'])} | {shorten(row['reason'])} |"
        )

    OUTPUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"output: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
