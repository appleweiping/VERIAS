"""Round 7, work package cmp-place (refine-logs/round7/diag_comparators.json rules A, B, E): label nets carry no wire
length in the leaf placement (flag labelfree), mirror pairs keep their halves (flag halves), a device bridging the two
halves sits on the axis (flag bridgeaxis). Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance
suite)."""
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "ex_high_speed_comparator.sp").exists(), reason="ALIGN pair inputs not built")


def _r5(name, pairsizes=True):
    """Context and rule intent as scripts/r4_run_designer.job builds them for an r5 arm."""
    from n2s.intent import rule_intent, topology_supplies
    from n2s.mirror_pairs import add_to_context, unify_axis_groups
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    item = load_item(INPUTS / f"{name}.sp")
    item["declared_supply"] = topology_supplies(item["circuit"])
    ctx = arrangement_context(item, seed_block=0)
    ctx._r5_roles = rule_intent(ctx, "r5").port_roles
    ctx._r7_pairs = pairsizes
    add_to_context(ctx)
    it = rule_intent(ctx, "r5")
    unify_axis_groups(ctx, it.axis_groups)
    return ctx, it


def _core_spec(ctx, it, cfg, seed=1, free=False, conv=True):
    """Leaf spec of the HSC's merged core (every device of the axis group in one leaf: intent_merge); free: the
    intent proposal's label nets passed as free nets (rule A); conv: the leaves of an intent proposal."""
    from probe.m3.designer_search import compile_intent
    from probe.m3.place import block_leaf_specs
    comp = compile_intent(ctx, it)
    a = next(a for a in comp["arrangements"] if a.source == "intent_merge")
    specs = block_leaf_specs(ctx, a, comp["pairs"], seed, cfg, free=comp["labels"] if free else (), conv=conv)
    return max(specs.values(), key=lambda s: len(s.members)), comp


def test_leafspec_key_unchanged_without_new_fields():
    import hashlib
    from probe.m3.place import LeafSpec
    s = LeafSpec(members=("a", "b"), seed=3)
    assert s.key("c") == hashlib.sha256(repr(("c", s)).encode()).hexdigest()[:20]     # flags off: keys as before
    assert replace(s, free_nets=("clk",)).key("c") != s.key("c")
    assert replace(s, halves=(("a", 0), ("b", 1))).key("c") != s.key("c")


def test_half_pairs_and_mixed():
    from probe.m3.place import LeafSpec, half_pairs, halves_mixed
    s = LeafSpec(members=("a", "b", "c", "d"), groups=((("a", "b"), ("c", "d")),),
                 halves=(("a", 1), ("b", 0), ("c", 0), ("d", 1)))
    hp = half_pairs(s)
    assert hp == [("b", "a"), ("c", "d")]
    assert not halves_mixed({"b": 0, "a": 3, "c": 1, "d": 2}, hp)          # both half-0 members left
    assert halves_mixed({"b": 0, "a": 3, "c": 2, "d": 1}, hp)              # one pair the other way round
    assert not halves_mixed({"b": 0, "a": 0, "c": 2, "d": 1}, hp)          # a pair in one column says nothing
    from probe.m3.place import half_misses
    assert half_misses({"b": 0, "a": 3, "c": 1, "d": 2}, hp) == 0
    assert half_misses({"b": 3, "a": 0, "c": 2, "d": 1}, hp) == 0            # consistent the other way round
    assert half_misses({"b": 0, "a": 3, "c": 2, "d": 1}, hp) == 1


def test_half0_first():
    from probe.m3.place import _half0_first
    hv = {"mp10": 1, "mp9": 0}
    assert _half0_first(("mp10", "mp9"), hv) == ("mp9", "mp10")
    assert _half0_first(("mp10", "mp9"), {}) == ("mp10", "mp9")


