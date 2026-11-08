"""Round 6b: per-pair metrics of a run, with the house review RE-RUN by the current checker on the delivered files
(so a baseline and a new stage are always compared under one checker version).

  python scripts/r6b_metrics.py --run runs/r6_dev_final --arms rules,plan_loop [--split dev] --out results/r6b/X.jsonl

Per (pair, arm): electrical (the job's verdict), DF and its terms (scripts/r6_evaluate.evaluate_job), and house
metrics of the delivered drawing(s) re-scored now: errors, warnings, by rule, R7 by kind, crossings, bends, labels,
area per device, fill, port-edge misses, all-label fallbacks (rung >= 100). Hierarchical designs sum over cells.
A summary by arm x (category | complexity) is printed and written next to the output (.summary.json).
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

# 'labels' = the net labels the house score charges; the free labels of bulk-only nets are 'bulk_labels' (checker v3
# after the round-6b review; a baseline jsonl written before that counted both as 'labels': rescore it)
HOUSE = ("errors", "warnings", "crossings", "bends", "labels", "bulk_labels", "wires")


def rescore_job(pair_dir: Path, arm_dir: Path, deck: Path) -> dict:
    from r6_evaluate import _sessions
    from n2s.engineer.checks import CHECKER_VERSION, review
    from n2s.engineer.loader import load_deck
    from n2s.engineer.plan import validate
    sess, design = _sessions(arm_dir)
    views = {}
    if design is not None:
        from n2s.engineer.design import cell_views
        views = {cell: v for cell, _top, v in cell_views(deck)}
    flat_c = None
    out = {k: 0 for k in HOUSE}
    by_rule, kinds = Counter(), Counter()
    edge, fallback, area, ndev, cells_ok = [], 0, 0.0, 0, 0
    for cell, sd in sess:
        sj = sd / "session.json"
        if not sj.exists():
            continue
        s = json.loads(sj.read_text(encoding="utf-8"))
        sel = s.get("selected")
        if sel is None:
            continue
        v = {x["idx"]: x for x in s.get("versions", [])}[sel]
        vd = sd / "steps" / Path(v["sch"]).parent.name
        sch = vd / Path(v["sch"]).name
        if cell is None:
            flat_c = flat_c or load_deck(deck)["circuit"]
            c = flat_c
        else:
            c = views.get(cell)
            if c is None:
                continue
        facts = json.loads((sd / "facts.json").read_text(encoding="utf-8"))
        plan = None
        if (vd / "plan.json").exists():
            plan = validate(json.loads((vd / "plan.json").read_text(encoding="utf-8")), c,
                            rails=facts.get("supply", []) + facts.get("ground", []), source="saved")
        # how the engine drew it: the version's own record (round 6b), else its engine.json, else up its parents
        ei = dict(v.get("engine_info") or {})
        if "rung" not in ei:
            vs_ = {x["idx"]: x for x in s.get("versions", [])}
            cur = v
            while cur is not None and "rung" not in ei:
                ej = sd / "steps" / Path(cur["sch"]).parent.name / "engine.json"
                if ej.exists():
                    ei["rung"] = json.loads(ej.read_text(encoding="utf-8")).get("rung")
                cur = vs_.get(cur.get("parent")) if cur.get("parent") is not None else None
        rung = ei.get("rung")
        rev = review(sch, c, facts, plan, ei)
        # the same drawing against one pair set for every arm (recognizer hints only): plan-based arms are otherwise
        # checked against their own declared pairs, direct / ELK / rules drawings against the hints (round-6b review)
        common = review(sch, c, facts, None, ei)["metrics"]
        out["warnings_common"] = out.get("warnings_common", 0) + common["warnings"]
        m = rev["metrics"]
        for k in HOUSE:
            out[k] += m.get(k, 0) or 0
        by_rule.update({k: x for k, x in m["by_rule"].items() if x})
        kinds.update(m.get("r7_kinds") or {})
        edge += [f"{cell + ':' if cell else ''}{n}" for n in m.get("port_edge_miss", [])]
        fallback += int(bool(ei.get("fallback")) if "fallback" in ei else (isinstance(rung, (int, float)) and rung >= 100))
        area += (m.get("area_per_device") or 0) * max(1, m.get("n_devices") or 0)
        ndev += m.get("n_devices") or 0
        cells_ok += 1
    cv = sorted({json.loads((sd / "session.json").read_text(encoding="utf-8")).get("code_version")
                 for _c, sd in sess if (sd / "session.json").exists()} - {None, "?"})
    out["code_version"] = ",".join(cv)
    out.update(by_rule=dict(sorted(by_rule.items())), r7_kinds=dict(sorted(kinds.items())), port_edge_miss=edge,
               n_port_edge_miss=len(edge), fallback_cells=fallback, area_per_device=round(area / max(1, ndev)),
               checker=CHECKER_VERSION, rescored_cells=cells_ok)
    return out


def summarize(recs: list) -> dict:
    out = {}
    by = defaultdict(list)
    for r in recs:
        for g in ("all", f"cat:{r.get('category')}", f"cx:{r.get('complexity')}"):
            by[(r["arm"], g)].append(r)
    for (arm, g), rs in sorted(by.items()):
        ex = [r for r in rs if r.get("electrical_ok")]
        dfs = [r["DF"] for r in ex if r.get("DF") is not None]
        row = {"n": len(rs), "exact": len(ex), "DF": round(st.mean(dfs), 4) if dfs else None}
        for k in ("warnings", "warnings_common", "errors", "crossings", "bends", "labels", "bulk_labels",
                  "n_port_edge_miss", "fallback_cells"):
            row[k] = round(st.mean(r.get(k, 0) or 0 for r in ex), 3) if ex else None
        row["R7"] = round(st.mean((r.get("by_rule") or {}).get("R7", 0) for r in ex), 3) if ex else None
        row["R3"] = round(st.mean((r.get("by_rule") or {}).get("R3", 0) for r in ex), 3) if ex else None
        row["area_per_device_median"] = st.median([r["area_per_device"] for r in ex]) if ex else None
        out.setdefault(arm, {})[g] = row
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--bench", default=str(ROOT / "data" / "r6_bench"))
    ap.add_argument("--ids", default="")
    ap.add_argument("--no-df", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from r6_evaluate import evaluate_job
    run, bench = Path(a.run), Path(a.bench)
    rv = {}                                     # SHA-bound re-verification (scripts/r6_reverify.py), when present
    if (run / "reverify.jsonl").exists():
        for ln in (run / "reverify.jsonl").read_text(encoding="utf-8").splitlines():
            if ln.strip():
                x = json.loads(ln)
                rv[(x["pair"], x["arm"])] = x
    man = json.loads((bench / "manifest.json").read_text(encoding="utf-8"))
    pairs = man["pairs"] if isinstance(man, dict) else man
    want = set(a.ids.split(",")) if a.ids else None
    recs = []
    for p in pairs:
        pid = p["pair_id"]
        if (want is not None and pid not in want) or (want is None and a.split != "all" and p.get("split") != a.split):
            continue
        for arm in a.arms.split(","):
            ad = run / pid / arm
            rec = {"pair": pid, "arm": arm, "category": p.get("category"), "complexity": p.get("complexity"),
                   "dataset": p.get("dataset"), "n_devices_flat": p.get("n_devices_flat")}
            if not ((ad / "session.json").exists() or (ad / "design.json").exists()):
                rec.update(electrical_ok=False, missing=True)
                recs.append(rec)
                continue
            try:
                ev = {} if a.no_df else evaluate_job(bench / pid, ad)
                rec.update({k: ev.get(k) for k in ("electrical_ok", "reopen_identical", "DF", "DF_pos", "tau_x_inv",
                                                   "tau_y", "ari_row", "ari_col", "pair_recall", "port_side",
                                                   "label_f1", "group_contiguity", "model_cost_usd", "model_calls",
                                                   "wall_equiv_s", "selected_tag", "df_error")})
                if a.no_df:
                    s = json.loads(((ad / "session.json") if (ad / "session.json").exists()
                                    else (ad / "design.json")).read_text(encoding="utf-8"))
                    rec["electrical_ok"] = bool(s.get("electrical_ok"))
                rec.update(rescore_job(bench / pid, ad, bench / pid / "input.sp"))
                x = rv.get((pid, arm))
                if x is not None:                       # exact = the job's verdict AND the re-verification
                    rec["reverify_ok"] = bool(x.get("ok"))
                    rec["electrical_ok"] = bool(rec.get("electrical_ok")) and rec["reverify_ok"]
            except Exception as e:  # noqa: BLE001 - recorded
                rec.update(electrical_ok=False, error=f"{type(e).__name__}: {str(e)[:300]}")
            recs.append(rec)
            print(json.dumps({k: rec.get(k) for k in ("pair", "arm", "electrical_ok", "DF", "warnings", "crossings",
                                                      "error")}), flush=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(r, default=str) for r in recs) + "\n", encoding="utf-8")
    versions = sorted({r.get("code_version") for r in recs if r.get("code_version")})
    if len(versions) > 1:
        print(f"WARNING: the run mixes code versions: {versions}", flush=True)
    summ = summarize(recs)
    out.with_suffix(".summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    for arm, gs in summ.items():
        print(arm, json.dumps(gs.get("all")))


if __name__ == "__main__":
    main()
