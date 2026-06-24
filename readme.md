# BioMDbench: Benchmarking LLM Agents for Biomolecular MD Simulation

This repository contains the BioMDbench task set, final benchmark results used in the manuscript, and scripts for reproducing the benchmark analyses and figures.

## Repository Layout

```text
BioMDbench/                 # 96 benchmark tasks, L0-L6
Supplementary_Data/         # survey and task-list supplementary files
server_results/
  main_benchmark/           # final judged JSON files for all model series
  failure_analysis/         # task-level failure-mode annotations
  methodology_validation/   # regenerated statistical validation tables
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

## Environment

The analysis scripts were tested in a Python 3.10 conda environment named `MD_benchmark`.

```bash
conda create -n MD_benchmark python=3.10
conda activate MD_benchmark
pip install -r requirements.txt
```

## Credentials And API Configuration

Benchmark submission requires a Sidereus account and judge-model API keys. Register at [https://sidereus-ai.com/](https://sidereus-ai.com/). If you encounter registration or login issues, contact `chemczy@stu.pku.edu.cn`.

API configuration is centralized in `scripts/config.py`, which reads variables from a local `.env` file at the repository root. The `.env` file is ignored by git. Create or edit `.env` with the following fields:

```bash
SERVER_URL=https://sidereus-ai.com
USERNAME=<your_sidereus_username>
PASSWORD=<your_sidereus_password>

REQUESTY_API=<your_requesty_api_key>
REQUESTY_BASE_URL=https://router.requesty.ai/v1
JUDGE_MODEL=openai/gpt-5.4

QWEN_API=<your_dashscope_or_qwen_api_key>
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_MAX_MODEL=qwen3-max

DEFAULT_TOOLBOX=SPONGE
DEFAULT_WORKSPACE_ID=
MAX_WAIT_TIME=3600
CHECK_INTERVAL=5
```

Do not commit `.env` or any generated online-run outputs.

## Local Reproduction From Released Results

These commands do not submit new benchmark tasks. They reproduce the paper analyses and figures from the final JSON files in `server_results/main_benchmark/`.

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

The smoke test verifies that all three model series have two final judged files, each with 96 task records, and that the figure source files and panel exports exist.

## Sidereus Online Smoke Test

To verify that your Sidereus credentials, file upload, and task-submission pathway work, run a one-task L0 smoke test. All smoke-test outputs should be written to `test_run/`, which is ignored by git.

```bash
mkdir -p test_run/sidereus_smoke
python scripts/evaluation/run_benchmark_toolbox_variants.py \
  --toolbox SPONGE_lowest \
  --llm_model qwen-32b \
  --levels L0 \
  --max_tasks 1 \
  --max_active_tasks 1 \
  --check_interval 30 \
  --server_timeout_minutes 5 \
  --result_dir test_run/sidereus_smoke
```

This command submits only one task. If the server-side MD run is not complete within the local timeout, the generated submission JSON may contain `SERVER_TIMEOUT`; this is sufficient for checking login, upload, and submission mechanics. Use `scripts/evaluation/run_final_results_eval.py` only after the submitted task is server-completed and after you have explicit approval to send benchmark content and agent outputs to external judge APIs.

## Running A Full Benchmark

The full benchmark can take a long time because higher-level tasks may run MD simulations on the server. Use a separate output directory, preferably under `test_run/`, when generating new runs.

```bash
python scripts/evaluation/run_benchmark_toolbox_variants.py \
  --toolbox SPONGE_lowest \
  --llm_model qwen-32b \
  --levels L0 L1 L2 L3 L4 L5 L6 \
  --max_active_tasks 12 \
  --check_interval 180 \
  --server_timeout_minutes 180 \
  --result_dir test_run/qwen3_32b_full
```

After all tasks are server-completed, judge the completed submission JSON:

```bash
python scripts/evaluation/run_final_results_eval.py \
  --input_json test_run/qwen3_32b_full/<submission>.json \
  --output_dir test_run/qwen3_32b_full/evaluated
```

External judge calls send task prompts and agent outputs to judge APIs. Use them only when this is acceptable for the data being evaluated.

## Inspecting Released Results

Use these files for manuscript-level verification:

- Model-scale success rates: `figures/figure3_plotted_data.csv`
- Evaluation ablation rates: `figures/figure4_ablation_data.csv`
- Final judged outputs: `server_results/main_benchmark/*/benchmark_final__judge_*.json`
- Failure-mode annotations: `server_results/failure_analysis/sponge_gpt_failure_reasons_current.json`
- Statistical validation: `server_results/methodology_validation/methodology_validation.md`

Task definitions are available in `Supplementary_Data/Supplementary_Data2/task.md` and `Supplementary_Data/Supplementary_Data2/task.xlsx`.