@need
def test_axis_halves_hsc_left_ports_in_half0():
    from n2s.intent import axis_halves
    ctx, it = _r5("ex_high_speed_comparator")
    hv = axis_halves(it, ctx.c)
    assert it.port_sides["vin"] == "left" and it.port_sides["von"] == "left"
    assert hv["mn1"] == 0                     # gate vin (left port)
    assert hv["mp12"] == 0 and hv["mn14"] == 0    # drive von (left port)
    assert hv["mp9"] == 0 and hv["mp10"] == 1     # precharge of vin_o / vip_o
    assert all(hv[a] != hv[b] for a, b in it.pairs)


@need
def test_axis_halves_off_for_single_ended_fold():
    from n2s.intent import axis_halves
    ctx, it = _r5("cdb_lfa_five_transistor_ota")
    assert axis_halves(it, ctx.c) == {}


@need
def test_label_free_leaf_puts_hsc_latch_innermost():
    """Rule A: without the clock's wire length the cross-coupled pair is strictly cheaper innermost (both seeds)."""
    ctx, it = _r5("ex_high_speed_comparator")
    cfg0 = replace(ctx.cfg, coaxial=True, inv_cols=True, mirror_face=True)
    cfg1 = replace(cfg0, label_free=True)
    from probe.m3.place import solve_leaf
    s0, comp = _core_spec(ctx, it, cfg0, free=True)
    assert s0.free_nets == ()                         # flag off: the label nets are wired nets of the leaf
    assert _core_spec(ctx, it, cfg1)[0].free_nets == ()     # flag on, a proposal without labels
    assert _core_spec(ctx, it, cfg1, free=True, conv=False)[0].free_nets == ()     # a control proposal's leaves
    s1, _ = _core_spec(ctx, it, cfg1, free=True)
    assert s1.free_nets == ("clk",)
    l0, l1 = solve_leaf(ctx, s0), solve_leaf(ctx, s1)
    assert l1.objective < l0.objective
    for pre, latch in ((("mp9", "mp10"), ("mp5", "mp6")),):
        ax = (l1.col[latch[0]] + l1.col[latch[1]]) / 2
        assert max(abs(l1.col[d] - ax) for d in latch) < min(abs(l1.col[d] - ax) for d in pre)


@need
def test_keep_halves_stage2_equal_cost_and_consistent():
    """Rule B: the HSC core's stage-1 leaf mixes the halves (precharge mp10 beside mp5); stage 2 keeps the objective
    and puts every half-0 member on one side. Without halves the leaf is the stage-1 leaf."""
    from n2s.intent import axis_halves
    from probe.m3.place import half_pairs, halves_mixed, solve_leaf
    ctx, it = _r5("ex_high_speed_comparator")
    cfg = replace(ctx.cfg, coaxial=True, inv_cols=True, mirror_face=True, label_free=True)
    s1, _ = _core_spec(ctx, it, cfg, free=True)
    l1 = solve_leaf(ctx, s1)
    ctx._r7_halves = axis_halves(it, ctx.c)
    s2, _ = _core_spec(ctx, it, replace(cfg, keep_halves=True), free=True)
    assert s2.halves and s2.members == s1.members
    hp = half_pairs(s2)
    l2 = solve_leaf(ctx, s2)
    if halves_mixed(l1.col, hp):
        assert l2.n_solves > l1.n_solves
    assert not halves_mixed(l2.col, hp)
    assert l2.objective <= l1.objective


@need
def test_keep_halves_consistent_leaf_bit_identical():
    """A leaf whose halves are already consistent is returned exactly as stage 1 solved it."""
    from n2s.intent import axis_halves
    from probe.m3.place import LeafSpec, half_pairs, halves_mixed, solve_leaf
    ctx, it = _r5("ex_high_speed_comparator")
    hv = axis_halves(it, ctx.c)
    mem = tuple(sorted(("mp11", "mp12", "mn13", "mn14"), key=lambda d: ctx.rank[d]))
    grp = ((("mn13", "mn14"), ("mp11", "mp12")),)
    s0 = LeafSpec(members=mem, hard=(("mn13", "mn14"), ("mp11", "mp12")), groups=grp, seed=0, budget=0.3)
    s1 = replace(s0, halves=tuple((d, hv[d]) for d in mem))
    l0, l1 = solve_leaf(ctx, s0), solve_leaf(ctx, s1)
    assert not halves_mixed(l0.col, half_pairs(s1))
    assert (l0.row, l0.col, l0.w, l0.n_solves) == (l1.row, l1.col, l1.w, l1.n_solves)


