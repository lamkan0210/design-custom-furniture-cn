import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("import_search_results", ROOT / "scripts" / "import_search_results.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SearchImportTests(unittest.TestCase):
    def test_import_deduplicates_urls_and_never_upgrades_snippet_to_proof(self):
        requirement = {"city": "佛山顺德", "requirements": [{"id": "ladder", "label": "移动书梯案例", "kind": "hard"}, {"id": "single", "label": "接受单件", "kind": "hard"}]}
        sets = [
            {"query": "顺德 书梯", "results": [{"title": "厂家A案例", "url": "https://maker.example/case", "snippet": "宣称完成书梯项目", "published": "2026-12-01"}]},
            {"query": "顺德 书柜工厂", "results": [{"title": "厂家A案例转载", "url": "https://maker.example/case", "snippet": "支持单件", "siteName": "aggregator.example"}, {"title": "无链接", "snippet": "skip"}]},
        ]
        result = module.import_results(requirement, sets, "2026-12-17")
        self.assertEqual(result["import_summary"]["unique_urls"], 1)
        lead = result["candidates"][0]
        self.assertTrue(all(x["status"] == "unknown" for x in lead["requirement_evidence"].values()))
        self.assertEqual(len(lead["discovery_evidence"]), 2)
        self.assertEqual(lead["discovery_evidence"][0]["level"], "unverified")
        self.assertIn("宣称完成", lead["discovery_evidence"][0]["snippet"])
        self.assertEqual(lead["discovery_evidence"][0]["snippet_provenance"], "provider_result_unverified")
        self.assertFalse(result["import_summary"]["external_contacted"])
        self.assertFalse(result["import_summary"]["urls_fetched"])

    def test_rejects_duplicate_requirement_ids_and_invalid_date(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            module.import_results({"city": "順德", "requirements": [{"id": "x"}, {"id": "x"}]}, [], "2026-12-17")
        with self.assertRaisesRegex(ValueError, "real YYYY-MM-DD"):
            module.import_results({"city": "順德", "requirements": []}, [], "2026-99-01")

    def test_checked_in_capture_is_unverified_and_run_through_triage(self):
        data = json.loads((ROOT / "examples" / "shunde-search-capture.json").read_text(encoding="utf-8"))
        result = module.import_results(data["requirement"], data["result_sets"], "2026-12-17")
        self.assertEqual(result["import_summary"]["unique_urls"], 9)
        self.assertTrue(all(x["snippet_provenance"] == "analyst_curated_not_verbatim" for c in result["candidates"] for x in c["discovery_evidence"]))
        for candidate in result["candidates"]:
            self.assertTrue(all(x["status"] == "unknown" for x in candidate["requirement_evidence"].values()))
        triage_spec = importlib.util.spec_from_file_location("workshop_search", ROOT / "scripts" / "workshop_search.py")
        triage = importlib.util.module_from_spec(triage_spec)
        triage_spec.loader.exec_module(triage)
        report = triage.build_report({"requirement": result["requirement"], "candidates": result["candidates"]})
        self.assertTrue(all(c["status"] == "待补证" for c in report["candidates"]))
        self.assertTrue(all(c["discovery_evidence"] for c in report["candidates"]))


if __name__ == "__main__":
    unittest.main()
