"""Round 5: per-pair status table (markdown) from a deliverables MANIFEST and the input recipes.

usage: python scripts/r5_review_table.py --deliverables DIR [--baseline DIR] > table.md
Columns: pair, devices, certified (pipeline.evaluate on the delivered file), re-verified (n2s.reverify from the saved
bytes), independent check (xschem + Netgen verdict vs the original deck; name-bound comparison), baseline status when
a baseline MANIFEST is given, and the recorded netlist/drawing differences of the pair (inputs.json notes).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(d):
    p = Path(d) / "MANIFEST.json"
    return {r["circuit"]: r for r in json.loads(p.read_text(encoding="utf-8"))} if p.exists() else {}


def ok(r):
    if r is None:
        return "-"
    if r.get("error"):
        return "no drawing"
    v = "certified" if r.get("verified") else "NOT certified"
    v += ", re-verified" if r.get("reverify_verified") else ", re-verify FAILED"
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deliverables", required=True)
    ap.add_argument("--baseline", default="")
    a = ap.parse_args()
    cur, base = load(a.deliverables), (load(a.baseline) if a.baseline else {})
    recs = json.loads((ROOT / "data/align_pairs/inputs.json").read_text(encoding="utf-8"))["pairs"]
    print("| # | pair | devices | round 5 | Netgen / name-bound | baseline (round-4 config) | netlist vs official drawing |")
    print("|---|---|---|---|---|---|---|")
    for k, rec in enumerate(recs, 1):
        r = cur.get(rec["id"])
        b = base.get(rec["id"])
        nat = "-" if r is None else f"{r.get('native_netgen')} / {'yes' if r.get('native_name_bound') else 'no'}"
        print(f"| {k} | {rec['id']} | {'' if r is None else r.get('n_devices')} | {ok(r)} | {nat} | {ok(b)} | "
              f"{(rec.get('notes') or '').replace('|', '/')} |")
    n = len(recs)
    good = sum(1 for rec in recs if (r := cur.get(rec["id"])) and r.get("verified") and r.get("reverify_verified"))
    nb = sum(1 for rec in recs if (r := cur.get(rec["id"])) and r.get("native_name_bound"))
    print(f"\n{good}/{n} drawings certified and re-verified from their saved files; {nb}/{n} independently name-bound.")


if __name__ == "__main__":
    main()
