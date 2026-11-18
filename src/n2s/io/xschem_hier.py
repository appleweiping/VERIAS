"""Hierarchical xschem designs: one editable cell schematic per drawable sub-circuit definition (round 7).

The project goal keeps the netlist hierarchy in the delivered schematic. For a top drawing whose blocks are
instances of sub-circuits defined in the deck:
  * a definition is DRAWABLE when its devices are all primitive devices (netlist.PIN_ROLES kinds) or instances of
    drawable definitions, and its text has no behavioural sources (B cards); behavioural cells (ideal op-amps, logic
    gates written with B sources) stay primitive blocks whose definition text travels with the deck;
  * every drawable cell is drawn by the engine (bottom-up), written as <cell>.sch, and gets a <cell>.sym of type
    subcircuit with the block geometry used in its parents and pins named and ordered as the definition's ports;
  * parent instances of the cell reference <cell>.sym, so xschem's netlister descends into <cell>.sch and emits
    `.subckt <cell> ...` from the drawing itself - the hierarchy is verified by netlisting, not assumed;
  * a cell's mutual inductances (K cards of the definition) are written into <cell>.sch as coupling annotations
    (xschem.drawing_to_records completes them from the cell circuit), so they are netlisted inside the `.subckt`.

    write_design(top_drawing, circuit, deck_text, out_dir, time_limit=5.0) -> dict
"""
from __future__ import annotations

import re
from pathlib import Path

from ..netlist import PIN_ROLES, Circuit
from . import xschem as XS

_BEH = re.compile(r"(?ims)^\.subckt\s+(\S+)(.*?)^\.ends")


def behavioural_cells(deck_text: str) -> set:
    return {name for name, body in _BEH.findall(deck_text or "") if re.search(r"(?im)^\s*[Bb]\w*\s", body)}


def drawable_cells(circuit: Circuit, deck_text: str) -> list:
    """Drawable definitions used (transitively) by the top, children first."""
    beh = behavioural_cells(deck_text)
    subs = circuit.subckts or {}
    memo: dict = {}

    def ok(m, stack=()):
        if m in memo:
            return memo[m]
        if m not in subs or m in beh or m in stack:
            memo[m] = False
            return False
        sub = subs[m]
        good = bool(sub.devices) and all(
            d.kind in PIN_ROLES or (d.kind == "subckt" and ok(d.model, stack + (m,))) for d in sub.devices)
        memo[m] = good
        return good

    order: list = []

    def visit(m):
        if m in order or not ok(m):
            return
        for d in subs[m].devices:
            if d.kind == "subckt":
                visit(d.model)
        order.append(m)

    for d in circuit.devices:
        if d.kind == "subckt":
            visit(d.model)
    return order


def cell_circuit(circuit: Circuit, model: str) -> Circuit:
    import copy

    sub = circuit.subckts[model]
    c = Circuit(name=model, devices=copy.deepcopy(sub.devices), ports=list(sub.ports),
                subckts={k: v for k, v in circuit.subckts.items() if k != model}, couplings=list(sub.couplings))
    return c


def _subcircuit_symbol(model: str, block: XS.HouseSym, ports: list) -> XS.HouseSym:
    """The block's geometry as a type=subcircuit symbol named <model>.sym, pins named as the definition's ports."""
    by_lower = {p.lower(): p for p in ports}
    geo = {r.lower(): (x, y) for r, x, y in block.pins}     # a read-back cell symbol has its pins in port case
    # a generic block (n2s_sub<n>.sym, pins p0..p<n-1>) has its pins in the order of the definition's ports - the
    # contract the editor-scripting prompts state - so p<i> becomes port i
    generic = len(geo) == len(ports) and all(re.fullmatch(r"p\d+", r) for r in geo)
    pins = []
    for i, p in enumerate(ports):
        role = p.lower()
        if role not in geo and generic:
            role = f"p{i}"
        if role not in geo:
            # duplicate-port suffixes (_2, ...) from netlist._resolve_x_cards
            cand = [r for r in geo if r.split("_")[0] == role]
            if not cand:
                raise XS.GeometryMismatch(f"{model}: port {p} has no pin on the block")
            role = cand[0]
        pins.append((by_lower.get(p.lower(), p), *geo.pop(role)))
    f = f"{model}.sym"
    h = XS.HouseSym(f, "subckt", "subcircuit", tuple(pins), "", "@name @pinlist @symname", "name=X1",
                    block.w, block.h, block.prims)
    XS._BLOCKS[f] = h
    return h


def write_design(top_drawing, circuit: Circuit, deck_text: str, out_dir, *, time_limit: float = 5.0,
                 top_name: str = "design") -> dict:
    from ..engine7 import realize_plan

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cells = drawable_cells(circuit, deck_text)
    info = {"cells": {}, "primitive": sorted({d.model for d in circuit.devices if d.kind == "subckt"} - set(cells))}
    symbols: dict = {}

    def write(dr, circ, path):
        wires, recs = XS.drawing_to_records(dr, circ)
        devs = {d.name: d for d in circ.devices}
        for r in recs:
            name = r.props.get("name")
            d = devs.get(name)
            if d is None or d.kind != "subckt" or d.model not in cells:
                continue
            block = XS.house_symbol(r.sym)
            sym = symbols.get(d.model)
            if sym is None:
                sym = _subcircuit_symbol(d.model, block, circuit.subckts[d.model].ports)
                symbols[d.model] = sym
            elif (sym.w, sym.h) != (block.w, block.h):
                raise XS.GeometryMismatch(f"{d.model}: instances drawn with different block sizes "
                                          f"({sym.w}x{sym.h} vs {block.w}x{block.h})")
            r.sym = sym.file
            r.props = {"name": name, "disp": XS.display_name(dr.devices[name]) if name in dr.devices else name}
            # instance parameters (X1 ... opamp gain=1e6) travel as instance attributes netlisted through an instance
            # format, as for every other device (io/xschem._device_record); the cell symbol's own format has none
            params = dict(d.params or {})
            if params:
                fmt = "@name @pinlist @symname"
                for k, v in params.items():
                    an = XS._attr_name(k)
                    r.props[an] = v
                    fmt += f" {k}=@{an}"
                r.props["format"] = fmt
        for r in recs:
            if r.sym not in XS.HOUSE and r.sym not in XS.LABEL_SYMS and r.sym != XS.COUPLING_SYM:
                (out / r.sym).write_text(XS.house_symbol_text(r.sym), encoding="utf-8", newline="\n")
        path.write_text(XS.records_to_sch(wires, recs), encoding="utf-8", newline="\n")
        return path

    for m in cells:                                   # children first
        cc = cell_circuit(circuit, m)
        r = realize_plan(cc, {}, time_limit=time_limit)
        p = write(r.drawing, cc, out / f"{m}.sch")
        info["cells"][m] = {"sch": str(p), "rung": r.rung, "devices": len(cc.devices)}
        added = [k.name for k in XS.missing_couplings(r.drawing, cc)]     # K cards: written by drawing_to_records
        if added:
            info["cells"][m]["couplings_added"] = added
    top = write(top_drawing, circuit, out / f"{top_name}.sch")
    for m in cells:                                   # a cell drawn but never instanced with a block has no symbol
        if m not in symbols:
            info["cells"][m]["unused"] = True
    info["top"] = str(top)
    return info
