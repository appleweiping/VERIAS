"""Round 7, work package 'rungs' (refine-logs/round7 diag_wireline R1, diag_rf R3, diag_comparators E): a rung - a
device, or a series chain of two-terminal devices and MOS channels, joining two mirror-image nodes of one differential
circuit - is drawn horizontally across the symmetry axis, centred on it, one rung per row at the height of the nodes
it joins (n2s.mirror_pairs.bridge_rungs / apply_rungs, probe.m3.place.place_rungs / orient_rungs, horizontal glyphs in
n2s.realize), behind the runner flag 'rungs' (default off); a gate-block-beside drawing's core oriented by the intent's
port sides (flag 'blockside', probe.m3.designer_search.core_side_vote / mirror_core); the xschem export of the horizontal
3-terminal switch glyph with its implied bulk (n2s.eda.xschem). Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts
(as the acceptance suite)."""
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "cdb_wl_linear_equalizer_2_switches.sp").exists(),
                          reason="ALIGN pair inputs not built")


def _r5(name, rungs=False):
    """Context as scripts/r4_run_designer.job builds it for an r5 + pairsizes arm, up to the rung step."""
    from n2s.intent import rule_intent, topology_supplies
    from n2s.mirror_pairs import add_to_context, apply_rungs, bridge_rungs
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    item = load_item(INPUTS / f"{name}.sp")
    item["declared_supply"] = topology_supplies(item["circuit"])
    item["out_not_rail"] = True
    ctx = arrangement_context(item, seed_block=0)
    ctx._r5_roles = rule_intent(ctx, "r5").port_roles
    ctx._r7_pairs = True
    add_to_context(ctx)
    if rungs:
        ctx._r7_rung_report = apply_rungs(ctx, bridge_rungs(ctx))
    return ctx


def _rungs(name):
    from n2s.mirror_pairs import bridge_rungs
    return [(list(g["members"]), g["u"], g["v"]) for g in bridge_rungs(_r5(name))]


@need
def test_bridge_rungs_on_the_six_official_structures():
    """Exactly the rungs of the official drawings, in their drawing order (top to bottom)."""
    assert _rungs("cdb_wl_linear_equalizer_2_switches") == [
        (["Rs1", "MN10", "Rs2"], "n2", "n3"), (["Cs1", "MN11", "Cs2"], "n2", "n3")]
    # resistive rungs above capacitive ones (official rows s0, s2, s1, s3)
    assert _rungs("cdb_wl_linear_equalizer_4_switches") == [
        (["Rs1", "MN10", "Rs2"], "n2", "n3"), (["Rs3", "MN12", "Rs4"], "n2", "n3"),
        (["Cs1", "MN11", "Cs2"], "n2", "n3"), (["Cs3", "MN13", "Cs4"], "n2", "n3")]
    for name in ("cdb_lfa_comparator_clocked", "cdb_lfa_comparator_clocked_alt"):
        assert _rungs(name) == [(["M10"], "net020", "net021")]
    # tank inductor, capacitor bank, varactor pair (joined at vtune)
    assert _rungs("cdb_rf_bandpass_filter") == [(["xl4"], "outm", "outp"), (["xi5"], "outm", "outp"),
                                               (["xc4", "xc0"], "outm", "outp")]
    assert _rungs("cdb_rf_oscillator") == [(["xi11/xl0"], "outm", "outp"), (["xi11/xi10"], "outm", "outp"),
                                          (["xi11/xc4", "xi11/xc0"], "outm", "outp")]


@need
@pytest.mark.parametrize("name", ["cdb_wl_double_tail_sense_amplifier", "ex_high_speed_comparator",
                                  "cdb_lfa_switched_capacitor_filter", "cdb_rf_mixer", "cdb_rf_lna",
                                  "cdb_wl_variable_gain_amplifier", "cdb_lfa_five_transistor_ota"])
def test_bridge_rungs_none_elsewhere(name):
    """At-risk pairs with switches, latches or passives on their halves: no rung (scan of all 55: only the six)."""
    assert _rungs(name) == []


def _ctx_of(text, pairs, supply=("vdd",), ground=("gnd",)):
    from n2s.netlist import parse_top
    c = parse_top(text, "t", profile="r3", title=False)
    rm = SimpleNamespace(supply=frozenset(supply), ground=frozenset(ground))
    pairs0 = SimpleNamespace(all_pairs=lambda: sorted(pairs))
    return SimpleNamespace(c=c, rm=rm, pairs0=pairs0)


