# BioMDbench: Benchmarking LLM Agents for Biomolecular MD Simulation

BioMDbench contains 96 biomolecular simulation tasks across seven difficulty levels (L0–L6). The [JCIM study](https://doi.org/10.1021/acs.jcim.6c03446) evaluates three SPONGE Agent configurations and Codex with two molecular dynamics engines.

## Benchmark results

Each cell shows how many of the 96 tasks passed both the indicated judge and the file checker. The links in the first column open the task-level JSON files for both judges.

| Harness | Agent model | MD engine | GPT-5.4 judge | Qwen3-Max judge |
| --- | --- | --- | ---: | ---: |
| [SPONGE Agent](server_results/main_benchmark/qwen3_32b/) | Qwen3-32B | SPONGE | 12/96 (12.5%) | 17/96 (17.7%) |
| [SPONGE Agent](server_results/main_benchmark/qwen3_235b/) | Qwen3-235B | SPONGE | 14/96 (14.6%) | 24/96 (25.0%) |
| [SPONGE Agent](server_results/main_benchmark/qwen3_max/) | Qwen3-Max | SPONGE | 57/96 (59.4%) | 66/96 (68.8%) |
| [Codex](server_results/main_benchmark/codex_sponge/) | GPT-6.1 Sol (high) | SPONGE | 81/96 (84.4%) | 83/96 (86.5%) |
| [Codex](server_results/main_benchmark/codex_gromacs/) | GPT-6.1 Sol (high) | GROMACS | 71/96 (74.0%) | 75/96 (78.1%) |

The agent model and harness vary together across the two groups. These comparisons measure the performance of the complete configurations.

[Success rates by level and scoring criterion](figures/jcim/success_rates.csv) · [Differences between judges](figures/jcim/judge_differences.csv) · [Primary failure counts](figures/jcim/failure_counts.csv)

<details>
<summary>View Figures 3 and 4 regenerated from the released scores</summary>

![Figure 3. Hybrid pass rates by task level and across all 96 tasks. Error bars show 95% Wilson confidence intervals.](figures/jcim/figure3.png)

![Figure 4. Scoring ablations, differences between judges, and primary reasons for unsuccessful tasks.](figures/jcim/figure4.png)

</details>

## Reproduce the JCIM results offline

Run these commands from the repository root with Python 3.10. The first two commands use only the standard library. Plotting requires Matplotlib. No account, API key, GPU, or simulation rerun is needed.

```bash
python scripts/analysis/summarize_jcim.py --check
python scripts/analysis/summarize_jcim.py
python scripts/figures/plot_jcim.py
```

The first command checks the released tables against all ten score files and the task-level failure labels. The next two commands regenerate the tables and figures in [`figures/jcim/`](figures/jcim/).

- **Figure 3 and Figure 4a,b** use [success_rates.csv](figures/jcim/success_rates.csv). Each row gives counts and percentages for hybrid, judge-only and checker-only scoring. `All` pools the 96 tasks. The 95% Wilson intervals apply to the hybrid rates.
- **Figure 4c** uses [judge_differences.csv](figures/jcim/judge_differences.csv). Each difference is the Qwen3-Max hybrid pass rate minus the GPT-5.4 hybrid pass rate, in percentage points.
- **Figure 4d** uses [one retrospective label per unsuccessful task](server_results/failure_analysis/jcim_primary_failures.csv) under GPT-5.4 judging. This analysis covers SPONGE Agent with Qwen3-Max (39 tasks) and Codex with SPONGE (15 tasks). The labels describe the primary failure reason and do not affect the scores.

## Codex evaluation protocol

We used Codex CLI `0.165.0-alpha.1.2` with the requested model `gpt-6.1-sol` and reasoning effort `high`. Each task–engine pair ran in a fresh process and workspace using the [original task prompt and inputs](https://github.com/hjy-1001/BioMDbench/tree/d84c7c9fce5b26688ee3c58bba2b84a2a135cc00/BioMDbench) and general instructions for the engine and computing environment.

**Pass@1** uses the first attempt in which the model started. Codex could correct errors within that attempt. Of 192 attempts, 189 produced reports. Both judges evaluated each of these reports, giving 378 judgments. Three attempts ended before a final report and counted as unsuccessful under all scoring criteria.

| MD engine | Task | Run status |
| --- | --- | --- |
| SPONGE | L1-task3-2 | `controller_interrupted` |
| GROMACS | L1-task5-5 | `controller_interrupted` |
| GROMACS | L3-task3-3 | `agent_error` |

The four Codex JSON files contain scores and run metadata. Raw reports, trajectories and execution logs are excluded. Each key ends in the benchmark task ID, for example `codex_sponge__L3-task1-1`. The two judges share the same report hash (`agent_response_sha256`) for each completed attempt.

- `success` is true when both `judge_success` and `checker_all_passed` are true. A run without a report has `status` set to `ERROR`, `success` set to false, and null component scores.
- The checker tests file entries extracted by each judge. The records give the numbers of checked, skipped and failed entries. Under the original rule, zero failed checks yields a checker pass even if no entry was checked. This occurred once for Codex with SPONGE on `L1-task5-2` under the Qwen3-Max judge. Its only entry was skipped.

## Repository Layout

```text
BioMDbench/                 # 96 benchmark tasks, L0-L6
Supplementary_Data/         # survey and task-list supplementary files
server_results/
  main_benchmark/           # final judged JSON files for all model series
  failure_analysis/         # task-level failure-mode annotations
  methodology_validation/   # statistical validation outputs
figures/
  jcim/                     # five-configuration comparison, Figures 3 and 4
  panels/                   # original SPONGE Agent panels
scripts/
  analysis/                 # statistical analyses used in the paper
  evaluation/               # benchmark submission and judging scripts
  figures/                  # Figure 3/4 plotting scripts
requirements.txt
```

Each configuration under [`server_results/main_benchmark/`](server_results/main_benchmark/) has two 96-record files, `benchmark_final__judge_openai-gpt-5.4.json` and `benchmark_final__judge_qwen3-max.json`.

## BioMDbench Task Descriptions

The detailed BioMDbench task descriptions are provided in [Supplementary Data 2](Supplementary_Data/Supplementary_Data2/task.md).

## Environment

You can run the benchmark in a conda environment using `requirements.txt`.

```bash
conda create -n MD_benchmark python=3.10
conda activate MD_benchmark
pip install -r requirements.txt
```

## Credentials for online SPONGE Agent runs

Benchmark submission requires a Sidereus account and judge-model API keys. Register at [https://sidereus-ai.com/](https://sidereus-ai.com/). If you encounter registration or login issues, contact `chemczy@stu.pku.edu.cn`.

Copy the provided environment template and fill in your Sidereus login and API keys:

```bash
cp .env.example .env
```

`scripts/config.py` reads the credentials and API settings from `.env`.

## Pipeline checks and original SPONGE Agent analyses

The smoke test checks the task counts and status codes for all five configurations. The remaining commands reproduce the original three-configuration SPONGE Agent analyses. They write to separate paths and leave the JCIM comparison in `figures/jcim/` unchanged.

```bash
python scripts/evaluation/smoke_test_pipeline.py
python scripts/analysis/methodology_validation.py
python scripts/figures/plot_figure3.py
python scripts/figures/plot_figure4.py
```

Expected outputs:

- `server_results/methodology_validation/methodology_validation.md`
- `server_results/methodology_validation/*.csv`
- `figures/figure3.{pdf,svg,png}`
- `figures/figure4.{pdf,svg,png}`
- `figures/panels/*.pdf`, `*.svg`, and `*.png`
- `figures/figure3_plotted_data.csv`
- `figures/figure4_ablation_data.csv`

## Running SPONGE Agent on Sidereus

Before launching a full benchmark, run one L0 task for each model series to check Sidereus login, file upload, task submission, and model selection.

The benchmark uses the following toolbox and model identifiers:

| Model series | Toolbox | `--llm_model` |
| --- | --- | --- |
| Qwen3-Max | `SPONGE` | `qwen` |
| Qwen3-235B | `SPONGE_low` | `qwen-235b` |
| Qwen3-32B | `SPONGE_lowest` | `qwen-32b` |

```bash
mkdir -p test_run/sidereus_smoke/qwen3_max
python scripts/evaluation/run_benchmark_toolbox_variants.py \
  --toolbox SPONGE \
  --llm_model qwen \
  --levels L0 \
  --max_tasks 1 \
  --max_active_tasks 1 \
  --check_interval 30 \
  --result_dir test_run/sidereus_smoke/qwen3_max

mkdir -p test_run/sidereus_smoke/qwen3_235b
python scripts/evaluation/run_benchmark_toolbox_variants.py \
  --toolbox SPONGE_low \
  --llm_model qwen-235b \
  --levels L0 \
  --max_tasks 1 \
  --max_active_tasks 1 \
  --check_interval 30 \
  --result_dir test_run/sidereus_smoke/qwen3_235b

mkdir -p test_run/sidereus_smoke/qwen3_32b
python scripts/evaluation/run_benchmark_toolbox_variants.py \
  --toolbox SPONGE_lowest \
  --llm_model qwen-32b \
  --levels L0 \
  --max_tasks 1 \
  --max_active_tasks 1 \
  --check_interval 30 \
  --result_dir test_run/sidereus_smoke/qwen3_32b
```

Each command submits one task. `--check_interval` controls server-status polling, not task runtime. Run `scripts/evaluation/run_final_results_eval.py` only for `SERVER_COMPLETED` records and only when external judge evaluation is permitted for the submitted content.

`run_benchmark_toolbox_variants.py` accepts the following key arguments:

| Argument | Meaning |
| --- | --- |
| `--toolbox` | Sidereus toolbox name used by the agent run. In this benchmark, use `SPONGE`, `SPONGE_low`, or `SPONGE_lowest` for Qwen3-Max, Qwen3-235B, or Qwen3-32B, respectively. |
| `--llm_model` | Agent LLM identifier sent to Sidereus. In this benchmark, use `qwen`, `qwen-235b`, or `qwen-32b`. |
| `--levels` | Benchmark levels to submit, such as `L0` for a smoke test or `L0 L1 L2 L3 L4 L5 L6` for the full benchmark. |
| `--max_tasks` | Total number of selected benchmark tasks to submit after level filtering. `--max_tasks 1` means submit only the first selected task. The default `0` means submit all selected tasks. |
| `--max_active_tasks` | Maximum number of server-side tasks allowed to run at the same time. This controls concurrency, not the total number of tasks. For example, `--max_tasks 96 --max_active_tasks 12` submits 96 tasks in total, but keeps at most 12 active on the server at once. |
| `--check_interval` | Number of seconds between automatic server-status checks while the runner is active. This is not a timeout. |
| `--result_dir` | Directory for generated submission JSON files. |

The runner writes a submission JSON file containing the Sidereus `server_task_id`, submission metadata, status fields, message counts, and completion timestamps. Active tasks are queried every `--check_interval` seconds and the JSON is updated in place. Server-side tasks can also be inspected from the Sidereus web interface using the recorded `server_task_id`.

The full benchmark can take many hours because higher-level tasks may run MD simulations on the server. Write new online-run outputs to a separate directory such as `test_run/<model_series>_full`.

```bash
python scripts/evaluation/run_benchmark_toolbox_variants.py \
  --toolbox <toolbox> \
  --llm_model <llm_model> \
  --levels L0 L1 L2 L3 L4 L5 L6 \
  --max_active_tasks 12 \
  --check_interval 180 \
  --result_dir test_run/<model_series>_full
```

After all tasks are server-completed, judge the completed submission JSON:

```bash
python scripts/evaluation/run_final_results_eval.py \
  --input_json test_run/qwen3_max_full/<submission>.json \
  --output_dir test_run/qwen3_max_full/evaluated
```

For Qwen3-235B and Qwen3-32B runs, replace the input JSON and output directory with the corresponding `test_run/qwen3_235b_full/` or `test_run/qwen3_32b_full/` path.

External judge calls send task prompts and agent outputs to judge APIs.
