"""Fresh actual-artifact gate for the finite explicitly adopted structural supplements."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(path))


def _physical_bulk(source, drawing, master, *, expected_instances=None):
    from n2s.extract import extract, extract_drawn, _near, _on_segment, _net_alias_keys
    from n2s.schematic import NAME_ROLES
    from n2s.spice.numbers import CASE_SENSITIVE

    fold = str if source.dialect in CASE_SENSITIVE else str.lower
    aliases = getattr(source.interface, "aliases", None)
    net_key = _net_alias_keys(aliases, source.dialect)[0] if aliases else fold
    kwargs = {"net_aliases": aliases, "net_alias_dialect": source.dialect if aliases else None}
    drawn = extract_drawn(drawing, **kwargs)
    actual, _ = extract(drawing, naming="r3", ir="canon", **kwargs)
    if expected_instances is None:
        expected_instances = ("M0", "M1")  # Existing comparator contract.
        wanted = [d for d in source.devices if str(d.model).lower() == master]
    else:
        # Gate-driver additionally requires every explicitly four-terminal MOS.
        wanted = [d for d in source.devices if d.kind in ("nmos", "pmos")]
    expected = [fold(name) for name in expected_instances]
    rows, issues = [], []
    for device in wanted:
        visible = [d for d in drawn.devices if d.name is not None and fold(d.name) == fold(device.name)]
        observed = [d for d in actual.devices if fold(d.name) == fold(device.name)]
        row = {"source_instance": device.name, "source_master": str(device.model),
               "source_body_net": device.pins["b"]}
        rows.append(row)
        if len(visible) != 1 or len(observed) != 1:
            issues.append({"code": "SupplementDeviceIdentity", "device": device.name})
            continue
        instance = drawing.insts[visible[0].cell]
        got = observed[0]
        row.update(cell=instance.id, symbol=instance.sym.name, actual_master=str(got.model),
                   actual_body_net=got.pins.get("b"), physical_bulk_role="b" in instance.sym.pins,
                   literal_role_mapping=instance.pin_map.get("b", "b") == "b")
        if ((device.model is not None and str(got.model).lower() != str(device.model).lower()) or
                got.kind != device.kind):
            issues.append({"code": "SupplementLiteralMaster", "device": device.name})
        if "b" not in instance.sym.pins or instance.pin_map.get("b", "b") != "b":
            issues.append({"code": "SupplementPhysicalBulkMissing", "device": device.name,
                           "detail": "An implied/hidden bulk is not an actual four-terminal symbol endpoint."})
            continue
        point = instance.pin_xy("b")
        wires = [i for i, wire in enumerate(drawing.wires)
                 if any(not _near(a, b) and _on_segment(point, a, b)
                        for a, b in zip(wire.pts, wire.pts[1:]))]
        contacts = [other.id for other in drawing.insts.values()
                    if other.id != instance.id and other.role in NAME_ROLES and "t" in other.sym.pins
                    and _near(point, other.pin_xy("t"))]
        row.update(wire_contacts=wires, named_terminal_contacts=contacts)
        if not wires and not contacts:
            issues.append({"code": "SupplementBulkUnattached", "device": device.name})
        if got.pins.get("b") is None or net_key(got.pins["b"]) != net_key(device.pins["b"]):
            issues.append({"code": "SupplementBulkNetMismatch", "device": device.name,
                           "expected": device.pins["b"], "actual": got.pins.get("b")})
    if (len(expected) != len(set(expected)) or len(wanted) != len(expected) or
            {fold(d.name) for d in wanted} != set(expected)):
        issues.append({"code": "SupplementSourceIdentity",
                       "detail": "Actual source MOS set must equal the finite approved instance set.",
                       "expected": list(expected_instances), "actual": [d.name for d in wanted]})
    return {"status": "passed" if not issues else "failed", "instances": rows, "issues": issues,
            "policy": "Actual symbol B role, literal identity/model and geometry contact; hidden bulk text is not a terminal."}


def verify_supplemental_artifact(metadata, drawing_path, *, out_dir, native_report=None):
    """Reread the actual file and run both explicit-B and existing native gates.

    Fresh native checking avoids applying an earlier unbound report to changed
    files. If a native report is supplied, reread its actual saved native bundle
    rather than overwriting it from drawio. Review coordinates never enter here.
    """
    from n2s.align_inputs import (
        load_prepared, registry_for, supplemental_profile,
        source_parse_policy, source_parse_policy_sha256,
    )
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    from n2s.reverify import reverify
    from n2s.eda.source_invocation import compare_source_invocations
    from n2s.eda.xschem import parse_xschem_netlist, read_sidecar
    from verify_align_ngspice import (
        compare_pin_fidelity, required_structural_checks_passed, verify_native_bundle, verify_saved_drawing,
    )

    out, drawing_path = Path(out_dir), Path(drawing_path)
    out.mkdir(parents=True, exist_ok=True)
    profile = metadata.get("preparation_profile")
    result = {"profile": profile, "status": "failed",
              "strict_source_status": metadata.get("strict_source_input_status"),
              "drawing": str(drawing_path.resolve()), "context": {"status": "not_run"},
              "explicit_bulk": {"status": "not_run"}, "drawing_pin_fidelity": {"status": "not_run"},
              "drawing_source_invocations": {"status": "not_run"},
              "native_source_invocations": {"status": "not_run"},
              "native_required_profile": False,
              "simulation": {"status": "not_simulatable", "blockers": ["original_model_unavailable"]},
              "meaning": "Supplemental structure only; strict source remains blocked; no original-model simulation or full official-image pin proof."}
    try:
        _, descriptor_sha256 = supplemental_profile(profile)
        registry = registry_for(metadata)
        source = load_prepared(metadata)
        descriptor = json.loads(Path(metadata["registry_context"]["descriptor_path"]).read_text())
        result["context"] = {"status": "passed", "authority": descriptor["authority"],
                             "master": descriptor["primitive"]["master"]}
        raw = drawing_path.read_bytes()
        result["drawing_sha256"] = hashlib.sha256(raw).hexdigest()
        binding = {"drawing_sha256": result["drawing_sha256"],
                   "normalized_source_sha256": hashlib.sha256(Path(metadata["normalized_path"]).read_bytes()).hexdigest(),
                   "raw_source_sha256": metadata["source_sha256"],
                   "descriptor_sha256": descriptor_sha256,
                   "source_parse_policy_version": source_parse_policy(metadata)["policy_version"],
                   "source_parse_policy_sha256": source_parse_policy_sha256(metadata)}
        result["artifact_binding"] = binding
        drawing = read_drawio(raw.decode("utf-8-sig"), source.name, scene=True)
        result["explicit_bulk"] = _physical_bulk(
            source, drawing, descriptor["primitive"]["master"],
            expected_instances=descriptor.get("physical_bulk_instances"))
        aliases = getattr(source.interface, "aliases", None)
        extracted, _ = extract(drawing, source.name, naming="r3", ir="canon", net_aliases=aliases,
                               net_alias_dialect=source.dialect if aliases else None)
        result["drawing_pin_fidelity"] = compare_pin_fidelity(source, extracted)
        result["drawing_source_invocations"] = compare_source_invocations(source, extracted)
        options = {"source_deck": Path(metadata["normalized_path"]).read_text(encoding="utf-8"),
                   "top": source.name, "out_dir": out / "native", "registry": registry}
        if native_report is None:
            native = verify_saved_drawing(source, drawing_path, **options)
        else:
            if native_report.get("supplemental_artifact_binding") != binding:
                raise ValueError("native report reuse requires a fresh helper receipt bound to these exact drawing/source/schema hashes and interpretation policy")
            bundle = native_report["native"]["bundle"]
            native = verify_native_bundle(source, bundle, boundary_drawing=drawing_path, **options)
            saved = reverify(str(drawing_path), source=source)
            native["drawing"] = {"status": "passed" if saved.verified else "failed",
                                 "path": str(drawing_path.resolve()),
                                 "issues": [str(issue) for issue in saved.issues]}
        result["native_report"] = native
        if native["native"]["status"] == "passed":
            # Re-read this actual invocation and its actual saved bijection only.
            directory = Path(native["native"]["bundle"])
            files = [directory] if directory.is_file() else list(directory.glob("*.sch"))
            if len(files) != 1:
                raise ValueError("flat supplemental native cell is missing or ambiguous")
            actual_side = read_sidecar(files[0].read_text())
            actual_native = parse_xschem_netlist(
                Path(native["native"]["netlist"]).read_text(), actual_side,
                registry=registry, ground_aliases=False)
            result["native_source_invocations"] = compare_source_invocations(source, actual_native)
        result["native_required_profile"] = required_structural_checks_passed(native)
        result["saved_drawing_passed"] = native["drawing"]["status"] == "passed"
        unchanged = drawing_path.read_bytes() == raw
        result["actual_file_unchanged_during_check"] = unchanged
        if (unchanged and result["native_required_profile"] and result["saved_drawing_passed"] and
                result["explicit_bulk"]["status"] == result["drawing_pin_fidelity"]["status"] == "passed" and
                result["drawing_source_invocations"]["status"] == result["native_source_invocations"]["status"] == "passed"):
            result["status"] = "passed"
            native["supplemental_artifact_binding"] = binding
        (out / "native/report.json").write_text(json.dumps(native, indent=2, default=str) + "\n")
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    (out / "supplemental_report.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, required=True, help="supplemental preparation manifest")
    parser.add_argument("--id", required=True)
    parser.add_argument("--drawing", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.metadata.read_text())
    metadata = next(row for row in manifest["pairs"] if row["id"] == args.id)
    result = verify_supplemental_artifact(metadata, args.drawing, out_dir=args.out)
    print(json.dumps({"id": args.id, "status": result["status"],
                      "explicit_bulk": result["explicit_bulk"]["status"],
                      "native_required_profile": result["native_required_profile"]}))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
