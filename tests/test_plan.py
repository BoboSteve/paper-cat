import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "plan.py"


class EmptyCriteriaTest(unittest.TestCase):
    """PR #1 (macOS testing): a brief with no inclusion/exclusion criteria must be accepted."""

    def run_plan(self, brief):
        import subprocess, tempfile, json as _json
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "brief.json"
            path.write_text(_json.dumps(brief), encoding="utf-8")
            (Path(tmp) / "q.jsonl").write_text(_json.dumps({"query_id": "concepts", "query": "t", "sources": "arxiv",
                                                             "max_results": 5}) + "\n", encoding="utf-8")
            return subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).resolve().parents[1] / "scripts" / "plan.py"),
                                   "--brief", str(path), "--queries", str(Path(tmp) / "q.jsonl"), "--path", "B",
                                   "--out", str(Path(tmp) / "plan.json")], capture_output=True, text=True, encoding="utf-8")

    def test_empty_criteria_lists_are_allowed(self):
        brief = {"topic": "t", "topic_description": "d", "time_window": "2025-01-01 to 2026-01-01",
                 "inclusion": [], "exclusion": []}
        self.assertEqual(self.run_plan(brief).returncode, 0)

    def test_empty_topic_is_still_rejected(self):
        brief = {"topic": " ", "topic_description": "d", "time_window": "2025-01-01 to 2026-01-01",
                 "inclusion": [], "exclusion": []}
        result = self.run_plan(brief)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("topic", result.stderr)


class PlanTest(unittest.TestCase):
    def test_plan_is_written(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            brief = {
                "topic": "Medical factuality",
                "topic_description": "Medical evidence internalization and RSI.",
                "time_window": "2026-07-01/2026-10-28",
                "inclusion": ["medical factuality", "transferable RSI"],
                "exclusion": ["pure medical application"],
                "sources": ["openalex", "arxiv"],
                "regression_subtopics": ["RSI", "external evidence"],
            }
            (root / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
            queries = [
                {"query_id": "q1", "query": "medical RSI"},
                {"query_id": "q2", "query": "medical evidence distillation"},
                {"query_id": "q3", "query": "medical data co-evolution"},
            ]
            (root / "queries.jsonl").write_text(
                "\n".join(json.dumps(row) for row in queries) + "\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable, str(SCRIPT),
                    "--brief", str(root / "brief.json"),
                    "--queries", str(root / "queries.jsonl"),
                    "--path", "B",
                    "--out", str(root / "plan.json"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            plan = json.loads((root / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["queries"]["count"], 3)
        self.assertEqual(plan["jev"]["workers"], 1)
        self.assertEqual(plan["regression"]["scope"], "target_topic_only")


if __name__ == "__main__":
    unittest.main()
