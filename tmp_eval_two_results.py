import contextlib
import io
import json
import logging
import os
import sys


ROOT = "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark"
sys.path.append(ROOT)
sys.path.append(os.path.join(ROOT, "scripts"))

import benchmark  # noqa: E402
from benchmark import create_logged_in_client, evaluate_benchmark_task, get_task_status  # noqa: E402
from config import (  # noqa: E402
    Judge_model,
    QWEN_API,
    QWEN_BASE_URL,
    QWEN_MAX_model,
    requesty_api,
    requesty_base_url,
)


benchmark.logger.setLevel(logging.WARNING)

INPUT_FILES = [
    os.path.join(ROOT, "result", "benchmark_SPONGE_low_20260427_105939.json"),
    os.path.join(ROOT, "result", "benchmark_SPONGE_lowest_20260427_105939.json"),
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

OUTPUT_DIR = os.path.join(ROOT, "clean_result")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def main():
    client = create_logged_in_client()
    summary = []

    for input_json in INPUT_FILES:
        with open(input_json, "r", encoding="utf-8") as file:
            records = json.load(file)

        source_name = os.path.splitext(os.path.basename(input_json))[0]

        for judge in JUDGES:
            results = {}
            stats = {
                "total": len(records),
                "success": 0,
                "failed": 0,
                "pending": 0,
                "error": 0,
            }

            for benchmark_task_id, record in records.items():
                server_task_id = record.get("server_task_id")
                task_path = record.get("task_path")
                base = {
                    "benchmark_task_id": benchmark_task_id,
                    "server_task_id": server_task_id,
                    "task_path": task_path,
                    "task_name": record.get("task_name", ""),
                    "level": record.get("level", ""),
                    "toolbox": record.get("toolbox", ""),
                    "llm_model": record.get("llm_model", "default"),
                    "judge_agent_label": judge["label"],
                    "judge_model": judge["model"],
                    "judge_base_url": judge["base_url"],
                    "source_result_json": input_json,
                }
                try:
                    task_status = get_task_status(server_task_id, client=client)
                    base.update({
                        "completed": task_status["completed"],
                        "is_thinking": task_status["is_thinking"],
                        "message_count": task_status["message_count"],
                    })

                    if not task_status["completed"]:
                        base.update({
                            "success": False,
                            "status": "PENDING",
                            "agent_response": "",
                            "judge_success": False,
                            "checker_all_passed": False,
                            "generated_files": [],
                            "checker_results": [],
                            "judge_raw_output": "",
                            "judge_reason": "",
                        })
                        stats["pending"] += 1
                    else:
                        with contextlib.redirect_stdout(io.StringIO()):
                            evaluation = evaluate_benchmark_task(
                                task_id=server_task_id,
                                task_dir=task_path,
                                agent_response=task_status["agent_response"],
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
                        if evaluation["success"]:
                            stats["success"] += 1
                        else:
                            stats["failed"] += 1
                except Exception as exc:
                    base.update({
                        "success": False,
                        "status": "ERROR",
                        "error_message": str(exc),
                    })
                    stats["error"] += 1

                results[benchmark_task_id] = base

            safe_label = judge["label"].replace("/", "_")
            output_json = os.path.join(
                OUTPUT_DIR,
                f"{source_name}__judge_{safe_label}.json",
            )
            with open(output_json, "w", encoding="utf-8") as file:
                json.dump(results, file, indent=4, ensure_ascii=False)

            summary_item = {
                "source_result_json": input_json,
                "output_json": output_json,
                "toolbox": next(iter(results.values())).get("toolbox", "") if results else "",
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
            }
            summary.append(summary_item)
            print(json.dumps(summary_item, ensure_ascii=False))

    summary_path = os.path.join(OUTPUT_DIR, "judge_success_rate_summary_20260427_toolbox_low.json")
    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4, ensure_ascii=False)

    print(f"SUMMARY_FILE={summary_path}")


if __name__ == "__main__":
    main()
