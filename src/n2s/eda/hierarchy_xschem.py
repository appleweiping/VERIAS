"""Actual navigable xschem hierarchy from a verified explicit-page bundle.

Instance-specific cells materialize each effective parameter environment. Child
symbols are real xschem ``subcircuit`` symbols: its netlister descends into the
saved child schematics rather than inserting source subcircuit text.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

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
        text = X._gen_symbol_text("subcircuit", "@name @pinlist @symname", "X1",
                                  [(r, relative[r]) for r in expected],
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


def write_hierarchy_bundle(bundle, out_dir, *, pdk=None):
    """Write actual .sch/.sym cells; return top.sch and a source/page manifest."""
    from ..hierarchy_render import verify_hierarchy_drawio

    certificate = verify_hierarchy_drawio(bundle.design, bundle.to_drawio())
    if not certificate["verified"]:
        raise ValueError("Native hierarchy requires a verified actual page bundle")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest, generated = [], {}
    for key, page in bundle.pages.items():
        circuit = deepcopy(page.circuit)
        circuit.name = key
        if key != bundle.root_key:
            # Every page inherits the same deck-level context. Emit that shared
            # context once at the root, not one duplicate .model per instance.
            # Leaf instance parameters have already been specialized by view().
            circuit.models, circuit.params, circuit.options, circuit.sim_context = {}, {}, {}, {}
            circuit.directives, circuit.globals = [], {"0"}
        writer = _HierarchyWriter(page.schematic, circuit, page.child_pages, bundle.pages, pdk)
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
              "specialization": "one native cell per instance environment; no claimed parametric master reuse"}
    (out / "hierarchy.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return out / (bundle.root_key + ".sch"), report


def verify_native_hierarchy(top_path, design):
    """Read actual xschem hierarchy, enforce every ordered interface, compare leaves."""
    from ..graph import verify
    from ..hierarchy_render import page_key
    from ..netlist import parse_top
    text = X.run_xschem(top_path, lvs=True)
    actual = parse_top(text, "top", top="top", profile="r3", title=True)
    result = verify(design.flatten(), actual)
    expected = {page_key(p): list(n.ordered_ports) for p, n in design.instances.items()}
    got = {key: list(c.ports) for key, c in actual.subckts.items()}
    fold = (lambda s: s) if design.dialect == "spectre" else str.lower
    interface_issues = [{"cell": key, "expected": ports, "actual": got.get(key)}
                        for key, ports in expected.items()
                        if list(map(fold, ports)) != list(map(fold, got.get(key, [])))]
    return actual, text, {"verified": bool(result.verified and not interface_issues),
                          "exact_attr": result.exact_attr, "interfaces": expected,
                          "interface_issues": interface_issues,
                          "issues": [{"code": i.code, "detail": i.detail} for i in result.issues]}
