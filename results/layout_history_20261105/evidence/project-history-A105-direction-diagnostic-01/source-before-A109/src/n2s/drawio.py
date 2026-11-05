"""draw.io (diagrams.net) file layer: emission and reading (WP-D; ROUND3_PLAN.md §2.3, I7 §4.5-4.6, I1 §4.8, I2
§3.2-3.3, I6 §4.13).

WRITER `to_drawio(sch, page_name=None, *, cfg=None, writer=None)`. The writer is chosen by `writer`, else `cfg.writer`,
else `sch.meta['writer']`, else the active engine configuration (config.EngineConfig, N2S_PROFILE / N2S_ABL):
  'r2'      the round-2 writer, byte for byte (bare mxCells; the wire net in the style key `n2snet`; `Inst.attrs`
            ignored). Profile 'r2' (regression gate R-3).
  'object'  the round-3 object model (I7 §4.5, profile 'r3'). Every cell that carries data is an
            `<object id=.. label=.. n2s_role=..>` wrapper around its mxCell, so draw.io's Edit Data dialog shows one
            row per field and draw.io re-saves keep it:
            * device     line 1 = instance name, lines 2+ = parameter tokens (`Inst.label`, '\\n'-joined, written as
                         HTML lines); data = `Inst.attrs` (n2s_name, n2s_kind, n2s_model, n2s_p_<k> raw, n2s_v_<k>
                         checked value cache, n2s_x_<k> scope, n2s_ref_*, n2s_expr, n2s_bulk, n2s_src, ...);
                         `placeholders="1"`;
            * netlabel / port / gnd / vdd / vneg / body: `n2s_net` (+ port `n2s_dir`), name cells written `html=0`;
            * wire       a bare edge `<mxCell id="w<k>" style="..;n2s=wire;n2snet=<net>;">`: the net name for NAMING
                         AND IDENTITY RECOVERY ONLY (plan §2.5 #5; I7 §4.3 n2s_net), kept in the round-2 style key so
                         wires stay plain edges that round-2-era tools and the I2 fixtures edit by id; the reader also
                         takes an `n2s_net` data attribute when draw.io wraps an edited edge in an <object>. Junction
                         dots are bare cells as in round 2;
            * legend     `n2s_role="legend"`, one `n2s_line_<i>` per line; directives `n2s_role="directives"`, one
                         `n2s_card_<i>` per SPICE statement (S == D applies); alias `n2s_alias` + `n2s_net`;
            * container  `swimlane;container=1;collapsible=0`, `n2s_role="container"`; members, hports and inner
                         wires are children with parent-relative geometry and points (I6 §4.13);
            * hport      `n2s_role="hport"`, value = net name (a junction plus a name binding);
            * provenance on the diagram root cell (`<object id="0" n2s_role="header" n2s_version="3" ...>`), never
                         visible (I7 §4.5, I1 amendment 4).

READER `read_drawio(text, name='read', *, mode='auto', scene=None) -> Schematic` (I7 §4.6, I1 §4.8, I2 §3.2, I6
§4.13):
  * decoding: defusedxml; mxfile or bare mxGraphModel; compressed diagrams (base64 + raw inflate + URL decoding);
    `<object>`/`<UserObject>` wrappers (id, label or value and data from the wrapper; style and geometry from the inner
    mxCell); placeholders; HTML labels decoded as a browser does (<br>/<div>/<p> breaks, tags dropped, entities and
    &nbsp; decoded); page 1 is the drawing, electrical cells on other pages -> ExtraPageWithElectricalCells;
  * geometry: absolute through the parent chain, for vertices and for edge sourcePoint / targetPoint / Array points
    (relative to the edge's parent); layers and `visible="0"` chains are recorded (`meta['hidden_cells']`);
  * containers (`container=1`, `swimlane`, `n2s=container`) are not symbols; an edge ending on a container raises
    ValueError; `collapsed="1"` is recorded (`Container.collapsed`, `meta['collapsed']`); hports are read into
    `sch.hports`;
  * marking modes (`meta['mode']`): 'n2s' (automatic when the root provenance or any n2s-marked cell is present):
    only typed cells carry names; every other text is an annotation (`meta['annotations']`, `meta['free_text']` with the
    distance to the nearest wire; FreeTextNearWire / UntypedText) and never connects. 'foreign' (no n2s marking): a
    text is a net label iff its anchor touches a wire end or a pin and it is a single token without '=' (I2 §3.2
    published rule; counted in `meta['typed_by_rule']`), all other text is an annotation. 'legacy': the round-2
    heuristic (any text cell with a value is a net label), on request only;
  * inventory: every unmapped vertex -> `meta['unrecognized_cells']`; mxgraph.electrical shapes and n2s-marked cells
    that cannot be mapped give UnrecognizedElectricalCell; hidden name data are cross-checked against the visible text
    (HiddenVisibleMismatch in files with the provenance header, HiddenMismatchLegacy otherwise);
  * `Inst.attrs` = the wrapper's n2s_* data; `sch.header` = the root provenance; `meta['issues']` = verdict.Issue list;
    `meta['scene']` = display.scene_from_drawio(text) for files with the provenance header (or scene=True).
Files written by the round-2 writer read exactly as before (same Insts, labels, wires, dots), so profile 'r2' metrics
are unchanged.

Helpers (I1 §4.11): `cell_index(root)`, `label_of(holder, cell)`, `set_label(holder, cell, text)`,
`effective_visibility(cell, idx)`, `decode_diagrams(text)`, `provenance(c)`. `quotient_check` / `view_check` are
re-exported from containers.py (WP-H; K4).
"""
from __future__ import annotations

import base64
import hashlib
import html as _html
import math
import re
import urllib.parse
import zlib
from xml.sax.saxutils import escape

try:  # LLM-written files are untrusted input: refuse entity expansion / DTDs
    import defusedxml.ElementTree as ET
except ImportError:  # pragma: no cover
    import xml.etree.ElementTree as ET

from .containers import quotient_check, view_check  # noqa: F401  (re-exported: I6 tests import them from here)
from .schematic import RAIL_ROLES, TEXT_ROLES, Container, HPort, Inst, Schematic, Wire
from .spice.numbers import CASE_SENSITIVE
from .symbols import LIB, Symbol, decode_stencil, stencil_style

BASE = "html=1;strokeWidth=1.6;"
_style_cache = {}

N2S_FILE_VERSION = "3"
NAME_CELL_ROLES = ("netlabel", "port") + RAIL_ROLES
ELECTRICAL_ROLES = ("device", "port", "netlabel", "dot", "hport", "wire", "container") + RAIL_ROLES
NEAR_WIRE_PX = 10.0                     # FreeTextNearWire: annotation box within this distance of a wire
TOL = 1.5                               # geometric tolerance (same as extract.TOL)


def _sym_style(sym: Symbol):
    key = (sym.name, sym.w, sym.h, tuple(sorted(sym.pins.items())), len(sym.prims))
    if key not in _style_cache:
        _style_cache[key] = stencil_style(sym)
    return _style_cache[key]


def _label_style(inst: Inst):
    n = inst.sym.name
    if inst.role == "device":
        if n.startswith(("nmos", "pmos", "npn", "pnp")):
            return ("labelPosition=left;align=right;" if inst.flipH else "labelPosition=right;align=left;") + \
                   "verticalLabelPosition=middle;verticalAlign=middle;spacing=2;"
        if n.endswith("_v") or n in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
            return "labelPosition=right;align=left;verticalLabelPosition=middle;verticalAlign=middle;spacing=2;"
        if inst.flipV and n.startswith("sw_"):    # round 7 (flag scladder): mirrored line switch, text below
            return "labelPosition=center;align=center;verticalLabelPosition=bottom;verticalAlign=top;spacing=2;"
        return "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing=2;"
    if inst.role == "vdd":
        return "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing=-6;"
    if inst.role == "gnd":
        return "labelPosition=center;align=center;verticalLabelPosition=bottom;verticalAlign=top;spacing=0;"
    if inst.role == "port":
        sp = 8 if inst.sym.name in ("port_up", "port_down") else 2     # round 6: vertical pins (realize._label_box)
        return ("labelPosition=right;align=left;" if inst.flipH else "labelPosition=left;align=right;") + \
               f"verticalLabelPosition=middle;verticalAlign=middle;spacing={sp};"
    return ""


