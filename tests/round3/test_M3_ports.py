"""WP-M3: the five ports of METHOD_V3 §6.1 (due 10-17, F5): canonical_order, rule L1, the I6 lemma with slack
domains, the gate-side heuristic, flow-level rows. Targets the probe engine; production retargets to n2s."""
from __future__ import annotations

import random

import pytest

pytest.importorskip("ortools")

from probe.m3 import canon as CN  # noqa: E402
from probe.m3 import drawing as DR  # noqa: E402
from probe.m3 import hierarchy as H  # noqa: E402
from probe.m3 import place as PL  # noqa: E402
from probe.m3.config import ProbeConfig  # noqa: E402
from probe.m3.testing import circuit, ctx_of  # noqa: E402

CFG = ProbeConfig()


def _shuffled(name, seed):
    from n2s.netlist import Circuit
    c = circuit(name)
    devs = list(c.devices)
    random.Random(seed).shuffle(devs)
    return Circuit(name=c.name, devices=devs)


# ------------------------------------------------------------------------------------------- PORT 1 canonical_order
def test_port1_canonical_order_is_line_order_free():
    for name in ("fx_twostage", "fx_multi"):
        orders = {tuple(CN.canonical_order(_shuffled(name, s), {"vdd"}, {"0"})) for s in range(5)}
        assert len(orders) == 1
        c = circuit(name)
        order = CN.canonical_order(c, {"vdd"}, {"0"})
        col = CN.wl_colours(c, {"vdd"}, {"0"})
        keys = [col[("d", d)] for d in order]
        assert keys == sorted(keys)                         # WL colour first; the name only breaks ties


def test_port1_drawing_does_not_depend_on_device_line_order():
    from probe.m3.context import build_ctx
    from probe.m3.search import Evaluator, run_method
    rows = []
    for s in (11, 12):
        ctx = build_ctx({"id": "fx_twostage", "circuit": _shuffled("fx_twostage", s)}, CFG, craw=False)
        rows.append(run_method(ctx, "anchor_v3_twinE", CFG, Evaluator()))
    for k in ("draw_hash", "pl_hash", "J", "B", "labels", "arr_key"):
        assert rows[0][k] == rows[1][k], k


# ------------------------------------------------------------------------------------------- PORT 2 rule L1
def test_port2_rule_L1_labels_are_routing_only(monkeypatch):
    import n2s.place as P

    def boom(*a, **k):
        raise AssertionError("islands / name-based auto-bridges are removed (rule L1)")
    monkeypatch.setattr(P, "island_split", boom)
    monkeypatch.setattr(P, "place", boom)
    from probe.m3.search import Evaluator
    ctx = ctx_of("fx_multi")
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    st = PL.make_state(ctx, a, ctx.pairs0, 0, ctx.cache, CFG)
    ev = Evaluator()
    e0 = ev(ctx, st, (), CFG)
    n = ctx.eligible[0]
    e1 = ev(ctx, st, (n,), CFG)
    assert e0.ph == e1.ph                                  # same placement whatever the label set
    assert e0.pl.auto_labels == set() and e1.pl.auto_labels == set()
    assert e1.m["label_nets"] == [n] and e0.m["label_nets"] == []


# ------------------------------------------------------------------------------------------- PORT 3 lemma
def test_port3_lemma_witness_retry_and_constructive_return():
    ctx = ctx_of("fx_multi")
    spec = PL.leaf_spec(ctx, [d.name for d in ctx.c.devices], ctx.pairs0, 0)
    row, col = PL.witness(spec)
    assert len(set(col.values())) == len(spec.members) and set(row.values()) == {0}
    n = len(spec.members)
    for j, (a, b) in enumerate(spec.hard):
        assert (col[a], col[b]) == (j, n - 1 - j)
    lf = PL.solve_leaf(ctx, PL.leaf_spec(ctx, [d.name for d in ctx.c.devices], ctx.pairs0, 0, budget=1e-9))
    assert lf.status in ("CONSTRUCTIVE", "FEASIBLE", "OPTIMAL") and lf.n_solves >= 1
    if lf.status == "CONSTRUCTIVE":
        assert lf.budget_exhausted and lf.n_solves == 2


