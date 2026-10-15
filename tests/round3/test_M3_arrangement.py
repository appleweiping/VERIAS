"""WP-M3 probe engine: arrangements, Z-src and generators (METHOD_V3 §2.2-2.5, §7.2 test_M3_arrangement.py).
Targets the probe engine (`probe.m3`); the production ports (WP-H) retarget these tests to `n2s.hierarchy`."""
from __future__ import annotations

import random
from dataclasses import replace

import pytest

pytest.importorskip("ortools")

from probe.m3 import hierarchy as H  # noqa: E402
from probe.m3.config import ProbeConfig  # noqa: E402
from probe.m3.testing import FIX, circuit, ctx_of, item, j1_arms  # noqa: E402


@pytest.fixture(scope="module")
def ctxs():
    return {k: ctx_of(k) for k in FIX}


def _levels_named(ctx):
    return dict(ctx.z.levels)


# ----------------------------------------------------------------------------------------------- Z-src
def test_zsrc_seed_precedence_and_rail_exclusion(ctxs):
    from n2s.netlist import Circuit, Device
    from n2s.netlist import PortDecl
    # sources are seeds, plus 'in'-named devices under C-raw
    z = ctxs["fx_srcbias"].z
    assert "V1" in z.seeds and "I1" in z.seeds and "M1" in z.seeds
    assert z.seed_rule == "sources+names"
    # without sources: 'in'-named devices
    z2 = ctxs["fx_twostage"].z
    assert set(z2.seeds) == {"M1", "M2"} and z2.seed_rule == "sources+names"
    # declared in-ports replace the name rule (step 2 > step 3); bias_ref ports excluded
    c = circuit("fx_twostage")
    c.interface.ports = [PortDecl("vinp", 0, "in", "signal", "declared")]
    from probe.m3.context import build_ctx
    ctx = build_ctx({"id": "fx_decl", "circuit": c}, ProbeConfig())
    assert ctx.z.seed_rule == "sources+ports" and set(ctx.z.seeds) == {"M2"}
    # name-free fallback (C-anon): gate-only external nets that are not bias_ref
    ctxn = build_ctx(item("fx_twostage"), ProbeConfig(use_names=False))
    assert ctxn.z.seed_rule == "gate_ext"
    assert {"M1", "M2"} <= set(ctxn.z.seeds)
    # rails and bodies are never traversed: a device reachable only through a rail is unreached (max + 1)
    devs = [Device("M1", "nmos", {"d": "a", "g": "vin", "s": "0", "b": "0"}),
            Device("M2", "nmos", {"d": "b", "g": "x", "s": "0", "b": "a"}),          # bulk on 'a': body, not traversed
            Device("R1", "res", {"p": "vdd", "n": "x"})]
    lv = H.bfs_levels(Circuit("t", devs), ["M1"], frozenset({"0", "vdd"}), [])
    assert lv["M1"] == 0 and lv["M2"] == 1 and lv["R1"] == 1          # unreached -> max(reached) + 1
    # accepted pair members share the minimum level
    ctx = ctxs["fx_twostage"]
    for p in ctx.pc.hard + ctx.pc.soft:
        assert ctx.z.levels[p[0]] == ctx.z.levels[p[1]]


@pytest.mark.parametrize("name", ["fx_twostage", "fx_ota5", "fx_srcbias"])
def test_zsrc_matches_judge_probe_on_fixtures(ctxs, name):
    """ZS and ZL (before decorate) equal judge 2's J1_lvl.py construction on the 3 frozen fixtures (C-raw view).
    J1_lvl appends the design-level relation devices (loose) as singleton blocks; the probe places them between the
    blocks they join (§2.8), so ZS is compared on the stage blocks."""
    ctx = ctxs[name]
    ZL, ZS, loose, lv = j1_arms(ctx.c)
    assert lv == ctx.z.levels
    zl = [sorted(ctx.h.devices_of(ctx.z.ZL.partition[i])) for i in ctx.z.ZL.order]
    assert zl == ZL
    zs = [sorted(ctx.h.devices_of(ctx.z.ZS.partition[i])) for i in ctx.z.ZS.order]
    zs_j1 = [b for b in ZS if not (len(b) == 1 and b[0] in loose)]
    keys = [(sum(lv[d] for d in b) / len(b)) for b in zs_j1]
    assert len(set(keys)) == len(keys), "fixture precondition: no ZS tie (tie-breaks differ by design: WL vs name)"
    assert zs == zs_j1
    assert set(ctx.h.relations) == set(loose)


