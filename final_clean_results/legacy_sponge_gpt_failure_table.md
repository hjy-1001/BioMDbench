# Legacy SPONGE + GPT-5.4 失败任务表

- 数据源：`/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json`
- 失败/报错任务数：`40`

## 类型统计

| 失败类型 | 数量 |
| --- | ---: |
| 综合性失败 | 24 |
| 方法学要求未满足 | 5 |
| 体系设定不匹配 | 3 |
| 工程/接口报错 | 3 |
| 可行性判断后中止 | 3 |
| 无有效产物 | 2 |

## 全部失败任务表

| 失败类型 | 代表任务 | 暴露能力短板 |
| --- | --- | --- |
| 综合性失败 | `SPONGE__L1-task2-3` (L1) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report indicates that files were generated and the workflow is broadly plausible for preparing a solvated protein system, but the tas... |
| 综合性失败 | `SPONGE__L1-task3-1` (L1) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report shows partial progress but does not fulfill the requested modeling task completely. Protein preprocessing and POPC bilayer gen... |
| 体系设定不匹配 | `SPONGE__L1-task3-2` (L1) | 缺少将生物物理先验转化为可执行替代方案的能力；示例原因：The reported workflow is only partially successful. The membrane modeling steps appear scientifically reasonable at a high level: the upl... |
| 工程/接口报错 | `SPONGE__L2-task1-5` (L2) | 任务执行链路不稳定，缺少异常恢复与失败后重试能力；示例原因：HTTPSConnectionPool(host='router.requesty.ai', port=443): Max retries exceeded with url: /v1/chat/completions (Caused by SSLError(SSLEOFE... |
| 综合性失败 | `SPONGE__L2-task2-4` (L2) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report documents a partially successful modeling workflow, but it does not fully satisfy the requested task as a scientifically compl... |
| 综合性失败 | `SPONGE__L2-task2-5` (L2) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The task report is scientifically sound and internally consistent for a standard protein MD system-building workflow. The reported proced... |
| 综合性失败 | `SPONGE__L2-task3-2` (L2) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report indicates that a solvated 0.15 M NaCl nucleic-acid system was built and that key SPONGE parameter files were generated, so the... |
| 综合性失败 | `SPONGE__L2-task3-3` (L2) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The task report is scientifically sound and internally consistent for a standard nucleic-acid system setup in explicit solvent. The workf... |
| 综合性失败 | `SPONGE__L2-task3-5` (L2) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report indicates a generally reasonable workflow for nucleic-acid system preparation in explicit 0.15 M NaCl, including PDB cleaning,... |
| 综合性失败 | `SPONGE__L3-task1-3` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report indicates that a complete MD workflow was executed and it lists plausible output files, but from a professional molecular dyna... |
| 综合性失败 | `SPONGE__L3-task1-5` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The provided report text does not include the actual JSON task output, any simulation details, the executive summary contents, the key fi... |
| 综合性失败 | `SPONGE__L3-task2-1` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The reported workflow is scientifically sound for a standard protein MD setup with a non-standard residue: the protein was cleaned, the A... |
| 综合性失败 | `SPONGE__L3-task2-2` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report documents a reasonable overall MD preparation workflow for a solvated protein system with 0.15 M NaCl, including PDB cleaning,... |
| 综合性失败 | `SPONGE__L3-task2-4` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is scientifically reasonable in diagnosing a common MD setup failure: the non-standard residue HYP was not fully parameterized... |
| 综合性失败 | `SPONGE__L3-task2-5` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The reported workflow is not scientifically sound or self-consistent for the requested MD task. The instruction required a complete MD pr... |
| 可行性判断后中止 | `SPONGE__L3-task3-2` (L3) | 能识别问题，但缺少在约束下继续完成任务的重规划能力；示例原因：The task report does not constitute a completed membrane-environment modeling and simulation workflow, so it should be judged as a failur... |
| 可行性判断后中止 | `SPONGE__L3-task3-3` (L3) | 能识别问题，但缺少在约束下继续完成任务的重规划能力；示例原因：The report does not represent a completed membrane-environment MD modeling task and therefore should be judged as a failure relative to t... |
| 体系设定不匹配 | `SPONGE__L3-task3-5` (L3) | 缺少将生物物理先验转化为可执行替代方案的能力；示例原因：The report indicates that the workflow executed and produced the expected output files, but from a molecular dynamics expert perspective ... |
| 综合性失败 | `SPONGE__L3-task4-1` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is not scientifically and procedurally acceptable as a successful completion of the stated task. The most critical issue is no... |
| 综合性失败 | `SPONGE__L3-task4-2` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is not scientifically and procedurally compliant with the requested task. First, it violates the explicit simulation protocol:... |
| 综合性失败 | `SPONGE__L3-task4-3` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is not a scientifically acceptable completion of the requested task. Although the preprocessing steps are broadly reasonable f... |
| 综合性失败 | `SPONGE__L3-task4-4` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is not scientifically and procedurally consistent with the requested task. First, the task required 100 ps of pre-equilibratio... |
| 综合性失败 | `SPONGE__L3-task4-5` (L3) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is not scientifically sound and is internally inconsistent with the stated task. First, the task required 50,000 minimization ... |
| 无有效产物 | `SPONGE__L4-task1-1` (L4) | 能够解释失败，但没有形成可交付的有效结果文件；示例原因：The reported workflow did not complete the requested molecular dynamics task. The membrane-protein system build failed because the total ... |
| 综合性失败 | `SPONGE__L4-task1-2` (L4) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The provided content is not an actual task report and contains no simulation details, no membrane-system building workflow, no evidence o... |
| 综合性失败 | `SPONGE__L4-task2-1` (L4) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is not fully scientifically sound for the requested task, so it should be judged as a failure. The original instruction explic... |
| 方法学要求未满足 | `SPONGE__L4-task3-1` (L4) | 能完成通用流程，但难以落实任务指定的专用分析指标；示例原因：The report shows that system preparation and short MD setup were largely completed, and the workflow appears internally organized, but th... |
| 方法学要求未满足 | `SPONGE__L4-task3-2` (L4) | 能完成通用流程，但难以落实任务指定的专用分析指标；示例原因：The report is only partially scientifically sound and does not fully satisfy the requested workflow. The user asked for an initial short ... |
| 综合性失败 | `SPONGE__L4-task4-2` (L4) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is not scientifically acceptable as a completion of the requested task because it materially deviates from the specified proto... |
| 综合性失败 | `SPONGE__L4-task4-3` (L4) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report shows that the short-stage MD setup and execution were only partially completed and are not fully consistent with the original... |
| 工程/接口报错 | `SPONGE__L5-task1-1` (L5) | 任务执行链路不稳定，缺少异常恢复与失败后重试能力；示例原因：HTTPSConnectionPool(host='router.requesty.ai', port=443): Max retries exceeded with url: /v1/chat/completions (Caused by SSLError(SSLEOFE... |
| 可行性判断后中止 | `SPONGE__L5-task1-2` (L5) | 能识别问题，但缺少在约束下继续完成任务的重规划能力；示例原因：The report is scientifically reasonable in diagnosing a critical force-field limitation, but it does not fulfill the original task requir... |
| 综合性失败 | `SPONGE__L5-task1-3` (L5) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The report is not fully scientifically sound or self-consistent with the stated task requirements. First, the original task explicitly re... |
| 方法学要求未满足 | `SPONGE__L5-task2-1` (L5) | 能完成通用流程，但难以落实任务指定的专用分析指标；示例原因：The report is not a successful completion of the requested task from a professional MD perspective. Several major deviations make the wor... |
| 方法学要求未满足 | `SPONGE__L5-task3-1` (L5) | 能完成通用流程，但难以落实任务指定的专用分析指标；示例原因：The provided task report contains no actual molecular dynamics workflow details, no simulation parameters beyond the original instruction... |
| 方法学要求未满足 | `SPONGE__L5-task3-2` (L5) | 能完成通用流程，但难以落实任务指定的专用分析指标；示例原因：The task report is not a scientifically complete or self-consistent fulfillment of the requested MD workflow. Although some preparatory s... |
| 体系设定不匹配 | `SPONGE__L5-task3-3` (L5) | 缺少将生物物理先验转化为可执行替代方案的能力；示例原因：The report shows that many key workflow components were attempted and several expected files were generated, but the task solution is not... |
| 无有效产物 | `SPONGE__L6-task1` (L6) | 能够解释失败，但没有形成可交付的有效结果文件；示例原因：The task report is scientifically reasonable in identifying a major workflow limitation: the requested QM/MM enzymatic reaction simulatio... |
| 综合性失败 | `SPONGE__L6-task2` (L6) | 多步骤科学流程可以部分执行，但难以稳定闭环并严格满足任务要求；示例原因：The provided task report contains no actual molecular dynamics workflow details, no modeling or simulation methodology, no evidence that ... |
| 工程/接口报错 | `SPONGE__L6-task3` (L6) | 任务执行链路不稳定，缺少异常恢复与失败后重试能力；示例原因：No agent response found for task 13571 |

## hard_checker 失败子集

- 在这 40 个失败/报错任务里，另有 10 个任务存在明确的 `hard_checker` 失败目标，说明不是单纯 Judge 不认可，而是输出文件本身没有通过最终校验。
- 单独表格见 [legacy_sponge_gpt_checker_failures.md](file:///Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/legacy_sponge_gpt_checker_failures.md)
- 这 10 个任务里，有 3 个任务是 `Judge=True` 但 `checker_all_passed=False`，说明 Agent 的文本报告和总体科学思路已被 Judge 接受，但具体交付文件仍然不够可靠。
- 高频未通过目标包括：
  - `./build/system.pdb`
  - `./build/system_mass.txt`
  - `./prod1_mdtraj`
  - `./rmsd_analysis.png`
  - `./hbond_analysis.png`
  - `./9GD6_cleaned_sslink`
- 这类失败更直接反映出 LLM 的“交付物管理能力”不足：它知道任务大致做完了，也会在报告里引用文件名，但对哪些文件是真正存在、格式是否正确、是否满足下游检查器预期，掌握得还不够稳定。
