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


_MARK = {"error": "#d00000", "warn": "#e07000", "info": "#1060d0"}


def _coords(f):
    at = f.get("at")
    if isinstance(at, str):
        try:
            import json
            at = json.loads(at)
        except Exception:
            return None
    if isinstance(at, (list, tuple)) and len(at) in (2, 4) and all(isinstance(v, (int, float)) for v in at):
        return [float(v) for v in at]
    return None


def marked_svg(svg_text: str, marks) -> tuple:
    """Round 6b (the picture carries the checks): the saved drawing's SVG with every located finding outlined -
    a circle at a point, a box around a segment - and its id (F<n>, as in the feedback list) beside it, in the
    severity's colour (error red, warning orange, cost-bearing info blue). Outlines only: the drawing stays visible.
    Returns (svg_text, number of marks)."""
    els, n, placed = [], 0, []
    vb = _viewbox(svg_text)

    def tag_xy(tx, ty, tw, box_left):
        """Keep a tag inside the drawing (left of its mark when it would leave the right edge) and off the tags
        already placed (stepped down)."""
        if vb is not None:
            if tx - 3 + tw > vb[0] + vb[2]:
                tx = box_left - tw - 4
            tx = max(vb[0] + 4, tx)
            ty = min(max(vb[1] + 17, ty), vb[1] + vb[3] - 4)
        for _ in range(8):
            r = (tx - 3, ty - 15, tx - 3 + tw, ty + 4)
            if not any(r[0] < q[2] and q[0] < r[2] and r[1] < q[3] and q[1] < r[3] for q in placed):
                break
            ty += 21
        placed.append((tx - 3, ty - 15, tx - 3 + tw, ty + 4))
        return tx, ty
    for fid, f in marks:
        if f.get("kind") == "crossing_expected":
            continue
        if f["severity"] == "info" and not float(f.get("cost") or 0):
            continue
        c = _coords(f)
        if c is None:
            continue
        col = _MARK.get(f["severity"], "#1060d0")
        if len(c) == 2:
            x, y = c
            els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="16" fill="none" stroke="{col}" stroke-width="3"/>')
            tx, ty, left = x + 20, y - 20, x - 16
        else:
            x0, y0, x1, y1 = min(c[0], c[2]) - 10, min(c[1], c[3]) - 10, max(c[0], c[2]) + 10, max(c[1], c[3]) + 10
            els.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" fill="none" '
                       f'stroke="{col}" stroke-width="3" stroke-dasharray="6,3"/>')
            tx, ty, left = x1 + 6, y0 - 4, x0
        tw = 11 * len(fid) + 6                    # a tag: white box with the id in the severity's colour
        tx, ty = tag_xy(tx, ty, tw, left)
        els.append(f'<rect x="{tx - 3:.1f}" y="{ty - 15:.1f}" width="{tw}" height="19" fill="#ffffff" '
                   f'fill-opacity="0.9" stroke="{col}" stroke-width="1.5"/>')
        els.append(f'<text x="{tx:.1f}" y="{ty:.1f}" font-family="DejaVu Sans, sans-serif" font-size="15" '
                   f'font-weight="bold" fill="{col}">{fid}</text>')
        n += 1
    if not els:
        return svg_text, 0
    i = svg_text.rfind("</svg>")
    return svg_text[:i] + "".join(els) + svg_text[i:], n


def picture_set(png, svg=None, max_px: int = MODEL_PX, findings=None) -> dict:
    """The overview PNG plus, when it is too large for the model to read, tiles cut from the same SVG.
    Returns {"images": [paths], "text": str} - the text names each tile's window (r<row>c<col>).
    Round 6b: with `findings` ([(id, finding)] from checks.ordered_findings) the overview and the tiles are rendered
    from the SVG with the findings marked (marked_svg), so a finding in the list can be found on the picture."""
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
    text = svg.read_text(encoding="utf-8")
    note = ""
    if findings:
        mtext, n = marked_svg(text, findings)
        if n:
            import cairosvg
            mp = png.with_name(png.stem + "_marked.png")
            cairosvg.svg2png(bytestring=mtext.encode(), write_to=str(mp), background_color="white", output_width=W)
            out["images"] = [str(mp)]
            text = mtext
            note = (f"The picture marks {n} of the located findings: each is outlined (a circle at a point, a dashed "
                    f"box around a segment) with its id from the house-rule list beside it (red error, orange "
                    f"warning, blue a cost-bearing note).")
            out["text"] = note
    if max(W, H) <= max_px:
        return out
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
    lines = ([note] if note else []) + [
        f"The drawing is large ({w:.0f} x {h:.0f} units): image 1 is the whole drawing, images 2-{len(wins) + 1} "
        f"are readable tiles of the same saved file (overlapping; x to the right, y downwards, in drawing units):"]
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


__all__ = ["picture_set", "tile_windows", "marked_svg", "MODEL_PX"]
