# GPT-5.4 Judge 下 LLM 智力对成功率影响的显著性检验

## 检验设置

- 比较对象：`SPONGE` vs `SPONGE_low`
- Judge：`openai/gpt-5.4`
- 任务对齐方式：按相同 benchmark `task_id` 成对比较
- 统计方法：`McNemar exact test`
- 原假设：两种 agent 在同一任务上的成功概率相同
- 备择假设：`SPONGE_low` 的成功率低于 `SPONGE`

## 数据来源

- `SPONGE (L0-L3, L6)`：`final_clean_results/benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json`
- `SPONGE (L4-L5)`：`final_clean_results/benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json`
- `SPONGE_low (L0-L3)`：`final_clean_results/benchmark_SPONGE_low_20260425_103535__judge_openai-gpt-5.4.json`
- `SPONGE_low (L4-L6)`：`final_clean_results/benchmark_SPONGE_low_20260427_105939__judge_openai-gpt-5.4.json`

## 总体结果

- 成对任务数：`96`
- `SPONGE` 成功数：`57/96 = 59.38%`
- `SPONGE_low` 成功数：`14/96 = 14.58%`
- 成功率差值：`44.79` 个百分点

## McNemar 列联表

- 两者都成功：`13`
- 两者都失败：`38`
- 仅 `SPONGE` 成功：`44`
- 仅 `SPONGE_low` 成功：`1`

## 显著性检验

- 单侧 `p` 值：`1.307e-12`
- 双侧 `p` 值：`2.615e-12`
- 在 `alpha = 0.05` 下，单侧检验结果：`显著`

## 结论

- 结果支持：在 `GPT-5.4` 作为 Judge 时，`SPONGE_low` 的成功率显著低于 `SPONGE`，说明更高能力的底层 LLM 在这组分子模拟 benchmark 上带来了显著更高的任务完成率。

## 分 Level 成功数

| Level | 任务数 | SPONGE 成功 | SPONGE_low 成功 |
| --- | ---: | ---: | ---: |
| L0 | 5 | 5 | 2 |
| L1 | 24 | 21 | 6 |
| L2 | 22 | 16 | 2 |
| L3 | 25 | 11 | 4 |
| L4 | 10 | 3 | 0 |
| L5 | 7 | 1 | 0 |
| L6 | 3 | 0 | 0 |

## 不一致任务

| 任务 | Level | 不一致类型 |
| --- | --- | --- |
| `L0-task1-1` | L0 | SPONGE success only |
| `L0-task1-2` | L0 | SPONGE success only |
| `L0-task1-5` | L0 | SPONGE success only |
| `L1-task1-1` | L1 | SPONGE success only |
| `L1-task2-1` | L1 | SPONGE success only |
| `L1-task2-2` | L1 | SPONGE success only |
| `L1-task4-1` | L1 | SPONGE success only |
| `L1-task4-10` | L1 | SPONGE success only |
| `L1-task4-2` | L1 | SPONGE success only |
| `L1-task4-4` | L1 | SPONGE success only |
| `L1-task4-5` | L1 | SPONGE success only |
| `L1-task4-7` | L1 | SPONGE success only |
| `L1-task4-8` | L1 | SPONGE success only |
| `L1-task4-9` | L1 | SPONGE success only |
| `L1-task5-2` | L1 | SPONGE success only |
| `L1-task5-3` | L1 | SPONGE success only |
| `L1-task5-4` | L1 | SPONGE success only |
| `L1-task6` | L1 | SPONGE success only |
| `L2-task1-1` | L2 | SPONGE success only |
| `L2-task1-2` | L2 | SPONGE success only |
| `L2-task1-3` | L2 | SPONGE success only |
| `L2-task1-4` | L2 | SPONGE success only |
| `L2-task2-1` | L2 | SPONGE success only |
| `L2-task2-2` | L2 | SPONGE success only |
| `L2-task2-3` | L2 | SPONGE success only |
| `L2-task3-1` | L2 | SPONGE success only |
| `L2-task3-4` | L2 | SPONGE success only |
| `L2-task4-1` | L2 | SPONGE success only |
| `L2-task4-3` | L2 | SPONGE success only |
| `L2-task5-2` | L2 | SPONGE success only |
| `L2-task5-3` | L2 | SPONGE success only |
| `L2-task5-4` | L2 | SPONGE success only |
| `L3-task1-2` | L3 | SPONGE success only |
| `L3-task2-1` | L3 | SPONGE_low success only |
| `L3-task2-3` | L3 | SPONGE success only |
| `L3-task3-1` | L3 | SPONGE success only |
| `L3-task3-4` | L3 | SPONGE success only |
| `L3-task5-2` | L3 | SPONGE success only |
| `L3-task5-3` | L3 | SPONGE success only |
| `L3-task5-4` | L3 | SPONGE success only |
| `L3-task5-5` | L3 | SPONGE success only |
| `L4-task3-1` | L4 | SPONGE success only |
| `L4-task3-3` | L4 | SPONGE success only |
| `L4-task4-3` | L4 | SPONGE success only |
| `L5-task1-3` | L5 | SPONGE success only |
