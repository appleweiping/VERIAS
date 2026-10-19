"""Round 4: overlays of every frozen ALIGN-Ref annotation on its designer drawing, for a human audit.

The annotations were produced and adjudicated by LLM agents (refine-logs/round4/HANDOFF.md §7); these overlays let a
person check them quickly: each device centre (red dot), its bounding box (thin red), its netlist name and gate side
(the short blue tick points to the gate), each port anchor (green square, net name, drawn side) and each mirror pair
(dashed orange line between the two centres). Writes data/raw/align_reference_schematics/overlays/<annotation>.png.

usage: python scripts/r4_annotation_overlays.py [--refs DIR] [--out DIR]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/raw/align_reference_schematics"
TICK = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1)}


def find_image(rec: dict) -> Path | None:
    name = Path(str(rec.get("image", "")).replace("\\", "/")).name
    for d in ("images", "images_cdb"):
        p = BASE / d / name
        if p.exists():
            return p
    return None


def dashed(draw, a, b, fill, n=14):
    for i in range(0, n, 2):
        p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
        q = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
        draw.line([p, q], fill=fill, width=2)


def overlay(path: Path, out: Path) -> str:
    rec = json.loads(path.read_text(encoding="utf-8"))
    img_path = find_image(rec)
    if img_path is None:
        return f"{path.stem}: image not found ({rec.get('image')})"
    src = Image.open(img_path)
    if src.mode in ("RGBA", "LA", "P"):         # transparent drawings (e.g. the DC-DC diagram): composite on white,
        src = src.convert("RGBA")              # otherwise transparency turns black and hides black text
        im = Image.new("RGB", src.size, "white")
        im.paste(src, mask=src.split()[-1])
    else:
        im = src.convert("RGB")
    dr = ImageDraw.Draw(im)
    font = ImageFont.load_default()
    centre = {}
    for d in rec.get("devices", []):
        name = d.get("netlist_name") or d.get("drawn_name")
        if d.get("bbox"):
            dr.rectangle(d["bbox"], outline=(220, 40, 40), width=1)
        if d.get("center"):
            x, y = d["center"]
            centre[str(name).lower()] = (x, y)
            dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(220, 40, 40))
            dr.text((x + 6, y - 14), str(name), fill=(200, 0, 0), font=font)
            t = TICK.get(d.get("gate_side") or "")
            if t:
                dr.line([(x, y), (x + 14 * t[0], y + 14 * t[1])], fill=(30, 80, 220), width=3)
    for p in rec.get("ports", []):
        if p.get("anchor"):
            x, y = p["anchor"]
            dr.rectangle([x - 5, y - 5, x + 5, y + 5], outline=(0, 150, 0), width=2)
            dr.text((x + 7, y + 4), f"{p.get('net')} ({p.get('side')}, {p.get('drawn_as')})", fill=(0, 120, 0),
                    font=font)
    sym = rec.get("symmetry") or []
    for axis in (sym if isinstance(sym, list) else [sym]):
        for pr in (axis or {}).get("pairs", []):
            a, b = (str(x).lower() for x in list(pr)[:2])
            if a in centre and b in centre:
                dashed(dr, centre[a], centre[b], (240, 140, 0))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return f"{path.stem}: {len(rec.get('devices', []))} devices, {len(rec.get('ports', []))} ports -> {out.name}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refs", default=str(BASE / "annotations"))
    ap.add_argument("--out", default=str(BASE / "overlays"))
    a = ap.parse_args()
    for p in sorted(Path(a.refs).glob("*.json")):
        print(overlay(p, Path(a.out) / f"{p.stem}.png"))


if __name__ == "__main__":
    main()
