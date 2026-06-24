import json
import logging
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNTIME_DIR = ROOT / "scripts"
sys.path.append(str(RUNTIME_DIR))
try:
    from benchmark import create_logged_in_client, submit_benchmark_task
except ImportError:
    sys.path.append(str(RUNTIME_DIR))
    from benchmark import create_logged_in_client, submit_benchmark_task


BENCHMARK_DIR = "BioMDbench"
RESULT_DIR = "server_results/new_runs/qwen3_32b"
MAX_ACTIVE_TASKS = 12
SERVER_CHECK_INTERVAL = 180

TOOLBOX_VARIANTS = [
    {
        "toolbox": "SPONGE_lowest",
        "llm_model": "qwen-32b",
        "levels": ["L0", "L1", "L2", "L3", "L4", "L5", "L6"],
    }
]
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def setup_result_dir():
    if not os.path.exists(RESULT_DIR):
        os.makedirs(RESULT_DIR)
        logger.info(f"Created result directory: {RESULT_DIR}")
    else:
        logger.info(f"Result directory already exists: {RESULT_DIR}")


def get_subtasks(levels):
    tasks = []
    for level in levels:
        level_dir = os.path.join(BENCHMARK_DIR, level)
        if not os.path.exists(level_dir):
            logger.warning(f"Level directory not found: {level_dir}")
            continue

        for task_name in os.listdir(level_dir):
            task_path = os.path.join(level_dir, task_name)
            if os.path.isdir(task_path):
                task_id = f"{level}-{task_name}"
                tasks.append({
                    "id": task_id,
                    "path": task_path,
                    "name": task_name,
                    "level": level,
                })
    return tasks


def build_variant_tasks(toolbox_variants):
    variant_tasks = []
    for variant in toolbox_variants:
        tasks = get_subtasks(variant["levels"])
        logger.info(
            "Collected %s tasks for toolbox=%s from levels=%s",
            len(tasks),
            variant["toolbox"],
            ",".join(variant["levels"]),
        )
        for task in tasks:
            variant_tasks.append({
                "benchmark_task_id": f"{variant['toolbox']}__{task['id']}",
                "base_task_id": task["id"],
                "task_path": task["path"],
                "task_name": task["name"],
                "level": task["level"],
                "toolbox": variant["toolbox"],
                "llm_model": variant["llm_model"],
                "levels_scope": list(variant["levels"]),
            })
    return variant_tasks


def submit_single_variant_task(task):
    benchmark_task_id = task["benchmark_task_id"]
    start_time = time.time()
    logger.info(
        "Submitting task: %s (toolbox=%s, llm_model=%s)",
        benchmark_task_id,
        task["toolbox"],
        task["llm_model"],
    )

    success = False
    status = "ERROR"
    server_task_id = "NaN"
    file_ids = []
    uploaded_files = []
    error_message = ""

    try:
        submission = submit_benchmark_task(
            task["task_path"],
            llm_model=task["llm_model"],
            toolbox=task["toolbox"],
        )
        success = True
        status = "SUBMITTED"
        server_task_id = submission["task_id"]
        file_ids = submission.get("file_ids", [])
        uploaded_files = [
            os.path.basename(file_path) for file_path in submission.get("uploaded_files", [])
        ]
    except Exception as exc:
        status = "ERROR"
        error_message = str(exc)
        logger.error("Task %s failed to submit: %s", benchmark_task_id, exc)

    end_time = time.time()
    duration = end_time - start_time
    logger.info(
        "Finished submission: %s - Status: %s - Duration: %.2fs",
        benchmark_task_id,
        status,
        duration,
    )

    return {
        "benchmark_task_id": benchmark_task_id,
        "base_task_id": task["base_task_id"],
        "success": success,
        "status": status,
        "submission_time": datetime.fromtimestamp(start_time).isoformat(),
        "finish_time": datetime.fromtimestamp(end_time).isoformat(),
        "duration": duration,
        "server_task_id": server_task_id,
        "task_path": task["task_path"],
        "task_name": task["task_name"],
        "level": task["level"],
        "toolbox": task["toolbox"],
        "llm_model": task["llm_model"],
        "levels_scope": task["levels_scope"],
        "file_ids": file_ids,
        "uploaded_files": uploaded_files,
        "error_message": error_message,
        "message_count": 0,
        "server_is_thinking": success,
        "server_completed": False,
        "server_completed_time": "",
        "last_checked_time": "",
        "monitor_error": "",
    }


def save_results(output_paths, results_by_toolbox):
    for toolbox, filepath in output_paths.items():
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(results_by_toolbox[toolbox], file, indent=4, ensure_ascii=False)


