import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("workshop_search", ROOT / "scripts" / "workshop_search.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class WorkshopSearchTests(unittest.TestCase):
    def test_example_triage_and_privacy_boundary(self):
        data = json.loads((ROOT / "examples" / "workshop-search.json").read_text(encoding="utf-8"))
        report = module.build_report(data)
        by_name = {x["name"]: x for x in report["candidates"]}
        self.assertEqual(by_name["示例工坊 A（虚构）"]["status"], "优先核验")
        self.assertEqual(by_name["示例展厅 B（虚构）"]["status"], "排除")
        self.assertEqual(by_name["示例工坊 C（虚构）"]["status"], "待补证")
        self.assertFalse(any(x["maker_contacted"] for x in report["candidates"]))
        self.assertTrue(report["search_queries"])
        self.assertIn("example.invalid", by_name["示例工坊 A（虚构）"]["source_url"])

    def test_city_required_and_no_address_substitution(self):
        with self.assertRaisesRegex(ValueError, "city"):
            module.make_queries({"furniture": "书桌"})

    def test_empty_candidate_evidence_fails_closed(self):
        result = module.triage_candidate({"name": "未知"}, {"must_have": ["单件"]})
        self.assertEqual(result["status"], "待补证")
        self.assertGreaterEqual(len(result["missing_evidence"]), 5)

    def test_cli_invalid_input_returns_two(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "workshop_search.py")],
            input='{"requirement":{}}', text=True, capture_output=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("city", proc.stderr)


if __name__ == "__main__":
    unittest.main()
