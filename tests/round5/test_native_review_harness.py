"""Saved-file/native numerical checks and real edits, without fabricated PDK claims."""
from __future__ import annotations

import json
import copy
import os
from pathlib import Path
import re
import shutil

import pytest

from scripts import verify_align_ngspice as H

ROOT = Path(__file__).resolve().parents[2]
XSCHEM = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
NGSPICE = os.environ.get("N2S_NGSPICE") or shutil.which("ngspice")
native = pytest.mark.skipif(not XSCHEM, reason="actual xschem is required")
simulator = pytest.mark.skipif(not NGSPICE, reason="actual ngspice is required")


def prepare(deck, top, directory, *, name=None, cfg=None):
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.netlist import parse_top
    from n2s.pipeline import generate

    directory.mkdir(parents=True, exist_ok=True)
    source = parse_top(deck, name or top, top=top, profile="r3", title=False)
    sch, _, _ = generate(source, cfg=cfg or profile("r3"), time_limit=1, seed=0)
    drawing = directory / "saved.drawio"
    drawing.write_text(to_drawio(sch), encoding="utf-8")
    return source, drawing


@pytest.fixture(scope="module")
def divider(tmp_path_factory):
    directory = tmp_path_factory.mktemp("native-divider")
    deck, top, bench = H.diagnostic_fixture("divider")
    source, drawing = prepare(deck, top, directory)
    return source, drawing, deck, top, bench


def check(case, directory, *, bench=True, drawing=None):
    source, saved, deck, top, testbench = case
    return H.verify_saved_drawing(source, drawing or saved, source_deck=deck, top=top,
                                  out_dir=directory, testbench=testbench if bench else None)


def assert_structure_passed(report):
    for part in ("drawing", "native", "structure", "pin_fidelity", "name_bound", "ports"):
        assert report[part]["status"] == "passed", (part, report[part])


def test_bench_requires_explicit_model_provenance_and_dut():
    with pytest.raises(ValueError, match="model provenance"):
        H.Testbench("missing", "Xdut a b {dut}", "")
    with pytest.raises(ValueError, match="exactly one Xdut"):
        H.Testbench("no dut", "V1 a 0 1", "* no semiconductor models")
    with pytest.raises(ValueError, match="scope"):
        H.Testbench("false claim", "Xdut a b {dut}", ".model n nmos", scope="pdk_signoff")


def named_mos():
    from n2s.netlist import Circuit, Device

    return Circuit(name="named_pins", devices=[Device(
        name="M1", kind="nmos", pins={"d": "drain", "g": "gate", "s": "source", "b": "body"},
        model="named_nch", params={"w": "2u", "l": "1u", "m": "1", "nfin": "4", "nf": "2",
                                   "ad": "1p", "as": "2p"})])


@pytest.mark.parametrize("change", (
    "ds", "gb", "missing_pin", "extra_pin", "model", "missing_model", "kind", "missing_default", "nfin", "nf",
    "extra_parameter", "pin_attached", "refs", "rename", "duplicate", "remove", "extra_device",
))
def test_strict_named_pin_and_complete_attribute_mutations_fail(change):
    source = named_mos()
    actual = copy.deepcopy(source)
    dev = actual.devices[0]
    if change in ("ds", "gb"):
        a, b = ("d", "s") if change == "ds" else ("g", "b")
        dev.pins[a], dev.pins[b] = dev.pins[b], dev.pins[a]
    elif change == "missing_pin":
        del dev.pins["b"]
    elif change == "extra_pin":
        dev.pins["extra"] = "gate"
    elif change == "model":
        dev.model = "different_named_model"
    elif change == "missing_model":
        dev.model = None
    elif change == "kind":
        dev.kind = "pmos"
    elif change == "missing_default":
        del dev.params["m"]
    elif change in ("nfin", "nf"):
        dev.params[change] = "8"
    elif change == "extra_parameter":
        dev.params["sa"] = "1n"
    elif change == "pin_attached":
        dev.params["ad"], dev.params["as"] = dev.params["as"], dev.params["ad"]
    elif change == "refs":
        dev.refs["v_nodes"] = ["other_node"]
    elif change == "rename":
        dev.name = "M_other"
    elif change == "duplicate":
        actual.devices.append(copy.deepcopy(dev))
    elif change == "remove":
        actual.devices.clear()
    elif change == "extra_device":
        extra = copy.deepcopy(dev)
        extra.name = "M_other"
        actual.devices.append(extra)
    result = H.compare_pin_fidelity(source, actual)
    assert result["status"] == "failed" and result["issues"]
    if change in ("ds", "gb", "missing_pin", "extra_pin"):
        assert result["pins_status"] == "failed"
    elif change not in ("rename", "duplicate", "remove", "extra_device"):
        assert result["attributes_status"] == "failed"


