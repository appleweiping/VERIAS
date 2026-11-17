"""analog-canvas Gallery project -> editor-neutral Drawing IR (round 7).

The Gallery holds exact-geometry redraws of the official figures of several datasets. Each harvested entry
(`data/external/gallery/<source>/entries/<id>.json.gz`) is a dict

    {entry, status, projectText (JSON string of the project), netlist: {format, text, instances, diagnostics}}

`netlist.text` is the SPICE netlist analog-canvas extracted from the drawing, and `netlist.instances` maps each
instance id to the 0-based line index of its first card line in that text.

Only facts about the data format are used here (no analog-canvas code). Verified on the full harvest:

  * A pin's absolute position is `instance.coordinate + T(pin.at)`, where T rotates the offset clockwise (screen
    coordinates, y down) by `rotation` and *then* mirrors it: 'horizontal' x -> -x, 'vertical' y -> -y, 'both'
    both. On 1,949 entries all 7,260 pin-on-pin contacts coincide exactly under this rule (the other orders fail
    74-354 of them) and 98.9 % of route segments are axis-aligned (the rest are drawn cross-overs and 45-degree
    parts). Rotations include 45 and 315.
  * Symbol variants hide pins (`hiddenPinNames`, e.g. B of the textbook 3-terminal MOS; VDD/VSS of 'signal-pins'
    op-amps) and hide or add primitives. A hidden pin is not drawn; its net is kept in `meta['implicit_pins']`.
  * A route is a straight polyline start -> legs[...] -> end; every endpoint or leg is {terminal: [inst, pin]},
    {junction: id} or {coordinate: [x, y]}. Junction role 'branch' is a drawn dot; 'route-anchor' is a plain
    corner/anchor point.
  * Net labels are annotations anchored on a route leg at parameter t, on a junction ('object'), or free.
  * The card order of a device follows its definition's `electrical.pinOrder`; for behavioural blocks (op-amps,
    gates) the definition's `subcircuit.ports` (pinName = symbol pin; supply ports are not drawn); for
    hierarchical cells the `.subckt` line of the cell in the netlist text.

Public API
  read_gallery_project(entry_json)  -> Drawing (validation in Drawing.meta['check'])
  load_entry(path)                  -> entry dict from a .json.gz / .json file
  check_drawing(dr)                 -> validation dict (also the geometric connectivity check)
  geometric_connectivity(dr)        -> net-agnostic wired pieces, label joins, unreachable nets, shorts
  full_circuit(dr)                  -> Drawing.to_circuit() with implicit pins restored (roles of PIN_ROLES only)
  DIRECTION                         -> canvas terminal direction -> DLabel.direction
"""
from __future__ import annotations

import gzip
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from ..drawing import DDevice, DLabel, DPin, Drawing, DWire, net_components
from ..netlist import PIN_ROLES, Circuit, Device

MARKER_TYPES = {"ground": "ground", "vdd-port": "power", "port": "port", "port-filled": "port"}
DIRECTION = {"input": "in", "output": "out", "inout": "inout", "passive": "", "": ""}

# definition electrical.deviceClass -> netlist kind (MOS / BJT polarity comes from the instance type)
CLASS_KIND = {
    "resistor": "res", "capacitor": "cap", "inductor": "ind", "diode": "diode",
    "voltage-source": "vsrc", "current-source": "isrc", "vccs": "vccs", "vcvs": "vcvs", "cccs": "cccs",
    "ccvs": "ccvs", "switch": "switch",
}
# instance type -> kind, for types whose definition has no deviceClass (behavioural blocks) or needs refinement
TYPE_KIND = {
    "nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp",
    "opamp": "opamp", "opamp-wide": "opamp", "opamp-differential": "opamp", "opamp-differential-crossed": "opamp",
    "opamp-differential-wide": "opamp", "opamp-differential-wide-crossed": "opamp",
    "comparator": "comparator", "voltage-amplifier": "amp", "crystal": "xtal",
    "inverter": "inv", "buffer": "buf", "and-gate": "and", "nand-gate": "nand", "or-gate": "or",
    "nor-gate": "nor", "xor-gate": "xor", "xnor-gate": "xnor",
    "center-tap-inductor": "ctind", "tcoil": "tcoil", "xfmr": "xfmr",
}
# SPICE card letter -> kind (last resort for unknown types)
LETTER_KIND = {"R": "res", "C": "cap", "L": "ind", "D": "diode", "V": "vsrc", "I": "isrc", "S": "switch",
               "W": "switch", "E": "vcvs", "G": "vccs", "F": "cccs", "H": "ccvs", "X": "subckt", "B": "bsrc"}
# number of node tokens of a SPICE card by its letter (X: everything before the model; M/Q from pinOrder)
LETTER_NODES = {"R": 2, "C": 2, "L": 2, "D": 2, "V": 2, "I": 2, "B": 2, "S": 4, "W": 2, "E": 4, "G": 4,
                "F": 2, "H": 2, "M": 4, "Q": 3, "J": 3}
