"""LLM_SPEC R9 / R8: the learned-convention keys of the house-rule batch (scripts/r7/learn_conventions.py: per source
dataset, hold-out families excluded) and the brief additions that pass the dev precision check (n2s.studio.brief2 R8
items: common-gate pairs, stage bridges, switching-converter power trains, the drawn-mirrored rates). No model calls."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import load_design  # noqa: E402
from n2s.studio import brief as B  # noqa: E402
from n2s.studio import brief2 as B2  # noqa: E402

KNOW = ROOT / "src/n2s/studio/knowledge"


def _lc():
    spec = importlib.util.spec_from_file_location("r7_learn_conventions", ROOT / "scripts/r7/learn_conventions.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ============================================================================ R9: the learned keys
def test_r9_keys_are_learned_per_source_dataset():
    conv = json.loads((KNOW / "learned_conventions.json").read_text())
    r, c = conv["rates"], conv["categorical"]
    for key in ("clocked_pass_horizontal", "cascode_same_col@series", "cascode_same_col@shared",
                "mirror_level@distribution", "mirror_level@one_output", "latch_stacked", "bandgap_core_left",
                "ldo_two_or_more_bands", "gate_port_nearest_edge", "sym_inward@shared_gate",
                "sympair_level_mirrored@gate", "bridge1_beside_stage", "converter_hyp_type_ok",
                "converter_inductor_horizontal", "mirror_mirrored@high|one", "twoterm_rail_end_outward"):
        assert key in r and r[key]["n"] > 0 and r[key]["by_dataset"], key
    for key in ("latch_position", "bandgap_core_third", "ldo_bands", "ldo_pass_position", "cap_array_axis",
                "gate_port_side"):
        assert key in c and c[key]["n"] > 0 and c[key]["by_dataset"], key
    # the type rules not written (no side above about 70% across sources): the bandgap core side is AnalogGenie style
    bg = c["bandgap_core_third"]["by_dataset"]
    assert bg["analoggenie"]["rates"]["left"] > 0.7 and bg["analogretriever"]["rates"].get("left", 0) < 0.3
    assert r["latch_stacked"]["rate"] < 0.7 and c["ldo_bands"]["rates"]["1"] > 0.7


def test_house_batch_helpers():
    lc = _lc()
    cen = {"a": (0.0, 0.0), "b": (1.0, 0.0), "c": (0.0, 1.0), "d": (0.0, 4.0)}
    assert lc.bands(cen, 1.0) == 2                     # rows at 0, 1 and 4: a gap of 3 pitches starts a band
    assert lc.position(["d"], ["a", "b"], cen, 1.0) == "below"
    assert lc.position(["b"], ["a"], cen, 1.0) == "right"
    assert lc.position(["a"], ["a"], cen, 1.0) == "same"


def test_mirror_kind_separates_distribution_from_local():
    lc = _lc()
    deck = """.subckt bias VDD VSS ib out1 out2 inp inn
