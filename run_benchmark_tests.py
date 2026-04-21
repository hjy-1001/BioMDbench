import os
import sys
import json
import time
import logging
import concurrent.futures
from datetime import datetime

# Add scripts directory to path to allow importing benchmark
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
try:
    from benchmark import run_benchmark
except ImportError:
    # Fallback for when running from a different directory
    sys.path.append("scripts")
    from benchmark import run_benchmark

# Configuration
BENCHMARK_DIR = "."

LEVELS = ["L0", "L1", "L2", "L3", "L4", "L5", "L6"]

RESULT_DIR = "result"
SCRIPT_PATH = os.path.join("scripts", "benchmark.py")
MAX_WORKERS = 10  # Adjust based on system capacity and API limits
TASK_TIMEOUT = 7*24*60*60  # 7*24 hours per task

# Setup loggingW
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

def get_subtasks_by_level():
    """Traverse benchmark directories and group subtasks by level."""
    tasks_by_level = {}
    for level in LEVELS:
        level_dir = os.path.join(BENCHMARK_DIR, level)
        tasks_by_level[level] = []
        if not os.path.exists(level_dir):
            logger.warning(f"Level directory not found: {level_dir}")
            continue

        for task_name in os.listdir(level_dir):
            task_path = os.path.join(level_dir, task_name)
            if os.path.isdir(task_path):
                # Construct task ID like "L0-task1"
                task_id = f"{level}-{task_name}"
                tasks_by_level[level].append({
                    "id": task_id,
                    "path": task_path,
                    "name": task_name,
                    "level": level
                })
    return tasks_by_level

