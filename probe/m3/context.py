"""Per-circuit analysis context of the probe engine (RoleMap, structures, pair classes, canonical order, global row
levels, hierarchy, Z-src, struct roles, leaf cache).  Port target: the glue in `n2s/search.py` / `n2s/pipeline.py`
(WP-J/WP-K). Everything here is zero-LLM and deterministic given (circuit, seed block)."""
from __future__ import annotations

import contextlib
import copy
import math
import random
from dataclasses import dataclass, field

from .config import ProbeConfig, tier_of


def craw_view(c, seed=1):
    """C-raw-like view used by every probe since round 3: device lines shuffled (Random(1)), names kept, no title.
    Removes the netlist line-order leak (C P7)."""
    from n2s.netlist import Circuit
    devs = list(c.devices)
    random.Random(seed).shuffle(devs)
    out = copy.copy(c)
    out.devices = devs
    return out


@dataclass
class Ctx:
    cid: str
    c: object
    cfg: ProbeConfig
    seed_block: int
    item: dict = field(default_factory=dict, repr=False)
    ref: object = None
    rm: object = None
    st: object = None
    groups: list = None
    selfs: dict = None
    pc: object = None
    pairs0: object = None             # default PairSet (M7 setting)
    rank: dict = None
    net_rank: dict = None
    by: dict = None
    infos: dict = None
    R: int = 1
    h: object = None
    sroles: dict = None
    sroles_nl: dict = None
    z: object = None
    cache: object = None
    tier: str = "S"
    eligible: tuple = ()
    t_build: float = 0.0
    reference_contract: object = None
    reference_intent_binding: object = None
    reference_search_intent: object = None
    _side_memo: dict = field(default_factory=dict, repr=False)

    def rails_ctx(self):
        from n2s.netlist import rail_context
        return rail_context(self.rm.supply, self.rm.ground)

    def part_target(self) -> int:
        """Target block count of part(ii). METHOD_V3 §2.4 sets it to the median block count the LLM produced on T,
        which does not exist before the first PLAN_V3 calls (10-17): until then ceil(k/2) of the k ZS blocks, logged."""
        k = len(self.z.ZS.partition)
        return max(2, math.ceil(k / 2))

    def side_fn(self, host_block, shared, a):
        """Satellite side from the host's cached leaf (seed b, default pairs): left iff the mean column of the host's
        devices with a pin on a shared net is left of the leaf centre (ties: right)."""
        from .place import leaf_spec
        h = self.h
        members = tuple(sorted(h.devices_of(a.partition[host_block]), key=lambda d: self.rank[d]))
        k = (members, a.col_mode, tuple(sorted(shared)))
        if k in self._side_memo:
            return self._side_memo[k]
        spec = leaf_spec(self, members, self.pairs0, self.seed_block, a.col_mode, cfg=self.cfg)
        lf = self.cache.get(spec)
        xs = [lf.col[d] for d in members if any(n in shared for n in self.by[d].pins.values())]
        side = "R"
        if xs and sum(xs) / len(xs) < (lf.w - 1) / 2.0:
            side = "L"
        self._side_memo[k] = side
        return side


