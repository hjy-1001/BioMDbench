# BioMDbench: Benchmarking LLM Agents for Biomolecular MD Simulation

This repository contains the BioMDbench task set, final benchmark results used in the manuscript, and scripts for reproducing the benchmark analyses and figures.

## Repository Layout

```text
BioMDbench/                 # 96 benchmark tasks, L0-L6
Supplementary_Data/         # survey and task-list supplementary files
server_results/
  main_benchmark/           # final judged JSON files for all model series
  failure_analysis/         # task-level failure-mode annotations
  methodology_validation/   # statistical validation outputs
figures/                    # Figure 3/4 exports, panel exports, plotted data
scripts/
  analysis/                 # statistical analyses used in the paper
  evaluation/               # benchmark submission and judging scripts
  figures/                  # Figure 3/4 plotting scripts
requirements.txt
```

The final model-scale benchmark files are organized as:

```text
server_results/main_benchmark/
  qwen3_max/
    benchmark_final__judge_openai-gpt-5.4.json
    benchmark_final__judge_qwen3-max.json
  qwen3_235b/
    benchmark_final__judge_openai-gpt-5.4.json
    benchmark_final__judge_qwen3-max.json
  qwen3_32b/
    benchmark_final__judge_openai-gpt-5.4.json
    benchmark_final__judge_qwen3-max.json
```

Each final JSON contains 96 task-level records.

## BioMDbench Task Descriptions

The detailed BioMDbench task descriptions are provided in `Supplementary_Data/Supplementary_Data2/task.md`. 

## Environment

You can run the benchmark in a conda environment using `requirements.txt`.

```bash
conda create -n MD_benchmark python=3.10
conda activate MD_benchmark
pip install -r requirements.txt
```

## Credentials And API Configuration

Benchmark submission requires a Sidereus account and judge-model API keys. Register at [https://sidereus-ai.com/](https://sidereus-ai.com/). If you encounter registration or login issues, contact `chemczy@stu.pku.edu.cn`.

Copy the provided environment template and fill in your Sidereus login and API keys:

```bash
cp .env.example .env
```

`scripts/config.py` reads the credentials and API settings from `.env`.

## Reproducing Released Results

Run the following commands to reproduce the paper analyses and figures from the final JSON files:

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

## Running A Full Benchmark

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

## Inspecting Released Results

Use these files for manuscript-level verification:

- Model-scale success rates: `figures/figure3_plotted_data.csv`
- Evaluation ablation rates: `figures/figure4_ablation_data.csv`
- Final judged outputs: `server_results/main_benchmark/*/benchmark_final__judge_*.json`
- Failure-mode annotations: `server_results/failure_analysis/sponge_gpt_failure_reasons_current.json`
- Statistical validation: `server_results/methodology_validation/methodology_validation.md`

Task definitions are available in `Supplementary_Data/Supplementary_Data2/task.md`.
