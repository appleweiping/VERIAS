"""Round 7 (generality test): the protocol's measures (refine-logs/round7/GENERALITY_PROTOCOL.md §4-5) over every sampled
cell, from the files the one-shot run wrote. Intention to treat: a cell that fails a step counts as a failure of that
measure; DF means are over cells with an accepted reference and a drawing.

usage: python scripts/r7_nsx/results_stats.py --nsx DIR --sample MANIFEST [--align-df results/round7/layout_fidelity_r7.json]
       [--json OUT.json]
"""
from __future__ import annotations

import argparse
import json
import statistics as S
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nsx", required=True)
    ap.add_argument("--sample", required=True)
    ap.add_argument("--align-df", default="results/round7/layout_fidelity_r7.json")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    nsx = Path(a.nsx)
    ids = [c["id"] for c in json.loads(Path(a.sample).read_text(encoding="utf-8"))["sample"]]
    summ = json.loads((nsx / "SUMMARY.json").read_text(encoding="utf-8"))
    df = json.loads((nsx / "df.json").read_text(encoding="utf-8")).get("current", {})
    rows = {}
    for f in (nsx / "run").glob("al_*__*__s0/row.json"):
        rows[f.parent.name.split("__")[0][3:]] = json.loads(f.read_text(encoding="utf-8"))
    n = len(ids)
    built = [i for i in ids if (nsx / "inputs" / f"{i}.sp").exists()]
    rec = {i: summ.get(i, {}) for i in ids}
    cert = [i for i in ids if rec[i].get("certified") and rec[i].get("reverified") and rec[i].get("name_bound")]
    netgen = [i for i in ids if str(rec[i].get("netgen", "")).startswith("MATCH")]
    eq = [i for i in ids if rec[i].get("ngspice") == "EQUIVALENT"]
    mut_ok = mut_n = 0
    for i in ids:
        m = rec[i].get("mutants")
        if m:
            x, y = m.split("/")
            mut_ok, mut_n = mut_ok + int(x), mut_n + int(y)
    craw = [i for i in ids if rec[i].get("craw_ok") and rec[i].get("drawing_maps_back")]
    timeouts = [i for i in ids if rec[i].get("timeout")]
    acc = [i for i in ids if df.get(i) and df[i].get("reference_accepted") is not False]
    rej = [i for i in ids if df.get(i) and df[i].get("reference_accepted") is False]
    dfs = {i: df[i]["DF"] for i in acc if df[i].get("DF") is not None}
    walls = {i: rows[i].get("wall_job") for i in rows if rows[i].get("wall_job") is not None}
    rungs = {i: rows[i].get("rung") for i in rows}
    tl = [i for i in rows if rows[i].get("budget_status") == "time_limit"]
    align = json.loads(Path(a.align_df).read_text(encoding="utf-8")).get("current", {}) if Path(a.align_df).exists() else {}
    adf = [v["DF"] for v in align.values() if v and v.get("DF") is not None]
    out = {
        "n_sample": n, "ingested": len(built), "not_ingested": sorted(set(ids) - set(built)),
        "certified_reverified_name_bound": len(cert), "netgen_match": len(netgen),
        "ngspice_equivalent": len(eq), "mutants_as_expected": f"{mut_ok}/{mut_n}",
        "craw_and_maps_back": len(craw), "timeouts": timeouts,
        "drawn_not_certified": sorted(set(built) - set(cert)), "drawn_not_equivalent": sorted(set(built) - set(eq)),
        "df_cells": len(dfs), "df_mean": round(S.mean(dfs.values()), 3) if dfs else None,
        "df_median": round(S.median(dfs.values()), 3) if dfs else None,
        "df_below_030": sorted(i for i, v in dfs.items() if v < 0.30),
        "df_reference_rejected": rej,
        "align_df_mean": round(S.mean(adf), 3) if adf else None,
        "wall_median": round(S.median(walls.values()), 1) if walls else None,
        "wall_max": round(max(walls.values()), 1) if walls else None,
        "budget_time_limit": sorted(tl),
        "rung_counts": {str(k): sum(1 for v in rungs.values() if v == k) for k in sorted(set(rungs.values()), key=str)},
        "all_label_fallback": sorted(i for i, r in rungs.items() if r in (4, 5)),
    }
    out["share_df_below_030"] = round(len(out["df_below_030"]) / max(1, len(dfs)), 3)
    out["designer_quality_claim_allowed"] = bool(dfs and adf and S.mean(adf) - S.mean(dfs.values()) <= 0.10
                                                 and out["share_df_below_030"] < 0.10)
    print(json.dumps(out, indent=1))
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
