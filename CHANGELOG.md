# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased] - 2026-03-25

### Changed
- **PDB Files Modification**:
  - Replaced `HETATM` with `ATOM  ` for non-standard residues (as specified by MODRES or manually for specific cases like SEP in 9GD6 and 5HC in 5DEU) across 10 PDB files (`1E6I`, `1JST`, `1KNA`, `1LM8`, `9GD6`, `1R2Y`, `329D`, `3H8X`, `4PWM`, `5DEU`). This change ensures non-standard residues are correctly parsed as standard atoms during simulation setup. Affected tasks include L2 (task2, task3), L3 (task2), and L5 (task1, task3).
- **Task Description**:
  - Updated `task.md` to note the HETATM modifications made to the non-standard residue PDB files.

## [Previous] - 2026-03-16

### Added
- Created `analyze_benchmark.py` script to parse benchmark result JSON files and categorize task failures.
- Generated `analysis_result.txt` containing a detailed report of 37 failed tasks with categorized error reasons.

### Changed
- **Benchmark Reporting Logic**:
  - Updated `scripts/benchmark.py` to return detailed status flags: `judge_success` (boolean) and `checker_all_passed` (boolean).
  - Updated `run_benchmark_tests.py` to capture and save these new status flags in the final JSON output.
  - This allows for more granular analysis of whether a task failed due to the LLM Judge's assessment or the hard checker's validation.

- **Task Prompts (Iterative Simulation)**:
  - Modified `prompts.py` for all iterative simulation tasks (L3, L4, L5 levels).
  - Explicitly added instructions to **not perform production simulation** during the initial minimization and pre-equilibration phase.
  - Affected tasks:
    - L3: task4-1 to task4-5
    - L4: task3-1 to task3-4, task4-1 to task4-3
    - L5: task2-1, task3-1 to task3-3

- **Configuration**:
  - Updated `run_benchmark_tests.py` to include all benchmark levels (`L0` through `L6`) in the execution list.

### Fixed
- Addressed ambiguity in iterative simulation prompts where agents might prematurely start production simulations before replanning.
