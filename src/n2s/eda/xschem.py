"""xschem writer and re-netlister (WP-E; I7 §4.7; ROUND3_PLAN.md §2.3 "EDA bundle"; decision U1: xschem 3.4.4).

Bundle: <cell>.sch, generated .sym files where stock geometry/format does not fit (incl. n2s_ind_dot.sym for oriented
windings), <cell>.n2s.json sidecar (name map, source sha256), xschemrc with XSCHEM_LIBRARY_PATH = stock devices/ +
bundle. Stock symbols per device kind wherever they exist (generated-symbol share reported; amendment 4 of
ROUND3_DECISIONS.md); sky130/sg13g2 devices map to PDK symbols where the PDK provides them. Rotation/flip per instance
are solved by matching the 8 transformed stock pin offsets to our absolute pins. code_shown blocks carry cards and
testbench text; K couplings use the stock k.sym. renetlist runs xschem's own netlister (headless, private
XSCHEM_TMP_DIR and HOME, TOOLCHAIN.md §4.1/§6.5) and parses the result, applying the sidecar name map.
The reference reader for designer drawings is eda/xschem_read.py (WP-I; plan §2.5 #19).

Facts this module relies on (measured with xschem 3.4.4_558 on pw-server, 2026-10-15; tests/round3/test_EDA_xschem.py):
  * instance transform: pin offset (x, y) -> flip (x -> -x) then rotate rot*90 deg: rot1 (-y, x), rot2 (-x, -y),
    rot3 (y, -x); instance origin = symbol origin.
  * connectivity: coincident endpoints, a wire END on another wire's interior (T), and a pin on a wire's interior
    connect; crossing wire interiors do not. A wire's `lab=` attribute does not name its net; labels (lab_pin, gnd,
    vdd, ipin/opin/iopin) do. gnd.sym/vdd.sym are global: xschem adds '.GLOBAL <lab>' (not for lab=0).
  * an instance attribute `format=` overrides the symbol's format; `embed=true` + a '[ ... ]' block embeds a symbol in
    the .sch; `\\{`/`\\}` escape braces inside a property string.
  * stock formats inject template defaults for absent keys (res 'm=1', nmos4 'w=5u l=0.18u m=1', diode 'area=1'):
    where the device does not carry exactly those keys, the instance gets a `format=` override that references one
    attribute per key it has, so the netlister writes the source's parameter set and the attributes stay editable.

Name identity: the sidecar (also embedded, base64 JSON, in the .sch `G {}` property, which only the VHDL netlister
reads) carries the name map, the visible label names, and the source incidence table {device: {role: net}}. Nets
that xschem names itself (no label) are named back through those incidences (naming only, never connectivity:
I7 §4.3); a net whose incidences point to two source nets keeps xschem's name and is reported.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import names as N
from .spice_out import _BARE, _ctrl_of, _model_text, _raw_params, _txt, _value_text, RAW_TEXT_KEYS

STOCK_SYMBOLS = ("res", "capa", "ind", "diode", "vsource", "isource", "vcvs", "vccs", "cccs", "ccvs", "nmos4",
                 "pmos4", "npn", "pnp", "lab_pin", "ipin", "opin", "iopin", "gnd", "vdd", "code_shown", "k")
XSCHEM_HEADER = "v {xschem version=3.4.4 file_version=1.2}"
SIDECAR_KEY = "n2s_sidecar"

# Stock symbol per kind: file, pin offsets per DEVICE role (stock pin in parentheses), the format's head (instance,
# pins, positional fields), the keyed parameters the stock format always writes with their template defaults, and
# whether it has an '@extra' slot. Checked against the installed library by conformance().
STOCK = {
    "nmos": dict(sym="devices/nmos4.sym", pins={"d": (20, -30), "g": (-20, 0), "s": (20, 30), "b": (20, 0)},
                 head="@spiceprefix@name @pinlist @model", always={"w": "5u", "l": "0.18u", "m": "1"}, extra=True,
                 format="@spiceprefix@name @pinlist @model w=@w l=@l @extra m=@m"),
    "pmos": dict(sym="devices/pmos4.sym", pins={"d": (20, 30), "g": (-20, 0), "s": (20, -30), "b": (20, 0)},
                 head="@spiceprefix@name @pinlist @model", always={"w": "5u", "l": "0.18u", "m": "1"}, extra=True,
                 format="@spiceprefix@name @pinlist @model w=@w l=@l @extra m=@m"),
    "npn": dict(sym="devices/npn.sym", pins={"c": (20, -30), "b": (-20, 0), "e": (20, 30)},
                head="@name @pinlist @model", always={"area": "1", "m": "1"}, extra=False,
                format="@name @pinlist  @model area=@area m=@m"),
    "pnp": dict(sym="devices/pnp.sym", pins={"c": (20, 30), "b": (-20, 0), "e": (20, -30)},
                head="@spiceprefix@name @pinlist @model", always={"area": "1", "m": "1"}, extra=False,
                format="@spiceprefix@name @pinlist @model area=@area m=@m"),
    "res": dict(sym="devices/res.sym", pins={"p": (0, -30), "n": (0, 30)}, head="@name @pinlist @value",
                always={"m": "1"}, extra=False, format="@name @pinlist @value m=@m"),
    "cap": dict(sym="devices/capa.sym", pins={"p": (0, -30), "n": (0, 30)}, head="@name @pinlist @value",
                always={"m": "1"}, extra=False, format="@name @pinlist @value m=@m"),
    "ind": dict(sym="devices/ind.sym", pins={"p": (0, -30), "n": (0, 30)}, head="@name @pinlist @value",
                always={"m": "1"}, extra=False, format="@name @pinlist @value m=@m"),
    "diode": dict(sym="devices/diode.sym", pins={"a": (0, -30), "k": (0, 30)}, head="@name @pinlist @model",
                  always={"area": "1"}, extra=False, format="@name @pinlist @model area=@area"),
    "vsrc": dict(sym="devices/vsource.sym", pins={"p": (0, -30), "n": (0, 30)}, head="@name @pinlist @value",
                 always={}, extra=False, format="@name @pinlist @value@savecurrent"),
    "isrc": dict(sym="devices/isource.sym", pins={"p": (0, -30), "n": (0, 30)}, head="@name @pinlist @value",
                 always={}, extra=False, format="@name @pinlist @value"),
    "vcvs": dict(sym="devices/vcvs.sym", pins={"p": (0, -30), "n": (0, 30), "cp": (-40, -20), "cn": (-40, 20)},
                 head="@name @pinlist @value", always={}, extra=False, format="@name @pinlist @value"),
    "vccs": dict(sym="devices/vccs.sym", pins={"p": (0, -30), "n": (0, 30), "cp": (-40, -20), "cn": (-40, 20)},
                 head="@name @pinlist @value", always={}, extra=False, format="@name @pinlist @value"),
    "cccs": dict(sym="devices/cccs.sym", pins={"p": (0, -30), "n": (0, 30)}, head="@name @pinlist @vnam @value",
                 always={}, extra=False, format="@name @pinlist @vnam @value"),
    "ccvs": dict(sym="devices/ccvs.sym", pins={"p": (0, -30), "n": (0, 30)}, head="@name @pinlist @vnam @value",
                 always={}, extra=False, format="@name @pinlist @vnam @value"),
}
# stock pin names in the .sym files (conformance)
STOCK_PIN_NAMES = {"nmos": {"d": "d", "g": "g", "s": "s", "b": "b"}, "pmos": {"d": "d", "g": "g", "s": "s", "b": "b"},
                   "npn": {"c": "C", "b": "B", "e": "E"}, "pnp": {"c": "C", "b": "B", "e": "E"},
                   "res": {"p": "P", "n": "M"}, "cap": {"p": "p", "n": "m"}, "ind": {"p": "p", "n": "m"},
                   "diode": {"a": "p", "k": "m"}, "vsrc": {"p": "p", "n": "m"}, "isrc": {"p": "p", "n": "m"},
                   "vcvs": {"p": "p", "n": "m", "cp": "cp", "cn": "cm"}, "vccs": {"p": "p", "n": "m", "cp": "cp", "cn": "cm"},
                   "cccs": {"p": "p", "n": "m"}, "ccvs": {"p": "p", "n": "m"}}
SYMBOL_TYPE = {"nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp", "res": "resistor", "cap": "capacitor",
               "ind": "inductor", "diode": "diode", "vsrc": "vsource", "isrc": "isource", "vcvs": "vcvs",
               "vccs": "vccs", "cccs": "cccs", "ccvs": "ccvs"}
# xschem attribute names a parameter key must not take over (the device's own fields and xschem's keywords)
RESERVED_ATTRS = frozenset({"name", "format", "template", "type", "value", "model", "spiceprefix", "embed", "lab",
                            "extra", "savecurrent", "vnam", "lvs_format", "spice_ignore", "lvs_ignore", "device",
                            "footprint", "pinnumber", "dir", "sig_type", "net_name", "global", "only_toplevel",
                            "symname", "pinlist", "k", "l1", "l2", "hide"})

# PDK device symbols (amendment 4): model prefix -> (library symbol directory, model attribute transform)
PDK_LIBS = {
    "sky130A": dict(prefix="sky130_fd_pr__", symdir="sky130_fd_pr", head="@spiceprefix@name @pinlist sky130_fd_pr__@model",
                    spiceprefix="X", attr_case={"l": "L", "w": "W"}),
    "ihp-sg13g2": dict(prefix="", symdir="sg13g2_pr", head="@spiceprefix@name @pinlist @model", spiceprefix="X",
                       attr_case={}, lvs_as_format=True),     # round 7 (generality): see _Writer._pdk_device
}
PDK_MOS_PINS = {"d": (20, -30), "g": (-20, 0), "s": (20, 30), "b": (20, 0)}
PDK_PMOS_PINS = {"d": (20, 30), "g": (-20, 0), "s": (20, -30), "b": (20, 0)}
SKY130_MOS = re.compile(r"^sky130_fd_pr__([np]fet_[0-9a-z_]+)$", re.I)
SG13_MOS = re.compile(r"^(sg13_(?:lv|hv)_[np]mos)$", re.I)


# ============================================================================================ geometry
def _xf(p, rot: int, flip: int):
    x, y = p
    if flip:
        x = -x
    if rot == 0:
        return (x, y)
    if rot == 1:
        return (-y, x)
    if rot == 2:
        return (-x, -y)
    return (y, -x)


def solve_transform(sym_pins: dict, abs_pins: dict, tol: float = 0.51) -> tuple | None:
    """(rotation, flip, x0, y0) that maps a symbol's pin offsets (role -> (x, y), relative to its origin) onto our
    absolute pins (role -> (x, y)) over the roles both have, or None when none of the 8 placements fits."""
    roles = [r for r in sym_pins if r in abs_pins]
    if not roles:
        return None
    r0 = roles[0]
    for rot in range(4):
        for flip in (0, 1):
            tx, ty = _xf(sym_pins[r0], rot, flip)
            x0, y0 = abs_pins[r0][0] - tx, abs_pins[r0][1] - ty
            ok = True
            for r in roles:
                qx, qy = _xf(sym_pins[r], rot, flip)
                if abs(x0 + qx - abs_pins[r][0]) > tol or abs(y0 + qy - abs_pins[r][1]) > tol:
                    ok = False
                    break
            if ok:
                return (rot, flip, x0, y0)
    return None


def _n(v) -> str:
    v = float(v)
    r = round(v)
    if abs(v - r) < 1e-6:
        return str(int(r))
    return f"{v:.4f}".rstrip("0").rstrip(".")


# ============================================================================================ property strings
def _q(v) -> str:
    """One attribute value in an xschem property string (quoted when needed, braces/backslashes escaped)."""
    s = str(v)
    s = s.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    if s == "" or re.search(r"[\s\"]", s):
        return '"' + s.replace('"', '\\"') + '"'
    return s


def _props(d: dict) -> str:
    return "{" + " ".join(f"{k}={_q(v)}" for k, v in d.items()) + "}"


def _attr_name(key: str) -> str:
    k = re.sub(r"[^A-Za-z0-9_]", "_", key)
    return f"n2s_p_{k}" if k.lower() in RESERVED_ATTRS or not k or k[0].isdigit() else k


# ============================================================================================ symbols
def _sym_center(sym):
    return (sym.w / 2.0, sym.h / 2.0)


def _gen_symbol_text(stype: str, fmt: str, template_name: str, pins: list, prims=(), size=(40, 60), texts=()) -> str:
    """xschem .sym text. pins: [(name, (x, y))] in netlist order; prims: our Symbol primitives (relative to center)."""
    out = [XSCHEM_HEADER, "G {}", "K {type=" + stype + "\nformat=\"" + fmt + "\"\ntemplate=\"name=" + template_name
           + "\"}", "V {}", "S {}", "E {}"]
    for kind, data in prims:
        if kind in ("line", "fill"):
            pts = list(data)
            if kind == "fill" and len(pts) >= 3:
                pts2 = pts + [pts[0]]
                out.append(f"P 4 {len(pts2)} " + " ".join(f"{_n(x)} {_n(y)}" for x, y in pts2) + " {fill=true}")
            else:
                for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                    out.append(f"L 4 {_n(x1)} {_n(y1)} {_n(x2)} {_n(y2)} {{}}")
        elif kind == "circle":
            cx, cy, r, fill = data
            out.append(f"A 4 {_n(cx)} {_n(cy)} {_n(r)} 0 360 " + ("{fill=true}" if fill else "{}"))
        elif kind == "arcs":
            for (x0, y0), (x1, y1) in data:       # semicircle bump drawn as a 3-segment polyline (cosmetic)
                mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
                r = max(abs(x1 - x0), abs(y1 - y0)) / 2.0
                bx, by = (mx + r, my) if abs(x1 - x0) < abs(y1 - y0) else (mx, my - r)
                out.append(f"L 4 {_n(x0)} {_n(y0)} {_n(bx)} {_n(by)} {{}}")
                out.append(f"L 4 {_n(bx)} {_n(by)} {_n(x1)} {_n(y1)} {{}}")
        elif kind == "text":
            x, y, s, size_ = data
            s = s.replace("\u2212", "-")
            out.append(f"T {{{s}}} {_n(x - 3)} {_n(y - 6)} 0 0 0.15 0.15 {{}}")
    for name, (x, y) in pins:
        out.append(f"B 5 {_n(x - 2.5)} {_n(y - 2.5)} {_n(x + 2.5)} {_n(y + 2.5)} {{name={name} dir=inout}}")
    w, h = size
    for k, t in enumerate(texts or ("@name",)):
        out.append(f"T {{{t}}} {_n(w / 2 + 5)} {_n(-h / 2 + 12 * k)} 0 0 0.2 0.2 {{}}")
    return "\n".join(out) + "\n"


def _shift_prims(prims, dx, dy):
    out = []
    for kind, data in prims:
        if kind in ("line", "fill"):
            out.append((kind, tuple((x + dx, y + dy) for x, y in data)))
        elif kind == "circle":
            cx, cy, r, f = data
            out.append((kind, (cx + dx, cy + dy, r, f)))
        elif kind == "arcs":
            out.append((kind, [((a[0] + dx, a[1] + dy), (b[0] + dx, b[1] + dy)) for a, b in data]))
        elif kind == "text":
            x, y, s, size = data
            out.append((kind, (x + dx, y + dy, s, size)))
    return out


# ============================================================================================ device -> instance
def _kind_of(inst, c_dev):
    if c_dev is not None:
        return c_dev.kind
    from ..extract import SYM_KIND
    n = inst.sym.name
    if n.startswith("sub_"):
        return "subckt"
    return SYM_KIND.get(n)


def _desired_params(dev) -> tuple:
    """(ordered {lowercase key: raw text} of keyed parameters, positional raw tail text)."""
    raw = _raw_params(dev)
    keyed, tail = {}, []
    for k, v in raw.items():
        lk = k.lower()
        if lk in ("inst", "ctrl", "value"):
            continue
        if lk in RAW_TEXT_KEYS:
            if v:
                tail.append(v)
            continue
        keyed[lk] = v
    return keyed, " ".join(tail)


def _pdk_of(c, dev) -> tuple | None:
    """(pdk, symbol file, pin offsets, model attribute) for a sky130/sg13g2 MOS whose model the PDK library draws."""
    model = _model_text(dev)
    if dev.kind not in ("nmos", "pmos") or not model:
        return None
    m = SKY130_MOS.match(model)
    if m:
        short = m.group(1).lower()
        pins = PDK_MOS_PINS if short.startswith("n") else PDK_PMOS_PINS
        return ("sky130A", f"sky130_fd_pr/{short}.sym", pins, short)
    m = SG13_MOS.match(model)
    if m:
        short = m.group(1).lower()
        pins = PDK_MOS_PINS if short.endswith("nmos") else PDK_PMOS_PINS
        return ("ihp-sg13g2", f"sg13g2_pr/{short}.sym", pins, short)
    return None



def _keeps_model(dev, kind: str, model: str) -> bool:
    """A two-pin passive written with its model word: an X-called primitive, or a model that is not a bare kind
    word (spice_out.device_tokens writes the same lines)."""
    if N.dev_letter(dev) == "X" or (getattr(dev, "spiceprefix", "") or "").upper() == "X":
        return True
    return bool(model) and model.lower() not in _BARE.get(kind, ())

class _Writer:
    def __init__(self, sch, c, embed: bool, pdk: str | None):
        self.sch, self.c, self.embed, self.pdk = sch, c, embed, pdk
        from ..extract import _net_alias_keys
        recorded = (getattr(c, "meta", None) or {}).get("net_alias_context")
        aliases = (recorded.get("aliases", {}) if recorded is not None else
                   getattr(getattr(c, "interface", None), "aliases", None) or {})
        dialect = recorded.get("dialect") if recorded is not None else getattr(c, "dialect", None)
        self.net_alias_context = {"aliases": dict(aliases), "dialect": dialect} if aliases else None
        _, self._canonical_net_name = _net_alias_keys(aliases, dialect)
        self.observed_net_aliases = {}
        self.nm = N.build_map(c, "xschem")
        self.lines = []
        self.port_lines = {}          # actual C-line index -> declared interface order
        self.gen = {}                 # generated symbol file -> text
        self.embedded = set()
        self.labels = set()           # emitted label names placed
        self.stats = {"devices": 0, "stock": 0, "pdk": 0, "generated": 0, "format_override": 0, "bulk_labels": 0,
                      "generated_list": [], "pdk_used": None, "missing_devices": [], "unplaced": [], "undrawn": []}
        self.devs = {d.name: d for d in c.devices}
        self.k = 0

    def canonical_net(self, n):
        canonical = self._canonical_net_name(n)
        if canonical != n:
            self.observed_net_aliases[n] = canonical
        return canonical

    def net(self, n):
        canonical = self.canonical_net(n)
        return self.nm.net.get(canonical, N.emit_name(canonical, "xschem"))

    def inst_name(self, dev):
        return self.nm.inst.get(dev.name, N.emit_name(dev, "xschem"))

    def _cname(self, p):
        self.k += 1
        return f"{p}{self.k}"

    def place(self, symfile, rot, flip, x, y, props, symtext=None):
        line = f"C {{{symfile}}} {_n(x)} {_n(y)} {rot} {flip} {_props(props)}"
        if symtext is not None:
            if self.embed:
                props = dict(props)
                props["embed"] = "true"
                line = f"C {{{symfile}}} {_n(x)} {_n(y)} {rot} {flip} {_props(props)}"
                if symfile not in self.embedded:
                    self.embedded.add(symfile)
                    line += "\n[\n" + symtext.rstrip("\n") + "\n]"
            self.gen[symfile] = symtext
        self.lines.append(line)

    def label(self, net_name, x, y, sym="devices/lab_pin.sym", rot=0, flip=0, prefix="l", pin_index=None):
        lab = self.net(net_name)
        self.labels.add(lab)
        props = {"name": self._cname(prefix), "lab": lab}
        if pin_index is not None:
            props["sim_pinnumber"] = str(pin_index + 1)
            self.port_lines[len(self.lines)] = pin_index
        self.place(sym, rot, flip, x, y, props)

    # ---------------------------------------------------------------------------------------------- devices
    def device(self, inst):
        dev = self.devs.get(inst.dev or inst.label or "")
        kind = _kind_of(inst, dev)
        if dev is None:
            self.stats["missing_devices"].append(inst.id)
            return
        self.stats["devices"] += 1
        abs_pins = {}
        for r in inst.sym.pins:
            abs_pins[inst.pin_map.get(r, r)] = inst.pin_xy(r)
        if kind in ("npn", "pnp"):
            roles = set(dev.pins)
            if roles not in ({"c", "b", "e"}, {"c", "b", "e", "s"}):
                raise ValueError(f"{dev.name}: unsupported BJT terminal roles {sorted(roles)}; "
                                 "native export supports C/B/E or C/B/E/S only")
            if set(abs_pins) != roles:
                raise ValueError(f"{dev.name}: actual drawn BJT terminal roles {sorted(abs_pins)} "
                                 f"differ from required roles {sorted(roles)}")
        name = self.inst_name(dev)
        keyed, tail = _desired_params(dev)
        pdk = _pdk_of(self.c, dev) if kind in ("nmos", "pmos") else None
        if pdk is not None and (self.pdk is None or self.pdk == pdk[0]):
            self._pdk_device(inst, dev, kind, abs_pins, name, keyed, pdk)
            return
        spec = STOCK.get(kind)
        oriented = kind == "ind" and bool(getattr(dev, "oriented", False))
        multi = (kind in ("res", "cap", "ind") and any(r in dev.pins for r in ("b", "ct"))) or \
            (kind in ("npn", "pnp") and "s" in dev.pins)   # stock BJT symbols have only C/B/E
        if spec is not None and not oriented and not multi:
            xf = solve_transform(spec["pins"], abs_pins)
            if xf is not None:
                self._stock_device(inst, dev, kind, spec, xf, name, keyed, tail)
                return
        self._generated_device(inst, dev, kind, abs_pins, name, keyed, tail, oriented)

    def _common_attrs(self, dev, kind, name):
        props = {"name": name}
        model = _model_text(dev)
        if kind in ("nmos", "pmos", "npn", "pnp", "diode", "subckt", "blackbox") or getattr(dev, "generic", False):
            props["model"] = model or {"nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp", "diode": "D"}.get(kind, "")
        elif kind in ("res", "cap", "ind") and any(r in dev.pins for r in ("b", "ct")):
            # round 5: an X-called 3/4-pin passive is written as the deck writes it (model word after the pins)
            props["model"] = model or {"res": "resistor", "cap": "capacitor", "ind": "ind"}[kind]
        elif kind in ("res", "cap", "ind") and _keeps_model(dev, kind, model):
            # round 6: so does a two-pin one (ALIGN `xr0 a b resistor l=..`, Spectre `C0 (a b) mimcap lt=..`) and a
            # passive with a model card; without the word the line reads as a call of a subcircuit named by its last
            # node (the rule of spice_out.device_tokens)
            props["model"] = model or {"res": "resistor", "cap": "capacitor", "ind": "ind"}[kind]
        val = _value_text(dev, _raw_params(dev))
        if kind in ("res", "cap", "ind", "vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
            props["value"] = val
        if kind in ("cccs", "ccvs"):
            ctrl = _ctrl_of(dev)
            if ctrl:
                cd = self.devs.get(ctrl)
                props["vnam"] = self.inst_name(cd) if cd is not None else ctrl
        return props

    def _head(self, spec_head, props):
        h = spec_head
        if props.get("model") and "@value" in h and "@model" not in h:
            h = h.replace(" @value", " @value @model")      # round 6: a two-pin passive's model word
        if not props.get("value"):
            h = h.replace(" @value", "")
        if "vnam" not in props:
            h = h.replace(" @vnam", "")
        if "@model" in h and not props.get("model"):
            h = h.replace(" @model", "")
        return h

    def _override(self, head, keyed, tail, props):
        fmt = head
        for k, v in keyed.items():
            an = _attr_name(k)
            props[an] = v
            fmt += f" {k}=@{an}"
        if tail:
            props["n2s_tail"] = tail
            fmt += " @n2s_tail"
        props["format"] = fmt
        self.stats["format_override"] += 1
        return props

    def _stock_device(self, inst, dev, kind, spec, xf, name, keyed, tail):
        rot, flip, x0, y0 = xf
        props = self._common_attrs(dev, kind, name)
        always = spec["always"]
        fits = (not tail and set(always) <= set(keyed) and (spec["extra"] or set(keyed) <= set(always))
                and (kind not in ("res", "cap", "ind") or not props.get("model"))
                and (kind not in ("vsrc", "isrc", "res", "cap", "ind", "vcvs", "vccs") or props.get("value"))
                and (kind not in ("cccs", "ccvs") or "vnam" in props))
        if fits:
            for k in always:
                props[k] = keyed[k]
            extra = [f"{k}={v}" for k, v in keyed.items() if k not in always]
            if spec["extra"] and extra:
                props["extra"] = " ".join(extra)
        else:
            self._override(self._head(spec["head"], props), keyed, tail, props)
        self.stats["stock"] += 1
        self.place(spec["sym"], rot, flip, x0, y0, props)
        if kind in ("nmos", "pmos") and "b" not in {inst.pin_map.get(r, r) for r in inst.sym.pins}:
            self._bulk_label(dev, spec["pins"]["b"], xf)

    def _bulk_label(self, dev, boff, xf):
        rot, flip, x0, y0 = xf
        bx, by = _xf(boff, rot, flip)
        bnet = dev.pins.get("b")
        if bnet is None:
            return
        self.label(bnet, x0 + bx, y0 + by, prefix="lb")
        self.stats["bulk_labels"] += 1
        self._bulk_nets.add(bnet)

    def _pdk_device(self, inst, dev, kind, abs_pins, name, keyed, pdk):
        lib, symfile, pins, short = pdk
        xf = solve_transform(pins, abs_pins)
        if xf is None:
            self._generated_device(inst, dev, kind, abs_pins, name, keyed, "", False)
            return
        rot, flip, x0, y0 = xf
        info = PDK_LIBS[lib]
        pre = info["spiceprefix"]
        props = {"name": name[len(pre):] if name[:len(pre)].upper() == pre.upper() and len(name) > len(pre) else name,
                 "model": short}
        if props["name"] == name:          # name does not start with the PDK's prefix letter: write it as is
            props["spiceprefix"] = ""
        fmt = info["head"]
        for k, v in keyed.items():             # attribute spelled as the PDK symbol's own texts show it (@L, @W)
            an = info["attr_case"].get(k, _attr_name(k))
            props[an] = v
            if lib == "sky130A" and k.lower() == "m":
                # The pinned SKY130 LVS template spells this property @mult,
                # while our explicit simulation format uses the source key m.
                props["mult"] = v
            fmt += f" {k}=@{an}"
        props["format"] = fmt
        if info.get("lvs_as_format") or lib == "sky130A":
            # round 7 (generality): IHP's own lvs_format is 'M@name @pinlist @model w=@w l=@l ng=@ng m=@m', so the LVS
            # netlist named the drawn M1 'MM1' and the name-bound check failed on every IHP drawing (Netgen MATCH);
            # the LVS line is the drawn device's own line (its name, pins, model, keys). SKY130's inherited template
            # both injects defaults and omits terminal parameters. Every explicit key belongs in both native modes.
            props["lvs_format"] = fmt
        self.stats["pdk"] += 1
        self.stats["pdk_used"] = lib
        self.place(symfile, rot, flip, x0, y0, props)
        if "b" not in abs_pins:
            self._bulk_label(dev, pins["b"], xf)

    def _generated_device(self, inst, dev, kind, abs_pins, name, keyed, tail, oriented):
        sym = inst.sym
        cx, cy = _sym_center(sym)
        # symbol pins named by DEVICE role, in netlist order (the IR's pin order)
        order = [r for r in dev.pins if r in abs_pins] if dev is not None else list(abs_pins)
        if kind in ("npn", "pnp") and "s" in dev.pins:
            order = ["c", "b", "e", "s"]
        if kind == "subckt" and all(re.fullmatch(r"p\d+", r) for r in order):
            order = sorted(order, key=lambda r: int(r[1:]))   # round 5: block pins in the cell's port order
        rel = {}
        for sr, (px, py) in sym.pins.items():
            rel[inst.pin_map.get(sr, sr)] = (px - cx, py - cy)
        # round 7 (rungs): a MOS glyph that is no stock shape and leaves its bulk implied (the horizontal 3-terminal
        # switch, sw_nmos3_h) gets a bulk pin in the middle of its channel line, joined to the bulk net by a label as
        # the stock 3-terminal glyphs are (_bulk_label); the generated symbol used to have no bulk pin, so its netlist
        # line lost the bulk (three nodes) while the drawing itself was certified with the implied bulk
        implied_b = kind in ("nmos", "pmos") and dev is not None and "b" in dev.pins and "b" not in rel \
            and "d" in rel and "s" in rel
        if implied_b:
            rel["b"] = ((rel["d"][0] + rel["s"][0]) / 2.0, (rel["d"][1] + rel["s"][1]) / 2.0)
            order = [r for r in dev.pins if r in abs_pins or r == "b"]
        if kind in ("npn", "pnp") and "s" in dev.pins:
            # The real fourth terminal must exist in its own saved symbol. Keep
            # Q/X invocation and model identity in @name/@model, without a PDK
            # symbol/default binding or collision with a generated three-pin BJT.
            stype, symfile, head = SYMBOL_TYPE[kind], f"n2s_{kind}4.sym", "@name @pinlist @model"
        elif oriented:
            stype, symfile, head = "inductor", "n2s_ind_dot.sym", "@name @pinlist @value"
        elif kind in ("subckt", "blackbox") or getattr(dev, "generic", False) or kind not in SYMBOL_TYPE or \
                (kind in ("res", "cap", "ind") and any(r in dev.pins for r in ("b", "ct"))):
            # round 5: a 3/4-pin passive (substrate / centre tap; ALIGN X-called primitive) keeps every pin
            safe = re.sub(r"[^A-Za-z0-9_]", "_", sym.name)
            stype, symfile, head = "primitive", f"n2s_{safe}.sym", "@name @pinlist @model"
        else:
            stype, symfile = SYMBOL_TYPE[kind], f"n2s_{kind}.sym"
            head = {"cccs": "@name @pinlist @vnam @value", "ccvs": "@name @pinlist @vnam @value"}.get(
                kind, "@name @pinlist @model" if kind in ("nmos", "pmos", "npn", "pnp", "diode") else "@name @pinlist @value")
        if implied_b:                             # round 7 (rungs): its own file - the pins differ from n2s_<kind>.sym's
            symfile = "n2s_" + re.sub(r"[^A-Za-z0-9_]", "_", sym.name) + ".sym"
        missing = [r for r in dev.pins if r not in rel]
        prims = _shift_prims(sym.prims, -cx, -cy)
        if oriented:
            p = rel.get("p")
            if p is not None:
                prims = prims + [("circle", (p[0] + 6, p[1] + 8, 2.5, True))]
        texts = ("@name", "@value") if "@value" in head else ("@name", "@model")
        symtext = _gen_symbol_text(stype, head, (N.dev_letter(dev) or "X") + "1", [(r, rel[r]) for r in order],
                                   prims, (sym.w, sym.h), texts)
        if missing:
            self.stats["unplaced"].append(f"{dev.name}: pins {missing} not drawn")
        xf = solve_transform({r: rel[r] for r in order}, abs_pins)
        if xf is None:            # cannot happen for our own symbols (identity placement), kept defensive
            xf = (0, 0, inst.x + cx, inst.y + cy)
        props = self._common_attrs(dev, kind, name)
        self._override(self._head(head, props), keyed, tail, props)
        self.stats["format_override"] -= 1        # generated symbols always carry the instance format
        self.stats["generated"] += 1
        if symfile not in self.stats["generated_list"]:
            self.stats["generated_list"].append(symfile)
        rot, flip, x0, y0 = xf
        self.place(symfile, rot, flip, x0, y0, props, symtext=symtext)
        if implied_b:                             # round 7 (rungs): the implied bulk joined by name (see above)
            self._bulk_label(dev, rel["b"], xf)

    # ---------------------------------------------------------------------------------------------- the rest
    def run(self, cell):
        sch, c = self.sch, self.c
        self._bulk_nets = set()
        named = set()
        port_dir = {}
        port_order = {}
        for p in getattr(getattr(c, "interface", None), "ports", None) or []:
            port_dir[p.name] = p.direction
            port_order[p.name] = p.index
        for i, name in enumerate(getattr(c, "ports", None) or []):
            port_order.setdefault(name, i)
        required_ports = set(port_dir) | set(getattr(c, "ports", None) or [])
        emitted_ports = set()
        globs = set(getattr(c, "globals", None) or set())
        for inst in sch.insts.values():
            if inst.role == "device":
                self.device(inst)
            elif inst.role in ("gnd", "vdd", "vneg"):
                px, py = inst.pin_xy("t")
                # an unnamed rail glyph is the global rail of its kind (the draw.io reader's semantics); an empty
                # string is unnamed too (round 4: it used to be emitted as the label '_', cutting the pin off ground)
                net = inst.net or inst.label or ("0" if inst.role == "gnd" else
                                                 "VDD" if inst.role == "vdd" else None)
                if not net:
                    raise ValueError("actual negative-supply terminal requires an explicit net name")
                net = self.canonical_net(net)
                named.add(net)
                if net in required_ports and net not in emitted_ports:
                    sym = {"in": "devices/ipin.sym", "out": "devices/opin.sym"}.get(port_dir.get(net),
                                                                                  "devices/iopin.sym")
                    self.label(net, px, py, sym, prefix="p", pin_index=port_order[net])
                    emitted_ports.add(net)
                elif inst.role == "gnd" and (net == "0" or net in globs):
                    self.label(net, px, py, "devices/gnd.sym", prefix="lg")
                elif inst.role == "vdd" and net in globs:
                    self.label(net, px, py, "devices/vdd.sym", prefix="lv")
                else:
                    self.label(net, px, py, prefix="lg")
            elif inst.role == "port":
                px, py = inst.pin_xy("t")
                net = self.canonical_net(inst.net or inst.label)
                named.add(net)
                d = port_dir.get(net)
                sym = {"in": "devices/ipin.sym", "out": "devices/opin.sym"}.get(d, "devices/iopin.sym")
                self.label(net, px, py, sym if net not in emitted_ports else "devices/lab_pin.sym",
                           flip=1 if inst.flipH else 0, prefix="p",
                           pin_index=port_order.setdefault(net, len(port_order)) if net not in emitted_ports else None)
                emitted_ports.add(net)
            elif inst.role == "netlabel":
                px, py = inst.pin_xy("t")
                net = self.canonical_net(inst.net or inst.label)
                named.add(net)
                # An ordinary label names a drawn net. Source-required names
                # cannot promote it to a formal port missing from the drawing.
                self.label(net, px, py, prefix="ln")
        for hp in (getattr(sch, "hports", None) or {}).values():
            named.add(self.canonical_net(hp.net))
            self.label(hp.net, hp.x, hp.y, prefix="lh")
        # a bulk label joins its net by name: make sure that net carries its name somewhere else too
        for bnet in sorted(self._bulk_nets - named):
            spot = self._pin_of_net(bnet)
            if spot is not None:
                self.label(bnet, spot[0], spot[1], prefix="la")
        drawn = {(i.dev or i.label or "") for i in sch.insts.values() if i.role == "device"}
        self.stats["undrawn"] = [d.name for d in c.devices if d.kind != "coupling" and d.name not in drawn]
        self._wires()
        self._containers()
        self._cards()
        return self._text(cell)

    def _pin_of_net(self, net):
        for inst in self.sch.insts.values():
            if inst.role != "device":
                continue
            dev = self.devs.get(inst.dev or "")
            if dev is None:
                continue
            for r in inst.sym.pins:
                if dev.pins.get(inst.pin_map.get(r, r)) == net:
                    return inst.pin_xy(r)
        return None

    def _wires(self):
        dots = [(x, y) for (x, y, _n2) in self.sch.dots.values()]
        for w in self.sch.wires:
            for a, b in zip(w.pts, w.pts[1:]):
                if abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9:
                    continue
                cuts = [a, b] + [d for d in dots if _interior(d, a, b)]
                cuts.sort(key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
                for p, q in zip(cuts, cuts[1:]):
                    if abs(p[0] - q[0]) < 1e-9 and abs(p[1] - q[1]) < 1e-9:
                        continue
                    self.lines.append(f"N {_n(p[0])} {_n(p[1])} {_n(q[0])} {_n(q[1])} {{lab={_q(self.net(w.net))}}}"
                                      if w.net else f"N {_n(p[0])} {_n(p[1])} {_n(q[0])} {_n(q[1])} {{}}")

    def _containers(self):
        for ct in (getattr(self.sch, "containers", None) or {}).values():
            x1, y1, x2, y2 = ct.x, ct.y, ct.x + ct.w, ct.y + ct.h
            for (a, b, cc, d) in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
                self.lines.append(f"L 3 {_n(a)} {_n(b)} {_n(cc)} {_n(d)} {{dash=4}}")
            if ct.label:
                self.lines.append(f"T {{{ct.label}}} {_n(x1 + 4)} {_n(y1 + 2)} 0 0 0.25 0.25 {{}}")

    def _cards(self):
        from dataclasses import replace
        from .spice_out import _card_lines, _directive_lines, _subckt_lines
        nm_spice = N.NameMap("xschem", dict(self.nm.inst), dict(self.nm.net))
        # Flattened definitions are already present as electrical symbols. In
        # particular, repeating the selected top here would define that same
        # cell twice in xschem's own netlist. Retain unexpanded definitions used
        # by real X instances and all effective deck-level model/parameter cards.
        definitions = {name: sd for name, sd in (self.c.subckts or {}).items()
                       if not getattr(sd, "drawn", False)}
        card_circuit = replace(self.c, subckts=definitions)
        card = _card_lines(self.c, nm_spice, "spice") + _subckt_lines(card_circuit, nm_spice, "spice")
        tb = _directive_lines(self.c)
        couplings = [d for d in self.c.devices if d.kind == "coupling"]
        x0, y0, x1, y1 = self.sch.bounds() if self.sch.insts else (0, 0, 0, 0)
        y = y1 + 80
        for d in couplings:
            refs = getattr(d, "refs", None) or {}
            ls = [self.inst_name(self.devs[_ref(x)]) if _ref(x) in self.devs else _ref(x) for x in (refs.get("l") or [])]
            kval = _txt(refs.get("k")) or _raw_params(d).get("k") or _value_text(d, _raw_params(d))
            props = {"name": self.inst_name(d), "K": kval}
            for i, ln in enumerate(ls[:2]):
                props[f"L{i + 1}"] = ln
            if len(ls) != 2:
                props["format"] = "@name " + " ".join(ls) + " @K"
                self.stats["format_override"] += 1
            self.stats["devices"] += 1
            self.stats["stock"] += 1
            self.place("devices/k.sym", 0, 0, x0 + 40 + 120 * couplings.index(d), y, props)
        if couplings:
            y += 140
        if card:
            self.place("devices/code_shown.sym", 0, 0, x0, y, {"name": "n2s_cards", "only_toplevel": "false",
                                                              "value": "\n".join(card)})
            y += 30 + 20 * len(card)
        if tb:
            self.place("devices/code_shown.sym", 0, 0, x0, y, {"name": "n2s_testbench", "only_toplevel": "false",
                                                              "value": "\n".join(tb)})

    def sidecar(self, cell):
        c = self.c
        return {"n2s_xschem": 1, "cell": cell, "ir_name": c.name,
                "source_sha256": (getattr(c, "meta", None) or {}).get("source_sha256"),
                "dialect": getattr(c, "dialect", None), "name_map": self.nm.to_dict(),
                "parser_context": {"ground_aliases": False},
                "emission_net_alias_context": self.net_alias_context,
                "observed_net_aliases": dict(self.observed_net_aliases),
                "labels": sorted(self.labels),
                "pins": {d.name: dict(d.pins) for d in c.devices if d.kind != "coupling"},
                "globals": sorted(g for g in (getattr(c, "globals", None) or set()) if g != "0"),
                "ports": [{"name": p.name, "dir": p.direction} for p in
                          (getattr(getattr(c, "interface", None), "ports", None) or [])] or
                         [{"name": p, "dir": None} for p in (getattr(c, "ports", None) or [])],
                "pdk": self.stats.get("pdk_used"),
                "symbols": {k: v for k, v in self.stats.items()}}

    def _text(self, cell):
        side = base64.b64encode(json.dumps(self.sidecar(cell), sort_keys=True).encode()).decode()
        head = [XSCHEM_HEADER, "G {" + SIDECAR_KEY + "=" + side + "}", "K {}", "V {}", "S {}", "E {}"]
        # With no associated .sym, xschem derives the top-cell port order from
        # the schematic C records. sim_pinnumber is also supplied above for
        # Make Symbol, but does not order this standalone schematic's header.
        ordered = iter(self.lines[i] for i in sorted(self.port_lines, key=self.port_lines.get))
        lines = [next(ordered) if i in self.port_lines else line for i, line in enumerate(self.lines)]
        return "\n".join(head + lines) + "\n"


def _ref(x) -> str:
    return "/".join(str(t) for t in x) if isinstance(x, (tuple, list)) else str(x)


def _interior(p, a, b, tol=1e-6) -> bool:
    (px, py), (ax, ay), (bx, by) = p, a, b
    if abs(px - ax) < tol and abs(py - ay) < tol or abs(px - bx) < tol and abs(py - by) < tol:
        return False
    if abs(ax - bx) < tol:
        return abs(px - ax) < tol and min(ay, by) < py < max(ay, by)
    if abs(ay - by) < tol:
        return abs(py - ay) < tol and min(ax, bx) < px < max(ax, bx)
    return False


def _cell_name(c, sch) -> str:
    n = re.sub(r"[^A-Za-z0-9_]", "_", str(getattr(c, "name", None) or getattr(sch, "name", None) or "cell"))
    return n or "cell"


def write_sch(sch, c, embed: bool = True, pdk: str | None = None) -> str:
    """xschem .sch text of a realized schematic (generated symbols embedded, sidecar in the G property)."""
    w = _Writer(sch, c, embed, pdk)
    return w.run(_cell_name(c, sch))


def sch_stats(sch, c, pdk: str | None = None) -> dict:
    """Symbol statistics of the xschem rendering of a drawing: devices, stock, pdk, generated, format_override,
    generated_list, bulk_labels (amendment 4: the generated-symbol share is reported)."""
    w = _Writer(sch, c, True, pdk)
    w.run(_cell_name(c, sch))
    s = dict(w.stats)
    s["generated_share"] = (s["generated"] / s["devices"]) if s["devices"] else 0.0
    return s


def _rc_text(pdk: str | None) -> str:
    lines = []
    if pdk:
        lines.append(f"source $env(PDK_ROOT)/{pdk}/libs.tech/xschem/xschemrc")
    else:
        lines.append("set XSCHEM_LIBRARY_PATH {}")
    lines.append("append XSCHEM_LIBRARY_PATH :$env(XSCHEM_SHAREDIR)/xschem_library")
    lines.append("append XSCHEM_LIBRARY_PATH :[file dirname [file normalize [info script]]]")
    lines.append("set bespice_listen_port {}")
    return "\n".join(lines) + "\n"


def write_bundle(sch, c, out_dir, pdk: str | None = None):
    """Write the bundle (.sch, generated .sym, .n2s.json sidecar, xschemrc) into out_dir; returns the .sch path."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    w = _Writer(sch, c, False, pdk)
    cell = _cell_name(c, sch)
    text = w.run(cell)
    for fn, t in w.gen.items():
        (out / fn).write_text(t, encoding="utf-8", newline="\n")
    (out / f"{cell}.sch").write_text(text, encoding="utf-8", newline="\n")
    (out / f"{cell}.n2s.json").write_text(json.dumps(w.sidecar(cell), indent=1, sort_keys=True), encoding="utf-8")
    (out / "xschemrc").write_text(_rc_text(w.stats.get("pdk_used") or pdk), encoding="utf-8", newline="\n")
    return out / f"{cell}.sch"


