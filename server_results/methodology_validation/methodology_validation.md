# Methodology Validation Analyses

These analyses use the current `server_results/` files and quantify whether BioMDbench levels, judge selection, and the hybrid judge-plus-checker protocol behave as intended.

## Difficulty-Level Trend

| agent_llm | judge | n | successes | success_rate | spearman_rho_level_vs_success | spearman_p | odds_ratio_per_level | logit_p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3-Max | openai-gpt-5.4 | 96 | 57 | 0.594 | -0.545 | 9.24e-09 | 0.357 | 5.57e-06 |
| Qwen3-Max | qwen3-max | 96 | 66 | 0.688 | -0.414 | 2.8e-05 | 0.492 | 0.000161 |
| Qwen3-235B | openai-gpt-5.4 | 96 | 14 | 0.146 | -0.252 | 0.0133 | 0.532 | 0.0173 |
| Qwen3-235B | qwen3-max | 96 | 24 | 0.25 | -0.104 | 0.313 | 0.798 | 0.195 |
| Qwen3-32B | openai-gpt-5.4 | 96 | 12 | 0.125 | -0.288 | 0.0045 | 0.462 | 0.0116 |
| Qwen3-32B | qwen3-max | 96 | 17 | 0.177 | -0.195 | 0.0567 | 0.652 | 0.0512 |

## Judge Agreement

| agent_llm | n | agreement | cohen_kappa | qwen_only_success | gpt_only_success | mcnemar_p |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3-Max | 96 | 0.865 | 0.709 | 11 | 2 | 0.0225 |
| Qwen3-235B | 96 | 0.875 | 0.613 | 11 | 1 | 0.00635 |
| Qwen3-32B | 96 | 0.885 | 0.556 | 8 | 3 | 0.227 |

## Model Comparisons

| judge | model_a | model_b | n | model_a_only_success | model_b_only_success | mcnemar_p |
| --- | --- | --- | --- | --- | --- | --- |
| openai-gpt-5.4 | Qwen3-Max | Qwen3-235B | 96 | 44 | 1 | 2.61e-12 |
| openai-gpt-5.4 | Qwen3-Max | Qwen3-32B | 96 | 45 | 0 | 5.68e-14 |
| openai-gpt-5.4 | Qwen3-235B | Qwen3-32B | 96 | 10 | 8 | 0.815 |
| qwen3-max | Qwen3-Max | Qwen3-235B | 96 | 46 | 4 | 4.46e-10 |
| qwen3-max | Qwen3-Max | Qwen3-32B | 96 | 51 | 2 | 3.18e-13 |
| qwen3-max | Qwen3-235B | Qwen3-32B | 96 | 18 | 11 | 0.265 |

## Evaluation-Protocol Ablation

| agent_llm | judge | n | hybrid_success | hybrid_rate | judge_only_success | judge_only_rate | checker_only_success | checker_only_rate | judge_pass_checker_fail | checker_pass_judge_fail |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3-Max | openai-gpt-5.4 | 96 | 57 | 0.594 | 60 | 0.625 | 81 | 0.844 | 3 | 24 |
| Qwen3-Max | qwen3-max | 96 | 66 | 0.688 | 75 | 0.781 | 84 | 0.875 | 9 | 18 |
| Qwen3-235B | openai-gpt-5.4 | 96 | 14 | 0.146 | 36 | 0.375 | 40 | 0.417 | 22 | 26 |
| Qwen3-235B | qwen3-max | 96 | 24 | 0.25 | 55 | 0.573 | 48 | 0.5 | 31 | 24 |
| Qwen3-32B | openai-gpt-5.4 | 96 | 12 | 0.125 | 12 | 0.125 | 43 | 0.448 | 0 | 31 |
| Qwen3-32B | qwen3-max | 96 | 17 | 0.177 | 55 | 0.573 | 58 | 0.604 | 38 | 41 |
