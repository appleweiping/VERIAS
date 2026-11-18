"""Round-7 engine entry: plan -> placement -> realization -> verified drawing (IR).

One call realises a plan with the round-2 engine (CP-SAT placement, junction-aware routing) and returns the
drawing in the editor-neutral IR. The plan is the round-2 placer's dict:
  relations   [[a, op, b] | [a, op, b, w]]   op in left_of/right_of/above/below/same_row/same_col; w = weight
  rows/cols   {device: index}                soft targets
  blocks, block_order                        functional groups and their left-to-right order
  label_nets  [net]                          nets drawn with labels instead of one wire tree
  pin         true                           rows/cols are HARD slots and the drawn orientations are kept
                                             (n2s.pinplace.pin_place replaces the CP-SAT placer; also reads axis,
                                             first, flip_h, xy); everything after placement is unchanged
Every source of decisions (rules, learned prior, LLM, oracle) produces this same dict, so arms differ only in
where the plan comes from - never in how it is realised.

Exactness is guaranteed by the round-2 safe-mode ladder (wider pitch, then labels): the rung used is reported,
because a high rung means the engine needed slack to draw the plan (an engine-capability signal).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .drawing import Drawing, from_schematic
from .netlist import Circuit, is_ground, is_supply
from .recognize import classify_port, recognize

PITCH_LADDER = [(160, 140), (200, 170), (240, 200), (300, 240)]


@dataclass
class Realized:
    drawing: Drawing
    schematic: object
    rung: int                       # 0 = first pitch; len(PITCH_LADDER) + k = label fallbacks; > that = not exact
    exact: bool
    gen_time: float
    placement: object = None
    info: dict = field(default_factory=dict)


def realize_plan(c: Circuit, plan: dict | None = None, *, time_limit: float = 5.0, seed: int = 0,
                 st=None) -> Realized:
    from .drawio import read_drawio, to_drawio
    from .extract import extract
    from .graph import equivalent
    from .place import place
    from .realize import realize

    t0 = time.time()
    st = st or recognize(c)
    plan = dict(plan or {})
    pinned = bool(plan.get("pin"))
    if pinned:                             # the plan's arrangement as hard slots (n2s.pinplace); no placer
        from .pinplace import pin_place
        pl = pin_place(c, st, plan)
    else:
        pl = place(c, st, plan=plan or None, time_limit=time_limit, seed=seed)
    declared = [p_ for p_ in (c.ports or []) if p_]
    rails = {n for n in c.nets() if is_ground(n) or is_supply(n)}
    # the declared cell ports - and only they - are drawn as ports: the cell interface must survive into xschem's
    # netlist unchanged (an internal bias net named like a pin, e.g. VB1, is not a port of the cell). Decks without
    # a declared interface fall back to name-classified ports as in round 2.
    port_nets = {p_ for p_ in declared if p_ not in rails} if declared else \
        {n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")}
    lnets = set(plan.get("label_nets") or []) | set(getattr(pl, "auto_labels", set()))
    sch, rung, exact = None, None, False
    port_labelled = []                     # port nets whose route failed and were drawn with labels instead

    def ok(s_):
        ext, _ = extract(read_drawio(to_drawio(s_)))
        # anonymous equivalence alone cannot see an unrouted port: a gate on its own net is isomorphic to a gate
        # wired to a one-pin port net. The ports are therefore also checked by name (as xschem's netlist will be).
        return equivalent(c, ext, "strict") and not unbound_ports(c, ext, declared)

    for k, pitch in enumerate(PITCH_LADDER):
        sch = realize(c, pl, st, label_nets=lnets, port_nets=port_nets, pitch=pitch)
        if ok(sch):
            rung, exact = k, True
            break
        failed = {n for n in sch.meta.get("route_failed_nets", []) if n in port_nets and n not in lnets}
        if failed:                         # same pitch, the unroutable port nets joined by name at their pins
            sch2 = realize(c, pl, st, label_nets=lnets | failed, port_nets=port_nets, pitch=pitch)
            if ok(sch2):
                sch, rung, exact = sch2, k, True
                port_labelled = sorted(failed)
                break
    if not exact:
        all_nets = {n for n in c.nets() if not (is_ground(n) or is_supply(n))}
        for k, rail_labels in enumerate((False, True)):
            sch2 = realize(c, pl, st, label_nets=all_nets, port_nets=port_nets, pitch=PITCH_LADDER[-1],
                           rail_labels=rail_labels)
            if ok(sch2):
                sch, rung, exact = sch2, len(PITCH_LADDER) + k, True
                break
    if rung is None:
        rung = len(PITCH_LADDER) + 2
    dr = from_schematic(sch, c)
    ensure_ports(dr, declared)
    dr.meta.update({"rung": rung, "exact_engine": exact, "ports": declared})
    info = {"route_failed": sch.meta.get("route_failed_nets", []),
            "label_rollbacks": sch.meta.get("label_rollbacks", []), "port_labelled": port_labelled,
            "pinned": pinned}
    if pinned:                             # what pinning split, filled in or could not honour
        rep = getattr(pl, "pin_report", {}) or {}
        info["pin_splits"] = rep.get("splits", [])
        info["pin"] = {k: v for k, v in rep.items() if k != "splits"}
    return Realized(dr, sch, rung, exact, time.time() - t0, pl, info)


def unbound_ports(c: Circuit, ext: Circuit, declared) -> list:
    """Declared (non-rail) ports whose net in the extracted drawing does not carry the same devices as in the deck
    (multiset of device names on the net; names are case-insensitive, MOS drain/source swaps do not matter)."""
    from collections import Counter

    def on(circ, net):
        k = net.lower()
        return Counter(d.name for d in circ.devices for n in d.pins.values() if n and n.lower() == k)

    return [p for p in declared if p and not (is_ground(p) or is_supply(p)) and on(c, p) != on(ext, p)]


def ensure_ports(dr: Drawing, declared: list) -> list:
    """Every declared cell port gets a port symbol, so the xschem cell keeps its full interface.

    * A net that already carries a name-bearing label or marker in the drawing (supplies drawn with supply/ground
      markers, label-joined nets) gets an inout pin in a column at the top-left corner, joined by name - the usual
      xschem cell convention - instead of a pin drawn over its markers.
    * A port net with no drawn pin (only implied bulks, or unconnected) gets a name-joined pin in the same column.
    * Any other net (no name on the sheet) gets its port on a short stub wire from one of its device pins, pointing
      away from the device, at the first pin whose stub crosses no other net's wire and no other device; as a last
      resort the stub is lengthened. A floating name-joined pin would otherwise start a separate net.
    Returns the nets that were added."""
    from .drawing import DLabel, DWire

    have = {lab.net for lab in dr.labels if lab.kind == "port"}
    named = {lab.net for lab in dr.labels if lab.net}
    drawn = dr.nets() | named
    missing = [n for n in declared if n and n not in have]
    if not missing:
        return []
    g = dr.unit or 10.0
    x0, y0, _x1, _y1 = dr.bounds()
    by_name, stubbed, k = [], [], 0
    segs = [(w.net, a, b) for w in dr.wires for a, b in zip(w.pts, w.pts[1:])]
    boxes = {d.name: d.bbox for d in dr.devices.values() if d.bbox}

    def blocked(net, a, b, own):
        for n2, p, q in segs:
            if n2 != net and _seg_hit(a, b, p, q):
                return True
        for name, bx in boxes.items():
            if name != own and _seg_box(a, b, bx):
                return True
        return any(abs(lab.x - b[0]) < g / 2 and abs(lab.y - b[1]) < g / 2 for lab in dr.labels)

    for net in missing:
        # name-joined: nets already named on the sheet, and nets drawn nowhere - a port that only reaches implied
        # bulks (3-terminal symbols carry it as their body attribute, e.g. VDD of an LDO whose sources sit on VIN) or
        # nothing at all; xschem joins the pin to that net by its name
        if net in named or net not in drawn:
            by_name.append(net)
            dr.labels.append(DLabel(net, x0 - 8 * g, y0 + k * 3 * g, "port", net, "inout"))
            k += 1
            continue
        best = None
        for length in (3, 5, 8):
            for d in dr.devices.values():
                for p in d.pins.values():
                    if p.net != net:
                        continue
                    cx, cy = d.center()
                    dx, dy = p.x - cx, p.y - cy
                    ux, uy = ((1.0 if dx >= 0 else -1.0), 0.0) if abs(dx) >= abs(dy) else (0.0, (1.0 if dy >= 0 else -1.0))
                    end = (p.x + ux * length * g, p.y + uy * length * g)
                    if not blocked(net, (p.x, p.y), end, d.name):
                        best = ((p.x, p.y), end)
                        break
                if best:
                    break
            if best:
                break
        if best is None:          # no free stub: fall back to a name-joined pin (the gate will report a split net)
            by_name.append(net)
            dr.labels.append(DLabel(net, x0 - 8 * g, y0 + k * 3 * g, "port", net, "inout"))
            k += 1
            continue
        dr.wires.append(DWire(net, [best[0], best[1]]))
        segs.append((net, best[0], best[1]))
        dr.labels.append(DLabel(net, best[1][0], best[1][1], "port", net, "inout"))
        stubbed.append(net)
    dr.meta["ports_by_name"] = by_name
    dr.meta["ports_stubbed"] = stubbed
    return by_name + stubbed


def _seg_hit(a, b, p, q, eps=1e-6) -> bool:
    """Axis-aligned segments a-b and p-q touch (cross, overlap or meet)."""
    ax0, ax1 = sorted((a[0], b[0]))
    ay0, ay1 = sorted((a[1], b[1]))
    px0, px1 = sorted((p[0], q[0]))
    py0, py1 = sorted((p[1], q[1]))
    return ax0 <= px1 + eps and px0 <= ax1 + eps and ay0 <= py1 + eps and py0 <= ay1 + eps


def _seg_box(a, b, box, eps=1e-6) -> bool:
    x0, y0, x1, y1 = box
    sx0, sx1 = sorted((a[0], b[0]))
    sy0, sy1 = sorted((a[1], b[1]))
    return sx0 < x1 - eps and x0 + eps < sx1 or (sx0 == sx1 and x0 < sx0 < x1 and sy0 < y1 and y0 < sy1) \
        if (sy0 < y1 - eps and y0 + eps < sy1) or (sy0 == sy1 and y0 < sy0 < y1 and sx0 < x1 and x0 < sx1) else False
