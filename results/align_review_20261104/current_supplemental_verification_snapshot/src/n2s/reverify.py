"""Re-verification of an edited file (WP-E; I7 §4.9; ROUND3_PLAN.md §2.1 item 3 authority rule).

  1. read (decode, wrappers, pages; n2s mode when the provenance header is present);
  2. lint (errors): UnrecognizedElectricalCell, UnattachedPin, DanglingWireEnd, LabelConflict, NetNameConflict,
     NetNameSplit, DuplicateInstance, KindSymbolMismatch, ImpliedBulkUnresolved, ParamUnparseable,
     ExtraPageWithElectricalCells; warning FreeTextNearWire;
  3. visible consistency: shown text vs display.render_text(stored data) -> VisibleTextMismatch / NotVisible;
  4. re-netlist with attributes and names; the directives box is parsed with its own ledger;
  5. references: RefUnresolved / RefWrongKind, unresolved B/VALUE V()/I(), testbench v(x)/i(Vx);
  6. verdict only from graph.verify(source, ren) with binding (I1/I2); a typed diff (DeviceAdded/Removed/KindChanged/
     ModelChanged/ParamChanged/RefChanged, PinMoved/NetsMerged/NetSplit/PortRebound/NetRenamed) for diagnostics;
  7. verified follows the composed design-preservation contract; geometric visibility is reported separately as
     lint['certificate']['visible_full']. sim=True adds ngspice on the xschem path (simcheck).
Repairs are explicit: relabel (regenerate S from D) and adopt_visible (parse S into D, report the change).

Sources of each piece (so this module works with the round-2 file layer and keeps working when WP-D/WP-C/WP-B land):
  * cells: read here from the XML (bare mxCell, <object>/<UserObject> wrappers, compressed diagrams, pages); the
    geometry goes through drawio.read_drawio (WP-D) on a normalized copy (first page, wrappers unwrapped, wire
    n2s_net kept as naming hint) and extract.extract (WP-D) gives the re-netlisted connectivity;
  * stored data D of a device cell: its n2s_* attributes (on the wrapper or the mxCell); a legacy cell without them
    is checked against the source device it was generated for (its identity, see below);
  * identity of a device cell (correspondence for the diff and the references, never for the verdict): n2s_name,
    else the writer's 'dev_<name>' id, else its visible name;
  * draw.io verdict: pipeline.evaluate with the complete r3 contract, plus the independent edit lint below.
    Verification exceptions fail closed; there is no weaker fallback acceptance. The native xschem path combines
    name-pinned geometry with attribute/reference/card verification. Report.lint['verify_path'] records the path.
"""
from __future__ import annotations

import base64
import html as _html
import re
import urllib.parse
import zlib
from dataclasses import dataclass, field
from pathlib import Path

try:
    import defusedxml.ElementTree as _DET
except ImportError:  # pragma: no cover
    _DET = None
import xml.etree.ElementTree as ET

from .verdict import Issue, make_issue  # noqa: F401  (Report.issues holds verdict.Issue records)

TOL = 1.5
ELECTRICAL_SHAPE = re.compile(r"(^|;)shape=mxgraph\.electrical\.", re.I)
N2S_ROLE_STYLE = re.compile(r"(^|;)n2s=(device|port|netlabel|gnd|vdd|vneg|body|wire|dot)\b")


@dataclass
class CircuitDiff:
    """Typed diff by identity (devices by n2s_name, nets through (device, pin role) incidences)."""
    items: list = field(default_factory=list)      # list[Issue] with part 'diff' codes
    heuristic: bool = False                        # True for files without identities (inexact matching)


@dataclass
class Report:
    verified: bool = False
    issues: list = field(default_factory=list)     # list[verdict.Issue]
    diff: CircuitDiff | None = None
    renetlist: object = None                       # netlist.Circuit re-netlisted from the file
    lint: dict = field(default_factory=dict)


# ============================================================================================ draw.io document
def _parse_xml(text: str):
    if _DET is not None:
        return _DET.fromstring(text)
    return ET.fromstring(text)  # pragma: no cover


def _inflate(data: str) -> str:
    raw = base64.b64decode(data)
    try:
        out = zlib.decompress(raw, -15).decode("utf-8")
    except zlib.error:
        out = raw.decode("utf-8")
    return urllib.parse.unquote(out)


def _style_dict(style: str) -> dict:
    d = {}
    for i, part in enumerate((style or "").split(";")):
        part = part.strip()
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
            d[k.strip()] = v.strip()
        elif i == 0:
            d.setdefault("shape", part)
            d[part] = "1"
        else:
            d[part] = "1"
    return d


@dataclass
class Cell:
    id: str
    el: object                 # the mxCell element
    holder: object = None      # <object>/<UserObject> wrapper or None
    page: int = 0
    attrs: dict = field(default_factory=dict)     # n2s_* data (wrapper attributes, else mxCell attributes)
    style: dict = field(default_factory=dict)
    raw_label: str = ""

    @property
    def vertex(self):
        return self.el.get("vertex") == "1"

    @property
    def edge(self):
        return self.el.get("edge") == "1"

    def label_text(self) -> str:
        if self.holder is not None:
            t = self.holder.get("label", "") or ""
            if self.holder.get("placeholders") == "1":
                t = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: self.holder.get(m.group(1), ""), t)
            return t
        t = self.el.get("value", "") or ""
        if self.el.get("placeholders") == "1":
            t = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: self.el.get(m.group(1), ""), t)
        return t

    def lines(self) -> list:
        from .display import decode_label
        return decode_label(self.label_text(), html=self.style.get("html") == "1")

    def role(self) -> str | None:
        return self.attrs.get("n2s_role") or self.style.get("n2s")

    def set_label(self, text: str):
        if self.holder is not None:
            self.holder.set("label", text)
            self.holder.attrib.pop("placeholders", None)
        else:
            self.el.set("value", text)

    def set_attr(self, k: str, v: str):
        (self.holder if self.holder is not None else self.el).set(k, v)