def test_strict_fidelity_keeps_semantic_numbers_case_and_bare_mos_keywords():
    source = named_mos()
    actual = copy.deepcopy(source)
    actual.devices[0].name = "m1"
    actual.devices[0].pins["d"] = "DRAIN"
    actual.devices[0].params["w"] = "2000n"
    actual.devices[0].model = "NAMED_NCH"
    assert H.compare_pin_fidelity(source, actual)["status"] == "passed"
    source.devices[0].model = None
    actual.devices[0].model = "nmos"
    assert H.compare_pin_fidelity(source, actual)["status"] == "passed"


@pytest.mark.parametrize("kind,pins,swapped", (
    ("res", {"p": "in", "n": "out"}, ("p", "n")),
    ("vcvs", {"p": "out", "n": "0", "cp": "in", "cn": "ref"}, ("cp", "cn")),
    ("npn", {"c": "collector", "b": "base", "e": "emitter"}, ("c", "e")),
    ("subckt", {"input": "in", "output": "out", "supply": "vdd"}, ("input", "output")),
))
def test_strict_fidelity_preserves_every_supported_named_role(kind, pins, swapped):
    from n2s.netlist import Circuit, Device

    source = Circuit(name="ordered_pins", devices=[Device(name="D1", kind=kind, pins=pins)])
    actual = copy.deepcopy(source)
    a, b = swapped
    actual.devices[0].pins[a], actual.devices[0].pins[b] = pins[b], pins[a]
    result = H.compare_pin_fidelity(source, actual)
    assert result["status"] == result["pins_status"] == "failed"
    assert result["attributes_status"] == "passed"


def test_strict_fidelity_preserves_case_sensitive_source_net_identity():
    source = named_mos()
    source.dialect = "spectre"
    actual = copy.deepcopy(source)
    actual.devices[0].pins["d"] = "DRAIN"
    assert H.compare_pin_fidelity(source, actual)["status"] == "failed"


def test_strict_model_identity_uses_source_case_rules_after_native_parsing():
    source = named_mos()
    source.dialect = "spectre"
    source.devices[0].model = "Named_NCH"
    actual = copy.deepcopy(source)
    actual.dialect = "ngspice"
    assert H.compare_pin_fidelity(source, actual)["status"] == "passed"
    actual.devices[0].model = "named_nch"
    assert H.compare_pin_fidelity(source, actual)["attributes_status"] == "failed"


@native
def test_absent_bench_preserves_structural_success_without_numerical_pass(divider, tmp_path):
    report = check(divider, tmp_path, bench=False)
    assert_structure_passed(report)
    assert report["simulation"]["status"] == "not_simulatable"
    assert not report["simulation"]["supported"]
    assert report["simulation"]["blockers"] == ["explicit_models_and_testbench_required"]
    assert "verified" not in report


