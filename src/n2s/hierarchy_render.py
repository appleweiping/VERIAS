"""Editable pages for explicit cell instances, separate from the flat benchmark.

Each page has its own local net namespace and actual Circuit/Schematic pair.
Navigation links bind a parent instance to its child page. The existing single
page reader intentionally rejects multi-page electrical files; use
verify_hierarchy_drawio for this explicit hierarchy document instead.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
import hashlib
import html
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from .config import profile
from .drawio import provenance, read_drawio, to_drawio
from .pipeline import evaluate, generate
from .realize import realize


def page_key(path):
    """Stable XML/file-safe identity without collapsing distinct instance paths."""
    if not path:
        return "top"
    return "cell_" + hashlib.sha256(json.dumps(list(path)).encode()).hexdigest()[:20]


def _escaped_symbols(sch):
    """Escape bus names for the legacy stencil/SVG primitive serializers."""
    safe = deepcopy(sch)
    for inst in safe.insts.values():
        prims = [(kind, (data[0], data[1], html.escape(str(data[2]), quote=True), data[3]))
                 if kind == "text" else (kind, data) for kind, data in inst.sym.prims]
        inst.sym = replace(inst.sym, name=html.escape(inst.sym.name, quote=True), prims=prims,
                           pins={html.escape(role, quote=True): xy for role, xy in inst.sym.pins.items()})
    return safe


def _page_xml(sch):
    root = ET.fromstring(to_drawio(_escaped_symbols(sch)))
    for obj in root.iter("object"):
        inst = sch.insts.get(obj.get("id"))
        if inst is not None and inst.role == "device" and any(
                char in str(value) for value in inst.attrs.values() for char in "<>&"):
            # Raw placeholder substitution otherwise treats <bus-index> as an
            # HTML tag. Visible literals retain the original electrical name.
            obj.set("label", "<br>".join(html.escape(line, quote=False) for line in inst.lines()))
            obj.attrib.pop("placeholders", None)
    return ET.tostring(root, encoding="unicode")


def page_svg(page):
    from .render import to_svg
    return to_svg(_escaped_symbols(page.schematic))


def _evaluate_page(c, sch, cfg):
    return evaluate(c, _read_page(_page_xml(sch)), via_drawio=False, cfg=cfg)


def _read_page(xml):
    from .display import scene_from_drawio
    sch = read_drawio(xml, scene=False)
    # The legacy reader reuses its input-text variable while processing an
    # annotation. Build the visibility scene from the actual page XML here.
    sch.meta["scene"] = scene_from_drawio(xml)
    return sch


@dataclass
class HierarchyPage:
    key: str
    instance_path: tuple
    cell_name: str
    circuit: object
    schematic: object
    child_pages: dict
    certificate: dict
    before_cleanup: object = None


@dataclass
class HierarchyBundle:
    design: object
    pages: dict
    root_key: str = "top"

    def to_drawio(self):
        root = ET.Element("mxfile", host="n2s", n2s_document="explicit_hierarchy_v1")
        for page in self.pages.values():
            diagram = ET.fromstring(_page_xml(page.schematic)).find("diagram")
            diagram.set("id", page.key)
            diagram.set("name", "/".join(page.instance_path) or page.cell_name)
            diagram.set("n2s_ports", json.dumps(list(self.design.instances[page.instance_path].ordered_ports)))
            devices = {dev.name: dev for dev in page.circuit.devices}
            for obj in diagram.iter("object"):
                name = obj.get("n2s_name")
                if name in page.child_pages:
                    obj.set("link", "data:page/id," + page.child_pages[name])
                    obj.set("tooltip", f"Open {name}: {devices[name].model}")
            # Navigation is a non-electrical annotation outside the routed area.
            if page.instance_path:
                cells = diagram.find("mxGraphModel/root")
                y = page.schematic.bounds()[3] + 40
                obj = ET.SubElement(cells, "object", id="hier_parent", label="Return to parent",
                                    n2s_role="annot", link="data:page/id," + page_key(page.instance_path[:-1]))
                cell = ET.SubElement(obj, "mxCell", vertex="1", parent="1",
                                     style="text;html=0;fontSize=12;fontColor=#336699;")
                ET.SubElement(cell, "mxGeometry", x="20", y=str(y), width="180", height="24", **{"as": "geometry"})
            root.append(diagram)
        return ET.tostring(root, encoding="unicode")

    def write(self, directory):
        """Write the linked document, individual editable pages and a provenance manifest."""
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        document = directory / "hierarchy.drawio"
        document.write_text(self.to_drawio(), encoding="utf-8")
        rows = []
        for page in self.pages.values():
            (directory / (page.key + ".drawio")).write_text(_page_xml(page.schematic), encoding="utf-8")
            if page.before_cleanup is not None:
                before = directory / "before_cleanup"
                before.mkdir(exist_ok=True)
                (before / (page.key + ".drawio")).write_text(_page_xml(page.before_cleanup), encoding="utf-8")
            node = self.design.instances[page.instance_path]
            rows.append({"key": page.key, "path": list(page.instance_path), "cell": page.cell_name,
                         "ordered_ports": list(node.ordered_ports), "port_map": node.port_map,
                         "raw_overrides": node.raw_overrides, "effective_params": node.effective_params,
                         "child_pages": page.child_pages, "verified": page.certificate.get("verified", False),
                         "visible_full": page.certificate.get("visible_full", False),
                         "routing": page.schematic.meta.get("hierarchy_routing_report"),
                         "wire_cleanup": page.schematic.meta.get("hierarchy_wire_cleanup")})
        (directory / "manifest.json").write_text(json.dumps(
            {"format": "n2s_explicit_hierarchy_v1", "root": self.root_key,
             "source_stats": self.design.stats(), "pages": rows}, indent=2, default=str), encoding="utf-8")
        return document


def _electrical_symbols(sch, source):
    """Generic box geometry with true subcircuit kind and named port constraints."""
    sch.header.update(provenance(source))
    for dev in source.devices:
        if dev.kind == "subckt":
            inst = sch.insts["dev_" + dev.name]
            inst.sym = replace(inst.sym, name=f"sub_{dev.model}_{len(dev.pins)}")
    return sch


def _page_circuit(view):
    """Definitions are drawn on linked pages, not duplicated as SPICE text here.

    This is a local-scope reference, not a standalone flattened deliverable.
    The bundle verifier additionally requires every actual instance page and
    its source-defined links, so a missing or changed child cannot pass.
    """
    c = deepcopy(view.circuit)
    for definition in c.subckts.values():
        definition.drawn = True
        # Effective bindings are explicit on this local page. The child
        # definition lives on another required page, so extraction cannot use
        # its defaults to erase an explicitly drawn parameter. Original defaults
        # remain in design.definitions and the composed source comparison.
        definition.defaults = {}
    c.meta["definition_pages"] = {name: page_key(path) for name, path in view.visible_instances.items()}
    return c


def _macro_page(c, cfg):
    """Size-aware hierarchical wiring: one physical channel per signal net.

    Child pin dictionary order remains the SPICE interface order. Geometry puts
    signal pins along the lower edge with distinct x coordinates; their vertical
    drops meet a dedicated horizontal net channel. Crossings have no dot, while
    true T junctions do. Only named supplies, bias and clocks use local stubs.
    This is a separate macro-page renderer, not a flat-search routing fallback.
    """
    import math
    from types import SimpleNamespace
    from .junctions import annotate_junctions
    from .railspec import rail_class
    from .recognize import classify_port
    from .realize import _device_text, _netlabel_symbol, _text_blocks, device_attrs, text_plan
    from .schematic import Inst, Schematic, Wire
    from .symbols import LIB, PORT_DIR, Symbol

    sch = Schematic(c.name, meta={"profile": "r3", "writer": cfg.writer,
                                  "hierarchy_routing": "dedicated_signal_channels"})
    sch.header.update(provenance(c))
    plan = text_plan(c, cfg)
    declared = {p.name: p for p in c.interface.ports}
    shared = {n for n in c.nets() if rail_class(n, c.interface) is not None
              or classify_port(n) in ("bias", "clock")}
    terminals, labeled = {}, set()
    devices = []
    max_lines = max((len(_device_text(d, c, cfg, plan).splitlines()) for d in c.devices), default=1)
    top = 60 + 16 * max_lines
    x = 260

    def name_at(net, point, identifier, use_port=False):
        if use_port:
            sym = LIB[PORT_DIR.get(declared[net].direction, "port")]
            dx, dy = sym.pins["t"]
            inst = Inst(identifier, sym, point[0] - dx, point[1] - dy,
                        role="port", label=net, net=net)
        else:
            sym = _netlabel_symbol(net)
            inst = Inst(identifier, sym, point[0] - sym.w, point[1] - 10,
                        flipH=True, role="netlabel", label=net, net=net)
            sch.netlabels.append(identifier)
        sch.add(inst)
        labeled.add(net)
        return inst

    for dev in c.devices:
        roles = list(dev.pins)
        local = [r for r in roles if dev.pins[r] in shared]
        signals = [r for r in roles if dev.pins[r] not in shared]
        spacing = max(60, 10 * math.ceil(max([len(r) * 7 + 20 for r in signals] + [60]) / 10))
        width = max(180, (len(signals) + 1) * spacing)
        height = max(80, 30 * (len(local) + 1))
        coords = {r: (0, 30 * (i + 1)) for i, r in enumerate(local)}
        coords.update({r: (spacing * (i + 1), height) for i, r in enumerate(signals)})
        prims = [("line", [(10, 0), (width, 0), (width, height - 10), (10, height - 10), (10, 0)])]
        for r in local:
            _, y = coords[r]
            prims.extend([("line", [(0, y), (10, y)]), ("text", (20 + 3 * len(r), y, r, 9))])
        for r in signals:
            px, py = coords[r]
            prims.extend([("line", [(px, py - 10), (px, py)]), ("text", (px, py - 22, r, 9))])
        # Preserve declared order separately from the geometric edge grouping.
        sym = Symbol(f"sub_{dev.model}_{len(roles)}", width, height,
                     {r: coords[r] for r in roles}, prims, label_xy=(width / 2, -4), label_align="center")
        inst = Inst("dev_" + dev.name, sym, x, top, label=_device_text(dev, c, cfg, plan),
                    dev=dev.name, attrs=device_attrs(dev, c))
        sch.add(inst)
        devices.append(inst)
        for role in roles:
            net, point = dev.pins[role], inst.pin_xy(role)
            if net in shared:
                anchor = (point[0] - 40, point[1])
                label = name_at(net, anchor, f"name{len(sch.insts)}", net in declared and net not in labeled)
                sch.wires.append(Wire(net, [point, anchor], ("pin", inst.id, role), ("pin", label.id, "t")))
            else:
                terminals.setdefault(net, []).append((inst.id, role, point))
        # Reserve space for the next block's left-side net names and title.
        x += width + max(160, 40 + 8 * max([len(dev.pins[r]) for r in local] + [1]))

    base_y = max(i.y + i.sym.h for i in devices) + 70
    port_rank = {p.name: p.index for p in c.interface.ports}
    nets = sorted(terminals, key=lambda n: (port_rank.get(n, len(port_rank)), n))
    for index, net in enumerate(nets):
        y = base_y + 30 * index
        ts = terminals[net]
        x0, x1 = 200, max(p[0] for _, _, p in ts)
        name = name_at(net, (x0, y), f"signal{index}", net in declared)
        sch.wires.append(Wire(net, [(x0, y), (x1, y)], ("pin", name.id, "t")))
        for iid, role, point in ts:
            sch.wires.append(Wire(net, [point, (point[0], y)], ("pin", iid, role)))
    missing = set(declared) - labeled
    if missing:
        raise ValueError(f"Hierarchy interface has unused ports with no drawn terminal: {sorted(missing)}")
    _text_blocks(sch, c, cfg, SimpleNamespace(legend=[]), plan)
    sch, junctions = annotate_junctions(c, sch, names=False)
    sch.meta["hierarchy_routing_report"] = {
        "physical_signal_nets": nets, "local_named_nets": sorted(shared),
        "signal_terminal_count": sum(map(len, terminals.values())),
        "local_stub_count": sum(n in shared for d in c.devices for n in d.pins.values()),
        "junctions": junctions["after"],
    }
    return sch


def render_hierarchy(design, *, time_limit=1.0, max_pages=64, bulk_rule=None):
    """Render each explicit instance scope; repeated environments reuse geometry.

    Pure macro pages use size-aware boxes and dedicated signal channels. Leaf
    pages use a bounded two-seed attempt, followed by the existing label
    representation if routing is infeasible. No LLM calls are made here.
    Failed pages retain their certificate and cannot certify the whole bundle.
    """
    if len(design.instances) > max_pages:
        raise ValueError(f"{len(design.instances)} pages exceeds max_pages={max_pages}")
    cfg = replace(profile("r3"), containers="off", place_mode="flat")
    if bulk_rule is not None:
        cfg = replace(cfg, bulk_rule=bulk_rule)
    pages, cache = {}, {}
    for path, node in design.instances.items():
        view = design.view(path)
        c = _page_circuit(view)
        cache_key = (node.cell, tuple(sorted((k, str(v)) for k, v in node.effective_params.items())),
                     str(node.multiplicity))
        if cache_key in cache:
            sch = deepcopy(cache[cache_key])
            certificate = _evaluate_page(c, sch, cfg)
        elif c.devices and all(d.kind == "subckt" for d in c.devices):
            sch = _macro_page(c, cfg)
            certificate = _evaluate_page(c, sch, cfg)
            cache[cache_key] = deepcopy(sch)
        else:
            drawing = deepcopy(c)
            # choose_symbol's generic flag selects named pin geometry, while
            # kind/model/parameters stay those of a defined subcircuit.
            for dev in drawing.devices:
                if dev.kind == "subckt":
                    dev.generic = True
            for seed in range(2):
                sch, st, pl = generate(drawing, time_limit=time_limit, seed=seed, cfg=cfg)
                _electrical_symbols(sch, c)
                certificate = _evaluate_page(c, sch, cfg)
                if certificate["verified"]:
                    break
            if not certificate["verified"]:
                sch = realize(drawing, pl, st, cfg=cfg, label_nets=set(c.nets()))
                _electrical_symbols(sch, c)
                certificate = _evaluate_page(c, sch, cfg)
            cache[cache_key] = deepcopy(sch)
        before_cleanup = None
        if certificate["verified"] and not view.visible_instances:
            from .junctions import junction_report
            from .wire_cleanup import cleanup_common_source_buses
            cleaned, cleanup = cleanup_common_source_buses(c, sch)
            if cleanup["n_changed"]:
                # Both sides are checked after actual file serialization. The
                # cleanup itself uses only physical wire/pin/dot connectivity.
                after = _evaluate_page(c, cleaned, cfg)
                junctions = junction_report(cleaned)
                accepted = (after["verified"] and junctions["all_branches_marked"]
                            and not (certificate["visible_full"] is True and after["visible_full"] is not True))
                fields = ("verified", "visible_full", "crossings", "label_wire_syms", "bends", "wirelength", "area_per_dev")
                cleanup.update(accepted=bool(accepted),
                               before_metrics={k: certificate.get(k) for k in fields},
                               after_metrics={k: after.get(k) for k in fields},
                               junctions=junctions)
                before_cleanup = deepcopy(sch)
                if accepted:
                    sch, certificate = cleaned, after
            sch.meta["hierarchy_wire_cleanup"] = cleanup
        key = page_key(path)
        pages[key] = HierarchyPage(key, path, node.cell, c, sch,
                                  {name: page_key(p) for name, p in view.visible_instances.items()}, certificate,
                                  before_cleanup)
    return HierarchyBundle(design, pages)


def _observed_page_interface(schematic, circuit, ordered_ports):
    """Keep actual typed terminals; source order cannot add a missing terminal."""
    from .netlist import Interface, PortDecl
    fold = (lambda n: n) if circuit.dialect == "spectre" else str.lower
    expected = {fold(p): p for p in ordered_ports}
    observed = {}
    for inst in schematic.insts.values():
        net = inst.net or inst.label or ("0" if inst.role == "gnd" else None)
        if net and (inst.role == "port" or (inst.role in ("gnd", "vdd", "vneg") and fold(net) in expected)):
            observed.setdefault(fold(net), (net, (inst.attrs or {}).get("n2s_dir")))
    keys = [fold(p) for p in ordered_ports if fold(p) in observed]
    keys += sorted(set(observed) - set(keys))
    circuit.ports = [observed[k][0] for k in keys]
    circuit.interface = Interface(ports=[PortDecl(observed[k][0], i, observed[k][1], source="declared")
                                        for i, k in enumerate(keys)],
                                  dialect=circuit.dialect, source="declared")


def undeclared_root(design, path):
    """Only the parsed whole-deck body; explicit zero-port cells stay declared."""
    return not path and getattr(design, "root_whole_deck", False)


def extract_saved_hierarchy_pages(design, text):
    """Actual saved geometry/attributes and physically observed page boundaries."""
    from .extract import extract
    root = ET.fromstring(text)
    expected = {page_key(path): path for path in design.instances}
    diagrams = root.findall("diagram")
    if len(diagrams) != len(expected) or {d.get("id") for d in diagrams} != set(expected):
        raise ValueError("actual hierarchy page set differs")
    cfg = replace(profile("r3"), containers="off", place_mode="flat")
    pages = {}
    for diagram in diagrams:
        path = expected[diagram.get("id")]
        isolated = ET.Element("mxfile")
        isolated.append(deepcopy(diagram))
        sch = _read_page(ET.tostring(isolated, encoding="unicode"))
        c, _ = extract(sch, cfg=cfg, ir="canon")
        _observed_page_interface(sch, c, design.instances[path].ordered_ports)
        pages[path] = (c, sch)
    return pages


def verify_hierarchy_drawio(design, text, *, fidelity_checker=None):
    """Verify saved pages and navigation against the explicit source instance tree.

    This composes local electrical contracts with child-page identity. Hidden
    metadata is never used to manufacture connections or missing pages.
    """
    from defusedxml.ElementTree import fromstring
    from .extract import extract
    from .graph import verify

    root = fromstring(text)
    expected = {page_key(path): path for path in design.instances}
    diagrams = list(root.findall("diagram"))
    ids = [d.get("id") for d in diagrams]
    issues, rows, actual = [], {}, {}
    if len(ids) != len(set(ids)) or set(ids) != set(expected):
        issues.append("HierarchyPageSetMismatch")
    cfg = replace(profile("r3"), containers="off", place_mode="flat")
    for diagram in diagrams:
        key = diagram.get("id")
        if key not in expected:
            continue
        view = design.view(expected[key])
        node = design.instances[expected[key]]
        try:
            ports = json.loads(diagram.get("n2s_ports", "null"))
        except (ValueError, TypeError):
            ports = None
        if ports != list(node.ordered_ports):
            issues.append(f"HierarchyPortOrderMismatch:{key}")
        links = {obj.get("n2s_name"): obj.get("link") for obj in diagram.iter("object")
                 if obj.get("n2s_role") == "device"}
        for name, path in view.visible_instances.items():
            if links.get(name) != "data:page/id," + page_key(path):
                issues.append(f"HierarchyLinkMismatch:{key}:{name}")
        isolated = ET.Element("mxfile")
        isolated.append(deepcopy(diagram))
        page_xml = ET.tostring(isolated, encoding="unicode")
        sch = _read_page(page_xml)
        local_source = _page_circuit(view)
        cert = evaluate(local_source, sch, via_drawio=False, cfg=cfg)
        annotations = [cell for cell in diagram.iter() if cell.get("n2s_annot") == "net"]
        annotation_count = len(annotations)
        annotation = {"status": "not_applicable", "actual_count": annotation_count}
        if annotation_count:
            import math
            from .reverify import reverify
            invalid_geometry = []
            for cell in annotations:
                cells = [cell] if cell.tag == "mxCell" else list(cell.findall("mxCell"))
                geometries = list(cells[0].findall("mxGeometry")) if len(cells) == 1 else []
                try:
                    if len(geometries) != 1:
                        raise ValueError("expected one actual mxCell/mxGeometry")
                    g = geometries[0]
                    values = [float(g.get(k)) for k in ("x", "y", "width", "height")]
                    if not all(math.isfinite(v) for v in values) or min(values[2:]) <= 0:
                        raise ValueError("annotation coordinates must be finite and dimensions positive")
                except (TypeError, ValueError) as exc:
                    invalid_geometry.append({"cell": cell.get("id"), "detail": str(exc)})
            try:
                rv = reverify(page_xml, source=local_source, fmt="drawio")
                counts = rv.lint.get("net_annotations", {})
                annotation = {"status": "passed" if rv.verified and not invalid_geometry and
                              counts.get("n") == counts.get("checked") == annotation_count else "failed",
                              "actual_count": annotation_count, "counts": counts,
                              "invalid_geometry": invalid_geometry,
                              "verified": bool(rv.verified), "lint": rv.lint,
                              "issues": [{"code": i.code, "detail": i.detail,
                                          "severity": i.severity, "ref": i.ref, "cell": i.cell}
                                         for i in rv.issues]}
            except Exception as exc:
                annotation = {"status": "failed", "actual_count": annotation_count,
                              "invalid_geometry": invalid_geometry,
                              "exception": {"type": type(exc).__name__, "detail": str(exc)}}
            cert["verified"] = bool(cert["verified"] and annotation["status"] == "passed")
        cert["annotation_semantics"] = annotation
        for name, child_path in view.visible_instances.items():
            inst = sch.insts.get("dev_" + name)
            if inst is None or tuple(inst.sym.pins) != design.instances[child_path].ordered_ports:
                issues.append(f"HierarchySymbolPortOrderMismatch:{key}:{name}")
        actual[expected[key]], _ = extract(sch, cfg=cfg, ir="canon")
        if fidelity_checker is not None:
            _observed_page_interface(sch, actual[expected[key]], node.ordered_ports)
            boundary = list(actual[expected[key]].ports)
            if undeclared_root(design, expected[key]):
                source_nets = {n.lower() for n in view.circuit.nets()}
                unknown = [n for n in boundary if n.lower() not in source_nets]
                cert["source_interface"] = {"status": "not_declared", "expected": None}
                cert["observed_boundary"] = {"ports": boundary, "unknown_source_nets": unknown,
                                             "provenance": "actual_saved_typed_terminals_only"}
                if unknown:
                    issues.append(f"HierarchyUnknownBoundaryNet:{key}")
            elif tuple(boundary) != node.ordered_ports:
                issues.append(f"HierarchyPhysicalBoundaryMismatch:{key}")
            else:
                cert["source_interface"] = {"status": "passed", "expected": list(node.ordered_ports),
                                             "actual": boundary}
            fidelity = fidelity_checker(_page_circuit(view), actual[expected[key]])
            cert["pin_fidelity"] = fidelity
            cert["verified"] = bool(cert["verified"] and fidelity["status"] == "passed")
        rows[key] = cert
    composed_ok, composition_issues, composed_fidelity = False, [], None
    if not issues and len(rows) == len(expected) and all(r["verified"] for r in rows.values()):
        # These leaves and their pin connectivity come from the saved geometry,
        # not from a fresh expansion of the original design definitions.
        composed = _compose_saved_pages(design, actual)
        result = verify(design.flatten(), composed)
        composed_ok = bool(result.verified)
        if fidelity_checker is not None:
            composed_fidelity = fidelity_checker(design.flatten(), composed)
            composed_ok = composed_ok and composed_fidelity["status"] == "passed"
        composition_issues = [{"code": i.code, "detail": i.detail} for i in result.issues]
    visibility = [r.get("visible_full") for r in rows.values()]
    return {"verification_profile": "named_ordered_pins_full_attributes" if fidelity_checker else "legacy_graph_equivalence_only",
            "pin_fidelity": composed_fidelity,
            "verified": not issues and len(rows) == len(expected) and composed_ok and all(
                r["verified"] for r in rows.values()),
            "composed_output_verified": composed_ok, "composition_issues": composition_issues,
            "visible_full": all(v is not False for v in visibility) if any(v is not None for v in visibility) else None,
            "visibility_na_pages": sum(v is None for v in visibility),
            "issues": issues, "pages": rows}


def _compose_saved_pages(design, actual):
    """Connect already specialized leaf records through actual parent pins.

    Multiplicity is already reflected in each instance page's leaf values;
    reapplying the parent X parameters would count those overrides twice.
    """
    result = deepcopy(actual[()])
    result.devices, result.subckts, result.hierarchy = [], {}, {}

    def visit(path, bindings):
        circuit = actual[path]
        fold = (lambda s: s) if circuit.dialect == "spectre" else (lambda s: s.lower())
        bound = {fold(n): value for n, value in bindings.items()}
        globals_ = {fold(n) for n in circuit.globals}

        def net(n):
            if fold(n) in bound:
                return bound[fold(n)]
            return n if not path or fold(n) in globals_ else "/".join((*path, n))

        children = {name: p for name, p in design.view(path).visible_instances.items()}
        for original in circuit.devices:
            if original.name in children:
                visit(children[original.name], {p: net(n) for p, n in original.pins.items()})
                continue
            dev = deepcopy(original)
            dev.name = "/".join((*path, original.name))
            dev.path = path + tuple(original.name.split("/"))
            dev.pins = {role: net(n) for role, n in original.pins.items()}
            for relation in ("ctrl", "l", "i_branches"):
                if relation not in dev.refs:
                    continue
                def branch(value):
                    parts = tuple(value.split("/")) if isinstance(value, str) else tuple(value)
                    return path + parts
                value = dev.refs[relation]
                dev.refs[relation] = branch(value) if relation == "ctrl" else [branch(v) for v in value]
            if "v_nodes" in dev.refs:
                dev.refs["v_nodes"] = [net(n) for n in dev.refs["v_nodes"]]
            result.devices.append(dev)

    visit((), {})
    return result
