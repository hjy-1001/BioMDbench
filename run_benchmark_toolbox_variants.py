import json
import logging
import os
import sys
import time
from datetime import datetime


sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
try:
    from benchmark import create_logged_in_client, submit_benchmark_task
except ImportError:
    sys.path.append("scripts")
    from benchmark import create_logged_in_client, submit_benchmark_task


BENCHMARK_DIR = "."
RESULT_DIR = "result"
MAX_ACTIVE_TASKS = 12
SERVER_CHECK_INTERVAL = 180

# TOOLBOX_VARIANTS = [
#     {
#         "toolbox": "SPONGE",
#         "llm_model": "qwen",
#         "levels": ["L4", "L5"],
#     },
#     {
#         "toolbox": "SPONGE_lowest",
#         "llm_model": "qwen-32b",
#         "levels": ["L0", "L1", "L2", "L3"],
#     },
#     {
#         "toolbox": "SPONGE_low",
#         "llm_model": "qwen-235b",
#         "levels": ["L0", "L1", "L2", "L3"],
#     },
# ]
# TOOLBOX_VARIANTS = [
#     {
#         "toolbox": "SPONGE_lowest",
#         "llm_model": "qwen-32b",
#         "levels": ["L4", "L5", "L6"],
#     },
#     {
#         "toolbox": "SPONGE_low",
#         "llm_model": "qwen-235b",
#         "levels": ["L4", "L5", "L6"],
#     },
# ]
TOOLBOX_VARIANTS = [
    {
        "toolbox": "SPONGE_lowest",
        "llm_model": "qwen-32b",
        "levels": ["L0","L1","L2","L3","L4", "L5", "L6"],
    }]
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
        "task_path": os.path.abspath(task["task_path"]),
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
        save_results(output_paths, results_by_toolbox)


def main():
    import argparse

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
    args = parser.parse_args()

    setup_result_dir()
    variant_tasks = build_variant_tasks(TOOLBOX_VARIANTS)
    toolbox_base_counts = {
        variant["toolbox"]: len(get_subtasks(variant["levels"]))
        for variant in TOOLBOX_VARIANTS
    }
    logger.info(
        "Prepared %s variant runs across %s toolbox configurations.",
        len(variant_tasks),
        len(TOOLBOX_VARIANTS),
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_paths = {
        variant["toolbox"]: os.path.join(
            RESULT_DIR,
            f"benchmark_{variant['toolbox']}_{timestamp}.json",
        )
        for variant in TOOLBOX_VARIANTS
    }

    results_by_toolbox = {
        variant["toolbox"]: {}
        for variant in TOOLBOX_VARIANTS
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
        for variant in TOOLBOX_VARIANTS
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

    while active_tasks:
        logger.info(
            "Monitoring remaining server tasks: %s still running, checking again in %ss...",
            len(active_tasks),
            check_interval,
        )
        time.sleep(check_interval)
        before_completed = stats["completed"]
        refresh_server_status(active_tasks, monitor_client, stats)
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
    for variant in TOOLBOX_VARIANTS:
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
