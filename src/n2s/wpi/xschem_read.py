"""Implementation of n2s.eda.xschem_read (WP-I); import it from n2s.eda.xschem_read.

Reference reader for designer xschem drawings (I8 §4.7 "Reference reader"; plan §2.5 #19) and the automatic
reference-acceptance rule (METHOD_V3 §4.4, replaces the two raters removed by ROUND3_DECISIONS U2):

  a designer drawing is an accepted reference iff
  1. two-way validation: the reader's extracted netlist equals xschem's own netlist on topology (a consistent bijection
     of nets through every device pin, bulk included), device class and the instance attributes W, L, nf, m/mult;
  2. pin-coordinate match: every device pin's coordinate, as read, lies on a wire end or segment, a junction, a label
     or another pin, of the net xschem's netlister assigns to that pin;
  3. wired_pin_share >= 0.5 (share of device pins attached to at least one wire segment).

Geometry (xschem file format): `C {sym} x y rot flip {attrs}` instances, `N x1 y1 x2 y2 {attrs}` wires, symbol pins
are `B 5` boxes (pin point = box centre). Instance transform as xschem's ROTATION macro: flip mirrors x about the
origin, then rot (0..3) turns by 90 degrees (y axis down): rot 1 maps (x, y) -> (-y, x). Wires connect at shared
end points and where an end point lies on another wire; pins connect to wires they lie on, to coincident pins and to
labels (lab_pin, lab_wire, ipin, opin, iopin, gnd, vdd: same `lab` = same net). Pin order of a device = the symbol's
@pinlist order (`sim_pinnumber` when every pin has one, else file order) or the explicit `@@pin` order of its format;
`@body` in a format adds a body terminal bound by name (no coordinate).
"""
from __future__ import annotations

import ast
import math
import operator
import os
import re
from pathlib import Path

from ..netlist import Circuit, Device
from ..schematic import Inst, Schematic, Wire
from ..symbols import Symbol
from .pdk import drawing_name, logical_lines, rule_for, tokenize_line

# ----------------------------------------------------------------------------------------------- file parser
_REC_TAGS = set("vGKVSEFLBPATNC")


def _read_braced(text, i):
    depth, j, n, start = 0, i, len(text), i + 1
    while j < n:
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start:j], j + 1
        j += 1
    return text[start:], n


def _tokenize_record(text, i):
    toks, n = [], len(text)
    while i < n:
        c = text[i]
        if c == "\n":
            return toks, i + 1
        if c in " \t\r":
            i += 1
            continue
        if c == "{":
            s, i = _read_braced(text, i)
            toks.append(("B", s))
            continue
        j = i
        while j < n and text[j] not in " \t\r\n{":
            j += 1
        toks.append(("W", text[i:j]))
        i = j
    return toks, i


