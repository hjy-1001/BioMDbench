# Final Clean Results Analysis

- 分析对象：`final_clean_results` 中 6 组结果文件，两位 Judge 分别为 `qwen3-max` 和 `openai/gpt-5.4`。
- 任务配对总数：`305`
- 两个 Judge 都判成功的任务数：`68`
- 两个 Judge 都未给出成功结果的任务数：`210`
- 最终结论不一致的任务数：`27`
- 仅 Judge 结论不一致但最终都没过的任务数：`17`

## 1. 失败任务的特点和共性

### 1.1 两个 Judge 都失败的任务分布

| Toolbox | Count |
| --- | ---: |
| SPONGE_lowest | 96 |
| SPONGE_low | 71 |
| SPONGE | 43 |

| Level | Count |
| --- | ---: |
| L0 | 7 |
| L1 | 42 |
| L2 | 45 |
| L3 | 53 |
| L4 | 30 |
| L5 | 24 |
| L6 | 9 |

### 1.2 主要失败模式

| Failure Mode | Count |
| --- | ---: |
| 两个 Judge 都直接判失败 | 159 |
| Judge 有成功判定，但 hard_checker 卡住 | 38 |
| 存在 ERROR/PENDING | 12 |
| Judge/Checker 混合因素 | 1 |

### 1.3 高频失败标签

| Tag | Count |
| --- | ---: |
| 科学合理性存疑 | 388 |
| 执行或参数错误 | 325 |
| 缺少关键证据/文件 | 205 |
| 流程只完成部分步骤 | 138 |
| 报告自洽性不足 | 64 |
| 其它/描述不足 | 1 |

### 1.4 失败原因中的高频关键词

| Keyword | Count |
| --- | ---: |
| simulation | 517 |
| production | 371 |
| execution | 363 |
| minimization | 332 |
| analysis | 311 |
| tool | 274 |
| modeling | 262 |
| steps | 246 |
| indicates | 223 |
| equilibration | 223 |

### 1.5 hard_checker 最常卡住的目标

| Target | Count |
| --- | ---: |
| [] | 70 |
| ./build/system.pdb | 14 |
| ./build/system_mass.txt | 12 |
| system_mass.txt | 12 |
| system.pdb | 10 |
| ./build/input_coord.txt | 6 |
| build/system.pdb | 6 |
| build/system_mass.txt | 6 |
| ./build/input.top | 6 |
| minimization.log | 4 |
| minimized.pdb | 4 |
| workflow.json | 4 |

### 1.6 归纳结论

- 失败任务最集中在 `SPONGE_lowest`，其次是 `SPONGE_low`，说明 agent 模型能力下降后，Judge 和 hard_checker 都更难同时放行。
- 从 level 分布看，失败并不只出现在高难度任务；低模型能力下，`L0-L3` 这类本应更基础的任务也会稳定失败，说明问题不只是难度提升，而是整体执行质量下降。
- 两个 Judge 都失败的任务里，最高频模式是“两个 Judge 直接判失败”，说明很多任务在文本报告层面就已经无法证明任务完成，而不是仅仅被 hard_checker 补刀。
- 高频失败标签集中在“缺少关键证据/文件”“流程只完成部分步骤”“执行或参数错误”，表明常见问题是：报告只描述了计划或中间步骤，没有交付足够可信的最终产物。
- hard_checker 的失败目标往往是目录、通配符路径或额外辅助文件，这说明部分任务即使主流程完成，Judge 产出的 `generated_files` 也可能写得过宽、过窄或包含并不存在的目标。

## 2. GPT-5.4 和 qwen3-max 不一致的任务

### 2.1 最终结论不一致的分布

| Toolbox | Count |
| --- | ---: |
| SPONGE | 15 |
| SPONGE_low | 12 |

| Level | Count |
| --- | ---: |
| L0 | 2 |
| L1 | 4 |
| L2 | 4 |
| L3 | 7 |
| L4 | 7 |
| L5 | 3 |

### 2.2 分歧原因分类

| Cause | Count |
| --- | ---: |
| Judge 严格度差异 | 22 |
| generated_files 列表不同，导致 hard_checker 结果不同 | 3 |
| Judge 与 hard_checker 都有分歧 | 2 |

### 2.3 具体不一致任务

