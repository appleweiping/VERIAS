"""Schematic symbol library.

Round 3 (WP-G) adds, under new names only: the railspec glyphs `vneg` and `body`, port direction glyphs
`port_in` / `port_out` / `port_inout`, K-dot windings `ind_v_k` / `ind_h_k`, '+'-marked oriented two-terminals
`<kind>_<v|h>_plus`, and `generic_symbol` (labelled N-pin box for opaque elements).

Every symbol is defined once in local pixel coordinates (grid = 10 px, all pins on grid points)
and is emitted (a) as a draw.io custom stencil (``shape=stencil(...)``) with *named* connection
constraints, so files stay editable in app.diagrams.net, and (b) as SVG for fast previews.

Orientation: symbols are never rotated; only mirrored (flipH / flipV), which keeps pin
positions on the grid and the mapping to draw.io unambiguous.
"""
from __future__ import annotations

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


def _bjt(kind: str) -> Symbol:
    prims = [L((0, 30), (18, 30)), L((18, 14), (18, 46))]
    if kind == "npn":
        pins = {"b": (0, 30), "c": (40, 0), "e": (40, 60)}
        prims += [L((18, 24), (40, 10), (40, 0)), L((18, 36), (40, 50), (40, 60)),
                  F((38, 49), (29, 47), (33, 41))]
    else:
        pins = {"b": (0, 30), "e": (40, 0), "c": (40, 60)}
        prims += [L((18, 24), (40, 10), (40, 0)), L((18, 36), (40, 50), (40, 60)),
                  F((20, 23), (29, 25), (25, 31))]
    return Symbol(kind, 40, 60, pins, prims, label_xy=(-4, 6), label_align="right")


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

# ---- round 3 (WP-G; I2 §3.5 railspec glyphs, I7 direction glyphs and K dots, I1 generic boxes) ----------------------
# negative supply: never the ground glyph (railspec row 'negsupply'); pin on top like GND, text below
VNEG = Symbol("vneg", 20, 20, {"t": (10, 0)}, [L((10, 0), (10, 10)), L((0, 10), (20, 10)), F((5, 12), (15, 12), (10, 19))])
# body (bulk-only) net (railspec row 'body', I6 R0): a 'tub' mark; its name is always shown; not a supply domain
BODY = Symbol("body", 20, 20, {"t": (10, 0)}, [L((10, 0), (10, 8)), L((2, 14), (2, 8), (18, 8), (18, 14))])
# declared port directions (I2 §3.7 item 5, I7 n2s_dir): pin on the right edge, like PORT; mirrored on the right side
PORT_IN = Symbol("port_in", 20, 10, {"t": (20, 5)}, [L((0, 0), (12, 0), (18, 5), (12, 10), (0, 10), (0, 0)), L((18, 5), (20, 5))],
                 label_xy=(-2, 5), label_align="right")
PORT_OUT = Symbol("port_out", 20, 10, {"t": (20, 5)}, [L((6, 0), (18, 0), (18, 10), (6, 10), (0, 5), (6, 0)), L((18, 5), (20, 5))],
                  label_xy=(-2, 5), label_align="right")
PORT_INOUT = Symbol("port_inout", 20, 10, {"t": (20, 5)},
                    [L((0, 5), (5, 0), (13, 0), (18, 5), (13, 10), (5, 10), (0, 5)), L((18, 5), (20, 5))],
                    label_xy=(-2, 5), label_align="right")
PORT_DIR = {None: "port", "in": "port_in", "out": "port_out", "inout": "port_inout"}
RAIL_GLYPHS = ("gnd", "vdd", "vneg", "body")          # rail glyph roles (railspec.GLYPHS)


def _marked(base: Symbol, name: str, extra) -> Symbol:
    return Symbol(name, base.w, base.h, dict(base.pins), list(base.prims) + list(extra), base.label_xy, base.label_align)


