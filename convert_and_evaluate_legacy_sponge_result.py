import argparse
import concurrent.futures
import contextlib
import io
import json
import logging
import os
import sys
from datetime import datetime


ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.append(ROOT)
sys.path.append(os.path.join(ROOT, "scripts"))

import benchmark  # noqa: E402
from benchmark import create_logged_in_client, evaluate_benchmark_task  # noqa: E402
from config import (  # noqa: E402
    Judge_model,
    QWEN_API,
    QWEN_BASE_URL,
    QWEN_MAX_model,
    requesty_api,
    requesty_base_url,
)


benchmark.logger.setLevel(logging.WARNING)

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

MAX_EVAL_WORKERS = 6


def load_legacy_results(input_json):
    with open(input_json, "r", encoding="utf-8") as file:
        return json.load(file)


def build_task_path(task_id):
    level, task_name = task_id.split("-", 1)
    return os.path.join(ROOT, level, task_name)


def convert_legacy_results(legacy_data, toolbox="SPONGE"):
    converted = {}
    converted_at = datetime.now().isoformat()

    for level, level_data in legacy_data.items():
        if not isinstance(level_data, dict):
            continue
        tasks = level_data.get("tasks", {})
        for task_id, record in tasks.items():
            level_name, task_name = task_id.split("-", 1)
            converted[f"{toolbox}__{task_id}"] = {
                "benchmark_task_id": f"{toolbox}__{task_id}",
                "base_task_id": task_id,
                "success": record.get("success", False),
                "status": record.get("status", "UNKNOWN"),
                "submission_time": "",
                "finish_time": "",
                "duration": record.get("duration", 0),
                "server_task_id": record.get("server_task_id", ""),
                "task_path": build_task_path(task_id),
                "task_name": task_name,
                "level": level_name,
                "toolbox": toolbox,
                "llm_model": record.get("llm_model", "default"),
                "levels_scope": [level_name],
                "file_ids": [],
                "uploaded_files": [],
                "error_message": "",
                "message_count": 0,
                "server_is_thinking": False,
                "server_completed": record.get("status") == "SUCCESS",
                "server_completed_time": converted_at if record.get("status") == "SUCCESS" else "",
                "last_checked_time": converted_at,
                "monitor_error": "",
                "legacy_agent_response": record.get("agent_response", ""),
                "legacy_judge_success": record.get("judge_success", False),
                "legacy_checker_all_passed": record.get("checker_all_passed", False),
                "source_level": level,
            }
    return converted


def evaluate_single_record(benchmark_task_id, record, judge, input_json, converted_output):
    task_id = record["base_task_id"]
    agent_response = record.get("legacy_agent_response", "")
    base = {
        "benchmark_task_id": benchmark_task_id,
        "server_task_id": record.get("server_task_id", ""),
        "task_path": record["task_path"],
        "task_name": record["task_name"],
        "level": record["level"],
        "toolbox": record["toolbox"],
        "llm_model": record["llm_model"],
        "judge_agent_label": judge["label"],
        "judge_model": judge["model"],
        "judge_base_url": judge["base_url"],
        "source_result_json": input_json,
        "converted_result_json": converted_output,
        "completed": True,
        "is_thinking": False,
        "message_count": 0,
    }

    try:
        if not agent_response:
            raise ValueError(f"No agent response found for task {task_id}")

        with contextlib.redirect_stdout(io.StringIO()):
            evaluation = evaluate_benchmark_task(
                task_id=record.get("server_task_id", ""),
                task_dir=record["task_path"],
                agent_response=agent_response,
                judge_llm_model=judge["model"],
                judge_api_key=judge["api_key"],
                judge_base_url=judge["base_url"],
            )

        judge_reason = ""
        try:
            raw = evaluation.get("judge_raw_output", "")
            start = raw.find("{")
            end = raw.rfind("}") + 1
            parsed = json.loads(raw[start:end] if start != -1 and end != 0 else raw)
            judge_reason = parsed.get("reason", "")
        except Exception:
            judge_reason = ""

        base.update({
            "success": evaluation["success"],
            "status": "SUCCESS" if evaluation["success"] else "FAILED",
            "agent_response": evaluation["agent_response"],
            "judge_success": evaluation["judge_success"],
            "checker_all_passed": evaluation["checker_all_passed"],
            "generated_files": evaluation["generated_files"],
            "checker_results": evaluation["checker_results"],
            "judge_raw_output": evaluation["judge_raw_output"],
            "judge_reason": judge_reason,
        })
        return benchmark_task_id, base, None
    except Exception as exc:
        base.update({
            "success": False,
            "status": "ERROR",
            "error_message": str(exc),
        })
        return benchmark_task_id, base, str(exc)


