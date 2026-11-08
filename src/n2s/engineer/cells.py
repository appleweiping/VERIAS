"""Cell symbols for preserved hierarchy (round 6).

A subcircuit instance stays ONE symbol in its parent's drawing; its definition is drawn as its own cell (.sch) and
xschem netlists the design hierarchically. The symbol's shape and pin sides follow the cell's role, like a designer
draws them:
  amplifier (OTA/op-amp/comparator-like: >= 2 inputs, >= 1 output)  triangle; inputs on the left edge, outputs at the
                                                                     tip, supplies on top, grounds at the bottom,
                                                                     bias/other pins on the top/bottom edges
  inverter / buffer (1 input, 1 output)                              triangle (+ bubble for an inverter)
  anything else                                                       box; inputs left, outputs right, supplies top,
                                                                     grounds bottom, the rest split left/right
Pins are named by the definition's port names (engine pin_map = identity), on the 10-px grid.
"""
from __future__ import annotations

import re

from ..symbols import C, L, Symbol, T

SUPPLY = re.compile(r"^(vdd|vcc|avdd|dvdd|vdda|vddd|vpwr|vdd!|vpp|vs\+|supply|vps$|vpos$)", re.I)
GROUND = re.compile(r"^(vss|gnd|0|agnd|dgnd|vssa|vgnd|vss!|gnd!|vee)$", re.I)
OUT = re.compile(r"^(v?out|vo|o|y|q|z|outp|outn|vop|von|voutp|voutn|output)", re.I)
INP = re.compile(r"^(v?in|vi|a|b|c|d|inp|inn|vip|vin|vinp|vinn|input|in\d)", re.I)


def classify_ports(ports, c_def=None) -> dict:
    """{port: 'supply'|'ground'|'in'|'out'|'other'} from names, refined by the definition's devices when given
    (a port driving only gates = input; a port on channel terminals and on no gate = output)."""
    out = {}
    gate, chan = set(), set()
    sup_c, gnd_c = set(), set()                      # round 6b: rails by connectivity (dev cdb_wl: 'vps' was an output)
    if c_def is not None:
        from ..realize import CELL_SYMBOLS
        for d in c_def.devices:
            for r, n in d.pins.items():
                if (d.kind in ("nmos", "pmos") and r == "g") or (d.kind in ("npn", "pnp") and r == "b"):
                    gate.add(n)
                elif r != "b":
                    chan.add(n)
            if d.kind == "pmos" and d.pins.get("b"):         # a well tie: the supply
                sup_c.add(d.pins["b"])
            elif d.kind == "nmos" and d.pins.get("b"):
                gnd_c.add(d.pins["b"])
            elif d.kind in ("subckt", "blackbox"):           # a child cell's supply / ground pin (children first)
                sym = CELL_SYMBOLS.get(str(getattr(d.model, "text", d.model)))
                pc = getattr(sym, "port_class", None) or {}
                for r, n in d.pins.items():
                    (sup_c if pc.get(r) == "supply" else gnd_c if pc.get(r) == "ground" else set()).add(n)
    io = re.compile(r"^(v?in|v?out|vi|vo|inp|inn|outp|outn|clk|phi|en|vb|vbias|ib|bias|id|iref|ibias)", re.I)
    for p in ports:
        if SUPPLY.match(p):
            out[p] = "supply"
        elif GROUND.match(p):
            out[p] = "ground"
        elif p in sup_c and p not in gnd_c and p not in gate and not io.match(p):
            out[p] = "supply"
        elif p in gnd_c and p not in sup_c and p not in gate and not io.match(p):
            out[p] = "ground"
        elif OUT.match(p):
            out[p] = "out"
        elif re.match(r"^(vbias|vb|ib|bias|id|iref|ibias|clk|phi|en)", p, re.I):
            out[p] = "other"
        elif INP.match(p) or (p in gate and p not in chan):
            out[p] = "in"
        elif p in chan and p not in gate:
            out[p] = "out"
        else:
            out[p] = "other"
    return out