def run_single_task(task, llm_model="default"):
    """Run a single benchmark task and return the result."""
    task_id = task["id"]
    task_path = task["path"]
    
    start_time = time.time()
    logger.info(f"Starting task: {task_id}")
    
    success = False
    status = "FAILED"
    
    agent_response = ""
    server_task_id = "NaN"
    judge_success = False
    checker_all_passed = False
    
    try:
        # Run benchmark directly
        # Note: run_benchmark handles its own logging
        success, agent_response, server_task_id, judge_success, checker_all_passed = run_benchmark(task_path, llm_model)
        
        if success:
            status = "SUCCESS"
        else:
            status = "FAILED"
            logger.warning(f"Task {task_id} failed.")

    except Exception as e:
        status = "ERROR"
        logger.error(f"Task {task_id} encountered an error: {e}")
        agent_response = f"Error: {str(e)}"
    
    end_time = time.time()
    duration = end_time - start_time
    
    logger.info(f"Finished task: {task_id} - Status: {status} - Duration: {duration:.2f}s")
    
    return {
        "task_id": task_id,
        "success": success,
        "status": status,
        "agent_response": agent_response,
        "start_time": datetime.fromtimestamp(start_time).isoformat(),
        "end_time": datetime.fromtimestamp(end_time).isoformat(),
        "duration": duration,
        "server_task_id": server_task_id,
        "judge_success": judge_success,
        "checker_all_passed": checker_all_passed,
        "llm_model": llm_model
    }

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Run benchmark tests")
    parser.add_argument("--llm_model", default="default", help="LLM model to use")
    args = parser.parse_args()
    
    setup_result_dir()
    
    tasks_by_level = get_subtasks_by_level()
    total_tasks = sum(len(tasks) for tasks in tasks_by_level.values())
    logger.info(f"Found {total_tasks} tasks to run with model: {args.llm_model}.")

    results = {}
    stats = {
        "total": total_tasks,
        "success": 0,
        "failed": 0,
        "timeout": 0,
        "error": 0
    }
    level_stats = {}

    # Run tasks level by level, while keeping parallel execution within each level.
    for level in LEVELS:
        level_tasks = tasks_by_level.get(level, [])
        results[level] = {
            "_summary": {},
            "tasks": {}
        }
        level_stats[level] = {
            "total": len(level_tasks),
            "success": 0,
            "failed": 0,
            "timeout": 0,
            "error": 0
        }

        if not level_tasks:
            logger.info(f"No tasks found for level: {level}")
            continue

        logger.info(f"Starting level: {level} with {len(level_tasks)} tasks.")

        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_task = {
                executor.submit(run_single_task, task, args.llm_model): task
                for task in level_tasks
            }

            for future in concurrent.futures.as_completed(future_to_task):
                task = future_to_task[future]
                try:
                    result = future.result()
                    results[level]["tasks"][result["task_id"]] = {
                        "success": result["success"],
                        "status": result["status"],
                        "agent_response": result.get("agent_response", ""),
                        "duration": result["duration"],
                        "server_task_id": result["server_task_id"],
                        "judge_success": result["judge_success"],
                        "checker_all_passed": result["checker_all_passed"],
                        "llm_model": result.get("llm_model", "default")
                    }

                    if result["success"]:
                        stats["success"] += 1
                        level_stats[level]["success"] += 1
                    else:
                        stats["failed"] += 1
                        level_stats[level]["failed"] += 1
                        if result["status"] == "TIMEOUT":
                            stats["timeout"] += 1
                            level_stats[level]["timeout"] += 1
                        elif result["status"] == "ERROR":
                            stats["error"] += 1
                            level_stats[level]["error"] += 1

                except Exception as e:
                    logger.error(f"Generated an exception for task {task['id']}: {e}")
                    stats["failed"] += 1
                    stats["error"] += 1
                    level_stats[level]["failed"] += 1
                    level_stats[level]["error"] += 1
                    results[level]["tasks"][task["id"]] = {
                        "success": False,
                        "status": "ERROR",
                        "agent_response": str(e),
                        "duration": 0,
                        "server_task_id": "NaN",
                        "judge_success": False,
                        "checker_all_passed": False,
                        "llm_model": args.llm_model
                    }

        if level_stats[level]["total"] > 0:
            level_success_rate = (level_stats[level]["success"] / level_stats[level]["total"]) * 100
        else:
            level_success_rate = 0.0
        results[level]["_summary"] = {
            "total": level_stats[level]["total"],
            "success": level_stats[level]["success"],
            "failed": level_stats[level]["failed"],
            "timeout": level_stats[level]["timeout"],
            "error": level_stats[level]["error"],
            "success_rate": round(level_success_rate, 2),
            "llm_model": args.llm_model
        }

        logger.info(f"Finished level: {level}")

    # Calculate success rate
    if stats["total"] > 0:
        success_rate = (stats["success"] / stats["total"]) * 100
    else:
        success_rate = 0.0
    
    # Generate timestamp for filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"benchmark_test_results_{timestamp}.json"
    filepath = os.path.join(RESULT_DIR, filename)
    
    # Save results to JSON
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=4, ensure_ascii=False)
    
    logger.info(f"Results saved to {filepath}")
    
    # Output stats
    print("\n" + "="*30)
    print("       TEST SUMMARY       ")
    print("="*30)
    print(f"Total Tasks: {stats['total']}")
    print(f"Success:     {stats['success']}")
    print(f"Failed:      {stats['failed']}")
    print(f"  - Timeout: {stats['timeout']}")
    print(f"  - Error:   {stats['error']}")
    print(f"Success Rate: {success_rate:.2f}%")
    print("="*30 + "\n")

    print("="*30)
    print("    LEVEL-BY-LEVEL SUMMARY    ")
    print("="*30)
    for level in LEVELS:
        level_stat = level_stats.get(level, {
            "total": 0,
            "success": 0,
            "failed": 0,
            "timeout": 0,
            "error": 0
        })
        if level_stat["total"] > 0:
            level_success_rate = (level_stat["success"] / level_stat["total"]) * 100
        else:
            level_success_rate = 0.0

        print(f"[{level}]")
        print(f"Total Tasks: {level_stat['total']}")
        print(f"Success:     {level_stat['success']}")
        print(f"Failed:      {level_stat['failed']}")
        print(f"  - Timeout: {level_stat['timeout']}")
        print(f"  - Error:   {level_stat['error']}")
        print(f"Success Rate: {level_success_rate:.2f}%")
        print("-"*30)
    print()

if __name__ == "__main__":
    main()
