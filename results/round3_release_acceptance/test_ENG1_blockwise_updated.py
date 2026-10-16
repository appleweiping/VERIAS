"""ENG1 (WP-P): block-wise placement of METHOD_V3 (§2.3 Pool.add, §2.8 composition; the WP-P rows of the METHOD_V3
§7.2 test list, test_M3_blockwise.py, written here under the ENG1 prefix).

Run: PYTHONPATH=src python -m pytest -q tests/round3/test_ENG1_blockwise.py
"""
from __future__ import annotations

import sys
from pathlib import Path

_root = Path(__file__).resolve().parents[2]
if (_root / "src" / "n2s").exists():
    sys.path.insert(0, str(_root / "src"))

import n2s.place as P  # noqa: E402
from n2s import hierarchy as H  # noqa: E402
from n2s.config import profile  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

R3 = profile("r3")

BIAS_AMP = """* bias generator + two-stage amplifier
I1 n10 0 10u
M8 n10 n10 vdd vdd pmos
M9 vbn n10 vdd vdd pmos
M10 vbn vbn 0 0 nmos
M1 n1 vinp tail 0 nmos
M2 n2 vinn tail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 tail vbn 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbn 0 0 nmos
Cc n2 vout 1p
.end"""

TRI = """* three MOS sharing a tail + clean second stage
M1 o1 va t 0 nmos
M2 o2 vb t 0 nmos
M3 o3 vc t 0 nmos
M4 t vbn 0 0 nmos
R1 vdd o1 10k
R2 vdd o2 10k
R3 vdd o3 10k
M5 p1 o1 t2 0 nmos
M6 p2 o2 t2 0 nmos
M7 t2 vbn 0 0 nmos
M8 p1 p1 vdd vdd pmos
M9 p2 p1 vdd vdd pmos
.end"""


def _ctx(txt, name="c"):
    ctx = H.build_ctx(parse_netlist(txt, name))
    P.ensure_place_ctx(ctx, R3)
    return ctx


def _hard_mirrored(pl, pairs, leaves=None):
    for a, b in pairs:
        if a in pl.row and b in pl.row and (pl.row[a] != pl.row[b] or pl.col[a] == pl.col[b]):
            return False
    if leaves is not None:                   # one axis per (group, leaf)
        for lf in leaves.values():
            sums = {}
            for a, b in pairs:
                if a in lf.col and b in lf.col:
                    sums.setdefault("x", set()).add(lf.col[a] + lf.col[b])
    return True


def test_leaf_cache_reuse_is_exact():
    ctx = _ctx(TRI, "tri")
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    s1 = P.make_state(ctx, a, ctx.pairs0, 0)
    n = ctx.cache.n_solves
    for b in H.arrangement_neighbours(a, ctx):
        if not b.satellites and not a.satellites:
            P.make_state(ctx, b, ctx.pairs0, 0)
    assert ctx.cache.n_solves == n, "an order / band / mirror change must re-use every leaf"
    s2 = P.make_state(ctx, a, ctx.pairs0, 0)
    assert all(s1.leaves[k] is s2.leaves[k] for k in s1.leaves)
    s3 = P.make_state(ctx, a, ctx.pairs0, 1)
    assert ctx.cache.n_solves > n                                       # a new seed is a new leaf set


def test_compose_aligns_rail_rows_across_blocks():
    ctx = _ctx(BIAS_AMP, "ba")
    a = H.undecorated(ctx.z.ZS)
    st = P.make_state(ctx, a, ctx.pairs0, 0)
    pl, geom, bo = P.compose(ctx, st, align_rows="flow_level")
    rm = ctx.rm
    sup = [d for d, inf in pl.info.items() if inf.upper is not None and rm.is_supply(inf.upper) and d in pl.row]
    gnd = [d for d, inf in pl.info.items() if inf.upper is not None and rm.is_ground(inf.lower)
           and not rm.is_supply(inf.upper) and d in pl.row]
    assert {pl.row[d] for d in sup} == {0}
    assert {pl.row[d] for d in gnd} == {max(pl.row.values())}
    loc, _, _ = P.compose(ctx, st, align_rows="local")
    assert set(loc.row) == set(pl.row)


