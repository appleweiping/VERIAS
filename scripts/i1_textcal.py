"""Text-geometry estimator calibration against draw.io's own SVG export (WP-V; I1 §7 X7, §4.7 G3; ROUND3_PLAN V6).

For every emitted .drawio file, draw.io desktop exports an SVG (scripts/oracles/drawio_runner.py). Each exported text
element (draw.io writes a <text> fallback inside every label's <switch>) gives the rendered anchor, font size,
alignment and the text; its extent is measured with a font of the same size (PIL ImageFont; DejaVu Sans stands in
for Helvetica, stated in the output). The estimator under test is display.text_box (WP-B) when implemented, else the
G3 rule of I1 §4.7 implemented here: width = max line length x 0.6 x font size, height = lines x 1.2 x font size,
placed by labelPosition / verticalLabelPosition / align / verticalAlign / spacing / offset.
Target (pre-registered): >= 99% of boxes contain the exported extent within +-4 px. On failure the estimator constant
is fixed once and the run repeated (the only allowed adjustment, I1 X7).

  python scripts/i1_textcal.py a.drawio [b.drawio ...] --out x7.jsonl [--tol 4]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:  # files may come from other producers: no entity expansion / DTDs
    import defusedxml.ElementTree as ET  # noqa: E402
except ImportError:  # pragma: no cover
    import xml.etree.ElementTree as ET  # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"


def _style(s):
    d = {}
    for part in (s or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            d[k] = v
    return d


def g3_box(text: str, style: dict, geo: tuple, offset=(0.0, 0.0)):
    """I1 §4.7 G3 estimate (x0, y0, x1, y1) of a cell label; None when not assessed (rotation other than 0)."""
    try:                         # the production estimator (WP-B display.text_box over a TextCell) when implemented
        from n2s import display
        cell = display.TextCell(id="x", lines=display.decode_label(text), html=text, style=style, geom=geo,
                                offset=offset)
        return display.text_box(cell, style, geo)
    except (NotImplementedError, ImportError, AttributeError, TypeError):
        pass
    if style.get("rotation") not in (None, "0") or style.get("horizontal") == "0":
        return None
    lines = [ln for ln in re.split(r"<br\s*/?>|\n", text or "")]
    lines = [re.sub(r"<[^>]+>", "", html.unescape(ln)) for ln in lines]
    fs = float(style.get("fontSize", 11))
    w = max((len(ln) for ln in lines), default=0) * 0.6 * fs
    h = len(lines) * 1.2 * fs
    x, y, gw, gh = geo
    sp = float(style.get("spacing", 2))
    lp, vlp = style.get("labelPosition", "center"), style.get("verticalLabelPosition", "middle")
    al, va = style.get("align", "center"), style.get("verticalAlign", "middle")
    # horizontal: the label area is left of, inside or right of the cell
    ax0 = x - gw if lp == "left" else x + gw if lp == "right" else x
    ax1 = ax0 + gw
    x0 = ax0 + sp if al == "left" else ax1 - sp - w if al == "right" else (ax0 + ax1 - w) / 2
    ay0 = y - gh if vlp == "top" else y + gh if vlp == "bottom" else y
    ay1 = ay0 + gh
    y0 = ay0 + sp if va == "top" else ay1 - sp - h if va == "bottom" else (ay0 + ay1 - h) / 2
    return (x0 + offset[0], y0 + offset[1], x0 + offset[0] + w, y0 + offset[1] + h)


def drawio_labels(text: str):
    root = ET.fromstring(text)
    out = []
    for c in root.iter("mxCell"):
        if c.get("vertex") != "1":
            continue
        val = c.get("value") or ""
        if not val.strip():
            continue
        g = c.find("mxGeometry")
        if g is None:
            continue
        st = _style(c.get("style"))
        off = g.find("mxPoint[@as='offset']")
        geo = (float(g.get("x", 0)), float(g.get("y", 0)), float(g.get("width", 0)), float(g.get("height", 0)))
        o = (float(off.get("x", 0)), float(off.get("y", 0))) if off is not None else (0.0, 0.0)
        out.append({"id": c.get("id"), "text": re.sub(r"<[^>]+>", "", html.unescape(val)).strip(), "style": st,
                    "geo": geo, "offset": o, "raw": val})
    return out


def _font(size):
    try:
        from PIL import ImageFont
        for name in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "Arial.ttf"):
            try:
                return ImageFont.truetype(name, int(round(size)))
            except OSError:
                continue
    except ImportError:
        return None
    return None


def _css(style: str) -> dict:
    out = {}
    for part in (style or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def _px(v, default=0.0) -> float:
    m = re.match(r"\s*([-\d.]+)", v or "")
    return float(m.group(1)) if m else default


def svg_texts(svg: str) -> dict:
    """Rendered labels of a draw.io SVG export, per cell id: [(text, x0, y0, x1, y1, source)] in SVG coordinates.
    draw.io writes HTML labels as <foreignObject> (anchor = padding-top / margin-left of the outer div, alignment =
    justify-content / align-items) followed by an <image> fallback that draw.io rendered itself: its box is the
    measured extent (source 'image'); without it the extent comes from font metrics (source 'metrics')."""
    root = ET.fromstring(svg)
    parent = {ch: p for p in root.iter() for ch in p}

    def owner(el):
        while el is not None:
            if el.tag == f"{SVG}g" and el.get("data-cell-id"):
                return el.get("data-cell-id")
            el = parent.get(el)
        return None

    out = {}
    for par in root.iter():
        kids = list(par)
        for k, el in enumerate(kids):
            if el.tag != f"{SVG}foreignObject":
                continue
            cid = owner(el)
            if not cid:
                continue
            divs = [d for d in el.iter() if d.tag.endswith("div")]
            if not divs:
                continue
            outer = _css(divs[0].get("style"))
            text = "".join(divs[-1].itertext()).strip()
            fs = _px(_css(divs[-1].get("style")).get("font-size"), 11.0)
            img = kids[k + 1] if k + 1 < len(kids) and kids[k + 1].tag == f"{SVG}image" else None
            if img is not None:
                x0, y0 = _px(img.get("x")), _px(img.get("y"))
                item = (text, x0, y0, x0 + _px(img.get("width")), y0 + _px(img.get("height")), "image")
            else:
                f = _font(fs)
                w = f.getlength(text) if f is not None else 0.6 * fs * len(text)
                h = 1.2 * fs * max(1, text.count("\n") + 1)
                x, y = _px(outer.get("margin-left")), _px(outer.get("padding-top"))
                jc, ai = outer.get("justify-content", ""), outer.get("align-items", "")
                x0 = x - w if "flex-end" in jc else x - w / 2 if "center" in jc else x
                y0 = y - h if "flex-end" in ai else y - h / 2 if "center" in ai else y
                item = (text, x0, y0, x0 + w, y0 + h, "metrics")
            out.setdefault(cid, []).append(item)
    for g in root.iter(f"{SVG}g"):
        cid = g.get("data-cell-id")
        if cid and cid not in out:
            for t in g.iter(f"{SVG}text"):
                s = "".join(t.itertext()).strip()
                try:
                    x, y = float(t.get("x", 0)), float(t.get("y", 0))
                except ValueError:            # relative ('50%') placements: the 'Text is not SVG' notice
                    continue
                fs = _px(t.get("font-size"), 11.0)
                f = _font(fs)
                w = f.getlength(s) if f is not None else 0.6 * fs * len(s)
                anchor = t.get("text-anchor", "start")
                x0 = x - w if anchor == "end" else x - w / 2 if anchor == "middle" else x
                out.setdefault(cid, []).append((s, x0, y - fs, x0 + w, y + 0.25 * fs, "metrics"))
    return out


def svg_offset(svg: str, drawio_text: str):
    """SVG minus drawing coordinates (draw.io translates the page on export), from the first point of every wire."""
    root = ET.fromstring(drawio_text)
    first = {}
    for c in root.iter("mxCell"):
        if c.get("edge") == "1":
            p = c.find("mxGeometry/mxPoint[@as='sourcePoint']")
            if p is not None:
                first[c.get("id")] = (float(p.get("x", 0)), float(p.get("y", 0)))
    sroot = ET.fromstring(svg)
    dx, dy = [], []
    for g in sroot.iter(f"{SVG}g"):
        cid = g.get("data-cell-id")
        if cid in first:
            for p in g.iter(f"{SVG}path"):
                m = re.match(r"\s*M\s*([-\d.]+)[ ,]+([-\d.]+)", p.get("d", ""))
                if m:
                    dx.append(float(m.group(1)) - first[cid][0])
                    dy.append(float(m.group(2)) - first[cid][1])
                    break
    if not dx:
        return None
    dx.sort()
    dy.sort()
    return dx[len(dx) // 2], dy[len(dy) // 2]


def calibrate(drawio_text: str, tol: float = 4.0):
    from oracles import drawio_runner as DR
    labs = drawio_labels(drawio_text)
    with tempfile.TemporaryDirectory() as td:
        src, dst = Path(td) / "a.drawio", Path(td) / "a.svg"
        src.write_text(drawio_text, encoding="utf-8")
        r = DR.export_svg(src, dst)
        if not r["ok"]:
            return {"ok": False, "error": r["log"][-300:]}
        svg = dst.read_text(encoding="utf-8")
    texts = svg_texts(svg)
    off = svg_offset(svg, drawio_text)
    if off is None:
        return {"ok": False, "error": "no wire to register the SVG translation"}
    rows = []
    for lb in labs:
        box = g3_box(lb["raw"], lb["style"], lb["geo"], lb["offset"])
        items = texts.get(lb["id"], [])
        if box is None or not items:
            rows.append({"id": lb["id"], "text": lb["text"][:40], "assessed": box is not None, "matched": bool(items)})
            continue
        t = items[0]
        m = (t[1] - off[0], t[2] - off[1], t[3] - off[0], t[4] - off[1])
        inside = m[0] >= box[0] - tol and m[1] >= box[1] - tol and m[2] <= box[2] + tol and m[3] <= box[3] + tol
        rows.append({"id": lb["id"], "text": lb["text"][:40], "assessed": True, "matched": True, "inside": inside,
                     "source": t[5], "box": [round(v, 1) for v in box], "svg": [round(v, 1) for v in m]})
    return {"ok": True, "rows": rows, "offset": off,
            "font": "DejaVu Sans (stand-in for Helvetica)" if _font(11) else "0.6 em rule"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("drawio", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tol", type=float, default=4.0)
    a = ap.parse_args(argv)
    n = k = 0
    with open(a.out, "w") as fh:
        for f in a.drawio:
            r = calibrate(Path(f).read_text(encoding="utf-8"), a.tol)
            r["file"] = f
            fh.write(json.dumps(r) + "\n")
            for row in r.get("rows", []):
                if row.get("inside") is not None:
                    n += 1
                    k += row["inside"]
    print(f"G3 boxes containing the draw.io SVG text extent within +-{a.tol:g} px: {k}/{n} "
          f"({k / max(1, n):.1%}; target >= 99%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