DIFF = """.subckt t inp inn outp outn s0 vdd gnd
m1 outp inp a gnd nmos w=1u
m2 outn inn b gnd nmos w=1u
m3 a vb gnd gnd nmos w=2u
m4 b vb gnd gnd nmos w=2u
r1 vdd outp resistor r=1k
r2 vdd outn resistor r=1k
{rung}
.ends t
"""


def test_bridge_rungs_rules():
    from n2s.mirror_pairs import bridge_rungs
    P = [("m1", "m2"), ("m3", "m4"), ("r1", "r2")]

    def got(rung):
        return [(list(g["members"]), g["u"], g["v"]) for g in bridge_rungs(_ctx_of(DIFF.format(rung=rung), P))]
    # switched degeneration R - switch - R between the sources
    assert got("ra a x resistor r=5\nmsw x s0 y gnd nmos w=1u\nrb y b resistor r=5") == [(["ra", "msw", "rb"], "a", "b")]
    # a resistor between the outputs (the load pair's non-rail ends are mirror-image nodes too)
    assert got("rl outp outn resistor r=9k") == [(["rl"], "outn", "outp")]
    # not mirrored (R - switch - C): no rung
    assert got("ra a x resistor r=5\nmsw x s0 y gnd nmos w=1u\ncb y b capacitor c=1p") == []
    # an inner node that a gate also uses is not private: no rung
    assert got("ra a x resistor r=5\nmsw x s0 y gnd nmos w=1u\nrb y b resistor r=5\nmg gnd x gnd gnd nmos") == []
    # a switch whose gate sits on one of the bridged nodes is not a rung member
    assert got("msw a a b gnd nmos w=1u") == []
    # longer than five members: no rung
    long = "\n".join(f"rr{i} n{i} n{i + 1} resistor r=1" for i in range(1, 6))
    assert got("ra a n1 resistor r=1\n" + long + "\nrb n6 b resistor r=1") == []


def test_rung_slots():
    from probe.m3.place import _rung_slots
    assert _rung_slots(8, 3) == [3, 4, 5]          # axis on column 4
    assert _rung_slots(8, 1) == [4]
    assert _rung_slots(7, 2) == [3, 4]             # axis between columns 3 and 4
    assert _rung_slots(8, 2) == [3, 5]             # axis column 4 stays free (the varactor pair's control node)
    assert _rung_slots(7, 3) is None               # odd axis, odd rung: a column must be inserted


def _placed_ctx():
    """A two-branch stack (left a1 over a2 over a3, right b1 over b2 over b3) whose nodes u (a1-a2... a2-a3) and
    v run through a rung of three members (left end, switch, right end)."""
    from n2s.place import DevInfo
    by = {n: SimpleNamespace(name=n, kind=k, pins=p) for n, k, p in (
        ("a1", "nmos", {"d": "oa", "g": "i", "s": "u"}), ("b1", "nmos", {"d": "ob", "g": "j", "s": "v"}),
        ("a2", "nmos", {"d": "u", "g": "k", "s": "gnd"}), ("b2", "nmos", {"d": "v", "g": "k", "s": "gnd"}),
        ("r1", "res", {"p": "u", "n": "x"}), ("sw", "nmos", {"d": "x", "g": "s0", "s": "y"}),
        ("r2", "res", {"p": "y", "n": "v"}))}
    # the leaves' own orientations (the switch vertical, as analyze_devices gives every MOS) ...
    infos = {"a1": DevInfo("a1", "nmos", "oa", "u", True, True), "b1": DevInfo("b1", "nmos", "ob", "v", True, True),
             "a2": DevInfo("a2", "nmos", "u", "gnd", True, True), "b2": DevInfo("b2", "nmos", "v", "gnd", True, True),
             "r1": DevInfo("r1", "res", None, None, False), "sw": DevInfo("sw", "nmos", "x", "y", True, True),
             "r2": DevInfo("r2", "res", None, None, False)}
    # ... and the rung's (n2s.mirror_pairs.apply_rungs): every member horizontal, from u to v
    rinfos = {"r1": DevInfo("r1", "res", "u", "x", False, False), "sw": DevInfo("sw", "nmos", "x", "y", False, False),
              "r2": DevInfo("r2", "res", "y", "v", False, False)}
    rg = ({"members": ("r1", "sw", "r2"), "u": "u", "v": "v", "srcs": (("a2", "b2"),)},)
    return SimpleNamespace(by=by, infos=infos, _r7_rungs=rg, _r7_rung_infos=rinfos)


