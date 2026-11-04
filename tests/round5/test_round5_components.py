"""Round 5 (ALIGN review) components: Spectre front end, kept standard cells, cell recognition, mirror pairs, port
sides. Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"

SPECTRE_TIA = """subckt tia vin vout vps vgnd
N1 n1 vin vgnd vgnd nmos m=1 l=14n nfin=12 nf=1
N0 vout vin n1 vgnd nmos m=1 l=14n nfin=12 nf=1
P1 n2 vin vps vps pmos m=1 l=14n nfin=12 nf=1
P0 vout vin n2 vps pmos m=1 l=14n nfin=12 nf=1
R0 vin vout resistor r=100
ends tia
"""

SPECTRE_NOR = """// comparator latch
global 0
subckt NOR GND VDD VIN1 VIN2 VOUT
    M0 (VOUT VIN1 GND GND) nmos l=60n w=150.0n
    M1 (VOUT VIN2 GND GND) nmos l=60n w=150.0n
    M3 (VOUT VIN1 net14 VDD) pmos l=60n w=600n
    M2 (net14 VIN2 VDD VDD) pmos l=60n w=600n
ends NOR
subckt top A B Q QB VDD GND
I0 (GND VDD A QB Q) NOR
I1 (GND VDD B Q QB) NOR
ends top
"""


def test_spectre_translation_keeps_names_and_ground():
    from n2s.netlist import parse_top
    from n2s.spice.spectre import looks_like_spectre
    assert looks_like_spectre(SPECTRE_TIA)
    c = parse_top(SPECTRE_TIA, "tia", profile="r3", title=False)
    assert sorted(d.name for d in c.devices) == ["N0", "N1", "P0", "P1", "R0"]      # no element-letter prefix left
    kinds = {d.name: d.kind for d in c.devices}
    assert kinds["N1"] == "nmos" and kinds["P0"] == "pmos" and kinds["R0"] == "res"
    c2 = parse_top(SPECTRE_NOR, "top", profile="r3", title=False)
    assert "GND" in {p.name for p in c2.interface.ports}                          # Spectre: GND is not node 0


def test_keep_pragma_and_cell_recognition():
    from n2s.cell_symbols import symbol_cells
    from n2s.netlist import parse_top
    from n2s.spice.spectre import spectre_to_spice
    cells = symbol_cells(str(spectre_to_spice(SPECTRE_NOR)))
    assert cells["NOR"]["kind"] == "nor" and cells["NOR"]["in"] == ["VIN1", "VIN2"] and cells["NOR"]["out"] == ["VOUT"]
    flat = parse_top(SPECTRE_NOR, "top", profile="r3", title=False)
    assert len(flat.devices) == 8                                                  # flattened without the pragma
    kept = parse_top("*n2s:keep NOR\n" + SPECTRE_NOR, "top", profile="r3", title=False)
    assert sorted((d.name, d.kind, str(getattr(d.model, "text", d.model))) for d in kept.devices) == \
        [("I0", "subckt", "NOR"), ("I1", "subckt", "NOR")]


@pytest.mark.skipif(not (INPUTS / "ex_switched_capacitor_filter.sp").exists(), reason="round-5 inputs not built")
def test_ota_cell_recognised_and_kept():
    from run_align_deepseek import load_item
    c = load_item(INPUTS / "ex_switched_capacitor_filter.sp")["circuit"]
    blocks = [d for d in c.devices if d.kind == "subckt"]
    assert [str(getattr(d.model, "text", d.model)) for d in blocks] == ["telescopic_ota"]
    from n2s.cell_symbols import cell_function
    fn = cell_function([s for k, s in c.subckts.items() if k.lower() == "telescopic_ota"][0])
    assert fn["kind"] == "ota" and fn["in"] == ["vinp", "vinn"]


@pytest.mark.skipif(not (INPUTS / "ex_double_tail_sense_amplifier.sp").exists(), reason="round-5 inputs not built")
def test_mirror_pairs_and_port_sides():
    from n2s.intent import rule_intent
    from n2s.mirror_pairs import detect
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    ctx = arrangement_context(load_item(INPUTS / "ex_double_tail_sense_amplifier.sp"), seed_block=0)
    it = rule_intent(ctx, "r5")
    assert it.port_sides["VIN"] == "left" and it.port_sides["VIP"] == "right"
    assert it.port_sides["VON"] == "left" and it.port_sides["VOP"] == "right"
    det = detect(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground), it.port_roles)
    assert ("MRESET_N", "MRESET_P") in det["pairs"]                               # missed by the recognizer
    ctx2 = arrangement_context(load_item(INPUTS / "ex_telescopic_ota.sp"), seed_block=0)
    it2 = rule_intent(ctx2, "r5")
    assert it2.port_sides["vinp"] == "left" and it2.port_sides["voutn"] == "left"   # the official drawing


def test_glyph_symbols_have_port_ordered_pins():
    from n2s.symbols import LIB, SHAPE_KIND, cell_glyph
    g = cell_glyph("NOR", {"kind": "nor", "in": ["VIN1", "VIN2"], "out": ["VOUT"], "top": ["VDD"], "bottom": ["GND"]},
                   5, ["GND", "VDD", "VIN1", "VIN2", "VOUT"])
    assert list(g.pins) == ["p0", "p1", "p2", "p3", "p4"] and g.name == "sub_NOR_5"
    assert g.pins["p2"][0] == 0 and g.pins["p4"][0] == g.w                      # inputs left, output right
    for name in ("nmos_sw3", "pmos_sw4", "res_b_v", "ind_ct_b_v"):
        assert name in LIB and SHAPE_KIND[name] in ("nmos", "pmos", "res", "ind")
