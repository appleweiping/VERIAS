"""Standard-cell recognition for drawing (round 5, ALIGN review).

Designers draw instances of logic cells as gate symbols (inverter, NAND, NOR) and amplifier cells as a triangle,
instead of their transistors (the official ALIGN drawings: clocked comparator with two NOR gates, non-overlapping clock
generator, charge pump, switched-capacitor filter with its OTA). This module decides, from a cell's own netlist, which
symbol it has; nothing is taken from names except the polarity order of differential pins.

  cell_function(cell)   {'kind': 'inv'|'nand'|'nor'|'ota', 'in': [...], 'out': [...], 'top': [...], 'bottom': [...]}
                        or None. Static CMOS gates: inputs gate exactly one NMOS and one PMOS each, the output is the
                        one port on both pull-up and pull-down drains, the pull-down network is all-series (NAND) or
                        all-parallel (NOR); 1 input = inverter. Amplifier: two gate-only ports drive a source-coupled
                        pair; outputs are drain ports that are not diode-connected; supply / ground ports from the
                        source pins of the PMOS / NMOS devices; every other port is a bias pin.
  symbol_cells(text)    {cell name: function} of the cells a deck instantiates that have a symbol (the input builder
                        writes them as a '*n2s:keep' pragma, so generator and certificate read the same blocks).
"""
from __future__ import annotations

import re

from .intent import _lr_rank

MOS = ("nmos", "pmos")


def _ports_by_pins(cell):
    gate, ds, srcs = {}, {}, {"nmos": set(), "pmos": set()}
    for d in cell.devices:
        if d.kind not in MOS:
            continue
        gate.setdefault(d.pins.get("g"), []).append(d)
        for r in ("d", "s"):
            ds.setdefault(d.pins.get(r), []).append(d)
        srcs[d.kind].add(d.pins.get("s"))
        srcs[d.kind].add(d.pins.get("b"))
    return gate, ds, srcs


def _gate_function(cell):
    devs = cell.devices
    if not devs or any(d.kind not in MOS for d in devs):
        return None
    ports = list(cell.ports)
    gate, ds, _ = _ports_by_pins(cell)
    n = [d for d in devs if d.kind == "nmos"]
    p = [d for d in devs if d.kind == "pmos"]
    if len(n) != len(p) or not n:
        return None
    ins = [x for x in ports if x in gate and x not in ds]
    outs = [x for x in ports if x in ds and any(d.kind == "nmos" for d in ds[x]) and any(d.kind == "pmos" for d in ds[x])]
    if len(outs) != 1 or len(ins) != len(n):
        return None
    out = outs[0]
    for x in ins:
        kinds = sorted(d.kind for d in gate[x])
        if kinds != ["nmos", "pmos"]:
            return None
    vdd = [x for x in ports if x not in ins and x != out and x in ds and all(d.kind == "pmos" for d in ds[x])]
    gnd = [x for x in ports if x not in ins and x != out and x in ds and all(d.kind == "nmos" for d in ds[x])]
    if len(vdd) != 1 or len(gnd) != 1:
        return None
    rest = [x for x in ports if x not in ins + [out] + vdd + gnd]
    if rest:
        return None

    def topology(devs_k, rail):
        """'parallel' if every device spans output-rail directly, 'series' if they form one chain, else None."""
        if all({d.pins["d"], d.pins["s"]} == {out, rail} for d in devs_k):
            return "parallel"
        nets = {}
        for d in devs_k:
            for r in ("d", "s"):
                nets[d.pins[r]] = nets.get(d.pins[r], 0) + 1
        ends = sorted(k for k, v in nets.items() if v == 1)
        if sorted([out, rail]) == ends and all(v == 2 for k, v in nets.items() if k not in (out, rail)):
            return "series"
        return None
    tn, tp = topology(n, gnd[0]), topology(p, vdd[0])
    if len(n) == 1 and tn and tp:
        kind = "inv"
    elif tn == "series" and tp == "parallel":
        kind = "nand"
    elif tn == "parallel" and tp == "series":
        kind = "nor"
    else:
        return None
    return {"kind": kind, "in": ins, "out": [out], "top": vdd, "bottom": gnd}


def _ota_function(cell):
    devs = [d for d in cell.devices if d.kind in MOS]
    if len(devs) < 4 or len(devs) != len(cell.devices):
        return None
    ports = list(cell.ports)
    gate, ds, srcs = _ports_by_pins(cell)
    gate_only = [x for x in ports if x in gate and x not in ds]
    pair = None
    for i, a in enumerate(gate_only):
        for b in gate_only[i + 1:]:
            da = [d for d in gate[a]]
            db = [d for d in gate[b]]
            if len(da) == 1 and len(db) == 1 and da[0].kind == db[0].kind and da[0].pins["s"] == db[0].pins["s"]:
                pair = (a, b)
    if pair is None:
        return None
    lr = _lr_rank(*pair)
    ins = [lr[1], lr[0]] if lr else list(pair)        # p (non-inverting) first: drawn at the '+' input
    outs = [x for x in ports if x in ds and x not in ins
            and not any(d.pins.get("g") == x and x in (d.pins.get("d"), d.pins.get("s")) for d in devs)
            and not (x in srcs["pmos"] and all(d.kind == "pmos" and d.pins.get("s") == x for d in ds[x]))
            and not (x in srcs["nmos"] and all(d.kind == "nmos" and d.pins.get("s") == x for d in ds[x]))]
    if not outs or len(outs) > 2:
        return None
    if len(outs) == 2:
        o = _lr_rank(*outs)
        outs = list(o) if o else outs                    # n output on top (as drawn officially)
    vdd = [x for x in ports if x not in ins + outs and x in ds and all(d.kind == "pmos" and d.pins.get("s") == x
                                                                         for d in ds[x])]
    gnd = [x for x in ports if x not in ins + outs + vdd and x in ds
           and all(d.kind == "nmos" and d.pins.get("s") == x for d in ds[x])]
    gnd += [x for x in ports if x not in ins + outs + vdd + gnd and x not in gate and x not in ds]   # bulk-only
    bias = [x for x in ports if x not in ins + outs + vdd + gnd]
    ptype = [x for x in bias if x in gate and all(d.kind == "pmos" for d in gate[x])]
    ntype = [x for x in bias if x not in ptype]
    return {"kind": "ota", "in": ins, "out": outs, "top": vdd + ptype, "bottom": gnd + ntype}


