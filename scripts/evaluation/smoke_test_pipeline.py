import csv
import hashlib
import json
import py_compile
import sys
import tempfile
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXPECTED_LEVEL_COUNTS = {
    "L0": 5,
    "L1": 24,
    "L2": 22,
    "L3": 25,
    "L4": 10,
    "L5": 7,
    "L6": 3,
}
ALLOWED_RESULT_STATUSES = {
    "SUCCESS",
    "FAILED",
    "ERROR",
}
MODEL_DIRS = {
    "qwen3_max": ROOT / "server_results" / "main_benchmark" / "qwen3_max",
    "qwen3_235b": ROOT / "server_results" / "main_benchmark" / "qwen3_235b",
    "qwen3_32b": ROOT / "server_results" / "main_benchmark" / "qwen3_32b",
    "codex_sponge": ROOT / "server_results" / "main_benchmark" / "codex_sponge",
    "codex_gromacs": ROOT / "server_results" / "main_benchmark" / "codex_gromacs",
}
JUDGES = ["openai-gpt-5.4", "qwen3-max"]


class SmokeFailure(AssertionError):
    pass


def require(condition, message):
    if not condition:
        raise SmokeFailure(message)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def judged_file_is_usable(path):
    records = load_json(path)
    if not records:
        return False
    return any(
        record.get("status") in {"SUCCESS", "FAILED"} or "judge_success" in record
        for record in records.values()
        if isinstance(record, dict)
    )


def check_final_judged_file(path):
    records = load_json(path)
    require(judged_file_is_usable(path), f"Judged file does not contain usable records: {path}")
    require(len(records) == 96, f"Expected 96 judged records, found {len(records)} in {path}.")

    levels = Counter(record.get("level") for record in records.values())
    require(dict(levels) == EXPECTED_LEVEL_COUNTS, f"Unexpected level counts in {path}: {dict(levels)}")

    statuses = Counter(record.get("status") for record in records.values())
    unexpected = set(statuses) - ALLOWED_RESULT_STATUSES
    require(not unexpected, f"Unexpected judged status values in {path}: {sorted(unexpected)}")

    pending_like = {"SUBMITTED", "RUNNING", "SERVER_COMPLETED", "SERVER_TIMEOUT", "PENDING"}
    require(not (set(statuses) & pending_like), f"Final judged file contains non-final statuses: {path}")

    return {
        "path": path,
        "records": len(records),
        "statuses": dict(statuses),
    }


def check_main_benchmark():
    checks = {}
    for model, model_dir in MODEL_DIRS.items():
        require(model_dir.exists(), f"Missing model result directory: {model_dir}")
        files = sorted(model_dir.glob("benchmark_final__judge_*.json"))
        expected_files = {model_dir / f"benchmark_final__judge_{judge}.json" for judge in JUDGES}
        require(set(files) == expected_files, f"Unexpected final judged files in {model_dir}: {files}")
        checks[model] = {
            judge: check_final_judged_file(model_dir / f"benchmark_final__judge_{judge}.json")
            for judge in JUDGES
        }
    return checks


def check_python_scripts_compile():
    scripts = sorted((ROOT / "scripts").rglob("*.py"))
    cache_dir = Path(tempfile.gettempdir()) / "sponge_benchmark_pycompile"
    cache_dir.mkdir(parents=True, exist_ok=True)
    for script in scripts:
        require(script.exists(), f"Missing expected script: {script}")
        digest = hashlib.sha1(str(script).encode("utf-8")).hexdigest()[:12]
        py_compile.compile(str(script), cfile=str(cache_dir / f"{script.stem}_{digest}.pyc"), doraise=True)
    return scripts


def check_figure3_sources():
    figure_data = ROOT / "figures" / "figure3_plotted_data.csv"
    figure4_ablation_data = ROOT / "figures" / "figure4_ablation_data.csv"
    panel_dir = ROOT / "figures" / "panels"
    figure_paths = [
        ROOT / "figures" / "figure3.pdf",
        ROOT / "figures" / "figure3.png",
        ROOT / "figures" / "figure3.svg",
        ROOT / "figures" / "figure4.pdf",
        ROOT / "figures" / "figure4.png",
        ROOT / "figures" / "figure4.svg",
    ]
    panel_stems = [
        "figure3a_success_gpt54",
        "figure3b_success_qwenmax_judge",
        "figure3c_overall_model_scale_singlecol",
        "figure3c_overall_model_scale_wide",
        "figure4a_ablation_gpt54",
        "figure4b_ablation_qwenmax",
        "figure4c_judge_dependence",
        "figure4d_failure_modes",
    ]
    panel_paths = [
        panel_dir / f"{stem}.{suffix}"
        for stem in panel_stems
        for suffix in ("pdf", "svg", "png")
    ]
    for path in [figure_data, figure4_ablation_data, *figure_paths, *panel_paths]:
        require(path.exists(), f"Missing figure source/artifact: {path}")

    with figure_data.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    expected_rows = 42
    require(len(rows) == expected_rows, f"Expected {expected_rows} Figure 3 rows, found {len(rows)}.")
    required_columns = {
        "panel",
        "judge",
        "agent_llm",
        "level",
        "success",
        "total",
        "success_rate_percent",
        "wilson_low_percent",
        "wilson_high_percent",
    }
    require(required_columns <= set(rows[0]), f"Figure 3 CSV missing columns: {required_columns - set(rows[0])}")
    with figure4_ablation_data.open(newline="", encoding="utf-8") as handle:
        ablation_rows = list(csv.DictReader(handle))
    require(len(ablation_rows) == 6, f"Expected 6 Figure 4 ablation rows, found {len(ablation_rows)}.")
    require(
        {"hybrid_rate_percent", "judge_only_rate_percent", "checker_only_rate_percent"} <= set(ablation_rows[0]),
        "Figure 4 ablation CSV is missing rate columns.",
    )
    return {
        "figure3_rows": len(rows),
        "figure4_ablation_rows": len(ablation_rows),
        "panel_files": len(panel_paths),
        "model_series": len({row["agent_llm"] for row in rows}),
    }


def main():
    checks = {}
    checks["main_benchmark"] = check_main_benchmark()
    checks["python_scripts"] = {"compiled": len(check_python_scripts_compile())}
    checks["figure3_sources"] = check_figure3_sources()

    print(json.dumps(checks, indent=2, default=str, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except SmokeFailure as exc:
        print(f"SMOKE TEST FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
