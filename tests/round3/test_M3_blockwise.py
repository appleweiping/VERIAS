"""WP-M3 probe engine: block-wise placement (METHOD_V3 §2.3, §2.8, §3.1 M2-M7; §7.2 test_M3_blockwise.py).
Targets `probe.m3.place`; the production port (WP-P) retargets these tests to `n2s.place`."""
from __future__ import annotations

from dataclasses import replace

import pytest

pytest.importorskip("ortools")

from probe.m3 import hierarchy as H  # noqa: E402
from probe.m3 import place as PL  # noqa: E402
from probe.m3.config import ProbeConfig  # noqa: E402
from probe.m3.testing import FIX, ctx_of  # noqa: E402

CFG = ProbeConfig()


@pytest.fixture(scope="module")
def ctxs():
    return {k: ctx_of(k) for k in FIX}


def test_leaf_cache_reuse_is_exact(ctxs):
    ctx = ctxs["fx_multi"]
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    st = PL.make_state(ctx, a, ctx.pairs0, 0, ctx.cache, CFG)
    n0 = ctx.cache.n_solves
    # order / band / mirror changes re-use the leaves: 0 new CP-SAT solves
    variants = [replace(a, order=tuple(reversed(a.order))), replace(a, mirror=frozenset(a.order[:1]))]
    if len(a.order) > 1:
        variants.append(replace(a, order=a.order[1:], top=(a.order[0],)))
    for v in variants:
        st2 = PL.make_state(ctx, v, ctx.pairs0, 0, ctx.cache, CFG)
        PL.placement(ctx, st2, CFG)
    assert ctx.cache.n_solves == n0
    # same key -> identical leaf (the cached object); a fresh solve of the same spec gives the same leaf
    specs = PL.block_leaf_specs(ctx, a, ctx.pairs0, 0, CFG)
    for b, s in specs.items():
        assert ctx.cache.get(s) is st.leaves[b]
        fresh = PL.solve_leaf(ctx, s)
        assert (fresh.row, fresh.col, fresh.w) == (st.leaves[b].row, st.leaves[b].col, st.leaves[b].w)


def test_compose_aligns_rail_rows_across_blocks(ctxs):
    """flow_level rows: supply-connected devices on the top row and ground-connected devices on the bottom row of
    the main band in every block (where the leaf model could place them there)."""
    from n2s.netlist import is_ground, is_supply
    for name in ("fx_multi", "fx_twostage", "fx_srcbias"):
        ctx = ctxs[name]
        a = replace(H.undecorated(ctx.z.ZS))          # every block in the main band
        st = PL.make_state(ctx, a, ctx.pairs0, 0, ctx.cache, CFG)
        pl, geom, bo = PL.compose(ctx, st, "flow_level")
        with ctx.rails_ctx():
            sup = [d for d, inf in ctx.infos.items() if inf.vertical and inf.upper is not None and is_supply(inf.upper)
                   and d in bo and isinstance(bo[d], int)]
            gnd = [d for d, inf in ctx.infos.items() if inf.vertical and inf.lower is not None and is_ground(inf.lower)
                   and not is_supply(inf.upper or "") and d in bo and isinstance(bo[d], int)]
        top = min(pl.row.values())
        bot = max(pl.row[d] for d in pl.row if isinstance(bo.get(d), int))
        # the global-row leaf model pulls supply devices to row 0 and ground devices to the last row: across blocks
        # the supply-connected devices share one row and the ground-connected ones share one row
        assert len({pl.row[d] for d in sup}) <= max(1, len({bo[d] for d in sup})) or not sup
        if sup:
            assert min(pl.row[d] for d in sup) == top
        if gnd:
            assert max(pl.row[d] for d in gnd) == bot
        # local rows (M3 ablation) re-compose the same leaves without CP-SAT
        n0 = ctx.cache.n_solves
        PL.compose(ctx, st, "local")
        assert ctx.cache.n_solves == n0


def test_bands_mirror_and_satellite_side(ctxs):
    ctx = ctxs["fx_multi"]
    a = H.undecorated(ctx.z.ZS)
    if len(a.order) < 3:
        pytest.skip("fixture needs >= 3 blocks")
    b_top, b_bot = a.order[0], a.order[-1]
    arr = replace(a, order=a.order[1:-1], top=(b_top,), bottom=(b_bot,), mirror=frozenset({a.order[1]}))
    st = PL.make_state(ctx, arr, ctx.pairs0, 0, ctx.cache, CFG)
    pl, geom, bo = PL.compose(ctx, st, "flow_level")
    main_rows = [pl.row[d] for d, b in bo.items() if b in arr.order]
    assert all(pl.row[d] < min(main_rows) for d, b in bo.items() if b == b_top)
    assert all(pl.row[d] > max(main_rows) for d, b in bo.items() if b == b_bot)
    # block mirror reflects the leaf in its slot
    m = a.order[1]
    lf = st.leaves[m]
    x0, x1 = geom[m]
    for d, c in lf.col.items():
        assert pl.col[d] == x0 + (lf.w - 1 - c)
    # satellite side: the satellite's devices lie on the declared side of the host's devices
    d = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    st2 = PL.make_state(ctx, d, ctx.pairs0, 0, ctx.cache, CFG)
    pl2, g2, bo2 = PL.compose(ctx, st2, "flow_level")
    for sb, hst, side in d.satellites:
        sdev = ctx.h.devices_of(d.partition[sb])
        hdev = ctx.h.devices_of(d.partition[hst])
        flip = hst in d.mirror
        sx = [pl2.col[x] for x in sdev]
        hx = [pl2.col[x] for x in hdev]
        left = (side == "L") != flip
        if left:
            assert max(sx) < min(hx) or sum(sx) / len(sx) < sum(hx) / len(hx)
        else:
            assert min(sx) > max(hx) or sum(sx) / len(sx) > sum(hx) / len(hx)


