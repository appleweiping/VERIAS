"""Virtuoso handoff: export (offline, here) and lab import + verification (in a Virtuoso environment).

  export      python scripts/r7/virtuoso_handoff.py export --session runs/r7/dev/<arm>/<pair> --out handoff/<pair>
              -> manifest.json (virtuoso-bridge-exact-schematic-v1), process-map.template.json, input.sp,
                 preflight.json. Needs nothing but this repository.
  lab-import  python scripts/r7/virtuoso_handoff.py lab-import --handoff handoff/<pair> --process-map filled.json
                  --process <name> [--profile <vb profile>] [--overwrite]
              Needs virtuoso-bridge-lite (pip install -e <clone>; MIT) connected to a running Virtuoso:
                1. client.schematic.import_manifest(manifest, process_map, verify=True, validate_masters=True)
                   (staging cell, check+verify twice, install with backup/rollback, readback),
                2. capture_import_result (picture of the installed cell),
                3. client.schematic.export_netlist(lib, cell, simulator='spectre') - Virtuoso's own netlister,
                4. our verification: name-bound + isomorphism of Virtuoso's netlist against input.sp.
              Writes lab-result.json. Nothing here is run without Virtuoso; see docs/VIRTUOSO_HANDOFF.md.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def export(session_dir: Path, out: Path) -> int:
    from n2s.bench7 import load_design
    from n2s.drawing import Drawing
    from n2s.io.vb_manifest import preflight, process_map_template, to_manifest

    fin = session_dir / "final"
    src = fin if (fin / "drawing.json").exists() else max(session_dir.glob("v*"), key=lambda p: int(p.name[1:]))
    dr = Drawing.from_json((src / "drawing.json").read_text())
    deck = (session_dir / "input.sp").read_text()
    c = load_design(deck, session_dir.name, flatten=False)
    cell = "".join(ch if ch.isalnum() else "_" for ch in session_dir.name)
    m = to_manifest(dr, c, cell)
    pm = process_map_template(dr)
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(m, indent=1))
    (out / "process-map.template.json").write_text(json.dumps(pm, indent=1))
    (out / "input.sp").write_text(deck)
    probs = preflight(m, pm)
    (out / "preflight.json").write_text(json.dumps({"problems": probs, "cell": cell, "from": str(src)}, indent=1))
    for f in ("design.sch", "design.png"):
        if (src / f).exists():
            shutil.copyfile(src / f, out / f)
    print(f"{cell}: {len(m['circuits'][0]['instances'])} instances, preflight problems: {len(probs)} -> {out}")
    return 0 if not probs else 1


def lab_import(handoff: Path, process_map: Path, process: str, profile: str | None, overwrite: bool) -> int:
    try:
        from virtuoso_bridge import VirtuosoClient
    except ImportError:
        print("virtuoso-bridge-lite is not installed here; this step runs in a Virtuoso environment "
              "(see docs/VIRTUOSO_HANDOFF.md)")
        return 2
    from n2s import verify as V
    from n2s.bench7 import load_design
    from n2s.io.vb_manifest import preflight

    manifest = json.loads((handoff / "manifest.json").read_text())
    pm = json.loads(process_map.read_text())
    probs = preflight(manifest, pm)
    if probs:
        print("preflight failed:", probs[:10])
        return 1
    client = VirtuosoClient.from_env(profile=profile)
    res = client.schematic.import_manifest(manifest, pm, processes=[process], verify=True, validate_masters=True,
                                           overwrite=overwrite)
    out = {"import": res}
    shots = client.schematic.capture_import_result(res, handoff / "virtuoso")
    out["captures"] = [str(p) for p in shots]
    lib = pm["processes"][process]["outputLibrary"]
    cell = manifest["circuits"][0]["cellName"]
    nl = client.schematic.export_netlist(lib, cell, handoff / "virtuoso_netlist", simulator="spectre")
    out["netlist"] = {k: str(v) for k, v in dict(nl).items() if k in ("input_file", "output_dir", "source_file")}
    text = Path(nl["input_file"]).read_text()
    src = load_design((handoff / "input.sp").read_text(), cell, flatten=False)
    got = load_design(text, cell, flatten=False)
    nr, ir = V.compare_named(src, got), V.iso(src, got)
    out["verify"] = {"named_ok": nr.ok, "diffs": [str(d) for d in nr.diffs[:30]], "iso": ir.exact}
    (handoff / "lab-result.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out["verify"], indent=1))
    return 0 if (nr.ok and ir.exact) else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--session", required=True)
    e.add_argument("--out", required=True)
    li = sub.add_parser("lab-import")
    li.add_argument("--handoff", required=True)
    li.add_argument("--process-map", required=True)
    li.add_argument("--process", required=True)
    li.add_argument("--profile", default=None)
    li.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    if a.cmd == "export":
        return export(Path(a.session), Path(a.out))
    return lab_import(Path(a.handoff), Path(a.process_map), a.process, a.profile, a.overwrite)


if __name__ == "__main__":
    sys.exit(main())
