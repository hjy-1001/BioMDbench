# SPONGE Judge 通过率显著性检验

## 数据与方法

- `qwen` Judge 文件：`final_clean_results/benchmark_SPONGE_20260425_103535__judge_qwen3-max.json`
- `GPT-5.4` Judge 文件：`final_clean_results/benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json`
- 样本量：`17` 个同一任务
- 检验方法：`McNemar exact test`
- 备择假设：`GPT-5.4` 作为 Judge 的最终通过率低于 `qwen3-max`
- 通过定义：结果 JSON 中 `status == "SUCCESS"`

## 总体通过率

| Judge | 通过数 | 总数 | 通过率 |
| --- | ---: | ---: | ---: |
| `qwen3-max` | 9 | 17 | 52.94% |
| `GPT-5.4` | 4 | 17 | 23.53% |
| 差值 `GPT - qwen` | - | - | -29.41 个百分点 |

## 配对列联表

| | GPT 成功 | GPT 失败 |
| --- | ---: | ---: |
| qwen 成功 | 4 | 5 |
| qwen 失败 | 0 | 8 |

解释：

- 两个 Judge 都判成功：`4`
- 两个 Judge 都判失败：`8`
- 只有 `qwen3-max` 判成功：`5`
- 只有 `GPT-5.4` 判成功：`0`

## 显著性检验结果

- 单侧 `p-value`：`0.031250`
- 双侧 `p-value`：`0.062500`
- 在 `alpha = 0.05` 下是否显著：`True`

- 结论：可以拒绝“两个 Judge 通过率相同”的零假设，支持 `GPT-5.4` 作为 Judge 的通过率显著低于 `qwen3-max`。

## 不一致任务

- 不一致任务数：`5`

| 任务 | Level | qwen 结果 | GPT 结果 |
| --- | --- | --- | --- |
| `SPONGE__L4-task3-2` | L4 | SUCCESS | FAILED |
| `SPONGE__L4-task3-4` | L4 | SUCCESS | FAILED |
| `SPONGE__L4-task4-1` | L4 | SUCCESS | FAILED |
| `SPONGE__L5-task2-1` | L5 | SUCCESS | FAILED |
| `SPONGE__L5-task3-1` | L5 | SUCCESS | FAILED |
