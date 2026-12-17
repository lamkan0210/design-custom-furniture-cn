#!/usr/bin/env python3
"""Build China-localized maker search queries and evidence-based candidate triage.

This module does not perform network searches, verify identities, or contact makers.
It structures queries and evaluates only evidence explicitly supplied in JSON.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"

def _list(value: Any) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise ValueError("expected a list of strings")
    return [x.strip() for x in value if x.strip()]

def make_queries(requirement: dict[str, Any]) -> list[dict[str, str]]:
    city = str(requirement.get("city", "")).strip()
    furniture = str(requirement.get("furniture", "定制家具")).strip()
    techniques = _list(requirement.get("techniques"))
    delivery = str(requirement.get("delivery", "本地复尺安装")).strip()
    if not city:
        raise ValueError("requirement.city is required (city-level only; never use a street address)")
    if not furniture:
        raise ValueError("requirement.furniture must not be empty")
    terms = [*techniques, furniture]
    combos: list[dict[str, str]] = []
    for term in terms:
        for source in ("定制木作", "家具工作室", "木工坊"):
            query = f"{city} {source} {term} {delivery}".strip()
            combos.append({"query": query, "purpose": f"按工艺/品类检索：{term}；待核实实际制作与服务能力"})
    # Deduplicate without changing order.
    seen: set[str] = set()
    return [x for x in combos if not (x["query"] in seen or seen.add(x["query"]))]

def triage_candidate(candidate: dict[str, Any], requirement: dict[str, Any]) -> dict[str, Any]:
    name = str(candidate.get("name", "未命名候选")).strip() or "未命名候选"
    evidence = candidate.get("evidence", {})
    if not isinstance(evidence, dict):
        raise ValueError(f"candidate {name}: evidence must be an object")
    hard = _list(requirement.get("must_have"))
    checks = {
        "completed_similar_work": bool(evidence.get("completed_similar_work")),
        "accepts_one_off": bool(evidence.get("accepts_one_off")),
        "accepts_customer_drawings": bool(evidence.get("accepts_customer_drawings")),
        "delivery_coverage": bool(evidence.get("delivery_coverage")),
    }
    # These user-defined hard requirements may be explicitly contradicted by a candidate.
    conflicts = _list(candidate.get("conflicts"))
    missing: list[str] = []
    if not evidence.get("source_url"):
        missing.append("可追溯的原始案例/来源链接")
    if not evidence.get("actual_fabricator"):
        missing.append("确认实际制作方（排除仅展厅/经销商）")
    missing.extend(label for key, label in [
        ("completed_similar_work", "相似项目已完工实物证据"),
        ("accepts_one_off", "是否承接单件"),
        ("accepts_customer_drawings", "是否接受客户图纸"),
        ("delivery_coverage", "目标城市配送/复尺/安装覆盖范围"),
    ] if not checks[key])
    if conflicts:
        status = "排除"
        reason = "与明确硬要求冲突"
    elif all(checks.values()) and evidence.get("source_url") and evidence.get("actual_fabricator"):
        status = "优先核验"
        reason = "基本能力证据齐备；仍须针对本单书面确认"
    else:
        status = "待补证"
        reason = "关键证据缺失；不能将未知视为满足"
    return {
        "name": name,
        "status": status,
        "reason": reason,
        "checks": checks,
        "conflicts": conflicts,
        "missing_evidence": list(dict.fromkeys(missing)),
        "source_url": str(evidence.get("source_url", "")),
        "maker_contacted": False,
        "note": "该结果只反映输入材料；未进行联网核验或联系供应商。",
    }

def build_report(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    requirement = data.get("requirement")
    if not isinstance(requirement, dict):
        raise ValueError("requirement must be an object")
    candidates = data.get("candidates", [])
    if not isinstance(candidates, list) or not all(isinstance(x, dict) for x in candidates):
        raise ValueError("candidates must be a list of objects")
    queries = make_queries(requirement)
    triaged = [triage_candidate(x, requirement) for x in candidates]
    order = {"优先核验": 0, "待补证": 1, "排除": 2}
    triaged.sort(key=lambda x: (order[x["status"]], x["name"]))
    return {
        "schema_version": SCHEMA_VERSION,
        "module": "cn-maker-search",
        "requirement_summary": {
            "city": requirement["city"].strip(),
            "furniture": str(requirement.get("furniture", "定制家具")).strip(),
            "delivery": str(requirement.get("delivery", "本地复尺安装")).strip(),
            "must_have": _list(requirement.get("must_have")),
        },
        "search_queries": queries,
        "candidates": triaged,
        "limitations": [
            "本工具仅生成检索词并整理用户提供的证据，不联网抓取、不背书、不联系、不下单。",
            "候选排序不是质量排名；必须逐项核实原始来源、实际制作方和本单承诺。",
            "私人住址、预算上限、门禁和未经同意的个人照片不应用作公开检索输入。",
        ],
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="JSON path; defaults to stdin")
    parser.add_argument("--pretty", action="store_true", help="pretty-print JSON")
    args = parser.parse_args()
    try:
        raw = Path(args.input).read_text(encoding="utf-8") if args.input else sys.stdin.read()
        report = build_report(json.loads(raw))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
