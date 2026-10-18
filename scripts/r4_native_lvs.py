"""Round 4 / E5: independent native check of saved drawings (xschem netlister + Netgen LVS).

For every given .drawio: the drawing is read back, its own stored device attributes form the circuit handed to the
xschem writer (nothing is copied from the source netlist), xschem's own netlister derives connectivity from the
drawing geometry, and Netgen compares that netlist with
  (a) the ORIGINAL ALIGN deck as Netgen parses it (no project parser on that side), and
  (b) the project's normalized LVS export of the parsed source (reported for diagnosis).
Writes <out>/lvs.jsonl, one record per drawing.

usage: python scripts/r4_native_lvs.py --out DIR DRAWING.drawio[:CID] ... | --glob 'RUN/*/final.drawio'
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"


def _cid_of(path: str) -> str:
    m = re.search(r"(al_[a-z0-9_]+?)__", Path(path).as_posix())
    return m.group(1) if m else ""


def _top_name(deck: str, stem: str) -> str:
    names = re.findall(r"(?im)^\s*\.subckt\s+(\S+)", deck)
    return stem if stem in names else (names[-1] if names else stem)


def check(drawing: str, cid: str, out: Path) -> dict:
    from n2s.drawio import read_drawio
    from n2s.eda.xschem import run_xschem, write_bundle
    from n2s.extract import extract
    from oracles.netgen_lvs import lvs, setup_file, write_lvs_spice
    from run_align_deepseek import load_item
    rec = {"drawing": drawing, "cid": cid}
    src = FV4 / "inputs" / (cid.removeprefix("al_") + ".sp")
    item = load_item(src)
    c_src = item["circuit"]
    sch = read_drawio(Path(drawing).read_text(encoding="utf-8"), cid)
    ext, _ = extract(sch)
    ext.interface = c_src.interface            # declared port ORDER only; port nets come from the drawing labels
    with tempfile.TemporaryDirectory(prefix="r4lvs_") as td:
        td = Path(td)
        bundle = write_bundle(sch, ext, td / "bundle")
        try:
            net = run_xschem(bundle, lvs=True)
        except Exception as e:  # noqa: BLE001
            rec.update(xschem="ERROR", error=f"{type(e).__name__}: {str(e)[:300]}")
            return rec
        xs = td / "xschem.spice"
        xs.write_text(net, encoding="utf-8")
        cell_x = _top_name(net, bundle.stem)
        deck = src.read_text(encoding="utf-8")
        top = _top_name(deck, src.stem)
        orig = td / "orig.spice"
        orig.write_text("\n".join(l for l in deck.splitlines()
                                  if not re.match(r"(?i)^\s*\.(option|temp)\b", l)) + "\n", encoding="utf-8")
        ra = lvs(orig, top, xs, cell_x, setup=setup_file("bound"), prefix=out / f"{Path(drawing).parent.name}_{Path(drawing).stem}_orig")
        norm = td / "norm.spice"
        ports = [p.name for p in c_src.interface.ports]
        norm.write_text(write_lvs_spice(c_src, cell_x, ports), encoding="utf-8")
        rb = lvs(norm, cell_x, xs, cell_x, setup=setup_file("bound"), prefix=out / f"{Path(drawing).parent.name}_{Path(drawing).stem}_norm")
        rec.update(xschem="OK", cell_x=cell_x, top=top, verdict_original_deck=ra.get("verdict"),
                   verdict_normalized=rb.get("verdict"), n_devices=len(c_src.devices))
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--glob", default="")
    ap.add_argument("drawings", nargs="*")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items = [d for d in a.drawings] + sorted(glob.glob(a.glob)) if a.glob else list(a.drawings)
    for d in items:
        path, _, cid = d.partition(":")
        cid = cid or _cid_of(path)
        try:
            r = check(path, cid, out)
        except Exception as e:  # noqa: BLE001 - recorded, never hidden
            r = {"drawing": path, "cid": cid, "xschem": "EXCEPTION", "error": f"{type(e).__name__}: {str(e)[:300]}"}
        with open(out / "lvs.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(r) + "\n")
        print(json.dumps({k: r.get(k) for k in ("cid", "xschem", "verdict_original_deck", "verdict_normalized", "error")}),
              flush=True)


if __name__ == "__main__":
    main()