@native
@simulator
@pytest.mark.parametrize("fixture", ("divider", "five_transistor"))
def test_real_source_dut_vs_actual_saved_drawing_native_netlist(fixture, tmp_path):
    deck, top, bench = H.diagnostic_fixture(fixture)
    source, drawing = prepare(deck, top, tmp_path)
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top=top,
                                    out_dir=tmp_path / "check", testbench=bench)
    assert_structure_passed(report)
    sim = report["simulation"]
    assert sim["status"] == "passed", sim
    assert sim["comparison"]["agree"] and sim["comparison"]["compared"] > 20
    assert not sim["comparison"]["surrogates"] and not sim["pdk_signoff"]
    assert sim["scope"] == "diagnostic_generic"
    # Source text remains verbatim; the other deck has actual native provenance.
    assert (tmp_path / "check/source_dut.sp").read_text() == deck
    assert (tmp_path / "check/xschem_actual.sp").read_text() != deck
    assert "actual_xschem_netlister" in report["native"]["provenance"]


@native
def test_real_align_finfet_ota_keeps_nfin_and_blocks_unprovided_models(tmp_path):
    deck = (ROOT / "results/round3b_final/formal_v4/inputs/five_transistor_ota.sp").read_text()
    top = "five_transistor_ota"
    source, drawing = prepare(deck, top, tmp_path)
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top=top, out_dir=tmp_path / "check")
    assert_structure_passed(report)
    assert len(source.devices) == 5
    assert report["simulation"]["status"] == "not_simulatable"
    actual = (tmp_path / "check/xschem_actual.sp").read_text()
    assert len(re.findall(r"(?i)\bnfin=4\b", actual)) == 5
    assert len(re.findall(r"(?i)\bnf=2\b", actual)) == 5


@native
def test_real_tia_vertical_mos_flip_fails_strict_pins_despite_legacy_symmetry(tmp_path):
    from n2s.align_inputs import normalize_source
    from n2s.drawio import read_drawio, to_drawio
    from n2s.reverify import reverify

    original = ROOT / "data/align_pairs/cdb_wl_transimpedance_amplifier/transimpedance_amplifier.sp"
    top = "transimpedance_amplifier"
    deck = normalize_source(original.read_text(), source=str(original), top=top)["text"]
    source, drawing = prepare(deck, top, tmp_path / "original")
    positive = H.verify_saved_drawing(source, drawing, source_deck=deck, top=top,
                                      out_dir=tmp_path / "positive")
    assert_structure_passed(positive)
    sch = read_drawio(drawing.read_text())
    transistor = next(inst for inst in sch.insts.values()
                      if inst.role == "device" and inst.attrs.get("n2s_name") == "N0")
    transistor.flipV = not transistor.flipV
    changed = tmp_path / "tia_ds_swap.drawio"
    changed.write_text(to_drawio(sch))
    # Preserve and explicitly distinguish the existing electrical-symmetry contract.
    assert reverify(str(changed), source=source).verified
    report = H.verify_saved_drawing(source, changed, source_deck=deck, top=top,
                                    out_dir=tmp_path / "negative")
    assert report["drawing"]["status"] == report["legacy_graph"]["status"] == "passed"
    assert report["name_bound"]["status"] == report["ports"]["status"] == "passed"
    assert report["pin_fidelity"]["status"] == report["structure"]["status"] == "failed"
    differences = report["pin_fidelity"]["issues"]
    assert {(issue["ref"], issue["field"]) for issue in differences} == {("N0", "pins.d"), ("N0", "pins.s")}
    expected = next(dev for dev in source.devices if dev.name == "N0").pins
    native = (tmp_path / "negative/xschem_actual.sp").read_text()
    line = next(line for line in native.splitlines() if line.startswith("MN0 ")).split()
    assert line[1] != expected["d"] and line[3] != expected["s"]


@native
@simulator
def test_changed_saved_drawio_value_is_never_repaired_from_source(divider, tmp_path):
    path = tmp_path / "changed.drawio"
    path.write_text(divider[1].read_text().replace("2k", "2.1k"))
    report = check(divider, tmp_path / "check", drawing=path)
    assert report["drawing"]["status"] == "failed"
    assert report["structure"]["status"] == "failed"
    assert report["simulation"]["status"] == "failed"
    assert "2.1k" in (tmp_path / "check/xschem_actual.sp").read_text()


