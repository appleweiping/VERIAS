"""Round 7 (NSX generality test), step 6: picture of the designer's own drawing for the review deck.

xschem exports the designer's .sch headless (`-x`, no DISPLAY) as SVG (`--svg --plotfile`), with the same rc file
(library path, pinned PDK) that netlisting used (<nsx>/netlists/rc/<id>.tcl, written by scripts/nsx_tools/netlist.py)
and the same isolation (private HOME / PWD / XSCHEM_TMP_DIR, bespice listener off, PDK and PDK_ROOT set as in
netlist.py); `dark_colorscheme 0` gives xschem's light colours. cairosvg turns the SVG into a 1400 px wide PNG on
white. Writes <nsx>/designer/<id>.svg and <id>.png and <nsx>/designer/RENDER.json.

Cells marked `tcl_hook` by mirror_cells.py are never opened by xschem (recorded); only NSX-dev P0 cells are accepted
(r7common.require_p0).

usage: python -I scripts/r7_nsx/render_sch.py --ids c_x,c_y [--nsx /tmp/claude-0/r7/nsx]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r7common as R  # noqa: E402

PDK_DIR = {"sky130": "sky130A", "sg13g2": "ihp-sg13g2"}


def render(cell: dict, nsx: Path, xschem: str, timeout: int = 120) -> dict:
    cid = cell["id"]
    sch = nsx / "tree" / R.slug(cell["repo"]) / cell["path"]
    rc = nsx / "netlists" / "rc" / f"{cid}.tcl"
    out = nsx / "designer"
    out.mkdir(parents=True, exist_ok=True)
    rec = {"id": cid, "sch": str(sch), "rc": str(rc)}
    if not rc.exists():
        return dict(rec, ok=False, error="no rc file (netlist the cell first)")
    tmp = Path(tempfile.mkdtemp(prefix=f"r7svg_{cid}_", dir=str(nsx)))
    try:
        svg = tmp / f"{cid}.svg"
        cmd = [xschem, "-q", "-x", "-r", "--preinit", f"set XSCHEM_TMP_DIR {tmp}", "--rcfile", str(rc),
               "--tcl", "set bespice_listen_port {}; set dark_colorscheme 0", "--svg", "--plotfile", str(svg), str(sch)]
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "XSCHEM_LIBRARY_PATH",
                                                                "XSCHEM_USER_LIBRARY_PATH", "PYTHONPATH")}
        env.update(HOME=str(tmp), PWD=str(tmp), PDK=PDK_DIR[cell["pdk"]], PDK_ROOT=str(nsx / "pdk"))
        p = subprocess.run(cmd, cwd=str(tmp), env=env, capture_output=True, text=True, timeout=timeout)
        rec.update(exit=p.returncode, log=(p.stdout + p.stderr)[-600:])
        if p.returncode != 0 or not svg.exists() or svg.stat().st_size == 0:
            return dict(rec, ok=False, error="xschem produced no svg")
        shutil.copy(svg, out / f"{cid}.svg")
        import cairosvg
        cairosvg.svg2png(url=str(out / f"{cid}.svg"), write_to=str(out / f"{cid}.png"), output_width=1400,
                         background_color="white")
        rec.update(ok=True, svg=str(out / f"{cid}.svg"), png=str(out / f"{cid}.png"),
                   svg_sha256=R.sha256_file(out / f"{cid}.svg"))
        return rec
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--nsx", default=str(R.NSX))
    ap.add_argument("--xschem", default=os.environ.get("N2S_XSCHEM_BIN", "/root/eda/envs/eda/bin/xschem"))
    a = ap.parse_args()
    ids = R.parse_ids(a.ids)
    cells = R.require_p0(ids)
    nsx = Path(a.nsx)
    mirror = R.load_json(nsx / "tree" / "MIRROR.json")["cells"]
    man_p = nsx / "designer" / "RENDER.json"
    man = R.load_json(man_p) if man_p.exists() else {}
    for cid in ids:
        m = mirror.get(cid) or {}
        if not m.get("verified"):
            rec = {"id": cid, "ok": False, "error": "not mirrored / not verified"}
        elif m.get("tcl_hook"):
            rec = {"id": cid, "ok": False, "error": "tcl_hook: xschem not run on this cell"}
        else:
            rec = render(cells[cid], nsx, a.xschem)
        man[cid] = rec
        print(f"{cid}: {'ok ' + rec.get('png', '') if rec.get('ok') else 'FAILED ' + rec.get('error', '')}", flush=True)
    man_p.parent.mkdir(parents=True, exist_ok=True)
    man_p.write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