# role of card node k when that node is not a drawn pin (controlled sources and switches)
LETTER_IMPLICIT = {"S": ("p", "n", "cp", "cn"), "E": ("p", "n", "cp", "cn"), "G": ("p", "n", "cp", "cn")}
_ROLE_MAP = {
    "mos": {"D": "d", "G": "g", "S": "s", "B": "b"},
    "bjt": {"C": "c", "B": "b", "E": "e"},
    "diode": {"A": "a", "K": "k"},
}
_TWO_PIN_NAMES = (("1", "2"), ("+", "-"), ("P1", "P2"), ("P", "N"), ("A", "B"))


# ============================================================================ small helpers
def load_entry(path) -> dict:
    """Read one harvested entry (`.json.gz` or `.json`)."""
    p = Path(path)
    if p.suffix == ".gz":
        with gzip.open(p, "rt", encoding="utf-8") as f:
            return json.load(f)
    return json.loads(p.read_text(encoding="utf-8"))


def _xy(at) -> tuple[float, float]:
    if isinstance(at, dict):
        return float(at.get("x", 0.0)), float(at.get("y", 0.0))
    return float(at[0]), float(at[1])


def _r(v: float) -> float:
    v = round(v, 6)
    return 0.0 if v == 0 else v


def canvas_transform(px: float, py: float, rotation: float, mirror: str) -> tuple[float, float]:
    """analog-canvas pin offset -> screen offset: rotate clockwise (y down) by `rotation`, then mirror."""
    r = rotation % 360
    if r == 0:
        x, y = px, py
    elif r == 90:
        x, y = -py, px
    elif r == 180:
        x, y = -px, -py
    elif r == 270:
        x, y = py, -px
    else:
        a = math.radians(r)
        x, y = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
    if mirror in ("horizontal", "both"):
        x = -x
    if mirror in ("vertical", "both"):
        y = -y
    return x, y


def ir_orientation(rotation: float, mirror: str) -> tuple[int, bool]:
    """Canvas (rotation, mirror) -> Drawing (rot, mirror-horizontal-after-rotation) with the same pin transform.

    vertical = horizontal o R180, both = R180, so `drawing.transform(p, *ir_orientation(r, m))` equals
    `canvas_transform(p, r, m)`."""
    r = int(round(rotation)) % 360
    if mirror == "vertical":
        return (r + 180) % 360, True
    if mirror == "both":
        return (r + 180) % 360, False
    return r, mirror == "horizontal"


def _runs_text(fmt) -> str:
    """Plain text of a rich-text {runs: [{children: [...]}]} block."""
    if not isinstance(fmt, dict):
        return ""
    out = []

    def walk(x):
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            walk(x.get("children", []))

    walk(fmt.get("runs", []))
    return "".join(out).strip()


class _UF:
    def __init__(self):
        self.p: dict = {}

    def find(self, a):
        p = self.p
        p.setdefault(a, a)
        root = a
        while p[root] != root:
            root = p[root]
        while p[a] != root:
            p[a], a = root, p[a]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


# ============================================================================ netlist cards
def _card_lines(text: str) -> list[str]:
    return text.split("\n")


def _card_at(lines: list[str], idx: int) -> str:
    """The card starting at line `idx`, with '+' continuation lines joined."""
    if idx < 0 or idx >= len(lines):
        return ""
    card = lines[idx].strip()
    k = idx + 1
    while k < len(lines) and lines[k].lstrip().startswith("+"):
        card += " " + lines[k].lstrip()[1:].strip()
        k += 1
    return card


def _split_card(card: str, n_pins: int | None) -> tuple[str, list[str], str, dict]:
    """SPICE card -> (name, nodes, model, params). `n_pins` is the definition's pin count (MOS/BJT X cards)."""
    toks = card.split()
    if not toks:
        return "", [], "", {}
    name = toks[0]
    params: dict = {}
    rest: list[str] = []
    for t in toks[1:]:
        if t.lower() == "params:":
            continue
        if "=" in t and not t.startswith("{"):
            k, v = t.split("=", 1)
            params[k.lower()] = v
        else:
            rest.append(t)
    letter = name[:1].upper()
    model = ""
    if letter == "X":
        nodes, model = rest[:-1], (rest[-1] if rest else "")
    elif letter in ("M", "Q", "J"):
        k = n_pins or LETTER_NODES[letter]
        nodes, model = rest[:k], (rest[k] if len(rest) > k else "")
    else:
        k = LETTER_NODES.get(letter, 2)
        nodes, tail = rest[:k], rest[k:]
        if letter in ("D", "S", "W"):
            model = tail[0] if tail else ""
        elif letter in ("F", "H"):
            if tail:
                params.setdefault("ctrl", tail[0])
            if len(tail) > 1:
                params.setdefault("value", " ".join(tail[1:]))
        elif tail:
            params.setdefault("value", " ".join(tail))
    return name, nodes, model, params


def _subckt_blocks(lines: list[str]) -> dict[str, dict]:
    """name -> {ports: [...], start, end} for every .subckt block in the netlist text."""
    out: dict[str, dict] = {}
    stack: list[str] = []
    for i, raw in enumerate(lines):
        t = raw.split()
        if not t:
            continue
        kw = t[0].lower()
        if kw == ".subckt" and len(t) >= 2:
            ports = []
            for p in t[2:]:
                if p.lower() == "params:" or "=" in p:
                    break
                ports.append(p)
            out[t[1]] = {"ports": ports, "start": i, "end": len(lines)}
            stack.append(t[1])
        elif kw == ".ends" and stack:
            out[stack.pop()]["end"] = i
    return out


