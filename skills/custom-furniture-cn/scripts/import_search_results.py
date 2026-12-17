#!/usr/bin/env python3
"""Convert normalized web-search results into unverified maker leads.

Does not fetch URLs, extract claims from snippets, verify sources, or contact makers.
"""
from __future__ import annotations
import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any


def import_results(requirement: dict[str, Any], result_sets: list[dict[str, Any]], observed_at: str | None = None) -> dict[str, Any]:
    if not isinstance(requirement, dict) or not str(requirement.get("city", "")).strip():
        raise ValueError("requirement.city is required")
    day = observed_at or date.today().isoformat()
    try:
        date.fromisoformat(day)
    except ValueError as exc:
        raise ValueError("observed_at must be a real YYYY-MM-DD date") from exc
    required = requirement.get("requirements", [])
    if not isinstance(required, list):
        raise ValueError("requirement.requirements must be a list")
    req_ids = []
    for item in required:
        if not isinstance(item, dict) or not item.get("id"):
            raise ValueError("each requirement must have an id")
        rid = str(item["id"])
        if rid in req_ids:
            raise ValueError(f"duplicate requirement id: {rid}")
        req_ids.append(rid)

    candidates: dict[str, dict[str, Any]] = {}
    for result_set in result_sets:
        if not isinstance(result_set, dict):
            raise ValueError("each result set must be an object")
        query = str(result_set.get("query", "")).strip()
        results = result_set.get("results", [])
        if not isinstance(results, list):
            raise ValueError("results must be a list")
        for item in results:
            if not isinstance(item, dict):
                raise ValueError("each search result must be an object")
            url = str(item.get("url", "")).strip()
            title = str(item.get("title", "")).strip()
            if not url or not title:
                continue
            lead = candidates.setdefault(url, {
                "name": title,
                "conflicts": [],
                "evidence": {"source_url": url},
                "requirement_evidence": {rid: {"status": "unknown", "evidence": []} for rid in req_ids},
                "discovery_evidence": [],
            })
            record = {
                "source_url": url,
                "source_title": title,
                "observed_at": day,
                "level": "unverified",
                "source_type": "web_search_result",
                "search_query": query,
                "snippet": str(item.get("snippet", "")).strip(),
                "analyst_note": str(item.get("analyst_note", "")).strip(),
                "snippet_provenance": "analyst_curated_not_verbatim" if item.get("analyst_note") else "provider_result_unverified",
                "published": str(item.get("published", "")).strip(),
                "site_name": str(item.get("siteName", "")).strip(),
                "note": "搜索线索；摘要和发布日期均未独立核验，不能据此判定任何要求满足或冲突。",
            }
            if record not in lead["discovery_evidence"]:
                lead["discovery_evidence"].append(record)
    return {
        "schema_version": "2.0",
        "requirement": requirement,
        "candidates": list(candidates.values()),
        "import_summary": {
            "result_sets": len(result_sets),
            "unique_urls": len(candidates),
            "all_requirement_statuses": "unknown",
            "external_contacted": False,
            "urls_fetched": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="JSON file with requirement and result_sets; defaults to stdin")
    parser.add_argument("--observed-at", help="ISO date of search observation; defaults to today")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    try:
        raw = Path(args.input).read_text(encoding="utf-8") if args.input else sys.stdin.read()
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("input must be an object")
        report = import_results(data.get("requirement", {}), data.get("result_sets", []), args.observed_at)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
