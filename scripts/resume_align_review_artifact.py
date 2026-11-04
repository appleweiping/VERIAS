"""Continue an unchanged saved selection after a verified checker fix.

This does not repair geometry, rerun search, or upgrade old scores. Original
records remain intact and the continuation must pass every current artifact gate.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))


def main():
    started = time.monotonic()
    from n2s.align_inputs import align_registry, load_prepared
    from n2s.config import profile
    from n2s.drawio import read_drawio
    from n2s.junctions import write_presentation
    from n2s.pipeline import evaluate
    from n2s.reverify import reverify
    from verify_align_ngspice import required_structural_checks_passed, verify_saved_drawing
    import cairosvg
    from PIL import Image

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", type=Path, required=True)
    ap.add_argument("--inputs", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        ap.error("out must be fresh; original evidence is never overwritten")
    old = json.loads(args.record.read_text(encoding="utf-8"))
    meta = next(r for r in json.loads(args.inputs.read_text(encoding="utf-8"))["pairs"] if r["id"] == old["id"])
    for key in ("source_sha256", "top", "scope", "input_status", "n_devices", "ports"):
        if old["source_preparation"].get(key) != meta.get(key):
            ap.error(f"prepared input changed at {key}; continuation is not permitted")
    if meta["input_status"] != "parsed":
        ap.error("blocked input cannot be resumed")
    c = load_prepared(meta)
    source_selection = Path(old["artifacts"]["selected_drawio"])
    original_bytes = source_selection.read_bytes()
    sch = read_drawio(original_bytes.decode("utf-8"), old["id"], scene=True)
    ev = evaluate(c, sch, via_drawio=False, cfg=profile("r3"))
    rv = reverify(str(source_selection), source=c)
    if not (ev["verified"] and ev["visible_full"] and rv.verified):
        raise ValueError("unchanged selection does not pass the current saved-file and visibility checks")
    out = args.out / old["id"]
    out.mkdir(parents=True)
    selected = out / "selected.drawio"
    shutil.copy2(source_selection, selected)
    assert selected.read_bytes() == original_bytes
    delivered = out / "schematic.drawio"
    rep = write_presentation(c, sch, delivered)
    saved = read_drawio(delivered.read_text(encoding="utf-8"), old["id"], scene=True)
    dev = evaluate(c, saved, via_drawio=False, cfg=profile("r3"))
    drv = reverify(str(delivered), source=c)
    native = verify_saved_drawing(c, delivered,
        source_deck=Path(meta["normalized_path"]).read_text(encoding="utf-8"),
        top=meta.get("top") or c.name, out_dir=out / "native",
        registry=align_registry if meta.get("requires_registry") else None)
    png = delivered.with_suffix(".png")
    cairosvg.svg2png(url=str(delivered.with_suffix(".svg")), write_to=str(png),
                    output_width=2200, background_color="white")
    with Image.open(png) as image:
        image.load()
        size = list(image.size)
    presentation_ok = bool(rep["presentation_ok"] and drv.verified and dev["verified"]
                           and dev["visible_full"])
    passed = presentation_ok and required_structural_checks_passed(native)
    record = copy.deepcopy(old)
    record.update(source_preparation=meta, pipeline_status="passed" if passed else "failed")
    record["continuation"] = {
        "source_record": str(args.record.resolve()), "source_selected": str(source_selection),
        "selected_bytes_unchanged": True, "original_generation": old["generation"],
        "search_repeated": False, "selection_rescored": False,
        "original_wall_seconds": old.get("wall_seconds"),
        "meaning": "Freshly validated continuation of the existing selection, not a new or optimal search claim",
    }
    record["generation"].update(status="passed" if presentation_ok else "failed",
                                mode="continued_saved_selection")
    record["generation"].pop("error", None)
    record["saved_structure"] = {"status": "passed", "certificate": True,
                                   "reverified": True, "visible_full": True, "issues": []}
    record["presentation"] = {"status": "passed" if presentation_ok else "failed", "reverified": drv.verified,
                               "visible_full": bool(dev["visible_full"]), "node_names": rep.get("node_names"),
                               "png_size": size}
    record["native_extraction"] = {k: native.get(k, {"status": "not_run"}) for k in
        ("native", "legacy_graph", "structure", "name_bound", "ports", "pin_fidelity", "inferred_native_boundary")}
    record["simulation"] = native["simulation"]
    record["wall_seconds"] = round(time.monotonic() - started, 3)
    record["artifacts"].update(selected_drawio=str(selected), drawio=str(delivered),
        svg=str(delivered.with_suffix(".svg")), png=str(png), native_report=str(out / "native/report.json"))
    (out / "record.json").write_text(json.dumps(record, indent=2, default=str) + "\n", encoding="utf-8")
    (args.out / "RUN_MANIFEST.json").write_text(json.dumps({
        "source_manifest": str(args.inputs.resolve()), "requested_ids": [old["id"]], "completed": 1,
        "summary": {"passed" if passed else "failed": 1}, "pairs": [record],
        "meaning": "Continuation evidence only; original failed search record retained",
    }, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"id": old["id"], "pipeline_status": record["pipeline_status"],
                      "selected_bytes_unchanged": True, "search_repeated": False}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