class DrawioDoc:
    """The cells of a draw.io file (all pages), editable in place and serializable."""

    def __init__(self, text: str):
        self.root = _parse_xml(text)
        self.compressed = False
        self.pages = []                       # list of mxGraphModel elements
        if self.root.tag == "mxGraphModel":
            self.pages.append(self.root)
        else:
            for dg in self.root.iter("diagram"):
                m = dg.find("mxGraphModel")
                if m is None and (dg.text or "").strip():
                    m = _parse_xml(_inflate(dg.text.strip()))
                    dg.text = None
                    dg.append(m)
                    self.compressed = True
                if m is not None:
                    self.pages.append(m)
        self.cells = []
        self.by_id = {}
        for pi, model in enumerate(self.pages):
            r = model.find("root")
            if r is None:
                continue
            for child in list(r):
                if child.tag in ("object", "UserObject"):
                    inner = child.find("mxCell")
                    if inner is None:
                        continue
                    cid = child.get("id")
                    attrs = {k: v for k, v in child.attrib.items() if k not in ("id", "label", "placeholders")}
                    cell = Cell(cid, inner, child, pi, attrs, _style_dict(inner.get("style", "")))
                elif child.tag == "mxCell":
                    cid = child.get("id")
                    attrs = {k: v for k, v in child.attrib.items() if k.startswith("n2s")}
                    cell = Cell(cid, child, None, pi, attrs, _style_dict(child.get("style", "")))
                else:
                    continue
                self.cells.append(cell)
                if cid is not None and pi == 0:
                    self.by_id[cid] = cell

    def header(self) -> dict:
        for c in self.cells:
            if c.page == 0 and (c.attrs.get("n2s_version") or c.attrs.get("n2s_source_sha256")):
                return c.attrs
        return {}

    def to_text(self) -> str:
        return ET.tostring(self.root, encoding="unicode")

    def normalized(self) -> str:
        """Page 1 as a bare-mxCell file the round-2 reader understands: wrappers unwrapped (visible label as value,
        placeholders resolved), the wire naming hint n2s_net moved into the style's n2snet."""
        cells = []
        for c in self.cells:
            if c.page != 0:
                continue
            el = ET.Element("mxCell", {k: v for k, v in c.el.attrib.items()})
            if c.id is not None:
                el.set("id", c.id)
            if c.holder is not None:
                el.set("value", c.label_text())
                net = c.attrs.get("n2s_net")
                if net and c.edge and "n2snet=" not in el.get("style", ""):
                    el.set("style", el.get("style", "") + f"n2snet={net};")
            for sub in list(c.el):
                el.append(sub)
            cells.append(el)
        mx = ET.Element("mxfile", {"host": "n2s"})
        dg = ET.SubElement(mx, "diagram", {"name": "page1"})
        model = ET.SubElement(dg, "mxGraphModel")
        r = ET.SubElement(model, "root")
        for el in cells:
            r.append(el)
        return ET.tostring(mx, encoding="unicode")


# ============================================================================================ helpers
def _issue(issues, code, ref=None, cell=None, detail=None, severity=None):
    issues.append(make_issue(code, ref, cell, detail, severity))


def _fold(s, dialect="spice"):
    from .spice.numbers import CASE_SENSITIVE
    return s if dialect in CASE_SENSITIVE else str(s).lower()


def _txt(v):
    return "" if v is None else str(getattr(v, "text", v))


def _load_source(source):
    """Circuit from a Circuit, a deck text or a path (None stays None)."""
    if source is None or hasattr(source, "devices"):
        return source
    from .netlist import parse_top
    s = str(source)
    if "\n" not in s and len(s) < 4096:
        p = Path(s)
        if p.exists():
            return parse_top(p.read_text(encoding="utf-8", errors="replace"), p.stem,
                             profile="r3", file=str(p), base_dir=p.parent)
    return parse_top(s, "source", profile="r3")


def _read_input(file_or_text) -> str:
    s = file_or_text
    if isinstance(s, (bytes, bytearray)):
        return s.decode("utf-8", errors="replace")
    s = str(s)
    if "\n" not in s and "<" not in s and len(s) < 4096 and Path(s).exists():
        return Path(s).read_text(encoding="utf-8", errors="replace")
    return s


def _detect_fmt(text: str) -> str:
    t = text.lstrip()
    if t.startswith("v {xschem") or t.startswith("v {"):
        return "sch"
    if t.startswith("<"):
        return "drawio"
    return "spice"


# ---------------------------------------------------------------------------------------------- stored data (D)
_PREFIX_P = "n2s_p_"


def stored_device(cell: Cell, kind: str | None, name: str, *, dialect: str | None = None):
    """netlist.Device built from a cell's n2s_* attributes (None when the cell carries no stored data)."""
    from .netlist import Device
    from .spice.numbers import CASE_SENSITIVE
    a = cell.attrs
    keys = [k for k in a if k.startswith(_PREFIX_P)] + [k for k in ("n2s_value", "n2s_area") if k in a]
    if not (keys or "n2s_model" in a or "n2s_kind" in a):
        return None
    params = {}
    for k in a:
        if k.startswith(_PREFIX_P):
            key = k[len(_PREFIX_P):]
            params[key if dialect in CASE_SENSITIVE else key.lower()] = a[k]
    if "n2s_value" in a and "value" not in params:
        params["value"] = a["n2s_value"]
    if "n2s_area" in a and "area" not in params:
        params["area"] = a["n2s_area"]
    if a.get("n2s_ref_ctrl"):
        params["ctrl"] = a["n2s_ref_ctrl"]
    refs = {}
    if a.get("n2s_ref_ctrl"):
        refs["ctrl"] = a["n2s_ref_ctrl"]
    lrefs = [a[k] for k in sorted(a) if re.fullmatch(r"n2s_ref_\d+", k)]
    if lrefs:
        refs["l"] = lrefs
    d = Device(name=name, kind=a.get("n2s_kind") or kind or "", pins={}, model=a.get("n2s_model", ""),
               params=params, dialect=dialect)
    d.refs = refs
    d.letter = a.get("n2s_letter", "")
    d.expr = a.get("n2s_expr") or None
    if a.get("n2s_kind_source"):     # the display plan shows the model token on heuristic-kind devices (display.py);
        d.kind_source = a["n2s_kind_source"]   # without it, every ALIGN 'n'/'p' device was a false VisibleTextMismatch
    return d


NET_ANNOT_PX = 6.0     # a node-name text must lie within this distance of a wire of its net (net_annotations: 3 px)


def _box_seg_dist(box, a, b) -> float:
    """Distance between an axis-aligned box (x0, y0, x1, y1) and an axis-aligned segment a-b."""
    dx = max(box[0] - max(a[0], b[0]), min(a[0], b[0]) - box[2], 0.0)
    dy = max(box[1] - max(a[1], b[1]), min(a[1], b[1]) - box[3], 0.0)
    return (dx * dx + dy * dy) ** 0.5


def _abs_box(c: Cell, doc) -> tuple | None:
    """Absolute (x0, y0, x1, y1) of a vertex cell (parent-relative draw.io geometry summed over vertex ancestors)."""
    g = c.el.find("mxGeometry")
    if g is None:
        return None
    try:
        x, y = float(g.get("x", 0)), float(g.get("y", 0))
        w, h = float(g.get("width", 0)), float(g.get("height", 0))
    except ValueError:
        return None
    p, seen = doc.by_id.get(c.el.get("parent")), set()
    while p is not None and p.vertex and p.id not in seen:
        seen.add(p.id)
        pg = p.el.find("mxGeometry")
        if pg is not None:
            x += float(pg.get("x", 0) or 0)
            y += float(pg.get("y", 0) or 0)
        p = doc.by_id.get(p.el.get("parent"))
    return (x, y, x + w, y + h)


