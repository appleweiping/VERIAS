"""Verify saved review drawings through actual xschem and explicit ngspice benches.

Import ``verify_saved_drawing`` from a batch runner with its prepared Circuit and
the audited source DUT text. Source simulation text never comes from our SPICE
writer. Native simulation text always comes from xschem's actual saved bundle.
No model cards or missing source parameters are invented by this API.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@dataclass(frozen=True)
class Testbench:
    """An operator-supplied bench; ``{dut}`` is the selected subcircuit name.

    ``models`` must be explicit, including an explanatory comment for a bench
    requiring no semiconductor models. ``scope`` never denotes PDK signoff.
    """

    label: str
    body: str
    models: str
    analyses: tuple[str, ...] = ("op", "ac", "tran")
    scope: str = "explicit_models"

    def __post_init__(self):
        if self.scope not in ("explicit_models", "diagnostic_generic"):
            raise ValueError("scope must be explicit_models or diagnostic_generic; neither is signoff")
        if not self.label.strip() or not self.models.strip():
            raise ValueError("explicit bench label and model provenance are required")
        if not isinstance(self.analyses, (list, tuple)) or not self.analyses or any(
                a not in ("op", "ac", "tran") for a in self.analyses):
            raise ValueError("analyses must explicitly select op/ac/tran")
        lines = self.body.splitlines()
        instances = [line for line in lines if re.match(r"(?i)^\s*xdut\s", line)]
        if len(instances) != 1 or self.body.count("{dut}") != 1 or "{dut}" not in instances[0]:
            raise ValueError("bench requires exactly one Xdut line with one {dut} placeholder")
        if re.search(r"(?im)^\s*\.(?:end\b|control\b|subckt\b|model\b)", self.body):
            raise ValueError("bench body must contain stimulation, loading and Xdut only; supply models separately")


def _issue_dict(issue):
    return {key: getattr(issue, key, None) for key in ("code", "severity", "ref", "detail")}


def _write_report(out: Path, report: dict) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    return report


def _status(report, axis):
    item = report.get(axis) if isinstance(report, dict) else None
    return item.get("status") if isinstance(item, dict) else None


def _port_obligation_passed(report) -> bool:
    return _status(report, "ports") == "passed" or (
        _status(report, "ports") == "not_declared"
        and _status(report, "inferred_native_boundary") == "passed")


def required_structural_checks_passed(report) -> bool:
    """One required native profile shared by the CLI and campaign runner.

    Whole-deck absent declarations are N/A, never a passing source-port check.
    Their independently read saved-drawing boundary must instead pass. Unknown,
    failed, unavailable or unchecked obligations cannot satisfy this profile.
    Saved drawing/presentation acceptance remains the caller's separate gate.
    """
    return all(_status(report, key) == "passed" for key in (
        "native", "native_artifact", "structure", "name_bound", "pin_fidelity")) and _port_obligation_passed(report)


def _base_report(source, top: str, source_deck: str, out: Path, testbench: Testbench | None):
    out.mkdir(parents=True, exist_ok=True)
    (out / "source_dut.sp").write_text(source_deck, encoding="utf-8")
    if testbench:
        (out / "testbench.json").write_text(json.dumps(asdict(testbench), indent=2) + "\n", encoding="utf-8")
    return {
        "schema": "n2s.native-review.v1",
        "source": {"name": source.name, "top": top, "devices": len(source.devices),
                   "deck": str(out / "source_dut.sp"), "provenance": "caller_supplied_audited_DUT_text"},
        "drawing": {"status": "not_requested"},
        "native": {"status": "not_run", "supported": False, "blockers": []},
        "native_artifact": {"status": "not_checked"},
        "structure": {"status": "not_run"}, "name_bound": {"status": "not_run"},
        "legacy_graph": {"status": "not_run"}, "pin_fidelity": {"status": "not_run"},
        "ports": {"status": "not_run"}, "inferred_native_boundary": {"status": "not_checked"},
        "simulation": {"status": "not_simulatable", "supported": False,
                       "blockers": ["explicit_models_and_testbench_required"], "analyses": [],
                       "pdk_signoff": False},
        "claim": "Saved-drawing electrical consistency under the recorded bench; no PDK/Virtuoso signoff",
    }


def compare_pin_fidelity(source, actual) -> dict:
    """Compare named devices and ordered pin roles without a graph permutation.

    ``actual`` must be parsed from the actual native netlist with its own drawn
    name map. This function never adds pins, values or names from ``source``.
    Existing graph equivalence may permit MOS D/S and passive-terminal swaps;
    round-5 source-faithful drawing review requires those roles to stay fixed.
    """
    from collections import defaultdict
    from n2s import semantics as S
    from n2s.spice.numbers import CASE_SENSITIVE

    fold = (lambda value: str(value)) if source.dialect in CASE_SENSITIVE else lambda value: str(value).lower()
    expected, observed = defaultdict(list), defaultdict(list)
    for device in source.devices:
        expected[fold(device.name)].append(device)
    for device in actual.devices:
        observed[fold(device.name)].append(device)
    issues = []
    pin_errors = attr_errors = 0
    devices_compared = pins_compared = 0

    def issue(code, device, field, want, got, *, attribute=False):
        nonlocal pin_errors, attr_errors
        attr_errors += int(attribute)
        pin_errors += int(not attribute)
        issues.append({"code": code, "severity": "error", "ref": device, "field": field,
                       "expected": want, "actual": got,
                       "detail": f"{device}.{field}: expected {want!r}, actual {got!r}"})

    for name in sorted(set(expected) | set(observed)):
        left, right = expected[name], observed[name]
        if len(left) != 1 or len(right) != 1:
            issue("DeviceMultiplicityMismatch", name, "identity_count", len(left), len(right))
            attr_errors += 1
            continue
        want, got = left[0], right[0]
        devices_compared += 1
        # Roles are named, including every supported generic/subcircuit pin.
        # No injective net remapping or D/S permutation is allowed here.
        for role in sorted(set(want.pins) | set(got.pins)):
            a, b = want.pins.get(role), got.pins.get(role)
            pins_compared += 1
            if a is None or b is None or fold(a) != fold(b):
                issue("OrderedPinMismatch", want.name, f"pins.{role}", a, b)
        a_model = S.canon_model(want.model, want.kind, source.dialect)
        b_model = S.canon_model(got.model, got.kind, actual.dialect)
        for field, a, b in (
            ("kind", S.kind_label(want), S.kind_label(got)),
            ("model", fold(a_model.text) if a_model is not None else None,
             fold(b_model.text) if b_model is not None else None),
        ):
            if a != b:
                issue("AttributeMismatch", want.name, field,
                      str(a) if a is not None else None, str(b) if b is not None else None, attribute=True)
        # Keep explicit defaults (e.g. m=1) and unknown supported electrical
        # keys; do not restrict the comparison to the old W/L/M size subset.
        a_params = S.canon_params(want, c=source, keep_defaults=True)
        b_params = S.canon_params(got, c=actual, keep_defaults=True)
        for key in sorted(set(a_params) | set(b_params)):
            a, b = a_params.get(key), b_params.get(key)
            if a != b:
                issue("AttributeMismatch", want.name, f"params.{key}",
                      str(a) if a is not None else None, str(b) if b is not None else None, attribute=True)
        # Pin-attached areas/perimeters remain on their original named role,
        # rather than travelling with a D/S exchange as in graph equivalence.
        a_records, b_records = S.pin_records(want), S.pin_records(got)
        for role in sorted(set(a_records) | set(b_records)):
            a, b = a_records.get(role, frozenset()), b_records.get(role, frozenset())
            if a != b:
                issue("AttributeMismatch", want.name, f"pin_params.{role}",
                      S.record_label(a), S.record_label(b), attribute=True)
        a_refs = S.refs_canon(want, dialect=source.dialect)
        b_refs = S.refs_canon(got, dialect=source.dialect)
        if a_refs != b_refs:
            issue("AttributeMismatch", want.name, "refs", a_refs, b_refs, attribute=True)
    return {"status": "passed" if not issues else "failed",
            "pins_status": "passed" if not pin_errors else "failed",
            "attributes_status": "passed" if not attr_errors else "failed",
            "policy": "named device identities; every ordered pin role and complete canonical electrical attributes; no terminal permutation",
            "devices_compared": devices_compared, "pins_compared": pins_compared, "issues": issues}


def _drawn_interface(source, schematic, extracted):
    """Source order annotates actual terminals; it cannot recreate a deleted one."""
    from n2s.netlist import Interface, PortDecl
    from n2s.extract import _net_alias_keys
    _, canonical_net = _net_alias_keys(source.interface.aliases, source.dialect)

    fold = (lambda s: s) if source.dialect == "spectre" else str.lower
    required = list(source.interface.ports)
    by_name = {fold(p.name): p for p in required}
    terminals = {}
    for inst in schematic.insts.values():
        # An actually drawn, unnamed ground glyph denotes node 0 in the
        # existing reader/native writer; ordinary labels get no such default.
        name = inst.net or inst.label or ("0" if inst.role == "gnd" else None)
        if not name:
            continue
        name = canonical_net(name)
        if inst.role == "port" or (inst.role in ("gnd", "vdd", "vneg") and fold(name) in by_name):
            terminals.setdefault(fold(name), (name, (inst.attrs or {}).get("n2s_dir")))
    names = [fold(p.name) for p in required if fold(p.name) in terminals]
    names += sorted(set(terminals) - set(names))
    ports = [PortDecl(terminals[name][0], i, terminals[name][1],
                      by_name[name].role if name in by_name else "signal", "declared")
             for i, name in enumerate(names)]
    extracted.interface = Interface(ports=ports, dialect=source.dialect, source="declared")
    extracted.ports = [p.name for p in ports]


def _inferred_boundary_contract(source, actual_ports, drawing):
    """Read this call's actual drawing boundary, never infer it from source pins."""
    if drawing is None:
        return {"status": "not_checked", "expected": None, "actual": actual_ports,
                "blockers": ["actual_saved_drawing_boundary_required"]}
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    from n2s.spice.numbers import CASE_SENSITIVE

    try:
        path = Path(drawing)
        sch = read_drawio(path.read_text(encoding="utf-8"), source.name)
        extracted, _ = extract(sch, source.name, naming="r3", ir="canon",
                               net_aliases=source.interface.aliases, net_alias_dialect=source.dialect)
        _drawn_interface(source, sch, extracted)
        expected = [port.name for port in extracted.interface.ports]
        fold = (lambda s: s) if source.dialect in CASE_SENSITIVE else str.lower
        source_nets = {fold(net) for net in source.nets()}
        unknown = sorted({net for net in expected + actual_ports if fold(net) not in source_nets})
        same = list(map(fold, expected)) == list(map(fold, actual_ports))
        return {"status": "passed" if same and not unknown else "failed",
                "expected": expected, "actual": actual_ports, "unknown_source_nets": unknown,
                "drawing": str(path), "provenance": "actual_saved_drawio_read_in_this_call",
                "policy": "actual typed-terminal export boundary and order; every terminal names a source-existing net"}
    except Exception as exc:
        return {"status": "failed", "expected": None, "actual": actual_ports,
                "blockers": [f"{type(exc).__name__}: {exc}"], "drawing": str(drawing)}