def test_port3_symmetry_preserving_compaction():
    spec = PL.LeafSpec(members=("a", "b", "c", "d", "e"), hard=(("a", "b"),), groups=((("a", "b"),),))
    # a at 0, b at 6 (axis 6); empty columns 1..5 except c at 2: column 4 is c's mirror -> 2 kept iff 4 kept
    col = {"a": 0, "b": 6, "c": 2, "d": 7, "e": 9}
    row = {k: 0 for k in col}
    out = PL._compact(row, col, spec)
    # 1 and its mirror 5 removed together; the centre column 3 (self-mirror) removed; column 4 (mirror of c) kept;
    # column 8 (outside every span) removed
    assert out == {"a": 0, "c": 1, "b": 3, "d": 4, "e": 5}
    assert sorted(out, key=out.get) == sorted(col, key=col.get)


def test_port3_no_infeasible_under_the_lemma():
    for name in ("fx_twostage", "fx_multi", "fx_ota5", "fx_srcbias"):
        ctx = ctx_of(name)
        for a in [ctx.z.ZS, ctx.z.ZLO, ctx.z.ZLM, ctx.z.ZL]:
            d = H.decorate(a, ctx, ctx.side_fn)
            st = PL.make_state(ctx, d, ctx.pairs0, 0, ctx.cache, CFG)
            assert all(lf.status in ("OPTIMAL", "FEASIBLE", "CONSTRUCTIVE") for lf in st.leaves.values())


# ------------------------------------------------------------------------------------------- PORT 4 gate-side heuristic
def test_port4_gate_side_heuristic_is_round2_choose_orientations():
    import copy

    import n2s.place as P
    ctx = ctx_of("fx_multi")
    st = PL.make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, 0, ctx.cache, CFG)
    pl, _, _ = PL.compose(ctx, st, "flow_level")
    ref = copy.deepcopy(pl)
    P._choose_orientations(ctx.c, ref, ctx.st, [[p] for p in ctx.pairs0.all_pairs()])
    PL.orient(ctx, pl, st, "heuristic")
    assert pl.flipH == ref.flipH
    pl2, _, _ = PL.compose(ctx, st, "flow_level")
    PL.orient(ctx, pl2, st, "none")
    assert not any(pl2.flipH.values())


# ------------------------------------------------------------------------------------------- PORT 5 flow-level rows
def test_port5_flow_level_rows_keep_global_levels_local_rows_compact_per_leaf():
    ctx = ctx_of("fx_multi")
    a = H.undecorated(ctx.z.ZS)
    st = PL.make_state(ctx, a, ctx.pairs0, 0, ctx.cache, CFG)
    plF, _, boF = PL.compose(ctx, st, "flow_level")
    plL, _, boL = PL.compose(ctx, st, "local")
    glob = {}
    for b, lf in st.leaves.items():
        glob.update(lf.row)
    # flow-level: the composed rows are the leaves' global levels with empty rows removed (order preserved)
    used = sorted(set(glob[d] for d in plF.row if d in glob))
    rk = {v: i for i, v in enumerate(used)}
    assert all(plF.row[d] == rk[glob[d]] for d in plF.row if d in glob)
    # local: every leaf starts at row 0 (top-aligned) and keeps its relative order
    for b, lf in st.leaves.items():
        rows = [plL.row[d] for d in lf.row]
        assert min(rows) == min(plL.row.values())
        assert sorted(lf.row, key=lambda d: (lf.row[d], d)) == sorted(lf.row, key=lambda d: (plL.row[d], d))
    assert ProbeConfig().align_rows == "flow_level"
