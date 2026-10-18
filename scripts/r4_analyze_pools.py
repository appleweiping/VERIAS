"""Round 4 / E1-E2 analysis of replayed R3b search pools (scripts/r4_pool_dump.py output).

Per job: designer fidelity (DF) of every candidate against ALIGN-Ref (after the direction normalization the delivered
file would receive), the J-selected candidate, the DF oracle, within-pool Kendall correlation of the selection metrics
with DF, and reproducibility of the selected candidate against formal_v4.
Writes <run>/analysis/{candidates.csv, jobs.csv, summary.json}.

usage: python scripts/r4_analyze_pools.py --run RUN [--refs data/raw/align_reference_schematics/annotations]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from n2s.designer_fidelity import reference_paths, Layout, layout_from_drawio, load_reference, rename_layout, score  # noqa: E402
from n2s.wpi.designer_metrics import kendall_tau_b  # noqa: E402

TERMS = ("DF", "DF_pos", "tau_x_inv", "tau_y", "ari_row", "ari_col", "pair_f1", "port_side", "label_f1",
         "group_tau", "coaxial")
SEL_METRICS = ("J", "X", "Lw", "B", "WL", "area", "S")


def mirror_x(lay: Layout) -> Layout:
    def fx(p):
        return (-p[0], p[1])
    return Layout(centers={k: fx(v) for k, v in lay.centers.items()}, kinds=lay.kinds,
                  gate_side={k: {"left": "right", "right": "left"}.get(v, v) for k, v in lay.gate_side.items()},
                  pins={k: {r: fx(p) for r, p in d.items()} for k, d in lay.pins.items()},
                  ports={k: [fx(p) for p in v] for k, v in lay.ports.items()}, label_nets=lay.label_nets,
                  abstracted=lay.abstracted, source=lay.source)


def normalized(lay: Layout, direction) -> tuple:
    """Apply the delivered-file rule: mirror iff the mean x of the direction's seeds exceeds that of its sinks."""
    if not direction:
        return lay, False
    xs = [lay.centers[d.lower()][0] for d in direction.get("seeds", []) if d.lower() in lay.centers]
    xt = [lay.centers[d.lower()][0] for d in direction.get("sinks", []) if d.lower() in lay.centers]
    if xs and xt and sum(xs) / len(xs) > sum(xt) / len(xt):
        return mirror_x(lay), True
    return lay, False


def ktau(a, b):
    t, _ = kendall_tau_b(list(a), list(b))
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--refs", default=str(ROOT / "data/raw/align_reference_schematics/annotations"))
    ap.add_argument("--split", default="dev", choices=("dev", "test", "all"))
    ap.add_argument("--rename", default="", help="dir of <circuit>.map.json (anonymized runs)")
    a = ap.parse_args()
    run = Path(a.run)
    refs = {"al_" + c: load_reference(p) for c, p in reference_paths(a.refs, a.split).items()}
    out = run / "analysis"
    out.mkdir(exist_ok=True)
    crow, jrow = [], []
    for jd in sorted(p for p in run.iterdir() if p.is_dir() and (p / "row.json").exists()):
        row = json.loads((jd / "row.json").read_text(encoding="utf-8"))
        cands = json.loads((jd / "candidates.json").read_text(encoding="utf-8"))
        cid, arm, seed = row["cid"], row["arm"], row["seed"]
        ref = refs.get(cid)
        direction = (row.get("planning_audit") or {}).get("direction")
        scored = []
        for c in cands:
            rec = {"cid": cid, "arm": arm, "seed": seed, "idx": c["idx"], "source": c.get("source"),
                   "stage": c.get("stage"), "selected": c["idx"] == row.get("selected_idx"),
                   **{k: c.get(k) for k in SEL_METRICS + ("K", "verified", "visible_full", "visual_severe", "hard")}}
            if ref is not None:
                lay0 = layout_from_drawio(jd / f"cand_{c['idx']:03d}.drawio")
                if a.rename:
                    mp = json.loads((Path(a.rename) / (cid.removeprefix("al_") + ".map.json")).read_text(encoding="utf-8"))
                    lay0 = rename_layout(lay0, mp["devices"], mp["nets"])
                lay, mir = normalized(lay0, direction)
                s = score(lay, ref)
                rec.update(mirrored=mir, **{k: s.get(k) for k in TERMS})
            scored.append(rec)
        crow += scored
        sel = next((r for r in scored if r["selected"]), None)
        ok = [r for r in scored if r.get("verified") and r.get("DF") is not None]
        j = {"cid": cid, "arm": arm, "seed": seed, "n": len(scored), "selected_idx": row.get("selected_idx"),
             "sel_source": row.get("planning_audit", {}).get("selected_source"), "J": row.get("J"),
             "pl_hash": row.get("pl_hash")}
        if sel is not None and ref is not None and ok:
            best = max(ok, key=lambda r: r["DF"])
            j.update(sel_DF=sel.get("DF"), oracle_DF=best["DF"], oracle_idx=best["idx"], oracle_J=best.get("J"),
                     pool_mean_DF=sum(r["DF"] for r in ok) / len(ok),
                     pool_min_DF=min(r["DF"] for r in ok), n_scored=len(ok))
            for m in SEL_METRICS:
                pairs = [(r[m], r["DF"]) for r in ok if r.get(m) is not None]
                if len(pairs) >= 4:
                    j[f"ktau_{m}_DF"] = ktau([p[0] for p in pairs], [p[1] for p in pairs])
            llm = [r["DF"] for r in ok if str(r.get("source", "")).startswith("llm")]
            j["llm_src_mean_DF"] = sum(llm) / len(llm) if llm else None
        jrow.append(j)
    for name, rows in (("candidates.csv", crow), ("jobs.csv", jrow)):
        keys = sorted({k for r in rows for k in r})
        with open(out / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
    # formal_v4 reproducibility: selected candidate's metrics and source vs the frozen rows
    fv = {}
    cmp_csv = ROOT / "results/round3b_final/formal_v4/comparison.csv"
    if cmp_csv.exists():
        with open(cmp_csv, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                fv[(r["id"], r["method"], str(r["seed_block"]))] = r
    repro = []
    sel_by_job = {(c["cid"], c["arm"], c["seed"]): c for c in crow if c["selected"]}
    for j in jrow:
        r = fv.get((j["cid"], j["arm"], str(j["seed"])))
        s = sel_by_job.get((j["cid"], j["arm"], j["seed"]))
        if r and s:
            same = all(abs(float(r[k]) - float(s[k] or 0)) < 1e-6 for k in ("J", "B", "WL", "area")) \
                and r["arr_source"] == (j.get("sel_source") or "")
            repro.append({"cid": j["cid"], "arm": j["arm"], "seed": j["seed"], "same": same,
                          **{f"{k}_now": s.get(k) for k in ("J", "B", "WL", "area")},
                          **{f"{k}_v4": r.get(k) for k in ("J", "B", "WL", "area", "arr_source")},
                          "src_now": j.get("sel_source")})
    summ = {"n_jobs": len(jrow), "n_candidates": len(crow), "reproducibility": repro}
    (out / "summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps({"n_jobs": len(jrow), "n_candidates": len(crow),
                      "repro_same": sum(r["same"] for r in repro), "repro_n": len(repro)}))


if __name__ == "__main__":
    main()