MR ib ib VSS VSS nmos
M1 t ib VSS VSS nmos
M2 out2 ib VSS VSS nmos
MA x inp t VSS nmos
MB y inn t VSS nmos
MC out1 x VDD VDD pmos
MD out2 y VDD VDD pmos
ML out2 g VDD VDD pmos
.ends bias
"""
    c = load_design(deck, "bias", flatten=False)
    S = B.structures(c, B.recognize(c))
    by = {d.name: d for d in c.devices}
    mir = [s for s in S if s["type"] == "mirror" and s["roles"]["reference"] == "MR"]
    assert mir and lc.mirror_kind(mir[0], S, by) == "distribution"     # the tail of the pair, the output stage
    one = dict(mir[0], roles={"reference": "MR", "outputs": ["M1"]})
    assert lc.mirror_kind(one, S, by) == "one_output"


# ============================================================================ R8: the brief additions
FOLDED = """.subckt fc VDD VSS vinp vinn vout vb1 vb2
M1 x vinp t VSS nmos
M2 y vinn t VSS nmos
M0 t vb1 VSS VSS nmos
M3 x vb2 VDD VDD pmos
M4 y vb2 VDD VDD pmos
M5 xo vcas x VDD pmos
M6 vout vcas y VDD pmos
M7 xo xo VSS VSS nmos
M8 vout xo VSS VSS nmos
VC vcas VSS 1
.ends fc
"""
MILLER = """.subckt two VDD VSS vinp vinn vout vb
M1 x vinp t VSS nmos
M2 o1 vinn t VSS nmos
M0 t vb VSS VSS nmos
M3 x x VDD VDD pmos
M4 o1 x VDD VDD pmos
M6 vout o1 VDD VDD pmos
M7 vout vb VSS VSS nmos
CC o1 vout 1p
.ends two
"""
BUCK = """.subckt buck VIN VSS VOUT dh dl
MH sw dh VIN VIN pmos
ML sw dl VSS VSS nmos
L1 sw VOUT 1u
CO VOUT VSS 10u
RL VOUT VSS 10
.ends buck
"""
LCVCO = """.subckt vco VDD VSS outp outn vt
M1 outp outn tail VSS nmos
M2 outn outp tail VSS nmos
L1 outp outn 1n
C1 outp VSS 1p
C2 outn VSS 1p
M0 tail vt VSS VSS nmos
.ends vco
"""


def _conv(**rates):
    base = {"sympair_level_mirrored@gate": 0.79, "bridge1_beside_stage": 0.96, "converter_hyp_type_ok": 0.88,
            "converter_inductor_horizontal": 0.91, "mirror_mirrored": 0.79, "mirror_load_mirrored": 0.84}
    base.update(rates)
    return {"rates": {k: {"rate": v, "n": 500, "k": int(500 * v)} for k, v in base.items()}}


def test_symmetric_pairs_lists_common_gate_pairs_once():
    c = load_design(FOLDED, "fc", flatten=False)
    S = B.brief_data(c)["structures"]
    sp = B2.symmetric_pairs(c, S)
    rel = {(e["a"], e["b"]): e["relation"] for e in sp}
    assert rel.get(("M5", "M6")) == "gate"                       # the cascodes on vcas: one shared gate net only
    assert ("M3", "M4") not in rel                               # the pair's load: already a brief structure
    assert ("M1", "M2") not in rel                                            # the diff pair is a brief structure
    assert all(len({e["a"], e["b"]}) == 2 for e in sp)


def test_brief_lists_r8_items_only_when_they_pass_the_precision_check():
    c = load_design(FOLDED, "fc", flatten=False)
    t = B2.brief(c, conv=_conv())
    assert "common-gate pairs" in t and "M5/M6 (vcas)" in t and "in 79% of dev cases" in t
    t_low = B2.brief(c, conv=_conv(**{"sympair_level_mirrored@gate": 0.66}))
    assert "common-gate pairs" not in t_low
    # r8=False: the brief as R5 defined it (no R8 item, no R8 legend statement)
    t_r5 = B2.brief(c, conv=_conv(), r8=False)
    assert "common-gate pairs" not in t_r5 and "as mirror images" not in t_r5 and "as mirror images" in t_low


def test_brief_names_a_stage_bridge_without_an_orientation_cue():
    c = load_design(MILLER, "two", flatten=False)
    D = B.brief_data(c)
    br = B2.bridging_passives(c, D)
    assert [(e["device"], e["stage"]) for e in br] == [("CC", "M6")]
    t = B2.brief(c, conv=_conv())
    assert "stage bridge: cap CC joins the gate and the drain of M6" in t and "within 1.5 device pitches" in t
    assert "horizontal" not in t.split("stage bridge:")[1].split("\n## ")[0]
    assert "stage bridge" not in B2.brief(c, conv=_conv(bridge1_beside_stage=0.6))


def test_converter_hypothesis_needs_a_half_bridge():
    buck = load_design(BUCK, "buck", flatten=False)
    tr = B2.converter_trains(buck)
    assert len(tr) == 1 and tr[0]["inductor"] == "L1" and set(tr[0]["switches"]) == {"MH", "ML"}
    assert tr[0]["order"] == "switch-inductor-output" and tr[0]["output"] == ["CO"]
    t = B2.brief(buck, conv=_conv())
    assert "switching converter: the power train switch node sw" in t and "inductor lying horizontal in 91%" in t
    assert "switching converter" not in B2.brief(buck, conv=_conv(converter_hyp_type_ok=0.5))
    # an LC oscillator's cross-coupled pair on the inductor is no half bridge
    assert B2.converter_trains(load_design(LCVCO, "vco", flatten=False)) == []


def test_converter_hypothesis_skips_coupled_windings():
    """Merge review finding 2: on K-card decks the R8 converter hypothesis named a transformer winding as the
    power-train inductor ("inductor lying horizontal"), beside the K facts' transformer; a winding is never one."""
    xfmr = load_design(BUCK.replace("RL VOUT VSS 10", "RL VOUT VSS 10\nL2 a VSS 1u\nRA a VSS 1k\nK1 L1 l2 1"),
                       "buck", flatten=False)
    assert B2.converter_trains(xfmr) == []                   # L1 is a winding of K1 (names case-insensitive)
    assert "switching converter" not in B2.brief(xfmr, conv=_conv())


def test_mirror_mirrored_statement_is_left_out_below_its_minimum():
    deck = """.subckt m VDD VSS ib o1
MR ib ib VSS VSS nmos
M1 o1 ib VSS VSS nmos
.ends m
"""
    c = load_design(deck, "m", flatten=False)
    conv = _conv()
    conv["rates"]["brief_mirror_one_row"] = {"rate": 0.9, "n": 900}
    assert "reference and each output as mirror images 79%" in B2.brief(c, conv=conv)
    conv["rates"]["mirror_mirrored"] = {"rate": 0.61, "n": 900}
    assert "as mirror images" not in B2.brief(c, conv=conv) and "in one row 90%" in B2.brief(c, conv=conv)
