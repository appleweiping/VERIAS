"""Generate the audited ALIGN review inputs with the existing designer-search engine.

Every requested pair retains its own status. A blocked source is not a passing
generation, and official-image correspondence is never inferred from a certificate.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))


def _dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, default=str) + "\n", encoding="utf-8")


def generate_pair(meta, output, target=24, max_seconds=900, seed=0, tree_heuristic="bbox",
                  selection_profile="review_wired"):
    from n2s.align_inputs import align_registry, load_prepared
    from n2s.config import profile
    from n2s.drawio import read_drawio, to_drawio
    from n2s.intent import rule_intent
    from n2s.junctions import write_presentation
    from n2s.pipeline import evaluate
    from n2s.reverify import reverify
    from n2s.search import arrangement_context
    from probe.m3.designer_search import run_designer_method, selection_policy
    from probe.m3.unique_search import UniqueBudget
    import cairosvg
    from PIL import Image

    started = time.monotonic()
    out = Path(output) / meta["id"]
    out.mkdir(parents=True, exist_ok=True)
    record = {
        "id": meta["id"], "source_preparation": meta,
        "required_profile": "saved_structure_and_native_fidelity",
        "pipeline_status": "blocked",
        "generation": {"status": "blocked", "selection_profile": selection_profile},
        "saved_structure": {"status": "not_run"},
        "presentation": {"status": "not_run"},
        "official_reference": {"status": meta.get("official_match_status", "unreviewed"),
                               "notes": meta.get("official_match_notes", [])},
        "native_extraction": {"status": "not_run"},
        "simulation": {"status": "not_run"},
        "artifacts": {},
    }
    if meta["input_status"] != "parsed":
        record["generation"]["reason"] = meta.get("blocked_reason", "input is not parsed")
        _dump(out / "record.json", record)
        return record
    try:
        c = load_prepared(meta)
        item = {"id": meta["id"], "source": "ALIGN-public", "caption": None, "circuit": c}
        ctx = arrangement_context(item, seed_block=seed)
        cfg = replace(ctx.cfg, label_port="keep", port_bar=True, tree_heuristic=tree_heuristic)
        budget = UniqueBudget(target=target, max_attempts=256, max_seconds=max_seconds)
        row = run_designer_method(ctx, cfg, rule_intent(ctx), budget=budget, tag="rules", selection=selection_profile)
        final = row.pop("_sch")
        pool = row.pop("_pool")
        for cand in pool.cands:
            (out / f"cand_{cand.idx:03d}.drawio").write_text(to_drawio(cand.ev.sch), encoding="utf-8")
        row = {k: v for k, v in row.items() if not k.startswith("_")}
        _dump(out / "search.json", row)
        selected = out / "selected.drawio"
        selected.write_text(to_drawio(final), encoding="utf-8")
        record["artifacts"]["selected_drawio"] = str(selected)
        record["artifacts"]["search"] = str(out / "search.json")
        record["generation"] = {
            "status": "completed", "method": "rules", "seed": seed,
            "tree_heuristic": tree_heuristic,
            "selection_profile": selection_profile, "selection_policy": selection_policy(selection_profile),
            "requested_budget": {"target": target, "max_attempts": budget.max_attempts, "max_seconds": max_seconds},
            "search_wall_seconds": row.get("wall"),
            "target": target, "n_unique": row.get("n_unique"),
            "budget_status": row.get("budget_status"), "selected_idx": row.get("selected_idx"),
            "direction_mirrored": row.get("dir_mirrored"), "direction_ok": row.get("dir_ok"),
            "realization": {key: row.get(key) for key in (
                "requested_label_nets", "realization_label_nets", "singleton_named_nets",
                "readback_emitted_label_counts", "realization_attempts",
                "selected_realization_attempt", "fallback_kind")},
        }
        # Read the actual saved bytes before accepting or transforming the file.
        saved = read_drawio(selected.read_text(encoding="utf-8"), meta["id"], scene=True)
        ev = evaluate(c, saved, via_drawio=False, cfg=profile("r3"))
        rv = reverify(str(selected), source=c)
        record["saved_structure"] = {
            "status": "passed" if ev["verified"] and rv.verified else "failed",
            "certificate": bool(ev["verified"]), "reverified": rv.verified,
            "visible_full": bool(ev["visible_full"]),
            "issues": [{"code": i.code, "detail": i.detail} for i in rv.issues],
        }
        if record["saved_structure"]["status"] != "passed":
            raise ValueError("selected saved drawing failed its structural contract")
        delivered = out / "schematic.drawio"
        rep = write_presentation(c, saved, delivered)
        drv = reverify(str(delivered), source=c)
        png = delivered.with_suffix(".png")
        cairosvg.svg2png(url=str(delivered.with_suffix(".svg")), write_to=str(png),
                        output_width=2200, background_color="white")
        with Image.open(png) as image:
            image.load()
            size = list(image.size)
        record["artifacts"].update(drawio=str(delivered), svg=str(delivered.with_suffix(".svg")), png=str(png))
        record["presentation"] = {
            "status": "passed" if rep["presentation_ok"] and drv.verified else "failed",
            "reverified": drv.verified, "visible_full": bool(rep["after"]["visible_full"]),
            "node_names": rep.get("node_names"), "png_size": size,
        }
        record["generation"]["status"] = "passed" if record["presentation"]["status"] == "passed" else "failed"
        from verify_align_ngspice import required_structural_checks_passed, verify_saved_drawing
        native = verify_saved_drawing(
            c, delivered,
            source_deck=Path(meta["normalized_path"]).read_text(encoding="utf-8"),
            top=meta.get("top") or c.name, out_dir=out / "native",
            registry=align_registry if meta.get("requires_registry") else None,
        )
        record["native_extraction"] = {
            key: native.get(key, {"status": "not_run"})
            for key in ("native", "legacy_graph", "structure", "name_bound", "ports", "pin_fidelity",
                        "inferred_native_boundary")
        }
        record["simulation"] = native["simulation"]
        record["artifacts"]["native_report"] = str(out / "native/report.json")
        native_ok = required_structural_checks_passed(native)
        record["pipeline_status"] = "passed" if (
            record["generation"]["status"] == "passed" and native_ok
            and record["presentation"]["visible_full"]
        ) else "failed"
    except Exception as exc:
        record["pipeline_status"] = "failed"
        record["generation"].update(status="failed", error=f"{type(exc).__name__}: {exc}")
        (out / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
    record["wall_seconds"] = round(time.monotonic() - started, 3)
    _dump(out / "record.json", record)
    return record


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inputs", type=Path, required=True, help="prepare_align_review manifest.json")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ids", default="", help="comma-separated pair IDs; default all")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--target", type=int, default=24)
    ap.add_argument("--max-seconds", type=float, default=900)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tree-heuristic", choices=("bbox", "tree_l1"), default="bbox",
                    help="explicit routing profile; default retains historical bounding-box heuristic")
    ap.add_argument("--selection-profile", choices=("review_wired", "designer", "j"), default="review_wired",
                    help="review_wired prefers known normal realizations after verification and hard/severe defects")
    args = ap.parse_args()
    if args.workers < 1 or args.target < 1 or args.max_seconds <= 0:
        ap.error("workers, target and max-seconds must be positive")
    manifest = json.loads(args.inputs.read_text(encoding="utf-8"))
    pairs = manifest["pairs"]
    ids = [p["id"] for p in pairs]
    if len(ids) != len(set(ids)):
        ap.error("input manifest contains duplicate pair IDs")
    requested = set(args.ids.split(",")) if args.ids else set(ids)
    if requested - set(ids):
        ap.error(f"unknown IDs: {sorted(requested - set(ids))}")
    selected = [p for p in pairs if p["id"] in requested]
    args.out.mkdir(parents=True, exist_ok=True)
    records = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futures = {ex.submit(generate_pair, p, str(args.out), args.target, args.max_seconds, args.seed,
                             args.tree_heuristic, args.selection_profile): p
                   for p in selected}
        for future in as_completed(futures):
            meta = futures[future]
            try:
                rec = future.result()
            except Exception as exc:
                rec = {"id": meta["id"], "source_preparation": meta,
                       "pipeline_status": "failed",
                       "generation": {"status": "failed", "error": f"worker: {exc}"}}
            records.append(rec)
            print(json.dumps({"id": rec["id"], **rec["generation"],
                              "pipeline_status": rec["pipeline_status"],
                              "wall_seconds": rec.get("wall_seconds")}), flush=True)
            ordered = sorted(records, key=lambda r: ids.index(r["id"]))
            summary = {s: sum(r["pipeline_status"] == s for r in ordered)
                       for s in ("passed", "failed", "blocked")}
            _dump(args.out / "RUN_MANIFEST.json", {
                "source_manifest": str(args.inputs.resolve()), "requested_ids": [p["id"] for p in selected],
                "completed": len(ordered), "summary": summary, "pairs": ordered,
                "selection_profile": args.selection_profile,
                "required_profile": "saved_structure_and_native_fidelity; simulation and official layout remain separate",
            })
    if len(records) != len(selected):
        return 1
    return 0 if all(r["pipeline_status"] == "passed" for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