def test_bands_mirror_and_satellite_side():
    ctx = _ctx(BIAS_AMP, "ba")
    d = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    st = P.make_state(ctx, d, ctx.pairs0, 0)
    pl, geom, bo = P.compose(ctx, st)
    bias = d.titles.index("bias")
    main_rows = [pl.row[x] for x, b in bo.items() if b in d.order]
    band_rows = [pl.row[x] for x, b in bo.items() if b == bias]
    assert min(band_rows) > max(main_rows), "a bottom-band block sits below the main band"
    sat, host, side = d.satellites[0]
    hd = [x for x in ctx.h.devices_of(d.partition[host])]
    sd = [x for x in ctx.h.devices_of(d.partition[sat])]
    if side == "L":
        assert max(pl.col[x] for x in sd) <= max(pl.col[x] for x in hd)
    else:
        assert min(pl.col[x] for x in sd) >= min(pl.col[x] for x in hd)
    from dataclasses import replace
    m = replace(d, mirror=frozenset({d.order[0]}))
    pm, gm, bm = P.compose(ctx, P.make_state(ctx, m, ctx.pairs0, 0))
    b0 = d.order[0]
    x0, x1 = geom[b0]
    for x, b in bo.items():
        if b == b0:
            assert pm.col[x] - gm[b0][0] == (x1 - x0) - (pl.col[x] - x0)


def test_moves_preserve_symmetry_and_never_call_cpsat(monkeypatch):
    ctx = _ctx(TRI, "tri")
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    st = P.make_state(ctx, a, ctx.pairs0, 0)
    pl, geom, bo = P.compose(ctx, st)
    P.orient(ctx, pl, st)
    calls = []
    Orig = P.cp_model.CpSolver

    class Count(Orig):
        def Solve(self, *k, **kw):  # noqa: N802
            calls.append(1)
            return super().Solve(*k, **kw)
    monkeypatch.setattr(P.cp_model, "CpSolver", Count)
    moves = [m for _, m in P.block_moves(ctx, st, {})] + [m for _, m in P.device_moves(ctx, st, pl, bo, {})]
    assert moves
    hard = sorted(ctx.pairs0.hard)
    for mv in moves:
        s2 = P.apply_move(ctx, st, mv)
        assert s2.pairs is st.pairs
        p2, g2, b2 = P.compose(ctx, s2)
        P.orient(ctx, p2, s2)
        assert _hard_mirrored(p2, hard)
        for lf in s2.leaves.values():
            for x, y in hard:
                if x in lf.col and y in lf.col:
                    assert lf.row[x] == lf.row[y]
    assert not calls, "moves never call CP-SAT"


def test_block_local_symmetry_hard_soft_split():
    ctx = _ctx(TRI, "tri")
    hard_expected = {tuple(sorted(k.devices)) for k in ctx.st.candidates
                     if k.status == "accepted" and k.kind in ("diff", "cc") and k.margin >= 0.5}
    assert set(ctx.pairs0.hard) == hard_expected
    assert set(ctx.pairs0.soft) == {tuple(sorted(p)) for p in ctx.st.sym_pairs} - hard_expected
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    specs = P.block_leaf_specs(ctx, a, ctx.pairs0, 0)
    for spec in specs.values():
        assert set(spec.hard) <= set(ctx.pairs0.hard)
        lf = ctx.cache.get(spec)
        hard_groups = [[p for p in g if tuple(sorted(p)) in set(spec.hard)] for g in spec.groups]
        for g in hard_groups:
            if g:
                assert len({lf.col[a_] + lf.col[b_] for a_, b_ in g}) == 1          # one axis per (group, leaf)
                assert all(lf.row[a_] == lf.row[b_] for a_, b_ in g)


def test_flat_mode_and_tiny_budget_keep_hard_symmetry():
    ctx = _ctx(TRI, "tri")
    fs = P.make_flat_state(ctx, ctx.pairs0, 0)
    pl, _, _ = P.compose(ctx, fs)
    assert _hard_mirrored(pl, sorted(ctx.pairs0.hard))
    spec = P.leaf_spec(ctx, [d.name for d in ctx.c.devices], ctx.pairs0, 0, budget=1e-4)
    lf = P.solve_leaf(ctx, spec)
    assert lf.status in ("OPTIMAL", "FEASIBLE", "CONSTRUCTIVE")
    for a_, b_ in spec.hard:
        assert lf.row[a_] == lf.row[b_]