def test_zsrc_is_name_free_without_step3():
    from probe.m3._vendor.common_I6r import rename_keep
    from probe.m3.context import build_ctx
    for name in ("fx_twostage", "fx_multi", "fx_srcbias"):
        c = circuit(name)
        rails = {"0", "vdd"}
        c2, nren, dren = rename_keep(c, rails, seed=3)
        cfg = ProbeConfig(use_names=False)
        a = build_ctx({"id": "a", "circuit": c}, cfg, craw=False)
        b = build_ctx({"id": "b", "circuit": c2}, cfg, craw=False)
        assert {dren[d]: L for d, L in a.z.levels.items()} == b.z.levels
        assert a.z.seed_rule == b.z.seed_rule
        assert {dren[d] for d in a.z.seeds} == set(b.z.seeds)


def test_arrangement_key_canonical_and_dedup(ctxs):
    from probe.m3._vendor.common_I6r import rename_keep
    from probe.m3.context import build_ctx
    c = circuit("fx_multi")
    c2, nren, dren = rename_keep(c, {"0", "vdd"}, seed=5)
    # name-free Z-src (C-anon; with names the seeds themselves change under renaming)
    a = build_ctx({"id": "x", "circuit": c}, ProbeConfig(use_names=False), craw=False)
    b = build_ctx({"id": "x", "circuit": c2}, ProbeConfig(use_names=False), craw=False)
    # the same ZS / ZLO / ZLM arrangements get the same key under renaming and line shuffling
    for k in ("ZS", "ZLO", "ZLM"):
        assert getattr(a.z, k).key() == getattr(b.z, k).key()
    # the random generator deduplicates by key
    ctx = ctxs["fx_multi"]
    arrs = H.gen_rand(ctx, 12)
    keys = [x.key() for x in arrs]
    assert len(keys) == len(set(keys))
    # equal content -> equal key; a different order -> a different key
    zs = ctx.z.ZS
    assert replace(zs, source="other", rank=7).key() == zs.key()
    if len(zs.order) >= 2:
        o = list(zs.order)
        o[0], o[1] = o[1], o[0]
        assert replace(zs, order=tuple(o)).key() != zs.key()


def test_alt_partitions_are_stage_unions_within_kmax(ctxs):
    for ctx in ctxs.values():
        h = ctx.h
        pairs = ctx.pc.hard + ctx.pc.soft
        for a in H.alt_partitions(ctx):
            covered = []
            for blk in a.partition:
                assert h.n_core(blk) <= H.K_MAX
                covered += h.devices_of(blk)
                devs = set(h.devices_of(blk))
                for p in pairs:                      # pairs atomic
                    assert (p[0] in devs) == (p[1] in devs)
            if a.source in ("part_merge", "part_aggl"):
                assert all(u.startswith("S") for blk in a.partition for u in blk)       # stage unions
                assert sorted(u for blk in a.partition for u in blk) == sorted(h.stage_ids)
            else:                                    # ZLM: level units cover every device exactly once
                assert sorted(covered) == sorted(d.name for d in ctx.c.devices)


