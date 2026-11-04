"""Fast SVG/PNG rendering of a geometric schematic (same primitives as the draw.io stencils).
Used for VLM critique / visual round-trip at scale; paper figures use the real draw.io export.

Round 3 (WP-G): one <text> element per text line (multi-line device text, legend / directives / alias blocks) at the
positions realize.text_lines gives; containers as titled boxes, boundary ports as small squares. A drawing with one-line
labels and no containers renders byte-identically to round 2."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from .realize import TEXT_ROLES, _label_box, text_lines
from .schematic import Schematic
from .symbols import svg_symbol

DRAWIO = "/media/lenovo/data2/netlist2schematic/tools/drawio-app/drawio"


def to_svg(sch: Schematic, margin=30, stroke="#000") -> str:
    x0, y0, x1, y1 = sch.bounds()
    # include label boxes in bounds
    for inst in sch.insts.values():
        lb = _label_box(inst)
        if lb:
            x0, y0, x1, y1 = min(x0, lb[0]), min(y0, lb[1]), max(x1, lb[2]), max(y1, lb[3])
    for cont in sch.containers.values():
        x0, y0 = min(x0, cont.x), min(y0, cont.y)
        x1, y1 = max(x1, cont.x + cont.w), max(y1, cont.y + cont.h)
    W, H = x1 - x0 + 2 * margin, y1 - y0 + 2 * margin
    ox, oy = margin - x0, margin - y0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
           f'<rect width="100%" height="100%" fill="white"/><g transform="translate({ox},{oy})">']
    for cont in sch.containers.values():
        out.append(f'<rect x="{cont.x}" y="{cont.y}" width="{cont.w}" height="{cont.h}" fill="none" stroke="#777" '
                   f'stroke-width="1"/><line x1="{cont.x}" y1="{cont.y + 20}" x2="{cont.x + cont.w}" y2="{cont.y + 20}" '
                   f'stroke="#777" stroke-width="1"/><text x="{cont.x + cont.w / 2}" y="{cont.y + 14}" font-size="11" '
                   f'font-family="Arial" text-anchor="middle" fill="#555">{escape(cont.label)}</text>')
    for w in sch.wires:
        pts = " ".join(f"{x},{y}" for x, y in w.pts)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="miter"/>')
    for (x, y, _) in sch.dots.values():
        out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{stroke}"/>')
    for h in sch.hports.values():
        out.append(f'<rect x="{h.x - 3}" y="{h.y - 3}" width="6" height="6" fill="white" stroke="{stroke}" stroke-width="1"/>')
    for inst in sch.insts.values():
        if inst.role == "helper":
            continue
        if inst.role == "netlabel":
            px, py = inst.pin_xy("t")
            # round 7 (generality): the text side follows the anchor's position in the label box, as the draw.io writer
            # encodes it (n2s.drawio: align right when the anchor is in the right half, top when in the upper half).
            # A label read back from a file has flipH / flipV False, so the flags drew right-aligned labels from their
            # anchor INTO the device (gate / drain stub labels over symbols and parameter text in the previews)
            sw, sh = inst.sym.w or 0, inst.sym.h or 0
            right = (px - inst.x) > sw / 2 if sw else inst.flipH
            top = (py - inst.y) < sh / 2 if sh else inst.flipV
            anchor = "end" if right else "start"
            dx = -3 if right else 3
            ty = py + 12 if top else py - 3
            out.append(f'<text x="{px + dx}" y="{ty}" font-size="11" font-family="Arial" text-anchor="{anchor}">{escape(inst.label)}</text>')
            continue
        if inst.role == "annot" and (inst.attrs or {}).get("n2s_annot") == "net":   # node name (n2s.net_annotations)
            from .net_annotations import COLOR, FONT_PX
            out.append(f'<text x="{inst.x}" y="{inst.y + 0.85 * 1.2 * FONT_PX:.1f}" font-size="{FONT_PX:g}" '
                       f'font-family="Arial" font-style="italic" fill="{COLOR}">{escape(inst.label)}</text>')
            continue
        if inst.role in TEXT_ROLES:
            out.append(f'<rect x="{inst.x}" y="{inst.y}" width="{inst.sym.w}" height="{inst.sym.h}" fill="none" '
                       f'stroke="#999" stroke-width="0.8"/>')
            for tx, ty, s, anchor in text_lines(inst):
                out.append(f'<text x="{tx}" y="{ty}" font-size="11" font-family="Arial" text-anchor="{anchor}">{escape(s)}</text>')
            continue
        out.append(svg_symbol(inst.sym, inst.x, inst.y, inst.flipH, inst.flipV, stroke=stroke))
        fs = 11 if inst.role in ("vdd", "gnd", "vneg", "body") else 12
        for tx, ty, s, anchor in text_lines(inst):
            out.append(f'<text x="{tx}" y="{ty}" font-size="{fs}" font-family="Arial" text-anchor="{anchor}">{escape(s)}</text>')
    out.append("</g></svg>")
    return "".join(out)


def to_png(sch: Schematic, scale: float = 1.5) -> bytes:
    svg = to_svg(sch)
    try:
        import cairosvg
        return cairosvg.svg2png(bytestring=svg.encode(), scale=scale)
    except Exception:  # noqa: BLE001  -> fall back to draw.io CLI on an SVG-free path
        from .drawio import to_drawio
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "s.drawio"
            dst = Path(td) / "s.png"
            src.write_text(to_drawio(sch), encoding="utf-8")
            subprocess.run(["xvfb-run", "-a", DRAWIO, "--no-sandbox", "--disable-gpu", "-x", "-f", "png",
                            "-s", str(scale), "-b", "10", "-o", str(dst), str(src)],
                           capture_output=True, timeout=300)
            return dst.read_bytes()
