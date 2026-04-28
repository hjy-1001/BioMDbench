import importlib.util
import json
import logging
import os
import time
from typing import Any, Dict, List, Optional, Tuple

from Judge_Agent import Judge_Agent
from api_demo import AdamAPIClient
from config import PASSWORD, SERVER_URL, USERNAME
from hard_checker import check_file_existence, headers as checker_headers


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

MAX_UPLOAD_RETRIES = 3


def load_prompts(task_dir: str) -> Tuple[str, Optional[str]]:
    """Load agent and judge prompts from prompts.py."""
    if not os.path.isdir(task_dir):
        raise FileNotFoundError(f"Directory not found: {task_dir}")

    prompts_file = os.path.join(task_dir, "prompts.py")
    if not os.path.exists(prompts_file):
        raise FileNotFoundError(f"prompts.py not found: {task_dir}")

    spec = importlib.util.spec_from_file_location("prompts_module", prompts_file)
    prompts_module = importlib.util.module_from_spec(spec)
    if spec.loader is None:
        raise ImportError(f"Failed to load prompts.py: {prompts_file}")
    spec.loader.exec_module(prompts_module)

    agent_prompt = getattr(prompts_module, "agent_prompt", None)
    judge_prompt_template = getattr(prompts_module, "judge_prompt", None)
    if agent_prompt is None:
        raise ValueError("agent_prompt not defined in prompts.py")

    return agent_prompt, judge_prompt_template


def collect_upload_files(task_dir: str) -> List[str]:
    """Collect files that should be uploaded for a task."""
    upload_files = []
    for entry in os.listdir(task_dir):
        full_path = os.path.join(task_dir, entry)
        if (
            os.path.isfile(full_path)
            and entry != "prompts.py"
            and entry != "prompt.txt"
            and not entry.endswith(".pyc")
        ):
            upload_files.append(full_path)
    return upload_files


def create_logged_in_client() -> AdamAPIClient:
    """Create an API client, login, and sync checker auth."""
    client = AdamAPIClient(SERVER_URL)
    logger.info("Logging in to benchmark server...")
    client.login(USERNAME, PASSWORD)

    if client.jwt_token:
        checker_headers["Authorization"] = f"Bearer {client.jwt_token}"
        logger.info("Synced JWT token to hard_checker headers")

    return client


def extract_agent_response(final_detail: Dict[str, Any]) -> str:
    """Extract the latest assistant response from task detail."""
    messages = final_detail.get("messages", [])
    for msg in reversed(messages):
        if msg.get("role") == "assistant":
            return msg.get("content", "")
    return ""


def build_judge_prompt(
    agent_response: str,
    agent_prompt: str,
    judge_prompt_template: Optional[str] = None,
) -> str:
    """Build the prompt sent to Judge_Agent."""
    if judge_prompt_template:
        return f"{agent_response}\n\n{judge_prompt_template}"

    return (
       "Below is the Agent task execution report:\n\n"
    f"{agent_response}\n\n"
    "Original task instruction:\n"
    f"{agent_prompt}\n\n"
    "Please evaluate whether the task was successful based on the above content. "
    "You must return the result in JSON format, including the fields "
    "'success' (boolean), 'generated_files' (list of strings), and "
    "'reason' (an English summary explaining why you judged it as success or failure)."
    )


def parse_judge_output(judge_raw_output: str) -> Dict[str, Any]:
    """Parse Judge_Agent output into JSON."""
    start = judge_raw_output.find("{")
    end = judge_raw_output.rfind("}") + 1
    if start != -1 and end != 0:
        return json.loads(judge_raw_output[start:end])
    return json.loads(judge_raw_output)