def _check_net_annotations(doc, sch, src, ren, geo, issues, lint):
    """Node names (n2s.net_annotations, cells with n2s_annot='net'): the wires within NET_ANNOT_PX of the text must all
    belong to ONE drawn net, and that net must be the named SOURCE net under the correspondence that pins every device
    to its visible name (_pinned_net_mapping: symmetric pins and MOS drain/source handled as in the verdict; the
    wires' stored n2s_net is not trusted). A node name beside two drawn nets, beside another net, or beside no wire is
    an error: a visible name must never mislead. The cells are read from the document (the bare-cell schematic of
    this module drops the <object> attributes)."""
    from .extract import wire_nets as _wire_nets
    notes = []
    for c in doc.by_id.values():
        if c.vertex and c.attrs.get("n2s_annot") == "net":
            box = _abs_box(c, doc)
            text = " ".join(c.lines()).strip()
            if box is not None and text:
                notes.append((c.id, text, box))
    if not notes:
        return
    drawn_of = {k: net for k, (net, _rail) in _wire_nets(sch).items()}
    mapping = _pinned_net_mapping(src, ren) if src is not None else None
    checked = 0
    for cid, text, box in notes:
        near = {drawn_of.get(wk[1]) for wk, a, b in geo["segs"] if _box_seg_dist(box, a, b) <= NET_ANNOT_PX}
        if not near:
            _issue(issues, "NetAnnotationDetached", text, cid, f"node name {text!r} is beside no wire")
            continue
        if len(near) > 1 or None in near:
            _issue(issues, "NetAnnotationMismatch", text, cid,
                   f"node name {text!r} sits beside {len(near)} drawn nets")
            continue
        drawn = near.pop()
        named = mapping.get(drawn) if mapping is not None else (drawn if src is None else None)
        dialect = getattr(src, "dialect", None) or getattr(ren, "dialect", None) or "spice"
        if named is None or _fold(named, dialect) != _fold(text, dialect):
            _issue(issues, "NetAnnotationMismatch", text, cid,
                   f"node name {text!r} sits beside the drawn net that is source net {named!r}")
            continue
        checked += 1
    lint["net_annotations"] = {"n": len(notes), "checked": checked}


def _pinned_net_mapping(src, ren) -> dict | None:
    """{drawn net: source net} under the isomorphism that pins every device to its visible name (the correspondence
    of _name_pinned_verdict); None when the devices or the connectivity do not correspond."""
    import networkx as nx
    from networkx.algorithms import isomorphism as iso

    from .graph import _role_label

    # Both graphs use the source's already parsed naming authority. The drawn
    # extraction's default dialect must not turn case-sensitive identities into aliases.
    dialect = getattr(src, "dialect", None) or getattr(ren, "dialect", None) or "spice"

    def graph(c):
        g = nx.Graph()
        for d in c.devices:
            if d.kind == "coupling":
                continue
            dnode = ("D", _fold(d.name, dialect))
            g.add_node(dnode, label=("D", d.kind, _fold(d.name, dialect)))
            for role, net in d.pins.items():
                nn = ("N", net)
                if nn not in g:
                    g.add_node(nn, label=("N",))
                lab = _role_label(d.kind, role)
                if g.has_edge(dnode, nn):
                    g[dnode][nn]["roles"] = tuple(sorted(g[dnode][nn]["roles"] + (lab,)))
                else:
                    g.add_edge(dnode, nn, roles=(lab,))
        return g

    ga, gb = graph(src), graph(ren)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return None
    gm = iso.GraphMatcher(gb, ga, node_match=lambda x, y: x["label"] == y["label"],
                          edge_match=lambda x, y: x["roles"] == y["roles"])
    if not gm.is_isomorphic():
        return None
    return {k[1]: v[1] for k, v in gm.mapping.items() if k[0] == "N"}


def _src_copy(dev, name=None):
    from .netlist import Device
    d = Device(name=name or dev.name, kind=dev.kind, pins=dict(dev.pins), model=dev.model, params=dict(dev.params or {}))
    for f in ("letter", "spiceprefix", "params_raw", "refs", "expr", "dialect", "pin_params"):
        if hasattr(dev, f):
            setattr(d, f, getattr(dev, f) if not isinstance(getattr(dev, f), dict) else dict(getattr(dev, f)))
    return d


# ---------------------------------------------------------------------------------------------- connectivity (lint)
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
            self.p[ra] = rb


def _on_seg(p, a, b, tol=TOL):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if abs(ax - bx) <= tol:
        return abs(px - ax) <= tol and min(ay, by) - tol <= py <= max(ay, by) + tol
    if abs(ay - by) <= tol:
        return abs(py - ay) <= tol and min(ax, bx) - tol <= px <= max(ax, bx) + tol
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + t * dx, ay + t * dy
    return (px - qx) ** 2 + (py - qy) ** 2 <= tol * tol


def _near(p, q, tol=TOL):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


def _components(sch, iface=None):
    """Geometric components of a drawing: pins, wire segments, dots, plus labels joined by name. Returns
    Resolved rail glyphs use the same names as explicit labels; only declared aliases that are actually shown
    may change a text-less glyph's meaning. Returns (uf, info) with info = {'pins': [(key, xy)], 'segs': [...],
    'ends': [...], 'names': {key: (name, cell)}}."""
    from . import railspec
    from .binding import _read_view
    view = _read_view(sch)
    aliases = view.alias_cells if not any(i.code == "AliasConflict" for i in view.issues) else {}
    uf = _UF()
    pins, names = [], {}
    for inst in sch.insts.values():
        for role in inst.sym.pins:
            key = ("pin", inst.id, role)
            uf.find(key)
            pins.append((key, inst.pin_xy(role)))
        if inst.role in ("netlabel", "port") and (inst.label or inst.net):
            nm = (inst.label or inst.net).strip()
            names[("pin", inst.id, "t")] = (nm, inst.id)
            uf.union(("pin", inst.id, "t"), ("name", railspec.key(nm, iface)))
        elif inst.role in ("gnd", "vdd", "vneg", "body"):
            nm = railspec.resolve(inst.role, (inst.label or "").strip(), iface, aliases)
            if isinstance(nm, str) and nm:
                names[("pin", inst.id, "t")] = (nm, inst.id)
                uf.union(("pin", inst.id, "t"), ("name", railspec.key(nm, iface)))
    dots = [(("dot", did), (x, y)) for did, (x, y, _n) in sch.dots.items()]
    segs, ends = [], []
    for k, w in enumerate(sch.wires):
        uf.find(("w", k))
        for a, b in zip(w.pts, w.pts[1:]):
            segs.append((("w", k), a, b))
        ends += [(("w", k), w.pts[0]), (("w", k), w.pts[-1])]
    for key, p in pins + dots:
        for wk, a, b in segs:
            if _on_seg(p, a, b):
                uf.union(key, wk)
    dangling = []
    for wk, p in ends:
        touched = False
        for wk2, a, b in segs:
            if wk2 != wk and _on_seg(p, a, b):
                uf.union(wk, wk2)
                touched = True
        if not touched and not any(_near(p, q) for _, q in pins + dots):
            dangling.append((wk, p))
    for i in range(len(pins)):
        for j in range(i + 1, len(pins)):
            if _near(pins[i][1], pins[j][1]):
                uf.union(pins[i][0], pins[j][0])
    return uf, {"pins": pins, "segs": segs, "dangling": dangling, "names": names}


