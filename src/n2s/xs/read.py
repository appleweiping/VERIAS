"""Reader for xschem .sch / .sym files (round 6): the geometry of the SAVED drawing, for checks and rendering.

Only geometry and properties are read here; connectivity is always taken from xschem's own netlister
(n2s.xs.editor.Editor.netlist). Coordinates are xschem units (= engine px; y grows downward).
Instance transform (xschem): symbol point (x, y) -> flip (x -> -x) -> rotate rot*90: rot1 (-y, x), rot2 (-x, -y),
rot3 (y, -x) -> + instance origin.

Text convention used by the house symbols and the renderer: a text's (x, y) is the TOP-LEFT of its box (flip=1:
top-RIGHT, the text extends to the left; hcenter=true: top-centre); an instance flip mirrors the anchor and toggles the
alignment. Font size in units = 48 * xscale; character width ~0.58 em; line pitch 1.2 em.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

FONT_UNITS = 48.0
CHAR_W = 0.58
LINE_PITCH = 1.2


# ------------------------------------------------------------------------------------------------ tokenizer
def _read_brace(s: str, i: int):
    """s[i] == '{': return (content, index after the closing brace); backslash escapes are kept in the content."""
    assert s[i] == "{"
    depth, j, out = 0, i, []
    while j < len(s):
        ch = s[j]
        if ch == "\\" and j + 1 < len(s):
            out.append(s[j:j + 2])
            j += 2
            continue
        if ch == "{":
            depth += 1
            if depth > 1:
                out.append(ch)
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return "".join(out), j + 1
            out.append(ch)
        else:
            out.append(ch)
        j += 1
    raise ValueError("unbalanced braces")


def _unescape(v: str) -> str:
    return re.sub(r"\\(.)", r"\1", v)


def parse_props(text: str) -> dict:
    """xschem property string -> dict (values unquoted and unescaped)."""
    out, i, n = {}, 0, len(text)
    while i < n:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            break
        m = re.match(r"([^\s=]+)", text[i:])
        if not m:
            break
        key = m.group(1)
        i += len(key)
        if i < n and text[i] == "=":
            i += 1
            if i < n and text[i] == '"':
                j, buf = i + 1, []
                while j < n:
                    if text[j] == "\\" and j + 1 < n:
                        buf.append(text[j + 1])
                        j += 2
                        continue
                    if text[j] == '"':
                        break
                    buf.append(text[j])
                    j += 1
                out[key] = "".join(buf)
                i = j + 1
            else:
                m2 = re.match(r"(\S*)", text[i:])
                out[key] = _unescape(m2.group(1))
                i += len(m2.group(1))
        else:
            out[key] = ""
    return out


def _records(text: str):
    """Yield (tag, [fields...], props_text_or_None) for every record of a .sch/.sym file."""
    i, n = 0, len(text)
    while i < n:
        while i < n and text[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        tag = text[i]
        i += 1
        fields = []
        while i < n:
            while i < n and text[i] in " \t":
                i += 1
            if i >= n or text[i] in "\r\n":
                break
            if text[i] == "{":
                content, i = _read_brace(text, i)
                fields.append(("brace", content))
                continue
            if text[i] == "[":            # embedded symbol block: skip to the matching ']' line
                k = text.find("\n]", i)
                i = n if k < 0 else k + 2
                continue
            m = re.match(r"\S+", text[i:])
            fields.append(("tok", m.group(0)))
            i += len(m.group(0))
        yield tag, fields


# ------------------------------------------------------------------------------------------------ symbols
@dataclass
class SymDef:
    name: str
    type: str = ""
    props: dict = field(default_factory=dict)
    pins: dict = field(default_factory=dict)        # pin name -> (x, y, dir)
    pin_order: list = field(default_factory=list)
    lines: list = field(default_factory=list)       # (x1, y1, x2, y2, dashed)
    polys: list = field(default_factory=list)       # ([(x, y)], fill)
    arcs: list = field(default_factory=list)        # (cx, cy, r, a0, da, fill)
    texts: list = field(default_factory=list)       # (txt, x, y, rot, flip, xs, ys, props)

    def bbox(self):
        xs, ys = [], []
        for x1, y1, x2, y2, _ in self.lines:
            xs += [x1, x2]
            ys += [y1, y2]
        for pts, _ in self.polys:
            xs += [p[0] for p in pts]
            ys += [p[1] for p in pts]
        for cx, cy, r, *_ in self.arcs:
            xs += [cx - r, cx + r]
            ys += [cy - r, cy + r]
        for x, y, _d in self.pins.values():
            xs.append(x)
            ys.append(y)
        if not xs:
            return (0, 0, 0, 0)
        return (min(xs), min(ys), max(xs), max(ys))


def parse_sym(text: str, name: str = "") -> SymDef:
    sd = SymDef(name=name)
    for tag, f in _records(text):
        toks = [v for k, v in f if k == "tok"]
        braces = [v for k, v in f if k == "brace"]
        pr = parse_props(braces[-1]) if braces else {}
        try:
            if tag == "K":
                sd.props = parse_props(braces[0]) if braces else {}
                sd.type = sd.props.get("type", "")
            elif tag == "L" and len(toks) >= 5:
                x1, y1, x2, y2 = map(float, toks[1:5])
                sd.lines.append((x1, y1, x2, y2, "dash" in pr))
            elif tag == "B" and len(toks) >= 5:
                x1, y1, x2, y2 = map(float, toks[1:5])
                if toks[0] == "5" and "name" in pr:
                    sd.pins[pr["name"]] = ((x1 + x2) / 2, (y1 + y2) / 2, pr.get("dir", "inout"))
                    sd.pin_order.append(pr["name"])
                else:
                    sd.lines += [(x1, y1, x2, y1, False), (x2, y1, x2, y2, False), (x2, y2, x1, y2, False),
                                 (x1, y2, x1, y1, False)]
            elif tag == "P" and len(toks) >= 2:
                k = int(toks[1])
                vals = list(map(float, toks[2:2 + 2 * k]))
                pts = list(zip(vals[0::2], vals[1::2]))
                sd.polys.append((pts, pr.get("fill", "") in ("true", "1")))
            elif tag == "A" and len(toks) >= 6:
                cx, cy, r, a0, da = map(float, toks[1:6])
                sd.arcs.append((cx, cy, r, a0, da, pr.get("fill", "") in ("true", "1")))
            elif tag == "T" and braces and len(toks) >= 6:
                x, y = float(toks[0]), float(toks[1])
                rot, flip = int(float(toks[2])), int(float(toks[3]))
                xs, ys = float(toks[4]), float(toks[5])
                sd.texts.append((braces[0], x, y, rot, flip, xs, ys, pr))
        except (ValueError, IndexError):
            continue
    return sd


def lib_dirs(extra=()) -> list:
    out = [Path(d) for d in extra]
    sd = os.environ.get("XSCHEM_SHAREDIR") or "/usr/share/xschem"
    out += [Path(sd) / "xschem_library" / "devices", Path(sd) / "xschem_library"]
    return out


@lru_cache(maxsize=512)
def _load_sym_cached(path: str, mtime: float) -> SymDef:
    return parse_sym(Path(path).read_text(encoding="utf-8", errors="replace"), Path(path).name)


def load_sym(name: str, dirs) -> SymDef | None:
    for d in dirs:
        p = Path(d) / name
        if p.is_file():
            return _load_sym_cached(str(p), p.stat().st_mtime)
        p = Path(d) / Path(name).name
        if p.is_file():
            return _load_sym_cached(str(p), p.stat().st_mtime)
    return None


# ------------------------------------------------------------------------------------------------ schematic
def xf(p, rot: int, flip: int, ox: float, oy: float):
    x, y = p
    if flip:
        x = -x
    if rot == 1:
        x, y = -y, x
    elif rot == 2:
        x, y = -x, -y
    elif rot == 3:
        x, y = y, -x
    return (ox + x, oy + y)


@dataclass
class SInst:
    sym: str
    x: float
    y: float
    rot: int
    flip: int
    props: dict
    sd: SymDef | None = None

    @property
    def name(self) -> str:
        return self.props.get("name", "")

    @property
    def type(self) -> str:
        return self.sd.type if self.sd else ""

    def t(self, p):
        return xf(p, self.rot, self.flip, self.x, self.y)

    def pins(self) -> dict:
        if not self.sd:
            return {}
        return {k: self.t((v[0], v[1])) for k, v in self.sd.pins.items()}

    def bbox(self):
        if not self.sd:
            return (self.x, self.y, self.x, self.y)
        x0, y0, x1, y1 = self.sd.bbox()
        pts = [self.t(p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))

    def body_box(self):
        """Box of the symbol graphics without the pin leads' outer half (for overlap tests)."""
        return self.bbox()