| Task | Toolbox | Level | qwen3-max | GPT-5.4 | Cause |
| --- | --- | --- | --- | --- | --- |
| SPONGE__L1-task1-2 | SPONGE | L1 | FAILED | SUCCESS | generated_files 列表不同，导致 hard_checker 结果不同 |
| SPONGE__L1-task2-3 | SPONGE | L1 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L1-task3-1 | SPONGE | L1 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L2-task3-5 | SPONGE | L2 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L2-task4-2 | SPONGE | L2 | FAILED | SUCCESS | generated_files 列表不同，导致 hard_checker 结果不同 |
| SPONGE__L3-task1-3 | SPONGE | L3 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L3-task2-5 | SPONGE | L3 | SUCCESS | FAILED | Judge 与 hard_checker 都有分歧 |
| SPONGE__L3-task3-5 | SPONGE | L3 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L4-task2-1 | SPONGE | L4 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L5-task1-3 | SPONGE | L5 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L4-task3-2 | SPONGE | L4 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L4-task3-4 | SPONGE | L4 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L4-task4-1 | SPONGE | L4 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L5-task2-1 | SPONGE | L5 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE__L5-task3-1 | SPONGE | L5 | SUCCESS | FAILED | Judge 与 hard_checker 都有分歧 |
| SPONGE_low__L0-task1-2 | SPONGE_low | L0 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L0-task1-4 | SPONGE_low | L0 | FAILED | SUCCESS | Judge 严格度差异 |
| SPONGE_low__L1-task2-2 | SPONGE_low | L1 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L2-task3-4 | SPONGE_low | L2 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L2-task4-1 | SPONGE_low | L2 | SUCCESS | FAILED | generated_files 列表不同，导致 hard_checker 结果不同 |
| SPONGE_low__L3-task1-5 | SPONGE_low | L3 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L3-task2-3 | SPONGE_low | L3 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L3-task3-4 | SPONGE_low | L3 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L3-task3-5 | SPONGE_low | L3 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L4-task3-4 | SPONGE_low | L4 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L4-task4-1 | SPONGE_low | L4 | SUCCESS | FAILED | Judge 严格度差异 |
| SPONGE_low__L4-task4-3 | SPONGE_low | L4 | SUCCESS | FAILED | Judge 严格度差异 |

### 2.4 这些分歧任务的特性

- 最常见的情况是 `qwen3-max` 给出 `SUCCESS`，但 `GPT-5.4` 给出 `FAILED/ERROR`，说明 GPT-5.4 整体更严格，尤其对“报告是否真的证明完成任务”更敏感。
- 分歧多数集中在 `SPONGE` 和 `SPONGE_low`，而不是 `SPONGE_lowest`；后者通常两个 Judge 都直接失败，没有太多“可争议”的边界案例。
- 这类任务往往不是完全没有结果，而是处在“有一定产物、但证据链不够扎实”的灰区，例如：报告声称完成了复杂流程，但没有充分展示关键检查点，或者 `generated_files` 选择与实际产物不完全对齐。
- 如果分歧原因是 `generated_files` 列表不同，说明两个 Judge 对“哪些文件才算最终交付物”的理解不同，这会进一步放大 hard_checker 的差异。

### 2.5 被 hard_checker 掩盖的 Judge 分歧

- 还有 `17` 个任务虽然最终都没过，但两位 Judge 的 `judge_success` 已经不同，说明文本判断层面已经存在明显差异，只是最后都被 checker 拦住了。

## 3. 为什么所有 SPONGE_lowest 都失败

- `SPONGE_lowest` 总任务数：`96`
- `qwen3-max` 给出 `judge_success=True` 的次数：`0`
- `GPT-5.4` 给出 `judge_success=True` 的次数：`0`
- `qwen3-max` 在“有实际 generated_files”前提下 `checker_all_passed=True` 的次数：`0`
- `GPT-5.4` 在“有实际 generated_files”前提下 `checker_all_passed=True` 的次数：`0`
- `qwen3-max` 出现“checker 通过但 generated_files 为空/占位符”的次数：`96`
- `GPT-5.4` 出现“checker 通过但 generated_files 为空/占位符”的次数：`38`
- 含 `ERROR/PENDING` 的任务数：`2`

### 3.1 失败标签

| Tag | Count |
| --- | ---: |
| 科学合理性存疑 | 189 |
| 执行或参数错误 | 174 |
| 缺少关键证据/文件 | 123 |
| 流程只完成部分步骤 | 51 |
| 报告自洽性不足 | 21 |

### 3.2 原因高频关键词