def test_place_rungs_row_and_columns():
    from probe.m3.place import place_rungs
    ctx = _placed_ctx()
    # leads adjacent (columns 0 / 1), the members where the leaf put them: they leave those slots, the halves move
    # apart and the rung row goes between the stacked devices
    row = {"a1": 0, "b1": 0, "a2": 2, "b2": 2, "r1": 1, "sw": 3, "r2": 3}
    col = {"a1": 0, "b1": 1, "a2": 0, "b2": 1, "r1": 2, "sw": 0, "r2": 5}
    block_of = {d: 0 for d in row}
    dirs = place_rungs(ctx, row, col, block_of)
    assert row == {"a1": 0, "b1": 0, "a2": 3, "b2": 3, "r1": 1, "sw": 1, "r2": 1}
    assert col["a2"] == 0 and col["b2"] == 4 and (col["r1"], col["sw"], col["r2"]) == (1, 2, 3)
    assert dirs == {"r1": ("u", "x"), "sw": ("x", "y"), "r2": ("y", "v")}
    # mirrored halves (u on the right): the members run the other way and their left nets follow
    row = {"a1": 0, "b1": 0, "a2": 1, "b2": 1}
    col = {"a1": 6, "b1": 0, "a2": 6, "b2": 0}
    dirs = place_rungs(ctx, row, col, {d: 0 for d in row})
    assert (col["r2"], col["sw"], col["r1"]) == (2, 3, 4) and row["sw"] == 1
    assert dirs == {"r1": ("x", "u"), "sw": ("y", "x"), "r2": ("v", "y")}


def test_place_rungs_pin_side_follows_the_left_port_half():
    """A rung's control pin goes towards the half that holds the intent's left port (half 0 of ctx._r7_halves): the
    delivered drawing's left once the final mirror decision has put that port on its side; 'L' without halves."""
    from probe.m3.place import place_rungs
    ctx = _placed_ctx()
    row = {"a1": 0, "b1": 0, "a2": 1, "b2": 1}
    col = {"a1": 0, "b1": 6, "a2": 0, "b2": 6}
    sides = {}
    place_rungs(ctx, dict(row), dict(col), {d: 0 for d in row}, sides=sides)
    assert sides == {"r1": "L", "sw": "L", "r2": "L"}             # no halves: left as composed
    ctx._r7_halves = {"a1": 1, "a2": 1, "b1": 0, "b2": 0}          # the left port is on the b half, drawn right here
    sides = {}
    place_rungs(ctx, dict(row), dict(col), {d: 0 for d in row}, sides=sides)
    assert sides == {"r1": "R", "sw": "R", "r2": "R"}
    col = {"a1": 6, "b1": 0, "a2": 6, "b2": 0}                      # the b half drawn left: the pins go left
    sides = {}
    place_rungs(ctx, dict(row), dict(col), {d: 0 for d in row}, sides=sides)
    assert sides == {"r1": "L", "sw": "L", "r2": "L"}


def test_shrink_freed_columns():
    """Columns the rung members leave empty shrink to one gap column, but never inside a mirror pair's span (the pair
    would lose its axis)."""
    from probe.m3.place import _shrink_freed_columns
    # a | (freed 1, 2, 3) | b c | (freed 6) | d - pair (b, d) spans column 6: kept; the run 1..3 keeps one column
    col = {"a": 0, "b": 4, "c": 5, "d": 7}
    _shrink_freed_columns(col, [("b", "d")], {1, 2, 3, 6})
    assert col == {"a": 0, "b": 2, "c": 3, "d": 5}
    # a run not freed by rung members (the composition's own gap) is left alone
    col = {"a": 0, "b": 3}
    _shrink_freed_columns(col, [], {5})
    assert col == {"a": 0, "b": 3}


def test_orient_rungs():
    from probe.m3.place import orient_rungs
    ctx = _placed_ctx()
    pl = SimpleNamespace(info=ctx.infos, flipH={}, flipV={},
                         rung_dirs={"r1": ("x", "u"), "sw": ("y", "x"), "r2": ("v", "y")})
    orient_rungs(ctx, pl)
    # r1's p (u) on the right, the switch's info.upper (x) on the right, r2's p (y) on the right
    assert pl.flipH == {"r1": True, "sw": True, "r2": True}
    assert pl.flipV == {"r1": False, "sw": True, "r2": False}


