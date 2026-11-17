"""Round-7 engine entry: plan -> placement -> realization -> verified drawing (IR).

One call realises a plan with the round-2 engine (CP-SAT placement, junction-aware routing) and returns the
drawing in the editor-neutral IR. The plan is the round-2 placer's dict:
  relations   [[a, op, b] | [a, op, b, w]]   op in left_of/right_of/above/below/same_row/same_col; w = weight
  rows/cols   {device: index}                soft targets
  blocks, block_order                        functional groups and their left-to-right order
  label_nets  [net]                          nets drawn with labels instead of one wire tree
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
    pl = place(c, st, plan=plan or None, time_limit=time_limit, seed=seed)
    declared = [p_ for p_ in (c.ports or []) if p_]
    rails = {n for n in c.nets() if is_ground(n) or is_supply(n)}
    # every declared cell port is drawn as a port (the cell interface must survive into xschem's netlist);
    # undeclared decks fall back to name-classified ports as in round 2
    port_nets = {n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")} | \
        {p_ for p_ in declared if p_ not in rails}
    lnets = set(plan.get("label_nets") or []) | set(getattr(pl, "auto_labels", set()))
    sch, rung, exact = None, None, False
    for k, pitch in enumerate(PITCH_LADDER):
        sch = realize(c, pl, st, label_nets=lnets, port_nets=port_nets, pitch=pitch)
        ext, _ = extract(read_drawio(to_drawio(sch)))
        if equivalent(c, ext, "strict"):
            rung, exact = k, True
            break
    if not exact:
        all_nets = {n for n in c.nets() if not (is_ground(n) or is_supply(n))}
        for k, rail_labels in enumerate((False, True)):
            sch2 = realize(c, pl, st, label_nets=all_nets, port_nets=port_nets, pitch=PITCH_LADDER[-1],
                           rail_labels=rail_labels)
            ext, _ = extract(read_drawio(to_drawio(sch2)))
            if equivalent(c, ext, "strict"):
                sch, rung, exact = sch2, len(PITCH_LADDER) + k, True
                break
    if rung is None:
        rung = len(PITCH_LADDER) + 2
    dr = from_schematic(sch, c)
    _ensure_ports(dr, declared)
    dr.meta.update({"rung": rung, "exact_engine": exact, "ports": declared})
    return Realized(dr, sch, rung, exact, time.time() - t0, pl,
                    {"route_failed": sch.meta.get("route_failed_nets", []),
                     "label_rollbacks": sch.meta.get("label_rollbacks", [])})


def _ensure_ports(dr: Drawing, declared: list) -> list:
    """Declared ports without a port symbol (rails drawn with supply/ground markers, or nets whose port could not
    be placed) get an inout port at the connection point of an existing marker/label/pin of the net, so the
    xschem cell keeps its full interface. Returns the nets that were completed."""
    from .drawing import DLabel

    have = {lab.net for lab in dr.labels if lab.kind == "port"}
    added = []
    for net in declared:
        if net in have:
            continue
        anchor = next(((lab.x, lab.y) for lab in dr.labels if lab.net == net), None)
        if anchor is None:
            anchor = next(((p.x, p.y) for d in dr.devices.values() for p in d.pins.values() if p.net == net), None)
        if anchor is None:
            continue
        dr.labels.append(DLabel(net, anchor[0], anchor[1], "port", net, "inout"))
        added.append(net)
    if added:
        dr.meta["ports_overlaid"] = added
    return added
