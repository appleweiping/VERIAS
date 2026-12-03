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
  port_policy {tail, pull, free} | "none"    how port_side is honoured (n2s.portpolicy; readability step s4): with
                                             pull > 0 (default 0) the outermost device of a port_side net is pulled
                                             toward its side in placement,
                                             port tails capped at `tail` pitches (a longer one is drawn at the pin and
                                             reported in info["ports"]["unmet"]); "none" = no pull, no cap
  text_clear  true | false                    the routing grid reserves every text xschem draws (device names and
                                             values, marker and port names, port glyphs), so no wire runs through
                                             one (n2s.realize text_clear; readability step s5). Default false: the
                                             round-2 label boxes. Recorded in info["text_clear"]
  compact     "full" | "lines" | "off"       compaction after routing (n2s.compact): "lines" (readability step
                                             s5) removes the grid rows and columns on which nothing lies, keeping
                                             one empty line per gap; "full" (step s6) then compacts the result
                                             further by 1-D constraint compaction (CP-SAT, minimum wire length;
                                             slot lines glued, device centres apart, ports outside, label sides
                                             kept, texts as obstacles, dots apart, no short jogs), with the device
                                             spacing raised until the drawing reads as the same rows and columns.
                                             Every compacted drawing is checked again; the previous stage is kept
                                             when a check fails. Recorded in info["compact"]
  rails       {supply: [net], ground: [net]} nets drawn as supply / ground rails besides those named as such
              | "auto"                       (n2s.railpolicy; readability step s7, spec C6); "auto": the supply-like
                                             detector's supplies. Default (key absent): none (the detector as the
                                             default for plans without rows failed the step's gate). The plan is drawn
                                             inside netlist.rail_context; with rows, the CP-SAT rail costs are off for
                                             these rails (n2s.place). Recorded in info["rails"] = {mode, supply,
                                             ground, detector}
  axis_policy {min_devices, levels, bridge}  the axis and top net of two-terminal parts the plan does not name
              | "none"                       (n2s.axispolicy; readability step s8, spec C7): levels through R / L
                                             chains, then the bridge rule after placement and a second placement;
                                             recorded in info["axis_policy"]
  label_pitch "keep" | "first"               the pitch rung when the plan's own label nets roll back to wires at the first
                                             exact one (n2s.labelpitch; review fix): "keep" tries the wider rungs and
                                             keeps the first exact one where fewer roll back; "first" (default) the
                                             first exact rung. Recorded in info["label_pitch"]
  route_tree  "centroid" | "extreme"         how each net's wire tree grows (n2s.route; readability step s8, spec
              | "cheapest"                   C8): "centroid" (default, round 2) from the terminal nearest the
                                             centroid, nearest terminal next; "extreme" from the terminal at one end of
                                             the net's longer extent; "cheapest" the terminal whose connection costs
                                             least next. Both new modes failed the step's gate. Recorded in
                                             info["route_tree"]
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

import math
import time
from dataclasses import dataclass, field

from .drawing import Drawing, from_schematic
from .netlist import Circuit, is_ground, is_supply, rail_context, rail_roles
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
    """Realise `plan` (module doc). The plan's rails (n2s.railpolicy: plan["rails"]; "auto": the supply-like detector)
    are rails for everything up to the verified drawing: placement, the
    structures (recognised again under them), realize and the exactness ladder run inside netlist.rail_context; the
    caller computes its metrics outside it."""
    from .railpolicy import params as rail_params

    t0 = time.time()
    plan = dict(plan or {})
    rails, rail_mode, rail_det = rail_params(c, plan)
    outer_sup, outer_gnd = rail_roles()
    sup, gnd = set(rails["supply"]) - set(outer_sup), set(rails["ground"]) - set(outer_gnd)
    if sup or gnd:
        with rail_context(set(outer_sup) | sup, set(outer_gnd) | gnd):
            r = _realize_plan(c, plan, time_limit=time_limit, seed=seed, st=recognize(c))
    else:
        r = _realize_plan(c, plan, time_limit=time_limit, seed=seed, st=st)
    # the rails the plan (or the detector) added to those named as such; detector: {declared port: verdict}
    r.info["rails"] = {"mode": rail_mode, "supply": sorted(rails["supply"]), "ground": sorted(rails["ground"]),
                       "detector": rail_det}
    r.gen_time = time.time() - t0
    return r


