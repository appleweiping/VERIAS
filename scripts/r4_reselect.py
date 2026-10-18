"""Round 4 / E4 arm A1 (objective only): re-select every replayed R3b pool with the reference-free designer objective
(n2s.designer_objective) under a given intent, without generating anything new.

For each job: build the production context, derive the intent (rules, or a validated LLM intent file), compute the
designer cost of every verified candidate on its saved drawing (direction-normalized as delivered), select
lexicographically (hard defects, severe visual defects, designer cost, S), and score the selection on ALIGN-Ref.
Writes <run>/reselect_<tag>.csv.

usage: python scripts/r4_reselect.py --run RUN [--intent rules|DIR] [--tag rules] [--split dev]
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


def main():
    from n2s.designer_fidelity import layout_from_schematic, load_reference, reference_paths, score
    from n2s.designer_objective import designer_cost_layout
    from n2s.drawio import read_drawio
    from n2s.intent import rule_intent, validate
    from n2s.metrics import readability
    from n2s.search import arrangement_context
    from r4_analyze_pools import normalized
    from run_align_deepseek import load_item
    from n2s.wpi.designer_metrics import kendall_tau_b
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--intent", default="rules")
    ap.add_argument("--tag", default="rules")
    ap.add_argument("--split", default="dev", choices=("dev", "test", "all"))
    ap.add_argument("--refs", default=str(ROOT / "data/raw/align_reference_schematics/annotations"))
    a = ap.parse_args()
    run = Path(a.run)
    refs = {"al_" + c: load_reference(p) for c, p in reference_paths(a.refs, a.split).items()}
    ctxs, intents, rows, nets = {}, {}, [], {}
    for jd in sorted(p for p in run.iterdir() if p.is_dir() and (p / "row.json").exists()):
        row = json.loads((jd / "row.json").read_text(encoding="utf-8"))
        cid = row["cid"]
        if cid not in refs:
            continue
        if cid not in intents:
            item = load_item(FV4 / "inputs" / (cid.removeprefix("al_") + ".sp"))
            ctx = arrangement_context(item, seed_block=0)
            ctxs[cid] = ctx
            if a.intent == "rules":
                intents[cid] = rule_intent(ctx)
            else:
                raw = json.loads((Path(a.intent) / f"{cid}.json").read_text(encoding="utf-8"))
                intents[cid] = validate(raw.get("intent", raw), ctx.c, source=a.tag)
        it, ctx, ref = intents[cid], ctxs[cid], refs[cid]
        if cid not in nets:
            nets[cid] = {}
            for d in ctx.c.devices:
                for n in d.pins.values():
                    nets[cid].setdefault(n.lower(), set()).add(d.name.lower())
        direction = (row.get("planning_audit") or {}).get("direction")
        cands = json.loads((jd / "candidates.json").read_text(encoding="utf-8"))
        scored = []
        for c in cands:
            if not c.get("verified"):
                continue
            sch = read_drawio((jd / f"cand_{c['idx']:03d}.drawio").read_text(encoding="utf-8"), cid)
            lay, mir = normalized(layout_from_schematic(sch), direction)
            dco = designer_cost_layout(lay, it, readability(sch), sch, nets[cid])
            df = score(lay, ref)
            scored.append({"idx": c["idx"], "J": c.get("J"), "S": c.get("S"), "hard": c.get("hard") or 0,
                           "severe": c.get("visual_severe") or 0, "DCO": dco["DCO"], "DF": df.get("DF"),
                           "terms": {k: dco[k] for k in ("X", "Lw_sig", "pair_miss", "axis_excess", "side_miss",
                                                          "rel_miss", "label_wired", "B", "aspect")}})
        if not scored:
            continue
        pick = min(scored, key=lambda r: (r["hard"], r["severe"], r["DCO"], r["S"] if r["S"] is not None else 0))
        jsel = next((r for r in scored if r["idx"] == row.get("selected_idx")), None)
        ora = max(scored, key=lambda r: r["DF"] if r["DF"] is not None else -9)
        t, _ = kendall_tau_b([r["DCO"] for r in scored], [r["DF"] for r in scored])
        rows.append({"cid": cid, "arm": row["arm"], "seed": row["seed"], "n": len(scored),
                     "J_sel_DF": jsel["DF"] if jsel else None, "DCO_sel_DF": pick["DF"], "oracle_DF": ora["DF"],
                     "DCO_sel_J": pick["J"], "J_sel_J": jsel["J"] if jsel else None, "ktau_DCO_DF": t,
                     "DCO_sel_terms": json.dumps(pick["terms"])})
    out = run / f"reselect_{a.tag}.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        f = lambda v: f"{v:.3f}" if isinstance(v, float) else str(v)  # noqa: E731
        print(r["cid"][3:30].ljust(28), r["arm"].ljust(16), str(r["seed"]).rjust(3), "J-sel", f(r["J_sel_DF"]),
              "DCO-sel", f(r["DCO_sel_DF"]), "oracle", f(r["oracle_DF"]), "tau(DCO,DF)", f(r["ktau_DCO_DF"]),
              "J", r["J_sel_J"], "->", r["DCO_sel_J"])
    intents_out = run / f"intents_{a.tag}"
    intents_out.mkdir(exist_ok=True)
    for cid, it in intents.items():
        (intents_out / f"{cid}.json").write_text(it.to_json(), encoding="utf-8")


if __name__ == "__main__":
    main()