def _build_library():
    lib = {}
    for k in ("nmos", "pmos"):
        for b in (False, True):
            s = _mos(k, b)
            lib[s.name] = s
    for k in ("npn", "pnp"):
        lib[k] = _bjt(k)
    for k in ("res", "cap", "ind", "diode"):
        for v in (True, False):
            s = _two_terminal(k, v)
            lib[s.name] = s
    for k in ("vsrc", "isrc"):
        lib[k] = _source(k)
    for k in ("vcvs", "vccs", "cccs", "ccvs"):
        lib[k] = _controlled(k)
    lib["gnd"], lib["vdd"], lib["port"] = GND, VDD, PORT
    # round 3 additions (new names only: every round-2 symbol is unchanged)
    lib["vneg"], lib["body"] = VNEG, BODY
    lib["port_in"], lib["port_out"], lib["port_inout"] = PORT_IN, PORT_OUT, PORT_INOUT
    # K dot: the dotted (first) terminal 'p' of a coupled winding (oriented; I7 n2s_ind_dot)
    lib["ind_v_k"] = _marked(lib["ind_v"], "ind_v_k", [C(16, 4, 2, True)])
    lib["ind_h_k"] = _marked(lib["ind_h"], "ind_h_k", [C(4, 4, 2, True)])
    # '+' mark on the 'p' terminal of an oriented two-terminal (capacitor with ic=, branch-current reference)
    for k in ("res", "cap", "ind"):
        lib[f"{k}_v_plus"] = _marked(lib[f"{k}_v"], f"{k}_v_plus", [T(16, 8, "+", 10)])
        lib[f"{k}_h_plus"] = _marked(lib[f"{k}_h"], f"{k}_h_plus", [T(8, 2, "+", 10)])
    return lib


def _switch(kind: str) -> Symbol:
    """Round 6: a MOS used as a clocked switch, drawn as a switch (pins of nmos3/pmos3: d/s on the right edge, gate on
    the left), so placement, routing and netlisting are those of the transistor; only the glyph differs."""
    top = "d" if kind == "nmos" else "s"
    bot = "s" if kind == "nmos" else "d"
    prims = [L((40, 0), (40, 18)), L((40, 42), (40, 60)), L((40, 42), (29, 20)), C(40, 18, 2, True),
             C(40, 42, 2, True), L((0, 30), (14, 30)), L((18, 30), (22, 30)), L((26, 30), (31, 30))]
    if kind == "pmos":
        prims.append(C(16, 30, 3))
    return Symbol(f"{kind}_sw3", 40, 60, {"g": (0, 30), top: (40, 0), bot: (40, 60)}, prims, label_xy=(-4, 6),
                  label_align="right")


LIB = _build_library()
LIB["nmos_sw3"] = _switch("nmos")
LIB["pmos_sw3"] = _switch("pmos")
for _k in ("npn", "pnp"):                         # round 6: 4-terminal BJT (substrate pin s, bottom edge)
    _b = _bjt(_k)
    LIB[f"{_k}4"] = Symbol(f"{_k}4", 40, 60, {**_b.pins, "s": (20, 60)}, _b.prims + [L((20, 48), (20, 60))],
                           label_xy=_b.label_xy, label_align=_b.label_align)
for _k in ("nmos", "pmos"):                       # 4-terminal switch: bulk pin as on nmos4/pmos4
    _s = _switch(_k)
    LIB[f"{_k}_sw4"] = Symbol(f"{_k}_sw4", 40, 60, {**_s.pins, "b": (40, 30)}, _s.prims + [L((33, 30), (40, 30))],
                              label_xy=_s.label_xy, label_align=_s.label_align)
for _k in ("nmos", "pmos"):
    # round 6b (bulk audit: source-tied bulks wired as 4-terminal pins ran along the gate row and joined the facing
    # bulk pin of the mirrored twin): the body tied to its own source INSIDE the symbol - the textbook 'B tied to S'
    # picture. Pins of the 3-terminal MOS; the body lead turns into the source lead. The netlisted bulk is the net at
    # the symbol's source pin (extract / binding: '_bs3' shape semantics, house writer '@@s').
    _b = _mos(_k, False)
    _tie = L((22, 30), (40, 30), (40, 42)) if _k == "nmos" else L((22, 30), (40, 30), (40, 18))
    LIB[f"{_k}_bs3"] = Symbol(f"{_k}_bs3", 40, 60, dict(_b.pins), _b.prims + [_tie], label_xy=_b.label_xy,
                              label_align=_b.label_align)
SOURCE_BULK_SUFFIXES = ("_lt3", "_bs3")           # 3-pin MOS shapes whose bulk is the net at their source pin


def _switch_h(kind: str) -> Symbol:
    """Round 6b: a MOS clocked switch drawn HORIZONTALLY in a signal path (designer SC-filter convention: series
    switches lie in the path, shunt switches hang vertically): channel pins on the left / right edges (drain left for
    NMOS, source left for PMOS), gate (phase) at the bottom, text above like a horizontal two-terminal; the 4-terminal
    variant (sw_x4_h) has its bulk pin on the bottom edge right of the gate."""
    left = "d" if kind == "nmos" else "s"
    right = "s" if kind == "nmos" else "d"
    prims = [L((0, 20), (18, 20)), L((42, 20), (60, 20)), L((18, 20), (40, 9)), C(18, 20, 2, True), C(42, 20, 2, True),
             L((30, 23), (30, 18))]
    if kind == "pmos":
        prims += [C(30, 34, 3), L((30, 40), (30, 37)), L((30, 30), (30, 26))]
    else:
        prims += [L((30, 40), (30, 33)), L((30, 30), (30, 26))]
    return Symbol(f"sw_{kind[0]}3_h", 60, 40, {left: (0, 20), right: (60, 20), "g": (30, 40)}, prims,
                  label_xy=(30, -4), label_align="center")


