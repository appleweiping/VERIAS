"""Source-faithful ALIGN adapters: topology preservation and honest blockers."""
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from n2s.align_inputs import load_prepared, normalize_source, prepare_all, prepare_pair


ROOT = Path(__file__).resolve().parents[2]


def prepare(tmp_path, text, *, top="CELL", parameter_context=None):
    source = tmp_path / "source"
    source.mkdir()
    (source / "fixture.sp").write_text(text)
    record = {"id": "fixture", "primary_netlist": "fixture.sp", "images": []}
    decision = {"source_file": "fixture.sp", "top": top,
                "scope": "declared_dut" if top else "whole_deck",
                "official_match_status": "unreviewed", "official_match_notes": []}
    return prepare_pair(source, record, tmp_path / "out", decision=decision,
                        parameter_context=parameter_context)


def test_mixed_dialect_named_hierarchy_and_x_mos_preserve_all_pins(tmp_path):
    text = """global 0
parameters width=2u
subckt INV in out vdd vss
M1 (out in vss vss) nmos w=width l=1u
M2 (out in vdd vdd) pmos w=width l=1u
ends INV
subckt CELL i o vdd vss
I0 i o vdd vss INV
X9 n1 n1 vss vss nmos w=width l=1u
ends CELL
"""
    result = prepare(tmp_path, text)
    assert result["input_status"] == "parsed"
    assert result["requires_registry"] is True
    c = load_prepared(result)
    devs = {d.name: d for d in c.devices}
    assert set(devs) == {"I0/M1", "I0/M2", "X9"}
    assert devs["I0/M1"].pins == {"d": "o", "g": "i", "s": "vss", "b": "vss"}
    assert devs["X9"].pins == {"d": "n1", "g": "n1", "s": "vss", "b": "vss"}
    assert str(devs["X9"].params["w"].value) == "0.000002"
    assert result["official_match_status"] == "unreviewed"
    assert result["simulation_ready"] is False
    trace = json.loads(Path(result["trace_path"]).read_text())
    assert sorted(n for r in trace["trace"] for n in r["source_lines"]) == list(range(1, 11))
    assert any("explicit_master_parenthesized_instance" in r["transformations"] for r in trace["trace"])


def test_scope_selection_records_every_excluded_source_line(tmp_path):
    text = """.param width=2u
.PSS
.subckt UNUSED x y
Xbad x y body mystery
.ends UNUSED
.subckt CELL d g s b
M0 d g s b nmos w=width l=1u
.ends CELL
Vtest vdd 0 1
"""
    result = prepare(tmp_path, text)
    assert result["input_status"] == "parsed"
    assert result["n_devices"] == 1
    trace = json.loads(Path(result["trace_path"]).read_text())
    excluded = {n for r in trace["trace"] if r["disposition"] == "excluded_by_scope" for n in r["source_lines"]}
    assert excluded == {2, 3, 4, 5, 9}
    assert sorted(n for r in trace["trace"] for n in r["source_lines"]) == list(range(1, 10))
    assert "Vtest" in Path(result["source_path"]).read_text()
    assert "Vtest" not in Path(result["normalized_path"]).read_text()


@pytest.mark.parametrize("instance", ["XL a b body ind", "XC a b body moscap", "XC a b body supply mimcap"])
def test_unknown_multiterminal_pdk_is_blocked_without_lost_pin(tmp_path, instance):
    result = prepare(tmp_path, ".subckt CELL a b body supply\n" + instance + "\n.ends CELL\n")
    assert result["input_status"] == "blocked"
    assert instance in Path(result["normalized_path"]).read_text()
    with pytest.raises(ValueError):
        load_prepared(result)


def test_case_sensitive_spectre_nodes_cannot_merge_silently(tmp_path):
    result = prepare(tmp_path, """global 0
subckt CELL a b
M0 (a b Foo 0) nmos
M1 (foo b 0 0) nmos
ends CELL
""")
    assert result["input_status"] == "blocked"
    assert result["blocker_class"] == "case_sensitive_source_ambiguity"
    assert "Foo/foo" in result["blocked_reason"]


def test_literal_bare_master_trace_survives_primitive_kind_canonicalization(tmp_path):
    result = prepare(tmp_path, "subckt CELL d g s b\nM0 (d g s b) pmos w=2u\nends CELL\n")
    assert result["input_status"] == "parsed"
    device = load_prepared(result).devices[0]
    assert device.kind == "pmos"
    assert device.kind_source == "keyword"
    assert device.model is None  # Existing parser contract, explicitly disclosed.
    trace = json.loads(Path(result["trace_path"]).read_text())
    assert trace["original_fields"][0]["master"] == "pmos"
    assert "Device.model may therefore be None" in result["primitive_canonicalization"]
    assert "M0 (d g s b) pmos w=2u" in Path(result["normalized_path"]).read_text()