# ============================================================================================ the check
def reverify(file_or_text, source=None, fmt: str = "auto", sim: bool = False, policy: str | None = None) -> Report:
    """Re-verify a .drawio or .sch file (path or text) against its source (Circuit, deck text/path, or None = the
    provenance recorded in the file)."""
    text = _read_input(file_or_text)
    f = _detect_fmt(text) if fmt == "auto" else fmt
    src = _load_source(source)
    if f == "sch":
        return _reverify_sch(text, src, sim)
    if f != "drawio":
        raise ValueError(f"reverify: unsupported format {f!r}")
    return _reverify_drawio(text, src, policy)


def _identity(cell: Cell, visible: str | None, src_names: dict, dialect="spice") -> str | None:
    """Source device a cell was generated for: n2s_name, else the writer's 'dev_<name>' id, else its visible name."""
    nm = cell.attrs.get("n2s_name")
    if nm:
        return src_names.get(_fold(nm, dialect), nm)
    if cell.id and cell.id.startswith("dev_"):
        cand = cell.id[4:]
        if _fold(cand, dialect) in src_names:
            return src_names[_fold(cand, dialect)]
    if visible and _fold(visible, dialect) in src_names:
        return src_names[_fold(visible, dialect)]
    return None


def _reverify_drawio(text: str, src, policy: str | None) -> Report:
    from . import display as DSP
    from . import semantics as S
    from .drawio import read_drawio
    from .extract import SYM_KIND, extract
    from .netlist import Circuit, is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
    from .spice.numbers import CASE_SENSITIVE
    source_dialect = getattr(src, "dialect", None)
    case_sensitive_source = source_dialect in CASE_SENSITIVE
    dialect = source_dialect if case_sensitive_source else "spice"
    issues, lint = [], {}
    try:
        doc = DrawioDoc(text)
        sch = read_drawio(doc.normalized(), name="reverify")
    except Exception as e:  # noqa: BLE001  -- unreadable file: report, never crash
        _issue(issues, "UnrecognizedElectricalCell", None, None, f"unreadable draw.io file: {e}")
        return Report(False, issues, None, None, {"unreadable": str(e)})
    header = doc.header()
    lint["mode"] = "n2s" if header else "legacy"
    src_names = {_fold(d.name, dialect): d.name for d in (src.devices if src is not None else [])}
    src_dev = {d.name: d for d in (src.devices if src is not None else [])}

    # ---- 1. inventory: pages, unrecognized electrical cells, free text
    for c in doc.cells:
        if c.page > 0 and c.vertex and (ELECTRICAL_SHAPE.search(c.el.get("style", "")) or c.role()):
            _issue(issues, "ExtraPageWithElectricalCells", None, c.id, f"page {c.page + 1} holds electrical cell {c.id}")
    for c in doc.cells:
        if c.page != 0 or not c.vertex or c.id is None:
            continue
        st = c.el.get("style", "")
        inst = sch.insts.get(c.id)
        if inst is None and c.id not in sch.dots:
            if ELECTRICAL_SHAPE.search(st) or (c.role() and c.role() not in ("legend", "directives", "header", "annot",
                                                                                "alias", "container", "hport")):
                shape = c.style.get("shape", "")
                _issue(issues, "UnrecognizedElectricalCell", c.lines()[0] if c.lines() else None, c.id,
                       f"cell {c.id} ({shape or 'n2s ' + str(c.role())}, text {c.lines()!r}) is not a symbol the "
                       f"reader maps: added in the editor?")
        elif inst is not None and inst.role == "device" and ELECTRICAL_SHAPE.search(st):
            _issue(issues, "UnrecognizedElectricalCell", inst.label, c.id,
                   f"cell {c.id} uses draw.io's library shape {c.style.get('shape')}: not an n2s symbol")

    free = []
    for iid in [i.id for i in sch.insts.values() if i.role == "netlabel"]:
        c = doc.by_id.get(iid)
        if c is not None and not c.role():
            free.append(sch.insts.pop(iid))
    lint["untyped_text"] = [i.id for i in free]

    # ---- 2. devices: visible names, identity, stored data
    dev_cells = {}
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        cell = doc.by_id.get(inst.id)
        lines = cell.lines() if cell is not None else ([inst.label] if inst.label else [])
        vis = lines[0].split()[0] if lines and lines[0].split() else None
        inst.label = inst.dev = vis or ""
        ident = _identity(cell, vis, src_names, dialect) if cell is not None else None
        kind = (cell.attrs.get("n2s_kind") if cell is not None else None) or \
            ("subckt" if inst.sym.name.startswith("sub_") else SYM_KIND.get(inst.sym.name))
        dev_cells[inst.id] = {"inst": inst, "cell": cell, "lines": lines, "visible": vis, "ident": ident, "kind": kind}
        if cell is not None and cell.attrs.get("n2s_kind") and inst.sym.name in SYM_KIND and \
                SYM_KIND[inst.sym.name] != cell.attrs["n2s_kind"]:
            _issue(issues, "KindSymbolMismatch", ident or vis, inst.id,
                   f"{vis}: stored kind {cell.attrs['n2s_kind']} drawn with a {SYM_KIND[inst.sym.name]} symbol")
    seen = {}
    for iid, info in dev_cells.items():
        key = _fold(info["visible"] or "", dialect)
        if key:
            seen.setdefault(key, []).append(iid)
    for key, ids in seen.items():
        if len(ids) > 1:
            _issue(issues, "DuplicateInstance", dev_cells[ids[0]]["visible"], ",".join(ids),
                   f"instance name {dev_cells[ids[0]]['visible']} on {len(ids)} cells {ids}")

    # stored data D per identity (attributes; legacy cells: the source device they were generated for)
    stored, stored_real, d_devs = {}, {}, []
    for iid, info in dev_cells.items():
        cell, ident = info["cell"], info["ident"]
        nm = ident or info["visible"] or iid
        d = stored_device(cell, info["kind"], nm,
                          dialect=dialect if case_sensitive_source else None) if cell is not None else None
        if d is not None:
            stored_real[iid] = d
        elif ident is not None and ident in src_dev:      # legacy cell: checked against what it was generated from
            d = _src_copy(src_dev[ident])
        if d is None:
            continue
        stored[iid] = d
        d_devs.append(d)
        for k, v in (cell.attrs.items() if cell is not None else []):
            if k.startswith(_PREFIX_P):
                try:
                    S.canon_value(v, dialect, strict=True)
                except Exception as e:  # noqa: BLE001
                    _issue(issues, "ParamUnparseable", nm, iid, f"{nm}.{k[len(_PREFIX_P):]}={v!r}: {e}")
            if k.startswith("n2s_v_"):
                p = cell.attrs.get(_PREFIX_P + k[6:])
                try:
                    cv = S.canon_value(p, dialect, strict=False)
                    vv = S.canon_value(v, dialect, strict=False)
                    if cv.value is not None and vv.value is not None and cv.value != vv.value:
                        _issue(issues, "StaleValue", nm, iid, f"{nm}.{k[6:]}: cached {v} != evaluated {p}")
                except Exception:  # noqa: BLE001
                    pass
    d_circ = Circuit(name="stored", devices=d_devs, dialect=getattr(src, "dialect", None) if src is not None else None)

    # ---- 3. visible consistency (authority rule S == render(D))
    if policy is None:
        multi = any(len(i["lines"]) > 1 for i in dev_cells.values())
        policy = "dl" if (header or multi or any(i["cell"] is not None and stored_device(i["cell"], i["kind"], "x")
                                                  for i in dev_cells.values())) else "topology"
    lint["policy"] = policy
    try:
        plan = DSP.display_plan(d_circ, policy)
    except Exception as e:  # noqa: BLE001
        plan = None
        lint["display_error"] = str(e)
    for iid, info in dev_cells.items():
        d = stored.get(iid)
        if d is None:
            continue
        lines = info["lines"]
        try:
            ok, why = DSP.text_matches(d, lines, d_circ, policy, plan)
        except Exception as e:  # noqa: BLE001
            ok, why = False, f"{d.name}: visible text {lines!r} cannot be checked: {e}"
        if not ok:
            _issue(issues, "VisibleTextMismatch", d.name, iid,
                   f"visible label {lines!r} != stored data rendered as {DSP.render_text(d, d_circ, policy, plan)!r}: "
                   f"{why}")
    _check_legend_and_directives(doc, d_circ, src, policy, issues)

    # ---- 4. re-netlist (geometry -> connectivity; device names = visible names) and attributes into the devices
    ren, stats = extract(
        sch, name=(src.name if src is not None else "reverify"),
        **({"naming": "r3", "ir": "canon", "dialect": dialect} if case_sensitive_source else {}),
        net_aliases=getattr(getattr(src, "interface", None), "aliases", None),
        net_alias_dialect=(getattr(src, "dialect", None)
                           if getattr(getattr(src, "interface", None), "aliases", None) else None))
    by_inst = {}
    for d in ren.devices:
        iid = (d.params or {}).get("inst")
        by_inst[iid] = d
        info = dev_cells.get(iid)
        if info is None:
            continue
        sd = stored_real.get(iid)
        if sd is not None:
            d.model = sd.model
            d.params = {**{k: v for k, v in sd.params.items()}, "inst": iid}
            d.refs = dict(getattr(sd, "refs", {}) or {})
        elif info["lines"]:
            pt = DSP.parse_text(info["lines"], d.kind, dialect)
            if pt["model"] is not None:
                d.model = pt["model"].text
            d.params = {**{k: v.text for k, v in pt["params"].items()}, "inst": iid}
            if pt["refs"].get("ctrl"):
                d.params["ctrl"] = pt["refs"]["ctrl"]
    lint["extract"] = dict(stats)

    # ---- lint from the geometry
    from .railspec import key as rail_key
    iface = getattr(src, "interface", None)
    canonical_net = lambda name: rail_key(name, iface)
    uf, geo = _components(sch, iface)
    comp_names, comp_cells = {}, {}
    for key, (nm, cid) in geo["names"].items():
        r = uf.find(key)
        comp_names.setdefault(r, {})[canonical_net(nm)] = nm
        comp_cells.setdefault(r, []).append(cid)
    for r, names in comp_names.items():
        if len(names) > 1:
            vals = sorted(names.values(), key=str.lower)
            _issue(issues, "LabelConflict", "+".join(vals), ",".join(sorted(set(comp_cells[r]))),
                   f"net labels {vals} sit on one drawn net: the drawing merges named nets (conflict)")
    wire_nets = {}
    for k, w in enumerate(sch.wires):
        if w.net:
            wire_nets.setdefault(uf.find(("w", k)), set()).add(w.net)
    for r, nets in wire_nets.items():
        if len({canonical_net(n) for n in nets}) > 1:
            _issue(issues, "NetNameConflict", "+".join(sorted(nets)), None,
                   f"wires of one drawn net carry the source names {sorted(nets)}: the edit merged two source nets")
    by_name = {}
    for r, nets in wire_nets.items():
        for n in nets:
            by_name.setdefault(canonical_net(n), set()).add(r)
    for n, roots in by_name.items():
        if len(roots) > 1:
            _issue(issues, "NetNameSplit", n, None, f"source net {n} is drawn as {len(roots)} disconnected pieces")
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        for role in inst.sym.pins:
            key = ("pin", inst.id, role)
            r = uf.find(key)
            if sum(1 for m in uf.p if uf.find(m) == r) <= 1:
                _issue(issues, "UnattachedPin", f"{inst.label}.{inst.pin_map.get(role, role)}", inst.id,
                       f"pin {role} of {inst.label} touches nothing")
    for wk, p in geo["dangling"]:
        _issue(issues, "DanglingWireEnd", sch.wires[wk[1]].net or None, f"wire#{wk[1]}", f"wire end at {p} touches nothing")
    gnd_drawn = any(i.role == "gnd" for i in sch.insts.values()) or any(is_ground_by_name(n) for n, _ in geo["names"].values())
    vdd_drawn = any(i.role == "vdd" for i in sch.insts.values()) or any(is_supply_by_name(n) for n, _ in geo["names"].values())
    for inst in sch.insts.values():
        if inst.role == "device" and inst.sym.name in ("nmos3", "pmos3"):
            if (inst.sym.name == "nmos3" and not gnd_drawn) or (inst.sym.name == "pmos3" and not vdd_drawn):
                _issue(issues, "ImpliedBulkUnresolved", inst.label, inst.id,
                       f"{inst.label}: 3-terminal symbol but no drawn {'ground' if inst.sym.name == 'nmos3' else 'supply'} rail")
    for inst in free:
        c = doc.by_id.get(inst.id)
        x = _cell_xy(c) if c is not None else None
        if x is not None and any(_on_seg(x, a, b, 30) for _wk, a, b in geo["segs"]):
            _issue(issues, "FreeTextNearWire", inst.label, inst.id,
                   f"free text {inst.label!r} near a wire: untyped text is never a net name")
    _check_net_annotations(doc, sch, src, ren, geo, issues, lint)

    # ---- 5. references (by visible name: the drawing is the authority)
    vis_kind = {_fold(d.name, dialect): d.kind for d in ren.devices}
    for d in ren.devices:
        refs = S.raw_refs(d)
        ctrl = refs.get("ctrl")
        if ctrl is None and d.kind in ("cccs", "ccvs"):
            iid = (d.params or {}).get("inst")
            ident = dev_cells.get(iid, {}).get("ident")
            if ident in src_dev:
                ctrl = S.raw_refs(src_dev[ident]).get("ctrl")
                if ctrl:
                    d.params["ctrl"] = ctrl
        if ctrl:
            k = vis_kind.get(_fold(ctrl, dialect))
            if k is None:
                _issue(issues, "RefUnresolved", d.name, (d.params or {}).get("inst"),
                       f"{d.name}.ctrl={ctrl!r}: no instance {ctrl} in the drawing (renamed or deleted)")
            elif k != "vsrc":
                _issue(issues, "RefWrongKind", d.name, (d.params or {}).get("inst"),
                       f"{d.name}.ctrl={ctrl!r} is a {k}, not a voltage source")
        for lname in refs.get("l", []) if d.kind == "coupling" else []:
            if vis_kind.get(_fold(lname, dialect)) != "ind":
                _issue(issues, "RefUnresolved", d.name, None, f"{d.name}: coupled inductor {lname} not in the drawing")

    # ---- 6. use the same complete emitted-file contract as generation.
    # A binding-only result omits input accounting and the composed display checks.
    verdict_ok, path = False, "pipeline.evaluate:r3"
    if src is not None:
        try:
            from .config import profile
            from .pipeline import evaluate
            ev = evaluate(src, read_drawio(text, scene=True), via_drawio=False, cfg=profile("r3"))
            verdict_ok = bool(ev["verified"])
            lint["certificate"] = {k: ev.get(k) for k in (
                "schema", "verified", "input_complete", "exact_bound", "exact_attr", "lint_clean",
                "interface_complete", "visible_full", "verify_undecided", "issues")}
            for entry in ev.get("issue_details", []):
                issue = make_issue(entry["code"], entry.get("ref"), entry.get("cell"),
                                   entry.get("detail"), severity=entry.get("severity", "error"))
                if issue not in issues:
                    issues.append(issue)
        except Exception as e:  # noqa: BLE001
            lint["verification_error"] = str(e)
            _issue(issues, "VerifyUndecided", None, None, f"complete file verification failed: {e}")
    lint["verify_path"] = path
    diff = _diff_by_identity(src, ren, dev_cells) if src is not None else None
    from .verdict import ISSUE_CODES
    # V is geometric visibility, deliberately a separate level in schema 3.
    # Retain its findings without changing the electrical/semantic certificate.
    errors = [i for i in issues if i.severity == "error" and ISSUE_CODES[i.code].part != "V"]
    lint["codes"] = sorted({i.code for i in issues})
    verified = bool(src is not None and verdict_ok and not errors)
    return Report(verified, issues, diff, ren, lint)


