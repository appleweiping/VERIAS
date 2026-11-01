"""Round 6 (easier ALIGN pairs, ngspice): primitive-cell template, vertical pins, body-tied MOS glyph, logic block beside
a transistor core, series-column stacking, xschem passive model words, the new pair inputs and the ngspice harness.
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
import os
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "prim_dp.sp").exists(), reason="round-6 inputs not built")
PRIMS = ["prim_switch", "prim_dcl", "prim_dp", "prim_ccp_s", "prim_ccp", "prim_cm", "prim_cmfb", "prim_cmc",
         "prim_cmc_s", "prim_ls", "prim_dummy", "prim_dummy1", "prim_decap"]


def _ctx(name):
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    return arrangement_context(load_item(INPUTS / f"{name}.sp"), seed_block=0)


@need
def test_new_pair_inputs_parse():
    from run_align_deepseek import load_item
    for name in PRIMS + ["cdb_lfa_comparator_clocked_alt"]:
        c = load_item(INPUTS / f"{name}.sp")["circuit"]
        assert c.devices, name
    a = (INPUTS / "cdb_lfa_comparator_clocked.sp").read_text().splitlines()
    b = (INPUTS / "cdb_lfa_comparator_clocked_alt.sp").read_text().splitlines()
    strip = lambda ls: [x for x in ls if not x.startswith(("//", "*"))]     # noqa: E731 - headers differ only
    assert strip(a) == strip(b)


@need
@pytest.mark.parametrize("name,mode,facing,left", [
    ("prim_switch", "single", None, "M1"), ("prim_dp", "pair", "out", "M1"), ("prim_cm", "pair", "in", "M1"),
    ("prim_cmc", "pair", "in", "M1"), ("prim_ccp_s", "pair", "in", "M1"), ("prim_cmfb", "pair", "in", "M0"),
    ("prim_ls", "pair", "in", "M0")])
def test_cell_template(name, mode, facing, left):
    from n2s.cell_template import detect, placement
    ctx = _ctx(name)
    st = detect(ctx.c)
    assert st["mode"] == mode and st["facing"] == facing and st["devices"][0] == left
    pl = placement(ctx)
    assert pl.status == "CELL_TEMPLATE" and pl.port_vertical and pl.col[left] == 0
    if mode == "pair":
        a, b = st["devices"]
        assert pl.row[a] == pl.row[b] and pl.flipH[a] != pl.flipH[b]
        assert pl.flipH[a] == (facing == "in")          # gates toward the axis, or outward (differential pair)


def test_cell_template_rejects_circuits_with_rails_or_three_devices():
    from n2s.cell_template import detect
    from n2s.netlist import parse_top
    c = parse_top(".subckt t d g vss\nm1 d g vss vss nmos\n.ends t\n", "t", profile="r3", title=False)
    assert detect(c) is None                            # a declared ground: a circuit, not a primitive cell
    c = parse_top(".subckt t a b c d\nm1 a b c c nmos\nm2 b a c c nmos\nm3 d a c c nmos\n.ends t\n", "t",
                  profile="r3", title=False)
    assert detect(c) is None
    c = parse_top(".subckt t d g1 g2 s\nm1 d g1 x x nmos\nm2 x g2 s s nmos\n.ends t\n", "t", profile="r3", title=False)
    assert detect(c)["mode"] == "stack"


def test_body_tied_glyph_and_vertical_pins_are_registered():
    from n2s.binding import PORT_SHAPES, shape_kind
    from n2s.symbols import LIB
    for k in ("nmos", "pmos"):
        s = LIB[f"{k}_lt3"]
        assert set(s.pins) == {"d", "g", "s"} and s.pins == LIB[f"{k}3"].pins and shape_kind(s.name) == k
    assert PORT_SHAPES["port_up"] is None and PORT_SHAPES["port_down"] is None
    assert LIB["port_up"].pins["t"] == (5, 10) and LIB["port_down"].pins["t"] == (5, 0)


def test_choose_symbol_body_source():
    from n2s.netlist import parse_top
    from n2s.place import DevInfo
    from n2s.realize import choose_symbol
    c = parse_top(".subckt t d g s\nm1 d g s s nmos\n.ends t\n", "t", profile="r3", title=False)
    d = c.devices[0]
    rails = {"gnd": [], "vdd": []}
    sym, pm = choose_symbol(d, DevInfo("m1", "nmos", "d", "s"), rails, bulk_rule="implied_bulk", planned={},
                            body_source=True)
    assert sym.name == "nmos_lt3" and "b" not in pm and pm["s"] == "s"
    sym, _ = choose_symbol(d, DevInfo("m1", "nmos", "s", "d"), rails, bulk_rule="implied_bulk", planned={},
                           body_source=True)
    assert sym.name == "nmos4"                          # drawn upside down: the source pin would not be the source
    sym, _ = choose_symbol(d, DevInfo("m1", "nmos", "d", "s"), rails, bulk_rule="implied_bulk", planned={})
    assert sym.name == "nmos4"                          # off by default (only primitive cells use it today)


@need
def test_logic_block_beside_core():
    from n2s.intent import rule_intent
    from n2s.logic_template import block_beside, glyph_gates
    from n2s.place import Placement
    ctx = _ctx("cdb_lfa_comparator_clocked")
    gates = glyph_gates(ctx.c)
    assert set(gates) == {"I0", "I1"}
    assert rule_intent(ctx, "r5").split_nets == ["OUT", "OUTP"]
    core = [d.name for d in ctx.c.devices if d.name not in gates]
    pl = Placement(row={d: i % 3 for i, d in enumerate(core)} | {"I0": 0, "I1": 1},
                   col={d: i // 3 for i, d in enumerate(core)} | {"I0": 1, "I1": 1},
                   flipH={d.name: False for d in ctx.c.devices}, info=dict(ctx.infos), status="OPTIMAL")
    out = block_beside(ctx, pl)
    assert set(out.split_nets) == {"OUT", "OUTP"} and min(out.col[g] for g in gates) > max(out.col[d] for d in core)
    assert out.row["I0"] != out.row["I1"] and out.col["I0"] == out.col["I1"]
    assert glyph_gates(_ctx("cdb_lfa_non_overlapping_clock_generator").c) is None    # gates only: logic template


def test_designer_cost_split_nets():
    from n2s.designer_fidelity import Layout
    from n2s.designer_objective import designer_cost_layout
    from n2s.intent import Intent
    from n2s.schematic import Inst, Schematic
    from n2s.symbols import LIB

    def sch_with(n):
        s = Schematic(name="t")
        for i in range(n):
            s.add(Inst(id=f"l{i}", sym=LIB["port"], x=10 * i, y=0, role="netlabel", net="OUT", label="OUT"))
        return s
    lay = Layout(centers={"a": (0.0, 0.0), "b": (100.0, 0.0)})
    it = Intent(split_nets=["OUT"])
    cost = lambda n: designer_cost_layout(lay, it, {}, sch_with(n))       # noqa: E731
    assert cost(2)["Lw_sig"] == 0 and cost(2)["label_wired"] == 0          # one name per block: as intended
    assert cost(5)["Lw_sig"] == 3                                          # extra names cost as usual
    assert cost(0)["label_wired"] == 1                                     # one wire through both blocks: missed


def test_series_cols_is_part_of_the_leaf_key():
    from probe.m3.place import LeafSpec
    a = LeafSpec(members=("m1", "m2"))
    b = LeafSpec(members=("m1", "m2"), series_cols=True)
    assert a.key("x") != b.key("x") and a.key("x") == LeafSpec(members=("m1", "m2")).key("x")


def test_xschem_keeps_model_word_of_two_pin_passives():
    from n2s.eda.xschem import _keeps_model
    from n2s.netlist import parse_top
    c = parse_top(".subckt t a b\nxr0 a b resistor l=6e-6 w=1e-6\nr1 a b 1k\n.ends t\n", "t", profile="r3", title=False)
    by = {d.name.lower(): d for d in c.devices}
    from n2s.eda.spice_out import _model_text
    assert _keeps_model(by["xr0"], "res", _model_text(by["xr0"]))
    assert not _keeps_model(by["r1"], "res", _model_text(by["r1"]))


NGSPICE = os.environ.get("N2S_NGSPICE") or shutil.which("ngspice")


@pytest.mark.skipif(not NGSPICE, reason="ngspice not available")
def test_ngspice_harness_detects_a_moved_terminal(tmp_path):
    import copy
    import r6_ngspice_check as N
    deck = (".subckt t vin vout vdd vss\nm1 vout vin vss vss nmos w=1u l=0.1u\nm2 vout vout vdd vdd pmos w=2u l=0.1u\n"
            "c1 vout vss 10f\n.ends t\n")
    side = N.side_netlist(deck)
    vecs, ac = N.vectors(side["ports"], 0)
    sim = N.simulate(side["ports"], side["prims"], vecs, ac, tmp_path, "a")
    same = N.compare(side["prims"], side["prims"], side["ports"], side["ports"], sim, sim)
    assert same["ok"]
    bad = copy.deepcopy(side["prims"])
    next(p for p in bad if p.name == "m2").nodes[1] = "vin"              # gate of m2 moved to vin
    sim2 = N.simulate(side["ports"], bad, vecs, ac, tmp_path, "b")
    assert not N.compare(side["prims"], bad, side["ports"], side["ports"], sim, sim2)["ok"]
    swap = copy.deepcopy(side["prims"])
    p1 = next(p for p in swap if p.name == "m1")
    p1.nodes[0], p1.nodes[2] = p1.nodes[2], p1.nodes[0]                  # drain / source swap: the same device
    sim3 = N.simulate(side["ports"], swap, vecs, ac, tmp_path, "c")
    assert N.compare(side["prims"], swap, side["ports"], side["ports"], sim, sim3)["ok"]


def test_ngspice_reader_dialects():
    import r6_ngspice_check as N
    assert N.number("1.5M", "spectre") == 1.5e6 and N.number("1.5M", "spice") == 1.5e-3
    assert N.number("2meg", "spice") == pytest.approx(2e6) and N.number("48f", "spice") == pytest.approx(48e-15)
    dk = N.read_deck("simulator lang=spectre\nsubckt a x y\nR0 (x y) resistor r=1k\nM1 (x y x x) nmos w=1u l=1u\n"
                     "ends a\n")
    ports, prims, unsup, unres = N.flatten(dk, "a")
    assert ports == ["x", "y"] and not unsup and {p.kind for p in prims} == {"res", "mos"}
    assert next(p for p in prims if p.kind == "res").values["R"] == 1000.0


@need
def test_output_ports_tapped_between_stacked_devices():
    """voutn / voutp of a telescopic OTA leave the middle of the wire between the two stacked transistors"""
    from dataclasses import replace
    from n2s.config import profile
    from n2s.netlist import rail_context
    from n2s.realize import realize
    from probe.m3 import hierarchy as H
    from probe.m3.drawing import PITCH_LADDER
    from probe.m3.place import make_state, placement
    ctx = _ctx("ex_telescopic_ota")
    cfg = replace(ctx.cfg, port_outward=True, port_tap=True)
    st = make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, ctx.seed_block, ctx.cache, cfg)
    pl, _, _ = placement(ctx, st, cfg)
    rep = {"port_outward": True, "port_tap": True, "port_bar": True}
    with rail_context(ctx.rm.supply, ctx.rm.ground):
        sch = realize(ctx.c, pl, ctx.st, label_nets=set(), pitch=PITCH_LADDER[0], route_kw={"rrr_iters": 4},
                      cfg=profile("r3").replace(containers="off").replace(representation=rep))
    assert {"voutn", "voutp"} <= set(sch.meta.get("port_taps", []))


def test_logic_block_only_for_a_sink_network():
    """gates whose outputs drive transistors (charge-pump style switch drivers) stay with the devices they drive"""
    from n2s.logic_template import glyph_gates
    from n2s.netlist import parse_top
    lib = (".subckt NOR GND VDD VIN1 VIN2 VOUT\nM0 VOUT VIN1 GND GND nmos\nM1 VOUT VIN2 GND GND nmos\n"
           "M3 VOUT VIN1 net14 VDD pmos\nM2 net14 VIN2 VDD VDD pmos\n.ends NOR\n")
    sink = lib + (".subckt t a b q qb vdd gnd\nm1 a b gnd gnd nmos\nm2 b a gnd gnd nmos\n"
                  "XI0 gnd vdd a qb q NOR\nXI1 gnd vdd b q qb NOR\n.ends t\n")
    drives = sink.replace("m2 b a gnd gnd nmos", "m2 b q gnd gnd nmos")
    for text, want in ((sink, True), (drives, False)):
        c = parse_top("*n2s:keep NOR\n" + text, "t", profile="r3", title=False)
        assert (glyph_gates(c) is not None) == want


def test_ngspice_static_checks_models_sizes_and_multipliers():
    """review findings: a model flavour swap, an nfin change next to w, and a cell multiplier are all seen"""
    import copy
    import r6_ngspice_check as N
    deck = ".subckt t a b g s\nm1 a g s s nch_lvt w=1u l=0.1u nfin=4\nm2 b g s s nch_lvt w=1u l=0.1u nfin=4\n.ends t\n"
    side = N.side_netlist(deck)
    A = side["prims"]
    B = copy.deepcopy(A)
    B[0].model = "nch_hvt"
    assert N.param_issues(A[0], B[0])
    B = copy.deepcopy(A)
    B[1].raw["nfin"] = "8"
    assert N.param_issues(A[1], B[1])
    B = copy.deepcopy(A)
    B[0].raw["m"] = "1"                                  # a default written out is not a difference
    assert not N.param_issues(A[0], B[0])
    hier = ".subckt t a y vdd vss\nx1 a y vdd vss inv m=4\n.ends t\n" \
           ".subckt inv a y vdd vss\nm1 y a vss vss nmos w=1u l=0.1u\n.ends inv\n"   # xschem order: top cell first
    p = N.side_netlist(hier)["prims"][0]
    assert p.values["M"] == 4.0
    assert N.port_map(["vin+", "vin-"], ["vin+", "vin-"]) == {"vin+": "vin+", "vin-": "vin-"}
