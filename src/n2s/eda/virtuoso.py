"""Offline native Virtuoso backend prototype. No Cadence installation is assumed.

Consumes the same Circuit + Schematic used by draw.io/xschem. The portable JSON
contains semantics separately from geometry. A lab-supplied, explicitly confirmed
master/pin/property mapping is mandatory for an executable SKILL package. Nothing
is silently mapped to analogLib, and no layout is discarded by Spice In.

Native execution/check-save/netlisting are UNVALIDATED until run in the lab.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

from ..semantics import effective_params, raw_refs


class MappingError(ValueError):
    pass


def _text(value):
    return str(getattr(value, "text", value)) if value is not None else ""


def _point(point):
    out = [float(v) for v in point]
    if len(out) != 2 or not all(math.isfinite(v) for v in out):
        raise MappingError(f"Invalid coordinate: {point!r}")
    return out


def cell_ir(circuit, schematic, *, child_cells=None):
    """Make a format-neutral cell record. Hidden attributes do not supply geometry.

    All electrical pins must be drawn explicitly for this first native backend.
    Source provenance/context remain available even when the native tool cannot
    yet represent them. Unsupported mappings stop package compilation.
    """
    child_cells = child_cells or {}
    drawn = {}
    for inst in schematic.devices():
        if inst.dev in drawn:
            raise MappingError(f"Duplicate drawn device: {inst.dev}")
        drawn[inst.dev] = inst
    if set(drawn) != {d.name for d in circuit.devices}:
        raise MappingError("Circuit/drawing device identities differ")
    devices = []
    for dev in circuit.devices:
        inst = drawn[dev.name]
        positions = {inst.pin_map.get(role, role): _point(inst.pin_xy(role)) for role in inst.sym.pins}
        if set(positions) != set(dev.pins):
            raise MappingError(f"{dev.name}: native prototype requires every electrical pin explicitly drawn")
        devices.append(dict(name=dev.name, kind=dev.kind, model=_text(dev.model),
                            pins=dict(dev.pins), pin_positions=positions,
                            params=effective_params(dev), refs=raw_refs(dev),
                            source_params={k: _text(v) for k, v in (dev.params_raw or {}).items()},
                            path=list(dev.path or (dev.name,)),
                            child_cell=child_cells.get(dev.name),
                            drawing_geometry=dict(bbox=list(inst.bbox()), flipH=inst.flipH, flipV=inst.flipV,
                                                  symbol=inst.sym.name),
                            visible_text=inst.label))
    ports = []
    declarations = list(getattr(circuit.interface, "ports", ()) or ())
    for index, port in enumerate(declarations):
        name = port.name
        labels = [i for i in schematic.insts.values() if i.net == name and i.sym.pins]
        if labels:
            inst = sorted(labels, key=lambda i: (i.role != "port", i.id))[0]
            point = inst.pin_xy(next(iter(inst.sym.pins)))
        else:
            points = [d["pin_positions"][r] for d in devices for r, n in d["pins"].items() if n == name]
            if not points:
                raise MappingError(f"No drawn connection for interface {name}")
            point = points[0]
        ports.append(dict(name=name, index=index, direction=port.direction or "inout", point=_point(point)))
    return dict(name=circuit.name, devices=devices, ports=ports,
                globals=sorted(circuit.globals),
                wires=[dict(net=w.net, points=[_point(p) for p in w.pts]) for w in schematic.wires],
                labels=[dict(net=i.net, point=_point(i.pin_xy(next(iter(i.sym.pins)))))
                        for i in schematic.insts.values() if i.net and i.sym.pins and i.role != "device"],
                source_context=dict(params={k: _text(v) for k, v in circuit.params.items()},
                                    models={k: str(v) for k, v in circuit.models.items()},
                                    options=dict(circuit.options), sim_context=dict(circuit.sim_context),
                                    directives=[getattr(s, "text", str(s)) for s in circuit.directives]),
                bounds=list(schematic.bounds()))


def design_ir(cells, *, top, child_cells=None):
    """cells: {cell key: (Circuit, Schematic)}; child_cells: {key: {device: key}}."""
    if top not in cells:
        raise MappingError("Top cell missing")
    result = dict(schema="n2s.native-design.v1", top=top, units="schematic_px_y_down",
                  native_validation="not_run", cells={})
    for key, (circuit, schematic) in cells.items():
        result["cells"][key] = cell_ir(circuit, schematic, child_cells=(child_cells or {}).get(key))
    for cell in result["cells"].values():
        for dev in cell["devices"]:
            if dev["child_cell"] and dev["child_cell"] not in cells:
                raise MappingError(f"Missing child cell {dev['child_cell']}")
    return result


def mapping_template(design):
    masters = {}
    for cell in design["cells"].values():
        for d in cell["devices"]:
            if d["child_cell"]:
                continue
            key = f"{d['kind']}:{d['model']}"
            entry = masters.setdefault(key, dict(confirmed=False, library=None, cell=None, view="symbol",
                model_by_master=d["model"], pins={}, bbox=None, properties={}, cdf_callback=None))
            for role in d["pins"]:
                entry["pins"].setdefault(role, dict(terminal=None, xy=None, access_index=0))
            for key in list(d["params"]) + [f"ref:{r}" for r in d["refs"]]:
                entry["properties"].setdefault(key, dict(name=None, type="string", transform="identity"))
    return dict(schema="n2s.virtuoso-map.v1", confirmed=False, target_library=None,
                coordinate_scale=None, snap_grid=None, masters=masters,
                geometry_policy="measured_local", allow_label_fallback=False,
                pin_master=dict(library=None, cell=None, view="symbol"),
                symbol_pin_master=dict(library=None, cell=None, view=None),
                netlist_procedure=None, context_procedure=None,
                notes="Measure master pins in Virtuoso; preserve W/L/nf/nfin/m separately; supply lab CDF wrapper.")


ORIENTS = {
    "R0": (1, 0, 0, 1), "R90": (0, -1, 1, 0), "R180": (-1, 0, 0, -1), "R270": (0, 1, -1, 0),
    "MX": (1, 0, 0, -1), "MY": (-1, 0, 0, 1), "MXR90": (0, 1, 1, 0), "MYR90": (0, -1, -1, 0),
}


def fit_master(pins, targets, tolerance=1e-7):
    """Exact rigid fit, never a guessed pin order or a placement-destructive import."""
    if not pins or set(pins) != set(targets):
        raise MappingError("Master pin role set differs from source")
    first = next(iter(pins))
    for orient, (a, b, c, d) in ORIENTS.items():
        x, y = pins[first]
        origin = [targets[first][0] - a*x - b*y, targets[first][1] - c*x - d*y]
        if all(abs(origin[0] + a*p[0] + b*p[1] - targets[r][0]) <= tolerance and
               abs(origin[1] + c*p[0] + d*p[1] - targets[r][1]) <= tolerance for r, p in pins.items()):
            return origin, orient
    raise MappingError("PDK pin geometry cannot fit routed pins; an explicit geometry adapter is required")


def _q(s):
    if not str(s).isascii():
        raise MappingError("Native prototype requires ASCII identifiers/property text; no guessed SKILL Unicode encoding")
    return json.dumps(str(s), ensure_ascii=True)


def _pt(p):
    return "list(" + " ".join(format(float(v), ".12g") for v in p) + ")"


def _safe(name, prefix):
    # Lossless stable mapping is recorded, never recovered from a truncated label.
    return prefix + hashlib.sha256(name.encode()).hexdigest()[:20]


def prepare_native_design(design, mapping):
    """Adapt measured masters in an isolated native grid; old rigid mode remains explicit."""
    policy = mapping.get("geometry_policy", "rigid")
    if policy == "rigid":
        return design, None
    if policy != "measured_local":
        raise MappingError(f"Unknown native geometry policy: {policy}")
    from .virtuoso_geometry import adapt_design
    return adapt_design(design, mapping)


def compile_skill(design, mapping):
    prepared, _ = prepare_native_design(design, mapping)
    return _compile_skill_prepared(prepared, mapping)


def _compile_skill_prepared(design, mapping):
    """Validate a lab mapping and emit an executable import script plus expected DB records.

    The script refuses existing cellviews, measures every configured master pin,
    creates native instances/wires/terminals, checks and saves, and dumps actual
    post-schCheck connectivity. Optional lab hooks handle CDF and native netlisting.
    """
    if not mapping.get("confirmed") or not mapping.get("target_library"):
        raise MappingError("An explicitly confirmed laboratory mapping and target library are required")
    scale, grid = mapping.get("coordinate_scale"), mapping.get("snap_grid")
    if not isinstance(scale, (int, float)) or not scale > 0 or not isinstance(grid, (int, float)) or not grid > 0:
        raise MappingError("Positive measured coordinate_scale and snap_grid are required")
    def coord(p):
        p = [p[0] * scale, -p[1] * scale]
        if any(abs(v / grid - round(v / grid)) > 1e-6 for v in p):
            raise MappingError(f"Off-grid routed coordinate {p}")
        return p
    lib = mapping["target_library"]
    cellnames = {key: _safe(key, "n2s_") for key in design["cells"]}
    out = ["; Generated by ANCHOR. Native execution is not certified by Python tests.",
           "; Run in an empty lab library; load n2s_native_support.il first.",
           f"unless(ddGetObj({_q(lib)}) error(\"Target library must exist\\n\"))"]
    expected = []
    namemap = dict(cells=cellnames, instances={}, nets={})
    # Preflight all views before writing any cell. No implicit overwrite of lab work.
    for cellname in cellnames.values():
        for view in ("symbol", "schematic"):
            out.append(f"when(ddGetObj({_q(lib)} {_q(cellname)} {_q(view)}) error(\"Cellview already exists\\n\"))")
    for field in ("pin_master", "symbol_pin_master"):
        spec = mapping.get(field, {})
        if not all(spec.get(k) for k in ("library", "cell", "view")):
            raise MappingError(f"Configure {field}")
        out.append(f"{field}=n2sOpenMaster({_q(spec['library'])} {_q(spec['cell'])} {_q(spec['view'])})")
    symbols = {}
    for key, cell in design["cells"].items():
        context_hook = mapping.get("context_procedure")
        if context_hook and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", context_hook):
            raise MappingError("Context hook must be a laboratory procedure name")
        if set(cell["globals"]) - {"0"} and not context_hook:
            raise MappingError("Declared globals need a laboratory netlisting policy; portable IR preserves them")
        if any(cell.get("source_context", {}).values()) and not context_hook:
            raise MappingError("Deck parameters/models/directives require a lab context adapter; preserved in portable IR")
        symbols[key] = {p["name"]: [0, -index * 4 * grid] for index, p in enumerate(cell["ports"])}
        if key in design.get("native_symbols", {}):
            symbols[key] = design["native_symbols"][key]["pins"]
    # Derive each child symbol's pin geometry from the first actual parent layout.
    # Subsequent references must fit it rigidly, preserving the routed backbone.
    seen_symbols = set()
    for cell in design["cells"].values():
        for dev in cell["devices"]:
            child = dev["child_cell"]
            if child:
                declared = [p["name"] for p in design["cells"][child]["ports"]]
                roles = list(dev["pins"])
                if roles != declared and roles != [f"p{i}" for i in range(len(declared))]:
                    raise MappingError("Parent pin order differs from child declared interface")
            if child and child not in seen_symbols and child not in design.get("native_symbols", {}):
                positions = list(dev["pin_positions"].values())
                ports = design["cells"][child]["ports"]
                if len(positions) != len(ports):
                    raise MappingError("Child symbol/source ordered interface mismatch")
                origin = coord(positions[0])
                symbols[child] = {p["name"]: [coord(xy)[0]-origin[0], coord(xy)[1]-origin[1]]
                                  for p, xy in zip(ports, positions)}
                seen_symbols.add(child)
    # Symbols first so all forward references resolve, including repeated cells.
    for key, cell in design["cells"].items():
        out.append(f"cv=dbOpenCellViewByType({_q(lib)} {_q(cellnames[key])} \"symbol\" \"schematicSymbol\" \"w\")")
        xy = list(symbols[key].values()) or [[0, 0]]
        lo = [min(p[0] for p in xy), min(p[1] for p in xy)-grid]
        hi = [max(p[0] for p in xy)+4*grid, max(p[1] for p in xy)+grid]
        if key in design.get("native_symbols", {}):
            lo = design["native_symbols"][key]["bbox"][:2]
            hi = design["native_symbols"][key]["bbox"][2:]
        out.append(f"dbCreateRect(cv list(\"device\" \"drawing\") list({_pt(lo)} {_pt(hi)}))")
        for port in cell["ports"]:
            direction = {"in": "input", "out": "output", "inout": "inputOutput"}[port["direction"]]
            out.append(f"schCreateSymbolPin(cv symbol_pin_master {_q(port['name'])} {_q(direction)} {_pt(symbols[key][port['name']])} \"R0\")")
        out.append("dbReplaceProp(cv \"n2sOrderedPorts\" \"ilList\" list(" + " ".join(_q(p["name"]) for p in cell["ports"]) + "))")
        out.append("dbSave(cv) dbClose(cv)")
    for key, cell in design["cells"].items():
        cellname = cellnames[key]
        namemap["instances"][key] = {d["name"]: _safe(d["name"], "I") for d in cell["devices"]}
        netnames = {n for d in cell["devices"] for n in d["pins"].values()} | {p["name"] for p in cell["ports"]}
        # Preserve net text, including local VDD/VSS. Never add a global suffix.
        if any(re.search(r"[\s\t\r\n]", n) for n in netnames):
            raise MappingError("Native prototype does not support whitespace in net names")
        namemap["nets"][key] = {n: n for n in netnames}
        out.append(f"cv=dbOpenCellViewByType({_q(lib)} {_q(cellname)} \"schematic\" \"schematic\" \"w\")")
        for dev in cell["devices"]:
            targets = {r: coord(p) for r, p in dev["pin_positions"].items()}
            instance = namemap["instances"][key][dev["name"]]
            child = dev["child_cell"]
            if child:
                childports = design["cells"][child]["ports"]
                roles = list(dev["pins"])
                if len(roles) != len(childports):
                    raise MappingError("Hierarchical interface arity mismatch")
                pins = {r: dict(terminal=p["name"], xy=symbols[child][p["name"]]) for r, p in zip(roles, childports)}
                spec = dict(library=lib, cell=cellnames[child], view="symbol", pins=pins, properties={})
                if child in design.get("native_symbols", {}):
                    spec["bbox"] = design["native_symbols"][child]["bbox"]
                # Instance variants are explicit cells; do not silently reinterpret overrides as CDF values.
                if dev["params"] or dev["refs"]:
                    raise MappingError("Hierarchical overrides require specialized child views before native export")
            else:
                spec = mapping.get("masters", {}).get(f"{dev['kind']}:{dev['model']}")
                if not spec or not spec.get("confirmed") or not all(spec.get(k) for k in ("library", "cell", "view")):
                    raise MappingError(f"Unconfirmed master: {dev['kind']}:{dev['model']}")
                if spec.get("model_by_master") != dev["model"]:
                    raise MappingError("Master/model identity mismatch")
                pins = spec.get("pins", {})
            if set(pins) != set(targets) or any(not p.get("terminal") or p.get("xy") is None for p in pins.values()):
                raise MappingError(f"Incomplete master pin mapping for {dev['name']}")
            if len({p["terminal"] for p in pins.values()}) != len(pins):
                raise MappingError("Two roles cannot map to the same terminal")
            origin, orient = fit_master({r: _point(p["xy"]) for r, p in pins.items()}, targets)
            out.append(f"master=n2sOpenMaster({_q(spec['library'])} {_q(spec['cell'])} {_q(spec['view'])})")
            out.append("n2sAssertTermSet(master list(" + " ".join(_q(p["terminal"]) for p in pins.values()) + "))")
            for pin in pins.values():
                access_index = pin.get("access_index", 0)
                if not isinstance(access_index, int) or isinstance(access_index, bool) or access_index < 0:
                    raise MappingError("Measured pin access_index must be a nonnegative integer")
                out.append(f"n2sAssertPinIndex(master {_q(pin['terminal'])} {access_index} {_pt(pin['xy'])} {grid / 1000})")
            if spec.get("bbox") is not None:
                out.append(f"n2sAssertBBox(master list({_pt(spec['bbox'][:2])} {_pt(spec['bbox'][2:])}) {grid / 1000})")
            out.append(f"inst=dbCreateInst(cv master {_q(instance)} {_pt(origin)} {_q(orient)} 1)")
            values = dict(dev["params"])
            if any(not isinstance(v, str) for v in dev["refs"].values()):
                raise MappingError("Composite control references need a typed lab mapping; not coerced to strings")
            values.update({f"ref:{r}": namemap["instances"][key].get(str(v), str(v)) for r, v in dev["refs"].items()})
            props = spec.get("properties", {})
            if set(props) != set(values):
                raise MappingError(f"Exact parameter/reference map required for {dev['name']}: {sorted(values)}")
            if len({p.get("name") for p in props.values()}) != len(props):
                raise MappingError("Distinct electrical parameters cannot share a CDF property")
            for param, value in values.items():
                prop = props[param]
                if not prop.get("name") or prop.get("transform") != "identity" or prop.get("type") != "string":
                    raise MappingError("Prototype accepts explicit identity string properties only; units/expressions are unchanged")
                if param in {"w", "l", "nf", "nfin", "m"} and prop["name"].lower() in {"w", "l", "nf", "nfin", "m"} - {param}:
                    raise MappingError("W/L/nf/nfin/m are distinct parameters")
                out.append(f"dbReplaceProp(inst {_q(prop['name'])} \"string\" {_q(value)})")
                expected.append([cellname, "PROP", instance, prop["name"], str(value)])
            hook = spec.get("cdf_callback")
            if hook:
                if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", hook):
                    raise MappingError("CDF hook must be a lab-defined procedure name")
                out.append(f"{hook}(inst)")
            for role, net in dev["pins"].items():
                expected.append([cellname, "PIN", instance, pins[role]["terminal"], net])
                expected.append([cellname, "PINXY", instance, pins[role]["terminal"],
                                 format(targets[role][0], ".12g"), format(targets[role][1], ".12g")])
            expected.append([cellname, "MASTER", instance, spec["library"], spec["cell"], spec["view"]])
            out.append(f"n2sRememberProps(inst list({' '.join(_q(p['name']) for p in props.values())}))")
            out.append("n2sRememberPins(inst list(" + " ".join(
                f"list({_q(pin['terminal'])} {pin.get('access_index', 0)})" for pin in pins.values()) + "))")
        for wire in cell["wires"]:
            if len(wire["points"]) < 2:
                raise MappingError("Degenerate wire")
            pts = "list(" + " ".join(_pt(coord(p)) for p in wire["points"]) + ")"
            out.append(f"wire=schCreateWire(cv \"draw\" \"direct\" {pts} {grid} {grid} 0)")
            # All wire names are explicit; schCheck still derives actual connectivity.
            if wire["net"]:
                out.append(f"schCreateWireLabel(cv car(wire) {_pt(coord(wire['points'][0]))} {_q(wire['net'])} \"lowerLeft\" \"R0\" \"stick\" {grid * 2} nil)")
        # Adapted wires already carry all explicit net labels. Adding arbitrary
        # one-grid stubs here would evade the adapter's short-circuit audit.
        for label in ([] if design.get("native_geometry") else cell["labels"]):
            # Label an existing connection with a native wire stub; no global symbol inference.
            p = coord(label["point"])
            q = [p[0] + grid, p[1]]
            out.append(f"wire=schCreateWire(cv \"draw\" \"direct\" list({_pt(p)} {_pt(q)}) {grid} {grid} 0)")
            out.append(f"schCreateWireLabel(cv car(wire) {_pt(p)} {_q(label['net'])} \"lowerLeft\" \"R0\" \"stick\" {grid * 2} nil)")
        for port in cell["ports"]:
            direction = {"in": "input", "out": "output", "inout": "inputOutput"}[port["direction"]]
            out.append(f"schCreatePin(cv pin_master {_q(port['name'])} {_q(direction)} nil {_pt(coord(port['point']))} \"R0\")")
            expected.append([cellname, "PORT", port["name"], direction, port["name"]])
        if mapping.get("context_procedure"):
            out.append("unless(boundp('n2sPackageDir) error(\"Set n2sPackageDir to the exported package directory\\n\"))")
            out.append(f"{mapping['context_procedure']}(cv {_q(key)} n2sPackageDir)")
        out.append("schCheck(cv) dbSave(cv) n2sDumpCell(cv)")
        hook = mapping.get("netlist_procedure")
        if hook:
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", hook):
                raise MappingError("Netlist hook must be a lab-defined procedure name")
            out.append(f"{hook}(cv)")
        out.append("dbClose(cv)")
    return "\n".join(out) + "\n", expected, namemap


def compare_native_dump(expected, actual_text):
    """Actual dump is produced AFTER native schCheck, never from input metadata.

    This is a DB incidence/property gate, NOT simulator/model equivalence or an
    independent netlist roundtrip. Those require the laboratory netlister.
    """
    from collections import Counter
    def normalized(row):
        row = list(map(str, row))
        if len(row) == 6 and row[1] == "PINXY":
            try:
                row[4:] = [format(float(v), ".9g") for v in row[4:]]
            except ValueError:
                pass
        return tuple(row)
    want = Counter(normalized(row) for row in expected)
    got = Counter(normalized(line.split("\t")) for line in actual_text.splitlines() if line)
    return dict(db_contract_ok=got == want, missing=[list(x) for x in (want-got).elements()],
                unexpected=[list(x) for x in (got-want).elements()], native_netlist_verified=False)


def write_package(design, directory, mapping=None):
    directory = Path(directory)
    if (directory / "status.json").exists() or (directory / "import.il").exists():
        raise MappingError("Choose a fresh package directory to avoid stale native scripts or evidence")
    directory.mkdir(parents=True, exist_ok=True)
    def save(name, value):
        (directory / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    save("design.json", design)
    save("source_context.json", {key: dict(cell.get("source_context", {}), globals=cell.get("globals", []),
                                          ordered_ports=cell["ports"]) for key, cell in design["cells"].items()})
    save("mapping.template.json", mapping_template(design))
    support = Path(__file__).with_name("n2s_native_support.il")
    (directory / support.name).write_text(support.read_text(encoding="utf-8"), encoding="utf-8")
    status = dict(native_execution="not_run", native_netlist_verified=False,
                  mapping="required" if mapping is None else "compiled", executable=False)
    if mapping is not None:
        try:
            prepared, adaptation = prepare_native_design(design, mapping)
            script, expected, names = _compile_skill_prepared(prepared, mapping)
        except MappingError as exc:
            status.update(mapping="rejected", error=str(exc))
            save("status.json", status)
            raise
        (directory / "import.il").write_text(script, encoding="utf-8")
        save("mapping.json", mapping)
        save("expected_db.json", expected)
        save("name_map.json", names)
        save("netlist_request.json", dict(top_cell=names["cells"][design["top"]],
            cells={key: dict(native_cell=names["cells"][key], ordered_ports=[p["name"] for p in c["ports"]])
                   for key, c in design["cells"].items()},
            source_context="source_context.json", instance_name_map="name_map.json",
            procedure=mapping.get("netlist_procedure"), native_execution="not_run"))
        if adaptation is not None:
            save("adapted_design.json", prepared)
            save("geometry_audit.json", adaptation)
        status["executable"] = True
    save("status.json", status)
    return status
