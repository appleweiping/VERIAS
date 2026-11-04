"""Verified official additions retain source identity without generic PDK guesses."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import shutil
import sys

import pytest

from n2s.align_inputs import load_prepared, normalize_source, prepare_all, prepare_pair


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/align_pairs"
OLD_BLOCKED = {"cdb_lfa_comparator_clocked", "cdb_pm_charge_pump", "cdb_pm_gate_driver_dldo",
               "cdb_rf_bandpass_filter", "cdb_rf_lna", "cdb_rf_mixer", "cdb_rf_oscillator"}
PRIMITIVE_PINS = {
    "prim_switch": [("D", "G", "S", "S")],
    "prim_dcl": [("D", "D", "S", "S")],
    "prim_dp": [("DA", "GA", "S", "S"), ("DB", "GB", "S", "S")],
    "prim_ccp_s": [("DA", "DB", "S", "S"), ("DB", "DA", "S", "S")],
    "prim_ccp": [("DA", "DB", "SA", "SA"), ("DB", "DA", "SB", "SB")],
    "prim_cm": [("DA", "DA", "S", "S"), ("DB", "DA", "S", "S")],
    "prim_cmfb": [("DA", "DA", "S", "S"), ("DB", "GB", "S", "S")],
    "prim_cmc": [("DA", "G", "SA", "SA"), ("DB", "G", "SB", "SB")],
    "prim_cmc_s": [("DA", "G", "S", "S"), ("DB", "G", "S", "S")],
    "prim_ls": [("DA", "DA", "SA", "SA"), ("DB", "DA", "SB", "SB")],
    "prim_dummy": [("S", "S", "S", "S")],
    "prim_dummy1": [("D", "S", "S", "S")],
    "prim_decap": [("S", "G", "S", "S")],
}


@pytest.fixture(scope="module")
def prepared(tmp_path_factory):
    destination = tmp_path_factory.mktemp("strict55")
    return prepare_all(DATA, destination)


def meta(prepared, ident):
    return next(row for row in prepared["pairs"] if row["id"] == ident)


def test_new_55_manifest_retains_original_39_identity_and_blockers(prepared):
    original = json.loads((DATA / "manifest_r5.json").read_text())
    combined = json.loads((DATA / "manifest.json").read_text())
    old = {row["id"]: row for row in original["pairs"]}
    new = {row["id"]: row for row in combined["pairs"]}
    assert len(old) == 39 and len(new) == 55
    assert all(new[ident] == row for ident, row in old.items())
    assert prepared["unexpected_failures"] == []
    assert prepared["summary"] == {"parsed": 47, "blocked": 8}
    assert {row["id"] for row in prepared["pairs"] if row["input_status"] == "blocked"} == (
        OLD_BLOCKED | {"cdb_lfa_comparator_clocked_alt"})
    assert sum(meta(prepared, ident)["input_status"] == "parsed" for ident in old) == 32
    for ident in OLD_BLOCKED | {"cdb_lfa_comparator_clocked_alt"}:
        assert not meta(prepared, ident)["simulation_ready"]
    assert "pch_25" in meta(prepared, "cdb_lfa_comparator_clocked_alt")["blocked_reason"]
    assert all(row["official_match_status"] != "matched" for row in prepared["pairs"])
    for pair in original["pairs"]:
        for entry in pair["netlists"] + pair["images"]:
            assert hashlib.sha256((DATA / pair["id"] / entry["file"]).read_bytes()).hexdigest() == entry["sha256"]


@pytest.mark.parametrize("ident", sorted(PRIMITIVE_PINS))
def test_each_primitive_preserves_official_ordered_pin_ties_and_symbolic_geometry(prepared, ident):
    row = meta(prepared, ident)
    circuit = load_prepared(row)
    assert row["input_status"] == "parsed" and not row["simulation_ready"]
    assert all(device.kind == "nmos" for device in circuit.devices)
    assert [tuple(device.pins[pin] for pin in ("d", "g", "s", "b"))
            for device in circuit.devices] == PRIMITIVE_PINS[ident]
    assert circuit.params == {}  # No invented numerical W or template sizing context.
    for device in circuit.devices:
        assert device.params["w"].value is None
        assert device.params_raw["w"] in ("w", "w1")
        assert device.params_raw["l"] in ("l1", "90n")
    assert row["official_sources"]
    assert all(source["local_sha256"] == source.get("crop_sha256", source["sha256"])
               for source in row["official_sources"])
    assert "NMOS" in Path(row["normalized_path"]).read_text()
    if ident == "prim_dummy":
        assert row["official_match_status"] == "source_image_ambiguity"


@pytest.mark.parametrize("ident", sorted(set(PRIMITIVE_PINS) - {"prim_cmfb"}))
def test_template_trace_covers_all_original_physical_lines_including_excluded_definitions(prepared, ident):
    row = meta(prepared, ident)
    original = Path(row["source_path"]).read_text().splitlines()
    trace = json.loads(Path(row["trace_path"]).read_text())["trace"]
    assert {line for statement in trace for line in statement["source_lines"]} == set(range(1, len(original) + 1))
    for statement in trace:
        if len(statement["source_lines"]) == 1:
            assert statement["raw"].rstrip("\r\n") == original[statement["source_lines"][0] - 1]
    assert any(statement["disposition"] == "excluded_by_scope" for statement in trace)
    for statement in trace:
        if "official_selected_template_closing_name_correction" in statement["transformations"]:
            assert statement["tokens"][1].lower() != row["top"].lower()
            assert statement["normalized"] == ".ends " + row["top"]


def test_cmfb_expansion_retains_verilog_binding_template_literals_and_uninterpreted_suffix(prepared):
    row = meta(prepared, "prim_cmfb")
    trace = json.loads(Path(row["trace_path"]).read_text())
    provenance = trace["source_adaptation"]
    original = Path(row["source_path"]).read_text()
    assert provenance["raw_source"] == original
    assert provenance["module_ports"] == ["DA", "S", "DB", "GB"]
    calls = provenance["instances"]
    assert [call["original_primitive"] for call in calls] == [
        "DCL_NMOS_n10_X1_Y1", "Switch_NMOS_n10_X3_Y1"]
    assert [call["uninterpreted_layout_suffix"] for call in calls] == ["_n10_X1_Y1", "_n10_X3_Y1"]
    for call in calls:
        assert call["original_primitive"] in original.splitlines()[call["source_line"] - 1]
        assert "NMOS" in call["template_raw"]
    assert calls[0]["template_fields"]["parameters"] == ["w=w", "l=90n"]
    assert calls[1]["template_fields"]["parameters"] == ["w=w1", "l=l1"]
    assert calls[1]["port_bindings"] == [["D", "DB"], ["G", "GB"], ["S", "S"]]


@pytest.mark.parametrize("ident", ["a2019_telescopic_ota_visio", "a2019_telescopic_ota_virtuoso"])
def test_2019_dut_retains_same_source_parameter_current_direction_and_all_mos(prepared, ident):
    row = meta(prepared, ident)
    circuit = load_prepared(row)
    assert row["n_devices"] == 11 and row["kinds"] == {"nmos": 6, "pmos": 4, "isrc": 1}
    assert circuit.params["idc"].value == Decimal("20e-6")
    current = next(device for device in circuit.devices if device.name == "i3")
    assert current.pins == {"p": "vdd!", "n": "net1"}
    assert current.params["dc"].value == Decimal("20e-6")
    assert current.params_raw["dc"] == "idc"
    assert "i3 vdd! net1 DC=idc" in Path(row["normalized_path"]).read_text()
    assert {"vdd!"} <= circuit.globals
    assert not row["simulation_ready"] and row["parameter_authority"] == "source_symbolic_or_literal"


@pytest.mark.parametrize("changed", ["source", "crop"])
def test_changed_archived_source_or_crop_is_blocked_by_provenance(tmp_path, changed):
    records = json.loads((DATA / "manifest.json").read_text())["pairs"]
    record = next(row for row in records if row["id"] == "prim_dcl")
    source = tmp_path / "source"
    shutil.copytree(DATA / record["id"], source)
    path = source / (record["primary_netlist"] if changed == "source" else "official.png")
    path.write_bytes(path.read_bytes() + b"changed")
    result = prepare_pair(source, record, tmp_path / "prepared")
    assert result["input_status"] == "blocked"
    assert "provenance mismatch" in result["blocked_reason"]


def test_explicit_template_closing_correction_retains_raw_source_and_device_body(tmp_path):
    records = json.loads((DATA / "manifest.json").read_text())["pairs"]
    record = deepcopy(next(row for row in records if row["id"] == "prim_dcl"))
    source = tmp_path / "source"
    shutil.copytree(DATA / record["id"], source)
    path = source / record["primary_netlist"]
    text = path.read_text().replace(".ends DCL_NMOS_S", ".ends unrelated_template", 1)
    path.write_text(text)
    record["netlists"][0]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    result = prepare_pair(source, record, tmp_path / "prepared")
    assert result["input_status"] == "parsed"
    trace = json.loads(Path(result["trace_path"]).read_text())["trace"]
    correction = next(row for row in trace if
                      "official_selected_template_closing_name_correction" in row["transformations"])
    assert correction["raw"].strip() == ".ends unrelated_template"
    assert correction["normalized"] == ".ends DCL_NMOS_S"
    circuit = load_prepared(result)
    assert circuit.devices[0].pins == {"d": "D", "g": "D", "s": "S", "b": "S"}
    assert path.read_text() == text
    plain = normalize_source(".subckt CELL D G S\nM1 D G S S NMOS\n.ends wrong\n", top="CELL")
    assert ".ends wrong" in plain["text"]  # The general adapter never guesses this correction.


@pytest.mark.parametrize("mutation", ["missing_port", "unknown_statement"])
def test_cmfb_never_silently_drops_unknown_statements_or_missing_connections(tmp_path, mutation):
    records = json.loads((DATA / "manifest.json").read_text())["pairs"]
    record = deepcopy(next(row for row in records if row["id"] == "prim_cmfb"))
    source = tmp_path / "source"
    shutil.copytree(DATA / record["id"], source)
    path = source / record["primary_netlist"]
    text = path.read_text()
    if mutation == "missing_port":
        text = text.replace(".D(DB), .G(GB), .S(S)", ".D(DB), .G(GB)")
    else:
        text = text.replace("input DA, S, DB, GB;", "input DA, S, DB, GB;\nwire unexpected;")
    path.write_text(text)
    # A deliberately updated fixture manifest exercises semantic admission beyond the byte guard.
    record["netlists"][0]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    result = prepare_pair(source, record, tmp_path / "prepared")
    assert result["input_status"] == "blocked"
    assert "unsupported" in result["blocked_reason"] or "incomplete" in result["blocked_reason"]


@pytest.mark.parametrize("archived", [False, True])
def test_cli_separates_strict_metadata_from_claude_recipes(tmp_path, monkeypatch, archived):
    from scripts import prepare_align_review as cli
    checkout = tmp_path / "checkout"
    recipes = checkout / "data/align_pairs/inputs.json"
    recipes.parent.mkdir(parents=True)
    original = (DATA / "inputs.json").read_bytes()
    recipes.write_bytes(original)
    monkeypatch.setattr(cli, "ROOT", checkout)
    args = ["prepare_align_review", "--pairs", str(DATA), "--output", str(tmp_path / "out")]
    if archived:
        args += ["--original-manifest", str(DATA / "manifest_r5.json")]
    monkeypatch.setattr(sys, "argv", args)
    assert cli.main() is False  # Known blockers remain data, not unexpected failures.
    strict = json.loads((recipes.parent / "strict_inputs.json").read_text())
    assert strict["summary"] == ({"parsed": 32, "blocked": 7} if archived else {"parsed": 47, "blocked": 8})
    assert len(strict["pairs"]) == (39 if archived else 55)
    assert recipes.read_bytes() == original
