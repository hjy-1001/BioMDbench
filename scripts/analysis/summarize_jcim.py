"""Recompute the JCIM tables from the released task scores without network access."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from math import sqrt
from pathlib import Path
from statistics import NormalDist


ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "server_results"
OUT = ROOT / "figures" / "jcim"
CONFIGS = ("qwen3_32b", "qwen3_235b", "qwen3_max", "codex_sponge", "codex_gromacs")
JUDGES = ("openai-gpt-5.4", "qwen3-max")
LEVELS = tuple(f"L{i}" for i in range(7))
FAILURE_GROUPS = ("qwen3_max", "codex_sponge")


def check_codex_record(key, row):
    """Replay the released judge decisions and file-check aggregation offline."""
    if row["run_status"] != "agent_completed":
        fields = ("agent_response", "agent_response_sha256", "public_response_sha256",
                  "judge_raw_output", "reason", "generated_files", "checker_results",
                  "skipped_file_entries", "file_checks_failed", "file_entries_checked",
                  "file_entries_skipped", "judge_request_model", "file_check_backend")
        if row["status"] != "ERROR" or any(row[f] is not None for f in fields):
            raise ValueError(f"Unexpected evaluation for {key}")
        return
    if row["status"] not in ("SUCCESS", "FAILED") or not row["agent_response_sha256"]:
        raise ValueError(f"Report and score disagree for {key}")
    digest = hashlib.sha256(row["agent_response"].encode("utf-8")).hexdigest()
    if digest != row["public_response_sha256"]:
        raise ValueError(f"Public report hash mismatch for {key}")
    reply = json.loads(row["judge_raw_output"])
    verdict = reply["success"]
    if isinstance(verdict, str):
        verdict = verdict.lower() == "true"
    files = reply["generated_files"]
    if not isinstance(files, list):
        files = [files] if files else []
    if verdict is not row["judge_success"] or reply["reason"] != row["reason"] or files != row["generated_files"]:
        raise ValueError(f"Judge output mismatch for {key}")
    checks = row["checker_results"]
    checked = [p for p in files if p and len(p) <= 255]
    skipped = [p for p in files if not p or len(p) > 255]
    if checked != [r["file"] for r in checks] or skipped != row["skipped_file_entries"]:
        raise ValueError(f"File list mismatch for {key}")
    if any(not isinstance(r["passed"], bool) for r in checks):
        raise ValueError(f"Non-boolean file check for {key}")
    failures = sum(not r["passed"] for r in checks)
    counts = (row["file_entries_checked"], row["file_entries_skipped"], row["file_checks_failed"])
    if counts != (len(checked), len(skipped), failures) or row["checker_all_passed"] is not (failures == 0):
        raise ValueError(f"File check mismatch for {key}")


def load_scores(config, judge, tasks):
    path = RESULTS / "main_benchmark" / config / f"benchmark_final__judge_{judge}.json"
    rows = {}
    for key, row in json.loads(path.read_text(encoding="utf-8-sig")).items():
        task = key.split("__")[-1]
        if task in rows or row["benchmark_task_id"] != key or row["level"] != task.split("-")[0]:
            raise ValueError(f"{path.name} has an invalid or duplicate task ID {key}")
        status = row["status"]
        verdict, checker = row.get("judge_success"), row.get("checker_all_passed")
        if config.startswith("codex_"):
            if key != f"{config}__{task}" or row["judge_model"] != judge:
                raise ValueError(f"Configuration or judge mismatch for {key}")
            check_codex_record(key, row)
        if status in ("SUCCESS", "FAILED"):
            if not isinstance(verdict, bool) or not isinstance(checker, bool):
                raise ValueError(f"Missing component for {key}")
        elif status != "ERROR" or (verdict, checker) != (None, None):
            raise ValueError(f"Unexpected unscored record for {key}")
        passed = verdict is True and checker is True
        if row["success"] is not passed or (status == "SUCCESS") != passed:
            raise ValueError(f"Hybrid score mismatch for {key}")
        rows[task] = row
    if rows.keys() != tasks:
        raise ValueError(f"Task set mismatch in {path}: {rows.keys() ^ tasks}")
    return rows


def wilson(k, n):
    p, z = k / n, NormalDist().inv_cdf(0.975)
    center = p + z**2 / (2 * n)
    half = z * sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    scale = 1 + z**2 / n
    return max(0, (center - half) / scale), min(1, (center + half) / scale)


def rates(config, judge, level, rows):
    n = len(rows)
    passed = sum(r["success"] for r in rows)
    judge_only = sum(r.get("judge_success") is True for r in rows)
    checker_only = sum(r.get("checker_all_passed") is True for r in rows)
    lo, hi = wilson(passed, n)
    return dict(
        configuration=config, judge=judge, level=level, total=n,
        unscored=sum(r.get("judge_success") is None for r in rows),
        hybrid_pass=passed, judge_only_pass=judge_only, checker_only_pass=checker_only,
        hybrid_pct=f"{100 * passed / n:.3f}", judge_only_pct=f"{100 * judge_only / n:.3f}",
        checker_only_pct=f"{100 * checker_only / n:.3f}",
        wilson_low_pct=f"{100 * lo:.3f}", wilson_high_pct=f"{100 * hi:.3f}",
    )


def failure_counts(failed):
    """Check that every unsuccessful task in the two Figure 4d groups has one label."""
    counts = {config: Counter() for config in FAILURE_GROUPS}
    with (RESULTS / "failure_analysis" / "jcim_primary_failures.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            config, task, reason = row["configuration"], row["task_id"], row["primary_reason"]
            if (config, task) not in failed or not reason:
                raise ValueError(f"Unexpected or duplicate failure label for {config} {task}")
            failed.remove((config, task))
            counts[config][reason] += 1
    if failed:
        raise ValueError(f"Missing failure labels for {sorted(failed)}")
    a, b = (counts[c] for c in FAILURE_GROUPS)
    reasons = sorted(a.keys() | b.keys(), key=lambda r: (-a[r], -b[r], r))
    return [dict(primary_reason=r, qwen3_max=a[r], codex_sponge=b[r]) for r in reasons]


def tables():
    tasks = {f"{p.parent.name}-{p.name}" for p in (ROOT / "BioMDbench").glob("L*/task*")
             if (p / "prompts.py").is_file()}
    sizes = Counter(t.split("-")[0] for t in tasks)
    if sizes != dict(zip(LEVELS, (5, 24, 22, 25, 10, 7, 3))):
        raise ValueError(f"Expected the 96 JCIM tasks, found {sizes}")
    scores, deltas, failed = [], [], set()
    for config in CONFIGS:
        first, second = [load_scores(config, j, tasks) for j in JUDGES]
        if config in FAILURE_GROUPS:
            failed.update((config, t) for t in tasks if not first[t]["success"])
        if config.startswith("codex_"):
            for t in tasks:
                for field in ("run_status", "agent_response_sha256", "public_response_sha256", "engine", "llm_model",
                              "reasoning_effort", "wall_time_limit_seconds"):
                    if first[t][field] != second[t][field]:
                        raise ValueError(f"Different runs for the two judges at {config} {t}")
        for level in (*LEVELS, "All"):
            ids = [t for t in tasks if level == "All" or first[t]["level"] == level]
            for judge, data in zip(JUDGES, (first, second)):
                scores.append(rates(config, judge, level, [data[t] for t in ids]))
            diff = sum(second[t]["success"] - first[t]["success"] for t in ids)
            deltas.append(dict(configuration=config, level=level, total=len(ids),
                               qwen_minus_gpt_pass=diff, qwen_minus_gpt_pp=f"{100 * diff / len(ids):.3f}"))
    return {"success_rates.csv": scores, "judge_differences.csv": deltas,
            "failure_counts.csv": failure_counts(failed)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check existing tables without writing files.")
    args = parser.parse_args()
    for name, rows in tables().items():
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        path = OUT / name
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != buf.getvalue():
                raise SystemExit(f"Missing or stale table: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(buf.getvalue().encode("utf-8"))
        print(f"{name} ({len(rows)} rows)")
    print("Validated 5 configurations x 2 judges x 96 tasks.")


if __name__ == "__main__":
    main()
