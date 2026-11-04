"""Read-only numerical eligibility inventory of strictly prepared ALIGN inputs.

This is an auditor, not a simulator or a model/bench generator. Run again as
completed saved-artifact records arrive. No missing dimensions, model bindings,
interfaces or passive values are filled in. A literal parameter is not proof
that an unidentified model supports it; nf/nfin remain explicit profile needs.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / "src", ROOT / "scripts"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

from n2s.align_inputs import load_prepared
from n2s.semantics import Canon, effective_params
from n2s.spice.numbers import parse_number
from verify_align_ngspice import required_structural_checks_passed


def receipt(path):
    """Hash bytes actually available now; never follow symlink evidence."""
    if not path:
        return {"path": None, "status": "not_recorded"}
    p = Path(path)
    if p.is_symlink() or any(parent.is_symlink() for parent in p.parents):
        return {"path": str(p), "status": "symlink_skipped"}
    if not p.is_file():
        return {"path": str(p), "status": "missing"}
    data = p.read_bytes()
    return {"path": str(p), "status": "available", "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def parameter_inventory(circuit):
    """Report source-preserving values, without assigning a numerical model."""
    devices, issues = [], []
    for d in circuit.devices:
        params = effective_params(d)
        literals = {k: parse_number(v, d.dialect or circuit.dialect or "spice")
                    for k, v in params.items()}
        values, resolutions = {}, {}
        raw_params = getattr(d, "params_raw", None) or d.params
        for key, text in params.items():
            canonical = d.params.get(key)
            # The existing parser has already resolved scope/bindings. Reading
            # its known scalar is not a second evaluator or a sizing fallback.
            known = canonical.value if isinstance(canonical, Canon) and isinstance(canonical.value, Decimal) else None
            values[key] = known if known is not None else literals[key]
            resolutions[key] = {
                "raw_text": str(getattr(raw_params.get(key), "text", raw_params.get(key))),
                "effective_text": text,
                "known_value": str(values[key]) if values[key] is not None else None,
                "literal_value": str(literals[key]) if literals[key] is not None else None,
                "authority": "existing_ir_Canon.value" if known is not None else
                             "effective_literal" if literals[key] is not None else "unresolved",
                "canon_kind": canonical.kind if isinstance(canonical, Canon) else None,
                "canon_scope": canonical.scope if isinstance(canonical, Canon) else None,
                "parameter_scope": str((getattr(d, "param_scope", None) or {}).get(key))
                                   if key in (getattr(d, "param_scope", None) or {}) else None,
            }
        details = []
        if d.kind in ("nmos", "pmos"):
            for key in ("w", "l"):
                if key not in params:
                    details.append({"code": "missing_planar_dimension", "parameter": key})
            for key, value in values.items():
                if value is None:
                    details.append({"code": "unresolved_scalar", "parameter": key, "text": params[key]})
                elif not value.is_finite() or (key in ("w", "l", "m", "nf", "nfin") and value <= 0):
                    details.append({"code": "invalid_scalar", "parameter": key, "text": params[key]})
            for key in ("nf", "nfin"):
                if key in params:
                    details.append({"code": "compatible_model_parameter_required", "parameter": key,
                                    "text": params[key]})
        elif d.kind in ("res", "cap", "ind"):
            value_key = next((k for k in ("value", {"res": "r", "cap": "c", "ind": "l"}[d.kind])
                              if k in params), None)
            if value_key is None:
                details.append({"code": "explicit_passive_value_required"})
            for key, value in values.items():
                if value is None:
                    details.append({"code": "unresolved_scalar", "parameter": key, "text": params[key]})
                elif not value.is_finite() or (key == value_key and value <= 0):
                    details.append({"code": "invalid_scalar", "parameter": key, "text": params[key]})
        elif d.kind in ("vsrc", "isrc"):
            # A structured AC/PULSE/SIN value is not a scalar. Preserve it for
            # bench review, but still flag unresolved separate DC/AC scalars.
            for key, value in values.items():
                if key != "value" and value is None:
                    details.append({"code": "unresolved_scalar", "parameter": key, "text": params[key]})
                elif value is not None and not value.is_finite():
                    details.append({"code": "invalid_scalar", "parameter": key, "text": params[key]})
        else:
            details.append({"code": "primitive_numerical_profile_required", "kind": d.kind})
        devices.append({"name": d.name, "kind": d.kind,
                        "semantic_model": str(d.model) if d.model is not None else None,
                        "effective_params": params,
                        "literal_values": {k: str(v) for k, v in literals.items() if v is not None},
                        "known_scalar_values": {k: str(v) for k, v in values.items() if v is not None},
                        "parameter_resolution": resolutions,
                        "source_spec_requires_review": d.kind in ("vsrc", "isrc"),
                        "conditions": details})
        issues.extend(dict(item, device=d.name) for item in details)
    return devices, issues


def artifact_inventory(record):
    if record is None:
        return {"status": "not_yet_generated", "reported_verified": False,
                "receipts": [], "simulation_mode": "not_available"}
    artifacts = record.get("artifacts", {})
    native_report = artifacts.get("native_report")
    report_receipt = receipt(native_report)
    report = (json.loads(Path(native_report).read_text())
              if report_receipt["status"] == "available" else {})
    native = report.get("native", {})
    paths = [artifacts.get("drawio"), native_report, native.get("netlist")]
    sim = report.get("simulation", {}).get("native", {})
    if sim.get("netlist"):
        paths.append(sim["netlist"])
    bundle = native.get("bundle")
    bundle_receipts = []
    if bundle and Path(bundle).is_dir() and not Path(bundle).is_symlink():
        bundle_receipts = [receipt(p) for p in sorted(Path(bundle).rglob("*"))
                           if p.is_file() or p.is_symlink()]
    receipts = [receipt(p) for p in paths] + bundle_receipts
    available = all(r["status"] == "available" for r in receipts) and bool(bundle_receipts)
    verified = (record.get("saved_structure", {}).get("status") == "passed"
                and required_structural_checks_passed(report) and available)
    return {"status": "reported_verified" if verified else "generated_not_verified_or_incomplete",
            "reported_verified": bool(verified),
            "verification_scope": "archived report and saved bytes; no gate or simulation rerun by this inventory",
            "receipts": receipts,
            "simulation_mode": "reported_verified" if sim.get("status") == "passed" and
            receipt(sim.get("netlist"))["status"] == "available" else "not_yet_checked",
            "bundle": bundle}


def audit_case(meta, record=None):
    source = receipt(meta["source_path"])
    normalized = receipt(meta["normalized_path"])
    trace_receipt = receipt(meta["trace_path"])
    row = {"id": meta["id"], "top": meta.get("top"), "scope": meta.get("scope"),
           "parameter_authority": meta.get("parameter_authority"),
           "source": source, "normalized_source": normalized, "preparation_trace": trace_receipt,
           "source_hash_matches_manifest": bool(source["status"] == "available" and meta.get("source_sha256")
                                                and source.get("sha256") == meta["source_sha256"]),
           "artifact": artifact_inventory(record), "numerical_status": "not_simulatable",
           "numerical_runs": 0, "pdk_equivalence_claim": False,
           "scalar_completeness": "source_load_failed",
           "dimension_policy": "Planar diagnostic requires W/L; nfin-only source may be valid for an authentic compatible FinFET model."}
    blockers = ["explicit_compatible_model_profile_required", "explicit_reviewed_testbench_required"]
    if record is not None:
        recorded = record.get("source_preparation", {})
        same_source = (recorded.get("source_sha256") == meta.get("source_sha256")
                       and recorded.get("scope") == meta.get("scope")
                       and recorded.get("top") == meta.get("top")
                       and normalized.get("sha256") is not None
                       and receipt(recorded.get("normalized_path")).get("sha256") == normalized["sha256"])
        row["artifact"]["source_binding_status"] = "passed" if same_source else "unbound_or_different"
        if not same_source:
            blockers.append("artifact_source_binding_not_verified")
            row["artifact"].update(status="generated_not_verified_or_incomplete", reported_verified=False)
    if not row["source_hash_matches_manifest"] or normalized["status"] != "available":
        blockers.append("source_evidence_unavailable_or_hash_mismatch")
    if trace_receipt["status"] != "available":
        blockers.append("preparation_trace_unavailable")
    trace = json.loads(Path(meta["trace_path"]).read_text()) if trace_receipt["status"] == "available" else {}
    entries = trace.get("trace", [])
    row["literal_masters"] = sorted({e["original_fields"]["master"] for e in entries
                                     if e.get("disposition") == "included" and
                                     isinstance(e.get("original_fields"), dict) and
                                     e["original_fields"].get("master")})
    row["source_context"] = [{"keyword": e.get("keyword"), "scope": e.get("scope"),
                              "disposition": e.get("disposition"), "raw": e.get("raw")}
                             for e in entries if e.get("keyword", "").lower() in
                             (".model", ".include", ".lib", ".param", ".ac", ".tran", ".dc", ".op", ".temp")]
    row["model_binding_status"] = "not_verified; literal master names are not numerical model definitions"
    try:
        c = load_prepared(meta)
        devices, conditions = parameter_inventory(c)
        row.update(devices=devices, n_devices=len(devices), formal_ports=list(c.ports),
                   parameter_conditions=conditions,
                   scalar_completeness=("unresolved_or_invalid" if any(i["code"] in
                       ("unresolved_scalar", "explicit_passive_value_required", "invalid_scalar")
                       for i in conditions) else "known_values_but_planar_dimensions_missing" if any(
                       i["code"] == "missing_planar_dimension" for i in conditions) else "known_scalar_values_present"),
                   existing_ir_expression_resolutions=[dict(p, device=d["name"], parameter=k)
                       for d in devices for k, p in d["parameter_resolution"].items()
                       if p["authority"] == "existing_ir_Canon.value" and p["literal_value"] is None],
                   source_specs=[{"device": d["name"], "params": d["effective_params"]}
                                 for d in devices if d["source_spec_requires_review"]])
        blockers.extend(sorted({i["code"] for i in conditions}))
        if not c.ports:
            blockers.append("whole_deck_external_bench_binding_required")
    except Exception as exc:
        row["source_load_error"] = f"{type(exc).__name__}: {exc}"
        blockers.append("prepared_source_load_failed")
    if not row["artifact"]["reported_verified"]:
        blockers.append(row["artifact"]["status"])
    if row["artifact"]["simulation_mode"] != "reported_verified":
        blockers.append("same_bundle_simulation_native_fidelity_not_yet_checked")
    row["blockers"] = blockers
    return row


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True, help="strict preparation manifest")
    p.add_argument("--run", type=Path, required=True, help="current RUN_MANIFEST.json")
    p.add_argument("--out", type=Path, required=True, help="fresh JSON ledger; no overwrite")
    args = p.parse_args(argv)
    manifest_bytes, run_bytes = args.manifest.read_bytes(), args.run.read_bytes()
    manifest, run = json.loads(manifest_bytes), json.loads(run_bytes)
    records = {r["id"]: r for r in run.get("pairs", [])}
    rows = [audit_case(m, records.get(m["id"])) for m in manifest["pairs"] if m["input_status"] == "parsed"]
    counts = lambda key: dict(Counter(row[key] for row in rows))
    # The active run can advance while auditing. Hash the exact parsed snapshot,
    # rather than rereading a newer manifest after the per-case scan.
    input_receipt = lambda path, data: {"path": str(path), "status": "available", "size": len(data),
                                       "sha256": hashlib.sha256(data).hexdigest()}
    ledger = {"schema": "n2s.align-numerical-eligibility.v1",
              "created_utc": datetime.now(timezone.utc).isoformat(),
              "prepared_manifest": input_receipt(args.manifest, manifest_bytes),
              "run_manifest": input_receipt(args.run, run_bytes), "run_completed_at_snapshot": run.get("completed"),
              "scope": "eligibility snapshot; read only; no new generation, model substitution or simulation",
              "summary": {"admitted": len(rows), "numerical_status": counts("numerical_status"),
                          "scalar_completeness": counts("scalar_completeness"),
                          "artifacts": dict(Counter(r["artifact"]["status"] for r in rows)),
                          "new_numerical_runs": 0}, "pairs": rows}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(ledger, f, indent=2)
        f.write("\n")
    print(json.dumps(ledger["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
