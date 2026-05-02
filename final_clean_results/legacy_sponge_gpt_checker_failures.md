# Legacy SPONGE + GPT-5.4 hard_checker 失败任务

- 数据源：`/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark/final_clean_results/benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json`
- 含 hard_checker 失败目标的任务数：`10`

| 任务 | Level | 最终状态 | Judge 是否认为成功 | 未通过的目标 | 失败细节 |
| --- | --- | --- | --- | --- | --- |
| `SPONGE__L1-task3-2` | L1 | FAILED | False | ./build/fixed_protein_membrane.pdb | The reported workflow is only partially successful. The membrane modeling steps appear scientifically reasonable at a high level: the uploaded structure was cleaned, a POPC bilayer was generated, a... |
| `SPONGE__L2-task2-5` | L2 | FAILED | True | ./9GD6_cleaned_sslink | The task report is scientifically sound and internally consistent for a standard protein MD system-building workflow. The reported procedure follows accepted practice: PDB cleanup, force-field assi... |
| `SPONGE__L2-task3-3` | L2 | FAILED | True | ./build/system.pdb<br>./build/system_mass.txt | The task report is scientifically sound and internally consistent for a standard nucleic-acid system setup in explicit solvent. The workflow is appropriate: PDB preprocessing, cleanup of terminal p... |
| `SPONGE__L3-task2-1` | L3 | FAILED | True | ./prod1_mdtraj | The reported workflow is scientifically sound for a standard protein MD setup with a non-standard residue: the protein was cleaned, the ALY residue was explicitly parameterized, the system was solv... |
| `SPONGE__L3-task2-5` | L3 | FAILED | False | min1_restart | The reported workflow is not scientifically sound or self-consistent for the requested MD task. The instruction required a complete MD protocol in 0.15 M NaCl with 50,000-step minimization, 50,000-... |
| `SPONGE__L3-task3-2` | L3 | FAILED | False | [] | The task report does not constitute a completed membrane-environment modeling and simulation workflow, so it should be judged as a failure relative to the original instruction. Scientifically, the ... |
| `SPONGE__L4-task1-1` | L4 | FAILED | False | [] | The reported workflow did not complete the requested molecular dynamics task. The membrane-protein system build failed because the total atom count exceeded the parser capability of the current Xpo... |
| `SPONGE__L4-task3-1` | L4 | FAILED | False | ./pre1_mdcrd.dat | The report shows that system preparation and short MD setup were largely completed, and the workflow appears internally organized, but the task is not scientifically complete enough to judge as a s... |
| `SPONGE__L5-task2-1` | L5 | FAILED | False | ./rmsd_analysis.png<br>./hbond_analysis.png | The report is not a successful completion of the requested task from a professional MD perspective. Several major deviations make the workflow scientifically and procedurally inconsistent with the ... |
| `SPONGE__L6-task1` | L6 | FAILED | False | [] | The task report is scientifically reasonable in identifying a major workflow limitation: the requested QM/MM enzymatic reaction simulation was not carried out, and the magnesium ions requested by t... |