def test_unknown_custom_named_spectre_model_cannot_turn_into_bare_pmos(tmp_path):
    text = "subckt CELL d g s b\nM0 (d g s b) pch_25 w=2u\nends CELL\n"
    result = prepare(tmp_path, text)
    assert result["input_status"] == "blocked"
    assert "pch_25" in result["blocked_reason"]
    assert "pch_25" in Path(result["normalized_path"]).read_text()
    trace = json.loads(Path(result["trace_path"]).read_text())
    assert trace["original_fields"][0]["master"] == "pch_25"


@pytest.mark.parametrize("text", [
    "parameters gain=1M\nsubckt CELL a b\nR0 (a b) resistor r=gain\nends CELL\n",
    "subckt CELL d g s b\nM0 d g s b nmos w=1M l=1u\nends CELL\n",
    "parameters gain=2*1M\nsubckt CELL a b\nR0 (a b) resistor r=gain\nends CELL\n",
    "parameters gain=25%\nsubckt CELL a b\nR0 (a b) resistor r=gain\nends CELL\n",
])
def test_spectre_numeric_semantics_are_blocked_in_value_positions(tmp_path, text):
    result = prepare(tmp_path, text)
    assert result["input_status"] == "blocked"
    assert result["blocker_class"] == "spectre_numeric_or_identifier_semantics"
    assert "numeric dialect ambiguity" in result["blocked_reason"]
    # Fail closed without rewriting parameter values or positional syntax.
    assert "1M" in Path(result["normalized_path"]).read_text() or "25%" in Path(result["normalized_path"]).read_text()


@pytest.mark.parametrize("declarations,body", [
    ("parameters A=1k a=2k", "R0 (p n) resistor r=A\nR1 (p n) resistor r=a"),
    ("parameters A=1k", "parameters a=2k\nR0 (p n) resistor r=A"),
    ("parameters A=1k", "R0 (p n) resistor r=a"),
])
def test_parameter_spelling_must_survive_scope_and_reference_binding(tmp_path, declarations, body):
    result = prepare(tmp_path, f"{declarations}\nsubckt CELL p n\n{body}\nends CELL\n")
    assert result["input_status"] == "blocked"
    assert result["blocker_class"] == "spectre_numeric_or_identifier_semantics"
    assert "parameter" in result["blocked_reason"]


def test_case_sensitive_subcircuit_reference_cannot_bind_wrong_spelling(tmp_path):
    result = prepare(tmp_path, "subckt foo p n\nR0 (p n) resistor r=1k\nends foo\n"
                     "subckt CELL p n\nI0 (p n) FOO\nends CELL\n")
    assert result["input_status"] == "blocked"
    assert "cell reference 'FOO'" in result["blocked_reason"]


def test_parameter_override_cannot_bind_a_differently_cased_default(tmp_path):
    result = prepare(tmp_path, "subckt child p n a=1k\nR0 (p n) resistor r=a\nends child\n"
                     "subckt CELL p n\nI0 (p n) child A=2k\nends CELL\n")
    assert result["input_status"] == "blocked"
    assert "parameter override 'A'" in result["blocked_reason"]


def test_numeric_guard_does_not_rewrite_nodes_or_custom_model_identifiers(tmp_path):
    text = "subckt CELL node1M gate source body\nM0 (node1M gate source body) model1M w=2u\nends CELL\n"
    result = prepare(tmp_path, text)
    assert "numeric dialect ambiguity" not in result["blocked_reason"]
    normalized = Path(result["normalized_path"]).read_text()
    assert "node1M" in normalized and "model1M" in normalized and "w=2u" in normalized


@pytest.mark.parametrize("text,master", [
    ("M0 (d g s b) pch_hvt w=2u l=1u\n", "pch_hvt"),
    ("X0 d g s b mystery\n", "mystery"),
])
def test_flat_unknown_primitive_is_not_ready_without_a_definition(tmp_path, text, master):
    result = prepare(tmp_path, text, top=None)
    assert result["input_status"] == "blocked"
    assert "unresolved flat primitive/subcircuit" in result["blocked_reason"]
    assert master in result["blocked_reason"]
    assert master in Path(result["normalized_path"]).read_text()


def test_hspice_case_insensitivity_is_existing_source_semantics(tmp_path):
    result = prepare(tmp_path, ".subckt CELL d1 g s b\nM0 D1 g s b nmos\n.ends CELL\n")
    assert result["input_status"] == "parsed"
    assert result["n_devices"] == 1


