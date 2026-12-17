"""Static furniture screening in N, mm and MPa. See references/structure.md.

Read {"cases": [...]} from stdin or a path. No external dependencies.
Only isolated linear beams, rotation geometry and one-edge static moments.
"""
import argparse
import json
import math
import sys

G = 9.80665


def strict_keys(data, required, optional=()):
    if not isinstance(data, dict):
        raise ValueError("Expected an object with named fields")
    missing = set(required) - data.keys()
    extra = data.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"Missing {sorted(missing)}, unexpected {sorted(extra)}")


def unique(pairs):
    out = {}
    for key, v in pairs:
        if key in out:
            raise ValueError(f"Duplicate key {key}")
        out[key] = v
    return out


def num(x, allow_zero=False, signed=False):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError("Expected a finite number")
    if not signed and (x < 0 or (not x and not allow_zero)):
        raise ValueError(f"Out-of-range input {x}")
    return float(x)


def pairs(items):
    if not isinstance(items, list):
        raise ValueError("Supply a list of [force, distance] pairs")
    for row in items:
        if not isinstance(row, list) or len(row) != 2:
            raise ValueError("Expected [force, distance]")
        yield num(row[0]), num(row[1], signed=True)


def section(s):
    """Return area, centroidal I and elastic section modulus in bending plane."""
    shape = s["shape"]
    if shape == "properties":
        strict_keys(s, ["shape", "area_mm2", "I_mm4", "Z_mm3"])
        return tuple(num(s[k]) for k in ("area_mm2", "I_mm4", "Z_mm3"))
    hollow = shape in ("rhs", "tube")
    fields = ["shape"] + (["wall_mm"] if hollow else [])
    if shape in ("rectangle", "rhs"):
        strict_keys(s, fields + ["width_mm", "depth_mm"])
        b, h = num(s["width_mm"]), num(s["depth_mm"])
        bi = hi = 0
        if hollow:
            t = num(s["wall_mm"])
            bi, hi = b - 2*t, h - 2*t
            if min(bi, hi) <= 0:
                raise ValueError("Wall leaves no void")
        area = b*h - bi*hi
        inertia = (b*h**3 - bi*hi**3) / 12
    elif shape in ("round", "tube"):
        strict_keys(s, fields + ["diameter_mm"])
        h = num(s["diameter_mm"])
        di = h - 2*num(s["wall_mm"]) if hollow else 0
        if hollow and di <= 0:
            raise ValueError("Wall leaves no void")
        area = math.pi*(h*h - di*di)/4
        inertia = math.pi*(h**4 - di**4)/64
    else:
        raise ValueError("Unknown section")
    return area, inertia, 2*inertia/h


def crossing(f, length):
    """First zero or sign transition of a decreasing shear or slope."""
    lo, hi = 0.0, length
    for _ in range(72):
        mid = (lo + hi)/2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi)/2


