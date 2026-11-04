"""Merge integration: retain Spectre source identities and actual native boundaries."""
from decimal import Decimal
import copy
import os
import shutil
import xml.etree.ElementTree as ET

import pytest

from n2s.netlist import parse_netlist, parse_top
from n2s.spice.spectre import spectre_to_spice


@pytest.mark.parametrize("body,reason", [
    ("parameters A=1k a=2k\nR1 (vin vout) resistor r=A\nR2 (vout 0) resistor r=a", "parameter case collision"),
    ("parameters A=1k\nR1 (vin 0) resistor r=a", "parameter reference"),
    ("R1 (VIN vin) resistor r=1k", "node case collision"),
    ("M1 (d g 0 0) nmos w=1u l=1u\nm1 (d g 0 0) nmos w=2u l=1u", "instance case collision"),
    ("model NMOD nmos\nmodel nmod pmos\nM1 (d g 0 0) NMOD", "model case collision"),
    ("model NMOD nmos\nM1 (d g 0 0) nmod", "model reference"),
])
def test_automatic_spectre_conversion_rejects_source_case_loss(body, reason):
    with pytest.raises(ValueError, match=reason) as exc:
        parse_netlist("simulator lang=spectre\nparameters guard=1\n" + body + "\n",
                      profile="r3", file="source.scs")
    assert "source.scs:" in str(exc.value)


@pytest.mark.parametrize("value", ["1c", "25%", "{1M+1}", "{1c+1}", "1Meg"])
def test_unsupported_value_conversion_is_not_a_numerical_pass(value):
    with pytest.raises(ValueError, match="numeric dialect ambiguity") as exc:
        parse_netlist(f"parameters r0={value}\nR1 (vin 0) resistor r=r0\n", profile="r3", file="values.scs")
    assert "values.scs:1:" in str(exc.value)


def test_literal_mega_conversion_parameter_default_and_gain_keep_values():
    source = ("parameters r0=1M\nsubckt dut vin out scale=1M\n"
              "R1 (vin out) resistor r=r0\nE1 (out 0 vin 0) vcvs gain=1M\nends dut\n")
    circuit = parse_top(source, "dut", top="dut", profile="r3", file="mega.scs")
    assert circuit.device("R1").params["r"].value == Decimal("1e6")
    assert circuit.device("E1").params["value"].value == Decimal("1e6")
    audit = circuit.meta["spectre_translation"]
    assert audit["source_text"] == source
    assert audit["source_dialect"] == "spectre"
    assert [r["raw"] for r in audit["source_trace"]] == source.splitlines()


@pytest.mark.parametrize("expression", ["abs(r0)", "{abs(r0)}", "abs(abs(r0))", "'abs(r0) + 1'"])
def test_spectre_function_value_group_is_never_dropped(expression):
    source = f"parameters r0=-1\nR1 (vin 0) resistor r={expression}\n"
    translated = spectre_to_spice(source)
    assert "r=" + expression in translated
    circuit = parse_netlist(source, profile="r3")
    assert circuit.device("R1").params["r"].value == Decimal(2 if "+ 1" in expression else 1)
    assert circuit.ledger.complete


def test_parenthesized_parameter_default_and_spaced_assignment_survive():
    source = "subckt dut vin out mf=(1)\nR1 (vin out) resistor r = (mf + 2)\nends dut\n"
    circuit = parse_top(source, "dut", top="dut", profile="r3")
    assert circuit.device("R1").params["r"].value == Decimal(3)


def test_spice_case_rules_are_not_reclassified_as_spectre():
    source = ".param A=1k a=2k\nR1 VIN vin A\nR2 vin 0 a\n"
    circuit = parse_netlist(source, profile="r3", title=False)
    assert circuit.device("R1").params["value"].value == Decimal("2000")
    assert "spectre_translation" not in circuit.meta
    mixed = "parameters r0=1k\nsimulator lang=spice\n" + source
    assert len(parse_netlist(mixed, profile="r3", title=False).devices) == 2


def test_direct_spectre_instance_frontend_retains_its_case_semantics():
    # This existing frontend path needs no SPICE translation or case-fold guard.
    source = "simulator lang=spectre\nM1 (VIN vin 0 0) nmos w=1u l=1u\nm1 (vin VIN 0 0) nmos w=2u l=1u\n"
    circuit = parse_netlist(source, profile="r3", title=False)
    assert {d.name for d in circuit.devices} == {"M1", "m1"}
    assert {"VIN", "vin"} <= set(circuit.nets())
    assert "spectre_translation" not in circuit.meta


