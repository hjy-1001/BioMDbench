"""Score one completed Codex run against the repository rubric and its remote files."""

import argparse
import ast
import fnmatch
import getpass
import hashlib
import json
import os
from pathlib import Path
import posixpath
import stat
from typing import Callable

from run_task import ROOT, add_ssh_arguments, atomic_json, connect, task_inputs


JUDGES = {"openai-gpt-5.4": "openai/gpt-5.4", "qwen3-max": "deepinfra/Qwen/Qwen3-Max"}


def judge_template(task_id: str, expected_hash: str) -> str:
    """Read the existing f-string without executing task source code."""
    prompt, directory, _ = task_inputs(task_id)
    if hashlib.sha256(prompt.encode()).hexdigest() != expected_hash:
        raise ValueError("The agent prompt differs from the one used by the runner")
    tree = ast.parse((directory / "prompts.py").read_text(encoding="utf-8-sig"))
    templates = [node.value for node in tree.body if isinstance(node, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "judge_prompt" for t in node.targets)]
    if len(templates) != 1 or not isinstance(templates[0], ast.JoinedStr):
        raise ValueError("Expected one judge_prompt f-string")
    parts = []
    for part in templates[0].values:
        if isinstance(part, ast.Constant):
            parts.append(part.value)
        elif (isinstance(part, ast.FormattedValue) and isinstance(part.value, ast.Name)
              and part.value.id == "agent_prompt" and part.conversion == -1 and part.format_spec is None):
            parts.append(prompt)
        else:
            raise ValueError("Unexpected judge prompt expression")
    return "".join(parts)


class CheckUnavailable(RuntimeError):
    """Infrastructure failure must not be converted into a missing-file result."""


def positive_size(value) -> bool:
    try:
        return int(value) > 0
    except (ValueError, TypeError):
        return False


def check_listing_path(path: str, list_directory: Callable[[str], list[dict]]) -> bool:
    """Same exact/pattern matching, direct-child and nonzero-size rules as upstream.

    The transport raises CheckUnavailable on errors. A successful empty listing
    means missing files. Inspect only direct children of a matched directory.
    """
    query_path, base_name = posixpath.dirname(path), posixpath.basename(path)
    files = list_directory(query_path)
    pattern = "*" in base_name or "?" in base_name
    matches = []
    for entry in files:
        name = entry.get("name")
        if not isinstance(name, str):
            raise CheckUnavailable("File listing entry has no string name")
        if (fnmatch.fnmatchcase(name, base_name) if pattern else name == base_name):
            matches.append(entry)
            if not pattern:
                break
    unavailable = None
    for entry in matches:
        if "type" not in entry:
            raise CheckUnavailable("File listing entry has no type")
        if entry["type"] == "directory":
            try:
                children = list_directory(posixpath.join(query_path, entry["name"]))
                for child in children:
                    if "type" not in child:
                        raise CheckUnavailable("Directory listing lacks type")
                    if child["type"] != "directory":
                        if "size" not in child:
                            raise CheckUnavailable("Directory file entry lacks size")
                        if positive_size(child["size"]):
                            return True
            except CheckUnavailable as exc:
                unavailable = exc
                continue
        else:
            if "size" not in entry:
                raise CheckUnavailable("File listing entry has no size")
            if positive_size(entry["size"]):
                return True
    if unavailable is not None:
        raise unavailable
    return False


class SFTPChecker:
    """Linux paths on the cluster; existing SSH connection, no saved credentials."""
    def __init__(self, sftp, workspace: str):
        if not workspace.startswith("/"):
            raise ValueError("Remote workspace must be absolute")
        self.sftp = sftp
        self.workspace = posixpath.normpath(workspace)

    def list_directory(self, path: str) -> list[dict]:
        try:
            resolved = self.sftp.normalize(path)
            if resolved != self.workspace and not resolved.startswith(self.workspace + "/"):
                raise CheckUnavailable("Resolved path outside the task workspace")
            items = self.sftp.listdir_attr(path)
        except CheckUnavailable:
            raise
        except FileNotFoundError:
            return []
        except OSError as exc:
            if getattr(exc, "errno", None) in (2, 20):
                return []
            raise CheckUnavailable(type(exc).__name__) from None
        except Exception as exc:
            raise CheckUnavailable(f"SFTP listing: {type(exc).__name__}") from None
        return [{"name": item.filename, "type": "directory" if stat.S_ISDIR(item.st_mode) else "file",
                 "size": item.st_size} for item in items]

    def __call__(self, file_path: str) -> bool:
        normalized = posixpath.normpath(file_path)
        # Normalize before joining, as upstream does. Keeping the joined '/.'
        # intact preserves its literal-dot lookup instead of scoring the root.
        full = normalized if normalized.startswith("/") else posixpath.join(self.workspace, normalized)
        scope_path = posixpath.normpath(full)
        if scope_path != self.workspace and not scope_path.startswith(self.workspace + "/"):
            raise CheckUnavailable("Output path is outside the declared remote task workspace")
        return check_listing_path(full, self.list_directory)


def parse_judge_output(raw: str) -> dict:
    start, end = raw.find("{"), raw.rfind("}") + 1
    data = json.loads(raw[start:end] if start != -1 and end != 0 else raw)
    if not isinstance(data, dict) or "success" not in data:
        raise ValueError("Judge response lacks required success field")
    return data


