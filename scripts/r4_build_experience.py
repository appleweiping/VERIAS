"""Round 4 / E4 (vii): build the experience library (executed, verified intents of earlier circuits).

Entries come only from the DEV circuits and the circuits without a reference (never from TEST): the validated intent
of one designer-search arm (seed 0), its outcome (designer cost; DF on DEV), the device lines and a name-free topology
signature for retrieval. The library is what `scripts/r4_llm_intent.py --experience` shows the designer LLM.

usage: python scripts/r4_build_experience.py --run RUN --arm SUBSTR --out LIB.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"
LIBRARY_CIRCUITS = ("telescopic_ota", "high_speed_comparator", "double_tail_sense_amplifier",
                    "switched_capacitor_filter", "linear_equalizer", "variable_gain_amplifier", "ring_oscillator")


def to_raw(it: dict) -> dict:
    return {"function": it.get("function", ""), "rails": {"supply": it.get("supply", []), "ground": it.get("ground", [])},
            "port_roles": it.get("port_roles", {}), "groups": it.get("groups", []), "pairs": it.get("pairs", []),
            "axis_groups": it.get("axis_groups", []), "relations": it.get("relations", []),
            "port_sides": it.get("port_sides", {}), "label_nets": it.get("label_nets", [])}


def main():
    from n2s.designer_fidelity import TEST
    from n2s.search import arrangement_context
    from r4_llm_intent import device_lines, signature
    from run_align_deepseek import load_item
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    run = Path(a.run)
    df = {}
    jobs = run / "analysis" / "jobs.csv"
    if jobs.exists():
        for r in csv.DictReader(open(jobs, encoding="utf-8")):
            if r["arm"].endswith(a.arm) and r["seed"] == "0" and r.get("sel_DF"):
                df[r["cid"]] = float(r["sel_DF"])
    lib = {}
    for name in LIBRARY_CIRCUITS:
        assert name not in TEST
        cid = "al_" + name
        rows = [p for p in run.glob(f"{cid}__*__s0") if p.name.endswith(f"{a.arm}__s0")]
        rows = [p for p in rows if (p / "row.json").exists()]
        if not rows:
            print("missing", cid)
            continue
        row = json.loads((rows[0] / "row.json").read_text(encoding="utf-8"))
        ctx = arrangement_context(load_item(FV4 / "inputs" / f"{name}.sp"), seed_block=0)
        dco = (row.get("DCO") or {}).get("DCO")
        out = f"designer cost {dco}" + (f", designer-reference agreement {df[cid]:.2f}" if cid in df else "")
        lib[cid] = {"function": row["intent"].get("function", ""), "signature": signature(ctx),
                    "devices": device_lines(ctx.c), "intent": to_raw(row["intent"]), "outcome": out}
        print(cid, out)
    Path(a.out).write_text(json.dumps(lib, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
