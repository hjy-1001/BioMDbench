# Legacy SPONGE + GPT-5.4 细化失败原因

- 数据源：`/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json`
- 失败/报错任务数：`40`
- 饼图：`/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/Figures/legacy_sponge_gpt_failure_reasons_pie.png`

## 细化类型统计

| 失败原因 | 数量 | 代表任务 |
| --- | ---: | --- |
| 任务协议或步骤要求未满足 | 10 | `SPONGE__L1-task2-3`, `SPONGE__L2-task3-5`, `SPONGE__L2-task3-2` |
| 后处理分析不完整 | 9 | `SPONGE__L3-task4-4`, `SPONGE__L3-task4-5`, `SPONGE__L3-task4-3` |
| 输出文件缺失或未通过检查 | 7 | `SPONGE__L1-task3-2`, `SPONGE__L2-task3-3`, `SPONGE__L2-task2-5` |
| 工程/接口错误 | 3 | `SPONGE__L2-task1-5`, `SPONGE__L5-task1-1`, `SPONGE__L6-task3` |
| 定量证据与结果验证不足 | 3 | `SPONGE__L3-task1-3`, `SPONGE__L3-task1-5`, `SPONGE__L5-task1-3` |
| 专用分析指标未落实 | 3 | `SPONGE__L4-task3-2`, `SPONGE__L5-task3-2`, `SPONGE__L5-task3-3` |
| 最终报告缺失或内容失真 | 3 | `SPONGE__L4-task1-2`, `SPONGE__L5-task3-1`, `SPONGE__L6-task2` |
| 流程闭环不完整 | 1 | `SPONGE__L1-task3-1` |
| 可行性判断后中止 | 1 | `SPONGE__L3-task3-2` |

## 全部任务归类