def parse_attrs(s: str) -> dict:
    """xschem attribute string 'k1=v1 k2="v 2" k3={...}' -> dict (newlines separate pairs too)."""
    d, i, n = {}, 0, len(s)
    while i < n:
        while i < n and s[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        j = i
        while j < n and s[j] not in "= \t\r\n":
            j += 1
        key = s[i:j]
        if j >= n or s[j] != "=":
            i = j + 1
            if key:
                d.setdefault(key, "")
            continue
        j += 1
        if j < n and s[j] == '"':
            k, buf = j + 1, []
            while k < n:
                if s[k] == "\\" and k + 1 < n:
                    buf.append(s[k + 1])
                    k += 2
                    continue
                if s[k] == '"':
                    break
                buf.append(s[k])
                k += 1
            d[key] = "".join(buf)
            i = k + 1
        elif j < n and s[j] == "{":
            depth, k = 0, j
            while k < n:
                if s[k] == "\\":
                    k += 2
                    continue
                if s[k] == "{":
                    depth += 1
                elif s[k] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            d[key] = s[j + 1:k]
            i = k + 1
        else:
            k = j
            while k < n and s[k] not in " \t\r\n":
                k += 1
            d[key] = s[j:k]
            i = k
    return d


def parse_xschem(text: str) -> dict:
    """Records of an xschem .sch/.sym file: K (symbol attributes), instances, wires, pins (B 5), graphics (L/B/P/A
    point lists for the bounding box), embedded symbols."""
    out = dict(version=None, K="", G="", instances=[], wires=[], pins=[], points=[])
    i, n, last = 0, len(text), None
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "[":
            m = re.compile(r"^\]\s*$", re.M).search(text, i + 1)
            end = m.start() if m else n
            if last is not None:
                last["embedded"] = parse_xschem(text[i + 1:end])
            i = m.end() if m else n
            continue
        if c not in _REC_TAGS or (i + 1 < n and text[i + 1] not in " \t{"):
            j = text.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        tag = c
        toks, i = _tokenize_record(text, i + 1)
        braced = [s for k, s in toks if k == "B"]
        words = [s for k, s in toks if k == "W"]
        if tag == "v":
            m = re.search(r"version=([^\s}]+)", braced[0] if braced else "")
            out["version"] = m.group(1) if m else None
        elif tag in "KG":
            out[tag] = braced[0] if braced else ""
        elif tag == "C" and braced:
            try:
                x, y, rot, flip = float(words[0]), float(words[1]), int(float(words[2])), int(float(words[3]))
            except (ValueError, IndexError):
                x = y = 0.0
                rot = flip = 0
            last = dict(sym=braced[0], x=x, y=y, rot=rot % 4, flip=flip % 2,
                        attrs=parse_attrs(braced[1] if len(braced) > 1 else ""), embedded=None)
            out["instances"].append(last)
            continue
        elif tag == "N":
            try:
                out["wires"].append(tuple(float(w) for w in words[:4]) + (parse_attrs(braced[0]) if braced else {},))
            except ValueError:
                pass
        elif tag == "B":
            try:
                layer = int(words[0])
                x1, y1, x2, y2 = (float(w) for w in words[1:5])
            except (ValueError, IndexError):
                layer = -1
                x1 = y1 = x2 = y2 = 0.0
            a = parse_attrs(braced[-1]) if braced else {}
            if layer == 5:
                out["pins"].append(dict(name=a.get("name", ""), x=(x1 + x2) / 2, y=(y1 + y2) / 2, attrs=a))
            out["points"] += [(x1, y1), (x2, y2)]
        elif tag == "L":
            try:
                x1, y1, x2, y2 = (float(w) for w in words[1:5])
                out["points"] += [(x1, y1), (x2, y2)]
            except (ValueError, IndexError):
                pass
        elif tag == "P":
            try:
                k = int(words[1])
                vals = [float(w) for w in words[2:2 + 2 * k]]
                out["points"] += list(zip(vals[0::2], vals[1::2]))
            except (ValueError, IndexError):
                pass
        elif tag == "A":
            try:
                cx, cy, r = (float(w) for w in words[1:4])
                out["points"] += [(cx - r, cy - r), (cx + r, cy + r)]
            except (ValueError, IndexError):
                pass
        last = None
    return out


# ----------------------------------------------------------------------------------------------- symbols
LABEL_TYPES = {"label", "ipin", "opin", "iopin"}
_TYPE_KIND = {"nmos": "nmos", "pmos": "pmos", "npn": "npn", "vertical_npn": "npn", "pnp": "pnp", "diode": "diode",
              "resistor": "res", "res": "res", "capacitor": "cap", "varactor": "cap", "inductor": "ind",
              "vsource": "vsrc", "isource": "isrc", "vcvs": "vcvs", "vccs": "vccs", "cccs": "cccs", "ccvs": "ccvs",
              "ammeter": "vsrc",          # devices/ammeter.sym is netlisted as a 0 V source (current measurement)
              "subcircuit": "subckt", "primitive": "subckt"}
_IGNORE_TYPES = {"logo", "title", "launcher", "netlist_commands", "probe", "ngspice_probe", "spice_probe", "graph",
                 "noconn", "architecture", "use", "package", "attributes", "port_attributes", "verilog_preprocessor",
                 "netlist_options", "code", "simulator_commands", "annotate", "device_param_probe"}


class SymDef:
    __slots__ = ("ref", "path", "type", "kind", "format", "template", "pins", "pin_order", "body", "bbox", "attrs")

    def __init__(self, ref, path, parsed):
        self.ref, self.path = ref, path
        k = parse_attrs(parsed.get("K") or parsed.get("G") or "")
        self.attrs = k
        self.type = (k.get("type") or "").strip()
        self.format = k.get("format") or ""
        self.template = parse_attrs(k.get("template") or "")
        self.pins = {p["name"]: (p["x"], p["y"]) for p in parsed["pins"] if p["name"]}
        pins = [p for p in parsed["pins"] if p["name"]]
        if pins and all("sim_pinnumber" in p["attrs"] for p in pins):
            pins = sorted(pins, key=lambda p: float(p["attrs"]["sim_pinnumber"] or 0))
        order = [p["name"] for p in pins]
        explicit = re.findall(r"@@([A-Za-z_][\w\[\]:]*)", self.format)
        if explicit and "@pinlist" not in self.format:
            order = [x for x in explicit if x in self.pins] + [x for x in order if x not in explicit]
        self.pin_order = order
        self.body = "@body" in self.format
        pts = list(parsed["points"]) + list(self.pins.values())
        self.bbox = ((min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                     if pts else (0.0, 0.0, 0.0, 0.0))
        t = self.type.lower()
        self.kind = (_TYPE_KIND.get(t) or ("res" if "resistor" in t else "cap" if "capacitor" in t
                                          else "diode" if "diode" in t else None))


def resolve_sym(ref: str, sym_dirs, sch_dir) -> Path | None:
    """Locate a symbol reference like xschem: as given relative to the schematic, then relative to each library
    directory (XSCHEM_LIBRARY_PATH order), then by basename in those directories."""
    ref = ref.strip()
    cands = []
    if os.path.isabs(ref):
        cands.append(Path(ref))
    if sch_dir is not None:
        cands.append(Path(sch_dir) / ref)
    for d in sym_dirs or ():
        cands.append(Path(d) / ref)
    for p in cands:
        if p.is_file():
            return p
    base = Path(ref).name
    for d in sym_dirs or ():
        p = Path(d) / base
        if p.is_file():
            return p
    if not ref.endswith((".sym", ".sch")):          # xschem appends .sym to an extension-less reference
        return resolve_sym(ref + ".sym", sym_dirs, sch_dir)
    return None


def load_sym(ref: str, sym_dirs, sch_dir, cache: dict, embedded=None) -> SymDef | None:
    if embedded is not None:
        return SymDef(ref, None, embedded)
    key = (ref, str(sch_dir))
    if key in cache:
        return cache[key]
    p = resolve_sym(ref, sym_dirs, sch_dir)
    sd = SymDef(ref, str(p), parse_xschem(p.read_text(errors="ignore"))) if p else None
    cache[key] = sd
    return sd


def transform(px: float, py: float, rot: int, flip: int) -> tuple:
    """Offset of a symbol point after xschem's instance transform (flip first, then rot x 90 degrees)."""
    x = -px if flip else px
    if rot == 0:
        return (x, py)
    if rot == 1:
        return (-py, x)
    if rot == 2:
        return (-x, -py)
    return (py, -x)


# ----------------------------------------------------------------------------------------------- roles and kinds
DEFAULT_ROLES = {"nmos": ("d", "g", "s", "b"), "pmos": ("d", "g", "s", "b"), "npn": ("c", "b", "e", "s", "t"),
                 "pnp": ("c", "b", "e", "s"), "res": ("p", "n", "b"), "cap": ("p", "n", "b", "t"),
                 "ind": ("p", "n", "b"), "diode": ("a", "k", "b"), "vsrc": ("p", "n"), "isrc": ("p", "n"),
                 "vcvs": ("p", "n", "cp", "cn"), "vccs": ("p", "n", "cp", "cn"), "cccs": ("p", "n"),
                 "ccvs": ("p", "n")}


def roles_for(kind: str, model: str, n: int) -> list:
    """Positional pin roles of a device: the PDK rule's pin order when the model is a PDK primitive, else the kind's
    default order; positions beyond the table are named p<k>."""
    r = rule_for(model) if model else None
    base = list(r.pins) if (r and r.prim == kind) else list(DEFAULT_ROLES.get(kind, ()))
    return [base[i] if i < len(base) else f"p{i}" for i in range(n)]


def _mos_kind(model: str) -> str:
    m = (model or "").lower()
    if re.search(r"(^|_)(pfet|pmos|pch)|^p", m.split("__")[-1]):
        return "pmos"
    return "nmos"


# ----------------------------------------------------------------------------------------------- bus names
_RANGE = re.compile(r"^(-?\d+)\s*(:|\.\.)\s*(-?\d+)(?:\s*(?::|\.\.)\s*(-?\d+))?$")


def expand_label(name: str) -> list:
    """Elements of an xschem bus name: 'a[3:0]' -> a[3] a[2] a[1] a[0]; 'a[1..3]' -> a1 a2 a3 ('..' concatenates);
    'a,b' -> a b; 'a[1,3]' -> a[1] a[3]; anything else -> [name]."""
    if not name:
        return [name]
    if "," in name and "[" not in name:
        out = []
        for part in name.split(","):
            out += expand_label(part.strip())
        return out
    m = re.match(r"^(.*?)\[([^\]]*)\](.*)$", name)
    if not m:
        return [name]
    head, inner, tail = m.groups()
    elems = []
    for part in inner.split(","):
        part = part.strip()
        r = _RANGE.match(part)
        if r:
            a, sep, b, st = int(r.group(1)), r.group(2), int(r.group(3)), r.group(4)
            step = abs(int(st)) if st else 1
            step = step or 1
            rng = range(a, b - 1, -step) if a >= b else range(a, b + 1, step)
            elems += [(str(i), sep) for i in rng]
        else:
            elems.append((part, ":"))
    out = []
    for e, sep in elems:
        base = f"{head}{e}" if sep == ".." else f"{head}[{e}]"
        out += [base + t for t in expand_label(tail)] if tail else [base]
    return out


# ----------------------------------------------------------------------------------------------- reader
def _key(x, y):
    return (round(x, 3), round(y, 3))


def _on_segment(p, a, b, eps=1e-6) -> bool:
    (px, py), (ax, ay), (bx, by) = p, a, b
    if (min(ax, bx) - eps <= px <= max(ax, bx) + eps) and (min(ay, by) - eps <= py <= max(ay, by) + eps):
        return abs((bx - ax) * (py - ay) - (by - ay) * (px - ax)) <= eps * max(1.0, math.hypot(bx - ax, by - ay))
    return False


class _UF:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def _attr(inst_attrs: dict, sd: SymDef, key: str):
    """Attribute value as xschem resolves @key: the instance attribute, else the symbol template default (exact name
    first; xschem attribute names are case-sensitive, a case-insensitive match is only a fallback)."""
    for d in (inst_attrs, sd.template):
        if key in d:
            return d[key]
    for d in (inst_attrs, sd.template):
        for k, v in d.items():
            if k.lower() == key.lower():
                return v
    return None


def default_sym_dirs(pdk_root: str | None = None, xschem_share: str | None = None) -> list:
    """Library directories of the pinned toolchain on pw-server (TOOLCHAIN.md): PDK xschem libraries and xschem's
    own library (devices/)."""
    root = Path(pdk_root or "/media/lenovo/data2/netlist2schematic/pdk")
    share = Path(xschem_share or "/media/lenovo/data2/netlist2schematic/envs/eda/share/xschem/xschem_library")
    return [str(p) for p in (root / "sky130A/libs.tech/xschem", root / "ihp-sg13g2/libs.tech/xschem",
                             root / "ihp-sg13g2/libs.tech/xschem/sg13g2_pr", share, share / "devices")]


def read_sch(path: str, sym_dirs: list) -> Schematic:
    """Schematic IR of a designer .sch file (devices with pins mapped to device roles, wires, labels, ports, rails).

    sch.meta['xschem'] holds the reader's netlist view: {'devices': {name: {kind, model, pins{role: net}, params,
    sym, inst}}, 'pin_attach': {(name, role): [wire|label|pin, ...]}, 'unresolved': [...], 'ignored': [...],
    'nets': [...]}; sch.meta['circuit'] is the extracted Circuit (device names = drawing names)."""
    p = Path(path)
    parsed = parse_xschem(p.read_text(errors="ignore"))
    sch = Schematic(name=p.stem)
    cache: dict = {}
    uf = _UF()
    wires = []
    for k, (x1, y1, x2, y2, a) in enumerate(parsed["wires"]):
        wires.append(((x1, y1), (x2, y2), a))
        uf.find(("w", k))
    pin_nodes = []          # (node, (x, y), owner, role, kind_of_owner)
    labels: dict = {}       # name -> [node]
    devices: dict = {}
    unresolved, ignored = [], []
    for idx, ins in enumerate(parsed["instances"]):
        sd = load_sym(ins["sym"], sym_dirs, p.parent, cache, ins.get("embedded"))
        if sd is None:
            unresolved.append(ins["sym"])
            continue
        t = sd.type.lower()
        x0, y0, rot, flip = ins["x"], ins["y"], ins["rot"], ins["flip"]
        a = ins["attrs"]
        name = a.get("name") or f"inst{idx}"
        abs_pins = {r: (x0 + dx, y0 + dy) for r, (px, py) in sd.pins.items()
                    for dx, dy in [transform(px, py, rot, flip)]}
        corners = [transform(cx, cy, rot, flip) for cx, cy in ((sd.bbox[0], sd.bbox[1]), (sd.bbox[2], sd.bbox[3]),
                                                               (sd.bbox[0], sd.bbox[3]), (sd.bbox[2], sd.bbox[1]))]
        bx0 = x0 + min(c[0] for c in corners)
        by0 = y0 + min(c[1] for c in corners)
        bw = max(1.0, max(c[0] for c in corners) - min(c[0] for c in corners))
        bh = max(1.0, max(c[1] for c in corners) - min(c[1] for c in corners))
        if t in LABEL_TYPES:
            lab = a.get("lab") or _attr(a, sd, "lab") or ""
            role = {"ipin": "port", "opin": "port", "iopin": "port"}.get(t, "netlabel")
            base = Path(sd.ref).name.lower()
            if base == "gnd.sym":
                role = "gnd"
            elif base == "vdd.sym":
                role = "vdd"
            for r, (px, py) in abs_pins.items():
                node = ("l", idx, r)
                uf.find(node)
                pin_nodes.append((node, (px, py), name, r, "label"))
                labels.setdefault(lab, []).append(node)
            sym = Symbol(role, bw, bh, {r: (px - bx0, py - by0) for r, (px, py) in abs_pins.items()}, [])
            inst = Inst(id=f"x{idx}", sym=sym, x=bx0, y=by0, role=role, net=lab, label=lab)
            inst.attrs = {"xschem_sym": sd.ref, "xschem_type": t, "name": name}
            sch.add(inst)
            if role == "netlabel":
                sch.netlabels.append(inst.id)
            continue
        model = a.get("model") or _attr(a, sd, "model") or ""
        kind = sd.kind
        if kind is None:
            r = rule_for(model)
            kind = r.prim if r else None
        if kind is None or t in _IGNORE_TYPES or not sd.pins:
            ignored.append({"name": name, "sym": sd.ref, "type": t})
            continue
        if kind in ("nmos", "pmos") and sd.kind is None:
            kind = _mos_kind(model)
        order = [r for r in sd.pin_order]
        roles = roles_for(kind, _netlist_model(sd, a, model), len(order) + (1 if sd.body else 0))
        role_of = dict(zip(order, roles))
        pins_xy = {role_of[r]: abs_pins[r] for r in order if r in abs_pins}
        prefix = a.get("spiceprefix") or _attr(a, sd, "spiceprefix") or sd.attrs.get("spiceprefix") or ""
        if "@spiceprefix" not in sd.format:
            prefix = ""
        dname = name                                   # visible instance name (the IR device name)
        nl_name = f"{prefix}{name}"                    # the name xschem's netlister writes
        for sr, (px, py) in abs_pins.items():
            node = ("p", idx, role_of.get(sr, sr))
            uf.find(node)
            pin_nodes.append((node, (px, py), dname, role_of.get(sr, sr), "device"))
        if sd.body:
            body = a.get("body") or _attr(a, sd, "body") or ""
            node = ("p", idx, roles[-1])
            uf.find(node)
            labels.setdefault(body, []).append(node)
        sym = Symbol(kind, bw, bh, {r: (px - bx0, py - by0) for r, (px, py) in pins_xy.items()}, [])
        # pins are stored already transformed (rotation and flip applied), so the Inst itself is never mirrored
        inst = Inst(id=f"x{idx}", sym=sym, x=bx0, y=by0, role="device", dev=dname, label=dname,
                    flipH=False, flipV=False)
        inst.attrs = {"xschem_sym": sd.ref, "xschem_type": t, "rot": rot, "flip": flip, "name": name}
        sch.add(inst)
        devices[dname] = {"kind": kind, "model": _netlist_model(sd, a, model), "inst": inst.id, "sym": sd.ref,
                          "netlist_name": nl_name, "prefix": prefix,
                          "idx": idx, "roles": [role_of[r] for r in order] + ([roles[-1]] if sd.body else []),
                          "params": _rendered_params(sd, a)}
    # ---- connectivity
    attach: dict = {}
    for k, (pa, pb, _) in enumerate(wires):
        for j, (qa, qb, _) in enumerate(wires):
            if j != k and (_on_segment(pa, qa, qb) or _on_segment(pb, qa, qb)):
                uf.union(("w", k), ("w", j))
    by_point: dict = {}
    owner_of = {}
    for node, xy, owner, role, okind in pin_nodes:
        owner_of[node] = owner
        by_point.setdefault(_key(*xy), []).append((node, okind))
        for k, (qa, qb, _) in enumerate(wires):
            if _on_segment(xy, qa, qb):
                uf.union(node, ("w", k))
                if okind == "device":
                    attach.setdefault((owner, role), set()).add("wire")
    for pt, nodes in by_point.items():
        for (n1, k1), (n2, k2) in zip(nodes, nodes[1:]):
            uf.union(n1, n2)
        if len(nodes) > 1:
            for n, k in nodes:
                if k == "device":
                    others = [kk for nn, kk in nodes if nn != n]
                    attach.setdefault((owner_of[n], n[2]), set()).update(
                        "label" if kk == "label" else "pin" for kk in others)
    for lab, nodes in labels.items():
        if not lab:
            continue
        for n in nodes[1:]:
            uf.union(nodes[0], n)
    # ---- net names: label name (sorted, ipin/opin first irrelevant) else #net<k>
    root_names: dict = {}
    for lab, nodes in sorted(labels.items()):
        if lab:
            root_names.setdefault(uf.find(nodes[0]), set()).add(lab)
    names: dict = {}
    auto = 0

    def net_of(node):
        nonlocal auto
        r = uf.find(node)
        if r not in names:
            labs = root_names.get(r)
            if labs:
                names[r] = sorted(labs, key=lambda s: (len(s), s))[0]
            else:
                auto += 1
                names[r] = f"#net{auto}"
        return names[r]
    for k, (pa, pb, a) in enumerate(wires):
        sch.wires.append(Wire(net=net_of(("w", k)), pts=[pa, pb]))
    devs = []
    expanded: dict = {}
    for dname, info in devices.items():
        idx = info["idx"]
        pins = {}
        for role in info["roles"]:
            node = ("p", idx, role)
            pins[role] = net_of(node)
        info["pins"] = pins
        elems = expand_label(dname)
        if len(elems) == 1:
            expanded[dname] = info
            continue
        # bus instance (M1[3:0], R[1..4]): one device per element; a bus net of the same width splits element-wise
        base_inst = sch.insts.pop(info["inst"])
        for k, el in enumerate(elems):
            epins = {}
            for role, net in pins.items():
                parts = expand_label(net) if not net.startswith("#") else [net]
                epins[role] = parts[k] if len(parts) == len(elems) else net
            iid = info["inst"] if k == 0 else f"{info['inst']}_{k}"
            ei = Inst(id=iid, sym=base_inst.sym, x=base_inst.x, y=base_inst.y, role="device", dev=el, label=el,
                      flipH=base_inst.flipH, flipV=False)
            ei.attrs = dict(base_inst.attrs, bus=dname)
            sch.add(ei)
            e = dict(info, pins=epins, inst=iid, netlist_name=f"{info['prefix']}{el}", bus=dname)
            expanded[el] = e
            for role in info["roles"]:
                if (dname, role) in attach:
                    attach[(el, role)] = attach[(dname, role)]
    devices = expanded
    for dname, info in devices.items():
        devs.append(Device(name=dname, kind=info["kind"], pins=dict(info["pins"]), model=info["model"],
                           params={k: v for k, v in info["params"].items()}))
    for inst in sch.insts.values():
        if inst.role in ("netlabel", "port", "gnd", "vdd") and inst.net == "":
            inst.net = None
    sch.meta["xschem"] = {"devices": devices, "pin_attach": {f"{k[0]}|{k[1]}": sorted(v) for k, v in attach.items()},
                          "unresolved": unresolved, "ignored": ignored, "nets": sorted(set(names.values())),
                          "version": parsed.get("version"), "path": str(p)}
    sch.meta["circuit"] = Circuit(name=p.stem, devices=devs)
    return sch


def _netlist_model(sd: SymDef, a: dict, model: str) -> str:
    """Model name as the netlister writes it: the format token that contains @model (e.g. sky130_fd_pr__@model)."""
    if not model:
        return ""
    m = re.search(r"(\S*)@model(\S*)", sd.format)
    if m and "=" not in m.group(1):
        return f"{m.group(1)}{model}{m.group(2)}".strip("'\"")
    return model


# ----------------------------------------------------------------------------------------------- parameters
COMPARE_KEYS = ("w", "l", "nf", "ng", "m", "mult")
_SI = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "mil": 25.4e-6, "u": 1e-6, "n": 1e-9, "p": 1e-12,
       "f": 1e-15, "a": 1e-18}
_NUM = re.compile(r"(?<![\w.])(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)(meg|mil|[tgkmunpfa])?(?![\w])", re.I)
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}


