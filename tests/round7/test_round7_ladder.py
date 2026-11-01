"""Round 7, work package 'ladder' (refine-logs/round7/diag_power_logic.json rule D b): a switch / capacitor network
without an amplifier between one input and one output port is drawn as a two-rail ladder (n2s.sc_template.
detect_ladder / ladder_placement), proposed by the designer search behind the runner flag 'scladder' (default off).
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
DCDC = "cdb_pm_sc_dc_dc_converter_3_1"
need = pytest.mark.skipif(not (INPUTS / f"{DCDC}.sp").exists(), reason="ALIGN pair inputs not built")

# the DC-DC converter's own netlist (star wiring of the phase-2 switches to vout / ground)
STAR = """.subckt sc phi1 phi2 phi2_bar vout vin vss vdd
xp5 net2 phi2 vout vdd pmos
xp3 net4 phi2 vout vdd pmos
xp2 net1 phi1 vout vdd pmos
xp1 net2 phi1 net03 vdd pmos
xp0 vin phi1 net4 vdd pmos
c1 net2 net1 200e-12
c0 net4 net03 200e-12
xn0 net1 phi2_bar 0 vss nmos
xp4 net03 phi2_bar 0 vss nmos
.ends sc
"""
SUPPLY, GROUND = ("vdd",), ("0", "vss")


def _parse(text):
    from n2s.netlist import parse_top
    return parse_top(text, "t", profile="r3", title=False)


def _ctx(name, out_not_rail=True):
    from probe.m3.config import ProbeConfig
    from probe.m3.context import build_ctx
    from run_align_deepseek import load_item
    item = load_item(INPUTS / f"{name}.sp")
    item["out_not_rail"] = out_not_rail
    return build_ctx(item, ProbeConfig(seed_block=0, gate="verified", production=True, llm_pairs="on"))


def _slots(st):
    return {n: s[:3] for n, s in st["slots"].items()}


def test_ladder_star_wiring():
    from n2s.sc_template import detect_ladder
    st = detect_ladder(_parse(STAR), SUPPLY, GROUND)
    assert st["path"] == ["xp0", "c0", "xp1", "c1", "xp2"] and st["phase"] == "phi1"
    assert st["top"] == {1: "net4", 2: "net2"} and st["bottom"] == {1: "net03", 2: "net1"}
    # the official drawing's rows / columns: [xp0 xp4] [c0] [xp3 xp1 xn0] [c1] [xp5 xp2]
    assert _slots(st) == {"xp0": (0, 0, "h"), "c0": (1, 1, "v"), "xp1": (1, 2, "v"), "c1": (1, 3, "v"),
                          "xp2": (1, 4, "v"), "xp3": (0, 2, "h"), "xp5": (0, 4, "h"), "xp4": (2, 0, "h"),
                          "xn0": (2, 2, "h")}
    s = st["slots"]
    assert s["xp1"][3:] == ("net2", "net03")          # series switch: up to the next top plate
    assert s["xp2"][3:] == ("vout", "net1")           # output switch: up to the output
    assert s["xp4"][3:] == ("0", "net03")             # ground on the left of the bottom-line switch


def test_ladder_chained_wiring_and_one_rung():
    from n2s.sc_template import detect_ladder
    chained = STAR.replace("xp3 net4 phi2 vout", "xp3 net4 phi2 net2").replace("xn0 net1 phi2_bar 0",
                                                                                "xn0 net1 phi2_bar net03")
    st = detect_ladder(_parse(chained), SUPPLY, GROUND)
    assert _slots(st)["xp3"] == (0, 2, "h") and st["slots"]["xp3"][3:] == ("net4", "net2")    # top chain
    assert _slots(st)["xn0"] == (2, 2, "h") and st["slots"]["xn0"][3:] == ("net03", "net1")   # bottom chain
    two_to_one = """.subckt h vin vout phi1 phi2 vss