@dataclass
class SWire:
    x1: float
    y1: float
    x2: float
    y2: float
    props: dict = field(default_factory=dict)


@dataclass
class SDoc:
    path: str = ""
    insts: list = field(default_factory=list)
    wires: list = field(default_factory=list)
    texts: list = field(default_factory=list)
    lines: list = field(default_factory=list)
    gprops: dict = field(default_factory=dict)

    def by_name(self) -> dict:
        return {i.name: i for i in self.insts}


@lru_cache(maxsize=1024)
def _sym_from_text(name: str, text: str) -> SymDef:
    return parse_sym(text, name)


def parse_sch(text: str, dirs=(), path: str = "", symbols: dict | None = None) -> SDoc:
    """Parse a .sch text. Symbols come from `symbols` ({file name: .sym text}, e.g. an in-memory house document,
    round 6b) first, then from the directories."""
    doc = SDoc(path=path)
    dirs = lib_dirs(dirs)
    for tag, f in _records(text):
        toks = [v for k, v in f if k == "tok"]
        braces = [v for k, v in f if k == "brace"]
        try:
            if tag == "N" and len(toks) >= 4:
                x1, y1, x2, y2 = map(float, toks[:4])
                doc.wires.append(SWire(x1, y1, x2, y2, parse_props(braces[-1]) if braces else {}))
            elif tag == "C" and braces and len(toks) >= 4:
                sym = braces[0]
                x, y = float(toks[0]), float(toks[1])
                rot, flip = int(float(toks[2])), int(float(toks[3]))
                props = parse_props(braces[1]) if len(braces) > 1 else {}
                sd = _sym_from_text(sym, symbols[sym]) if symbols and sym in symbols else load_sym(sym, dirs)
                doc.insts.append(SInst(sym, x, y, rot, flip, props, sd))
            elif tag == "T" and braces and len(toks) >= 6:
                doc.texts.append((braces[0], float(toks[0]), float(toks[1]), int(float(toks[2])),
                                  int(float(toks[3])), float(toks[4]), float(toks[5]),
                                  parse_props(braces[-1]) if len(braces) > 1 else {}))
            elif tag == "L" and len(toks) >= 5:
                doc.lines.append(tuple(map(float, toks[1:5])))
            elif tag == "G" and braces:
                doc.gprops = parse_props(braces[0])
        except (ValueError, IndexError):
            continue
    return doc


