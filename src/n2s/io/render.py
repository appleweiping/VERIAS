"""Headless rendering of drawings (round 7).

    render(obj, out)            obj: Drawing | path to .sch | .asc | .json (Drawing.to_json); out: .svg or .png

Back ends
  * 'xschem': xschem's own picture of a .sch. SVG through `xschem -x --svg --plotfile` (no display at all); PNG through
    `xvfb-run xschem --png` when xvfb-run is installed, else xschem's SVG converted with CairoSVG. A Drawing is first
    written with the house symbols (io.xschem.write_xschem); this needs its pins to fit the house symbols.
  * 'python': a pure-Python SVG of any Drawing (references from other editors): wires, junction dots, devices as their
    ink box (or pin hull) with a stub to every pin and the name, ground / supply / port / net-label glyphs. PNG via
    CairoSVG.
  * 'auto' (default): .sch -> xschem; Drawing -> xschem when its pins fit the house symbols, else python;
    .asc / .json -> python.
Every path returns the written file path. Nothing needs a display.
"""
from __future__ import annotations

import hashlib
import re
import shutil
import tempfile
from html import escape
from pathlib import Path

from ..drawing import Drawing

STROKE = "#1a1a1a"
WIRE = "#1f4fbf"
LABEL = "#0b6e3a"
MAX_PNG_SIDE = 12000


class RenderError(RuntimeError):
    pass


# ============================================================================================ pure-Python SVG
def _pin_stub(px, py, box):
    """Point on the box boundary nearest to the pin (start of the pin's stub)."""
    x0, y0, x1, y1 = box
    if x0 <= px <= x1 and y0 <= py <= y1:
        return px, py
    return min(max(px, x0), x1), min(max(py, y0), y1)


