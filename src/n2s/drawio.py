"""draw.io (diagrams.net) emission and generic reading.

Writer: every symbol is a vertex with an inline stencil; every wire is an edge whose ends are
*attached* to symbol pins (named constraints) or junction-dot vertices, with explicit orthogonal
waypoints, so the file is editable in app.diagrams.net (wires follow moved symbols).

Reader: recovers a geometric schematic (symbols + pin coordinates + wire polylines + labels)
from ANY draw.io file that uses our stencils or the built-in mxgraph.electrical shapes we map,
which lets us score LLM-written draw.io files with the same metrics/extractor.
"""
from __future__ import annotations

import re
from xml.sax.saxutils import escape

try:  # LLM-written files are untrusted input: refuse entity expansion / DTDs
    import defusedxml.ElementTree as ET
except ImportError:  # pragma: no cover
    import xml.etree.ElementTree as ET

from .schematic import Inst, Schematic, Wire
from .symbols import LIB, Symbol, decode_stencil, stencil_style

BASE = "html=1;strokeWidth=1.6;"
_style_cache = {}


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
        return "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing=2;"
    if inst.role == "vdd":
        return "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing=-6;"
    if inst.role == "gnd":
        return "labelPosition=center;align=center;verticalLabelPosition=bottom;verticalAlign=top;spacing=0;"
    if inst.role == "port":
        return ("labelPosition=right;align=left;" if inst.flipH else "labelPosition=left;align=right;") + \
               "verticalLabelPosition=middle;verticalAlign=middle;spacing=2;"
    return ""


def to_drawio(sch: Schematic, page_name: str | None = None) -> str:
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
        if inst.role == "device" and sym.name in ("nmos4", "pmos4"):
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


# ============================================================================= reader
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
        root = ET.fromstring(xml)
        pins = {}
        for cst in root.iter("constraint"):
            pins[cst.get("name") or f"p{len(pins)}"] = (float(cst.get("x")) * w, float(cst.get("y")) * h)
        lib = LIB.get(name)
        if lib is not None and abs(lib.w - w) < 0.5 and abs(lib.h - h) < 0.5 and set(lib.pins) == set(pins) and                 all(abs(lib.pins[r][0] - pins[r][0]) < 0.6 and abs(lib.pins[r][1] - pins[r][1]) < 0.6 for r in pins):
            return lib
        return Symbol(name or "stencil", w, h, pins, [])
    if shp in BUILTIN_MAP:
        base = LIB[BUILTIN_MAP[shp]]
        sx, sy = w / base.w, h / base.h
        return Symbol(base.name, w, h, {r: (x * sx, y * sy) for r, (x, y) in base.pins.items()}, [])
    return None


def read_drawio(text: str, name="read") -> Schematic:
    """Parse a draw.io file into a geometric Schematic (instances with pins, wires as polylines)."""
    root = ET.fromstring(text)
    model = root.find(".//mxGraphModel")
    if model is None:
        raise ValueError("no mxGraphModel (compressed diagrams are not supported)")
    sch = Schematic(name=name)
    cells = {c.get("id"): c for c in model.iter("mxCell")}
    geo_of = {}
    for cid, c in cells.items():
        if c.get("vertex") != "1":
            continue
        g = c.find("mxGeometry")
        if g is None:
            continue
        x, y = float(g.get("x", 0)), float(g.get("y", 0))
        w, h = float(g.get("width", 0)), float(g.get("height", 0))
        sd = _style_dict(c.get("style", ""))
        val = re.sub(r"<[^>]+>", "", c.get("value", "") or "").strip()
        geo_of[cid] = (x, y, w, h, sd)
        if sd.get("n2s") == "dot" or ("ellipse" in sd and w <= 12 and h <= 12 and sd.get("fillColor", "").lower() in ("#000000", "#000", "black")):
            sch.dots[cid] = (x + w / 2, y + h / 2, None)
            continue
        if sd.get("n2s") == "netlabel" or ("text" in sd and val):
            pts = sd.get("points")
            ax, ay = x, y + h
            if pts:
                m = re.findall(r"\[([\d.]+),([\d.]+)", pts)
                if m:
                    ax, ay = x + float(m[0][0]) * w, y + float(m[0][1]) * h
            sym = Symbol("netlabel", w, h, {"t": (ax - x, ay - y)}, [])
            sch.add(Inst(id=cid, sym=sym, x=x, y=y, role="netlabel", net=val, label=val))
            continue
        sym = _symbol_from_style(sd, w, h)
        if sym is None:
            continue
        role = sd.get("n2s") or ("gnd" if sym.name == "gnd" else "vdd" if sym.name == "vdd" else "port" if sym.name == "port" else "device")
        inst = Inst(id=cid, sym=sym, x=x, y=y, flipH=sd.get("flipH") == "1", flipV=sd.get("flipV") == "1",
                    label=val, role=role, net=val if role in ("vdd", "gnd", "port") else None,
                    dev=val if role == "device" else None)
        sch.add(inst)
    for cid, c in cells.items():
        if c.get("edge") != "1":
            continue
        g = c.find("mxGeometry")
        sd = _style_dict(c.get("style", ""))
        pts = []
        sp = tp = None
        if g is not None:
            for p in g.findall("mxPoint"):
                if p.get("as") == "sourcePoint":
                    sp = (float(p.get("x", 0)), float(p.get("y", 0)))
                elif p.get("as") == "targetPoint":
                    tp = (float(p.get("x", 0)), float(p.get("y", 0)))
            arr = g.find("Array")
            if arr is not None:
                pts = [(float(p.get("x", 0)), float(p.get("y", 0))) for p in arr.findall("mxPoint")]
        # attached terminals override free points
        src, tgt = c.get("source"), c.get("target")
        if src in geo_of:
            sp = _terminal_point(geo_of[src], sd, "exit", sch.insts.get(src), sch.dots.get(src)) or sp
        if tgt in geo_of:
            tp = _terminal_point(geo_of[tgt], sd, "entry", sch.insts.get(tgt), sch.dots.get(tgt)) or tp
        if sp is None or tp is None:
            continue
        sch.wires.append(Wire(net=sd.get("n2snet", ""), pts=[sp] + pts + [tp]))
    return sch


def _terminal_point(geo, sd, prefix, inst, dot):
    x, y, w, h, vs = geo
    if dot is not None:
        return (dot[0], dot[1])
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