@native
@simulator
@pytest.mark.parametrize("mutation", ("resistor", "wire", "port"))
def test_actual_native_file_mutations_are_rejected(divider, tmp_path, mutation):
    positive = check(divider, tmp_path / "positive")
    assert_structure_passed(positive)
    assert positive["simulation"]["status"] == "passed"
    directory = tmp_path / mutation
    shutil.copytree(tmp_path / "positive/bundle", directory)
    path = next(directory.glob("*.sch"))
    lines = path.read_text().splitlines()
    if mutation == "resistor":
        index = next(i for i, line in enumerate(lines) if "name=R2 " in line)
        lines[index] = re.sub(r"(\bvalue=)[^}\s]+", r"\g<1>2.1k", lines[index])
    elif mutation == "wire":
        # This actual wire is the resistor's connection to the common lower rail.
        index = next(i for i, line in enumerate(lines) if line.startswith("N ") and "lab=vss" in line)
        del lines[index]
    else:
        index = next(i for i, line in enumerate(lines) if "devices/iopin.sym" in line and "lab=vout " in line)
        del lines[index]
    path.write_text("\n".join(lines) + "\n")
    source, _, deck, top, bench = divider
    report = H.verify_native_bundle(source, directory, source_deck=deck, top=top,
                                    out_dir=tmp_path / "negative", testbench=bench)
    assert report["native"]["status"] == "passed", report["native"]
    if mutation == "port":
        assert report["ports"]["status"] == "failed"
        assert report["simulation"]["status"] == "blocked"
        assert "vout" not in report["ports"]["actual"]
    else:
        assert report["structure"]["status"] == "failed"
        if mutation == "wire" and report["ports"]["status"] == "failed":
            assert report["simulation"]["status"] == "blocked"
            assert report["simulation"]["blockers"] == ["actual_native_interface_differs"]
        else:
            assert report["simulation"]["status"] == "failed"


@native
def test_deleted_drawio_port_cannot_be_recovered_from_source_interface(divider, tmp_path):
    from n2s.drawio import read_drawio, to_drawio

    sch = read_drawio(divider[1].read_text())
    key = next(key for key, inst in sch.insts.items() if inst.role == "port" and inst.label == "vout")
    del sch.insts[key]
    drawing = tmp_path / "deleted-port.drawio"
    drawing.write_text(to_drawio(sch))
    report = check(divider, tmp_path / "check", bench=False, drawing=drawing)
    assert report["drawing"]["status"] == "failed"
    assert report["ports"]["status"] == "failed"
    assert "vout" not in report["ports"]["actual"]


@native
def test_report_is_written_even_without_a_simulatable_source_scope(divider, tmp_path):
    source, drawing, _, top, bench = divider
    report = H.verify_saved_drawing(source, drawing, source_deck="* flat source not prepared as DUT\n.end\n",
                                    top=top, out_dir=tmp_path, testbench=bench)
    assert report["simulation"]["status"] == "not_simulatable"
    assert "explicit DUT scope" in report["simulation"]["blockers"][0]
    assert json.loads((tmp_path / "report.json").read_text())["schema"] == "n2s.native-review.v1"


@pytest.fixture(scope="module")
def telescopic_ground_case(tmp_path_factory):
    from n2s.align_inputs import normalize_source
    from n2s.drawio import read_drawio

    original = ROOT / "data/align_pairs/ex_telescopic_ota/telescopic_ota.sp"
    top = "telescopic_ota"
    deck = normalize_source(original.read_text(), source=str(original), top=top)["text"]
    source, drawing = prepare(deck, top, tmp_path_factory.mktemp("telescopic-ground"))
    grounds = [inst for inst in read_drawio(drawing.read_text()).insts.values() if inst.role == "gnd"]
    assert grounds and all(not inst.net and not inst.label for inst in grounds)
    assert source.ports[-1] == "0"
    return source, drawing, deck, top


