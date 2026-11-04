"""Recheck saved artifacts under the current native contract and merge repair runs.

Searches are not repeated here. Original and repaired runs remain intact, and
every chosen saved drawing is independently read and natively extracted again.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))


def main():
    from n2s.align_inputs import align_registry, load_prepared
    from n2s.config import profile
    from n2s.drawio import read_drawio
    from n2s.pipeline import evaluate
    from n2s.reverify import reverify
    from n2s.render import to_svg
    from verify_align_ngspice import required_structural_checks_passed, verify_saved_drawing
    import cairosvg
    from PIL import Image

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inputs", type=Path, required=True)
    ap.add_argument("--runs", type=Path, nargs="+", required=True,
                    help="RUN_MANIFEST files, original first and repairs afterwards")
    ap.add_argument("--out", type=Path, required=True, help="new evidence directory")
    ap.add_argument("--pair-check", type=Path, default=ROOT / "data/align_pairs/pair_check.json")
    args = ap.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        ap.error("out must be a fresh directory, preserving prior evidence")
    args.out.mkdir(parents=True, exist_ok=True)
    prepared = json.loads(args.inputs.read_text(encoding="utf-8"))
    metas = {r["id"]: r for r in prepared["pairs"]}
    audits = {r["id"]: r for r in json.loads(args.pair_check.read_text(encoding="utf-8"))["pairs"]}
    chosen = {}
    for run_path in args.runs:
        run = json.loads(run_path.read_text(encoding="utf-8"))
        if run.get("completed") != len(run["requested_ids"]):
            ap.error(f"run is not complete: {run_path}")
        for row in run["pairs"]:
            if row["id"] not in metas:
                ap.error(f"unknown pair in run: {row['id']}")
            chosen[row["id"]] = (row, run_path)
    if set(chosen) != set(metas) or set(audits) != set(metas):
        ap.error("all original pair IDs need run and visual-review records")
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    records = []
    for meta in prepared["pairs"]:
        pid = meta["id"]
        old, run_path = chosen[pid]
        record = copy.deepcopy(old)
        previous = old["source_preparation"]
        for field in ("source_sha256", "top", "scope", "input_status", "n_devices", "ports"):
            if previous.get(field) != meta.get(field):
                raise ValueError(f"{pid}: input identity/scope changed at {field}; rerun required")
        record["source_preparation"] = meta
        audit = audits[pid]
        record["official_reference"] = {
            "status": audit["status"], "scope": audit["reference_scope"],
            "full_pin_verified": audit.get("full_pin_verified", False),
            "acceptance_status": "provisional", "audit": str(args.pair_check),
        }
        record["revalidation"] = {"source_run": str(run_path.resolve()), "code_commit": revision,
                                  "search_repeated": False,
                                  "meaning": "fresh checks of the chosen actual saved artifact"}
        out = args.out / pid
        out.mkdir()
        if meta["input_status"] == "blocked":
            record["pipeline_status"] = "blocked"
        elif old["generation"]["status"] == "passed" and old.get("artifacts", {}).get("drawio"):
            c = load_prepared(meta)
            original_drawing = Path(old["artifacts"]["drawio"])
            drawing = out / "schematic.drawio"
            shutil.copy2(original_drawing, drawing)
            if drawing.read_bytes() != original_drawing.read_bytes():
                raise ValueError(f"{pid}: copied drawing differs from original chosen artifact")
            rv = reverify(str(drawing), source=c)
            sch = read_drawio(drawing.read_text(encoding="utf-8"), pid, scene=True)
            # Verify the bytes we actually saved, not a newly reserialized file.
            ev = evaluate(c, sch, via_drawio=False, cfg=profile("r3"))
            native = verify_saved_drawing(c, drawing,
                source_deck=Path(meta["normalized_path"]).read_text(encoding="utf-8"),
                top=meta.get("top") or c.name, out_dir=out / "native",
                registry=align_registry if meta.get("requires_registry") else None)
            axes = ("native", "legacy_graph", "structure", "name_bound", "ports", "pin_fidelity",
                    "inferred_native_boundary")
            record["native_extraction"] = {k: native.get(k, {"status": "not_run"}) for k in axes}
            record["simulation"] = native["simulation"]
            # The current reader preserves actual netlabel text sides. Rerender
            # the immutable drawing, rather than copying an outdated raster.
            svg = out / "schematic.svg"
            svg.write_text(to_svg(sch), encoding="utf-8")
            png = out / "schematic.png"
            cairosvg.svg2png(url=str(svg), write_to=str(png), output_width=2200, background_color="white")
            with Image.open(png) as image:
                image.load()
                record["revalidation"]["png_size"] = list(image.size)
            record["artifacts"].update(drawio=str(drawing), svg=str(svg), png=str(png))
            record["artifacts"]["native_report"] = str(out / "native/report.json")
            record["revalidation"].update(saved_verified=rv.verified, certificate=bool(ev["verified"]),
                                          visible_full=bool(ev["visible_full"]))
            record["pipeline_status"] = "passed" if (
                rv.verified and ev["verified"] and ev["visible_full"]
                and required_structural_checks_passed(native)
            ) else "failed"
        else:
            record["pipeline_status"] = "failed"
        (out / "record.json").write_text(json.dumps(record, indent=2, default=str) + "\n", encoding="utf-8")
        records.append(record)
        summary = dict(Counter(r["pipeline_status"] for r in records))
        final = {
            "source_manifest": str(args.inputs.resolve()), "requested_ids": list(metas),
            "completed": len(records), "summary": summary, "pairs": records,
            "code_commit": revision, "original_runs_preserved": [str(x.resolve()) for x in args.runs],
            "source_port_checks": dict(Counter(r.get("native_extraction", {}).get("ports", {}).get("status", "not_run")
                                              for r in records)),
            "official_reference": dict(Counter(r["official_reference"]["status"] for r in records)),
            "meaning": "Saved/native structural profile; N/A source ports, official image correspondence and numerical simulation remain distinct",
        }
        (args.out / "RUN_MANIFEST.json").write_text(json.dumps(final, indent=2, default=str) + "\n", encoding="utf-8")
        print(json.dumps({"id": pid, "pipeline_status": record["pipeline_status"]}), flush=True)
    return 0 if all(r["pipeline_status"] == "passed" for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