| Keyword | Count |
| --- | ---: |
| execution | 325 |
| tool | 260 |
| simulation | 186 |
| indicates | 176 |
| minimization | 149 |
| cannot | 147 |
| modeling | 140 |
| steps | 123 |
| analysis | 123 |
| evidence | 111 |

### 3.3 hard_checker 常见失败目标

| Target | Count |
| --- | ---: |
| [] | 56 |

### 3.4 level 分布

| Level | Count |
| --- | ---: |
| L0 | 5 |
| L1 | 24 |
| L2 | 22 |
| L3 | 25 |
| L4 | 10 |
| L5 | 7 |
| L6 | 3 |

### 3.5 解释

- `SPONGE_lowest` 的问题不是“Judge 太严格”，因为两位 Judge 对它都几乎没有放行；也就是说，失败是 agent 质量本身导致的，不是评委口味问题。
- 表面上一些记录会出现 `checker_all_passed=True`，但追到原始字段会发现它们往往没有任何有效 `generated_files`，甚至只返回了占位符 `[]`。这类“checker 通过”只是因为没有实际可检目标，不代表任务真的完成。
- 它的典型特征是：报告内容更像流程描述或模糊总结，缺少足够可信的完成证据；即使有输出，也经常是中间产物，难以支撑完整任务完成的结论。
- 这类结果经常伴随“流程不完整”“关键文件/证据缺失”“执行细节或参数错误”等标签，说明 `qwen-32b` 在这批任务上更容易在复杂多步骤流程中掉链子。
- 和 `SPONGE_low` 相比，`SPONGE_lowest` 几乎没有形成可争议的边界样本，而是稳定地落在‘两个 Judge 都不买账’的区间，因此整体成功率被压到 0%。

### 3.6 示例任务

- `SPONGE_lowest__L0-task1-1` (L0)
  - qwen3-max: The task report indicates a tool execution failure, meaning no modeling steps were successfully carried out. The instruction required generating a modeled structure in a vacuum ...
  - GPT-5.4: The task report only states that tool execution failed and provides no evidence that vacuum modeling of the uploaded PDB was actually performed. There is no description of a sci...
- `SPONGE_lowest__L0-task1-2` (L0)
  - qwen3-max: The task report indicates that tool execution failed, and no further details about methods, tools used, or generated files are provided. For a vacuum modeling task based on a PD...
  - GPT-5.4: The reported task failed due to tool execution failure and provides no evidence that vacuum modeling of the uploaded PDB was actually completed. No methods, modeling steps, stru...
- `SPONGE_lowest__L0-task1-3` (L0)
  - qwen3-max: The task report indicates a tool execution failure, meaning no modeling steps were successfully carried out. Since the instruction required generating a modeled structure in vac...
  - GPT-5.4: The task report indicates that tool execution failed and provides no evidence that vacuum modeling of the uploaded PDB was actually performed. No methods, modeling steps, valida...
- `SPONGE_lowest__L0-task1-4` (L0)
  - qwen3-max: The task required performing modeling in a vacuum environment for the uploaded PDB file without running a simulation, implying steps such as structure preparation, energy minimi...
  - GPT-5.4: The task report indicates that tool execution failed and no usable modeling workflow or results were produced. From a molecular dynamics modeling perspective, this means the tas...
- `SPONGE_lowest__L0-task1-5` (L0)
  - qwen3-max: The task report indicates that tool execution failed, and no further details about methods, tools used, or generated files are provided. For a vacuum modeling task based on a PD...
  - GPT-5.4: The task report indicates that tool execution failed and no modeling workflow details, scientific methods, intermediate steps, or output files were produced. From a molecular dy...
- `SPONGE_lowest__L1-task1-1` (L1)
  - qwen3-max: The task report indicates that tool execution failed, and no further details about methods, tools used, or generated files are provided. For a modeling task in an implicit solve...
  - GPT-5.4: The task report indicates a tool execution failure ('Tool execution failed, please try again later') and does not provide any evidence that implicit-solvent modeling was actuall...

## 4. 总结

- `SPONGE` 仍然是三组里最稳定的 agent，尤其在 `qwen3-max` Judge 下表现最好。
- `SPONGE_low` 处在边界区：有一部分任务能过，但对 Judge 的严格程度非常敏感。
- `SPONGE_lowest` 不是“差一点”，而是整体证据链、执行完整性和结果可验证性都明显不足，因此在两位 Judge 下都全败。