m1 vin phi1 top vss nmos
c1 top bot 1p
m2 bot phi1 vout vss nmos
m3 top phi2 vout vss nmos
m4 bot phi2 0 vss nmos
.ends h
"""
    st = detect_ladder(_parse(two_to_one), (), GROUND)
    assert _slots(st) == {"m1": (0, 0, "h"), "c1": (1, 1, "v"), "m2": (1, 2, "v"), "m3": (0, 2, "h"),
                          "m4": (2, 0, "h")}


@pytest.mark.parametrize("edit", [
    ("xp4 net03 phi2_bar 0 vss nmos", "xp4 net03 en 0 vss nmos"),           # a gate that is no clock phase
    ("c0 net4 net03 200e-12", "c0 net4 net03 200e-12\nr0 vout 0 1k"),       # a resistor
    ("c0 net4 net03 200e-12", "c0 net4 net03 200e-12\nc9 vout 0 1p"),       # a capacitor on a port
    ("xp4 net03 phi2_bar 0 vss nmos", "xp4 net03 phi2_bar vin vss nmos"),   # a switch with no ladder slot
    ("c0 net4 net03 200e-12", "c0 net4 net03 200e-12\nc2 net4 net03 1p"),   # no series path through every cap
])
def test_ladder_rejects(edit):
    from n2s.sc_template import detect_ladder
    assert detect_ladder(_parse(STAR.replace(*edit)), SUPPLY, GROUND) is None


def test_ladder_rejects_two_series_paths():
    from n2s.sc_template import detect_ladder
    two = """.subckt t vin vout phi1 vss