def score_judgment(raw: str, checker: Callable[[str], bool]) -> dict:
    data = parse_judge_output(raw)
    judge_success = data.get("success")
    if isinstance(judge_success, str):
        judge_success = judge_success.lower() == "true"
    generated_files = data.get("generated_files", [])
    if not isinstance(generated_files, list):
        generated_files = [generated_files] if generated_files else []
    all_passed = True
    results, errors, skipped = [], [], []
    for path in generated_files:
        # Preserve the published benchmark's skip rule, even for long paths.
        if not path or len(str(path)) > 255:
            skipped.append(path)
            continue
        try:
            passed = checker(str(path))
            results.append({"file": str(path), "passed": passed})
            if not passed:
                all_passed = False
        except CheckUnavailable as exc:
            results.append({"file": str(path), "passed": None, "error": str(exc)})
            errors.append(str(exc))
    if errors:
        return {"status": "ERROR", "success": None, "judge_success": bool(judge_success),
                "checker_all_passed": None, "generated_files": generated_files,
                "checker_results": results, "skipped_file_entries": skipped,
                "reason": data.get("reason"), "error": "File checks unavailable: " + "; ".join(errors)}
    success = bool(judge_success) and all_passed
    return {"status": "SUCCESS" if success else "FAILED", "success": success,
            "judge_success": bool(judge_success), "checker_all_passed": all_passed,
            "generated_files": generated_files, "checker_results": results,
            "skipped_file_entries": skipped, "reason": data.get("reason")}



def judge_call(prompt, model, base_url, key):
    import requests

    content = [{"type": "text", "text": prompt}]
    response = requests.post(
        base_url.rstrip("/") + "/chat/completions",
        headers={"Authorization": "Bearer " + key},
        json={"model": model, "messages": [{"role": "system", "content": content}], "max_tokens": 16384},
        allow_redirects=False, timeout=300,
    )
    if response.status_code != 200:
        raise RuntimeError(f"Judge endpoint returned HTTP {response.status_code}")
    return response.json()["choices"][0]["message"]["content"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--judge", choices=JUDGES, required=True)
    parser.add_argument("--request-model", help="Override the provider-specific judge identifier")
    parser.add_argument("--base-url", help="OpenAI-compatible HTTPS service root including /v1")
    parser.add_argument("--prepare-only", action="store_true", help="Validate inputs without network access")
    add_ssh_arguments(parser)
    args = parser.parse_args(argv)
    logs = args.run_dir.resolve() / "logs"
    if ROOT in logs.parents:
        parser.error("Use a run outside the checkout")
    meta = json.loads((logs / "metadata.json").read_text(encoding="utf-8"))
    if meta["status"] != "agent_completed":
        parser.error("Only a completed attempt with a final report can be judged")
    report = (logs / "last_response.txt").read_text(encoding="utf-8-sig")
    if not report.strip():
        parser.error("Missing final report")
    template = judge_template(meta["task_id"], meta["original_prompt_sha256"])
    prompt = report + "\n\n" + template
    digest = hashlib.sha256(prompt.encode()).hexdigest()
    if args.prepare_only:
        print(f"Judge prompt SHA-256 {digest}")
        return 0
    if not args.base_url or not args.base_url.startswith("https://"):
        parser.error("Specify the approved HTTPS judge service with --base-url")
    model = args.request_model or JUDGES[args.judge]
    output = logs / f"evaluation__{args.judge}.json"
    cache = logs / f"reply__{args.judge}.json"
    if output.exists():
        parser.error(f"Refusing to replace an existing evaluation in {output}")
    with connect(args) as client, client.open_sftp() as sftp:
        checker = SFTPChecker(sftp, meta["remote_workspace"])
        if cache.exists():
            reply = json.loads(cache.read_text(encoding="utf-8"))
            if reply["prompt_sha256"] != digest or reply["model"] != model:
                parser.error("Saved judge response belongs to a different prompt or model")
            raw = reply["raw"]
        else:
            key = os.environ.get("BIOMDBENCH_JUDGE_KEY") or getpass.getpass("Judge API key: ")
            raw = judge_call(prompt, model, args.base_url, key)
            parse_judge_output(raw)
            atomic_json(cache, {"raw": raw, "prompt_sha256": digest, "model": model})
        result = score_judgment(raw, checker)
    if result["status"] == "ERROR":
        raise RuntimeError("Remote checks unavailable. Retry with the saved judge response.")
    key = meta["group_id"] + "__" + meta["task_id"]
    result.update(
        benchmark_task_id=key, level=meta["task_id"].split("-")[0],
        engine=meta["engine"], llm_model=meta["model_requested"], reasoning_effort=meta["reasoning_effort"],
        run_status=meta["status"], wall_time_limit_seconds=meta["wall_time_limit_seconds"],
        agent_response=report, agent_response_sha256=hashlib.sha256(report.encode()).hexdigest(),
        judge_model=args.judge, judge_request_model=model, judge_raw_output=raw,
        file_check_backend="sftp", file_entries_checked=len(result["checker_results"]),
        file_checks_failed=sum(not r["passed"] for r in result["checker_results"]),
        file_entries_skipped=len(result["skipped_file_entries"]),
    )
    atomic_json(output, {key: result})
    print(f"{key} {result['status']} ({output})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
