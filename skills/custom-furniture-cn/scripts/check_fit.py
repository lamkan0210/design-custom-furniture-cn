"""Check explicit rectangular clearances in mm. Read project JSON from a path or stdin."""
import argparse
import json
import math
import sys

AXES = "xyz"

def mm(v):
    if type(v) not in (int, float) or not math.isfinite(v):
        raise ValueError(f"Expected finite millimetres, received {v!r}")
    return v

def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"Duplicate name {key!r}")
        out[key] = value
    return out

def evaluate(doc):
    if doc.get("units") != "mm":
        raise ValueError("Set units to mm and convert all coordinates to millimetres")
    boxes = doc["boxes"]
    checks = doc["checks"]
    if not isinstance(boxes, dict) or not isinstance(checks, list) or not checks:
        raise ValueError("Provide named boxes and at least one check")
    for name, bounds in boxes.items():
        if not name.strip() or not isinstance(bounds, list) or len(bounds) != 6:
            raise ValueError(f"Name each box and give six coordinates for {name!r}")
        for i in range(3):
            if mm(bounds[i]) >= mm(bounds[i+3]):
                raise ValueError(f"Invalid {AXES[i]} bounds for {name!r}")
    results = []
    for row in checks:
        if not isinstance(row, list) or len(row) not in (4, 5):
            raise ValueError(f"Invalid check {row!r}")
        kind, first, second = row[:3]
        if first == second:
            raise ValueError("Use two distinct boxes")
        a, b = boxes[first], boxes[second]
        limit = mm(row[-1])
        if limit < 0:
            raise ValueError("Minimum clearance cannot be negative")
        if kind == "gap" and len(row) == 5 and row[3] in ("x", "y", "z"):
            # Directional separation, increasing coordinate from first to second.
            i = AXES.index(row[3])
            value, face = b[i] - a[i+3], row[3]
        elif kind == "inside" and len(row) == 4:
            # First must be inside second on all faces.
            value, face = min([(a[i]-b[i], "-"+AXES[i]) for i in range(3)]
                              + [(b[i+3]-a[i+3], "+"+AXES[i]) for i in range(3)])
        elif kind == "apart" and len(row) == 4:
            # At least one axis must separate the boxes. Conservative for diagonals.
            value, face = max((max(b[i]-a[i+3], a[i]-b[i+3]), AXES[i]) for i in range(3))
        else:
            raise ValueError(f"Invalid check {row!r}")
        results.append({"check": row, "axis_or_face": face,
                        "clearance_mm": round(value, 6), "margin_mm": round(value-limit, 6),
                        "result": "pass" if value >= limit-1e-8 else "review"})
    return results

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", default="-", help="JSON file or - for stdin")
    args = parser.parse_args()
    try:
        if args.input == "-":
            data = json.load(sys.stdin, object_pairs_hook=unique)
        else:
            with open(args.input, encoding="utf-8") as handle:
                data = json.load(handle, object_pairs_hook=unique)
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object")
        results = evaluate(data)
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as err:
        parser.error(f"Check input: {err}")
    print(json.dumps(results, indent=2, allow_nan=False))
    return int(any(r["result"] == "review" for r in results))

if __name__ == "__main__":
    sys.exit(main())
