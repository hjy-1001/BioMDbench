import os
import sys
import json
import time
import logging
from datetime import datetime

# Add scripts directory to path to allow importing benchmark
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
try:
    from benchmark import create_logged_in_client, submit_benchmark_task
except ImportError:
    sys.path.append("scripts")
    from benchmark import create_logged_in_client, submit_benchmark_task

# Configuration
BENCHMARK_DIR = "."
#LEVELS = ["pass_test"]
# LEVELS = ["L0", "L1"]
# LEVELS = ["L2", "L3"]
LEVELS = ["L4", "L5"]

RESULT_DIR = "result"
SCRIPT_PATH = os.path.join("scripts", "benchmark.py")
MAX_WORKERS = 10  # Max concurrent server-side running tasks
TASK_TIMEOUT = 7*24*60*60  # 7*24 hours per task
SERVER_CHECK_INTERVAL = 30  # Polling interval for server-side task status

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def setup_result_dir():
    """Ensure result directory exists."""
    if not os.path.exists(RESULT_DIR):
        os.makedirs(RESULT_DIR)
        logger.info(f"Created result directory: {RESULT_DIR}")
    else:
        logger.info(f"Result directory already exists: {RESULT_DIR}")

def get_subtasks():
    """Traverse selected level directories and get all subtasks."""
    tasks = []
    for level in LEVELS:
        level_dir = os.path.join(BENCHMARK_DIR, level)
        if not os.path.exists(level_dir):
            logger.warning(f"Level directory not found: {level_dir}")
            continue
        
        for task_name in os.listdir(level_dir):
            task_path = os.path.join(level_dir, task_name)
            if os.path.isdir(task_path):
                # Construct task ID like "L0-task1"
                task_id = f"{level}-{task_name}"
                tasks.append({
                    "id": task_id,
                    "path": task_path,
                    "name": task_name,
                    "level": level
                })
    return tasks

def run_single_task(task, llm_model="default"):
    """Submit a single benchmark task and return submission metadata."""
    task_id = task["id"]
    task_path = task["path"]
    start_time = time.time()
    logger.info(f"Submitting task: {task_id}")

    success = False
    status = "ERROR"
    server_task_id = "NaN"
    file_ids = []
    uploaded_files = []
    error_message = ""

    try:
        submission = submit_benchmark_task(task_path, llm_model=llm_model)
        success = True
        status = "SUBMITTED"
        server_task_id = submission["task_id"]
        file_ids = submission.get("file_ids", [])
        uploaded_files = [
            os.path.basename(file_path) for file_path in submission.get("uploaded_files", [])
        ]
    except Exception as e:
        status = "ERROR"
        logger.error(f"Task {task_id} encountered an error: {e}")
        error_message = str(e)

    end_time = time.time()
    duration = end_time - start_time

    logger.info(f"Finished submitting task: {task_id} - Status: {status} - Duration: {duration:.2f}s")

    return {
        "task_id": task_id,
        "success": success,
        "status": status,
        "submission_time": datetime.fromtimestamp(start_time).isoformat(),
        "finish_time": datetime.fromtimestamp(end_time).isoformat(),
        "duration": duration,
        "server_task_id": server_task_id,
        "task_path": os.path.abspath(task_path),
        "task_name": task["name"],
        "level": task["level"],
        "file_ids": file_ids,
        "uploaded_files": uploaded_files,
        "llm_model": llm_model,
        "error_message": error_message,
    }


def init_result_record(submission_result):
    """Build a result record with server-side monitoring fields."""
    return {
        **submission_result,
        "message_count": 0,
        "server_is_thinking": submission_result["success"],
        "server_completed": False,
        "server_completed_time": "",
        "last_checked_time": "",
        "monitor_error": "",
    }


def save_results(filepath, results):
    """Persist current results so progress is not lost."""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=4, ensure_ascii=False)


def refresh_server_status(active_tasks, monitor_client, stats):
    """Poll active server tasks and mark completed ones."""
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
                    logger.info(f"Server task completed: {benchmark_task_id} -> {server_task_id}")
                completed_task_ids.append(benchmark_task_id)
        except Exception as e:
            result["last_checked_time"] = now
            result["monitor_error"] = str(e)
            logger.warning(f"Failed to query server task {server_task_id}: {e}")

    for benchmark_task_id in completed_task_ids:
        active_tasks.pop(benchmark_task_id, None)


def wait_for_available_slot(active_tasks, monitor_client, stats, filepath, results, check_interval):
    """Block until at least one server slot becomes available."""
    while len(active_tasks) >= MAX_WORKERS:
        logger.info(
            f"Server running tasks: {len(active_tasks)}/{MAX_WORKERS}, waiting {check_interval}s for free slot..."
        )
        time.sleep(check_interval)
        refresh_server_status(active_tasks, monitor_client, stats)
        save_results(filepath, results)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Submit benchmark tasks without waiting for evaluation")
    parser.add_argument("--llm_model", default="qwen", help="LLM model to use")
    parser.add_argument(
        "--check_interval",
        type=int,
        default=SERVER_CHECK_INTERVAL,
        help="Polling interval in seconds for server-side monitoring",
    )
    args = parser.parse_args()
    
    setup_result_dir()
    
    tasks = get_subtasks()
    logger.info(f"Found {len(tasks)} tasks to run with model: {args.llm_model}.")
    
    results = {}
    stats = {
        "total": len(tasks),
        "submitted": 0,
        "completed": 0,
        "error": 0
    }

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"benchmark_submissions_{timestamp}.json"
    filepath = os.path.join(RESULT_DIR, filename)
    monitor_client = create_logged_in_client()
    active_tasks = {}

    for task in tasks:
        wait_for_available_slot(
            active_tasks,
            monitor_client,
            stats,
            filepath,
            results,
            max(args.check_interval, 1),
        )

        try:
            result = run_single_task(task, args.llm_model)
            record = init_result_record(result)
            results[result["task_id"]] = record
            if result["success"]:
                stats["submitted"] += 1
                active_tasks[result["task_id"]] = record
            else:
                stats["error"] += 1
        except Exception as e:
            logger.error(f"Generated an exception for task {task['id']}: {e}")
            stats["error"] += 1
            results[task["id"]] = {
                "success": False,
                "status": "ERROR",
                "duration": 0,
                "server_task_id": "NaN",
                "submission_time": "",
                "finish_time": "",
                "task_path": os.path.abspath(task["path"]),
                "task_name": task["name"],
                "level": task["level"],
                "file_ids": [],
                "uploaded_files": [],
                "llm_model": args.llm_model,
                "error_message": str(e),
                "message_count": 0,
                "server_is_thinking": False,
                "server_completed": False,
                "server_completed_time": "",
                "last_checked_time": "",
                "monitor_error": "",
            }
        save_results(filepath, results)

    while active_tasks:
        logger.info(
            f"Monitoring remaining server tasks: {len(active_tasks)} still running, checking again in {max(args.check_interval, 1)}s..."
        )
        time.sleep(max(args.check_interval, 1))
        refresh_server_status(active_tasks, monitor_client, stats)
        save_results(filepath, results)

    logger.info(f"Results saved to {filepath}")

    print("\n" + "="*30)
    print("    SUBMISSION SUMMARY    ")
    print("="*30)
    print(f"Total Tasks: {stats['total']}")
    print(f"Submitted:   {stats['submitted']}")
    print(f"Completed:   {stats['completed']}")
    print(f"Error:       {stats['error']}")
    print("="*30 + "\n")

if __name__ == "__main__":
    main()
