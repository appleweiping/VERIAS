"""Schematic symbol library.

Every symbol is defined once in local pixel coordinates (grid = 10 px, all pins on grid points)
and is emitted (a) as a draw.io custom stencil (``shape=stencil(...)``) with *named* connection
constraints, so files stay editable in app.diagrams.net, and (b) as SVG for fast previews.

Orientation: symbols are never rotated; only mirrored (flipH / flipV), which keeps pin
positions on the grid and the mapping to draw.io unambiguous.
"""
from __future__ import annotations

import re

import base64
import urllib.parse
import zlib
from dataclasses import dataclass, field

GRID = 10


@dataclass
class Symbol:
    name: str
    w: int
    h: int
    pins: dict                                   # role -> (x, y) in local px
    prims: list = field(default_factory=list)    # drawing primitives (see _P helpers)
    label_xy: tuple = (0, 0)                     # local anchor for the instance label
    label_align: str = "left"

    def pin(self, role, x0=0, y0=0, flipH=False, flipV=False):
        px, py = self.pins[role]
        if flipH:
            px = self.w - px
        if flipV:
            py = self.h - py
        return (x0 + px, y0 + py)


# --- primitive helpers --------------------------------------------------------
def L(*pts):            # polyline (stroked)
    return ("line", pts)


def F(*pts):            # closed filled polygon
    return ("fill", pts)


def C(cx, cy, r, fill=False):
    return ("circle", (cx, cy, r, fill))


def T(x, y, s, size=12):
    return ("text", (x, y, s, size))


def A(pts_arcs):        # sequence for inductor bumps: list of ((x0,y0),(x1,y1)) semicircles bulging +x
    return ("arcs", pts_arcs)


# --- library ------------------------------------------------------------------
def _mos(kind: str, bulk: bool) -> Symbol:
    prims = [
        L((0, 30), (16, 30)),          # gate lead
        L((16, 16), (16, 44)),         # gate plate
        L((22, 14), (22, 46)),         # channel
        L((22, 18), (40, 18), (40, 0)),
        L((22, 42), (40, 42), (40, 60)),
    ]
    if kind == "nmos":
        pins = {"g": (0, 30), "d": (40, 0), "s": (40, 60)}
        prims.append(F((36, 42), (29, 38), (29, 46)))      # arrow out of source
    else:
        pins = {"g": (0, 30), "s": (40, 0), "d": (40, 60)}
        prims.append(F((24, 18), (31, 14), (31, 22)))      # arrow into channel
    if bulk:
        pins["b"] = (40, 30)
        prims.append(L((22, 30), (40, 30)))
    name = f"{kind}{4 if bulk else 3}"
    return Symbol(name, 40, 60, pins, prims, label_xy=(-4, 6), label_align="right")


def _jfet(kind: str) -> Symbol:
    """JFET in the MOS footprint (40x60): gate lead with arrow onto the channel; d top, s bottom."""
    prims = [L((0, 30), (22, 30)), L((22, 14), (22, 46)),
             L((22, 18), (40, 18), (40, 0)), L((22, 42), (40, 42), (40, 60))]
    if kind == "njfet":
        prims.append(F((22, 30), (15, 26), (15, 34)))      # arrow into the channel
    else:
        prims.append(F((8, 30), (15, 26), (15, 34)))       # arrow out of the channel
    return Symbol(kind, 40, 60, {"g": (0, 30), "d": (40, 0), "s": (40, 60)}, prims, label_xy=(-4, 6),
                  label_align="right")


def _switch() -> Symbol:
    """Voltage-controlled switch, horizontal: p left, n right, control cp on top, cn below (usually ground)."""
    prims = [L((0, 20), (18, 20)), L((18, 20), (40, 10)), L((42, 20), (60, 20)),
             L((30, 0), (30, 12)), L((30, 28), (30, 40))]
    return Symbol("switch", 60, 40, {"p": (0, 20), "n": (60, 20), "cp": (30, 0), "cn": (30, 40)}, prims,
                  label_xy=(30, -4), label_align="center")


def _bjt(kind: str) -> Symbol:
    prims = [L((0, 30), (18, 30)), L((18, 14), (18, 46))]
    if kind == "npn":
        pins = {"b": (0, 30), "c": (40, 0), "e": (40, 60)}
        prims += [L((18, 24), (40, 10), (40, 0)), L((18, 36), (40, 50), (40, 60)),
                  F((38.0, 48.7), (27.8, 47.0), (32.2, 40.3))]
    else:
        pins = {"b": (0, 30), "e": (40, 0), "c": (40, 60)}
        prims += [L((18, 24), (40, 10), (40, 0)), L((18, 36), (40, 50), (40, 60)),
                  F((20.0, 22.7), (25.8, 14.3), (30.2, 21.0))]
    return Symbol(kind, 40, 60, pins, prims, label_xy=(-4, 24), label_align="right")


