"""Render a SAVED xschem .sch (round 6) to SVG/PNG: what the model reviews and what the deck shows.

The picture is drawn from the file's own records (instances through their .sym definitions, wires, junctions), so the
image, the checked netlist and the delivered file are the same drawing; the .sch sha256 is embedded in the SVG.
Junction dots: a wire end meeting >= 2 other wire ends / pins, or touching another wire's interior (T junction).
"""
from __future__ import annotations

import hashlib
import re
import math
from html import escape
from pathlib import Path

from .read import CHAR_W, LINE_PITCH, read_sch, text_box, text_items

STROKE = "#000000"
WIRE = "#1a1a1a"
NOTE_NET = "#1f5fbf"


def junctions(doc) -> list:
    ends = {}
    for w in doc.wires:
        for p in ((w.x1, w.y1), (w.x2, w.y2)):
            ends[p] = ends.get(p, 0) + 1
    pins = {}
    for i in doc.insts:
        for p in i.pins().values():
            pins[(round(p[0], 3), round(p[1], 3))] = pins.get((round(p[0], 3), round(p[1], 3)), 0) + 1
    dots = set()
    for p, k in ends.items():
        kk = k + pins.get((round(p[0], 3), round(p[1], 3)), 0)
        interior = 0
        for w in doc.wires:
            if _interior(p, (w.x1, w.y1), (w.x2, w.y2)):
                interior += 1
        if kk >= 3 or (interior and kk + 2 * interior >= 3):
            dots.add(p)
    # a pin on a wire's interior is a junction as well
    for p in pins:
        for w in doc.wires:
            if _interior(p, (w.x1, w.y1), (w.x2, w.y2)):
                dots.add(p)
    return sorted(dots)


def _interior(p, a, b, tol=1e-6) -> bool:
    (px, py), (ax, ay), (bx, by) = p, a, b
    if (abs(px - ax) < tol and abs(py - ay) < tol) or (abs(px - bx) < tol and abs(py - by) < tol):
        return False
    if abs(ax - bx) < tol:
        return abs(px - ax) < tol and min(ay, by) < py < max(ay, by)
    if abs(ay - by) < tol:
        return abs(py - ay) < tol and min(ax, bx) < px < max(ax, bx)
    return False


def _arc_path(cx, cy, r, a0, da, t):
    # xschem angles: degrees, counter-clockwise with y up -> in screen coords angle a maps to (cos a, -sin a)
    if abs(da) >= 359.9:
        c = t((cx, cy))
        return ("circle", c, r)
    pts = []
    n = max(6, int(abs(da) / 10))
    for k in range(n + 1):
        a = math.radians(a0 + da * k / n)
        pts.append(t((cx + r * math.cos(a), cy - r * math.sin(a))))
    return ("poly", pts)


