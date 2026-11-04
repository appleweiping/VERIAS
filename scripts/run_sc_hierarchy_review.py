"""Bounded source-defined hierarchy pilots; separate from flat ALIGN review.

The first page uses the existing connectivity-only SC placement exactly once.
The child uses one existing R7 candidate. No image/annotation is generation
input, and no numerical-model or original-PDK claim is made.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / "src", ROOT / "scripts"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))


def dump(path, item):
    Path(path).write_text(json.dumps(item, indent=2, default=str) + "\n")


def add_bulk_disclosure(schematic):
    """Disclose only body bindings already read from this saved page."""
    from n2s.extract import extract
    from n2s.config import profile
    from n2s.realize import _text_box_inst
    c, _ = extract(schematic, cfg=profile("r3"), ir="canon")
    by_name = {d.name: d for d in c.devices}
    groups, rows = {}, []
    for inst in schematic.insts.values():
        d = by_name.get(inst.dev)
        if d is None or d.kind not in ("nmos", "pmos") or "b" in inst.sym.pins:
            continue
        bulk = d.pins.get("b")
        if not bulk or inst.attrs.get("n2s_bulk") != bulk:
            raise ValueError(f"{d.name}: saved implicit bulk declaration unavailable or inconsistent")
        body_source = "_lt3" in inst.sym.name
        if body_source and bulk != d.pins.get("s"):
            raise ValueError(f"{d.name}: body-source glyph does not bind bulk to source")
        label = "own source (" + bulk + ")" if body_source else bulk
        groups.setdefault(label, []).append(d.name)
        rows.append({"device": d.name, "glyph": inst.sym.name, "bulk": bulk,
                     "source": d.pins.get("s"), "authority": "actual_saved_glyph_and_bulk_declaration"})
    if rows:
        lines = ["3-terminal MOS body convention (saved bindings):"]
        lines += [", ".join(names) + ": B = " + bulk for bulk, names in groups.items()]
        x0, _, _, y1 = schematic.bounds()
        schematic.add(_text_box_inst("saved_bulk_disclosure", "legend", lines, x0, y1 + 30))
    return rows


def annotate_gate_output_names(schematic, schema, *, all_nodes=False, position_fallback=None):
    """Existing annotation placement on actual gate-output wires, no new pins."""
    from n2s.cell_symbols import gate_pins
    from n2s.config import profile
    from n2s.extract import extract
    from n2s.net_annotations import annotate_net_names, named_nets
    actual, _ = extract(schematic, cfg=profile("r3"), ir="canon")
    by_name = {d.name: d for d in actual.devices}
    nets = set()
    for name, (_, outputs, _) in gate_pins(schema).items():
        if name not in by_name or any(role not in by_name[name].pins for role in outputs):
            raise ValueError(f"{name}: actual saved gate output role unavailable")
        nets.update(by_name[name].pins[role] for role in outputs)
    shown = named_nets(schematic) if all_nodes else set()
    annotation_options = {} if position_fallback is None else {"position_fallback": position_fallback}
    result = annotate_net_names(schematic, nets=None if all_nodes else nets, **annotation_options)
    report = dict(result, requested_output_nets=sorted(nets),
                  policy="all recognized gate actual output nets; role schema only; no incidence/port backfill")
    if all_nodes:
        from n2s.spice.numbers import CASE_SENSITIVE
        fold = str if schema.dialect in CASE_SENSITIVE else str.lower
        named = {fold(str(n)) for n in shown | set(result["placed"])}
        missing = sorted(n for n in nets if fold(str(n)) not in named)
        report.update(policy="all actual wired node names including gate outputs; no source connection or port backfill",
                      missing_gate_output_names=missing, all_gate_outputs_named=not missing)
    return report


def root_placement(ctx, cfg, *, generic_root_r7=False):
    """Keep template defaults; optionally admit the existing R7 search path."""
    from n2s.sc_template import placement
    from n2s.sc_context_template import place_sc_context
    from n2s.logic_template import placement as logic_placement
    for name, make in (("SC", lambda: placement(ctx)),
                       ("SC_CONTEXT", lambda: place_sc_context(ctx, cfg=cfg)),
                       ("logic_loop", lambda: logic_placement(ctx, loops=True))):
        pl = make()
        if pl is not None:
            return pl, name
    if generic_root_r7:
        return None, "generic_R7"
    raise ValueError("no existing source-connectivity SC/logic-loop template covers actual root")


def audit_saved_mutations(design, document, native_top, out):
    """Mutate copies of actual saved files; never regenerate a mutated drawing."""
    import re
    import shutil
    import xml.etree.ElementTree as ET
    from dataclasses import replace
    from n2s.hierarchy_render import verify_hierarchy_drawio, _read_page, page_key
    from n2s.symbols import stencil_style
    from n2s.eda.hierarchy_xschem import verify_native_hierarchy
    from verify_align_ngspice import compare_pin_fidelity

    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    original = Path(document).read_text()
    child_key = next(page_key(p) for p in design.instances if p)
    rows = []

    def drawing_case(name, edit):
        root = ET.fromstring(original)
        edit(root)
        path = out / (name + ".drawio")
        text = ET.tostring(root, encoding="unicode")
        path.write_text(text)
        try:
            result = verify_hierarchy_drawio(design, text, fidelity_checker=compare_pin_fidelity)
            rejected = not result["verified"]
        except Exception as exc:
            result, rejected = {"error": f"{type(exc).__name__}: {exc}"}, True
        rows.append({"name": name, "scope": "actual_saved_drawio_mutation", "file": str(path),
                     "rejected": rejected, "result": result})

    def diagram(root, key):
        return next(d for d in root.findall("diagram") if d.get("id") == key)

    def device(root, key, name):
        return next(o for o in diagram(root, key).iter("object") if o.get("n2s_name") == name)

    def glyph_edit(root, edit):
        d = diagram(root, "top")
        isolated = ET.Element("mxfile")
        isolated.append(deepcopy(d))
        sym = _read_page(ET.tostring(isolated, encoding="unicode")).insts["dev_xi0"].sym
        pins = dict(sym.pins)
        edit(pins)
        cell = device(root, "top", "xi0").find("mxCell")
        cell.set("style", re.sub(r"shape=stencil\([^)]*\);", stencil_style(replace(sym, pins=pins)), cell.get("style")))

    from copy import deepcopy
    drawing_case("missing_child_page", lambda r: r.remove(diagram(r, child_key)))
    drawing_case("wrong_child_link", lambda r: device(r, "top", "xi0").set("link", "data:page/id,top"))
    drawing_case("wrong_child_nf", lambda r: device(r, child_key, "m0").set("n2s_p_nf", "7"))
    drawing_case("wrong_child_bulk_metadata", lambda r: device(r, child_key, "m0").set("n2s_bulk", "vdd"))
    def missing_vss(root):
        top = diagram(root, "top")
        holders = [o for o in top.iter("object") if o.get("n2s_role") in ("port", "gnd", "vneg")
                   and (o.get("label") == "vss" or o.get("n2s_net") == "vss")]
        if not holders:
            raise ValueError("missing actual vss mutation target")
        for holder in holders:
            top.find("mxGraphModel/root").remove(holder)
    drawing_case("missing_actual_parent_vss", missing_vss)
    def swap_inputs(pins):
        pins["vinn"], pins["vinp"] = pins["vinp"], pins["vinn"]
    drawing_case("physical_XI0_input_roles_swapped", lambda r: glyph_edit(r, swap_inputs))
    drawing_case("physical_XI0_hidden_vss_pin_removed", lambda r: glyph_edit(r, lambda p: p.pop("vss")))
    drawing_case("wrong_declared_child_port_order", lambda r: diagram(r, child_key).set(
        "n2s_ports", json.dumps(list(design.instances[next(p for p in design.instances if p)].ordered_ports)[::-1])))

    def native_case(name, edit):
        directory = out / name
        shutil.copytree(Path(native_top).parent, directory)
        edit(directory)
        try:
            _, text, result = verify_native_hierarchy(directory / "top.sch", design, fidelity_checker=compare_pin_fidelity)
            (directory / "actual.sp").write_text(text)
            rejected = not result["verified"]
        except Exception as exc:
            result, rejected = {"error": f"{type(exc).__name__}: {exc}"}, True
        dump(directory / "mutation-report.json", result)
        rows.append({"name": name, "scope": "actual_saved_native_mutation", "directory": str(directory),
                     "rejected": rejected, "result": result})

    def change_file(directory, filename, pattern, replacement):
        path = directory / filename
        text, count = re.subn(pattern, replacement, path.read_text(), count=1, flags=re.M)
        if count != 1:
            raise ValueError(f"mutation {filename}: expected exactly one target")
        path.write_text(text)
    native_case("native_child_nf", lambda d: change_file(d, child_key + ".sch",
        r"(name=m0 [^\n]*\bnf=)6\b", r"\g<1>7"))
    native_case("native_bulk_label_disconnected", lambda d: change_file(d, child_key + ".sch",
        r"^C \{devices/lab_pin.sym\}[^\n]*name=lb7 lab=vss[^\n]*\n", ""))
    native_case("native_child_symbol_hidden_pin_removed", lambda d: change_file(d, child_key + ".sym",
        r"^B 5 [^\n]*\{name=vss dir=inout\}\n", ""))
    native_case("native_child_file_removed", lambda d: (d / (child_key + ".sch")).unlink())
    def swap_native_ports(directory):
        # Xschem hierarchy headers follow the actual child symbol pin list;
        # changing only iopin sim_pinnumber is ineffective when a .sym exists.
        path = directory / (child_key + ".sym")
        lines = path.read_text().splitlines(keepends=True)
        a = next(i for i, line in enumerate(lines) if line.startswith("B 5 ") and "name=vinn " in line)
        b = next(i for i, line in enumerate(lines) if line.startswith("B 5 ") and "name=vinp " in line)
        lines[a], lines[b] = lines[b], lines[a]
        path.write_text("".join(lines))
    native_case("native_child_header_order", swap_native_ports)
    native_case("native_parent_wire_detached", lambda d: change_file(d, "top.sch",
        r"(^C \{" + re.escape(child_key) + r"\.sym\} )(-?[\d.]+)( [^\n]*)$",
        lambda m: m[1] + str(float(m[2]) + 10) + m[3]))
    def join_grounds(directory):
        path = directory / "top.sch"
        text = path.read_text()
        def point(net):
            match = re.search(r"^C \{devices/lab_pin.sym\} (-?[\d.]+) (-?[\d.]+) [^\n]*\blab=" + net + r"\}", text, re.M)
            if match is None:
                raise ValueError("actual ground label coordinate unavailable")
            return match[1], match[2]
        a, b = point("agnd"), point("vss")
        path.write_text(text + f"N {a[0]} {a[1]} {b[0]} {a[1]} {{}}\nN {b[0]} {a[1]} {b[0]} {b[1]} {{}}\n")
    native_case("native_agnd_vss_joined", join_grounds)
    native_case("native_pasted_source_body", lambda d: change_file(d, child_key + ".sch",
        r"^K \{\}", 'K {}\nC {devices/code_shown.sym} 0 0 0 0 {name=pasted value=".subckt pasted a b\\n.ends"}'))
    result = {"scope": "actual saved copies; no regeneration after edits", "cases": rows,
              "all_rejected": all(r["rejected"] for r in rows), "count": len(rows)}
    dump(out / "MUTATIONS.json", result)
    return result


def audit_logic_mutations(design, document, native_top, out):
    """Clock pilot controls on actual instances and saved bytes, without rerouting."""
    from copy import deepcopy
    import re
    import shutil
    import xml.etree.ElementTree as ET
    from n2s.hierarchy_render import (page_key, verify_hierarchy_drawio, _read_page,
                                      extract_saved_hierarchy_pages)
    from n2s.symbols import stencil_style
    from n2s.eda.hierarchy_xschem import verify_native_hierarchy
    from n2s.eda import xschem as X
    from verify_align_ngspice import compare_pin_fidelity

    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    original = Path(document).read_text()
    paths = {n.cell: p for p, n in design.instances.items() if p}
    inverter, longer, nor = (page_key(paths[name]) for name in ("INV1x", "INV_L2x", "NOR"))
    nor_name = paths["NOR"][0]
    rows, not_run = [], []
    def drawing_case(name, edit):
        root = ET.fromstring(original)
        edit(root)  # A missing target is an execution error, never a rejection.
        text = ET.tostring(root, encoding="unicode")
        path = out / (name + ".drawio")
        path.write_text(text)
        try:
            result = verify_hierarchy_drawio(design, text, fidelity_checker=compare_pin_fidelity)
            rejected = not result["verified"]
        except Exception as exc:
            result, rejected = {"error": str(exc)}, True
        rows.append({"name": name, "file": str(path), "scope": "actual_saved_drawio", "rejected": rejected, "result": result})
    def diagram(root, key):
        return next(d for d in root.findall("diagram") if d.get("id") == key)
    def device(root, key, name):
        return next(o for o in diagram(root, key).iter("object") if o.get("n2s_name") == name)
    drawing_case("missing_child_page", lambda r: r.remove(diagram(r, longer)))
    drawing_case("wrong_child_link", lambda r: device(r, "top", nor_name).set("link", "data:page/id," + inverter))
    def wrong_environment(root):
        dest, src = diagram(root, longer), diagram(root, inverter)
        dest.remove(dest.find("mxGraphModel"))
        dest.append(deepcopy(src.find("mxGraphModel")))
    drawing_case("INV1x_substituted_for_INV_L2x", wrong_environment)
    drawing_case("child_L_changed", lambda r: device(r, longer, "M0").set("n2s_p_l", "240n"))
    drawing_case("child_nf_changed", lambda r: device(r, longer, "M0").set("n2s_p_nf", "2"))
    drawing_case("child_bulk_changed", lambda r: device(r, longer, "M0").set("n2s_bulk", "0"))
    def swap_gate_inputs(root):
        top = diagram(root, "top")
        isolated = ET.Element("mxfile")
        isolated.append(deepcopy(top))
        sym = _read_page(ET.tostring(isolated, encoding="unicode")).insts["dev_" + nor_name].sym
        pins = dict(sym.pins)
        pins["VIN1"], pins["VIN2"] = pins["VIN2"], pins["VIN1"]
        cell = device(root, "top", nor_name).find("mxCell")
        cell.set("style", re.sub(r"shape=stencil\([^)]*\);", stencil_style(replace(sym, pins=pins)), cell.get("style")))
    drawing_case("physical_VIN1_VIN2_swapped", swap_gate_inputs)

    def native_case(name, edit):
        directory = out / name
        shutil.copytree(Path(native_top).parent, directory)
        edit(directory)
        try:
            _, text, result = verify_native_hierarchy(directory / "top.sch", design,
                    fidelity_checker=compare_pin_fidelity, boundary_drawing=document)
            (directory / "actual.sp").write_text(text)
            rejected = not result["verified"]
        except Exception as exc:
            result, rejected = {"error": f"{type(exc).__name__}: {exc}"}, True
        dump(directory / "mutation-report.json", result)
        rows.append({"name": name, "directory": str(directory), "scope": "actual_saved_native", "rejected": rejected, "result": result})
    def change_file(directory, filename, pattern, replacement):
        p = directory / filename
        text, count = re.subn(pattern, replacement, p.read_text(), count=1, flags=re.M)
        if count != 1:
            raise ValueError("actual mutation target missing: " + filename)
        p.write_text(text)
    native_case("native_child_L_changed", lambda d: change_file(d, longer + ".sch",
        r"(name=M0 [^\n]*\bl=)[^\s}]+", r"\g<1>240n"))
    native_case("native_child_DGSB_disconnected", lambda d: change_file(d, longer + ".sch",
        r"(^C \{devices/nmos4.sym\} )(-?[\d.]+)( [^\n]*name=M0 [^\n]*)$",
        lambda m: m[1] + str(float(m[2]) + 10) + m[3]))
    def swap_native_pins(directory):
        p = directory / (nor + ".sym")
        lines = p.read_text().splitlines(keepends=True)
        a = next(i for i, line in enumerate(lines) if line.startswith("B 5 ") and "name=VIN1 " in line)
        b = next(i for i, line in enumerate(lines) if line.startswith("B 5 ") and "name=VIN2 " in line)
        lines[a], lines[b] = lines[b], lines[a]
        p.write_text("".join(lines))
    native_case("native_child_header_order", swap_native_pins)
    observed = extract_saved_hierarchy_pages(design, original)[()][0].ports
    existing = next(n for n in sorted(design.view().circuit.nets()) if n not in observed and n not in ("0", "GND", "VDD"))
    for name, net in (("extra_native_existing_source_net", existing), ("extra_native_unknown_net", "n2s_ghost_net")):
        def extra_port(directory, net=net):
            p = directory / "top.sch"
            with p.open("a") as f:
                f.write(f"C {{devices/iopin.sym}} -900 -900 0 0 {{name=extra_boundary lab={net} sim_pinnumber=999}}\n")
        native_case(name, extra_port)
    if observed:
        selected = observed[0]
        side = X.read_sidecar(Path(native_top).read_text())
        emitted = side["name_map"]["net"][selected]
        native_case("native_root_terminal_removed", lambda d: change_file(d, "top.sch",
            r"^C \{devices/(?:ipin|opin|iopin).sym\}[^\n]*\blab=" + re.escape(emitted) + r"(?=[ }])[^\n]*\n", ""))
        def plain_label(root):
            holder = next(o for o in diagram(root, "top").iter("object") if o.get("n2s_role") == "port")
            holder.set("n2s_role", "netlabel")
            cell = holder.find("mxCell")
            cell.set("style", cell.get("style").replace("n2s=port;", "n2s=netlabel;"))
        # This comparison must use the edited drawing in the same native call.
        root = ET.fromstring(original)
        plain_label(root)
        edited = out / "typed_terminal_replaced_by_label.drawio"
        edited.write_text(ET.tostring(root, encoding="unicode"))
        _, text, result = verify_native_hierarchy(native_top, design, fidelity_checker=compare_pin_fidelity,
                                                  boundary_drawing=edited)
        rows.append({"name": "typed_terminal_replaced_by_label", "file": str(edited),
                     "scope": "same_call_observed_boundary", "rejected": not result["verified"], "result": result})
    else:
        not_run.append({"controls": ["native_root_terminal_removed", "typed_terminal_replaced_by_label"],
                        "reason": "actual root has no drawn typed signal terminals; never invent a mutation target"})
    result = {"scope": "actual saved copies; no regeneration after mutation", "cases": rows,
              "not_run": not_run, "count": len(rows), "all_rejected": all(r["rejected"] for r in rows)}
    dump(out / "MUTATIONS.json", result)
    return result


def run(manifest, out, page_seconds=180, case_id="ex_switched_capacitor_filter", max_pages=12,
        *, generic_root_r7=False, bulk4=False, infer_undeclared_convergence=False,
        convergence_sink_gate_side=False, annotation_position_fallback=None):
    from n2s.align_inputs import load_prepared, registry_for, source_parse_context, source_parse_policy
    from n2s.config import profile
    from n2s.design_hierarchy import parse_design
    from n2s.drawio import read_drawio
    from n2s.hierarchy_render import (HierarchyBundle, HierarchyPage, _page_circuit,
                                      _evaluate_page, page_key, page_svg, verify_hierarchy_drawio)
    from n2s.eda.hierarchy_xschem import write_hierarchy_bundle, verify_native_hierarchy
    from n2s.sc_template import phase_label_nets
    from probe.m3.designer_search import run_designer_method, selection_policy, review_fallback_penalty
    from probe.m3.drawing import draw, measure
    from probe.m3.unique_search import UniqueBudget
    from r4_run_designer import build_arm, persist_selection
    from verify_align_ngspice import compare_pin_fidelity
    import cairosvg

    started = time.perf_counter()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    report = {"schema": "n2s.source-hierarchy-pilot.v2", "status": "running", "id": case_id,
              "scope": "explicit source hierarchy; no numerical or original-PDK claim",
              "flat_campaign_modified": False, "generation_reference_images": [],
              "max_pages": max_pages,
              "generic_root_r7_opt_in": generic_root_r7, "bulk4_opt_in": bulk4,
              "infer_undeclared_convergence_opt_in": infer_undeclared_convergence,
              "requested_per_page_budget": {"target": 1, "max_attempts": 64, "max_seconds": page_seconds},
              "selection_policy": selection_policy("review_wired"), "pages": []}
    if convergence_sink_gate_side:
        report["convergence_sink_gate_side_opt_in"] = True
    if annotation_position_fallback is not None:
        report["annotation_position_fallback_opt_in"] = annotation_position_fallback
    try:
        if annotation_position_fallback not in (None, "thirds"):
            raise ValueError("unknown annotation-position-fallback")
        if convergence_sink_gate_side and not (generic_root_r7 and infer_undeclared_convergence):
            raise ValueError("convergence-sink-gate-side requires generic-root-r7 and infer-undeclared-convergence")
        meta = next(r for r in json.loads(Path(manifest).read_text())["pairs"] if r["id"] == case_id)
        if meta["input_status"] != "parsed":
            raise ValueError("hierarchy pilot requires an admitted strict source")
        source_text = Path(meta["normalized_path"]).read_text()
        (out / "strict_source.sp").write_text(source_text)
        report["source_preparation"] = meta
        report["source_parse_policy"] = source_parse_policy(meta)
        if meta.get("preparation_profile") == "align_charge_pump_official_schema_v1":
            report["source_interpretation_scope"] = {
                "strict_source_status": meta.get("strict_source_input_status"),
                "hvt_mos": "explicitly adopted pinned official MockPDK D/G/S/B schema",
                "mim_capacitors": "image-adjudicated source positions p/n; no numerical value or electrode/polarity claim",
            }
        report["normalized_source_sha256"] = hashlib.sha256(source_text.encode()).hexdigest()
        design = parse_design(source_text, meta["id"], top=meta["top"], title=False,
                              registry=registry_for(meta), **source_parse_context(meta))
        report["source_composition"] = compare_pin_fidelity(load_prepared(meta), design.flatten())
        if report["source_composition"]["status"] != "passed":
            raise ValueError("explicit source hierarchy changes strict source leaves")
        if not 2 <= len(design.instances) <= max_pages:
            raise ValueError(f"bounded pilot requires 2..{max_pages} actual instance pages")
        pages = {}
        cfg = profile("r3").replace(containers="off", place_mode="flat")
        for path, node in design.instances.items():
            t0 = time.perf_counter()
            key = page_key(path)
            page_out = out / "attempts" / key
            page_out.mkdir(parents=True)
            view = design.view(path)
            c = _page_circuit(view)
            ctx, pcfg, intent, options = build_arm({"id": key, "circuit": c, "source": "strict_source_hierarchy"},
                                                  "rules+r5+r7", 0)
            pcfg = replace(pcfg, tree_heuristic="tree_l1")
            if bulk4:
                pcfg = replace(pcfg, bulk4=True, body_final=False)
            if not path:
                pl, template = root_placement(ctx, pcfg, generic_root_r7=generic_root_r7)
                report["root_template"] = template
                if infer_undeclared_convergence:
                    from copy import deepcopy
                    from n2s.intent import converging_paths
                    if template != "generic_R7":
                        report["root_convergence"] = {"requested": True, "applied": False,
                                                      "decline_reason": "existing_root_template_selected"}
                    else:
                        source_before = deepcopy(c)
                        applied = converging_paths(ctx, intent, set(ctx.rm.supply) | set(ctx.rm.ground),
                                                   infer_undeclared=True)
                        if c != source_before:
                            raise ValueError("layout-only convergence changed actual source Circuit/interface")
                        report["root_convergence"] = dict(deepcopy(ctx._r7_convergence_report),
                                                          source_circuit_unchanged=True)
                        options["initial_proposal_order"] = "converge_first" if applied else "legacy"
                        if convergence_sink_gate_side and applied:
                            from probe.m3.place import arm_inferred_convergence_gate_side
                            arm_inferred_convergence_gate_side(ctx, enabled=True)
                            if c != source_before:
                                raise ValueError("sink gate-side amendment changed actual source Circuit/interface")
                if convergence_sink_gate_side and not hasattr(ctx, "_r7_convergence_gate_side_report"):
                    report["root_convergence_gate_side"] = {
                        "requested": True, "effective": False,
                        "decline_reason": "current_inferred_convergence_not_applied"}
            if not path and template != "generic_R7":
                labels = (phase_label_nets(c) if template == "SC_CONTEXT" else frozenset(intent.label_nets) |
                          (phase_label_nets(c) if template == "SC" else frozenset()))
                ctx._draw_deadline = time.perf_counter() + page_seconds
                sch, rung, ok, text = draw(ctx, pl, labels, pcfg)
                (page_out / "selected.drawio").write_text(text)
                metrics = measure(ctx, sch, text, ok, rung, labels, pcfg)
                record = {"method": "fixed_source_" + template + "_template", "n_attempts": 1, "n_unique": 1,
                          "selected_idx": 0, "actual_metrics": metrics,
                          "placement": {"status": pl.status, "row": pl.row, "col": pl.col}}
                if template == "SC_CONTEXT":
                    record["sc_context_report"] = pl.sc_context_report
                    report["sc_context_report"] = pl.sc_context_report
            else:
                row = run_designer_method(ctx, pcfg, intent,
                        budget=UniqueBudget(target=1, max_attempts=64, max_seconds=page_seconds),
                        selection="review_wired", tag="hierarchy_child_R7" if path else "hierarchy_root_R7",
                        **{k: v for k, v in options.items() if k != "selection"})
                if not path and convergence_sink_gate_side and hasattr(ctx, "_r7_convergence_gate_side_report"):
                    report["root_convergence_gate_side"] = deepcopy(ctx._r7_convergence_gate_side_report)
                row, _ = persist_selection(row, page_out)
                text = (page_out / "selected.drawio").read_text()
                metrics = row["final_artifact_metrics"]
                record = row
            if generic_root_r7 or bulk4:
                dump(page_out / "selection.json", dict(record, page=key, path=list(path),
                     requested_budget=report["requested_per_page_budget"],
                     effective_rendering={"bulk4": pcfg.bulk4, "body_final": pcfg.body_final},
                     selected_sha256=hashlib.sha256(text.encode()).hexdigest()))
            # Consume exactly the selected saved bytes, never route them again.
            saved = read_drawio(text, c.name, scene=True)
            record["bulk_disclosure"] = add_bulk_disclosure(saved)
            if not path and report["root_template"] == "logic_loop":
                record["gate_output_annotations"] = annotate_gate_output_names(saved, c)
            if report["root_template"] == "generic_R7":
                record["node_annotations"] = annotate_gate_output_names(saved, c, all_nodes=True,
                                                    position_fallback=annotation_position_fallback)
                if not record["node_annotations"]["all_gate_outputs_named"]:
                    raise ValueError(f"{key}: actual gate-output names could not be placed")
            if bulk4:
                wanted = {d.name for d in c.devices if d.kind in ("nmos", "pmos")}
                observed = {i.dev for i in saved.insts.values() if i.role == "device" and
                            "b" in i.sym.pins and (i.pin_map or {}).get("b", "b") == "b"}
                record["physical_bulk_inventory"] = {"source_instances": sorted(wanted),
                                                      "physical_b_instances": sorted(wanted & observed)}
                if not wanted <= observed:
                    raise ValueError(f"{key}: bulk4 lost actual MOS B endpoints")
            certificate = _evaluate_page(c, saved, cfg)
            record.update(page=key, path=list(path), seconds=time.perf_counter() - t0,
                          selection_policy=selection_policy("review_wired"), certificate=certificate,
                          requested_budget=report["requested_per_page_budget"],
                          selected_sha256=hashlib.sha256(text.encode()).hexdigest())
            dump(page_out / "record.json", record)
            report["pages"].append(record)
            dump(out / "REPORT.json", report)
            pages[key] = HierarchyPage(key, path, node.cell, c, saved,
                                      {name: page_key(p) for name, p in view.visible_instances.items()}, certificate)
            if not certificate["verified"]:
                raise ValueError(f"{key}: selected saved page failed electrical contract")
            if report["root_template"] == "generic_R7" and not certificate["visible_full"]:
                raise ValueError(f"{key}: actual generic-root hierarchy page failed visibility contract")
            if review_fallback_penalty(metrics):
                raise ValueError(f"{key}: no wired representation within bounded effort; retain failure")
        bundle = HierarchyBundle(design, pages)
        document = bundle.write(out / "pages")
        report["saved_hierarchy"] = verify_hierarchy_drawio(design, document.read_text(), fidelity_checker=compare_pin_fidelity)
        if report["root_template"] == "logic_loop":
            from n2s.reverify import reverify
            rv = reverify(out / "pages/top.drawio", source=pages["top"].circuit)
            annotation_errors = [{"code": i.code, "detail": i.detail} for i in rv.issues if i.code.startswith("NetAnnotation")]
            report["net_annotation_check"] = {"verified": rv.verified, "lint": rv.lint.get("net_annotations"),
                                               "issues": annotation_errors}
            if not rv.verified or annotation_errors:
                raise ValueError("actual saved gate-output annotations failed reverify")
        if report["root_template"] == "generic_R7":
            from n2s.reverify import reverify
            checks = {}
            for key, page in pages.items():
                rv = reverify(out / "pages" / (key + ".drawio"), source=page.circuit)
                checks[key] = {"verified": rv.verified, "lint": rv.lint.get("net_annotations"),
                               "issues": [{"code": i.code, "detail": i.detail} for i in rv.issues]}
                if not rv.verified:
                    raise ValueError(f"{key}: actual saved node annotations failed reverify")
            report["net_annotation_check"] = checks
        for page in pages.values():
            svg = out / "pages" / (page.key + ".svg")
            svg.write_text(page_svg(page))
            cairosvg.svg2png(url=str(svg), write_to=str(svg.with_suffix(".png")),
                            output_width=2200, background_color="white")
        if not report["saved_hierarchy"]["verified"]:
            raise ValueError("actual saved hierarchy failed strict composition")
        top, native_manifest = write_hierarchy_bundle(bundle, out / "native", saved_document=document,
                                                     fidelity_checker=compare_pin_fidelity)
        report["native_manifest"] = native_manifest
        _, native_text, native_report = verify_native_hierarchy(top, design, fidelity_checker=compare_pin_fidelity,
                                                               registry=registry_for(meta), boundary_drawing=document)
        (out / "native_actual.sp").write_text(native_text)
        report["native"] = native_report
        report["status"] = "strict_structure_passed_layout_review_pending" if native_report["verified"] else "failed"
        if native_report["verified"]:
            if report["root_template"] == "generic_R7":
                report["mutations"] = {"status": "separate_supplemental_hierarchy_saved_native_audit_pending",
                                       "profile": meta.get("preparation_profile")}
            elif report["root_template"] == "SC_CONTEXT":
                report["mutations"] = {"status": "separate_SC_context_saved_file_audit_pending"}
            else:
                audit = audit_saved_mutations if report["root_template"] == "SC" else audit_logic_mutations
                report["mutations"] = audit(design, document, top, out / "mutations")
                if not report["mutations"]["all_rejected"]:
                    report["status"] = "failed_mutation_gate"
        report["artifacts"] = {"document": str(document), "native_top": str(top),
                               "page_pngs": [str(out / "pages" / (key + ".png")) for key in pages]}
    except Exception as exc:
        report.update(status="failed", error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
    report["wall_seconds"] = time.perf_counter() - started
    dump(out / "REPORT.json", report)
    print(json.dumps({k: report.get(k) for k in ("status", "error", "wall_seconds")}, indent=2), flush=True)
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="fresh external output directory")
    p.add_argument("--page-seconds", type=float, default=180)
    p.add_argument("--id", default="ex_switched_capacitor_filter", help="selected admitted source record")
    p.add_argument("--max-pages", type=int, default=12, help="explicit instance-page cap; at most 14 in these pilots")
    p.add_argument("--generic-root-r7", action="store_true",
                   help="opt in to existing one-candidate R7 root search only if no root template applies")
    p.add_argument("--bulk4", action="store_true", help="require physical B endpoints for every MOS on every page")
    p.add_argument("--infer-undeclared-convergence", action="store_true",
                   help="layout-only source anchors for an opt-in generic root; source formals remain unchanged")
    p.add_argument("--convergence-sink-gate-side", action="store_true",
                   help="opt in to guarded sink gate ordering after current undeclared convergence inference")
    p.add_argument("--annotation-position-fallback", choices=("thirds",),
                   help="explicit finite retry for unplaced net annotations after the complete legacy pass")
    args = p.parse_args(argv)
    if not 0 < args.page_seconds <= 180:
        p.error("page-seconds must be positive and at most 180 for this pilot")
    if not 2 <= args.max_pages <= 14:
        p.error("max-pages must be between 2 and 14")
    if args.infer_undeclared_convergence and not args.generic_root_r7:
        p.error("infer-undeclared-convergence requires generic-root-r7")
    if args.convergence_sink_gate_side and not (args.generic_root_r7 and args.infer_undeclared_convergence):
        p.error("convergence-sink-gate-side requires generic-root-r7 and infer-undeclared-convergence")
    report = run(args.manifest, args.out, args.page_seconds, args.id, args.max_pages,
                 generic_root_r7=args.generic_root_r7, bulk4=args.bulk4,
                 infer_undeclared_convergence=args.infer_undeclared_convergence,
                 convergence_sink_gate_side=args.convergence_sink_gate_side,
                 annotation_position_fallback=args.annotation_position_fallback)
    return 0 if report["status"] == "strict_structure_passed_layout_review_pending" else 1


if __name__ == "__main__":
    raise SystemExit(main())