def _two_terminal(kind: str, vertical: bool) -> Symbol:
    # draw vertically in a 20x60 box, then transpose for horizontal variants
    if kind == "res":
        prims = [L((10, 0), (10, 12), (17, 15), (3, 21), (17, 27), (3, 33), (17, 39), (3, 45), (10, 48), (10, 60))]
    elif kind == "cap":
        prims = [L((10, 0), (10, 26)), L((0, 26), (20, 26)), L((0, 34), (20, 34)), L((10, 34), (10, 60))]
    elif kind == "ind":
        prims = [L((10, 0), (10, 10)), A([((10, 10), (10, 20)), ((10, 20), (10, 30)), ((10, 30), (10, 40)), ((10, 40), (10, 50))]),
                 L((10, 50), (10, 60))]
    elif kind == "diode":
        prims = [L((10, 0), (10, 24)), F((2, 24), (18, 24), (10, 36)), L((2, 36), (18, 36)), L((10, 36), (10, 60))]
    else:
        raise ValueError(kind)
    roles = ("a", "k") if kind == "diode" else ("p", "n")
    if vertical:
        return Symbol(f"{kind}_v", 20, 60, {roles[0]: (10, 0), roles[1]: (10, 60)}, prims, label_xy=(24, 30))
    tp = [_transpose(p) for p in prims]
    return Symbol(f"{kind}_h", 60, 20, {roles[0]: (0, 10), roles[1]: (60, 10)}, tp, label_xy=(30, -4), label_align="center")


def _transpose(prim):
    kind, data = prim
    if kind in ("line", "fill"):
        return (kind, tuple((y, x) for x, y in data))
    if kind == "arcs":
        return (kind, [((a[1], a[0]), (b[1], b[0])) for a, b in data])
    if kind == "circle":
        cx, cy, r, f = data
        return (kind, (cy, cx, r, f))
    if kind == "text":
        x, y, s, size = data
        return (kind, (y, x, s, size))
    raise ValueError(kind)


def _source(kind: str) -> Symbol:
    prims = [L((20, 0), (20, 16)), C(20, 30, 14), L((20, 44), (20, 60))]
    if kind == "vsrc":
        prims += [T(20, 23, "+", 12), T(20, 39, "−", 12)]
    else:  # current flows p -> n through the source: arrow pointing down
        prims += [L((20, 21), (20, 39)), F((20, 41), (16, 34), (24, 34))]
    return Symbol(kind, 40, 60, {"p": (20, 0), "n": (20, 60)}, prims, label_xy=(-2, 30), label_align="right")


def _controlled(kind: str) -> Symbol:
    prims = [L((20, 0), (20, 16)), L((20, 16), (34, 30), (20, 44), (6, 30), (20, 16)), L((20, 44), (20, 60))]
    if kind in ("vcvs", "ccvs"):
        prims += [T(20, 26, "+", 10), T(20, 38, "−", 10)]
    else:
        prims += [L((20, 22), (20, 36)), F((20, 39), (17, 33), (23, 33))]
    pins = {"p": (20, 0), "n": (20, 60)}
    if kind in ("vcvs", "vccs"):
        pins.update({"cp": (0, 20), "cn": (0, 40)})
        prims += [L((0, 20), (4, 20)), L((0, 40), (4, 40)), T(6, 18, "+", 8), T(6, 44, "−", 8)]
    return Symbol(kind, 40, 60, pins, prims, label_xy=(36, 6))


GND = Symbol("gnd", 20, 20, {"t": (10, 0)},
             [L((10, 0), (10, 8)), L((0, 8), (20, 8)), L((4, 13), (16, 13)), L((8, 18), (12, 18))])
VDD = Symbol("vdd", 20, 20, {"t": (10, 20)}, [L((10, 20), (10, 8)), L((0, 8), (20, 8))], label_xy=(10, 2), label_align="center")
PORT = Symbol("port", 10, 10, {"t": (10, 5)}, [C(5, 5, 4)], label_xy=(-2, 5), label_align="right")


def _build_library():
    lib = {}
    for k in ("nmos", "pmos"):
        for b in (False, True):
            s = _mos(k, b)
            lib[s.name] = s
    for k in ("npn", "pnp"):
        lib[k] = _bjt(k)
    for k in ("njfet", "pjfet"):
        lib[k] = _jfet(k)
    lib["switch"] = _switch()
    for k in ("res", "cap", "ind", "diode"):
        for v in (True, False):
            s = _two_terminal(k, v)
            lib[s.name] = s
    for k in ("vsrc", "isrc"):
        lib[k] = _source(k)
    for k in ("vcvs", "vccs", "cccs", "ccvs"):
        lib[k] = _controlled(k)
    lib["gnd"], lib["vdd"], lib["port"] = GND, VDD, PORT
    return lib