def eval_value(text):
    """Numeric value of a SPICE parameter text: SI-suffixed literal or a simple arithmetic expression of literals
    (quotes and braces stripped). None if not evaluable."""
    if text is None:
        return None
    s = str(text).strip().strip("'\"{}").strip()
    if not s:
        return None
    s2 = _NUM.sub(lambda m: repr(float(m.group(1)) * _SI.get((m.group(2) or "").lower(), 1.0)), s)
    try:
        node = ast.parse(s2, mode="eval").body
    except SyntaxError:
        return None

    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        raise ValueError
    try:
        return ev(node)
    except (ValueError, ZeroDivisionError, OverflowError, TypeError):
        return None


def _rendered_params(sd: SymDef, a: dict) -> dict:
    """Values of the compared keys as the netlister writes them: each `key=expr` token of the symbol format (lvs_format
    is not used) with @attr replaced by the instance attribute (else the template default). Keys not in the format
    fall back to the instance/template attribute of the same name."""
    out = {}
    fmt = re.sub(r"\\?\n\s*\+?", " ", sd.format)      # multi-line formats ('\n+' continuations)
    for tok in tokenize_line(fmt):
        if "=" not in tok:
            continue
        k, v = tok.split("=", 1)
        k = k.strip().lower()
        if k not in COMPARE_KEYS:
            continue
        if "[" in v or "]" in v:          # Tcl expression inside tcleval(...): fall back to the attribute below
            continue
        v2 = re.sub(r"@([A-Za-z_]\w*)", lambda m: str(_attr(a, sd, m.group(1)) or m.group(0)), v)
        out[k] = v2
    for k in COMPARE_KEYS:
        if k not in out:
            v = _attr(a, sd, k)
            if v is not None and "@" not in str(v):
                out.setdefault(k, v)
    return out