def refresh_server_status(active_tasks, monitor_client, stats):
    now = datetime.now().isoformat()
    completed_task_ids = []

    for benchmark_task_id, result in active_tasks.items():
        server_task_id = result["server_task_id"]
        try:
            detail = monitor_client.get_task_detail(server_task_id)
            is_thinking = detail.get("isThinking", False)
            result["message_count"] = len(detail.get("messages", []))
            result["server_is_thinking"] = is_thinking
            result["server_completed"] = not is_thinking
            result["last_checked_time"] = now
            result["monitor_error"] = ""

            if is_thinking:
                if result["status"] == "SUBMITTED":
                    result["status"] = "RUNNING"
            else:
                result["status"] = "SERVER_COMPLETED"
                if not result["server_completed_time"]:
                    result["server_completed_time"] = now
                    stats["completed"] += 1
                    logger.info(
                        "Server task completed: %s -> %s",
                        benchmark_task_id,
                        server_task_id,
                    )
                completed_task_ids.append(benchmark_task_id)
        except Exception as exc:
            result["last_checked_time"] = now
            result["monitor_error"] = str(exc)
            logger.warning("Failed to query server task %s: %s", server_task_id, exc)

    for benchmark_task_id in completed_task_ids:
        active_tasks.pop(benchmark_task_id, None)


def wait_for_available_slot(
    active_tasks,
    monitor_client,
    stats,
    output_paths,
    results_by_toolbox,
    check_interval,
    max_active_tasks,
    server_timeout_minutes,
):
    while len(active_tasks) >= max_active_tasks:
        logger.info(
            "Server running tasks: %s/%s, waiting %ss for free slot...",
            len(active_tasks),
            max_active_tasks,
            check_interval,
        )
        time.sleep(check_interval)
        refresh_server_status(active_tasks, monitor_client, stats)
        timeout_stale_tasks(active_tasks, server_timeout_minutes, stats)
        save_results(output_paths, results_by_toolbox)


def timeout_stale_tasks(active_tasks, timeout_minutes, stats):
    if timeout_minutes <= 0:
        return

    now = datetime.now()
    expired_task_ids = []
    for benchmark_task_id, result in active_tasks.items():
        submitted = datetime.fromisoformat(result["submission_time"])
        if now - submitted < timedelta(minutes=timeout_minutes):
            continue
        result["status"] = "SERVER_TIMEOUT"
        result["server_is_thinking"] = True
        result["server_completed"] = False
        result["last_checked_time"] = now.isoformat()
        result["monitor_error"] = (
            f"Server task remained active for more than {timeout_minutes} minutes; "
            "left for later manual re-check rather than counting as a model failure."
        )
        stats["error"] += 1
        expired_task_ids.append(benchmark_task_id)
        logger.warning(
            "Server task timed out locally after %s minutes: %s -> %s",
            timeout_minutes,
            benchmark_task_id,
            result["server_task_id"],
        )

    for benchmark_task_id in expired_task_ids:
        active_tasks.pop(benchmark_task_id, None)