def _card_text_lines(c) -> list:
    """Normalized card/testbench lines of a circuit as the directives box carries them (cards, K lines, testbench)."""
    from . import semantics as S
    from .eda import names as N
    from .eda.spice_out import _card_lines, _directive_lines, _subckt_lines, device_tokens
    nm = N.NameMap("spice")
    lines = _card_lines(c, nm, "spice") + [" ".join(device_tokens(d, nm)) for d in c.devices if d.kind == "coupling"]
    lines += _directive_lines(c)
    if any(d.kind == "subckt" for d in c.devices):    # round 5: undrawn definitions are C1 cards (as in the
        lines += _subckt_lines(c, nm, "spice")          # certificate, semantics C1 'subckt'); none before round 5
    return sorted(S.norm_card_text(x) for x in lines if x.strip())


def _without_carried_cards(src, doc):
    """Round 7 (generality, Repr.quiet_cards): the source without the type-only `.model` cards that the drawing's
    devices carry (n2s_model_type, see extract._carried_cards): those cards are not lines of the directives box.
    Unchanged (the same object) when no device carries one."""
    import copy

    from .display import type_only_cards
    carried = {}
    for c in doc.cells:
        if c.page == 0 and c.attrs.get("n2s_model_type") and c.attrs.get("n2s_model"):
            carried[str(c.attrs["n2s_model"]).strip().lower()] = str(c.attrs["n2s_model_type"]).lower()
    if not carried:
        return src
    drop = {m for m, t in type_only_cards(src).items() if carried.get(m.lower()) == t.lower()}
    out = copy.copy(src)
    out.models = {k: v for k, v in (src.models or {}).items() if k not in drop}
    return out


