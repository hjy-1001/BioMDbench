# SPONGE Judge 显著性检验

## 结论

- 检验问题：`GPT-5.4` 作为 Judge 时，`SPONGE` 的通过率是否显著低于 `qwen3-max`？
- 检验方法：`McNemar exact test`（配对单侧检验）
- 结论：`是`
- 单侧 `p` 值：`0.011230`
- 双侧 `p` 值：`0.022461`

## 数据

- 总任务数：`96`
- `qwen3-max` 通过：`66 / 96 = 68.75%`
- `openai/gpt-5.4` 通过：`57 / 96 = 59.38%`
- `qwen3-max` 95% CI：`[58.91%, 77.15%]`
- `openai/gpt-5.4` 95% CI：`[49.37%, 68.65%]`

## 配对列联表

| | GPT 通过 | GPT 不通过 |
| --- | ---: | ---: |
| qwen 通过 | 55 | 11 |
| qwen 不通过 | 2 | 28 |

说明：

- `qwen_only_pass = 11`：这些任务是 `qwen3-max` 判通过，但 `GPT-5.4` 判不通过
- `gpt_only_pass = 2`：这些任务是 `GPT-5.4` 判通过，但 `qwen3-max` 判不通过
- McNemar 检验只使用这两类不一致样本，因此这里真正参与显著性方向判断的是 `qwen_only_pass` 与 `gpt_only_pass` 的不对称程度

## 不一致任务

- `qwen_only_pass` 数量：`11`
- `gpt_only_pass` 数量：`2`
- `qwen_only_pass` 按 level 分布：`{'L1': 2, 'L2': 1, 'L3': 3, 'L4': 3, 'L5': 2}`

## 解释

- 如果 `GPT-5.4` 与 `qwen3-max` 没有系统性差异，那么两类不一致样本数量应大致接近。
- 当前结果中，`qwen_only_pass = 11`，`gpt_only_pass = 2`。
- 由于前者明显更多，且单侧 `p = 0.011230`，因此可以判断：`GPT-5.4` 作为 Judge 时，`SPONGE` 的通过率显著低于 `qwen3-max`。
