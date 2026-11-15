"""Baseline: the LLM draws the whole schematic directly (coordinates + wires) in a JSON format
over the SAME symbol library; we convert it to the shared IR and score it with the same LVS + metrics.
(Representative of end-to-end LLM drawing, e.g. Schemato-style / zero-shot frontier LLMs.)

Round 6b (fairness fix; this CHANGES the direct baseline after the round-6 runs): the round-6 direct arms
(n2s.engineer.loop 'direct' / 'direct_loop') were offered a fixed list of 21 symbols, so a cell or black-box instance,
a 4-terminal BJT or a switch glyph could not be drawn at all, and `to_schematic` silently skipped a component whose
symbol was unknown. Every one of the 31 direct test failures came from such a missing symbol, not from a model error.
`direct_library(c)` now offers, per circuit, every symbol our engine can use for the circuit's devices (the engine's
own cell / black-box symbol for each X instance), and `to_schematic(obj, name, c=c)` raises DirectDrawingError for a
drawing it cannot build exactly: never a silent drop. The round-2 path (`messages`, `run`) keeps its prompt and its
skipping of unknown symbols (reproduction), but now reports what it skipped (info['dropped']).

Round 6b (review finding 27): the library follows the engine's bulk policy (realize.bulk_policy, gated by the same
switches config.Repr bulk_strap / bjt_sub3 / bulk_default): the planned rails drop node 0 when no drawn pin carries it,
a bulk must sit on a drawn pin's net to be implied, and when the engine declares a bulk default ('nmos bulk = vss':
several rails of the polarity's class drawn, every bulk on one of them) the 3-terminal symbols of that polarity are
offered and `to_schematic` adds the visible declaration cell itself when the drawing relies on it."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..llm import chat, extract_json
from ..netlist import Circuit
from ..schematic import Inst, Schematic, Wire
from ..symbols import LIB

TYPE2SYM = {
    ("nmos", 3): "nmos3", ("nmos", 4): "nmos4", ("pmos", 3): "pmos3", ("pmos", 4): "pmos4",
    "npn": "npn", "pnp": "pnp", "vsrc": "vsrc", "isrc": "isrc", "vcvs": "vcvs", "vccs": "vccs",
    "cccs": "cccs", "ccvs": "ccvs", "gnd": "gnd", "vdd": "vdd", "port": "port",
}


def _library_doc():
    lines = []
    for name in ("nmos3", "nmos4", "pmos3", "pmos4", "npn", "pnp", "res_v", "res_h", "cap_v", "cap_h", "ind_v", "ind_h",
                 "diode_v", "diode_h", "vsrc", "isrc", "vcvs", "vccs", "gnd", "vdd", "port"):
        s = LIB[name]
        pins = ", ".join(f"{r}=({x},{y})" for r, (x, y) in s.pins.items())
        lines.append(f"- {name}: size {s.w}x{s.h}; pins (relative to top-left, unflipped): {pins}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------- round 6b: library
# LIB symbols per device kind, in the order offered (the symbols n2s.realize.choose_symbol draws these kinds with)
KIND_SYMBOLS = {
    "nmos": ("nmos3", "nmos4", "nmos_bs3", "nmos_sw3", "nmos_sw4", "sw_n3_h", "sw_n4_h"),
    "pmos": ("pmos3", "pmos4", "pmos_bs3", "pmos_sw3", "pmos_sw4", "sw_p3_h", "sw_p4_h"),
    "npn": ("npn", "npn4"), "pnp": ("pnp", "pnp4"),
    "res": ("res_v", "res_h"), "cap": ("cap_v", "cap_h"), "ind": ("ind_v", "ind_h"), "diode": ("diode_v", "diode_h"),
    "vsrc": ("vsrc",), "isrc": ("isrc",), "vcvs": ("vcvs",), "vccs": ("vccs",), "cccs": ("cccs",), "ccvs": ("ccvs",),
}
ORIENTED_SYMBOLS = {"res": ("res_v_plus", "res_h_plus"), "cap": ("cap_v_plus", "cap_h_plus"),
                    "ind": ("ind_v_k", "ind_h_k")}           # oriented two-terminals (K member, ic=, ...)
GLYPHS = ("gnd", "vdd", "port")
MOS = ("nmos", "pmos")
SYMBOL_NOTES = {
    "nmos_sw3": "NMOS drawn as a clocked switch, pins as nmos3 (bulk implied)",
    "nmos_sw4": "NMOS drawn as a clocked switch, pins as nmos4",
    "pmos_sw3": "PMOS drawn as a clocked switch, pins as pmos3 (bulk implied)",
    "pmos_sw4": "PMOS drawn as a clocked switch, pins as pmos4",
    "sw_n3_h": "NMOS switch lying horizontally in a signal path, gate (phase) at the bottom, bulk implied",
    "sw_n4_h": "NMOS switch lying horizontally in a signal path, gate (phase) at the bottom, bulk pin b",
    "sw_p3_h": "PMOS switch lying horizontally in a signal path, gate (phase) at the bottom, bulk implied",
    "sw_p4_h": "PMOS switch lying horizontally in a signal path, gate (phase) at the bottom, bulk pin b",
    "nmos_bs3": "NMOS with its body strapped to its source inside the symbol (bulk = the net at pin s)",
    "pmos_bs3": "PMOS with its body strapped to its source inside the symbol (bulk = the net at pin s)",
    "npn4": "4-terminal NPN, substrate pin s", "pnp4": "4-terminal PNP, substrate pin s",
    "npn": "3-terminal NPN (a substrate on node 0, the SPICE default, is implied)",
    "pnp": "3-terminal PNP (a substrate on node 0, the SPICE default, is implied)",
    "res_v_plus": "'+' mark on pin p", "res_h_plus": "'+' mark on pin p", "cap_v_plus": "'+' mark on pin p",
    "cap_h_plus": "'+' mark on pin p", "ind_v_k": "dot on pin p (coupled winding)",
    "ind_h_k": "dot on pin p (coupled winding)",
}


class DirectDrawingError(ValueError):
    """A direct drawing that cannot be built exactly (unknown symbol, a component that is no device of the netlist,
    a symbol that does not draw all of a device's terminals). Lists every problem; the loop records it on the
    version as a failed build (n2s.engineer.loop)."""

    def __init__(self, problems):
        self.problems = list(problems)
        more = len(self.problems) - 8
        super().__init__("; ".join(self.problems[:8]) + (f"; ... and {more} more" if more > 0 else ""))


@dataclass
class DirectLibrary:
    """The symbols offered to the direct model for ONE circuit (round 6b)."""
    symbols: dict = field(default_factory=dict)      # name -> Symbol, in the order offered
    usable: dict = field(default_factory=dict)       # device -> [symbol names that draw it with all its terminals]
    pin_maps: dict = field(default_factory=dict)     # (device, symbol) -> {symbol pin: device terminal} (cells)
    notes: dict = field(default_factory=dict)        # cell / black-box symbol -> what it draws
    rows: list = field(default_factory=list)         # device table of the prompt (netlist order)
    bulk_default: dict = field(default_factory=dict)  # round 6b: {kind: rail} declared bulk defaults (bulk_policy)

    def pin_map(self, dev: str, sname: str) -> dict:
        return dict(self.pin_maps.get((dev, sname)) or {})

    def doc(self) -> str:
        """The library section of the direct prompt: one line per symbol (pins relative to the top-left corner,
        unflipped; the round-6 line format), then the circuit's devices with the symbols that draw them."""
        lines = []
        for name, s in self.symbols.items():
            pins = ", ".join(f"{r}=({x},{y})" for r, (x, y) in s.pins.items())
            note = SYMBOL_NOTES.get(name) or self.notes.get(name, "")
            lines.append(f"- {name}: size {s.w}x{s.h}; pins (relative to top-left, unflipped): {pins}"
                         + (f"; {note}" if note else ""))
        from ..railspec import bulk_default_text
        for k, net in self.bulk_default.items():     # round 6b: only for a circuit whose bulk default is declared
            lines.append(f"Declared bulk default: several {'ground' if k == 'nmos' else 'supply'} rails are drawn and "
                         f"every {k.upper()} bulk is on {net}, so the drawing declares '{bulk_default_text(k, net)}' "
                         f"(a text cell added automatically below your drawing; do not draw it): {k}3 / {k}_sw3 / "
                         f"sw_{k[0]}3_h imply the bulk on {net}.")
        lines.append("Devices of this circuit and the symbols that draw each with ALL its terminals (a component with "
                     "a symbol not listed here, or a device drawn with a symbol not listed for it, is a build error):")
        lines += self.rows
        return "\n".join(lines)


def _rails_of(c) -> dict:
    """{rail net: 'low' | 'high'} of a circuit by the active rail rules (the rails a drawing shows as glyphs)."""
    from ..netlist import is_ground, is_supply
    out = {}
    for n in c.nets():
        if is_ground(n):
            out[n] = "low"
        elif is_supply(n):
            out[n] = "high"
    return out


def _fits(dev, sym, pm, rails=None, iface=None, policy=None) -> bool:
    """The symbol draws every terminal of the device and no pin the device does not have. A 3-terminal MOS symbol
    implies its bulk, which is only correct when the bulk IS the implied rail (binding.three_terminal_ok, I2 §3.6;
    round-6b integrity review: the writer used to fill any bulk in silently as a hidden body property, so a glyph
    that reads 'bulk on ground' passed for a bulk on the source). policy (round 6b, realize.BulkPolicy): the engine's
    rule - the bulk on a drawn pin's net, the declared bulk default, and the strap / BJT-substrate switches; None =
    the round-6b library without the policy (every rule on, no default)."""
    from ..binding import three_terminal_ok
    from ..railspec import default_substrate
    from ..symbols import SOURCE_BULK_SUFFIXES
    drawn = {pm.get(sr, sr) for sr in sym.pins}
    terms = set(dev.pins)
    implied = set()
    if dev.kind in MOS and "b" not in drawn:
        if sym.name.endswith(SOURCE_BULK_SUFFIXES):     # round 6b strap symbol: the bulk is the net at its pin s
            if (policy is not None and not policy.strap) or dev.pins.get("b") != dev.pins.get(pm.get("s", "s")):
                return False
        elif rails is not None:
            on_pin = policy is None or policy.on_pins is None or dev.pins.get("b") in policy.on_pins
            if not (on_pin and three_terminal_ok(dev, rails, (policy.default if policy else {}).get(dev.kind))):
                return False
        implied = {"b"}
    if dev.kind in ("npn", "pnp") and "s" not in drawn and default_substrate(dev, iface) and \
            (policy is None or policy.sub3):
        implied |= {"s"}                                 # round 6b: substrate on node 0 = the SPICE default
    return drawn <= terms and not (terms - drawn - implied)


def direct_library(c, rails: dict | None = None, cfg=None) -> DirectLibrary:
    """Round 6b: the per-circuit symbol table of the direct baseline. Every LIB symbol that draws some device of the
    circuit (MOS 3/4-terminal and switch glyphs, BJT 3/4-terminal, passives v/h and their oriented variants, sources)
    plus the rail and port glyphs; for each cell / black-box / generic instance the symbol OUR engine draws it with
    (n2s.realize.choose_symbol: the registered cell symbol of a preserved subcircuit, the registered black-box symbol,
    or the generic box), under the engine's symbol name. Cell symbols must be registered first (the engine registers
    black boxes, n2s.engineer.design.run_design the child cells) - the same state the engine draws with.
    Round 6b (review finding 27): the MOS / BJT symbols follow the engine's bulk policy under `cfg` (default
    EngineConfig.active(); the engineer loop passes the engine's configuration, loop.baseline_cfg): realize.bulk_policy
    over the rails the engine draws as glyphs (railspec under rail_text 'railspec', else _rails_of; `rails` overrides):
    node 0 dropped when undrawn, the bulk on a drawn pin's net, the declared bulk default, the strap / substrate
    switches."""
    from ..config import EngineConfig
    from ..realize import _Rails, bulk_policy, choose_symbol
    lib = DirectLibrary()
    cfg = EngineConfig.active(cfg)
    if rails is None:
        rails = _Rails(c, cfg).planned(c) if cfg.rail_text == "railspec" else _rails_of(c)
    bp = bulk_policy(c, cfg, rails)
    if bp.planned is not None:                        # implied_bulk rule: the engine's planned rails
        rails = bp.planned
    else:                                             # (bulk rule r2 / bulk4: the rails as given, no policy)
        bp = None
    lib.bulk_default = dict(bp.default) if bp is not None else {}
    devs = [d for d in c.devices if d.pins]          # pin-less records (K couplings) are text, not symbols
    kinds = {d.kind for d in devs}
    cand = {}
    for k in KIND_SYMBOLS:
        if k in kinds:
            names = list(KIND_SYMBOLS[k])
            if k in ORIENTED_SYMBOLS and any(getattr(d, "oriented", False) for d in devs if d.kind == k):
                names += list(ORIENTED_SYMBOLS[k])
            cand[k] = names
    cells = {}
    rows = []                                         # str (one cell instance) | key of a group of primitives
    groups = {}                                       # (kind, terminals, usable) -> [device names]
    for d in devs:
        if d.kind in KIND_SYMBOLS:
            ok = [n for n in cand[d.kind] if _fits(d, LIB[n], {}, rails, c.interface, bp)]
            key = (d.kind, tuple(d.pins), tuple(ok))
            if key not in groups:
                rows.append(key)
            groups.setdefault(key, []).append(d.name)
            lib.usable[d.name] = ok
            continue
        try:
            sym, pm = choose_symbol(d, None, None)
        except Exception as e:  # noqa: BLE001 - no engine symbol: listed as such, the device cannot be drawn
            lib.usable[d.name] = []
            rows.append(f"- {d.name} ({d.kind}; terminals {' '.join(d.pins)}): no symbol ({type(e).__name__})")
            continue
        cells.setdefault(sym.name, sym)
        lib.pin_maps[(d.name, sym.name)] = dict(pm)
        lib.usable[d.name] = [sym.name] if _fits(d, sym, pm, rails, c.interface, bp) else []
        model = str(getattr(d.model, "text", d.model) or "")
        what = (f"black box {model}" if d.kind == "blackbox" else f"instance of cell {model}" if d.kind == "subckt"
                else f"{d.kind} {model}".strip())
        lib.notes.setdefault(sym.name, f"black box {model} (no definition): pin pK = the (K+1)-th terminal of the "
                                       f"X line" if d.kind == "blackbox" else
                             f"cell {model}: pins named by its .subckt ports" if d.kind == "subckt" else what)
        shown = getattr(sym, "pin_labels", None) or {}
        conn = ", ".join(f"{sr}{f' ({shown[sr]})' if shown.get(sr, sr) != sr else ''} = {d.pins[r]}"
                         for sr, r in ((sr, pm.get(sr, sr)) for sr in sym.pins) if r in d.pins)
        if not lib.usable[d.name]:                    # e.g. a cell symbol registered with other pins: said, not hidden
            conn += f" (no symbol draws all its terminals: {sym.name} lacks some)"
        rows.append(f"- {d.name} ({what}; terminals {' '.join(d.pins)}): {sym.name}, pin {conn}")
    for r in rows:
        if isinstance(r, str):
            lib.rows.append(r)
        else:
            k, terms, ok = r
            lib.rows.append(f"- {', '.join(groups[r])} ({k}; terminals {' '.join(terms)}): "
                            f"{', '.join(ok) or 'no symbol'}")
    used = {n for ok in lib.usable.values() for n in ok}
    for k, names in cand.items():
        for n in names:
            if n in used:
                lib.symbols[n] = LIB[n]
    lib.symbols.update(cells)
    for g in GLYPHS:
        lib.symbols[g] = LIB[g]
    return lib


def _misfit(d, sname, lib) -> str:
    sym = lib.symbols.get(sname) or LIB[sname]      # a LIB symbol not offered: no device of the circuit fits it
    drawn = {lib.pin_map(d.name, sname).get(sr, sr) for sr in sym.pins}
    from ..railspec import implicit_pin
    missing = [r for r in d.pins if r not in drawn and not (r == "b" and d.kind in MOS) and not implicit_pin(d, r)]
    ok = lib.usable.get(d.name) or []
    return (f"{d.name} ({d.kind}; terminals {' '.join(d.pins)}) cannot be drawn with {sname}"
            + (f" (no pin for {', '.join(missing)})" if missing else "") + (f": use {' / '.join(ok)}" if ok else ""))


PROMPT = """Draw a clean, textbook-style schematic for the SPICE netlist below.

Symbol library (coordinates in pixels; all pins lie on a 10-px grid). flipH mirrors a symbol horizontally:
a pin at (x,y) moves to (w-x, y). flipV mirrors vertically: (x, h-y).
{lib}
Notes: nmos3/pmos3 imply bulk tied to ground/supply respectively; use nmos4/pmos4 when the bulk goes elsewhere.
'_v' passives are vertical, '_h' horizontal. 'gnd' is a ground symbol (pin t on top), 'vdd' a supply symbol
(pin t at the bottom, label = supply net name), 'port' an I/O terminal (pin t), 'label' a net-name label (anchor point).

Return ONLY JSON:
{{"components": [{{"name": "<device name or unique id>", "symbol": "<library name>", "x": int, "y": int,
                   "flipH": bool, "flipV": bool, "net": "<for gnd/vdd/port/label: the net name>"}}],
  "labels": [{{"net": "<net>", "x": int, "y": int}}],
  "wires": [[[x, y], [x, y], ...]],
  "junctions": [[x, y]]}}
Rules: every device of the netlist appears once with its exact name; wires are axis-aligned polylines whose ends
touch pins, junctions, or other wires; wires that only cross do not connect; equal labels connect.
Supply on top, ground at the bottom, inputs left, outputs right, matched pairs mirror-symmetric.

Netlist:
```
{netlist}
```"""


def messages(c: Circuit):
    return [{"role": "user", "content": PROMPT.format(lib=_library_doc(), netlist=c.to_spice())}]


def to_schematic(obj: dict, name="llm_direct", c=None, lib: DirectLibrary | None = None,
                 strict: bool = True, cfg=None) -> Schematic:
    """The model's JSON drawing -> engine Schematic. Round 6b: with the circuit `c`, symbols resolve in the circuit's
    library (direct_library) and every device component is checked; an unknown symbol, a component that is no device
    of the netlist, or a device drawn with a symbol that lacks one of its terminals (or is not a symbol for its
    kind) raises DirectDrawingError listing every problem - never a silent drop. strict=False is only the round-2
    reproduction path (`run`): such components are skipped as in round 2 and listed in sch.meta['dropped'].
    Round 6b: when a device of a polarity with a declared bulk default (lib.bulk_default) is drawn with a 3-terminal
    symbol that implies its bulk, the visible declaration ('nmos bulk = vss', an alias cell the readers parse) is added
    below the drawing, as the engine places it; the model never writes it. cfg: the engine configuration of the
    library (direct_library)."""
    if c is not None and lib is None:
        lib = direct_library(c, cfg=cfg)
    table = lib.symbols if lib is not None else LIB
    devs = {d.name: d for d in c.devices} if c is not None else {}
    sch = Schematic(name=name)
    problems = []
    for k, comp in enumerate(obj.get("components") or []):
        sname = str(comp.get("symbol", ""))
        nm = str(comp.get("name", f"c{k}"))
        if sname not in table:
            if c is not None and nm in devs and sname in LIB and sname not in GLYPHS:
                problems.append(_misfit(devs[nm], sname, lib))         # a real symbol, but not one for this device
            else:
                problems.append(f"{nm}: unknown symbol {sname!r} (not in the library offered for this circuit)")
            continue
        sym = table[sname]
        role = sname if sname in ("gnd", "vdd", "port") else "device"
        pm = {}
        if role == "device" and c is not None:
            d = devs.get(nm)
            if d is None:
                problems.append(f"{nm}: no device of the netlist has this name (symbol {sname})")
                continue
            if sname not in (lib.usable.get(nm) or []):
                problems.append(_misfit(d, sname, lib))
                continue
            pm = lib.pin_map(nm, sname)                 # cell / black-box symbol: the engine's pin map
        net = comp.get("net")
        inst = Inst(id=f"c{k}", sym=sym, x=int(comp.get("x", 0)), y=int(comp.get("y", 0)),
                    flipH=bool(comp.get("flipH")), flipV=bool(comp.get("flipV")), role=role,
                    label=(net or "") if role in ("vdd", "port") else ("" if role == "gnd" else nm),
                    net=net, dev=nm if role == "device" else None, pin_map=pm)
        if role == "device" and isinstance(comp.get("attrs"), dict):      # round 6b v4 (finish): engine text hints
            inst.attrs = {str(k2): v2 for k2, v2 in comp["attrs"].items() if isinstance(v2, (str, int, float, bool))}
        sch.add(inst)
    if problems and strict:
        raise DirectDrawingError(problems)
    if problems:
        sch.meta["dropped"] = problems
    from ..realize import _netlabel_symbol
    for k, lab in enumerate(obj.get("labels") or []):
        net = str(lab.get("net", ""))
        s = _netlabel_symbol(net)
        x, y = int(lab.get("x", 0)), int(lab.get("y", 0))
        # (x, y) is the label's connection point. Round 6b v4 (finish): a label may be mirrored as the engine draws
        # it (optional; unflipped by default, which places it exactly as before)
        fh, fv = bool(lab.get("flipH")), bool(lab.get("flipV"))
        ox, oy = s.pin("t", 0, 0, fh, fv)
        sch.add(Inst(id=f"l{k}", sym=s, x=int(x - ox), y=int(y - oy), role="netlabel", net=net, label=net,
                     flipH=fh, flipV=fv))
    for w in obj.get("wires") or []:
        wnet = ""
        if isinstance(w, dict):                     # round 6b v4 (finish): {"net": name, "pts": [...]} (net: a hint)
            wnet, w = str(w.get("net") or ""), w.get("pts") or []
        try:
            pts = [(float(p[0]), float(p[1])) for p in w]
        except (TypeError, ValueError, IndexError):
            continue
        if len(pts) >= 2:
            sch.wires.append(Wire(net=wnet, pts=pts))
    for k, j in enumerate(obj.get("junctions") or []):
        try:
            sch.dots[f"j{k}"] = (float(j[0]), float(j[1]), None)
        except (TypeError, ValueError, IndexError):
            pass
    if lib is not None and lib.bulk_default and c is not None:
        _declare_bulk_default(sch, c, lib, cfg)
    return sch


# ---------------------------------------------------------------------------------- round 6b v4: script finishing
# The engine's drawing in the drawing format above, so the model can finish it as an editor script (move / flip any
# symbol, redraw wires, labels and ports); n2s.engineer.loop 'finish' builds every revision with to_schematic and
# verifies it like every other version. Text the engine generates (net-name annotations, the bulk-default legend) is
# not part of the format: house_doc writes the code blocks from the circuit (the 'directives' cell is a placeholder),
# restore_text re-stacks the base drawing's legend / alias cells and finish_annotate re-places the net names.
GENERATED_TEXT_ROLES = ("annot", "legend", "directives", "alias", "header")


def from_schematic(sch: Schematic, c: Circuit, cfg=None, lib: DirectLibrary | None = None) -> dict:
    """Engine Schematic -> drawing JSON (components, labels, wires with their nets, junctions) that to_schematic
    builds back with every terminal where the engine drew it: a device keeps the engine's symbol and the mirroring
    that puts each terminal on the engine's point (the format has no pin map); a rail or port glyph is placed by its
    pin point; a label is given by its connection point. Raises DirectDrawingError when the drawing holds something
    the format cannot express (a symbol outside the circuit's library, an unknown role): finishing is then skipped,
    never approximated."""
    lib = lib or direct_library(c, cfg=cfg)
    comps, labels, problems = [], [], []
    for inst in sch.insts.values():
        r = inst.role
        if r == "device":
            sname = inst.sym.name
            if sname not in lib.symbols or sname not in (lib.usable.get(inst.dev) or []):
                problems.append(f"{inst.dev}: symbol {sname!r} is not in the circuit's drawing library")
                continue
            sym, pm = lib.symbols[sname], lib.pin_map(inst.dev, sname)
            want = {inst.pin_map.get(sr, sr): inst.pin_xy(sr) for sr in inst.sym.pins}
            fl = next(((fh, fv) for fh, fv in ((inst.flipH, inst.flipV), (inst.flipH, not inst.flipV),
                                               (not inst.flipH, inst.flipV), (not inst.flipH, not inst.flipV))
                       if all(sym.pin(sr, inst.x, inst.y, fh, fv) == want.get(pm.get(sr, sr)) for sr in sym.pins)),
                      None)
            if fl is None:
                problems.append(f"{inst.dev}: no mirroring of {sname!r} puts its terminals where the engine drew them")
                continue
            comp = {"name": inst.dev, "symbol": sname, "x": int(inst.x), "y": int(inst.y),
                    "flipH": bool(fl[0]), "flipV": bool(fl[1])}
            hints = {k: v for k, v in (inst.attrs or {}).items() if isinstance(v, (str, int, float, bool))}
            if hints:
                comp["attrs"] = hints
            comps.append(comp)
        elif r in ("gnd", "vdd", "vneg", "body", "port"):
            g = LIB["vdd" if r == "vdd" else "port" if r == "port" else "gnd"]
            (px, py), (tx, ty) = inst.pin_xy("t"), g.pins["t"]
            comps.append({"name": inst.id, "symbol": g.name, "x": int(px - (g.w - tx if inst.flipH else tx)),
                          "y": int(py - ty), "flipH": bool(inst.flipH), "flipV": False,
                          "net": inst.net or inst.label or "0"})
        elif r == "netlabel":
            px, py = inst.pin_xy("t")
            labels.append({"net": inst.net or inst.label, "x": int(px), "y": int(py),
                           "flipH": bool(inst.flipH), "flipV": bool(inst.flipV)})
        elif r in GENERATED_TEXT_ROLES:
            continue
        else:
            problems.append(f"{inst.id}: role {r!r} cannot be written in the drawing format")
    if problems:
        raise DirectDrawingError(problems)
    wires = [{"net": w.net or "", "pts": [[_num(x), _num(y)] for x, y in w.pts]} for w in sch.wires]
    junctions = [[_num(v[0]), _num(v[1])] for v in sch.dots.values()]
    return {"components": comps, "labels": labels, "wires": wires, "junctions": junctions}


def _num(v):
    return int(v) if float(v).is_integer() else float(v)


def generated_text(sch: Schematic) -> dict:
    """The engine-generated legend and alias cells of a drawing (e.g. the bulk-default declaration the readers
    parse): {'legend': [label], 'alias': [label]} - kept beside the drawing JSON, re-added by restore_text."""
    return {"legend": [i.label for i in sch.insts.values() if i.role == "legend" and i.lines()],
            "alias": [i.label for i in sch.insts.values() if i.role == "alias" and i.label]}


def restore_text(sch: Schematic, gen: dict, c: Circuit, cfg=None) -> list:
    """The base drawing's legend and alias cells (generated_text) that the finished drawing lacks, stacked below it as
    the engine stacks them. Returns the restored texts."""
    from types import SimpleNamespace

    from ..config import EngineConfig
    from ..realize import BLOCK_GAP, G, _text_blocks, _text_box_inst
    have = {i.label for i in sch.insts.values() if i.role in ("alias", "legend")}
    legend = [x for x in (gen or {}).get("legend", []) if x not in have]
    alias = [x for x in (gen or {}).get("alias", []) if x not in have]
    for k, label in enumerate(legend):
        x0, _y0, _x1, y1 = sch.bounds()
        x, y = int(x0) - int(x0) % G, int(y1) + BLOCK_GAP
        y += (-y) % G
        sch.add(_text_box_inst(f"legend_r{k}", "legend", [ln for ln in label.split("\n") if ln.strip()], x, y))
    if alias:
        _text_blocks(sch, c, EngineConfig.active(cfg).replace(text_policy="topology"), SimpleNamespace(legend=alias))
    return legend + alias


def finish_annotate(sch: Schematic, c: Circuit) -> dict:
    """Name the internal nodes of a finished drawing as the engine does (n2s.net_annotations): each wire's net is
    derived from the drawing itself (the drawn net of the device pins it reaches, mapped to the netlist's net), never
    taken from the model's hints; a drawn net that reaches no device pin, or two netlist nets, keeps no name."""
    from ..extract import extract_drawn
    from ..net_annotations import annotate_net_names
    by = {d.name: d for d in c.devices}
    dc = extract_drawn(sch)
    src: dict = {}
    for dd in dc.devices:
        d = by.get(dd.name)
        if d is None:
            continue
        for role, nid in dd.pins.items():
            n = d.pins.get(role)
            if n is not None:
                src.setdefault(nid, set()).add(n)
    for w in sch.wires:
        w.net = ""
    for dn in dc.nets.values():
        names = src.get(dn.id) or set()
        if len(names) == 1:
            n = next(iter(names))
            for k in dn.wires:
                sch.wires[k].net = n
    return annotate_net_names(sch)


def _declare_bulk_default(sch, c, lib, cfg=None):
    """Round 6b: the declaration cell of each declared bulk default the drawing relies on (a device of that polarity
    drawn with a 3-terminal, non-strap MOS symbol), placed below the drawing by realize's text-block rule."""
    from types import SimpleNamespace

    from ..config import EngineConfig
    from ..railspec import bulk_default_text
    from ..realize import _text_blocks
    from ..symbols import SOURCE_BULK_SUFFIXES
    by = {d.name: d for d in c.devices}
    relied = {by[i.dev].kind for i in sch.insts.values()
              if i.role == "device" and i.dev in by and by[i.dev].kind in lib.bulk_default
              and "b" not in {i.pin_map.get(sr, sr) for sr in i.sym.pins}
              and not i.sym.name.endswith(SOURCE_BULK_SUFFIXES)}
    lines = [bulk_default_text(k, net) for k, net in lib.bulk_default.items() if k in relied]
    if lines:
        _text_blocks(sch, c, EngineConfig.active(cfg).replace(text_policy="topology"), SimpleNamespace(legend=lines))


def run(c: Circuit, model: str, sample_id: int = 0, temperature: float = 0.0, tag="direct"):
    r = chat(model, messages(c), temperature=temperature, sample_id=sample_id, max_tokens=16000, tag=tag)
    info = {"usage": r["usage"], "latency": r["latency"], "cached": r["cached"]}
    try:
        obj = extract_json(r["text"])
        sch = to_schematic(obj, c.name, strict=False)   # round-2 reproduction: skipped components are recorded
        info["parse_ok"] = True
        if sch.meta.get("dropped"):
            info["dropped"] = sch.meta["dropped"]
    except Exception as e:  # noqa: BLE001
        sch = Schematic(name=c.name)
        info["parse_ok"] = False
        info["error"] = repr(e)[:200]
    return sch, info