def _grid(v):
    return int(round(v / 10.0)) * 10


def _sign_by_name(p):
    if re.search(r"(p|plus|\+|pos)$", p, re.I):
        return "+"
    if re.search(r"(n|m|minus|-|neg)$", p, re.I):
        return "-"
    return None


def _diff_pair(names):
    """(plus, minus) when exactly one pin of `names` is named positive and one negative (vinp/vinn, outp/outn)."""
    plus = [p for p in names if _sign_by_name(p) == "+"]
    minus = [p for p in names if _sign_by_name(p) == "-"]
    return (plus[0], minus[0]) if len(plus) == 1 and len(minus) == 1 else None


def _fd_polarity_order(ins: list, outs: list) -> tuple:
    """Round 6b (official-drawing convention, dev ALIGN SC filters): a fully differential amplifier symbol has the
    '+' input above the '-' input and the '-' output above the '+' output, so the top input-to-output path is the
    inverting one and each half of a mirrored circuit (input network, feedback capacitor, output load) stays on its
    own side of the horizontal axis. The declared order (vinn before vinp, voutn before voutp) put net64 on top at
    the input but voutp at the bottom of the output, so the feedback capacitors had to cross and the plan drew the
    halves upside down against the designer's drawing. Single-output amplifiers keep the declared order."""
    dpi, dpo = _diff_pair(ins), _diff_pair(outs) if len(outs) == 2 else None
    if not (dpi and dpo):
        return ins, outs
    ins, outs = list(ins), list(outs)
    i, j = ins.index(dpi[0]), ins.index(dpi[1])
    if i > j:
        ins[i], ins[j] = ins[j], ins[i]
    if outs.index(dpo[0]) < outs.index(dpo[1]):
        outs.reverse()
    return ins, outs


def _input_signs(ins) -> dict:
    """'+' / '-' marks of a two-input amplifier: by name first (..p / plus / + -> '+', ..n / ..m / minus / - -> '-'),
    the other input gets the opposite sign; by position (first '+') only when no name decides. Never two equal
    marks (the old rule gave 'inn, inp' two '+'). With more inputs (a bias input beside the pair) the named pair
    alone gets its marks."""
    by_name = _sign_by_name
    if len(ins) != 2:
        dp = _diff_pair(ins)
        return {dp[0]: "+", dp[1]: "-"} if dp else {}
    a, b = ins
    sa, sb = by_name(a), by_name(b)
    if sa and sb and sa != sb:
        return {a: sa, b: sb}
    if sa and not sb:
        return {a: sa, b: "-" if sa == "+" else "+"}
    if sb and not sa:
        return {b: sb, a: "-" if sb == "+" else "+"}
    return {a: "+", b: "-"}


