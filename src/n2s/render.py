"""Fast SVG/PNG rendering of a geometric schematic (same primitives as the draw.io stencils).
Used for VLM critique / visual round-trip at scale; paper figures use the real draw.io export."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from .realize import _label_box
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
    W, H = x1 - x0 + 2 * margin, y1 - y0 + 2 * margin
    ox, oy = margin - x0, margin - y0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
           f'<rect width="100%" height="100%" fill="white"/><g transform="translate({ox},{oy})">']
    for w in sch.wires:
        pts = " ".join(f"{x},{y}" for x, y in w.pts)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="miter"/>')
    for (x, y, _) in sch.dots.values():
        out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{stroke}"/>')
    for inst in sch.insts.values():
        if inst.role == "helper":
            continue
        if inst.role == "netlabel":
            px, py = inst.pin_xy("t")
            anchor = "end" if inst.flipH else "start"
            dx = -3 if inst.flipH else 3
            ty = py + 12 if inst.flipV else py - 3
            out.append(f'<text x="{px + dx}" y="{ty}" font-size="11" font-family="Arial" text-anchor="{anchor}">{escape(inst.label)}</text>')
            continue
        out.append(svg_symbol(inst.sym, inst.x, inst.y, inst.flipH, inst.flipV, stroke=stroke))
        lb = _label_box(inst)
        if lb and inst.label:
            n = inst.sym.name
            if inst.role == "device" and (n.endswith("_h") or n.startswith("sub_")):
                anchor, tx = "middle", (lb[0] + lb[2]) / 2
            elif inst.role in ("vdd", "gnd"):
                anchor, tx = "middle", (lb[0] + lb[2]) / 2
            elif (inst.role == "device" and inst.flipH) or (inst.role == "port" and not inst.flipH):
                anchor, tx = "end", lb[2]
            else:
                anchor, tx = "start", lb[0] + 2
            ty = (lb[1] + lb[3]) / 2 + 4
            fs = 11 if inst.role in ("vdd", "gnd") else 12
            out.append(f'<text x="{tx}" y="{ty}" font-size="{fs}" font-family="Arial" text-anchor="{anchor}">{escape(inst.label)}</text>')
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
