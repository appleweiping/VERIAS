"""Round-6 reference annotations (official figures transcribed by agents) -> Drawing IR (approximate geometry).

The annotation (data/r6_bench/<pair>/reference_annotation.json, spec in data/r6_bench/ANNOTATION_SPEC.md) gives,
per netlist device, the glyph centre and box in figure pixels, the gate/base side and the source/emitter direction;
per port its side and anchor; per net whether it is drawn as a wire or joined by labels; mirror pairs and groups.

Wires are not annotated, so the Drawing has devices, pins (synthesised on the glyph box from gate side and source
direction) and port labels only; `meta['label_nets']` carries the annotated label decisions and
`meta['approximate'] = True` marks the reference so wire-level metrics are skipped.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..drawing import DDevice, DLabel, DPin, Drawing

_SIDE = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1), "up": (0, -1), "down": (0, 1)}
CTRL = {"nmos": "g", "pmos": "g", "npn": "b", "pnp": "b"}
SRC = {"nmos": "s", "pmos": "s", "npn": "e", "pnp": "e"}
DRN = {"nmos": "d", "pmos": "d", "npn": "c", "pnp": "c"}


def _edge(bbox, side):
    x0, y0, x1, y1 = bbox
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    dx, dy = _SIDE[side]
    return (cx + dx * (x1 - x0) / 2.0, cy + dy * (y1 - y0) / 2.0)


def _pins_for(dev: dict, kind: str, nets: dict) -> dict[str, DPin]:
    bbox = dev.get("bbox") or [dev["center"][0] - 20, dev["center"][1] - 20, dev["center"][0] + 20, dev["center"][1] + 20]
    pins: dict[str, DPin] = {}
    if kind in CTRL and dev.get("gate_side") in _SIDE:
        g = dev["gate_side"]
        st = dev.get("source_toward")
        if st not in _SIDE:  # default: channel perpendicular to the gate
            st = "down" if g in ("left", "right") else "right"
        opp = {"up": "down", "down": "up", "left": "right", "right": "left", "top": "bottom", "bottom": "top"}[st]
        for role, side in ((CTRL[kind], g), (SRC[kind], st), (DRN[kind], opp)):
            x, y = _edge(bbox, side)
            pins[role] = DPin(role, x, y, nets.get(role, ""))
        if "b" in nets and kind in ("nmos", "pmos"):
            x, y = _edge(bbox, {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}[g])
            pins["b"] = DPin("b", x, y, nets["b"])
        return pins
    roles = list(nets)
    if len(roles) == 2:
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        sides = ("top", "bottom") if h >= w else ("left", "right")
        for role, side in zip(roles, sides):
            x, y = _edge(bbox, side)
            pins[role] = DPin(role, x, y, nets[role])
        return pins
    cx, cy = dev["center"]
    for role in roles:  # unknown geometry: all pins at the centre (placement metrics only)
        pins[role] = DPin(role, float(cx), float(cy), nets[role])
    return pins


def read_annotation(path: str | Path, circuit) -> Drawing:
    """Annotation JSON + the pair's parsed input circuit (round-2 netlist.Circuit, flattened) -> Drawing."""
    a = json.loads(Path(path).read_text())
    by = {d.name.lower(): d for d in circuit.devices}
    dr = Drawing(name=a.get("circuit", ""), unit=10.0,
                 meta={"source": "r6_annotation", "approximate": True, "image": a.get("image"),
                       "image_px": a.get("image_px")})
    for dev in a.get("devices", []):
        name = (dev.get("netlist_name") or "").lower()
        cd = by.get(name)
        if cd is None or not dev.get("center"):
            continue
        nets = dict(cd.pins)
        bbox = tuple(float(v) for v in dev["bbox"]) if dev.get("bbox") else None
        dr.devices[cd.name] = DDevice(
            name=cd.name, kind=cd.kind, x=float(dev["center"][0]), y=float(dev["center"][1]),
            pins=_pins_for(dev, cd.kind, nets), bbox=bbox, model=cd.model, params=dict(cd.params),
            symbol=dev.get("glyph", ""))
    absorbed = {}
    for s in a.get("abstract_symbols", []) or []:
        for n in s.get("netlist_devices", []) or []:
            absorbed[n.lower()] = s.get("id")
    for p in a.get("ports", []) or []:
        if p.get("anchor"):
            dr.labels.append(DLabel(p.get("net", ""), float(p["anchor"][0]), float(p["anchor"][1]), "port",
                                    p.get("net", ""), ""))
    label_nets = sorted({n.get("net") for n in a.get("net_presentation", []) or []
                         if n.get("style") in ("label_only", "split_wire_and_labels") and n.get("net")})
    port_sides = {p.get("net"): p.get("side") for p in a.get("ports", []) or [] if p.get("net")}
    dr.meta.update({
        "label_nets": label_nets, "port_sides": port_sides,
        "symmetry": a.get("symmetry", []), "groups": a.get("groups", []),
        "absorbed": absorbed, "rails": a.get("rails", []),
        "coverage": len(dr.devices) / max(1, len(circuit.devices)),
    })
    return dr