def test_leaf_half_sign():
    from types import SimpleNamespace
    from probe.m3.place import Leaf, _leaf_half_sign
    ctx = SimpleNamespace(groups=[[("a", "b"), ("c", "d")]])
    hv = {"a": 0, "b": 1, "c": 0, "d": 1}
    assert _leaf_half_sign(ctx, Leaf({}, {"a": 0, "b": 2, "c": 1, "d": 3}, 4, "OPTIMAL"), hv) == 1
    assert _leaf_half_sign(ctx, Leaf({}, {"a": 2, "b": 0, "c": 3, "d": 1}, 4, "OPTIMAL"), hv) == -1
    assert _leaf_half_sign(ctx, Leaf({}, {"a": 0, "b": 2, "c": 3, "d": 1}, 4, "OPTIMAL"), hv) == 0
    assert _leaf_half_sign(ctx, Leaf({}, {"x": 0}, 1, "OPTIMAL"), hv) == 0


def test_halves_mirror_reflects_band_block_to_its_host():
    """A band block stacked on a main-band block of its differential path is reflected when its halves run the other
    way; main-band blocks keep the arrangement's mirror; without halves nothing changes."""
    from types import SimpleNamespace
    from probe.m3.place import Leaf, PState, _halves_mirror
    by = {d: SimpleNamespace(pins={"d": f"n_{d}", "g": "g", "s": "vss"}) for d in ("a", "b", "c", "e")}
    by["c"].pins["g"] = "n_a"                              # the band block shares a net with the host
    ctx = SimpleNamespace(groups=[[("a", "b"), ("c", "e")]], by=by, rm=SimpleNamespace(rails={"vss"}),
                          _r7_halves={"a": 0, "b": 1, "c": 0, "e": 1})
    arr = SimpleNamespace(order=(0,), top=(1,), bottom=(), mirror=frozenset())
    host = Leaf({"a": 0, "b": 0}, {"a": 0, "b": 1}, 2, "OPTIMAL")         # half 0 left
    band = Leaf({"c": 0, "e": 0}, {"c": 1, "e": 0}, 2, "OPTIMAL")         # half 0 right: reflected
    st = PState(arr, {0: host, 1: band}, None, 0)
    assert _halves_mirror(ctx, st) == {1}
    st2 = PState(SimpleNamespace(order=(0,), top=(1,), bottom=(), mirror=frozenset({0})), {0: host, 1: band}, None, 0)
    assert _halves_mirror(ctx, st2) == {0}                 # host mirrored: the band block now agrees with it
    ctx._r7_halves = {}
    assert _halves_mirror(ctx, st) == set()


def test_conv_wanted_only_with_something_to_do():
    """The conventions' proposal path is taken only when a flag has material in the circuit."""
    from types import SimpleNamespace
    from probe.m3.designer_search import _conv_wanted
    off = SimpleNamespace(label_free=False, keep_halves=False, bridge_axis=False)
    on = SimpleNamespace(label_free=True, keep_halves=True, bridge_axis=True)
    bare = SimpleNamespace()
    assert not _conv_wanted(off, SimpleNamespace(_r7_halves={"a": 0}, _r7_bridges=[(0, "m")]), {"labels": {"clk"}})
    assert not _conv_wanted(on, bare, {"labels": frozenset()})
    assert _conv_wanted(on, bare, {"labels": frozenset({"clk"})})
    assert _conv_wanted(on, SimpleNamespace(_r7_halves={"a": 0, "b": 1}), {"labels": frozenset()})
    assert _conv_wanted(on, SimpleNamespace(_r7_bridges=[(0, "m10")]), {"labels": frozenset()})


