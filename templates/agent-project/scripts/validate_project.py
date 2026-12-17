#!/usr/bin/env python3
"""Validate minimum structure and basic OpenClaw skill frontmatter."""
from __future__ import annotations
import re
import sys
from pathlib import Path

REQUIRED = ("AGENTS.md", "PHASES.md", "project-memory/README.md", "skills", "scripts", "tests", "deliverables")
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    for rel in REQUIRED:
        if not (root / rel).exists():
            errors.append(f"missing required path: {rel}")
    skill_files = sorted((root / "skills").glob("*/SKILL.md")) if (root / "skills").is_dir() else []
    if not skill_files:
        errors.append("no skills/*/SKILL.md found")
    for path in skill_files:
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "\n---\n" not in text[4:]:
            errors.append(f"{path.relative_to(root)}: missing YAML frontmatter delimiters")
            continue
        header = text.split("\n---\n", 1)[0][4:]
        values = dict(line.split(":", 1) for line in header.splitlines() if ":" in line and not line[:1].isspace())
        name = values.get("name", "").strip().strip("\"'")
        description = values.get("description", "").strip().strip("\"'")
        if not NAME_RE.fullmatch(name):
            errors.append(f"{path.relative_to(root)}: invalid or missing name")
        if not description:
            errors.append(f"{path.relative_to(root)}: missing description")
    return errors


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    errors = validate(root)
    if errors:
        print("FAIL")
        print("\n".join(f"- {e}" for e in errors))
        return 1
    print(f"OK: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
