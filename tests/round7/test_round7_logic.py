"""Round 7 work package 'logic' (refine-logs/round7/diag_power_logic.json, rules A, C, B): gate glyphs as gates in the
recognizer (flag glyphio), the latch-with-delay-chains logic diagram (flag logicloop) and two input paths converging on
one output stage (flag converge). Every rule is off by default; with it off nothing changes.
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "cdb_pm_charge_pump.sp").exists(), reason="ALIGN pair inputs not built")


def _item(name, glyph_io=False):
    from run_align_deepseek import load_item
    item = load_item(INPUTS / f"{name}.sp")
    if glyph_io:
        item["glyph_io"] = True
    return item


def _ctx(name, glyph_io=False):
    from probe.m3.config import ProbeConfig
    from probe.m3.context import build_ctx
    return build_ctx(_item(name, glyph_io), ProbeConfig(seed_block=0, gate="verified", production=True,
                                                        llm_pairs="on"))


def _intent(ctx, glyph_io=False, converge=False):
    from n2s.intent import rule_intent
    ctx._r7_glyphio = glyph_io
    ctx._r7_converge = converge
    return rule_intent(ctx, "r5")


def _parse(text):
    from n2s.netlist import parse_top
    return parse_top(text, "t", profile="r3", title=False)


INV = "*n2s:keep inv1\n.subckt inv1 gnd vdd vin vout\nm0 vout vin gnd gnd nmos\nm1 vout vin vdd vdd pmos\n.ends inv1\n"


# ------------------------------------------------------------------------------------------------- rule A (glyphio)
@need
def test_gate_pins_charge_pump():
    from n2s.cell_symbols import gate_pins
    gp = gate_pins(_ctx("cdb_pm_charge_pump").c)
    assert sorted(gp) == ["I0", "I1", "I10", "I11"]
    assert gp["I0"] == (("p2", "p3"), ("p4",), ("p1", "p0"))        # NAND GND VDD VIN1 VIN2 VOUT
    assert gp["I1"] == (("p2",), ("p3",), ("p1", "p0"))             # INV1x GND VDD VIN VOUT


def test_gate_pins_skip_amplifier_and_plain_mos():
    from n2s.cell_symbols import gate_pins
    c = _parse(INV + ".subckt t a y vdd gnd\nx1 gnd vdd a y inv1\nm5 y a gnd gnd nmos\n.ends t\n")
    assert gate_pins(c) == {"x1": (("p2",), ("p3",), ("p1", "p0"))}


@need
def test_glyphio_roles_and_stages_charge_pump():
    off, on = _ctx("cdb_pm_charge_pump"), _ctx("cdb_pm_charge_pump", glyph_io=True)
    assert off.rm.control.get("PU") == "internal" and off.rm.control.get("PD") == "internal"
    assert on.rm.control["PU"] == "control_in" and on.rm.control["PD"] == "control_in"
    roles_off = {off.h.units[s].role for s in off.h.stage_ids}
    roles_on = {on.h.units[s].role for s in on.h.stage_ids}
    assert "bias" in roles_off and "bias" not in roles_on    # a stage reached by the inputs is no bias generator
    st = on.h.stage_of
    assert st["I0"] == st["M4"] == st["M9"]                  # a glyph joins the stage it drives
    assert st["I1"] == st["M1"] == st["M0"]
    assert st["I0"] != st["M5"]                              # its input does not tie it to the stage that reads PU


@need
def test_glyphio_no_glyph_circuit_unchanged():
    for name in ("cdb_lfa_five_transistor_ota", "cdb_lfa_switched_capacitor_filter"):
        off, on = _ctx(name), _ctx(name, glyph_io=True)
        assert off.rm.control == on.rm.control, name
        assert [(s, off.h.units[s].devices, off.h.units[s].role) for s in off.h.stage_ids] == \
            [(s, on.h.units[s].devices, on.h.units[s].role) for s in on.h.stage_ids], name
        assert "glyph_io" not in on.rm.res


@need
def test_glyph_outputs_are_outputs():
    ctx = _ctx("cdb_lfa_non_overlapping_clock_generator", glyph_io=True)
    assert {_intent(ctx).port_roles[n] for n in "ABCD"} == {"other"}
    it = _intent(ctx, glyph_io=True)
    assert {it.port_roles[n] for n in "ABCD"} == {"signal_out"}
    assert {it.port_sides[n] for n in "ABCD"} == {"right"}             # outputs leave on the glyphs' output side
    ctx = _ctx("cdb_lfa_comparator_clocked", glyph_io=True)
    it = _intent(ctx, glyph_io=True)
    assert it.port_roles["Q"] == it.port_roles["QB"] == "signal_out"
    assert it.port_sides["VINP"] == "left" and it.port_sides["VINN"] == "right"


@need
def test_glyph_driven_ports():
    from n2s.realize import _glyph_driven
    from n2s.schematic import Inst, Schematic
    from n2s.symbols import LIB
    for name, want in (("cdb_lfa_non_overlapping_clock_generator", {"A": "I36", "B": "I1", "C": "I44", "D": "I45"}),
                       ("cdb_lfa_comparator_clocked", {"Q": "I0", "QB": "I1"}), ("cdb_pm_charge_pump", {})):
        c = _ctx(name).c
        sch = Schematic(name=name)
        for d in c.devices:
            sch.add(Inst(id=f"dev_{d.name}", sym=LIB["res_v"], x=0, y=0, role="device", dev=d.name))
        got = _glyph_driven(c, sch)
        ports = {p.name for p in c.interface.ports}
        assert {n: v[0][4:] for n, v in got.items() if n in ports} == want, name


# ------------------------------------------------------------------------------------------------ rule C (logicloop)
@need
def test_layout_loops_clock_generator():
    from n2s.logic_template import detect, layout_loops
    c = _ctx("cdb_lfa_non_overlapping_clock_generator").c
    pos, fh, fv = layout_loops(detect(c), [d.name for d in c.devices])
    assert pos["I36"] == (0, 1) and pos["I1"] == (3, 1)                # NOR latch: CLK-fed gate on top
    assert pos["I38"] == (1, 3) and pos["I39"] == (1, 2)               # chain A -> I1 between them, pointing back
    assert pos["I40"] == (2, 3) and pos["I41"] == (2, 2)
    assert pos["I44"] == (4, 1) and pos["I45"] == (5, 1)               # NAND latch: the earlier-fed gate on top
    assert pos["I37"] == (1.5, 0) and pos["I43"] == (4.5, 0)           # feeders on the spine, centred on their block
    assert fh == {"I38", "I39", "I40", "I41"}
    assert fv == {"I36", "I40", "I41", "I44"}                         # feedback inputs on the inner pins


@need
def test_logic_placements_flag():
    from n2s.logic_template import placement, placements
    ctx = _ctx("cdb_lfa_non_overlapping_clock_generator")
    base = placements(ctx)
    assert all(not any(p.flipH.values()) and not any(p.flipV.values()) for p in base)
    assert all(not hasattr(p, "glyph_flips") for p in base)
    ctx._r7_logicloop = True
    pls = placements(ctx)
    assert len(pls) == len(base) + 1 and pls[0].rail_names == frozenset(pls[0].row)
    loop = placement(ctx, loops=True)
    assert sorted(set(loop.row.values())) == list(range(8))           # adjacent gate rows (named supply stubs)
    assert [(p.row, p.col) for p in pls[1:]] == [(p.row, p.col) for p in base]
    assert placement(_ctx("cdb_pm_charge_pump"), loops=True) is None   # not a gate-only circuit


def test_layout_unchanged_without_loops():
    from n2s.logic_template import layout
    gates = {"a": (["x", "fb2"], "o1"), "b": (["y", "fb1"], "o2"), "c1": (["o1"], "fb1"), "c2": (["o2"], "fb2")}
    assert layout(gates, ["a", "b", "c1", "c2"], feeders=False) == {"a": (0, 0), "c1": (1, 1), "b": (2, 0),
                                                                     "c2": (3, 1)}


def test_layout_loops_other_shapes():
    from n2s.logic_template import layout_loops
    # loop with delay chains: chains between the gates, pointing back; feedback inputs end up on the inner pins
    gates = {"a": (["x", "fb2"], "o1"), "b": (["fb1", "y"], "o2"), "c1": (["o1"], "fb1"), "c2": (["o2"], "fb2")}
    pos, fh, fv = layout_loops(gates, ["a", "b", "c1", "c2"])
    assert pos == {"a": (0, 0), "c1": (1, 1), "c2": (2, 1), "b": (3, 0)} and fh == {"c1", "c2"}
    assert fv == {"c2", "b"}                       # a's feedback is its lower input already: b is the mirrored one
    # plain SR latch (no chains): one column, one gate upside down
    pos, fh, fv = layout_loops({"n1": (["s", "q2"], "q1"), "n2": (["r", "q1"], "q2")}, ["n1", "n2"])
    assert {pos["n1"][1], pos["n2"][1]} == {0} and len(fv) == 1 and not fh
    # ring oscillator (no multi-input gate): the plain layout, nothing mirrored
    pos, fh, fv = layout_loops({"i1": (["c"], "a"), "i2": (["a"], "b"), "i3": (["b"], "c")}, ["i1", "i2", "i3"])
    assert set(pos) == {"i1", "i2", "i3"} and not fh and not fv


# ------------------------------------------------------------------------------------------------ rule B (converge)
@need
def test_converging_paths_charge_pump():
    ctx = _ctx("cdb_pm_charge_pump", glyph_io=True)
    it0 = _intent(ctx, glyph_io=True)
    assert it0.flow_rtl == [] and not getattr(ctx, "_r7_glyph_face", False)
    it = _intent(ctx, glyph_io=True, converge=True)
    st = ctx.h.stage_of
    chain = [st["M2"], st["M5"], st["M4"], st["M18"], st["M15"]]       # PU path | output stage | PD path
    assert [[a, "left_of", b] for a, b in zip(chain, chain[1:])] == \
        [r for r in it.relations if r[1] == "left_of"]
    assert it.flow_rtl == [st["M15"], st["M18"]]
    assert it.port_sides == {"PU": "left", "PD": "right"}
    sdev, left, right = ctx._r7_converge_sink
    assert set(left) == {"I0", "M3", "M4"} and set(right) == {"M9", "M12"}
    assert ctx._r7_glyph_face is True
    from probe.m3.designer_search import compile_intent
    arrs = compile_intent(ctx, it)["arrangements"]
    assert arrs[0].source == "intent_converge" and arrs[0].col_mode == "level"
    assert {arrs[0].partition[b][0] for b in arrs[0].mirror} == {st["M15"], st["M18"]}
    assert any(a.source == "intent_flat" for a in arrs)


@need
def test_converging_paths_no_match():
    for name in ("cdb_lfa_comparator_clocked", "cdb_lfa_non_overlapping_clock_generator", "cdb_pm_gate_driver_dldo"):
        ctx = _ctx(name, glyph_io=True)
        a = _intent(ctx, glyph_io=True)
        b = _intent(ctx, glyph_io=True, converge=True)
        assert a.to_json() == b.to_json(), name
        assert not ctx._r7_glyph_face and ctx._r7_converge_sink is None


def test_face_glyphs_points_towards_reader():
    from types import SimpleNamespace

    from probe.m3.place import _face_glyphs
    c = _parse(INV + ".subckt t a y vdd gnd\nx1 gnd vdd a y inv1\nm5 o y gnd gnd nmos\n.ends t\n")
    ctx = SimpleNamespace(c=c, by={d.name: d for d in c.devices})
    for xm, want in ((0, True), (5, False)):
        pl = SimpleNamespace(col={"x1": 2, "m5": xm}, flipH={})
        _face_glyphs(ctx, pl)
        assert pl.flipH["x1"] is want
        assert pl.rail_names == frozenset({"x1"})           # supply pins as named stubs, no bus around the glyphs


@need
def test_converge_leaf_precedences():
    from probe.m3.designer_search import compile_intent
    from probe.m3.place import block_leaf_specs
    ctx = _ctx("cdb_pm_charge_pump", glyph_io=True)
    arrs = compile_intent(ctx, _intent(ctx, glyph_io=True, converge=True))["arrangements"]
    precs = {(frozenset(a), frozenset(b)) for s in block_leaf_specs(ctx, arrs[0], ctx.pairs0, 0).values()
             for a, b in s.prec}
    assert (frozenset({"I0", "M3", "M4"}), frozenset({"M9", "M12"})) in precs     # output stage: path A on the left
    assert (frozenset({"I1"}), frozenset({"M1", "M0"})) in precs                  # a glyph beside what it drives
    assert (frozenset({"I0"}), frozenset({"M4"})) in precs
    flat = [a for a in arrs if a.source == "intent_flat"][0]
    assert all(not s.prec for s in block_leaf_specs(ctx, flat, ctx.pairs0, 0).values())   # other arrangements kept
