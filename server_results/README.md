# Server Results

This directory contains the cleaned benchmark outputs used by the manuscript analyses and figures.

Directory layout:

- `main_benchmark/qwen3_max/`: final judged outputs for the Qwen3-Max-powered SPONGE Agent.
- `main_benchmark/qwen3_235b/`: final judged outputs for the Qwen3-235B-powered SPONGE Agent.
- `main_benchmark/qwen3_32b/`: final judged outputs for the Qwen3-32B-powered SPONGE Agent.
- `failure_analysis/`: current 39-case task-level failure-mode table and human-readable audit table.
- `methodology_validation/`: regenerated statistical tests and validation tables.

Each model directory contains one final JSON per judge: `benchmark_final__judge_openai-gpt-5.4.json` and `benchmark_final__judge_qwen3-max.json`. Earlier benchmark shards and transient review summaries are intentionally excluded so that the manuscript figures trace only to the final result set.