# ===================================================================================================== writer
def _active_writer(sch, cfg, writer):
    if writer:
        return writer
    if cfg is not None:
        return cfg.writer
    w = (getattr(sch, "meta", None) or {}).get("writer")
    if w:
        return w
    from .config import EngineConfig
    act = getattr(EngineConfig, "active", None)
    return (act() if act is not None else EngineConfig.from_env()).writer


def to_drawio(sch: Schematic, page_name: str | None = None, *, cfg=None, writer: str | None = None) -> str:
    """draw.io text of a schematic. `writer` 'r2' (round-2 bytes) | 'object' (round-3 object model); default from
    `cfg.writer`, `sch.meta['writer']` or the active engine configuration (module docstring)."""
    w = _active_writer(sch, cfg, writer)
    if w == "r2":
        return _to_drawio_r2(sch, page_name)
    if w == "object":
        return _to_drawio_object(sch, page_name)
    raise ValueError(f"unknown draw.io writer {w!r} (known: 'r2', 'object')")


def _to_drawio_r2(sch: Schematic, page_name: str | None = None) -> str:
    """The round-2 writer, unchanged (regression gate R-3: profile 'r2' drawings byte-identical)."""
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    pin_attach = {}   # (x,y) -> (cell_id, exitX, exitY)
    for inst in sch.insts.values():
        sym = inst.sym
        if inst.role == "netlabel":
            # text cell anchored at its pin; the anchor is a tiny invisible point vertex
            px, py = inst.pin_xy("t")
            tid = escape(inst.id)
            align = "right" if inst.flipH else "left"
            valign = "top" if inst.flipV else "bottom"
            style = (f"text;html=1;n2s=netlabel;align={align};verticalAlign={valign};fontSize=11;"
                     f"spacing=0;spacingLeft=3;spacingRight=3;resizable=0;points=[[{1 if inst.flipH else 0},{0 if inst.flipV else 1},0]];")
            cells.append(f'<mxCell id="{tid}" value="{escape(inst.label)}" style="{style}" vertex="1" parent="1">'
                         f'<mxGeometry x="{inst.x}" y="{inst.y}" width="{sym.w}" height="{sym.h}" as="geometry"/></mxCell>')
            pin_attach[(px, py)] = (inst.id, 1 if inst.flipH else 0, 0 if inst.flipV else 1)
            continue
        style = _sym_style(sym) + BASE + f"n2s={inst.role};" + _label_style(inst)
        if inst.flipH:
            style += "flipH=1;"
        if inst.flipV:
            style += "flipV=1;"
        if inst.role == "port":
            style += "fontSize=12;"
        elif inst.role in ("vdd", "gnd"):
            style += "fontSize=11;"
        else:
            style += "fontSize=12;"
        val = escape(inst.label or "")
        off = ""
        if inst.role == "device" and sym.name in ("nmos4", "pmos4", "nmos_sw4", "pmos_sw4"):
            from .realize import LABEL_DY_4T
            off = f'<mxPoint x="0" y="{LABEL_DY_4T}" as="offset"/>'
        cells.append(f'<mxCell id="{escape(inst.id)}" value="{val}" style="{style}" vertex="1" parent="1">'
                     f'<mxGeometry x="{inst.x}" y="{inst.y}" width="{sym.w}" height="{sym.h}" as="geometry">{off}</mxGeometry></mxCell>')
        for role, (lx, ly) in sym.pins.items():
            px, py = inst.pin_xy(role)
            pin_attach[(px, py)] = (inst.id, lx / sym.w, ly / sym.h)
    for did, (x, y, net) in sch.dots.items():
        cells.append(f'<mxCell id="{did}" value="" style="ellipse;html=1;fillColor=#000000;strokeColor=none;n2s=dot;resizable=0;" '
                     f'vertex="1" parent="1"><mxGeometry x="{x - 3}" y="{y - 3}" width="6" height="6" as="geometry"/></mxCell>')
        pin_attach[(x, y)] = (did, 0.5, 0.5)
    for k, w in enumerate(sch.wires):
        a, b = w.pts[0], w.pts[-1]
        attrs, style = [], f"endArrow=none;html=1;rounded=0;edgeStyle=none;strokeWidth=1.6;n2s=wire;n2snet={escape(w.net)};"
        sa, ta = pin_attach.get(a), pin_attach.get(b)
        if sa:
            attrs.append(f'source="{escape(sa[0])}"')
            style += f"exitX={sa[1]:.6g};exitY={sa[2]:.6g};exitDx=0;exitDy=0;exitPerimeter=0;"
        if ta:
            attrs.append(f'target="{escape(ta[0])}"')
            style += f"entryX={ta[1]:.6g};entryY={ta[2]:.6g};entryDx=0;entryDy=0;entryPerimeter=0;"
        mids = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in w.pts[1:-1])
        geo = (f'<mxGeometry relative="1" as="geometry"><mxPoint x="{a[0]}" y="{a[1]}" as="sourcePoint"/>'
               f'<mxPoint x="{b[0]}" y="{b[1]}" as="targetPoint"/>' + (f'<Array as="points">{mids}</Array>' if mids else "") +
               "</mxGeometry>")
        cells.append(f'<mxCell id="w{k}" value="" style="{style}" edge="1" parent="1" {" ".join(attrs)}>{geo}</mxCell>')
    name = escape(page_name or sch.name)
    return ('<mxfile host="n2s"><diagram name="' + name + '"><mxGraphModel grid="1" gridSize="10" guides="1" '
            'page="0"><root>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")


# ----------------------------------------------------------------------------------------------- object writer
_XML_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")
_ATTR_ESC_RE = re.compile(r"[^A-Za-z0-9_.-]")
_ATTR_UNESC_RE = re.compile(r"_x([0-9A-Fa-f]{2,6})_")
_RESERVED = {"id", "label", "placeholders", "tooltip", "link", "value", "style", "parent", "vertex", "edge"}


def attr_name(key: str) -> str:
    """XML attribute name of a data field: characters outside [A-Za-z0-9_.-] are written as _xHH_ (draw.io's Edit
    Data keys must be XML names). Inverse: attr_key."""
    key = str(key)
    if _XML_NAME_RE.match(key):
        return key
    out = _ATTR_ESC_RE.sub(lambda m: f"_x{ord(m.group(0)):02X}_", key)
    return out if _XML_NAME_RE.match(out) else "n2s_" + out


def attr_key(name: str) -> str:
    return _ATTR_UNESC_RE.sub(lambda m: chr(int(m.group(1), 16)), name)


def _q(s) -> str:
    """XML attribute value (quotes, newlines and tabs kept through attribute normalization)."""
    return escape(str(s), {'"': "&quot;", "\n": "&#10;", "\r": "&#13;", "\t": "&#9;"})


def _n(v) -> str:
    """Coordinate text: integers without a decimal point, other values rounded to 1e-3."""
    f = float(v)
    if f == int(f):
        return str(int(f))
    return repr(round(f, 3))


def _html_lines(lines) -> str:
    return "<br>".join(_html.escape(str(ln), quote=False) for ln in lines)


_PH_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


def _device_label(inst: Inst) -> tuple:
    """(HTML label, placeholders?) of a device cell. Tokens that equal a stored field EXACTLY become draw.io
    placeholders (line 1 = %n2s_name%, a bare value = %n2s_p_value%, 'k=v' = 'k=%n2s_p_k%', 'model=m' / a bare model
    token = %n2s_model%), so an Edit-Data change of that field is what the label shows (I7 §4.5 'the label follows via
    placeholders'); every other token stays literal. The resolved text equals the written lines. Labels containing '%'
    are written literally without placeholders."""
    lines = inst.lines()
    a = inst.attrs or {}
    if not lines or any("%" in ln for ln in lines) or any("%" in str(v) for v in a.values()):
        return _html_lines(lines), False
    if any(ch in str(v) for v in a.values() for ch in "<>&"):
        # round 5: a placeholder value is substituted into the HTML label unescaped, so a bus-indexed name such as
        # 'xm44<1>' would lose '<1>' as a tag; such labels are written literally (escaped)
        return _html_lines(lines), False

    def ph(key):
        nm = attr_name(key)
        return f"%{nm}%" if _PH_NAME_RE.match(nm) else None

    out = []
    for i, ln in enumerate(lines):
        if i == 0:
            out.append(ph("n2s_name") if a.get("n2s_name") is not None and ln == str(a["n2s_name"]) and ph("n2s_name")
                       else ln)
            continue
        toks = []
        for tok in ln.split(" "):
            new = None
            if "=" in tok and not tok.startswith(("{", "'", '"')):
                k, v = tok.split("=", 1)
                key = "n2s_model" if k.lower() == "model" else f"n2s_p_{k.lower()}"
                if key in a and str(a[key]) == v and ph(key):
                    new = f"{k}={ph(key)}"
            elif "n2s_p_value" in a and str(a["n2s_p_value"]) == tok and ph("n2s_p_value"):
                new = ph("n2s_p_value")
            elif "n2s_model" in a and str(a["n2s_model"]) == tok and "n2s_p_value" not in a and ph("n2s_model"):
                new = ph("n2s_model")
            toks.append(new or tok)
        out.append(" ".join(toks))
    return "<br>".join(_html.escape(ln, quote=False) for ln in out), True


def _attrs_xml(attrs: dict) -> str:
    out, seen = [], set()
    for k, v in attrs.items():
        if v is None:
            continue
        nm = attr_name(k)
        if nm in seen or nm in _RESERVED:
            continue
        seen.add(nm)
        out.append(f' {nm}="{_q(v)}"')
    return "".join(out)


def _sym_class(name: str) -> str:
    """Label-placement class of a symbol: 'side' (MOS, BJT: text beside the body), 'vert' (vertical two-terminals and
    sources), 'top' (horizontal two-terminals, subcircuit and generic boxes: text above)."""
    base = name
    for suf in ("_k", "_plus"):
        if base.endswith(suf):
            base = base[: -len(suf)]
    if base.startswith(("nmos", "pmos", "npn", "pnp")):
        return "side"
    if base.endswith("_v") or base in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        return "vert"
    return "top"


def _label_style_r3(inst: Inst, n_lines: int) -> str:
    """Device / glyph label placement of the object writer. One-line labels sit where the round-2 writer puts them;
    multi-line device text grows AWAY from the symbol from the first-line position (beside: downward from y+22,
    above: upward from y-2), which is the box realize reserves (realize._label_box)."""
    if inst.role == "device":
        cls = _sym_class(inst.sym.name)
        if cls == "side":
            side = "labelPosition=left;align=right;" if inst.flipH else "labelPosition=right;align=left;"
        elif cls == "vert":
            side = "labelPosition=right;align=left;"
        elif inst.flipV and inst.sym.name.startswith("sw_"):   # round 7 (flag scladder): text below a mirrored
            return "labelPosition=center;align=center;verticalLabelPosition=bottom;verticalAlign=top;spacing=2;"
        else:
            return "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing=2;"
        if n_lines > 1:
            return side + "verticalLabelPosition=middle;verticalAlign=top;spacing=2;spacingTop=20;"
        return side + "verticalLabelPosition=middle;verticalAlign=middle;spacing=2;"
    if inst.role == "vdd":
        return "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing=-6;"
    if inst.role in ("gnd", "vneg", "body"):
        return "labelPosition=center;align=center;verticalLabelPosition=bottom;verticalAlign=top;spacing=0;"
    if inst.role == "port":
        sp = 8 if inst.sym.name in ("port_up", "port_down") else 2     # round 6: vertical pins (realize._label_box)
        return ("labelPosition=right;align=left;" if inst.flipH else "labelPosition=left;align=right;") + \
               f"verticalLabelPosition=middle;verticalAlign=middle;spacing={sp};"
    return ""


_ALIAS_RE = re.compile(r"^\s*(ground|supply)\s*=\s*(\S+)\s*$", re.I)


def _text_attrs(inst: Inst, lines: list) -> dict:
    a = {}
    if inst.role == "directives":
        for i, ln in enumerate(lines, 1):
            a[f"n2s_card_{i}"] = ln
    elif inst.role == "legend":
        for i, ln in enumerate(lines, 1):
            a[f"n2s_line_{i}"] = ln
    elif inst.role == "alias" and lines:
        m = _ALIAS_RE.match(lines[0])
        if m:
            a["n2s_alias"] = m.group(1).lower()
            a["n2s_net"] = m.group(2)
    return a


def _to_drawio_object(sch: Schematic, page_name: str | None = None) -> str:
    conts = getattr(sch, "containers", None) or {}
    hports = getattr(sch, "hports", None) or {}
    header = {"n2s_role": "header", "n2s_version": N2S_FILE_VERSION, "n2s_writer": "object"}
    header.update({k: v for k, v in (getattr(sch, "header", None) or {}).items() if v is not None})
    header["n2s_role"] = "header"
    cells = [f'<object id="0" label=""{_attrs_xml(header)}><mxCell/></object>', '<mxCell id="1" parent="0"/>']

    # ---- containers (parents before children) and the parent of every member
    order = sorted(conts, key=lambda k: (sch.container_depth(k), list(conts).index(k)))
    origin = {"1": (0.0, 0.0)}
    for cid in order:
        ct = conts[cid]
        origin[cid] = (float(ct.x), float(ct.y))
    member_parent = {}
    for cid in order:                                   # deeper containers override their ancestors
        for m in ct_members(conts[cid]):
            member_parent[m] = cid

    def parent_of_point(p, strict=True):
        best, depth = "1", -1
        for cid in order:
            x0, y0, x1, y1 = conts[cid].box()
            inside = (x0 < p[0] < x1 and y0 < p[1] < y1) if strict else (x0 - TOL <= p[0] <= x1 + TOL and
                                                                        y0 - TOL <= p[1] <= y1 + TOL)
            if inside and sch.container_depth(cid) > depth:
                best, depth = cid, sch.container_depth(cid)
        return best

    for cid in order:
        ct = conts[cid]
        pid = ct.parent if ct.parent in conts else "1"
        ox, oy = origin[pid]
        attrs = {"n2s_role": "container", "n2s_block": ct.block or None, "n2s_block_role": ct.role or None,
                 "n2s_path": "/".join(ct.path) if ct.path else None}
        style = ("swimlane;container=1;collapsible=0;startSize=20;html=1;n2s=container;fillColor=none;rounded=0;"
                 "fontSize=11;fontStyle=0;strokeColor=#7F7F7F;dashed=1;")
        coll = ' collapsed="1"' if ct.collapsed else ""
        cells.append(f'<object id="{_q(cid)}" label="{_q(_html.escape(ct.label or "", quote=False))}"{_attrs_xml(attrs)}>'
                     f'<mxCell style="{style}" vertex="1" parent="{_q(pid)}"{coll}>'
                     f'<mxGeometry x="{_n(ct.x - ox)}" y="{_n(ct.y - oy)}" width="{_n(ct.w)}" height="{_n(ct.h)}" '
                     f'as="geometry"/></mxCell></object>')

    pin_attach = {}
    for inst in sch.insts.values():
        sym = inst.sym
        pid = member_parent.get(inst.id, "1")
        ox, oy = origin[pid]
        gx, gy = _n(inst.x - ox), _n(inst.y - oy)
        if inst.role == "netlabel":
            px, py = inst.pin_xy("t")
            # Use the actual pin for both its exact attachment and text side. Read-back labels may carry the
            # anchor in a custom symbol rather than flip flags; retain fractional non-corner attachments too.
            fx = (px - inst.x) / sym.w if sym.w else (1 if inst.flipH else 0)
            fy = (py - inst.y) / sym.h if sym.h else (0 if inst.flipV else 1)
            align = "right" if fx > 0.5 else "left"
            valign = "top" if fy < 0.5 else "bottom"
            point_x = _n(fx) if fx in (0, 1) else str(fx)
            point_y = _n(fy) if fy in (0, 1) else str(fy)
            style = (f"text;html=0;n2s=netlabel;align={align};verticalAlign={valign};fontSize=11;spacing=0;"
                     f"spacingLeft=3;spacingRight=3;resizable=0;points=[[{point_x},{point_y},0]];")
            attrs = {"n2s_role": "netlabel", "n2s_net": inst.net if inst.net is not None else inst.label}
            attrs.update(inst.attrs or {})
            cells.append(f'<object id="{_q(inst.id)}" label="{_q(inst.label or "")}"{_attrs_xml(attrs)}>'
                         f'<mxCell style="{style}" vertex="1" parent="{_q(pid)}"><mxGeometry x="{gx}" y="{gy}" '
                         f'width="{_n(sym.w)}" height="{_n(sym.h)}" as="geometry"/></mxCell></object>')
            pin_attach[(px, py)] = (inst.id, fx, fy)
            continue
        if inst.role in TEXT_ROLES:
            lines = inst.lines()
            style = (f"text;html=1;n2s={inst.role};align=left;verticalAlign=top;spacingLeft=4;spacingTop=2;"
                     "whiteSpace=nowrap;overflow=visible;fontSize=11;resizable=0;")
            if (inst.attrs or {}).get("n2s_annot") == "net":     # node name (n2s.net_annotations): no pins, no name
                from .net_annotations import COLOR, FONT_PX
                style = (f"text;html=1;n2s=annot;align=left;verticalAlign=top;spacing=0;whiteSpace=nowrap;"
                         f"overflow=visible;fontSize={FONT_PX:g};fontStyle=2;fontColor={COLOR};resizable=0;")
            attrs = {"n2s_role": inst.role}
            attrs.update(_text_attrs(inst, lines))
            attrs.update(inst.attrs or {})
            cells.append(f'<object id="{_q(inst.id)}" label="{_q(_html_lines(lines))}"{_attrs_xml(attrs)}>'
                         f'<mxCell style="{style}" vertex="1" parent="{_q(pid)}"><mxGeometry x="{gx}" y="{gy}" '
                         f'width="{_n(sym.w)}" height="{_n(sym.h)}" as="geometry"/></mxCell></object>')
            continue
        lines = inst.lines()
        name_cell = inst.role in NAME_CELL_ROLES
        style = _sym_style(sym) + ("html=0;strokeWidth=1.6;" if name_cell else BASE) + f"n2s={inst.role};" + \
            _label_style_r3(inst, len(lines))
        # Route obstacles and the emitted multi-line label must use one geometry.
        # The legacy duplicate below placed vertical passives at y+22 while
        # realize reserved a vertically centred label, allowing wires through it.
        from .realize import label_style
        planned_label = label_style(inst)
        if planned_label is not None:
            style = _sym_style(sym) + BASE + f"n2s={inst.role};" + planned_label[0]
        if inst.flipH:
            style += "flipH=1;"
        if inst.flipV:
            style += "flipV=1;"
        style += "fontSize=11;" if inst.role in ("vdd", "gnd", "vneg", "body") else "fontSize=12;"
        off = ""
        if inst.role == "device" and sym.name in ("nmos4", "pmos4", "nmos_sw4", "pmos_sw4"):
            from .realize import LABEL_DY_4T
            off = f'<mxPoint x="0" y="{LABEL_DY_4T}" as="offset"/>'
        if planned_label is not None:
            dx, dy = planned_label[1]
            off = f'<mxPoint x="{_n(dx)}" y="{_n(dy)}" as="offset"/>'
        attrs = {"n2s_role": inst.role}
        if inst.role == "device":
            attrs.update(inst.attrs or {})
            if "n2s_name" not in attrs and inst.dev:
                attrs["n2s_name"] = inst.dev
            label, templ = _device_label(Inst(inst.id, sym, inst.x, inst.y, label=inst.label, attrs=attrs))
            ph = ' placeholders="1"' if templ else ""
        else:
            if name_cell and (inst.net is not None):
                attrs["n2s_net"] = inst.net
            attrs.update(inst.attrs or {})
            label = "\n".join(lines) if name_cell else _html_lines(lines)
            ph = ""
        cells.append(f'<object id="{_q(inst.id)}" label="{_q(label)}"{_attrs_xml(attrs)}{ph}>'
                     f'<mxCell style="{style}" vertex="1" parent="{_q(pid)}"><mxGeometry x="{gx}" y="{gy}" '
                     f'width="{_n(sym.w)}" height="{_n(sym.h)}" as="geometry">{off}</mxGeometry></mxCell></object>')
        for role, (lx, ly) in sym.pins.items():
            px, py = inst.pin_xy(role)
            pin_attach[(px, py)] = (inst.id, lx / sym.w if sym.w else 0.5, ly / sym.h if sym.h else 0.5)
    for did, (x, y, net) in sch.dots.items():
        pid = parent_of_point((x, y))
        ox, oy = origin[pid]
        cells.append(f'<mxCell id="{_q(did)}" value="" style="ellipse;html=1;fillColor=#000000;strokeColor=none;n2s=dot;'
                     f'resizable=0;" vertex="1" parent="{_q(pid)}"><mxGeometry x="{_n(x - 3 - ox)}" y="{_n(y - 3 - oy)}" '
                     f'width="6" height="6" as="geometry"/></mxCell>')
        pin_attach[(x, y)] = (did, 0.5, 0.5)
    for hid, hp in hports.items():
        pid = hp.container if hp.container in conts else "1"
        ox, oy = origin[pid]
        attrs = {"n2s_role": "hport", "n2s_net": hp.net}
        style = ("ellipse;html=0;n2s=hport;fillColor=#FFFFFF;strokeColor=#000000;resizable=0;fontSize=9;"
                 "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing=1;")
        cells.append(f'<object id="{_q(hid)}" label="{_q(hp.net or "")}"{_attrs_xml(attrs)}>'
                     f'<mxCell style="{style}" vertex="1" parent="{_q(pid)}"><mxGeometry x="{_n(hp.x - 3 - ox)}" '
                     f'y="{_n(hp.y - 3 - oy)}" width="6" height="6" as="geometry"/></mxCell></object>')
        pin_attach[(hp.x, hp.y)] = (hid, 0.5, 0.5)
    wire_parent = (getattr(sch, "meta", None) or {}).get("wire_parent") or {}
    for k, w in enumerate(sch.wires):
        a, b = w.pts[0], w.pts[-1]
        pid = wire_parent.get(k) or wire_parent.get(str(k))
        if pid not in conts:
            pid = _wire_container(w.pts, conts, order, sch) if conts else "1"
        ox, oy = origin[pid]
        attrs, style = [], f"endArrow=none;html=1;rounded=0;edgeStyle=none;strokeWidth=1.6;n2s=wire;n2snet={w.net};"
        sa, ta = pin_attach.get(a), pin_attach.get(b)
        if sa:
            attrs.append(f'source="{_q(sa[0])}"')
            style += f"exitX={sa[1]:.6g};exitY={sa[2]:.6g};exitDx=0;exitDy=0;exitPerimeter=0;"
        if ta:
            attrs.append(f'target="{_q(ta[0])}"')
            style += f"entryX={ta[1]:.6g};entryY={ta[2]:.6g};entryDx=0;entryDy=0;entryPerimeter=0;"
        mids = "".join(f'<mxPoint x="{_n(x - ox)}" y="{_n(y - oy)}"/>' for x, y in w.pts[1:-1])
        geo = (f'<mxGeometry relative="1" as="geometry"><mxPoint x="{_n(a[0] - ox)}" y="{_n(a[1] - oy)}" '
               f'as="sourcePoint"/><mxPoint x="{_n(b[0] - ox)}" y="{_n(b[1] - oy)}" as="targetPoint"/>' +
               (f'<Array as="points">{mids}</Array>' if mids else "") + "</mxGeometry>")
        cells.append(f'<mxCell id="w{k}" value="" style="{_q(style)}" edge="1" parent="{_q(pid)}" '
                     f'{" ".join(attrs)}>{geo}</mxCell>')
    name = _q(page_name or sch.name)
    return ('<mxfile host="n2s"><diagram name="' + name + '"><mxGraphModel grid="1" gridSize="10" guides="1" '
            'page="0"><root>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")


def ct_members(ct) -> list:
    return list(getattr(ct, "members", None) or [])


def _wire_container(pts, conts, order, sch) -> str:
    """Innermost container whose box holds every point of the polyline (border included), else the root."""
    best, depth = "1", -1
    for cid in order:
        x0, y0, x1, y1 = conts[cid].box()
        if all(x0 - TOL <= x <= x1 + TOL and y0 - TOL <= y <= y1 + TOL for x, y in pts):
            d = sch.container_depth(cid)
            if d > depth:
                best, depth = cid, d
    return best


def provenance(c, source_text: str | None = None) -> dict:
    """Header record of a circuit for `Schematic.header` (written on the diagram root cell; never visible, never
    semantic): n2s_version, n2s_circuit (opaque id), n2s_dialect, n2s_ir ('canon' when the IR carries Canon values, else
    'str'), n2s_source_sha256, n2s_ledger_summary, n2s_name_map. realize / agent attach it (requests to WP-G/WP-J)."""
    h = {"n2s_version": N2S_FILE_VERSION, "n2s_circuit": getattr(c, "name", None)}
    if getattr(c, "dialect", None):
        h["n2s_dialect"] = c.dialect
    typed = False
    for d in getattr(c, "devices", []) or []:
        vals = list((getattr(d, "params", None) or {}).values()) + [getattr(d, "model", None)]
        if any(type(v).__name__ == "Canon" for v in vals):
            typed = True
            break
    h["n2s_ir"] = "canon" if typed else "str"
    if source_text is not None:
        h["n2s_source_sha256"] = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
    elif (getattr(c, "meta", None) or {}).get("source_sha256"):
        h["n2s_source_sha256"] = c.meta["source_sha256"]
    led = getattr(c, "ledger", None)
    if led is not None:
        sts = getattr(led, "statements", None) or []
        h["n2s_ledger_summary"] = f"complete={bool(getattr(led, 'complete', False))};statements={len(sts)}"
    nm = getattr(c, "name_map", None)
    if nm is not None:
        try:
            import json
            h["n2s_name_map"] = json.dumps({"inst": {"/".join(k) if isinstance(k, tuple) else str(k): v
                                                     for k, v in (getattr(nm, "inst", {}) or {}).items()},
                                            "net": dict(getattr(nm, "net", {}) or {})}, sort_keys=True)
        except (TypeError, ValueError):
            pass
    return {k: v for k, v in h.items() if v is not None}


# ===================================================================================================== reader
_STENCIL_RE = re.compile(r"shape=stencil\(([^)]*)\)")
_NAME_RE = re.compile(r'<shape[^>]*name="([^"]+)"')


def _style_dict(style: str):
    d = {}
    for part in (style or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            d[k.strip()] = v.strip()
        elif part.strip():
            d[part.strip()] = "1"
    return d


# built-in draw.io shapes that LLMs commonly use -> our library symbol (pins assumed at our positions after scaling)
BUILTIN_MAP = {
    "mxgraph.electrical.transistors.nmos": "nmos3",
    "mxgraph.electrical.transistors.pmos": "pmos3",
    "mxgraph.electrical.resistors.resistor_1": "res_h",
    "mxgraph.electrical.resistors.resistor_2": "res_h",
    "mxgraph.electrical.capacitors.capacitor_1": "cap_h",
    "mxgraph.electrical.inductors.inductor_3": "ind_h",
    "mxgraph.electrical.signal_sources.ac_source": "vsrc",
    "mxgraph.electrical.signal_sources.dc_source_3": "vsrc",
    "mxgraph.electrical.signal_sources.current_source": "isrc",
    "mxgraph.electrical.signal_sources.signal_ground": "gnd",
    "mxgraph.electrical.signal_sources.protective_earth": "gnd",
    "mxgraph.electrical.diodes.diode": "diode_h",
}


def _symbol_from_style(sd: dict, w, h):
    shp = sd.get("shape", "")
    if shp.startswith("stencil("):
        raw = shp[len("stencil("):-1]
        try:
            xml = decode_stencil(raw)
        except Exception:
            return None
        m = _NAME_RE.search(xml)
        name = m.group(1) if m else None
        # build pins from the stencil's own named constraints (authoritative for any producer)
        try:
            root = ET.fromstring(xml)
        except Exception:
            return None
        pins = {}
        for cst in root.iter("constraint"):
            pins[cst.get("name") or f"p{len(pins)}"] = (float(cst.get("x")) * w, float(cst.get("y")) * h)
        lib = LIB.get(name)
        if lib is not None and abs(lib.w - w) < 0.5 and abs(lib.h - h) < 0.5 and set(lib.pins) == set(pins) and \
                all(abs(lib.pins[r][0] - pins[r][0]) < 0.6 and abs(lib.pins[r][1] - pins[r][1]) < 0.6 for r in pins):
            return lib
        from .symbols import prims_from_stencil      # round 5: custom symbols (boxes, glyphs) keep their drawing
        return Symbol(name or "stencil", w, h, pins, prims_from_stencil(xml, w, h))
    if shp in BUILTIN_MAP:
        base = LIB[BUILTIN_MAP[shp]]
        sx, sy = w / base.w, h / base.h
        return Symbol(base.name, w, h, {r: (x * sx, y * sy) for r, (x, y) in base.pins.items()}, [])
    return None


# ----------------------------------------------------------------------------------------------- decoding helpers
def _parse_xml(text: str):
    return ET.fromstring(text)


def _inflate(data: str) -> str:
    """draw.io compressed diagram text -> XML: base64, raw inflate (zlib fallback), URL decoding."""
    raw = base64.b64decode(data.strip())
    try:
        xml = zlib.decompress(raw, -15).decode("utf-8")
    except zlib.error:
        xml = zlib.decompress(raw).decode("utf-8")
    return urllib.parse.unquote(xml)


def decode_diagrams(text: str) -> list:
    """[(page name, mxGraphModel element)] of a draw.io document (mxfile with one or more diagrams, compressed or
    not, or a bare mxGraphModel). Raises ValueError when the text holds no diagram model."""
    root = _parse_xml(text)
    if root.tag == "mxGraphModel":
        return [(None, root)]
    out = []
    for dg in root.iter("diagram"):
        m = dg.find("mxGraphModel")
        if m is None and (dg.text or "").strip():
            try:
                m = _parse_xml(_inflate(dg.text))
            except (ValueError, zlib.error, UnicodeDecodeError) as e:
                raise ValueError(f"diagram {dg.get('name')!r}: cannot decode the compressed model ({e})") from e
            if m.tag != "mxGraphModel":
                m = m.find(".//mxGraphModel")
        if m is not None:
            out.append((dg.get("name"), m))
    if not out:
        m = root.find(".//mxGraphModel")
        if m is not None:
            out.append((None, m))
    if not out:
        raise ValueError("no mxGraphModel in the draw.io text")
    return out


def cell_index(root) -> dict:
    """{id: (holder, mxCell)} for bare mxCells and for <object>/<UserObject>-wrapped cells (draw.io's encoding): the
    holder carries id, label and data, the inner mxCell style, geometry and parent. `root` is the <root> element, an
    mxGraphModel or any element containing them. Document order; a duplicate id keeps its first cell."""
    rt = root if root.tag == "root" else root.find(".//root")
    if rt is None:
        return {}
    out = {}
    for el in rt:
        if el.tag in ("object", "UserObject"):
            inner = el.find("mxCell")
            holder = el
            if inner is None:                      # nested wrappers (an <object> wrapped again): merged, read-only
                chain, cur = [el], el
                while inner is None:
                    nxt = next((x for x in cur if x.tag in ("object", "UserObject")), None)
                    if nxt is None:
                        break
                    chain.append(nxt)
                    cur, inner = nxt, nxt.find("mxCell")
                if inner is None:
                    continue
                holder = _merge_wrappers(chain)
            cid = holder.get("id") if holder.get("id") is not None else inner.get("id")
            if cid is not None and cid not in out:
                out[cid] = (holder, inner)
        elif el.tag == "mxCell" and el.get("id") is not None and el.get("id") not in out:
            out[el.get("id")] = (el, el)
    return out


def _merge_wrappers(chain):
    """One holder for nested wrappers (outermost first): the outermost id, the outermost non-empty label, every other
    attribute with the outer value winning. A detached copy: edits through it do not reach the file."""
    import xml.etree.ElementTree as _E          # element construction only (no parsing)
    attrs = {}
    for el in reversed(chain):
        attrs.update(el.attrib)
    for key in ("label", "value"):
        vals = [el.get(key) for el in chain if el.get(key)]
        if vals:
            attrs[key] = vals[0]
        elif key in attrs and not attrs[key]:
            attrs.pop(key)
    ids = [el.get("id") for el in chain if el.get("id") is not None]
    if ids:
        attrs["id"] = ids[0]
    return _E.Element(chain[0].tag, attrs)


def raw_label(holder, cell) -> str:
    """The label text as stored: wrapper `label` (or `value`), placeholders resolved; bare cells: `value`."""
    if holder is not cell:
        raw = holder.get("label")
        if raw is None:
            raw = holder.get("value")
        raw = raw or ""
        if holder.get("placeholders") == "1":
            raw = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: holder.get(m.group(1), m.group(0)), raw)
        return raw
    return cell.get("value") or ""


def decode_label(text: str, html: bool = True) -> list:
    """Visible lines of a draw.io label as a browser shows them: <br>/<div>/<p>/<li> break lines, tags dropped,
    entities and &nbsp; decoded, whitespace collapsed, empty lines dropped. Plain (html=0) labels split on newlines.
    (Same rules as display.decode_label.)"""
    t = text or ""
    if html:
        t = re.sub(r"(?i)<br\s*/?>|</div\s*>|<div[^>]*>|</p\s*>|<p[^>]*>|</li\s*>", "\n", t)
        t = re.sub(r"<[^>]+>", "", t)
        t = _html.unescape(t)
    t = t.replace("\xa0", " ")
    return [" ".join(ln.split()) for ln in t.split("\n") if ln.strip()]


def label_of(holder, cell) -> str:
    """Visible text of a cell ('\\n'-joined lines), decoded per the cell's `html` style key."""
    sd = _style_dict(cell.get("style") or "")
    return "\n".join(decode_label(raw_label(holder, cell), html=sd.get("html") == "1"))


def set_label(holder, cell, text: str) -> None:
    """What draw.io writes for an in-place label edit (HTML text on the wrapper `label`, else the cell `value`)."""
    if holder is not cell:
        holder.set("label", text)
        holder.attrib.pop("placeholders", None)
    else:
        cell.set("value", text)


def effective_visibility(cell, idx: dict | None = None) -> bool:
    """False iff the cell (id or (holder, mxCell) or element) or one of its ancestors (group, container, layer) has
    visible="0". Without `idx` only the cell itself is checked."""
    if isinstance(cell, str):
        if idx is None or cell not in idx:
            return True
        cid = cell
    elif isinstance(cell, tuple):
        h, c = cell
        if h.get("visible") == "0" or c.get("visible") == "0":
            return False
        if idx is None:
            return True
        cid = h.get("id") if h.get("id") is not None else c.get("id")
    else:
        if cell.get("visible") == "0":
            return False
        if idx is None:
            return True
        cid = cell.get("id")
    seen = set()
    while cid is not None and cid in idx and cid not in seen:
        seen.add(cid)
        h, c = idx[cid]
        if h.get("visible") == "0" or c.get("visible") == "0":
            return False
        cid = c.get("parent")
    return True


def _num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _is_container(sd: dict, holder, cell) -> bool:
    return (sd.get("container") == "1" or "swimlane" in sd or sd.get("shape") == "swimlane"
            or sd.get("n2s") == "container" or (holder is not cell and holder.get("n2s_role") == "container"))


def _n2s_attrs(holder, cell) -> dict:
    if holder is cell:
        return {}
    return {attr_key(k): v for k, v in holder.attrib.items() if k.startswith("n2s_") and k != "n2s_role"}


def _fold(s: str, dialect: str | None) -> str:
    return s if (dialect or "spice") in CASE_SENSITIVE else s.lower()


def _issue(code, **kw):
    from .verdict import make_issue
    return make_issue(code, **kw)


def _seg_dist(p, a, b) -> float:
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + t * dx, ay + t * dy
    return math.hypot(px - qx, py - qy)


def _seg_hits_box(a, b, box) -> bool:
    """Liang-Barsky: does segment a-b meet the closed box?"""
    x0, y0, x1, y1 = box
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def _box_seg_dist(box, a, b) -> float:
    """Exact distance between an axis-aligned box and a segment (0 when they meet): for disjoint convex sets the
    minimum is attained at an endpoint of the segment or a corner of the box."""
    if _seg_hits_box(a, b, box):
        return 0.0
    x0, y0, x1, y1 = box
    best = min(math.hypot(p[0] - min(max(p[0], x0), x1), p[1] - min(max(p[1], y0), y1)) for p in (a, b))
    for c in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        best = min(best, _seg_dist(c, a, b))
    return best


def _r2_val(raw: str) -> str:
    return re.sub(r"<[^>]+>", "", raw or "").strip()


def _role_from_symbol(name: str) -> str:
    if name in ("gnd", "vdd", "vneg", "body"):
        return name
    if name == "port" or name.startswith("port_"):
        return "port"
    return "device"


def read_drawio(text: str, name="read", *, mode: str = "auto", scene: bool | None = None) -> Schematic:
    """Parse a draw.io file into a geometric Schematic (module docstring). mode: 'auto' | 'n2s' | 'foreign' |
    'legacy'."""
    source_xml = text  # pass 3 uses `text` for an annotation; the scene must read the original file
    if mode not in ("auto", "n2s", "foreign", "legacy"):
        raise ValueError(f"unknown reading mode {mode!r}")
    pages = decode_diagrams(text)
    model = pages[0][1]
    idx = cell_index(model)
    sch = Schematic(name=name)
    issues = []

    # ---- provenance and marking mode
    header = {}
    if "0" in idx:
        h0, c0 = idx["0"]
        if h0 is not c0:
            header = {attr_key(k): v for k, v in h0.attrib.items() if k.startswith("n2s_") and k != "n2s_role"}
    has_header = bool(header)
    marked = has_header or any(("n2s=" in (c.get("style") or "")) or (h is not c and h.get("n2s_role"))
                               for h, c in idx.values())
    if mode == "auto":
        mode = "n2s" if marked else "foreign"
    dialect = header.get("n2s_dialect") or "spice"
    sch.header = dict(header)
    meta = sch.meta
    meta.update({"mode": mode, "header": dict(header), "pages": len(pages), "annotations": [], "free_text": [],
                 "unrecognized_cells": [], "collapsed": [], "wire_ids": [], "hidden_cells": [], "issues": issues,
                 "typed_by_rule": 0, "ambiguous_annotations": [], "skipped_edges": []})

    # ---- absolute geometry through the parent chain
    origin_memo = {}

    def geometry(cell):
        g = cell.find("mxGeometry")
        if g is None:
            return None
        return (_num(g.get("x")), _num(g.get("y")), _num(g.get("width")), _num(g.get("height")), g.get("relative"))

    def origin(cid, depth=0):
        """absolute origin of the coordinate system of cell `cid`'s children (layers and the root: (0, 0))."""
        if cid is None or cid not in idx or depth > 64:
            return (0.0, 0.0)
        if cid in origin_memo:
            return origin_memo[cid]
        h, cell = idx[cid]
        o = (0.0, 0.0)
        if cell.get("vertex") == "1":
            g = geometry(cell)
            if g is not None:
                po = origin(cell.get("parent"), depth + 1)
                if g[4] == "1":                       # relative vertex geometry: fractions of the parent's size
                    ph, pc = idx.get(cell.get("parent"), (None, None))
                    pg = geometry(pc) if pc is not None else None
                    pw, phh = (pg[2], pg[3]) if pg else (0.0, 0.0)
                    o = (po[0] + g[0] * pw, po[1] + g[1] * phh)
                else:
                    o = (po[0] + g[0], po[1] + g[1])
        origin_memo[cid] = o
        return o

    def abs_geo(cid):
        h, cell = idx[cid]
        g = geometry(cell)
        if g is None:
            return None
        if g[4] == "1":
            o = origin(cid)
            return (o[0], o[1], g[2], g[3])
        po = origin(cell.get("parent"))
        return (po[0] + g[0], po[1] + g[1], g[2], g[3])

    def container_ancestor(cid):
        seen = set()
        p = idx[cid][1].get("parent") if cid in idx else None
        while p is not None and p in idx and p not in seen:
            seen.add(p)
            if p in sch.containers:
                return p
            p = idx[p][1].get("parent")
        return None

    # ---- pass 1: vertices
    geo_of = {}
    candidates = []                  # untyped text cells: (cid, text lines, raw, box, anchor, sd)
    name_checks = []                 # (cid, role, visible, hidden) for the hidden-vs-visible cross-check
    for cid, (h, cell) in idx.items():
        if cell.get("vertex") != "1":
            continue
        g = abs_geo(cid)
        if g is None:
            continue
        x, y, w, hh = g
        sd = _style_dict(cell.get("style", ""))
        raw = raw_label(h, cell)
        html_on = sd.get("html") == "1"
        lines = decode_label(raw, html=html_on)
        val = _r2_val(raw)
        geo_of[cid] = (x, y, w, hh, sd)
        if not effective_visibility((h, cell), idx):
            meta["hidden_cells"].append(cid)
        role = sd.get("n2s") or (h.get("n2s_role") if h is not cell else None)
        attrs = _n2s_attrs(h, cell)
        if _is_container(sd, h, cell):
            sch.containers[cid] = Container(id=cid, label="\n".join(lines), role=h.get("n2s_block_role", "") or "",
                                            block=h.get("n2s_block", "") or "",
                                            path=tuple(p for p in (h.get("n2s_path") or "").split("/") if p),
                                            x=x, y=y, w=w, h=hh, collapsed=cell.get("collapsed") == "1")
            if cell.get("collapsed") == "1":
                meta["collapsed"].append(cid)
            continue
        if role == "hport":
            net = (attrs.get("n2s_net") if not lines else " ".join(lines)) or ""
            sch.hports[cid] = HPort(id=cid, container="", net=net, x=x + w / 2, y=y + hh / 2)
            if lines and attrs.get("n2s_net") is not None:
                name_checks.append((cid, "hport", " ".join(lines), attrs.get("n2s_net")))
            continue
        if role == "dot" or ("ellipse" in sd and w <= 12 and hh <= 12 and
                             sd.get("fillColor", "").lower() in ("#000000", "#000", "black")):
            sch.dots[cid] = (x + w / 2, y + hh / 2, attrs.get("n2s_net"))
            continue
        is_text_style = "text" in sd or sd.get("shape") == "text"
        if role == "netlabel" or (mode == "legacy" and is_text_style and val):
            pts = sd.get("points")
            fx, fy = 0.0, 1.0
            if pts:
                m = re.findall(r"\[([\d.]+),([\d.]+)", pts)
                if m:
                    fx, fy = float(m[0][0]), float(m[0][1])
            txt = val if (len(lines) <= 1 and "&" not in raw and "<" not in raw) else " ".join(lines)
            flip_h = flip_v = False
            if role == "netlabel" and (has_header or h is not cell) and fx in (0, 1) and fy in (0, 1):
                # The object writer and SVG renderer use canonical bottom-left pins plus reflections.
                # Storing the corner only in a custom pin loses both the attachment and text side on rewrite.
                sym = Symbol("netlabel", w, hh, {"t": (0, hh)}, [])
                flip_h, flip_v = fx == 1, fy == 0
            else:
                sym = Symbol("netlabel", w, hh, {"t": (fx * w, fy * hh)}, [])
            sch.add(Inst(id=cid, sym=sym, x=x, y=y, flipH=flip_h, flipV=flip_v,
                         role="netlabel", net=txt, label=txt, attrs=attrs))
            if attrs.get("n2s_net") is not None:
                name_checks.append((cid, "netlabel", txt, attrs.get("n2s_net")))
            continue
        if role in TEXT_ROLES:
            sym = Symbol(f"text_{role}", w, hh, {}, [])
            sch.add(Inst(id=cid, sym=sym, x=x, y=y, role=role, label="\n".join(lines), attrs=attrs))
            if role == "annot":
                meta["annotations"].append("\n".join(lines))
                candidates.append((cid, lines, raw, (x, y, x + w, y + hh), None, sd, True))
            continue
        sym = None if is_text_style else _symbol_from_style(sd, w, hh)
        if sym is None:
            shape = sd.get("shape", "") or next(iter(sd), "")
            if lines and (is_text_style or not role):
                anchor = None                        # only text cells can be typed as labels by the foreign rule
                if is_text_style:
                    anchor = (x, y + hh)
                    pts = sd.get("points")
                    if pts:
                        m = re.findall(r"\[([\d.]+),([\d.]+)", pts)
                        if m:
                            anchor = (x + float(m[0][0]) * w, y + float(m[0][1]) * hh)
                candidates.append((cid, lines, raw, (x, y, x + w, y + hh), anchor, sd, False))
            if not is_text_style:
                meta["unrecognized_cells"].append({"id": cid, "shape": shape, "label": "\n".join(lines)})
                if shape.startswith("mxgraph.electrical") or role in ELECTRICAL_ROLES or \
                        (h is not cell and h.get("n2s_kind")):
                    issues.append(_issue("UnrecognizedElectricalCell", cell=cid,
                                         detail=f"shape {shape or '?'} label {' / '.join(lines)!r}"))
            continue
        role = role or _role_from_symbol(sym.name)
        if len(lines) <= 1 and "&" not in raw and "<" not in raw:
            label = val
        else:
            label = "\n".join(lines)
        first = label.split("\n")[0] if label else ""
        inst = Inst(id=cid, sym=sym, x=x, y=y, flipH=sd.get("flipH") == "1", flipV=sd.get("flipV") == "1",
                    label=label, role=role,
                    net=label if role in ("vdd", "gnd", "port", "vneg", "body") else None,
                    dev=first if role == "device" else None, attrs=attrs)
        sch.add(inst)
        if role in ("port",) + RAIL_ROLES and attrs.get("n2s_net") is not None and label:
            name_checks.append((cid, role, label, attrs.get("n2s_net")))
        if role == "device" and attrs.get("n2s_name") is not None:
            tok = first.split(":")[0].strip() if first else ""
            name_checks.append((cid, "device", tok, attrs.get("n2s_name")))
    for cid, ct in sch.containers.items():
        ct.parent = container_ancestor(cid)
    for cid, hp in sch.hports.items():
        hp.container = container_ancestor(cid) or ""
    if sch.containers:
        members = {}
        for iid in sch.insts:
            k = container_ancestor(iid)
            if k is not None:
                members.setdefault(k, []).append(iid)
        for k, ms in members.items():
            sch.containers[k].members = ms

    # ---- pass 2: edges
    for cid, (h, cell) in idx.items():
        if cell.get("edge") != "1":
            continue
        g = cell.find("mxGeometry")
        sd = _style_dict(cell.get("style", ""))
        src, tgt = cell.get("source"), cell.get("target")
        for end in (src, tgt):
            if end is not None and end in sch.containers:
                raise ValueError(f"edge {cid!r} ends on container {end!r}: containers are not symbols (I6 §4.13); "
                                 f"attach the wire to a boundary port (hport) or a pin instead")
        po = origin(cell.get("parent"))
        pts = []
        sp = tp = None
        if g is not None:
            for p in g.findall("mxPoint"):
                if p.get("as") == "sourcePoint":
                    sp = (_num(p.get("x", 0)) + po[0], _num(p.get("y", 0)) + po[1])
                elif p.get("as") == "targetPoint":
                    tp = (_num(p.get("x", 0)) + po[0], _num(p.get("y", 0)) + po[1])
            arr = g.find("Array")
            if arr is not None:
                pts = [(_num(p.get("x", 0)) + po[0], _num(p.get("y", 0)) + po[1]) for p in arr.findall("mxPoint")]
        # attached terminals override free points
        if src in geo_of:
            sp = _terminal_point(geo_of[src], sd, "exit", sch.insts.get(src), sch.dots.get(src),
                                 sch.hports.get(src)) or sp
        if tgt in geo_of:
            tp = _terminal_point(geo_of[tgt], sd, "entry", sch.insts.get(tgt), sch.dots.get(tgt),
                                 sch.hports.get(tgt)) or tp
        if sp is None or tp is None:
            meta["skipped_edges"].append(cid)
            continue
        net = h.get("n2s_net") if h is not cell and h.get("n2s_net") is not None else sd.get("n2snet", "")
        sch.wires.append(Wire(net=net, pts=[sp] + pts + [tp]))
        meta["wire_ids"].append(cid)
        if not effective_visibility((h, cell), idx):
            meta["hidden_cells"].append(cid)

    # ---- pass 3: free text (typing per mode), annotations and their distance to the wires
    segs = [(a, b) for w in sch.wires for a, b in zip(w.pts, w.pts[1:])]
    ends = [w.pts[0] for w in sch.wires] + [w.pts[-1] for w in sch.wires]
    pin_pts = [i.pin_xy(r) for i in sch.insts.values() for r in i.sym.pins]
    vis_names = {_fold(i.label.strip(), dialect) for i in sch.insts.values()
                 if i.role in NAME_CELL_ROLES and (i.label or "").strip()}
    hidden_names = {_fold(w.net, dialect) for w in sch.wires if w.net}
    for cid, lines, raw, box, anchor, sd, typed in candidates:
        text = "\n".join(lines)
        if mode == "foreign" and not typed and anchor is not None and len(lines) == 1 and \
                len(lines[0].split()) == 1 and "=" not in lines[0] and \
                any(abs(anchor[0] - q[0]) <= TOL and abs(anchor[1] - q[1]) <= TOL for q in ends + pin_pts):
            x0, y0, x1, y1 = box
            sym = Symbol("netlabel", x1 - x0, y1 - y0, {"t": (anchor[0] - x0, anchor[1] - y0)}, [])
            sch.add(Inst(id=cid, sym=sym, x=x0, y=y0, role="netlabel", net=lines[0], label=lines[0]))
            meta["typed_by_rule"] += 1
            continue
        dist = min((_box_seg_dist(box, a, b) for a, b in segs), default=None)
        if not typed:
            meta["annotations"].append(text)
            issues.append(_issue("UntypedText", cell=cid, detail=text[:80]))
        meta["free_text"].append({"id": cid, "text": text, "box": box, "dist": dist, "typed": typed})
        node_name = cid in sch.insts and (sch.insts[cid].attrs or {}).get("n2s_annot") == "net"
        if dist is not None and dist <= NEAR_WIRE_PX and not node_name:   # node names: reverify checks the net
            issues.append(_issue("FreeTextNearWire", cell=cid, detail=f"{text[:80]!r} at {dist:.1f} px of a wire"))
            tok = lines[0].strip() if len(lines) == 1 else ""
            if tok and (_fold(tok, dialect) in vis_names or _fold(tok, dialect) in hidden_names):
                meta["ambiguous_annotations"].append({"id": cid, "text": tok})

    # ---- pass 4: hidden data vs visible text; other pages
    for cid, role, visible, hidden in name_checks:
        if _fold(str(visible).strip(), dialect) != _fold(str(hidden).strip(), dialect):
            code = "HiddenVisibleMismatch" if has_header else "HiddenMismatchLegacy"
            key = "n2s_name" if role == "device" else "n2s_net"
            issues.append(_issue(code, cell=cid, ref=str(hidden),
                                 detail=f"{role} shows {visible!r} but {key}={hidden!r}"))
    for pi, (pname, pm) in enumerate(pages[1:], start=2):
        for pid_, (h, cell) in cell_index(pm).items():
            sd = _style_dict(cell.get("style", ""))
            role = sd.get("n2s") or (h.get("n2s_role") if h is not cell else None)
            shp = sd.get("shape", "")
            if role in ELECTRICAL_ROLES or shp.startswith(("stencil(", "mxgraph.electrical")) or \
                    (h is not cell and h.get("n2s_kind")):
                issues.append(_issue("ExtraPageWithElectricalCells", cell=pid_,
                                     detail=f"page {pi} ({pname or ''}) holds electrical cell {pid_!r}"))
    if scene or (scene is None and has_header):
        try:
            from .display import scene_from_drawio
            meta["scene"] = scene_from_drawio(source_xml)
        except Exception as e:                       # visibility checks then report the scene as unavailable
            meta["scene_error"] = f"{type(e).__name__}: {e}"
    return sch


def _terminal_point(geo, sd, prefix, inst, dot, hport=None):
    x, y, w, h, vs = geo
    if dot is not None:
        return (dot[0], dot[1])
    if hport is not None:
        return (hport.x, hport.y)
    ex, ey = sd.get(prefix + "X"), sd.get(prefix + "Y")
    if ex is None or ey is None:
        if inst is not None and inst.role == "netlabel":
            return inst.pin_xy("t")
        return None
    fx, fy = float(ex), float(ey)
    if vs.get("flipH") == "1":
        fx = 1 - fx
    if vs.get("flipV") == "1":
        fy = 1 - fy
    return (x + fx * w, y + fy * h)


__all__ = ["BASE", "BUILTIN_MAP", "N2S_FILE_VERSION", "NAME_CELL_ROLES", "ELECTRICAL_ROLES", "to_drawio", "read_drawio",
           "provenance", "decode_diagrams", "cell_index", "raw_label", "decode_label", "label_of", "set_label",
           "effective_visibility", "attr_name", "attr_key", "quotient_check", "view_check"]