def test_free_ok():
    """Rule A's acceptance of a label-free proposal: verified on the pitch ladder with its free labels placed."""
    from types import SimpleNamespace
    from probe.m3.designer_search import _free_ok
    ok = SimpleNamespace(m={"verified": True, "rung": 1, "label_rollbacks": []})
    assert _free_ok(ok, {"clk"})
    assert not _free_ok(SimpleNamespace(m={"verified": True, "rung": 0, "label_rollbacks": ["clk"]}), {"clk"})
    assert not _free_ok(SimpleNamespace(m={"verified": True, "rung": 4, "label_rollbacks": []}), {"clk"})
    assert not _free_ok(SimpleNamespace(m={"verified": False, "rung": 0, "label_rollbacks": []}), {"clk"})


@need
def test_axis_bridges():
    """Rule E: the equaliser switch M10 (net020 / net021, the input-pair drains) and the tank inductors (outm / outp)
    bridge the halves; a 5T OTA has none; the context's tails are not changed; only the leaves of an intent proposal
    (conv) pull a bridge onto the axis."""
    from n2s.mirror_pairs import axis_bridges
    from probe.m3.place import leaf_spec
    for name, want in (("cdb_lfa_comparator_clocked", [(0, "M10")]), ("cdb_lfa_comparator_clocked_alt", [(0, "M10")]),
                       ("cdb_rf_bandpass_filter", [(0, "xl4")]), ("cdb_rf_oscillator", [(0, "xi11/xl0")]),
                       ("cdb_lfa_five_transistor_ota", []), ("ex_high_speed_comparator", [])):
        ctx, _ = _r5(name)
        before = {k: list(v) for k, v in (ctx.selfs or {}).items()}
        got = axis_bridges(ctx)
        assert got == want, name
        assert {k: list(v) for k, v in (ctx.selfs or {}).items()} == before
        if got:
            ctx._r7_bridges = got
            cfg = replace(ctx.cfg, bridge_axis=True)
            mem = [d.name for d in ctx.c.devices]
            plain = leaf_spec(ctx, mem, ctx.pairs0, 0, cfg=cfg)
            conv = leaf_spec(ctx, mem, ctx.pairs0, 0, cfg=cfg, conv=True)
            assert got[0][1] not in {d for _, d in plain.selfs} and got[0][1] in {d for _, d in conv.selfs}
            assert plain == leaf_spec(ctx, mem, ctx.pairs0, 0, cfg=ctx.cfg)


def test_axis_bridges_ambiguous_map_ignored():
    """A net that two pairs map to different images is never used for a bridge."""
    from types import SimpleNamespace
    from n2s.mirror_pairs import axis_bridges
    from n2s.netlist import parse_top
    c = parse_top(".subckt t a b c g vdd gnd\nm1 a x gnd gnd nmos\nm2 b y gnd gnd nmos\nm3 a y gnd gnd nmos\n"
                  "m4 c x gnd gnd nmos\nm5 a g b gnd nmos\nm6 x g y gnd nmos\n.ends t\n", "t", profile="r3",
                  title=False)
    rm = SimpleNamespace(supply=frozenset({"vdd"}), ground=frozenset({"gnd"}))
    pairs0 = SimpleNamespace(hard=frozenset({("m1", "m2"), ("m3", "m4")}), soft=frozenset())
    ctx = SimpleNamespace(c=c, rm=rm, pairs0=pairs0, groups=[[("m1", "m2"), ("m3", "m4")]], selfs={})
    # m1/m2 map a<->b, x<->y; m3/m4 map a<->c (a ambiguous), y<->x: only m6 (x / y) bridges
    assert axis_bridges(ctx) == [(0, "m6")]
