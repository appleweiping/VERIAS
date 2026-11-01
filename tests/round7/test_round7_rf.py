"""Round 7, work package rf (refine-logs/round7/diag_rf.json): one stage one row (R2, flag stagerow), commutating
quads as nested symmetry (R4, flag quad), supply-to-node passive chains (R5, flag chains), cross-half gate nets by
labels (R6, flag splitlabels), gate networks with their stage and inert devices apart (R7, flag gatenet).
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "cdb_rf_mixer.sp").exists(), reason="ALIGN pair inputs not built")

GILBERT = """.subckt gil ifm ifp lop lom rfp rfm vb vdd vss
m1 ifm lop t1 vss nmos w=2u l=60n
m2 ifp lom t1 vss nmos w=2u l=60n
m3 ifm lom t2 vss nmos w=2u l=60n
m4 ifp lop t2 vss nmos w=2u l=60n
m5 t1 rfp vss vss nmos w=4u l=60n
m6 t2 rfm vss vss nmos w=4u l=60n
r1 vdd ifm 1k
r2 vdd ifp 1k
.ends gil
"""


def _parse(text, name="t"):
    from n2s.netlist import parse_top
    return parse_top(text, name, profile="r3", title=False)


def _ctx(name, **item_flags):
    from run_align_deepseek import load_item
    from probe.m3.config import ProbeConfig
    from probe.m3.context import build_ctx
    item = load_item(INPUTS / f"{name}.sp")
    item.update(item_flags)
    return build_ctx(item, ProbeConfig(seed_block=0, gate="verified", production=True, llm_pairs="on"))


def _ctx_r5(name, **item_flags):
    """The context as the runner builds it for a 'rules+r5+...+pairsizes+loadmirror' arm."""
    from n2s.intent import rule_intent, topology_supplies
    from n2s.mirror_pairs import add_to_context, unify_axis_groups
    from run_align_deepseek import load_item
    from probe.m3.config import ProbeConfig
    from probe.m3.context import build_ctx
    item = load_item(INPUTS / f"{name}.sp")
    item["declared_supply"] = topology_supplies(item["circuit"])
    item.update(item_flags)
    ctx = build_ctx(item, ProbeConfig(seed_block=0, gate="verified", production=True, llm_pairs="on"))
    ctx._r5_roles = rule_intent(ctx, "r5").port_roles
    ctx._r7_pairs, ctx._r7_loadmirror = True, True
    add_to_context(ctx)
    it = rule_intent(ctx, "r5")
    unify_axis_groups(ctx, it.axis_groups)
    return ctx, it


# ------------------------------------------------------------------------------------------------ R4 quads
def test_quads_gilbert_and_parallel():
    from n2s.mirror_pairs import quads
    c = _parse(GILBERT, "gil")
    q = quads(c, {"vdd", "vss"})
    assert len(q) == 1
    (p1, p2), = q
    assert {frozenset(p1), frozenset(p2)} == {frozenset(("m1", "m2")), frozenset(("m3", "m4"))}
    # parallel pairs (same-gate devices on the same drain) are not a commutating quad
    par = GILBERT.replace("m3 ifm lom t2", "m3 ifp lom t2").replace("m4 ifp lop t2", "m4 ifm lop t2")
    assert quads(_parse(par, "gil"), {"vdd", "vss"}) == []


@need
def test_quads_fire_on_the_mixer_only():
    from n2s.mirror_pairs import quads
    for name in ("cdb_rf_mixer", "cdb_lfa_comparator_not_clocked", "ex_double_tail_sense_amplifier",
                 "cdb_wl_variable_gain_amplifier_4_level"):
        ctx = _ctx(name)
        got = quads(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground))
        assert bool(got) == (name == "cdb_rf_mixer"), name


@need
def test_nest_quads_mixer():
    from n2s.mirror_pairs import nest_quads
    ctx, it = _ctx_r5("cdb_rf_mixer")
    done = nest_quads(ctx, it)
    assert len(done) == 1
    norm = lambda p: tuple(sorted(p))   # noqa: E731
    g0 = {norm(p) for p in ctx.groups[0]}
    assert {("xm13", "xm7"), ("xm11", "xm12"), ("xm34", "xm35"), ("xm23", "xm24"), ("xi17", "xi33")} <= g0
    assert [norm(p) for p in ctx.groups[1]] == [("xm11", "xm7")] and [norm(p) for p in ctx.groups[2]] == [("xm12", "xm13")]
    assert ctx.selfs == {1: ["xm34"], 2: ["xm35"]}
    assert ctx._r7_quads == ((("xm11", "xm7"), ("xm12", "xm13"), 0),)
    assert ("xm13", "xm7") in ctx.pairs0.soft and ["xm13", "xm7"] in it.pairs and it.quads


@need
def test_quad_leaf_side_by_side():
    """The quad leaf: the two local pairs in one row, side by side (not interleaved), each tail on its local axis."""
    from dataclasses import replace
    from n2s.mirror_pairs import nest_quads
    from probe.m3.place import leaf_spec, solve_leaf
    ctx, it = _ctx_r5("cdb_rf_mixer")
    nest_quads(ctx, it)
    cfg = replace(ctx.cfg, quad=True, stage_row=True)
    devs = ctx.h.devices_of((ctx.h.stage_of["xm7"],))
    lf = solve_leaf(ctx, leaf_spec(ctx, devs, ctx.pairs0, 0, "free", cfg=cfg))
    q = ["xm7", "xm11", "xm12", "xm13"]
    assert len({lf.row[d] for d in q}) == 1
    xs = sorted(q, key=lambda d: lf.col[d])
    assert {xs[0], xs[1]} in ({"xm7", "xm11"}, {"xm12", "xm13"})
    assert 2 * lf.col["xm34"] == lf.col["xm7"] + lf.col["xm11"]
    assert 2 * lf.col["xm35"] == lf.col["xm12"] + lf.col["xm13"]


def test_objective_nested_quad_axes():
    from n2s.designer_fidelity import Layout
    from n2s.designer_objective import designer_cost_layout
    from n2s.intent import Intent
    devs = ["a1", "b1", "a2", "b2", "l1", "l2"]
    groups = [{"id": "S1", "name": "core", "devices": devs}]
    # local pairs (a1,b1) about x=-150 and (a2,b2) about x=150; main pairs (a1,b2), (b1,a2), (l1,l2) about x=0
    lay = Layout(centers={"a1": (-200, 0), "b1": (-100, 0), "a2": (100, 0), "b2": (200, 0), "l1": (-150, -100),
                          "l2": (150, -100)})
    pairs = [["a1", "b1"], ["a2", "b2"], ["a1", "b2"], ["a2", "b1"], ["l1", "l2"]]
    base = dict(groups=groups, pairs=pairs, axis_groups=[["S1"]], axis_per_pair=True)
    assert designer_cost_layout(lay, Intent(**base), {})["axis_excess"] == 2
    t = designer_cost_layout(lay, Intent(quads=[[["a1", "b1"], ["a2", "b2"]]], **base), {})
    assert t["axis_excess"] == 0 and t["details"]["nested_quads"] == [0]


# ------------------------------------------------------------------------------------------------ R2 stage rows
@need
def test_stage_row_ties():
    from probe.m3.place import stage_row_ties
    ctx, _ = _ctx_r5("cdb_rf_oscillator")
    ties = stage_row_ties(ctx, ctx.pairs0.all_pairs())
    assert {d for t in ties for d in t} == {"xi11/xm0", "xi12/xm0", "xi12/xm3"}
    ctx, _ = _ctx_r5("cdb_lfa_five_transistor_ota")
    assert stage_row_ties(ctx, ctx.pairs0.all_pairs()) == ()


@need
def test_stage_row_leaf_oscillator():
    from dataclasses import replace
    from probe.m3.place import leaf_spec, solve_leaf
    ctx, _ = _ctx_r5("cdb_rf_oscillator")
    cfg = replace(ctx.cfg, stage_row=True)
    devs = ctx.h.devices_of((ctx.h.stage_of["xi11/xm0"],))
    spec = leaf_spec(ctx, devs, ctx.pairs0, 0, "free", cfg=cfg)
    assert spec.rowties
    lf = solve_leaf(ctx, spec)
    tr = ["xi11/xm0", "xi11/xm1", "xi12/xm0", "xi13/xm0", "xi12/xm3", "xi13/xm3"]
    assert len({lf.row[d] for d in tr}) == 1
    assert lf.row["xi12/xr4"] > lf.row["xi12/xm0"]          # the degeneration resistor below its transistor
    off = leaf_spec(ctx, devs, ctx.pairs0, 0, "free", cfg=ctx.cfg)
    assert off.rowties == () and off.key(ctx.cid) != spec.key(ctx.cid)


@need
def test_stage_row_lazy_where_already_one_row():
    """A leaf whose rows already satisfy the ties is the leaf without them (the rule changes nothing there)."""
    from dataclasses import replace
    from probe.m3.place import leaf_spec, solve_leaf
    ctx, _ = _ctx_r5("cdb_rf_bandpass_filter")
    devs = ctx.h.devices_of((ctx.h.stage_of["xm2"],))
    on = leaf_spec(ctx, devs, ctx.pairs0, 0, "free", cfg=replace(ctx.cfg, stage_row=True))
    off = leaf_spec(ctx, devs, ctx.pairs0, 0, "free", cfg=ctx.cfg)
    assert on.rowties
    a, b = solve_leaf(ctx, on), solve_leaf(ctx, off)
    assert a.row == b.row and a.col == b.col


# ------------------------------------------------------------------------------------------------ R6 split labels
@need
def test_cross_half_gate_nets():
    from n2s.intent import cross_half_gate_nets
    assert cross_half_gate_nets(_ctx_r5("cdb_rf_mixer")[0]) == ["oscm", "oscp"]
    assert cross_half_gate_nets(_ctx_r5("cdb_rf_oscillator")[0]) == ["xi12/net3", "xi13/net3"]
    for name in ("ex_double_tail_sense_amplifier", "cdb_rf_bandpass_filter", "cdb_lfa_comparator_clocked"):
        assert cross_half_gate_nets(_ctx_r5(name)[0]) == [], name


@need
def test_split_labels_before_quad_nesting():
    """The runner computes the split labels before nesting quads: the nesting makes the outer (and inner) same-gate
    switches main-axis partners, after which the LO nets no longer qualify."""
    from n2s.intent import cross_half_gate_nets
    from n2s.mirror_pairs import nest_quads
    ctx, it = _ctx_r5("cdb_rf_mixer")
    assert cross_half_gate_nets(ctx) == ["oscm", "oscp"]
    nest_quads(ctx, it)
    assert cross_half_gate_nets(ctx) == []


# ------------------------------------------------------------------------------------------------ R5 chains
def test_passive_chains_and_refusal():
    from n2s.mirror_pairs import chain_edges, chain_refuse, passive_chains
    c = _parse(""".subckt t outp outn vdd vss