def main():
    import argparse

    global RESULT_DIR
    parser = argparse.ArgumentParser(
        description="Submit benchmark tasks for multiple toolbox variants with a shared server-side concurrency limit."
    )
    parser.add_argument(
        "--check_interval",
        type=int,
        default=SERVER_CHECK_INTERVAL,
        help="Polling interval in seconds for server-side monitoring, default 180s",
    )
    parser.add_argument(
        "--max_active_tasks",
        type=int,
        default=MAX_ACTIVE_TASKS,
        help="Maximum number of server-side running tasks across all toolbox variants",
    )
    parser.add_argument(
        "--result_dir",
        default=RESULT_DIR,
        help="Directory for submission JSON files",
    )
    parser.add_argument(
        "--toolbox",
        default=TOOLBOX_VARIANTS[0]["toolbox"],
        help="Toolbox variant to submit. Default runs the Qwen3-32B SPONGE_lowest configuration.",
    )
    parser.add_argument(
        "--llm_model",
        default=TOOLBOX_VARIANTS[0]["llm_model"],
        help="Agent LLM model identifier passed to the benchmark server.",
    )
    parser.add_argument(
        "--levels",
        nargs="+",
        default=TOOLBOX_VARIANTS[0]["levels"],
        help="Benchmark levels to submit, for example: --levels L0 L1 L2.",
    )
    parser.add_argument(
        "--max_tasks",
        type=int,
        default=0,
        help="Optional cap on the number of tasks to submit after level filtering; 0 submits all selected tasks.",
    )
    parser.add_argument(
        "--server_timeout_minutes",
        type=int,
        default=0,
        help=(
            "Optional local timeout for server-side active tasks. Timed-out tasks remain "
            "on the server and are marked SERVER_TIMEOUT in the submission JSON; 0 disables."
        ),
    )
    args = parser.parse_args()

    RESULT_DIR = args.result_dir
    toolbox_variants = [
        {
            "toolbox": args.toolbox,
            "llm_model": args.llm_model,
            "levels": args.levels,
        }
    ]
    setup_result_dir()
    variant_tasks = build_variant_tasks(toolbox_variants)
    if args.max_tasks > 0:
        variant_tasks = variant_tasks[:args.max_tasks]
    toolbox_base_counts = {
        variant["toolbox"]: len(get_subtasks(variant["levels"]))
        for variant in toolbox_variants
    }
    logger.info(
        "Prepared %s variant runs across %s toolbox configurations.",
        len(variant_tasks),
        len(toolbox_variants),
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_paths = {
        variant["toolbox"]: os.path.join(
            RESULT_DIR,
            f"benchmark_{variant['toolbox']}_{timestamp}.json",
        )
        for variant in toolbox_variants
    }

    results_by_toolbox = {
        variant["toolbox"]: {}
        for variant in toolbox_variants
    }
    stats = {
        "total_variants": len(variant_tasks),
        "submitted": 0,
        "completed": 0,
        "error": 0,
    }
    toolbox_stats = {
        variant["toolbox"]: {
            "base_tasks": toolbox_base_counts[variant["toolbox"]],
            "submitted": 0,
            "completed": 0,
            "error": 0,
        }
        for variant in toolbox_variants
    }

    monitor_client = create_logged_in_client()
    active_tasks = {}
    check_interval = max(args.check_interval, 1)
    max_active_tasks = max(args.max_active_tasks, 1)

    for task in variant_tasks:
        wait_for_available_slot(
            active_tasks,
            monitor_client,
            stats,
            output_paths,
            results_by_toolbox,
            check_interval,
            max_active_tasks,
            args.server_timeout_minutes,
        )

        result = submit_single_variant_task(task)
        toolbox = result["toolbox"]
        results_by_toolbox[toolbox][result["benchmark_task_id"]] = result
        if result["success"]:
            stats["submitted"] += 1
            toolbox_stats[toolbox]["submitted"] += 1
            active_tasks[result["benchmark_task_id"]] = result
        else:
            stats["error"] += 1
            toolbox_stats[toolbox]["error"] += 1
        save_results(output_paths, results_by_toolbox)
        timeout_stale_tasks(
            active_tasks,
            args.server_timeout_minutes,
            stats,
        )
        save_results(output_paths, results_by_toolbox)

    while active_tasks:
        logger.info(
            "Monitoring remaining server tasks: %s still running, checking again in %ss...",
            len(active_tasks),
            check_interval,
        )
        time.sleep(check_interval)
        before_completed = stats["completed"]
        refresh_server_status(active_tasks, monitor_client, stats)
        timeout_stale_tasks(
            active_tasks,
            args.server_timeout_minutes,
            stats,
        )
        if stats["completed"] > before_completed:
            for toolbox in results_by_toolbox:
                toolbox_stats[toolbox]["completed"] = sum(
                    1
                    for result in results_by_toolbox[toolbox].values()
                    if result.get("server_completed")
                )
        save_results(output_paths, results_by_toolbox)

    for toolbox in results_by_toolbox:
        toolbox_stats[toolbox]["completed"] = sum(
            1
            for result in results_by_toolbox[toolbox].values()
            if result.get("server_completed")
        )
    logger.info("Results saved to separate toolbox JSON files")

    print("\n" + "=" * 30)
    print(" TOOLBOX VARIANT SUMMARY ")
    print("=" * 30)
    print(f"Variant Runs:  {stats['total_variants']}")
    print(f"Submitted:     {stats['submitted']}")
    print(f"Completed:     {stats['completed']}")
    print(f"Error:         {stats['error']}")
    for variant in toolbox_variants:
        toolbox = variant["toolbox"]
        print(
            f"{toolbox}: tasks={toolbox_stats[toolbox]['base_tasks']}, "
            f"submitted={toolbox_stats[toolbox]['submitted']}, "
            f"completed={toolbox_stats[toolbox]['completed']}, "
            f"error={toolbox_stats[toolbox]['error']}"
        )
        print(f"{toolbox} JSON: {output_paths[toolbox]}")
    print("=" * 30 + "\n")


if __name__ == "__main__":
    main()
