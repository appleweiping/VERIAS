"""Eligibility must not manufacture dimensions, model compatibility or evidence."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace as NS
from decimal import Decimal

import pytest

from n2s.netlist import parse_top
from n2s.semantics import Canon


spec = importlib.util.spec_from_file_location(
    "diagnose_align_numerics", Path(__file__).resolve().parents[2] / "scripts/diagnose_align_numerics.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def device(name="M1", kind="nmos", **params):
    return NS(name=name, kind=kind, params=params, params_raw=params, model=None, dialect="spice")


def conditions(*devices):
    return audit.parameter_inventory(NS(devices=devices, dialect="spice"))[1]


def test_finfet_has_no_invented_planar_width_and_nf_is_not_dropped():
    ds, issues = audit.parameter_inventory(NS(
        devices=[device(l="20n", nfin="8", nf="1")], dialect="spice"))
    assert "w" not in ds[0]["effective_params"]
    assert ds[0]["effective_params"]["nf"] == "1"
    assert {x.get("parameter") for x in issues if x["code"] == "compatible_model_parameter_required"} == {"nf", "nfin"}
    assert {x["parameter"] for x in issues if x["code"] == "missing_planar_dimension"} == {"w"}


def test_symbolic_sizes_geometric_passive_and_nonpositive_sizes_stay_blocked():
    issues = conditions(device(w="w1", l="0"), device("R1", "res", lr="1u", wr="2u"))
    assert {i["code"] for i in issues} == {"unresolved_scalar", "invalid_scalar", "explicit_passive_value_required"}
    assert any(i.get("text") == "w1" for i in issues)


def test_source_waveform_is_explicitly_unreviewed_not_a_hashed_scalar():
    ds, issues = audit.parameter_inventory(NS(devices=[device("V1", "vsrc", value="AC 0.5 180")], dialect="spice"))
    assert ds[0]["source_spec_requires_review"] is True
    assert ds[0]["literal_values"] == {}
    assert not issues


def test_unresolved_source_dc_remains_visible_even_with_structured_ac():
    issues = conditions(device("V1", "vsrc", value="AC 0.5 180", dc="bias_unknown"))
    assert issues == [{"code": "unresolved_scalar", "parameter": "dc", "text": "bias_unknown", "device": "V1"}]


def test_missing_artifact_is_distinct_from_failed_existing_artifact(tmp_path):
    assert audit.artifact_inventory(None)["status"] == "not_yet_generated"
    assert audit.artifact_inventory({"artifacts": {"native_report": str(tmp_path / "absent")}})["status"] == "generated_not_verified_or_incomplete"


def test_reported_pass_requires_actual_bundle_and_native_bytes(tmp_path):
    drawing, netlist = tmp_path / "drawio", tmp_path / "actual.sp"
    drawing.write_text("drawing")
    netlist.write_text("actual")
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    schematic = bundle / "actual.sch"
    schematic.write_text("native saved file")
    report = {k: {"status": "passed"} for k in ("native", "native_artifact", "structure", "name_bound", "pin_fidelity", "ports")}
    report["native"].update(bundle=str(bundle), netlist=str(netlist))
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report))
    record = {"saved_structure": {"status": "passed"}, "artifacts": {"drawio": str(drawing), "native_report": str(path)}}
    observed = audit.artifact_inventory(record)
    assert observed["reported_verified"]
    assert observed["simulation_mode"] == "not_yet_checked"
    assert any(r.get("sha256") for r in observed["receipts"] if r["path"] == str(schematic))
    # This is only report-inventory status, not an independent physical audit.
    # An old report without the new required physical axis cannot claim it.
    physical = report.pop("native_artifact")
    path.write_text(json.dumps(report))
    assert not audit.artifact_inventory(record)["reported_verified"]
    report["native_artifact"] = physical
    path.write_text(json.dumps(report))
    schematic.unlink()
    assert not audit.artifact_inventory(record)["reported_verified"]


def test_receipt_skips_symlinks_and_hashes_original_bytes(tmp_path):
    original = tmp_path / "original"
    original.write_bytes(b"unaltered\r\n")
    link = tmp_path / "link"
    link.symlink_to(original)
    assert audit.receipt(link)["status"] == "symlink_skipped"
    assert audit.receipt(original)["size"] == 11


def test_literal_source_still_needs_models_bench_and_same_source_binding(tmp_path, monkeypatch):
    source = tmp_path / "source.sp"
    source.write_text("M1 d g s b nmos w=1u l=1u\n")
    trace = tmp_path / "trace.json"
    trace.write_text('{}')
    c = NS(devices=[device(w="1u", l="1u")], dialect="spice", ports=["d", "g", "s", "b"])
    monkeypatch.setattr(audit, "load_prepared", lambda _: c)
    meta = {"id": "case", "source_path": str(source), "normalized_path": str(source),
            "trace_path": str(trace), "source_sha256": audit.receipt(source)["sha256"]}
    row = audit.audit_case(meta, {"source_preparation": {"source_sha256": "different"}})
    assert row["source_hash_matches_manifest"]
    assert row["scalar_completeness"] == "known_scalar_values_present"
    assert row["numerical_status"] == "not_simulatable"
    assert "explicit_reviewed_testbench_required" in row["blockers"]
    assert "artifact_source_binding_not_verified" in row["blockers"]
    assert row["artifact"]["source_binding_status"] == "unbound_or_different"
    del meta["source_sha256"]
    source.unlink()
    assert not audit.audit_case(meta)["source_hash_matches_manifest"]


def test_existing_parser_resolved_dc_is_known_while_expression_text_is_retained():
    text = ".param idc=20u\n.subckt top out\nI3 out 0 dc=idc\n.ends\n"
    c = parse_top(text, "top", profile="r3", title=False)
    original = c.devices[0].params["dc"]
    assert original.value == Decimal("20e-6")
    devices, issues = audit.parameter_inventory(c)
    assert not issues
    d = devices[0]
    assert d["effective_params"]["dc"] == "idc"
    assert d["literal_values"] == {}
    assert Decimal(d["known_scalar_values"]["dc"]) == Decimal("20e-6")
    resolution = d["parameter_resolution"]["dc"]
    assert resolution["authority"] == "existing_ir_Canon.value"
    assert resolution["raw_text"] == "idc"
    assert resolution["canon_kind"] == "expr"
    assert resolution["canon_scope"] == "<top>"
    assert c.devices[0].params["dc"] is original
    changed = parse_top(text.replace("20u", "40u"), "top", profile="r3", title=False)
    modified, issues = audit.parameter_inventory(changed)
    assert not issues
    assert modified[0]["effective_params"]["dc"] == "idc"
    assert Decimal(modified[0]["known_scalar_values"]["dc"]) == Decimal("40e-6")


@pytest.mark.parametrize("parameters", ["", ".param idc=other other=idc\n"])
def test_unknown_or_cyclic_dc_is_not_re_evaluated_or_filled(parameters):
    c = parse_top(parameters + "I3 out 0 dc=idc\n", "top", profile="r3", title=False)
    assert c.devices[0].params["dc"].value is None
    devices, issues = audit.parameter_inventory(c)
    assert devices[0]["known_scalar_values"] == {}
    assert any(i["code"] == "unresolved_scalar" and i["parameter"] == "dc" for i in issues)


def test_existing_scoped_mos_values_keep_instance_authority():
    c = parse_top(".subckt cell d g s ww=2u\nM1 d g s s nmos w=ww l=1u\n.ends\n"
                  ".subckt top d g s\nX1 d g s cell ww=3u\nX2 d g s cell ww=5u\n.ends\n",
                  "top", profile="r3", title=False)
    devices, issues = audit.parameter_inventory(c)
    assert not issues
    assert {Decimal(d["known_scalar_values"]["w"]) for d in devices} == {Decimal("3e-6"), Decimal("5e-6")}
    assert {d["parameter_resolution"]["w"]["raw_text"] for d in devices} == {"ww"}
    assert len({d["parameter_resolution"]["w"]["canon_scope"] for d in devices}) == 2


@pytest.mark.parametrize("known", [Decimal("-1"), Decimal("NaN"), Decimal("Infinity")])
def test_known_ir_values_still_obey_finite_positive_dimension_checks(known):
    d = device(w="source_w", l="1u")
    d.params = dict(d.params, w=Canon("expr", "source_w", known, "<top>", "spice"))
    assert any(i["code"] == "invalid_scalar" and i["parameter"] == "w" for i in conditions(d))