def submit_benchmark_task(
    task_dir: str,
    llm_model: str = "default",
    toolbox: str = "SPONGE",
) -> Dict[str, Any]:
    """Submit a benchmark task without waiting for completion."""
    logger.info(f"Submitting benchmark task: {task_dir}")
    agent_prompt, judge_prompt_template = load_prompts(task_dir)
    upload_files = collect_upload_files(task_dir)
    logger.info(
        "Files to upload: %s",
        [os.path.basename(file_path) for file_path in upload_files],
    )

    client = create_logged_in_client()
    file_ids: List[str] = []

    for file_path in upload_files:
        for attempt in range(1, MAX_UPLOAD_RETRIES + 1):
            try:
                logger.info(
                    "Uploading file: %s (attempt %s/%s)",
                    os.path.basename(file_path),
                    attempt,
                    MAX_UPLOAD_RETRIES,
                )
                upload_res = client.upload_file(file_path)
                file_id = upload_res.get("file", {}).get("id")
                if file_id:
                    file_ids.append(file_id)
                    logger.info("Uploaded file %s with id %s", os.path.basename(file_path), file_id)
                else:
                    logger.warning("Upload succeeded but no file id returned for %s", file_path)
                break
            except Exception as exc:
                if attempt >= MAX_UPLOAD_RETRIES:
                    raise RuntimeError(
                        f"Failed to upload {os.path.basename(file_path)} after "
                        f"{MAX_UPLOAD_RETRIES} attempts"
                    ) from exc
                wait_seconds = 2 ** attempt
                logger.warning(
                    "Upload failed for %s, retrying in %ss: %s",
                    os.path.basename(file_path),
                    wait_seconds,
                    exc,
                )
                time.sleep(wait_seconds)

    logger.info("Creating agent task with toolbox=%s, model=%s", toolbox, llm_model)
    task_res = client.create_agent_task(
        agent_prompt,
        toolbox=toolbox,
        file_ids=file_ids,
        llm_model=llm_model,
    )
    task_id = task_res["taskId"]
    logger.info("Created agent task id: %s", task_id)

    return {
        "task_id": task_id,
        "task_dir": task_dir,
        "agent_prompt": agent_prompt,
        "judge_prompt_template": judge_prompt_template,
        "file_ids": file_ids,
        "uploaded_files": upload_files,
        "llm_model": llm_model,
        "toolbox": toolbox,
        "client": client,
    }


def get_task_detail(task_id: str, client: Optional[AdamAPIClient] = None) -> Dict[str, Any]:
    """Fetch task detail by id."""
    active_client = client or create_logged_in_client()
    return active_client.get_task_detail(task_id)


def get_task_agent_response(
    task_id: str,
    client: Optional[AdamAPIClient] = None,
) -> Tuple[Dict[str, Any], str]:
    """Fetch task detail and extract the latest assistant response."""
    detail = get_task_detail(task_id, client=client)
    agent_response = extract_agent_response(detail)
    return detail, agent_response


def get_task_status(task_id: str, client: Optional[AdamAPIClient] = None) -> Dict[str, Any]:
    """Return a compact runtime status for a task."""
    detail, agent_response = get_task_agent_response(task_id, client=client)
    is_thinking = detail.get("isThinking", False)
    return {
        "task_id": task_id,
        "completed": not is_thinking,
        "is_thinking": is_thinking,
        "message_count": len(detail.get("messages", [])),
        "agent_response": agent_response,
        "detail": detail,
    }


