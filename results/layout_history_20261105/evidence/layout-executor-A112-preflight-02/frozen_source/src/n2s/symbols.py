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
        # Explicit substrate variants: preserve the legacy C/B/E geometry and
        # keep the independent S lead clear of every internal transistor stroke.
        base = lib[k]
        lib[k + "4"] = Symbol(k + "4", base.w, base.h, {**base.pins, "s": (40, 30)},
                               list(base.prims) + [L((34, 30), (40, 30)), T(35, 25, "S", 7)],
                               label_xy=base.label_xy, label_align=base.label_align)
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


LIB = _build_library()


# --- round 5: designer glyphs (ALIGN review) ------------------------------------------------------------------------
def _switch(kind: str, bulk: bool) -> Symbol:
    """A MOS drawn as a switch (switched-capacitor style: the official ALIGN drawings): same footprint and pin roles as
    the MOS symbol (d top, s bottom, g left), an open blade between two contacts; the device stays a MOS (n2s_kind),
    so the certificate checks it like any transistor."""
    prims = [L((40, 0), (40, 20)), L((40, 40), (40, 60)), L((40, 40), (28, 21)),
             C(40, 20, 2, True), C(40, 40, 2, True),
             L((0, 30), (8, 30)), L((12, 30), (16, 30)), L((20, 30), (24, 30)), L((28, 30), (33, 30))]
    if kind == "pmos":
        prims.append(C(30, 25, 3, False))
    if kind == "nmos":
        pins = {"g": (0, 30), "d": (40, 0), "s": (40, 60)}
    else:
        pins = {"g": (0, 30), "s": (40, 0), "d": (40, 60)}
    if bulk:
        pins["b"] = (40, 30)     # bulk lead from the blade's pivot side (4-terminal variant)
        prims.append(L((44, 30), (40, 30)))
    name = f"{kind}_sw{4 if bulk else 3}"
    return Symbol(name, 40, 60, pins, prims, label_xy=(-4, 6), label_align="right")


def _switch_h(kind: str, bulk: bool) -> Symbol:
    """Round 5 (review 2): a switch in a horizontal signal chain (switched-capacitor drawings: the official ALIGN SC
    filters draw series switches horizontally). Leads at the height of the horizontal two-terminals (cap_h / res_h:
    pins at y 10, so a chain of switches and capacitors is one straight line); drain left, source right (the drawing
    may mirror it); gate at the bottom centre (its phase label hangs below), bulk at the bottom right; the device
    name sits above the body. The device stays a MOS (n2s_kind) and is certified like any transistor."""
    prims = [L((0, 10), (20, 10)), L((40, 10), (60, 10)), L((20, 10), (39, 21)),
             C(20, 10, 2, True), C(40, 10, 2, True), L((30, 40), (30, 36)), L((30, 32), (30, 28))]
    if kind == "pmos":
        prims.append(C(30, 24, 3, False))
    else:
        prims.append(L((30, 24), (30, 20)))
    pins = {"d": (0, 10), "s": (60, 10), "g": (30, 40)} if kind == "nmos" else {"s": (0, 10), "d": (60, 10), "g": (30, 40)}
    if bulk:
        pins["b"] = (60, 40)         # bottom-right corner, clear of the gate's phase label; the name text above
        prims.append(L((60, 40), (60, 30), (56, 30)))
    name = f"sw_{kind}{4 if bulk else 3}_h"
    return Symbol(name, 60, 40, pins, prims, label_xy=(30, -4), label_align="center")


for _k in ("nmos", "pmos"):
    for _b in (False, True):
        _s = _switch(_k, _b)
        LIB[_s.name] = _s
        _s = _switch_h(_k, _b)
        LIB[_s.name] = _s
# device kind of every round-5 shape (binding.shape_kind / extract.sym_kind consult this registry)
SHAPE_KIND = {"nmos_sw3": "nmos", "nmos_sw4": "nmos", "pmos_sw3": "pmos", "pmos_sw4": "pmos",
              "sw_nmos3_h": "nmos", "sw_nmos4_h": "nmos", "sw_pmos3_h": "pmos", "sw_pmos4_h": "pmos"}