@native
def test_real_telescopic_unnamed_typed_ground_retains_declared_zero_port(telescopic_ground_case, tmp_path):
    source, drawing, deck, top = telescopic_ground_case
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top=top, out_dir=tmp_path)
    assert_structure_passed(report)
    assert report["ports"]["actual"] == source.ports
    assert report["ports"]["actual"].count("0") == 1
    assert report["pin_fidelity"]["pins_compared"] == 40
    assert report["simulation"]["status"] == "not_simulatable"


@native
@pytest.mark.parametrize("replacement", ("delete", "netlabel"))
def test_absent_typed_ground_cannot_be_recreated_from_source_or_zero_labels(
        telescopic_ground_case, tmp_path, replacement):
    from n2s.drawio import read_drawio, to_drawio
    from n2s.schematic import Inst
    from n2s.symbols import Symbol

    source, drawing, deck, top = telescopic_ground_case
    sch = read_drawio(drawing.read_text())
    grounds = [inst for inst in sch.insts.values() if inst.role == "gnd"]
    for inst in grounds:
        del sch.insts[inst.id]
        if replacement == "netlabel":
            # Keep the exact original electrical anchor and node name, but
            # provide an ordinary typed label instead of a ground terminal.
            x, y = inst.pin_xy("t")
            symbol = Symbol("netlabel", 28, 16, {"t": (0, 16)}, [])
            sch.add(Inst(id=inst.id, sym=symbol, x=x, y=y - 16, role="netlabel", net="0", label="0",
                         attrs={"n2s_net": "0"}))
    changed = tmp_path / f"ground_{replacement}.drawio"
    changed.write_text(to_drawio(sch))
    report = H.verify_saved_drawing(source, changed, source_deck=deck, top=top, out_dir=tmp_path / "check")
    assert report["native"]["status"] == "passed", report["native"]
    assert report["ports"]["status"] == "failed"
    assert "0" not in report["ports"]["actual"]
    assert report["name_bound"]["status"] == "failed"
    if replacement == "netlabel":
        actual_drawing = read_drawio(changed.read_text())
        assert not any(inst.role == "gnd" for inst in actual_drawing.insts.values())
        assert any(inst.role == "netlabel" and inst.net == "0" for inst in actual_drawing.insts.values())


@native
def test_actual_native_zero_label_preserves_pins_but_cannot_replace_port(telescopic_ground_case, tmp_path):
    source, drawing, deck, top = telescopic_ground_case
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top=top, out_dir=tmp_path / "positive")
    assert_structure_passed(report)
    directory = tmp_path / "ordinary_zero_label"
    shutil.copytree(tmp_path / "positive/bundle", directory)
    path = next(directory.glob("*.sch"))
    lines = path.read_text().splitlines()
    index = next(i for i, line in enumerate(lines) if "devices/iopin.sym" in line and " lab=0 " in line)
    lines[index] = lines[index].replace("devices/iopin.sym", "devices/lab_pin.sym")
    path.write_text("\n".join(lines) + "\n")
    bad = H.verify_native_bundle(source, directory, source_deck=deck, top=top, out_dir=tmp_path / "negative")
    assert bad["pin_fidelity"]["status"] == "passed"
    assert bad["pin_fidelity"]["pins_compared"] == 40
    assert bad["ports"]["status"] == bad["name_bound"]["status"] == "failed"
    assert "0" not in bad["ports"]["actual"]


@native
def test_unnamed_ground_does_not_add_an_undeclared_zero_port(tmp_path):
    deck = "* global ground is internal, not a declared interface terminal\n" \
           ".subckt grounded_divider vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.ends grounded_divider\n.end\n"
    source, drawing = prepare(deck, "grounded_divider", tmp_path / "input")
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top="grounded_divider",
                                    out_dir=tmp_path / "check")
    assert_structure_passed(report)
    assert report["ports"]["actual"] == ["vin", "vout"]