s1 vin phi1 a vss nmos
c0 a b 1p
s2 b phi1 c vss nmos
c1 c d 1p
s3 d phi1 vout vss nmos
s4 vin phi1 c vss nmos
s5 d phi1 a vss nmos
s6 b phi1 vout vss nmos
.ends t
"""
    assert detect_ladder(_parse(two), (), GROUND) is None     # vin-a-b-c-d-vout and vin-c-d-a-b-vout


def test_ladder_needs_output_off_the_rails():
    from n2s.sc_template import detect_ladder
    assert detect_ladder(_parse(STAR), SUPPLY + ("vout",), GROUND) is None     # vout inferred as a supply


@need
def test_ladder_on_pairs():
    from n2s.sc_template import detect_ladder, ladder_placement
    ctx = _ctx(DCDC)
    assert set(ctx.rm.supply) == {"vdd"} and set(ctx.rm.ground) == {"0", "vss"}
    pl = ladder_placement(ctx)
    assert pl.status == "LADDER_TEMPLATE" and (pl.n_rows, pl.n_cols) == (3, 5)
    assert {d: (pl.row[d], pl.col[d]) for d in pl.row} == {
        "xp0": (0, 0), "xp3": (0, 2), "xp5": (0, 4), "c0": (1, 1), "xp1": (1, 2), "c1": (1, 3), "xp2": (1, 4),
        "xp4": (2, 0), "xn0": (2, 2)}
    assert {d for d, i in pl.info.items() if i.vertical} == {"c0", "c1", "xp1", "xp2"}
    assert (pl.info["c0"].upper, pl.info["c0"].lower) == ("net4", "net03")
    # switches keep their own drain / source pins (info.upper = the role drawn left / on top: PMOS source, NMOS drain)
    # and are mirrored instead: xp0's source net4 must land right of vin, xp1's source net03 below net2
    assert (pl.info["xp0"].upper, pl.info["xp0"].lower) == ("net4", "vin")
    assert {d for d, v in pl.flipH.items() if v} == {"xp0", "xp3", "xp5", "xp4", "xn0"}
    # PMOS line switches (bulk on the supply) are mirrored vertically (gate and bulk leads up); NMOS ones (bulk on
    # ground) are not; the series switch xp1 is mirrored vertically to put its drain net2 on top
    assert {d for d, v in pl.flipV.items() if v} == {"xp0", "xp3", "xp5", "xp1"}
    # vout inferred as a supply (no outnotrail): no ladder
    ctx0 = _ctx(DCDC, out_not_rail=False)
    assert detect_ladder(ctx0.c, ctx0.rm.supply, ctx0.rm.ground) is None
    # the protected switched-capacitor filters (one OTA glyph) and the other pairs with phases are no ladder
    for name in ("cdb_lfa_switched_capacitor_filter", "ex_switched_capacitor_filter", "cdb_pm_charge_pump",
                 "cdb_lfa_non_overlapping_clock_generator", "ex_high_speed_comparator"):
        c = _ctx(name)
        assert ladder_placement(c) is None, name


class _Pool:
    def __init__(self, ladder):
        from probe.m3.config import ProbeConfig
        self.cfg = ProbeConfig(sc_ladder=ladder)
        self.proposed = []

    def can_attempt(self):
        return True

    def propose(self, factory, key, labels=(), source="", stage="arr", parent=None):
        self.proposed.append((source, frozenset(labels), factory()))


@need
def test_ladder_proposed_only_with_flag():
    from probe.m3.config import ProbeConfig
    from probe.m3.designer_search import _template_attempts
    assert ProbeConfig().sc_ladder is False
    ctx = _ctx(DCDC)
    comp = {"labels": frozenset({"phi1", "phi2", "phi2_bar"})}
    off, on = _Pool(False), _Pool(True)
    _template_attempts(off, ctx, comp)
    _template_attempts(on, ctx, comp)
    assert off.proposed == []
    assert [(s, sorted(lab)) for s, lab, _ in on.proposed] == [("template_ladder", ["phi1", "phi2", "phi2_bar"])]
    assert on.proposed[0][2].fixed.status == "LADDER_TEMPLATE"


def test_mirrored_line_switch_name_below():
    from n2s.drawio import _label_style_r3
    from n2s.realize import _label_box, label_style
    from n2s.schematic import Inst
    from n2s.symbols import LIB
    sym = LIB["sw_pmos4_h"]
    up = Inst(id="dev_x", sym=sym, x=100, y=100, flipV=False, label="xp0", role="device", dev="xp0")
    dn = Inst(id="dev_x", sym=sym, x=100, y=100, flipV=True, label="xp0", role="device", dev="xp0")
    assert _label_box(up)[3] <= 100 and _label_box(dn)[1] >= 100 + sym.h
    assert "verticalLabelPosition=top" in _label_style_r3(up, 1)
    assert "verticalLabelPosition=bottom" in _label_style_r3(dn, 1)
    two = Inst(id="dev_x", sym=sym, x=100, y=100, flipV=True, label="xp0\nl=14n", role="device", dev="xp0")
    assert "verticalLabelPosition=bottom" in label_style(two)[0] and _label_box(two)[1] >= 100 + sym.h


@need
def test_ladder_draws_verified():
    from dataclasses import replace

    from n2s.sc_template import ladder_placement, phase_label_nets
    from probe.m3.drawing import draw
    ctx = _ctx(DCDC)
    cfg = replace(ctx.cfg, coaxial=True, label_port="keep", port_bar=True, rail_bus=True, port_outward=True,
                  inv_cols=True, glyphs=True, mirror_face=True, port_tap=True, sc_ladder=True)
    sch, rung, ok, _ = draw(ctx, ladder_placement(ctx), phase_label_nets(ctx.c), cfg)
    assert ok and rung == 0
    devs = {i.dev: i for i in sch.insts.values() if i.role == "device"}
    assert {d for d, i in devs.items() if i.flipV} == {"xp0", "xp3", "xp5", "xp1"}
    for d in ("xp0", "xp1", "xp2", "xp3", "xp4", "xp5", "xn0"):        # no drain / source pin swap
        assert devs[d].pin_map["d"] == "d" and devs[d].pin_map["s"] == "s", d
    # the ladder reads left to right: input switch left of the first rung, output switch right of the last
    x = {d: i.x + i.sym.w / 2 for d, i in devs.items()}
    assert x["xp0"] < x["c0"] < x["xp1"] < x["c1"] < x["xp2"]
    y = {d: i.y + i.sym.h / 2 for d, i in devs.items()}
    assert y["xp0"] == y["xp3"] == y["xp5"] < y["c0"] == y["c1"] < y["xp4"] == y["xn0"]