# --- round 6: ALIGN primitive cells (docs/sphinx_docs/source/images/primitives.png) ---------------------------------
def _mos_lt3(kind: str) -> Symbol:
    """A MOS whose bulk is tied to its own source, drawn 3-terminal as ALIGN draws its primitives: the 3-terminal
    symbol plus the body line from the channel joined to the source lead inside the symbol. The shape name ends in
    '_lt3', which the readers (extract, binding) take as 'bulk = source' (the LTspice 3-terminal semantics), so the
    drawing stays complete without a bulk wire."""
    base = LIB[f"{kind}3"]
    if kind == "nmos":      # source lead at the bottom (y 42); the arrow occupies x 29..36
        tie = [L((22, 30), (26, 30), (26, 42))]
    else:                   # source lead at the top (y 18); the arrow occupies x 24..31
        tie = [L((22, 30), (35, 30), (35, 18))]
    return Symbol(f"{kind}_lt3", base.w, base.h, dict(base.pins), list(base.prims) + tie, base.label_xy,
                  base.label_align)


for _k in ("nmos", "pmos"):
    _s = _mos_lt3(_k)
    LIB[_s.name] = _s
    SHAPE_KIND[_s.name] = _k
# vertical pin terminals: a pin hanging at the end of a drain lead (above it) or a source lead (below it); the name
# is written right of the circle (realize places them mirrored, as a right-side port)
PORT_UP = Symbol("port_up", 10, 10, {"t": (5, 10)}, [C(5, 5, 4)], label_xy=(-2, 5), label_align="right")
PORT_DOWN = Symbol("port_down", 10, 10, {"t": (5, 0)}, [C(5, 5, 4)], label_xy=(-2, 5), label_align="right")
LIB["port_up"], LIB["port_down"] = PORT_UP, PORT_DOWN

def _passive_pins(kind: str, vertical: bool, body: bool, ct: bool) -> Symbol:
    """Round 5 (ALIGN RF decks): a resistor / capacitor / inductor with a substrate pin 'b' (3-terminal PDK
    primitives) and, for an inductor, a centre tap 'ct'. Same body as the 2-terminal symbol; vertical: ct on the left
    side, b on the right side; horizontal: ct on top, b at the bottom (each with a short lead)."""
    base = LIB[f"{kind}_{'v' if vertical else 'h'}"]
    pins = dict(base.pins)
    prims = list(base.prims)
    # the device text sits right of a vertical symbol and above a horizontal one: extra pins use the other sides
    if vertical:
        if ct:
            pins["ct"] = (0, 30)
            prims.append(L((0, 30), (10, 30)))
        if body:
            yb = 50 if ct else 30
            pins["b"] = (0, yb)
            prims += [L((0, yb), (6, yb)), C(6, yb, 1.5, True)]
    else:
        if ct:
            pins["ct"] = (30, 20)
            prims.append(L((30, 20), (30, 10)))
        if body:
            xb = 50 if ct else 30
            pins["b"] = (xb, 20)
            prims += [L((xb, 20), (xb, 14)), C(xb, 14, 1.5, True)]
    name = kind + ("_ct" if ct else "") + ("_b" if body else "") + f"_{'v' if vertical else 'h'}"   # keeps the _v/_h suffix
    return Symbol(name, base.w, base.h, pins, prims, label_xy=base.label_xy, label_align=base.label_align)


for _k in ("res", "cap", "ind"):
    for _v in (True, False):
        for _ct in ((False, True) if _k == "ind" else (False,)):
            for _b in (False, True):
                if not (_ct or _b):
                    continue
                _s = _passive_pins(_k, _v, _b, _ct)
                LIB[_s.name] = _s
                SHAPE_KIND[_s.name] = _k
# Optional actually drawn substrate/centre-tap roles beyond the base pins; binding keeps them.
OPTIONAL_PINS = {"res": ("b",), "cap": ("b",), "ind": ("b", "ct"), "npn": ("s",), "pnp": ("s",)}


