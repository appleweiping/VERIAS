"""Actual navigable xschem hierarchy from a verified explicit-page bundle.

Instance-specific cells materialize each effective parameter environment. Child
symbols are real xschem ``subcircuit`` symbols: its netlister descends into the
saved child schematics rather than inserting source subcircuit text.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import re

from . import xschem as X


class _HierarchyWriter(X._Writer):
    def __init__(self, sch, c, children, all_pages, pdk=None):
        super().__init__(sch, c, False, pdk)
        self.children = children
        self.all_pages = all_pages

    def _generated_device(self, inst, dev, kind, abs_pins, name, keyed, tail, oriented):
        if dev.name not in self.children:
            return super()._generated_device(inst, dev, kind, abs_pins, name, keyed, tail, oriented)
        child = self.children[dev.name]
        expected = list(self.all_pages[child].circuit.ports)
        if list(dev.pins) != expected or set(abs_pins) != set(expected):
            raise ValueError(f"{dev.name}: child symbol interface does not match {child}")
        sym = inst.sym
        cx, cy = X._sym_center(sym)
        relative = {inst.pin_map.get(r, r): (px - cx, py - cy) for r, (px, py) in sym.pins.items()}
        transform = X.solve_transform(relative, abs_pins)
        if transform is None:
            raise ValueError(f"{dev.name}: child symbol geometry cannot preserve pins")
        child_names = X.N.build_map(self.all_pages[child].circuit, "xschem")
        text = X._gen_symbol_text("subcircuit", "@name @pinlist @symname", "X1",
                                  [(child_names.net[r], relative[r]) for r in expected],
                                  X._shift_prims(sym.prims, -cx, -cy), (sym.w, sym.h), ("@name", "@symname"))
        filename = child + ".sym"
        if filename in self.gen and self.gen[filename] != text:
            raise ValueError(f"Conflicting geometry for child {child}")
        self.stats["generated"] += 1
        self.stats["generated_list"].append(dev.name)
        # Parameters and multiplicity already reside in the child's effective
        # leaf values. Re-emitting parent overrides would apply them twice.
        rot, flip, x, y = transform
        self.place(filename, rot, flip, x, y, {"name": name}, symtext=text)


def write_hierarchy_bundle(bundle, out_dir, *, pdk=None, saved_document=None, fidelity_checker=None):
    """Write actual .sch/.sym cells; return top.sch and a source/page manifest."""
    from ..hierarchy_render import verify_hierarchy_drawio

    text = Path(saved_document).read_text(encoding="utf-8") if saved_document is not None else bundle.to_drawio()
    certificate = verify_hierarchy_drawio(bundle.design, text, fidelity_checker=fidelity_checker)
    if not certificate["verified"]:
        raise ValueError("Native hierarchy requires a verified actual page bundle")
    pages = bundle.pages
    if saved_document is not None:
        if fidelity_checker is None:
            raise ValueError("saved-page native export requires explicit strict fidelity checker")
        from dataclasses import replace
        from ..hierarchy_render import extract_saved_hierarchy_pages
        actual = extract_saved_hierarchy_pages(bundle.design, text)
        pages = {key: replace(page, circuit=actual[page.instance_path][0], schematic=actual[page.instance_path][1])
                 for key, page in bundle.pages.items()}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest, generated = [], {}
    for key, page in pages.items():
        circuit = deepcopy(page.circuit)
        circuit.name = key
        if key != bundle.root_key:
            # Every page inherits the same deck-level context. Emit that shared
            # context once at the root, not one duplicate .model per instance.
            # Leaf instance parameters have already been specialized by view().
            circuit.models, circuit.params, circuit.options, circuit.sim_context = {}, {}, {}, {}
            circuit.directives, circuit.globals = [], {"0"}
        writer = _HierarchyWriter(page.schematic, circuit, page.child_pages, pages, pdk)
        writer.run(key)
        # One actual label per net preserves local names for independent native
        # simulation. It labels an existing pin; it never adds source incidences.
        for index, net in enumerate(sorted(circuit.nets())):
            point = writer._pin_of_net(net)
            if point is not None:
                writer.label(net, *point, prefix=f"local{index}_")
        (out / f"{key}.sch").write_text(writer._text(key), encoding="utf-8")
        (out / f"{key}.n2s.json").write_text(json.dumps(writer.sidecar(key), indent=2), encoding="utf-8")
        for filename, text in writer.gen.items():
            if filename in generated and generated[filename] != text:
                raise ValueError(f"Conflicting generated symbol {filename}")
            generated[filename] = text
        manifest.append({"key": key, "path": list(page.instance_path), "source_cell": page.cell_name,
                         "ports": list(circuit.ports), "children": page.child_pages,
                         "native_stats": writer.stats})
    for filename, text in generated.items():
        (out / filename).write_text(text, encoding="utf-8")
    (out / "xschemrc").write_text(X._rc_text(pdk), encoding="utf-8")
    report = {"root": bundle.root_key, "cells": manifest,
              "circuit_authority": "actual_saved_page_extraction" if saved_document is not None else "legacy_bundle_page_circuit",
              "specialization": "one native cell per instance environment; no claimed parametric master reuse"}
    (out / "hierarchy.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return out / (bundle.root_key + ".sch"), report


def verify_native_hierarchy(top_path, design, *, fidelity_checker=None, registry=None, boundary_drawing=None):
    """Read actual xschem hierarchy, enforce every ordered interface, compare leaves."""
    from ..graph import verify
    from ..hierarchy_render import page_key, undeclared_root, extract_saved_hierarchy_pages
    from ..netlist import parse_top
    text = X.run_xschem(top_path, lvs=True)
    if fidelity_checker is not None:
        actual, got, restoration = _strict_native_leaves(top_path, text, design, registry=registry)
    else:
        actual = parse_top(text, "top", top="top", profile="r3", title=True)
        got = {key: list(c.ports) for key, c in actual.subckts.items()}
        restoration = None
    result = verify(design.flatten(), actual)
    expected = {page_key(p): list(n.ordered_ports) for p, n in design.instances.items()}
    source_interface = {"status": "passed" if [n.lower() for n in expected["top"]] ==
                        [n.lower() for n in got.get("top", [])] else "failed",
                        "expected": expected["top"], "actual": got.get("top")}
    inferred_boundary = {"status": "not_applicable"}
    boundary_ok = True
    if fidelity_checker is not None and undeclared_root(design, ()):
        source_interface = {"status": "not_declared", "expected": None, "actual": got.get("top")}
        if boundary_drawing is None:
            inferred_boundary = {"status": "not_checked", "blockers": ["actual_saved_hierarchy_required_in_this_call"]}
            boundary_ok = False
        else:
            try:
                observed = extract_saved_hierarchy_pages(design, Path(boundary_drawing).read_text())[()][0].ports
                source_nets = {n.lower() for n in design.view().circuit.nets()}
                unknown = [n for n in observed + got.get("top", []) if n.lower() not in source_nets]
                boundary_ok = [n.lower() for n in observed] == [n.lower() for n in got.get("top", [])] and not unknown
                inferred_boundary = {"status": "passed" if boundary_ok else "failed", "expected": observed,
                                     "actual": got.get("top"), "unknown_source_nets": unknown,
                                     "drawing": str(boundary_drawing),
                                     "provenance": "actual_saved_typed_terminals_reextracted_in_this_call"}
            except Exception as exc:
                inferred_boundary, boundary_ok = {"status": "failed", "error": str(exc)}, False
    fold = (lambda s: s) if design.dialect == "spectre" else str.lower
    interface_issues = [{"cell": key, "expected": ports, "actual": got.get(key)}
                        for key, ports in expected.items() if not (key == "top" and undeclared_root(design, ()))
                        if list(map(fold, ports)) != list(map(fold, got.get(key, [])))]
    fidelity = fidelity_checker(design.flatten(), actual) if fidelity_checker else None
    return actual, text, {"verified": bool(result.verified and not interface_issues and boundary_ok
                                           and (fidelity is None or fidelity["status"] == "passed")),
                          "verification_profile": "named_ordered_pins_full_attributes" if fidelity_checker else "legacy_graph_equivalence_only",
                          "pin_fidelity": fidelity, "name_restoration": restoration,
                          "source_interface": source_interface, "inferred_native_boundary": inferred_boundary,
                          "exact_attr": result.exact_attr, "interfaces": expected,
                          "interface_issues": interface_issues,
                          "issues": [{"code": i.code, "detail": i.detail} for i in result.issues]}


def _strict_native_leaves(top_path, text, design, *, registry=None):
    """Restore only each actual saved page's emitted name bijections.

    No incidence votes, source pins, values or expected cell headers repair the
    actual native text. An unknown automatic net remains unknown and fails the
    named-role comparison. Every child schematic must physically exist.
    """
    from ..design_hierarchy import HierarchicalDesign
    from ..hierarchy_render import page_key
    from ..netlist import parse_netlist
    from . import names as N
    top_path = Path(top_path)
    deck = parse_netlist(text, "native", flatten=False, profile="r3", title=True, registry=registry,
                         ground_aliases=False)
    interfaces, trace = {}, []
    expected_keys = {page_key(p) for p in design.instances}
    if set(deck.subckts) != expected_keys:
        raise ValueError("actual native cell set differs from saved hierarchy pages")
    for key in sorted(expected_keys):
        sch = top_path.parent / (key + ".sch")
        if not sch.is_file():
            raise ValueError(f"missing actual native child schematic {key}")
        saved = sch.read_text(encoding="utf-8")
        if re.search(r"(?i)\.subckt\b", saved):
            raise ValueError(f"{key}: pasted source subcircuit body is forbidden")
        side = X.read_sidecar(saved)
        if not side or side.get("cell") != key:
            raise ValueError(f"{key}: actual saved page name map unavailable")
        nm = N.NameMap.from_dict(side.get("name_map") or {})
        for kind, mapping in (("instance", nm.inst), ("net", nm.net)):
            emitted = [N.fold(v, "xschem") for v in mapping.values()]
            if len(emitted) != len(set(emitted)):
                raise ValueError(f"{key}: conflicting {kind} name map")
        cell = deck.subckts[key]
        physical = _audit_native_page(saved, cell, schematic_dir=top_path.parent,
                                      defined_models=set(deck.subckts))
        before = list(cell.ports)
        N.restore(cell, nm, "xschem")
        interfaces[key] = list(cell.ports)
        trace.append({"cell": key, "actual_header_before": before, "actual_header_after": list(cell.ports),
                      "physical_instances": physical,
                      "name_map": nm.to_dict(), "policy": "actual saved page bijections only; no incidence restoration"})
    actual = HierarchicalDesign(deck, "top").flatten()
    return actual, interfaces, trace


def _audit_native_page(saved_text, actual_cell, *, schematic_dir=None, defined_models=()):
    from .native_artifact_guard import audit_native_cell
    from ..semantics import effective_params, raw_refs
    defined = {str(m).lower() for m in defined_models}
    records = []
    for dev in actual_cell.devices:
        model = str(getattr(dev.model, "text", dev.model)) if dev.model is not None else None
        authority = ("defined" if model is not None and model.lower() in defined else
                     "registered" if getattr(dev, "kind_source", None) == "registry" else None)
        item = {"name": dev.name, "letter": dev.letter or dev.name[:1],
                "nodes": list(dev.pins.values()), "kind": dev.kind, "model": model,
                "interface_authority": authority, "params": effective_params(dev), "refs": dev.refs}
        if item["letter"].upper() == "K":
            item.update(coupling_refs=raw_refs(dev).get("l", []), coefficient=(dev.refs or {}).get("k"))
        records.append(item)
    return audit_native_cell(saved_text, [d.name for d in actual_cell.devices], actual_devices=records,
                              schematic_dir=schematic_dir, lvs=True)