def test_choose_symbol_rung_glyphs():
    """A rung member gets the horizontal glyphs; the same device off a rung keeps today's symbol."""
    from n2s.place import DevInfo
    from n2s.realize import choose_symbol
    sw = SimpleNamespace(name="sw", kind="nmos", pins={"d": "x", "g": "s0", "s": "y", "b": "gnd"})
    info = DevInfo("sw", "nmos", "y", "x", False, False)
    rails = {"gnd": ["gnd"], "vdd": []}
    sym, pm = choose_symbol(sw, info, rails, rung=True)
    assert sym.name == "sw_nmos3_h" and pm["d"] == "s"           # the left pin is info.upper (y = source)
    assert choose_symbol(sw, info, rails)[0].name == "nmos3"
    ind = SimpleNamespace(name="l", kind="ind", pins={"p": "a", "n": "b", "b": "gnd", "ct": "vdd"}, oriented=False)
    hinfo = DevInfo("l", "ind", "a", "b", False, False)
    assert choose_symbol(ind, hinfo, rails, rung=True)[0].name == "ind_ct_b_h"
    assert choose_symbol(ind, hinfo, rails)[0].name == "ind_ct_b_v"


@need
def test_apply_rungs_and_draw():
    """apply_rungs takes the members out of the stage hierarchy (their own stages dropped) and makes them horizontal;
    with the flag the composition draws each rung in a row of its own, centred between its source pair, and the
    drawing verifies with horizontal glyphs."""
    from probe.m3 import hierarchy as H
    from probe.m3.drawing import draw
    from probe.m3.place import make_state, placement
    plain = _r5("cdb_wl_linear_equalizer_2_switches")
    ctx = _r5("cdb_wl_linear_equalizer_2_switches", rungs=True)
    mem = {"Rs1", "MN10", "Rs2", "Cs1", "MN11", "Cs2"}
    assert not mem & set(ctx.h.stage_of) and not mem & set(ctx.h.relations)
    assert set(plain.h.stage_of) - mem == set(ctx.h.stage_of) and len(ctx.h.stage_ids) == 2   # MN11's stage gone
    ri = ctx._r7_rung_infos
    assert set(ri) == mem and all(not i.vertical and not i.flippable and ctx.infos[m] is i for m, i in ri.items())
    assert (ri["Rs1"].upper, ri["MN10"].upper, ri["Rs2"].lower) == ("n2", "n21", "n3")
    cfg = replace(ctx.cfg, rungs=True, rail_bus=True, port_outward=True, glyphs=True, mirror_face=True,
                  coaxial=True, port_bar=True, label_port="keep", port_tap=True)
    st = make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, ctx.seed_block, ctx.cache, cfg)
    pl, _, _ = placement(ctx, st, cfg)
    assert {pl.row["Rs1"], pl.row["MN10"], pl.row["Rs2"]} == {pl.row["MN10"]}
    assert pl.row["MN01"] < pl.row["MN10"] < pl.row["MN11"] < pl.row["MN04"]
    assert pl.col["Rs1"] + pl.col["Rs2"] == 2 * pl.col["MN10"] == pl.col["MN04"] + pl.col["MN06"]
    assert pl.info["MN10"] is ri["MN10"]
    sch, rung, ok, _ = draw(ctx, pl, frozenset(), cfg)
    assert ok and rung == 0
    syms = {i.dev: i.sym.name for i in sch.insts.values() if i.role == "device"}
    assert syms["MN10"] == "sw_nmos3_h" and syms["Rs1"] == "res_h" and syms["Cs2"] == "cap_h"
    # the switch's gate above its channel, its control pin above-left of it (wire right and down to the gate)
    sw = sch.insts["dev_MN10"]
    gx, gy = sw.pin_xy("g")
    assert sw.flipV and gy < sw.pin_xy("d")[1]
    port = next(i for i in sch.insts.values() if i.role == "port" and i.net == "s0")
    px, py = port.pin_xy("t")
    assert px < gx and py < gy
    # the leaves keep the rung's row free between the input stack and the tails (the source pairs below the nodes)
    from probe.m3.place import rung_gaps
    assert rung_gaps(ctx, set(pl.row)) == ()                     # no source pair above n2 / n3 here
    cmp_ = _r5("cdb_lfa_comparator_clocked", rungs=True)
    assert set(rung_gaps(cmp_, {d.name for d in cmp_.c.devices})) == {(t, b) for t in ("M0", "M1")
                                                                     for b in ("M11", "M12", "M4", "M2")}
    # flag off: no rung row (the context's rung members are then placed as relation devices)
    pl0, _, _ = placement(ctx, st, replace(cfg, rungs=False))
    assert not getattr(pl0, "rung_dirs", None)


