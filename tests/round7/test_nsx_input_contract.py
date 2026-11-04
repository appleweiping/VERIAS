"""A069: scoped leaf-value round trips and proven native PDK resistor type cards.

SKY130 metal-R identity comes from primitive-library ce7e41ed298100b3974fb47c601ac8eadef50c4e,
models/sky130_fd_pr__model__r+c.model.spice:136..141. These tests do not assign its numerical model.
"""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace as NS

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/r7_nsx"))

from make_inputs import deck_text, diff_sig, signature
from n2s.datasets import load_spice_top
from n2s.netlist import parse_top
from n2s.pdk import to_primitive_spice
from n2s.semantics import effective_params


HIERARCHY = """* Scoped MOS/capacitor values, mirroring the authorized sample2 failure
.model sg13_lv_nmos nmos
.subckt stacked d g s w_n=1u l_n=1u ng_n=1 m_n=1 cs=100f
M1 d g s s sg13_lv_nmos w=w_n l=l_n/2 ng=ng_n m=m_n
C1 d s cs
.ends stacked
.subckt mid d g s outer_w=3u outer_l=6u cval=1p
Xchild d g s stacked w_n=outer_w l_n=outer_l ng_n=2 m_n=3 cs=cval
.ends mid
.subckt top a b s
Xleft a b s mid outer_w=20u outer_l=20u cval=1.8p
Xright b a s mid outer_w=5u outer_l=8u cval=2.1p
.ends top
.end
"""


def test_nested_scoped_parameters_round_trip_effectively_without_mutating_expression_provenance():
    source = parse_top(HIERARCHY, "top", profile="r3", title=True, dialect="ngspice")
    before = [(dict(d.params_raw), dict(d.param_scope), set(d.specialized_params)) for d in source.devices]
    mos = [d for d in source.devices if d.kind == "nmos"]
    assert {d.params_raw["l"] for d in mos} == {"l_n/2"}
    assert {effective_params(d)["l"] for d in mos} == {"0.000010", "0.000004"}
    text = deck_text(source, source.interface.ports)
    restored = load_spice_top(text, "top", profile="r3")
    assert diff_sig(signature(source), signature(restored)) == []
    assert before == [(d.params_raw, d.param_scope, d.specialized_params) for d in source.devices]
    changed = text.replace("l=0.000010", "l=0.000020", 1)
    assert changed != text
    mutant = load_spice_top(changed, "top", profile="r3")
    issues = diff_sig(signature(source), signature(mutant))
    assert len(issues) == 1 and ".l:" in issues[0]


def test_unresolved_expression_is_preserved_and_renaming_it_remains_a_mismatch():
    source = parse_top("R1 out 0 {external_r}\n", "unresolved", profile="r3", title=False)
    assert source.devices[0].params_raw["value"] == "{external_r}"
    text = deck_text(source, [])
    back = load_spice_top(text, "top", profile="r3")
    assert diff_sig(signature(source), signature(back)) == []
    changed = load_spice_top(text.replace("external_r", "different_r"), "top", profile="r3")
    assert diff_sig(signature(source), signature(changed))


@pytest.mark.parametrize("suffix", ["l1", "m1", "m2", "m3", "m4", "m5"])
def test_proven_native_metal_resistor_keeps_two_pins_raw_units_and_multiplicity(suffix):
    model = "sky130_fd_pr__res_generic_" + suffix
    line1 = f"R1 net3 net2 {model} W=1 L=1000 m=1"
    line2 = f"R2 vss net10 {model} W=1 L=200 m=1"
    text = "* native resistor\n.subckt CELL net3 net2 vss net10\n" + line1 + "\n" + line2 + "\n.ends CELL\n.end\n"
    converted, report = to_primitive_spice(text, "sky130A")
    assert converted.count(f".model {model} r") == 1
    assert line1 in converted and line2 in converted
    assert report["native_resistor_type_declarations"] == {model: "structural_kind_only"}
    source = load_spice_top(converted, "CELL", profile="r3")
    assert len(source.devices) == 2
    assert source.device("R1").pins == {"p": "net3", "n": "net2"}
    assert source.device("R2").pins == {"p": "vss", "n": "net10"}
    assert source.device("R1").params_raw == {"w": "1", "l": "1000", "m": "1"}
    assert all(str(d.model) == model and "value" not in d.params_raw and "b" not in d.pins for d in source.devices)
    restored = load_spice_top(deck_text(source, source.interface.ports), "top", profile="r3")
    assert diff_sig(signature(source), signature(restored)) == []


def test_numeric_parameter_valued_and_existing_model_resistors_are_unchanged():
    model = "sky130_fd_pr__res_generic_l1"
    for text in (f".param {model} = 10k\nR1 a b {model}\n",
                 f".model {model} r rsh=12.2 tc1=0.003\nR1 a b {model} w=1 l=200\n",
                 "R1 a b 10k\n", ".param rb=10k\nR1 a b rb\n"):
        converted, report = to_primitive_spice(text, "sky130")
        assert converted == text
        assert "native_resistor_type_declarations" not in report


@pytest.mark.parametrize("line", [
    "R1 a b sky130_fd_pr__res_unregistered w=1 l=2",
    "R1 a b sky130_fd_pr__res_generic_imaginary w=1 l=2",
    "R1 a b rhigh w=1 l=2",  # registered resistor wrapper does not establish a native two-terminal R model
    "R1 a b sky130_fd_pr__nfet_01v8 w=1 l=2",
    "C1 a b sky130_fd_pr__res_generic_l1 w=1 l=2",
])
def test_unknown_or_incompatible_native_forms_are_not_given_guessed_model_cards(line):
    converted, report = to_primitive_spice(line + "\n", "sky130")
    assert converted == line + "\n"
    assert "native_resistor_type_declarations" not in report
    with pytest.raises(ValueError):
        load_spice_top(converted, "bad", profile="r3", title=False)


def test_registry_kind_must_agree_with_the_proven_native_model(monkeypatch):
    import n2s.wpi.pdk as module
    monkeypatch.setattr(module, "rule_for", lambda *a: NS(prim="cap"))
    text = "R1 a b sky130_fd_pr__res_generic_l1 w=1 l=2\n"
    converted, report = module.to_primitive_spice(text, "sky130")
    assert converted == text and "native_resistor_type_declarations" not in report


def test_control_block_declaration_is_not_a_netlist_model_or_parameter():
    text = ("* model must be declared in circuit scope\n.control\n"
            ".param sky130_fd_pr__res_generic_l1=7\n.endc\n"
            "R1 a b sky130_fd_pr__res_generic_l1 w=1 l=2\n")
    converted, report = to_primitive_spice(text, "sky130")
    assert ".model sky130_fd_pr__res_generic_l1 r" in converted
    assert report["native_resistor_type_declarations"]
