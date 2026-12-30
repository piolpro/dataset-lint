import json
import subprocess
import tempfile
import os
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dataset_lint.core import leakage, lint_records, validate_record

class DatasetTests(unittest.TestCase):
    def test_valid_chat(self):
        self.assertEqual(validate_record({"messages":[{"role":"user","content":"hi"},{"role":"assistant","content":"ok"}]}), [])

    def test_duplicate_and_invalid_role(self):
        record = {"messages":[{"role":"bad","content":"hi"}]}
        findings = lint_records([(1, record), (2, record)])
        rules = {x["rule"] for x in findings}
        self.assertIn("DL004", rules)
        self.assertIn("DL201", rules)

    def test_malformed_input_cli_reports_lines_and_continues(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "input.jsonl")
            path.write_text('broken\nnull\n{"messages": null}\n{"messages":[{"role":[], "content":"hi"}]}\n'
                            '{"__invalid_json__":true,"instruction":"ok","response":"yes"}\n', encoding="utf-8")
            env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))
            result = subprocess.run([sys.executable, "-m", "dataset_lint.cli", "lint", str(path)],
                                    capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual([(x["rule"], x["line"]) for x in json.loads(result.stdout)],
                             [("DL000", 1), ("DL001", 2), ("DL002", 3), ("DL004", 4)])
            result = subprocess.run([sys.executable, "-m", "dataset_lint.cli", "compare", str(path), str(path)],
                                    capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual([x["line"] for x in json.loads(result.stdout)], [4, 5])

    def test_response_alias_counts_for_duplicates_and_findings(self):
        a = {"instruction": "say hi", "response": "alpha"}
        b = {"instruction": "say hi", "response": "beta"}
        self.assertEqual(leakage([(1, a)], [(1, b)]), [])
        self.assertEqual(leakage([(1, a)], [(1, dict(instruction="say hi", output="alpha"))])[0]["rule"], "DL301")
        self.assertIn("DL101", [x["rule"] for x in validate_record(dict(instruction="contact", response="u@example.org"))])

    def test_leakage(self):
        record = {"instruction":"x", "output":"y"}
        self.assertEqual(leakage([(1, record)], [(2, record)])[0]["rule"], "DL301")

if __name__ == "__main__":
    unittest.main()