def _edge_y(x, x0, y0, x1, y1):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def cell_glyph(cell: str, fn: dict, n_pins: int, pin_names) -> Symbol:
    """Gate / amplifier glyph for an unexpanded standard-cell instance (round 5). The symbol is a `sub_<cell>_<n>`
    subcircuit symbol (pins p0..p<n-1> in the cell's port order), so the certificate reads and checks it exactly like
    a subcircuit box; only the drawing differs. fn = n2s.cell_symbols.cell_function(...):
      kind 'inv' | 'nand' | 'nor'    inputs left, output right (bubble), supply pins top, ground pins bottom;
      kind 'ota'                     triangle, '+' input top-left, '-' input bottom-left, outputs right,
                                     supply and bias pins on the top / bottom edges."""
    idx = {nm: i for i, nm in enumerate(pin_names)}
    pins, prims = {}, []
    kind = fn["kind"]
    ins, outs = list(fn.get("in", [])), list(fn.get("out", []))
    top, bot = list(fn.get("top", [])), list(fn.get("bottom", []))

    def put(nm, xy):
        pins[f"p{idx[nm]}"] = xy

    if kind in ("inv", "nand", "nor"):
        n_in = max(1, len(ins))
        h = max(40, 20 * (n_in + 1))
        w = 80 if kind != "inv" else 70
        cy = h // 2
        if kind == "inv":
            prims += [L((14, 4), (14, h - 4), (50, cy), (14, 4)), C(54, cy, 4, False)]
            body_x0, body_x1, bub = 14, 50, 58
        elif kind == "nand":
            r = (h - 8) / 2
            pts = [(16, 4)] + [(46 + r * __import__("math").sin(t * 3.14159 / 16), cy - r * __import__("math").cos(t * 3.14159 / 16))
                               for t in range(0, 17)] + [(16, h - 4), (16, 4)]
            prims += [L(*pts), C(46 + r + 4, cy, 4, False)]
            body_x0, body_x1, bub = 16, 46 + r, 46 + r + 8
        else:   # nor
            import math
            back = [(12 + 8 * math.sin(t * math.pi / 12), 4 + (h - 8) * t / 12) for t in range(0, 13)]
            upper = [(12 + (52 - 12) * t / 12, 4 + (cy - 4) * (t / 12) ** 1.6) for t in range(0, 13)]
            lower = [(12 + (52 - 12) * t / 12, h - 4 - (h - 4 - cy) * (t / 12) ** 1.6) for t in range(0, 13)]
            prims += [L(*upper), L(*lower), L(*back), C(56, cy, 4, False)]
            body_x0, body_x1, bub = 18, 52, 60
        for i, nm in enumerate(ins):
            y = 20 * (i + 1) if n_in > 1 else cy
            put(nm, (0, y))
            prims.append(L((0, y), (body_x0 + (2 if kind == "nor" else 0), y)))
        for nm in outs[:1]:
            put(nm, (w, cy))
            prims.append(L((bub, cy), (w, cy)))
        xs = [0, 10, 20, 30]            # rail pins at the left corners: the instance label sits above the centre
        for k, nm in enumerate(top):
            x = xs[k % len(xs)]
            put(nm, (x, 0))
        for k, nm in enumerate(bot):
            x = xs[k % len(xs)]
            put(nm, (x, h))
        for k, nm in enumerate(top):
            prims.append(L((xs[k % len(xs)], 0), (xs[k % len(xs)], 6)))
        for k, nm in enumerate(bot):
            prims.append(L((xs[k % len(xs)], h), (xs[k % len(xs)], h - 6)))
    else:       # ota
        import math
        n_side = max(len(top), len(bot), 1)
        n_l = math.ceil(n_side / 2)
        n_r = n_side - n_l
        band = 2 * (10 * math.ceil((3.6 * max(len(cell) + 4, 8) + 12) / 10))   # the instance label above the centre
        x0 = 20
        w = x0 + 20 * n_l + band + 20 * n_r + 60
        w += (-w) % 20
        h = 160            # review 2: inputs 80 apart, outputs 60 apart (room for a capacitor on each line)
        x1, cy = w - 20, h // 2
        lab_l, lab_r = w / 2 - band / 2, w / 2 + band / 2
        prims.append(L((x0, 10), (x0, h - 10), (x1, cy), (x0, 10)))
        for nm, y, mark in zip(ins[:2], (cy - 40, cy + 40), ("+", "-")):
            put(nm, (0, y))
            prims += [L((0, y), (x0, y)), T(x0 + 8, y, mark, 12)]
        oys = [cy] if len(outs) == 1 else [cy - 30, cy + 30]
        for nm, y in zip(outs[:2], oys):
            xe = x0 + (x1 - x0) * (1 - abs(y - cy) / (cy - 10))
            put(nm, (w, y))
            prims.append(L((w, y), (int(xe), y)))
        # edge pins left of the centre band (the instance label sits above the centre), then right of it
        slots = [x for x in range(x0 + 20, x1 - 10, 20) if not (lab_l - 10 < x < lab_r + 10)]
        for k, nm in enumerate(top):
            x = slots[k % len(slots)]
            put(nm, (x, 0))
            prims += [L((x, 0), (x, _edge_y(x, x0, 10, x1, cy))), T(x + 3 + 2.6 * len(nm), 8, nm, 7)]
        for k, nm in enumerate(bot):
            x = slots[k % len(slots)]
            put(nm, (x, h))
            prims += [L((x, h), (x, _edge_y(x, x0, h - 10, x1, cy))), T(x + 3 + 2.6 * len(nm), h - 8, nm, 7)]
    missing = [nm for nm in pin_names if f"p{idx[nm]}" not in pins]
    if missing:       # every pin must exist: unclassified pins go to the bottom edge
        hh = max(p[1] for p in pins.values()) if pins else 40
        for k, nm in enumerate(missing):
            pins[f"p{idx[nm]}"] = (20 * (k + 1), hh)
    # pins in port order p0..p<n-1> (writers that list pins positionally, e.g. the xschem export, rely on it)
    pins = {f"p{i}": pins[f"p{i}"] for i in range(n_pins) if f"p{i}" in pins}
    return Symbol(f"sub_{cell}_{n_pins}", int(w), int(h if kind != "ota" else 160), pins, prims,
                  label_xy=(int(w) // 2, -4), label_align="center")


def prims_from_stencil(xml: str, w=None, h=None) -> list:
    """Drawing primitives of a stencil written by _stencil_xml (inverse; used when a custom symbol is read back so that
    it still renders). Coordinates are scaled to (w, h) when the cell geometry differs from the stencil's."""
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return []
    W, H = float(root.get("w") or 1), float(root.get("h") or 1)
    sx, sy = (w / W if w else 1.0), (h / H if h else 1.0)
    fg = root.find("foreground")
    if fg is None:
        return []
    out, fill, size, pend = [], False, 10, None
    for el in fg:
        tag = el.tag
        if tag == "fillcolor":
            fill = (el.get("color") or "").lower() in ("#000000", "#000", "black")
        elif tag == "fontsize":
            size = float(el.get("size") or 10)
        elif tag == "path":
            pts, arcs, closed = [], [], False
            for c in el:
                if c.tag in ("move", "line"):
                    pts.append((float(c.get("x")) * sx, float(c.get("y")) * sy))
                elif c.tag == "arc" and pts:
                    a = pts[-1]
                    b = (float(c.get("x")) * sx, float(c.get("y")) * sy)
                    arcs.append((a, b))
                    pts.append(b)
                elif c.tag == "close":
                    closed = True
            pend = ("arcs", arcs) if arcs else (("fill" if closed else "line"), pts)
        elif tag in ("stroke", "fillstroke", "fill"):
            if pend is not None:
                out.append(pend)
                pend = None
        elif tag == "ellipse":
            ex, ey = float(el.get("x")) * sx, float(el.get("y")) * sy
            ew = float(el.get("w")) * sx
            pend = ("circle", (ex + ew / 2, ey + ew / 2, ew / 2, fill))
        elif tag == "text":
            out.append(("text", (float(el.get("x")) * sx, float(el.get("y")) * sy, el.get("str") or "", size)))
    return out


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
