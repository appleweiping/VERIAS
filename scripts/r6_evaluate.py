"""Round 6: evaluate a benchmark run - one record per (pair, arm), from the saved files only.

  python scripts/r6_evaluate.py --run runs/r6_main [--bench data/r6_bench] [--out RUN/eval.jsonl] [--versions]

Per record: electrical (exact name-bound + Netgen MATCH, re-open identical), readability (house metrics of the
delivered drawing: errors, warnings, crossings, bends, labels, size), reference consistency (designer fidelity DF and
its terms vs data/r6_bench/<pair>/reference_annotation.json when present), cost (model calls, tokens, list-price USD,
wall seconds), the plan fidelity, and with --versions the DF of EVERY version (selection analysis: was the best
drawing delivered?). With RUN/reverify.jsonl (scripts/r6_reverify.py) a drawing counts as exact only if it also passes
the re-verification with the final code. Hierarchical designs are scored on the top cell (reference consistency) and on all cells
(electrical, readability summed).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))


def _sessions(arm_dir: Path):
    """[(cell, session dir)] of a job: flat -> [(None, dir)]; hierarchical -> cells children-first."""
    if (arm_dir / "design.json").exists():
        d = json.loads((arm_dir / "design.json").read_text(encoding="utf-8"))
        return [(c, arm_dir / "cells" / c) for c in d.get("cells", [])], d
    return [(None, arm_dir)], None


def evaluate_job(pair_dir: Path, arm_dir: Path, versions: bool = False) -> dict:
    from n2s.engineer.evaluate import layout_from_xsch  # noqa: F401
    from n2s.engineer.evaluate import reference_score
    from n2s.engineer.loader import load_deck as load_item
    sess, design = _sessions(arm_dir)
    rec = {"pair": pair_dir.name, "arm": arm_dir.name, "hierarchical": design is not None}
    meta = {}
    if (pair_dir / "meta.json").exists():
        meta = json.loads((pair_dir / "meta.json").read_text(encoding="utf-8"))
    for k in ("dataset", "category", "complexity", "split", "family_id", "n_devices_flat"):
        rec[k] = meta.get(k)
    ok_all, reo_all, score_sum = True, True, 0.0
    agg = {"errors": 0, "warnings": 0, "crossings": 0, "bends": 0, "labels": 0, "wires": 0}
    cost, calls, toks, wall = 0.0, 0, {"input_tokens": 0, "output_tokens": 0, "cache_read": 0, "cache_write": 0}, 0.0
    top_final = None
    for cell, sd in sess:
        sj = sd / "session.json"
        if not sj.exists():
            ok_all = False
            rec.setdefault("missing", []).append(cell or "session")
            continue
        s = json.loads(sj.read_text(encoding="utf-8"))
        ok_all &= bool(s.get("electrical_ok"))
        sel = s.get("selected")
        vs = {v["idx"]: v for v in s.get("versions", [])}
        if sel is not None:
            vj = json.loads((sd / "steps" / Path(vs[sel]["sch"]).parent.name / "version.json").read_text()) \
                if (sd / "steps").exists() else {}
            reo_all &= bool(((vj.get("lvs_detail") or {}).get("reopen") or {}).get("identical"))
            m = vs[sel].get("metrics", {})
            for k in agg:
                agg[k] += m.get(k, 0) or 0
            score_sum += vs[sel].get("score") or 0
            top_final = sd / "final"
            rec["selected_tag" if cell is None else f"selected_tag:{cell}"] = vs[sel]["tag"]
            rec["fidelity_honoured" if cell is None else f"fidelity_honoured:{cell}"] = \
                (vs[sel].get("fidelity") or {}).get("honoured")
        cost += s.get("model_cost_usd") or 0
        mc = s.get("model_calls") or []
        calls += len(mc)
        cached = [m for m in mc if m.get("cached")]
        rec["model_calls_cached"] = rec.get("model_calls_cached", 0) + len(cached)
        rec["model_cost_live_usd"] = round(rec.get("model_cost_live_usd", 0) +
                                           sum((m.get("cost_usd") or 0) for m in mc if not m.get("cached")), 4)
        # standalone-equivalent wall time: a replayed (cached) call counts with its original latency
        wall_equiv = (s.get("wall_s") or 0) - sum((m.get("wall_s") or 0) for m in cached) + \
            sum((m.get("latency_s") or 0) for m in cached)
        rec["wall_equiv_s"] = round(rec.get("wall_equiv_s", 0) + wall_equiv, 1)
        if s.get("model_failed"):
            rec["model_failed"] = s["model_failed"]
        for k in toks:
            toks[k] += (s.get("model_tokens") or {}).get(k, 0) or 0
        wall += s.get("wall_s") or 0
        rec["n_versions" if cell is None else f"n_versions:{cell}"] = s.get("n_versions")
        rec["lvs"] = s.get("lvs")
    if rec.get("model_failed"):           # a model arm whose model call failed delivered no model drawing
        ok_all = False
    rec.update(electrical_ok=ok_all, reopen_identical=reo_all, house_score=round(score_sum, 3), **agg,
               model_cost_usd=round(cost, 4), model_calls=calls, **{f"tok_{k}": v for k, v in toks.items()},
               wall_s=round(wall, 1))
    ann = pair_dir / "reference_annotation.json"
    deck = pair_dir / "input.sp"
    if ann.exists() and top_final is not None:
        c = load_item(deck)["circuit"]
        cell = sess[-1][0]
        sch = next(top_final.glob("*.sch"), None) if cell is None else top_final / f"{cell}.sch"
        try:
            flat = None
            if design is not None:
                from n2s.design_hierarchy import parse_design
                D = parse_design(deck.read_text(encoding="utf-8"), cell)
                flat, c = c, D.view(()).circuit
            r = reference_score(sch, c, ann, netlist=deck, flat=flat)
            rec.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                        if k in ("DF", "DF_pos", "tau_x_inv", "tau_y", "ari_row", "ari_col", "pair_recall",
                                 "port_side", "label_f1", "group_contiguity", "n_ref", "n_common", "coverage")})
            if versions and design is None:
                s = json.loads((sess[0][1] / "session.json").read_text(encoding="utf-8"))
                dfs = {}
                for v in s.get("versions", []):
                    p = Path(v["sch"])
                    if v.get("electrical_ok") and p.exists():
                        dfs[v["idx"]] = round(reference_score(p, c, ann, netlist=deck).get("DF") or 0, 4)
                rec["version_DF"] = dfs
                if dfs:
                    rec["oracle_DF"] = max(dfs.values())
                    rec["first_DF"] = dfs[min(dfs)]
        except Exception as e:  # noqa: BLE001 - recorded
            rec["df_error"] = f"{type(e).__name__}: {str(e)[:200]}"
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--bench", default=str(ROOT / "data" / "r6_bench"))
    ap.add_argument("--subset", default="", help="round 6: ablation subset file (pairs the subset arms ran on)")
    ap.add_argument("--out", default="")
    ap.add_argument("--versions", action="store_true")
    ap.add_argument("--split", default="", help="only pairs of this split (default: every pair of the manifest "
                                                "that has a directory in the run)")
    a = ap.parse_args()
    run, bench = Path(a.run), Path(a.bench)
    out = Path(a.out) if a.out else run / "eval.jsonl"
    recs = []
    rv = {}                                    # scripts/r6_reverify.py: final-code verdict of every delivered drawing
    if (run / "reverify.jsonl").exists():
        for ln in (run / "reverify.jsonl").read_text(encoding="utf-8").splitlines():
            if ln.strip():
                x = json.loads(ln)
                rv[(x["pair"], x["arm"])] = x
    man = {p["pair_id"]: p for p in json.loads((bench / "manifest.json").read_text())["pairs"]}
    arms = sorted({ad.name for pd in run.iterdir() if pd.is_dir() for ad in pd.iterdir() if ad.is_dir()})

    def meta_of(pair):
        m = man.get(pair, {})
        return {k: m.get(k) for k in ("dataset", "category", "complexity", "split", "family_id", "n_devices_flat")}
    # ablation arms run on the stratified subset only: their denominator is that subset, not the whole split
    # round 6 ran some ablations on a subset of the test split only (--subset refine-logs/round6/ablation_subset.txt);
    # round 6b runs every arm on every pair, so without --subset a missing job is always a failure (round-6b review)
    sub_file = Path(a.subset) if a.subset else None
    subset = set(sub_file.read_text().strip().split(",")) if sub_file is not None and sub_file.exists() else None
    SUBSET_ARMS = {"plan_loop_noimg", "plan_loop_norules", "plan_loop_nobrief", "plan_loop_tcl", "direct"}
    splits = {man[p.name].get("split") for p in run.iterdir() if p.is_dir() and p.name in man}
    for pid in sorted(p for p in man if man[p].get("split") in splits):
        if a.split and man[pid].get("split") != a.split:
            continue
        for arm in arms:
            ad = run / pid / arm
            if not ((ad / "session.json").exists() or (ad / "design.json").exists()):
                if subset is not None and arm in SUBSET_ARMS and pid not in subset:
                    continue
                # a job that never finished (crash, timeout, not run) stays in every denominator as a failure
                recs.append({"pair": pid, "arm": arm, **meta_of(pid), "missing": True, "electrical_ok": False})
                continue
            try:
                r = evaluate_job(bench / pid, ad, a.versions)
                x = rv.get((pid, arm))
                if x is not None:
                    from n2s.xs.editor import sha256_file
                    fin = ad / "final"
                    top = (json.loads((ad / "design.json").read_text()).get("top") + ".sch") \
                        if (ad / "design.json").exists() else next((f.name for f in fin.glob("*.sch")), "")
                    same = bool(top) and (fin / top).exists() and x.get("sch_sha256") == sha256_file(fin / top)
                    r["reverify_ok"] = bool(x.get("ok")) and same
                    r["reverify_netgen"] = x.get("netgen")
                    r["electrical_ok"] = bool(r.get("electrical_ok")) and r["reverify_ok"]
                elif rv:                       # re-verification ran but has no verdict for this delivered file
                    r["reverify_ok"] = False
                    r["electrical_ok"] = False
            except Exception as e:  # noqa: BLE001
                r = {"pair": pid, "arm": arm, **meta_of(pid), "eval_error": f"{type(e).__name__}: {str(e)[:300]}",
                     "electrical_ok": False}
            recs.append(r)
            print(json.dumps({k: r.get(k) for k in ("pair", "arm", "electrical_ok", "house_score", "DF", "eval_error")}),
                  flush=True)
    out.write_text("\n".join(json.dumps(r, default=str) for r in recs) + "\n", encoding="utf-8")
    print(f"{len(recs)} records -> {out}")


if __name__ == "__main__":
    main()