# ----------------------------------------------------------------------------------------------- xschem's netlist
def parse_netlist_top(spice_text: str, pdk: str | None = None) -> dict:
    """Top-level devices of an xschem netlist (lines outside .subckt blocks; the commented **.subckt wrapper of a
    top-level netlist is the top): {netlist name: {'kind', 'model', 'pins': {role: net}, 'params': {k: text},
    'netlist_name', 'drawing_name'}}."""
    devs, depth = {}, 0
    for ln in logical_lines(spice_text):
        s = ln.strip()
        low = s.lower()
        if not s or s.startswith("*"):
            continue
        if low.startswith(".subckt"):
            depth += 1
            continue
        if low.startswith(".ends"):
            depth = max(0, depth - 1)
            continue
        if depth or s.startswith("."):
            continue
        toks = tokenize_line(s)
        name = toks[0]
        letter = name[:1].upper()
        k = next((i for i, t in enumerate(toks[1:], 1) if "=" in t), len(toks))
        pos, params = toks[1:k], toks[k:]
        model, nets = "", pos
        if letter in "XMQD" or (letter in "RCL" and len(pos) >= 3 and rule_for(pos[-1], pdk)):
            model, nets = (pos[-1], pos[:-1]) if pos else ("", [])
        elif letter in "RCL" and len(pos) >= 3:
            nets = pos[:2]
        elif letter in "VI":
            nets = pos[:2]
        r = rule_for(model, pdk) if model else None
        if r:
            kind = r.prim
        elif letter == "M":
            kind = _mos_kind(model)
        elif letter == "Q":
            kind = "pnp" if "pnp" in model.lower() else "npn"
        else:
            kind = {"R": "res", "C": "cap", "L": "ind", "D": "diode", "V": "vsrc", "I": "isrc", "E": "vcvs",
                    "G": "vccs", "F": "cccs", "H": "ccvs", "X": "subckt"}.get(letter, "generic")
        roles = roles_for(kind, model, len(nets))
        pv = {}
        for t in params:
            kk, vv = t.split("=", 1)
            pv[kk.strip().lower()] = vv
        devs[name] = {"kind": kind, "model": model, "pins": dict(zip(roles, nets)), "params": pv,
                      "netlist_name": name, "drawing_name": drawing_name(name)}
    return devs


