"""Editor-neutral drawing IR (round 7).

One representation for every drawing we compare or produce:
  * official drawings (analog-canvas Gallery redraws of dataset figures, LTspice `.asc`, xschem `.sch`),
  * our engine's output (round-2 `schematic.Schematic`, see `from_schematic`),
  * baselines.

Conventions
  * Screen coordinates: x to the right, **y down**. Units are the source editor's units; `unit` records one grid
    step in those units (analog-canvas 10, xschem 10, LTspice 16, round-2 px 10). Metrics normalise by device pitch,
    so units never need converting for comparison.
  * A device keeps its symbol origin, rotation (clockwise degrees in screen coordinates) and mirror only for
    provenance. Everything a metric needs is symbol-independent: the **absolute position of each pin** (role-named
    as in `netlist.PIN_ROLES`: d g s b / c b e / p n / a k ...) and an optional ink bounding box.
  * Wires are axis-aligned or diagonal polylines labelled with their net. Junction dots are explicit.
  * Labels: `net` (a net label / name tag), `power` (supply marker), `ground` (ground marker), `port` (I/O pin).
  * Couplings: mutual-inductance statements (SPICE K cards) drawn as annotations: a name, the coupled inductors and
    the coefficient text, at an annotation point. They have no pins, take no part in connectivity, and are not part
    of `bounds()` (annotation text placed next to the drawing, like a SPICE directive).
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field

Point = tuple[float, float]


@dataclass
class DPin:
    role: str
    x: float
    y: float
    net: str = ""


@dataclass
class DDevice:
    name: str
    kind: str                                   # netlist kind: nmos pmos npn pnp res cap ind diode vsrc isrc ... subckt
    x: float = 0.0                              # symbol origin (editor-specific, provenance only)
    y: float = 0.0
    rot: int = 0                                # 0/90/180/270 clockwise
    mirror: bool = False                        # horizontal mirror applied after rotation
    pins: dict[str, DPin] = field(default_factory=dict)
    bbox: tuple[float, float, float, float] | None = None   # ink box (x0, y0, x1, y1)
    model: str = ""
    params: dict = field(default_factory=dict)
    symbol: str = ""                            # source symbol name (provenance)

    def center(self) -> Point:
        """Ink-box centre if known, else the pin centroid (symbol-independent anchor for placement metrics)."""
        if self.bbox:
            x0, y0, x1, y1 = self.bbox
            return ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        if self.pins:
            xs = [p.x for p in self.pins.values()]
            ys = [p.y for p in self.pins.values()]
            return (sum(xs) / len(xs), sum(ys) / len(ys))
        return (self.x, self.y)

    def nets(self) -> dict[str, str]:
        return {r: p.net for r, p in self.pins.items()}


@dataclass
class DWire:
    net: str
    pts: list[Point]


@dataclass
class DLabel:
    net: str
    x: float                                    # connection point of the label / marker
    y: float
    kind: str = "net"                           # net | power | ground | port
    text: str = ""
    direction: str = ""                         # port direction: in | out | inout ('' if unknown)


@dataclass
class DCoupling:
    name: str                                   # K12
    inductors: list[str] = field(default_factory=list)   # the coupled inductors (2 or more), as written
    value: str = ""                             # coupling coefficient, text verbatim ('1', '{k}')
    x: float = 0.0                              # annotation origin
    y: float = 0.0


@dataclass
class Drawing:
    name: str
    devices: dict[str, DDevice] = field(default_factory=dict)
    wires: list[DWire] = field(default_factory=list)
    junctions: list[tuple[float, float, str]] = field(default_factory=list)   # (x, y, net)
    labels: list[DLabel] = field(default_factory=list)
    unit: float = 10.0
    meta: dict = field(default_factory=dict)
    couplings: list[DCoupling] = field(default_factory=list)

    # ---------------------------------------------------------------- serialization
    def to_dict(self) -> dict:
        out = {
            "name": self.name,
            "unit": self.unit,
            "meta": self.meta,
            "devices": [asdict(d) for d in self.devices.values()],
            "wires": [asdict(w) for w in self.wires],
            "junctions": [list(j) for j in self.junctions],
            "labels": [asdict(lab) for lab in self.labels],
        }
        if self.couplings:                       # only when present: drawings without couplings serialise as before
            out["couplings"] = [asdict(k) for k in self.couplings]
        return out

    def to_json(self, **kw) -> str:
        return json.dumps(self.to_dict(), **kw)

    @classmethod
    def from_dict(cls, d: dict) -> "Drawing":
        devs = {}
        for dd in d.get("devices", []):
            pins = {r: DPin(**p) for r, p in (dd.get("pins") or {}).items()}
            bbox = tuple(dd["bbox"]) if dd.get("bbox") else None
            devs[dd["name"]] = DDevice(**{**dd, "pins": pins, "bbox": bbox})
        return cls(
            name=d.get("name", ""),
            devices=devs,
            wires=[DWire(w["net"], [tuple(p) for p in w["pts"]]) for w in d.get("wires", [])],
            junctions=[tuple(j) for j in d.get("junctions", [])],
            labels=[DLabel(**lab) for lab in d.get("labels", [])],
            unit=d.get("unit", 10.0),
            meta=d.get("meta", {}),
            couplings=[DCoupling(**{**k, "inductors": list(k.get("inductors") or [])})
                       for k in d.get("couplings", [])],
        )

    @classmethod
    def from_json(cls, s: str) -> "Drawing":
        return cls.from_dict(json.loads(s))

    # ---------------------------------------------------------------- queries
    def nets(self) -> set[str]:
        out = set()
        for d in self.devices.values():
            out.update(p.net for p in d.pins.values() if p.net)
        return out

    def net_pins(self) -> dict[str, list[tuple[str, str]]]:
        """net -> [(device, role)]"""
        out: dict[str, list[tuple[str, str]]] = {}
        for d in self.devices.values():
            for r, p in d.pins.items():
                if p.net:
                    out.setdefault(p.net, []).append((d.name, r))
        return out

    def to_circuit(self):
        """The drawing's own connectivity as a `netlist.Circuit` (device pins -> nets; ports from port labels;
        coupling annotations -> couplings)."""
        from .netlist import Circuit, Coupling, Device

        devs = [Device(d.name, d.kind, {r: p.net for r, p in d.pins.items()}, d.model, dict(d.params))
                for d in self.devices.values()]
        ports = sorted({lab.net for lab in self.labels if lab.kind == "port" and lab.net})
        return Circuit(self.name, devs, ports,
                       couplings=[Coupling(k.name, tuple(k.inductors), k.value) for k in self.couplings])

    def bounds(self) -> tuple[float, float, float, float]:
        xs: list[float] = []
        ys: list[float] = []
        for d in self.devices.values():
            if d.bbox:
                xs += [d.bbox[0], d.bbox[2]]
                ys += [d.bbox[1], d.bbox[3]]
            for p in d.pins.values():
                xs.append(p.x)
                ys.append(p.y)
        for w in self.wires:
            for x, y in w.pts:
                xs.append(x)
                ys.append(y)
        for lab in self.labels:
            xs.append(lab.x)
            ys.append(lab.y)
        if not xs:
            return (0.0, 0.0, 0.0, 0.0)
        return (min(xs), min(ys), max(xs), max(ys))


# ============================================================================ geometry helpers
def transform(px: float, py: float, rot: int, mirror: bool) -> Point:
    """Local pin offset -> offset in screen coordinates: rotate clockwise by `rot`, then mirror horizontally."""
    r = rot % 360
    if r == 0:
        x, y = px, py
    elif r == 90:
        x, y = -py, px
    elif r == 180:
        x, y = -px, -py
    elif r == 270:
        x, y = py, -px
    else:  # non-orthogonal: general rotation
        a = math.radians(r)
        x, y = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
    if mirror:
        x = -x
    return (x, y)


def _on_segment(p: Point, a: Point, b: Point, tol: float) -> bool:
    (x, y), (x0, y0), (x1, y1) = p, a, b
    if min(x0, x1) - tol <= x <= max(x0, x1) + tol and min(y0, y1) - tol <= y <= max(y0, y1) + tol:
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy)
        if n < 1e-12:
            return math.hypot(x - x0, y - y0) <= tol
        return abs((x - x0) * dy - (y - y0) * dx) / n <= tol
    return False


def net_components(dr: Drawing, tol: float | None = None) -> dict[str, int]:
    """Number of visually connected pieces of every net.

    Pieces are joined by wires (a pin, junction, wire end or label point touching a wire segment, or two such points
    coinciding). A net drawn with one wire tree has 1 piece; a net joined only by matching names (net labels, power
    or ground markers) has as many pieces as there are separately wired groups of its pins. Markers and labels are
    not counted as pieces themselves; only device pins are.
    """
    tol = dr.unit * 0.25 if tol is None else tol
    parent: dict = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    by_net: dict[str, list] = {}
    for d in dr.devices.values():
        for r, p in d.pins.items():
            if p.net:
                by_net.setdefault(p.net, []).append((("pin", d.name, r), (p.x, p.y)))
    seg_by_net: dict[str, list] = {}
    for i, w in enumerate(dr.wires):
        for k in range(len(w.pts) - 1):
            seg_by_net.setdefault(w.net, []).append((("wire", i), w.pts[k], w.pts[k + 1]))
        for k, pt in enumerate(w.pts):
            by_net.setdefault(w.net, []).append((("wire", i), pt))
    for j, (x, y, n) in enumerate(dr.junctions):
        by_net.setdefault(n, []).append((("junc", j), (x, y)))

    result: dict[str, int] = {}
    for net, pts in by_net.items():
        segs = seg_by_net.get(net, [])
        for key, pt in pts:
            find(key)
            for skey, a, b in segs:
                if _on_segment(pt, a, b, tol):
                    union(key, skey)
        # coincident points
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                (ka, pa), (kb, pb) = pts[i], pts[j]
                if abs(pa[0] - pb[0]) <= tol and abs(pa[1] - pb[1]) <= tol:
                    union(ka, kb)
        roots = {find(k) for k, _ in pts if k[0] == "pin"}
        if roots:
            result[net] = len(roots)
    return result


def label_nets(dr: Drawing) -> set[str]:
    """Nets the drawing joins by name rather than by one wire tree: more than one wired piece, and at least one net
    label, power/ground marker or port on the net. (Supply and ground markers count: a net drawn with one marker per
    piece is a label net in the same sense.)"""
    comps = net_components(dr)
    named = {lab.net for lab in dr.labels if lab.net}
    return {n for n, c in comps.items() if c > 1 and n in named}


def orientation_descriptor(dev: DDevice) -> dict:
    """Symbol-independent orientation of a device, from its pin positions.

    MOS:  gate side ('L'/'R' of the channel) and drain direction ('U'/'D' relative to source).
    BJT:  base side and collector direction relative to emitter.
    Two-terminal: axis ('V'/'H') and, for polar parts (diode, sources), which pin is up/left.
    """
    P = dev.pins
    cx, cy = dev.center()

    def side(role):
        p = P.get(role)
        return None if p is None else ("L" if p.x < cx else "R")

    def updown(a, b):
        pa, pb = P.get(a), P.get(b)
        if pa is None or pb is None:
            return None
        return "U" if pa.y < pb.y else ("D" if pa.y > pb.y else ("Lf" if pa.x < pb.x else "Rt"))

    k = dev.kind
    if k in ("nmos", "pmos"):
        return {"gate": side("g"), "drain": updown("d", "s")}
    if k in ("npn", "pnp"):
        return {"gate": side("b"), "drain": updown("c", "e")}
    two = [r for r in ("p", "n", "a", "k") if r in P]
    if len(P) == 2 and len(two) == 2:
        a, b = P[two[0]], P[two[1]]
        axis = "V" if abs(a.y - b.y) >= abs(a.x - b.x) else "H"
        first = (two[0] if (a.y < b.y if axis == "V" else a.x < b.x) else two[1])
        return {"axis": axis, "first": first}
    return {}


# ============================================================================ adapters
def from_schematic(sch, circuit=None) -> Drawing:
    """Round-2 engine output (`schematic.Schematic`) -> Drawing.

    Device pins come from symbol pin positions (role mapping via `Inst.pin_map`); nets from `circuit` when given,
    else from the wires/markers touching each pin.
    """
    dr = Drawing(name=getattr(sch, "name", ""), unit=10.0, meta={"source": "n2s-round2"})
    devmap = {d.name: d for d in (circuit.devices if circuit is not None else [])}
    for inst in sch.insts.values():
        if inst.role == "device":
            name = inst.dev or inst.id
            cdev = devmap.get(name)
            pins = {}
            for sym_role in inst.sym.pins:
                dev_role = inst.pin_map.get(sym_role, sym_role) if inst.pin_map else sym_role
                x, y = inst.pin_xy(sym_role)
                net = cdev.pins.get(dev_role, "") if cdev is not None else ""
                pins[dev_role] = DPin(dev_role, float(x), float(y), net)
            if cdev is not None and cdev.kind in ("nmos", "pmos") and "b" not in pins and "b" in cdev.pins:
                dr.meta.setdefault("bulk", {})[name] = cdev.pins["b"]
            x0, y0, x1, y1 = inst.bbox()
            kind = cdev.kind if cdev is not None else inst.sym.name
            # engine flips -> IR orientation: flipV is a 180-degree turn of the horizontally mirrored symbol
            rot, mirror = (180, not bool(inst.flipH)) if inst.flipV else (0, bool(inst.flipH))
            dr.devices[name] = DDevice(
                name=name, kind=kind, x=float(inst.x), y=float(inst.y), rot=rot,
                mirror=mirror, pins=pins, bbox=(float(x0), float(y0), float(x1), float(y1)),
                model=getattr(cdev, "model", "") or "", params=dict(getattr(cdev, "params", {}) or {}),
                symbol=inst.sym.name,
            )
        elif inst.role in ("gnd", "vdd", "port", "netlabel"):
            kind = {"gnd": "ground", "vdd": "power", "port": "port", "netlabel": "net"}[inst.role]
            role = next(iter(inst.sym.pins))
            x, y = inst.pin_xy(role)
            dr.labels.append(DLabel(inst.net or "", float(x), float(y), kind, inst.label or (inst.net or "")))
    for w in sch.wires:
        dr.wires.append(DWire(w.net, [(float(x), float(y)) for x, y in w.pts]))
    for _id, (x, y, net) in sch.dots.items():
        dr.junctions.append((float(x), float(y), net))
    return dr
