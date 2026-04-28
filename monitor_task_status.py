import argparse
import json
import os
import sys
import time
from datetime import datetime


sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))

from benchmark import get_task_status  # noqa: E402


def format_status(task_status, include_response=False):
    result = {
        "task_id": task_status["task_id"],
        "completed": task_status["completed"],
        "is_thinking": task_status["is_thinking"],
        "message_count": task_status["message_count"],
        "checked_at": datetime.now().isoformat(),
    }
    if include_response:
        result["agent_response"] = task_status["agent_response"]
    return result


def print_status(task_status, include_response=False):
    print(json.dumps(format_status(task_status, include_response=include_response), ensure_ascii=False, indent=4))


def main():
    parser = argparse.ArgumentParser(description="Monitor a benchmark task and judge whether it has finished.")
    parser.add_argument("task_id", help="Server task id")
    parser.add_argument("--watch", action="store_true", help="Poll until the task is completed")
    parser.add_argument("--interval", type=int, default=15, help="Polling interval in seconds for --watch mode")
    parser.add_argument("--include_response", action="store_true", help="Include latest assistant response in output")
    args = parser.parse_args()

    if not args.watch:
        task_status = get_task_status(args.task_id)
        print_status(task_status, include_response=args.include_response)
        return

    while True:
        task_status = get_task_status(args.task_id)
        print_status(task_status, include_response=args.include_response)
        if task_status["completed"]:
            break
        time.sleep(max(args.interval, 1))


if __name__ == "__main__":
    main()