def beam(d):
    strict_keys(d, ["model", "name", "basis", "span_mm", "section", "E_MPa",
                    "uniform_total_N", "points_N_mm", "density_kg_m3"],
                ["deflection_limit_mm", "stress_limit_MPa", "limit_source"])
    length, E = num(d["span_mm"]), num(d["E_MPa"])
    area, I, Z = section(d["section"])
    include = d["density_kg_m3"] is not None
    own = area*length*1e-9*num(d["density_kg_m3"])*G if include else 0.0
    uniform = num(d["uniform_total_N"], allow_zero=True) + own
    w = uniform/length
    pts = list(pairs(d["points_N_mm"]))
    if any(x < 0 or x > length for _, x in pts):
        raise ValueError("Point outside span. Overhangs require another model")
    total = uniform + sum(p for p, _ in pts)
    if total == 0:
        raise ValueError("Specify a nonzero load")
    moment = uniform*length/2 + sum(p*a for p, a in pts)
    EI = E*I
    if d["model"] == "simple":
        right = moment/length
        left = total - right
        def shear(x):
            return left - w*x - sum(p for p,a in pts if a <= x)
        xm = crossing(shear, length)
        M = left*xm - w*xm*xm/2 - sum(p*max(xm-a, 0) for p,a in pts)
        # Integrate EI v'' = -M with downward displacement positive.
        k = (left*length**3/6 - w*length**4/24 -
             sum(p*(length-a)**3/6 for p,a in pts))/length
        def slope(x):
            return k - left*x*x/2 + w*x**3/6 + sum(p*max(x-a, 0)**2/2 for p,a in pts)
        xv = crossing(slope, length)
        deflection = (k*xv - left*xv**3/6 + w*xv**4/24 +
                      sum(p*max(xv-a, 0)**3/6 for p,a in pts))/EI
        support = {"left_N": left, "right_N": right}
    else:
        xm, xv = 0.0, length
        M = moment
        deflection = (w*length**4/8 +
                      sum(p*a*a*(3*length-a)/6 for p,a in pts))/EI
        support = {"root_N": total, "root_moment_magnitude_Nm": M/1000}
    out = {"area_mm2": area, "I_mm4": I, "Z_mm3": Z,
           "modeled_member_weight_N": own if include else None,
           "total_transverse_N": total, "reactions": support,
           "max_abs_moment_Nm": abs(M)/1000, "moment_at_mm": xm,
           "max_abs_bending_MPa": abs(M)/Z, "peak_deflection_mm": abs(deflection),
           "deflection_at_mm": xv, "checks": []}
    for key, metric in (("deflection_limit_mm", "peak_deflection_mm"),
                        ("stress_limit_MPa", "max_abs_bending_MPa")):
        if key in d:
            if not isinstance(d.get("limit_source"), str) or not d["limit_source"].strip():
                raise ValueError("Identify source of screening limits")
            limit = num(d[key])
            out["checks"].append({"metric": metric, "criterion": limit,
                                  "source": d["limit_source"], "margin": limit-out[metric],
                                  "outcome": "exceeds" if out[metric] > limit else "within"})
    if not include:
        out["weight_note"] = "Automatic member weight omitted. Check load accounting."
    if length/(2*I/Z) < 10 or abs(deflection) > length/50:
        out["review"] = "Check model validity for short/deep member or large displacement."
    return out


def edge(d):
    strict_keys(d, ["model", "name", "basis", "vertical_N_mm", "outward_N_mm"])
    vertical = list(pairs(d["vertical_N_mm"]))
    outward = list(pairs(d["outward_N_mm"]))
    if not vertical or any(h < 0 for _,h in outward):
        raise ValueError("Need weight and nonnegative push heights")
    restoring = sum(p*max(a,0) for p,a in vertical)/1000
    overturning = (sum(p*max(-a,0) for p,a in vertical) +
                   sum(p*h for p,h in outward))/1000
    return {"restoring_Nm": restoring, "overturning_Nm": overturning,
            "net_restoring_Nm": restoring-overturning,
            "review": ("No positive restoring margin" if restoring <= overturning else
                       "Positive for this edge only. Check all edges, sliding and dynamic loads.")}


def evaluate(doc):
    strict_keys(doc, ["cases"])
    if not isinstance(doc["cases"], list) or not doc["cases"]:
        raise ValueError("Supply a nonempty cases list")
    results = []
    seen = set()
    for d in doc["cases"]:
        for key in ["name", "basis", "model"]:
            if not isinstance(d[key], str) or not d[key].strip():
                raise ValueError(f"Missing text for {key}")
        if d["name"] in seen:
            raise ValueError("Use unique case names")
        seen.add(d["name"])
        kind = d["model"]
        if kind in ("simple", "cantilever"):
            values = beam(d)
        elif kind == "edge":
            values = edge(d)
        elif kind == "rotation":
            strict_keys(d, ["name", "model", "basis", "height_mm", "angle_deg"])
            angle = num(d["angle_deg"], allow_zero=True)
            if angle >= 90:
                raise ValueError("Angle must be below 90 degrees")
            values = {"offset_mm": num(d["height_mm"])*math.tan(math.radians(angle)),
                      "review": "Prescribed angle only. Joint stiffness and force response unknown."}
        else:
            raise ValueError("Expected simple, cantilever, edge or rotation")
        results.append({"name": d["name"], "model": kind, "basis": d["basis"], **values})
    return {"scope": "Isolated preliminary calculations only. No assembly rating or compliance finding.",
            "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", default="-")
    args = parser.parse_args()
    try:
        if args.input == "-":
            data = json.load(sys.stdin, object_pairs_hook=unique)
        else:
            with open(args.input, encoding="utf-8") as handle:
                data = json.load(handle, object_pairs_hook=unique)
        result = evaluate(data)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, OSError, ArithmeticError) as err:
        parser.error(f"Check structural input: {err}")


if __name__ == "__main__":
    main()