def drawing_to_svg(dr: Drawing, scale: float = 2.0, margin: float | None = None, title: str = "",
                   show_roles: bool = True) -> str:
    """Pure-Python SVG of a Drawing (coordinates in the drawing's own units; y down)."""
    u = float(dr.unit or 10.0)
    margin = 4 * u if margin is None else margin
    sw = max(0.12 * u, 1.0)
    fs = 1.2 * u
    els = []
    xs, ys = [], []

    def grow(*pts):
        for x, y in pts:
            xs.append(x)
            ys.append(y)

    for w in dr.wires:
        pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in w.pts)
        els.append(f'<polyline points="{pts}" fill="none" stroke="{WIRE}" stroke-width="{sw:.2f}" '
                   f'stroke-linecap="square" stroke-linejoin="miter"><title>{escape(w.net)}</title></polyline>')
        grow(*w.pts)
    for d in dr.devices.values():
        pins = list(d.pins.values())
        if d.bbox:
            box = tuple(d.bbox)
        elif pins:
            box = (min(p.x for p in pins), min(p.y for p in pins), max(p.x for p in pins), max(p.y for p in pins))
        else:
            box = (d.x - u, d.y - u, d.x + u, d.y + u)
        # shrink the box inside the pin hull so stubs stay visible, keep a minimum body size
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        bw, bh = max(x1 - x0 - 1.2 * u, 1.6 * u), max(y1 - y0 - 1.2 * u, 1.6 * u)
        body = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
        els.append(f'<rect x="{body[0]:.2f}" y="{body[1]:.2f}" width="{bw:.2f}" height="{bh:.2f}" fill="#fafafa" '
                   f'stroke="{STROKE}" stroke-width="{sw:.2f}"><title>{escape(d.name)} {escape(d.kind)}</title></rect>')
        grow((body[0], body[1]), (body[2], body[3]))
        for r, p in d.pins.items():
            sx, sy = _pin_stub(p.x, p.y, body)
            els.append(f'<line x1="{sx:.2f}" y1="{sy:.2f}" x2="{p.x:.2f}" y2="{p.y:.2f}" stroke="{STROKE}" '
                       f'stroke-width="{sw:.2f}"/>')
            els.append(f'<circle cx="{p.x:.2f}" cy="{p.y:.2f}" r="{0.15 * u:.2f}" fill="{STROKE}"/>')
            if show_roles:
                ox = -0.5 * u if p.x > cx else 0.5 * u
                oy = -0.5 * u if p.y > cy else 0.9 * u
                anchor = "end" if p.x > cx else "start"
                tx, ty = _pin_stub(p.x, p.y, body)
                els.append(f'<text x="{tx + ox:.2f}" y="{ty + oy:.2f}" font-size="{0.8 * u:.2f}" fill="#777" '
                           f'text-anchor="{anchor}" font-family="DejaVu Sans, Arial">{escape(r)}</text>')
            grow((p.x, p.y))
        kind_txt = {"nmos": "N", "pmos": "P", "npn": "NPN", "pnp": "PNP", "res": "R", "cap": "C", "ind": "L",
                    "diode": "D", "vsrc": "V", "isrc": "I"}.get(d.kind, d.kind[:3].upper())
        els.append(f'<text x="{cx:.2f}" y="{cy + 0.4 * fs:.2f}" font-size="{fs:.2f}" text-anchor="middle" '
                   f'fill="{STROKE}" font-family="DejaVu Sans, Arial">{escape(kind_txt)}</text>')
        if bw > 1.5 * bh:                               # horizontal part: name above the body
            els.append(f'<text x="{cx:.2f}" y="{body[1] - 0.4 * u:.2f}" font-size="{fs:.2f}" fill="{STROKE}" '
                       f'text-anchor="middle" font-family="DejaVu Sans, Arial">{escape(d.name)}</text>')
            grow((cx - 0.3 * fs * len(d.name), body[1] - fs - 0.4 * u))
        else:
            nx = body[2] + 0.4 * u
            els.append(f'<text x="{nx:.2f}" y="{body[1] + fs:.2f}" font-size="{fs:.2f}" fill="{STROKE}" '
                       f'font-family="DejaVu Sans, Arial">{escape(d.name)}</text>')
            grow((nx + 0.6 * fs * len(d.name), body[1]))
    for x, y, _net in dr.junctions:
        els.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{0.35 * u:.2f}" fill="{WIRE}"/>')
    for lab in dr.labels:
        x, y = lab.x, lab.y
        t = escape(lab.text or lab.net)
        if lab.kind == "ground":
            g = [((x, y), (x, y + 0.8 * u)), ((x - u, y + 0.8 * u), (x + u, y + 0.8 * u)),
                 ((x - 0.6 * u, y + 1.3 * u), (x + 0.6 * u, y + 1.3 * u)),
                 ((x - 0.2 * u, y + 1.8 * u), (x + 0.2 * u, y + 1.8 * u))]
            for (a, b) in g:
                els.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" '
                           f'stroke="{LABEL}" stroke-width="{sw:.2f}"/>')
            if lab.net and lab.net != "0":
                els.append(f'<text x="{x + 1.2 * u:.2f}" y="{y + 2.2 * u:.2f}" font-size="{fs:.2f}" fill="{LABEL}" '
                           f'font-family="DejaVu Sans, Arial">{t}</text>')
            grow((x - u, y), (x + u, y + 2 * u))
        elif lab.kind == "power":
            els.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{x:.2f}" y2="{y - 1.2 * u:.2f}" stroke="{LABEL}" '
                       f'stroke-width="{sw:.2f}"/>')
            els.append(f'<line x1="{x - u:.2f}" y1="{y - 1.2 * u:.2f}" x2="{x + u:.2f}" y2="{y - 1.2 * u:.2f}" '
                       f'stroke="{LABEL}" stroke-width="{sw:.2f}"/>')
            els.append(f'<text x="{x:.2f}" y="{y - 1.6 * u:.2f}" font-size="{fs:.2f}" fill="{LABEL}" '
                       f'text-anchor="middle" font-family="DejaVu Sans, Arial">{t}</text>')
            grow((x - u, y - 3 * u), (x + u, y))
        elif lab.kind == "port":
            h = 0.5 * u
            pts = [(x, y), (x - h, y - h), (x - 2.2 * u, y - h), (x - 2.2 * u, y + h), (x - h, y + h)]
            els.append(f'<polygon points="{" ".join(f"{a:.2f},{b:.2f}" for a, b in pts)}" fill="#fff4d6" '
                       f'stroke="{LABEL}" stroke-width="{sw:.2f}"/>')
            els.append(f'<text x="{x - 2.5 * u:.2f}" y="{y + 0.4 * fs:.2f}" font-size="{fs:.2f}" fill="{LABEL}" '
                       f'text-anchor="end" font-family="DejaVu Sans, Arial">{t}</text>')
            grow((x - 2.5 * u - 0.6 * fs * len(t), y - u), (x, y + u))
        else:
            els.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{0.2 * u:.2f}" fill="none" stroke="{LABEL}" '
                       f'stroke-width="{sw / 2:.2f}"/>')
            els.append(f'<text x="{x + 0.3 * u:.2f}" y="{y - 0.3 * u:.2f}" font-size="{fs:.2f}" fill="{LABEL}" '
                       f'font-family="DejaVu Sans, Arial">{t}</text>')
            grow((x, y - fs), (x + 0.3 * u + 0.6 * fs * len(t), y))
    for k in getattr(dr, "couplings", None) or []:        # mutual inductance annotations, as n2s_k.sym draws them
        x, y = float(k.x), float(k.y)
        for bx in (x, x + 5.0):
            els.append(f'<line x1="{bx:.2f}" y1="{y - u:.2f}" x2="{bx:.2f}" y2="{y + u:.2f}" stroke="{STROKE}" '
                       f'stroke-width="{sw:.2f}"/>')
        t = escape(f"{k.name} {' '.join(k.inductors)} k={k.value}")
        els.append(f'<text x="{x + 12.0:.2f}" y="{y + 0.4 * fs:.2f}" font-size="{fs:.2f}" fill="{STROKE}" '
                   f'font-family="DejaVu Sans, Arial">{t}</text>')
        grow((x, y - u), (x + 12.0 + 0.6 * fs * len(t), y + u))
    if not xs:
        xs, ys = [0.0, 10 * u], [0.0, 10 * u]
    X0, Y0, X1, Y1 = min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin
    if title:
        els.append(f'<text x="{X0 + u:.2f}" y="{Y0 + fs * 1.2:.2f}" font-size="{fs:.2f}" fill="#666" '
                   f'font-family="DejaVu Sans, Arial">{escape(title)}</text>')
    W, H = X1 - X0, Y1 - Y0
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * scale:.0f}" height="{H * scale:.0f}" '
            f'viewBox="{X0:.2f} {Y0:.2f} {W:.2f} {H:.2f}"><!-- n2s drawing render: {escape(dr.name)} -->'
            f'<rect x="{X0:.2f}" y="{Y0:.2f}" width="{W:.2f}" height="{H:.2f}" fill="#ffffff"/>')
    return head + "".join(els) + "</svg>\n"