def cell_symbol(cell: str, ports, c_def=None, kind_hint: str = "") -> Symbol:
    cls = classify_ports(ports, c_def)
    ins = [p for p in ports if cls[p] == "in"]
    outs = [p for p in ports if cls[p] == "out"]
    sup = [p for p in ports if cls[p] == "supply"]
    gnd = [p for p in ports if cls[p] == "ground"]
    oth = [p for p in ports if cls[p] == "other"]
    n_dev = len(getattr(c_def, "devices", []) or [])
    shape = "box"
    if len(ins) == 1 and len(outs) == 1 and n_dev <= 4:
        shape = "inv"
    elif len(ins) >= 2 and 1 <= len(outs) <= 2 and (n_dev >= 4 or re.search(r"ota|amp|opamp|comp", cell, re.I)):
        shape = "amp"
    if re.search(r"nor|nand|and|or|xor|latch|dff", cell, re.I) and shape != "inv":
        shape = "box"
    pins, prims, signs = {}, [], {}
    if shape == "amp":
        ins, outs = _fd_polarity_order(ins, outs)
    if shape in ("amp", "inv"):
        top_pins = sup + oth[: (len(oth) + 1) // 2]
        bot_pins = gnd + oth[(len(oth) + 1) // 2:]
        n_side = max(len(ins), 2)
        h = max(60 if shape == "inv" else 100, 20 * (n_side + 1), 20 * (len(outs) + 1))
        h = _grid(h)
        # round 6b: top / bottom pins 40 apart (20 left one grid column between a rail glyph, a pin's name label and
        # the next pin's wire: dev cdb_lfa SC filter, vbiasp1 unroutable at every pitch); they stay in the left 45 %
        # of the slanted edge, so the symbol widens with their number
        n_tb = max(len(top_pins), len(bot_pins))
        w = max(60 if shape == "inv" else 120, 20 * (n_tb + 1) * 2 + 40, (40 * n_tb + 30) / 0.45 + 20 if n_tb else 0)
        w = _grid(w)
        lx, tipx = 10, w - 10
        cy = h / 2
        prims.append(L((lx, 0), (tipx, cy), (lx, h), (lx, 0)))
        signs = _input_signs(ins) if shape == "amp" else {}
        for i, p in enumerate(ins):
            y = _grid(h * (i + 1) / (len(ins) + 1))
            pins[p] = (0, y)
            prims.append(L((0, y), (lx, y)))
            if p in signs:
                prims.append(T(lx + 8, y, signs[p], 10))
        for i, p in enumerate(outs):
            y = _grid(cy + (i - (len(outs) - 1) / 2) * 20)
            pins[p] = (w, y)
            xe = tipx - abs(y - cy) * (tipx - lx) / cy
            prims.append(L((xe, y), (w, y)))
        if shape == "inv":
            prims.append(C(tipx + 3, cy, 3))
        # top / bottom pins on the slanted edges: x in the left half, edge y from the triangle equation
        for group, top in ((top_pins, True), (bot_pins, False)):
            for i, p in enumerate(group):
                x = _grid(lx + 30 + 40 * i)
                ye = (x - lx) * cy / (tipx - lx)
                if top:
                    pins[p] = (x, 0)
                    prims.append(L((x, 0), (x, ye)))
                else:
                    pins[p] = (x, h)
                    prims.append(L((x, h), (x, h - ye)))
    else:
        left = ins + oth[: (len(oth) + 1) // 2]
        right = outs + oth[(len(oth) + 1) // 2:]
        n = max(len(left), len(right), 1)
        hi = 20 * (n + 1)
        h = hi + 20
        w = max(80, _grid(20 * (max(len(sup), len(gnd)) + 1)))
        prims.append(L((10, 10), (w - 10, 10), (w - 10, h - 10), (10, h - 10), (10, 10)))
        for i, p in enumerate(left):
            y = 10 + 20 * (i + 1)
            pins[p] = (0, y)
            prims.append(L((0, y), (10, y)))
        for i, p in enumerate(right):
            y = 10 + 20 * (i + 1)
            pins[p] = (w, y)
            prims.append(L((w - 10, y), (w, y)))
        for i, p in enumerate(sup):
            x = _grid(w * (i + 1) / (len(sup) + 1))
            pins[p] = (x, 0)
            prims.append(L((x, 0), (x, 10)))
        for i, p in enumerate(gnd):
            x = _grid(w * (i + 1) / (len(gnd) + 1))
            pins[p] = (x, h)
            prims.append(L((x, h - 10), (x, h)))
    sym = Symbol(f"sub_{re.sub(r'[^A-Za-z0-9_]', '_', cell)}_{len(ports)}", int(w), int(h), pins, prims,
                 label_xy=(int(w) + 6, 6), label_align="left")      # text beside the box: top/bottom pins stay free
    sym.cell = cell
    sym.shape = shape
    sym.pin_signs = signs if shape == "amp" else {}
    sym.port_class = cls
    return sym


__all__ = ["cell_symbol", "classify_ports"]