def _check_legend_and_directives(doc, d_circ, src, policy, issues):
    """S == D for the legend cell (I1 'distinguish + legend') and part C for the directives box (its statements
    against the source's cards and testbench, as normalized text)."""
    from . import display as DSP
    from . import semantics as S
    for c in doc.cells:
        if c.page != 0:
            continue
        role = c.role()
        if role == "legend" and policy == "dl":
            got = DSP.parse_legend(c.lines(), getattr(d_circ, "dialect", None) or "spice")
            want = {(k, (m.lower() if m else None)): v for (k, m), v in DSP.legend(d_circ).items()}
            got = {(k, (m.lower() if m else None)): v for (k, m), v in got.items()}
            if got != want:
                _issue(issues, "VisibleTextMismatch", "legend", c.id,
                       f"legend shows {sorted((k, m) for k, m in got)} with values that differ from the stored data "
                       f"{sorted((k, m) for k, m in want)}")
        elif role == "directives" and src is not None:
            text = c.attrs.get("n2s_text") or "\n".join(c.lines())
            got = sorted(S.norm_card_text(x) for x in text.splitlines() if x.strip() and not x.strip().startswith("*"))
            want = _card_text_lines(_without_carried_cards(src, doc))
            if got != want:
                missing = sorted(set(want) - set(got))
                extra = sorted(set(got) - set(want))
                _issue(issues, "CardMismatch", "directives", c.id,
                       f"directives box differs from the source cards: missing {missing[:5]}, extra {extra[:5]}")


def _cell_xy(c: Cell):
    g = c.el.find("mxGeometry")
    if g is None:
        return None
    try:
        x, y = float(g.get("x", 0)), float(g.get("y", 0))
        w, h = float(g.get("width", 0)), float(g.get("height", 0))
    except ValueError:
        return None
    return (x + w / 2, y + h / 2)


