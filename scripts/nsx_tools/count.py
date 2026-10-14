"""Independent device/line counter for the xschem netlists of NSX cells (stage 2; imports nothing from n2s).

For every cell netlisted by netlist.py this script reads the simulation-mode netlist (ANCHOR's input) with the
standalone reader in nsx_spice.py, flattens it through the subcircuits defined in the netlist, and counts:
- lines: physical, logical (continuations joined), comment, device lines (all blocks, unflattened), subckt definitions;
- devices of the flattened top cell by kind (nmos, pmos, res, cap, ind, dio, npn, pnp, jfet); the primitive count
  `n_dev_flat` is their sum (one per device line, i.e. per instance after xschem's bus expansion; `m`/`nf` are not
  multiplied out, as in stage 1);
- 0 V voltage sources (xschem ammeters) `n_meter`, other sources `n_src`, unknown black boxes `n_unknown_x`
  (an X line whose subcircuit is neither defined in the netlist nor a recognised PDK device);
- hierarchy: `hier` (the top cell instantiates a subcircuit defined in the netlist) and its depth;
- defects of the netlist text: `malformed_lines` (a line that is not an element line, e.g. a symbol format with a raw
  newline puts `l=0.13u` on a line of its own; such lines are not counted as devices) and `unbalanced_quotes`.
  They are flags, not exclusions: the netlist is what xschem emits for the cell.
The LVS-mode netlist is counted the same way as a cross-check (`lvs_n_dev_flat`), and the stage-1 symbol-instance
count of the .sch (`stage1_n_prim_flat`) is carried along for the agreement report.

Tier by `n_dev_flat` (pre-registered thresholds, as in stage 1): S 4-10, M 11-25, L 26-45, XL 46-150,
'under' < 4, 'over' > 150.

usage: python -I count.py --netlists <data/nsx/netlists> --lists <stage-1 list dir> --out <counts_stage2.json>
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsx_common as C  # noqa: E402
import nsx_spice as S  # noqa: E402

SCHEMA = "nsx-stage2-count/1"
TIERS = {"S": (4, 10), "M": (11, 25), "L": (26, 45), "XL": (46, 150)}


def canon_json(obj):
    return json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=True) + "\n"


def tier_of(n):
    for t, (lo, hi) in TIERS.items():
        if lo <= n <= hi:
            return t
    return "under" if n < 4 else "over"


def count_text(text, top_hint):
    nl = S.parse_netlist(text, top_hint=top_hint)
    devs, info = S.flatten(nl)
    kinds = collections.Counter(d["kind"] for d in devs)
    prim = {k: kinds[k] for k in S.PRIMITIVE_KINDS if kinds.get(k)}
    meters = sum(1 for d in devs if S.is_zero_vsource(d))
    srcs = sum(v for k, v in kinds.items() if k in S.SOURCE_KINDS) - meters
    unknown = sorted({d["model"] for d in devs if d["kind"].startswith("x:")})
    other = {k: v for k, v in kinds.items() if k not in S.PRIMITIVE_KINDS and k not in S.SOURCE_KINDS
             and not k.startswith("x:")}
    top = nl["top"]
    hier = any(S.device_kind(d["letter"], d["model"], nl["subckts"]) == "sub" for d in top["devices"])
    n_dev_lines = len(top["devices"]) + sum(len(s["devices"]) for s in nl["subckts"].values()
                                            if s is not top)
    sum_mult = 0.0
    for d in devs:
        if d["kind"] in S.PRIMITIVE_KINDS:
            m = 1.0
            for k in ("m", "mult"):
                try:
                    m *= float(str(d["params"].get(k, "1")).strip("'\"{}"))
                except ValueError:
                    pass
            sum_mult += m
    return dict(
        n_lines_physical=nl["n_physical"], n_lines_logical=nl["n_logical"], n_comment_lines=nl["n_comment"],
        n_device_lines=n_dev_lines, n_device_lines_top=len(top["devices"]), n_subckt_defs=len(nl["subckts"]),
        top_name=top.get("name"), top_is_subckt=bool(top.get("is_subckt")), n_top_ports=len(top.get("ports") or []),
        n_dev_flat=sum(prim.values()), n_mos_flat=prim.get("nmos", 0) + prim.get("pmos", 0), by_kind=prim,
        sum_mult_flat=round(sum_mult, 6), n_meter=meters, n_src=srcs, n_unknown_x=sum(1 for d in devs
                                                                                       if d["kind"].startswith("x:")),
        unknown_models=unknown[:10], other_kinds=other, hier=hier, hier_depth=info["depth"],
        n_sub_inst_flat=info["n_sub_inst"], port_mismatch=info["port_mismatch"][:5], cycle=info["cycle"],
        missing=nl["missing"][:10], directives=nl["directives"], end_seen=nl["end_seen"],
        n_malformed_lines=len(nl["malformed_lines"]), n_unbalanced_quote_lines=len(nl["unbalanced_quote_lines"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--netlists", required=True)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(os.path.join(a.netlists, "netlist_results.json"), encoding="utf-8") as f:
        res = json.load(f)
    stage1 = {}
    for fn, key in (("candidates_stage1.json", "candidates"), ("nsx_dev_pool.json", "cells")):
        with open(os.path.join(a.lists, fn), encoding="utf-8") as f:
            for c in json.load(f)[key]:
                stage1[c["id"]] = c
    with open(os.path.join(a.lists, "ceiling_pool_stage1.json"), encoding="utf-8") as f:
        for pr in json.load(f)["pairs"]:
            for c in pr["cells"]:
                stage1.setdefault(c["id"], c)
    out = []
    for r in res["cells"]:
        rec = dict(id=r["id"], pool=r["pool"], pdk=r["pdk"], netlist_status=r["status"])
        s1 = stage1.get(r["id"], {})
        rec["stage1_n_prim_flat"] = s1.get("n_prim_flat")
        rec["stage1_tier"] = s1.get("tier")
        rec["stage1_hier"] = s1.get("hier")
        if r["status"] != "ok":
            rec.update(counted=False)
            out.append(rec)
            continue
        stem = os.path.splitext(os.path.basename(r["path"]))[0]
        with open(os.path.join(a.netlists, "sim", r["id"] + ".spice"), "rb") as f:
            sim = f.read()
        with open(os.path.join(a.netlists, "lvs", r["id"] + ".spice"), "rb") as f:
            lvs = f.read()
        if C.sha256_bytes(sim) != r["modes"]["sim"]["sha256"] or C.sha256_bytes(lvs) != r["modes"]["lvs"]["sha256"]:
            raise SystemExit(f"netlist hash mismatch for {r['id']}")
        cs = count_text(sim.decode("utf-8", "replace"), stem)
        cl = count_text(lvs.decode("utf-8", "replace"), stem)
        rec.update(counted=True, **cs)
        rec["tier"] = tier_of(cs["n_dev_flat"])
        rec["lvs_n_dev_flat"] = cl["n_dev_flat"]
        rec["lvs_by_kind"] = cl["by_kind"]
        rec["lvs_agrees"] = cl["by_kind"] == cs["by_kind"]
        rec["agrees_stage1"] = cs["n_dev_flat"] == s1.get("n_prim_flat")
        rec["tier_agrees_stage1"] = rec["tier"] == s1.get("tier")
        flags = []
        if cs["n_unknown_x"]:
            flags.append("undefined_subckt")
        if cs["port_mismatch"]:
            flags.append("port_count_mismatch")
        if cs["cycle"]:
            flags.append("cycle")
        if cs["n_src"]:
            flags.append("sources")
        if not rec["lvs_agrees"]:
            flags.append("lvs_count_differs")
        if not cs["end_seen"]:
            flags.append("no_end_card")
        if cs["n_malformed_lines"]:
            flags.append("malformed_lines")  # lines that are not SPICE element lines (ngspice would reject them)
        if cs["n_unbalanced_quote_lines"]:
            flags.append("unbalanced_quotes")
        rec["flags"] = flags
        out.append(rec)
    out.sort(key=lambda r: (r["pool"], r["id"]))
    meta = dict(schema=SCHEMA, tiers=TIERS, netlist_results_sha256=C.sha256_file(
        os.path.join(a.netlists, "netlist_results.json")),
        tool_sha256={fn: C.sha256_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), fn))
                     for fn in ("count.py", "nsx_spice.py", "nsx_common.py")},
        rule=__doc__.split("usage:")[0].strip())
    with open(a.out, "w", encoding="ascii", newline="\n") as f:
        f.write(canon_json(dict(meta, n=len(out), cells=out)))
    # aggregate report only
    ok = [r for r in out if r.get("counted")]
    print(f"counted {len(ok)} / {len(out)}")
    for pool in sorted({r["pool"] for r in ok}):
        P = [r for r in ok if r["pool"] == pool]
        print(f"[{pool}] n={len(P)} agree_stage1={sum(r['agrees_stage1'] for r in P)} "
              f"tier_agree={sum(r['tier_agrees_stage1'] for r in P)} lvs_agree={sum(r['lvs_agrees'] for r in P)} "
              f"hier_agree={sum(r['hier'] == r['stage1_hier'] for r in P)}")
        print("   flags:", dict(collections.Counter(f for r in P for f in r["flags"])))
        print("   tiers:", dict(collections.Counter((r["pdk"], r["tier"], "hier" if r["hier"] else "flat")
                                                 for r in P)))
        d = collections.Counter(r["n_dev_flat"] - (r["stage1_n_prim_flat"] or 0) for r in P)
        print("   n_dev_flat - stage1:", dict(sorted(d.items())))
        print("   unknown models:", dict(collections.Counter(m for r in P for m in r["unknown_models"])))
        print("   other kinds:", dict(collections.Counter(k for r in P for k in r["other_kinds"])))


if __name__ == "__main__":
    main()
