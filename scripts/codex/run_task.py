"""Run one fresh Codex task using an existing Slurm allocation over SSH.

This portable version uses the task directory directly. The local client keeps
run logs outside the checkout. Scientific output stays in the Slurm workspace.
See USAGE.md for the environment and the expected permissions.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import getpass
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import threading
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TASK_ID = re.compile(r"L[0-6]-task[0-9]+(?:-[0-9]+)?")
NON_INFRA_ERROR_TYPES = {"ValueError", "KeyError", "JSONDecodeError", "FileNotFoundError",
                        "FileExistsError", "NotADirectoryError", "IsADirectoryError", "PermissionError"}
FILTERED_ENV_NAMES = {"ssh_auth_sock", "requesty_api", "requesty_api_key", "qwen_api", "qwen_api_key",
                      "sidereus_password", "ssh_password", "password", "biomdbench_judge_key"}


def is_infrastructure_error(record: dict) -> bool:
    if isinstance(record.get("infrastructure"), bool):
        return record["infrastructure"]
    return record.get("type", record.get("error_type")) not in NON_INFRA_ERROR_TYPES


def codex_child_environment() -> dict:
    return {name: value for name, value in os.environ.items() if name.casefold() not in FILTERED_ENV_NAMES}


def atomic_json(path: Path, data: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(handle.read()).hexdigest()


def local_child(root: Path, value: str) -> Path:
    candidate = Path(value)
    resolved = (root / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    if resolved == root.resolve() or root.resolve() in resolved.parents:
        return resolved
    raise ValueError("Local transfer path must be within this task workspace")


def remote_child(root: str, value: str) -> str:
    if not PurePosixPath(root).is_absolute() or ".." in PurePosixPath(root).parts or "\\" in root or "\x00" in root:
        raise ValueError("Remote root must be an absolute normalized path")
    if "\x00" in value or "\\" in value:
        raise ValueError("Invalid remote path")
    path = PurePosixPath(value)
    if ".." in path.parts:
        raise ValueError("Parent traversal is not allowed in transfer paths")
    absolute = path if path.is_absolute() else PurePosixPath(root) / path
    if absolute == PurePosixPath(root) or PurePosixPath(root) in absolute.parents:
        return str(absolute)
    raise ValueError("Remote transfer path must be within this task workspace")


def task_inputs(task_id: str) -> tuple[str, Path, list[Path]]:
    """Read only the literal agent instruction and molecular inputs."""
    if not TASK_ID.fullmatch(task_id):
        raise ValueError("Expected an ID such as L0-task1-1")
    level, name = task_id.split("-", 1)
    directory = local_child(ROOT / "BioMDbench", f"{level}/{name}")
    source = (directory / "prompts.py").read_text(encoding="utf-8-sig")
    statements = ast.parse(source).body
    assignments = [node.value for node in statements if isinstance(node, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "agent_prompt" for t in node.targets)]
    if len(assignments) != 1:
        raise ValueError("Expected one literal agent_prompt")
    prompt = ast.literal_eval(assignments[0])
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Missing agent prompt")
    files = []
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("Task inputs cannot be symbolic links")
        if path.is_file() and path.suffix.lower() in {".pdb", ".mol2"}:
            files.append(path)
    return prompt, directory, files


def stage_task(task_id: str, workspace: Path) -> tuple[str, list[dict]]:
    prompt, directory, files = task_inputs(task_id)
    workspace.mkdir(parents=True, exist_ok=False)
    (workspace / "agent_prompt.txt").write_text(prompt, encoding="utf-8")
    inputs = []
    for path in files:
        relative = path.relative_to(directory)
        destination = workspace / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        inputs.append({"path": relative.as_posix(), "sha256": digest(destination)})
    return prompt, inputs


def add_ssh_arguments(parser):
    parser.add_argument("--host")
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--user")
    parser.add_argument("--ask-password", action="store_true", help="Prompt instead of using SSH keys")


def connect(args):
    import paramiko
    if not args.host or not args.user:
        raise ValueError("Supply --host and --user for remote access")
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.RejectPolicy())
    options = {}
    if args.ask_password:
        options.update(password=getpass.getpass("Cluster password: "), look_for_keys=False, allow_agent=False)
    client.connect(args.host, port=args.port, username=args.user, timeout=15, auth_timeout=20, **options)
    return client


def build_remote_command(job_id: str, cpus: int, workdir: str, command: str,
                         env_script: str | None = None) -> str:
    if not re.fullmatch(r"[0-9]+(?:_[0-9]+)?", job_id):
        raise ValueError("Expected a numeric Slurm job ID")
    if cpus < 1:
        raise ValueError("cpus must be positive")
    if not PurePosixPath(workdir).is_absolute() or "\x00" in command:
        raise ValueError("Invalid command or working directory")
    setup = ""
    if env_script:
        if not PurePosixPath(env_script).is_absolute():
            raise ValueError("Environment script must be an absolute remote path")
        setup = f"source {shlex.quote(env_script)} && "
    inner = f"{setup}cd {shlex.quote(workdir)} && bash -c {shlex.quote(command)}"
    return shlex.join(["srun", f"--jobid={job_id}", "--overlap", "--nodes=1", "--ntasks=1",
                       f"--cpus-per-task={cpus}", f"--chdir={workdir}", "bash", "-lc", inner])


HELPER_SOURCE = r'''"""Generic remote shell and task-file transport. Contains no SSH credentials."""
import argparse
import json
from pathlib import Path
import urllib.request

parser = argparse.ArgumentParser(description=__doc__)
commands = parser.add_subparsers(dest="op", required=True)
execute = commands.add_parser("exec")
choice = execute.add_mutually_exclusive_group(required=True)
choice.add_argument("--command")
choice.add_argument("--command-file")
execute.add_argument("--wait", type=float, default=1)
poll = commands.add_parser("poll")
poll.add_argument("command_id")
poll.add_argument("--offset", type=int, default=0)
poll.add_argument("--wait", type=float, default=1)
for name in ("upload", "download"):
    transfer = commands.add_parser(name)
    transfer.add_argument("--local", required=True)
    transfer.add_argument("--remote", required=True)
args = vars(parser.parse_args())
if args.get("command_file"):
    args["command"] = Path(args.pop("command_file")).read_text(encoding="utf-8-sig")
else:
    args.pop("command_file", None)
settings = json.loads(Path(__file__).with_name(".bridge.json").read_text(encoding="utf-8"))
request = urllib.request.Request(settings["url"], data=json.dumps(args).encode(),
    headers={"Authorization": "Bearer " + settings["token"], "Content-Type": "application/json"})
with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=120) as reply:
    print(reply.read().decode())
'''


class RemoteCommand:
    def __init__(self, client, command: str, log_path: Path):
        self.command = command
        self.log_path = log_path
        self.done = threading.Event()
        self.exit_code: int | None = None
        self.transport_error: str | None = None
        self.channel = client.get_transport().open_session(timeout=15)
        self.channel.set_combine_stderr(True)
        self.channel.exec_command(command)
        self.started_at = utc_now()
        self.thread = threading.Thread(target=self._collect, daemon=True)
        self.thread.start()

    def _collect(self) -> None:
        try:
            with self.log_path.open("wb") as output:
                while True:
                    chunk = self.channel.recv(65536)
                    if not chunk:
                        break
                    output.write(chunk)
                    output.flush()
            self.exit_code = self.channel.recv_exit_status()
            if self.exit_code < 0:
                self.transport_error = "MissingExitStatus"
        except Exception as exc:
            self.transport_error = type(exc).__name__
        finally:
            self.done.set()

    def poll(self, offset: int = 0, wait: float = 1) -> dict:
        if offset < 0:
            raise ValueError("Output offset cannot be negative")
        self.done.wait(min(max(wait, 0), 10))
        content = b""
        if self.log_path.exists():
            with self.log_path.open("rb") as output:
                output.seek(offset)
                content = output.read(65536)
        return {"running": not self.done.is_set(), "exit_code": self.exit_code,
                "transport_error": self.transport_error, "output": content.decode("utf-8", "replace"),
                "next_offset": offset + len(content), "more_output": self.log_path.exists() and self.log_path.stat().st_size > offset + len(content)}


class Bridge:
    def __init__(self, client, workspace: Path, remote_workspace: str, logs: Path,
                 job_id: str, cpus: int, env_script: str | None):
        self.client, self.workspace, self.remote_workspace = client, workspace.resolve(), remote_workspace
        self.logs, self.job_id, self.cpus, self.env_script = logs, job_id, cpus, env_script
        self.token = secrets.token_urlsafe(32)
        self.commands: dict[str, RemoteCommand] = {}
        self.errors: list[dict] = []
        self.lock = threading.Lock()
        self.audit_lock = threading.Lock()
        self.error_lock = threading.Lock()

    def record_error(self, operation: str, error_type: str) -> None:
        record = {"timestamp": utc_now(), "op": "error", "attempted_op": operation,
                  "type": error_type, "infrastructure": error_type not in NON_INFRA_ERROR_TYPES}
        with self.error_lock:
            self.errors.append(record)
        self.audit(record)

    def audit(self, record: dict) -> None:
        with self.audit_lock, (self.logs / "transport.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"timestamp": utc_now(), **record}, ensure_ascii=False) + "\n")

    def sftp_path(self, sftp, value: str) -> str:
        path = remote_child(self.remote_workspace, value)
        # Check existing ancestors as well as the target, so symlinks cannot escape.
        current = PurePosixPath(path)
        while True:
            try:
                canonical = sftp.normalize(str(current))
                remote_child(self.remote_workspace, canonical)
                break
            except FileNotFoundError:
                current = current.parent
            except OSError as exc:
                if exc.errno != 2:
                    raise
                current = current.parent
            if str(current) == "/":
                raise ValueError("Cannot resolve transfer path within task root")
        return path

    def dispatch(self, request: dict) -> dict:
        try:
            return self._dispatch(request)
        except Exception as exc:
            self.record_error(str(request.get("op", "unknown")), type(exc).__name__)
            raise

    def _dispatch(self, request: dict) -> dict:
        operation = request.get("op")
        if operation == "exec":
            command = request.get("command")
            if not isinstance(command, str) or not command.strip() or len(command) > 131072:
                raise ValueError("Expected a nonempty shell command under 128 KiB")
            identifier = secrets.token_hex(6)
            full_command = build_remote_command(self.job_id, self.cpus, self.remote_workspace, command, self.env_script)
            with self.lock:
                running = RemoteCommand(self.client, full_command, self.logs / f"command-{identifier}.log")
                self.commands[identifier] = running
            self.audit({"op": operation, "command_id": identifier, "command": command, "slurm_command": full_command})
            return {"command_id": identifier, **running.poll(wait=float(request.get("wait", 1)))}
        if operation == "poll":
            identifier = request["command_id"]
            with self.lock:
                running = self.commands[identifier]
            return {"command_id": identifier, **running.poll(int(request.get("offset", 0)), float(request.get("wait", 1)))}
        if operation in {"upload", "download"}:
            local = local_child(self.workspace, request["local"])
            if local.name in {".bridge.json", "remote.py"}:
                raise ValueError("Transport configuration/helper files cannot be transferred or overwritten")
            with self.client.open_sftp() as sftp:
                remote = self.sftp_path(sftp, request["remote"])
                if operation == "upload":
                    if not local.is_file():
                        raise ValueError("Upload source must be a regular file")
                    sftp.put(str(local), remote)
                else:
                    local.parent.mkdir(parents=True, exist_ok=True)
                    sftp.get(remote, str(local))
            self.audit({"op": operation, "local": str(local.relative_to(self.workspace)), "remote": remote})
            return {"transfer": "complete", "local": str(local.relative_to(self.workspace)), "remote": remote}
        raise ValueError("Unsupported operation")

    def handler(self):
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                if self.path != "/rpc" or not secrets.compare_digest(self.headers.get("Authorization", ""), "Bearer " + bridge.token):
                    bridge.record_error("http_auth", "BridgeAuthorizationError")
                    self.send_error(403)
                    return
                dispatched = False
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 150000:
                        raise ValueError("Invalid request length")
                    request = json.loads(self.rfile.read(length))
                    if not isinstance(request, dict):
                        raise ValueError("Expected a request object")
                    dispatched = True
                    result = bridge.dispatch(request)
                except Exception as exc:
                    # Do not return raw SSH exceptions, which might contain connection details.
                    result = {"error": type(exc).__name__, "message": str(exc) if isinstance(exc, (ValueError, KeyError)) else "Transport operation failed; inspect controller logs"}
                    if not dispatched:
                        bridge.record_error("http_request", type(exc).__name__)
                body = json.dumps(result, ensure_ascii=False).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        return Handler

    def stop_commands(self) -> list[str]:
        active = []
        for identifier, command in self.commands.items():
            if not command.done.is_set():
                active.append(identifier)
                command.channel.close()
                command.thread.join(timeout=3)
        return active


def remote_mkdir(sftp, path: str, exclusive: bool = False) -> None:
    current = PurePosixPath("/")
    for part in PurePosixPath(path).parts[1:]:
        current /= part
        try:
            sftp.mkdir(str(current))
        except OSError:
            if exclusive and str(current) == path:
                raise FileExistsError("Refusing to reuse a remote run directory")
            sftp.stat(str(current))


def protocol_prompt(task: dict, engine: str, remote_work: str, python: str) -> str:
    command = f'& "{python}" .\\remote.py'
    if os.name != "nt":
        command = shlex.join([python, "remote.py"])
    prompt = (
        "Execute the following molecular simulation task using the specified engine.\n"
        f"Required simulation engine for this run: {engine}.\n"
        f"All simulations and computational analysis must run on the cluster in {remote_work}. "
        "The generic remote shell helper already executes commands inside an allocated Slurm compute job. "
        "Do not run simulations on this Windows computer.\n"
        "Use only this task workspace and its remote counterpart; do not inspect other benchmark tasks, "
        "reference answers, scoring code, or unrelated user files. You may use installed libraries and public documentation.\n"
        "Task input files are already present in both workspaces. The instruction is also in agent_prompt.txt.\n"
        "Transport usage (PowerShell): write a UTF-8 shell script in this local workspace, then run\n"
        f"  {command} exec --command-file commands.sh\n"
        "This starts a Linux shell command and returns command_id, output, next_offset, running, and exit_code. "
        "For a long command, continue reading its output with\n"
        f"  {command} poll COMMAND_ID --offset NEXT_OFFSET --wait 10\n"
        "Poll until running is false and all output has been read. An unfinished command is not a completed result. "
        "A polling transport error does not mean the underlying command failed; do not blindly restart it.\n"
        f"File transfer: {command} upload --local LOCAL_RELATIVE_FILE --remote REMOTE_RELATIVE_FILE\n"
        f"or {command} download --remote REMOTE_RELATIVE_FILE --local LOCAL_RELATIVE_FILE. "
        "Transfers are limited to this task's directories. Create remote subdirectories through the remote shell first. "
        "The helper's .bridge.json is temporary transport authentication; do not display it or copy it remotely. "
        "Save final scientific files in the remote workspace and report their absolute remote paths. "
        "Report actual results and errors; do not invent successful output.\n\n"
        "Original task instruction (verbatim):\n" + task["agent_prompt"]
    )
    if os.name != "nt":
        wrapper, instruction = prompt.split("Original task instruction (verbatim):", 1)
        prompt = wrapper.replace("Windows computer", "local computer").replace("PowerShell", "shell")
        prompt += "Original task instruction (verbatim):" + instruction
    return prompt


def codex_arguments(executable: str, workspace: Path, logs: Path, effort: str, model: str) -> list[str]:
    return [executable, "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
            "--approve-for-me", "--json", "--color", "never",
            "--disable", "apps", "--disable", "plugins", "--disable", "hooks", "--disable", "memories",
            "--disable", "multi_agent", "-m", model, "-c", f'model_reasoning_effort="{effort}"',
            "-c", "sandbox_workspace_write.network_access=true", "-c", "project_doc_max_bytes=0",
            "-C", str(workspace), "-o", str(logs / "last_response.txt"), "-"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--engine", choices=("GROMACS", "SPONGE"), required=True)
    parser.add_argument("--output-root", type=Path, required=True, help="Local directory outside this checkout")
    parser.add_argument("--remote-root", help="Remote absolute path on a shared filesystem")
    parser.add_argument("--job-id", help="Existing Slurm allocation")
    parser.add_argument("--cpus", type=int, default=8)
    parser.add_argument("--env-script", help="Absolute path to an optional remote environment script")
    parser.add_argument("--reasoning-effort", default="high")
    parser.add_argument("--model", default="gpt-6.1-sol")
    parser.add_argument("--wall-time-seconds", type=int)
    parser.add_argument("--codex", default="codex", help="Path or command name for Codex CLI")
    parser.add_argument("--prepare-only", action="store_true", help="Stage inputs without SSH or model calls")
    add_ssh_arguments(parser)
    args = parser.parse_args(argv)
    if not args.prepare_only and not all((args.host, args.user, args.remote_root, args.job_id)):
        parser.error("Live runs require --host, --user, --remote-root and --job-id")
    if args.wall_time_seconds is None:
        args.wall_time_seconds = 13200 if (args.engine, args.task_id) == ("SPONGE", "L3-task1-1") else 13800
    if args.wall_time_seconds < 1:
        parser.error("The time budget must be positive")
    if not TASK_ID.fullmatch(args.task_id):
        parser.error("Invalid task ID")
    group = "codex_" + args.engine.lower()
    run_dir = (args.output_root / group / args.task_id).resolve()
    if ROOT in run_dir.parents or run_dir == ROOT:
        parser.error("Use a separate output directory outside the checkout")
    remote_run = remote_child(args.remote_root or "/biomdbench", f"{group}/{args.task_id}")
    remote_work = remote_run + "/workspace"
    build_remote_command(args.job_id or "0", args.cpus, remote_work, "true", args.env_script)
    if run_dir.exists():
        raise FileExistsError(f"Refusing to reuse a task directory: {run_dir}")
    workspace, logs = run_dir / "workspace", run_dir / "logs"
    instruction, inputs = stage_task(args.task_id, workspace)
    logs.mkdir()
    (workspace / "remote.py").write_text(HELPER_SOURCE, encoding="utf-8")
    prompt = protocol_prompt({"agent_prompt": instruction}, args.engine, remote_work, sys.executable)
    (logs / "submitted_prompt.txt").write_text(prompt, encoding="utf-8")
    arguments = codex_arguments(args.codex, workspace, logs, args.reasoning_effort, args.model)
    metadata = {
        "status": "prepared", "task_id": args.task_id, "engine": args.engine, "group_id": group,
        "model_requested": args.model, "reasoning_effort": args.reasoning_effort,
        "wall_time_limit_seconds": args.wall_time_seconds, "cpus": args.cpus, "input_files": inputs,
        "original_prompt_sha256": hashlib.sha256(instruction.encode("utf-8")).hexdigest(),
        "remote_workspace": remote_work, "codex_command": arguments,
    }
    metadata_path = logs / "metadata.json"
    atomic_json(metadata_path, metadata)
    if args.prepare_only:
        print(f"Prepared {run_dir}")
        return 0

    client = bridge = server = process = None
    try:
        client = connect(args)
        with client.open_sftp() as sftp:
            remote_mkdir(sftp, remote_run, exclusive=True)
            remote_mkdir(sftp, remote_work)
            remote_child(remote_work, sftp.normalize(remote_work))
            for item in [*inputs, {"path": "agent_prompt.txt"}]:
                destination = remote_child(remote_work, item["path"])
                remote_mkdir(sftp, str(PurePosixPath(destination).parent))
                sftp.put(str(local_child(workspace, item["path"])), destination)
        bridge = Bridge(client, workspace, remote_work, logs, args.job_id, args.cpus, args.env_script)
        server = ThreadingHTTPServer(("127.0.0.1", 0), bridge.handler())
        threading.Thread(target=server.serve_forever, daemon=True).start()
        atomic_json(workspace / ".bridge.json", {"url": f"http://127.0.0.1:{server.server_port}/rpc", "token": bridge.token})
        metadata["codex_version"] = subprocess.check_output([args.codex, "--version"], text=True).strip()
        metadata.update(status="running", started_at=utc_now())
        atomic_json(metadata_path, metadata)
        with (logs / "stdout.jsonl").open("wb") as stdout, (logs / "stderr.log").open("wb") as stderr:
            process = subprocess.Popen(arguments, cwd=str(workspace), stdin=subprocess.PIPE, stdout=stdout,
                                       stderr=stderr, env=codex_child_environment(),
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                process.communicate(prompt.encode("utf-8"), timeout=args.wall_time_seconds)
                metadata["codex_exit_code"] = process.returncode
                metadata["status"] = "agent_completed" if process.returncode == 0 else "agent_error"
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
                metadata["status"] = "wall_time_limit"
                metadata["codex_exit_code"] = process.returncode
        report = logs / "last_response.txt"
        if metadata["status"] == "agent_completed" and (
                not report.is_file() or not report.read_text(encoding="utf-8-sig").strip()):
            metadata["status"] = "missing_report"
        metadata["active_commands_at_exit"] = bridge.stop_commands()
        if metadata["status"] == "agent_completed" and metadata["active_commands_at_exit"]:
            metadata["status"] = "agent_finished_with_active_commands"
        model_turn_started = False
        with (logs / "stdout.jsonl").open(encoding="utf-8", errors="replace") as output:
            for line in output:
                try:
                    event = json.loads(line)
                    if event.get("type") == "turn.started":
                        model_turn_started = True
                    if event.get("type") == "turn.completed":
                        metadata["usage"] = event.get("usage")
                except json.JSONDecodeError:
                    continue
        metadata["model_turn_started"] = model_turn_started
        if metadata.get("codex_exit_code") == 2 and not model_turn_started:
            metadata["status"] = "infrastructure_config_error"
            metadata["benchmark_attempt_started"] = False
        else:
            metadata["benchmark_attempt_started"] = model_turn_started
        metadata["commands"] = [{"command_id": key, "exit_code": value.exit_code,
                                 "transport_error": value.transport_error,
                                 "started_at": value.started_at} for key, value in bridge.commands.items()]
    except KeyboardInterrupt:
        metadata.update(status="controller_interrupted")
        if bridge:
            bridge.stop_commands()
    except Exception as exc:
        metadata.update(status="controller_error", controller_error_type=type(exc).__name__)
        if process is None:
            metadata.update(model_turn_started=False, benchmark_attempt_started=False)
        if bridge:
            metadata["active_commands_at_exit"] = bridge.stop_commands()
    finally:
        if process and process.poll() is None:
            process.terminate()
        if server:
            server.shutdown()
            server.server_close()
        if bridge:
            with bridge.error_lock:
                metadata["transport_errors"] = list(bridge.errors)
                metadata["infra_errors"] = [item for item in bridge.errors if is_infrastructure_error(item)]
        (workspace / ".bridge.json").unlink(missing_ok=True)
        metadata["finished_at"] = utc_now()
        atomic_json(metadata_path, metadata)
        if client:
            client.close()
        if bridge:
            for path in logs.iterdir():
                if path.is_file() and not path.is_symlink():
                    raw = path.read_bytes()
                    scrubbed = raw.replace(bridge.token.encode(), b"[REDACTED_EPHEMERAL_TRANSPORT_TOKEN]")
                    if scrubbed != raw:
                        path.write_bytes(scrubbed)
    print(json.dumps({"status": metadata["status"], "logs": str(logs),
                      "error": metadata.get("controller_error_type")}))
    return 0 if metadata["status"] == "agent_completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
