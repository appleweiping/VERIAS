"""Round 5, review 2 (layout agreement with the official ALIGN drawings): switched-capacitor template, gate-network
template, mirror-pair evidence, horizontal switch glyphs, aspect of single-column drawings, single-ended output stage
side. Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "ex_switched_capacitor_filter.sp").exists(), reason="round-5 inputs not built")


def _ctx(name):
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    return arrangement_context(load_item(INPUTS / f"{name}.sp"), seed_block=0)


def test_horizontal_switch_glyphs():
    from n2s.symbols import LIB, SHAPE_KIND
    for k in ("nmos", "pmos"):
        for b in (3, 4):
            s = LIB[f"sw_{k}{b}_h"]
            assert SHAPE_KIND[s.name] == k and s.h == 40 and s.w == 60
            left, right = ("d", "s") if k == "nmos" else ("s", "d")
            assert s.pins[left] == (0, 10) and s.pins[right] == (60, 10)       # level with cap_h / res_h leads
            assert s.pins["g"][1] == s.h and (b == 3 or s.pins["b"][1] == s.h)


@need
@pytest.mark.parametrize("name", ["ex_switched_capacitor_filter", "cdb_lfa_switched_capacitor_filter"])
def test_switched_capacitor_template(name):
    from n2s.intent import rule_intent
    from n2s.mirror_pairs import detect as mirror_detect
    from n2s.sc_template import detect, placement
    ctx = _ctx(name)
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    st = detect(ctx.c, rails)
    assert st is not None and st["amp"] == "xi0" and st["ins"] == ["net66", "net64"]
    it = rule_intent(ctx, "r5")
    assert it.pair_axis == "horizontal" and it.port_sides["voutn"] == "right" and it.port_roles["vinn"] == "signal_in"
    pairs = set(mirror_detect(ctx.c, rails, it.port_roles)["pairs"])
    assert {("c0", "c4"), ("c1", "c7"), ("m12", "m6"), ("m10", "m7"), ("m11", "m3")} <= pairs
    pl = placement(ctx)
    A = pl.row["xi0"]
    for a, b in pairs:                          # every mirror pair: same column, rows mirrored about the amplifier
        assert pl.col[a] == pl.col[b] and pl.row[a] + pl.row[b] == 2 * A
    assert pl.col["m6"] < pl.col["c0"] < pl.col["m7"] < pl.col["xi0"] < pl.col["m0"]   # signal flows left to right
    assert not pl.info["m6"].vertical and pl.info["m4"].vertical                       # chain horizontal, shunt vertical


def test_mirror_evidence_ignores_own_mapping():
    """a MOS swapped onto itself is not evidence of its own mirror (C24): no axis device from nothing"""
    from n2s.mirror_pairs import detect
    from n2s.netlist import parse_top
    text = """.subckt t vinp vinn voutp voutn phi vss
m1 voutn phi vinp vss nmos w=1u l=1u
m2 voutp phi vinn vss nmos w=1u l=1u
m3 x phi y vss nmos w=1u l=1u
c1 x voutn 1p
.ends t
"""
    c = parse_top(text, "t", profile="r3", title=False)
    roles = {"vinp": "signal_in", "vinn": "signal_in", "voutp": "signal_out", "voutn": "signal_out", "vss": "ground"}
    det = detect(c, {"vss"}, roles)
    assert ("m1", "m2") in det["pairs"] and "m3" not in det["axis"]


@need
def test_gate_network_template():
    from n2s.logic_template import detect, layout
    ctx = _ctx("cdb_lfa_non_overlapping_clock_generator")
    gates = detect(ctx.c)
    pos = layout(gates, [d.name for d in ctx.c.devices])
    col = {g: c for g, (r, c) in pos.items()}
    assert col["I36"] == col["I1"] == col["I44"] == col["I45"]          # the NOR / NAND gates in one column
    assert col["I37"] == col["I43"] == col["I36"] - 1                   # input inverters just left of them
    assert min(col["I38"], col["I40"]) > col["I36"]                      # delay chains beside the NORs
    assert len(set(pos.values())) == len(pos)


def test_aspect_of_one_column_uses_drawing_extent():
    from n2s.designer_fidelity import Layout
    from n2s.designer_objective import _extent
    lay = Layout(centers={"a": (100.0, 0.0), "b": (100.0, 300.0), "c": (140.0, 600.0)})
    w, h = _extent(None, lay)
    assert w < 60 and h > 500                    # centre spread: degenerate for a column (C22)


@need
def test_single_ended_output_stage_beside():
    from n2s.intent import rule_intent
    it = rule_intent(_ctx("cdb_lfa_comparator_not_clocked"), "r5")
    assert any(r[1] == "right_of" for r in it.relations)
    it2 = rule_intent(_ctx("cdb_lfa_cascode_current_mirror_ota"), "r5")
    assert not any(r[1] == "right_of" for r in it2.relations)       # a mirror output branch stays on the axis


@need
def test_mirror_partners_propagate_along_stacks():
    """partners of a mirror pair's private series neighbours are partners too, also where a single-ended branch breaks
    the strict net map further down (cascode current-mirror OTA m10/m11; equaliser tail stacks)"""
    from n2s.intent import rule_intent
    from n2s.mirror_pairs import detect
    for name, want in (("cdb_lfa_cascode_current_mirror_ota", ("m10", "m11")),
                       ("cdb_wl_linear_equalizer_2_switches", ("MN04", "MN06"))):
        ctx = _ctx(name)
        det = detect(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground), rule_intent(ctx, "r5").port_roles)
        assert want in det["pairs"], (name, det["pairs"])


@need
def test_topology_supply_and_buffer_stage():
    """vps (reached only through load resistors) is the positive supply of the wireline circuits, so the loaded
    outputs are no longer taken for supplies; a stage of per-half inverters is not stacked above the core"""
    from n2s.intent import rule_intent, topology_supplies
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    it = load_item(INPUTS / "cdb_wl_variable_gain_amplifier.sp")
    assert topology_supplies(it["circuit"]) == ["vps"]
    it["declared_supply"] = ["vps"]
    ctx = arrangement_context(it, seed_block=0)
    assert "vps" in ctx.rm.supply and not {"vout1", "vout2"} & set(ctx.rm.supply)
    assert rule_intent(_ctx("ex_high_speed_comparator"), "r5").relations == []