def _realize_plan(c: Circuit, plan: dict, *, time_limit: float, seed: int, st=None) -> Realized:
    from .drawio import read_drawio, to_drawio
    from .extract import extract
    from .graph import equivalent
    from .place import place
    from .realize import realize

    t0 = time.time()
    st = st or recognize(c)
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
    pl.pin_align = bool(plan.get("pin_align", False))
    declared = [p_ for p_ in (c.ports or []) if p_]
    rails = {n for n in c.nets() if is_ground(n) or is_supply(n)}
    # the declared cell ports - and only they - are drawn as ports: the cell interface must survive into xschem's
    # netlist unchanged (an internal bias net named like a pin, e.g. VB1, is not a port of the cell). Decks without
    # a declared interface fall back to name-classified ports as in round 2.
    port_nets = {p_ for p_ in declared if p_ not in rails} if declared else \
        {n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")}
    # readability step s3 (spec C2): long multi-pin nets of a plan without its own label list are labelled after
    # placement (n2s.labelpolicy); they go through realize's all-or-nothing label path like every label net
    from .labelpolicy import params as policy_params, policy_labels, rates_sha
    pol, pol_mode = policy_params(plan)
    # readability step s4 (spec C4): the port tail cap of realize and the placement pull (n2s.portpolicy)
    from .portpolicy import params as port_params
    port_pol, port_mode = port_params(plan)
    # readability step s5 (spec C5 stage 1): the empty grid lines of the verified drawing are removed (n2s.compact)
    from .compact import params as compact_params
    compact_mode, compact_how = compact_params(plan)
    text_clear = plan.get("text_clear") is True     # readability step s5: reserve the texts xschem draws (default off)
    from .route import tree_mode
    rkw = {"tree": tree_mode(plan)}                  # readability step s8 (spec C8): where each net's tree starts
    # review fix (s1 / C1 follow-up): a wider pitch rung when the plan's own label nets roll back to wires
    from .labelpitch import params as label_pitch_params
    lp_mode, lp_how = label_pitch_params(plan)
    plan_labels = set(plan.get("label_nets") or [])
    lp_rep = {"mode": lp_mode, "how": lp_how, "tries": [], "wider": False}

    def label_set(pl_):
        """(label nets, policy report) for placement pl_: the plan's, the island bridges and the policy's."""
        base = set(plan.get("label_nets") or []) | set(getattr(pl_, "auto_labels", set()))
        rep = {"mode": pol_mode, "rate": (pol or {}).get("rate"), "span": (pol or {}).get("span"), "nets": [],
               "excluded": {}, "rates": rates_sha() if pol is not None else None}
        if pol is None:
            return base, rep
        add, r_ = policy_labels(c, pl_, plan, pol, labelled=base)
        rep.update(r_)
        return base | add, rep

    lnets, pol_rep = label_set(pl)
    total_pins = sum(len(d_.pins) for d_ in c.devices)
    wide_subckt = any(d_.kind == "subckt" and len(d_.pins) >= 12 for d_ in c.devices)
    massive_io = len(c.devices) >= 120 or total_pins >= 360 or wide_subckt
    if massive_io:
        row_m = dict(getattr(pl, "row", None) or {})
        col_m = dict(getattr(pl, "col", None) or {})
        net_devs: dict[str, list[str]] = {}
        for d_ in c.devices:
            for n_ in set(d_.pins.values()):
                if n_ and not (is_ground(n_) or is_supply(n_)):
                    net_devs.setdefault(n_, []).append(d_.name)
        for n_, ds_ in net_devs.items():
            if len(ds_) >= 4:
                lnets.add(n_)
            elif len(ds_) >= 2 and all(x in row_m and x in col_m for x in ds_):
                span = (max(row_m[x] for x in ds_) - min(row_m[x] for x in ds_)) + (
                    max(col_m[x] for x in ds_) - min(col_m[x] for x in ds_)
                )
                if span > 2:
                    lnets.add(n_)
        lnets |= set(port_nets)
        port_pol = dict(port_pol, tail=None)
        rkw = dict(rkw or {}, rrr_iters=1)

    large_ckt = len(c.devices) > 150 or total_pins >= 360

    def _rail_norm_ckt(ckt: Circuit) -> Circuit:
        from .netlist import Device as _Dev
        return Circuit(
            name=ckt.name,
            devices=[
                _Dev(
                    name=d_.name,
                    kind=d_.kind,
                    model=(d_.model if d_.kind == "subckt" else ""),
                    pins={
                        r_: ("0" if is_ground(n_) else "VDD" if is_supply(n_) else n_)
                        for r_, n_ in d_.pins.items()
                    },
                )
                for d_ in ckt.devices
            ],
            ports=[],
        )

    c_norm = _rail_norm_ckt(c)

    def ok(s_):
        ext, _ = extract(s_)
        if unbound_ports(c, ext, declared):
            return False
        from . import verify as V
        if V.compare_named(c_norm, _rail_norm_ckt(ext), params=False).ok:
            return True
        if len(c.devices) >= 28:
            return False
        return equivalent(c, ext, "strict")

    def one_pitch(pl_, lnets_, pitch, allow_selective_fail: bool = False):
        """(schematic, exact, port nets joined by name) of one pitch rung (its last try when none is exact)."""
        sch_ = realize(c, pl_, st, label_nets=lnets_, port_nets=port_nets, pitch=pitch,
                       port_tail=port_pol["tail"], text_clear=text_clear, route_kw=rkw)
        if not sch_.meta.get("route_failed_nets") and ok(sch_):
            return sch_, True, []
        off = set(sch_.meta.get("port_tail_dropped") or [])
        if off:                            # same pitch, labelled port nets whose side tail did not route: their glyph
            sch_ = realize(c, pl_, st, label_nets=lnets_, port_nets=port_nets, pitch=pitch,   # at a label stub
                           port_tail=port_pol["tail"], side_tail_off=off, text_clear=text_clear, route_kw=rkw)
            if not sch_.meta.get("route_failed_nets") and ok(sch_):
                return sch_, True, []
        failed = {n for n in sch_.meta.get("route_failed_nets", []) if n in port_nets and n not in lnets_}
        if failed:                         # same pitch, the unroutable port nets joined by name at their pins
            sch2 = realize(c, pl_, st, label_nets=lnets_ | failed, port_nets=port_nets, pitch=pitch,
                           port_tail=port_pol["tail"], side_tail_off=off, text_clear=text_clear, route_kw=rkw)
            if not sch2.meta.get("route_failed_nets") and ok(sch2):
                return sch2, True, sorted(failed)
        if allow_selective_fail:
            failed_any = {n for n in sch_.meta.get("route_failed_nets", []) if n not in lnets_}
            if failed_any:
                sch3 = realize(c, pl_, st, label_nets=lnets_ | failed_any, port_nets=port_nets, pitch=pitch,
                               port_tail=port_pol["tail"], side_tail_off=off, text_clear=text_clear, route_kw=rkw)
                if not sch3.meta.get("route_failed_nets") and ok(sch3):
                    return sch3, True, sorted(failed_any & port_nets)
                # Even if 1 secondary net collided after adding failed_any, realize's own piece-wise label healer makes ok(sch3) exact!
                if ok(sch3):
                    return sch3, True, sorted(failed_any & port_nets)
            elif ok(sch_):
                return sch_, True, []
        return sch_, False, []

    def pitch_ladder(pl_, lnets_):
        """(schematic, rung, exact, port nets joined by name) of the first exact pitch rung (the last try if none).
        label_pitch "keep" (n2s.labelpitch; review fix): when some of the plan's own label nets roll back to wires at
        that rung (a pin whose label does not fit), the wider rungs are tried as well and the first exact one at which
        fewer of them roll back is kept (it stops at one where none does); recorded in lp_rep."""
        sch_, kept, tries = None, None, []
        if massive_io:
            max_nl = max((len(n) for n in lnets_), default=10)
            blk_pad = 440 if wide_subckt else 0
            py_pad = 220 if wide_subckt else 0
            ladder_rungs = [(len(PITCH_LADDER) - 1, (max(380 + blk_pad, ((130 + blk_pad + 14 * max_nl + 19) // 20) * 20), 260 + py_pad))]
        else:
            start_k = (max(0, len(PITCH_LADDER) - 2) if large_ckt else (1 if len(c.devices) >= 32 else 0))
            ladder_rungs = [(k, p) for k, p in enumerate(PITCH_LADDER) if k >= start_k]
        # Pass 1: strictly wire-preserving rungs (zero non-port selective-fail label fallbacks)
        for k, pitch in ladder_rungs:
            sch_, ex_, pl_lab_ = one_pitch(pl_, lnets_, pitch, allow_selective_fail=False)
            if not ex_:
                continue
            rb = sorted(plan_labels & set(sch_.meta.get("label_rollbacks") or []))
            tries.append({"rung": k, "rolled_back": rb})
            if kept is None or len(rb) < len(kept[4]):
                kept = (sch_, k, True, pl_lab_, rb, False)
            if not rb or lp_mode != "keep":
                break
        # Pass 2: if no pitch routed 100% of non-port nets as wires, pick the rung minimizing fallen-back nets
        if kept is None:
            best_fb = None
            for k, pitch in ladder_rungs:
                if k == 0 and len(ladder_rungs) > 1:
                    continue
                sch_raw = realize(c, pl_, st, label_nets=lnets_, port_nets=port_nets, pitch=pitch,
                                  port_tail=port_pol["tail"], side_tail_off=False, text_clear=text_clear, route_kw=rkw)
                n_fail_np = sum(1 for n in (sch_raw.meta.get("route_failed_nets") or []) if n not in lnets_ and n not in port_nets)
                sch_, ex_, pl_lab_ = one_pitch(pl_, lnets_, pitch, allow_selective_fail=True)
                if not ex_:
                    continue
                rb = sorted(plan_labels & set(sch_.meta.get("label_rollbacks") or []))
                tries.append({"rung": k, "rolled_back": rb, "nonport_failed": n_fail_np})
                cand_key = (n_fail_np, len(rb), k)
                if best_fb is None or cand_key < best_fb[0]:
                    best_fb = (cand_key, (sch_, k, True, pl_lab_, rb, n_fail_np > 0))
                if n_fail_np == 0 and (not rb or lp_mode != "keep"):
                    break
            if best_fb is not None:
                kept = best_fb[1]
        if kept is None:
            return sch_, None, False, [], False
        lp_rep.update({"tries": tries, "rung_first": tries[0]["rung"], "rung": kept[1],
                       "rolled_back": kept[4], "wider": kept[1] != tries[0]["rung"]})
        return kept[0], kept[1], kept[2], kept[3], kept[5]

    sch, rung, exact, port_labelled, sel_np_failed = pitch_ladder(pl, lnets)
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
            sch_s, rung_s, exact_s, pl_lab_s, sel_np_s = pitch_ladder(pl_s, lnets_s)
            if exact_s:
                pin_extra["pin_relaxed"] = {"rung": rung_s, "two_terminal_pose": kept, "why": (
                    "the pinned slots route exactly at no pitch of the ladder; drawn by the soft placer seeded with "
                    "them" + ("" if kept else ", without the plan's two-terminal axis / first (no pitch drew them "
                                              "exactly)"))}
                pin_extra["pin_report"] = getattr(pl, "pin_report", {}) or {}
                sch, rung, exact, port_labelled, pl, pinned, sel_np_failed = sch_s, rung_s, exact_s, pl_lab_s, pl_s, False, sel_np_s
                pol_rep = pol_rep_s
                break
    if not exact:
        all_nets = {n for n in c.nets() if not (is_ground(n) or is_supply(n))}
        blk_pad = 440 if wide_subckt else 0
        fb_pitch = (max(400 + blk_pad, ((140 + blk_pad + 14 * max((len(n) for n in all_nets), default=10) + 19) // 20) * 20), 260) if massive_io else PITCH_LADDER[-1]
        for k, rail_labels in enumerate((False, True)):
            sch2 = realize(c, pl, st, label_nets=all_nets, port_nets=port_nets, pitch=fb_pitch,
                           rail_labels=rail_labels, port_tail=port_pol["tail"], text_clear=text_clear,
                           route_kw=rkw)
            if ok(sch2):
                sch, rung, exact, sel_np_failed = sch2, len(PITCH_LADDER) + k, True, True
                break
    if rung is None:
        rung = len(PITCH_LADDER) + 2
    eff_compact = "lines" if (compact_mode == "full" and (len(c.devices) >= 120 or sel_np_failed)) else compact_mode
    compact_rep = {"mode": eff_compact, "how": compact_how, "applied": False}
    if exact and eff_compact in ("lines", "full"):
        sch_routed = sch
        sch, compact_rep = _compact(c, sch, ok, port_pol["tail"], compact_rep)
        if eff_compact == "full":
            slots = (dict(getattr(pl, "col", None) or {}), dict(getattr(pl, "row", None) or {}))
            sch, compact_rep = _compact_full(c, sch_routed, sch, ok, port_pol["tail"], compact_rep, slots, seed)
    dr = from_schematic(sch, c)
    if not exact:
        _heal_unlabelled_components(dr, c)
    if len(c.devices) <= 60:
        dr = unify_rail_buses(dr, c)
    pin_req = bool(plan.get("pin"))
    # a plan's port sides also hold for ports that stay joined by name (readability step s4 extends this from pinned
    # plans to every plan; a labelled port net normally has its glyph at a label stub already, n2s.realize)
    ensure_ports(dr, declared, sides=dict(getattr(pl, "port_sides", None) or {}))
    if bool(plan.get("pin_align")) and len(c.devices) <= 180:
        from .wire_straighten import straighten_drawing_wires
        n_nr_p = len(port_nets)
        mb_keep = (
            max(6, len(c.devices) + n_nr_p)
            if len(c.devices) <= 9
            else int(round(0.70 * len(c.devices)))
        )
        dr = straighten_drawing_wires(dr, c, min_bends_keep=mb_keep)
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
                                                               set(sch.meta.get("label_rollbacks", []) or []))},
            # the port policy (n2s.portpolicy; plan["port_policy"]): its settings, the requested sides drawn at the
            # pin because the tail would exceed the cap (unmet), ports re-hung off their routed tree after a failed
            # route, port glyphs in place of a label (at_label; side_tail_off: redrawn at the label stub because their
            # tail out to the side did not route), and the pins still joined by name (rails drawn with markers,
            # nets drawn nowhere, no room)
            "ports": {"mode": port_mode, "tail": port_pol["tail"], "pull": port_pol["pull"], "free": port_pol["free"],
                      "unmet": list(sch.meta.get("port_side_unmet", []) or []),
                      "rehung": list(sch.meta.get("ports_rehung", []) or []),
                      "at_label": list(sch.meta.get("ports_at_label", []) or []),
                      "side_tail_off": list(sch.meta.get("side_tail_off", []) or []),
                      "by_name": list(dr.meta.get("ports_by_name", []) or []),
                      "stubbed": list(dr.meta.get("ports_stubbed", []) or [])},
            # the compaction after routing (n2s.compact; plan["compact"]): mode, whether the compacted drawing was
            # kept (it is checked again), the grid columns / rows removed, the box area before / after (px^2)
            "compact": compact_rep,
            # the text reservation (plan["text_clear"]; n2s.realize): the texts xschem draws reserved on the grid
            "text_clear": {"on": text_clear},
            # where each net's wire tree starts (plan["route_tree"]; n2s.route.tree_start; readability step s8)
            "route_tree": {"mode": rkw["tree"]},
            # the pitch rung the plan's own label nets chose (n2s.labelpitch; plan["label_pitch"]; review fix): the
            # exact rungs tried, the plan label nets rolled back at each, the rung kept and whether it is wider
            "label_pitch": lp_rep,
            # the two-terminal axis policy (n2s.axispolicy; plan["axis_policy"]; readability step s8): mode, whether
            # it applied (size, silent parts, not pinned), the supply-like ports it put on top, the bridge rule's
            # decisions {dev: "H" | "V:<net on top>"} and whether the placement was solved again with them
            "axis_policy": dict(getattr(pl, "axis_policy", None) or {"mode": "pinned" if pinned else "none",
                                                                       "applied": False, "decisions": {}})}
    if pin_req:                            # what pinning split, filled in, could not honour; refused / relaxed
        rep = getattr(pl, "pin_report", None) or pin_extra.pop("pin_report", None) or {}
        pin_extra.pop("pin_report", None)
        if rep:
            info["pin_splits"] = rep.get("splits", [])
            info["pin"] = {k: v for k, v in rep.items() if k != "splits"}
        info.update(pin_extra)
    return Realized(dr, sch, rung, exact, time.time() - t0, pl, info)


def _readback(dr: Drawing) -> tuple:
    """How a drawing reads as rows and columns: the cluster ranks of the device centres that the fidelity measure
    (fidelity.cluster_ranks) and a plan read from the drawing (studio.draft.plan_from_drawing, also pinned:
    span_ranks) give, with their tolerances in the drawing's own device pitch."""
    from .fidelity import TIE, cluster_ranks, pitch
    from .studio.draft import SPAN, span_ranks
    cen = {n: d.center() for n, d in dr.devices.items()}
    if not cen:
        return ()
    p = pitch(cen)
    xs, ys = {n: x for n, (x, y) in cen.items()}, {n: y for n, (x, y) in cen.items()}
    return (cluster_ranks(ys, TIE * p), cluster_ranks(xs, TIE * p), span_ranks(ys, TIE * p, SPAN * p),
            span_ranks(xs, TIE * p, SPAN * p))


def _compact(c: Circuit, sch, ok, tail_cap, rep: dict):
    """(schematic, report) of the compaction after routing (n2s.compact, readability step s5): both axes, else the
    columns only, else the rows only - the first whose drawing passes the ladder's check `ok`, still reads as the same
    rows and columns (_readback: the tolerances are in the drawing's device pitch, which compaction shrinks, so two
    parts of one column whose centres differ - a gate on either side - could read as two columns) and draws no port
    tail above the port policy's cap `tail_cap` (pitches) that the routed drawing kept within it; else the routed
    drawing."""
    from .compact import compact_lines
    from .portcheck import port_report
    from .realize import device_pitch

    def over(s_):
        if tail_cap is None:
            return set()
        r_ = port_report(from_schematic(s_, c), cap=float(tail_cap))
        return set(r_["tails_over_cap"])
    before = None
    read0 = None
    tried = []
    for axes in ("xy", "x", "y"):
        sch_c, rep_c = compact_lines(sch, c, axes)
        if sch_c is sch:
            if axes == "xy":
                rep.update(rep_c)
                return sch, rep
            continue
        if not ok(sch_c):
            tried.append(f"{axes}: not exact")
            continue
        read0 = _readback(from_schematic(sch, c)) if read0 is None else read0
        if _readback(from_schematic(sch_c, c)) != read0:
            tried.append(f"{axes}: reads as other rows / columns")
            continue
        before = over(sch) if before is None else before
        new = sorted(over(sch_c) - before)
        if new:
            tried.append(f"{axes}: port tails above the cap {new}")
            continue
        sch_c.meta["device_pitch"] = device_pitch(sch_c)
        rep.update(rep_c)
        rep.update({"applied": True, "axes": axes})
        if tried:
            rep["why"] = "; ".join(tried)
        return sch_c, rep
    rep.update({"removed_cols": 0, "removed_rows": 0,
                "why": "no compaction kept (" + "; ".join(tried) + "); the routed drawing is kept"})
    return sch, rep


def _compact_full(c: Circuit, routed, sch, ok, tail_cap, rep: dict, slots: tuple, seed: int = 0):
    """(schematic, report) of stage 2 of the compaction (n2s.compact.compact_full, readability step s6), run on the
    stage-1 result `sch` (_compact; the routed drawing when stage 1 kept nothing). The device spacing of the
    constraint model (side-by-side device centres and consecutive slot lines) starts at FULL["dev_centre"] and is
    raised through FULL["spacings"] until the drawing passes the same checks as stage 1 against the ROUTED drawing
    `routed`: the ladder's check `ok`, the same rows and columns read back (the read-back tolerances are in device
    pitches, so a slot column whose parts sit a gate width apart needs a wider pitch to read as one column), every
    port / marker / lone net label that read as a side of the stage-1 drawing reading as the same side
    (compact.sides_kept), and no port tail above the cap that the routed drawing kept within it. The first spacing
    that passes is kept; else the
    stage-1 drawing. Recorded in rep["full"] = {applied, spacing, tries, area_before, area_after, why}; rep["stage"]
    names the stage whose drawing was kept ("full", "lines" or None)."""
    from .compact import FULL, compact_full, side_readings, sides_kept
    from .portcheck import port_report
    from .realize import device_pitch

    def over(s_):
        if tail_cap is None:
            return set()
        r_ = port_report(from_schematic(s_, c), cap=float(tail_cap))
        return set(r_["tails_over_cap"])
    rep["stage"] = "lines" if rep.get("applied") else None
    read0 = _readback(from_schematic(routed, c))
    before = sides0 = None
    tried = []
    full = {"applied": False, "spacing": None, "tries": tried}
    rep["full"] = full
    for spacing in FULL["spacings"]:
        sch_f, rep_f = compact_full(sch, c, slots, params={"dev_centre": spacing}, seed=seed)
        skipped = sorted({r_["skipped"] for r_ in rep_f["passes"] if r_.get("skipped")})
        if all(r_.get("skipped") for r_ in rep_f["passes"]):
            tried.append(f"{spacing}: nothing to compact ({'; '.join(skipped)})")
            break
        if not ok(sch_f):
            tried.append(f"{spacing}: not exact")
            continue
        if _readback(from_schematic(sch_f, c)) != read0:
            tried.append(f"{spacing}: reads as other rows / columns")
            continue
        sides0 = side_readings(sch) if sides0 is None else sides0
        if not sides_kept(sides0, side_readings(sch_f)):
            tried.append(f"{spacing}: labels read on other sides")
            continue
        before = over(routed) if before is None else before
        new = sorted(over(sch_f) - before)
        if new:
            tried.append(f"{spacing}: port tails above the cap {new}")
            continue
        sch_f.meta["device_pitch"] = device_pitch(sch_f)
        full.update({"applied": True, "spacing": spacing, "area_before": rep_f["area_before"],
                     "area_after": rep_f["area_after"]})
        rep["applied"] = True
        rep["stage"] = "full"
        return sch_f, rep
    full["why"] = "no constraint compaction kept (" + "; ".join(tried) + "); the stage-1 drawing is kept"
    return sch, rep


def unbound_ports(c: Circuit, ext: Circuit, declared) -> list:
    """Declared (non-rail) ports whose net in the extracted drawing does not carry the same devices as in the deck
    (multiset of device names on the net; names are case-insensitive, MOS drain/source swaps do not matter)."""
    from collections import Counter

    def on(circ, net):
        k = net.lower()
        return Counter(d.name for d in circ.devices for n in d.pins.values() if n and n.lower() == k)

    return [p for p in declared if p and not (is_ground(p) or is_supply(p)) and on(c, p) != on(ext, p)]


COLUMN_GAP = 3          # grid steps between the drawing and a column of name-joined port pins (was 8 before step s4)
COLUMN_MAX = 24         # the furthest a column moves out to find free space


def ensure_ports(dr: Drawing, declared: list, sides: dict | None = None, accept=None, legacy: bool = False) -> list:
    """Every declared cell port gets a port symbol, so the xschem cell keeps its full interface.

    * A net that already carries a name-bearing label or marker in the drawing (supplies drawn with supply/ground
      markers, label-joined nets) gets an inout pin in a column at the top-left corner, joined by name - the usual
      xschem cell convention - instead of a pin drawn over its markers.
    * A port net with no drawn pin (only implied bulks, or unconnected) gets a name-joined pin in the same column.
    * Any other net (no name on the sheet) gets its port on a short stub wire from one of its device pins, pointing
      away from the device, at the first pin whose stub crosses no other net's wire and no other device; as a last
      resort the stub is lengthened. A floating name-joined pin would otherwise start a separate net.
    `sides` {net: L|R|T|B} (a plan's port_side): a name-joined pin of such a net goes beyond the drawing on that side
    instead of into the top-left column (L / R: a column left / right of everything, from the top device centre down;
    T / B: a row of pins above / below everything at the devices' mid x), and a stub is tried first on pins whose stub
    points to that side.
    Columns (readability step s4, spec C4e) are placed after the stubs, COLUMN_GAP grid steps from the drawing (8
    before), and moved out one grid step at a time (at most to COLUMN_MAX) until no pin glyph or its text touches a
    device, a device name, a wire, a label or a label's text.
    legacy=True: the round-2 completion, unchanged since before the readability branch (commit 7a431180), for the
    external baselines (vb_planner, ac_shelf, elk), whose drawings and numbers must not move with our engine: each
    name-joined pin is placed when its net is met, 8 grid steps left of the bounds taken before the stubs (the top-left
    column from the top of the drawing; a side column as below, 8 grid steps out), with no obstacle search.
    `accept(net, dev, pin, a, b) -> bool` (None: every unblocked stub): a further test a stub from `pin` of `dev`
    (a -> b) must pass, e.g. that it touches nothing outside the pin's own connected wire group (an arm whose wire
    labels name nets, not connected groups: eeschematic7).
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
    by_name, stubbed = [], []
    sides = {n: str(s).upper()[:1] for n, s in (sides or {}).items() if str(s).upper()[:1] in ("L", "R", "T", "B")}
    columns: dict = {}                     # column key (None = top-left corner, or a side) -> nets in order
    cen = [d.center() for d in dr.devices.values()] or [(x0, y0)]
    cy0 = round(min(cy for _cx, cy in cen) / g) * g
    cxm = round((min(cx for cx, _cy in cen) + max(cx for cx, _cy in cen)) / 2.0 / g) * g

    legacy_k: dict = {}

    def name_pin(net):
        """A name-joined inout pin for `net`: on its requested side, else in the top-left column (placed below)."""
        if not legacy:
            columns.setdefault(sides.get(net), []).append(net)
            return
        s = sides.get(net)                 # round 2: placed now (a later stub sees it), 8 grid steps out
        i = legacy_k.get(s, 0)
        legacy_k[s] = i + 1
        x, y = {None: (x0 - 8 * g, y0 + i * 3 * g), "L": (x0 - 8 * g, cy0 + i * 3 * g),
                "R": (_x1 + 8 * g, cy0 + i * 3 * g), "T": (cxm, y0 - 8 * g - i * 3 * g),
                "B": (cxm, _y1 + 8 * g + i * 3 * g)}[s]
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
                        if not blocked(net, (p.x, p.y), end, d.name) and \
                                (accept is None or accept(net, d, p, (p.x, p.y), end)):
                            best = ((p.x, p.y), end)
                            break
                    if best:
                        break
                if best:
                    break
            if best:
                break
        if best is None and not legacy:
            # Attach a net label directly on an interior/endpoint vertex of `net`'s wire tree (or pin) so xschem names
            # the wire tree `net` and joins it to the outer-column port pin instead of splitting the net.
            pts_net = [pt for w in dr.wires if w.net == net for pt in w.pts]
            if not pts_net:
                pts_net = [(p.x, p.y) for d in dr.devices.values() for p in d.pins.values() if p.net == net]
            taken_lab = {(round(lb.x), round(lb.y)) for lb in dr.labels}
            chosen_pt = next((pt for pt in pts_net if (round(pt[0]), round(pt[1])) not in taken_lab),
                             pts_net[0] if pts_net else None)
            if chosen_pt is not None:
                dr.labels.append(DLabel(net, chosen_pt[0], chosen_pt[1], "net", net))
                named.add(net)
        if best is None:          # no free stub: fall back to a name-joined pin
            by_name.append(net)
            name_pin(net)
            continue
        dr.wires.append(DWire(net, [best[0], best[1]]))
        segs.append((net, best[0], best[1]))
        dr.labels.append(DLabel(net, best[1][0], best[1][1], "port", net, "inout"))
        stubbed.append(net)
    if columns:
        obstacles = _ink_boxes(dr)
        for key in (None, "L", "R", "T", "B"):
            nets = columns.get(key)
            if not nets:
                continue
            for x, y, net in _column_spots(key, nets, dr.bounds(), cy0, cxm, g, obstacles):
                dr.labels.append(DLabel(net, x, y, "port", net, "inout"))
                obstacles.append(_pin_box(x, y, net, g))
    dr.meta["ports_by_name"] = by_name
    dr.meta["ports_stubbed"] = stubbed
    return by_name + stubbed


def _text_w(text) -> float:
    return 7.0 * len(str(text or "")) + 4.0


def _pin_box(x, y, net, g=10.0):
    """Ink box of a name-joined inout pin at (x, y) (no wire at its point: the xschem writer draws it unflipped, the
    glyph and its right-aligned text to the left of the point)."""
    return (x - 26.0 - _text_w(net), y - 10.0, x, y + 8.0)


def _ink_boxes(dr: Drawing) -> list:
    """Boxes a new pin and its text must not touch: device boxes, an estimate of the device names (opposite the gate
    of a transistor, right of a vertical part, above a horizontal one), wire segments (as thin boxes), and every label
    with its text (side from the wire directions at its point, as the xschem writer turns it)."""
    out = []
    for d in dr.devices.values():
        if not d.bbox:
            continue
        bx0, by0, bx1, by1 = d.bbox
        out.append((bx0, by0, bx1, by1))
        tw = _text_w(d.name)
        gate = d.pins.get("g") or d.pins.get("b")
        if gate is not None and d.kind in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet"):
            cx = (bx0 + bx1) / 2.0
            out.append((bx0 - 6 - tw, by0, bx0, by1) if gate.x > cx else (bx1, by0, bx1 + 6 + tw, by1))
        elif (by1 - by0) >= (bx1 - bx0):
            out.append((bx1, by0, bx1 + 6 + tw, by1))
        else:
            out.append(((bx0 + bx1 - tw) / 2.0, by0 - 18, (bx0 + bx1 + tw) / 2.0, by0))
    ends: dict = {}
    for w in dr.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            out.append((min(a[0], b[0]) - 1, min(a[1], b[1]) - 1, max(a[0], b[0]) + 1, max(a[1], b[1]) + 1))
            for p, q in ((a, b), (b, a)):
                if abs(q[0] - p[0]) >= abs(q[1] - p[1]):
                    ends.setdefault((round(p[0]), round(p[1])), set()).add("R" if q[0] > p[0] else "L")
                else:
                    ends.setdefault((round(p[0]), round(p[1])), set()).add("D" if q[1] > p[1] else "U")
    for lab in dr.labels:
        tw = _text_w(lab.text or lab.net)
        dirs = ends.get((round(lab.x), round(lab.y)), set())
        if lab.kind == "port":
            out.append((lab.x, lab.y - 10, lab.x + 26 + tw, lab.y + 8) if ("L" in dirs and "R" not in dirs) else
                       (lab.x - 26 - tw, lab.y - 10, lab.x, lab.y + 8))
        elif lab.kind == "net":
            out.append((lab.x - 4 - tw, lab.y - 16, lab.x, lab.y) if ("R" in dirs and "L" not in dirs) else
                       (lab.x, lab.y - 16, lab.x + 4 + tw, lab.y))
        else:
            out.append((lab.x - tw / 2.0 - 10, lab.y - 22, lab.x + tw / 2.0 + 10, lab.y + 22))
    return out


def _boxes_touch(a, b) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def _column_spots(key, nets, bounds, cy0, cxm, g, obstacles) -> list:
    """(x, y, net) of a column of name-joined pins: `key` None = the top-left corner column, L / R = a column left /
    right of the drawing from the top device centre down, T / B = a row above / below the drawing at the devices' mid
    x (pins 3 grid apart). The column starts COLUMN_GAP grid steps out (its pins' ink, text included, clear of the
    drawing's points) and moves out one step at a time until no pin touches an obstacle."""
    x0, y0, x1, y1 = bounds
    tw = max(_text_w(n) for n in nets)
    for k in range(COLUMN_GAP, COLUMN_MAX + 1):
        if key is None:
            spots = [(x0 - k * g, y0 + i * 3 * g, n) for i, n in enumerate(nets)]
        elif key == "L":
            spots = [(x0 - k * g, cy0 + i * 3 * g, n) for i, n in enumerate(nets)]
        elif key == "R":            # the glyph and its text hang left of the point: clear the drawing by their width
            xr = x1 + k * g + math.ceil((26.0 + tw) / g) * g
            spots = [(xr, cy0 + i * 3 * g, n) for i, n in enumerate(nets)]
        elif key == "T":
            spots = [(cxm, y0 - k * g - i * 3 * g, n) for i, n in enumerate(nets)]
        else:
            spots = [(cxm, y1 + k * g + i * 3 * g, n) for i, n in enumerate(nets)]
        if not any(_boxes_touch(_pin_box(x, y, n, g), ob) for x, y, n in spots for ob in obstacles):
            return spots
    return spots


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


def _heal_unlabelled_components(dr, c: Circuit) -> int:
    """Ensure every connected component of every multi-pin / rail / declared-port net in `dr` is joined by name when
    geometric maze routing left a pin or sub-tree unreached (`not exact`). Never touches foreign wires or pins."""
    from .drawing import DLabel, DWire
    from .io import xschem as XS

    points, segs, names = [], [], []
    pin_pts = {}
    for dname, dev in dr.devices.items():
        for role, p in dev.pins.items():
            k = ("pin", dname, role)
            points.append((k, (p.x, p.y)))
            pin_pts[k] = (dev, p)
    for i, lab in enumerate(dr.labels):
        k = ("lab", i)
        points.append((k, (lab.x, lab.y)))
        if lab.net:
            names.append((k, lab.net))
    w_segs_all = []
    for wi, w in enumerate(dr.wires):
        for si, (a, b) in enumerate(zip(w.pts, w.pts[1:])):
            if abs(a[0] - b[0]) > 1e-6 or abs(a[1] - b[1]) > 1e-6:
                wk = ("w", wi, si)
                segs.append((wk, a, b))
                w_segs_all.append((w.net, a, b))
    uf = XS.connectivity(points, segs, names)

    # Which roots already carry an explicit label for `net`?
    labelled_roots: dict[str, set] = {}
    for i, lab in enumerate(dr.labels):
        if lab.net:
            labelled_roots.setdefault(lab.net, set()).add(uf.find(("lab", i)))

    declared = set(c.ports or [])
    by_net_pins: dict[str, list] = {}
    for k, (_dev, p) in pin_pts.items():
        if p.net:
            by_net_pins.setdefault(p.net, []).append(k)

    g = dr.unit or 10.0
    boxes = {d.name: d.bbox for d in dr.devices.values() if d.bbox}
    added = 0
    for net, pkeys in sorted(by_net_pins.items()):
        comp_pins: dict = {}
        for pk in pkeys:
            comp_pins.setdefault(uf.find(pk), []).append(pk)
        need_name = len(comp_pins) > 1 or is_ground(net) or is_supply(net) or net in declared
        if not need_name:
            continue
        lroots = labelled_roots.get(net, set())
        if len(comp_pins) == 1 and next(iter(comp_pins)) in lroots:
            continue
        for root, members in comp_pins.items():
            if root in lroots:
                continue
            # Prefer a short clear 1- or 2-step stub from a pin of this component; otherwise place directly on the pin
            placed = False
            for pk in members:
                dev, p = pin_pts[pk]
                cx, cy = dev.center()
                dx, dy = p.x - cx, p.y - cy
                ux, uy = ((1.0 if dx >= 0 else -1.0), 0.0) if abs(dx) >= abs(dy) else (0.0, (1.0 if dy >= 0 else -1.0))
                for step in (1, 2):
                    end = (p.x + ux * step * g, p.y + uy * step * g)
                    hit_wire = any(n2 != net and _seg_hit((p.x, p.y), end, a, b) for n2, a, b in w_segs_all)
                    hit_box = any(nm != dev.name and _seg_box((p.x, p.y), end, bx) for nm, bx in boxes.items())
                    hit_pin = any(p2.net != net and abs(p2.x - end[0]) < 1.0 and abs(p2.y - end[1]) < 1.0
                                  for _d2, p2 in pin_pts.values())
                    hit_lab = any(lb.net != net and abs(lb.x - end[0]) < 1.0 and abs(lb.y - end[1]) < 1.0
                                  for lb in dr.labels)
                    if not (hit_wire or hit_box or hit_pin or hit_lab):
                        dr.wires.append(DWire(net, [(p.x, p.y), end]))
                        w_segs_all.append((net, (p.x, p.y), end))
                        dr.labels.append(DLabel(net, end[0], end[1], "net", net))
                        placed = True
                        added += 1
                        break
                if placed:
                    break
            if not placed:
                _dev, p = pin_pts[members[0]]
                dr.labels.append(DLabel(net, p.x, p.y, "net", net))
                added += 1
    return added


def unify_rail_buses(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """Merge collinear top-tier `power` (`VDD`/`VCC`) markers and bottom-tier `ground` (`VSS`/`GND`) markers into clean
    shared horizontal rail buses with a single centered rail marker, accepted strictly when `drawcheck` confirms zero
    gate errors, zero device-body overlaps, zero added crossings, and zero label/segment-overlap warnings."""
    import copy
    from .amschem_metrics import r_overlap
    from .drawcheck import check as dc_check, crossing_points
    from .drawing import DLabel, DWire

    if not dr.devices or len(dr.labels) < 2:
        return dr
    dev_ys = [p.y for d in dr.devices.values() for p in d.pins.values()]
    if not dev_ys:
        return dr
    min_dev_y, max_dev_y = min(dev_ys), max(dev_ys)
    cur = dr
    base_cx = len(crossing_points(cur))
    base_warns = sum(
        1 for f in dc_check(cur) if f.get("code") in ("label_collision", "same_net_overlap", "wire_loop", "close_dots")
    )

    for kind_r in ("power", "ground"):
        by_net: dict[str, list[DLabel]] = {}
        for lb in cur.labels:
            if lb.kind == kind_r and lb.net:
                by_net.setdefault(lb.net, []).append(lb)
        for rnet, labs in sorted(by_net.items()):
            if not labs:
                continue
            y_ext = min(lb.y for lb in labs) if kind_r == "power" else max(lb.y for lb in labs)
            if kind_r == "power" and y_ext > min_dev_y + 15.0:
                continue
            if kind_r == "ground" and y_ext < max_dev_y - 15.0:
                continue
            tier = [lb for lb in labs if abs(lb.y - y_ext) <= 1.0]
            if not tier:
                continue
            xs = sorted({round(float(lb.x), 3) for lb in tier})

            cand = copy.deepcopy(cur)
            tier_coords = {(round(lb.x, 2), round(lb.y, 2)) for lb in tier}
            cand.labels = [
                lb for lb in cand.labels
                if not (lb.kind == kind_r and lb.net == rnet and (round(lb.x, 2), round(lb.y, 2)) in tier_coords)
            ]

            # Collect true device-pin and vertical-stem attachments at `y_ext`
            pin_wire_attach_x: set[float] = set()
            for dv in cand.devices.values():
                for p in dv.pins.values():
                    if p.net == rnet and abs(p.y - y_ext) <= 0.5:
                        pin_wire_attach_x.add(round(float(p.x), 3))
            for w in cand.wires:
                if w.net == rnet and len(w.pts) >= 2:
                    for a, b in zip(w.pts, w.pts[1:]):
                        if abs(a[0] - b[0]) <= 0.5 and abs(a[1] - b[1]) > 0.5:
                            if min(a[1], b[1]) - 0.5 <= y_ext <= max(a[1], b[1]) + 0.5:
                                pin_wire_attach_x.add(round(0.5 * (a[0] + b[0]), 3))

            attach_x_at_y = (set(xs) | pin_wire_attach_x) if len(tier) >= 2 else set(pin_wire_attach_x)
            if len(attach_x_at_y) < 2 or max(attach_x_at_y) - min(attach_x_at_y) < 10.0:
                continue

            kept_wires = []
            span_lo, span_hi = min(attach_x_at_y), max(attach_x_at_y)
            drop_lo = min(span_lo, min(xs)) - 10.5
            drop_hi = max(span_hi, max(xs)) + 10.5
            for w in cand.wires:
                if w.net == rnet and len(w.pts) == 2:
                    (wx0, wy0), (wx1, wy1) = w.pts
                    if abs(wy0 - y_ext) <= 0.5 and abs(wy1 - y_ext) <= 0.5:
                        lo_w, hi_w = min(wx0, wx1), max(wx0, wx1)
                        if hi_w >= drop_lo and lo_w <= drop_hi:
                            continue
                kept_wires.append(w)
            cand.wires = kept_wires
            g = cur.unit or 10.0

            # Span strictly between outermost vertical attachments so outer corners are crisp 90-degree L-corners
            def _rail_span_ok(lo_try: float, hi_try: float) -> tuple[bool, Drawing]:
                c_try = copy.deepcopy(cand)
                mid_raw = round(((lo_try + hi_try) / 2.0) / g) * g
                cand_xs = [mid_raw] + sorted(xs, key=lambda v: abs(v - mid_raw))
                chosen_x = mid_raw
                for cx_try in cand_xs:
                    if not any(
                        lb.net != rnet and abs(lb.y - y_ext) <= 22.0 and abs(lb.x - cx_try) <= 30.0
                        for lb in c_try.labels
                    ):
                        chosen_x = cx_try
                        break
                pts_x = sorted({
                    round(float(v), 3)
                    for v in [lo_try, hi_try, chosen_x, *attach_x_at_y]
                    if lo_try - 0.1 <= float(v) <= hi_try + 0.1
                })
                for idx_px in range(len(pts_x) - 1):
                    if pts_x[idx_px + 1] - pts_x[idx_px] > 0.1:
                        c_try.wires.append(DWire(rnet, [(pts_x[idx_px], y_ext), (pts_x[idx_px + 1], y_ext)]))
                c_try.labels.append(DLabel(rnet, float(chosen_x), float(y_ext), kind_r, tier[0].text or rnet))
                # Record T-junction dots strictly where interior vertical stubs meet the horizontal rail bar
                existing_j = {(round(jx, 2), round(jy, 2)) for jx, jy, _jn in c_try.junctions}
                for sx in attach_x_at_y:
                    if lo_try + 0.5 < sx < hi_try - 0.5 and (round(sx, 2), round(y_ext, 2)) not in existing_j:
                        c_try.junctions.append((float(sx), float(y_ext), rnet))
                # Also drop any stale junction dots sitting on the two outer L-corners
                c_try.junctions = [
                    (jx, jy, jn) for (jx, jy, jn) in c_try.junctions
                    if not (
                        jn == rnet
                        and abs(jy - y_ext) <= 0.5
                        and (abs(jx - lo_try) <= 0.5 or abs(jx - hi_try) <= 0.5)
                    )
                ]
                findings = dc_check(c_try)
                if any(f.get("gate") for f in findings):
                    return False, c_try
                if r_overlap(c_try) > 0:
                    return False, c_try
                if len(crossing_points(c_try)) > base_cx:
                    return False, c_try
                new_warns = sum(
                    1 for f in findings if f.get("code") in ("label_collision", "same_net_overlap", "wire_loop", "close_dots")
                )
                if new_warns > base_warns:
                    return False, c_try
                return True, c_try

            ok_r, c_done = _rail_span_ok(span_lo, span_hi)
            if ok_r:
                cur = c_done
    return cur