def _bench_deck(deck: str, top: str, bench: Testbench) -> str:
    # The prepared input must already select the DUT rather than a source testbench.
    if not re.search(r"(?im)^\s*\.subckt\s+" + re.escape(top) + r"(?:\s|$)", deck):
        raise ValueError(f"selected DUT {top!r} is not a source .subckt; prepare an explicit DUT scope first")
    body = re.sub(r"(?im)^\s*\.end\s*$", "", deck)
    # A title is mandatory for ngspice; adding a comment leaves every DUT card intact.
    return "* audited DUT and explicitly supplied common bench\n" + body + "\n" + \
        bench.body.replace("{dut}", top) + "\n.end\n"


def _simulation_subcircuit(text: str) -> tuple[str, str]:
    """Activate xschem's own commented top boundary for the common Xdut bench.

    Simulation-mode xschem emits **.subckt/**.ends for a standalone top.
    Only these two actual boundary markers change; all device cards stay intact.
    """
    starts = re.findall(r"(?im)^\s*\*\*\.subckt\b[^\n]*", text)
    ends = re.findall(r"(?im)^\s*\*\*\.ends\b[^\n]*", text)

    def matching_names(start, end):
        a, b = start.split(), end.split()
        return len(a) >= 2 and (len(b) == 1 or b[1].lower() == a[1].lower())

    if not starts and not ends:
        real_starts = re.findall(r"(?im)^\s*\.subckt\b[^\n]*", text)
        real_ends = re.findall(r"(?im)^\s*\.ends\b[^\n]*", text)
        if len(real_starts) != 1 or len(real_ends) != 1 or text.index(real_starts[0]) >= text.index(real_ends[0]):
            raise ValueError("simulation bundle requires one ordered actual top boundary")
        if not matching_names(real_starts[0], real_ends[0]):
            raise ValueError("actual simulation top boundary names differ")
        return text, "none"
    if len(starts) != 1 or len(ends) != 1 or re.search(r"(?im)^\s*\.subckt\b", text):
        raise ValueError("simulation bundle requires one unambiguous actual top boundary")
    if text.index(starts[0]) >= text.index(ends[0]):
        raise ValueError("actual simulation top boundary is out of order")
    if not matching_names(starts[0], ends[0]):
        raise ValueError("actual simulation top boundary names differ")
    return re.sub(r"(?im)^(\s*)\*\*(\.(?:subckt|ends)\b)", r"\1\2", text), \
        "activate_actual_xschem_commented_top_boundary_only"


