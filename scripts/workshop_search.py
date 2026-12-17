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
from datetime import date, timedelta
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "2.0"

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

def _requirements(requirement: dict[str, Any]) -> list[dict[str, str]]:
    """Normalize explicit requirement entries; legacy must_have stays descriptive only."""
    items = requirement.get("requirements", [])
    if not isinstance(items, list):
        raise ValueError("requirement.requirements must be a list")
    normalized = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("each requirement must be an object")
        rid, label = str(item.get("id", "")).strip(), str(item.get("label", "")).strip()
        kind = str(item.get("kind", "hard")).strip()
        if not rid or not label or kind not in {"hard", "preference"}:
            raise ValueError("each requirement needs id, label, and kind=hard|preference")
        if rid in seen:
            raise ValueError(f"duplicate requirement id: {rid}")
        seen.add(rid)
        normalized.append({"id": rid, "label": label, "kind": kind})
    return normalized

def triage_candidate(candidate: dict[str, Any], requirement: dict[str, Any]) -> dict[str, Any]:
    name = str(candidate.get("name", "未命名候选")).strip() or "未命名候选"
    evidence = candidate.get("evidence", {})
    if not isinstance(evidence, dict):
        raise ValueError(f"candidate {name}: evidence must be an object")
    reqs = _requirements(requirement)
    req_evidence = candidate.get("requirement_evidence", {})
    if not isinstance(req_evidence, dict):
        raise ValueError(f"candidate {name}: requirement_evidence must be an object")
    req_results = []
    hard_conflicts: list[str] = []
    preferences_met = 0
    preference_count = 0
    evidence_records = []
    for req in reqs:
        raw = req_evidence.get(req["id"], {})
        if not isinstance(raw, dict):
            raise ValueError(f"candidate {name}: evidence for {req['id']} must be an object")
        result = str(raw.get("status", "unknown"))
        if result not in {"met", "conflict", "unknown"}:
            raise ValueError(f"candidate {name}: invalid status for {req['id']}")
        records = raw.get("evidence", [])
        if not isinstance(records, list) or not all(isinstance(x, dict) for x in records):
            raise ValueError(f"candidate {name}: evidence records for {req['id']} must be objects")
        valid_records = []
        for record in records:
            url = str(record.get("source_url", "")).strip()
            title = str(record.get("source_title", "")).strip()
            observed_at = str(record.get("observed_at", "")).strip()
            level = str(record.get("level", "unverified")).strip()
            if level not in {"self_report", "cross_checked", "directly_confirmed", "unverified"}:
                raise ValueError(f"candidate {name}: invalid evidence level")
            if observed_at and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", observed_at):
                raise ValueError(f"candidate {name}: observed_at must be YYYY-MM-DD")
            if observed_at:
                try:
                    parsed_date = date.fromisoformat(observed_at)
                except ValueError as exc:
                    raise ValueError(f"candidate {name}: observed_at must be a real calendar date") from exc
                if parsed_date > date.today():
                    raise ValueError(f"candidate {name}: observed_at cannot be in the future")
            valid_records.append({"source_url": url, "source_title": title,
                                  "observed_at": observed_at, "level": level,
                                  "note": str(record.get("note", "")).strip()})
        if result in {"met", "conflict"} and not any(x["source_url"] for x in valid_records):
            result = "unknown"  # Neither satisfaction nor conflict is accepted without a source.
        if result == "conflict" and req["kind"] == "hard":
            hard_conflicts.append(req["label"])
        if req["kind"] == "preference":
            preference_count += 1
            preferences_met += result == "met"
        req_results.append({**req, "status": result, "evidence": valid_records})
        evidence_records.extend(valid_records)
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
    explicit_requirements = bool(reqs)
    missing.extend(f"硬要求：{r['label']}（{r['status']}）" for r in req_results
                   if r["kind"] == "hard" and r["status"] != "met")
    missing.extend(f"偏好待核：{r['label']}" for r in req_results
                   if r["kind"] == "preference" and r["status"] == "unknown")
    today = date.today()
    for record in evidence_records:
        observed = record.get("observed_at", "")
        if observed and date.fromisoformat(observed) < today - timedelta(days=180):
            missing.append(f"证据可能过期（超过180天）：{record.get('source_title') or record.get('source_url')}")
    if conflicts or hard_conflicts:
        status = "排除"
        reason = "与明确硬要求冲突"
    elif explicit_requirements and any(r["kind"] == "hard" for r in req_results) and all(r["status"] == "met" for r in req_results if r["kind"] == "hard"):
        status = "优先核验"
        reason = "所有结构化硬要求均有出处；仍须针对本单复核"
    elif not explicit_requirements:
        status = "待补证"
        reason = "旧版字段未映射到逐项硬要求；请补充结构化 requirement_evidence"
    else:
        status = "待补证"
        reason = "关键证据缺失；不能将未知视为满足"
    return {
        "name": name,
        "status": status,
        "reason": reason,
        "checks": checks,
        "requirement_results": req_results,
        "preference_score": {"met": preferences_met, "total": preference_count},
        "conflicts": conflicts,
        "missing_evidence": list(dict.fromkeys(missing)),
        "source_url": str(evidence.get("source_url", "")),
        "evidence_records": evidence_records,
        "discovery_evidence": candidate.get("discovery_evidence", []),
        "evidence_freshness": "有超过180天的证据；需重新核实" if any(
            x.get("observed_at") and date.fromisoformat(x["observed_at"]) < today - timedelta(days=180)
            for x in evidence_records) else "未发现超过180天记录（仍未独立核验）",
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
            "requirements": _requirements(requirement),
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