LIB = _build_library()


_SUPPLY_PIN = re.compile(r"^(a|d)?(vdd|vcc|vpwr|vpos|vp|vplus|v\+|pwr|vdd\w*)$", re.I)
_GROUND_PIN = re.compile(r"^(a|d)?(vss|gnd|vee|vneg|vgnd|vn|vminus|v-|ground|0|vss\w*|gnd\w*)$", re.I)
_OUTPUT_PIN = re.compile(r"^(v?o(ut)?[pn+-]?\d*|q|qb|qn|y|z|out\w*|vout\w*|o)$", re.I)


def block_pin_side(name: str) -> str:
    """Side of a block pin from its name (analog-canvas cellPinSide / virtuoso-bridge pin-role convention):
    supplies on top, grounds at the bottom, outputs on the right, everything else (inputs, bias, control) left."""
    n = name.strip()
    if _SUPPLY_PIN.match(n):
        return "T"
    if _GROUND_PIN.match(n):
        return "B"
    if _OUTPUT_PIN.match(n):
        return "R"
    return "L"


def subckt_symbol(name: str, n_pins: int, pin_names=None, label: str | None = None) -> Symbol:
    """Generic box for sub-circuit / block instances.

    Without names (or with p0.. names) the pins split left/right as before. With interface names, each pin goes to
    the side its role implies (block_pin_side), pins on a 20-unit pitch, so op-amp/inverter/bias blocks read with
    inputs left, outputs right, supply on top and ground at the bottom."""
    names = list(pin_names) if pin_names else [f"p{i}" for i in range(n_pins)]
    if all(re.fullmatch(r"p\d+", x) for x in names):
        left = (n_pins + 1) // 2
        right = n_pins - left
        rows = max(left, right, 2)
        h = (rows + 1) * 20
        w = 60
        pins, prims = {}, [L((10, 0), (50, 0), (50, h), (10, h), (10, 0))]
        for i in range(left):
            y = 20 * (i + 1)
            pins[names[i]] = (0, y)
            prims.append(L((0, y), (10, y)))
        for j in range(right):
            y = 20 * (j + 1)
            pins[names[left + j]] = (w, y)
            prims.append(L((50, y), (60, y)))
        # the block name is carried by the cell label (stencil text would mirror under flipH)
        return Symbol(f"sub_{name}_{n_pins}", w, h, pins, prims, label_xy=(30, -4), label_align="center")
    sides = {"L": [], "R": [], "T": [], "B": []}
    for x in names:
        sides[block_pin_side(x)].append(x)
    if not sides["L"] and len(sides["R"]) > 1:   # all outputs: keep one on the left for readability
        sides["L"].append(sides["R"].pop(0))
    if not (sides["R"] or sides["T"] or sides["B"]) and len(sides["L"]) >= 3:
        # no side information (e.g. a centre-tapped inductor n1 n2 n3): three or more pins crowded on one edge
        # block each other's escapes (a rail marker on one covers the next), so split them like a generic block
        k = len(sides["L"]) // 2
        sides["R"], sides["L"] = sides["L"][-k:], sides["L"][:-k]
    rows = max(len(sides["L"]), len(sides["R"]), 1)
    cols = max(len(sides["T"]), len(sides["B"]), 1)
    h = (rows + 1) * 20
    bw = max(40, (cols + 1) * 20)
    if label:                                    # the name is written inside the box: make room for it
        bw = max(bw, 20 * -(-(7 * len(label) + 8) // 20))
    w = bw + 20                                  # 10-unit pin stubs left and right
    th = 10 if sides["T"] else 0
    pins, prims = {}, [L((10, th), (10 + bw, th), (10 + bw, th + h), (10, th + h), (10, th))]
    for i, x in enumerate(sides["L"]):
        y = th + 20 * (i + 1)
        pins[x] = (0, y)
        prims.append(L((0, y), (10, y)))
    for i, x in enumerate(sides["R"]):
        y = th + 20 * (i + 1)
        pins[x] = (w, y)
        prims.append(L((w - 10, y), (w, y)))
    for i, x in enumerate(sides["T"]):
        xx = 10 + 20 * (i + 1)
        pins[x] = (xx, 0)
        prims.append(L((xx, 0), (xx, th)))
    tot_h = th + h + (10 if sides["B"] else 0)
    for i, x in enumerate(sides["B"]):
        xx = 10 + 20 * (i + 1)
        pins[x] = (xx, tot_h)
        prims.append(L((xx, th + h), (xx, tot_h)))
    sig = "_".join(f"{k}{len(v)}" for k, v in sides.items())
    return Symbol(f"blk_{name}_{sig}_w{bw}", w, tot_h, pins, prims, label_xy=(w // 2, tot_h // 2), label_align="center")


# --- draw.io stencil emission ----------------------------------------------------
def _xml_attr(v) -> str:
    """An XML attribute value (inside double quotes)."""
    return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _xml_text(v) -> str:
    return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _stencil_xml(sym: Symbol) -> str:
    q = _xml_attr                         # names and roles may hold XML characters (bus bits: o<1>, b<3>)
    out = [f'<shape name="{q(sym.name)}" w="{sym.w}" h="{sym.h}" aspect="variable" strokewidth="inherit">', "<connections>"]
    for role, (x, y) in sym.pins.items():
        out.append(f'<constraint x="{x / sym.w:.6g}" y="{y / sym.h:.6g}" perimeter="0" name="{q(role)}"/>')
    out.append("</connections><foreground>")
    for kind, data in sym.prims:
        if kind in ("line", "fill"):
            pts = data
            seg = f'<move x="{pts[0][0]}" y="{pts[0][1]}"/>' + "".join(f'<line x="{x}" y="{y}"/>' for x, y in pts[1:])
            if kind == "fill":
                out.append(f'<fillcolor color="#000000"/><path>{seg}<close/></path><fillstroke/>')
            else:
                out.append(f"<path>{seg}</path><stroke/>")
        elif kind == "circle":
            cx, cy, r, fill = data
            out.append(f'<fillcolor color="{"#000000" if fill else "#ffffff"}"/>'
                       f'<ellipse x="{cx - r}" y="{cy - r}" w="{2 * r}" h="{2 * r}"/><fillstroke/>')
        elif kind == "arcs":
            for (x0, y0), (x1, y1) in data:
                r = max(abs(x1 - x0), abs(y1 - y0)) / 2
                sweep = 1
                out.append(f'<path><move x="{x0}" y="{y0}"/><arc rx="{r}" ry="{r}" x-axis-rotation="0" large-arc-flag="0" '
                           f'sweep-flag="{sweep}" x="{x1}" y="{y1}"/></path><stroke/>')
        elif kind == "text":
            x, y, s, size = data
            out.append(f'<fontsize size="{size}"/><text str="{q(s)}" x="{x}" y="{y}" align="center" valign="middle"/>')
    out.append("</foreground></shape>")
    return "".join(out)


def stencil_style(sym: Symbol) -> str:
    xml = _stencil_xml(sym)
    enc = urllib.parse.quote(xml, safe="-_.!~*'()")
    comp = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = comp.compress(enc.encode("ascii")) + comp.flush()
    return "shape=stencil(" + base64.b64encode(raw).decode("ascii") + ");"


def decode_stencil(style_value: str) -> str:
    """Inverse of stencil_style (used by the draw.io reader)."""
    b = base64.b64decode(style_value)
    xml = zlib.decompress(b, -15).decode("ascii")
    return urllib.parse.unquote(xml)


# --- SVG emission (fast previews) ------------------------------------------------
def svg_symbol(sym: Symbol, x0: float, y0: float, flipH=False, flipV=False, stroke="#000", sw=1.6) -> str:
    def tx(p):
        x, y = p
        if flipH:
            x = sym.w - x
        if flipV:
            y = sym.h - y
        return x0 + x, y0 + y

    parts = []
    for kind, data in sym.prims:
        if kind in ("line", "fill"):
            pts = " ".join(f"{a:.1f},{b:.1f}" for a, b in (tx(p) for p in data))
            if kind == "line":
                parts.append(f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>')
            else:
                parts.append(f'<polygon points="{pts}" fill="{stroke}" stroke="{stroke}" stroke-width="1"/>')
        elif kind == "circle":
            cx, cy, r, fill = data
            cx, cy = tx((cx, cy))
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{stroke if fill else "white"}" stroke="{stroke}" stroke-width="{sw}"/>')
        elif kind == "arcs":
            for a, b in data:
                (ax, ay), (bx, by) = tx(a), tx(b)
                r = max(abs(bx - ax), abs(by - ay)) / 2
                sweep = 1 if not (flipH ^ flipV) else 0
                parts.append(f'<path d="M{ax:.1f},{ay:.1f} A{r},{r} 0 0 {sweep} {bx:.1f},{by:.1f}" fill="none" stroke="{stroke}" stroke-width="{sw}"/>')
        elif kind == "text":
            x, y, s, size = data
            x, y = tx((x, y))
            parts.append(f'<text x="{x:.1f}" y="{y + size * 0.35:.1f}" font-size="{size}" text-anchor="middle" font-family="Arial">{_xml_text(s)}</text>')
    return "".join(parts)