# ============================================================================================ PNG conversion
def svg_to_png(svg_text: str, out_png, scale: float = 1.0) -> Path:
    import cairosvg
    m = re.search(r'width="([\d.]+)" height="([\d.]+)"', svg_text[:600])
    kw = {"scale": scale}
    if m:
        side = max(float(m.group(1)), float(m.group(2))) * scale
        if side > MAX_PNG_SIDE:
            kw = {"scale": scale * MAX_PNG_SIDE / side}
    cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), write_to=str(out_png), background_color="white", **kw)
    return Path(out_png)


# ============================================================================================ xschem pictures
_PIN_SQUARE = re.compile(r'<path class="l5" d="M([-\d.]+) ([-\d.]+)L([-\d.]+) \2L\3 ([-\d.]+)L\1 \4L\1 \2z"/>\n?')


def clean_xschem_svg(text: str, keep_pins: bool = False) -> str:
    """xschem SVG print: drop the pin squares (small layer-5 boxes) unless keep_pins, white background."""
    if not keep_pins:
        def drop(m):
            x1, y1, x2, y2 = (float(m.group(i)) for i in (1, 2, 3, 4))
            return "" if abs(abs(x2 - x1) - abs(y2 - y1)) < 0.5 and abs(x2 - x1) < 40 else m.group(0)
        text = _PIN_SQUARE.sub(drop, text)
    return text


def _sch_size(sch_path, scale: float, extra_dirs=()) -> tuple:
    """Picture size (px) for a .sch: its extent (instances and wires) times `scale`, clamped to [600, 4000]."""
    from .xschem import read_sch
    doc = read_sch(sch_path, extra_dirs)
    xs, ys = [], []
    for w in doc.wires:
        xs += [w.x1, w.x2]
        ys += [w.y1, w.y2]
    for inst in doc.insts:
        x0, y0, x1, y1 = inst.bbox()
        xs += [x0, x1]
        ys += [y0, y1]
    if not xs:
        return (800, 600)
    w, h = max(xs) - min(xs) + 120, max(ys) - min(ys) + 120
    k = scale
    if max(w, h) * k > 4000:
        k = 4000 / max(w, h)
    if max(w, h) * k < 600:
        k = 600 / max(w, h)
    return (max(200, int(w * k)), max(200, int(h * k)))


