"""Round 6: validate reference annotations (data/r6_bench/<pair>/reference_annotation.json) against the input deck.

Checks: JSON schema essentials; every flattened netlist device is annotated or absorbed into an abstract symbol;
every netlist_name exists; centres/anchors inside the image; symmetry pairs / groups / abstract symbols name annotated
devices; port nets exist. Prints one line per pair and a summary; --strict exits 1 on any error.

  python scripts/r6_annotation_check.py [--bench data/r6_bench] [--ids a,b] [--strict]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))


def check(pair_dir: Path) -> dict:
    from PIL import Image
    from n2s.engineer.loader import load_deck as load_item
    ann_p = pair_dir / "reference_annotation.json"
    out = {"pair": pair_dir.name, "errors": [], "warnings": []}
    if not ann_p.exists():
        out["errors"].append("no annotation")
        return out
    try:
        a = json.loads(ann_p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        out["errors"].append(f"bad JSON: {e}")
        return out
    c = load_item(pair_dir / "input.sp")["circuit"]
    names = {d.name.lower(): d for d in c.devices}
    try:                                   # hierarchical decks: the top cell's instance names are valid too
        from n2s.design_hierarchy import parse_design
        top = parse_design((pair_dir / "input.sp").read_text(encoding="utf-8"), "top").view(()).circuit
        for d in top.devices:
            names.setdefault(d.name.lower(), d)
    except Exception:  # noqa: BLE001
        pass
    nets = {n.lower() for n in c.nets()}
    img = pair_dir / "reference.png"
    W, H = Image.open(img).size if img.exists() else (10 ** 6, 10 ** 6)
    seen, absorbed = set(), set()
    for d in a.get("devices", []):
        n = str(d.get("netlist_name", "")).lower().rstrip("?")
        if n not in names:
            out["errors"].append(f"unknown device {d.get('netlist_name')}")
            continue
        seen.add(n)
        if d.get("absorbed_into"):
            absorbed.add(n)
        ctr = d.get("center")
        if not ctr or not (0 <= ctr[0] <= W and 0 <= ctr[1] <= H):
            out["errors"].append(f"{n}: centre {ctr} outside the image {W}x{H}")
        if d.get("gate_side") not in (None, "left", "right", "top", "bottom", ""):
            out["warnings"].append(f"{n}: gate_side {d.get('gate_side')}")
    for s in a.get("abstract_symbols", []) or []:
        for n in s.get("netlist_devices", []):
            n = str(n).lower().rstrip("?")
            if n not in names:
                out["errors"].append(f"abstract {s.get('id')}: unknown device {n}")
            absorbed.add(n)
    covered = seen | absorbed
    missing = sorted(n for n in names if n not in covered and not any(n.startswith(x + "/") for x in covered)
                     and not any(x.startswith(n + "/") for x in covered))
    if missing:
        out["errors"].append(f"devices not annotated: {missing[:10]}")
    for s in a.get("symmetry", []) or []:
        for p in s.get("pairs", []) or []:
            for n in p:
                if str(n).lower().rstrip("?") not in names:
                    out["errors"].append(f"symmetry pair names unknown device {n}")
    for g in a.get("groups", []) or []:
        for n in g.get("devices", []):
            if str(n).lower().rstrip("?") not in names and not str(n).startswith("@"):
                out["warnings"].append(f"group {g.get('name')}: unknown device {n}")
    for p in a.get("ports", []) or []:
        if str(p.get("net", "")).lower() not in nets:
            out["warnings"].append(f"port net {p.get('net')} not in the netlist")
    out["n_devices"] = len(names)
    out["n_annotated"] = len(seen)
    out["n_absorbed"] = len(absorbed)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", default=str(ROOT / "data" / "r6_bench"))
    ap.add_argument("--ids", default="")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    bench = Path(a.bench)
    ids = a.ids.split(",") if a.ids else sorted(p.name for p in bench.iterdir() if (p / "input.sp").exists())
    bad = 0
    for pid in ids:
        r = check(bench / pid)
        bad += bool(r["errors"])
        print(json.dumps(r))
    print(f"{len(ids) - bad}/{len(ids)} annotations without errors")
    if a.strict and bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
