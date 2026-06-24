import json
import sys
import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "scripts"))
sys.path.append(str(Path(__file__).resolve().parent))

from check_benchmark_results import evaluate_record, load_records  # noqa: E402
from scripts.config import (  # noqa: E402
    Judge_model,
    QWEN_API,
    QWEN_BASE_URL,
    QWEN_MAX_model,
    requesty_api,
    requesty_base_url,
)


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


def repo_relative(path: Path):
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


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
            "input_file": repo_relative(input_path),
            "output_file": repo_relative(detail_output),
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
    parser = argparse.ArgumentParser(
        description="Evaluate benchmark submission JSON files with Qwen3-Max and GPT-5.4 judges."
    )
    parser.add_argument(
        "--input_json",
        action="append",
        type=Path,
        help="Submission JSON to evaluate. May be passed multiple times.",
    )
    parser.add_argument(
        "--output_dir",
        type=Path,
        default=None,
        help="Directory for judged output JSON files. Defaults to an evaluated/ folder next to the first input JSON.",
    )
    args = parser.parse_args()

    if not args.input_json:
        parser.error("--input_json is required.")
    input_files = args.input_json
    output_dir = args.output_dir or (input_files[0].parent / "evaluated")
    output_dir.mkdir(parents=True, exist_ok=True)

    all_summaries = []
    for input_path in input_files:
        all_summaries.extend(evaluate_one_file(input_path, output_dir))

    all_summary_path = output_dir / "all_judge_summaries.json"
    with all_summary_path.open("w", encoding="utf-8") as file:
        json.dump(all_summaries, file, indent=4, ensure_ascii=False)
    print(f"all_done: {all_summary_path}")


if __name__ == "__main__":
    main()