def test_decorate_satellite_and_band_rule(ctxs):
    ctx = ctxs["fx_multi"]
    h = ctx.h
    d = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    for b, hst, side in d.satellites:
        assert h.n_core(d.partition[b]) <= 2 < h.n_core(d.partition[hst])
        sh = H.shared_nets(ctx.by, h, d.partition[b], d.partition[hst], ctx.rm.rails)
        assert sh
        for j in range(len(d.partition)):          # most-connected larger block
            if j != hst and h.n_core(d.partition[j]) > 2:
                assert len(H.shared_nets(ctx.by, h, d.partition[b], d.partition[j], ctx.rm.rails)) <= len(sh)
        assert side in ("L", "R")
    for b in d.bottom:
        assert all(h.units[u].role in ("bias", "reference") for u in d.partition[b])
    for b in d.order:
        assert not all(h.units[u].role in ("bias", "reference") for u in d.partition[b]) or not d.bottom
    # every block placed exactly once
    placed = list(d.order) + list(d.top) + list(d.bottom) + [s[0] for s in d.satellites]
    assert sorted(placed) == list(range(len(d.partition)))
    # never applied to an LLM slot: validated plan arrangements carry only the plan's own satellites/bands
    from probe.m3.agent import validate_plan
    raw = {"blocks": [{"id": f"B{i}", "stages": [s]} for i, s in enumerate(h.stage_ids)],
           "primary": {"order": [f"B{i}" for i in range(len(h.stage_ids))]}}
    sp = validate_plan(raw, ctx)
    assert sp.arrangements and not sp.arrangements[0].satellites and not sp.arrangements[0].bottom


def test_level_order_generators(ctxs):
    import statistics
    for ctx in ctxs.values():
        h, lv = ctx.h, ctx.z.levels
        zlo = ctx.z.ZLO
        assert zlo.col_mode == "level"
        keys = [(min(lv[d] for d in h.devices_of(zlo.partition[i])),
                 statistics.median([lv[d] for d in h.devices_of(zlo.partition[i])])) for i in zlo.order]
        assert keys == sorted(keys)
        zlm = ctx.z.ZLM
        prev_max = -1
        for i in zlm.order:
            ls = sorted({lv[d] for d in h.devices_of(zlm.partition[i])})
            assert ls == list(range(ls[0], ls[-1] + 1))       # consecutive levels
            assert ls[0] > prev_max
            prev_max = ls[-1]
            assert h.n_core(zlm.partition[i]) <= H.K_MAX or len(zlm.partition[i]) == 1


def test_prox_ranks_by_straight_line_crossings_then_hpwl(ctxs, monkeypatch):
    import probe.m3.drawing as DR
    import probe.m3.search as S
    ctx = ctxs["fx_multi"]

    def boom(*a, **k):
        raise AssertionError("prox must not route")
    monkeypatch.setattr(DR, "draw", boom)
    monkeypatch.setattr(S, "draw", boom)
    cands = H.prox_enumerate(ctx)
    assert 0 < len(cands) <= 256
    assert len({a.key() for a in cands}) == len(cands)
    ctx._prox_memo = None
    r1, t1, n1 = S.prox_ranked(ctx, ProbeConfig())
    ctx._prox_memo = None
    r2, t2, n2 = S.prox_ranked(ctx, ProbeConfig())
    assert [a.key() for a in r1] == [a.key() for a in r2] and n1 == n2 == len(cands)
    assert t1 >= 0.0
    from probe.m3.place import make_state, placement, proxy_score
    sc = []
    for a in r1:
        st = make_state(ctx, a, ctx.pairs0, ctx.seed_block, ctx.cache, ProbeConfig())
        pl, geom, bo = placement(ctx, st, ProbeConfig())
        sc.append(proxy_score(ctx, pl, bo))
    assert sc == sorted(sc)


def test_reserve_stream_shared_and_distinct(ctxs):
    ctx = ctxs["fx_multi"]
    r1, r2 = H.ReserveStream(ctx), H.ReserveStream(ctx)
    k1 = [a.key() for a in r1.take(4, set())]
    k2 = [a.key() for a in r2.take(4, set())]
    assert k1 == k2                                  # identical in both arms
    rand = [a.key() for a in H.gen_rand(ctx, 3)]
    assert r1.drawn[:3] != rand[:3]                  # a different stream from the rand slot generator
    # keys already in the pool are skipped
    r3 = H.ReserveStream(ctx)
    k3 = [a.key() for a in r3.take(2, set(k1[:1]))]
    assert k1[0] not in k3


