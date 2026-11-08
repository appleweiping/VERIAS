"""Round 6: copy the delivered, editable xschem drawings out of the run directories.

  python scripts/r6_export.py --run runs/r6_final --run runs/r6_dev_final --arms rules,plan_loop \
         --out results/r6/drawings

Layout: <out>/<split>/<pair>/<arm>/  with the cell schematic(s) (*.sch), the house symbols (*.sym), an xschemrc that
finds them, the xschem netlist that was checked, the rendered SVG and, for plan arms, the floor plan. Open with
`cd <dir> && xschem --rcfile xschemrc <cell>.sch` (XSCHEM_SHAREDIR set, as in scripts/env_local.sh). Hierarchical
designs keep every cell in one directory (xschem descends into the child cells). An index (index.json / index.md)
lists every pair with dataset, type, complexity, electrical verdict and SHA-256 of the delivered top schematic.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

KEEP = (".sch", ".sym", ".spice")
KEEP_NAMES = ("xschemrc", "drawing.svg", "plan.json", "version.json")


def _copy_dir(src: Path, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.is_file() and (f.suffix in KEEP or f.name in KEEP_NAMES or f.name.endswith(".n2s.json")):
            shutil.copy2(f, dst / f.name)


def export_job(arm_dir: Path, dst: Path) -> dict:
    if dst.exists():
        shutil.rmtree(dst)
    if (arm_dir / "design.json").exists():
        d = json.loads((arm_dir / "design.json").read_text(encoding="utf-8"))
        if (arm_dir / "final").exists():
            _copy_dir(arm_dir / "final", dst)
        for cell in d.get("cells", []):
            cf = arm_dir / "cells" / cell / "final"
            if cf.exists():
                for f in ("drawing.svg", "plan.json", "xschem_netlist.spice"):
                    if (cf / f).exists():
                        shutil.copy2(cf / f, dst / f"{cell}.{f}")
                if (cf / f"{cell}.sch").exists():
                    shutil.copy2(cf / f"{cell}.sch", dst / f"{cell}.sch")
        top = d.get("top")
        return {"electrical_ok": d.get("electrical_ok"), "top": f"{top}.sch", "hierarchical": True,
                "cells": d.get("cells")}
    s = json.loads((arm_dir / "session.json").read_text(encoding="utf-8")) if (arm_dir / "session.json").exists() \
        else {}
    if (arm_dir / "final").exists():
        _copy_dir(arm_dir / "final", dst)
    sch = next((p for p in dst.glob("*.sch")), None) if dst.exists() else None
    return {"electrical_ok": s.get("electrical_ok"), "top": sch.name if sch else None, "hierarchical": False}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--arms", default="rules,plan_loop")
    ap.add_argument("--bench", default="data/r6_bench")
    ap.add_argument("--out", default="results/r6/drawings")
    a = ap.parse_args()
    man = {p["pair_id"]: p for p in json.loads((Path(a.bench) / "manifest.json").read_text())["pairs"]}
    out = Path(a.out)
    index = []
    for run in map(Path, a.run):
        for pd in sorted(p for p in run.iterdir() if p.is_dir() and p.name in man):
            meta = man[pd.name]
            for arm in a.arms.split(","):
                ad = pd / arm
                if not ((ad / "session.json").exists() or (ad / "design.json").exists()):
                    continue
                dst = out / meta.get("split", "other") / pd.name / arm
                r = export_job(ad, dst)
                top = dst / r["top"] if r.get("top") else None
                index.append({"pair": pd.name, "arm": arm, "split": meta.get("split"), "dataset": meta.get("dataset"),
                              "category": meta.get("category"), "complexity": meta.get("complexity"),
                              "path": str(dst), **r,
                              "sha256": hashlib.sha256(top.read_bytes()).hexdigest() if top and top.exists() else None})
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    lines = ["# Delivered xschem drawings (round 6)", "",
             "Open one: `cd <path> && xschem --rcfile xschemrc <top>` with XSCHEM_SHAREDIR set "
             "(scripts/env_local.sh). Every file here is the saved file that was re-opened, netlisted by xschem and "
             "checked against the input netlist (name-bound + Netgen).", "",
             "| split | pair | dataset | type | complexity | arm | electrical | top |", "|---|---|---|---|---|---|---|---|"]
    for r in index:
        lines.append(f"| {r['split']} | {r['pair']} | {r['dataset']} | {r['category']} | {r['complexity']} | "
                     f"{r['arm']} | {'exact' if r['electrical_ok'] else 'FAILED'} | {r.get('top')} |")
    (out / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(index)} drawings -> {out}")


if __name__ == "__main__":
    main()
