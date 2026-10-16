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
            node = self.design.instances[page.instance_path]
            rows.append({"key": page.key, "path": list(page.instance_path), "cell": page.cell_name,
                         "ordered_ports": list(node.ordered_ports), "port_map": node.port_map,
                         "raw_overrides": node.raw_overrides, "effective_params": node.effective_params,
                         "child_pages": page.child_pages, "verified": page.certificate.get("verified", False),
                         "visible_full": page.certificate.get("visible_full", False)})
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
    c.meta["definition_pages"] = {name: page_key(path) for name, path in view.visible_instances.items()}
    return c


def render_hierarchy(design, *, time_limit=1.0, max_pages=64, bulk_rule=None):
    """Render each explicit instance scope; repeated environments reuse geometry.

    No LLM calls or benchmark configuration changes. A bounded two-seed attempt
    is followed by the existing label representation if routing is infeasible.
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
        key = page_key(path)
        pages[key] = HierarchyPage(key, path, node.cell, c, sch,
                                  {name: page_key(p) for name, p in view.visible_instances.items()}, certificate)
    return HierarchyBundle(design, pages)


def verify_hierarchy_drawio(design, text):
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
        sch = _read_page(ET.tostring(isolated, encoding="unicode"))
        cert = evaluate(_page_circuit(view), sch, via_drawio=False, cfg=cfg)
        for name, child_path in view.visible_instances.items():
            inst = sch.insts.get("dev_" + name)
            if inst is None or tuple(inst.sym.pins) != design.instances[child_path].ordered_ports:
                issues.append(f"HierarchySymbolPortOrderMismatch:{key}:{name}")
        actual[expected[key]], _ = extract(sch, cfg=cfg, ir="canon")
        rows[key] = cert
    composed_ok, composition_issues = False, []
    if not issues and len(rows) == len(expected) and all(r["verified"] for r in rows.values()):
        # These leaves and their pin connectivity come from the saved geometry,
        # not from a fresh expansion of the original design definitions.
        result = verify(design.flatten(), _compose_saved_pages(design, actual))
        composed_ok = bool(result.verified)
        composition_issues = [{"code": i.code, "detail": i.detail} for i in result.issues]
    visibility = [r.get("visible_full") for r in rows.values()]
    return {"verified": not issues and len(rows) == len(expected) and composed_ok and all(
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
