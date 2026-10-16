"""Generate, verify and package a flat or explicit-hierarchy design for a laboratory Virtuoso import.

Without --mapping this writes a portable design, a mapping template and the native support file. It never runs
Cadence or claims native netlisting equivalence. Executable SKILL requires a confirmed mapping accepted by the
backend, and still needs native check/save and netlist verification in the laboratory.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.eda.virtuoso import design_ir, write_package
from n2s.netlist import parse_top
from n2s.pipeline import evaluate, generate


def _save(path, value):
    path.write_text(json.dumps(value, indent=2, default=str, ensure_ascii=False) + "\n", encoding="utf-8")


def export(source, directory, *, top=None, dialect="hspice", hierarchical=False, mapping=None, time_limit=2.0,
           seed=0):
    source, directory = Path(source), Path(directory)
    if directory.exists() and any(directory.iterdir()):
        raise ValueError(f"Output directory must be empty to avoid mixing native packages: {directory}")
    directory.mkdir(parents=True, exist_ok=True)
    text = source.read_text(encoding="utf-8")
    (directory / "source.sp").write_text(text, encoding="utf-8")
    manifest = {"source": str(source), "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "top_requested": top, "dialect": dialect, "hierarchical": hierarchical,
                "native_execution": "not_run", "native_netlist_verified": False}
    _save(directory / "source.json", manifest)
    try:
        if hierarchical:
            from n2s.design_hierarchy import parse_design
            from n2s.hierarchy_render import render_hierarchy, verify_hierarchy_drawio
            design = parse_design(text, source.stem, top=top, dialect=dialect, title=False,
                                  file=str(source), base_dir=source.parent)
            bundle = render_hierarchy(design, time_limit=time_limit, bulk_rule="bulk4")
            document = bundle.write(directory / "drawing")
            certificate = verify_hierarchy_drawio(design, document.read_text(encoding="utf-8"))
            _save(directory / "certificate.json", certificate)
            _save(directory / "hierarchy.json", design.to_dict())
            if not certificate["verified"]:
                raise ValueError("Saved hierarchy failed the complete page/link/expansion contract")
            cells, children = {}, {}
            for key, page in bundle.pages.items():
                pagefile = directory / "drawing" / (key + ".drawio")
                cells[key] = (page.circuit, read_drawio(pagefile.read_text(encoding="utf-8"), scene=True))
                children[key] = dict(page.child_pages)
            native = design_ir(cells, top=bundle.root_key, child_cells=children)
        else:
            circuit = parse_top(text, source.stem, top=top, profile="r3", dialect=dialect, title=False,
                                file=str(source), base_dir=source.parent)
            cfg = replace(profile("r3"), bulk_rule="bulk4")
            schematic, _, _ = generate(circuit, cfg=cfg, time_limit=time_limit, seed=seed)
            document = directory / "schematic.drawio"
            document.write_text(to_drawio(schematic, cfg=cfg), encoding="utf-8")
            actual = read_drawio(document.read_text(encoding="utf-8"), scene=True)
            certificate = evaluate(circuit, actual, via_drawio=False, cfg=cfg)
            _save(directory / "certificate.json", certificate)
            if not certificate["verified"]:
                raise ValueError(f"Saved schematic failed the complete contract: {certificate.get('issues')}")
            native = design_ir({"top": (circuit, actual)}, top="top")
        native["source"] = manifest
        confirmed = json.loads(Path(mapping).read_text(encoding="utf-8")) if mapping is not None else None
        status = write_package(native, directory / "native", confirmed)
        result = {**manifest, "drawing_verified": True,
                  "visible_full": certificate.get("visible_full"),
                  "visibility_na_pages": certificate.get("visibility_na_pages", 0), "cells": len(native["cells"]),
                  "package": "native", "status": status,
                  "next_step": "laboratory_native_validation" if status["executable"] else "laboratory_mapping"}
        _save(directory / "export.json", result)
        return result
    except Exception as exc:
        _save(directory / "export.json", {**manifest, "status": "blocked", "error": str(exc)})
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--top")
    parser.add_argument("--dialect", default="hspice")
    parser.add_argument("--hierarchy", "--hierarchical", action="store_true")
    parser.add_argument("--mapping", type=Path)
    parser.add_argument("--time-limit", type=float, default=2.0)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    result = export(args.source, args.output, top=args.top, dialect=args.dialect, hierarchical=args.hierarchy,
                    mapping=args.mapping, time_limit=args.time_limit, seed=args.seed)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
