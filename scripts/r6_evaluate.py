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
        calls += len(s.get("model_calls") or [])
        for k in toks:
            toks[k] += (s.get("model_tokens") or {}).get(k, 0) or 0
        wall += s.get("wall_s") or 0
        rec["n_versions" if cell is None else f"n_versions:{cell}"] = s.get("n_versions")
        rec["lvs"] = s.get("lvs")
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
                                 "port_side", "label_f1", "contiguity")})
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
    ap.add_argument("--out", default="")
    ap.add_argument("--versions", action="store_true")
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
    for pd in sorted(p for p in run.iterdir() if p.is_dir() and (bench / p.name).exists()):
        for ad in sorted(x for x in pd.iterdir() if x.is_dir()):
            if not ((ad / "session.json").exists() or (ad / "design.json").exists()):
                continue
            try:
                r = evaluate_job(bench / pd.name, ad, a.versions)
                x = rv.get((pd.name, ad.name))
                if x is not None:
                    r["reverify_ok"] = bool(x.get("ok"))
                    r["reverify_netgen"] = x.get("netgen")
                    r["electrical_ok"] = bool(r.get("electrical_ok")) and bool(x.get("ok"))
            except Exception as e:  # noqa: BLE001
                r = {"pair": pd.name, "arm": ad.name, "eval_error": f"{type(e).__name__}: {str(e)[:300]}"}
            recs.append(r)
            print(json.dumps({k: r.get(k) for k in ("pair", "arm", "electrical_ok", "house_score", "DF", "eval_error")}),
                  flush=True)
    out.write_text("\n".join(json.dumps(r, default=str) for r in recs) + "\n", encoding="utf-8")
    print(f"{len(recs)} records -> {out}")


if __name__ == "__main__":
    main()