# ============================================================================================ re-netlisting
def read_sidecar(sch_text: str) -> dict | None:
    m = re.search(r"^G \{[^\n]*?" + SIDECAR_KEY + r"=([A-Za-z0-9+/=]+)", sch_text or "", re.M)
    if not m:
        return None
    try:
        return json.loads(base64.b64decode(m.group(1)).decode())
    except (ValueError, json.JSONDecodeError):
        return None


def find_xschem(exe: str | None = None) -> str | None:
    return exe or os.environ.get("N2S_XSCHEM") or shutil.which("xschem")


def _sharedir(exe: str) -> str | None:
    if os.environ.get("XSCHEM_SHAREDIR"):
        return os.environ["XSCHEM_SHAREDIR"]
    p = Path(exe).resolve()
    cand = p.parent.parent / "share" / "xschem"
    return str(cand) if cand.is_dir() else None


SERVER_TOOLS = "/media/lenovo/data2/netlist2schematic/tools"


def find_wrapper(name: str = "xschem_netlist.sh") -> str | None:
    """The toolchain wrapper (TOOLCHAIN.md §0) when installed: $N2S_EDA_TOOLS/<name>, else the server path."""
    for d in (os.environ.get("N2S_EDA_TOOLS"), SERVER_TOOLS):
        if d and (Path(d) / name).is_file():
            return str(Path(d) / name)
    return None


