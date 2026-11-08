"""Name-bound binding contract (WP-C; ROUND3_PLAN.md §2.4 parts B and P; I2 §3-4.5).

verify_file(ref, file_or_sch, policy) -> Verdict:
  1. read and type the cells (I2 §3.2: typed cells only; foreign files typed by the published rule);
  2. build the drawn nets from visible geometry (pins, wires, dots, typed names) and resolve each drawn net's name
     with railspec.resolve, alias cells checked against ref.interface;
  3. device bijection by canonical instance name (DeviceUnknown/Missing/Duplicate/Unnamed/KindMismatch); implied bulks
     through implied_bulk (ImpliedBulkUnresolved);
  4. cross-check hidden data (policy.enforce_hidden);
  5. run the anchored correspondence: fast path (unit propagation under the device bijection), then anchored VF2 under
     policy.timeout_s, enumerating the orbit up to policy.orbit_cap; a timeout gives undecided;
  6. diagnostics per anchor (issues; first failing cause in a fixed order, as in the I2 v3 prototype);
  7. completeness (native and annotated) and port directions.
`VerifyPolicy` and `Verdict` live in verdict.py (WP0) and are re-exported here (tests import them from n2s.binding).

Engine. The anchored engine (fast path, anchored VF2, orbit enumeration) is the one of the I2 v3 prototype
(`r3/I2/fin2/I2_verify_v3.py`), ported unchanged so that regression gate R-2 holds; its labels are topology plus names
(part T and B). Attribute labels (part A, I1) are WP-B's (`graph.py`); `Verdict.exact_attr` stays None here and the
schema-3 composition (`schema.compose_verified`) adds A, I and L.

Hidden data (I2 §3.2, decision D3). Visible text and visible conventions are the only anchors. Hidden attributes are
cross-checked: a disagreement in a file with the n2s provenance header (I7 writer), or in any round-3 stored attribute
(`n2s_name`, `n2s_bulk`, `n2s_net` on cells, `n2s_port`, `n2s_dir`), is the soundness error HiddenVisibleMismatch;
the legacy round-2 hidden wire net (`n2snet` in a file without header) is reported as HiddenMismatchLegacy (warning,
counted in `hidden_mismatch`). `VerifyPolicy.enforce_hidden`: 'header' (this rule), 'always', 'never'.

Input. `file_or_sch` is draw.io text, a path to a .drawio file, or a `schematic.Schematic`. A Schematic that keeps its
source text (`meta['drawio_text']` or `meta['source_text']`) is verified from that text; otherwise its instances are
read as an n2s file would serialize them (role = typed cell, label = visible text, `attrs` = hidden data,
`meta['free_text']` = annotations).
"""
from __future__ import annotations

import base64
import math
import os
import re
import time
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from urllib.parse import unquote

try:  # drawings are untrusted input: no entity expansion / DTDs
    import defusedxml.ElementTree as _ET
except ImportError:  # pragma: no cover
    import xml.etree.ElementTree as _ET
import xml.etree.ElementTree as _XET  # building / serializing our own normalized copy only

from . import names as _nm
from . import railspec
from .symbols import SOURCE_BULK_SUFFIXES
from .verdict import Issue, Verdict, VerifyPolicy, issues_field, make_issue  # noqa: F401  (re-exported API)

LOW, HIGH = "low", "high"
MOS = ("nmos", "pmos")
SWAP_2T = ("res", "cap", "ind")
CANON_GROUND = "0"

# ---- the shape registry (I2 §3.2 item 1): visible conventions with registered semantics ------------------------------
RAIL_SHAPES = {"gnd": "gnd", "vdd": "vdd", "vneg": "vneg", "body": "body", "gnd_ee": "gnd", "vdd_ee": "vdd"}
PORT_SHAPES = {"port": None, "port_in": "in", "port_out": "out", "port_inout": "inout"}
GLYPH_CLASS = {"gnd": LOW, "vneg": LOW, "vdd": HIGH}        # implied-bulk classes; a body glyph is never a candidate
NONELECTRICAL_ROLES = frozenset({"alias", "legend", "directives", "header", "annot", "container", "wire", "dot"})
NAME_ROLES = frozenset({"netlabel", "port", "gnd", "vdd", "vneg", "body"})
HEADER_KEYS = frozenset({"n2s_version", "n2s_source_sha256", "n2s_dialect", "n2s_schema", "n2s_ledger_summary",
                         "n2s_name_map", "n2s_header"})
R3_HIDDEN = ("n2s_name", "n2s_net", "n2s_bulk", "n2s_port", "n2s_dir")
RAILISH = re.compile(r"(?i)^[ad]?(v(ss|dd|cc|ee|ps|pp|neg|pos|sub)|gnd|agnd|dgnd)")
CAUSE_ORDER = ("implied_bulk", "ground_glyph_not_node0", "unknown_name", "alias_conflict", "case_collision",
               "device_binding", "floating_label", "symbol", "textless_supply", "undecided", "no_correspondence",
               "hidden_mismatch", "port_direction")


# =================================================================================================== geometry helpers
try:  # the extractor's geometric rules (I2 §4.4: unchanged); local copies if the module changes its internals
    from .extract import TOL, _near, _on_segment  # noqa: F401
except ImportError:  # pragma: no cover
    TOL = 1.5

    def _on_segment(p, a, b, tol=TOL):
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


class _SegIndex:
    """Uniform-grid index of wire segments (I2 §4.4: replaces the O(points x segments) scans). A pre-filter only:
    every candidate is confirmed by the exact predicate, so the result equals the full scan."""

    MAX_CELLS = 4096                 # a segment covering more grid cells is checked against every point

    def __init__(self, segs, cell=64.0):
        self.segs, self.cell, self.buckets, self.wide = segs, cell, defaultdict(list), []
        pad = 2.0 * TOL
        for i, (_, a, b) in enumerate(segs):
            gx0, gx1 = math.floor((min(a[0], b[0]) - pad) / cell), math.floor((max(a[0], b[0]) + pad) / cell)
            gy0, gy1 = math.floor((min(a[1], b[1]) - pad) / cell), math.floor((max(a[1], b[1]) + pad) / cell)
            if (gx1 - gx0 + 1) * (gy1 - gy0 + 1) > self.MAX_CELLS:
                self.wide.append(i)
                continue
            for gx in range(gx0, gx1 + 1):
                for gy in range(gy0, gy1 + 1):
                    self.buckets[(gx, gy)].append(i)

    def near(self, p):
        idx = self.buckets.get((math.floor(p[0] / self.cell), math.floor(p[1] / self.cell)), ())
        if self.wide:
            idx = sorted(set(idx) | set(self.wide))
        return [self.segs[i] for i in idx]


def _close_pairs(points):
    """Index pairs (i < j) of points within TOL of each other (_near), in a deterministic order."""
    cell = 4.0 * TOL
    grid = defaultdict(list)
    for i, (_, p) in enumerate(points):
        grid[(math.floor(p[0] / cell), math.floor(p[1] / cell))].append(i)
    out = set()
    for i, (_, p) in enumerate(points):
        gx, gy = math.floor(p[0] / cell), math.floor(p[1] / cell)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in grid.get((gx + dx, gy + dy), ()):
                    if j > i and _near(p, points[j][1]):
                        out.add((i, j))
    return sorted(out)


# =================================================================================================== shape registry
def shape_kind(sym_name: str):
    """Device kind of a symbol shape: the extractor's table (round 2 + EEschematic), round-3 variants (`*_k` K-dot
    windings, `*_plus` oriented passives), `sub_<cell>_<n>` subcircuit boxes ('subckt') and `gbox_*` generic boxes
    ('box'); None for an unregistered shape."""
    from .extract import SYM_KIND
    if not sym_name:
        return None
    if sym_name in SYM_KIND:
        return SYM_KIND[sym_name]
    if sym_name.startswith("sub_"):
        return "subckt"
    if sym_name.startswith("gbox_"):
        return "box"
    base = re.sub(r"(_k|_plus)+$", "", sym_name)
    if base != sym_name and base in SYM_KIND:
        return SYM_KIND[base]
    try:
        from .symbols import SHAPE_KIND  # optional registry of later symbol libraries
        return SHAPE_KIND.get(sym_name)
    except ImportError:
        return None


def _subckt_cell(sym_name: str) -> str:
    """Cell name of a `sub_<cell>_<npins>` box (the cell itself may contain '_')."""
    body = sym_name[4:]
    return body.rsplit("_", 1)[0] if "_" in body else body