@pytest.mark.parametrize("excluded", ['include "missing.scs"', "analysis tran stop=1n", "save vin"])
def test_strict_spectre_never_silently_excludes_source_statements(excluded):
    source = f"parameters r0=1k\nR1 (vin 0) resistor r=r0\n{excluded}\n"
    with pytest.raises(ValueError, match="Unsupported Spectre statements"):
        parse_netlist(source, profile="r3", file="excluded.scs")
    circuit = parse_netlist(source, profile="r3", strict=False, file="excluded.scs")
    assert not circuit.ledger.complete
    assert circuit.ledger.rejected()[0].raw == excluded
    assert circuit.meta["spectre_translation"]["excluded_statements"] == [{"line": 3, "raw": excluded}]


def test_unknown_four_terminal_master_is_not_guessed_as_a_mos():
    circuit = parse_netlist("parameters k=1\nZ1 (a b c d) mystery k=k\n", profile="r3", registry=False)
    assert circuit.device("Z1").kind == "subckt"
    assert circuit.device("Z1").model.text == "mystery"


def test_declared_model_and_registered_mos_still_translate():
    declared = parse_netlist("model custom nmos\nZ1 (d g 0 0) custom w=1u l=1u\n", profile="r3")
    assert declared.device("Z1").kind == "nmos"
    assert declared.device("Z1").model.text == "custom"
    registry = lambda model: ("pmos", ("d", "g", "s", "b"), 0) if model == "registered" else None
    registered = parse_netlist("parameters k=1\nZ1 (d g s b) registered w=1u l=1u\n", profile="r3", registry=registry)
    assert registered.device("Z1").kind == "pmos"


def test_unconverted_waveform_is_blocked_and_controlled_source_attributes_survive():
    with pytest.raises(ValueError, match="unsupported Spectre source type"):
        parse_netlist("parameters x=1\nV1 (vin 0) vsource type=pulse val0=0 val1=1 period=1n\n", profile="r3")
    circuit = parse_netlist("parameters x=1\nE1 (out 0 vin 0) vcvs gain=2 tc1=3\n", profile="r3")
    assert circuit.device("E1").params["value"].value == Decimal(2)
    assert circuit.device("E1").params["tc1"].value == Decimal(3)


def test_r2_rejects_new_nondefault_parser_options_instead_of_ignoring_them():
    with pytest.raises(ValueError, match="ground_aliases"):
        parse_netlist("R1 a 0 1k\n", profile="r2", ground_aliases=False)


def test_r2_hierarchical_local_ground_like_names_remain_isolated():
    source = ".subckt unit p\nR1 p vss_ota 1k\n.ends unit\nX1 a unit\nX2 b unit\n"
    circuit = parse_netlist(source, profile="r2", flatten=True)
    assert circuit.device("X1.R1").pins["n"] == "X1.vss_ota"
    assert circuit.device("X2.R1").pins["n"] == "X2.vss_ota"
    assert circuit.ground_nets() == []


def test_custom_label_anchor_and_text_side_follow_the_actual_pin():
    from n2s.drawio import to_drawio, read_drawio
    from n2s.schematic import Schematic, Inst
    from n2s.symbols import Symbol
    drawing = Schematic("custom-anchor")
    drawing.add(Inst("label", Symbol("netlabel", 40, 10, {"t": (40, 0)}, []), 100, 200,
                     role="netlabel", net="node", label="node"))
    for reflected in (False, True):
        drawing.insts["label"].flipH = reflected
        expected = drawing.insts["label"].pin_xy("t")
        text = to_drawio(drawing, writer="object")
        style = ET.fromstring(text).find(".//object[@id='label']/mxCell").get("style")
        assert f"align={'left' if reflected else 'right'};" in style
        assert "verticalAlign=top;" in style
        assert read_drawio(text, scene=True).insts["label"].pin_xy("t") == expected


