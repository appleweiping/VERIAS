"""Round-7 engine entry: plan -> placement -> realization -> verified drawing (IR).

One call realises a plan with the round-2 engine (CP-SAT placement, junction-aware routing) and returns the
drawing in the editor-neutral IR. The plan is the round-2 placer's dict:
  relations   [[a, op, b] | [a, op, b, w]]   op in left_of/right_of/above/below/same_row/same_col; w = weight
  rows/cols   {device: index}                soft targets
  blocks, block_order                        functional groups and their left-to-right order
  label_nets  [net]                          nets drawn with labels instead of one wire tree
  label_policy {rate, span} | "none"         long multi-pin nets labelled after placement (n2s.labelpolicy;
                                             readability step s3): by default (key absent) only when the plan has
                                             no label_nets key; explicit thresholds add to the plan's label_nets;
                                             "none" turns it off. Recorded in info["label_policy"]
  islands     true | false                   whether the label nets cut the circuit into islands placed side by side
                                             (n2s.place.plan_islands; default: false when the plan has rows / cols,
                                             else true); recorded in info["islands"] = {cut, n, auto_labels, pinned}
  axis, first {dev: V|H}, {dev: role | net}  two-terminal parts drawn vertically / horizontally and the pin on top /
                                             on the left (switches: first); honoured by both placers
                                             (n2s.pinplace.two_terminal_pose; readability step s2)
  pin         true                           rows/cols are HARD slots and the drawn orientations are kept
                                             (n2s.pinplace.pin_place replaces the CP-SAT placer; also reads axis,
                                             first, flip_h, xy, not_carried). Refused (the soft placer draws the
                                             plan) when fewer than PIN_MIN_COVERAGE of the devices have a slot.
                                             When no pitch draws the pinned slots exactly, the soft placer seeded
                                             with them is tried before the label rungs (info["pin_relaxed"]); port
                                             nets joined by name keep their requested port side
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
    pin_extra = {}
    if pinned:
        from .pinplace import PIN_MIN_COVERAGE, pin_coverage
        cov = pin_coverage(c, plan)
        if cov < PIN_MIN_COVERAGE:         # too little of the drawing to pin: the soft placer draws the plan
            pinned = False
            pin_extra["pin_refused"] = {"coverage": round(cov, 4), "why": (
                f"the plan gives a slot to {cov:.0%} of the devices (< {PIN_MIN_COVERAGE:.0%}): not pinned, placed "
                "by the soft placer with its rows / cols as targets")}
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
    # readability step s3 (spec C2): long multi-pin nets of a plan without its own label list are labelled after
    # placement (n2s.labelpolicy); they go through realize's all-or-nothing label path like every label net
    from .labelpolicy import params as policy_params, policy_labels
    pol, pol_mode = policy_params(plan)

    def label_set(pl_):
        """(label nets, policy report) for placement pl_: the plan's, the island bridges and the policy's."""
        base = set(plan.get("label_nets") or []) | set(getattr(pl_, "auto_labels", set()))
        rep = {"mode": pol_mode, "rate": (pol or {}).get("rate"), "span": (pol or {}).get("span"), "nets": [],
               "excluded": {}}
        if pol is None:
            return base, rep
        add, r_ = policy_labels(c, pl_, plan, pol, labelled=base)
        rep.update(r_)
        return base | add, rep

    lnets, pol_rep = label_set(pl)

    def ok(s_):
        ext, _ = extract(read_drawio(to_drawio(s_)))
        # anonymous equivalence alone cannot see an unrouted port: a gate on its own net is isomorphic to a gate
        # wired to a one-pin port net. The ports are therefore also checked by name (as xschem's netlist will be).
        return equivalent(c, ext, "strict") and not unbound_ports(c, ext, declared)

    def pitch_ladder(pl_, lnets_):
        """(schematic, rung, exact, port nets joined by name) of the first exact pitch rung (the last try if none)."""
        sch_ = None
        for k, pitch in enumerate(PITCH_LADDER):
            sch_ = realize(c, pl_, st, label_nets=lnets_, port_nets=port_nets, pitch=pitch)
            if ok(sch_):
                return sch_, k, True, []
            failed = {n for n in sch_.meta.get("route_failed_nets", []) if n in port_nets and n not in lnets_}
            if failed:                     # same pitch, the unroutable port nets joined by name at their pins
                sch2 = realize(c, pl_, st, label_nets=lnets_ | failed, port_nets=port_nets, pitch=pitch)
                if ok(sch2):
                    return sch2, k, True, sorted(failed)
        return sch_, None, False, []

    sch, rung, exact, port_labelled = pitch_ladder(pl, lnets)
    if not exact and pinned:
        # the pinned slots cannot be drawn exactly at any pitch: before the all-label rungs, the soft placer seeded
        # with the pinned slots (rows / cols as targets, the plan's other decisions kept). axis / first are soft keys
        # too (readability step s2): tried with them first, then - if that draws no pitch exactly - without them, as
        # before step s2 (the engine's own two-terminal axis and direction)
        from .pinplace import PIN_KEYS, PIN_ONLY_KEYS
        tries = [(True, {k: v for k, v in plan.items() if k not in PIN_ONLY_KEYS})]
        if any(plan.get(k) for k in PIN_KEYS if k not in PIN_ONLY_KEYS):
            tries.append((False, {k: v for k, v in plan.items() if k not in PIN_KEYS}))
        for kept, soft in tries:
            soft["rows"], soft["cols"] = dict(pl.row), dict(pl.col)
            pl_s = place(c, st, plan=soft, time_limit=time_limit, seed=seed)
            lnets_s, pol_rep_s = label_set(pl_s)
            sch_s, rung_s, exact_s, pl_lab_s = pitch_ladder(pl_s, lnets_s)
            if exact_s:
                pin_extra["pin_relaxed"] = {"rung": rung_s, "two_terminal_pose": kept, "why": (
                    "the pinned slots route exactly at no pitch of the ladder; drawn by the soft placer seeded with "
                    "them" + ("" if kept else ", without the plan's two-terminal axis / first (no pitch drew them "
                                              "exactly)"))}
                pin_extra["pin_report"] = getattr(pl, "pin_report", {}) or {}
                sch, rung, exact, port_labelled, pl, pinned = sch_s, rung_s, exact_s, pl_lab_s, pl_s, False
                pol_rep = pol_rep_s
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
    pin_req = bool(plan.get("pin"))
    # a pinned plan's port sides also hold for ports joined by name (label nets, ports labelled by the ladder)
    ensure_ports(dr, declared, sides=dict(getattr(pl, "port_sides", None) or {}) if pin_req else None)
    dr.meta.update({"rung": rung, "exact_engine": exact, "ports": declared})
    info = {"route_failed": sch.meta.get("route_failed_nets", []),
            "label_rollbacks": sch.meta.get("label_rollbacks", []), "port_labelled": port_labelled,
            "pinned": pinned,
            # the placement mode (place.plan_islands / plan["islands"]): cut into n islands or one placement
            "islands": {"cut": bool(getattr(pl, "islands_cut", False)), "n": int(getattr(pl, "n_islands", 1) or 1),
                        "auto_labels": sorted(getattr(pl, "auto_labels", set()) or ()), "pinned": pinned},
            # the label policy (n2s.labelpolicy; plan["label_policy"]): mode, thresholds, the nets it labelled, the
            # nets it kept as wires (why), and those of its nets that realize rolled back to wires; the all-label
            # fallback rungs label every net anyway (rung >= len(PITCH_LADDER))
            "label_policy": {**pol_rep, "rolled_back": sorted(set(pol_rep["nets"]) &
                                                               set(sch.meta.get("label_rollbacks", []) or []))}}
    if pin_req:                            # what pinning split, filled in, could not honour; refused / relaxed
        rep = getattr(pl, "pin_report", None) or pin_extra.pop("pin_report", None) or {}
        pin_extra.pop("pin_report", None)
        if rep:
            info["pin_splits"] = rep.get("splits", [])
            info["pin"] = {k: v for k, v in rep.items() if k != "splits"}
        info.update(pin_extra)
    return Realized(dr, sch, rung, exact, time.time() - t0, pl, info)


def unbound_ports(c: Circuit, ext: Circuit, declared) -> list:
    """Declared (non-rail) ports whose net in the extracted drawing does not carry the same devices as in the deck
    (multiset of device names on the net; names are case-insensitive, MOS drain/source swaps do not matter)."""
    from collections import Counter

    def on(circ, net):
        k = net.lower()
        return Counter(d.name for d in circ.devices for n in d.pins.values() if n and n.lower() == k)

    return [p for p in declared if p and not (is_ground(p) or is_supply(p)) and on(c, p) != on(ext, p)]


def ensure_ports(dr: Drawing, declared: list, sides: dict | None = None) -> list:
    """Every declared cell port gets a port symbol, so the xschem cell keeps its full interface.

    * A net that already carries a name-bearing label or marker in the drawing (supplies drawn with supply/ground
      markers, label-joined nets) gets an inout pin in a column at the top-left corner, joined by name - the usual
      xschem cell convention - instead of a pin drawn over its markers.
    * A port net with no drawn pin (only implied bulks, or unconnected) gets a name-joined pin in the same column.
    * Any other net (no name on the sheet) gets its port on a short stub wire from one of its device pins, pointing
      away from the device, at the first pin whose stub crosses no other net's wire and no other device; as a last
      resort the stub is lengthened. A floating name-joined pin would otherwise start a separate net.
    `sides` {net: L|R|T|B} (a pinned plan's port_side; None for every other plan, which keeps the behaviour above):
    a name-joined pin of such a net goes beyond the drawing on that side instead of into the top-left column (L / R:
    a column left / right of everything, from the top device centre down; T / B: a column above / below everything
    at the devices' mid x), and a stub is tried first on pins whose stub points to that side.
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
    sides = {n: str(s).upper()[:1] for n, s in (sides or {}).items() if str(s).upper()[:1] in ("L", "R", "T", "B")}
    side_k: dict = {}
    if sides:
        cen = [d.center() for d in dr.devices.values()] or [(x0, y0)]
        cy0 = min(cy for _cx, cy in cen)
        cxm = round((min(cx for cx, _cy in cen) + max(cx for cx, _cy in cen)) / 2.0 / g) * g

    def name_pin(net):
        """A name-joined inout pin for `net`: on its requested side, else in the top-left column."""
        nonlocal k
        s = sides.get(net)
        if s is None:
            dr.labels.append(DLabel(net, x0 - 8 * g, y0 + k * 3 * g, "port", net, "inout"))
            k += 1
            return
        i = side_k.get(s, 0)
        side_k[s] = i + 1
        x, y = {"L": (x0 - 8 * g, round(cy0 / g) * g + i * 3 * g), "R": (_x1 + 8 * g, round(cy0 / g) * g + i * 3 * g),
                "T": (cxm, y0 - 8 * g - i * 3 * g), "B": (cxm, _y1 + 8 * g + i * 3 * g)}[s]
        dr.labels.append(DLabel(net, x, y, "port", net, "inout"))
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
            name_pin(net)
            continue
        best = None
        want = sides.get(net)
        for side_first in ((True, False) if want else (False,)):
            for length in (3, 5, 8):
                for d in dr.devices.values():
                    for p in d.pins.values():
                        if p.net != net:
                            continue
                        cx, cy = d.center()
                        dx, dy = p.x - cx, p.y - cy
                        ux, uy = ((1.0 if dx >= 0 else -1.0), 0.0) if abs(dx) >= abs(dy) else \
                            (0.0, (1.0 if dy >= 0 else -1.0))
                        if side_first and {"L": ux < 0, "R": ux > 0, "T": uy < 0, "B": uy > 0}[want] is False:
                            continue
                        end = (p.x + ux * length * g, p.y + uy * length * g)
                        if not blocked(net, (p.x, p.y), end, d.name):
                            best = ((p.x, p.y), end)
                            break
                    if best:
                        break
                if best:
                    break
            if best:
                break
        if best is None:          # no free stub: fall back to a name-joined pin (the gate will report a split net)
            by_name.append(net)
            name_pin(net)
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
