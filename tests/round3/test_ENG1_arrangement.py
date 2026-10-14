"""ENG1 (WP-H): METHOD_V3 arrangement objects and zero-LLM generators (METHOD_V3 §2.2-2.5; the WP-H rows of the
test list in METHOD_V3 §7.2, test_M3_arrangement.py, written here under the ENG1 prefix).

Run: PYTHONPATH=src python -m pytest -q tests/round3/test_ENG1_arrangement.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

_root = Path(__file__).resolve().parents[2]
if (_root / "src" / "n2s").exists():
    sys.path.insert(0, str(_root / "src"))

from n2s import hierarchy as H  # noqa: E402
from n2s.hierarchy import STAGE_ROLES  # noqa: E402
from n2s.netlist import Circuit, Device, parse_netlist  # noqa: E402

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

# a four-stage chain (bias, input pair, gain, two output followers) used for the generators
CHAIN = """* four stages
I1 nb 0 10u
MB nb nb vdd vdd pmos
MB2 vbn nb vdd vdd pmos
MB3 vbn vbn 0 0 nmos
M1 n1 vinp tail 0 nmos
M2 n2 vinn tail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 tail vbn 0 0 nmos
M6 g1 n2 vdd vdd pmos
M7 g1 vbn 0 0 nmos
M8 vdd g1 o1 0 nmos
M9 o1 vbn 0 0 nmos
M10 vdd o1 vout 0 nmos
M11 vout vbn 0 0 nmos
R1 vout 0 10k
.end"""


def _ctx(txt, name="c", **kw):
    return H.build_ctx(parse_netlist(txt, name), **kw)


def _rename(c, seed=3):
    rng = random.Random(seed)
    nets = [n for n in c.nets() if n != "0"]
    rng.shuffle(nets)
    nren = {n: f"q{i}" for i, n in enumerate(nets)}
    nren["0"] = "0"
    dren = {d.name: f"{d.name[0]}z{i}" for i, d in enumerate(c.devices)}
    devs = [Device(dren[d.name], d.kind, {r: nren[x] for r, x in d.pins.items()}, d.model, dict(d.params))
            for d in c.devices]
    rng.shuffle(devs)
    return Circuit(c.name + "_r", devs), {v: k for k, v in dren.items()}


def test_zsrc_seed_precedence_and_rail_exclusion():
    ctx = _ctx(BIAS_AMP, "ba")
    z = ctx.z
    assert z.seeds[0] == "I1" and set(z.seeds) == {"I1", "M1", "M2"} and z.seed_rule == "sources+names"
    # pair members share the smaller level
    assert z.levels["M1"] == z.levels["M2"] and z.levels["M3"] == z.levels["M4"]
    # rails are never traversed: M2 / R2 reach M1 only through vdd and 0, so they are unreached (max + 1)
    c2 = parse_netlist("M1 a in 0 0 nmos\nM2 b x 0 0 nmos\nR1 vdd a 1k\nR2 vdd b 1k\n.end", "r")
    lv = H.build_ctx(c2).z.levels
    assert lv["M1"] == 0 and lv["R1"] == 1 and lv["M2"] == lv["R2"] == 2      # unreached: max + 1


def test_zsrc_is_name_free_without_step3():
    c = parse_netlist(BIAS_AMP, "ba")
    c2, back = _rename(c)
    from n2s.recognize import recognize
    za = H.build_ctx(c, recognize(c, mode="name_free"), use_names=False).z
    zb = H.build_ctx(c2, recognize(c2, mode="name_free"), use_names=False).z
    assert {d: lv for d, lv in za.levels.items()} == {back[d]: lv for d, lv in zb.levels.items()}
    assert sorted(za.seeds) == sorted(back[d] for d in zb.seeds)


def test_arrangement_key_canonical_and_dedup():
    c = parse_netlist(CHAIN, "ch")
    c2, back = _rename(c)
    from n2s.recognize import recognize
    ka = H.build_ctx(c, recognize(c, mode="name_free"), use_names=False).z.ZS.key()
    kb = H.build_ctx(c2, recognize(c2, mode="name_free"), use_names=False).z.ZS.key()
    assert ka == kb
    ctx = H.build_ctx(c)
    rnd = H.arrangements_random(ctx, 6)
    keys = [a.key() for a in rnd]
    assert len(keys) == len(set(keys))
    assert all(sorted(a.order + a.top + a.bottom + tuple(s[0] for s in a.satellites)) == list(range(len(a.partition)))
               for a in rnd)


def test_alt_partitions_are_stage_unions_within_kmax():
    ctx = _ctx(CHAIN, "ch")
    pairs = ctx.pairs0.hard | ctx.pairs0.soft
    for a in H.alt_partitions(ctx) + [ctx.z.ZLM, ctx.z.ZS]:
        for b in a.partition:
            assert all(u.startswith("S") for u in b) or all(u.startswith("L") for u in b)
            assert ctx.h.n_core(b) <= H.K_MAX or len(b) == 1
        where = {d: i for i, b in enumerate(a.partition) for d in ctx.h.devices_of(b)}
        assert all(where.get(p) == where.get(q) for p, q in pairs if p in where and q in where)


def test_decorate_satellite_and_band_rule():
    ctx = _ctx(BIAS_AMP, "ba")
    import n2s.place as P
    P.ensure_place_ctx(ctx)
    d = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    titles = d.titles
    out_b = titles.index("output")
    bias_b = titles.index("bias")
    assert [s[0] for s in d.satellites] == [out_b] and titles[d.satellites[0][1]] == "input"
    assert d.satellites[0][2] in ("L", "R")
    assert bias_b in d.bottom and bias_b not in d.order
    ab = H.decorate(ctx.z.ZS, ctx, ctx.side_fn, band=False)
    assert not ab.bottom
    ctx.cfg = {"decorate": False}
    assert H.decorate(ctx.z.ZS, ctx).satellites == ()


def test_level_order_generators():
    ctx = _ctx(CHAIN, "ch")
    z, h = ctx.z, ctx.h
    lv = z.levels
    keys = [(min(lv[d] for d in h.devices_of(z.ZLO.partition[b])),) for b in z.ZLO.order]
    assert keys == sorted(keys) and z.ZLO.col_mode == "level"
    for b in z.ZLM.partition:
        assert h.n_core(b) <= H.K_MAX or len(b) == 1
    levels = [int(u[1:]) for b in z.ZLM.partition for u in b]
    assert levels == sorted(levels)


def test_prox_enumerate_bounded_reproducible_and_never_routes(monkeypatch):
    import n2s.place as P
    import n2s.route as RT
    ctx = _ctx(CHAIN, "ch")
    P.ensure_place_ctx(ctx)
    a = H.prox_enumerate(ctx)
    b = H.prox_enumerate(ctx)
    assert [x.key() for x in a] == [x.key() for x in b]
    assert len(a) <= 256 and len({x.key() for x in a}) == len(a)

    def boom(*k, **kw):
        raise AssertionError("prox must not route")
    monkeypatch.setattr(RT, "route_all", boom)
    scores = []
    for arr in a[:4]:
        st = P.make_state(ctx, arr, ctx.pairs0, 0)
        pl, geom, bo = P.compose(ctx, st)
        P.orient(ctx, pl, st)
        scores.append(P.proxy_score(ctx, pl, bo))
    assert all(isinstance(x, int) and isinstance(hp, int) for x, hp in scores)


def test_reserve_stream_shared_and_distinct():
    ctx = _ctx(CHAIN, "ch")
    s1 = [a.key() for a in H.ReserveStream(ctx).take(3, [])]
    s2 = [a.key() for a in H.ReserveStream(ctx).take(3, [])]
    assert s1 == s2
    r = H.ReserveStream(ctx)
    got = r.take(2, s1[:1])
    assert s1[0] not in [a.key() for a in got] and r.n >= 2 and len(r.drawn) == r.n


def test_titles_are_i6_role_words():
    ctx = _ctx(CHAIN, "ch")
    for a in [ctx.z.ZS, ctx.z.ZLM] + H.alt_partitions(ctx):
        assert all(t in STAGE_ROLES for t in a.titles)
    raw = {"blocks": [{"id": "B1", "stages": ctx.h.stage_ids, "function": "compensation"}],
           "primary": {"order": ["B1"]}}
    fp = H.from_plan(raw, ctx)
    assert all(t in STAGE_ROLES for a in fp["arrangements"] for t in a.titles)
    assert fp["block_words"] == ["compensation"]


def test_from_plan_validation_repairs():
    ctx = _ctx(CHAIN, "ch")
    ids = ctx.h.stage_ids
    assert len(ids) >= 3
    raw = {"blocks": [{"id": "A", "stages": [ids[0], "S99"], "function": "input"},
                      {"id": "B", "stages": [ids[0], ids[1]], "function": "gain"}],
           "primary": {"order": ["B", "A", "ZZ"]},
           "pair_verdicts": [{"a": "M1", "b": "M2", "verdict": "do_not_mirror"},
                             {"a": "M6", "b": "M9", "verdict": "mirror"}]}
    fp = H.from_plan(raw, ctx)
    rep = fp["repairs"]
    assert rep["unknown_stage"] == 1 and rep["dup_stage"] == 1 and rep["unknown_block"] == 1
    covered = [s for b in fp["blocks"] for s in b["stages"]]
    assert sorted(covered) == sorted(ids) and len(covered) == len(set(covered))
    assert rep["uncovered_stages"] == len(ids) - 2
    assert rep["llm_hard_verdicts_dropped"] == 1 and rep["llm_new_pairs_dropped"] == 1
    a = fp["arrangements"][0]
    assert sorted(a.order) == list(range(len(a.partition)))
    big = {"blocks": [{"id": "X", "stages": ids, "function": "gain", "attach_to": None}], "primary": {"order": ["X"]}}
    if ctx.h.n_core(tuple(ids)) > H.K_MAX:
        assert H.from_plan(big, ctx)["repairs"]["split_unions"] == 1
    tiny = [s for s in ids if ctx.h.n_core((s,)) <= 2]
    if tiny:
        host = next(s for s in ids if ctx.h.n_core((s,)) > 2)
        att = {"blocks": [{"id": "T", "stages": [tiny[0]], "attach_to": "H", "side": "left"},
                          {"id": "H", "stages": [host], "attach_to": "T"}], "primary": {"order": ["H"]}}
        fa = H.from_plan(att, ctx)
        assert fa["repairs"]["attach_rejected"] == 1 and fa["arrangements"][0].satellites[0][2] == "L"
    assert H.from_plan({"blocks": [{"id": "A", "stages": [ids[0]]}]}, ctx)["repairs"]["invalid_reason"]


def test_neighbours_cover_the_move_language():
    ctx = _ctx(CHAIN, "ch")
    import n2s.place as P
    P.ensure_place_ctx(ctx)
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    nb = H.arrangement_neighbours(a, ctx)
    assert any(n.mirror for n in nb) and any(n.top for n in nb)
    assert any(n.order != a.order and len(n.order) == len(a.order) for n in nb)
    if a.satellites or H.with_satellites(a, ctx, ctx.side_fn).satellites:
        assert any(bool(n.satellites) != bool(a.satellites) for n in nb)


@pytest.mark.parametrize("sym", ["hard_soft", "soft_all", "off", "hard_all"])
def test_pair_classes_and_matched_edit(sym):
    ctx = _ctx(BIAS_AMP, "ba")
    pc = ctx.pc
    assert ("M1", "M2") in pc.hard and ("M3", "M4") in pc.soft
    ps = H.default_pairset(pc, sym)
    if sym == "off":
        assert not ps.hard and not ps.soft
    e = H.matched_edit(H.default_pairset(pc), pc, 1, 0)
    assert e.hard == frozenset(pc.hard) and len(e.edits) == min(1, len(pc.soft))
    v = H.soft_edit(H.default_pairset(pc), pc, [(("M1", "M2"), "do_not_mirror")])
    assert v.hard == frozenset(pc.hard) and not v.edits                 # hard pairs are out of reach
