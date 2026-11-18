# Portions adapted from virtuoso-bridge-lite (https://github.com/Arcadia-1/virtuoso-bridge-lite), src/virtuoso_bridge/virtuoso/schematic/manifest.py (manifest/process-map contracts and preflight rules), MIT License, Copyright (c) 2025-2026 Zhishuai Zhang, Xintian Li, Nan Sun, Lu Jie.
"""Virtuoso handoff: our drawing as a virtuoso-bridge exact-geometry schematic manifest (offline part).

We have no Virtuoso. The real-environment import is done by virtuoso-bridge-lite's
`client.schematic.import_manifest(source, process_map, verify=True, validate_masters=True)`: it stages the cell,
checks and verifies it twice, then installs it with backup/rollback and reads it back. This module produces its input:

  to_manifest(drawing, circuit, cell)      -> {"schema": "virtuoso-bridge-exact-schematic-v1", "circuits": [...]}
  process_map_template(drawing_or_kinds)   -> {"schema": "virtuoso-bridge-process-map-v1", ...} with our house symbols'
                                              pin offsets and REPLACE_WITH_* placeholders for the PDK cells (never
                                              guessed: import_manifest(validate_masters=True) probes the live masters)
  preflight(manifest, process_map)         -> list of problems (structural rules of the VB contract, re-stated)

Geometry: source coordinates x right, y down (our IR convention). Every wire becomes a route from an endpoint to
endpoints/bends; an endpoint is a device pin (instance), a port occurrence or a junction; wire ends on wire interiors
and label points become explicit junctions, so no connection relies on coincidence.
"""
from __future__ import annotations

import math

from ..drawing import Drawing
from ..netlist import Circuit

MANIFEST_SCHEMA = "virtuoso-bridge-exact-schematic-v1"
PROCESS_MAP_SCHEMA = "virtuoso-bridge-process-map-v1"
CLASS = {"nmos": "mos", "pmos": "mos", "npn": "npn", "pnp": "pnp", "njfet": "njfet", "pjfet": "pjfet",
         "res": "resistor", "cap": "capacitor", "ind": "inductor", "diode": "diode", "vsrc": "vsource",
         "isrc": "isource", "vcvs": "vcvs", "vccs": "vccs", "cccs": "cccs", "ccvs": "ccvs", "switch": "switch"}
TOL = 1e-6


def device_key(kind: str, model: str = "") -> str:
    """Process-map key: VB uses `kind` for MOS and `deviceClass` otherwise; blocks map by their cell name."""
    if kind in ("nmos", "pmos"):
        return kind
    if kind == "subckt":
        return f"cell:{model}"
    return CLASS.get(kind, kind)


def _pt(x, y) -> dict:
    return {"x": round(float(x), 6), "y": round(float(y), 6)}


