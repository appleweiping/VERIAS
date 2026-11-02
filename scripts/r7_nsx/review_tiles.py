"""Round 7 (generality test, protocol §4.5): images for the independent visual review of the sampled drawings.

For every cell: our drawing rendered from the delivered SVG at high resolution (full view + overlapping zoom tiles, so
that overlapping text or a wire through a symbol is visible at the reviewer's image size) and the designer's drawing
(full view). Reads only files; writes <out>/<id>/{ours_full.png, ours_r<i>c<j>.png, designer_full.png, INDEX.json}.

usage: python scripts/r7_nsx/review_tiles.py --ids c_x,c_y --deliverables DEL --designer DESIGNER --out DIR
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import r5_make_review_deck as D  # noqa: E402  (autocrop)

FULL_W = 1800        # px, full view
TILE = 1400          # px, tile edge at the zoomed scale
SCALE = 1.6          # zoomed px per SVG unit: the drawings' 10-12 unit text becomes 16-19 px


def render_svg(path: Path, width: int):
    import cairosvg
    from PIL import Image
    png = cairosvg.svg2png(url=str(path), output_width=width, background_color="white")
    return D.autocrop(Image.open(io.BytesIO(png)))


def main():
    from PIL import Image
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--deliverables", required=True)
    ap.add_argument("--designer", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    for cid in [s for s in a.ids.split(",") if s]:
        d = out / cid
        d.mkdir(parents=True, exist_ok=True)
        idx = {"id": cid, "ours_full": None, "tiles": [], "designer_full": None}
        svg = Path(a.deliverables) / f"{cid}.svg"
        if svg.exists():
            full = render_svg(svg, FULL_W)
            full.save(d / "ours_full.png")
            idx["ours_full"] = str(d / "ours_full.png")
            import re
            m = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) [\d.]+"', svg.read_text(encoding="utf-8")[:2000])
            zoom = render_svg(svg, int(SCALE * float(m.group(1))) if m else 2 * FULL_W)
            nx, ny = max(1, math.ceil(zoom.width / TILE)), max(1, math.ceil(zoom.height / TILE))
            sx = (zoom.width - TILE) / (nx - 1) if nx > 1 else 0
            sy = (zoom.height - TILE) / (ny - 1) if ny > 1 else 0
            for i in range(ny):
                for j in range(nx):
                    x0, y0 = int(round(j * sx)), int(round(i * sy))
                    box = (x0, y0, min(zoom.width, x0 + TILE), min(zoom.height, y0 + TILE))
                    p = d / f"ours_r{i}c{j}.png"
                    zoom.crop(box).save(p)
                    idx["tiles"].append({"file": str(p), "row": i, "col": j, "box_px": box,
                                         "zoom_size": [zoom.width, zoom.height]})
        dp = Path(a.designer) / f"{cid}.png"
        if dp.exists():
            img = D.autocrop(Image.open(dp))
            if img.width > FULL_W:
                img = img.resize((FULL_W, int(img.height * FULL_W / img.width)))
            img.save(d / "designer_full.png")
            idx["designer_full"] = str(d / "designer_full.png")
        (d / "INDEX.json").write_text(json.dumps(idx, indent=1) + "\n", encoding="utf-8")
        print(f"{cid}: ours {'yes' if idx['ours_full'] else 'NO'} ({len(idx['tiles'])} tiles), "
              f"designer {'yes' if idx['designer_full'] else 'NO'}")


if __name__ == "__main__":
    sys.exit(main())