# ---------------------------------------------------------------------------------------------- name-pinned verdict
def _name_pinned_verdict(src, ren, sch, issues, attrs: bool = True) -> bool:
    """Devices bound by visible instance name; nets by an isomorphism that pins every device to its name; every
    visible net name must denote the same-named source net; attributes per bound pair by semantic signature."""
    import networkx as nx
    from networkx.algorithms import isomorphism as iso

    from . import semantics as S
    from .graph import _role_label
    ok = True
    sn = {_fold(d.name): d for d in src.devices}
    dn = {}
    for d in ren.devices:
        dn.setdefault(_fold(d.name), []).append(d)
    for k, lst in dn.items():
        if len(lst) > 1:
            ok = False
    for k, d in sn.items():
        if d.kind == "coupling":
            continue
        if k not in dn:
            _issue(issues, "DeviceMissing", d.name, None, f"source device {d.name} has no visible instance in the drawing")
            ok = False
    for k, lst in dn.items():
        d = lst[0]
        if k not in sn:
            _issue(issues, "DeviceUnknown", d.name, (d.params or {}).get("inst"),
                   f"drawn instance {d.name} is not a source device")
            ok = False
        elif sn[k].kind != d.kind:
            _issue(issues, "DeviceKindMismatch", d.name, (d.params or {}).get("inst"),
                   f"{d.name}: source kind {sn[k].kind}, drawn {d.kind}")
            ok = False
    if not ok:
        return False

    def graph(c):
        g = nx.Graph()
        for d in c.devices:
            if d.kind == "coupling":
                continue
            dnode = ("D", _fold(d.name))
            g.add_node(dnode, label=("D", d.kind, _fold(d.name)))
            for role, net in d.pins.items():
                nn = ("N", net)
                if nn not in g:
                    g.add_node(nn, label=("N",))
                lab = _role_label(d.kind, role)
                if g.has_edge(dnode, nn):
                    g[dnode][nn]["roles"] = tuple(sorted(g[dnode][nn]["roles"] + (lab,)))
                else:
                    g.add_edge(dnode, nn, roles=(lab,))
        return g

    ga, gb = graph(src), graph(ren)
    gm = iso.GraphMatcher(gb, ga, node_match=lambda x, y: x["label"] == y["label"],
                          edge_match=lambda x, y: x["roles"] == y["roles"])
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges() \
            or not gm.is_isomorphic():
        _issue(issues, "NoCorrespondence", None, None,
               "no net correspondence with the devices pinned to their visible names (connectivity differs)")
        return False
    mapping = {k[1]: v[1] for k, v in gm.mapping.items() if k[0] == "N"}
    named = {}
    for inst in sch.insts.values():
        nm = None
        if inst.role in ("netlabel", "port"):
            nm = (inst.label or inst.net or "").strip()
        elif inst.role in ("gnd", "vdd"):
            nm = (inst.label or "").strip() or ("0" if inst.role == "gnd" else (inst.net or ""))
        if nm:
            named.setdefault(nm.lower(), []).append(inst)
    src_nets = {_fold(n): n for n in src.nets()}
    for drawn, sref in mapping.items():
        if drawn.startswith("_u"):
            continue
        if _fold(drawn) != _fold(sref) and not (drawn in ("0",) and sref == "0"):
            if _fold(drawn) in src_nets:
                _issue(issues, "UnknownName", drawn, None,
                       f"visible net name {drawn} is drawn on the source net {sref}")
            else:
                _issue(issues, "UnknownName", drawn, None, f"visible net name {drawn} names no source net (it is {sref})")
            ok = False
    return (_attr_verdict(src, ren, issues) if attrs else True) and ok


def _attr_verdict(src, ren, issues) -> bool:
    """Part A per pair bound by visible name: same semantic signature (model, parameters; defaults removed)."""
    from . import semantics as S
    ok = True
    dn = {_fold(d.name): d for d in ren.devices}
    for d in src.devices:
        e = dn.get(_fold(d.name))
        if d.kind == "coupling" or e is None:
            continue
        a, b = S.signature(d), S.signature(_strip_inst(e))
        if a != b:
            _issue(issues, "AttrMismatch", d.name, (e.params or {}).get("inst"),
                   f"{d.name}: {_sig_diff(a, b)} (drawn {S.signature_label(b)} != source {S.signature_label(a)})")
            ok = False
    return ok


def _sig_diff(a, b) -> str:
    """'model nch -> pch; value 2k -> 5k' from two semantic signatures (source a, drawn b), texts as written."""
    out = []
    if a[1] != b[1]:
        out.append(f"model {a[1].text if a[1] else None} -> {b[1].text if b[1] else None}")
    pa, pb = dict(a[2]), dict(b[2])
    for k in sorted(set(pa) | set(pb)):
        if pa.get(k) != pb.get(k):
            out.append(f"{k} {pa[k].text if k in pa else None} -> {pb[k].text if k in pb else None}")
    return "; ".join(out) or "signature differs"


def _strip_inst(d):
    from .netlist import Device
    x = Device(name=d.name, kind=d.kind, pins=dict(d.pins), model=d.model,
               params={k: v for k, v in (d.params or {}).items() if k != "inst"},
               dialect=getattr(d, "dialect", None))
    x.refs = dict(getattr(d, "refs", {}) or {})
    return x


# ---------------------------------------------------------------------------------------------- typed diff
def _diff_by_identity(src, ren, dev_cells) -> CircuitDiff:
    from . import semantics as S
    items = []
    ident_of = {}
    for d in ren.devices:
        info = dev_cells.get((d.params or {}).get("inst"))
        ident_of[d.name] = (info or {}).get("ident")
    sdev = {d.name: d for d in src.devices}
    drawn_ids = {}
    for d in ren.devices:
        ident = ident_of.get(d.name)
        if ident is None:
            items.append(make_issue("DeviceAdded", d.name, (d.params or {}).get("inst"),
                                    f"drawn device {d.name} ({d.kind}) has no source identity"))
            continue
        drawn_ids[ident] = d
    for name, d in sdev.items():
        if d.kind == "coupling":
            continue
        e = drawn_ids.get(name)
        if e is None:
            items.append(make_issue("DeviceRemoved", name, None, f"source device {name} is not drawn"))
            continue
        if e.kind != d.kind:
            items.append(make_issue("KindChanged", name, None, f"{name}: {d.kind} -> {e.kind}"))
            continue
        a, b = S.signature(d), S.signature(_strip_inst(e))
        if a[1] != b[1]:
            items.append(make_issue("ModelChanged", name, None,
                                    f"{name}: model {a[1].text if a[1] else None} -> {b[1].text if b[1] else None}"))
        pa, pb = dict(a[2]), dict(b[2])
        for k in sorted(set(pa) | set(pb)):
            if pa.get(k) != pb.get(k):
                items.append(make_issue("ParamChanged", name, None,
                                        f"{name}.{k}: {pa[k].text if k in pa else None} -> {pb[k].text if k in pb else None}"))
        ra, rb = S.raw_refs(d), S.raw_refs(e)
        if ra and ra != rb and rb:
            items.append(make_issue("RefChanged", name, None, f"{name}: refs {ra} -> {rb}"))
    # nets through (identity, role) incidences
    land = {}
    origin = {}
    for name, d in sdev.items():
        e = drawn_ids.get(name)
        if e is None:
            continue
        for role, net in d.pins.items():
            if role in e.pins:
                land.setdefault(net, set()).add(e.pins[role])
                origin.setdefault(e.pins[role], set()).add(net)
    for net, drawn in land.items():
        if len(drawn) > 1:
            items.append(make_issue("NetSplit", net, None, f"source net {net} lands on {len(drawn)} drawn nets"))
    for drawn, nets in origin.items():
        if len(nets) > 1:
            items.append(make_issue("NetsMerged", "+".join(sorted(nets)), None,
                                    f"drawn net {drawn} joins source nets {sorted(nets)}"))
    return CircuitDiff(items, heuristic=not any(i.get("cell") is not None and i["cell"].attrs.get("n2s_name")
                                                 for i in dev_cells.values()))