LIB["sw_n3_h"] = _switch_h("nmos")                 # round 6b: horizontal switches (plan: symbol switch, orient h)
LIB["sw_p3_h"] = _switch_h("pmos")
for _k in ("nmos", "pmos"):                       # 4-terminal: bulk pin on the bottom edge right of the gate
    _s = _switch_h(_k)
    LIB[f"sw_{_k[0]}4_h"] = Symbol(f"sw_{_k[0]}4_h", 60, 40, {**_s.pins, "b": (50, 40)},
                                   _s.prims + [L((50, 40), (50, 26))], label_xy=_s.label_xy,
                                   label_align=_s.label_align)


def generic_symbol(tag: str, roles, labels=None) -> Symbol:
    """Labelled N-pin box for generic / black-box elements (B S W J Z T, E/G VALUE, empty .subckt; plan §2.2 'opaque
    elements ... drawn as labelled N-pin boxes'). Pins keyed by the device's pin roles, in order, split left/right on
    the 20 px grid; each pin's name is written inside the box (the box is never mirrored, so stencil text is safe)."""
    roles = list(roles)
    labels = list(labels) if labels is not None else roles
    n = len(roles)
    left = (n + 1) // 2
    right = n - left
    rows = max(left, right, 2)
    h = (rows + 1) * 20
    tw = max([len(str(s)) for s in labels] + [1])
    w = max(60, 20 + 10 * ((2 * 6 * tw + 9) // 10))
    w -= w % 20
    pins, prims = {}, [L((10, 0), (w - 10, 0), (w - 10, h), (10, h), (10, 0))]
    for i in range(left):
        y = 20 * (i + 1)
        pins[roles[i]] = (0, y)
        prims += [L((0, y), (10, y)), ("text", (14 + 3 * len(str(labels[i])), y, str(labels[i]), 8))]
    for j in range(right):
        y = 20 * (j + 1)
        r = roles[left + j]
        pins[r] = (w, y)
        prims += [L((w - 10, y), (w, y)), ("text", (w - 14 - 3 * len(str(labels[left + j])), y, str(labels[left + j]), 8))]
    return Symbol(f"gbox_{tag}_{n}_{w}", w, h, pins, prims, label_xy=(w // 2, -4), label_align="center")


def subckt_symbol(name: str, n_pins: int, pin_names=None) -> Symbol:
    """Generic box for unexpanded subcircuit instances: pins split left/right."""
    left = (n_pins + 1) // 2
    right = n_pins - left
    rows = max(left, right, 2)
    h = (rows + 1) * 20
    w = 60
    pins, prims = {}, [L((10, 0), (50, 0), (50, h), (10, h), (10, 0))]
    for i in range(left):
        y = 20 * (i + 1)
        pins[f"p{i}"] = (0, y)
        prims.append(L((0, y), (10, y)))
    for j in range(right):
        y = 20 * (j + 1)
        pins[f"p{left + j}"] = (w, y)
        prims.append(L((50, y), (60, y)))
    # the block name is carried by the cell label (stencil text would mirror under flipH)
    return Symbol(f"sub_{name}_{n_pins}", w, h, pins, prims, label_xy=(30, -4), label_align="center")


# --- draw.io stencil emission ----------------------------------------------------
def _stencil_xml(sym: Symbol) -> str:
    out = [f'<shape name="{sym.name}" w="{sym.w}" h="{sym.h}" aspect="variable" strokewidth="inherit">', "<connections>"]
    for role, (x, y) in sym.pins.items():
        out.append(f'<constraint x="{x / sym.w:.6g}" y="{y / sym.h:.6g}" perimeter="0" name="{role}"/>')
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
            out.append(f'<fontsize size="{size}"/><text str="{s}" x="{x}" y="{y}" align="center" valign="middle"/>')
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
            parts.append(f'<text x="{x:.1f}" y="{y + size * 0.35:.1f}" font-size="{size}" text-anchor="middle" font-family="Arial">{s}</text>')
    return "".join(parts)
