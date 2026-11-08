"""Round 6b: the picture the model sees, at a scale it can read.

A vision model receives at most about 1568 px on the long side (larger images are downscaled). A complex drawing
rendered at scale 2 is 4000-6500 px wide, so the model saw it at a quarter of its size: device text, jogs, junction
dots and crossings were not visible, and the picture added nothing measurable (M2/M3). For a large drawing the model
now gets the overview plus readable tiles of the SAME saved file (rendered from its SVG at scale 1, overlapping, with
their coordinate windows named), so a problem it sees can be named with device and net names and fixed.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

MODEL_PX = 1500          # long side the model receives without downscaling (with a margin)
TILE_UNITS = 1300        # tile window in schematic units, rendered at scale 1 (text about 12 px high)
OVERLAP = 150


def _viewbox(svg_text: str):
    m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)"', svg_text)
    return tuple(float(v) for v in m.groups()) if m else None


def tile_windows(w: float, h: float, unit: float = TILE_UNITS, overlap: float = OVERLAP) -> list:
    """Grid of overlapping windows (x, y, w, h) covering a w x h drawing; one window if it fits."""
    def spans(L):
        n = max(1, math.ceil((L - overlap) / (unit - overlap)))
        step = (L - unit) / (n - 1) if n > 1 else 0
        return [(k * step, min(unit, L)) for k in range(n)]
    return [(x, y, tw, th) for (y, th) in spans(h) for (x, tw) in spans(w)]


def picture_set(png, svg=None, max_px: int = MODEL_PX) -> dict:
    """The overview PNG plus, when it is too large for the model to read, tiles cut from the same SVG.
    Returns {"images": [paths], "text": str} - the text names each tile's window (r<row>c<col>)."""
    png = Path(png)
    svg = Path(svg) if svg else png.with_suffix(".svg")
    out = {"images": [str(png)], "text": ""}
    if not (png.exists() and svg.exists()):
        return out
    try:
        from PIL import Image
        W, H = Image.open(png).size
    except Exception:
        return out
    if max(W, H) <= max_px:
        return out
    text = svg.read_text(encoding="utf-8")
    vb = _viewbox(text)
    if not vb:
        return out
    x0, y0, w, h = vb
    wins = tile_windows(w, h)
    if len(wins) <= 1:
        return out
    import cairosvg
    tdir = png.parent / "tiles"
    tdir.mkdir(exist_ok=True)
    ncols = len({round(x) for x, _, _, _ in wins})
    lines = [f"The drawing is large ({w:.0f} x {h:.0f} units): image 1 is the whole drawing, images 2-{len(wins) + 1} "
             f"are readable tiles of the same saved file (overlapping; x to the right, y downwards, in drawing "
             f"units):"]
    for k, (x, y, tw, th) in enumerate(wins):
        r, c = divmod(k, ncols)
        sub = re.sub(r'viewBox="[^"]*"', f'viewBox="{x0 + x:.1f} {y0 + y:.1f} {tw:.1f} {th:.1f}"', text, count=1)
        sub = re.sub(r'width="[\d.]+" height="[\d.]+"', f'width="{tw:.0f}" height="{th:.0f}"', sub, count=1)
        p = tdir / f"tile_r{r + 1}c{c + 1}.png"
        cairosvg.svg2png(bytestring=sub.encode(), write_to=str(p), background_color="white", scale=1.0)
        out["images"].append(str(p))
        lines.append(f"- image {k + 2}: tile r{r + 1}c{c + 1}, x {x0 + x:.0f}..{x0 + x + tw:.0f}, "
                     f"y {y0 + y:.0f}..{y0 + y + th:.0f}")
    out["text"] = "\n".join(lines)
    return out


__all__ = ["picture_set", "tile_windows", "MODEL_PX"]