def test_multiline_source_and_comments_have_one_owner():
    text = """* header
parameters a=2u \\
 b=1u
subckt CELL d g s b
M0 d g s b nmos w=a
* comment between a statement and its continuation
+ l=b
ends CELL
"""
    result = normalize_source(text, top="CELL")
    assert sorted(n for r in result["trace"] for n in r["source_lines"]) == list(range(1, 9))
    assert "w=a l=b" in " ".join(result["text"].split())
    assert result["text"].splitlines()[-1] == ".ends CELL"


def test_parameter_context_changes_no_device_value_and_is_not_simulation_evidence(tmp_path):
    text = ".subckt CELL a b\nc0 a b c0\nr0 a b r0\n.ends CELL\n"
    context = [{"text": ".param c0=0.5p\n.param r0=2.5k\n", "source": "official-context-fixture",
                "authority": "upstream_placeholder_context", "warning": "placeholder"}]
    result = prepare(tmp_path, text, parameter_context=context)
    assert result["input_status"] == "parsed"
    assert result["parameter_authority"] == "upstream_placeholder_context"
    assert result["simulation_ready"] is False
    assert "c0 a b c0" in Path(result["normalized_path"]).read_text()
    c = load_prepared(result)
    assert len(c.devices) == 2
    assert c.devices[0].params_raw["value"] == "c0"
    trace = json.loads(Path(result["trace_path"]).read_text())
    assert len(trace["context_trace"]) == 2
    assert all(x["authority"] == "upstream_placeholder_context" for x in trace["context_trace"])


def test_all_39_sources_are_retained_and_known_blockers_are_data(tmp_path):
    pairs_dir = ROOT / "data/align_pairs"
    manifest_path = pairs_dir / "manifest_r5.json"
    manifest = json.loads(manifest_path.read_text())
    originals = {str(pairs_dir / pair["id"] / item["file"]): item["sha256"]
                 for pair in manifest["pairs"] for item in pair["images"] + pair["netlists"]}
    before = {path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in originals}
    result = prepare_all(pairs_dir, tmp_path / "out", manifest_path=manifest_path)
    assert result["unexpected_failures"] == []
    assert len(result["pairs"]) == 39
    assert {x["id"] for x in result["pairs"]} == {x["id"] for x in manifest["pairs"]}
    blocked = {x["id"] for x in result["pairs"] if x["input_status"] == "blocked"}
    assert blocked == {
        "cdb_lfa_comparator_clocked",
        "cdb_pm_charge_pump", "cdb_pm_gate_driver_dldo", "cdb_rf_bandpass_filter", "cdb_rf_lna", "cdb_rf_mixer", "cdb_rf_oscillator",
    }
    assert all(x["official_match_status"] != "matched" for x in result["pairs"])
    assert {path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in originals} == before == originals
    sc = next(x for x in result["pairs"] if x["id"] == "cdb_lfa_telescopic_ota_fully_differential_sc_cmfb")
    assert sc["n_devices"] == 10
    assert sc["official_match_status"] == "scope_mismatch"
    ota = next(x for x in result["pairs"] if x["id"] == "cdb_tb_single_ended_ota_testbench_2s_ota")
    assert ota["input_status"] == "parsed" and ota["parameter_authority"] == "upstream_placeholder_context"
    driver = next(x for x in result["pairs"] if x["id"] == "cdb_pm_gate_driver_dldo")
    assert driver["reference_image"] == "Schematic.PNG"
    assert driver["auxiliary_images"] == ["Circuit_diagram_gate_driver.PNG"]


def test_archived_official_placeholder_context_relocates_without_external_paths(tmp_path):
    original = ROOT / "data/align_pairs"
    manifest = json.loads((original / "manifest.json").read_text())
    pair = next(x for x in manifest["pairs"] if x["id"] == "cdb_tb_single_ended_ota_testbench_2s_ota")
    relocated = tmp_path / "fresh-checkout/data/align_pairs"
    (relocated / pair["id"]).mkdir(parents=True)
    shutil.copyfile(original / pair["id"] / pair["primary_netlist"], relocated / pair["id"] / pair["primary_netlist"])
    shutil.copytree(original / "context", relocated / "context")
    manifest["pairs"] = [pair]
    (relocated / "manifest.json").write_text(json.dumps(manifest))
    result = prepare_all(relocated, tmp_path / "prepared")
    assert result["summary"] == {"parsed": 1}
    assert result["unexpected_failures"] == []
    assert result["pairs"][0]["n_devices"] == 10
    assert result["pairs"][0]["source_path"].startswith(str(relocated))
