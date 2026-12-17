#!/usr/bin/env python3
"""Copy the generic Agent project template into a new directory."""
from __future__ import annotations
import argparse
import shutil
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new project directory (must not exist)")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    target = args.destination.expanduser().resolve()
    if target.exists():
        parser.error(f"destination already exists: {target}")
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
