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


DEFAULT_ARM = "rules+r5+r7"


def generate_pair(meta, output, target=24, max_seconds=900, seed=0, tree_heuristic="bbox",
                  selection_profile="review_wired", arm=DEFAULT_ARM, max_attempts=256,
                  infer_undeclared_terminal_stage=False, single_ended_gain_stage=False,
                  preserve_complete_gain_stage=False, compensation_bridge=False,
                  compensation_row_mode="legacy_median", direction_frame="legacy_anticipated",
                  execution_config=None, reference_layout_mode="legacy"):
    from n2s.align_inputs import load_prepared, registry_for
    from n2s.config import profile
    from n2s.drawio import read_drawio
    from n2s.junctions import write_presentation
    from n2s.pipeline import evaluate
    from n2s.reverify import reverify
    from probe.m3.designer_search import run_designer_method, selection_policy
    from probe.m3.unique_search import UniqueBudget
    from r4_run_designer import build_arm, persist_selection, tag_of, write_reference_failure
    from n2s.layout_contracts import NoReferenceAdmissibleCandidate
    from r4_export_deliverables import read_selected
    import cairosvg
    from PIL import Image

    started = time.monotonic()
    out = Path(output) / meta["id"]
    out.mkdir(parents=True, exist_ok=True)
    record = {
        "id": meta["id"], "source_preparation": meta,
        "required_profile": "saved_structure_and_native_fidelity",
        "pipeline_status": "blocked",
        "generation": {"status": "blocked", "selection_profile": selection_profile, "arm": arm},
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
        source_binding = None
        if reference_layout_mode != "legacy":
            from n2s.layout_contracts import bind_reference_source
            source_binding = bind_reference_source(c, Path(meta["normalized_path"]).read_text(),
                                                    json.dumps(meta, sort_keys=True))
        item = {"id": meta["id"], "source": "ALIGN-public", "caption": None, "circuit": c}
        if arm.split("+", 1)[0] != "rules":
            raise ValueError("The strict review runner requires a rules-based arm")
        if "jsel" in arm.split("+")[1:] and selection_profile != "j":
            raise ValueError("arm jsel conflicts with the explicit selection profile")
        builder_options = {key:value for key,value,default in (
            ("infer_undeclared_terminal_stage",infer_undeclared_terminal_stage,False),
            ("single_ended_gain_stage",single_ended_gain_stage,False),
            ("preserve_complete_gain_stage",preserve_complete_gain_stage,False),
            ("compensation_bridge",compensation_bridge,False),
            ("compensation_row_mode",compensation_row_mode,"legacy_median"),
            ("direction_frame",direction_frame,"legacy_anticipated"),
            ("execution_config",execution_config,None),
            ("reference_layout_mode",reference_layout_mode,"legacy"),
            ("source_binding",source_binding,None)) if value != default}
        ctx, cfg, intent, options = build_arm(item, arm, seed, **builder_options)
        cfg = replace(cfg, tree_heuristic=tree_heuristic)
        options["selection"] = selection_profile
        budget = UniqueBudget(target=target, max_attempts=max_attempts, max_seconds=max_seconds)
        row = run_designer_method(ctx, cfg, intent, budget=budget, tag=tag_of(arm), **options)
        row, candidates = persist_selection(row, out)
        row.update(cid=meta["id"], arm=arm, seed=seed, intent=json.loads(intent.to_json()))
        if compensation_row_mode != "legacy_median":
            row["compensation_row_mode"] = compensation_row_mode
        _dump(out / "search.json", row)
        _dump(out / "row.json", row)
        selected = out / "selected.drawio"
        record["artifacts"].update(selected_drawio=str(selected), search=str(out / "search.json"),
                                   normalized_drawio=str(out / "selected_normalized.drawio"),
                                   candidates=str(out / "candidates.json"))
        record["generation"] = {
            "status": "completed", "method": "rules", "arm": arm, "seed": seed,
            "tree_heuristic": tree_heuristic,
            "selection_profile": selection_profile, "selection_policy": selection_policy(selection_profile),
            "requested_budget": {"target": target, "max_attempts": budget.max_attempts, "max_seconds": max_seconds},
            "search_wall_seconds": row.get("wall"),
            "candidate_metrics_scope": "historical pretransform selected candidate",
            "final_artifact_metrics": row.get("final_artifact_metrics"),
            "final_artifact_metrics_scope": row.get("final_artifact_metrics_scope"),
            "selected_artifact": row["selected_artifact"],
            "body_tie_final": row.get("body_tie_final"),
            "target": target, "n_unique": row.get("n_unique"),
            "budget_status": row.get("budget_status"), "selected_idx": row.get("selected_idx"),
            "direction_mirrored": row.get("dir_mirrored"), "direction_ok": row.get("dir_ok"),
            "realization": {key: row.get(key) for key in (
                "requested_label_nets", "realization_label_nets", "singleton_named_nets",
                "readback_emitted_label_counts", "realization_attempts",
                "selected_realization_attempt", "fallback_kind")},
        }
        if direction_frame == "resolved_actual":
            record["generation"].update({key: row.get(key) for key in (
                "direction_frame", "execution_config", "selection_metrics", "selection_DCO", "DCO_frame",
                "DCO_artifact_sha256", "final_artifact_DCO", "final_artifact_DCO_frame",
                "final_artifact_sha256", "direction_resolution")})
            record["generation"]["candidate_metrics_scope"] = "raw candidate; separate accepted selection metrics"
        # A binding failure remains a failure even if native connectivity passes;
        # continue the saved-file/native diagnostics so the case retains its evidence.
        try:
            _, selected_provenance = read_selected(out, row, c)
            record["selected_provenance"] = selected_provenance
            record["selection_binding"] = {"status": "passed"}
        except (ValueError, OSError) as exc:
            record["selection_binding"] = {"status": "failed", "error": f"{type(exc).__name__}: {exc}"}
        # Read the actual saved bytes before accepting or transforming the file.
        saved = read_drawio(selected.read_text(encoding="utf-8"), meta["id"], scene=True)
        from n2s.layout_contracts import required, derive_reference_contract, observation_passes, validate_reference_context
        from n2s.saved_layout_observer import observe_saved_reference
        if getattr(ctx, "reference_contract", None) is not None:
            from n2s.intent import Intent
            validate_reference_context(ctx, intent)
            from n2s.layout_contracts import bind_reference_source
            fresh_source = bind_reference_source(c, Path(meta["normalized_path"]).read_text(),
                                                 json.dumps(meta, sort_keys=True))
            if fresh_source != source_binding:
                raise ValueError("reference source bytes changed during search")
            rebuilt = derive_reference_contract(ctx, Intent(**json.loads(ctx.reference_contract.original_intent)),
                                                source_binding, reference_layout_mode,
                                                convention_origins=ctx.reference_contract.convention_origins)
            if rebuilt != ctx.reference_contract:
                raise ValueError("reference contract changed at delivery")
            record["reference_layout_selected"] = observe_saved_reference(rebuilt, selected.read_text())
        ev = evaluate(c, saved, via_drawio=False, cfg=profile("r3"))
        if compensation_row_mode == "gain_drain_side" and row.get("compensation_bridge", {}).get("applied"):
            from probe.m3.place import compensation_drain_side_actual
            record["compensation_drain_side_actual"] = compensation_drain_side_actual(saved, row["compensation_bridge"])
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
        if getattr(ctx, "reference_contract", None) is not None:
            record["reference_layout_final"] = observe_saved_reference(rebuilt, delivered.read_text())
        if compensation_row_mode == "gain_drain_side" and row.get("compensation_bridge", {}).get("applied"):
            record["compensation_drain_side_actual_final"] = compensation_drain_side_actual(
                read_drawio(delivered.read_text(encoding="utf-8"), scene=True), row["compensation_bridge"])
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
        if direction_frame == "resolved_actual":
            record["presentation"]["score_scope"] = (
                "annotation derivative; parent selection/final scores were not recomputed for these bytes")
        reference_ok = (not required(ctx) or (
            observation_passes(rebuilt, selected.read_text(), record.get("reference_layout_selected")) and
            observation_passes(rebuilt, delivered.read_text(), record.get("reference_layout_final"))))
        record["generation"]["status"] = "passed" if (reference_ok and record["presentation"]["status"] == "passed"
            and record["selection_binding"]["status"] == "passed") else "failed"
        from verify_align_ngspice import required_structural_checks_passed, verify_saved_drawing
        native = verify_saved_drawing(
            c, delivered,
            source_deck=Path(meta["normalized_path"]).read_text(encoding="utf-8"),
            top=meta.get("top") or c.name, out_dir=out / "native",
            registry=registry_for(meta),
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
    except NoReferenceAdmissibleCandidate as exc:
        write_reference_failure(exc, out)
        record["pipeline_status"] = "failed"
        record["generation"].update(status="failed", error=str(exc),
                                    stop_reason=exc.evidence["stop_reason"],
                                    n_attempts=exc.evidence["n_attempts"],
                                    n_routed_requests=exc.evidence["n_routed_requests"],
                                    n_unique=exc.evidence["n_unique"])
        record["artifacts"].update(attempts=str(out / "attempts.json"),
                                  generation_failure=str(out / "generation_failure.json"))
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
    ap.add_argument("--max-attempts", type=int, default=256)
    ap.add_argument("--arm", default=DEFAULT_ARM, help="shared production arm; rules replays the legacy conventions")
    ap.add_argument("--max-seconds", type=float, default=900)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tree-heuristic", choices=("bbox", "tree_l1"), default="bbox",
                    help="explicit routing profile; default retains historical bounding-box heuristic")
    ap.add_argument("--selection-profile", choices=("review_wired", "designer", "j"), default="review_wired",
                    help="review_wired prefers known normal realizations after verification and hard/severe defects")
    ap.add_argument("--infer-undeclared-terminal-stage", action="store_true",
                    help="opt-in layout-only inference for a terminal stage after a mirror-fed latch")
    ap.add_argument("--single-ended-gain-stage", action="store_true",
                    help="opt-in placement of a source-defined compensated common-source output stage")
    ap.add_argument("--preserve-complete-gain-stage", action="store_true",
                    help="protect a fully proved existing raw output stage; requires --single-ended-gain-stage")
    ap.add_argument("--compensation-bridge", action="store_true",
                    help="place a source-proved compensation chain horizontally between separated stages")
    ap.add_argument("--compensation-row-mode", choices=("legacy_median", "gain_drain_side"),
                    default="legacy_median", help="explicit R3 bridge row rule; requires --compensation-bridge")
    ap.add_argument("--direction-frame", choices=("legacy_anticipated", "resolved_actual"),
                    default="legacy_anticipated")
    ap.add_argument("--execution-profile", choices=("r2", "r3"), default=None,
                    help="explicit execution context required by resolved_actual")
    ap.add_argument("--reference-layout-mode", choices=("legacy", "external_core_left"), default="legacy")
    args = ap.parse_args()
    if args.direction_frame == "resolved_actual" and args.execution_profile != "r3":
        ap.error("resolved_actual requires explicit --execution-profile r3")
    from n2s.config import profile
    execution_config = profile(args.execution_profile) if args.execution_profile is not None else None
    if args.workers < 1 or args.target < 1 or args.max_attempts < 1 or args.max_seconds <= 0:
        ap.error("workers, target, max-attempts and max-seconds must be positive")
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
                             args.tree_heuristic, args.selection_profile, args.arm, args.max_attempts,
                             args.infer_undeclared_terminal_stage, args.single_ended_gain_stage,
                             args.preserve_complete_gain_stage, args.compensation_bridge,
                             args.compensation_row_mode, args.direction_frame, execution_config, args.reference_layout_mode): p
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
                "selection_profile": args.selection_profile, "arm": args.arm,
                "requested_budget": {"target": args.target, "max_attempts": args.max_attempts,
                                     "max_seconds": args.max_seconds},
                "required_profile": "saved_structure_and_native_fidelity; simulation and official layout remain separate",
            })
    if len(records) != len(selected):
        return 1
    return 0 if all(r["pipeline_status"] == "passed" for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
