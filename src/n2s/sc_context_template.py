"""Opt-in, source-only placement composition for an SC network and its bench.

The regions are a drawing analysis, never new source cells or formal ports.
The realizer consumes the original whole-root Circuit exactly once.
"""
from __future__ import annotations

from collections import defaultdict, deque
from copy import copy, deepcopy

from . import sc_template


def _subset(c, names):
    out = copy(c)
    out.devices = [d for d in c.devices if d.name in names]
    return out


def _cut_incidence(c, core):
    incidence = defaultdict(lambda: {"core": [], "context": []})
    for d in sorted(c.devices, key=lambda d: d.name):
        region = "core" if d.name in core else "context"
        for role, net in d.pins.items():
            incidence[net][region].append({"device": d.name, "role": role})
    return {n: incidence[n] for n in sorted(incidence)
            if incidence[n]["core"] and incidence[n]["context"]}


def analyze_sc_context(c, rails):
    """Return a complete source-derived partition and accepted SC structure.

    Independent sources and opaque children are traversal boundaries. Only
    supported phase-MOS channels and passives can belong to the SC region.
    Ambiguous/non-template networks return None; malformed identities fail.
    """
    from .cell_symbols import cell_function
    from .realize import is_phase_net

    by = {d.name: d for d in c.devices}
    if len(by) != len(c.devices):
        raise ValueError("SC context analysis requires unique source device identities")
    rails = set(rails)
    definitions = {str(k).lower(): v for k, v in (c.subckts or {}).items()}
    amps = []
    for d in c.devices:
        cell = definitions.get(str(d.model).lower()) if d.kind == "subckt" else None
        fn = cell_function(cell) if cell is not None else None
        if fn and fn.get("kind") == "ota":
            amps.append((d, cell, fn))
    if len(amps) != 1:
        return None
    amp, cell, fn = amps[0]
    mapping = sc_template.formal_role_map(amp, cell.ports)
    if mapping is None or len(fn.get("in", ())) != 2 or len(fn.get("out", ())) not in (1, 2):
        return None
    try:
        seeds = {amp.pins[mapping[p]] for p in fn["in"] + fn["out"]}
    except KeyError:
        return None
    if len(seeds) != len(fn["in"]) + len(fn["out"]) or seeds & rails:
        return None
    edges = {}
    adjacent = defaultdict(list)
    for d in c.devices:
        if d.name == amp.name:
            continue
        ends = sc_template._ends(d, is_phase_net)
        if ends is not None and None not in ends and ends[0] != ends[1]:
            edges[d.name] = ends
            for n in ends:
                adjacent[n].append(d.name)
    independent_nets = {n for d in c.devices if d.kind in ("vsrc", "isrc") for n in d.pins.values()}
    boundaries = independent_nets & set(adjacent) - rails - seeds
    core = {amp.name}
    seen = set(seeds)
    queue = deque(sorted(seeds))
    while queue:
        net = queue.popleft()
        for name in sorted(adjacent[net]):
            core.add(name)
            for other in edges[name]:
                if other not in seen and other not in rails and other not in boundaries:
                    seen.add(other)
                    queue.append(other)
    context = set(by) - core
    if not context:
        return None
    core_c = _subset(c, core)
    struct = sc_template.detect(core_c, rails, analysis_input_boundaries=boundaries)
    if struct is None or sc_template.layout(struct) is None:
        return None
    cut = _cut_incidence(c, core)
    report = {"policy": "source connectivity only; layout regions are not source cells or formals",
              "core_devices": sorted(core), "context_devices": sorted(context),
              "analysis_input_boundaries": sorted(boundaries), "cut_net_incidence": cut,
              "root_devices": len(by), "reference_inputs": []}
    return {"core": frozenset(core), "context": frozenset(context),
            "core_circuit": core_c, "structure": struct, "report": report}


def _bounds(pl, members):
    return (min(pl.col[n] for n in members), max(pl.col[n] for n in members),
            min(pl.row[n] for n in members), max(pl.row[n] for n in members))


