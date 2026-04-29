from pathlib import Path
import shutil


ROOT = Path("/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark")
SRC = ROOT / "final_results"
DST = ROOT / "final_clean_results"

RELATED_FILES = [
    "all_judge_summaries.json",
    "benchmark_SPONGE_20260425_103535__judge_openai-gpt-5.4.json",
    "benchmark_SPONGE_20260425_103535__judge_qwen3-max.json",
    "benchmark_SPONGE_20260425_103535__judge_summary.json",
    "benchmark_SPONGE_low_20260425_103535__judge_openai-gpt-5.4.json",
    "benchmark_SPONGE_low_20260425_103535__judge_qwen3-max.json",
    "benchmark_SPONGE_low_20260425_103535__judge_summary.json",
    "benchmark_SPONGE_low_20260427_105939__judge_openai-gpt-5.4.json",
    "benchmark_SPONGE_low_20260427_105939__judge_qwen3-max.json",
    "benchmark_SPONGE_low_20260427_105939__judge_summary.json",
    "benchmark_SPONGE_lowest_20260425_103535__judge_openai-gpt-5.4.json",
    "benchmark_SPONGE_lowest_20260425_103535__judge_qwen3-max.json",
    "benchmark_SPONGE_lowest_20260425_103535__judge_summary.json",
    "benchmark_SPONGE_lowest_20260427_105939__judge_openai-gpt-5.4.json",
    "benchmark_SPONGE_lowest_20260427_105939__judge_qwen3-max.json",
    "benchmark_SPONGE_lowest_20260427_105939__judge_summary.json",
    "benchmark_test_results_20260421_200116__converted_SPONGE__judge_openai-gpt-5.4.json",
    "benchmark_test_results_20260421_200116__converted_SPONGE__judge_qwen3-max.json",
    "benchmark_test_results_20260421_200116__converted_SPONGE__judge_summary.json",
]


def main():
    DST.mkdir(parents=True, exist_ok=True)
    copied = []
    missing = []

    for name in RELATED_FILES:
        source = SRC / name
        target = DST / name
        if source.exists():
            shutil.copy2(source, target)
            copied.append(name)
        else:
            missing.append(name)

    print(f"copied={len(copied)}")
    for name in copied:
        print(name)
    if missing:
        print(f"missing={len(missing)}")
        for name in missing:
            print(f"MISSING: {name}")


if __name__ == "__main__":
    main()