@pytest.mark.parametrize("ports,boundary,accepted", (
    ("passed", "not_applicable", True),
    ("not_declared", "passed", True),
    ("not_declared", "not_checked", False),
    ("not_declared", "failed", False),
    ("not_declared", "unknown", False),
    ("failed", "passed", False),
    ("unknown", "passed", False),
))
def test_required_profile_uses_declared_ports_or_checked_actual_boundary(ports, boundary, accepted):
    report = {key: {"status": "passed"} for key in ("native", "native_artifact", "structure", "name_bound", "pin_fidelity")}
    report.update(ports={"status": ports}, inferred_native_boundary={"status": boundary})
    assert H.required_structural_checks_passed(report) is accepted
    for key in ("native", "native_artifact", "structure", "name_bound", "pin_fidelity"):
        changed = copy.deepcopy(report)
        changed[key] = {"status": "not_checked"}
        assert not H.required_structural_checks_passed(changed)
    assert not H.required_structural_checks_passed(None)
    assert not H.required_structural_checks_passed({})


@pytest.fixture(scope="module")
def whole_cascode_case(tmp_path_factory):
    from dataclasses import replace
    from n2s.align_inputs import normalize_source
    from n2s.config import profile

    original = ROOT / "data/align_pairs/cdb_lfa_cascode_current_mirror_ota/cascode_current_mirror_ota.sp"
    deck = normalize_source(original.read_text(), source=str(original), top=None)["text"]
    directory = tmp_path_factory.mktemp("whole-cascode")
    cfg = profile("r3")
    source, drawing = prepare(deck, None, directory, name="whole_cascode",
                              cfg=replace(cfg, representation=replace(cfg.representation, label_port="keep", port_bar=True)))
    assert source.interface.source == "inferred" and not source.interface.ports and not source.ports
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top=source.name,
                                    out_dir=directory / "positive")
    return source, drawing, deck, report, directory / "positive/bundle"


@native
def test_real_whole_deck_uses_actual_six_terminal_boundary(whole_cascode_case):
    source, _, _, report, _ = whole_cascode_case
    assert H.required_structural_checks_passed(report), report
    assert report["ports"]["status"] == "not_declared"
    assert report["ports"]["expected"] is None
    boundary = report["inferred_native_boundary"]
    assert boundary["status"] == "passed"
    assert boundary["expected"] == boundary["actual"]
    assert boundary["actual"] == ["vbiasn", "vbiasnd", "vbiasp", "vinn", "vinp", "voutp"]
    assert set(boundary["actual"]) <= set(source.nets())
    assert report["pin_fidelity"]["pins_compared"] == 94
    assert report["simulation"]["status"] == "not_simulatable"


@native
def test_standalone_undeclared_source_without_saved_boundary_cannot_pass(whole_cascode_case, tmp_path):
    source, _, deck, _, bundle = whole_cascode_case
    report = H.verify_native_bundle(source, bundle, source_deck=deck, top=source.name, out_dir=tmp_path)
    assert report["ports"]["status"] == "not_declared"
    assert report["pin_fidelity"]["status"] == "passed"
    assert report["inferred_native_boundary"]["status"] == "not_checked"
    assert not H.required_structural_checks_passed(report)


@native
def test_cli_whole_deck_uses_the_shared_required_profile(whole_cascode_case, tmp_path, capsys):
    _, drawing, deck, _, _ = whole_cascode_case
    source_path = tmp_path / "whole_cascode.sp"
    source_path.write_text(deck)
    assert H.main(["--source", str(source_path), "--drawing", str(drawing),
                   "--out", str(tmp_path / "cli"), "--structure-only"]) == 0
    report = json.loads((tmp_path / "cli/report.json").read_text())
    assert report["ports"]["status"] == "not_declared"
    assert report["inferred_native_boundary"]["status"] == "passed"
    assert H.required_structural_checks_passed(report)
    capsys.readouterr()


