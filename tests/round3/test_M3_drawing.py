"""WP-M3 probe engine: drawing, verification gate, normalization, J' (METHOD_V3 §2.6, §3.1 M5/M6/M16; §7.2
test_M3_drawing.py). Targets `probe.m3.drawing`; production ports (WP-G/WP-K) retarget to `n2s.realize`/`metrics`."""
from __future__ import annotations

import pytest

pytest.importorskip("ortools")

from probe.m3 import drawing as DR  # noqa: E402
from probe.m3 import hierarchy as H  # noqa: E402
from probe.m3 import place as PL  # noqa: E402
from probe.m3.config import ProbeConfig  # noqa: E402
from probe.m3.testing import ctx_of  # noqa: E402

CFG = ProbeConfig()


@pytest.fixture(scope="module")
def drawn():
    out = {}
    for name in ("fx_twostage", "fx_multi", "fx_srcbias"):
        ctx = ctx_of(name)
        a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
        st = PL.make_state(ctx, a, ctx.pairs0, 0, ctx.cache, CFG)
        pl, _, _ = PL.placement(ctx, st, CFG)
        sch, rung, ok, text = DR.draw(ctx, pl, (), CFG)
        out[name] = (ctx, pl, sch, rung, ok, text)
    return out


def test_normalize_mirror_keeps_X_B_and_verdict(drawn):
    from n2s.drawio import to_drawio
    for name, (ctx, pl, sch, rung, ok, text) in drawn.items():
        assert ok
        s2 = DR.mirror_schematic(sch)
        t2 = to_drawio(s2)
        m1 = DR.measure(ctx, sch, text, ok, rung, ())
        with ctx.rails_ctx():
            ok2, _ = DR.verify(ctx, s2)
        m2 = DR.measure(ctx, s2, t2, ok2, rung, ())
        assert ok2 is True
        for k in ("X", "B", "Lw", "J", "verified"):
            assert m1[k] == m2[k], (name, k)
        # text unmirrored: labels keep their text; device instances flipped
        for i, j in zip(sch.insts.values(), s2.insts.values()):
            assert i.label == j.label and j.flipH != i.flipH


def test_normalize_puts_seeds_left_of_sinks(drawn):
    for name, (ctx, pl, sch, rung, ok, text) in drawn.items():
        d = ctx.z.direction
        s2, t2, mirrored, okn = DR.normalize(ctx, sch, d, CFG)
        assert okn
        cen = DR.centres(s2)
        xin = [cen[x][0] for x in d.seeds if x in cen]
        xout = [cen[x][0] for x in d.sinks if x in cen]
        if xin and xout:
            assert sum(xin) / len(xin) <= sum(xout) / len(xout)
        # a forced mirror of an already-normalized drawing is undone by normalize
        s3 = DR.mirror_schematic(s2)
        s4, _, mir4, ok4 = DR.normalize(ctx, s3, d, CFG)
        if xin and xout and sum(xin) / len(xin) < sum(xout) / len(xout):
            assert mir4 and ok4


def test_gate_side_local_search_absent_in_r3(monkeypatch):
    import n2s.realize as RZ

    def boom(*a, **k):
        raise AssertionError("_optimize_flips must never run in the probe engine")
    monkeypatch.setattr(RZ, "_optimize_flips", boom)
    ctx = ctx_of("fx_twostage")
    st = PL.make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, 0, ctx.cache, CFG)
    pl, _, _ = PL.placement(ctx, st, CFG)
    sch, rung, ok, text = DR.draw(ctx, pl, (), CFG)
    assert ok
    assert RZ._optimize_flips is boom                    # restored after drawing


@pytest.mark.skip(reason="production WP-G/WP-H: containers are an output feature (§3.4), not part of the probe "
                         "engine's search; the probe records arrangement + I6 role-word titles for the port")
def test_containers_follow_selected_arrangement_quotient_ok():
    pass


def test_g_nr_counts_non_supply_rail_glyphs():
    from n2s.schematic import Inst, Schematic
    from n2s.symbols import LIB

    class C:
        pass
    sch = Schematic("t")
    k = 0
    for net, role, n in (("vbias", "vdd", 3), ("vdd", "vdd", 4), ("0", "gnd", 5), ("vref", "gnd", 1)):
        for _ in range(n):
            k += 1
            sch.add(Inst(id=f"r{k}", sym=LIB[role], x=0, y=0, role=role, net=net, label=net))
    assert DR.g_nr(None, sch) == 3                       # vbias (3 glyphs); vref has 1; vdd/0 are supplies by name


def test_K_S_definition_and_unverified_is_inf(drawn):
    import math
    ctx, pl, sch, rung, ok, text = drawn["fx_multi"]
    m = DR.measure(ctx, sch, text, ok, rung, ())
    assert m["J"] == m["X"] + m["Lw"]
    assert m["K"] == m["J"] + 5 * m["hard"]
    assert abs(m["S"] - (m["K"] + 0.2 * m["B"] + 0.001 * m["WL"] + 1e-6 * m["area"])) < 1e-3
    assert m["Jp"] == m["J"] + m["G_nr"]
    m2 = DR.measure(ctx, sch, text, False, rung, ())
    assert math.isinf(m2["K"]) and math.isinf(m2["S"])


def test_pitch_ladder_is_round2():
    from n2s.agent import PITCH_LADDER
    assert DR.PITCH_LADDER == PITCH_LADDER