def compose_sc_context(c, analysis, core_pl, context_pl, *, gap_rows=2):
    """Combine exact placements with a free band and preserved physical roles."""
    from .realize import is_phase_net

    expected = {d.name for d in c.devices}
    core, context = set(analysis["core"]), set(analysis["context"])
    if len(expected) != len(c.devices) or core & context or core | context != expected:
        raise ValueError("SC context regions must partition every actual root device exactly once")
    if analysis["report"]["cut_net_incidence"] != _cut_incidence(c, core):
        raise ValueError("SC context cut incidence must match every actual source pin role")
    if gap_rows < 1:
        raise ValueError("SC context composition requires a free row between regions")
    # The legacy SC template initially puts its top/bottom tier-0 elements
    # on the amplifier axis and separates them through final pin_to_pin rules.
    # Give just those known pairs distinct provisional slots for composition;
    # the existing final physical alignment remains authoritative and intact.
    core_pl = deepcopy(core_pl)
    slots = sc_template.layout(analysis["structure"])["slots"]
    occupied = defaultdict(list)
    for name in core:
        if name in core_pl.row and name in core_pl.col:
            occupied[(core_pl.row[name], core_pl.col[name])].append(name)
    normalized = []
    for (row, col), names in sorted(occupied.items()):
        if len(names) == 2 and all(n in slots and slots[n][1] == 0 for n in names) \
                and {slots[n][0] for n in names} == {0, 1}:
            for name in sorted(names):
                core_pl.row[name] = row + (-1 if slots[name][0] == 0 else 1)
                normalized.append({"device": name, "old_row": row, "new_row": core_pl.row[name], "col": col})
    for region, pl in ((core, core_pl), (context, context_pl)):
        if not region or any(set(getattr(pl, field)) != region for field in ("row", "col", "info")):
            raise ValueError("SC context placement must cover its exact source region")
        if len({(pl.row[n], pl.col[n]) for n in region}) != len(region):
            raise ValueError("SC context placement contains overlapping slots")
    out = deepcopy(core_pl)
    cb, xb = _bounds(core_pl, core), _bounds(context_pl, context)
    dy, dx = cb[3] + gap_rows + 1 - xb[2], cb[0] - xb[0]
    for name in context:
        out.row[name], out.col[name] = context_pl.row[name] + dy, context_pl.col[name] + dx
        out.info[name] = deepcopy(context_pl.info[name])
        out.flipH[name] = context_pl.flipH.get(name, False)
        out.flipV[name] = context_pl.flipV.get(name, False)
    out.align = deepcopy(core_pl.align) + deepcopy(context_pl.align)
    out.n_rows, out.n_cols = max(out.row.values()) + 1, max(out.col.values()) + 1
    out.status = "SC_CONTEXT_TEMPLATE"
    out.blocks = [("sc_core", sorted(core)), ("source_context", sorted(context))]
    out.block_boxes = {"sc_core": _bounds(out, core), "source_context": _bounds(out, context)}
    out.auto_labels = set()
    rails = set(analysis["structure"]["rails"])
    cuts = analysis["report"]["cut_net_incidence"]
    by = {d.name: d for d in c.devices}
    # Existing split-net realization keeps a net's typed boundary with the
    # near piece. For an independent source driving just one core pin, the
    # source-side boundary belongs with its context source; the one-pin core
    # piece uses the existing physical named stub. Multi-pin SC paths remain
    # the near wired piece and are never dissolved into per-pin labels.
    source_stubs = {n for n, incidence in cuts.items() if n not in rails and not is_phase_net(n)
                    and len(incidence["core"]) == 1 and len(incidence["context"]) == 1
                    and by[incidence["context"][0]["device"]].kind in ("vsrc", "isrc")}
    out.split_nets = {n: frozenset(core if n in source_stubs else context)
                      for n in cuts if n not in rails and not is_phase_net(n)}
    out.split_wired = frozenset(out.split_nets)
    out.sc_context_report = deepcopy(analysis["report"])
    out.sc_context_report.update(region_slot_bounds=out.block_boxes,
                                 split_wired_nets=sorted(out.split_wired), gap_rows=gap_rows,
                                 single_core_pin_source_stubs=sorted(set(out.split_nets) & source_stubs),
                                 sc_provisional_slot_normalization=normalized,
                                 context_placement={"status": context_pl.status,
                                                    "n_solves": context_pl.n_solves,
                                                    "budget_exhausted": context_pl.budget_exhausted})
    if set(out.row) != expected or len({(out.row[n], out.col[n]) for n in expected}) != len(expected):
        raise ValueError("SC context composed placement loses devices or overlaps slots")
    return out


def place_sc_context(ctx, *, cfg=None, context_seconds=1.0):
    """One existing SC placement and one existing R7 context leaf placement."""
    import math
    from .place import Placement
    from probe.m3.place import leaf_spec, solve_leaf

    if not math.isfinite(context_seconds) or context_seconds <= 0:
        raise ValueError("SC context leaf budget must be finite and positive")
    source_before = deepcopy(ctx.c)
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    analysis = analyze_sc_context(ctx.c, rails)
    if analysis is None:
        return None
    core_ctx = copy(ctx)
    core_ctx.c = analysis["core_circuit"]
    core_pl = sc_template.placement(core_ctx, analysis["structure"])
    if core_pl is None:
        return None
    members = analysis["context"]
    spec = leaf_spec(ctx, members, ctx.pairs0, ctx.seed_block, budget=context_seconds, cfg=cfg or ctx.cfg)
    leaf = solve_leaf(ctx, spec)
    context_pl = Placement(row=leaf.row, col=leaf.col,
                           info={n: deepcopy(ctx.infos[n]) for n in members},
                           flipH={n: False for n in members}, flipV={n: False for n in members},
                           status=leaf.status, n_solves=leaf.n_solves, det_time=leaf.det,
                           solve_time=leaf.wall, budget_exhausted=leaf.budget_exhausted)
    out = compose_sc_context(ctx.c, analysis, core_pl, context_pl)
    out.sc_context_report["context_placement"].update(
        requested_deterministic_seconds=context_seconds, actual_deterministic_seconds=leaf.det,
        actual_wall_seconds=leaf.wall, policy="one existing R7 leaf solve protocol; no routed-candidate search")
    if ctx.c != source_before:
        raise ValueError("SC context layout analysis changed the source Circuit or its interface")
    out.sc_context_report.update(source_circuit_unchanged=True,
                                 source_interface_ports=[p.name for p in ctx.c.interface.ports],
                                 source_port_list=list(ctx.c.ports),
                                 source_pin_roles=sum(len(d.pins) for d in ctx.c.devices))
    return out