@native
@pytest.mark.parametrize("mutation", ("delete_port", "existing_net", "unknown_net", "order"))
def test_whole_deck_native_boundary_mutations_cannot_use_na_as_a_pass(whole_cascode_case, tmp_path, mutation):
    from n2s.drawio import read_drawio

    source, drawing, deck, positive, bundle = whole_cascode_case
    assert H.required_structural_checks_passed(positive), positive
    directory = tmp_path / "bundle"
    shutil.copytree(bundle, directory)
    path = next(directory.glob("*.sch"))
    lines = path.read_text().splitlines()
    if mutation == "delete_port":
        index = next(i for i, line in enumerate(lines) if "devices/iopin.sym" in line and " lab=voutp " in line)
        lines[index] = lines[index].replace("devices/iopin.sym", "devices/lab_pin.sym")
    elif mutation == "order":
        indexes = [i for i, line in enumerate(lines) if "devices/iopin.sym" in line]
        lines[indexes[0]], lines[indexes[1]] = lines[indexes[1]], lines[indexes[0]]
    else:
        net = "net17" if mutation == "existing_net" else "not_in_source"
        if mutation == "existing_net":
            assert net in source.nets()
            # Put the added terminal on the actual saved pin of this net;
            # preserve all electrical incidences while adding an interface member.
            sch = read_drawio(drawing.read_text())
            device = next(dev for dev in source.devices if net in dev.pins.values())
            inst = next(inst for inst in sch.insts.values()
                        if inst.role == "device" and inst.attrs.get("n2s_name") == device.name)
            role = next(role for role in inst.sym.pins
                        if device.pins.get(inst.pin_map.get(role, role)) == net)
            x, y = inst.pin_xy(role)
        else:
            x = y = 0
        lines.append(f"C {{devices/iopin.sym}} {x} {y} 0 0 {{name=added_port lab={net} sim_pinnumber=999}}")
    path.write_text("\n".join(lines) + "\n")
    report = H.verify_native_bundle(source, directory, source_deck=deck, top=source.name,
                                    out_dir=tmp_path / "negative", boundary_drawing=drawing)
    assert report["ports"]["status"] == "not_declared"
    assert report["pin_fidelity"]["status"] == "passed", report["pin_fidelity"]
    assert report["pin_fidelity"]["pins_compared"] == 94
    assert report["inferred_native_boundary"]["status"] == "failed"
    if mutation == "unknown_net":
        assert "not_in_source" in report["inferred_native_boundary"]["unknown_source_nets"]
    assert not H.required_structural_checks_passed(report)


@native
def test_explicit_zero_port_cell_is_not_exempted_as_an_undeclared_whole_deck(tmp_path):
    deck = ".subckt closed_cell\nR1 a 0 1k\n.ends closed_cell\n.end\n"
    source, drawing = prepare(deck, "closed_cell", tmp_path / "input")
    assert source.interface.source == "declared" and not source.interface.ports and not source.ports
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top="closed_cell", out_dir=tmp_path / "original")
    directory = tmp_path / "with_extra_port"
    shutil.copytree(tmp_path / "original/bundle", directory)
    path = next(directory.glob("*.sch"))
    path.write_text(path.read_text() + "C {devices/iopin.sym} 0 0 0 0 {name=extra lab=a sim_pinnumber=1}\n")
    report = H.verify_native_bundle(source, directory, source_deck=deck, top="closed_cell", out_dir=tmp_path / "check",
                                    boundary_drawing=drawing)
    assert report["ports"]["status"] == "failed"
    assert report["ports"]["expected"] == []
    assert report["inferred_native_boundary"]["status"] == "not_applicable"
    assert not H.required_structural_checks_passed(report)