def to_manifest(dr: Drawing, circuit: Circuit, cell: str) -> dict:
    nets = sorted(dr.nets() | {lab.net for lab in dr.labels if lab.net} | set(circuit.ports or []))
    instances, pin_at = [], {}
    for d in dr.devices.values():
        kind = d.kind
        cls = "mos" if kind in ("nmos", "pmos") else (CLASS.get(kind) or ("block" if kind == "subckt" else kind))
        cx, cy = d.center()
        inst = {"id": f"src-{d.name}", "reference": d.name, "deviceClass": cls,
                "kind": kind if kind != "subckt" else (d.model or "block"),
                "sourceTarget": d.model or kind, "sourcePosition": _pt(cx, cy),
                "sourceTransform": {"rotation": int(d.rot) % 360, "mirror": "horizontal" if d.mirror else "none"},
                "nodes": [{"sourcePinName": r.upper(), "pinName": r.upper(), "netName": p.net}
                          for r, p in d.pins.items() if p.net],
                "sourceParameters": {k: str(v) for k, v in (d.params or {}).items()}}
        instances.append(inst)
        for r, p in d.pins.items():
            pin_at[(round(p.x, 6), round(p.y, 6), p.net)] = {"kind": "instance", "instanceId": inst["id"],
                                                             "pinName": r.upper()}
    ports, occ = [], []
    declared = list(circuit.ports or [])
    seen_ports = set()
    k = 0
    for lab in dr.labels:
        if lab.kind != "port" or not lab.net:
            continue
        k += 1
        occ.append({"occurrenceId": f"P{k}", "name": lab.net, "netName": lab.net,
                    "direction": lab.direction or "inout", "sourceSymbolId": "port",
                    "sourcePosition": _pt(lab.x, lab.y), "sourceTransform": {"rotation": 0, "mirror": "none"}})
        pin_at[(round(lab.x, 6), round(lab.y, 6), lab.net)] = {"kind": "port", "instanceId": f"P{k}",
                                                               "pinName": lab.net}
        seen_ports.add(lab.net)
    for p in declared + sorted(seen_ports - set(declared)):
        if p and p in nets:
            ports.append({"name": p, "netName": p, "direction": "inout"})
    junctions, jat = [], {}

    def junction(x, y, net):
        key = (round(x, 6), round(y, 6), net)
        if key not in jat:
            jid = f"J{len(junctions) + 1}"
            junctions.append({"id": jid, "netName": net, "sourcePosition": _pt(x, y)})
            jat[key] = jid
        return {"kind": "junction", "junctionId": jat[key]}

    for x, y, n in dr.junctions:
        junction(x, y, n)
    for lab in dr.labels:                      # label / marker connection points: explicit junctions
        if lab.kind != "port" and lab.net:
            junction(lab.x, lab.y, lab.net)

    def endpoint(x, y, net):
        key = (round(x, 6), round(y, 6), net)
        e = pin_at.get(key)
        if e is None and key in jat:
            e = {"kind": "junction", "junctionId": jat[key]}
        if e is None:
            e = junction(x, y, net)
        return {**e, "sourcePoint": _pt(x, y)}

    routes = []
    for i, w in enumerate(dr.wires):
        pts = [p for j, p in enumerate(w.pts) if j == 0 or math.dist(p, w.pts[j - 1]) > TOL]
        if len(pts) < 2:
            continue
        steps = [{"kind": "bend", "position": _pt(*p)} for p in pts[1:-1]]
        steps.append(endpoint(*pts[-1], w.net))
        routes.append({"id": f"R{i + 1}", "netName": w.net, "start": endpoint(*pts[0], w.net), "steps": steps})
    x0, y0, x1, y1 = dr.bounds()
    return {"schema": MANIFEST_SCHEMA, "generator": "n2s round 7 (src/n2s/io/vb_manifest.py)",
            "circuits": [{"cellName": cell, "instances": instances, "ports": ports, "nets": nets,
                          "sourceGeometry": {"coordinateSystem": "source coordinates: x right, y down",
                                             "bounds": {"minX": x0, "minY": y0, "maxX": x1, "maxY": y1},
                                             "portOccurrences": occ, "junctions": junctions, "contacts": [],
                                             "routes": routes, "localBulkLabels": [], "localBulkShorts": [],
                                             "annotationStubs": []}}]}


def process_map_template(dr: Drawing, *, grid: float = 10.0, process: str = "REPLACE_WITH_PROCESS") -> dict:
    """Template with one entry per device key of the drawing. pinOffsets are OUR symbol's pin offsets from the
    device centre in grid steps (the geometry the drawing was made with); the lab replaces library/cell with the PDK
    masters and lets import_manifest(validate_masters=True) check the live offsets - nothing is guessed."""
    devices = {}
    for d in dr.devices.values():
        key = device_key(d.kind, d.model)
        if key in devices:
            continue
        cx, cy = d.center()
        offs = {}
        for r, p in d.pins.items():
            # unrotated offsets: undo the device's own rotation/mirror is not needed for a template; record as drawn
            offs[r.upper()] = [round((p.x - cx) / grid, 6), round((p.y - cy) / grid, 6)]
        devices[key] = {"library": "REPLACE_WITH_PDK_LIBRARY", "cell": f"REPLACE_WITH_{key.upper()}_CELL",
                        "view": "symbol", "pinMap": {r: r for r in offs}, "pinOffsets": offs,
                        "parameterMap": {k: k for k in (d.params or {}) if k not in ("value",)},
                        "note": "pin offsets of the n2s drawing; replace with the PDK master's (validate_masters)"}
    return {"schema": PROCESS_MAP_SCHEMA, "gridUnit": 0.0625, "sourceScaleInGridUnits": round(1.0 / grid, 6),
            "originInGridUnits": [0, 0], "localLabelStubInGridUnits": 4,
            "processes": {process: {"outputLibrary": "REPLACE_WITH_WRITABLE_LIBRARY", "devices": devices}}}