r1 vdd n1 1k
r2 n1 n2 1k
r3 n2 outp 1k
r4 vdd n3 1k
r5 n3 outn 1k
r6 outp vss 1k
.ends t
""")
    ch = passive_chains(c, {"vdd", "vss"})
    got = {tuple(x["members"]): x["nodes"] for x in ch}
    assert got == {("r1", "r2", "r3"): ["vdd", "n1", "n2", "outp"], ("r4", "r5"): ["vdd", "n3", "outn"]}
    assert ("n2", "outp") in chain_edges(ch)
    by = {d.name: d for d in c.devices}
    refuse = chain_refuse(ch, c)
    assert refuse(by["r3"], by["r5"]) and refuse(by["r6"], by["r5"]) and not refuse(by["r1"], by["r1"])


@need
def test_chains_lna_context():
    from n2s.mirror_pairs import detect
    off = _ctx("cdb_rf_lna")
    on = _ctx("cdb_rf_lna", passive_chains=True)
    assert not off.infos["xr35"].vertical and on.infos["xr35"].vertical
    assert on.infos["xr39"].upper == "vdd" and on.infos["xr32"].lower == "outp"
    assert on.R > off.R
    assert not hasattr(off, "_r7_chains")
    ctx, _ = _ctx_r5("cdb_rf_lna", passive_chains=True)
    pairs = {tuple(sorted(p)) for p in ctx.pairs0.all_pairs()}
    assert ("xr32", "xr41") not in pairs and ("xr33", "xr40") not in pairs
    base, _ = _ctx_r5("cdb_rf_lna")
    assert ("xr32", "xr41") in {tuple(sorted(p)) for p in base.pairs0.all_pairs()}
    rails = set(base.rm.supply) | set(base.rm.ground)
    assert detect(base.c, rails)["pairs"] == detect(base.c, rails, refuse=None, seed=None)["pairs"]


# ------------------------------------------------------------------------------------------------ R7 gate networks
@need
def test_gate_networks_and_inert_mixer():
    from probe.m3.hierarchy import gate_network_owners, inert_devices
    ctx = _ctx("cdb_rf_mixer")
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    own = gate_network_owners(ctx.c, rails, ctx.h.stage_of)
    assert set(own) == {"xc7", "xi29"} and len(set(own.values())) == 1
    assert own["xc7"] == ctx.h.stage_of["xm34"]
    assert set(inert_devices(ctx.c, rails)) == {"xm43", "xm29"} | {f"xr1<{k}>" for k in range(1, 5)} | \
        {f"xr5<{k}>" for k in range(1, 5)}
    on = _ctx("cdb_rf_mixer", gate_nets=True)
    assert on.h.stage_of["xc7"] == on.h.stage_of["xm34"] == on.h.stage_of["xi29"]
    aux = [s for s in on.h.stage_ids if on.h.units[s].role == "aux"]
    assert len(aux) == 1 and set(on.h.units[aux[0]].devices) == set(inert_devices(ctx.c, rails))
    # the auxiliary block is a bottom-band block of every intent arrangement and of the decorated ZS arrangement
    import probe.m3.hierarchy as H
    from probe.m3.designer_search import compile_intent
    ctx5, it5 = _ctx_r5("cdb_rf_mixer", gate_nets=True)
    aux5 = {s for s in ctx5.h.stage_ids if ctx5.h.units[s].role == "aux"}
    arrs = compile_intent(ctx5, it5)["arrangements"] + [H.decorate(ctx5.z.ZS, ctx5, ctx5.side_fn)]
    for a in arrs:
        where = [b for b in range(len(a.partition)) if set(a.partition[b]) & aux5]
        assert where and all(b in a.bottom for b in where), a.source
    assert not any(s in aux5 for rel in it5.relations for s in (rel[0], rel[2]))     # no relation to the core
    for name in ("cdb_pm_charge_pump", "cdb_lfa_fully_differential_telescopic_ota", "prim_dummy", "prim_decap"):
        c2 = _ctx(name)
        r2 = set(c2.rm.supply) | set(c2.rm.ground)
        assert gate_network_owners(c2.c, r2, c2.h.stage_of) == {} and inert_devices(c2.c, r2) == [], name


# ------------------------------------------------------------------------------------------------ flags off
@need
def test_flags_off_unchanged():
    """Without the rf flags nothing changes: no quads / chains on the context, no row ties, hierarchy as before."""
    from probe.m3.place import leaf_spec
    ctx, _ = _ctx_r5("cdb_rf_mixer")
    assert not hasattr(ctx, "_r7_quads") and not hasattr(ctx, "_r7_chains")
    assert not any(ctx.h.units[s].role == "aux" for s in ctx.h.stage_ids)
    devs = ctx.h.devices_of((ctx.h.stage_of["xm7"],))
    spec = leaf_spec(ctx, devs, ctx.pairs0, 0, "free", cfg=ctx.cfg)
    assert spec.rowties == () and spec.quads == ()