def render_sch(sch_path, out, extra_dirs=(), timeout: float = 90, via: str = "auto", keep_pins: bool = False,
               scale: float = 2.0, size: tuple | None = None) -> Path:
    """xschem's own picture of a .sch, headless. out: .svg or .png.

    via='xvfb' (default when xvfb-run exists): `xschem print svg|png <out> W H` in an xschem under a virtual X server
    (real font metrics); via='batch': `xschem -x --svg` without any X server (xschem estimates text widths), PNG by
    CairoSVG. Pin squares are hidden unless keep_pins."""
    from .xschem import XschemError, _brace, run_xschem
    sch_path, out = Path(sch_path).resolve(), Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    fmt = out.suffix.lower().lstrip(".")
    rc_extra = () if keep_pins else ("set enable_layer(5) 0",)
    W, H = size or _sch_size(sch_path, scale, extra_dirs)
    use_xvfb = via == "xvfb" or (via == "auto" and shutil.which("xvfb-run"))
    if use_xvfb:
        td = Path(tempfile.mkdtemp(prefix="n2s_pr_"))
        try:
            script = td / "print.tcl"
            script.write_text(f"xschem load {_brace(sch_path)}\nxschem zoom_full\n"
                              f"xschem print {fmt} {_brace(out)} {W} {H}\nxschem exit closewindow force\n",
                              encoding="utf-8")
            if out.exists():
                out.unlink()
            rc, log, td2 = run_xschem(["--script", str(script)], sch_path.parent, extra_dirs, timeout, xvfb=True,
                                      rc_extra=rc_extra)
            shutil.rmtree(td2, ignore_errors=True)
        finally:
            shutil.rmtree(td, ignore_errors=True)
        if out.exists() and out.stat().st_size > 0:
            if fmt == "svg":
                _stamp_svg(out, sch_path, keep_pins)
            return out
        if via == "xvfb":
            raise XschemError(f"xschem {fmt} print failed (rc={rc}): {log[-400:]}")
    svg = out if fmt == "svg" else out.with_suffix(".n2s_tmp.svg")
    rc, log, td = run_xschem(["-x", "--svg", "--plotfile", str(svg), str(sch_path)], sch_path.parent, extra_dirs,
                             timeout, rc_extra=rc_extra)
    shutil.rmtree(td, ignore_errors=True)
    if not svg.exists() or svg.stat().st_size == 0:
        raise XschemError(f"xschem SVG export failed (rc={rc}): {log[-400:]}")
    text = _stamp_svg(svg, sch_path, keep_pins)
    if fmt == "png":
        svg_to_png(text, out, scale=max(W / 1000.0, 0.5))
        svg.unlink(missing_ok=True)
    return out


def _stamp_svg(svg: Path, sch_path: Path, keep_pins: bool) -> str:
    text = clean_xschem_svg(svg.read_text(encoding="utf-8", errors="replace"), keep_pins)
    sha = hashlib.sha256(sch_path.read_bytes()).hexdigest()
    text = text.replace(">", f"><!-- n2s render of {escape(sch_path.name)} sha256={sha} -->", 1)
    svg.write_text(text, encoding="utf-8")
    return text


# ============================================================================================ entry point
def _load(obj):
    if isinstance(obj, Drawing):
        return obj, None
    p = Path(obj)
    suf = p.suffix.lower()
    if suf == ".sch":
        return None, p
    if suf == ".asc":
        from .ltspice import read_ltspice
        return read_ltspice(p), None
    if suf == ".json":
        return Drawing.from_json(p.read_text(encoding="utf-8")), None
    raise RenderError(f"cannot render {obj!r} (Drawing, .sch, .asc or .json expected)")


def render(obj, out, backend: str = "auto", extra_dirs=(), scale: float = 2.0, title: str = "",
           circuit=None, timeout: float = 90) -> Path:
    """Render a Drawing / .sch / .asc / .json drawing to out (.svg or .png) without a display; returns out."""
    out = Path(out)
    if out.suffix.lower() not in (".svg", ".png"):
        raise RenderError(f"output must be .svg or .png, not {out.suffix!r}")
    out.parent.mkdir(parents=True, exist_ok=True)
    dr, sch = _load(obj)
    if sch is not None:
        if backend == "python":
            from .xschem import read_xschem
            dr, sch = read_xschem(sch, extra_dirs), None
        else:
            return render_sch(sch, out, extra_dirs, timeout, scale=scale)
    if backend in ("auto", "xschem"):
        from .xschem import GeometryMismatch, find_xschem, write_xschem
        if find_xschem():
            td = Path(tempfile.mkdtemp(prefix="n2s_rd_"))
            try:
                try:
                    p = write_xschem(dr, td / f"{re.sub(r'[^A-Za-z0-9_]', '_', dr.name or 'drawing')}.sch", circuit)
                except GeometryMismatch:
                    if backend == "xschem":
                        raise
                    p = None
                if p is not None:
                    return render_sch(p, out, extra_dirs, timeout, scale=scale)
            finally:
                shutil.rmtree(td, ignore_errors=True)
        elif backend == "xschem":
            raise RenderError("xschem not found")
    svg = drawing_to_svg(dr, scale=scale, title=title)
    if out.suffix.lower() == ".svg":
        out.write_text(svg, encoding="utf-8")
        return out
    return svg_to_png(svg, out)


__all__ = ["render", "render_sch", "drawing_to_svg", "svg_to_png", "clean_xschem_svg", "RenderError"]
