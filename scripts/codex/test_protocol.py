"""Exercise the public Codex protocol without a model, API key or cluster."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import run_task
import score_task


class ProtocolTests(unittest.TestCase):
    def test_prompts_and_isolation(self):
        paths = list((run_task.ROOT / "BioMDbench").glob("L*/task*/prompts.py"))
        self.assertEqual(len(paths), 96)
        for path in paths:
            task = path.parent.parent.name + "-" + path.parent.name
            prompt, _, _ = run_task.task_inputs(task)
            digest = hashlib.sha256(prompt.encode()).hexdigest()
            self.assertIn(prompt, score_task.judge_template(task, digest))
            for engine in ("SPONGE", "GROMACS"):
                submitted = run_task.protocol_prompt({"agent_prompt": prompt}, engine, "/workspace", "python")
                self.assertTrue(submitted.endswith("Original task instruction (verbatim):\n" + prompt))
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp) / "workspace"
            prompt, inputs = run_task.stage_task("L0-task1-1", work)
            self.assertEqual({p.name for p in work.iterdir()}, {"agent_prompt.txt", *[i["path"] for i in inputs]})
            self.assertEqual((work / "agent_prompt.txt").read_text(encoding="utf-8"), prompt)
            with self.assertRaises(FileExistsError):
                run_task.stage_task("L0-task1-1", work)

    def test_checker(self):
        listing = {
            "/task": [{"name": "empty", "type": "file", "size": 0},
                      {"name": "run", "type": "directory"},
                      {"name": "test.log", "type": "file", "size": 15}],
            "/task/run": [{"name": "traj", "type": "file", "size": 5}],
        }
        for name, expected in (("empty", False), ("run", True), ("*.log", True), ("absent", False)):
            self.assertEqual(score_task.check_listing_path("/task/" + name, listing.get), expected)
        client = Mock()
        checker = score_task.SFTPChecker(client, "/task")
        with self.assertRaises(score_task.CheckUnavailable):
            checker("../other/output")
        client.listdir_attr.assert_not_called()
        client.normalize.side_effect = OSError("unavailable")
        raw = json.dumps({"success": True, "generated_files": ["test.log"]})
        result = score_task.score_judgment(raw, checker)
        self.assertEqual(result["status"], "ERROR")
        self.assertIsNone(result["success"])

    def test_replay(self):
        # Reapply the scoring rule to the stored decisions in the original order.
        for group in ("codex_sponge", "codex_gromacs"):
            directory = run_task.ROOT / "server_results" / "main_benchmark" / group
            for judge, model in score_task.JUDGES.items():
                path = directory / f"benchmark_final__judge_{judge}.json"
                records = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(len(records), 96)
                for key, row in records.items():
                    with self.subTest(key=key, judge=judge):
                        if row["judge_raw_output"] is None:
                            self.assertFalse(row["success"])
                            self.assertIsNone(row["checker_results"])
                            self.assertIsNone(row["agent_response"])
                            continue
                        self.assertEqual(model, row["judge_request_model"])
                        checks = iter(row["checker_results"])

                        def replay(name):
                            entry = next(checks)
                            self.assertEqual(name, entry["file"])
                            return entry["passed"]

                        result = score_task.score_judgment(row["judge_raw_output"], replay)
                        self.assertIsNone(next(checks, None))
                        for field, value in result.items():
                            self.assertEqual(row[field], value)


if __name__ == "__main__":
    unittest.main()