@pytest.mark.skipif(not (os.environ.get("N2S_XSCHEM") or shutil.which("xschem")), reason="actual xschem required")
@pytest.mark.parametrize("ground", ["0", "gnd"])
def test_actual_native_missing_typed_port_is_not_backfilled_from_source(tmp_path, ground):
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.pipeline import generate
    from n2s.symbols import Symbol
    from scripts import verify_align_ngspice as harness
    deck, top, _ = harness.diagnostic_fixture("divider")
    if ground == "gnd":
        deck = deck.replace(" 0", " gnd")
    source = parse_top(deck, top, top=top, profile="r3", title=False)
    drawing, _, _ = generate(source, cfg=profile("r3"), time_limit=1, seed=0)
    original = tmp_path / "positive.drawio"
    original.write_text(to_drawio(drawing))
    positive = harness.verify_saved_drawing(source, original, source_deck=deck, top=top, out_dir=tmp_path / "positive")
    assert harness.required_structural_checks_passed(positive)
    mutation = copy.deepcopy(drawing)
    port = next(i for i in mutation.insts.values() if i.role == "port" and i.net == "vin")
    px, py = port.pin_xy("t")
    port.sym, port.x, port.y = Symbol("netlabel", 40, 10, {"t": (0, 10)}, []), px, py - 10
    port.role, port.flipH, port.flipV = "netlabel", False, False
    missing = tmp_path / "missing.drawio"
    missing.write_text(to_drawio(mutation))
    report = harness.verify_saved_drawing(source, missing, source_deck=deck, top=top, out_dir=tmp_path / "missing")
    assert report["pin_fidelity"]["status"] == "passed"
    assert report["ports"]["status"] == "failed"
    assert report["name_bound"]["status"] == "failed"
    assert not harness.required_structural_checks_passed(report)


@pytest.mark.skipif(not (os.environ.get("N2S_XSCHEM") or shutil.which("xschem")), reason="actual xschem required")
def test_actual_sky130_both_native_modes_preserve_all_terminal_parameters(tmp_path):
    """Use actual saved-native edits, never the source to restore lost ad keys."""
    from pathlib import Path
    import re
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.eda import xschem
    from n2s.pdk import lookup
    from n2s.pipeline import generate
    from scripts import verify_align_ngspice as harness

    symbol = Path(os.environ.get("PDK_ROOT", "")) / "sky130A/libs.tech/xschem/sky130_fd_pr/nfet_01v8.sym"
    if not symbol.is_file():
        pytest.skip("actual pinned SKY130 symbols are required")
    deck = (".subckt terminal_params vin vout vdd vss\n"
            "XN vout vin vss vss sky130_fd_pr__nfet_01v8 w=1 l=0.15 nf=2 m=3 ad=0.2 as=0.3 pd=1 ps=2\n"
            "XP vout vin vdd vdd sky130_fd_pr__pfet_01v8 w=2 l=0.15 nf=2 m=3 ad=0.2 as=0.3 pd=1 ps=2\n"
            ".ends terminal_params\n.end\n")
    source = parse_top(deck, "terminal_params", top="terminal_params", profile="r3", registry=lookup)
    drawing, _, _ = generate(source, cfg=profile("r3"), time_limit=1, seed=0)
    saved = tmp_path / "saved.drawio"
    saved.write_text(to_drawio(drawing))
    positive = harness.verify_saved_drawing(source, saved, source_deck=deck, top="terminal_params",
                                           out_dir=tmp_path / "positive", registry=lookup)
    assert positive["drawing"]["status"] == "passed"
    assert harness.required_structural_checks_passed(positive), positive
    bundle = Path(positive["native"]["bundle"])
    for lvs in (False, True):
        actual = xschem.renetlist(bundle, lvs=lvs, registry=lookup)
        assert harness.compare_pin_fidelity(source, actual)["status"] == "passed"
        assert {device.name for device in actual.devices} == {"XN", "XP"}

    for change in ("changed_ad", "deleted_ad"):
        mutated = tmp_path / change
        shutil.copytree(bundle, mutated)
        native = next(mutated.glob("*.sch"))
        lines = native.read_text().splitlines()
        index = next(i for i, line in enumerate(lines) if "sky130_fd_pr/nfet_01v8.sym" in line)
        assert re.search(r"\bad=0\.2(?=\s|})", lines[index])
        if change == "changed_ad":
            lines[index], count = re.subn(r"\bad=0\.2(?=\s|})", "ad=0.4", lines[index])
            assert count == 1
        else:
            # Remove the actual property and its invocation from both native
            # formats; no library default or source field may supply it again.
            lines[index] = lines[index].replace(" ad=0.2", "").replace(" ad=@ad", "")
        native.write_text("\n".join(lines) + "\n")
        for lvs in (False, True):
            actual = xschem.renetlist(mutated, lvs=lvs, registry=lookup)
            result = harness.compare_pin_fidelity(source, actual)
            assert result["pins_status"] == "passed"
            assert result["attributes_status"] == "failed"
            assert any(issue["field"] == "pin_params.d" for issue in result["issues"])