def _audit_native_artifact(native_input, actual, *, lvs=True):
    """Check the saved physical instances against this actual native capture."""
    from n2s.eda import names as N
    from n2s.eda.native_artifact_guard import audit_native_cell
    from n2s.semantics import raw_refs

    path = Path(native_input)
    paths = sorted(path.glob("*.sch")) if path.is_dir() else [path]
    if len(paths) != 1 or not paths[0].is_file():
        raise ValueError("flat native physical audit requires exactly one actual saved .sch")
    saved = paths[0]
    # These are observed devices, inverse-restored only with the actual saved
    # bundle's own NameMap. No expected/source inventory enters this audit.
    nm = N.NameMap.from_dict(actual.meta.get("native_name_map") or {"fmt": "xschem"})
    emitted = [nm.inst.get(d.name, N.emit_name(d, "xschem")) for d in actual.devices]
    definitions = {n.lower() for n in actual.subckts}
    devices = [{"name": name, "letter": d.letter or name[:1], "nodes": list(d.pins.values()),
                "kind": d.kind, "model": str(getattr(d.model, "text", d.model)),
                "coupling_refs": [nm.inst.get(ref, ref) for ref in raw_refs(d).get("l", [])],
                "coefficient": (d.refs or {}).get("k"),
                "interface_authority": ("registered" if d.kind_source == "registry" else
                                        "defined" if str(getattr(d.model, "text", d.model)).lower() in definitions else None)}
               for name, d in zip(emitted, actual.devices)]
    report = audit_native_cell(saved.read_text(encoding="utf-8"), emitted, actual_devices=devices,
                               schematic_dir=saved.parent, lvs=lvs)
    return dict(report, schematic=str(saved),
                schematic_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(),
                actual_native_sha256=hashlib.sha256(actual.meta["xschem_netlist"].encode()).hexdigest())


