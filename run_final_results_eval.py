import json
import sys
from pathlib import Path


ROOT = Path("/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark")
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "scripts"))

from check_benchmark_results import evaluate_record, load_records  # noqa: E402
from scripts.config import (  # noqa: E402
    Judge_model,
    QWEN_API,
    QWEN_BASE_URL,
    QWEN_MAX_model,
    requesty_api,
    requesty_base_url,
)


INPUT_FILES = [
    ROOT / "clean_results" / "benchmark_test_results_20260421_200116__converted_SPONGE.json",
    ROOT / "result" / "benchmark_SPONGE_20260425_103535.json",
    ROOT / "result" / "benchmark_SPONGE_low_20260425_103535.json",
    ROOT / "result" / "benchmark_SPONGE_low_20260427_105939.json",
    ROOT / "result" / "benchmark_SPONGE_lowest_20260425_103535.json",
    ROOT / "result" / "benchmark_SPONGE_lowest_20260427_105939.json",
]

JUDGES = [
    {
        "label": "qwen3-max",
        "model": QWEN_MAX_model,
        "api_key": QWEN_API,
        "base_url": QWEN_BASE_URL,
    },
    {
        "label": "openai-gpt-5.4",
        "model": Judge_model,
        "api_key": requesty_api,
        "base_url": requesty_base_url,
    },
]


def evaluate_one_file(input_path: Path, output_dir: Path):
    records = load_records(str(input_path))
    base_name = input_path.stem
    summaries = []

    for judge in JUDGES:
        results = {}
        stats = {"total": len(records), "success": 0, "failed": 0, "pending": 0, "error": 0}

        for record in records:
            record_key = record.get("benchmark_task_id", record.get("server_task_id", "unknown"))
            try:
                result = evaluate_record(
                    record,
                    judge_model=judge["model"],
                    judge_api_key=judge["api_key"],
                    judge_base_url=judge["base_url"],
                )
                result["judge_agent_label"] = judge["label"]
                result["judge_model"] = judge["model"]
                results[record_key] = result

                if result["status"] == "SUCCESS":
                    stats["success"] += 1
                elif result["status"] == "FAILED":
                    stats["failed"] += 1
                elif result["status"] == "PENDING":
                    stats["pending"] += 1
            except Exception as exc:
                stats["error"] += 1
                results[record_key] = {
                    "benchmark_task_id": record.get("benchmark_task_id", ""),
                    "server_task_id": record.get("server_task_id", ""),
                    "task_path": record.get("task_path", ""),
                    "task_name": record.get("task_name", ""),
                    "level": record.get("level", ""),
                    "llm_model": record.get("llm_model", "default"),
                    "success": False,
                    "status": "ERROR",
                    "error_message": str(exc),
                    "judge_agent_label": judge["label"],
                    "judge_model": judge["model"],
                }

        detail_output = output_dir / f"{base_name}__judge_{judge['label']}.json"
        with detail_output.open("w", encoding="utf-8") as file:
            json.dump(results, file, indent=4, ensure_ascii=False)

        completed = stats["total"] - stats["pending"] - stats["error"]
        summary = {
            "input_file": str(input_path),
            "output_file": str(detail_output),
            "judge_agent_label": judge["label"],
            "judge_model": judge["model"],
            "total": stats["total"],
            "success": stats["success"],
            "failed": stats["failed"],
            "pending": stats["pending"],
            "error": stats["error"],
            "success_rate": round((stats["success"] / stats["total"] * 100) if stats["total"] else 0.0, 2),
            "completed_success_rate": round((stats["success"] / completed * 100) if completed else 0.0, 2),
        }
        summaries.append(summary)
        print(f"done: {base_name} | judge={judge['label']} | success={stats['success']}/{stats['total']}")

    summary_output = output_dir / f"{base_name}__judge_summary.json"
    with summary_output.open("w", encoding="utf-8") as file:
        json.dump(summaries, file, indent=4, ensure_ascii=False)

    return summaries


def main():
    output_dir = ROOT / "final_results"
    output_dir.mkdir(parents=True, exist_ok=True)

    all_summaries = []
    for input_path in INPUT_FILES:
        all_summaries.extend(evaluate_one_file(input_path, output_dir))

    all_summary_path = output_dir / "all_judge_summaries.json"
    with all_summary_path.open("w", encoding="utf-8") as file:
        json.dump(all_summaries, file, indent=4, ensure_ascii=False)
    print(f"all_done: {all_summary_path}")


if __name__ == "__main__":
    main()