def evaluate_converted_results(converted_results, input_json, output_dir):
    summary = []

    source_name = os.path.splitext(os.path.basename(input_json))[0]
    converted_output = os.path.join(output_dir, f"{source_name}__converted_SPONGE.json")
    with open(converted_output, "w", encoding="utf-8") as file:
        json.dump(converted_results, file, indent=4, ensure_ascii=False)

    for judge in JUDGES:
        # Refresh JWT so hard_checker always uses a valid server token.
        create_logged_in_client()
        results = {}
        stats = {
            "total": len(converted_results),
            "success": 0,
            "failed": 0,
            "pending": 0,
            "error": 0,
        }
        output_json = os.path.join(
            output_dir,
            f"{source_name}__judge_{judge['label'].replace('/', '_')}.json",
        )

        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_EVAL_WORKERS) as executor:
            future_map = {
                executor.submit(
                    evaluate_single_record,
                    benchmark_task_id,
                    record,
                    judge,
                    input_json,
                    converted_output,
                ): benchmark_task_id
                for benchmark_task_id, record in converted_results.items()
            }

            processed_count = 0
            for future in concurrent.futures.as_completed(future_map):
                benchmark_task_id, result, _error_message = future.result()
                results[benchmark_task_id] = result
                processed_count += 1

                if result["status"] == "SUCCESS":
                    stats["success"] += 1
                elif result["status"] == "FAILED":
                    stats["failed"] += 1
                elif result["status"] == "PENDING":
                    stats["pending"] += 1
                elif result["status"] == "ERROR":
                    stats["error"] += 1

                if processed_count % 5 == 0 or processed_count == stats["total"]:
                    with open(output_json, "w", encoding="utf-8") as file:
                        json.dump(results, file, indent=4, ensure_ascii=False)
                    print(
                        f"[{judge['label']}] processed {processed_count}/{stats['total']} "
                        f"(success={stats['success']}, failed={stats['failed']}, error={stats['error']})",
                        flush=True,
                    )

        with open(output_json, "w", encoding="utf-8") as file:
            json.dump(results, file, indent=4, ensure_ascii=False)

        summary.append({
            "source_result_json": input_json,
            "converted_result_json": converted_output,
            "output_json": output_json,
            "toolbox": "SPONGE",
            "judge_agent_label": judge["label"],
            "judge_model": judge["model"],
            "total": stats["total"],
            "success": stats["success"],
            "failed": stats["failed"],
            "pending": stats["pending"],
            "error": stats["error"],
            "success_rate_total": round((stats["success"] / stats["total"] * 100), 2) if stats["total"] else 0.0,
            "success_rate_completed_only": round(
                (stats["success"] / (stats["success"] + stats["failed"]) * 100),
                2,
            ) if (stats["success"] + stats["failed"]) else 0.0,
        })

    return converted_output, summary


def main():
    parser = argparse.ArgumentParser(description="Convert legacy SPONGE benchmark json and evaluate it with two judges.")
    parser.add_argument("input_json", help="Legacy benchmark result json")
    parser.add_argument("--output_dir", default=os.path.join(ROOT, "clean_results"), help="Output directory")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    legacy_data = load_legacy_results(args.input_json)
    converted_results = convert_legacy_results(legacy_data, toolbox="SPONGE")
    converted_output, summary = evaluate_converted_results(converted_results, args.input_json, args.output_dir)

    summary_path = os.path.join(
        args.output_dir,
        f"{os.path.splitext(os.path.basename(args.input_json))[0]}__judge_summary.json",
    )
    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4, ensure_ascii=False)

    print(f"CONVERTED_FILE={converted_output}")
    print(f"SUMMARY_FILE={summary_path}")
    for item in summary:
        print(json.dumps(item, ensure_ascii=False))


if __name__ == "__main__":
    main()