def cell_function(cell):
    """Symbol function of a subcircuit definition (see module doc), or None."""
    if cell is None or not getattr(cell, "devices", None):
        return None
    return _gate_function(cell) or _ota_function(cell)


def _has_logic(cell) -> bool:
    """A complementary MOS pair with shared gate and drain whose sources are the cell's two supply nets (an inverter
    inside a larger cell: digital control logic)."""
    devs = [d for d in cell.devices if d.kind in MOS]
    for n in devs:
        if n.kind != "nmos":
            continue
        for p in devs:
            if p.kind == "pmos" and p.pins.get("g") == n.pins.get("g") and p.pins.get("d") == n.pins.get("d") \
                    and p.pins.get("s") != n.pins.get("s"):
                return True
    return False


def block_function(cell):
    """Cells drawn as one block (round 5; the official RF figures abstract them): a cell that mixes static-CMOS control
    logic with other devices (e.g. a digitally switched capacitor bank), or a pure resistor network (a bias / load
    resistor made of several segments). Returns {'kind': 'block'} or None; gates and amplifiers are cell_function's."""
    devs = list(getattr(cell, "devices", None) or [])
    if len(devs) < 2 or cell_function(cell):
        return None
    kinds = {d.kind for d in devs}
    if kinds == {"res"}:
        return {"kind": "block", "why": "resistor network"}
    if _has_logic(cell) and kinds - set(MOS):
        return {"kind": "block", "why": "control logic mixed with other devices"}
    return None


def gate_pins(c) -> dict:
    """Round 7 (flag glyphio): {instance: (input roles, output roles, rail roles)} of the instances of `c` whose cell is
    drawn as an inverter / NAND / NOR glyph (cell_function kind inv / nand / nor, pin names matching the instance's
    pins - the test of n2s.logic_template.detect). Roles are the instance's pin roles 'p<i>' (port order). A glyph's
    inputs read their nets like transistor gates, its output drives its net like a drain, its top / bottom pins are
    its supplies. Amplifier and block glyphs are not gates and are left out."""
    from .sc_template import formal_role_map
    fns = {str(k).lower(): cell_function(v) for k, v in (getattr(c, "subckts", None) or {}).items()}
    out = {}
    for d in c.devices:
        fn = fns.get(str(d.model).lower()) if d.kind == "subckt" else None
        if not fn or fn.get("kind") not in ("inv", "nand", "nor"):
            continue
        names = list(getattr(d, "pin_names", None) or [])
        if len(names) != len(d.pins):
            continue
        definition = next((v for k, v in c.subckts.items() if str(k).lower() == str(d.model).lower()), None)
        role = formal_role_map(d, getattr(definition, "ports", ()))
        if role is None:
            continue
        try:
            ins = tuple(role[n] for n in fn["in"])
            outs = tuple(role[n] for n in fn["out"])
            rails = tuple(role[n] for n in list(fn["top"]) + list(fn["bottom"]))
        except KeyError:
            continue
        if len(outs) != 1 or not all(r in d.pins for r in ins + outs + rails):
            continue
        out[d.name] = (ins, outs, rails)
    return out


def glyph_driven(c) -> dict:
    """Round 7 (flag glyphio): {net: (instance, output role)} of the nets driven by exactly one inverter / NAND / NOR
    glyph output and by nothing else - every other pin on the net only reads it (a glyph input, a transistor gate /
    base) or is a capacitor terminal (the clock generator's A-D, the comparator's Q / QB)."""
    gp = gate_pins(c)
    if not gp:
        return {}
    drv, other = {}, set()
    for d in c.devices:
        g = gp.get(d.name)
        for r, n in d.pins.items():
            if g is not None and r in g[1]:
                drv.setdefault(n, []).append((d.name, r))
            elif g is not None and r in g[0]:
                continue
            elif (d.kind in ("nmos", "pmos") and r == "g") or (d.kind in ("npn", "pnp") and r == "b") or d.kind == "cap":
                continue
            else:
                other.add(n)
    return {n: v[0] for n, v in drv.items() if len(v) == 1 and n not in other}


def symbol_cells(text: str, name: str = "deck") -> dict:
    """{cell: function} for every subcircuit the deck defines and instantiates that has a symbol (round 5)."""
    from .netlist import parse_netlist
    c = parse_netlist(text, name, profile="r3", title=False)
    used = set()
    for scope in [c] + list((c.subckts or {}).values()):
        for d in scope.devices:
            if d.kind == "subckt":
                used.add(str(d.model).lower())
    out = {}
    for k, cell in (c.subckts or {}).items():
        if str(k).lower() in used or str(cell.name).lower() in used:
            fn = cell_function(cell) or block_function(cell)
            if fn:
                out[cell.name] = fn
    return out


__all__ = ["cell_function", "block_function", "symbol_cells", "gate_pins", "glyph_driven"]
_ = re