def evaluate_benchmark_task(
    task_id: str,
    task_dir: str,
    agent_response: Optional[str] = None,
    agent_prompt: Optional[str] = None,
    judge_prompt_template: Optional[str] = None,
    judge_llm_model: Optional[str] = None,
    judge_api_key: Optional[str] = None,
    judge_base_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Evaluate a completed task with judge_agent and hard_checker."""
    if agent_prompt is None or judge_prompt_template is None:
        loaded_agent_prompt, loaded_judge_prompt_template = load_prompts(task_dir)
        if agent_prompt is None:
            agent_prompt = loaded_agent_prompt
        if judge_prompt_template is None:
            judge_prompt_template = loaded_judge_prompt_template

    if agent_response is None:
        _, agent_response = get_task_agent_response(task_id)

    if not agent_response:
        raise ValueError(f"No agent response found for task {task_id}")

    judge_prompt = build_judge_prompt(agent_response, agent_prompt, judge_prompt_template)
    logger.info("Calling Judge_Agent for task %s", task_id)
    judge_raw_output = Judge_Agent(
        judge_prompt,
        model=judge_llm_model,
        api_key=judge_api_key,
        base_url=judge_base_url,
    )
    logger.info("Judge_Agent raw output for task %s: %s", task_id, judge_raw_output)

    judge_data = parse_judge_output(judge_raw_output)
    judge_success = judge_data.get("success")
    if isinstance(judge_success, str):
        judge_success = judge_success.lower() == "true"

    generated_files = judge_data.get("generated_files", [])
    if not isinstance(generated_files, list):
        generated_files = [generated_files] if generated_files else []

    checker_all_passed = True
    checker_results = []
    if generated_files:
        logger.info("Running hard_checker for task %s", task_id)
        for file_path in generated_files:
            if not file_path or len(str(file_path)) > 255:
                continue

            passed = check_file_existence(task_id, str(file_path))
            checker_results.append({"file": str(file_path), "passed": passed})
            if not passed:
                checker_all_passed = False
    else:
        logger.info("Judge_Agent did not report generated files for task %s", task_id)

    success = bool(judge_success) and checker_all_passed
    return {
        "task_id": task_id,
        "success": success,
        "agent_response": agent_response,
        "judge_success": bool(judge_success),
        "checker_all_passed": checker_all_passed,
        "generated_files": generated_files,
        "checker_results": checker_results,
        "judge_raw_output": judge_raw_output,
        "judge_prompt": judge_prompt,
        "task_dir": task_dir,
    }


def run_benchmark(
    task_dir: str,
    llm_model: str = "default",
    toolbox: str = "SPONGE",
    judge_llm_model: Optional[str] = None,
    judge_api_key: Optional[str] = None,
    judge_base_url: Optional[str] = None,
):
    """Submit a task, wait for completion, and then evaluate it."""
    logger.info("Running benchmark end-to-end for: %s", task_dir)
    task_id = "NaN"
    try:
        submission = submit_benchmark_task(task_dir, llm_model=llm_model, toolbox=toolbox)
        task_id = submission["task_id"]
        client = submission["client"]

        logger.info("Waiting for task completion: %s", task_id)
        final_detail = client.wait_for_task_completion(task_id)
        agent_response = extract_agent_response(final_detail)
        if not agent_response:
            logger.error("No assistant response found for task %s", task_id)
            return False, "No agent response", task_id, False, False

        evaluation = evaluate_benchmark_task(
            task_id=task_id,
            task_dir=task_dir,
            agent_response=agent_response,
            agent_prompt=submission["agent_prompt"],
            judge_prompt_template=submission["judge_prompt_template"],
            judge_llm_model=judge_llm_model,
            judge_api_key=judge_api_key,
            judge_base_url=judge_base_url,
        )
        return (
            evaluation["success"],
            evaluation["agent_response"],
            task_id,
            evaluation["judge_success"],
            evaluation["checker_all_passed"],
        )
    except Exception as exc:
        logger.error("Benchmark execution failed: %s", exc)
        import traceback

        traceback.print_exc()
        return False, f"Exception: {exc}", task_id, False, False


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run benchmark for a single task directory")
    parser.add_argument("task_dir", help="Benchmark task directory")
    parser.add_argument("--llm_model", default="default", help="Agent LLM model")
    parser.add_argument("--toolbox", default="SPONGE", help="Agent toolbox")
    parser.add_argument("--judge_model", default=None, help="Judge LLM model override")
    parser.add_argument("--judge_api_key", default=None, help="Judge API key override")
    parser.add_argument("--judge_base_url", default=None, help="Judge base URL override")
    args = parser.parse_args()

    run_benchmark(
        args.task_dir,
        llm_model=args.llm_model,
        toolbox=args.toolbox,
        judge_llm_model=args.judge_model,
        judge_api_key=args.judge_api_key,
        judge_base_url=args.judge_base_url,
    )