def read_sch(path) -> SDoc:
    p = Path(path)
    return parse_sch(p.read_text(encoding="utf-8", errors="replace"), dirs=(p.parent,), path=str(p))


# ------------------------------------------------------------------------------------------------ text geometry
def subst(txt: str, inst: SInst) -> str:
    def rep(m):
        k = m.group(1)
        if k == "symname":
            return Path(inst.sym).stem
        return inst.props.get(k, (inst.sd.props.get(k, "") if inst.sd else ""))
    return re.sub(r"@([A-Za-z_][A-Za-z0-9_]*)", rep, txt)


def text_items(inst: SInst):
    """Placed texts of an instance: [(lines, x, y, align, size_units, props)] with align in 'L' | 'R' | 'C'."""
    out = []
    if not inst.sd:
        return out
    for txt, x, y, rot, flip, xs, ys, pr in inst.sd.texts:
        s = subst(txt, inst)
        lines = [ln for ln in s.split("\n")]
        if not any(ln.strip() for ln in lines):
            continue
        ax, ay = inst.t((x, y))
        if pr.get("hcenter") in ("true", "1"):
            al = "C"
        else:
            al = "R" if (flip ^ inst.flip) else "L"
        out.append((lines, ax, ay, al, ys * FONT_UNITS, pr))
    return out


def text_box(lines, x, y, al, size):
    w = max((len(ln) for ln in lines), default=0) * CHAR_W * size
    h = len(lines) * LINE_PITCH * size
    if al == "R":
        return (x - w, y, x, y + h)
    if al == "C":
        return (x - w / 2, y, x + w / 2, y + h)
    return (x, y, x + w, y + h)


__all__ = ["parse_sch", "read_sch", "parse_sym", "load_sym", "SDoc", "SInst", "SWire", "SymDef", "parse_props",
           "text_items", "text_box", "subst", "xf", "FONT_UNITS", "CHAR_W", "LINE_PITCH"]
