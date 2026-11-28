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

Editor-scripting drafts (LLM-direct, the draft arms) get one role-sided named-pin block symbol per definition the
drawn cell instances (`role_blocks`: the engine's block geometry, pins named exactly as the ports, inputs left,
outputs right, supplies top, grounds bottom), shipped into the job directory (`ship_role_blocks`, done by
`studio.session.Session`); the generic n2s_sub<n>.sym (p0..p<n-1> in port order) stays accepted.

    write_design(top_drawing, circuit, deck_text, out_dir, time_limit=5.0) -> dict
    role_blocks(circuit) -> {model: HouseSym};  ship_role_blocks(blocks, out_dir) -> [paths]
"""
from __future__ import annotations

import re
from pathlib import Path

from ..netlist import PIN_ROLES, Circuit
from . import xschem as XS



def behavioural_cells(deck_text: str) -> set:
    """Definitions with behavioural (B) cards, which the device model cannot represent: their instances stay opaque
    blocks. Read from the deck's joined card lines (n2s.netlist), so a header's ports are never taken for a card
    (round 8, B3: `.subckt diff2sing_v1 B VDD ...`, whose first port B read as a B source, made the cell opaque; the
    old pattern also matched a header starting `bias`, `bp`, ...)."""
    from ..netlist import _join_continuations

    out, cur = set(), None
    for line in _join_continuations(deck_text or ""):
        t = line.split()
        if not t:
            continue
        k = t[0].lower()
        if k == ".subckt" and len(t) > 1:
            cur = t[1]
        elif k == ".ends":
            cur = None
        elif cur is not None and t[0][:1] in "Bb":
            out.add(cur)
    return out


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
    from ..realize import block_name_widths

    c = Circuit(name=model, devices=copy.deepcopy(sub.devices), ports=list(sub.ports),
                subckts={k: v for k, v in circuit.subckts.items() if k != model}, couplings=list(sub.couplings),
                params=dict(getattr(sub, "params", None) or {}),
                design_block_names=block_name_widths(circuit))
    return c


def role_blocks(circuit: Circuit) -> dict:
    """Per sub-circuit definition instanced in the drawn cell (`circuit`'s own devices; port count matching), its
    role-sided named-pin block symbol for editor-scripting drafts: {model: HouseSym}, in first-instance order.

    The geometry is the engine's block symbol of the definition's first instance (`realize.choose_symbol`, box
    sized by `realize.block_name_widths` as for every instance of the model in an engine drawing), i.e. pins
    named exactly as the definition's ports, sides by role (`symbols.block_pin_side`: supplies on top, grounds at
    the bottom, outputs right, inputs, bias, clocks and every other pin left; a block with no side information
    and 3+ pins split left/right), 20-unit pitch; see `xschem.role_block`. Drawable and opaque (behavioural)
    definitions alike: the gate stages an instance of either like an engine block."""
    from ..realize import block_name_widths, choose_symbol

    subs = getattr(circuit, "subckts", None) or {}
    widths = None
    out: dict = {}
    for d in circuit.devices:
        if d.kind != "subckt" or d.model in out or d.model not in subs:
            continue
        ports = list(subs[d.model].ports)
        if len(ports) != len(d.pins) or list(d.pins) != XS._port_roles(ports):
            continue                                   # not an instance named after its definition's ports
        if len({str(p).lower() for p in ports}) != len(ports):
            continue                                   # ports repeated (case-insensitively): no named block
            # (a block with two pins of one name cannot be told apart by name; drafts use n2s_sub<n>.sym)
        if widths is None:
            widths = block_name_widths(circuit)
        sym, _pm = choose_symbol(d, None, None, widths)
        out[d.model] = XS.role_block(d.model, ports, sym)
    return out


def ship_role_blocks(blocks: dict, out_dir) -> list:
    """Write the role block symbols (role_blocks) into `out_dir` (the job directory): the reader of a draft
    (Session.from_sch) and xschem find them there. Returns the written paths."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for h in blocks.values():
        p = out / h.file
        txt = XS.symbol_text(h, kind_tag=False)
        if not p.is_file() or p.read_text(encoding="utf-8") != txt:
            p.write_text(txt, encoding="utf-8", newline="\n")
        paths.append(p)
    return paths


def _cell_pins(model: str, block: XS.HouseSym, ports: list) -> tuple:
    """((port, x, y), ...) of a block drawn for an instance of `model`, in port order (see _subcircuit_symbol)."""
    # the block's pins by instance role: an engine block and a read-back role block (role_blocks) carry the roles
    # already (lower case, a repeated port name suffixed _2, _3 as netlist._resolve_x_cards names them); a read-back
    # cell symbol has its pins in port case, so its names are lowered and repeated ones suffixed the same way
    geo = {k: (x, y) for k, (_r, x, y) in zip(XS._port_roles([r for r, _x, _y in block.pins]), block.pins)}
    # a generic block (n2s_sub<n>.sym, pins p0..p<n-1>) has its pins in the order of the definition's ports - the
    # contract the editor-scripting prompts state - so p<i> becomes port i
    generic = len(geo) == len(ports) and all(re.fullmatch(r"p\d+", r) for r in geo)
    pins = []
    for i, (p, role) in enumerate(zip(ports, XS._port_roles(ports))):
        if role not in geo and generic:
            role = f"p{i}"
        if role not in geo:
            raise XS.GeometryMismatch(f"{model}: port {p} has no pin on the block")
        pins.append((p, *geo.pop(role)))           # named exactly as the definition's port
    return tuple(pins)


