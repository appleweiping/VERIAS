"""House-style xschem rendering of an engine drawing (round 6).

The engine (`n2s.realize`) draws on a 10 px grid with its own symbol library (`n2s.symbols.LIB`): symbols are only
mirrored (flipH / flipV), never rotated, and device text sits opposite the gate. This module turns such a drawing into
xschem objects that look like the engine drawing and netlist exactly like the source deck:

  * one generated xschem symbol per engine symbol and vertical orientation (`n2s_<sym>.sym`, `n2s_<sym>_fv.sym`):
    same graphics and pin offsets, pins named by the ENGINE symbol role, origin at the symbol's top-left corner;
    instances therefore use rot=0 and flip=flipH only, so text is never upside down;
  * 3-terminal MOS symbols carry the implied bulk as the netlisted attribute `body` (format `@body`), as designers
    draw them; 4-terminal symbols keep a drawn bulk pin; the body-source strap symbols (`*_bs3`, round 6b) netlist
    the bulk as their own source pin (`@@s`); a 3-terminal BJT whose source names the default substrate 0 netlists
    that 0 (`@n2s_sub`), so the netlist line is the source statement;
  * the instance format lists the pins in the DEVICE's netlist order through `@@<symbol role>` (the engine's pin_map),
    so a mirrored or pin-swapped passive netlists exactly as the source statement;
  * device text = the engine's visible text lines (name on @name, the rest on @n2s_t1..3) at the engine's text side;
  * net labels / rail glyphs / ports become `n2s_lab*.sym`, `n2s_vdd.sym`, `n2s_gnd.sym` (type=label) and the stock
    ipin/opin/iopin pins; text cells (legend, node names) become `n2s_note*.sym` instances (no pins, never netlisted).

Everything is emitted as OBJECT RECORDS (instances and wires). `objects_to_tcl` turns them into an xschem script that
creates the drawing inside xschem (`xschem instance` / `xschem wire` / `xschem saveas`), and `objects_to_sch` writes the
equivalent .sch text directly (used only to cross-check the script path in tests).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from ..eda import names as N
from ..eda.xschem import (XSCHEM_HEADER, _attr_name, _desired_params, _model_text, _n, _props, _raw_params,
                          _value_text, SYMBOL_TYPE)
from .. import railspec
from ..symbols import LIB
from .read import CHAR_W

TEXT_SIZE = 0.24          # device text lines (xschem text scale; ~12 px like the engine's DEVICE_FONT_PX)
NAME_SIZE = 0.26
LINE_H = 13               # text line pitch in schematic units
MOS_LIKE = ("nmos", "pmos", "npn", "pnp")


@dataclass
class XInst:
    sym: str                  # symbol file name (relative to the library path)
    x: float
    y: float
    rot: int
    flip: int
    props: dict
    role: str = "device"      # device | port | label | rail | note | code
    ref: str = ""             # engine inst id


@dataclass
class XWire:
    x1: float
    y1: float
    x2: float
    y2: float
    net: str = ""


@dataclass
class XDoc:
    cell: str
    insts: list = field(default_factory=list)
    wires: list = field(default_factory=list)
    symbols: dict = field(default_factory=dict)       # file name -> .sym text
    sidecar: dict = field(default_factory=dict)
    issues: list = field(default_factory=list)


# ------------------------------------------------------------------------------------------------ symbols
def _fv_prims(prims, h):
    out = []
    for kind, data in prims:
        if kind in ("line", "fill"):
            out.append((kind, tuple((x, h - y) for x, y in data)))
        elif kind == "circle":
            cx, cy, r, f = data
            out.append((kind, (cx, h - cy, r, f)))
        elif kind == "arcs":
            out.append((kind, [((a[0], h - a[1]), (b[0], h - b[1])) for a, b in data]))
        elif kind == "text":
            x, y, s, size = data
            out.append((kind, (x, h - y, s, size)))
    return out


def _prim_lines(prims) -> list:
    out = []
    for kind, data in prims:
        if kind in ("line", "fill"):
            pts = list(data)
            if kind == "fill" and len(pts) >= 3:
                pts2 = pts + [pts[0]]
                out.append(f"P 4 {len(pts2)} " + " ".join(f"{_n(x)} {_n(y)}" for x, y in pts2) + " {fill=true}")
            else:
                for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                    out.append(f"L 4 {_n(x1)} {_n(y1)} {_n(x2)} {_n(y2)} {{}}")
        elif kind == "circle":
            cx, cy, r, fill = data
            out.append(f"A 4 {_n(cx)} {_n(cy)} {_n(r)} 0 360 " + ("{fill=true}" if fill else "{}"))
        elif kind == "arcs":
            for (x0, y0), (x1, y1) in data:
                mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
                r = max(abs(x1 - x0), abs(y1 - y0)) / 2.0
                if abs(x1 - x0) < abs(y1 - y0):            # vertical winding: bump bulges +x
                    a0 = 270 if y1 > y0 else 90
                    out.append(f"A 4 {_n(mx)} {_n(my)} {_n(r)} {a0} 180 {{}}")
                else:
                    a0 = 0 if x1 > x0 else 180
                    out.append(f"A 4 {_n(mx)} {_n(my)} {_n(r)} {a0} 180 {{}}")
        elif kind == "text":
            x, y, s, size = data
            s = s.replace("−", "-")
            out.append(f"T {{{s}}} {_n(x - 3)} {_n(y - 7)} 0 0 0.18 0.18 {{}}")
    return out


def _text_anchor(sym, n_lines: int):
    """(x, y, hcenter) of the first device-text line in symbol coordinates (engine `_multiline_box`, unflipped)."""
    nm = sym.name
    if nm.startswith(MOS_LIKE):
        return sym.w + 3, (22 + (22 if nm.endswith("4") else 0)) - 9, False
    if nm.endswith(("_v", "_v_k", "_v_plus")) or nm in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        return sym.w + 3, sym.h / 2 - n_lines * LINE_H / 2 - 4, False
    return sym.w / 2, -4 - n_lines * LINE_H, True


# round 6b: device text is placed in the box the engine reserved for it (n2s.realize._label_box), with one text
# record per line at the engine's line pitch, so the router's free space and the saved drawing's text agree (the
# round-6 symbols put every text block at a fixed 4-line anchor and merged lines beyond the third).
TEXT_SIZE_6B = 0.25                     # 48 x 0.25 = 12 units: the engine's DEVICE_FONT_PX
LINE_H_6B = 14.4                        # 1.2 x 12: the engine's (G3) line height


def engine_text_anchor(inst, n_lines: int):
    """(x, y, hcenter) of the first text line in symbol coordinates (unflipped), from the engine's reserved text box
    of `inst` with `n_lines` lines (the instance's own `n2s_label_dy` included); None if the engine has no box."""
    import copy
    from ..realize import _label_box
    q = copy.copy(inst)
    q.x, q.y, q.flipH, q.flipV = 0, 0, False, False
    lines = [ln for ln in (inst.label or "").split("\n") if ln.strip()] or [inst.dev or "X"]
    while len(lines) < n_lines:
        lines.append("x")
    q.label = "\n".join(lines[:max(1, n_lines)])
    b = _label_box(q)
    if b is None:
        return None
    centred = abs((b[0] + b[2]) / 2 - inst.sym.w / 2) < 1 and b[2] - b[0] > 0 and not (b[0] >= inst.sym.w - 1)
    if centred:
        return (b[0] + b[2]) / 2, b[1], True
    if b[2] <= 1:                                   # box left of the symbol (unflipped): right-aligned text
        return b[2], b[1], "R"
    return b[0], b[1], False


def device_symbol_text(sym, fv: bool, stype: str, n_lines: int | None = None, anchor=None) -> str:
    """xschem .sym text for an engine symbol (fv: vertically mirrored variant). With `anchor` (engine_text_anchor):
    exactly `n_lines` text records (@name, @n2s_t1 ..) at the engine's text box; otherwise the round-6 layout."""
    prims = _fv_prims(sym.prims, sym.h) if fv else list(sym.prims)
    n_extra = (n_lines - 1) if anchor is not None and n_lines else 3
    tmpl = " ".join(f'n2s_t{i}=\\"\\"' for i in range(1, n_extra + 1))
    k = ["K {type=" + stype, 'format="@name @pinlist @model"', f'template="name=X1 {tmpl}"' + "}"]
    out = [XSCHEM_HEADER, "G {}", "\n".join(k), "V {}", "S {}", "E {}"]
    out += _prim_lines(prims)
    for role, (px, py) in sym.pins.items():
        py = sym.h - py if fv else py
        out.append(f"B 5 {_n(px - 2.5)} {_n(py - 2.5)} {_n(px + 2.5)} {_n(py + 2.5)} {{name={role} dir=inout}}")
    if anchor is None:
        tx, ty, hc = _text_anchor(sym, 4)
        extra = " hcenter=true" if hc else ""
        out.append(f"T {{@name}} {_n(tx)} {_n(ty)} 0 0 {NAME_SIZE} {NAME_SIZE} {{{extra.strip()}}}")
        for i in (1, 2, 3):
            out.append(f"T {{@n2s_t{i}}} {_n(tx)} {_n(ty + i * LINE_H)} 0 0 {TEXT_SIZE} {TEXT_SIZE} {{{extra.strip()}}}")
        return "\n".join(out) + "\n"
    tx, ty, hc = anchor
    flip = 1 if hc == "R" else 0
    extra = "hcenter=true" if hc is True else ""
    sz = TEXT_SIZE_6B
    out.append(f"T {{@name}} {_n(tx)} {_n(ty)} 0 {flip} {sz} {sz} {{{extra}}}")
    for i in range(1, n_extra + 1):
        out.append(f"T {{@n2s_t{i}}} {_n(tx)} {_n(ty + i * LINE_H_6B)} 0 {flip} {sz} {sz} {{{extra}}}")
    return "\n".join(out) + "\n"


LABEL_SYMS = {
    # net label: pin at (0,0); text right of the pin, above the wire (engine netlabel unflipped)
    "n2s_lab.sym": ("label", [], [("@lab", 3, -14.5, False)]),
    # same, text below the wire (engine netlabel flipV)
    "n2s_lab_below.sym": ("label", [], [("@lab", 3, 0.5, False)]),
    # supply bar: pin at the bottom (0,0); bar 12 above; text above the bar, centred
    "n2s_vdd.sym": ("label", ["L 4 0 0 0 -12 {}", "L 4 -10 -12 10 -12 {}"], [("@lab", 0, -30, True)]),
    # ground: pin on top (0,0)
    "n2s_gnd.sym": ("label", ["L 4 0 0 0 8 {}", "L 4 -10 8 10 8 {}", "L 4 -6 13 6 13 {}", "L 4 -2 18 2 18 {}"], []),
    # named ground-class rail (not '0'): ground glyph with its name under it
    "n2s_gnd_named.sym": ("label", ["L 4 0 0 0 8 {}", "L 4 -10 8 10 8 {}", "L 4 -6 13 6 13 {}", "L 4 -2 18 2 18 {}"],
                          [("@lab", 0, 20, True)]),
    # negative supply
    "n2s_vneg.sym": ("label", ["L 4 0 0 0 10 {}", "L 4 -10 10 10 10 {}", "P 4 4 -5 12 5 12 0 19 -5 12 {fill=true}"],
                     [("@lab", 0, 21, True)]),
}
_GND_G = ["L 4 0 0 0 8 {}", "L 4 -10 8 10 8 {}", "L 4 -6 13 6 13 {}", "L 4 -2 18 2 18 {}"]
# rail glyphs that are ALSO subckt pins (declared port rails: drawn as rails, netlisted as pins)
LABEL_SYMS.update({
    "n2s_vdd_pin.sym": ("iopin", LABEL_SYMS["n2s_vdd.sym"][1], [("@lab", 0, -30, True)]),
    "n2s_gnd_pin.sym": ("iopin", _GND_G, []),
    "n2s_gnd_named_pin.sym": ("iopin", _GND_G, [("@lab", 0, 20, True)]),
    "n2s_vneg_pin.sym": ("iopin", LABEL_SYMS["n2s_vneg.sym"][1], [("@lab", 0, 21, True)]),
    # port pins: pin at (0,0), body to the LEFT (instance flip=1 puts it on the right); text right-aligned
    "n2s_ipin.sym": ("ipin", ["P 4 6 -22 -5 -9 -5 -4 0 -9 5 -22 5 -22 -5 {}", "L 4 -4 0 0 0 {}"],
                     [("@lab", -25, -7, "R")]),
    "n2s_opin.sym": ("opin", ["P 4 6 -22 0 -17 -5 -4 -5 -4 5 -17 5 -22 0 {}", "L 4 -4 0 0 0 {}"],
                     [("@lab", -25, -7, "R")]),
    "n2s_iopin.sym": ("iopin", ["P 4 7 -22 0 -17 -5 -9 -5 -4 0 -9 5 -17 5 -22 0 {}", "L 4 -4 0 0 0 {}"],
                      [("@lab", -25, -7, "R")]),
})


def label_symbol_text(name: str) -> str:
    stype, graphics, texts = LABEL_SYMS[name]
    tmpl = 'template="name=l1 lab=xxx"'
    out = [XSCHEM_HEADER, "G {}", "K {type=" + stype + "\n" + tmpl + "}", "V {}", "S {}", "E {}"]
    out += graphics
    pdir = {"ipin": "in", "opin": "out"}.get(stype, "inout")
    out.append(f"B 5 -1.25 -1.25 1.25 1.25 {{name=p dir={pdir}}}")
    # round 6b: net labels at the engine's label font (12 units: 7 units/char, 14.4 high, inside the box the engine
    # reserves for them); ports and rails keep their round-6 size
    size = 0.25 if name in ("n2s_lab.sym", "n2s_lab_below.sym") else 0.28
    for t, x, y, al in texts:
        flip = 1 if al == "R" else 0
        prop = "hcenter=true" if al is True else ""
        out.append(f"T {{{t}}} {_n(x)} {_n(y)} 0 {flip} {size} {size} {{{prop}}}")
    return "\n".join(out) + "\n"


CODE_SYM = (XSCHEM_HEADER + "\nG {}\nK {type=netlist_commands\nformat=\"@value\"\ntemplate=\"name=s1 "
            "only_toplevel=false value=\\\"\\\"\"}\nV {}\nS {}\nE {}\nT {@value} 0 0 0 0 0.24 0.24 {font=monospace}\n")

NOTE_SYMS = {
    "n2s_note.sym": "",                         # plain annotation text (legend, cards)
    "n2s_note_net.sym": "slant=italic",         # node-name annotation (display only)
}


def note_symbol_text(name: str) -> str:
    style = NOTE_SYMS[name]
    size = 0.2 if name == "n2s_note_net.sym" else 0.24
    out = [XSCHEM_HEADER, "G {}", 'K {type=annotation\nformat=""\ntemplate="name=t1 txt=note spice_ignore=true"}',
           "V {}", "S {}", "E {}", f"T {{@txt}} 0 0 0 0 {size} {size} {{{style}}}"]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------------------------------ the writer
def _stype(kind: str) -> str:
    return SYMBOL_TYPE.get(kind, "primitive")


def _sym_file(sym, fv: bool, n_lines: int | None = None, dy: float = 0.0) -> str:
    safe = re.sub(r"[^A-Za-z0-9_]", "_", sym.name)
    tail = "" if n_lines is None else f"__t{n_lines}" + (f"_d{int(round(dy))}".replace("-", "m") if dy else "")
    return f"n2s_{safe}{'_fv' if fv else ''}{tail}.sym"


def _text_lines(inst) -> list:
    return [ln for ln in (inst.label or "").split("\n") if ln.strip()]


CELL_PORT_SPELLING = {}     # cell -> {canonical port: source spelling} (n2s.engineer.design, children first)


CODE_CHAR_W = 7.5           # xschem monospace code text (~6.9 units per character measured), with a margin
PIN_NAME_SIZE = 0.2


def CELL_TEXT_XY(sym):
    """Instance name and cell name of a cell / black-box symbol (round 6b): the engine's rule, which also reserves the
    box (realize.cell_text_xy / _label_box)."""
    from ..realize import cell_text_xy
    return cell_text_xy(sym)


# DejaVu Sans advance widths (em) of the characters pin names use (xschem's and the PNG renderer's font); any other
# character counts as a wide capital. The 0.6-em estimate under-counted capitals ('VBIASN1' is 41.9 units at 0.2).
_ADV = dict(zip("abcdefghijklmnopqrstuvwxyz",
                (.613, .635, .550, .635, .615, .352, .635, .634, .278, .278, .579, .278, .974, .634, .612, .635, .635,
                 .411, .521, .392, .634, .592, .818, .592, .592, .525)))
_ADV.update(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                (.684, .686, .698, .770, .632, .575, .775, .752, .295, .295, .656, .557, .863, .748, .787, .603, .787,
                 .695, .635, .611, .732, .684, .989, .685, .611, .685)))