@need
def test_rung_switch_bulk_in_the_xschem_netlist():
    """The horizontal 3-terminal switch glyph (sw_nmos3_h, implied bulk) is no stock xschem shape: its generated symbol
    gets a bulk pin joined to the bulk net by a label (as the stock 3-terminal glyphs), so the xschem netlist line has
    four nodes; before, the bulk was lost (Netgen MISMATCH, ngspice DIFFERENT on the rung drawings)."""
    import os
    import shutil
    import tempfile

    from n2s.eda.xschem import run_xschem, write_bundle, write_sch
    from n2s.extract import extract
    from probe.m3 import hierarchy as H
    from probe.m3.drawing import draw
    from probe.m3.place import make_state, placement
    ctx = _r5("cdb_wl_linear_equalizer_2_switches", rungs=True)
    cfg = replace(ctx.cfg, rungs=True, rail_bus=True, port_outward=True, glyphs=True, mirror_face=True,
                  coaxial=True, port_bar=True, label_port="keep", port_tap=True)
    st = make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, ctx.seed_block, ctx.cache, cfg)
    pl, _, _ = placement(ctx, st, cfg)
    sch, _, ok, _ = draw(ctx, pl, frozenset(), cfg)
    assert ok and {i.sym.name for i in sch.insts.values() if i.dev in ("MN10", "MN11")} == {"sw_nmos3_h"}
    ext, _ = extract(sch)
    text = write_sch(sch, ext)
    import re
    assert re.search(r"C \{n2s_sw_nmos3_h\.sym\} [^\n]*name=MN10", text)      # its own generated symbol
    assert len(re.findall(r"C \{devices/lab_pin\.sym\} [^\n]*name=lb\d* lab=vgnd", text)) >= 2   # bulk labels
    exe = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
    if not exe or not os.path.exists(exe):
        pytest.skip("xschem not installed")
    with tempfile.TemporaryDirectory() as td:
        net = run_xschem(write_bundle(sch, ext, os.path.join(td, "b")), lvs=True)
    lines = {ln.split()[0]: ln.split() for ln in net.splitlines() if ln.startswith("MN1")}
    assert (lines["MN10"][2], lines["MN10"][4], lines["MN10"][5]) == ("s0", "vgnd", "nmos")      # d g s b model
    assert (lines["MN11"][2], lines["MN11"][4], lines["MN11"][5]) == ("s1", "vgnd", "nmos")


@need
def test_blockside_orients_the_core_of_a_block_beside_drawing():
    """A block-beside drawing (gate glyphs right of the transistor core) is never mirrored at the end, so its core is
    mirrored when that puts the intent's left / right ports on their sides (VINP left of VINN); the gates keep their
    place and every core glyph flips with it."""
    from n2s.intent import rule_intent
    from n2s.logic_template import block_beside
    from probe.m3 import hierarchy as H
    from probe.m3.designer_search import core_side_vote, mirror_core
    from probe.m3.place import make_state, placement
    ctx = _r5("cdb_lfa_comparator_clocked", rungs=True)
    it = rule_intent(ctx, "r5")
    cfg = replace(ctx.cfg, rungs=True, rail_bus=True, port_outward=True, glyphs=True, mirror_face=True,
                  coaxial=True, port_bar=True, label_port="keep", port_tap=True)
    st = make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, ctx.seed_block, ctx.cache, cfg)
    pl0, _, _ = placement(ctx, st, cfg)
    pl = block_beside(ctx, pl0)
    v = core_side_vote(ctx, pl, it)
    lp = next(n for n in ("VINP", "VINN") if it.port_sides.get(n) == "left")
    dl, dr = ("M0", "M1") if lp == "VINP" else ("M1", "M0")         # the device of the left port should be left
    want = 1 if pl.col[dl] > pl.col[dr] else -1
    assert v == want
    before = (dict(pl.col), dict(pl.flipH), dict(pl.rung_dirs))
    mirror_core(ctx, pl)
    assert core_side_vote(ctx, pl, it) == -want
    core = [d for d in before[0] if d not in ("I0", "I1")]
    lo, hi = min(before[0][d] for d in core), max(before[0][d] for d in core)
    assert all(pl.col[d] == lo + hi - before[0][d] and bool(pl.flipH.get(d)) != bool(before[1].get(d)) for d in core)
    assert all(pl.col[g] == before[0][g] and pl.flipH.get(g) == before[1].get(g) for g in ("I0", "I1"))
    assert pl.rung_dirs == {d: (b, a) for d, (a, b) in before[2].items()}


def test_runner_flag_plumbing():
    import r4_run_designer as R
    from probe.m3.config import ProbeConfig
    assert ProbeConfig().rungs is False and ProbeConfig().block_side is False
    assert "rungs" in R.R7_FLAGS and "blockside" in R.R7_FLAGS     # accepted into the production set (gate g4)
    assert "rungs" in R.__doc__ and "blockside" in R.__doc__