def to_svg(doc, scale: float = 1.0, margin: float = 30, title: str = "", show_names: bool = True) -> str:
    els, xs, ys = [], [], []

    def grow(x0, y0, x1, y1):
        xs.extend([x0, x1])
        ys.extend([y0, y1])

    for w in doc.wires:
        els.append(f'<line x1="{w.x1}" y1="{w.y1}" x2="{w.x2}" y2="{w.y2}" stroke="{WIRE}" stroke-width="2" '
                   f'stroke-linecap="square"/>')
        grow(min(w.x1, w.x2), min(w.y1, w.y2), max(w.x1, w.x2), max(w.y1, w.y2))
    for inst in doc.insts:
        sd = inst.sd
        if sd is None:
            x, y = inst.x, inst.y
            els.append(f'<rect x="{x - 10}" y="{y - 10}" width="20" height="20" fill="none" stroke="red"/>')
            els.append(f'<text x="{x}" y="{y - 12}" font-size="10" fill="red">?{escape(inst.sym)}</text>')
            continue
        t = inst.t
        is_note = sd.type == "annotation"
        for x1, y1, x2, y2, dash in sd.lines:
            a, b = t((x1, y1)), t((x2, y2))
            els.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="{STROKE}" '
                       f'stroke-width="2"{" stroke-dasharray=" + chr(34) + "6 4" + chr(34) if dash else ""} '
                       f'stroke-linecap="round"/>')
            grow(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        for pts, fill in sd.polys:
            pp = [t(p) for p in pts]
            d = " ".join(f"{p[0]:.2f},{p[1]:.2f}" for p in pp)
            els.append(f'<polygon points="{d}" fill="{STROKE if fill else "none"}" stroke="{STROKE}" '
                       f'stroke-width="1.6" stroke-linejoin="round"/>')
            grow(min(p[0] for p in pp), min(p[1] for p in pp), max(p[0] for p in pp), max(p[1] for p in pp))
        for cx, cy, r, a0, da, fill in sd.arcs:
            a = _arc_path(cx, cy, r, a0, da if not inst.flip else da, t)
            if a[0] == "circle":
                c = a[1]
                els.append(f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{r}" fill="{STROKE if fill else "none"}" '
                           f'stroke="{STROKE}" stroke-width="2"/>')
                grow(c[0] - r, c[1] - r, c[0] + r, c[1] + r)
            else:
                d = " ".join(f"{p[0]:.2f},{p[1]:.2f}" for p in a[1])
                els.append(f'<polyline points="{d}" fill="none" stroke="{STROKE}" stroke-width="2"/>')
        for lines, x, y, al, size, pr in text_items(inst):
            color = NOTE_NET if (is_note and pr.get("slant")) else STROKE
            anchor = {"L": "start", "R": "end", "C": "middle"}[al]
            style = ' font-style="italic"' if pr.get("slant") else ""
            fam = "DejaVu Sans Mono, monospace" if pr.get("font") == "monospace" else "DejaVu Sans, Arial, sans-serif"
            for k, ln in enumerate(lines):
                if not ln.strip():
                    continue
                by = y + (k + 0.82) * LINE_PITCH * size
                els.append(f'<text x="{x:.2f}" y="{by:.2f}" font-size="{size:.2f}" font-family="{fam}" '
                           f'text-anchor="{anchor}" fill="{color}"{style}>{escape(ln)}</text>')
            grow(*text_box(lines, x, y, al, size))
    for (x, y) in junctions(doc):
        els.append(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{WIRE}"/>')
    if not xs:
        xs, ys = [0, 100], [0, 100]
    x0, y0, x1, y1 = min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin
    sha = hashlib.sha256(Path(doc.path).read_bytes()).hexdigest() if doc.path and Path(doc.path).exists() else ""
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{(x1 - x0) * scale:.0f}" height="{(y1 - y0) * scale:.0f}" '
            f'viewBox="{x0:.1f} {y0:.1f} {x1 - x0:.1f} {y1 - y0:.1f}">'
            f'<!-- n2s render of {escape(Path(doc.path).name if doc.path else "")} sha256={sha} -->'
            f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#ffffff"/>')
    if title:
        head += f'<text x="{x0 + 8}" y="{y0 + 16}" font-size="14" fill="#666">{escape(title)}</text>'
    return head + "".join(els) + "</svg>"


MAX_PNG_SIDE = 16000          # pixels; cairo's image surfaces stop at 32767 per side


def render_sch(sch_path, png=None, svg=None, width: int | None = None, scale: float = 2.0) -> dict:
    sch_path = Path(sch_path)
    doc = read_sch(sch_path)
    text = to_svg(doc)
    svg = Path(svg) if svg else sch_path.with_suffix(".svg")
    png = Path(png) if png else sch_path.with_suffix(".png")
    svg.write_text(text, encoding="utf-8")
    import cairosvg
    kw = {"output_width": width} if width else {"scale": scale}
    # round 6b (test run, cdb_rf_oscillator / no-brief ablation: a one-row plan drew 19099 x 326 units, i.e. a
    # 38000-pixel PNG, and cairo refused the surface - the job died instead of showing the model its drawing): the
    # picture is scaled down so that its longer side stays within MAX_PNG_SIDE pixels (the SVG keeps every detail)
    m = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', text[:400])
    if m:
        vw, vh = float(m.group(1)), float(m.group(2))
        if width:
            side = width * max(vw, vh) / max(vw, 1e-9)
            if side > MAX_PNG_SIDE:
                kw = {"output_width": max(1, int(width * MAX_PNG_SIDE / side))}
        elif max(vw, vh) * scale > MAX_PNG_SIDE:
            kw = {"scale": MAX_PNG_SIDE / max(vw, vh)}
    cairosvg.svg2png(bytestring=text.encode(), write_to=str(png), background_color="white", **kw)
    return {"png": str(png), "svg": str(svg), "sch_sha256": hashlib.sha256(sch_path.read_bytes()).hexdigest()}


__all__ = ["to_svg", "render_sch", "junctions"]