def _hard_ok(ctx, st, pl):
    for a, b in st.pairs.hard:
        if a in pl.row and b in pl.row:
            assert pl.row[a] == pl.row[b]
    # one axis per (group, leaf)
    for leaf_key, lf in st.leaves.items():
        for grp in ctx.groups:
            hp = [tuple(sorted(p)) for p in grp if tuple(sorted(p)) in st.pairs.hard
                  and p[0] in lf.col and p[1] in lf.col]
            if hp:
                assert len({lf.col[x] + lf.col[y] for x, y in hp}) == 1


def test_moves_preserve_symmetry_and_never_call_cpsat(ctxs):
    ctx = ctxs["fx_multi"]
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    st = PL.make_state(ctx, a, ctx.pairs0, 0, ctx.cache, CFG)
    pl, geom, bo = PL.placement(ctx, st, CFG)
    n0 = ctx.cache.n_solves
    dscore = {d: 1 for d in ctx.by}
    moves = PL.device_moves(ctx, st, pl, bo, dscore) + PL.block_moves(ctx, st, {})
    assert moves
    kinds = set()
    for _, mv in moves:
        kinds.add(mv[0])
        st2 = PL.apply_move(ctx, st, mv)
        assert st2.pairs is st.pairs                       # inherits the parent's pair set
        pl2, _, _ = PL.placement(ctx, st2, CFG)
        _hard_ok(ctx, st2, pl2)
        for p in st2.pairs.hard:                          # hard pairs stay mirrored (opposite gate sides)
            if ctx.by[p[0]].kind in ("nmos", "pmos", "npn", "pnp"):
                assert pl2.flipH[p[0]] != pl2.flipH[p[1]]
    assert ctx.cache.n_solves == n0
    assert {"bswap", "bmirror", "flip"} <= kinds


def test_block_local_symmetry_hard_soft_split(ctxs):
    from probe.m3.roles import HARD_MARGIN
    for ctx in ctxs.values():
        seeds = ctx.rm.res["seeds"]
        for k in seeds.values():
            p = tuple(sorted(k.key))
            if p in ctx.pc.hard:
                assert k.status == "accepted" and k.kind in ("diff", "cc") and k.margin >= HARD_MARGIN
        for p in ctx.pc.soft:
            assert p not in ctx.pc.hard
        # hard pairs hold in every leaf of every block-wise state; the lemma witness is feasible
        a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
        st = PL.make_state(ctx, a, ctx.pairs0, 0, ctx.cache, CFG)
        pl, _, _ = PL.placement(ctx, st, CFG)
        _hard_ok(ctx, st, pl)
        for spec in PL.block_leaf_specs(ctx, a, ctx.pairs0, 0, CFG).values():
            row, col = PL.witness(spec)
            for x, y in spec.hard:
                assert row[x] == row[y] and col[x] != col[y]
            assert len({col[x] + col[y] for x, y in spec.hard}) <= 1
            assert len(set(col.values())) == len(spec.members)


def test_lemma_budget_exhaustion_returns_constructive_witness(ctxs):
    ctx = ctxs["fx_multi"]
    spec = PL.leaf_spec(ctx, [d.name for d in ctx.c.devices], ctx.pairs0, 0, budget=1e-6)
    lf = PL.solve_leaf(ctx, spec)
    assert lf.status in ("CONSTRUCTIVE", "FEASIBLE", "OPTIMAL")
    for x, y in spec.hard:
        assert lf.row[x] == lf.row[y]
    for grp in spec.groups:
        hp = [p for p in grp if p in spec.hard]
        if hp:
            assert len({lf.col[x] + lf.col[y] for x, y in hp}) == 1


def test_flat_placement_is_one_leaf(ctxs):
    ctx = ctxs["fx_twostage"]
    st = PL.make_flat_state(ctx, ctx.pairs0, 0, ctx.cache, CFG)
    pl, geom, bo = PL.placement(ctx, st, CFG)
    assert set(pl.row) == {d.name for d in ctx.c.devices}
    _hard_ok(ctx, st, pl)
