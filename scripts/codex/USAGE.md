# Codex runs on BioMDbench

## Read and verify the released data

The [SPONGE](../../server_results/main_benchmark/codex_sponge/) and [GROMACS](../../server_results/main_benchmark/codex_gromacs/) directories each contain one JSON file per judge. The same task key identifies the same attempt in both files. For example, `codex_sponge__L3-task1-1` corresponds to [L3-task1-1](../../BioMDbench/L3/task1-1/).

| Fields | Meaning |
| --- | --- |
| `agent_response` | Final report as a JSON string. Decode with `json.loads` to inspect the reported methods and results. |
| `judge_raw_output`, `reason`, `judge_request_model` | Judge reply, extracted explanation and provider model identifier. |
| `generated_files` | File entries extracted by this judge, in the order returned. A single string is kept as one list entry. |
| `checker_results`, `skipped_file_entries` | Each checked filename or pattern with its recorded Boolean result, and any entries skipped by the original checker. |
| `judge_success`, `checker_all_passed`, `success` | Judge decision, file check and hybrid decision. The hybrid criterion requires both component checks to pass. |
| `run_status`, `status` | Run outcome and evaluation status. An attempt without a final report remains in the denominator with `success=false` and null evaluation fields. |
| `agent_response_sha256`, `public_response_sha256` | SHA-256 of the original report and of the released UTF-8 report string, respectively. |

In the released text, each private workspace prefix is replaced by `/biomdbench/<configuration>/<task_id>/workspace`. Filenames, wildcard patterns, scientific content and recorded decisions are preserved. These paths identify artifacts in the original experiments. The repository does not host simulation trajectories, shell transcripts or cluster workspaces.

Run the following commands from the repository root with Python 3.10 or later. They use the standard library.

```bash
python scripts/codex/test_protocol.py
python scripts/analysis/summarize_jcim.py --check
```

The tests replay judge replies using the recorded file checks. The summary script verifies report hashes, component decisions and aggregate tables. Neither command contacts a model provider or accesses the original cluster.

## Prepare a new task

The portable runner reads the task directory directly. It stages the original agent instruction and molecular inputs in a new workspace, keeps the judge rubric out of that workspace and starts a separate ephemeral Codex process for each task. The controller keeps logs locally. Compute commands run through SSH within an existing Slurm allocation.

Preview a task without SSH, Codex or API calls. Use a separate destination for the live run because existing task directories cannot be reused.

```bash
python scripts/codex/run_task.py --prepare-only --engine SPONGE --task-id L0-task1-1 --output-root ../biomd-preview
```

Inspect `../biomd-preview/codex_sponge/L0-task1-1/logs/submitted_prompt.txt`. The runner appends the original instruction verbatim to the engine and transport instructions. The Windows client uses the study's PowerShell helper syntax. Other clients use POSIX shell syntax.

## Run on your own cluster

1. Install the optional packages with `python -m pip install paramiko requests`. Authenticate the local Codex CLI separately. The study used Codex CLI `0.165.0-alpha.1.2`, requested model `gpt-6.1-sol` and reasoning effort `high`. Other CLI versions may need different flags in `codex_arguments`. The model and effort are configurable with `--model` and `--reasoning-effort`.
2. Obtain a Slurm allocation with resources appropriate for the task. Choose an absolute shared path visible from both the login host and compute node. The runner invokes `srun` inside the allocation. It does not request new jobs. Install the relevant engine and analysis tools in the remote environment. Use `--env-script` if initialization is needed.
3. Verify the host key in your SSH known-hosts file. Use an SSH key or add `--ask-password` to enter a password interactively. Use a dedicated account with limited access. The workspace separates task inputs, but the remote shell has the permissions of that account.

The following Bash example reads your own host, username, allocation ID and remote path from environment variables. Use `--port` for a nondefault SSH port. Forward slashes in the local output path also work in PowerShell.

```bash
python scripts/codex/run_task.py \
  --engine SPONGE --task-id L0-task1-1 --output-root ../biomd-runs \
  --host "$CLUSTER_HOST" --user "$CLUSTER_USER" --job-id "$JOB_ID" \
  --remote-root "$REMOTE_ROOT" --cpus 8
```

Use `--engine GROMACS` for the other engine. Each invocation handles one task. To evaluate all levels, iterate over the directories matching `BioMDbench/L*/task*` and join the level and directory name with a hyphen. The study allowed 13,800 seconds per attempt except for SPONGE on L3-task1-1, which used 13,200 seconds. The runner applies these limits unless `--wall-time-seconds` overrides them.

For pass@1, keep the first attempt that started a model turn. The agent may diagnose and repair errors within that process. Retain unsuccessful attempts when calculating overall rates. The study used the task definitions from [commit d84c7c9](https://github.com/hjy-1001/BioMDbench/tree/d84c7c9fce5b26688ee3c58bba2b84a2a135cc00/BioMDbench).

## Score a new final report

Set `JUDGE_BASE_URL` to an approved OpenAI-compatible HTTPS endpoint including the API version path. The experiment used `https://router.requesty.ai/v1` with `openai/gpt-5.4` and `deepinfra/Qwen/Qwen3-Max`. Use `--request-model` if your provider uses another identifier. The script prompts for a key unless `BIOMDBENCH_JUDGE_KEY` is set. Each live request sends the final report and task rubric to that service. Keep credentials out of task directories.

```bash
for judge in openai-gpt-5.4 qwen3-max
do
  python scripts/codex/score_task.py \
    --run-dir ../biomd-runs/codex_sponge/L0-task1-1 --judge "$judge" \
    --host "$CLUSTER_HOST" --user "$CLUSTER_USER" --base-url "$JUDGE_BASE_URL"
done
```

Use `--prepare-only` to check the judge prompt locally. Live scoring reads the files on the remote system via SFTP. It checks nonempty files, patterns and direct children of named directories. Empty entries and strings longer than 255 characters are skipped. Under the study rule, zero failed checks gives a checker pass even when every entry is skipped. The public path substitution preserves which entries crossed the length threshold.

Each judge writes a reply cache and an `evaluation__<judge>.json` file under the run's `logs/` directory. A transport error leaves the reply available for another file check. Existing evaluations are never replaced. Local outputs contain the actual workspace paths. Review and sanitize them before sharing.