def test_place_with_hierarchy_gives_contiguous_blocks():
    c = parse_netlist(BIAS_AMP, "ba")
    from n2s.recognize import recognize
    st = recognize(c, mode="declared")
    h = H.build_hierarchy(c, st)
    pl = P.place(c, st, seed=0, cfg=R3, hierarchy=h)
    assert pl.mode == "H" and pl.blocks
    boxes = list(pl.block_boxes.values())
    for i, (a0, a1, r0, r1) in enumerate(boxes):
        for b0, b1, s0, s1 in boxes[i + 1:]:
            assert a1 < b0 or b1 < a0 or r1 < s0 or s1 < r0, "block boxes overlap"
    placed = {d for b in pl.blocks for d in b["devices"]}
    assert placed | {"Cc"} == {d.name for d in c.devices}
    assert set(pl.row) == {d.name for d in c.devices}


def test_place_blockwise_mode_keeps_the_place_contract():
    """place_mode 'blockwise' (METHOD_V3 M2 default placer) behind place(): same record and guarantees as flat."""
    import dataclasses

    from n2s.recognize import recognize
    cfg = R3.replace(params={"place_mode": "blockwise"})
    c = parse_netlist(TRI, "tri")
    st = recognize(c, mode="declared")
    a = P.place(c, st, seed=0, cfg=cfg)
    b = P.place(c, st, seed=0, cfg=cfg)
    assert a.mode == "H" and a.blocks and a.relaxed == [] and (a.row, a.col, a.flipH) == (b.row, b.col, b.flipH)
    for g in st.axis_groups:                             # every recognised group lies in one leaf: one axis
        assert len({a.col[x] + a.col[y] for x, y in g}) == 1 and all(a.row[x] == a.row[y] for x, y in g)
    assert 2 * a.col["M7"] == a.col["M5"] + a.col["M6"]
    st2 = dataclasses.replace(st, sym_pairs=[("M1", "M2"), ("M1", "M3"), ("M2", "M3"), ("M5", "M6"), ("M8", "M9")])
    pl = P.place(c, st2, seed=0, cfg=cfg)
    drop = {tuple(sorted(p)): r for p, r in pl.symmetry_dropped.items()}
    assert {("M1", "M2"), ("M1", "M3"), ("M2", "M3")} <= set(drop) and all("conflict" in r for r in drop.values())
    assert {("M5", "M6"), ("M8", "M9")} <= {tuple(sorted(p)) for p in pl.symmetry_enforced}
    m7 = P.place(c, st, seed=0, cfg=R3.replace(params={"place_mode": "blockwise", "sym_policy": "hard_soft"}))
    assert {tuple(sorted(p)) for p in m7.symmetry_softened} == {("R1", "R2")}
    # Exact, uniquely matched mirror loads are protected even in hard_soft mode.
    # M8/M9 retain their original D/G/S/B connections; this is geometric matching.
    assert ("M8", "M9") in st.protected_pairs
    evidence = [e for e in st.symmetry_evidence if tuple(e["pair"]) == ("M8", "M9")]
    assert any(tuple(e["seed"]) == ("M5", "M6") and e["origin"] == "unique_matched_branch"
               and e["model_and_all_params_equal"] and e["reciprocal_unique_partner"] for e in evidence)
    assert ("M8", "M9") in {tuple(sorted(p)) for p in m7.symmetry_enforced}
    assert m7.row["M8"] == m7.row["M9"] and m7.flipH["M8"] != m7.flipH["M9"]
    assert m7.col["M8"] + m7.col["M9"] == m7.col["M5"] + m7.col["M6"]


def test_proxy_score_is_compose_only_and_deterministic():
    ctx = _ctx(BIAS_AMP, "ba")
    d = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    st = P.make_state(ctx, d, ctx.pairs0, 0)
    pl, geom, bo = P.compose(ctx, st)
    P.orient(ctx, pl, st)
    assert P.proxy_score(ctx, pl, bo) == P.proxy_score(ctx, pl, bo)
    assert P.placement_hash(pl) == P.placement_hash(pl)