# ----------------------------------------------------------------------------------------------- validation
def _num_equal(a, b) -> bool:
    va, vb = eval_value(a), eval_value(b)
    if va is not None and vb is not None:
        return math.isclose(va, vb, rel_tol=1e-9, abs_tol=1e-30)
    return re.sub(r"[\s'\"{}]", "", str(a)).lower() == re.sub(r"[\s'\"{}]", "", str(b)).lower()


def validate_reference(sch, spice_text: str, pdk: str | None = None) -> dict:
    """Two-way validation of a reference drawing read by read_sch against xschem's own netlist of the same .sch:
    device set, device class, a consistent net bijection through every device pin (topology, bulk included), and the
    attributes W, L, nf/ng, m/mult; plus the pin-coordinate match (every device pin lies on a wire, a label or another
    pin of the net xschem assigns). Returns {'two_way', 'pin_match', 'issues', 'n_devices', 'net_map'}."""
    info = sch.meta.get("xschem") or {}
    rd = info.get("devices") or {}
    nd = parse_netlist_top(spice_text, pdk)
    issues = []
    rnames = {d.get("netlist_name", k).lower(): k for k, d in rd.items()}     # compared under xschem's netlist names
    nnames = {k.lower(): k for k in nd}
    for k in sorted(set(rnames) - set(nnames)):
        issues.append(f"device {rnames[k]} not in xschem's netlist")
    for k in sorted(set(nnames) - set(rnames)):
        issues.append(f"netlist device {nnames[k]} not read from the drawing")
    if info.get("unresolved"):
        issues.append(f"unresolved symbols: {sorted(set(info['unresolved']))[:5]}")
    fwd, bwd = {}, {}
    for k in sorted(set(rnames) & set(nnames)):
        a, b = rd[rnames[k]], nd[nnames[k]]
        if a["kind"] != b["kind"]:
            issues.append(f"{rnames[k]}: class {a['kind']} vs netlist {b['kind']}")
        if set(a["pins"]) != set(b["pins"]):
            issues.append(f"{rnames[k]}: pins {sorted(a['pins'])} vs netlist {sorted(b['pins'])}")
        for role in sorted(set(a["pins"]) & set(b["pins"])):
            rn, nn = a["pins"][role], b["pins"][role]
            if fwd.setdefault(rn, nn) != nn or bwd.setdefault(nn, rn) != rn:
                issues.append(f"{rnames[k]}.{role}: net {rn} -> {nn} breaks the bijection "
                              f"({rn}->{fwd.get(rn)}, {nn}<-{bwd.get(nn)})")
        for key in COMPARE_KEYS:
            if key in a["params"] and key in b["params"] and not _num_equal(a["params"][key], b["params"][key]):
                issues.append(f"{rnames[k]}: {key}={a['params'][key]} vs netlist {b['params'][key]}")
    two_way = not issues
    attach = info.get("pin_attach") or {}
    dangling = []
    for dn, d in rd.items():
        inst = sch.insts.get(d["inst"])
        for role in d["roles"]:
            if inst is not None and role not in inst.sym.pins:
                continue                       # body bound by name (@body): no coordinate
            if not attach.get(f"{dn}|{role}"):
                dangling.append(f"{dn}.{role}")
    pin_match = two_way and not dangling
    if dangling:
        issues.append(f"pins not on a wire, label or pin: {dangling[:10]}")
    return {"two_way": two_way, "pin_match": pin_match, "issues": issues, "n_devices": len(rd),
            "net_map": fwd, "dangling_pins": dangling}


