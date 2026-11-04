"""Primitive-cell drawing template (round 6: the ALIGN primitives table, docs/sphinx_docs/source/images/primitives.png).

A cell of one or two MOS transistors whose every net is a pin and which declares no supply or ground by name (an ALIGN
primitive: switch, diode-connected load, differential pair, cross-coupled pair, current mirror, differential load,
level shifter, dummy, decap) is drawn the way the primitives table draws it:
  - every transistor upright (NMOS drain up, PMOS source up);
  - a pair side by side on one row, mirror images about the vertical axis between them, the lower-numbered device
    on the left; the two FACE each other (gates toward the axis) when their gates share a net or are tied to a drain
    (mirrors, loads, cross-coupled and level-shifter pairs), and face AWAY when both gates are separate pins that touch
    nothing else (the differential pair: an input enters each gate from outside);
  - two devices in series (one's source is the other's drain, a node of their own) are stacked in one column instead;
  - every pin hangs at the end of a straight lead: a drain's net up, a source's net down, a gate's net to the gate side
    (realize: Placement.port_vertical).

placement(ctx) -> n2s Placement (status "CELL_TEMPLATE") or None.
"""
from __future__ import annotations

import copy

MOS = ("nmos", "pmos")


def _natural(name: str):
    import re
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(name))]


def detect(c) -> dict | None:
    """{'devices': [names], 'mode': 'single' | 'pair' | 'stack', 'facing': 'in' | 'out' | None} or None."""
    from .netlist import is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
    # the lower-numbered device on the left (M0 before M1, M1 before M2: ALIGN names its A side first); the analysis
    # context may reorder c.devices, so the order comes from the names
    devs = sorted((d for d in c.devices if d.pins), key=lambda d: _natural(d.name))
    if not 1 <= len(devs) <= 2 or any(d.kind not in MOS for d in devs):
        return None
    ports = {p.name for p in (getattr(c.interface, "ports", None) or [])}
    if not ports or any(is_supply_by_name(p) or is_ground_by_name(p) for p in ports):
        return None
    nets = {n for d in devs for n in d.pins.values()}
    internal = nets - ports
    if len(devs) == 1:
        return {"devices": [devs[0].name], "mode": "single", "facing": None} if not internal else None
    a, b = devs
    if a.kind != b.kind:
        return None
    # series stack: a private node joins one device's source to the other's drain
    for top, bot in ((a, b), (b, a)):
        mid = top.pins.get("s") if top.kind == "nmos" else top.pins.get("d")
        other = bot.pins.get("d") if bot.kind == "nmos" else bot.pins.get("s")
        if mid == other and mid in internal and internal == {mid}:
            return {"devices": [top.name, bot.name], "mode": "stack", "facing": None}
    if internal:
        return None

    def pure_input(d, e):
        g = d.pins.get("g")
        return (g in ports and g != e.pins.get("g")
                and all(n != g for r, n in d.pins.items() if r != "g")
                and all(n != g for n in e.pins.values()))
    facing = "out" if pure_input(a, b) and pure_input(b, a) else "in"
    return {"devices": [a.name, b.name], "mode": "pair", "facing": facing}


def placement(ctx):
    """Placement of the template for the analysis context `ctx` (probe.m3.context), or None."""
    from .place import DevInfo, Placement
    st = detect(ctx.c)
    if st is None:
        return None
    names = st["devices"]
    row, col, flipH, info = {}, {}, {}, {}
    for k, n in enumerate(names):
        d = ctx.by[n]
        top = d.pins.get("d") if d.kind == "nmos" else d.pins.get("s")
        bot = d.pins.get("s") if d.kind == "nmos" else d.pins.get("d")
        info[n] = DevInfo(n, d.kind, top, bot, True, False)
        if st["mode"] == "stack":
            row[n], col[n], flipH[n] = k, 0, False
        else:
            row[n], col[n] = 0, k
            # the symbol's gate is on its left; flipH puts it on the right
            if st["mode"] == "single":
                flipH[n] = False
            elif st["facing"] == "in":
                flipH[n] = k == 0                 # left device's gate toward the axis, right one's already is
            else:
                flipH[n] = k == 1                 # gates outward
    pl = Placement(row=row, col=col, flipH=flipH, flipV={n: False for n in names}, info=info,
                   n_rows=max(row.values()) + 1, n_cols=max(col.values()) + 1, status="CELL_TEMPLATE")
    pl.auto_labels = set()
    pl.port_vertical = True
    return pl


def port_sides(c) -> dict:
    """{port: 'top' | 'bottom' | 'left' | 'right'} where the template hangs each pin (for the intent): a net with a
    drain (NMOS) / source (PMOS) on top, else a bottom terminal, else its gate's side."""
    st = detect(c)
    if st is None:
        return {}
    by = {d.name: d for d in c.devices}
    names = st["devices"]
    out = {}
    for p in (x.name for x in c.interface.ports):
        sides = []
        for k, n in enumerate(names):
            d = by[n]
            top = d.pins.get("d") if d.kind == "nmos" else d.pins.get("s")
            bot = d.pins.get("s") if d.kind == "nmos" else d.pins.get("d")
            if p == top:
                sides.append((0, "top"))
            if p == bot:
                sides.append((1, "bottom"))
            if p == d.pins.get("g"):
                if st["mode"] == "pair":
                    left_gate = (k == 0) == (st["facing"] == "out")
                    sides.append((2, "left" if left_gate else "right"))
                else:
                    sides.append((2, "left"))
        if sides:
            out[p] = min(sides)[1]
    return out


__all__ = ["detect", "placement", "port_sides"]