def run_xschem(sch_path, exe: str | None = None, lvs: bool = False, timeout: float = 120,
               use_wrapper: bool | None = None) -> str:
    """Netlist one .sch with xschem's own netlister and return the netlist text. Uses the toolchain wrapper
    tools/xschem_netlist.sh when it is installed (private HOME and XSCHEM_TMP_DIR, bespice off, exit 3 on unresolved
    symbols), else the same invocation directly. The bundle's xschemrc (next to the .sch) is used when present."""
    exe = find_xschem(exe)
    if not exe:
        raise FileNotFoundError("xschem not found (set N2S_XSCHEM or put xschem on PATH)")
    sch_path = Path(sch_path).resolve()
    rc = sch_path.parent / "xschemrc"
    wrapper = find_wrapper() if use_wrapper in (None, True) else None
    if use_wrapper and wrapper is None:
        raise FileNotFoundError("tools/xschem_netlist.sh not found")
    td = Path(tempfile.mkdtemp(prefix="n2s_xs_"))
    try:
        env = dict(os.environ)
        env.pop("DISPLAY", None)
        env["HOME"] = str(td)
        env["N2S_XSCHEM"] = exe
        sd = _sharedir(exe)
        if sd:
            env["XSCHEM_SHAREDIR"] = sd
        side = None
        try:
            side = read_sidecar(sch_path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            pass
        if side and side.get("pdk"):
            env["PDK"] = side["pdk"]
            env.setdefault("PDK_ROOT", "/media/lenovo/data2/netlist2schematic/pdk")
        out_name = sch_path.stem + ".spice"
        outp = td / out_name
        if wrapper is not None:
            cmd = ["bash", wrapper] + (["--lvs"] if lvs else []) + \
                  (["--rcfile", str(rc)] if rc.exists() else ["--norc"]) + [str(sch_path), str(outp)]
        else:
            tcl = "set bespice_listen_port {}" + ("; set lvs_netlist 1" if lvs else "")
            cmd = [exe, "-n", "-s", "-q", "-x", "-r", "--preinit", f"set XSCHEM_TMP_DIR {td}"]
            cmd += ["--rcfile", str(rc)] if rc.exists() else ["-i"]
            cmd += ["--tcl", tcl, "-o", str(td), "-N", out_name, str(sch_path)]
        p = subprocess.run(cmd, cwd=str(td), env=env, capture_output=True, text=True, timeout=timeout)
        if p.returncode == 3 or (outp.exists() and "IS MISSING !!!!" in outp.read_text(errors="replace")):
            miss = [ln.strip() for ln in outp.read_text(errors="replace").splitlines() if "IS MISSING" in ln] \
                if outp.exists() else []
            raise RuntimeError(f"xschem: unresolved symbols {miss[:5]} {(p.stdout + p.stderr)[-300:]}")
        if p.returncode != 0 or not outp.exists() or outp.stat().st_size == 0:
            raise RuntimeError(f"xschem netlisting failed (rc={p.returncode}): {(p.stdout + p.stderr)[-600:]}")
        return outp.read_text(encoding="utf-8", errors="replace")
    finally:
        shutil.rmtree(td, ignore_errors=True)


NETGEN_VERDICTS = ("MATCH", "MATCH_PROPERTY_ERRORS", "MISMATCH", "PIN_MISMATCH", "ERROR")


def netgen_l1(sch_text: str, source_deck: str, setup: str | None = None, exe: str | None = None,
              timeout: float = 300) -> dict:
    """netgen agreement L1 (plan §2.4 `netgen_agree_L1`): xschem's LVS-mode netlist of the .sch against the source
    deck, through tools/netgen_lvs.sh. The source deck is wrapped as `.subckt <cell> <ports>` when it is flat.
    Returns {'verdict': one of NETGEN_VERDICTS, 'report': tail}. Reported, never part of the verdict."""
    tool = find_wrapper("netgen_lvs.sh")
    if tool is None:
        raise FileNotFoundError("tools/netgen_lvs.sh not found")
    side = read_sidecar(sch_text) or {}
    cell = side.get("cell") or "cell"
    td = Path(tempfile.mkdtemp(prefix="n2s_lvs_"))
    try:
        (td / f"{cell}.sch").write_text(sch_text, encoding="utf-8", newline="\n")
        (td / "xschemrc").write_text(_rc_text(side.get("pdk")), encoding="utf-8", newline="\n")
        lvs = run_xschem(td / f"{cell}.sch", exe, lvs=True, timeout=timeout)
        a = td / "a.spice"
        a.write_text(lvs, encoding="utf-8")
        m = re.search(r"^\.subckt\s+(\S+)\s*(.*)$", lvs, re.M | re.I)
        ports = m.group(2).split() if m else []
        src = source_deck
        if not re.search(r"^\s*\.subckt\s+" + re.escape(cell) + r"\b", src, re.M | re.I):
            body = [ln for ln in src.splitlines()[1:] if not re.match(r"^\s*\.end\s*$", ln, re.I)]
            src = "\n".join([f"* {cell}", f".subckt {cell} " + " ".join(ports)] + body + [f".ends {cell}", ".end"])
        b = td / "b.spice"
        b.write_text(src, encoding="utf-8")
        env = dict(os.environ)
        env.pop("DISPLAY", None)
        setup = setup or env.get("NETGEN_SETUP") or ""
        p = subprocess.run(["bash", tool, str(a), cell, str(b), cell, setup, str(td / "report")], cwd=str(td),
                           env=env, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or "").strip().splitlines()
        verdict = next((x.strip() for x in reversed(out) if x.strip() in NETGEN_VERDICTS), "ERROR")
        rep = (td / "report.txt").read_text(errors="replace")[-2000:] if (td / "report.txt").exists() else p.stderr[-800:]
        return {"verdict": verdict, "report": rep}
    finally:
        shutil.rmtree(td, ignore_errors=True)

_AUTO_NET = re.compile(r"^#?net\d+$")


def parse_xschem_netlist(text: str, sidecar: dict | None = None, name: str | None = None, *, registry=None,
                        ground_aliases: bool | None = None):
    """Circuit of an xschem SPICE netlist: actual header ports, directions and '.GLOBAL' declarations preserved,
    parse_netlist on the device lines, names restored through the sidecar (instances and labelled nets by the map;
    xschem-named nets through the source incidences). An optional primitive
    registry interprets actual text with the caller's explicit pin-order context;
    it supplies no model cards, values or simulation readiness."""
    from ..netlist import PortDecl
    from .spice_out import read_spice
    side = sidecar or {}
    if ground_aliases is None:
        ground_aliases = side.get("parser_context", {}).get("ground_aliases", True)
    ports, dirs, globs, body = [], {}, [], []
    lvs_cell = None
    for ln in text.splitlines():
        s = ln.strip()
        low = s.lower()
        m = re.match(r"^\*\*\.subckt\s+(\S+)\s*(.*)$", s, re.I)
        if m:
            ports = m.group(2).split()
            continue
        m = re.match(r"^\.subckt\s+(\S+)\s*(.*)$", s, re.I)
        if m and lvs_cell is None and (not side.get("cell") or m.group(1) == side.get("cell")):
            lvs_cell = m.group(1)
            ports = m.group(2).split()
            continue
        if lvs_cell is not None and re.match(r"^\.ends\b", s, re.I):
            lvs_cell = "done"
            continue
        m = re.match(r"^\*\.(ipin|opin|iopin)\s+(\S+)", s, re.I)
        if m:
            dirs[m.group(2)] = {"ipin": "in", "opin": "out", "iopin": "inout"}[m.group(1).lower()]
            continue
        m = re.match(r"^\*\.PININFO\s+(.*)$", s, re.I)
        if m:
            for tok in m.group(1).split():
                if ":" in tok:
                    n, d = tok.rsplit(":", 1)
                    dirs[n] = {"I": "in", "O": "out", "B": "inout"}.get(d.upper(), "inout")
            continue
        if low.startswith(".global"):
            globs += s.split()[1:]
            body.append(ln)
            continue
        if low.startswith("**"):
            continue
        body.append(ln)
    deck = "\n".join(["* xschem netlist"] + body)
    if not deck.rstrip().lower().endswith(".end"):
        deck += "\n.end"
    nm = N.NameMap.from_dict(side.get("name_map") or {"fmt": "xschem"})
    c = read_spice(deck, name or side.get("ir_name") or side.get("cell") or "xschem",
                   dialect="ngspice", title=False, profile="r3", registry=registry,
                   ground_aliases=ground_aliases)
    # instances: emitted xschem spelling -> IR name (the PDK prefix letter is part of the netlisted name)
    N.restore(c, N.NameMap("xschem", nm.inst, {}), "xschem")
    # nets: labelled names by the map; xschem-named nets through the source incidences
    labels = set(side.get("labels") or [])
    net_inv = {N.fold(v, "xschem"): k for k, v in (nm.net or {}).items()}
    pins_tab = side.get("pins") or {}
    rename, report = {}, {"by_label": 0, "by_incidence": 0, "unnamed": [], "conflicts": []}
    # Unused but actually observed formal/global terminals still have names.
    # Apply the bundle's inverse map to these actual tokens, never its saved
    # source port list (which would recreate a deleted native terminal).
    nets = list(dict.fromkeys([*c.nets(), *ports, *globs]))
    for n in nets:
        key = N.fold(n, "xschem")
        if n in labels or (key in net_inv and not _AUTO_NET.match(n)):
            rename[n] = net_inv.get(key, n)
            report["by_label"] += 1
            continue
        votes = set()
        for d in c.devices:
            for role, x in d.pins.items():
                if x == n and d.name in pins_tab and role in pins_tab[d.name]:
                    votes.add(pins_tab[d.name][role])
        if len(votes) == 1:
            rename[n] = votes.pop()
            report["by_incidence"] += 1
        else:
            if len(votes) > 1:
                report["conflicts"].append((n, sorted(votes)))
            else:
                report["unnamed"].append(n)
            rename[n] = n
    taken = {}
    for n, ir in rename.items():
        if ir in taken and taken[ir] != n:          # two xschem nets claim one source name: keep xschem's spelling
            report["conflicts"].append((n, [ir]))
            rename[n] = n if n not in rename.values() else f"_xs_{n}"
        else:
            taken[ir] = n
    for d in c.devices:
        d.pins = {r: rename.get(x, x) for r, x in d.pins.items()}
    c.globals = {rename.get(g, net_inv.get(N.fold(g, "xschem"), g)) for g in c.globals}
    port_names = [rename.get(p, p) for p in ports]
    c.ports = port_names
    iface = getattr(c, "interface", None)
    if iface is not None:
        iface.ports = [PortDecl(name=rename.get(p, p), index=i, direction=dirs.get(p), source="declared")
                       for i, p in enumerate(ports)]
    c.meta = dict(getattr(c, "meta", None) or {})
    c.meta.update({"xschem_netlist": text, "xschem_globals": [rename.get(g, g) for g in globs],
                   "renetlist": report, "net_rename": {k: v for k, v in rename.items() if k != v},
                   "parser_context": {"ground_aliases": ground_aliases},
                   "native_name_map": nm.to_dict(),
                   "source_sha256": side.get("source_sha256")})
    if side.get("ir_name"):
        c.name = side["ir_name"]
    return c


def renetlist(sch_text_or_dir, exe: str | None = None, lvs: bool = False, keep_dir: str | None = None, *, registry=None,
              ground_aliases: bool | None = None):
    """Circuit netlisted by xschem itself from a .sch text, a .sch path or a bundle directory (independent
    netlister). The raw netlist is kept in c.meta['xschem_netlist']. Optional
    registry is forwarded only to the actual-text reader; defaults are unchanged."""
    src = sch_text_or_dir
    p = Path(src) if isinstance(src, (str, os.PathLike)) and len(str(src)) < 4096 and "\n" not in str(src) else None
    if p is not None and p.is_dir():
        schs = sorted(p.glob("*.sch"))
        if len(schs) != 1:
            raise ValueError(f"bundle {p} must hold exactly one .sch, found {[s.name for s in schs]}")
        sch_path = schs[0]
        text = sch_path.read_text(encoding="utf-8")
        side_file = sch_path.with_suffix(".n2s.json")
        side = json.loads(side_file.read_text(encoding="utf-8")) if side_file.exists() else read_sidecar(text)
        netlist = run_xschem(sch_path, exe, lvs)
        return parse_xschem_netlist(netlist, side, registry=registry, ground_aliases=ground_aliases)
    if p is not None and p.suffix == ".sch" and p.exists():
        text = p.read_text(encoding="utf-8")
    else:
        text = str(src)
    side = read_sidecar(text) or {}
    cell = side.get("cell") or "cell"
    td = Path(keep_dir) if keep_dir else Path(tempfile.mkdtemp(prefix="n2s_bundle_"))
    try:
        td.mkdir(parents=True, exist_ok=True)
        (td / f"{cell}.sch").write_text(text, encoding="utf-8", newline="\n")
        (td / "xschemrc").write_text(_rc_text(side.get("pdk")), encoding="utf-8", newline="\n")
        netlist = run_xschem(td / f"{cell}.sch", exe, lvs)
    finally:
        if not keep_dir:
            shutil.rmtree(td, ignore_errors=True)
    return parse_xschem_netlist(netlist, side, registry=registry, ground_aliases=ground_aliases)


# ============================================================================================ conformance
_B5_RE = re.compile(r"^B 5 (\S+) (\S+) (\S+) (\S+) \{([^}]*)\}", re.M)


def _sym_pins(text: str) -> list:
    out = []
    for m in _B5_RE.finditer(text):
        x1, y1, x2, y2 = map(float, m.group(1, 2, 3, 4))
        nm = re.search(r"\bname=(\S+)", m.group(5))
        out.append((nm.group(1) if nm else "?", ((x1 + x2) / 2, (y1 + y2) / 2)))
    return out


def _sym_attr(text: str, key: str) -> str | None:
    m = re.search(r"\b" + key + r"=\"((?:[^\"\\]|\\.)*)\"", text, re.S)
    if m:
        return m.group(1)
    m = re.search(r"\b" + key + r"=(\S+)", text)
    return m.group(1) if m else None


def conformance(exe: str | None = None) -> dict:
    """Per stock symbol: geometry and format conformance of the installed xschem library with STOCK (pin offsets
    per role in netlist order; the format string). A kind whose geometry does not match our symbol is drawn with a
    generated symbol by the writer (solve_transform fails); this reports which ones."""
    from ..symbols import LIB
    exe = find_xschem(exe)
    sd = _sharedir(exe) if exe else os.environ.get("XSCHEM_SHAREDIR")
    lib = Path(sd) / "xschem_library" if sd else None
    our = {"nmos": "nmos4", "pmos": "pmos4", "npn": "npn", "pnp": "pnp", "res": "res_v", "cap": "cap_v", "ind": "ind_v",
           "diode": "diode_v", "vsrc": "vsrc", "isrc": "isrc", "vcvs": "vcvs", "vccs": "vccs", "cccs": "cccs",
           "ccvs": "ccvs"}
    rep = {}
    for kind, spec in STOCK.items():
        r = {"sym": spec["sym"]}
        s = LIB[our[kind]]
        cx, cy = _sym_center(s)
        ours = {role: (x - cx, y - cy) for role, (x, y) in s.pins.items()}
        r["geometry_matches_ours"] = solve_transform(spec["pins"], ours) is not None
        if lib is not None and (lib / spec["sym"]).exists():
            t = (lib / spec["sym"]).read_text(encoding="utf-8", errors="replace")
            pins = _sym_pins(t)
            want = [(STOCK_PIN_NAMES[kind][role], off) for role, off in spec["pins"].items()]
            r["pins"] = pins
            r["pins_ok"] = [(n, tuple(round(v, 3) for v in o)) for n, o in pins] == \
                           [(n, tuple(float(v) for v in o)) for n, o in want]
            r["format"] = _sym_attr(t, "format")
            r["format_ok"] = (r["format"] or "").split() == spec["format"].split()
        else:
            r["pins_ok"] = r["format_ok"] = None
        rep[kind] = r
    return rep


__all__ = ["STOCK_SYMBOLS", "STOCK", "PDK_LIBS", "write_sch", "write_bundle", "sch_stats", "renetlist", "run_xschem", "netgen_l1", "find_wrapper",
           "parse_xschem_netlist", "read_sidecar", "find_xschem", "conformance", "solve_transform"]