_ADV.update({**dict.fromkeys("0123456789", .636), " ": .318, "_": .5, "-": .361, ".": .318, ",": .318, ":": .337,
             "/": .337, "(": .39, ")": .39, "[": .39, "]": .39, "<": .838, ">": .838, "+": .838, "=": .838})
PIN_NAME_MIN = 0.14         # a crowded pin name shrinks to fit its room, never below this
PIN_GAP_EDGE = 2.0          # white between two names on one slanted edge (each also steps along the edge) ...
PIN_GAP_ROW = 3.0           # ... and between a left and a right name on one row of a box cell (one baseline)


def _name_w(s: str, size: float) -> float:
    """Width of a text in schematic units at xschem text scale `size` (advance widths: not less than the ink)."""
    return sum(_ADV.get(ch, 0.79) for ch in s) * size * 48


def _pin_name_lines(sym, pins) -> list:
    """Round 6b (dev audit: cell pin names at 0.16 printed ON the pin stubs, 'vbiasn' running into 'vbiasnd',
    'inn-' into its +/- mark): readable pin names (0.2) inside the body, 3 units clear of the outline and the leads,
    centred on their pin; on an amplifier / inverter triangle the inputs that carry a +/- mark and a single output at
    the tip get no name (the mark and the tip identify them, as on a designer's op-amp symbol).
    Round-6b review: (1) positions are written at 0.1 and rounded AWAY from the line a name clears (a name above its
    lead at py - 14.52 was written at py - 14.5, 2.98 from the line), the clearance under a slanted edge is measured
    perpendicular to it; (2) names on a triangle's slanted edges are placed left to right: right of their lead, else
    left of it when that room is free, else shrunk to the room before the next name (not below PIN_NAME_MIN), so a
    name never runs into the next one ('VBIASN1VBIASN2'); a left and a right name sharing a row of a box cell shrink
    together when they would meet ('set_inq_out'). Widths are DejaVu advances (_name_w), not a 0.6-em guess."""
    import math
    shape = getattr(sym, "shape", "box")
    signs = {round(d[1]) for k, d in sym.prims if k == "text" and len(d) > 2 and d[2] in ("+", "-", "\u2212")}
    outs_tip = [r for r in sym.pins if sym.pins[r][0] >= sym.w]
    h, w = sym.h, sym.w
    lx, tipx, cy = 10, w - 10, h / 2
    tri = shape in ("amp", "inv")
    slope = cy / max(1e-6, tipx - lx)
    clear = 3 * math.hypot(1.0, slope)            # 3 units perpendicular to a slanted edge

    def edge_top(x):                              # the triangle's upper edge at x (y grows downwards)
        return (x - lx) * slope

    def lh(sz):
        return 1.2 * sz * 48

    def below(v):                                 # the name's box starts below a line: round down the page
        return math.ceil(v * 10 - 1e-9) / 10

    def above(v):                                 # the name's box ends above a line: round up the page
        return math.floor(v * 10 + 1e-9) / 10
    shown = {pr: str((getattr(sym, "pin_labels", None) or {}).get(pr, pr)) for pr in pins}
    place = {}                                    # pin -> (x, y, align, size)
    rows = {}                                     # box cell: row y -> {'L': pin, 'R': pin}
    edges = {True: [], False: []}                 # triangle: top / bottom edge pins
    for pr in pins:
        px, py = sym.pins[pr]
        sz = PIN_NAME_SIZE
        tw, L = _name_w(shown[pr], sz), lh(sz)
        if tri and ((px <= 0 and round(py) in signs) or (px >= w and len(outs_tip) == 1)):
            continue
        if px <= 0:
            place[pr] = (lx + 3, round(py - L / 2, 1), 0, sz)
            rows.setdefault(py, {})["L"] = pr
        elif px >= w:
            if tri:                                   # beside the lead's outer end, away from the body axis
                place[pr] = (w, below(py + 3) if py > cy else above(py - 3 - L), 1, sz)
            else:
                place[pr] = (w - 10 - 3, round(py - L / 2, 1), 1, sz)
                rows.setdefault(py, {})["R"] = pr
        elif tri:
            edges[py <= 0].append((px, pr))
        elif py <= 0:                                 # top pin of a box
            place[pr] = (round(px - tw / 2, 1), below(10 + 3), 0, sz)
        else:                                         # bottom pin of a box
            place[pr] = (round(px - tw / 2, 1), above(h - 10 - 3 - L), 0, sz)
    for top, edge in edges.items():
        edge.sort()
        bound = lx + 3                                # where a name left of its lead may start
        for k, (px, pr) in enumerate(edge):
            sz = PIN_NAME_SIZE
            tw = _name_w(shown[pr], sz)
            room = (edge[k + 1][0] - px - PIN_GAP_EDGE) if k + 1 < len(edge) else math.inf
            if tw <= room:
                x, al = px + 3, 0
            elif px - 3 - tw >= bound:
                x, al = px - 3, 1
            else:
                sz = max(PIN_NAME_MIN, math.floor(PIN_NAME_SIZE * room / tw * 1000) / 1000)
                tw = _name_w(shown[pr], sz)
                x, al = px + 3, 0
            # the edge is cleared at the far end of the name as wide as any reader takes it (the checker's
            # CHAR_W box is wider than the ink for narrow letters: 'vbiasn')
            right = px - 3 if al else px + 3 + max(tw, len(shown[pr]) * CHAR_W * sz * 48)
            y = below(edge_top(right) + clear) if top else above(h - edge_top(right) - clear - lh(sz))
            place[pr] = (x, y, al, sz)
            bound = (px + 3 + tw + PIN_GAP_EDGE) if al == 0 else (px + 3)
    for row in rows.values():                     # box cell: a left and a right name on one row must not meet
        if "L" in row and "R" in row:
            a, b = row["L"], row["R"]
            ta, tb = _name_w(shown[a], PIN_NAME_SIZE), _name_w(shown[b], PIN_NAME_SIZE)
            room = (w - 13) - (lx + 3) - PIN_GAP_ROW
            if ta + tb > room:
                sz = max(PIN_NAME_MIN, math.floor(PIN_NAME_SIZE * room / (ta + tb) * 1000) / 1000)
                for pr in (a, b):
                    x, _y, al, _s = place[pr]
                    place[pr] = (x, round(sym.pins[pr][1] - lh(sz) / 2, 1), al, sz)
    out = []
    for pr in pins:
        if pr in place:
            x, y, al, sz = place[pr]
            out.append(f"T {{{shown[pr]}}} {_n(round(x, 1))} {_n(y)} 0 {al} {_n(sz)} {_n(sz)} {{}}")
    return out