# ============================================================================================ xschem (.sch)
def _reverify_sch(text: str, src, sim: bool) -> Report:
    from . import semantics as S
    from .eda import xschem as X
    issues, lint = [], {"mode": "xschem"}
    try:
        ren = X.renetlist(text)
    except Exception as e:  # noqa: BLE001
        _issue(issues, "UnrecognizedElectricalCell", None, None, f"xschem could not netlist the file: {e}")
        return Report(False, issues, None, None, {"unreadable": str(e)})
    rep = ren.meta.get("renetlist", {})
    for n, votes in rep.get("conflicts", []):
        _issue(issues, "NetNameConflict", n, None, f"xschem net {n} carries the source names {votes}")
    ok = False
    if src is not None:
        vis = {_fold(d.name): d.kind for d in ren.devices}
        for d in ren.devices:
            ctrl = S.raw_refs(d).get("ctrl")
            if ctrl and vis.get(_fold(ctrl)) is None:
                _issue(issues, "RefUnresolved", d.name, None, f"{d.name}.ctrl={ctrl!r}: no instance {ctrl}")
        ok = _name_pinned_sch(src, ren, issues)
        # A labelled internal net cannot stand in for a deleted native port symbol.
        # These declarations came from xschem's actual netlist, never the sidecar.
        from .binding import effective_interface
        required = list(src.interface.ports) or effective_interface(src).ports
        actual = {_fold(p.name, src.dialect): p for p in ren.interface.ports}
        missing = []
        for port in required:
            native_port = actual.get(_fold(port.name, src.dialect))
            if native_port is None:
                missing.append(port.name)
                _issue(issues, "PortMissing", port.name, None, "native xschem interface has no port declaration")
            elif port.direction and native_port.direction and port.direction != native_port.direction:
                _issue(issues, "PortDirectionMismatch", port.name, None,
                       f"native port direction {native_port.direction!r} differs from {port.direction!r}")
        lint["interface"] = {"required": [p.name for p in required],
                             "actual": [p.name for p in ren.interface.ports], "missing": missing}
        declared_order = [p.name for p in src.interface.ports if p.source in ("declared", "cli")] or list(src.ports or [])
        if declared_order and not missing:
            emitted_order = [p.name for p in ren.interface.ports]
            if [_fold(n, src.dialect) for n in declared_order] != [_fold(n, src.dialect) for n in emitted_order]:
                _issue(issues, "PortMisbound", None, None,
                       f"native positional interface differs: expected {declared_order}, got {emitted_order}")
        from .graph import verify
        native = verify(src, ren)
        ok = bool(ok and native.verified)
        issues += [i for i in native.issues if i not in issues]
        ledger = getattr(src, "ledger", None)
        if ledger is not None and not ledger.complete:
            ok = False
            _issue(issues, "RejectedStatement", None, None, "source input ledger is incomplete")
    if sim and src is not None:
        try:
            from .simcheck import sim_agree
            from .eda.spice_out import write_spice
            src_deck = (getattr(src, "meta", None) or {}).get("source_text") or write_spice(src)
            lint["sim"] = sim_agree(src_deck, ren.meta.get("xschem_netlist", ""), rename=ren.meta.get("net_rename"))
            if not lint["sim"].get("agree", False):
                _issue(issues, "AttrMismatch", None, None, f"ngspice disagrees: {lint['sim'].get('worst')}")
        except Exception as e:  # noqa: BLE001
            lint["sim_error"] = str(e)
            lint["sim"] = {"agree": False, "errors": [f"{type(e).__name__}: {e}"]}
            _issue(issues, "AttrMismatch", None, None, f"ngspice check failed: {type(e).__name__}: {e}")
    lint["verify_path"] = "xschem:name_pinned+graph.verify"
    lint["codes"] = sorted({i.code for i in issues})
    diff = _diff_by_identity(src, ren, {}) if src is not None else None
    errors = [i for i in issues if i.severity == "error"]
    return Report(bool(src is not None and ok and not errors), issues, diff, ren, lint)


def _name_pinned_sch(src, ren, issues) -> bool:
    from .schematic import Schematic
    return _name_pinned_verdict(src, ren, Schematic("sch"), issues)


# ============================================================================================ repairs
def relabel(file_text: str, policy: str = "dl") -> str:
    """Regenerate every visible device text from the stored data (after an intended Edit-Data change)."""
    from . import display as DSP
    from .extract import SYM_KIND
    from .netlist import Circuit
    doc = DrawioDoc(file_text)
    cells = []
    for c in doc.cells:
        if c.page != 0 or not c.vertex or c.role() not in ("device", None):
            continue
        if c.role() is None and not c.id.startswith("dev_"):
            continue
        lines = c.lines()
        name = c.attrs.get("n2s_name") or (lines[0].split()[0] if lines and lines[0].split() else c.id[4:])
        d = stored_device(c, c.attrs.get("n2s_kind") or SYM_KIND.get(_sym_name(c)), name)
        if d is not None:
            cells.append((c, d))
    circ = Circuit("relabel", [d for _, d in cells])
    plan = DSP.display_plan(circ, policy)
    for c, d in cells:
        c.set_label("<br>".join(_html.escape(x) for x in DSP.render_text(d, circ, policy, plan)))
    return doc.to_text()


def _sym_name(c: Cell) -> str | None:
    shp = c.style.get("shape", "")
    if shp.startswith("stencil("):
        try:
            from .symbols import decode_stencil
            m = re.search(r'<shape[^>]*name="([^"]+)"', decode_stencil(shp[len("stencil("):-1]))
            return m.group(1) if m else None
        except Exception:  # noqa: BLE001
            return None
    return None


def adopt_visible(file_text: str, cell: str) -> tuple:
    """Parse the visible text of `cell` into its stored data; returns (new_text, list of changes)."""
    from . import display as DSP
    from .extract import SYM_KIND
    doc = DrawioDoc(file_text)
    c = doc.by_id.get(cell)
    if c is None:
        raise KeyError(f"no cell {cell!r}")
    kind = c.attrs.get("n2s_kind") or SYM_KIND.get(_sym_name(c) or "")
    if kind is None:
        raise ValueError(f"cell {cell!r} is not a device cell")
    pt = DSP.parse_text(c.lines(), kind)
    if pt["errors"]:
        raise ValueError(f"visible text of {cell!r} does not parse: {pt['errors']}")
    changes = []
    if pt["name"] and _fold(c.attrs.get("n2s_name", "")) != pt["name"]:
        new = c.lines()[0].split()[0]
        changes.append(("name", c.attrs.get("n2s_name"), new))
        c.set_attr("n2s_name", new)
    if pt["model"] is not None and c.attrs.get("n2s_model") != pt["model"].text:
        changes.append(("model", c.attrs.get("n2s_model"), pt["model"].text))
        c.set_attr("n2s_model", pt["model"].text)
    for k, v in pt["params"].items():
        old = c.attrs.get(_PREFIX_P + k)
        if old != v.text:
            changes.append((k, old, v.text))
            c.set_attr(_PREFIX_P + k, v.text)
            vk = "n2s_v_" + k
            if vk in c.attrs:
                (c.holder if c.holder is not None else c.el).attrib.pop(vk, None)
    if pt["refs"].get("ctrl") and c.attrs.get("n2s_ref_ctrl") != pt["refs"]["ctrl"]:
        changes.append(("ctrl", c.attrs.get("n2s_ref_ctrl"), pt["refs"]["ctrl"]))
        c.set_attr("n2s_ref_ctrl", pt["refs"]["ctrl"])
    return doc.to_text(), changes


__all__ = ["CircuitDiff", "Report", "DrawioDoc", "Cell", "stored_device", "reverify", "relabel", "adopt_visible"]