def preflight(manifest: dict, process_map: dict | None = None) -> list:
    """Structural rules of the VB source contract (re-stated): schema id, unique ids/references, known nets,
    rotations in 90-degree steps, every endpoint resolves on the route's net, every device key has a process-map
    entry with offsets for every node pin."""
    out = []
    if manifest.get("schema") != MANIFEST_SCHEMA:
        out.append(f"schema must be {MANIFEST_SCHEMA}")
    for c in manifest.get("circuits", []):
        nets = set(c.get("nets", []))
        ids, refs = set(), set()
        terms = set()
        for inst in c.get("instances", []):
            if inst["id"] in ids or inst["reference"] in refs:
                out.append(f"duplicate instance {inst['id']}")
            ids.add(inst["id"])
            refs.add(inst["reference"])
            if int(inst["sourceTransform"]["rotation"]) % 90:
                out.append(f"{inst['id']}: rotation not a multiple of 90")
            pins = set()
            for nd in inst["nodes"]:
                if nd["netName"] not in nets:
                    out.append(f"{inst['id']}: unknown net {nd['netName']}")
                if nd["pinName"] in pins:
                    out.append(f"{inst['id']}: duplicate pin {nd['pinName']}")
                pins.add(nd["pinName"])
                terms.add((inst["id"], nd["pinName"], nd["netName"]))
        g = c["sourceGeometry"]
        occ = {o["occurrenceId"]: o["netName"] for o in g.get("portOccurrences", [])}
        jn = {j["id"]: j["netName"] for j in g.get("junctions", [])}

        def chk(e, net, where):
            if e["kind"] == "junction":
                if jn.get(e.get("junctionId")) != net:
                    out.append(f"{where}: junction {e.get('junctionId')} not on {net}")
            elif e["kind"] == "port":
                if occ.get(e.get("instanceId")) != net:
                    out.append(f"{where}: port occurrence {e.get('instanceId')} not on {net}")
            elif e["kind"] == "instance":
                if (e.get("instanceId"), e.get("pinName"), net) not in terms:
                    out.append(f"{where}: {e.get('instanceId')}.{e.get('pinName')} not on {net}")
            else:
                out.append(f"{where}: bad endpoint kind {e['kind']}")

        for r in g.get("routes", []):
            if r["netName"] not in nets:
                out.append(f"{r['id']}: unknown net")
            chk(r["start"], r["netName"], f"{r['id']}.start")
            for s in r["steps"]:
                if s.get("kind") != "bend":
                    chk(s, r["netName"], f"{r['id']}.step")
        if process_map is not None:
            devs = {}
            for proc in process_map.get("processes", {}).values():
                devs.update(proc.get("devices", {}))
            for inst in c.get("instances", []):
                key = inst["kind"] if inst["deviceClass"] == "mos" else (
                    f"cell:{inst['kind']}" if inst["deviceClass"] == "block" else inst["deviceClass"])
                m = devs.get(key)
                if m is None:
                    out.append(f"{inst['id']}: no process-map entry {key}")
                    continue
                for nd in inst["nodes"]:
                    if nd["pinName"] not in (m.get("pinOffsets") or {}):
                        out.append(f"{inst['id']}: process map {key} lacks pin offset {nd['pinName']}")
    return out