class HouseWriter:
    """Engine Schematic + source Circuit -> XDoc (house-style xschem objects)."""

    def __init__(self, sch, c, cell: str | None = None):
        self.sch, self.c = sch, c
        self.nm = N.build_map(c, "xschem")
        for canon, spelled in (getattr(c, "port_spelling", None) or {}).items():   # interface as written ('gnd')
            self.nm.net[canon] = N.emit_name(spelled, "xschem")
        self.devs = {d.name: d for d in c.devices}
        self.iface = getattr(c, "interface", None)
        self.doc = XDoc(cell=cell or re.sub(r"[^A-Za-z0-9_]", "_", str(c.name or sch.name or "cell")) or "cell")
        self.k = 0
        self.labels = set()
        self.port_order = {}
        self.port_dir = {}
        for p in getattr(getattr(c, "interface", None), "ports", None) or []:
            self.port_dir[p.name] = p.direction
            self.port_order[p.name] = p.index
        for i, name in enumerate(getattr(c, "ports", None) or []):
            self.port_order.setdefault(name, i)
        self.emitted_ports = set()
        self.body_nets = set()

    def net(self, n):
        return self.nm.net.get(n, N.emit_name(n, "xschem"))

    def _cname(self, p):
        # names of labels / rails / ports never look like a SPICE element: xschem keeps instance names unique
        # case-insensitively and would otherwise rename a device inserted later (rail 'r2' vs resistor 'R2')
        self.k += 1
        return f"n2s_{p}{self.k}"

    def _need(self, fname, text):
        self.doc.symbols.setdefault(fname, text)

    # ---------------------------------------------------------------- hierarchy
    def subckt(self, inst, dev, primitive: bool = False):
        """A preserved subcircuit instance: symbol <cell>.sym (type=subcircuit) whose pins are the definition's ports
        in definition order; xschem descends into <cell>.sch (written by the cell's own drawing) when netlisting."""
        sym = inst.sym
        cell = str(getattr(dev.model, "text", dev.model) or sym.name)
        fname = f"{cell}.sym"
        inv = {inst.pin_map.get(sr, sr): sr for sr in sym.pins}
        order = [r for r in dev.pins if r in inv]
        missing = [r for r in dev.pins if r not in inv]
        if missing:
            self.doc.issues.append(f"{dev.name}: cell pins {missing} not drawn")
        if primitive:                     # black box: no definition to descend into; the X line is written as is
            fname = f"n2s_bb_{re.sub(r'[^A-Za-z0-9_]', '_', cell)}.sym"
        if fname not in self.doc.symbols:
            head = ('K {type=primitive\nformat="@name @pinlist ' + cell + '"\ntemplate="name=x1"}') if primitive else \
                'K {type=subcircuit\nformat="@name @pinlist @symname"\ntemplate="name=x1"}'
            out = [XSCHEM_HEADER, "G {}", head, "V {}", "S {}", "E {}"]
            out += _prim_lines(sym.prims)
            spell = CELL_PORT_SPELLING.get(cell, {})      # the child's interface as written ('GND', not '0')
            for r in order:
                px, py = sym.pins[inv[r]]
                pn = N.emit_name(spell.get(r, r), "xschem")
                out.append(f"B 5 {_n(px - 2.5)} {_n(py - 2.5)} {_n(px + 2.5)} {_n(py + 2.5)} {{name={pn} dir=inout}}")
            out += _pin_name_lines(sym, [inv[r] for r in order])
            (nx, ny), (cx_, cy_) = CELL_TEXT_XY(sym)        # the box the engine reserved (realize._label_box)
            out.append(f"T {{@name}} {_n(nx)} {_n(ny)} 0 0 {NAME_SIZE} {NAME_SIZE} {{}}")
            out.append(f"T {{{cell}}} {_n(cx_)} {_n(cy_)} 0 0 0.2 0.2 {{}}")
            self.doc.symbols[fname] = "\n".join(out) + "\n"
        name = self.nm.inst.get(dev.name, N.emit_name(dev, "xschem"))
        props = {"name": name}
        keyed, tail = _desired_params(dev)
        if primitive:                     # pins in the DEVICE's order, whatever the symbol's pin names
            fmt = "@name " + " ".join(f"@@{r}" for r in order) + f" {cell}"
            for k, v in keyed.items():
                an = _attr_name(k)
                props[an] = v
                fmt += f" {k}=@{an}"
            props["format"] = fmt
        elif keyed or tail:
            fmt = "@name @pinlist @symname"
            for k, v in keyed.items():
                an = _attr_name(k)
                props[an] = v
                fmt += f" {k}=@{an}"
            props["format"] = fmt
        x = inst.x + sym.w if inst.flipH else inst.x
        self.doc.insts.append(XInst(fname, x, inst.y, 0, 1 if inst.flipH else 0, props, "device", inst.id))

    # ---------------------------------------------------------------- devices
    def device(self, inst):
        dev = self.devs.get(inst.dev or "")
        if dev is None:
            self.doc.issues.append(f"device cell {inst.id} has no source device")
            return
        if dev.kind in ("subckt", "blackbox") and inst.sym.name.startswith("sub_"):
            return self.subckt(inst, dev, primitive=dev.kind == "blackbox")
        sym = inst.sym
        kind = dev.kind
        fv = bool(inst.flipV)
        name = self.nm.inst.get(dev.name, N.emit_name(dev, "xschem"))
        lines = _text_lines(inst)
        rest = lines[1:] if lines and lines[0].strip().lower() == dev.name.lower() else lines
        n_lines = 1 + len(rest)
        anchor = engine_text_anchor(inst, n_lines)
        if anchor is not None:
            dy = float((inst.attrs or {}).get("n2s_label_dy", 0) or 0) if n_lines > 1 else 0.0
            fname = _sym_file(sym, fv, n_lines, dy)
            self._need(fname, device_symbol_text(sym, fv, _stype(kind), n_lines, anchor))
        else:
            fname = _sym_file(sym, fv)
            self._need(fname, device_symbol_text(sym, fv, _stype(kind)))
        inv = {}                                  # device role -> engine symbol role
        for sr in sym.pins:
            inv[inst.pin_map.get(sr, sr)] = sr
        props = {"name": name}
        keyed, tail = _desired_params(dev)
        head = ["@name"]
        missing = []
        for role in dev.pins:
            if role in inv:
                head.append(f"@@{inv[role]}")
            elif role == "b" and kind in ("nmos", "pmos") and sym.name.endswith("_bs3") and "s" in sym.pins:
                head.append("@@s")                # round 6b: body strapped to the source lead inside the symbol -
                #                                   the bulk IS the net at the symbol's source pin (exact by design)
            elif role == "s" and kind in ("npn", "pnp") and railspec.default_substrate(dev, self.iface):
                head.append("@n2s_sub")           # round 6b: a 3-terminal BJT whose source statement names the default
                props["n2s_sub"] = self.net(dev.pins["s"])     # substrate 0: netlisted as written
            elif role == "b" and kind in ("nmos", "pmos"):
                head.append("@body")
                props["body"] = self.net(dev.pins["b"])
                self.body_nets.add(dev.pins["b"])
            else:
                missing.append(role)
        if missing:
            self.doc.issues.append(f"{dev.name}: pins {missing} not drawn")
        model = _model_text(dev)
        if kind in ("nmos", "pmos", "npn", "pnp", "diode", "subckt", "blackbox") or getattr(dev, "generic", False):
            props["model"] = model or getattr(dev, "bare_model", None) or \
                {"nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp", "diode": "D"}.get(kind, "")
            if props["model"]:
                head.append("@model")
        val = _value_text(dev, _raw_params(dev))
        if kind in ("res", "cap", "ind", "vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
            if kind in ("cccs", "ccvs"):
                ctrl = getattr(dev, "refs", None) or {}
                from ..eda.spice_out import _ctrl_of
                cn = _ctrl_of(dev)
                if cn:
                    cd = self.devs.get(cn)
                    props["vnam"] = self.nm.inst.get(cd.name, cn) if cd is not None else cn
                    head.append("@vnam")
            if val:
                props["value"] = val
                head.append("@value")
            pm = (model or getattr(dev, "bare_model", None) or "") if kind in ("res", "cap", "ind") else \
                (getattr(dev, "bare_model", None) if not val else "")
            if pm:                                          # PDK passive model (`C0 a b mimcap lt=..`) or source token
                props["model"] = pm
                head.append("@model")
        for k, v in keyed.items():
            an = _attr_name(k)
            props[an] = v
            head.append(f"{k}=@{an}")
        if tail:
            props["n2s_tail"] = tail
            head.append("@n2s_tail")
        props["format"] = " ".join(head)
        if anchor is not None:
            for i, ln in enumerate(rest):
                props[f"n2s_t{i + 1}"] = ln
        else:
            for i in range(3):
                props[f"n2s_t{i + 1}"] = rest[i] if i < len(rest) else ""
            if len(rest) > 3:
                props["n2s_t3"] = " ".join(rest[2:])
        x = inst.x + sym.w if inst.flipH else inst.x
        self.doc.insts.append(XInst(fname, x, inst.y, 0, 1 if inst.flipH else 0, props, "device", inst.id))

    # ---------------------------------------------------------------- names
    def _label(self, net, x, y, sym, flip=0, prefix="l", role="label", ref="", port=False):
        lab = self.net(net)
        self.labels.add(lab)
        props = {"name": self._cname(prefix), "lab": lab}
        if port:
            props["sim_pinnumber"] = str(self.port_order.setdefault(net, len(self.port_order)) + 1)
        self.doc.insts.append(XInst(sym, x, y, 0, flip, props, role, ref))

    def rail(self, inst):
        px, py = inst.pin_xy("t")
        net = inst.net or inst.label or ("0" if inst.role in ("gnd", "vneg") else "VDD")
        if inst.role == "vdd":
            fname = "n2s_vdd.sym"
        elif inst.role == "vneg":
            fname = "n2s_vneg.sym"
        else:
            fname = "n2s_gnd.sym" if net == "0" else "n2s_gnd_named.sym"
        if net in self.port_order and net not in self.emitted_ports:     # first glyph of a port rail is its pin
            fname = fname.replace(".sym", "_pin.sym")
            self._need(fname, label_symbol_text(fname))
            self._label(net, px, py, fname, prefix="p", role="port", ref=inst.id, port=True)
            self.emitted_ports.add(net)
            return
        self._need(fname, label_symbol_text(fname))
        self._label(net, px, py, fname, prefix="r", role="rail", ref=inst.id)

    def port(self, inst):
        px, py = inst.pin_xy("t")
        net = inst.net or inst.label
        if net in self.emitted_ports:
            self.netlabel(inst)
            return
        sym = {"in": "n2s_ipin.sym", "out": "n2s_opin.sym"}.get(self.port_dir.get(net), "n2s_iopin.sym")
        self._need(sym, label_symbol_text(sym))
        self._label(net, px, py, sym, flip=1 if inst.flipH else 0, prefix="p", role="port", ref=inst.id, port=True)
        self.emitted_ports.add(net)

    def netlabel(self, inst):
        px, py = inst.pin_xy("t")
        net = inst.net or inst.label
        fname = "n2s_lab_below.sym" if inst.flipV else "n2s_lab.sym"
        self._need(fname, label_symbol_text(fname))
        self._label(net, px, py, fname, flip=1 if inst.flipH else 0, prefix="n", role="label", ref=inst.id)

    def note(self, inst, fname="n2s_note.sym"):
        self._need(fname, note_symbol_text(fname))
        txt = "\n".join(_text_lines(inst))
        if not txt:
            return
        self.doc.insts.append(XInst(fname, inst.x + 2, inst.y + 2, 0, 0,
                                    {"name": self._cname("t"), "txt": txt}, "note", inst.id))

    def legend(self, inst):
        """Round 6b (dev audit: 'OPAMP_SE (blackbox): values: SPICE units ...' under a drawing that shows no value):
        legend lines that carry no value are dropped (the cell name is on the symbol and in its netlist format), and
        the units footer stays only when some value is shown. display.legend_lines is unchanged (the draw.io
        re-verification reads the legend for models hidden on devices)."""
        import copy
        from ..display import LEGEND_FOOTER
        lines = [ln for ln in (inst.label or "").split("\n") if ln.strip()]
        keep = [ln for ln in lines if ln != LEGEND_FOOTER and not re.match(r"^\S+ \((subckt|blackbox)\):\s*$", ln)]
        valued = any(":" in ln and ln.split(":", 1)[1].strip() for ln in keep)
        dev_vals = any(re.search(r"\d", ln) for i in self.sch.insts.values() if i.role == "device"
                       for ln in (i.label or "").split("\n")[1:])
        if keep and (valued or dev_vals):
            keep.append(LEGEND_FOOTER)
        elif not keep and dev_vals and LEGEND_FOOTER in lines:
            keep = [LEGEND_FOOTER]
        if not keep:
            return
        q = copy.copy(inst)
        q.label = "\n".join(keep)
        self.note(q)

    # ---------------------------------------------------------------- whole drawing
    def run(self) -> XDoc:
        sch = self.sch
        for inst in sch.insts.values():
            r = inst.role
            if r == "device":
                self.device(inst)
            elif r in ("gnd", "vdd", "vneg", "body"):
                self.rail(inst)
            elif r == "port":
                self.port(inst)
            elif r == "netlabel":
                self.netlabel(inst)
            elif r == "annot":
                self.note(inst, "n2s_note_net.sym")
            elif r == "legend":
                self.legend(inst)
            elif r == "alias" and railspec.parse_bulk_default(inst.label or ""):
                self.note(inst)                   # round 6b: the declared bulk default ('nmos bulk = N') is shown
            # 'directives' text cells are shown by the code block that also netlists the cards
        missing_ports = [p for p in self.port_order if p not in self.emitted_ports]
        if missing_ports:
            # safety net: a declared port that no drawn glyph could carry (e.g. a rail drawn only by labels) gets a
            # pin glyph in a column at the left margin, joined to its net BY NAME (the net is named in the drawing)
            # round 6b (dev audit: unused pins vdd/vss parked in the top-left corner, widening the drawing): they
            # join the column of the left-edge port pins, on free rows below them, and pins whose net occurs
            # nowhere in the drawing carry a note 'not connected: ...'
            boxes = [(i.x, i.y, i.x + i.sym.w, i.y + i.sym.h) for i in sch.insts.values()]
            for w in sch.wires:
                for (ax, ay), (bx, by) in zip(w.pts, w.pts[1:]):
                    boxes.append((min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)))
            left = [i for i in sch.insts.values() if i.role == "port" and not i.flipH]
            if left:
                x0 = min(i.pin_xy("t")[0] for i in left)
                y = max(i.pin_xy("t")[1] for i in left) + 40
            else:
                x0 = min(b[0] for b in boxes) - 40 if boxes else 0
                y = min(b[1] for b in boxes) if boxes else 0
            drawn = set(self.labels) | {self.net(w.net) for w in sch.wires if getattr(w, "net", None)}
            nc = [n for n in missing_ports if self.net(n) not in drawn]
            self._need("n2s_iopin.sym", label_symbol_text("n2s_iopin.sym"))
            for net in [n for n in missing_ports if n not in nc] + nc:
                w_txt = 22 + 8 * (len(net) + 1)          # the glyph and its name text, left of the pin
                while any(b[0] < x0 + 2 and b[2] > x0 - w_txt and b[1] < y + 12 and b[3] > y - 12 for b in boxes):
                    y += 10
                self._label(net, x0, y, "n2s_iopin.sym", prefix="p", role="port", port=True)
                boxes.append((x0 - w_txt, y - 12, x0 + 2, y + 12))
                self.emitted_ports.add(net)
                y += 30
            if nc:                                   # the note under the column, on a free row
                txt = "not connected: " + ", ".join(nc)
                nx = x0 - 22 - 8 * (max(len(n) for n in nc) + 1)
                while any(b[0] < nx + 7 * len(txt) and b[2] > nx and b[1] < y + 6 and b[3] > y - 10 for b in boxes):
                    y += 10
                self._need("n2s_note.sym", note_symbol_text("n2s_note.sym"))
                self.doc.insts.append(XInst("n2s_note.sym", nx, y - 8, 0, 0, {"name": self._cname("t"), "txt": txt},
                                            "note", ""))
            self.doc.issues.append(f"ports joined by name from the interface column: {missing_ports}"
                                   + (f"; not connected: {nc}" if nc else ""))
        self._unconnected_note()
        self._wires()
        self._cards()
        self.doc.sidecar = self.sidecar()
        return self.doc

    def _unconnected_note(self):
        """Round 6b: declared pins whose net reaches no device pin (drawn by the engine in the interface column) carry
        a note 'not connected: ...' under them, so a reader knows why they have no wire."""
        used = {self.net(n) for d in self.c.devices for n in d.pins.values()}
        pins = [xi for xi in self.doc.insts if xi.role == "port" and xi.props.get("lab") not in used]
        if not pins or any(xi.role == "note" and str(xi.props.get("txt", "")).startswith("not connected:")
                           for xi in self.doc.insts):
            return
        names = sorted({str(xi.props["lab"]) for xi in pins})
        x = min(xi.x for xi in pins) - 22 - 8 * (max(len(n) for n in names) + 1)
        y = max(xi.y for xi in pins) + 16
        self._need("n2s_note.sym", note_symbol_text("n2s_note.sym"))
        self.doc.insts.append(XInst("n2s_note.sym", x, y, 0, 0,
                                    {"name": self._cname("t"), "txt": "not connected: " + ", ".join(names)}, "note", ""))

    def _wires(self):
        dots = [(x, y) for (x, y, _n2) in self.sch.dots.values()]
        from ..eda.xschem import _interior
        for w in self.sch.wires:
            for a, b in zip(w.pts, w.pts[1:]):
                if abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9:
                    continue
                cuts = [a, b] + [d for d in dots if _interior(d, a, b)]
                cuts.sort(key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
                for p, q in zip(cuts, cuts[1:]):
                    if abs(p[0] - q[0]) < 1e-9 and abs(p[1] - q[1]) < 1e-9:
                        continue
                    self.doc.wires.append(XWire(p[0], p[1], q[0], q[1], self.net(w.net) if w.net else ""))

    def _cards(self):
        from dataclasses import replace
        from ..eda.spice_out import _card_lines, _directive_lines, _subckt_lines
        nm_spice = N.NameMap("xschem", dict(self.nm.inst), dict(self.nm.net))
        from ..realize import CELL_SYMBOLS
        definitions = {name: sd for name, sd in (self.c.subckts or {}).items()
                       if not getattr(sd, "drawn", False) and name not in CELL_SYMBOLS}
        card = _card_lines(self.c, nm_spice, "spice") + _subckt_lines(replace(self.c, subckts=definitions), nm_spice,
                                                                        "spice")
        tb = _directive_lines(self.c)
        if not (card or tb):
            return
        # round 6b (dev audit: an empty band under the telescopic OTAs held only the cards): the code blocks sit beside
        # the visible legend, or right under it, measured without the hidden 'directives' cell they replace
        xs, ys = [], []
        for i in self.sch.insts.values():
            if i.role == "directives":
                continue
            b = i.bbox()
            xs += [b[0], b[2]]
            ys += [b[1], b[3]]
        for w in self.sch.wires:
            for px, py in w.pts:
                xs.append(px)
                ys.append(py)
        x0, x1, y1 = (min(xs), max(xs), max(ys)) if xs else (0, 0, 0)
        legend = [i for i in self.sch.insts.values() if i.role == "legend"]
        shown = {xi.ref for xi in self.doc.insts if xi.role == "note"}
        lg = next((i for i in legend if i.id in shown), None)
        # round-6b review: the engine stacks the alias cells (the drawn bulk default 'nmos bulk = vss') under the
        # legend; the code blocks clear that whole shown text stack, not only the legend
        stack = [i for i in self.sch.insts.values() if i.role in ("legend", "alias") and i.id in shown]
        blocks = [(nm_, ls) for nm_, ls in (("n2s_cards", card), ("n2s_testbench", tb)) if ls]
        side = False
        if lg is not None:
            bx = max(i.x + i.sym.w for i in stack) + 40
            need = sum(CODE_CHAR_W * max(len(t) for t in ls) + 40 for _, ls in blocks)
            if bx + need <= max(x1, lg.x + lg.sym.w):
                x, y, side = bx, lg.y, True
            else:
                x, y = x0, max(i.y + i.sym.h for i in stack) + 20
        else:
            x, y = x0, y1 + 30
        for nm_, ls in blocks:
            self._need("n2s_code.sym", CODE_SYM)
            self.doc.insts.append(XInst("n2s_code.sym", x, y, 0, 0,
                                        {"name": nm_, "only_toplevel": "false", "value": "\n".join(ls)}, "code"))
            if side:
                x += CODE_CHAR_W * max(len(t) for t in ls) + 40
            else:
                y += 40 + 20 * len(ls)

    def sidecar(self) -> dict:
        c = self.c
        return {"n2s_xschem": 1, "style": "house", "cell": self.doc.cell, "ir_name": c.name,
                "source_sha256": (getattr(c, "meta", None) or {}).get("source_sha256"),
                "dialect": getattr(c, "dialect", None), "name_map": self.nm.to_dict(),
                "labels": sorted(self.labels | {self.net(n) for n in self.body_nets}),
                "pins": {d.name: dict(d.pins) for d in c.devices if d.kind != "coupling"},
                "globals": sorted(g for g in (getattr(c, "globals", None) or set()) if g != "0"),
                "ports": [{"name": p.name, "dir": p.direction} for p in
                          (getattr(getattr(c, "interface", None), "ports", None) or [])] or
                         [{"name": p, "dir": None} for p in (getattr(c, "ports", None) or [])],
                "pdk": None, "issues": list(self.doc.issues)}


def house_doc(sch, c, cell: str | None = None) -> XDoc:
    return HouseWriter(sch, c, cell).run()


# ------------------------------------------------------------------------------------------------ emission
def _tcl_props(props: dict) -> str:
    """Property string as one Tcl word: braces, with the .sch escaping of `_props` (balanced)."""
    s = _props(props)
    return s if s.startswith("{") else "{" + s + "}"


def _ordered(doc: XDoc) -> list:
    """Instances with ports in declared interface order first (xschem derives the subckt header from C order)."""
    ports = [i for i in doc.insts if i.role == "port"]
    ports.sort(key=lambda i: int(i.props.get("sim_pinnumber", 10 ** 6)))
    return ports + [i for i in doc.insts if i.role != "port"]


def objects_to_tcl(doc: XDoc, out_sch: str) -> str:
    """xschem script that builds the drawing from an empty schematic and saves it to `out_sch`."""
    lines = ["# n2s house-style build script (generated): every object is created by xschem itself",
             "xschem clear force"]
    for i in _ordered(doc):
        lines.append(f"xschem instance {{{i.sym}}} {_n(i.x)} {_n(i.y)} {i.rot} {i.flip} {_tcl_props(i.props)}")
    for w in doc.wires:
        lines.append(f"xschem wire {_n(w.x1)} {_n(w.y1)} {_n(w.x2)} {_n(w.y2)} {{{('lab=' + w.net) if w.net else ''}}}")
    lines.append(f"xschem saveas {{{out_sch}}}")
    return "\n".join(lines) + "\n"


def objects_to_sch(doc: XDoc) -> str:
    out = [XSCHEM_HEADER, "G {}", "K {}", "V {}", "S {}", "E {}"]
    for w in doc.wires:
        out.append(f"N {_n(w.x1)} {_n(w.y1)} {_n(w.x2)} {_n(w.y2)} {{{('lab=' + w.net) if w.net else ''}}}")
    for i in _ordered(doc):
        out.append(f"C {{{i.sym}}} {_n(i.x)} {_n(i.y)} {i.rot} {i.flip} {_props(i.props)}")
    return "\n".join(out) + "\n"


def sidecar_json(doc: XDoc) -> str:
    return json.dumps(doc.sidecar, indent=1, sort_keys=True)


__all__ = ["XInst", "XWire", "XDoc", "HouseWriter", "house_doc", "objects_to_tcl", "objects_to_sch", "sidecar_json",
           "device_symbol_text", "label_symbol_text", "note_symbol_text"]