def build_ctx(item, cfg: ProbeConfig = None, seed_block: int = None, craw: bool = True) -> Ctx:
    import time

    import n2s.place as P
    from n2s.netlist import is_ground_r3 as is_ground, is_supply

    from .canon import canonical_rank, wl_colours
    from .hierarchy import build_hierarchy, zsrc
    from .labels import label_space, struct_roles
    from .place import LeafCache
    from .roles import classify_pairs, default_pairset, rolemap, structures
    t0 = time.perf_counter()
    cfg = cfg or ProbeConfig()
    sb = cfg.seed_block if seed_block is None else seed_block
    c_in = craw_view(item["circuit"]) if craw else item["circuit"]
    # PORT 1 (canonical_order): the engine works on the circuit with its devices in canonical order, so nothing
    # downstream (I6 analysis, leaf models, the round-2 realize/router iterating c.devices) depends on line order
    port_dirs = {p.name: p.direction for p in getattr(c_in.interface, "ports", []) or []
                 if getattr(p, "direction", None)}
    xs = tuple(item.get("declared_supply", ()) or ())   # round 5 (review 2): supplies declared by topology
    rm0 = rolemap(c_in, protect_matched=cfg.production, extra_supply=xs)
    rank0 = canonical_rank(c_in, rm0.supply, rm0.ground, port_dirs)
    from n2s.netlist import Circuit
    c = copy.copy(c_in)
    c.devices = sorted(c_in.devices, key=lambda d: rank0[d.name])
    ctx = Ctx(cid=item["id"], c=c, cfg=cfg, seed_block=sb, item=item, ref=item.get("ref_schematic"))
    ctx.rm = rolemap(c, protect_matched=cfg.production, extra_supply=xs,
                     out_not_rail=bool(item.get("out_not_rail", False)),     # round 7 (flag outnotrail)
                     glyph_io=bool(item.get("glyph_io", False)))             # round 7 (flag glyphio)
    ctx.st, ctx.groups, ctx.selfs = structures(c, ctx.rm)
    ctx.pc = classify_pairs(ctx.rm.res)
    ctx.pairs0 = default_pairset(ctx.pc, cfg.sym)
    ctx.rank = canonical_rank(c, ctx.rm.supply, ctx.rm.ground, port_dirs)
    col = wl_colours(c, ctx.rm.supply, ctx.rm.ground, port_dirs, iters=3)
    ctx.net_rank = {n: i for i, n in enumerate(sorted(c.nets(), key=lambda n: (col.get(("n", n), ""), n)))}
    ctx.by = {d.name: d for d in c.devices}
    ctx.tier = tier_of(len(c.devices))
    ctx.cache = LeafCache(ctx)
    with ctx.rails_ctx():
        ctx.infos, lvl = P.analyze_devices(c)
        if item.get("passive_chains"):     # round 7 (rf R5, flag chains): supply-to-node passive chains as columns
            from n2s.mirror_pairs import chain_edges, passive_chains
            chains = passive_chains(c, set(ctx.rm.supply) | set(ctx.rm.ground))
            if chains:
                ctx._r7_chains = chains
                ctx.infos, lvl = P.analyze_devices(c, extra_edges=chain_edges(chains, ctx.rm.ground))
        n = len(c.devices)
        chain = 1
        oriented = [v for k, v in lvl.items() if not is_ground(k)]
        if oriented:
            chain = max(oriented) + 1
        ctx.R = max(1, min(chain, n)) + (1 if any(not i.vertical for i in ctx.infos.values()) else 0)
        hierarchy_options = dict(gate_nets=bool(item.get("gate_nets", False)),
                                 bias_chains=bool(item.get("bias_chains", False)),
                                 bias_copies=bool(item.get("bias_copies", False)))
        complete_keep = ()
        if item.get("preserve_complete_gain_stage", False):
            from n2s.intent import complete_gain_stage_keep
            report = {"requested": True, "applied": False, "layout_only": True, "decline_reason": None}
            ctx._r7_complete_gain_stage_report = report
            if item.get("single_ended_gain_stage", False):
                complete_keep = complete_gain_stage_keep(c, ctx.rm, report,
                                                        glyph_out=bool(item.get("glyph_io", False)))
            else:
                report["decline_reason"] = "requires_single_ended_gain_stage_r5"
        ctx.h = build_hierarchy(c, ctx.rm, ctx.rank, **hierarchy_options, complete_gain_keep=complete_keep)
        if complete_keep:
            # Check the same proof after all existing hierarchy refinements, before
            # Z or any hierarchy-dependent cache entry can be built.
            from n2s.intent import Intent, _refine_roles_r5, _rule_port_roles, _single_ended_gain_stage
            rails = set(ctx.rm.supply) | set(ctx.rm.ground)
            ports = Intent(port_roles=_rule_port_roles(c, ctx.rm))
            _refine_roles_r5(c, ports, rails, glyph_out=bool(item.get("glyph_io", False)))
            proof = {}
            anchor = _single_ended_gain_stage(ctx, ports.port_roles, rails, proof, complete_core=True)
            original = build_hierarchy(c, ctx.rm, ctx.rank, **hierarchy_options)
            report["before_members"] = [sorted(original.units[s].devices) for s in original.stage_ids]
            if not anchor or sorted(ctx.h.units[anchor[0]].devices) != report["raw_output_members"]:
                ctx.h = original
                report["decline_reason"] = "post_refinement_proof_or_membership_changed"
            else:
                report["applied"] = True
            report["final_proof"] = proof
            report["after_members"] = [sorted(ctx.h.units[s].devices) for s in ctx.h.stage_ids]
        ctx.sroles = struct_roles(c, ctx.st, use_names=True)
        ctx.sroles_nl = struct_roles(c, ctx.st, use_names=False)
        ctx.z = zsrc(c, ctx.rm, ctx.st, ctx.groups, ctx.h, ctx.rank, ctx.sroles_nl, use_names=cfg.use_names)
        gfree = label_space(c, "g_free")
        ctx.eligible = tuple(n for n in gfree if n not in ctx.z.main_path) if cfg.labels != "g_free_full" \
            else tuple(gfree)
        del is_supply
    ctx.t_build = round(time.perf_counter() - t0, 3)
    return ctx


def vertical_chain_rows(ctx) -> int:
    """Round 7 (R2 prerequisite, flag chainrows): the global row count the leaves need is at least the longest
    top-down chain of VERTICAL devices (every device with an upper and a lower net, two-terminal loads included).
    ctx.R counts current-flow levels over channel edges only (n2s.place._net_levels), so a resistive load on top of a
    series chain (the VGAs: R1 -> MN08 -> MN09 -> MN12 -> MN13 -> MN14 -> MN15, seven devices on six levels) leaves
    the leaf one row short and it breaks a current-flow order instead (MN12 beside MN13). Cycles are broken as in
    _net_levels. Returns max(ctx.R, that chain length), capped at the device count."""
    import networkx as nx
    g = nx.DiGraph()
    for inf in (ctx.infos or {}).values():
        if inf.vertical and inf.upper is not None and inf.lower is not None and inf.upper != inf.lower:
            g.add_edge(inf.upper, inf.lower)
    while True:
        try:
            cyc = nx.find_cycle(g)
        except nx.NetworkXNoCycle:
            break
        g.remove_edge(*cyc[-1][:2])
    longest = nx.dag_longest_path_length(g) if g.number_of_edges() else 1
    return max(ctx.R, min(max(1, longest), len(ctx.c.devices)))


__all__ = ["Ctx", "build_ctx", "craw_view", "vertical_chain_rows"]