def _device_cards(lines: list[str], start: int, end: int) -> list[int]:
    """Line indices of device cards (first lines) inside a block."""
    out = []
    for i in range(start + 1, min(end, len(lines))):
        s = lines[i].strip()
        if not s or s[0] in "*.+;" or s.startswith("//"):
            continue
        if s[0].isalpha():
            out.append(i)
    return out


# ============================================================================ the reader
def _kind_of(itype: str, el: dict, card_letter: str, target: dict) -> str:
    dclass = (el or {}).get("deviceClass")
    if itype in ("nmos", "pmos", "npn", "pnp"):
        return itype
    if dclass == "mos":
        return (el or {}).get("mosBulkClass") or ("pmos" if "pmos" in itype else "nmos")
    if dclass == "bjt":
        return "pnp" if "pnp" in itype else "npn"
    if dclass == "inductor":
        n = len((el or {}).get("pinOrder") or [])
        if n == 2:
            return "ind"
        return TYPE_KIND.get(itype, f"ind{n}")
    if dclass in CLASS_KIND:
        return CLASS_KIND[dclass]
    if itype in TYPE_KIND:
        return TYPE_KIND[itype]
    if itype.startswith("hierarchical-symbol") or (target or {}).get("kind") == "subcircuit":
        return "subckt"
    if card_letter in LETTER_KIND:
        return LETTER_KIND[card_letter]
    return re.sub(r"[^a-z0-9_]+", "_", itype.lower()).strip("_") or "device"


def _role_of(kind: str, el: dict, pin: str, pin_names: list[str]) -> str:
    dclass = (el or {}).get("deviceClass")
    if kind in ("nmos", "pmos") or dclass == "mos":
        r = _ROLE_MAP["mos"].get(pin)
        if r:
            return r
    if kind in ("npn", "pnp") or dclass == "bjt":
        r = _ROLE_MAP["bjt"].get(pin)
        if r:
            return r
    if kind == "diode":
        r = _ROLE_MAP["diode"].get(pin)
        if r:
            return r
    order = list((el or {}).get("pinOrder") or pin_names)
    for a, b in _TWO_PIN_NAMES:
        if pin in (a, b) and a in order and b in order and (len(order) == 2 or kind in CLASS_KIND.values()):
            return "p" if pin == a else "n"
    return pin.lower()


def _visible_pins(sym: dict, variant: dict | None) -> list[dict]:
    hidden = set((variant or {}).get("hiddenPinNames") or [])
    return [p for p in sym.get("pins", []) if p.get("name") not in hidden]


