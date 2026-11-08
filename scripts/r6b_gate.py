"""Round 6b: compare a dev stage with its baseline (both from scripts/r6b_metrics.py, i.e. one checker version).

  python scripts/r6b_gate.py --base results/r6b/base_dev.jsonl --new results/r6b/s1.jsonl --arm plan [--base-arm plan]

Gates (round-6b plan, W4): G0 no pair loses exactness; G1 no category's mean DF drops by more than 0.02 and the
overall mean DF does not drop; G2 mean warnings do not rise in any category; G3 no port-edge miss; G4 all-label
fallbacks do not rise; G5 median area per device and mean crossings reported (target: area -15%, crossings not up).
Prints per-pair and per-group deltas and PASS/FAIL per gate; --json writes them.
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from collections import defaultdict
from pathlib import Path


def load(p, arm):
    out = {}
    for ln in Path(p).read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            if r["arm"] == arm:
                out[r["pair"]] = r
    return out


def mean(v):
    v = [x for x in v if x is not None]
    return st.mean(v) if v else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--base-arm", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    B, N = load(a.base, a.base_arm or a.arm), load(a.new, a.arm)
    pairs = sorted(set(B) & set(N))
    rows, gates = [], {}
    lost = [p for p in pairs if B[p].get("electrical_ok") and not N[p].get("electrical_ok")]
    gates["G0_exactness"] = (not lost, f"lost: {lost}")
    groups = defaultdict(list)
    for p in pairs:
        for g in ("all", f"cat:{N[p].get('category')}", f"cx:{N[p].get('complexity')}"):
            groups[g].append(p)
    g1, g2 = [], []
    for g, ps in sorted(groups.items()):
        both = [p for p in ps if B[p].get("electrical_ok") and N[p].get("electrical_ok")]
        d = {k: (mean(N[p].get(k) for p in both), mean(B[p].get(k) for p in both))
             for k in ("DF", "warnings", "crossings", "bends", "labels", "n_port_edge_miss", "fallback_cells")}
        d["R7"] = (mean((N[p].get("by_rule") or {}).get("R7", 0) for p in both),
                   mean((B[p].get("by_rule") or {}).get("R7", 0) for p in both))
        d["R3"] = (mean((N[p].get("by_rule") or {}).get("R3", 0) for p in both),
                   mean((B[p].get("by_rule") or {}).get("R3", 0) for p in both))
        d["area_med"] = (st.median([N[p]["area_per_device"] for p in both]) if both else None,
                         st.median([B[p]["area_per_device"] for p in both]) if both else None)
        rows.append({"group": g, "n": len(both), **{k: [round(x, 3) if x is not None else None for x in v]
                                                    for k, v in d.items()}})
        if d["DF"][0] is not None and d["DF"][1] is not None:
            lim = 0.0 if g == "all" else 0.02
            if d["DF"][0] < d["DF"][1] - lim - 1e-9:
                g1.append(f"{g}: DF {d['DF'][1]:.3f} -> {d['DF'][0]:.3f}")
        if d["warnings"][0] is not None and d["warnings"][1] is not None and d["warnings"][0] > d["warnings"][1] + 1e-9:
            g2.append(f"{g}: warnings {d['warnings'][1]:.2f} -> {d['warnings'][0]:.2f}")
    gates["G1_DF"] = (not g1, "; ".join(g1) or "ok")
    gates["G2_warnings"] = (not g2, "; ".join(g2) or "ok")
    miss = sum(N[p].get("n_port_edge_miss", 0) or 0 for p in pairs)
    gates["G3_port_edge"] = (miss == 0, f"{miss} port-edge misses")
    fb_n = sum(N[p].get("fallback_cells", 0) or 0 for p in pairs)
    fb_b = sum(B[p].get("fallback_cells", 0) or 0 for p in pairs)
    gates["G4_fallback"] = (fb_n <= fb_b, f"all-label fallbacks {fb_b} -> {fb_n}")
    allrow = next(r for r in rows if r["group"] == "all")
    am, ab = allrow["area_med"]
    xn, xb = allrow["crossings"]
    gates["G5_compact"] = (am is not None and ab is not None and am <= 0.85 * ab and xn <= xb,
                           f"median area/device {ab} -> {am}; crossings {xb} -> {xn}")
    print(f"{a.arm}: {len(pairs)} pairs  (values: new, base)")
    for r in rows:
        print(f"  {r['group']:<22} n={r['n']:<3} DF {r['DF']}  W {r['warnings']}  R7 {r['R7']}  R3 {r['R3']}  "
              f"X {r['crossings']}  edge {r['n_port_edge_miss']}  fb {r['fallback_cells']}  area {r['area_med']}")
    print("per pair (DF new/base, warnings new/base, crossings new/base):")
    for p in pairs:
        print(f"  {p:<52} DF {N[p].get('DF')}/{B[p].get('DF')}  W {N[p].get('warnings')}/{B[p].get('warnings')}  "
              f"X {N[p].get('crossings')}/{B[p].get('crossings')}  exact {N[p].get('electrical_ok')}")
    for k, (ok, msg) in gates.items():
        print(f"{'PASS' if ok else 'FAIL'} {k}: {msg}")
    if a.json:
        Path(a.json).write_text(json.dumps({"rows": rows, "gates": {k: {"pass": ok, "msg": m} for k, (ok, m)
                                                                    in gates.items()}}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
