"""Opt-in image-adjudicated type context never supplies source/artifact fields."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import shutil

import pytest

from n2s.align_inputs import (
    COMPARATOR_DESCRIPTOR, COMPARATOR_SUPPLEMENT, InputPreparationError,
    align_registry, load_prepared, prepare_all, prepare_comparator_supplement, registry_for,
)


ROOT = Path(__file__).resolve().parents[2]
PAIRS = ROOT / "data/align_pairs"
ARTIFACT = ROOT / "tests/round7/fixtures/clocked_comparator_bulk4.drawio"
XSCHEM = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
native = pytest.mark.skipif(not XSCHEM, reason="actual xschem is required")


@pytest.fixture(scope="module")
def supplement(tmp_path_factory):
    return prepare_comparator_supplement(PAIRS, tmp_path_factory.mktemp("comparator-supplement"))


def test_default_strict_profile_remains_47_8_and_has_no_pch25_schema(tmp_path, supplement):
    strict = prepare_all(PAIRS, tmp_path / "strict")
    assert strict["summary"] == {"parsed": 47, "blocked": 8}
    assert strict["unexpected_failures"] == []
    assert align_registry("pch_25") is None
    for row in supplement["pairs"]:
        original = next(item for item in strict["pairs"] if item["id"] == row["id"])
        assert original["input_status"] == row["strict_source_input_status"] == "blocked"
        assert row["strict_source_record"]["input_status"] == "blocked"
        assert "pch_25" in row["strict_source_record"]["blocked_reason"]
    assert registry_for({"requires_registry": False}) is None
    assert registry_for({"requires_registry": True}) is align_registry


def test_source_type_context_keeps_literal_model_attributes_direction_and_undeclared_scope(supplement):
    assert supplement["summary"] == {"parsed": 2}
    for meta in supplement["pairs"]:
        circuit = load_prepared(meta)
        assert len(circuit.devices) == 20  # Complete two four-MOS NOR definitions, not symbol substitutions.
        assert circuit.models == {}  # Structural schema supplies no numerical model card.
        assert circuit.interface.source == "inferred"
        assert circuit.ports == circuit.interface.ports == meta["ports"] == []
        assert meta["scope"] == "whole_deck" and meta["top"] is None
        assert not meta["simulation_ready"]
        assert meta["simulation_status"] == "not_simulatable"
        assert meta["simulation_blocker"] == "original_model_unavailable"
        assert meta["preparation_profile"] == COMPARATOR_SUPPLEMENT
        expected = {"M0": {"d": "net020", "g": "VINP", "s": "net023", "b": "VDD"},
                    "M1": {"d": "net021", "g": "VINN", "s": "net023", "b": "VDD"}}
        for name, pins in expected.items():
            device = next(d for d in circuit.devices if d.name == name)
            assert device.kind == "pmos" and device.pins == pins
            assert str(device.model) == "pch_25"
            assert device.params_raw == {"l": "20u", "w": "400n", "m": "1", "nf": "1"}
            assert device.params["l"].value == Decimal("20e-6")
            assert device.params["w"].value == Decimal("400e-9")
        assert "image_region" not in repr(circuit.meta)
        assert "ordered_nodes" not in repr(circuit.meta)
        assert registry_for(meta)("pch_26") is None
        assert registry_for(meta)("mimcap") is None
        assert registry_for(meta)("pch_hvt") is None


@pytest.mark.parametrize("changed", ["source_hash", "image_hash", "master", "arity", "roles"])
def test_immutable_descriptor_rejects_changed_authority_or_signature(tmp_path, changed):
    descriptor = json.loads(COMPARATOR_DESCRIPTOR.read_text())
    if changed == "source_hash":
        descriptor["approved_sources"]["cdb_lfa_comparator_clocked"] = "0" * 64
    elif changed == "image_hash":
        descriptor["authority_image"]["sha256"] = "0" * 64
    elif changed == "master":
        descriptor["primitive"]["master"] = "pch_26"
    elif changed == "arity":
        descriptor["primitive"]["arity"] = 3
    else:
        descriptor["primitive"]["ordered_roles"] = ["s", "g", "d", "b"]
    with pytest.raises(InputPreparationError, match="immutable"):
        prepare_comparator_supplement(PAIRS, tmp_path / "out", descriptor=descriptor)


@pytest.mark.parametrize("changed", ["source", "image", "unrelated_case", "normalized_value", "formal_scope", "profile"])
def test_registry_context_is_bound_to_actual_approved_source_and_image(tmp_path, supplement, changed):
    meta = deepcopy(supplement["pairs"][0])
    if changed == "source":
        path = tmp_path / "source.sp"
        path.write_bytes(Path(meta["source_path"]).read_bytes() + b"\n* unrelated source\n")
        meta["source_path"] = str(path)
        meta["source_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    elif changed == "image":
        path = tmp_path / "image.png"
        path.write_bytes(b"other image")
        meta["registry_context"]["authority_image_path"] = str(path)
    elif changed == "unrelated_case":
        meta["id"] = "unrelated_pch25_deck"
    elif changed == "normalized_value":
        path = tmp_path / "changed.sp"
        path.write_text(Path(meta["normalized_path"]).read_text().replace("l=20u", "l=20n"))
        meta["normalized_path"] = str(path)
    elif changed == "formal_scope":
        meta["top"], meta["scope"] = "fabricated_seven_ports", "declared_dut"
    else:
        meta["registry_context"]["profile"] = "generic_pch"
    with pytest.raises(InputPreparationError):
        registry_for(meta)


@pytest.mark.parametrize("nodes", ["d g s", "d g s b extra"])
def test_actual_native_pch25_call_cannot_add_or_omit_terminals(supplement, nodes):
    from n2s.eda.xschem import parse_xschem_netlist
    actual = f".subckt actual d g s b extra\nX0 {nodes} pch_25 l=20u w=400n m=1 nf=1\n.ends actual\n"
    with pytest.raises(ValueError):
        parse_xschem_netlist(actual, registry=registry_for(supplement["pairs"][0]))


@pytest.fixture(scope="module")
def final_native(supplement, tmp_path_factory):
    if not XSCHEM:
        pytest.skip("actual xschem is required")
    from scripts.verify_align_supplement import verify_supplemental_artifact
    directory = tmp_path_factory.mktemp("supplement-final-positive")
    assert hashlib.sha256(ARTIFACT.read_bytes()).hexdigest() == (
        "58f71cd2621f05a53b6578d584c9dc9df533f54d06cc26fb90681e6267e69e73")
    row = supplement["pairs"][0]
    report = verify_supplemental_artifact(row, ARTIFACT, out_dir=directory)
    assert report["status"] == "passed", report
    return row, report


@native
@pytest.mark.parametrize("index", [0, 1])
def test_final_exact_bulk4_artifact_passes_both_reference_records(supplement, final_native, tmp_path, index):
    from n2s.drawio import read_drawio
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row = supplement["pairs"][index]
    report = verify_supplemental_artifact(row, ARTIFACT, out_dir=tmp_path)
    assert report["status"] == report["explicit_bulk"]["status"] == "passed"
    assert report["native_required_profile"] and report["saved_drawing_passed"]
    assert report["drawing_pin_fidelity"]["status"] == "passed"
    assert report["native_report"]["pin_fidelity"]["pins_compared"] == 80
    assert report["native_report"]["ports"]["status"] == "not_declared"
    assert report["native_report"]["inferred_native_boundary"]["status"] == "passed"
    assert report["simulation"] == {"status": "not_simulatable", "blockers": ["original_model_unavailable"]}
    scene = read_drawio(ARTIFACT.read_text(), scene=True)
    assert sum("b" in inst.sym.pins for inst in scene.insts.values() if inst.role == "device") == 20


def _mutation_scene(mutation):
    from n2s.drawio import read_drawio
    from n2s.extract import _near, _on_segment
    from n2s.schematic import NAME_ROLES
    from n2s.symbols import LIB
    scene = read_drawio(ARTIFACT.read_text(), scene=True)
    target = next(inst for inst in scene.insts.values() if inst.role == "device" and inst.dev == "M0")
    body = target.pin_xy("b")
    body_wires = [wire for wire in scene.wires if any(_on_segment(body, a, b)
                  for a, b in zip(wire.pts, wire.pts[1:]))]
    body_labels = [inst for inst in scene.insts.values() if inst.role in NAME_ROLES and "t" in inst.sym.pins
                   and any(_near(inst.pin_xy("t"), p) for wire in body_wires for p in wire.pts)]
    if mutation == "gate":
        label = next(inst for inst in scene.insts.values() if inst.role == "port" and inst.net == "VINP")
        label.label = label.net = "VINN"
        label.attrs["n2s_net"] = "VINN"
        for wire in scene.wires:
            if wire.net == "VINP":
                wire.net = "VINN"
    elif mutation == "ds":
        if target.sym.name.endswith("_h"):
            target.flipH = not target.flipH
        else:
            target.flipV = not target.flipV
    elif mutation == "bulk_direct_contact":
        assert len(body_labels) == 1 and body_wires
        label = body_labels[0]
        old = label.pin_xy("t")
        label.x += body[0] - old[0]
        label.y += body[1] - old[1]
        scene.wires = [wire for wire in scene.wires if all(wire is not old for old in body_wires)]
    elif mutation == "bulk_to_source":
        assert len(body_labels) == 1
        body_labels[0].label = body_labels[0].net = "net023"
        body_labels[0].attrs["n2s_net"] = "net023"
        for wire in body_wires:
            wire.net = "net023"
        target.attrs["n2s_bulk"] = "net023"
    elif mutation in ("bulk_disconnect_hidden", "bulk_removed_implied", "bulk_tied_source"):
        assert body_wires
        scene.wires = [wire for wire in scene.wires if all(wire is not old for old in body_wires)]
        for label in body_labels:
            del scene.insts[label.id]
        target.attrs["n2s_bulk"] = target.attrs["n2s_b"] = "VDD"
        if mutation != "bulk_disconnect_hidden":
            target.sym = LIB["pmos3" if mutation == "bulk_removed_implied" else "pmos_lt3"]
    elif mutation == "model":
        target.attrs["n2s_model"] = "pch_26"
        target.label = target.label.replace("pch_25", "pch_26")
    elif mutation in ("w", "l", "m", "nf"):
        literal, value = {"w": ("800n", "8e-7"), "l": ("10u", "1e-5"),
                          "m": ("2", "2"), "nf": ("2", "2")}[mutation]
        target.attrs["n2s_p_" + mutation] = literal
        target.attrs["n2s_v_" + mutation] = value
        if mutation in ("w", "l"):
            target.label = target.label.replace("400n" if mutation == "w" else "20u", literal)
        else:
            target.label += " " + mutation + "=" + literal
    else:
        raise AssertionError(mutation)
    return scene


DRAWING_MUTATIONS = ("gate", "ds", "bulk_to_source", "bulk_disconnect_hidden", "bulk_removed_implied",
                     "bulk_tied_source", "model", "w", "l", "m", "nf")


def test_direct_actual_typed_rail_contact_does_not_require_a_wire_appearance(supplement):
    from scripts.verify_align_supplement import _physical_bulk
    source = load_prepared(supplement["pairs"][0])
    report = _physical_bulk(source, _mutation_scene("bulk_direct_contact"), "pch_25")
    assert report["status"] == "passed", report
    row = next(item for item in report["instances"] if item["source_instance"] == "M0")
    assert not row["wire_contacts"] and row["named_terminal_contacts"]


@native
@pytest.mark.parametrize("mutation", DRAWING_MUTATIONS)
def test_actual_final_drawing_mutations_cannot_be_repaired_by_schema(final_native, tmp_path, mutation):
    from n2s.drawio import to_drawio
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, _ = final_native
    path = tmp_path / (mutation + ".drawio")
    path.write_text(to_drawio(_mutation_scene(mutation)))
    report = verify_supplemental_artifact(row, path, out_dir=tmp_path / "check")
    assert report["status"] == "failed", report
    if mutation.startswith("bulk_"):
        assert report["explicit_bulk"]["status"] == "failed"
        row = next(item for item in report["explicit_bulk"]["instances"] if item["source_instance"] == "M0")
        if mutation == "bulk_disconnect_hidden":
            assert row["physical_bulk_role"] and not row["wire_contacts"] and not row["named_terminal_contacts"]
        elif mutation in ("bulk_removed_implied", "bulk_tied_source"):
            assert row["physical_bulk_role"] is False
    else:
        assert not report["native_required_profile"], report
    if mutation == "ds":
        fields = {issue.get("field") for issue in report["native_report"]["pin_fidelity"]["issues"]
                  if issue.get("ref") == "M0"}
        assert {"pins.d", "pins.s"} <= fields


@native
def test_unbound_previous_native_report_cannot_be_reused_even_for_original_bytes(final_native, tmp_path):
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, positive = final_native
    old = deepcopy(positive["native_report"])
    old.pop("supplemental_artifact_binding")
    rejected = verify_supplemental_artifact(row, ARTIFACT, native_report=old, out_dir=tmp_path)
    assert rejected["status"] == "failed" and "receipt" in rejected["error"]


@native
@pytest.mark.parametrize("mutation", ("gate", "ds", "model", "w"))
@pytest.mark.parametrize("bound", [False, True])
def test_changed_drawio_never_inherits_an_old_native_positive(final_native, tmp_path, mutation, bound):
    from n2s.drawio import to_drawio
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, positive = final_native
    old = deepcopy(positive["native_report"])
    if not bound:
        old.pop("supplemental_artifact_binding")
    path = tmp_path / "changed.drawio"
    path.write_text(to_drawio(_mutation_scene(mutation)))
    rejected = verify_supplemental_artifact(row, path, native_report=old, out_dir=tmp_path / "check")
    assert rejected["status"] == "failed" and "receipt" in rejected["error"]


@native
def test_legacy_failed_receipt_and_fixed_native_cannot_attest_a_ds_wrong_actual_drawing(final_native, tmp_path):
    from n2s.drawio import to_drawio
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, positive = final_native
    path = tmp_path / "ds_changed.drawio"
    path.write_text(to_drawio(_mutation_scene("ds")))
    failed = verify_supplemental_artifact(row, path, out_dir=tmp_path / "failed")
    assert failed["status"] == failed["drawing_pin_fidelity"]["status"] == "failed"
    assert "supplemental_artifact_binding" not in failed["native_report"]
    # Pre-closure helper versions emitted a binding even after strict failure.
    # A separately fixed .sch must not certify the still wrong draw.io D/S roles.
    legacy = deepcopy(positive["native_report"])
    legacy["supplemental_artifact_binding"] = failed["artifact_binding"]
    rejected = verify_supplemental_artifact(row, path, native_report=legacy, out_dir=tmp_path / "legacy")
    assert rejected["native_required_profile"]
    assert rejected["explicit_bulk"]["status"] == "passed"
    assert rejected["drawing_pin_fidelity"]["status"] == rejected["status"] == "failed"


@native
@pytest.mark.parametrize("mutation", ("delete", "order", "ordinary_label"))
def test_actual_native_typed_boundary_changes_fail_with_bound_original_drawio(final_native, tmp_path, mutation):
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, positive = final_native
    old = deepcopy(positive["native_report"])
    directory = tmp_path / "bundle"
    shutil.copytree(old["native"]["bundle"], directory)
    path = next(directory.glob("*.sch"))
    lines = path.read_text().splitlines()
    indexes = [i for i, line in enumerate(lines) if "devices/iopin.sym" in line]
    assert len(indexes) >= 2
    if mutation == "delete":
        del lines[indexes[0]]
    elif mutation == "order":
        lines[indexes[0]], lines[indexes[1]] = lines[indexes[1]], lines[indexes[0]]
    else:
        lines[indexes[0]] = lines[indexes[0]].replace("devices/iopin.sym", "devices/lab_pin.sym")
    path.write_text("\n".join(lines) + "\n")
    old["native"]["bundle"] = str(directory)
    rejected = verify_supplemental_artifact(row, ARTIFACT, native_report=old, out_dir=tmp_path / "check")
    assert rejected["status"] == "failed"
    assert rejected["explicit_bulk"]["status"] == "passed"
    assert rejected["native_report"]["ports"]["status"] == "not_declared"
    assert rejected["native_report"]["inferred_native_boundary"]["status"] == "failed"
    assert not rejected["native_required_profile"]


@native
def test_superseded_original_bulk4_artifact_does_not_pass_corrected_ground_source(supplement, tmp_path):
    from scripts.verify_align_supplement import verify_supplemental_artifact
    stale = ARTIFACT.with_name("clocked_comparator_bulk4_superseded_ground_context.drawio")
    assert hashlib.sha256(stale.read_bytes()).hexdigest() == (
        "33dc104a557f9f67a855135710d61389b7118708b26ad4b2f0e2f83ff4ab7430")
    report = verify_supplemental_artifact(supplement["pairs"][0], stale, out_dir=tmp_path)
    assert report["explicit_bulk"]["status"] == "passed"  # M0/M1 bodies remain genuinely attached.
    assert report["status"] == report["drawing_pin_fidelity"]["status"] == "failed"
    assert any(issue.get("expected") == "GND" and issue.get("actual") == "0"
               for issue in report["drawing_pin_fidelity"]["issues"])
    assert "supplemental_artifact_binding" not in report["native_report"]


@native
@pytest.mark.parametrize('change', ['missing_policy', 'wrong_version', 'wrong_hash'])
def test_current_positive_receipt_requires_exact_source_interpretation(final_native, tmp_path, change):
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, positive = final_native
    old = deepcopy(positive['native_report'])
    binding = old['supplemental_artifact_binding']
    if change == 'missing_policy':
        binding.pop('source_parse_policy_version')
        binding.pop('source_parse_policy_sha256')
    else:
        binding['source_parse_policy_version' if change == 'wrong_version' else
                'source_parse_policy_sha256'] = 'previous_context'
    report = verify_supplemental_artifact(row, ARTIFACT, native_report=old, out_dir=tmp_path)
    assert report['status'] == 'failed' and 'interpretation policy' in report['error']
    assert not report['native_required_profile']


@native
@pytest.mark.parametrize('mutation', ['w', 'model', 'orientation'])
def test_changed_actual_native_bundle_never_inherits_bound_positive(final_native, tmp_path, mutation):
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, positive = final_native
    old = deepcopy(positive['native_report'])
    directory = tmp_path / 'actual_mutated_bundle'
    shutil.copytree(old['native']['bundle'], directory)
    path = next(directory.glob('*.sch'))
    original = path.read_text()
    lines = original.splitlines()
    index = next(i for i, line in enumerate(lines) if 'name=M0 ' in line)
    line = lines[index]
    if mutation == 'w':
        assert 'w=400n' in line
        lines[index] = line.replace('w=400n', 'w=800n')
    elif mutation == 'model':
        assert 'model=pch_25' in line
        lines[index] = line.replace('model=pch_25', 'model=pch_26')
    else:
        # Rotate the real native symbol: actual pin locations change, not metadata.
        tokens = line.split()
        assert tokens[4] == '0'
        tokens[4] = '2'
        lines[index] = ' '.join(tokens)
    path.write_text('\n'.join(lines) + '\n')
    assert path.read_text() != original
    old['native']['bundle'] = str(directory)
    report = verify_supplemental_artifact(row, ARTIFACT, native_report=old, out_dir=tmp_path / 'check')
    assert report['explicit_bulk']['status'] == report['drawing_pin_fidelity']['status'] == 'passed'
    assert report['status'] == 'failed' and not report['native_required_profile']