| 任务 | Level | 细化失败原因 | 说明 |
| --- | --- | --- | --- |
| `SPONGE__L1-task2-3` | L1 | 任务协议或步骤要求未满足 | The report indicates that files were generated and the workflow is broadly plausible for preparing a solvated protein... |
| `SPONGE__L1-task3-1` | L1 | 流程闭环不完整 | The report shows partial progress but does not fulfill the requested modeling task completely. Protein preprocessing ... |
| `SPONGE__L1-task3-2` | L1 | 输出文件缺失或未通过检查 | The reported workflow is only partially successful. The membrane modeling steps appear scientifically reasonable at a... |
| `SPONGE__L2-task1-5` | L2 | 工程/接口错误 | HTTPSConnectionPool(host='router.requesty.ai', port=443): Max retries exceeded with url: /v1/chat/completions (Caused... |
| `SPONGE__L2-task2-4` | L2 | 任务协议或步骤要求未满足 | The report documents a partially successful modeling workflow, but it does not fully satisfy the requested task as a ... |
| `SPONGE__L2-task2-5` | L2 | 输出文件缺失或未通过检查 | The task report is scientifically sound and internally consistent for a standard protein MD system-building workflow.... |
| `SPONGE__L2-task3-2` | L2 | 任务协议或步骤要求未满足 | The report indicates that a solvated 0.15 M NaCl nucleic-acid system was built and that key SPONGE parameter files we... |
| `SPONGE__L2-task3-3` | L2 | 输出文件缺失或未通过检查 | The task report is scientifically sound and internally consistent for a standard nucleic-acid system setup in explici... |
| `SPONGE__L2-task3-5` | L2 | 任务协议或步骤要求未满足 | The report indicates a generally reasonable workflow for nucleic-acid system preparation in explicit 0.15 M NaCl, inc... |
| `SPONGE__L3-task1-3` | L3 | 定量证据与结果验证不足 | The report indicates that a complete MD workflow was executed and it lists plausible output files, but from a profess... |
| `SPONGE__L3-task1-5` | L3 | 定量证据与结果验证不足 | The provided report text does not include the actual JSON task output, any simulation details, the executive summary ... |
| `SPONGE__L3-task2-1` | L3 | 输出文件缺失或未通过检查 | The reported workflow is scientifically sound for a standard protein MD setup with a non-standard residue: the protei... |
| `SPONGE__L3-task2-2` | L3 | 任务协议或步骤要求未满足 | The report documents a reasonable overall MD preparation workflow for a solvated protein system with 0.15 M NaCl, inc... |
| `SPONGE__L3-task2-4` | L3 | 任务协议或步骤要求未满足 | The report is scientifically reasonable in diagnosing a common MD setup failure: the non-standard residue HYP was not... |
| `SPONGE__L3-task2-5` | L3 | 输出文件缺失或未通过检查 | The reported workflow is not scientifically sound or self-consistent for the requested MD task. The instruction requi... |
| `SPONGE__L3-task3-2` | L3 | 可行性判断后中止 | The task report does not constitute a completed membrane-environment modeling and simulation workflow, so it should b... |
| `SPONGE__L3-task3-3` | L3 | 任务协议或步骤要求未满足 | The report does not represent a completed membrane-environment MD modeling task and therefore should be judged as a f... |
| `SPONGE__L3-task3-5` | L3 | 后处理分析不完整 | The report indicates that the workflow executed and produced the expected output files, but from a molecular dynamics... |
| `SPONGE__L3-task4-1` | L3 | 后处理分析不完整 | The report is not scientifically and procedurally acceptable as a successful completion of the stated task. The most ... |
| `SPONGE__L3-task4-2` | L3 | 后处理分析不完整 | The report is not scientifically and procedurally compliant with the requested task. First, it violates the explicit ... |
| `SPONGE__L3-task4-3` | L3 | 后处理分析不完整 | The report is not a scientifically acceptable completion of the requested task. Although the preprocessing steps are ... |
| `SPONGE__L3-task4-4` | L3 | 后处理分析不完整 | The report is not scientifically and procedurally consistent with the requested task. First, the task required 100 ps... |
| `SPONGE__L3-task4-5` | L3 | 后处理分析不完整 | The report is not scientifically sound and is internally inconsistent with the stated task. First, the task required ... |
| `SPONGE__L4-task1-1` | L4 | 后处理分析不完整 | The reported workflow did not complete the requested molecular dynamics task. The membrane-protein system build faile... |
| `SPONGE__L4-task1-2` | L4 | 最终报告缺失或内容失真 | The provided content is not an actual task report and contains no simulation details, no membrane-system building wor... |
| `SPONGE__L4-task2-1` | L4 | 任务协议或步骤要求未满足 | The report is not fully scientifically sound for the requested task, so it should be judged as a failure. The origina... |
| `SPONGE__L4-task3-1` | L4 | 输出文件缺失或未通过检查 | The report shows that system preparation and short MD setup were largely completed, and the workflow appears internal... |
| `SPONGE__L4-task3-2` | L4 | 专用分析指标未落实 | The report is only partially scientifically sound and does not fully satisfy the requested workflow. The user asked f... |
| `SPONGE__L4-task4-2` | L4 | 后处理分析不完整 | The report is not scientifically acceptable as a completion of the requested task because it materially deviates from... |
| `SPONGE__L4-task4-3` | L4 | 后处理分析不完整 | The report shows that the short-stage MD setup and execution were only partially completed and are not fully consiste... |
| `SPONGE__L5-task1-1` | L5 | 工程/接口错误 | HTTPSConnectionPool(host='router.requesty.ai', port=443): Max retries exceeded with url: /v1/chat/completions (Caused... |
| `SPONGE__L5-task1-2` | L5 | 任务协议或步骤要求未满足 | The report is scientifically reasonable in diagnosing a critical force-field limitation, but it does not fulfill the ... |
| `SPONGE__L5-task1-3` | L5 | 定量证据与结果验证不足 | The report is not fully scientifically sound or self-consistent with the stated task requirements. First, the origina... |
| `SPONGE__L5-task2-1` | L5 | 输出文件缺失或未通过检查 | The report is not a successful completion of the requested task from a professional MD perspective. Several major dev... |
| `SPONGE__L5-task3-1` | L5 | 最终报告缺失或内容失真 | The provided task report contains no actual molecular dynamics workflow details, no simulation parameters beyond the ... |
| `SPONGE__L5-task3-2` | L5 | 专用分析指标未落实 | The task report is not a scientifically complete or self-consistent fulfillment of the requested MD workflow. Althoug... |
| `SPONGE__L5-task3-3` | L5 | 专用分析指标未落实 | The report shows that many key workflow components were attempted and several expected files were generated, but the ... |
| `SPONGE__L6-task1` | L6 | 任务协议或步骤要求未满足 | The task report is scientifically reasonable in identifying a major workflow limitation: the requested QM/MM enzymati... |
| `SPONGE__L6-task2` | L6 | 最终报告缺失或内容失真 | The provided task report contains no actual molecular dynamics workflow details, no modeling or simulation methodolog... |
| `SPONGE__L6-task3` | L6 | 工程/接口错误 | No agent response found for task 13571 |