# =================================================================================================== reading the file
def _style_dict(style: str) -> dict:
    d = {}
    for part in (style or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            d[k.strip()] = v.strip()
        elif part.strip():
            d[part.strip()] = "1"
    return d


def _inflate(s: str) -> str:
    """Compressed draw.io page: base64, raw inflate, URL-decode."""
    return unquote(zlib.decompress(base64.b64decode(s), -15).decode("utf-8"))


@dataclass
class RawCell:
    """One cell as stored: wrapper attributes (object / UserObject) or a bare mxCell."""
    id: str
    value: str                     # raw label text (placeholders resolved), before HTML decoding
    style: dict
    attrs: dict                    # n2s_* hidden attributes (wrapper attributes + n2s_* / n2snet style keys)
    role: str | None               # n2s_role attribute, else n2s= style marker
    html: bool
    vertex: bool
    edge: bool
    wrapped: bool
    geo: tuple | None = None       # (x, y, w, h) of the cell's own geometry

    @property
    def text(self) -> str:
        return _nm.decode_label(self.value, self.html)


def _models(text: str):
    root = _ET.fromstring(text)
    compressed = False
    if root.tag == "mxGraphModel":
        return root, [root], compressed
    models = []
    for d in root.iter("diagram"):
        m = d.find("mxGraphModel")
        if m is None and (d.text or "").strip():
            m = _ET.fromstring(_inflate(d.text.strip()))
            compressed = True
        if m is not None:
            models.append(m)
    if not models:
        m = root.find(".//mxGraphModel")
        if m is not None:
            models = [m]
    if not models:
        raise ValueError("no mxGraphModel in the drawing")
    return root, models, compressed


def _scan(model) -> tuple:
    """(cells {id: RawCell} in document order, header?) of one page."""
    cells, inner_ids, header = {}, set(), False
    for el in model.iter():
        if el.tag in ("object", "UserObject"):
            inner = el.find("mxCell")
            if inner is None:
                continue
            inner_ids.add(id(inner))
            cid = el.get("id")
            attrs = {k: v for k, v in el.attrib.items() if k not in ("id", "label", "placeholders")}
            value = el.get("label") or ""
            if el.get("placeholders") == "1":
                value = re.sub(r"%([A-Za-z0-9_]+)%", lambda m, e=el: e.get(m.group(1), ""), value)
            cell, wrapped = inner, True
        elif el.tag == "mxCell" and id(el) not in inner_ids:
            cid, attrs, value, cell, wrapped = el.get("id"), {}, el.get("value") or "", el, False
        else:
            continue
        if cid is None:
            continue
        style = _style_dict(cell.get("style") or "")
        for k, v in style.items():
            if (k.startswith("n2s_") or k == "n2snet") and k not in attrs:
                attrs[k] = v
        role = attrs.get("n2s_role") or style.get("n2s")
        if role == "header" or HEADER_KEYS & set(attrs):
            header = True
        g = cell.find("mxGeometry")
        geo = None
        if g is not None and g.get("relative") != "1":
            try:
                geo = (float(g.get("x", 0)), float(g.get("y", 0)), float(g.get("width", 0)), float(g.get("height", 0)))
            except ValueError:
                geo = None
        cells[cid] = RawCell(cid, value, style, attrs, role, style.get("html") == "1", cell.get("vertex") == "1",
                             cell.get("edge") == "1", wrapped, geo)
    return cells, header


def _bare_copy(model, cells) -> str:
    """The page as an mxfile with bare mxCells (object wrappers unwrapped, id and label moved onto the cell, the
    round-3 hidden wire net `n2s_net` exposed as the round-2 `n2snet` style key), so any reader that keys cells by
    mxCell@id sees every cell and every hidden wire net."""
    out_root = _XET.Element("root")
    groot = model.find("root")
    inner_ids = set()
    for el in (groot if groot is not None else model).iter():
        if el.tag in ("object", "UserObject"):
            inner = el.find("mxCell")
            if inner is None or el.get("id") is None:
                continue
            inner_ids.add(id(inner))
            c = _XET.Element("mxCell", dict(inner.attrib))
            c.set("id", el.get("id"))
            raw = cells.get(el.get("id"))
            c.set("value", raw.value if raw is not None else (el.get("label") or ""))
            net = el.get("n2s_net")
            if net and inner.get("edge") == "1" and "n2snet=" not in (inner.get("style") or ""):
                st = inner.get("style") or ""
                c.set("style", st + ("" if not st or st.endswith(";") else ";") + f"n2snet={net};")
            for ch in inner:
                c.append(ch)
            out_root.append(c)
        elif el.tag == "mxCell" and id(el) not in inner_ids and el.get("id") is not None:
            st = el.get("style") or ""
            m = re.search(r"(?:^|;)n2s_net=([^;]*)", st)
            if m and el.get("edge") == "1" and "n2snet=" not in st:
                c = _XET.Element("mxCell", dict(el.attrib))
                for ch in el:
                    c.append(ch)
                c.set("style", st + ("" if st.endswith(";") else ";") + f"n2snet={m.group(1)};")
                el = c
            out_root.append(el)
    gm = _XET.Element("mxGraphModel")
    gm.append(out_root)
    mf = _XET.Element("mxfile", {"host": "n2s-binding"})
    dg = _XET.SubElement(mf, "diagram", {"name": "page1"})
    dg.append(gm)
    return _XET.tostring(mf, encoding="unicode")


def _text_inst(raw: RawCell):
    """Geometry of a text cell as the reader anchors it (round-2 rule): the first `points` constraint of the style,
    else the bottom-left corner."""
    from .schematic import Inst
    from .symbols import Symbol
    if raw.geo is None:
        return None
    x, y, w, h = raw.geo
    ax, ay = x, y + h
    m = re.findall(r"\[([\d.]+),([\d.]+)", raw.style.get("points", "") or "")
    if m:
        ax, ay = x + float(m[0][0]) * w, y + float(m[0][1]) * h
    return Inst(id=raw.id, sym=Symbol("netlabel", w, h, {"t": (ax - x, ay - y)}, []), x=x, y=y, role="netlabel",
                net=None, label=raw.text)


# =================================================================================================== typed view
@dataclass
class _Item:
    id: str
    kind: str                      # 'device' | 'rail' | 'port' | 'label'
    inst: object                   # schematic.Inst (geometry and pins)
    text: str                      # decoded visible text (device: the whole label; others stripped)
    glyph: str | None = None       # rails: gnd | vdd | vneg | body
    direction: str | None = None   # ports: in | out | inout | None (from the glyph shape)
    attrs: dict = field(default_factory=dict)
    by_rule: bool = False          # foreign file: typed as a net label by the published rule
    native: bool = True            # False for shared baseline annotation cells (portlab_*)

    def anchor_pin(self):
        pins = self.inst.sym.pins
        return "t" if "t" in pins else next(iter(pins), None)


@dataclass
class _View:
    items: list
    alias_cells: dict
    annot: list                    # (id, text, untyped?)
    issues: list
    mode: str                      # 'n2s' | 'foreign'
    header: bool
    wires: list
    dots: dict
    hports: list
    sch: object
    source: str                    # 'text' | 'schematic'


def _alias_cell(view_alias: dict, issues: list, cid: str, text: str):
    bd = railspec.parse_bulk_default(text)          # round 6b: 'nmos bulk = N' (a polarity's declared bulk default)
    if bd is not None:
        word, name = f"{bd[0]} bulk", bd[1]
        if view_alias.get(word) not in (None, name):
            issues.append(make_issue("AliasConflict", cell=cid, detail=f"two bulk defaults for {bd[0]}: "
                                     f"{view_alias[word]} / {name}"))
        view_alias.setdefault(word, name)
        return
    parsed = railspec.parse_alias_cell(text)
    if parsed is None:
        issues.append(make_issue("UntypedText", cell=cid, detail=f"alias cell is not 'ground = G' / 'supply = S': "
                                 f"{text[:40]!r}"))
        return
    word, name = parsed
    old = view_alias.get(word)
    if old is not None and _nm.canon(old) != _nm.canon(name):
        issues.append(make_issue("AliasConflict", cell=cid, detail=f"two alias cells for {word}: {old} / {name}"))
    view_alias.setdefault(word, name)


def _read_view(file_or_sch, name="read") -> _View:
    """Read a drawing (text, path or Schematic) into the typed view used by the verifier."""
    if isinstance(file_or_sch, (str, bytes)):
        text = file_or_sch.decode("utf-8") if isinstance(file_or_sch, bytes) else file_or_sch
        if not text.lstrip().startswith("<") and len(text) < 4096 and os.path.exists(text):
            with open(text, encoding="utf-8") as f:
                text = f.read()
        return _view_from_text(text, name)
    sch = file_or_sch
    meta = getattr(sch, "meta", None) or {}
    for k in ("drawio_text", "source_text"):
        if isinstance(meta.get(k), str) and meta[k].lstrip().startswith("<"):
            return _view_from_text(meta[k], getattr(sch, "name", name))
    return _view_from_schematic(sch)


def _view_from_text(text: str, name: str) -> _View:
    from .drawio import read_drawio
    if not text or not text.strip():
        raise ValueError("empty drawing")
    root, models, compressed = _models(text)
    model = models[0]
    cells, header = _scan(model)
    header = header or bool(HEADER_KEYS & set(root.attrib))
    issues = []
    marked = any(c.role for c in cells.values())
    mode = "n2s" if (header or marked) else "foreign"
    if compressed or len(models) > 1 or any(c.wrapped or (c.edge and "n2s_net" in c.style) for c in cells.values()):
        sch = read_drawio(_bare_copy(model, cells), name=name)
    else:
        sch = read_drawio(text, name=name)
    items, alias_cells, annot = [], {}, []
    seen = set()
    for inst in list(sch.insts.values()):
        seen.add(inst.id)
        raw = cells.get(inst.id)
        marker = raw.role if raw is not None else (inst.role if inst.role != "device" else None)
        text_ = raw.text if raw is not None else (inst.label or "")
        attrs = dict(raw.attrs) if raw is not None else dict(getattr(inst, "attrs", {}) or {})
        _type_one(inst, marker, text_, attrs, mode, items, alias_cells, annot, issues)
    for cid, raw in cells.items():             # cells a reader kept out of sch.insts
        if cid in seen or not raw.vertex or cid in sch.dots:
            continue
        if raw.role in ("device", "gnd", "vdd", "vneg", "body", "port"):
            issues.append(make_issue("UnrecognizedElectricalCell", cell=cid, detail=f"{raw.role} cell without a "
                                     "registered shape"))
            continue
        if not raw.text.strip():
            continue
        if raw.role in ("netlabel", "alias", "legend", "directives", "annot") or (raw.role is None
                                                                                   and "text" in raw.style):
            inst = _text_inst(raw)                 # e.g. free text a reader lists in meta instead of insts
            if inst is not None:
                _type_one(inst, raw.role, raw.text, dict(raw.attrs), mode, items, alias_cells, annot, issues)
    return _View(items, alias_cells, annot, issues, mode, header, list(sch.wires), dict(sch.dots),
                 list((getattr(sch, "hports", None) or {}).values()), sch, "text")


def _type_one(inst, marker, text, attrs, mode, items, alias_cells, annot, issues):
    """Type one cell (I2 §3.2): role from the shape registry; the n2s marker is cross-checked against the shape;
    untyped text is never a name (n2s files) or typed by the published rule (foreign files)."""
    sname = inst.sym.name
    native = not inst.id.startswith("portlab_")
    if marker in NONELECTRICAL_ROLES:
        if marker == "alias":
            _alias_cell(alias_cells, issues, inst.id, text.strip())
        elif marker == "annot" and text.strip():
            annot.append((inst.id, text.strip(), False))
        return
    if sname == "netlabel":                    # a text cell
        t = text.strip()
        if marker == "netlabel":
            if t:
                items.append(_Item(inst.id, "label", inst, t, attrs=attrs, native=native))
            return
        if marker in NAME_ROLES:               # a rail / port role on a text cell: the shape does not carry it
            issues.append(make_issue("RoleShapeMismatch", cell=inst.id, detail=f"{marker} on a text cell"))
            return
        if not t:
            return
        if mode == "foreign" and _nm.is_name_token(t):
            items.append(_Item(inst.id, "label", inst, t, attrs=attrs, by_rule=True, native=native))
            return
        annot.append((inst.id, t, True))
        if mode == "n2s":
            issues.append(make_issue("UntypedText", severity="warning", cell=inst.id, detail=t[:60]))
        return
    if sname in RAIL_SHAPES:
        glyph = RAIL_SHAPES[sname]
        if marker and marker != glyph:
            issues.append(make_issue("RoleShapeMismatch", cell=inst.id, detail=f"{marker} on a {sname} glyph"))
        items.append(_Item(inst.id, "rail", inst, text.strip(), glyph=glyph, attrs=attrs, native=native))
        return
    if sname in PORT_SHAPES:
        if marker and marker != "port":
            issues.append(make_issue("RoleShapeMismatch", cell=inst.id, detail=f"{marker} on a {sname} glyph"))
        items.append(_Item(inst.id, "port", inst, text.strip(), direction=PORT_SHAPES[sname], attrs=attrs,
                           native=native))
        return
    if not inst.sym.pins:                       # a pinless shape carries no connectivity
        return
    if marker in NAME_ROLES:
        issues.append(make_issue("RoleShapeMismatch", cell=inst.id, detail=f"{marker} on a {sname} symbol"))
    items.append(_Item(inst.id, "device", inst, text or "", attrs=attrs, native=native))


def _view_from_schematic(sch) -> _View:
    """A Schematic without source text: typed by its instance roles, as the n2s writer serializes it."""
    items, alias_cells, annot, issues = [], {}, [], []
    meta = getattr(sch, "meta", None) or {}
    for inst in sch.insts.values():
        role = inst.role or "device"
        text = inst.label or ""
        attrs = dict(getattr(inst, "attrs", {}) or {})
        if role in NONELECTRICAL_ROLES:
            _type_one(inst, role, text, attrs, "n2s", items, alias_cells, annot, issues)
            continue
        native = not inst.id.startswith("portlab_")
        if role == "netlabel":
            if text.strip():
                items.append(_Item(inst.id, "label", inst, text.strip(), attrs=attrs, native=native))
            continue
        if inst.sym.name in RAIL_SHAPES or role in ("gnd", "vdd", "vneg", "body"):
            glyph = RAIL_SHAPES.get(inst.sym.name, role)
            items.append(_Item(inst.id, "rail", inst, text.strip(), glyph=glyph, attrs=attrs, native=native))
            continue
        if inst.sym.name in PORT_SHAPES or role == "port":
            items.append(_Item(inst.id, "port", inst, text.strip(), direction=PORT_SHAPES.get(inst.sym.name),
                               attrs=attrs, native=native))
            continue
        if role == "device" and inst.sym.pins:
            items.append(_Item(inst.id, "device", inst, text if text else (inst.dev or ""), attrs=attrs))
    for ft in meta.get("free_text", []) or []:
        if isinstance(ft, dict):                 # the draw.io reader's record {id, text, box, dist, typed}
            if ft.get("typed"):                  # a typed text cell is in sch.insts and typed above
                continue
            cid, txt = ft.get("id"), ft.get("text", "")
        else:
            cid, txt = (ft[0], ft[1]) if isinstance(ft, (tuple, list)) and len(ft) >= 2 else (str(ft), "")
        annot.append((cid, str(txt), True))
        issues.append(make_issue("UntypedText", severity="warning", cell=cid, detail=str(txt)[:60]))
    header = bool(meta.get("n2s_header") or meta.get("provenance") or meta.get("header"))
    return _View(items, alias_cells, annot, issues, meta.get("mode", "n2s"), header, list(sch.wires), dict(sch.dots),
                 list((getattr(sch, "hports", None) or {}).values()), sch, "schematic")


def type_cells(sch, mode: str = "auto") -> dict:
    """Typed cells of a drawing (I2 §3.2): {cell id: role} with role in device | port | netlabel | gnd | vdd | vneg |
    body | alias | annot; untyped text is 'annot' (UntypedText warning in n2s files); in foreign files a text is a
    netlabel iff it is a single token without '=' (the touching condition is applied by verify_file)."""
    view = _read_view(sch)
    if mode in ("n2s", "foreign") and mode != view.mode and view.source == "text":
        view.mode = mode
    out = {}
    for it in view.items:
        out[it.id] = {"label": "netlabel", "rail": it.glyph, "port": "port", "device": "device"}[it.kind]
    for cid, _t, _u in view.annot:
        out[cid] = "annot"
    return out


# =================================================================================================== drawn nets
@dataclass
class _Net:
    root: object
    id: str = ""
    names: set = field(default_factory=set)          # comparison keys of the visible names on the net
    glyphs: Counter = field(default_factory=Counter)  # rail glyphs on the net
    textless: Counter = field(default_factory=Counter)
    wires: list = field(default_factory=list)
    dev_pins: int = 0
    name: str | None = None


def _build(view: _View, keyfn, textless_name):
    """Union-find over the visible geometry. Returns (uf, nets in a deterministic order, touched pins, issues of the
    text-less resolution). Equal visible names are one net; all text-less glyphs of one shape are one net, which
    takes the name `textless_name(glyph)` resolves to (railspec.resolve under the policy). As in the I2 v3 prototype
    (regression gate R-2), that net is not merged with a separate cell that shows the same name explicitly: such a
    drawing then has two drawn nets of one name and fails to correspond (a conservative false alarm, never a false
    accept; it occurs in none of the 3,693 published drawings)."""
    uf = _UF()
    pins = []
    issues = []
    for it in view.items:
        for role in it.inst.sym.pins:
            k = ("pin", it.id, role)
            uf.find(k)
            pins.append((k, it.inst.pin_xy(role)))
        ap = it.anchor_pin()
        if ap is None:
            continue
        if it.kind in ("label", "port"):
            if it.text:
                uf.union(("pin", it.id, ap), ("name", keyfn(it.text)))
        elif it.kind == "rail":
            uf.union(("pin", it.id, ap), ("name", keyfn(it.text)) if it.text else ("textless", it.glyph))
    textless_glyphs = sorted({it.glyph for it in view.items if it.kind == "rail" and not it.text})
    resolved = {}
    for g in textless_glyphs:
        r = textless_name(g)
        if isinstance(r, Issue):
            issues.append(r)
        elif r:
            resolved[g] = keyfn(r)
    junctions = [(("dot", did), (x, y)) for did, (x, y, *_r) in view.dots.items()]
    hport_names = {}                     # hports (I6 §4.13) are junctions whose visible name anchors their own net;
    for hp in view.hports:               # they never connect by name (the quotient check binds them per container)
        k = ("hport", getattr(hp, "id", id(hp)))
        uf.find(k)
        junctions.append((k, (getattr(hp, "x", 0), getattr(hp, "y", 0))))
        if getattr(hp, "net", None):
            hport_names[k] = keyfn(hp.net)
    segs = []
    for k, w in enumerate(view.wires):
        uf.find(("w", k))
        for a, b in zip(w.pts, w.pts[1:]):
            segs.append((("w", k), a, b))
    index = _SegIndex(segs)
    touched = set()
    for key, p in pins + junctions:
        for wk, a, b in index.near(p):
            if _on_segment(p, a, b):
                uf.union(key, wk)
                touched.add(key)
    for k, w in enumerate(view.wires):
        for p in (w.pts[0], w.pts[-1]):
            for wk2, a, b in index.near(p):
                if wk2 != ("w", k) and _on_segment(p, a, b):
                    uf.union(("w", k), wk2)
    for i, j in _close_pairs(pins):
        uf.union(pins[i][0], pins[j][0])
        touched.add(pins[i][0])
        touched.add(pins[j][0])
    by_item = {it.id: it for it in view.items}
    comp = {}
    for key in list(uf.p):
        r = uf.find(key)
        net = comp.get(r)
        if net is None:
            net = comp[r] = _Net(root=r)
        if key[0] == "name":
            net.names.add(key[1])
        elif key[0] == "w":
            net.wires.append(key[1])
        elif key[0] == "textless":
            net.textless[key[1]] += 1
            if key[1] in resolved:
                net.names.add(resolved[key[1]])
        elif key[0] == "hport" and key in hport_names:
            net.names.add(hport_names[key])
        elif key[0] == "pin":
            it = by_item.get(key[1])
            if it is None:
                continue
            if it.kind == "rail":
                net.glyphs[it.glyph] += 1
            elif it.kind == "device":
                net.dev_pins += 1
    nets = list(comp.values())
    for i, n in enumerate(nets):
        n.id = f"#{i}"
    return uf, nets, touched, issues


# =================================================================================================== implied bulk
def implied_bulk(kind: str, drawn_rails: dict, default: str | None = None) -> str | None:
    """drawn_rails = {name: 'low'|'high'} for every NAMED drawn net that carries >= 1 rail glyph (class from the glyph
    shape: gnd/vneg -> 'low', vdd -> 'high'; a text-less ground glyph counts under its resolved name). Returns the
    unique candidate of the MOS polarity class, else None (I2 §3.6). Round 6b: with several candidates, the declared
    bulk default of the polarity (a visible 'nmos bulk = N' cell, railspec.parse_bulk_default) when it is one of
    them; `default` is given in the key form of drawn_rails."""
    want = LOW if kind == "nmos" else HIGH
    cand = sorted(n for n, k in (drawn_rails or {}).items() if k == want)
    if len(cand) == 1:
        return cand[0]
    return default if default is not None and default in cand else None


def three_terminal_ok(dev, planned_rails: dict, default: str | None = None) -> bool:
    """Generator side of the shared bulk rule: dev.kind in (nmos, pmos) and implied_bulk(dev.kind, planned_rails,
    default) == dev.pins['b'] (I2 §3.6)."""
    ib = implied_bulk(dev.kind, planned_rails) if default is None else implied_bulk(dev.kind, planned_rails, default)
    return dev.kind in MOS and ib == dev.pins.get("b")


# =================================================================================================== reference helpers
def _dialect(ref) -> str:
    return getattr(ref, "dialect", None) or getattr(getattr(ref, "interface", None), "dialect", None) or "spice"


def _drawable(d) -> bool:
    """Reference devices that a drawing shows as symbols (K couplings live in the directives box)."""
    return bool(d.pins) and d.kind != "coupling"


def _ref_devices(ref, raw: bool = False):
    """Drawable reference devices in the comparison form: a BJT substrate on node 0 (the SPICE default substrate,
    railspec.default_substrate) is dropped, as on the drawn side. raw=True: the devices as parsed."""
    devs = [d for d in ref.devices if _drawable(d)]
    if raw:
        return devs
    iface = getattr(ref, "interface", None)
    return [railspec.canon_substrate(d, iface) for d in devs]


def _ref_nets(devs):
    out, seen = [], set()
    for d in devs:
        for n in d.pins.values():
            if n not in seen:
                seen.add(n)
                out.append(n)
    return out


def _kind_key(kind, model, dialect="spice") -> str:
    if kind == "subckt":
        return "sub:" + _nm.canon(str(model or ""), "spice")
    if kind in ("generic", "blackbox", "box"):
        return "box"
    return kind


def _oriented(d) -> bool:
    return bool(getattr(d, "oriented", False))


def _role_label(kind, role, oriented=False) -> str:
    if kind in MOS and role in ("d", "s"):
        return "ds"
    if kind in SWAP_2T and not oriented:
        return "t"
    return role


def _swap_pair(kind, oriented):
    if kind in MOS:
        return ("d", "s")
    if kind in SWAP_2T and not oriented:
        return ("p", "n")
    return None


# =================================================================================================== devices
def _drawn_devices(view, uf, nets, policy, dialect, bulk_default=None):
    """The drawn devices (netlist.Device with drawn net ids '#k'), ename {net id: visible name}, issues and counts.
    bulk_default: {kind: key of the declared bulk default} (visible 'nmos bulk = N' cells, round 6b)."""
    bulk_default = bulk_default or {}
    from .netlist import PIN_ROLES, Circuit, Device
    ids = {n.root: n.id for n in nets}
    node_name = {n.id: n.name for n in nets}            # drawn net id -> comparison key of its visible name
    drawn_rails = {}
    for n in nets:
        if n.name and (n.glyphs.get("gnd") or n.glyphs.get("vneg") or n.glyphs.get("vdd")):
            drawn_rails[n.name] = LOW if (n.glyphs.get("gnd") or n.glyphs.get("vneg")) else HIGH
    out, issues = [], []
    cnt = Counter()
    for it in view.items:
        if it.kind != "device":
            continue
        inst = it.inst
        sname = inst.sym.name
        txt = _nm.first_line(it.text)
        kind = shape_kind(sname)
        model = ""
        if kind is None:
            issues.append(make_issue("UnrecognizedElectricalCell", cell=it.id, detail=f"shape {sname}"))
            cnt["unrecognized_symbol"] += 1
            continue
        if kind == "subckt":
            model = _subckt_cell(sname)
            devname, model = (txt.split(":", 1) + [model])[:2] if ":" in txt else (txt, model)
        else:
            devname = txt
        if devname and not _nm.is_name_token(devname):
            issues.append(make_issue("DeviceTextGrammar", cell=it.id, detail=f"line 1 {devname[:40]!r}"))
            cnt["grammar"] += 1
        pins_d = {role: ids[uf.find(("pin", it.id, role))] for role in inst.sym.pins}
        if kind in MOS and "b" not in pins_d:
            if sname.endswith(SOURCE_BULK_SUFFIXES):   # LTspice 3-terminal shape / round-6b body-source strap:
                pins_d["b"] = pins_d.get("s")          # bulk = source (shape semantics)
            else:
                bd = bulk_default.get(kind)
                ib = implied_bulk(kind, drawn_rails) if bd is None else implied_bulk(kind, drawn_rails, bd)
                if ib is not None:
                    pins_d["b"] = next(n.id for n in nets if n.name == ib)
                else:
                    want = LOW if kind == "nmos" else HIGH
                    ncand = sum(1 for k in drawn_rails.values() if k == want)
                    sev = "error" if policy.mode != "nobulk" else "warning"
                    issues.append(make_issue("ImpliedBulkUnresolved", severity=sev, cell=it.id,
                                             detail=f"{devname}: {ncand} drawn {want} rails"))
                    if sev == "error":
                        cnt["implied_bulk_unresolved"] += 1
                    pins_d["b"] = f"#bulk?{it.id}"
        if kind in PIN_ROLES:
            order = PIN_ROLES[kind]
            if not all(r in pins_d for r in order):
                issues.append(make_issue("UnrecognizedElectricalCell", cell=it.id,
                                         detail=f"{sname} lacks pins {[r for r in order if r not in pins_d]}"))
                cnt["pin_mismatch"] += 1
                continue
            sub = pins_d.get("s") if kind in ("npn", "pnp") else None
            pins_d = {r: pins_d[r] for r in order}
            if sub is not None and node_name.get(sub) != "0":    # round 6: 4-terminal BJT symbol (substrate pin),
                pins_d["s"] = sub                   # as in extract; on node 0 the SPICE default (dropped, as in the ref.)
        out.append(Device(name=devname, kind=kind, pins=pins_d, model=model, params={"inst": it.id}))
    ename = {n.id: n.name for n in nets}
    return Circuit(name="drawn", devices=out), ename, issues, cnt


def _bijection(ref_devs, ext_devs, dialect):
    od = {}
    for d in ref_devs:
        od.setdefault(_nm.canon(d.name, dialect), d)
    cnt = Counter(_nm.canon(e.name, dialect) for e in ext_devs)
    err = {"DeviceUnnamed": sorted(e.params.get("inst", "?") for e in ext_devs if not e.name.strip()),
           "DeviceUnknown": sorted(n for n in cnt if n and n not in od),
           "DeviceDuplicate": sorted(n for n, k in cnt.items() if n and k > 1),
           "DeviceMissing": sorted(n for n in od if n not in cnt),
           "DeviceKindMismatch": []}
    for e in ext_devs:
        d = od.get(_nm.canon(e.name, dialect))
        if d is not None and _kind_key(d.kind, d.model) != _kind_key(e.kind, e.model):
            err["DeviceKindMismatch"].append(e.name)
    return err


# =================================================================================================== engine
class _Timeout(Exception):
    pass


def _graph_matcher():
    from networkx.algorithms import isomorphism as iso

    class _GM(iso.GraphMatcher):
        """GraphMatcher that stops at a deadline (portable: no signals, works in threads)."""

        def __init__(self, g1, g2, deadline=None, **kw):
            super().__init__(g1, g2, **kw)
            self._deadline = deadline

        def semantic_feasibility(self, n1, n2):
            if self._deadline is not None and time.perf_counter() > self._deadline:
                raise _Timeout()
            return super().semantic_feasibility(n1, n2)
    return _GM


def _fast_path(ref_devs, ext_devs, ename, keyfn, dialect, mode, oriented):
    """O(pins) correspondence under a total device bijection (I2 §3.8; prototype v3). Returns (True, mapping) when
    decided, (False, None) when refuted, (None, None) after an unforced symmetric guess that later fails (VF2 then
    decides). mapping = {drawn net id: reference net}."""
    od = {_nm.canon(d.name, dialect): d for d in ref_devs}
    ed = {_nm.canon(d.name, dialect): d for d in ext_devs}
    fwd, bwd = {}, {}

    def bind(o, e):
        if fwd.get(o, e) != e or bwd.get(e, o) != o:
            return False
        fwd[o], bwd[e] = e, o
        return True

    pending = []
    for k, d in od.items():
        e = ed[k]
        roles = [r for r in d.pins if not (mode == "nobulk" and d.kind in MOS and r == "b")]
        sw = _swap_pair(d.kind, oriented(d))
        fixed = [r for r in roles if not (sw and r in sw)]
        for r in fixed:
            if r not in e.pins or not bind(d.pins[r], e.pins[r]):
                return False, None
        if sw:
            if not all(r in d.pins and r in e.pins for r in sw):
                return False, None
            pending.append((d, e, sw))
    guessed = False
    while pending:
        rest, progress = [], False
        for d, e, (a, b) in pending:
            oa, ob, ea, eb = d.pins[a], d.pins[b], e.pins[a], e.pins[b]
            straight = fwd.get(oa, ea) == ea and fwd.get(ob, eb) == eb and bwd.get(ea, oa) == oa and bwd.get(eb, ob) == ob
            cross = fwd.get(oa, eb) == eb and fwd.get(ob, ea) == ea and bwd.get(eb, oa) == oa and bwd.get(ea, ob) == ob
            known = oa in fwd or ob in fwd or ea in bwd or eb in bwd
            if not straight and not cross:
                return (None, None) if guessed else (False, None)
            if straight and cross and not known:
                rest.append((d, e, (a, b)))
                continue
            if straight:
                bind(oa, ea), bind(ob, eb)
            else:
                bind(oa, eb), bind(ob, ea)
            progress = True
        if not progress and rest:
            d, e, (a, b) = rest.pop(0)
            bind(d.pins[a], e.pins[a]), bind(d.pins[b], e.pins[b])
            guessed = True
        pending = rest
    used_e = {n for d in ext_devs for r, n in d.pins.items() if not (mode == "nobulk" and d.kind in MOS and r == "b")}
    if set(bwd) != used_e:
        return (None, None) if guessed else (False, None)
    visible = {v for v in ename.values() if v}
    for o, e in fwd.items():
        nm = ename.get(e)
        if (nm is not None and nm != keyfn(o)) or (nm is None and keyfn(o) in visible):
            return (None, None) if guessed else (False, None)
    return True, dict(bwd)


def _graph(devs, nlab, dlab, mode, oriented):
    import networkx as nx
    g = nx.Graph()
    for i, d in enumerate(devs):
        dn = ("D", i)
        g.add_node(dn, label=dlab(d))
        ori = oriented(d)
        for role, net in d.pins.items():
            if mode == "nobulk" and d.kind in MOS and role == "b":
                continue
            nn = ("N", net)
            if nn not in g:
                g.add_node(nn, label=nlab(net))
            lab = _role_label(d.kind, role, ori)
            if g.has_edge(dn, nn):
                g[dn][nn]["roles"] = tuple(sorted(g[dn][nn]["roles"] + (lab,)))
            else:
                g.add_edge(dn, nn, roles=(lab,))
    return g


def _anchored_graphs(ref_devs, ext_devs, ename, keyfn, dialect, mode, oriented, by_device_name):
    visible = {v for v in ename.values() if v}

    def dl(d):
        k = _kind_key(d.kind, d.model)
        return (k, _nm.canon(d.name, dialect)) if by_device_name else (k,)

    ga = _graph(ref_devs, lambda n: ("name", keyfn(n)) if keyfn(n) in visible else ("free",), dl, mode, oriented)
    gb = _graph(ext_devs, lambda n: ("name", ename[n]) if ename.get(n) else ("free",), dl, mode, oriented)
    return ga, gb


def _anchored_vf2(ref_devs, ext_devs, ename, keyfn, dialect, mode, oriented, by_device_name, deadline):
    """(found, mapping {drawn net: reference net}) by anchored VF2; raises _Timeout at the deadline."""
    ga, gb = _anchored_graphs(ref_devs, ext_devs, ename, keyfn, dialect, mode, oriented, by_device_name)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return False, None
    GM = _graph_matcher()
    gm = GM(gb, ga, deadline=deadline, node_match=lambda x, y: x["label"] == y["label"],
            edge_match=lambda x, y: x["roles"] == y["roles"])
    if not gm.is_isomorphic():
        return False, None
    return True, {k[1]: v[1] for k, v in gm.mapping.items() if k[0] == "N"}


def _orbit(ref_devs, ext_devs, ename, keyfn, dialect, mode, oriented, cap, deadline):
    """Every correspondence consistent with the anchors, as distinct pin-level assignments (I2 §3.8, R7):
    ([(net_map, dev_map)], capped). dev_map = {drawn device cell id: reference device name}."""
    ga, gb = _anchored_graphs(ref_devs, ext_devs, ename, keyfn, dialect, mode, oriented, True)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return [], False
    GM = _graph_matcher()
    gm = GM(gb, ga, deadline=deadline, node_match=lambda x, y: x["label"] == y["label"],
            edge_match=lambda x, y: x["roles"] == y["roles"])
    seen, out = set(), []
    for m in gm.isomorphisms_iter():
        nm = {k[1]: v[1] for k, v in m.items() if k[0] == "N"}
        dm = {ext_devs[k[1]].params.get("inst", str(k[1])): ref_devs[v[1]].name for k, v in m.items() if k[0] == "D"}
        key = tuple(sorted((i, r, str(nm.get(n))) for i, d in enumerate(ext_devs) for r, n in d.pins.items()))
        key = (key, tuple(sorted(dm.items())))
        if key in seen:
            continue
        seen.add(key)
        out.append((nm, dm))
        if len(out) >= cap:
            return out, True
    return out, False


def _incidence(devs, net, mode, dialect, oriented):
    c = Counter()
    for d in devs:
        ori = oriented(d)
        for r, n in d.pins.items():
            if n == net and not (mode == "nobulk" and d.kind in MOS and r == "b"):
                c[(_nm.canon(d.name, dialect), _role_label(d.kind, r, ori))] += 1
    return c


# =================================================================================================== required names
def _rail_kind(net, iface) -> str:
    cls = railspec.rail_class(net, iface)
    if cls in ("node0", "global_ground", "ground"):
        return "ground"
    if cls in ("global_supply", "supply"):
        return "supply"
    if cls in ("negsupply", "body"):
        return cls
    low = net.lower()
    m = RAILISH.match(low)
    if m and re.match(r"(?i)^[ad]?v(dd|cc|pp|pos|ps)", low):
        return "supply"
    if m and re.match(r"(?i)^[ad]?v(ee|neg)", low):
        return "negsupply"
    return "ground"


def _port_classifier(ref):
    """recognize.classify_port bound to the circuit when the recognizer takes it (WP-H's token rules exclude hier and
    generated nets through the circuit); the round-2 one-argument classifier otherwise."""
    import inspect

    from .recognize import classify_port
    try:
        takes_c = len(inspect.signature(classify_port).parameters) >= 2
    except (TypeError, ValueError):  # pragma: no cover
        takes_c = False
    return (lambda n: classify_port(n, ref)) if takes_c else classify_port


def required_names(ref) -> tuple:
    """(ports: list[PortDecl], rails: dict[str, RailDecl], ports_source) the drawing must show (I2 §3.7).

    Ports: declared first (`Interface.ports` with source declared/cli, else the round-2 `Circuit.ports` of the top
    cell), in declared order; otherwise inferred by `recognize.classify_port` (in/out/bias/clk), excluding hier and
    generated nets, sorted. Rails: declared `Interface.rails` on the circuit's nets, the name classes (railspec name
    rule), and rail-like names (RAILISH) that are MOS bulks or declared ports. Rail-like declared ports are rails, not
    ports."""
    from .netlist import PortDecl, RailDecl, is_ground_by_name, is_supply_by_name
    iface = getattr(ref, "interface", None)
    classify_port = _port_classifier(ref)
    devs = _ref_devices(ref)
    nets = _ref_nets(devs)

    def k(n):
        return railspec.key(n, iface)

    decl_ports = [p for p in (getattr(iface, "ports", None) or []) if getattr(p, "source", "") in ("declared", "cli")]
    if decl_ports:
        decl = [(p.name, p) for p in decl_ports]
        src = "cli" if all(p.source == "cli" for p in decl_ports) else "declared"
    elif getattr(ref, "ports", None):
        decl = [(p, None) for p in ref.ports]
        src = "declared"
    else:
        decl, src = [], "inferred"
    decl_keys = {k(n) for n, _ in decl}
    rails = {}
    for n, r in (getattr(iface, "rails", None) or {}).items():
        if any(k(x) == k(n) for x in nets) or k(n) in decl_keys:
            rails[n] = r
    rail_keys = {k(n) for n in rails}
    bulk = Counter(k(d.pins["b"]) for d in devs if d.kind in MOS and "b" in d.pins)
    for n in nets:
        if k(n) in rail_keys:
            continue
        if is_ground_by_name(n) or is_supply_by_name(n):
            rails[n] = RailDecl(n, _rail_kind(n, iface), "name_list")
        elif RAILISH.match(n) and (bulk[k(n)] >= 1 or k(n) in decl_keys):
            rails[n] = RailDecl(n, _rail_kind(n, iface), "declared" if k(n) in decl_keys else "name_list")
        else:
            continue
        rail_keys.add(k(n))
    origin = getattr(ref, "net_origin", None) or {}
    if decl:
        ports = []
        for i, (n, p) in enumerate(decl):
            if k(n) in rail_keys:
                continue
            ports.append(p if p is not None else PortDecl(n, i, None, "signal", "declared"))
    else:
        ports = [PortDecl(n, i, None, "signal", "inferred") for i, n in enumerate(sorted(
            n for n in nets if classify_port(n) in ("in", "out", "bias", "clk") and k(n) not in rail_keys
            and origin.get(n) not in ("hier", "generated")))]
    return ports, dict(sorted(rails.items())), src


def effective_interface(ref):
    """The interface the drawing is checked against, as one netlist.Interface (I2 §3.7): `ref.interface` completed
    with the declared top-cell ports of the round-2 parser (`Circuit.ports`), else the inferred ports, and with every
    required rail (declared, name class, rail-like bulk / declared-port names) as a RailDecl. Generators that draw
    the interface (realize, ELK, annotate) and railspec calls use it, so what is drawn and what is required agree
    while the parser (WP-A) does not fill `Circuit.interface` yet. Returns a new Interface; `ref` is unchanged."""
    import dataclasses

    from .netlist import Interface, PortDecl
    base = getattr(ref, "interface", None) or Interface()
    ports, rails, src = required_names(ref)
    decl = {railspec.key(p.name, base): p for p in (base.ports or [])}
    out_ports = []
    for i, p in enumerate(ports):
        q = decl.get(railspec.key(p.name, base))
        out_ports.append(q if q is not None else PortDecl(p.name, i, p.direction, p.role, src))
    rail_ports = []
    if src != "inferred":                      # rail-like declared ports keep their place in the declared order
        for n, r in rails.items():
            if r.source == "declared":
                role = {"ground": "ground", "supply": "supply", "negsupply": "negsupply"}.get(r.kind, "supply")
                rail_ports.append(PortDecl(n, len(out_ports) + len(rail_ports), None, role, "declared"))
    all_rails = dict(base.rails or {})
    for n, r in rails.items():
        all_rails.setdefault(n, r)
    source = base.source if (base.ports or base.rails) else ("declared" if src != "inferred" else "inferred")
    return dataclasses.replace(base, ports=out_ports + rail_ports, rails=all_rails, source=source)


# =================================================================================================== verify
def _cause(flags) -> str | None:
    for c in CAUSE_ORDER:
        if flags.get(c):
            return c
    return None


def verify_file(ref, file_or_sch, policy: VerifyPolicy | None = None) -> Verdict:
    """The name-bound verdict of one drawing (text, path or Schematic) against the reference circuit (I2 §4.5)."""
    policy = policy or VerifyPolicy()
    t0 = time.perf_counter()
    dialect = _dialect(ref)
    iface = getattr(ref, "interface", None)

    def keyfn(n):
        return railspec.key(n, iface)

    view = _read_view(file_or_sch, getattr(ref, "name", "read"))
    issues = list(view.issues)
    ref_devs = _ref_devices(ref)
    ref_nets = _ref_nets(ref_devs)
    ref_keys = {}
    for n in ref_nets + [x for x in _ref_nets(_ref_devices(ref, raw=True)) if x not in ref_nets]:
        ref_keys.setdefault(keyfn(n), n)        # (a default BJT substrate's node 0 stays a known name)
    for p in getattr(iface, "ports", None) or []:
        ref_keys.setdefault(keyfn(p.name), p.name)
    oriented_names = {_nm.canon(d.name, dialect) for d in ref_devs if _oriented(d)}

    def oriented(d):
        return _nm.canon(d.name, dialect) in oriented_names

    # ---- alias cells against the interface (I2 §3.5) -------------------------------------------------------------
    for word, attr in (("ground", "ground_alias"), ("supply", "supply_alias")):
        shown = view.alias_cells.get(word)
        decl = getattr(iface, attr, None)
        if shown and not (decl and keyfn(shown) == keyfn(decl)):
            issues.append(make_issue("AliasConflict", detail=f"alias cell '{word} = {shown}' is not declared by the "
                                     f"interface ({attr}={decl!r})"))
    alias_cell_conflict = any(i.code == "AliasConflict" for i in issues)

    # ---- text-less glyphs (railspec.resolve; policy.ground_glyph) ------------------------------------------------
    gnd_cls = [n for n in ref_nets if railspec.rail_class(n, iface) in ("node0", "global_ground", "ground", "negsupply")
               or _is_ground_like(n)]
    sup_cls = [n for n in ref_nets if _is_supply_like(n)]

    def textless_name(glyph):
        if policy.ground_glyph == "single_ground":       # round-2 convention (comparison tables only)
            if glyph == "gnd":
                if CANON_GROUND in ref_keys:
                    return CANON_GROUND
                return gnd_cls[0] if len(gnd_cls) == 1 else CANON_GROUND
            if glyph == "vdd":
                return sup_cls[0] if len(sup_cls) == 1 else None
            return None
        return railspec.resolve(glyph, "", iface, view.alias_cells)

    uf, nets, touched, tl_issues = _build(view, keyfn, textless_name)
    textless_supply = 0
    if tl_issues:
        bad_glyphs = {g for g in ("vdd", "vneg", "body") if isinstance(textless_name(g), Issue)}
        for n in nets:
            if any(n.textless.get(g) for g in bad_glyphs):
                textless_supply += 1
                issues.append(make_issue("TextlessSupplyGlyph", cell=n.id,
                                         detail=",".join(sorted(g for g in bad_glyphs if n.textless.get(g)))))
    # ---- foreign files: a text typed by rule that touches nothing is an annotation -------------------------------
    floating = [it for it in view.items if it.kind == "label" and ("pin", it.id, it.anchor_pin()) not in touched]
    if floating and view.mode == "foreign":
        drop = {it.id for it in floating}
        view.annot += [(it.id, it.text, True) for it in floating]
        view.items = [it for it in view.items if it.id not in drop]
        uf, nets, touched, _tl = _build(view, keyfn, textless_name)
        floating = []
    typed_by_rule = sum(1 for it in view.items if it.by_rule)
    for it in floating:
        issues.append(make_issue("FloatingLabel", cell=it.id, detail=it.text[:40]))

    # ---- names of the drawn nets ---------------------------------------------------------------------------------
    alias_conflicts = []
    for n in nets:
        if len(n.names) > 1:
            alias_conflicts.append(sorted(n.names))
            issues.append(make_issue("AliasConflict", cell=n.id, detail=" / ".join(sorted(n.names))[:120]))
        n.name = sorted(n.names)[0] if n.names else None
    unknown = sorted({n.name for n in nets if n.name and n.name not in ref_keys})
    for u in unknown:
        issues.append(make_issue("UnknownName", ref=u, detail="ground_glyph_not_node0" if u == CANON_GROUND else None))
    coll = _nm.collisions(ref_nets, dialect)
    coll.update(_nm.collisions([d.name for d in ref_devs], dialect))
    for kk, sp in sorted(coll.items()):
        issues.append(make_issue("CaseCollision", ref=kk, detail="/".join(sp)))

    # ---- devices -------------------------------------------------------------------------------------------------
    bdef = {w.split()[0]: keyfn(n) for w, n in view.alias_cells.items() if w.endswith(" bulk")}
    ext, ename, dev_issues, dcnt = _drawn_devices(view, uf, nets, policy, dialect, bdef)
    issues += dev_issues
    berr = _bijection(ref_devs, ext.devices, dialect)
    for code, lst in berr.items():
        for x in lst:
            issues.append(make_issue(code, ref=str(x)))
    dev_ok = not any(berr.values())
    if dev_ok:                                         # bound devices carry the reference spelling
        byk = {_nm.canon(d.name, dialect): d for d in ref_devs}
        for e in ext.devices:
            e.params["label"] = e.name
            e.name = byk[_nm.canon(e.name, dialect)].name

    # ---- hidden data (cross-checked, never anchors) --------------------------------------------------------------
    hidden = _hidden_check(view, nets, ext, ename, keyfn, dialect)
    enforce_wire = policy.enforce_hidden == "always" or (policy.enforce_hidden == "header" and view.header)
    enforce_attr = policy.enforce_hidden in ("always", "header")
    hid_errors = (hidden["wire_bad"] if enforce_wire else 0) + (len(hidden["attr_bad"]) if enforce_attr else 0)
    for cid, what in hidden["wire_list"]:
        issues.append(make_issue("HiddenVisibleMismatch" if enforce_wire else "HiddenMismatchLegacy", cell=cid,
                                 detail=what))
    for cid, what in hidden["attr_bad"]:
        issues.append(make_issue("HiddenVisibleMismatch" if enforce_attr else "HiddenMismatchLegacy", cell=cid,
                                 detail=what))

    # ---- correspondence ------------------------------------------------------------------------------------------
    corr, mapping, path, nets_only = None, None, None, None
    if dev_ok:
        if policy.force_path != "vf2":
            corr, mapping = _fast_path(ref_devs, ext.devices, ename, keyfn, dialect, policy.mode, oriented)
            path = "fast"
        if corr is None:
            path = "vf2" if path is None else "fast+vf2"
            try:
                corr, mapping = _anchored_vf2(ref_devs, ext.devices, ename, keyfn, dialect, policy.mode, oriented,
                                              True, time.perf_counter() + max(0.0, policy.timeout_s))
            except _Timeout:
                corr, mapping = "undecided", None
    else:
        try:
            nets_only = _anchored_vf2(ref_devs, ext.devices, ename, keyfn, dialect, policy.mode, oriented, False,
                                      time.perf_counter() + max(0.0, policy.timeout_s))[0]
        except _Timeout:
            nets_only = None
        if not policy.require_devices:
            corr = nets_only if nets_only is not None else "undecided"
            path = "nets_only"
    undecided = corr == "undecided"
    if undecided:
        issues.append(make_issue("VerifyUndecided", detail=f"timeout {policy.timeout_s}s ({path})"))
        mapping = None
    elif corr is not True and (dev_ok or not policy.require_devices):
        issues.append(make_issue("NoCorrespondence", detail=path))
        mapping = None
    # post-correspondence hidden check: n2s_bulk on an unnamed bulk net
    if mapping is not None:
        for cid, hb, net_id in hidden["bulk_unnamed"]:
            got = mapping.get(net_id)
            if got is not None and keyfn(got) != keyfn(hb):
                if enforce_attr:
                    hid_errors += 1
                issues.append(make_issue("HiddenVisibleMismatch" if enforce_attr else "HiddenMismatchLegacy",
                                         cell=cid, detail=f"n2s_bulk={hb} but the bulk net is {got}"))

    # ---- port directions ------------------------------------------------------------------------------------------
    decl_dir = {keyfn(p.name): p.direction for p in (getattr(iface, "ports", None) or []) if p.direction}
    dir_bad = 0
    for it in view.items:
        if it.kind == "port" and it.direction and it.text:
            want = decl_dir.get(keyfn(it.text))
            if want and want != it.direction:
                dir_bad += 1
                issues.append(make_issue("PortDirectionMismatch", cell=it.id,
                                         detail=f"{it.text}: drawn {it.direction}, declared {want}"))

    strict = policy.ground_glyph != "single_ground"
    role_mismatch = sum(1 for i in issues if i.code == "RoleShapeMismatch")
    devices_bound = dev_ok and not dcnt["grammar"]
    flags = {
        "implied_bulk": dcnt["implied_bulk_unresolved"] > 0,
        "ground_glyph_not_node0": CANON_GROUND in unknown and CANON_GROUND not in ref_keys,
        "unknown_name": bool(unknown),
        "alias_conflict": bool(alias_conflicts) or alias_cell_conflict,
        "case_collision": bool(coll),
        "device_binding": not devices_bound and policy.require_devices,
        "floating_label": bool(floating),
        "symbol": bool(role_mismatch or dcnt["pin_mismatch"] or dcnt["unrecognized_symbol"]),
        "textless_supply": strict and textless_supply > 0,
        "undecided": undecided,
        "no_correspondence": corr is not True and not undecided,
        "hidden_mismatch": hid_errors > 0,
        "port_direction": dir_bad > 0,
    }
    sound = not any(flags.values())
    cause = None if sound else _cause(flags)

    # ---- completeness (I2 §3.7) ----------------------------------------------------------------------------------
    ports, rails, src = required_names(ref)
    # names shown = the name each drawn net is read under (a second name on one net is an AliasConflict; the drawing
    # is then unsound, and the name it is read under is the sorted-first one, as in the I2 v3 prototype)
    vis = {n.name for n in nets if n.name}
    native = {keyfn(it.text) for it in view.items if it.kind in ("label", "port", "rail") and it.text and it.native}
    native |= {n.name for n in nets if n.name and n.textless}
    bound_names = set()                 # visible names bound to their reference net (by the correspondence when
    for n in nets:                      # sound, else by the device-pin incidence of that one net)
        if not n.name or n.name not in ref_keys:
            continue
        if sound or (dev_ok and _incidence(ref_devs, ref_keys[n.name], policy.mode, dialect, oriented)
                     == _incidence(ext.devices, n.id, policy.mode, dialect, oriented)):
            bound_names.add(n.name)

    def bound(net):
        return keyfn(net) in bound_names

    pnames = [p.name for p in ports]
    miss_p = [p for p in pnames if keyfn(p) not in vis]
    miss_r = [r for r in rails if keyfn(r) not in vis]
    shown_p = [p for p in pnames if keyfn(p) in vis]
    shown_r = [r for r in rails if keyfn(r) in vis]
    bound_p = [p for p in shown_p if bound(p)]
    bound_r = [r for r in shown_r if bound(r)]
    for p in miss_p:
        issues.append(make_issue("PortMissing", ref=p))
    for p in shown_p:
        if p not in bound_p:
            issues.append(make_issue("PortMisbound", ref=p))
    for r in miss_r:
        issues.append(make_issue("RailMissing", ref=r))
    nets_req, miss_n = [], []
    if policy.require_named_nets:
        origin = getattr(ref, "net_origin", None) or {}
        taken = {keyfn(x) for x in pnames} | {keyfn(x) for x in rails}
        nets_req = [n for n in ref_nets if origin.get(n) == "user" and keyfn(n) not in taken]
        miss_n = [n for n in nets_req if keyfn(n) not in vis]
    complete = not miss_p and not miss_r and not miss_n
    ports_native = sum(1 for p in pnames if keyfn(p) in native)
    complete_native = complete and ports_native == len(pnames)

    # ---- orbit (sound drawings only) ------------------------------------------------------------------------------
    orbit, orbit_size, orbit_capped = [], None, False
    if sound and corr is True:
        try:
            orbit, orbit_capped = _orbit(ref_devs, ext.devices, ename, keyfn, dialect, policy.mode, oriented,
                                         max(1, policy.orbit_cap), time.perf_counter() + max(0.0, policy.timeout_s))
            orbit_size = len(orbit)
        except _Timeout:
            orbit, orbit_size, orbit_capped = [], None, True
    device_map = None
    if dev_ok:
        device_map = {e.params["inst"]: e.name for e in ext.devices}

    verified = bool(sound and complete and not undecided)
    t_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    v = Verdict(sound=bool(sound), complete=bool(complete), complete_native=bool(complete_native), verified=verified,
                undecided=undecided, exact_attr=None, mapping=mapping if corr is True else None, device_map=device_map,
                orbit=orbit, orbit_size=orbit_size, orbit_capped=bool(orbit_capped),
                ports={"source": src, "required": pnames, "total": len(pnames), "shown": len(shown_p),
                       "bound": len(bound_p), "native": ports_native, "missing": miss_p,
                       "misbound": [p for p in shown_p if p not in bound_p],
                       "directions": {p.name: p.direction for p in ports if p.direction}},
                rails={"required": list(rails), "total": len(rails), "shown": len(shown_r), "bound": len(bound_r),
                       "missing": miss_r, "misbound": [r for r in shown_r if r not in bound_r],
                       "decl": dict(rails), "nets_required": nets_req, "nets_missing": miss_n},
                issues=issues,
                stats={"path": path, "t_ms": t_ms, "mode": view.mode, "header": view.header, "source": view.source,
                       "cause": cause, "typed_by_rule": typed_by_rule, "free_text": len(view.annot),
                       "hidden_mismatch": hidden["wire_bad"] + len(hidden["attr_bad"]),
                       "hidden_wire_mismatch": hidden["wire_bad"], "devices_bound": devices_bound,
                       "nets_only": nets_only if not dev_ok else (corr is True), "alias_conflicts": len(alias_conflicts),
                       "unknown_names": unknown, "textless_supply": textless_supply,
                       "floating_labels": len(floating), "role_mismatch": role_mismatch,
                       "implied_bulk_unresolved": dcnt["implied_bulk_unresolved"],
                       "ground_glyph": policy.ground_glyph, "enforce_hidden": policy.enforce_hidden,
                       "alias_cells": dict(view.alias_cells), "bound_names": sorted(bound_names)})
    v.drawn = ext                                       # drawn circuit (net ids '#k'); for orbit metrics
    v.schematic = view.sch
    v.ename = ename
    return v


def _is_ground_like(n) -> bool:
    from .netlist import is_ground_by_name
    return is_ground_by_name(n)


def _is_supply_like(n) -> bool:
    from .netlist import is_supply_by_name
    return is_supply_by_name(n)


def _hidden_check(view, nets, ext, ename, keyfn, dialect) -> dict:
    """Hidden data against the visible content (I2 §3.2 item 2). Wire nets (round-2 n2snet / round-3 n2s_net on
    wires): per drawn net, the prototype rule (a named net's hidden values must all be its name; an unnamed net may
    carry at most one hidden value and not another net's visible name). Cell attributes: n2s_name vs line 1, n2s_net
    / n2s_port vs the visible name, n2s_dir vs the glyph direction, n2s_bulk vs the bulk net."""
    vis_names = {n.name for n in nets if n.name}
    wire_bad, wire_list = 0, []
    for n in nets:
        hv = {keyfn(view.wires[k].net) for k in n.wires if getattr(view.wires[k], "net", None)}
        if not hv:
            continue
        bad = any(h != n.name for h in hv) if n.name else (len(hv) > 1 or any(h in vis_names for h in hv))
        if bad:
            wire_bad += 1
            wire_list.append((n.id, f"hidden wire nets {sorted(hv)} on drawn net {n.name or n.id}"))
    attr_bad, bulk_unnamed = [], []
    for it in view.items:
        a = it.attrs or {}
        if it.kind == "device":
            hn = a.get("n2s_name")
            vis = _nm.first_line(it.text)
            vis = vis.split(":", 1)[0] if it.inst.sym.name.startswith("sub_") and ":" in vis else vis
            if hn is not None and _nm.canon(hn, dialect) != _nm.canon(vis, dialect):
                attr_bad.append((it.id, f"n2s_name={hn} but the visible name is {vis!r}"))
        else:
            hn = a.get("n2s_net") or (a.get("n2s_port") if it.kind == "port" else None)
            if hn is not None:
                shown = it.text
                if not shown:                         # a text-less glyph: compare with the name it resolved to
                    shown = next((n.name for n in nets if n.textless.get(it.glyph or "")), None) or ""
                if shown and keyfn(hn) != keyfn(shown):
                    attr_bad.append((it.id, f"hidden {hn} but the visible name is {shown!r}"))
            hd = a.get("n2s_dir")
            if it.kind == "port" and hd and it.direction and hd != it.direction:
                attr_bad.append((it.id, f"n2s_dir={hd} but the glyph shows {it.direction}"))
    by_inst = {e.params.get("inst"): e for e in ext.devices}
    for it in view.items:
        hb = (it.attrs or {}).get("n2s_bulk")
        if it.kind != "device" or hb is None:
            continue
        e = by_inst.get(it.id)
        if e is None or "b" not in e.pins:
            continue
        nid = e.pins["b"]
        nm = ename.get(nid)
        if nm is not None:
            if keyfn(hb) != nm:
                attr_bad.append((it.id, f"n2s_bulk={hb} but the bulk net is {nm}"))
        elif not str(nid).startswith("#bulk?"):
            bulk_unnamed.append((it.id, hb, nid))
    return {"wire_bad": wire_bad, "wire_list": wire_list, "attr_bad": attr_bad, "bulk_unnamed": bulk_unnamed}


# =================================================================================================== netlist vs netlist
@dataclass
class Binding:
    """Anchors of one comparison: devices by canonical instance name, nets by visible name; internal nets free."""
    devices: dict = field(default_factory=dict)      # drawn device id -> reference device name
    nets: dict = field(default_factory=dict)         # drawn net id -> anchored reference net name (None = free)
    ports: dict = field(default_factory=dict)        # reference port -> drawn net id
    mode: str = "n2s"                                # 'n2s' | 'foreign'

    @classmethod
    def interface(cls, a, b) -> "Binding":
        """Binding for two netlists: devices by canonical name; the union of both interfaces (declared ports in order,
        else inferred; all rails; parser aliases) anchored by name; internal nets free (I2 §4.8). `nets` maps every
        net of `b` to its anchor key (None = free); `devices` maps b's device names to a's."""
        da, db = _dialect(a), _dialect(b)
        anchors = set()
        for c in (a, b):
            ports, rails, _src = required_names(c)
            anchors |= {railspec.key(p.name, c.interface) for p in ports}
            anchors |= {railspec.key(r, c.interface) for r in rails}
        ka = {_nm.canon(d.name, da): d.name for d in _ref_devices(a)}
        devices = {d.name: ka.get(_nm.canon(d.name, db)) for d in _ref_devices(b)}
        nets = {}
        for n in _ref_nets(_ref_devices(b)):
            kk = railspec.key(n, b.interface)
            nets[n] = kk if kk in anchors else None
        ports = {p.name: railspec.key(p.name, b.interface) for p in required_names(b)[0]}
        return cls(devices=devices, nets=nets, ports=ports, mode="n2s")


def bound_mapping(a, b, mode: str = "strict", binding: Binding | None = None, timeout_s: float = 30.0):
    """Name-bound correspondence of two netlists: {net of b: net of a}, or None if they are not equivalent under the
    binding (default Binding.interface(a, b)). mode 'strict' | 'nobulk'."""
    dialect = _dialect(a)
    binding = binding or Binding.interface(a, b)
    ra, rb = _ref_devices(a), _ref_devices(b)
    if any(_bijection(ra, rb, dialect).values()):
        return None
    ia = getattr(a, "interface", None)

    def keyfn(n):
        return railspec.key(n, ia)

    anchors = {v for v in binding.nets.values() if v}
    a_anch = {keyfn(n) for n in _ref_nets(ra)} & _all_anchors(a, b)
    b_anch = set(anchors)
    if a_anch != b_anch:                       # an anchored name must exist on both sides
        return None
    ename = dict(binding.nets)
    oriented_names = {_nm.canon(d.name, dialect) for d in ra if _oriented(d)}

    def oriented(d):
        return _nm.canon(d.name, dialect) in oriented_names

    ok, mapping = _fast_path(ra, rb, ename, keyfn, dialect, mode, oriented)
    if ok is None:
        try:
            ok, mapping = _anchored_vf2(ra, rb, ename, keyfn, dialect, mode, oriented, True,
                                        time.perf_counter() + timeout_s)
        except _Timeout:
            return None
    return mapping if ok is True else None


def _all_anchors(a, b) -> set:
    out = set()
    for c in (a, b):
        ports, rails, _src = required_names(c)
        out |= {railspec.key(p.name, c.interface) for p in ports}
        out |= {railspec.key(r, c.interface) for r in rails}
    return out


def equivalent_bound(a, b, mode: str = "strict", binding: Binding | None = None) -> bool:
    """Name-bound equivalence of two netlists (I2 §4.8 `equivalent(a, b, 'strict'|'bound'|'nobulk')` without
    attributes): devices by canonical instance name, interface ports and rails of both circuits anchored by name,
    internal nets free. 'strict'/'bound' keep MOS bulks; 'nobulk' drops them."""
    m = "nobulk" if mode == "nobulk" else "strict"
    return bound_mapping(a, b, m, binding) is not None


# =================================================================================================== orbit metrics
def orbit_metrics(verdict: Verdict, fn) -> tuple:
    """(min, max) of a convention metric fn(net_map) over the verdict's orbit (I2 §3.8); (None, None) without an
    orbit (unsound or undecided drawings)."""
    vals = [fn(nm) for nm, _dm in (verdict.orbit or [])]
    vals = [x for x in vals if x is not None]
    return (min(vals), max(vals)) if vals else (None, None)


def orbit_conventions(ref, verdict: Verdict, st=None) -> dict:
    """Convention metrics over the orbit: {'conv': conventions of the minimizing correspondence, 'score_min',
    'score_max', 'vary_keys'}; all None when the drawing is not sound (metrics are computed only on sound drawings)."""
    out = {"conv": None, "score_min": None, "score_max": None, "vary_keys": []}
    if not verdict.sound or not verdict.orbit or getattr(verdict, "drawn", None) is None:
        return out
    from .metrics import convention_score, conventions
    from .recognize import recognize
    st = st or recognize(ref)
    rows, parts = [], defaultdict(set)
    for nm, _dm in verdict.orbit:
        conv = conventions(verdict.schematic, ref, st, ext=verdict.drawn, netmap=nm)
        rows.append((convention_score(conv), conv))
        for k, x in conv.items():
            parts[k].add(None if x is None else round(x, 6))
    lo = min(rows, key=lambda r: r[0])
    out.update(conv=lo[1], score_min=lo[0], score_max=max(r[0] for r in rows),
               vary_keys=sorted(k for k, s in parts.items() if len(s) > 1))
    return out


def schema3_fields(ref, file_or_sch, policy: VerifyPolicy | None = None, st=None, conventions: bool = True) -> dict:
    """The schema-3 fields owned by WP-C for one drawing (plan §2.4; I2 §4.7), for pipeline.evaluate to merge.
    `verified` here is the WP-C part (exact_bound and interface_complete and not undecided); the pipeline composes the
    final value with input_complete, exact_attr and lint_clean (schema.compose_verified)."""
    v = verify_file(ref, file_or_sch, policy)
    p, r = v.ports, v.rails
    out = {
        "exact_bound": v.sound, "interface_complete": v.complete, "interface_complete_native": v.complete_native,
        "verify_undecided": v.undecided, "verified": v.verified, "verify_path": v.stats.get("path"),
        "verify_ms": v.stats.get("t_ms"), "verify_cause": v.stats.get("cause"),
        "ports_source": p["source"], "ports_total": p["total"], "ports_shown": p["shown"], "ports_bound": p["bound"],
        "ports_native": p["native"], "ports_misbound": len(p["misbound"]),
        "ports_missing": ",".join(p["missing"])[:200], "ports_required": ",".join(p["required"])[:400],
        "rails_total": r["total"], "rails_shown": r["shown"], "rails_bound": r["bound"],
        "rails_missing": ",".join(r["missing"])[:200], "rails_required": ",".join(r["required"])[:400],
        "devices_bound": v.stats.get("devices_bound"), "exact_bound_nets_only": v.stats.get("nets_only"),
        "issues": issues_field(v.issues), "hidden_mismatch": v.stats.get("hidden_mismatch", 0),
        "typed_by_rule": v.stats.get("typed_by_rule", 0), "orbit_size": v.orbit_size, "orbit_capped": v.orbit_capped,
        "convention_score": None, "convention_score_max": None,
    }
    if conventions:
        oc = orbit_conventions(ref, v, st)
        if oc["conv"] is not None:
            out.update({f"conv_{k}": x for k, x in oc["conv"].items()})
        out["convention_score"], out["convention_score_max"] = oc["score_min"], oc["score_max"]
    return out


__all__ = ["Issue", "Verdict", "VerifyPolicy", "Binding", "RawCell", "implied_bulk", "three_terminal_ok",
           "required_names", "type_cells", "verify_file", "orbit_metrics", "orbit_conventions", "schema3_fields",
           "equivalent_bound", "bound_mapping", "shape_kind", "RAIL_SHAPES", "PORT_SHAPES", "GLYPH_CLASS"]
