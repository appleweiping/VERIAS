"""Round 4: designer fidelity (ALIGN-Ref), intent validation, designer objective, coaxial composition."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / "data/raw/align_reference_schematics/annotations"


# ----------------------------------------------------------------------------------------------- designer fidelity
@pytest.mark.parametrize("circuit", ["telescopic_ota", "high_speed_comparator", "double_tail_sense_amplifier",
                                     "switched_capacitor_filter"])
def test_reference_scores_itself_perfectly(circuit):
    from n2s.designer_fidelity import load_reference, score
    ref = load_reference(REFS / f"{circuit}.json")
    s = score(ref.layout, ref, aligned=True)
    for k in ("tau_x_inv", "tau_y", "ari_row", "ari_col", "pair_recall", "port_side"):
        assert s[k] == pytest.approx(1.0), (k, s[k])
    assert s["DF"] == pytest.approx(1.0)


def test_mirror_image_is_free_but_strict_value_is_kept():
    from n2s.designer_fidelity import load_reference, mirror_layout, score
    ref = load_reference(REFS / "telescopic_ota.json")
    s = score(mirror_layout(ref.layout), ref, aligned=True)
    assert s["DF"] == pytest.approx(1.0)
    assert s["mirror_chosen"] is True
    assert s["port_side_strict"] == pytest.approx(0.0)


def test_random_slot_permutation_is_near_chance():
    from n2s.designer_fidelity import content_free, load_reference
    ref = load_reference(REFS / "high_speed_comparator.json")
    cf = content_free(ref, n_random=200, seed=1)
    assert abs(cf["random_slots_tau_y"]) < 0.1
    assert abs(cf["random_slots_ari_row"]) < 0.1
    assert cf["random_slots_DF_pos"] < 0.3


def test_flattened_subckt_children_collapse_to_the_reference_symbol():
    from n2s.designer_fidelity import Layout, align_to_reference, load_reference
    ref = load_reference(REFS / "switched_capacitor_filter.json")
    kids = {f"xi0/m{i}": (100.0 + i, 200.0) for i in range(10)}
    other = {k: v for k, v in ref.layout.centers.items() if k != "xi0"}
    g = align_to_reference(Layout(centers={**other, **kids}), ref)
    assert "xi0" in g.centers and not any(k.startswith("xi0/") for k in g.centers)
    assert g.centers["xi0"] == pytest.approx((104.5, 200.0))


def test_annotations_are_frozen():
    import hashlib
    fz = json.loads((REFS.parent / "FREEZE.json").read_text(encoding="utf-8"))
    for rel, sha in fz["files"].items():
        if rel.startswith("annotations/"):
            assert hashlib.sha256((REFS.parent / rel).read_bytes()).hexdigest() == sha, rel


# ----------------------------------------------------------------------------------------------- intent
def _five_t():
    from n2s.netlist import parse_top
    text = (".subckt five_transistor_ota vbias vss vdd von vin vip\n"
            "mn1 tail vbias vss vss n w=1u l=1u\nmn2 von vin tail vss n w=1u l=1u\n"
            "mn3 vop vip tail vss n w=1u l=1u\nmp4 von vop vdd vdd p w=1u l=1u\nmp5 vop vop vdd vdd p w=1u l=1u\n"
            ".ends five_transistor_ota\n")
    return parse_top(text, "five_transistor_ota", profile="r3", title=False)


def test_intent_validation_drops_and_logs_bad_fields():
    from n2s.intent import validate
    c = _five_t()
    raw = {"rails": {"supply": ["VDD"], "ground": ["vss", "vdd"]},
           "port_roles": {"vin": "signal_in", "bogus": "signal_in", "vop": "nonsense"},
           "groups": [{"id": "G1", "devices": ["mn2", "MN3", "nope"]}, {"id": "G2", "devices": ["mn2", "mp4"]}],
           "pairs": [["mn2", "mn3"], ["mn2", "mp4"], ["mp4", "mp5"]],
           "relations": [["G2", "above", "G1"], ["G1", "sideways", "G2"]],
           "port_sides": {"vin": "left", "vip": "up"}, "label_nets": ["vbias", "vdd"]}
    it = validate(raw, c)
    assert it.supply == [] and it.ground == ["vss"]
    assert it.port_roles == {"vin": "signal_in"}
    assert [g["devices"] for g in it.groups] == [["mn2", "mn3"], ["mp4"]]
    assert it.pairs == [["mn2", "mn3"], ["mp4", "mp5"]]
    assert it.relations == [["G2", "above", "G1"]]
    assert it.port_sides == {"vin": "left"}
    assert it.label_nets == ["vbias"]
    assert any("unknown device" in r for r in it.repairs) and any("bad relation" in r for r in it.repairs)


# ----------------------------------------------------------------------------------------------- designer objective
def test_designer_cost_charges_violations_not_designer_labels():
    from n2s.designer_fidelity import Layout
    from n2s.designer_objective import designer_cost_layout
    from n2s.intent import Intent
    it = Intent(supply=["vdd"], ground=["vss"], pairs=[["a", "b"]], label_nets=["clk"],
                groups=[{"id": "G1", "devices": ["a", "b"]}, {"id": "G2", "devices": ["c"]}],
                relations=[["G2", "above", "G1"]], axis_groups=[["G1"]])
    good = Layout(centers={"a": (0, 100), "b": (200, 100), "c": (100, 0)},
                  pins={"a": {"g": (-20, 100), "d": (20, 70), "s": (20, 130)},
                        "b": {"g": (220, 100), "d": (180, 70), "s": (180, 130)}})
    bad = Layout(centers={"a": (0, 100), "b": (200, 300), "c": (100, 400)},
                 pins={"a": {"g": (-20, 100), "d": (20, 70), "s": (20, 130)},
                       "b": {"g": (180, 300), "d": (220, 270), "s": (220, 330)}})
    rd = {"crossings": 0, "bends": 0}
    g, b = designer_cost_layout(good, it, rd), designer_cost_layout(bad, it, rd)
    assert g["pair_miss"] == 0 and g["rel_miss"] == 0
    assert b["pair_miss"] == 1 and b["rel_miss"] == 1
    assert b["DCO"] > g["DCO"]


# ----------------------------------------------------------------------------------------------- coaxial compose
def test_coaxial_is_off_by_default():
    from probe.m3.config import ProbeConfig
    assert ProbeConfig().coaxial is False


def test_skills_repair_pair_gate_labels_and_differential_sides():
    from n2s.intent import apply_skills, validate
    from n2s.netlist import parse_top
    text = (".subckt tele vbn vinp vinn voutp voutn vdd vss\n"
            "m5 voutn vbn n8 vss n w=1u l=1u\nm6 voutp vbn n9 vss n w=1u l=1u\n"
            "m3 n8 vinp tail vss n w=1u l=1u\nm4 n9 vinn tail vss n w=1u l=1u\n"
            "mt tail vbn vss vss n w=1u l=1u\n.ends tele\n")
    c = parse_top(text, "tele", profile="r3", title=False)
    raw = {"port_roles": {"vinp": "signal_in", "vinn": "signal_in", "clk": "clock"},
           "pairs": [["m3", "m4"], ["m5", "m6"]], "port_sides": {"vinp": "left", "vinn": "left"},
           "label_nets": ["vbn", "n8"]}
    it = apply_skills(validate(raw, c), c)
    assert {it.port_sides["vinp"], it.port_sides["vinn"]} == {"left", "right"}
    assert "vbn" in it.label_nets            # vbn also biases the tail: not a pure pair gate bar
    c2 = parse_top(text.replace("mt tail vbn vss vss", "mt tail vtail vss vss").replace("vbn vinp", "vbn vtail vinp"),
                   "tele", profile="r3", title=False)
    it2 = apply_skills(validate(dict(raw, label_nets=["vbn"]), c2), c2)
    assert it2.label_nets == []
    assert any(r.startswith("skill: S1") for r in it2.repairs)

def test_xschem_export_names_an_unnamed_ground_glyph_as_ground():
    """Round 4 (found by the native check): a draw.io ground glyph with an empty net name is the global ground; the
    xschem writer used to emit it as the label '_' and cut the pin off ground."""
    from n2s.eda.xschem import write_sch
    from n2s.netlist import parse_top
    from n2s.schematic import Inst, Schematic
    from n2s.symbols import LIB
    c = parse_top(".subckt t a\nr1 a 0 1k\n.ends t\n", "t", profile="r3", title=False)
    sch = Schematic("t")
    sch.add(Inst("g1", LIB["gnd"], 0, 100, role="gnd", net=""))
    text = write_sch(sch, c)
    assert "lab=_" not in text and "lab=0" in text