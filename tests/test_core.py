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

    def test_leakage(self):
        record = {"instruction":"x", "output":"y"}
        self.assertEqual(leakage([(1, record)], [(2, record)])[0]["rule"], "DL301")

if __name__ == "__main__":
    unittest.main()