def cell_template(defaults: dict | None) -> str:
    """The cell symbol's template: `name=X1` and the definition's parameter defaults, which xschem writes on the
    `.subckt` line of the cell (`.subckt opamp_differential VDD ... gain=1e6 vocm=0`); an instance that does not
    pass a parameter gets its default, as in the deck. Instances emit only their own parameters (their format)."""
    out = "name=X1"
    for k, v in (defaults or {}).items():
        out += f" {k}={XS._q(v)}".replace('"', '\\"')
    return out


def _subcircuit_symbol(model: str, block: XS.HouseSym, ports: list, defaults: dict | None = None) -> XS.HouseSym:
    """The block's geometry as a type=subcircuit symbol named <model>.sym, pins named as the definition's ports,
    the template carrying the definition's parameter defaults (cell_template)."""
    pins = _cell_pins(model, block, ports)
    f = f"{model}.sym"
    return XS.HouseSym(f, "subckt", "subcircuit", tuple(pins), "", "@name @pinlist @symname",
                       cell_template(defaults), block.w, block.h, block.prims)


def write_design(top_drawing, circuit: Circuit, deck_text: str, out_dir, *, time_limit: float = 5.0,
                 top_name: str = "design", cell_cache: dict | None = None) -> dict:
    import copy
    from ..engine7 import realize_plan

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cells = drawable_cells(circuit, deck_text)
    info = {"cells": {}, "primitive": sorted({d.model for d in circuit.devices if d.kind == "subckt"} - set(cells))}
    symbols: dict = {}
    first: dict = {}                                  # model -> (first instance, the symbol it was drawn with)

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
            drawn_as = (dr.devices[name].symbol if name in dr.devices else "") or r.sym
            if sym is None:
                sym = _subcircuit_symbol(d.model, block, circuit.subckts[d.model].ports,
                                         getattr(circuit.subckts[d.model], "params", None))
                symbols[d.model] = sym
                first[d.model] = (name, drawn_as)
            elif (sym.w, sym.h) != (block.w, block.h) or \
                    sym.pins != _cell_pins(d.model, block, circuit.subckts[d.model].ports):
                # one cell symbol per definition: every instance must be drawn with the same block geometry (up to
                # rotation and flip); a mix of <model>.sym and n2s_sub<n>.sym cannot be delivered as one cell
                n0, s0 = first[d.model]
                raise XS.GeometryMismatch(
                    f"{d.model}: instances {n0} ({s0}, {sym.w:g}x{sym.h:g}) and {name} ({drawn_as}, "
                    f"{block.w:g}x{block.h:g}) are drawn with different block symbols or pin geometry; every "
                    f"instance of one definition must use the same symbol (its geometry becomes the cell "
                    f"symbol {d.model}.sym)")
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
        cell_syms = {s.file: s for s in symbols.values()}
        for r in recs:
            if r.sym not in XS.HOUSE and r.sym not in XS.LABEL_SYMS and r.sym != XS.COUPLING_SYM:
                # a cell symbol is this design's own object, not a process-wide registry entry (another deck staged
                # in another thread may have a cell of the same name: merge review finding 1)
                cs = cell_syms.get(r.sym)
                txt = XS.symbol_text(cs) if cs is not None else XS.house_symbol_text(r.sym)
                (out / r.sym).write_text(txt, encoding="utf-8", newline="\n")
        path.write_text(XS.records_to_sch(wires, recs), encoding="utf-8", newline="\n")
        return path

    cell_tl = min(float(time_limit), 0.6 if len(cells) >= 5 else 3.0)
    for m in cells:                                   # children first
        cc = cell_circuit(circuit, m)
        if cell_cache is not None and m in cell_cache:
            cell_dr, cell_rung = copy.deepcopy(cell_cache[m][0]), cell_cache[m][1]
        else:
            r = realize_plan(cc, {"text_clear": True}, time_limit=cell_tl)
            cell_dr, cell_rung = r.drawing, r.rung
            if cell_cache is not None:
                cell_cache[m] = (copy.deepcopy(cell_dr), cell_rung)
        p = write(cell_dr, cc, out / f"{m}.sch")
        info["cells"][m] = {"sch": str(p), "rung": cell_rung, "devices": len(cc.devices)}
        added = [k.name for k in XS.missing_couplings(cell_dr, cc)]       # K cards: written by drawing_to_records
        if added:
            info["cells"][m]["couplings_added"] = added
    top = write(top_drawing, circuit, out / f"{top_name}.sch")
    for m in cells:                                   # a cell drawn but never instanced with a block has no symbol
        if m not in symbols:
            info["cells"][m]["unused"] = True
    info["top"] = str(top)
    return info