def _local_ink(sym: dict, variant: dict | None) -> list[tuple[float, float]]:
    """Key points of the symbol's drawn primitives (local coordinates)."""
    hidden = set((variant or {}).get("hiddenPrimitiveParts") or [])
    prims = [p for p in sym.get("primitives", []) if p.get("part") not in hidden]
    prims += list((variant or {}).get("additionalPrimitives") or [])
    pts: list[tuple[float, float]] = []
    for pr in prims:
        if "bounds" in pr and isinstance(pr["bounds"], dict):
            b = pr["bounds"]
            x, y, w, h = float(b.get("x", 0)), float(b.get("y", 0)), float(b.get("width", 0)), float(b.get("height", 0))
            pts += [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
        elif "points" in pr:
            pts += [_xy(q) for q in pr["points"]]
        elif "from" in pr and "to" in pr:
            pts += [_xy(pr["from"]), _xy(pr["to"])]
        elif "center" in pr:
            cx, cy = _xy(pr["center"])
            rx = float(pr.get("radius", pr.get("rx", 0)) or 0)
            ry = float(pr.get("radius", pr.get("ry", rx)) or 0)
            pts += [(cx - rx, cy - ry), (cx + rx, cy - ry), (cx - rx, cy + ry), (cx + rx, cy + ry)]
        elif all(k in pr for k in ("x", "y", "width", "height")):
            x, y, w, h = float(pr["x"]), float(pr["y"]), float(pr["width"]), float(pr["height"])
            pts += [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
    return pts


def read_gallery_project(entry_json: dict, *, check: bool = True) -> Drawing:
    """Harvested Gallery entry (or a bare analog-canvas project dict) -> Drawing of its top document.

    Device pins carry the nets of the entry's own SPICE netlist (card nodes in definition pin order); markers and
    net labels carry the net their canvas wiring resolves to. Validation goes to `meta['check']`.
    """
    if "projectText" in entry_json:
        project = json.loads(entry_json["projectText"])
        netlist = entry_json.get("netlist") or {}
        entry = entry_json.get("entry") or {}
    else:
        project, netlist, entry = entry_json, {}, {}
    docs = {d["id"]: d for d in project.get("documents", [])}
    top_id = project.get("topDocumentId") or next(iter(docs), None)
    doc = docs.get(top_id) or {}
    defs = {cd["symbol"]["id"]: cd for cd in project.get("componentDefinitions", []) if "symbol" in cd}
    insts = {i["id"]: i for i in doc.get("instances", [])}
    junctions = {j["id"]: j for j in doc.get("junctions", [])}
    grid = float((doc.get("presentation") or {}).get("grid") or 10.0)
    issues: list[str] = []

    # ---------------------------------------------------------------- pin geometry
    pin_cache: dict[tuple[str, str], tuple[float, float] | None] = {}

    type_defaults = (project.get("defaults") or {}).get("instancesByType") or {}

    def variant_of(inst):
        """Effective symbol variant: the instance's, else the project default for its type, else the symbol's."""
        sym = (defs.get(inst["type"]) or {}).get("symbol") or {}
        vid = (inst.get("variant") or (type_defaults.get(inst["type"]) or {}).get("variant")
               or sym.get("defaultVariantId"))
        for v in sym.get("variants", []) or []:
            if v.get("id") == vid:
                return v
        return None

    def pin_xy(iid: str, name: str):
        key = (iid, name)
        if key in pin_cache:
            return pin_cache[key]
        inst = insts.get(iid)
        at = None
        if inst is not None:
            sym = (defs.get(inst["type"]) or {}).get("symbol") or {}
            v = variant_of(inst)
            for ap in (v or {}).get("auxiliaryPins", []) or []:
                if ap.get("name") == name:
                    at = ap.get("at")
            if at is None:
                for p in sym.get("pins", []):
                    if p.get("name") == name:
                        at = p.get("at")
                        break
        if at is None:
            pin_cache[key] = None
            return None
        ax, ay = _xy(at)
        dx, dy = canvas_transform(ax, ay, float(inst.get("rotation", 0) or 0), inst.get("mirror", "none") or "none")
        cx, cy = _xy(inst["coordinate"])
        pin_cache[key] = (_r(cx + dx), _r(cy + dy))
        return pin_cache[key]

    def endpoint_xy(e: dict):
        if "terminal" in e:
            return pin_xy(e["terminal"][0], e["terminal"][1])
        if "junction" in e:
            j = junctions.get(e["junction"])
            return None if j is None else tuple(_r(c) for c in _xy(j["coordinate"]))
        if "coordinate" in e:
            return tuple(_r(c) for c in _xy(e["coordinate"]))
        return None

    def endpoint_key(e: dict):
        if "terminal" in e:
            return ("T", e["terminal"][0], e["terminal"][1])
        if "junction" in e:
            return ("J", e["junction"])
        return None

    # ---------------------------------------------------------------- canvas connectivity (routes + contacts)
    uf = _UF()
    routes = doc.get("routes", []) or []
    route_seq: dict[str, list[dict]] = {}
    for r in routes:
        seq = [r["start"]] + list(r.get("legs") or []) + ([r["end"]] if "end" in r else [])
        route_seq[r["id"]] = seq
        keys = [k for k in (endpoint_key(e) for e in seq) if k is not None]
        uf.find(("R", r["id"]))
        for k in keys:
            uf.union(("R", r["id"]), k)
    for c in (doc.get("connections") or {}).get("contacts", []) or []:
        keys = [k for k in (endpoint_key(e) for e in c) if k is not None]
        for k in keys[1:]:
            uf.union(keys[0], k)
    used_terminals = {(k[1], k[2]) for k in uf.p if k[0] == "T"}

    # ---------------------------------------------------------------- netlist cards
    text = netlist.get("text") or ""
    lines = _card_lines(text)
    line_of = {x["instanceId"]: x["line"] for x in netlist.get("instances", []) or []}
    blocks = _subckt_blocks(lines)
    top_name = (doc.get("netlist") or {}).get("name") or doc.get("name") or ""
    top_block = blocks.get(top_name)
    if top_block is None and line_of:      # the block that holds the mapped cards
        first = min(line_of.values())
        top_block = next((b for b in blocks.values() if b["start"] < first < b["end"]), None)
    terminals = list((doc.get("netlist") or {}).get("terminals", []) or [])
    iface = {}
    for t in terminals:
        for iid in t.get("interfaceInstanceIds", []) or []:
            iface[iid] = t

    dr = Drawing(name=entry.get("id") or project.get("name") or top_name, unit=grid)
    implicit: dict[str, dict[str, str]] = {}
    pin_net_hint: dict[tuple, str] = {}      # canvas terminal key -> netlist net (drives naming of canvas groups)
    canvas_orient: dict[str, list] = {}
    card_dev: dict[int, str] = {}
    devices_without_card: list[str] = []
    unknown_pins: list[str] = []
    name_count: Counter = Counter()

    for inst in doc.get("instances", []):
        itype = inst["type"]
        if itype in MARKER_TYPES:
            continue
        cd = defs.get(itype) or {}
        sym = cd.get("symbol") or {}
        el = cd.get("electrical") or {}
        sub = cd.get("subcircuit") or {}
        v = variant_of(inst)
        vis = _visible_pins(sym, v)
        for p in sym.get("pins", []):      # a hidden pin that a route/contact ends on is drawn (auxiliary position)
            if p not in vis and (inst["id"], p.get("name")) in used_terminals:
                vis.append(p)
        vis_names = [p["name"] for p in vis]
        ln = line_of.get(inst["id"])
        card = _card_at(lines, ln) if ln is not None else ""
        letter = card[:1].upper() if card else ""
        kind = _kind_of(itype, el, letter, inst.get("target") or {})
        order = list(el.get("pinOrder") or [])
        cname, nodes, model, params = _split_card(card, len(order) or None) if card else ("", [], "", {})
        # card node k -> symbol pin name (or None = not drawn) + implicit role
        node_pin: list[tuple[str | None, str]] = []
        if order:
            for k in range(len(nodes)):
                if k < len(order):
                    node_pin.append((order[k] if order[k] in vis_names else None, order[k]))
                else:
                    imp = LETTER_IMPLICIT.get(letter, ())
                    node_pin.append((None, imp[k] if k < len(imp) else ("sub" if kind in ("npn", "pnp") else f"n{k}")))
        elif sub.get("ports"):
            for k, port in enumerate(sub["ports"][: len(nodes)]):
                pn = port.get("pinName") or port.get("name") or f"n{k}"
                node_pin.append((pn if pn in vis_names else None, port.get("name") or pn))
        elif letter == "X" and model in blocks:
            for k, pname in enumerate(blocks[model]["ports"][: len(nodes)]):
                hit = pname if pname in vis_names else next((n for n in vis_names if n.lower() == pname.lower()), None)
                node_pin.append((hit, pname))
        else:
            for k in range(len(nodes)):
                node_pin.append((vis_names[k] if k < len(vis_names) else None, vis_names[k] if k < len(vis_names) else f"n{k}"))
        pin_net: dict[str, str] = {}
        for (pn, nm), net in zip(node_pin, nodes):
            if pn is not None:
                pin_net[pn] = net
        name = inst.get("name") or cname or inst["id"]
        name_count[name] += 1
        if name_count[name] > 1:
            issues.append(f"duplicate device name {name}")
            name = f"{name}_{name_count[name]}"
        if not card:
            devices_without_card.append(name)
        else:
            card_dev[ln] = name
        pins: dict[str, DPin] = {}
        for p in vis:
            pn = p["name"]
            role = _role_of(kind, el, pn, vis_names)
            if role in pins:
                role = f"{role}_{pn.lower()}"
            xy = pin_xy(inst["id"], pn)
            net = pin_net.get(pn, "")
            if card and pn not in pin_net:
                unknown_pins.append(f"{name}.{pn}")
            pins[role] = DPin(role, xy[0], xy[1], net)
            if net:
                pin_net_hint[("T", inst["id"], pn)] = net
        imp: dict[str, str] = {}
        for (pn, nm), net in zip(node_pin, nodes):
            if pn is None:
                role = _role_of(kind, el, nm, order or vis_names) if order else nm.lower()
                imp[role] = net
                # a hidden pin with an auxiliary position can still be the end of a (bulk) route
                if pin_xy(inst["id"], nm) is not None:
                    pin_net_hint[("T", inst["id"], nm)] = net
        if imp:
            implicit[name] = imp
        rot = float(inst.get("rotation", 0) or 0)
        mir = inst.get("mirror", "none") or "none"
        irot, imir = ir_orientation(rot, mir)
        if mir in ("vertical", "both"):
            canvas_orient[name] = [rot, mir]
        bbox = None
        ink = _local_ink(sym, v)
        if ink:
            cx, cy = _xy(inst["coordinate"])
            tp = [canvas_transform(x, y, rot, mir) for x, y in ink]
            bbox = (_r(cx + min(p[0] for p in tp)), _r(cy + min(p[1] for p in tp)),
                    _r(cx + max(p[0] for p in tp)), _r(cy + max(p[1] for p in tp)))
        merged_params = {str(k).lower(): str(val) for k, val in (inst.get("parameters") or {}).items()}
        merged_params.update(params)
        cx, cy = _xy(inst["coordinate"])
        dr.devices[name] = DDevice(name=name, kind=kind, x=_r(cx), y=_r(cy), rot=irot, mirror=imir, pins=pins,
                                   bbox=bbox, model=model, params=merged_params, symbol=itype)

    # ---------------------------------------------------------------- name the canvas groups
    group_names: dict = defaultdict(Counter)
    for key, net in pin_net_hint.items():
        group_names[uf.find(key)][net] += 1
    conflicts = []
    group_name: dict = {}
    for g, cnt in group_names.items():
        group_name[g] = cnt.most_common(1)[0][0]
        if len(cnt) > 1:
            conflicts.append(sorted(cnt))
    evidence = {}
    for e in doc.get("connectivityEvidence", []) or []:
        owner = (e.get("owner") or {}).get("objectId")
        if owner:
            evidence[owner] = e
    term_by_id = {t.get("id"): t for t in terminals}
    netid_name: dict[str, str] = {}
    for n in doc.get("nets", []) or []:
        at = n.get("at") or {}
        k = endpoint_key(at)
        if k is not None and uf.find(k) in group_name:
            netid_name[n["id"]] = group_name[uf.find(k)]
    for t in terminals:     # a cell terminal names its net
        if t.get("netId") and t.get("name"):
            netid_name.setdefault(t["netId"], t["name"])

    def name_for_key(k, fallback=""):
        if k is None:
            return fallback
        return group_name.get(uf.find(k), fallback)

    # ---------------------------------------------------------------- wires and junction dots
    n_endpoints = n_unresolved = 0
    dashed = []
    route_pts: dict[str, list] = {}
    route_net: dict[str, str] = {}
    for r in routes:
        seq = route_seq[r["id"]]
        pts = []
        for e in seq:
            if "terminal" in e or "junction" in e:
                n_endpoints += 1
            xy = endpoint_xy(e)
            if xy is None:
                n_unresolved += 1
                continue
            pts.append(xy)
        route_pts[r["id"]] = pts
        clean = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
        if not clean:
            continue
        if len(clean) == 1:
            clean = clean * 2
        net = name_for_key(("R", r["id"]))
        route_net[r["id"]] = net
        if (r.get("presentation") or "") == "bulk-dashed":
            dashed.append(len(dr.wires))
        dr.wires.append(DWire(net, [(float(x), float(y)) for x, y in clean]))
    for j in doc.get("junctions", []) or []:
        if j.get("role") == "branch":
            x, y = _xy(j["coordinate"])
            dr.junctions.append((_r(x), _r(y), name_for_key(("J", j["id"]))))

    # ---------------------------------------------------------------- markers and labels
    ports_meta = []
    for inst in doc.get("instances", []):
        kind = MARKER_TYPES.get(inst["type"])
        if kind is None:
            continue
        sym = (defs.get(inst["type"]) or {}).get("symbol") or {}
        pins = sym.get("pins", [])
        if not pins:
            issues.append(f"marker {inst['id']} without pin")
            continue
        pn = pins[0]["name"]
        xy = pin_xy(inst["id"], pn)
        term = iface.get(inst["id"])
        net = name_for_key(("T", inst["id"], pn))
        text = ""
        direction = ""
        if kind == "ground":
            ev = evidence.get(inst["id"]) or {}
            text = ev.get("name") or "0"
        else:
            if term is not None:
                text = term.get("name") or ""
                direction = DIRECTION.get(term.get("direction") or "", "")
            if not text:
                for lab in inst.get("labels", []) or []:
                    b = lab.get("bind")
                    if isinstance(b, dict) and b.get("kind") == "net-name":
                        text = netid_name.get(b.get("netId"), "")
                    text = text or _runs_text(lab.get("text")) or _runs_text(lab.get("format"))
                    if text:
                        break
            if not net and term is not None:
                net = netid_name.get(term.get("netId"), "") or text
        if not net:
            net = text
        dr.labels.append(DLabel(net, xy[0], xy[1], kind, text, direction))
        if term is not None:
            ports_meta.append({"name": term.get("name", ""), "direction": term.get("direction", ""),
                               "net": net, "marker": inst["type"]})

    legs: dict[str, tuple[str, int]] = {}
    for r in routes:
        if r.get("legId"):
            legs[r["legId"]] = (r["id"], len(route_seq[r["id"]]) - 1)
        for k, lg in enumerate(r.get("legs") or []):
            legs[lg["id"]] = (r["id"], k + 1)
    label_mismatch = []
    floating = 0
    for a in doc.get("annotations", []) or []:
        an = a.get("anchor") or {}
        kind = "power" if a.get("kind") == "power-label" else "net"
        ev = evidence.get(a.get("id")) or {}
        if kind == "power" and ev.get("powerDomain") == "ground":
            kind = "ground"
        xy = None
        geo_net = ""
        if an.get("kind") == "route" and an.get("legId") in legs:
            rid, k = legs[an["legId"]]
            seq = route_seq.get(rid, [])
            if 0 < k < len(seq):
                p0, p1 = endpoint_xy(seq[k - 1]), endpoint_xy(seq[k])
                if p0 is not None and p1 is not None:
                    t = float(an.get("t", 0.5))
                    xy = (_r(p0[0] + t * (p1[0] - p0[0])), _r(p0[1] + t * (p1[1] - p0[1])))
            geo_net = route_net.get(rid, "")
        elif an.get("kind") == "object":
            oid = an.get("objectId")
            if oid in junctions:
                xy = tuple(_r(c) for c in _xy(junctions[oid]["coordinate"]))
                geo_net = name_for_key(("J", oid))
            elif oid in insts:
                sym = (defs.get(insts[oid]["type"]) or {}).get("symbol") or {}
                if sym.get("pins"):
                    pn = sym["pins"][0]["name"]
                    xy = pin_xy(oid, pn)
                    geo_net = name_for_key(("T", oid, pn))
        if xy is None:
            fb = an.get("position") or an.get("fallbackPosition")
            if fb is None:
                issues.append(f"annotation {a.get('id')} without position")
                continue
            xy = tuple(_r(c) for c in _xy(fb))
            floating += an.get("kind") != "free"
        net = netid_name.get(a.get("netId"), "") or geo_net
        if geo_net and net and geo_net != net:
            label_mismatch.append([a.get("id"), net, geo_net])
        b = a.get("bind")
        text = ""
        if isinstance(b, dict) and b.get("kind") == "cell-terminal-name":
            text = (term_by_id.get(b.get("terminalId")) or {}).get("name", "")
        elif isinstance(b, dict) and b.get("kind") == "net-name":
            text = net
        text = text or _runs_text(a.get("text")) or _runs_text(a.get("format")) or ev.get("name", "") or net
        dr.labels.append(DLabel(net or text, xy[0], xy[1], kind, text, ""))

    # ---------------------------------------------------------------- cards that no instance claims
    card_lines = _device_cards(lines, top_block["start"], top_block["end"]) if top_block else []
    unmapped = [(_card_at(lines, i).split() or [""])[0] for i in card_lines if i not in card_dev]
    top_ports = list(top_block["ports"]) if top_block else []
    known = {p["name"] for p in ports_meta}
    for p in top_ports:
        if p not in known:
            ports_meta.append({"name": p, "direction": "", "net": p, "marker": ""})

    dr.meta = {
        "source": "analog-canvas-gallery",
        "entry_id": entry.get("id", ""),
        "title": entry.get("name") or project.get("name", ""),
        "schema_version": project.get("schemaVersion"),
        "top_document": doc.get("name", ""),
        "subdocuments": [d.get("name", "") for i, d in docs.items() if i != top_id],
        "ports": ports_meta,
        "subckt_ports": top_ports,
        "implicit_pins": implicit,
        "dashed_wires": dashed,
        "canvas_orientation": canvas_orient,
        "parse": {
            "n_cards": len(card_lines),
            "unmapped_cards": unmapped,
            "devices_without_card": devices_without_card,
            "pins_unmapped_to_card": unknown_pins,
            "route_endpoints": n_endpoints,
            "route_endpoints_unresolved": n_unresolved,
            "canvas_group_conflicts": conflicts,
            "label_net_mismatch": label_mismatch,
            "labels_off_anchor": floating,
            "issues": issues,
        },
    }
    if check:
        dr.meta["check"] = check_drawing(dr)
    return dr


# ============================================================================ geometric connectivity
def _on_seg(px, py, a, b, tol) -> bool:
    (x0, y0), (x1, y1) = a, b
    if not (min(x0, x1) - tol <= px <= max(x0, x1) + tol and min(y0, y1) - tol <= py <= max(y0, y1) + tol):
        return False
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy)
    if n < 1e-12:
        return math.hypot(px - x0, py - y0) <= tol
    return abs((px - x0) * dy - (py - y0) * dx) / n <= tol


def geometric_connectivity(dr: Drawing, tol: float | None = None) -> dict:
    """Net-agnostic reading of the drawing, as a person reads the figure.

    Pieces: device pins, wire polylines, junction dots and label/marker points are joined when a point lies on a
    wire segment (T-joints, ends) or two points coincide; crossing segment interiors do not join. Pieces are then
    joined through labels/markers that show the same text (ground markers by their claim, e.g. '0').

    Returns: unreachable nets (pins of one netlist net in more than one joined group), shorts (one wired piece
    holding pins of several nets), label-joined nets, floating labels and per-net piece counts.
    """
    tol = dr.unit * 0.25 if tol is None else tol
    cell = max(dr.unit * 4.0, 8 * tol, 1.0)
    uf = _UF()
    points: list[tuple[tuple, float, float]] = []
    for d in dr.devices.values():
        for r, p in d.pins.items():
            points.append((("pin", d.name, r), p.x, p.y))
    for j, (x, y, _n) in enumerate(dr.junctions):
        points.append((("junc", j), x, y))
    for k, lab in enumerate(dr.labels):
        points.append((("lab", k), lab.x, lab.y))
    seg_grid: dict[tuple[int, int], list] = defaultdict(list)
    for i, w in enumerate(dr.wires):
        uf.find(("wire", i))
        for k, (x, y) in enumerate(w.pts):
            points.append((("wire", i), x, y))
        for k in range(len(w.pts) - 1):
            a, b = w.pts[k], w.pts[k + 1]
            gx0, gx1 = int(math.floor((min(a[0], b[0]) - tol) / cell)), int(math.floor((max(a[0], b[0]) + tol) / cell))
            gy0, gy1 = int(math.floor((min(a[1], b[1]) - tol) / cell)), int(math.floor((max(a[1], b[1]) + tol) / cell))
            for gx in range(gx0, gx1 + 1):
                for gy in range(gy0, gy1 + 1):
                    seg_grid[(gx, gy)].append((i, a, b))
    pt_grid: dict[tuple[int, int], list] = defaultdict(list)
    for key, x, y in points:
        uf.find(key)
        g = (int(math.floor(x / cell)), int(math.floor(y / cell)))
        for i, a, b in seg_grid.get(g, ()):
            if key != ("wire", i) and _on_seg(x, y, a, b, tol):
                uf.union(key, ("wire", i))
        pt_grid[g].append((key, x, y))
    for (gx, gy), lst in pt_grid.items():
        near = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                near += pt_grid.get((gx + dx, gy + dy), [])
        for ka, xa, ya in lst:
            for kb, xb, yb in near:
                if ka != kb and abs(xa - xb) <= tol and abs(ya - yb) <= tol:
                    uf.union(ka, kb)

    piece_nets: dict = defaultdict(set)
    pin_piece: dict = {}
    for d in dr.devices.values():
        for r, p in d.pins.items():
            root = uf.find(("pin", d.name, r))
            pin_piece[(d.name, r)] = root
            if p.net:
                piece_nets[root].add(p.net)
    shorts = sorted(sorted(s) for s in piece_nets.values() if len(s) > 1)
    # label joins: pieces showing the same text join (ground markers by their claim name)
    attached_roots = {uf.find(key) for key, _x, _y in points if key[0] != "lab"}
    label_root = {}
    floating = []
    for k, lab in enumerate(dr.labels):
        root = uf.find(("lab", k))
        key = ("gnd", lab.text or "0") if lab.kind == "ground" else ("name", (lab.text or lab.net).strip())
        label_root[k] = (root, key)
        if root not in attached_roots:
            floating.append(lab.text or lab.net)
    juf = _UF()
    for k, (root, key) in label_root.items():
        juf.union(("piece", root), ("key", key))
    net_groups: dict[str, set] = defaultdict(set)
    net_pieces: dict[str, set] = defaultdict(set)
    for d in dr.devices.values():
        for r, p in d.pins.items():
            if p.net:
                root = pin_piece[(d.name, r)]
                net_pieces[p.net].add(root)
                net_groups[p.net].add(juf.find(("piece", root)))
    unreachable = {n: len(g) for n, g in net_groups.items() if len(g) > 1}
    label_joined = sorted(n for n, ps in net_pieces.items() if len(ps) > 1 and n not in unreachable)
    return {
        "nets": len(net_groups),
        "unreachable": dict(sorted(unreachable.items())),
        "shorts": shorts,
        "label_joined": label_joined,
        "floating_labels": sorted(floating),
        "pieces": {n: len(ps) for n, ps in sorted(net_pieces.items()) if len(ps) > 1},
    }


def check_drawing(dr: Drawing) -> dict:
    """Per-entry validation: parse coverage, wire geometry and the geometric connectivity check."""
    parse = dr.meta.get("parse", {})
    segs = axis = 0
    for w in dr.wires:
        for k in range(len(w.pts) - 1):
            (x0, y0), (x1, y1) = w.pts[k], w.pts[k + 1]
            if abs(x0 - x1) < 1e-9 and abs(y0 - y1) < 1e-9:
                continue
            segs += 1
            axis += abs(x0 - x1) < 1e-6 or abs(y0 - y1) < 1e-6
    pins_without_net = sorted(f"{d.name}.{r}" for d in dr.devices.values() for r, p in d.pins.items() if not p.net)
    geo = geometric_connectivity(dr)
    comps = net_components(dr)
    drawn_nets = dr.nets()
    imp_nets = {n for m in (dr.meta.get("implicit_pins") or {}).values() for n in m.values()}
    n_cards = parse.get("n_cards", len(dr.devices))
    unresolved = parse.get("route_endpoints_unresolved", 0)
    ok = (not geo["unreachable"] and not pins_without_net and not unresolved
          and not parse.get("unmapped_cards") and not parse.get("devices_without_card"))
    return {
        "ok": ok,
        "devices": len(dr.devices),
        "cards": n_cards,
        "cards_unmapped": len(parse.get("unmapped_cards", [])),
        "devices_without_card": len(parse.get("devices_without_card", [])),
        "pins": sum(len(d.pins) for d in dr.devices.values()),
        "pins_without_net": pins_without_net,
        "route_endpoints": parse.get("route_endpoints", 0),
        "route_endpoints_unresolved": unresolved,
        "segments": segs,
        "axis_aligned_share": round(axis / segs, 4) if segs else 1.0,
        "wires": len(dr.wires),
        "labels": Counter(lab.kind for lab in dr.labels),
        "nets_drawn": len(drawn_nets),
        "implicit_only_nets": sorted(imp_nets - drawn_nets),
        "unreachable_nets": geo["unreachable"],
        "shorts": geo["shorts"],
        "label_joined_nets": geo["label_joined"],
        "floating_labels": geo["floating_labels"],
        "net_components_gt1": {n: c for n, c in sorted(comps.items()) if c > 1},
        "canvas_group_conflicts": len(parse.get("canvas_group_conflicts", [])),
        "label_net_mismatch": len(parse.get("label_net_mismatch", [])),
    }


# ============================================================================ circuits
def full_circuit(dr: Drawing) -> Circuit:
    """The drawing's connectivity with implicit (hidden) pins restored where the role belongs to the kind
    (MOS bulk 'b', controlled-source 'cp'/'cn'); pins are ordered as in netlist.PIN_ROLES."""
    imp = dr.meta.get("implicit_pins") or {}
    devs = []
    for d in dr.devices.values():
        pins = {r: p.net for r, p in d.pins.items()}
        roles = PIN_ROLES.get(d.kind)
        for r, n in (imp.get(d.name) or {}).items():
            if roles and r in roles and r not in pins:
                pins[r] = n
        if roles and set(roles) <= set(pins):
            pins = {**{r: pins[r] for r in roles}, **{r: n for r, n in pins.items() if r not in roles}}
        devs.append(Device(d.name, d.kind, pins, d.model, dict(d.params)))
    ports = sorted({lab.net for lab in dr.labels if lab.kind == "port" and lab.net})
    return Circuit(dr.name, devs, ports)