def wired_pin_share(sch) -> float:
    """Share of device pins attached to at least one wire segment (end point or interior), from the drawn geometry
    (works for any Schematic IR: xschem, LTspice, generated drawings)."""
    segs = []
    for w in sch.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            segs.append((tuple(a), tuple(b)))
    tot = ok = 0
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        for r in inst.sym.pins:
            xy = inst.pin_xy(r)
            tot += 1
            ok += any(_on_segment(xy, a, b) for a, b in segs)
    return ok / tot if tot else 0.0


def accept_reference(sch, spice_text: str, pdk: str | None = None, min_wired: float = 0.5) -> dict:
    """Automatic reference acceptance (METHOD_V3 §4.4): two-way validation, pin-coordinate match and
    wired_pin_share >= min_wired. Returns the validation record plus 'wired_pin_share' and 'accepted'."""
    v = validate_reference(sch, spice_text, pdk)
    w = wired_pin_share(sch)
    v["wired_pin_share"] = w
    v["accepted"] = bool(v["two_way"] and v["pin_match"] and w >= min_wired)
    if w < min_wired:
        v["issues"].append(f"wired_pin_share {w:.2f} < {min_wired}")
    return v


__all__ = ["read_sch", "validate_reference", "wired_pin_share", "accept_reference", "parse_xschem", "parse_attrs",
           "parse_netlist_top", "transform", "resolve_sym", "default_sym_dirs", "eval_value", "roles_for"]