def verify_native_bundle(source, native_path: str | Path, *, source_deck: str, top: str,
                         out_dir: str | Path, testbench: Testbench | None = None,
                         xschem_exe: str | None = None, ngspice_exe: str | None = None,
                         boundary_drawing: str | Path | None = None, registry=None,
                         source_context: dict | None = None) -> dict:
    """Check an existing native bundle, including edits to its actual saved files.

    This is also the native/mutation half used by ``verify_saved_drawing``.
    Every status remains separate; unsupported simulation is never a pass.
    """
    from n2s.eda import xschem as X
    from n2s.graph import verify
    from n2s import simcheck
    from r4_native_lvs import name_bound

    out = Path(out_dir)
    report = _base_report(source, top, source_deck, out, testbench)
    source_meta = getattr(source, "meta", None) or {}
    authorized_context = source_meta.get("source_parse_context")
    if source_context is not None and authorized_context is not None and source_context != authorized_context:
        raise ValueError("explicit source_context differs from the source-authorized parser context")
    context = dict(source_context if source_context is not None else authorized_context or {})
    if not isinstance(context.get("ground_aliases", True), bool):
        raise ValueError("source_context.ground_aliases must be an explicit boolean")
    report["source"]["parser_context"] = context or {"ground_aliases": True}
    report["source"]["parser_context_sha256"] = hashlib.sha256(json.dumps(
        report["source"]["parser_context"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    for key in ("source_parse_policy", "source_parse_policy_sha256"):
        if key in source_meta:
            report["source"][key] = source_meta[key]
    try:
        bundle_path = Path(native_path)
        # Directory input preserves the actual sibling .sym and xschemrc files.
        native_input = bundle_path.parent if bundle_path.is_file() and bundle_path.suffix == ".sch" else bundle_path
        # The source parser has already made the authorized alias decision.
        # The exported drawing uses canonical node names; do not apply the
        # SPICE input convenience alias a second time to actual native text.
        options = {"ground_aliases": False}
        if registry is not None:
            options["registry"] = registry
        actual = X.renetlist(native_input, exe=xschem_exe, lvs=True, **options)
        native_text = actual.meta["xschem_netlist"]
        (out / "xschem_actual.sp").write_text(native_text, encoding="utf-8")
        report["native"] = {"status": "passed", "supported": True, "blockers": [],
                            "bundle": str(native_path), "netlist": str(out / "xschem_actual.sp"),
                            "provenance": "actual_xschem_netlister_from_saved_native_files",
                            "parser_context": actual.meta.get("parser_context"),
                            "name_map": actual.meta.get("native_name_map")}
    except Exception as exc:
        report["native"] = {"status": "unavailable" if isinstance(exc, FileNotFoundError) else "failed",
                            "supported": False, "blockers": [f"{type(exc).__name__}: {exc}"]}
        if testbench:
            report["simulation"].update(status="blocked", blockers=["native_netlist_unavailable"])
        return _write_report(out, report)

    try:
        report["native_artifact"] = _audit_native_artifact(native_input, actual)
    except Exception as exc:
        report["native_artifact"] = {"status": "failed", "issues": [f"{type(exc).__name__}: {exc}"]}

    verdict = verify(source, actual)
    report["legacy_graph"] = {"status": "passed" if verdict.verified else "failed",
                              "exact_attr": verdict.exact_attr,
                              "issues": [_issue_dict(issue) for issue in verdict.issues],
                              "policy": "existing graph electrical equivalence, including permitted terminal symmetries"}
    fidelity = compare_pin_fidelity(source, actual)
    report["pin_fidelity"] = fidelity
    strict_ok = bool(verdict.verified and fidelity["status"] == "passed"
                     and report["native_artifact"]["status"] == "passed")
    report["structure"] = {"status": "passed" if strict_ok else "failed",
                            "exact_attr": bool(verdict.exact_attr and fidelity["attributes_status"] == "passed"),
                            "policy": "legacy_graph AND named ordered pin/complete attribute fidelity",
                            "issues": report["legacy_graph"]["issues"] + fidelity["issues"] +
                                      report["native_artifact"].get("issues", [])}
    try:
        nb = name_bound(source, native_text, actual_interface=actual.interface)
        report["name_bound"] = dict(nb, status="passed" if nb["ok"] else "failed")
    except Exception as exc:
        report["name_bound"] = {"status": "failed", "issues": [f"{type(exc).__name__}: {exc}"]}
    expected = [p.name for p in source.interface.ports] or list(source.ports)
    got = [p.name for p in actual.interface.ports]
    fold = (lambda s: s) if source.dialect == "spectre" else str.lower
    undeclared = source.interface.source == "inferred" and not source.interface.ports and not source.ports
    if undeclared:
        report["ports"] = {"status": "not_declared", "expected": None, "actual": got,
                           "policy": "source whole deck has no declared formal interface; N/A, not a pass"}
        report["inferred_native_boundary"] = _inferred_boundary_contract(source, got, boundary_drawing)
    else:
        report["ports"] = {"status": "passed" if list(map(fold, expected)) == list(map(fold, got)) else "failed",
                           "expected": expected, "actual": got,
                           "policy": "actual native header, ordered; no sidecar port substitution"}
        report["inferred_native_boundary"] = {"status": "not_applicable", "policy": "strict source interface applies"}
    if not testbench:
        return _write_report(out, report)
    simulation = report["simulation"]
    simulation.update(scope=testbench.scope, label=testbench.label, analyses=list(testbench.analyses),
                      supported=True, blockers=[])
    if report["native_artifact"]["status"] != "passed":
        simulation.update(status="blocked", blockers=["actual_native_physical_artifact_failed"])
        return _write_report(out, report)
    if not _port_obligation_passed(report):
        simulation.update(status="blocked", blockers=["actual_native_interface_differs"])
        return _write_report(out, report)
    try:
        # LVS and simulation formats differ for real PDK wrappers. Obtain both
        # from these same saved native files; neither is source reconstruction.
        sim_actual = X.renetlist(native_input, exe=xschem_exe, lvs=False, **options)
        sim_text = sim_actual.meta["xschem_netlist"]
        sim_path = out / "xschem_simulation_actual.sp"
        sim_path.write_text(sim_text, encoding="utf-8")
        try:
            sim_artifact = _audit_native_artifact(native_input, sim_actual, lvs=False)
        except Exception as exc:
            simulation["native"] = {"status": "failed", "mode": "simulation", "netlist": str(sim_path),
                                    "provenance": "actual_xschem_netlister_from_same_saved_native_files",
                                    "artifact": {"status": "failed", "issues": [f"{type(exc).__name__}: {exc}"]}}
            raise
        raw_sim_text = sim_text
        sim_text, boundary_adapter = _simulation_subcircuit(sim_text)
        (out / "xschem_simulation_dut.sp").write_text(sim_text, encoding="utf-8")
        sim_fidelity = compare_pin_fidelity(source, sim_actual)
        sim_graph = verify(source, sim_actual)
        sim_names = name_bound(source, sim_text, actual_interface=sim_actual.interface)
        sim_ports = [p.name for p in sim_actual.interface.ports]
        sim_boundary = (sim_ports == got)
        sim_ok = bool(sim_graph.verified and sim_fidelity["status"] == "passed"
                      and sim_names["ok"] and sim_boundary)
        simulation["native"] = {"status": "passed" if sim_ok else "failed",
                                "artifact": sim_artifact,
                                "mode": "simulation", "netlist": str(sim_path),
                                "provenance": "actual_xschem_netlister_from_same_saved_native_files",
                                "boundary_adapter": boundary_adapter,
                                "boundary_adapter_trace": [
                                    {"line": i + 1, "before": a, "after": b}
                                    for i, (a, b) in enumerate(zip(raw_sim_text.splitlines(), sim_text.splitlines()))
                                    if a != b],
                                "raw_sha256": hashlib.sha256(raw_sim_text.encode()).hexdigest(),
                                "dut_sha256": hashlib.sha256(sim_text.encode()).hexdigest(),
                                "pin_fidelity": sim_fidelity, "name_bound": sim_names,
                                "boundary_matches_lvs": sim_boundary}
        native_tops = re.findall(r"(?im)^\s*\.subckt\s+(\S+)", sim_text)
        if len(native_tops) != 1:
            raise ValueError("flat review bundle must emit exactly one native top .subckt")
        src_sim = _bench_deck(source_deck, top, testbench)
        out_sim = _bench_deck(sim_text, native_tops[0], testbench)
    except Exception as exc:
        simulation.update(status="not_simulatable", supported=False, blockers=[str(exc)])
        return _write_report(out, report)
    try:
        (out / "source_bench.sp").write_text(src_sim, encoding="utf-8")
        (out / "native_bench.sp").write_text(out_sim, encoding="utf-8")
        # Both decks instantiate the DUT under the same explicit Xdut scope.
        rename = {"xdut." + k.lower(): "xdut." + v.lower()
                  for k, v in sim_actual.meta.get("net_rename", {}).items()}
        kwargs = dict(models=testbench.models, exe=ngspice_exe,
                      analyses=tuple(testbench.analyses), rename=rename, dialect="spice",
                      evidence_dir=out / "ngspice")
        if context.get("ground_aliases") is False:
            kwargs["ground_aliases"] = False
        agreement = simcheck.sim_agree(src_sim, out_sim, **kwargs)
        agreement["comparison_scope"] = "all_actual_raw_vectors_after_recorded_net_rename"
        agreement["net_rename"] = rename
        simulation.update(status="passed" if agreement["agree"] and sim_ok else "failed", comparison=agreement,
                          source_deck=str(out / "source_bench.sp"), native_deck=str(out / "native_bench.sp"))
        if not sim_ok:
            simulation["blockers"].append("simulation_native_fidelity_failed")
        if agreement.get("surrogates"):
            simulation.update(status="failed", blockers=["unrequested_surrogate_models"])
    except Exception as exc:
        simulation.update(status="failed", blockers=[f"{type(exc).__name__}: {exc}"])
    return _write_report(out, report)


def verify_saved_drawing(source, drawing: str | Path, *, source_deck: str, top: str,
                         out_dir: str | Path, testbench: Testbench | None = None,
                         xschem_exe: str | None = None, ngspice_exe: str | None = None, registry=None,
                         source_context: dict | None = None) -> dict:
    """Reusable batch API for a prepared source Circuit and an actual saved draw.io.

    Drawn attributes and geometry form the native export; source device values are
    never copied into it. A missing bench blocks numerical claims, not readback.
    """
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    from n2s.eda.xschem import write_bundle
    from n2s.reverify import reverify

    out = Path(out_dir)
    try:
        path = Path(drawing)
        text = path.read_text(encoding="utf-8")
        saved = reverify(text, source=source)
        sch = read_drawio(text, source.name)
        extracted, stats = extract(sch, source.name, naming="r3", ir="canon",
                                   net_aliases=source.interface.aliases, net_alias_dialect=source.dialect)
        _drawn_interface(source, sch, extracted)
        # Source port order is applied ONLY to terminals that are actually drawn.
        native = write_bundle(sch, extracted, out / "bundle")
    except Exception as exc:
        report = _base_report(source, top, source_deck, out, testbench)
        report["drawing"] = {"status": "failed", "path": str(drawing),
                             "issues": [f"{type(exc).__name__}: {exc}"]}
        return _write_report(out, report)
    report = verify_native_bundle(source, native.parent, source_deck=source_deck, top=top,
                                  out_dir=out, testbench=testbench,
                                  xschem_exe=xschem_exe, ngspice_exe=ngspice_exe,
                                  boundary_drawing=path, registry=registry, source_context=source_context)
    report["drawing"] = {"status": "passed" if saved.verified else "failed", "path": str(path),
                         "issues": [_issue_dict(issue) for issue in saved.issues], "extraction_stats": stats,
                         "port_annotation": "source order only for actual typed port/supply terminals"}
    return _write_report(out, report)


DIVIDER_SOURCE = """* Explicit diagnostic RC divider fixture; not an ALIGN dataset item
.subckt divider vin vout vss
R1 vin vout 1k
R2 vout vss 2k
C1 vout vss 1p
.ends divider
.end
"""
FIVE_TRANSISTOR_SOURCE = """* Explicit long-channel diagnostic fixture, not a FinFET/PDK translation
.subckt five_transistor_fixture vbias vss vdd von vin vip
MN1 tail vbias vss vss nch W=2u L=1u
MN2 von vin tail vss nch W=4u L=1u
MN3 vop vip tail vss nch W=4u L=1u
MP4 von vop vdd vdd pch W=8u L=1u
MP5 vop vop vdd vdd pch W=8u L=1u
.ends five_transistor_fixture
.end
"""


def diagnostic_fixture(name: str):
    """Return a fully declared synthetic bench, never a fabricated dataset result."""
    if name == "divider":
        return DIVIDER_SOURCE, "divider", Testbench(
            label="Diagnostic RC divider, explicit component values and 1.8V excitation",
            body="Vdrive vin 0 DC 1.8 AC 1 PULSE(1.8 0 10n 1n 1n 30n 60n)\nXdut vin vout 0 {dut}",
            models="* Explicit RC-only fixture; no semiconductor models required", scope="diagnostic_generic")
    if name == "five_transistor":
        return FIVE_TRANSISTOR_SOURCE, "five_transistor_fixture", Testbench(
            label="Diagnostic long-channel five-transistor OTA; selected sizes/models/biases, no PDK",
            body="Vdd vdd 0 1.8\nVbias vbias 0 0.7\nVinn vin 0 DC 0.9 AC 0.5\n"
                 "Vinp vip 0 DC 0.9 AC 0.5 180\nCload von 0 1p\n"
                 "Xdut vbias 0 vdd von vin vip {dut}",
            models=".model nch nmos level=1 VTO=0.4 KP=100u LAMBDA=0.02\n"
                   ".model pch pmos level=1 VTO=-0.4 KP=50u LAMBDA=0.02",
            analyses=("op", "ac"), scope="diagnostic_generic")
    raise ValueError(f"unknown diagnostic fixture {name!r}")


def main(argv=None):
    from n2s.netlist import parse_top

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="audited normalized source DUT, never our SPICE output")
    parser.add_argument("--top", help="required for source subcircuits; omit for a whole deck without subcircuits")
    parser.add_argument("--drawing", type=Path)
    parser.add_argument("--testbench", type=Path, help="JSON Testbench fields with explicit model provenance")
    parser.add_argument("--source-context", type=Path,
                        help="JSON parser context authorized by the source audit (dialect, ground_aliases)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--diagnostic-fixture", choices=("divider", "five_transistor"))
    parser.add_argument("--structure-only", action="store_true", help="explicitly request no numerical acceptance")
    args = parser.parse_args(argv)
    source_context = json.loads(args.source_context.read_text()) if args.source_context else None
    if args.diagnostic_fixture:
        if args.source or args.drawing or args.testbench or args.top:
            parser.error("a diagnostic fixture has its own source, drawing generation and bench")
        from n2s.config import profile
        from n2s.pipeline import generate
        from n2s.drawio import to_drawio

        deck, top, testbench = diagnostic_fixture(args.diagnostic_fixture)
        source = parse_top(deck, top, top=top, profile="r3", title=False)
        sch, _, _ = generate(source, cfg=profile("r3"), time_limit=1, seed=0)
        args.out.mkdir(parents=True, exist_ok=True)
        drawing = args.out / "diagnostic.drawio"
        drawing.write_text(to_drawio(sch), encoding="utf-8")
    else:
        if not (args.source and args.drawing):
            parser.error("--source and --drawing are required outside diagnostic fixtures")
        deck, drawing = args.source.read_text(encoding="utf-8"), args.drawing
        if not args.top and re.search(r"(?im)^\s*\.subckt\b", deck):
            parser.error("--top must explicitly select the source DUT when subcircuits are present")
        source = parse_top(deck, args.top or args.source.stem, top=args.top, profile="r3", title=False,
                           **(source_context or {}))
        top = args.top or source.name
        testbench = Testbench(**json.loads(args.testbench.read_text())) if args.testbench else None
    if args.structure_only:
        testbench = None
    report = verify_saved_drawing(source, drawing, source_deck=deck, top=top,
                                  out_dir=args.out, testbench=testbench, source_context=source_context)
    print(json.dumps(report, indent=2, default=str))
    structural = report["drawing"]["status"] == "passed" and required_structural_checks_passed(report)
    if not structural:
        return 1
    if args.structure_only:
        return 0
    return 0 if report["simulation"]["status"] == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
