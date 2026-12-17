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
    def test_structured_hard_gates_preferences_and_evidence_trace(self):
        req = {"city": "杭州", "furniture": "书柜", "requirements": [
            {"id": "oneoff", "label": "接受单件", "kind": "hard"},
            {"id": "finish", "label": "提供木蜡油样板", "kind": "preference"},
        ]}
        candidate = {"name": "候选", "requirement_evidence": {
            "oneoff": {"status": "met", "evidence": [{"source_url": "https://maker.example/case", "source_title": "案例", "observed_at": "2026-12-01", "level": "self_report"}]},
            "finish": {"status": "unknown"},
        }}
        result = module.triage_candidate(candidate, req)
        self.assertEqual(result["status"], "优先核验")
        self.assertEqual(result["preference_score"], {"met": 0, "total": 1})
        self.assertEqual(result["evidence_records"][0]["observed_at"], "2026-12-01")
        candidate["requirement_evidence"]["oneoff"] = {"status": "met", "evidence": []}
        self.assertEqual(module.triage_candidate(candidate, req)["status"], "待补证")
        candidate["requirement_evidence"]["oneoff"] = {"status": "conflict", "evidence": [{"source_url": "https://maker.example/terms"}]}
        self.assertEqual(module.triage_candidate(candidate, req)["status"], "排除")

    def test_invalid_date_and_requirement_contract_fail_closed(self):
        req = {"city": "杭州", "requirements": [{"id": "x", "label": "单件", "kind": "hard"}]}
        c = {"requirement_evidence": {"x": {"status": "met", "evidence": [{"source_url": "https://example.org", "observed_at": "yesterday"}]}}}
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            module.triage_candidate(c, req)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            module._requirements({"requirements": [{"id": "x", "label": "a"}, {"id": "x", "label": "b"}]})

    def test_preference_only_and_source_less_conflict_do_not_pass_or_exclude(self):
        pref = {"city": "杭州", "requirements": [{"id": "p", "label": "木蜡油", "kind": "preference"}]}
        self.assertEqual(module.triage_candidate({"requirement_evidence": {"p": {"status": "met", "evidence": [{"source_url": "https://maker.example", "observed_at": "2026-12-01"}]}}}, pref)["status"], "待补证")
        hard = {"city": "杭州", "requirements": [{"id": "h", "label": "承接单件", "kind": "hard"}]}
        result = module.triage_candidate({"requirement_evidence": {"h": {"status": "conflict", "evidence": []}}}, hard)
        self.assertEqual(result["status"], "待补证")
        self.assertEqual(result["requirement_results"][0]["status"], "unknown")

    def test_example_triage_and_privacy_boundary(self):
        data = json.loads((ROOT / "examples" / "workshop-search.json").read_text(encoding="utf-8"))
        report = module.build_report(data)
        by_name = {x["name"]: x for x in report["candidates"]}
        self.assertEqual(by_name["示例工坊 D（虚构）"]["status"], "优先核验")
        self.assertEqual(by_name["示例工坊 A（虚构）"]["status"], "待补证")
        self.assertEqual(by_name["示例展厅 B（虚构）"]["status"], "排除")
        self.assertEqual(by_name["示例工坊 C（虚构）"]["status"], "待补证")
        self.assertFalse(any(x["maker_contacted"] for x in report["candidates"]))
        self.assertTrue(report["search_queries"])
        self.assertIn("example.invalid", by_name["示例工坊 A（虚构）"]["source_url"])

    def test_legacy_fields_are_not_mistaken_for_requirement_proof(self):
        req = {"city": "杭州", "must_have": ["接受单件"]}
        old = {"name": "旧字段候选", "evidence": {"source_url": "https://maker.example", "actual_fabricator": "页面自述", "completed_similar_work": True, "accepts_one_off": True, "accepts_customer_drawings": True, "delivery_coverage": True}}
        result = module.triage_candidate(old, req)
        self.assertEqual(result["status"], "待补证")
        self.assertIn("旧版字段", result["reason"])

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