def test_titles_are_i6_role_words_in_both_arms(ctxs):
    from probe.m3.agent import validate_plan
    for ctx in ctxs.values():
        h = ctx.h
        for a in [ctx.z.ZS, ctx.z.ZLO, ctx.z.ZLM] + H.gen_rand(ctx, 2):
            for blk, t in zip(a.partition, a.titles):
                assert t == H.block_title(h, blk)
                assert t in ("bias", "input", "gain", "output", "other")
        raw = {"blocks": [{"id": "B1", "stages": list(h.stage_ids), "function": "compensation"}],
               "primary": {"order": ["B1"]}}
        sp = validate_plan(raw, ctx)
        for a in sp.arrangements:
            assert all(t != "compensation" for t in a.titles)
            assert list(a.titles) == [H.block_title(h, b) for b in a.partition]
        assert sp.block_words == ["compensation"]


def test_from_plan_validation_repairs(ctxs):
    from probe.m3.agent import validate_plan
    ctx = ctxs["fx_multi"]
    h = ctx.h
    st = list(h.stage_ids)
    raw = {"blocks": [{"id": "B1", "stages": [st[0], "S99"]},              # unknown stage dropped
                      {"id": "B2", "stages": [st[0]] + st[1:2]},           # duplicate: first occurrence wins
                      ],
           "primary": {"order": ["B2", "BX", "B1"]},
           "pair_verdicts": [{"a": p[0], "b": p[1], "verdict": "do_not_mirror"} for p in ctx.pc.hard] +
                            [{"a": "M1", "b": "M8", "verdict": "mirror"}]}
    sp = validate_plan(raw, ctx)
    r = sp.repairs
    assert r["unknown_stage"] == 1 and r["dup_stage"] == 1 and r["unknown_block"] == 1
    covered = sorted(u for b in sp.blocks for u in b["stages"])
    assert covered == sorted(st)                                   # exactly once
    assert r["uncovered_stages"] == len(st) - 2
    unc = [b["stages"][0] for b in sp.blocks if b["id"].startswith("U")]
    lv = ctx.z.levels
    zr = [(sum(lv[d] for d in h.units[s].devices) / len(h.units[s].devices), h.units[s].sig) for s in unc]
    assert zr == sorted(zr)                                        # appended by Z-src rank
    assert r["llm_hard_verdicts_dropped"] == len(ctx.pc.hard)
    assert r["llm_new_pairs_dropped"] == 1 and not sp.pair_verdicts
    # oversize union split along stage boundaries; attach_to only for <= 2-device blocks
    big = {"blocks": [{"id": "B1", "stages": st}], "primary": {"order": ["B1"]}}
    old = H.K_MAX
    try:
        H.K_MAX = 6
        sp2 = validate_plan(big, ctx)
    finally:
        H.K_MAX = old
    assert sp2.repairs["split_unions"] >= 1
    for b in sp2.blocks:
        assert h.n_core(b["stages"]) <= 6 or len(b["stages"]) == 1
    sizes = {s: h.units[s].n_core for s in st}
    big_s = max(st, key=lambda s: sizes[s])
    raw3 = {"blocks": [{"id": "A", "stages": [big_s], "attach_to": [s for s in st if s != big_s][0]}] +
                      [{"id": f"C{i}", "stages": [s]} for i, s in enumerate(x for x in st if x != big_s)],
            "primary": {"order": ["A"] + [f"C{i}" for i in range(len(st) - 1)]}}
    sp3 = validate_plan(raw3, ctx)
    assert sp3.repairs["attach_rejected"] == 1
    assert all(not a.satellites for a in sp3.arrangements)
    # coverage < 50% -> invalid
    sp4 = validate_plan({"blocks": [{"id": "B1", "stages": st[:1]}], "primary": {"order": ["B1"]}}, ctx)
    if len(st) >= 3:
        assert sp4.status == "invalid"
    assert validate_plan("not json", ctx).status == "invalid"
