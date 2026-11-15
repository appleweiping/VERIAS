"""Placement (slots) -> geometric schematic: symbols, rails, ports, routed wires, labels.

Round 3 (WP-G; ROUND3_PLAN.md §3.2 WP-G, METHOD_V3 §7.1). Every behaviour change reads its switch from the engine
configuration (`cfg=None` -> config.EngineConfig.active(): profile from N2S_PROFILE, N2S_ABL flags), so the round-2
call `realize(c, pl, st, ...)` under profile 'r2' produces the round-2 drawing byte for byte (regression gate R-3):

  attributes   `Inst.attrs` = the stored attribute layer of the device record (n2s_name, n2s_kind, n2s_letter,
               n2s_model, n2s_p_<k> raw, n2s_v_<k> evaluated, n2s_x_<k> scope, n2s_ref_*, n2s_expr, n2s_bulk, n2s_src);
               filled in every profile (the round-2 writer ignores it)
  text         cfg.text_policy 'dl': device text = display.render_text (line 1 = instance name, distinguish + legend);
               multi-line label boxes (LINE_H per line) are routing obstacles; the legend, the directives box (C1/C2
               cards incl. .param, K lines) and railspec alias cells are text blocks placed OUTSIDE the routed area
  bulk         cfg.bulk_rule 'implied_bulk': a MOS is 3-terminal iff three_terminal_ok(dev, planned_rails) (the one
               rule shared with the verifier, binding.implied_bulk) and its bulk is on a non-bulk pin somewhere;
               'bulk4': every MOS 4-terminal (METHOD_V3 M6 ablation)
  rails        cfg.rail_text 'railspec': glyph and visible text from railspec.rail_text (gnd / vdd / vneg / body);
               representation.rails 'stub' (round 2) | 'routed' (one labelled glyph per rail net, routed as a net) |
               'free' (glyph at the ring position, joined by the router; for external routers)
  ports        cfg.port_policy 'interface': declared signal ports (Interface), else classify_port without hier /
               generated nets; declared directions drawn as direction glyphs; representation.ports 'label';
               representation.port_bar (round 4) keeps a wired port's terminal off its gate bars (_bar_corridors)
  router       the router registry (routers.py): grid routers (anchor, anchor_rrr0, blind0, libavoid) or a
               drawing-level router (elk_ia) that re-draws from the placement; RouterConfig tuple keys / region cost
  orientation  _optimize_flips runs only for gate_side 'heuristic+local' (removed from the r3 profile, METHOD_V3 §3.3)
  containers   cfg.containers != 'off' with `blocks` (or `hierarchy`): one container per block of >= 3 devices titled
               with the role word, a reserved header band, region cost for foreign nets, boundary ports (hports) cut
               into every wire that crosses a container border; skipped (recorded) when the boxes are not disjoint
  normalize    normalize(sch, direction): METHOD_V3 M16 direction mirror (text never mirrored; X, B, verdict unchanged)
"""
from __future__ import annotations

import math
import re

from .netlist import Circuit, is_ground, is_supply
from .place import Placement
from .recognize import Structures, classify_port
from .route import DIRS, G, RouteKey, Terminal, base_net, connect_to_tree, edges_to_polylines, route_all  # noqa: F401
from .schematic import Container, HPort, Inst, Schematic, Wire
from .symbols import LIB, PORT_DIR, Symbol, generic_symbol, subckt_symbol

PX, PY = 160, 140          # slot pitch (px)
LABEL_DY_4T = 22           # 4-terminal MOS: label offset below the bulk pin
MOS_4T = ("nmos4", "pmos4", "nmos_sw4", "pmos_sw4")    # symbols with a drawn bulk pin on the right edge (round 6: switches)
OX, OY = 120, 80           # origin offset (px)
LINE_H = 16                # round-2 one-line text box height (px)
CHAR_W = 7                 # round-2 px per character of a one-line text box
# multi-line text (round 3) is sized with the verifier's G3 estimator (display.CHAR_W x font, display.LINE_H x font per
# line; FE1 request to WP-G) at the writer's font sizes, so G4 / G5 judge the same boxes the router avoided
DEVICE_FONT_PX = 12.0      # device text (drawio writer: fontSize=12)
# round 6b (dev audit: parameter text touching the drain/source lead and the capacitor plates): side text of
# transistors, vertical two-terminals and sources starts TEXT_GAP units beyond the symbol's outer edge (was 2: with
# the 2-unit stroke about 1 unit of white remained); about half the text height leaves ~5 units of white
TEXT_GAP = 6
# router halo around text boxes (lattice blocking alone can leave a wire 1 unit from text). 0: with TEXT_GAP = 6 the
# audited cases are clear without it, and a 3-unit halo split nets in dense rows (cdb_wl top cell, net8); the checker
# (R7 device-text clearance, 3 units) reports any wire that still comes close
TEXT_CLEAR = 0
_GEOM_R6 = False           # round6_text_geometry(): the round-6 text boxes (rule search selection, see the engine)


class round6_text_geometry:
    """Context: the round-6 text geometry (2-unit side gap, no router halo, one-line cell box beside the body, one-line
    vertical boxes AND the draw.io object writer's one-line vertical text on the right, round-6 candidate order of
    piece labels in _place_label_near) and the round-6 display rule (the model token on every heuristic-kind device,
    display.MODEL_ON_HEURISTIC: read by the generator AND the certificate's S==D check, so it is a context, not a
    representation switch). The rule baseline's search SELECTS its arrangement under it, so the drawing fixes of
    round 6b do not move which arrangement the rule search picks; the chosen arrangement is then drawn with the
    current geometry and text (Engine.rules_draft). realize() also runs every profile other than 'r3' under it
    (profile 'r2' stays byte-identical to round 2)."""
    def __enter__(self):
        global TEXT_GAP, TEXT_CLEAR, _GEOM_R6
        from . import display as _dp
        from . import drawio as _dw
        self._old = (TEXT_GAP, TEXT_CLEAR, _GEOM_R6, _dw.TEXT_GAP, _dp.MODEL_ON_HEURISTIC)
        TEXT_GAP, TEXT_CLEAR, _GEOM_R6 = 2, 0, True
        _dw.TEXT_GAP = 2
        _dp.MODEL_ON_HEURISTIC = True
        return self

    def __exit__(self, *exc):
        global TEXT_GAP, TEXT_CLEAR, _GEOM_R6
        from . import display as _dp
        from . import drawio as _dw
        TEXT_GAP, TEXT_CLEAR, _GEOM_R6, _dw.TEXT_GAP, _dp.MODEL_ON_HEURISTIC = self._old
        return False
BLOCK_FONT_PX = 11.0       # legend / directives / alias blocks (fontSize=11)
BLOCK_PAD = 4              # px padding inside a text block
BLOCK_GAP = 30             # px between the drawing and the text blocks (legend, directives, alias cells)
CONT_MARGIN = 20           # px around the members of a container
CONT_HEADER = 20           # swimlane title band (startSize)
REGION_WEIGHT = 3.0        # route cost per step through a foreign container (I6 §4.13)
TEXT_ROLES = ("legend", "directives", "alias", "header", "annot")


def _netlabel_symbol(text: str) -> Symbol:
    w = max(20, 10 * ((len(text) * 7 + 9) // 10))
    return Symbol(f"netlabel_{w}", w, 10, {"t": (0, 10)}, [], label_xy=(2, 0))


# ============================================================================================ shared rules and records
def three_terminal_ok(dev, planned_rails, default=None) -> bool:
    """Generator side of the ONE implied-bulk rule (I2 §3.6): the MOS may be drawn 3-terminal iff
    binding.implied_bulk(kind, planned_rails, default) names its bulk net. planned_rails = {name: 'low' | 'high'} for
    the rail nets the realization draws as rail glyphs; default = the polarity's declared bulk default (round 6b)."""
    from .binding import implied_bulk
    ib = implied_bulk(dev.kind, planned_rails) if default is None else implied_bulk(dev.kind, planned_rails, default)
    return dev.kind in ("nmos", "pmos") and ib == dev.pins.get("b")


def _ctext(v):
    """Text of a parameter value: Canon.text, else str."""
    t = getattr(v, "text", None)
    return t if isinstance(t, str) else str(v)


def device_attrs(d, c=None) -> dict:
    """The stored attribute layer of one device (plan §2.3; written by the <object> writer, WP-D)."""
    a = {"n2s_name": d.name, "n2s_kind": d.kind}
    if getattr(d, "kind_source", None):
        a["n2s_kind_source"] = d.kind_source
    if getattr(d, "path", ()):
        a["n2s_path"] = "/".join(d.path)
    if getattr(d, "letter", ""):
        a["n2s_letter"] = d.letter
    if getattr(d, "spiceprefix", ""):
        a["n2s_emit"] = d.spiceprefix + d.name
    if d.model:
        a["n2s_model"] = _ctext(d.model)
    from .semantics import effective_params
    raw = effective_params(d)
    for k, v in raw.items():
        if k == "ctrl":
            continue
        a[f"n2s_p_{k}"] = str(v)
    for k, v in (d.params or {}).items():
        val = getattr(v, "value", None)
        if val is not None:
            a[f"n2s_v_{k}"] = str(val)
    for k, v in (getattr(d, "param_scope", None) or {}).items():
        a[f"n2s_x_{k}"] = str(v)
    refs = dict(getattr(d, "refs", None) or {})
    ctrl = refs.get("ctrl") or (d.params or {}).get("ctrl")
    if ctrl:
        a["n2s_ref_ctrl"] = "/".join(ctrl) if isinstance(ctrl, tuple) else _ctext(ctrl)
    for i, r in enumerate(refs.get("l") or [], 1):
        a[f"n2s_ref_{i}"] = "/".join(r) if isinstance(r, tuple) else str(r)
    if refs.get("k") is not None:
        a["n2s_p_k"] = _ctext(refs["k"])
    if getattr(d, "expr", None):
        a["n2s_expr"] = d.expr
    if d.kind in ("nmos", "pmos") and "b" in d.pins:
        a["n2s_bulk"] = d.pins["b"]
    if getattr(d, "src", None):
        a["n2s_src"] = d.src
    return a


def text_plan(c, cfg):
    """One display plan per circuit (display.display_plan, WP-B/FE1) under text_policy 'dl'; None otherwise or when the
    display module has no plans."""
    if cfg.text_policy != "dl":
        return None
    from . import display
    fn = getattr(display, "display_plan", None)
    return fn(c, "dl") if fn is not None else None


def text_pitch(texts, floor=(None, None)):
    """Pitch rung for multi-line device text (I1 §4.9): (max(160, 40 + 6 + text_w_p90 + 20),
    140 + 12 x (lines_p90 - 1)), text width under the G3 estimator at DEVICE_FONT_PX, rounded up to the 10 px grid.
    Round 6b: `floor` = the requested pitch when it is below (PX, PY) (a plan's 'compact' spacing), which then sets
    the base instead of (160, 140) - round 6 silently drew 'compact' plans at the normal pitch."""
    fx, fy = PX if floor[0] is None else min(PX, floor[0]), PY if floor[1] is None else min(PY, floor[1])
    texts = [t for t in texts if t]
    if not texts:
        return fx, fy
    cw, _ = _g3()
    widths = sorted(max(len(s) for s in t.split("\n")) * cw * DEVICE_FONT_PX for t in texts)
    lines = sorted(len(t.split("\n")) for t in texts)

    def p90(v):
        return v[min(len(v) - 1, int(math.ceil(0.9 * len(v))) - 1)]
    px = max(fx, 40 + 6 + p90(widths) + 20)
    py = fy + 12 * (p90(lines) - 1)
    return int(math.ceil(px / G) * G), int(math.ceil(py / G) * G)


def _device_text(d, c, cfg, plan=None) -> str:
    """Visible text of a device cell (lines joined by '\\n'; line 1 = instance name): display.render_text under
    text_policy 'dl' (lines already packed to <= 16 characters), the round-2 label otherwise."""
    if cfg.text_policy == "dl":
        from .display import render_text
        lines = render_text(d, c, "dl", plan) if plan is not None else render_text(d, c, policy="dl")
        lines = [str(x) for x in lines]
        return "\n".join(lines) if lines else d.name
    return d.name if d.kind != "subckt" else f"{d.name}:{d.model}"


# ============================================================================================ symbols
def choose_symbol(dev, info, rails, *, bulk_rule: str = "r2", planned=None, bulk_on_pin=True, bulk_strap=False,
                  bjt_sub3=False, iface=None, bulk_default=None):
    """(symbol, pin_map) of a device. bulk_rule 'r2' = round 2 (3-terminal iff the bulk is the only ground / supply
    rail of its polarity); 'implied_bulk' = I2 §3.6 (three_terminal_ok with the planned rail glyphs and the bulk on a
    non-bulk pin); 'bulk4' = always 4-terminal.
    Round 6b: bulk_strap (implied_bulk only; representation.bulk_strap) - a MOS whose bulk is not implied but is the
    net drawn at its symbol's source lead gets the body-to-source strap symbol <kind>_bs3 (precedence: implied
    3-terminal, then the strap, then 4-terminal; a switch glyph keeps its own rule); bjt_sub3 (representation.bjt_sub3)
    - a BJT whose substrate is node 0, the SPICE default (railspec.default_substrate), is drawn 3-terminal;
    bulk_default {kind: net} (representation.bulk_default) - the declared bulk default of a polarity."""
    k = dev.kind
    if k in ("nmos", "pmos"):
        b = dev.pins["b"]
        if bulk_rule == "r2":
            implied = (k == "nmos" and is_ground(b) and len(rails["gnd"]) == 1) or \
                      (k == "pmos" and is_supply(b) and len(rails["vdd"]) == 1)
        elif bulk_rule == "implied_bulk":
            implied = bool(bulk_on_pin) and three_terminal_ok(dev, planned or {}, (bulk_default or {}).get(k))
        elif bulk_rule == "bulk4":
            implied = False
        else:
            raise ValueError(f"unknown bulk_rule {bulk_rule!r}")
        sym = LIB[f"{k}3"] if implied else LIB[f"{k}4"]
        if SYMBOL_OVERRIDE.get(dev.name) in ("switch", "switch_h"):   # round 6: plan asks for a switch glyph
            sym = LIB[f"{k}_sw3"] if implied else LIB[f"{k}_sw4"]
            if SYMBOL_OVERRIDE.get(dev.name) == "switch_h":             # round 6b: horizontal, in the path
                sym = LIB[f"sw_{k[0]}3_h"] if implied else LIB[f"sw_{k[0]}4_h"]
        # drawn drain/source follow the (possibly swapped) orientation from place.analyze_devices;
        # MOS drain/source are interchangeable under our 'ds' role matching
        top_role = "d" if k == "nmos" else "s"
        swap = (info is not None and info.upper is not None and dev.pins[top_role] != info.upper
                and dev.pins["d"] != dev.pins["s"])
        dr, sr = ("s", "d") if swap else ("d", "s")
        if (bulk_strap and bulk_rule == "implied_bulk" and not implied and sym.name == f"{k}4"
                and b == dev.pins.get(sr)):         # round 6b: bulk tied to its own source -> strap in the symbol
            return LIB[f"{k}_bs3"], {"d": dr, "g": "g", "s": sr}
        pm = {"d": dr, "g": "g", "s": sr} if implied else {"d": dr, "g": "g", "s": sr, "b": "b"}
        return sym, pm
    if k in ("npn", "pnp"):
        from .railspec import default_substrate
        if "s" in dev.pins and not (bjt_sub3 and default_substrate(dev, iface)):   # round 6: substrate pin drawn
            return LIB[f"{k}4"], {"c": "c", "b": "b", "e": "e", "s": "s"}
        return LIB[k], {"c": "c", "b": "b", "e": "e"}
    if k in ("res", "cap", "ind", "diode"):
        name = f"{k}_{'v' if info.vertical else 'h'}"
        if getattr(dev, "oriented", False) and k != "diode":
            name += "_k" if k == "ind" else "_plus"
        sym = LIB[name]
        roles = ("a", "k") if k == "diode" else ("p", "n")
        return sym, {roles[0]: roles[0], roles[1]: roles[1]}
    if k in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        return LIB[k], {r: r for r in LIB[k].pins}
    cellname = _txt_model(dev)
    if k in ("blackbox", "subckt") and cellname in CELL_SYMBOLS:        # round 6: registered cell / macro symbol
        sym = CELL_SYMBOLS[cellname]
        if all(r in sym.pins for r in dev.pins):
            return sym, {r: r for r in dev.pins}
        order = getattr(sym, "port_order", None) or list(sym.pins)
        return sym, {sr: r for sr, r in zip(order, dev.pins)}
    if k in ("blackbox", "generic") or getattr(dev, "blackbox", False) or getattr(dev, "generic", False):
        roles = list(dev.pins)
        labels = list(dev.pin_names) if getattr(dev, "pin_names", None) and len(dev.pin_names) == len(roles) else roles
        sym = generic_symbol(re.sub(r"\W", "_", str(dev.model or getattr(dev, "letter", "") or k)), roles, labels)
        return sym, {r: r for r in roles}
    cell = _txt_model(dev)
    if cell in CELL_SYMBOLS:                       # round 6: registered cell symbol (preserved hierarchy)
        sym = CELL_SYMBOLS[cell]
        return sym, {r: r for r in dev.pins if r in sym.pins}
    sym = subckt_symbol(cell or "X", len(dev.pins))
    return sym, {f"p{i}": r for i, r in enumerate(dev.pins)}


SYMBOL_OVERRIDE = {}       # round 6: device -> 'switch' while one plan is drawn (n2s.engineer.engine.draw_plan)
CELL_NAMES_SIDE = set()    # round 6: symbol names of registered cells (their text sits beside the symbol)
CELL_SYMBOLS = {}          # round 6: cell name -> Symbol (pins named by the definition's ports), see n2s.engineer.cells


def _txt_model(dev) -> str:
    m = getattr(dev, "model", None)
    return str(getattr(m, "text", m) or "")


def _escape(inst: Inst, role):
    lx, ly = inst.sym.pins[role]
    if inst.flipH:
        lx = inst.sym.w - lx
    if inst.flipV:
        ly = inst.sym.h - ly
    if ly == 0:
        return "U"
    if ly == inst.sym.h:
        return "D"
    if lx == 0:
        return "L"
    if lx == inst.sym.w:
        return "R"
    return "U"


def _cell(p):
    return (p[0] // G, p[1] // G)


# ============================================================================================ rails
class _Rails:
    """Which nets are drawn as rail glyphs, with which glyph and text (r2 names or railspec)."""

    def __init__(self, c, cfg):
        self.mode = cfg.rail_text
        self.iface = c.interface
        nets = c.nets()
        self.r2 = {"gnd": sorted({n for n in nets if is_ground(n)}), "vdd": sorted({n for n in nets if is_supply(n)})}
        self.glyph_of, self.text_of, self.legend = {}, {}, []
        if self.mode == "r2":
            for n in nets:
                if is_ground(n):
                    self.glyph_of[n] = "gnd"
                elif is_supply(n):
                    self.glyph_of[n] = "vdd"
        elif self.mode == "railspec":
            from . import railspec
            for n in nets:
                if railspec.rail_class(n, c.interface) is None:
                    continue
                glyph, text, leg = railspec.rail_text(n, c.interface)
                self.glyph_of[n] = glyph
                self.text_of[n] = text or ""
                if leg and leg not in self.legend:
                    self.legend.append(leg)
        else:
            raise ValueError(f"unknown rail_text policy {self.mode!r}")

    def is_rail(self, n):
        return n in self.glyph_of

    def planned(self, c, rail_labels=False):
        """planned_rails for the implied-bulk rule: rails drawn as glyphs ('low' / 'high'); empty in the label rung."""
        if rail_labels:
            return {}
        cls = {"gnd": "low", "vneg": "low", "vdd": "high"}
        return {n: cls[g] for n, g in self.glyph_of.items() if g in cls}


def bulk_only_nets(c, min_pins: int = 2) -> set:
    """Round 6b (bulk audit, ag_1049 net94): nets whose EVERY pin is a MOS bulk (a floating well / body tie) with at
    least `min_pins` pins. They carry no signal; wired between devices they ran along gate rows and read as joined
    gates, so the engine names them at their bulk pins (representation.bulk_labels) and the house checker neither
    charges their labels (R6 label cost) nor calls them needless."""
    pins = {}
    for d in c.devices:
        for r, n in (d.pins or {}).items():
            pins.setdefault(n, []).append(d.kind in ("nmos", "pmos") and r == "b")
    return {n for n, ps in pins.items() if len(ps) >= min_pins and all(ps)}


def _bulk_on_pins(c):
    """Nets that appear on a non-bulk pin of some device."""
    out = set()
    for d in c.devices:
        for r, n in d.pins.items():
            if not (d.kind in ("nmos", "pmos") and r == "b"):
                out.add(n)
    return out


class BulkPolicy:
    """The bulk / substrate symbol policy of one drawing (bulk_policy): which rails are planned as glyphs, the round-6b
    switches and the declared bulk defaults. choose(d, info, rails) = choose_symbol under it; legend = the visible
    'nmos bulk = N' lines the drawing must show (alias cells, read back by railspec.parse_bulk_default)."""

    def __init__(self, rule, planned=None, on_pins=None, strap=False, sub3=False, default=None, iface=None):
        self.rule, self.planned, self.on_pins = rule, planned, on_pins
        self.strap, self.sub3, self.default, self.iface = strap, sub3, dict(default or {}), iface

    @property
    def legend(self) -> list:
        from .railspec import bulk_default_text
        return [bulk_default_text(k, n) for k, n in self.default.items()]

    def choose(self, d, info, rails):
        if self.rule == "r2":
            return choose_symbol(d, info, rails)
        return choose_symbol(d, info, rails, bulk_rule=self.rule, planned=self.planned,
                             bulk_on_pin=(d.pins.get("b") in self.on_pins) if self.on_pins is not None else True,
                             bulk_strap=self.strap, bjt_sub3=self.sub3, iface=self.iface, bulk_default=self.default)


BULK_POLICY_SWITCHES = ("bulk_strap", "bjt_sub3", "bulk_default")     # the config.Repr switches bulk_policy reads


def bulk_policy(c, cfg, planned=None, rep=None) -> BulkPolicy:
    """The ONE bulk policy of the engine (realize) and the baselines (baselines.elk.run, llm_direct.direct_library;
    round-6b fairness: they draw under the same symbol rules, gated by the same switches). planned = {rail net: 'low' |
    'high'} of the rails the drawing shows as glyphs (realize: _Rails.planned); used under bulk_rule 'implied_bulk'
    only. rep = the representation (default cfg.representation). Round-6b switches (config.Repr; r3 profile only):
    bulk_strap (body-to-source strap symbols), bjt_sub3 (a BJT substrate on node 0 is drawn 3-terminal; node 0 then
    stays a planned rail only when a drawn pin carries it - a planned '0' that no glyph shows would make the implied
    bulk of every NMOS ambiguous, ag_378: VSS and 0), bulk_default (railspec.declared_bulk_defaults)."""
    rep = cfg.representation if rep is None else rep
    implied = cfg.bulk_rule == "implied_bulk"
    planned = (dict(planned) if planned is not None else {}) if implied else None
    on_pins = _bulk_on_pins(c) if implied else None
    r3 = cfg.profile == "r3"
    strap = r3 and bool(getattr(rep, "bulk_strap", False))
    sub3 = r3 and bool(getattr(rep, "bjt_sub3", False))
    if sub3 and planned:
        from .railspec import implicit_pin
        carried = {n for d in c.devices for r, n in d.pins.items() if not implicit_pin(d, r, c.interface)}
        planned = {n: k for n, k in planned.items() if n in carried}
    default = {}
    if r3 and getattr(rep, "bulk_default", False) and planned:
        from .railspec import declared_bulk_defaults
        default = declared_bulk_defaults(c, planned, on_pins)
    return BulkPolicy(cfg.bulk_rule, planned, on_pins, strap, sub3, default, c.interface)


def _g_nr(sch, c):
    """METHOD_V3 G_nr: rail glyphs on non-supply rail nets (e.g. a DC bias source net treated as a rail) drawn with
    >= 2 glyphs (J' = J + G_nr is a guard outcome)."""
    from collections import Counter
    from .netlist import is_ground_by_name, is_supply_by_name
    declared = {n for n, r in (c.interface.rails or {}).items() if getattr(r, "kind", "") in ("ground", "supply",
                                                                                             "negsupply", "body")}
    cnt = Counter(i.net for i in sch.insts.values() if i.role in ("gnd", "vdd", "vneg", "body") and i.net)
    return sum(k for n, k in cnt.items() if k >= 2 and n != "0" and n not in declared
               and not (is_ground_by_name(n) or is_supply_by_name(n)))


# ============================================================================================ ports
def _interface_ports(c):
    """(port nets, {net: direction}, {net: class}) under the 'interface' port policy (I2 §3.7): declared signal ports
    (role signal / bias / clock) in declaration order, else classify_port without hier / generated nets."""
    nets = set(c.nets())
    ports = [p for p in (c.interface.ports or []) if p.name in nets]
    if ports:
        keep = [p for p in ports if p.role in ("signal", "bias", "clock")]
        dirs = {p.name: p.direction for p in keep}
        cls = {p.name: ("out" if p.direction == "out" else "in" if p.direction == "in" else
                        "bias" if p.role == "bias" else "clk" if p.role == "clock" else classify_port(p.name))
               for p in keep}
        return {p.name for p in keep}, dirs, cls
    org = c.net_origin or {}
    pn = {n for n in nets if classify_port(n) in ("in", "out", "bias", "clk") and org.get(n) not in ("hier", "generated")}
    return pn, {}, {}


# ============================================================================================ main entry
def realize(c: Circuit, pl: Placement, st: Structures, label_nets=(), port_nets=None, route_kw=None,
            port_classes=None, pitch=None, rail_labels=False, *, router=None, representation=None, cfg=None,
            blocks=None, hierarchy=None, roles=None, port_sides=None) -> Schematic:
    """Realize a placement (see _realize). Profiles other than 'r3' realize under round6_text_geometry(): the round-6b
    text geometry (TEXT_GAP, mirrored vertical text, middle-first piece labels) is an r3 change, and profile 'r2' must
    stay byte-identical to round 2 (regression gate R-3)."""
    from .config import EngineConfig
    cfg = EngineConfig.active(cfg)
    kw = dict(label_nets=label_nets, port_nets=port_nets, route_kw=route_kw, port_classes=port_classes, pitch=pitch,
              rail_labels=rail_labels, router=router, representation=representation, cfg=cfg, blocks=blocks,
              hierarchy=hierarchy, roles=roles, port_sides=port_sides)
    if cfg.profile != "r3" and not _GEOM_R6:
        with round6_text_geometry():
            return _realize(c, pl, st, **kw)
    return _realize(c, pl, st, **kw)


def _realize(c: Circuit, pl: Placement, st: Structures, label_nets=(), port_nets=None, route_kw=None,
             port_classes=None, pitch=None, rail_labels=False, *, router=None, representation=None, cfg=None,
             blocks=None, hierarchy=None, roles=None, port_sides=None) -> Schematic:
    """rail_labels (last-resort fallback only): rail pins get rail-name labels first, and any rail symbol that is
    still needed carries the rail's name, so every rail connection is made by name.
    router / representation override cfg.router.name / cfg.representation; blocks = [{'id', 'role', 'label',
    'devices'}] (or hierarchy=Hierarchy, its leaves) for containers; roles is reserved for the RoleMap (WP-H).
    port_sides (round 6, plan-controlled): {net: 'L' | 'R'} puts that port's terminal on the given side of the net's
    outermost pin on that side; other ports keep the class/escape heuristic."""
    from .config import EngineConfig
    from .routers import LEVEL, ROUTERS
    cfg = EngineConfig.active(cfg)
    if cfg.canonical_order:
        from dataclasses import replace
        # Rail jobs, routing terminals and passive orientation share this order.
        # Netlist statement order must not change routing after placement is fixed.
        c = replace(c, devices=sorted(c.devices, key=lambda d: (pl.row.get(d.name, float("inf")),
                                                               pl.col.get(d.name, float("inf")), d.name)))
    rep = representation or cfg.representation
    rname = router or cfg.router.name
    level = LEVEL.get(rname)
    if level == "drawing":
        sch = ROUTERS[rname](c, pl, st, cfg, pitch=pitch)
        sch.meta["router"] = rname
        if cfg.profile == "r3":
            sch.meta.update(writer=cfg.writer, profile="r3")
        return sch
    if level != "grid":
        raise ValueError(f"router {rname!r} cannot realize a placement (level {level!r})")
    tk = cfg.router.tuple_keys

    def k_net(net):
        return RouteKey(net, "net", 0) if tk else net

    def k_rail(net, nid):
        return RouteKey(net, "rail", nid) if tk else f"{net}#{nid}"

    def k_raillab(net, nid):
        return RouteKey(net, "raillabel", nid) if tk else f"{net}@r{nid}"

    def k_lab(net, i):
        return RouteKey(net, "label", i) if tk else f"{net}@{i}"

    def k_fix(key, cell):
        return RouteKey(base_net(key), "fix", (key[1], key[2], cell)) if tk else f"{key}!{cell}"

    px_, py_ = pitch or (PX, PY)
    edge_band = max(60, py_)                # round 6b: a port's outer contour spans one row pitch
    r3 = cfg.profile == "r3"                # round 6b routing-quality switches (n2s.config.Repr; r3 profile only)
    mirror_anchor = r3 and getattr(rep, "port_anchor_mirror", False)
    lead = r3 and getattr(rep, "port_lead_level", False)
    sch = Schematic(name=c.name)
    if cfg.profile == "r3":
        # An explicit config must survive serialization outside its environment.
        # Otherwise the legacy writer flattens the attribute text into the name.
        sch.meta.update(writer=cfg.writer, profile="r3")
    rs = _Rails(c, cfg)
    rails = rs.r2
    plan = text_plan(c, cfg)
    # round 6b bulk / rail switches (config.Repr): the one bulk policy of the engine and the baselines (bulk_policy:
    # planned rails with node 0 dropped when undrawn, strap, BJT substrate, declared bulk default + its visible line)
    bp = bulk_policy(c, cfg, rs.planned(c, rail_labels), rep=rep)
    planned, on_pins, strap, sub3, bulk_def = bp.planned, bp.on_pins, bp.strap, bp.sub3, bp.default
    rs.legend.extend(bp.legend)
    texts = {d.name: _device_text(d, c, cfg, plan) for d in c.devices if d.pins}
    if cfg.text_policy == "dl":                     # pitch rung: the base pitch fits the device text (I1 §4.9)
        tpx, tpy = text_pitch(texts.values(), floor=(px_, py_))
        px_, py_ = max(px_, tpx), max(py_, tpy)
        sch.meta["text_pitch"] = (tpx, tpy)

    # ---------------------------------------------------------------- device instances
    for d in c.devices:
        if not d.pins:                      # K couplings and other pin-less records: drawn as text (directives)
            continue
        info = pl.info[d.name]
        if cfg.bulk_rule == "r2":
            sym, pm = choose_symbol(d, info, rails)
        else:
            sym, pm = choose_symbol(d, info, rails, bulk_rule=cfg.bulk_rule, planned=planned,
                                    bulk_on_pin=(d.pins.get("b") in on_pins) if on_pins is not None else True,
                                    bulk_strap=strap, bjt_sub3=sub3, iface=c.interface, bulk_default=bulk_def)
        xc = OX + pl.col[d.name] * px_
        top = OY + pl.row[d.name] * py_
        flipH = bool(pl.flipH.get(d.name, False))
        flipV = False
        if sym.name.startswith(("nmos", "pmos", "npn", "pnp")):
            x0 = xc if flipH else xc - sym.w
            y0 = top
        elif sym.name.endswith("_v") or sym.name in ("vsrc", "isrc", "cccs", "ccvs") or \
                sym.name.endswith(("_v_k", "_v_plus")):
            x0, y0 = xc - sym.w // 2, top
            first = list(pm)[0]
            if info.upper is not None and d.pins[first] != info.upper:
                flipV = True
        elif sym.name.startswith("sw_") and sym.name.endswith("_h"):    # round 6b: channel on the passives' line
            x0, y0 = xc - sym.w // 2, top + 10
        elif sym.name.endswith("_h") or sym.name.endswith(("_h_k", "_h_plus")):
            x0, y0 = xc - sym.w // 2, top + 20
        elif sym.name.startswith(("sub_", "gbox_")):
            x0, y0 = xc - sym.w // 2, top
            x0 -= x0 % G
        else:
            x0, y0 = xc - sym.w // 2, top
        inst = Inst(id=f"dev_{d.name}", sym=sym, x=x0, y=y0, flipH=flipH, flipV=flipV,
                    label=texts[d.name], role="device", dev=d.name, pin_map=pm)
        inst.attrs = device_attrs(d, c)
        sch.add(inst)
    drawn = [d for d in c.devices if d.pins]

    if cfg.gate_side == "heuristic+local":
        _optimize_flips(sch, c, st)

    # horizontal passives: put pin 'p' toward the side of its other connections
    for d in drawn:
        inst = sch.insts[f"dev_{d.name}"]
        if inst.sym.name.endswith(("_h", "_h_k", "_h_plus")):
            roles_ = list(inst.pin_map)
            xs_other = [sch.insts[f"dev_{o.name}"].x for o in drawn if o.name != d.name and d.pins[roles_[0]] in o.pins.values()]
            if xs_other and sum(xs_other) / len(xs_other) > inst.x + inst.sym.w / 2:
                inst.flipH = True

    # round 6b: a plan's 'left' net of a horizontal device wins over the heuristic above
    by_name = {d.name: d for d in drawn}
    for dn, net in (getattr(pl, "left", None) or {}).items():
        inst = sch.insts.get(f"dev_{dn}")
        if inst is None or dn not in by_name or not inst.sym.name.endswith(("_h", "_h_k", "_h_plus")):
            continue
        at0 = [sr for sr, (x, _y) in inst.sym.pins.items() if x == 0]
        if at0:
            inst.flipH = by_name[dn].pins.get(inst.pin_map.get(at0[0], at0[0])) != net

    if r3 and getattr(rep, "passive_hang", False):
        _hang_passives(sch, pl, by_name)
    if cfg.profile == "r3" and getattr(rep, "compact", False):
        _compact_columns(sch, pl, px_)
        if getattr(rep, "compact_rows", False):     # round 6b: rows sized by their own extents too
            _compact_rows(sch, pl, py_, (pitch or (PX, PY))[1], c, set(label_nets or ()))
    if cfg.profile == "r3":
        _expand_for_text(sch, pl, px_, py_)

    # ---------------------------------------------------------------- blocked cells (bodies + labels)
    blocked = set()
    for inst in list(sch.insts.values()):
        _block_inst(inst, blocked)
        lb = _label_box(inst)
        if lb:
            if cfg.profile == "r3" and TEXT_CLEAR:  # round 6b: a halo of TEXT_CLEAR, so no wire runs on the next lattice
                lb = (lb[0] - TEXT_CLEAR, lb[1] - TEXT_CLEAR, lb[2] + TEXT_CLEAR, lb[3] + TEXT_CLEAR)   # line, 1 unit away
            _block_box(lb, blocked, lattice=cfg.profile == "r3")

    # ---------------------------------------------------------------- terminals per net
    terms = {}
    port_dir = {}
    if port_nets is None:
        if cfg.port_policy == "interface":
            port_nets, port_dir, icls = _interface_ports(c)
            port_classes = {**icls, **(port_classes or {})}
        else:
            port_nets = {n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")}
    port_nets = set(port_nets)
    label_nets = set(label_nets)
    # round 6b: bulk-only nets are named at their bulk pins (one label per pin, no wire; representation.bulk_labels)
    bulk_only = (bulk_only_nets(c) - label_nets - port_nets - set(rs.glyph_of)) \
        if r3 and getattr(rep, "bulk_labels", False) else set()
    rail_jobs = []
    bulk_terms = []        # round 6b: routed (non-rail) bulk pins on a side of a 4-terminal MOS (bulk exit lanes)
    reserved = {}          # pin exit cells (2 deep) -> owning net; keeps pins reachable
    for d in drawn:
        inst = sch.insts[f"dev_{d.name}"]
        for srole, drole in inst.pin_map.items():
            net = d.pins[drole]
            p = inst.pin_xy(srole)
            t = Terminal(net, _cell(p), _escape(inst, srole), ("pin", inst.id, srole))
            ex, ey = DIRS[t.escape]
            for k in (1, 2):
                cc = (t.cell[0] + ex * k, t.cell[1] + ey * k)
                if cc not in blocked:
                    reserved.setdefault(cc, net)
            if rs.is_rail(net) and rep.rails != "routed":
                rail_jobs.append((t, net))
            else:
                terms.setdefault(k_net(net), []).append(t)
                if drole == "b" and inst.sym.name in MOS_4T and t.escape in ("L", "R"):
                    bulk_terms.append((t, net))

    def avoid(net):
        """cells a new symbol/label for `net` must not cover"""
        return blocked | {cc for cc, n in reserved.items() if n != net}

    def rail_text(net):
        return rs.text_of.get(net) if rs.mode == "railspec" else None

    # rails: a local power symbol per rail pin, along the pin's escape direction
    # round 6b (bulk audit, i2n_007 M16: a MOS capacitor with drain and source on ground had its drain wire climb to a
    # ground glyph above-right of the device): a rail pin facing away from its glyph (ground pin escaping up, supply
    # pin escaping down) joins the glyph of the same device's other pin on that rail - one glyph, a D-S strap. The
    # sibling glyph then stands on a stub of >= RAIL_JOIN_STUB, so the strap can T-join the stub (pin and glyph cells
    # join only along their escape); without such a stub the inverted pin gets its own glyph as before.
    sib = {}                                # (device inst id, rail net) -> sibling terminal (its glyph is shared)
    join_key = {}                           # (device inst id, rail net) -> routing key of the sibling's glyph
    if r3 and getattr(rep, "rail_pin_join", False) and not rail_labels and rep.rails != "free":
        inv = [(t, net) for t, net in rail_jobs if _rail_inverted(rs.glyph_of[net], t)]
        want = {(t.owner[1], net) for t, net in inv}
        for t, net in rail_jobs:
            k_ = (t.owner[1], net)
            if k_ in want and not _rail_inverted(rs.glyph_of[net], t):
                facing = t.escape == ("U" if rs.glyph_of[net] == "vdd" else "D")
                if k_ not in sib or (facing and sib[k_].escape != t.escape):
                    sib[k_] = t
        if sib:                             # inverted pins after every other rail pin (their sibling goes first)
            rail_jobs = [j for j in rail_jobs if not _rail_inverted(rs.glyph_of[j[1]], j[0])] + \
                [j for j in rail_jobs if _rail_inverted(rs.glyph_of[j[1]], j[0])]
    nid = 0
    for t, net in rail_jobs:
        nid += 1
        sym = LIB[rs.glyph_of[net]]
        k_ = (t.owner[1], net)
        if k_ in join_key and _rail_inverted(rs.glyph_of[net], t):
            terms[join_key[k_]].append(t)
            sch.meta.setdefault("rail_pin_joined", []).append(sch.insts[t.owner[1]].dev)
            continue
        if rail_labels:
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is not None:
                terms[k_raillab(net, nid)] = [t, label_terminal(lab, t, k_raillab(net, nid))]
                continue
        # 1) rail symbol on a straight stub, 2) rail-name label at the pin, 3) rail symbol nearby, 4) wire
        placed = None
        joinable = False
        if rep.rails != "free":
            if sib.get(k_) is t:
                placed = _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=False,
                                     named=rail_labels, text=rail_text(net), min_dist=RAIL_JOIN_STUB)
                joinable = placed is not None
            placed = placed or _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=False,
                                           named=rail_labels, text=rail_text(net))
            if placed is None and getattr(rep, "rail_glyph_first", False) and \
                    _textless_rail(sym, net, rails, rail_labels, rail_text(net)):
                # round 6b: a ground drawn by text-less glyphs takes a glyph nearby before a '0' name label - the
                # certificate reads an explicit '0' beside text-less grounds as a second net of that name
                # (binding._build: a conservative false alarm), which forced the all-label fallback (i2n_007: a
                # dummy NMOS with drain and source on ground)
                placed = _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=True, named=rail_labels,
                                     text=rail_text(net), stub=False)
            if placed is None:
                lab = _place_label(sch, t, net, blocked, avoid(net))
                if lab is not None:
                    terms[k_raillab(net, nid)] = [t, label_terminal(lab, t, k_raillab(net, nid))]
                    continue
        placed = placed or _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=True,
                                       named=rail_labels, text=rail_text(net), stub=rep.rails != "free")
        if placed is None:
            terms.setdefault(k_net(net), []).append(t)
            continue
        rinst, rterm = placed
        rterm.net = k_rail(net, nid)
        terms.setdefault(k_rail(net, nid), []).extend([t, rterm])
        if joinable:
            join_key[k_] = k_rail(net, nid)

    # routed rails: one labelled glyph per rail net, routed as an ordinary multi-pin net (I5 §5.4.6)
    if rep.rails == "routed":
        nid = _place_routed_rails(sch, c, rs, terms, k_net, blocked, avoid, nid)

    # ports: one terminal symbol per port net, near its outermost pin, along that pin's exit
    def add_port(net):
        cls = (port_classes or {}).get(net) or classify_port(net)
        ts = terms[k_net(net)]
        want = (port_sides or {}).get(net)
        if want in ("L", "R"):              # round 6: the plan's side wins over the escape heuristic
            anchor = _outer_pin(ts, want, mirror_anchor)
            side = want
        elif cls == "out":
            anchor = max(ts, key=lambda t: (t.escape == "R", t.cell[0]))
            side = "R"
        else:
            anchor = min(ts, key=lambda t: (t.escape != "L", t.cell[0]))
            side = "L"
        if want not in ("L", "R") and anchor.escape in ("L", "R"):
            side = anchor.escape
        if rep.ports == "label":
            if len(ts) == 1:
                lab = _place_label(sch, ts[0], net, blocked, avoid(net))
                if lab is not None:
                    ts.append(label_terminal(lab, ts[0], k_net(net)))
                    return
                sch.meta.setdefault("unnamed_ports", []).append(net)
                return
            post_name.append(net)
            return
        psym = LIB[PORT_DIR.get(port_dir.get(net), "port")]
        bars = _bar_corridors(ts, blocked) if getattr(rep, "port_bar", False) else set()
        pinst = None
        others = {k_net(n) for n in label_nets}
        if want not in ("L", "R") and r3 and rep.port_edge_auto:
            # round 6b (dev audit: CLK/vbias/IB1 ports standing between columns or behind another net's trunk):
            # an 'auto' port goes to the outer edge on a side whose straight run from the outermost pin facing it
            # is clear; when no side is clear the pin stands at the edge (interface column) and the routed net
            # carries its name (bias bar named at its middle), as in the designers' drawings
            order = ["R", "L"] if cls == "out" else ["L", "R"]
            xs_all = [c_[0] for c_ in blocked]
            if xs_all:                      # the edge nearest the net first (a differential pair's outputs leave on
                mid = (min(xs_all) + max(xs_all)) / 2       # their own half's side, R2.2); its class breaks ties
                mx = sum(t.cell[0] for t in ts) / len(ts)
                if abs(mx - mid) > 2:
                    order = ["L", "R"] if mx < mid else ["R", "L"]
            for s_ in order:
                cand = [t for t in ts if t.escape == s_]
                if not cand:
                    continue
                a_ = _outer_pin(cand, s_) if mirror_anchor else (min if s_ == "L" else max)(cand, key=lambda t: t.cell[0])
                if _run_clear(a_, s_, blocked, terms, k_net(net), others):
                    pinst = _place_port_edge(sch, a_, net, s_, blocked, avoid(net) | bars, sym=psym, band=edge_band,
                                             span=_col_span(ts, a_), lead=lead)
                    if pinst is not None:
                        sch.meta.setdefault("auto_port_edge", []).append(net)
                        break
            # a single-pin net is named at its pin: only when that label fits (dry run), else the round-6 placement
            # beside the pin (an edge pin wired across a dense row congests the routing)
            named_ok = len(ts) > 1 or _place_label(Schematic(name="_dry"), ts[0], net, set(blocked),
                                                   set(avoid(net))) is not None
            if pinst is None and named_ok and getattr(rep, "port_standalone", True):
                s_ = order[0]
                a_ = _outer_pin(ts, s_, mirror_anchor)
                pinst = _place_port_edge(sch, a_, net, s_, blocked, avoid(net) | bars, sym=psym, band=10 ** 6,
                                         lead=lead)
                if pinst is not None:               # standalone pin at the edge; the routed net is named by a label
                    if port_dir.get(net):
                        pinst.attrs["n2s_dir"] = port_dir[net]
                    sch.meta.setdefault("auto_port_named", []).append(net)
                    standalone[net] = pinst         # no room for the name after routing: the pin is wired instead
                    # its pin cell stays blocked: no other net may route through (extract joins a pin lying on any
                    # wire); the post-route fallback still reaches it (a search never checks its start cell)
                    blocked.add(_cell(pinst.pin_xy("t")))
                    post_name.append(net)
                    return
        if want in ("L", "R"):                      # round 6: plan port side = at the outer edge of the drawing
            # round 6b: the outer contour within one row pitch (a port does not stand in the bay between two rows
            # of an outer column), unless another net must cross the straight run anyway (then the local contour)
            bandp = r3 and rep.port_band_pitch
            band = 60 if (not bandp or _crossed(anchor, side, blocked, terms, k_net(net), others)) else edge_band
            # the straight-tap height order (span) is part of the round-6b plan-port policy: with port_band_pitch and
            # port_lead_level both off the 43f81de height order is used
            pinst = _place_port_edge(sch, anchor, net, side, blocked, avoid(net) | bars, sym=psym, band=band,
                                     span=_col_span(ts, anchor) if (bandp or lead) else None, lead=lead)
            if pinst is None:
                sch.meta.setdefault("port_edge_failed", []).append(net)
        if pinst is None and bars:                                    # round 4: keep the net's gate bars free of its port terminal
            pinst = _place_port(sch, anchor, net, side, blocked, avoid(net) | bars, sym=psym, lead=lead)
            if pinst is None:                       # no room off the bar: a terminal on it beats losing the port pin
                sch.meta.setdefault("port_on_bar", []).append(net)
        if pinst is None:
            pinst = _place_port(sch, anchor, net, side, blocked, avoid(net), sym=psym, lead=lead)
        if pinst is not None:
            if port_dir.get(net):
                pinst.attrs["n2s_dir"] = port_dir[net]
            pt = Terminal(net, _cell(pinst.pin_xy("t")), "L" if pinst.flipH else "R", ("pin", pinst.id, "t"))
            ts.append(pt)
            return
        if len(ts) == 1:                    # no room for a terminal; a single pin can take a label right away
            lab = _place_label(sch, ts[0], net, blocked, avoid(net))
            if lab is not None:
                ts.append(label_terminal(lab, ts[0], net))
                return
            sch.meta.setdefault("unnamed_ports", []).append(net)
            return
        # multi-pin net: a label on a pin's exit would cut that pin off the net, so name it after routing
        # by hanging a label off a straight run of its routed tree
        post_name.append(net)

    post_name = []
    post_label = []                         # round 6b: wired label pieces named after routing
    standalone = {}
    for net in sorted(port_nets):
        if k_net(net) not in terms or net in label_nets:
            continue
        add_port(net)

    # nets requested as labels: each pin gets its own label -- all-or-nothing, otherwise the
    # net stays a routed wire (a pin without its label would silently drop out of the net)
    for net in sorted(label_nets | bulk_only):
        if k_net(net) not in terms:
            continue
        snapshot = set(blocked)
        new = []
        keep_port = net in port_nets and getattr(rep, "label_port", "drop") == "keep" and rep.ports != "label"
        port_term = None
        if keep_port:                       # round 4: one pin of a labelled port net takes the port terminal
            ts = terms[k_net(net)]
            cls = (port_classes or {}).get(net) or classify_port(net)
            want = (port_sides or {}).get(net)
            if want in ("L", "R"):
                anchor = _outer_pin(ts, want, mirror_anchor)
                side = want
            else:
                if cls == "out":
                    anchor = max(ts, key=lambda t: (t.escape == "R", t.cell[0]))
                else:
                    anchor = min(ts, key=lambda t: (t.escape != "L", t.cell[0]))
                side = anchor.escape if anchor.escape in ("L", "R") else ("R" if cls == "out" else "L")
            psym_ = LIB[PORT_DIR.get(port_dir.get(net), "port")]
            # round 6b (dev audit: a clock drawn as a port on one switch and as a label on its twin, the port inside
            # the drawing): every pin gets a label and the port pin stands alone at the edge, joined by name
            lpe = r3 and rep.label_port_edge
            if want not in ("L", "R") and lpe:
                side = "R" if cls == "out" else "L"
                anchor = _outer_pin(ts, side, mirror_anchor)
            pinst = None
            if lpe:
                pinst = _place_port_edge(sch, anchor, net, side, blocked, avoid(net), sym=psym_, band=10 ** 6)
            elif want in ("L", "R"):        # round 6b (before the dev audit): the plan's edge, wired to one pin
                pinst = _place_port_edge(sch, anchor, net, side, blocked, avoid(net), sym=psym_)
            if pinst is not None:
                if port_dir.get(net):
                    pinst.attrs["n2s_dir"] = port_dir[net]
                if lpe:                     # standalone edge pin joined by name: its pin cell stays blocked (no
                    port_term = (None, pinst)       # other net's wire may pass it; undone with a rollback)
                    blocked.add(_cell(pinst.pin_xy("t")))
                else:                       # label_port_edge off: the plan edge pin is wired to the anchor (43f81de)
                    port_term = (anchor, pinst)
            else:                           # no room at the edge: the round-4 form (port wired to one pin)
                if lpe or want in ("L", "R"):
                    sch.meta.setdefault("port_edge_failed", []).append(net)
                pinst = _place_port(sch, anchor, net, side, blocked, avoid(net), sym=psym_, lead=lead)
                if pinst is not None:
                    if port_dir.get(net):
                        pinst.attrs["n2s_dir"] = port_dir[net]
                    port_term = (anchor, pinst)
        # round 6b (dev audit: label islands, labels on adjacent pins): the net is wired inside each LOCAL piece
        # (pins of one device, neighbouring slots, one branch column) and each piece gets ONE label; a non-port net
        # whose pins form one piece is a wire. Clocks keep a label at every pin (R6.1).
        ts_all = terms[k_net(net)]
        pieces = _label_pieces(ts_all, net, pl, port_classes, c) \
            if r3 and rep.label_pieces and net not in bulk_only else [[t] for t in ts_all]
        anchor_t = port_term[0] if port_term is not None else None
        if len(pieces) == 1 and len(ts_all) > 1 and net not in port_nets:
            blocked.clear()
            blocked.update(snapshot)
            sch.meta.setdefault("label_merged", []).append(net)
            continue
        groups, need = [], 0
        for pc in pieces:
            if anchor_t is not None and any(t is anchor_t for t in pc):
                groups.append((pc, None, None))         # this piece is wired to the port terminal
                continue
            if len(pc) > 1:
                groups.append((pc, None, "post"))       # wired piece: its label hangs off the routed tree
                continue
            need += 1
            lab = _place_label(sch, pc[0], net, blocked, avoid(net))
            if lab is None:
                break
            groups.append((pc, pc[0], lab))
            new.append((pc[0], lab))
        if len(new) < need:
            for _, lab in new:
                sch.insts.pop(lab.id, None)
            if port_term is not None:
                sch.insts.pop(port_term[1].id, None)
            blocked.clear()
            blocked.update(snapshot)
            sch.meta.setdefault("bulk_label_rollbacks" if net in bulk_only else "label_rollbacks", []).append(net)
            if net in port_nets:            # drawn as wire after all: it still needs its port terminal (name)
                add_port(net)
            continue
        if net in bulk_only:
            sch.meta.setdefault("bulk_labels", []).append(net)
        terms.pop(k_net(net))
        i = 0
        for pc, t, lab in groups:
            if lab is None:
                continue
            if lab == "post":
                terms[k_lab(net, i)] = list(pc)
                post_label.append(k_lab(net, i))
            else:
                terms[k_lab(net, i)] = list(pc) + [label_terminal(lab, t, k_lab(net, i))]
            i += 1
        if len(pieces) < len(ts_all):
            sch.meta.setdefault("label_pieces", {})[net] = [len(pc) for pc in pieces]
        if port_term is not None and port_term[0] is None:      # standalone edge pin, joined by name
            sch.meta.setdefault("label_ports_edge", []).append(net)
        elif port_term is not None:         # the anchor pin is wired to the port terminal; labels join by name
            anchor, pinst = port_term
            pt = Terminal(net, _cell(pinst.pin_xy("t")), "L" if pinst.flipH else "R", ("pin", pinst.id, "t"))
            apc = next((pc for pc, _t, _l in groups if _l is None), [anchor])
            terms[k_lab(net, i)] = list(apc) + [pt]
            sch.meta.setdefault("label_ports_kept", []).append(net)

    # round 6b (certificate false alarm RailMissing / PortMissing, dev audit: sc_cmfb vdd/vss): a declared interface
    # pin whose net reaches no device pin (the deck uses vdd! and 0) is drawn as a standalone pin in the interface
    # column at the left edge, so the drawing shows every declared pin by name (the house writer notes them)
    # (Repr.declared_pins; r3 only: False = round 6, the rule search selects with it off)
    declared = [p.name for p in (getattr(getattr(c, "interface", None), "ports", None) or [])] \
        if r3 and getattr(rep, "declared_pins", False) else []
    if r3 and getattr(rep, "declared_pins", False) and not declared:
        declared = list(getattr(c, "ports", None) or [])
    used = {n for d in c.devices for n in d.pins.values()}
    for net in declared:
        if net in used or any(i.role == "port" and (i.net or i.label) == net for i in sch.insts.values()):
            continue
        _place_free_port(sch, net, blocked, LIB[PORT_DIR.get(port_dir.get(net), "port")])

    # ---------------------------------------------------------------- containers (boxes before routing)
    conts, regions = None, None
    if cfg.containers != "off" and (blocks or hierarchy is not None):
        conts = _container_plan(sch, c, _blocks_of(blocks, hierarchy))
        if conts:
            for cb in conts:
                _block_box((cb["box"][0], cb["box"][1], cb["box"][2], cb["box"][1] + CONT_HEADER), blocked)
            if cfg.router.region_cost:
                regions = _regions(conts, c)

    # ---------------------------------------------------------------- route
    allc = [t.cell for ts in terms.values() for t in ts] + list(blocked)
    xs = [c_[0] for c_ in allc]
    ys = [c_[1] for c_ in allc]
    bounds = (min(xs) - 8, min(ys) - 8, max(xs) + 8, max(ys) + 8)
    if "norrr" in cfg.abl and route_kw and "rrr_iters" in route_kw:
        route_kw = dict(route_kw, rrr_iters=0)        # round 2: N2S_ABL=norrr overrode every rrr_iters
    if r3 and rname in ("anchor", "anchor_rrr0", "blind0") and getattr(rep, "junction_gap", False):
        route_kw = {"join_gap": 2, **(route_kw or {})}  # round 6b: junction spacing (an explicit route_kw wins)
    if route_kw and rname not in ("anchor", "anchor_rrr0", "blind0"):
        route_kw = {k: v for k, v in route_kw.items() if k not in ("join_gap", "rrr_pick")}
    if r3 and getattr(rep, "bulk_exit", False) and bulk_terms and rname in ("anchor", "anchor_rrr0", "blind0"):
        lanes = _bulk_exit_lanes(bulk_terms, blocked)
        if lanes:
            route_kw = dict(route_kw or {}, hpen=lanes, hpen_cost=BULK_EXIT_COST)
            sch.meta["bulk_exit"] = len(bulk_terms)
    if r3 and getattr(rep, "outer_band", False) and rname in ("anchor", "anchor_rrr0", "blind0"):
        band = _outer_band(sch)
        if band is not None:
            route_kw = dict(route_kw or {}, band=band, band_cost=OUTER_BAND_COST)
            sch.meta["outer_band"] = list(band)
    ctx = {"route_kw": route_kw, "regions": regions}
    if rname not in ("anchor", "anchor_rrr0", "blind0"):
        ctx["insts"] = sch.insts
    res = ROUTERS[rname](terms, blocked, bounds, reserved, cfg.router, **ctx)
    rt = res.router

    # unroutable leftovers -> net labels on every disconnected piece (connectivity stays exact)
    unresolved = []
    for key, leftovers in res.failed.items():
        net = base_net(key)
        edges = res.net_edges.setdefault(key, set())
        connected = [t for t in terms[key] if t not in leftovers]
        wire_cells = _wire_cells(res)
        # label the routed piece (attached anywhere on its tree)
        if connected:
            lab = _place_label_near(sch, connected, edges, net, blocked, avoid(net) | wire_cells)
            if lab is not None:
                lt0, lab_inst = lab
                if not connect_to_tree(rt, key, lt0, edges, connected):
                    sch.insts.pop(lab_inst.id, None)
        for t in leftovers:
            lab = _place_label(sch, t, net, blocked, avoid(net) | _wire_cells(res))
            if lab is None:
                unresolved.append(net)
                continue
            lt = label_terminal(lab, t, key)
            pe = set()
            ok = connect_to_tree(rt, k_fix(key, t.cell), lt, pe, [t])
            if ok:
                edges.update(pe)
            else:
                sch.insts.pop(lab.id, None)
                unresolved.append(net)
    # port nets without room for a terminal: hang one name label off the routed tree (failed nets are already
    # labeled with their name piece by piece above)
    for net in post_name:
        if k_net(net) in res.failed or k_net(net) not in terms:
            continue
        edges = res.net_edges.setdefault(k_net(net), set())
        lab = _place_label_near(sch, terms[k_net(net)], edges, net, blocked, avoid(net) | _wire_cells(res))
        if lab is not None:
            lt0, lab_inst = lab
            if connect_to_tree(rt, k_net(net), lt0, edges, terms[k_net(net)]):
                continue
            sch.insts.pop(lab_inst.id, None)
        if net in standalone:               # round 6b: the edge pin itself joins the routed tree by a wire
            pinst = standalone[net]
            pt = Terminal(k_net(net), _cell(pinst.pin_xy("t")), "L" if pinst.flipH else "R", ("pin", pinst.id, "t"))
            if connect_to_tree(rt, k_net(net), pt, edges, terms[k_net(net)]):
                terms[k_net(net)].append(pt)
                sch.meta.setdefault("auto_port_wired", []).append(net)
                continue
        sch.meta.setdefault("unnamed_ports", []).append(net)
    for key in post_label:                  # round 6b: one label per wired piece of a labelled net
        if key in res.failed:
            continue
        net_ = base_net(key)
        edges = res.net_edges.setdefault(key, set())
        lab = _place_label_near(sch, terms[key], edges, net_, blocked, avoid(net_) | _wire_cells(res))
        if lab is not None and connect_to_tree(rt, key, lab[0], edges, terms[key]):
            continue
        if lab is not None:
            sch.insts.pop(lab[1].id, None)
        sch.meta.setdefault("label_piece_unnamed", []).append(net_)
        unresolved.append(net_)
    if unresolved:
        sch.meta["unresolved"] = sorted(set(unresolved))

    # ---------------------------------------------------------------- wires + dots
    dot_id = 0
    for key, edges in res.net_edges.items():
        net = base_net(key)
        keep = {t.cell for t in terms.get(key, [])}
        deg = {}
        for a, b in edges:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        joins = {cc for cc, k in deg.items() if k >= 3}
        keep |= joins
        for line in edges_to_polylines(edges, keep):
            pts = [(cx * G, cy * G) for cx, cy in line]
            sch.wires.append(Wire(net=net, pts=pts))
        for j in joins:
            dot_id += 1
            sch.dots[f"dot{dot_id}"] = (j[0] * G, j[1] * G, net)
    sch.meta["route_failed_nets"] = sorted({base_net(k) for k in res.failed})
    sch.meta["label_nets"] = sorted(label_nets)
    sch.meta["placement"] = {"rows": pl.n_rows, "cols": pl.n_cols, "status": pl.status, "solve_time": pl.solve_time}
    sch.meta["route_stats"] = res.stats
    sch.meta["router"] = rname
    sch.meta["g_nr"] = _g_nr(sch, c)

    # ---------------------------------------------------------------- containers (hports after routing)
    if conts:
        _emit_containers(sch, conts)
    elif cfg.containers != "off" and (blocks or hierarchy is not None):
        sch.meta.setdefault("containers_skipped", "no_container_blocks")

    # ---------------------------------------------------------------- text blocks outside the routed area
    if cfg.text_policy == "dl" or rs.legend:
        _text_blocks(sch, c, cfg, rs, plan)
    if cfg.profile == "r3":
        _refine_device_text(sch)
    return sch


# ============================================================================================ bulk exit
BULK_EXIT_STUB = 2         # free horizontal cells beyond a bulk pin before the lane cost starts
BULK_EXIT_BAND = 2         # rows above / below the pin row where the bulk's OWN net also pays (no parallel jog)
BULK_EXIT_COST = 6.0       # per horizontal step in the lane (cost only: never blocks)


OUTER_BAND_COST = 2.0       # per routing step beyond the rails (cost only: never blocks)


def _outer_band(sch):
    """Round 6b v3: (top, bottom) grid rows of the drawing's frame - the highest supply glyph or device body and the
    lowest ground glyph or device body, the frame of the checker's 'beyond_rails' finding. Rows strictly outside it
    cost every routed net per step. None without a device or a rail glyph."""
    dev = [i for i in sch.insts.values() if i.role == "device"]
    if not dev:
        return None
    tops = [i.y for i in sch.insts.values() if str(i.role).startswith("vdd")]
    bots = [i.y + i.sym.h for i in sch.insts.values() if str(i.role).startswith(("gnd", "vneg"))]
    ytop = min(tops + [i.y for i in dev]) if tops else None
    ybot = max(bots + [i.y + i.sym.h for i in dev]) if bots else None
    if ytop is None and ybot is None:
        return None
    return (int(ytop // G) if ytop is not None else None, int(-(-ybot // G)) if ybot is not None else None)


def _bulk_exit_lanes(bulk_terms, blocked) -> dict:
    """Round 6b (bulk audit, ag_1049 net43 / ag_642 M5): the bulk pin of a 4-terminal MOS sits on its gate row, so a
    bulk wire that keeps going sideways continues the gate line through the transistor (VIN1 -> M22 -> M23 -> VIN2).
    Lane = the cells beyond a BULK_EXIT_STUB-cell stub on the bulk side, up to the first blocked cell: on the pin row
    every net pays (a wire there reads as the gate line), on the BULK_EXIT_BAND rows around it the bulk's own net pays
    (else it jogs one row and runs parallel). {cell: {net | '*'}} for route.Router(hpen=...)."""
    lanes = {}
    for t, net in bulk_terms:
        dx = 1 if t.escape == "R" else -1
        x, y = t.cell
        for j in range(-BULK_EXIT_BAND, BULK_EXIT_BAND + 1):
            for k in range(BULK_EXIT_STUB + 1, 80):
                cc = (x + dx * k, y + j)
                if cc in blocked:
                    break
                lanes.setdefault(cc, set()).add("*" if j == 0 else base_net(net))
    return lanes


# ============================================================================================ routed / free rails
def _place_routed_rails(sch, c, rs, terms, k_net, blocked, avoid, nid):
    """One glyph per rail net with pins: supply glyphs above the drawing, ground / negative / body glyphs below it,
    at the x-median of the net's pins (nearest free spot along the row); the glyph is labelled with its net name
    (or the railspec text) and joins the net's terminals."""
    dev = [i for i in sch.insts.values() if i.role == "device"]
    if not dev:
        return nid
    top = min(i.y for i in dev) - 60
    bot = max(i.y + i.sym.h for i in dev) + 40
    for net in sorted(rs.glyph_of):
        key = k_net(net)
        if key not in terms:
            continue
        nid += 1
        sym = LIB[rs.glyph_of[net]]
        text = rs.text_of.get(net, net) if rs.mode == "railspec" else net
        xs = sorted(t.cell[0] * G for t in terms[key])
        xm = xs[len(xs) // 2]
        y0 = top - sym.h if sym.name == "vdd" else bot
        for k in range(0, 40):
            dx = ((k + 1) // 2) * 20 * (1 if k % 2 else -1)
            x0 = xm + dx - 10
            inst = Inst(id=f"rail{nid}", sym=sym, x=x0, y=y0, role=sym.name, net=net, label=text)
            lb = _label_box(inst)
            if _free(inst.bbox(), avoid(net)) and (not lb or _free(lb, avoid(net))):
                sch.add(inst)
                _block_inst(inst, blocked)
                if lb:
                    _block_box(lb, blocked)
                rp = inst.pin_xy("t")
                blocked.discard(_cell(rp))
                esc = "D" if sym.name == "vdd" else "U"
                terms[key].append(Terminal(key, _cell(rp), esc, ("pin", inst.id, "t")))
                break
    return nid


def _wire_cells(res):
    out = set()
    for edges in res.net_edges.values():
        for a, b in edges:
            out.add(a)
            out.add(b)
    return out


def _block_inst(inst: Inst, blocked: set):
    x0, y0, x1, y1 = inst.bbox()
    for cx in range(x0 // G, x1 // G + 1):
        for cy in range(y0 // G, y1 // G + 1):
            blocked.add((cx, cy))


def _block_box(box, blocked, *, lattice=False):
    x0, y0, x1, y1 = box
    # A label can start a few pixels beyond a pin's lattice column.  Flooring
    # that boundary blocks the pin's escape path even though no text covers it.
    xmin = math.ceil(x0 / G) if lattice else int(x0) // G
    ymin = math.ceil(y0 / G) if lattice else int(y0) // G
    for cx in range(xmin, int(x1) // G + 1):
        for cy in range(ymin, int(y1) // G + 1):
            blocked.add((cx, cy))


def _g3():
    """(char width, line height) factors of the verifier's text estimator (display.CHAR_W / LINE_H, x font size)."""
    from . import display
    return float(getattr(display, "CHAR_W", 0.6)), float(getattr(display, "LINE_H", 1.2))


def _hang_passives(sch, pl, by_name):
    """Round 6b (Repr.passive_hang; dev audit ag_389: a sampling cap top-aligned in its row while the switch's line is
    30 px lower, so the signal line climbs to the cap and drops again): a vertical two-terminal whose UPPER pin's net
    is on a horizontal-escape pin of a horizontal device ('_h' symbols: switches, passives) in the same plan row hangs
    one grid cell below that line; the line then passes straight over it and joins it with a T."""
    insts = [i for i in sch.insts.values() if i.role == "device" and i.dev in by_name]
    lines = {}                              # (row, net) -> [(x, y)] of horizontal-escape pins of '_h' devices
    for i in insts:
        if not i.sym.name.endswith(("_h", "_h_k", "_h_plus")):
            continue
        for sr, dr in i.pin_map.items():
            if _escape(i, sr) in ("L", "R"):
                lines.setdefault((pl.row.get(i.dev), by_name[i.dev].pins.get(dr)), []).append(i.pin_xy(sr))
    for i in insts:
        if not i.sym.name.endswith(("_v", "_v_k", "_v_plus")) or len(i.sym.pins) != 2:
            continue
        pins = {sr: i.pin_xy(sr) for sr in i.pin_map}
        up = min(pins, key=lambda sr: pins[sr][1])
        net = by_name[i.dev].pins.get(i.pin_map[up])
        cand = lines.get((pl.row.get(i.dev), net))
        if not cand:
            continue
        ux = pins[up][0]
        ly = min(cand, key=lambda p: (abs(p[0] - ux), p[1]))[1]
        if pins[up][1] < ly + G:
            i.y += ly + G - pins[up][1]
            sch.meta.setdefault("hung_passives", []).append(i.dev)


def _compact_columns(sch, pl, px):
    """Round 6b: column centres from the columns' own extents instead of one uniform pitch.

    The slot pitch is sized for the widest text of the circuit (text_pitch) and every column, and every empty column
    of a plan, used it. Here each column's left/right extent around its centre line (symbol bodies and device text)
    is measured; neighbouring columns are spaced extent + wire channel + extent, an empty column becomes a narrower
    routing channel, and the spacing is made palindromic between the two devices of every same-row pair that the
    placement mirrors (pl.sym_pairs / pl.symmetry_enforced), so mirror axes stay axes. Column order, rows and every
    device's offset from its column centre are unchanged; larger ladder rungs (px) widen the channel."""
    devs = [i for i in sch.insts.values() if i.role == "device" and i.dev in pl.col]
    if not devs:
        return
    ncol = max(pl.col[i.dev] for i in devs) + 1
    old_xc = [OX + k * px for k in range(ncol)]
    L, R, occ = [0.0] * ncol, [0.0] * ncol, [False] * ncol
    for i in devs:
        k = pl.col[i.dev]
        x0, x1 = i.x, i.x + i.sym.w
        lb = _label_box(i)
        if lb:
            x0, x1 = min(x0, lb[0]), max(x1, lb[2])
        L[k], R[k], occ[k] = max(L[k], old_xc[k] - x0), max(R[k], x1 - old_xc[k]), True
    ch = max(20, px - 140)                         # wire room between two device columns (px 160 -> 20)
    gap = []
    for k in range(ncol - 1):
        if occ[k] and occ[k + 1]:
            d = R[k] + ch + L[k + 1]
        else:                                      # an empty plan column: a routing channel, not a device slot
            d = (R[k] if occ[k] else 0) + max(40, ch) + (L[k + 1] if occ[k + 1] else 0)
        # compaction only ever narrows a gap: the uniform pitch is what routes today (dev: extents + a channel
        # were wider than the pitch for MOS columns with text on both sides)
        gap.append(min(px, max(60, math.ceil(d / G) * G)))
    pairs = []
    for a, b in list(getattr(pl, "sym_pairs", None) or []) + list(getattr(pl, "symmetry_enforced", None) or []):
        if a in pl.col and b in pl.col and pl.row.get(a) == pl.row.get(b) and pl.col[a] != pl.col[b]:
            pairs.append(tuple(sorted((pl.col[a], pl.col[b]))))
    for _ in range(4):                             # palindromic gaps between mirrored columns (max-closure)
        changed = False
        for ca, cb in sorted(set(pairs)):
            for j in range(ca, cb):
                m = cb - 1 - (j - ca)
                g = max(gap[j], gap[m])
                if gap[j] != g or gap[m] != g:
                    gap[j], gap[m], changed = g, g, True
        if not changed:
            break
    new_xc = [OX]
    for g in gap:
        new_xc.append(new_xc[-1] + g)
    for i in devs:
        i.x += new_xc[pl.col[i.dev]] - old_xc[pl.col[i.dev]]
    sch.meta["compact_columns"] = {"pitch": px, "channel": ch, "gaps": gap, "mirrored": sorted(set(pairs)),
                                   "width_uniform": old_xc[-1] - OX, "width": new_xc[-1] - OX}


RAIL_ROOM = 50          # rail / label stub below or above a pin: stub + glyph + glyph text + margin


def _compact_rows(sch, pl, py, py_base, c, label_nets):
    """Round 6b (dev audit: tall stacks, empty bands): row tops from the rows' own vertical extents instead of one
    uniform pitch, as _compact_columns does for columns. Each row's extent below its top line (bodies, device text,
    rail glyphs / label stubs on pins that escape down) and the next row's extent above its top line are spaced
    extent + wire channel + extent (channel from the ladder rung, not from the text-inflated pitch); a rail glyph
    only has to clear devices that overlap it in x; an empty plan row becomes a narrow channel. Gaps only shrink, and
    they are palindromic across pairs drawn one above the other (the horizontal axis stays an axis)."""
    devs = [i for i in sch.insts.values() if i.role == "device" and i.dev in pl.row]
    if not devs:
        return
    pins = {d.name: d.pins for d in c.devices}
    nrow = max(pl.row[i.dev] for i in devs) + 1
    old_top = [OY + r * py for r in range(nrow)]
    ext = []          # (row, x0, x1, up, down, up_rail, down_rail)
    for i in devs:
        r = pl.row[i.dev]
        x0, y0, x1, y1 = i.x, i.y, i.x + i.sym.w, i.y + i.sym.h
        lb = _label_box(i)
        if lb:
            x0, y0, x1, y1 = min(x0, lb[0]), min(y0, lb[1]), max(x1, lb[2]), max(y1, lb[3])
        ry0, ry1 = y0, y1
        for srole, drole in (i.pin_map or {}).items():
            net = (pins.get(i.dev) or {}).get(drole)
            if net is None or not (is_ground(net) or is_supply(net) or net in label_nets):
                continue
            e = _escape(i, srole)
            pyy = i.pin_xy(srole)[1]
            if e == "D":
                ry1 = max(ry1, pyy + RAIL_ROOM)
            elif e == "U":
                ry0 = min(ry0, pyy - RAIL_ROOM)
        t = old_top[r]
        ext.append((r, x0, x1, t - y0, y1 - t, t - ry0, ry1 - t))
    chy = max(40, py_base - 100)
    gaps = []
    for r in range(nrow - 1):
        A = [e for e in ext if e[0] == r]
        B = [e for e in ext if e[0] == r + 1]
        need = max([e[4] for e in A], default=0) + chy + max([e[3] for e in B], default=0)
        for a in A:
            for b in B:
                if a[1] < b[2] + 10 and b[1] < a[2] + 10:
                    need = max(need, a[6] + b[3] + 10, a[4] + b[5] + 10)
        gaps.append(min(py, max(60, math.ceil(need / G) * G)))
    pairs = []
    for a, b in list(getattr(pl, "sym_pairs", None) or []):
        if a in pl.row and b in pl.row and pl.row[a] != pl.row[b]:
            pairs.append(tuple(sorted((pl.row[a], pl.row[b]))))
    for _ in range(6):
        changed = False
        for ra, rb in sorted(set(pairs)):
            for j in range(ra, rb):
                m = rb - 1 - (j - ra)
                g = max(gaps[j], gaps[m])
                if gaps[j] != g or gaps[m] != g:
                    gaps[j], gaps[m], changed = g, g, True
        if not changed:
            break
    new_top = [OY]
    for g in gaps:
        new_top.append(new_top[-1] + g)
    for i in devs:
        i.y += new_top[pl.row[i.dev]] - old_top[pl.row[i.dev]]
    sch.meta["compact_rows"] = {"gaps": gaps, "channel": chy, "height_uniform": old_top[-1] - OY,
                                "height": new_top[-1] - OY}


def _expand_for_text(sch, pl, px, py):
    """Fit opposing text before routing, preserving rows, order and symmetry axes.

    The old p90 pitch allowed space for one label, but two adjacent transistors
    can face their labels toward each other. Compute only the extra grid pitch
    required by actual conflicting bodies/text, capped at one original pitch.
    All device coordinates undergo the same affine row/column map, so protected
    mirrors and functional order survive. No text/parameter or wire is removed.
    """
    devices = [i for i in sch.insts.values() if i.role == "device"]
    dx = dy = 0.0
    conflicts = []
    for ai, a in enumerate(devices):
        for b in devices[ai + 1:]:
            for ba in (a.bbox(), _label_box(a)):
                for bb in (b.bbox(), _label_box(b)):
                    if ba is None or bb is None:
                        continue
                    if min(ba[2], bb[2]) + 6 <= max(ba[0], bb[0]) or min(ba[3], bb[3]) + 6 <= max(ba[1], bb[1]):
                        continue
                    dc, dr = pl.col[b.dev] - pl.col[a.dev], pl.row[b.dev] - pl.row[a.dev]
                    if dc:
                        left, right = (ba, bb) if dc > 0 else (bb, ba)
                        dx = max(dx, (left[2] + 6 - right[0]) / abs(dc))
                    elif dr:
                        upper, lower = (ba, bb) if dr > 0 else (bb, ba)
                        dy = max(dy, (upper[3] + 6 - lower[1]) / abs(dr))
                    conflicts.append((a.dev, b.dev))
    dx = min(px, max(0, math.ceil(dx / G) * G))
    dy = min(py, max(0, math.ceil(dy / G) * G))
    for inst in devices:
        inst.x += pl.col[inst.dev] * dx
        inst.y += pl.row[inst.dev] * dy
    sch.meta["text_clearance"] = {"extra_x_pitch": dx, "extra_y_pitch": dy,
                                  "conflicting_pairs": sorted(set(conflicts)), "gap": 6,
                                  "cap_x": px, "cap_y": py}


def _rail_text_clear(inst, sch):
    """A new rail body must not make existing device text ambiguously owned.

    Uses the original G4 margin without relaxing it; move the glyph instead.
    """
    from .display import rect_distance, OWN_MARGIN_PX
    for dev in sch.insts.values():
        if dev.role != "device" or not (lb := _label_box(dev)):
            continue
        if rect_distance(lb, inst.bbox()) - rect_distance(lb, dev.bbox()) < OWN_MARGIN_PX:
            return False
    return True


def _refine_device_text(sch):
    """One bounded, geometry-checked text-only repair pass after routing.

    Padding all wire obstacles also blocks legitimate MOS terminal escapes.
    Instead, try vertical text offsets up to 12 px without moving any terminal,
    wire, dot or device. Accept only a strict improvement under unchanged G1-G6,
    counting all scene text so a repair cannot transfer a collision to a port.
    """
    from dataclasses import replace
    from .display import check_lines, scene_from_drawio, visual_diagnostics
    from .drawio import to_drawio
    scene = scene_from_drawio(to_drawio(sch, writer="object"))
    checks = check_lines(scene)
    def score(cs):
        d = visual_diagnostics(cs)
        return d["visual_severe"], d["visual_severe"] + d["visual_warnings"]
    current = score(checks)
    changes = []
    for iid in sorted(sch.insts):
        inst = sch.insts[iid]
        if inst.role != "device" or "\n" not in inst.label or not any(x.reasons for x in checks.get(iid, [])):
            continue
        if inst.sym.name in CELL_NAMES_SIDE and not _GEOM_R6:
            continue                        # cell text stays where the house writer draws it (n2s_label_dy ignored)
        cell = next((t for t in scene.texts if t.id == iid), None)
        if cell is None:
            continue
        best = (current, 0, scene, checks)
        for dy in (-2, 2, -4, 4, -6, 6, -8, 8, -10, 10, -12, 12):
            trial_cell = replace(cell, offset=(cell.offset[0], cell.offset[1] + dy))
            trial = replace(scene, texts=[trial_cell if t.id == iid else t for t in scene.texts])
            checked = check_lines(trial)
            # A lower aggregate count can still transfer a collision to an
            # otherwise readable port, annotation or another device. Bodies and
            # those text cells do not move, so they must acquire no new failure.
            if any(not set(line.reasons).issubset(checks[cid][line.index].reasons)
                   for cid, lines in checked.items() if cid != iid for line in lines):
                continue
            s = score(checked)
            if s < best[0]:
                best = (s, dy, trial, checked)
                if s == (0, 0):
                    break
        if best[1]:
            inst.attrs["n2s_label_dy"] = str(float(inst.attrs.get("n2s_label_dy", 0)) + best[1])
            changes.append({"cell": iid, "dy": best[1], "before": current, "after": best[0]})
            current, _, scene, checks = best
    sch.meta["text_refinement"] = {"max_shift": 12, "changes": changes, "final_score": current,
                                    "wire_geometry_changed": False}


def _multiline_box(inst: Inst, lines):
    """Text block of multi-line device text under the G3 estimator at DEVICE_FONT_PX, placed as label_style() makes
    draw.io place it: transistors top-anchored opposite the gate (4-terminal MOS: below the bulk exit), vertical
    two-terminals and sources centred on the side selected by flipH, horizontal passives and boxes above the symbol."""
    cw, lh = _g3()
    tw = max(len(s) for s in lines) * cw * DEVICE_FONT_PX
    th = len(lines) * lh * DEVICE_FONT_PX
    nm = inst.sym.name
    if nm.startswith(("nmos", "pmos", "npn", "pnp")):
        top = inst.y + 22 + (LABEL_DY_4T if nm in MOS_4T else 0)
        if inst.flipH:
            return (inst.x - TEXT_GAP - tw, top, inst.x - TEXT_GAP, top + th)
        return (inst.x + inst.sym.w + TEXT_GAP, top, inst.x + inst.sym.w + TEXT_GAP + tw, top + th)
    if nm.startswith("sub_") and nm in CELL_NAMES_SIDE:
        # round 6: outer top corner - no pin escapes there (top pins leave upwards inside the box width, side pins
        # leave sideways below the top edge); centred beside the box the text blocked the output pin's escape.
        # Round 6b reaches this only under round6_text_geometry (otherwise _label_box uses _cell_text_box)
        if inst.flipH:
            return (inst.x - 2 - tw, inst.y - 2 - th, inst.x - 2, inst.y - 2)
        return (inst.x + inst.sym.w + 2, inst.y - 2 - th, inst.x + inst.sym.w + 2 + tw, inst.y - 2)
    if nm.endswith(("_v", "_v_k", "_v_plus")) or nm in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        cy = inst.y + inst.sym.h / 2
        if inst.flipH:
            return (inst.x - TEXT_GAP - tw, cy - th / 2, inst.x - TEXT_GAP, cy + th / 2)
        return (inst.x + inst.sym.w + TEXT_GAP, cy - th / 2, inst.x + inst.sym.w + TEXT_GAP + tw, cy + th / 2)
    cx = inst.x + inst.sym.w / 2
    return (cx - tw / 2, inst.y - TEXT_GAP - th, cx + tw / 2, inst.y - TEXT_GAP)


def label_style(inst: Inst):
    """(draw.io label style fragment, (dx, dy) label offset) that places a multi-line device text exactly in
    _label_box(inst) under display.line_boxes; None = keep the round-2 label style (one-line text). For the
    <object> writer (WP-D)."""
    if inst.role != "device" or not inst.label or "\n" not in inst.label:
        return None
    nm = inst.sym.name
    if nm in CELL_NAMES_SIDE and not _GEOM_R6:
        # round 6b: from the corner where the xschem house writer draws the cell's text (_cell_text_box), downward;
        # n2s_label_dy is ignored as by the house writer
        (_, ny), _ = cell_text_xy(inst.sym)
        side = "labelPosition=left;align=right;" if inst.flipH else "labelPosition=right;align=left;"
        return side + "verticalLabelPosition=middle;verticalAlign=top;spacing=4;", (0, ny - 4)
    if nm.startswith(("nmos", "pmos", "npn", "pnp")):
        side = "labelPosition=left;align=right;" if inst.flipH else "labelPosition=right;align=left;"
        # the text block starts at y+22 (_multiline_box): draw.io adds `spacing` above a top-aligned label
        dy = 22 - TEXT_GAP + (LABEL_DY_4T if nm in MOS_4T else 0)
        return side + f"verticalLabelPosition=middle;verticalAlign=top;spacing={TEXT_GAP};", (0, dy + float(inst.attrs.get("n2s_label_dy", 0)))
    if nm.startswith("sub_") and nm in CELL_NAMES_SIDE:          # outer top corner, see _multiline_box
        side = "labelPosition=left;align=right;" if inst.flipH else "labelPosition=right;align=left;"
        return side + "verticalLabelPosition=top;verticalAlign=bottom;spacing=2;", (0, float(inst.attrs.get("n2s_label_dy", 0)))
    if nm.endswith(("_v", "_v_k", "_v_plus")) or nm in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        side = "labelPosition=left;align=right;" if inst.flipH else "labelPosition=right;align=left;"
        return side + f"verticalLabelPosition=middle;verticalAlign=middle;spacing={TEXT_GAP};", (0, float(inst.attrs.get("n2s_label_dy", 0)))
    return f"labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing={TEXT_GAP};", (0, float(inst.attrs.get("n2s_label_dy", 0)))


def _cell_text_box(inst: Inst, lines):
    """Round 6b: text box of a registered cell / black-box symbol where the xschem house writer draws its text - the
    instance name (size 0.26) over the cell name (0.2) at cell_text_xy (beside the body's upper part for amplifier
    shapes, above the outer corner for box cells), whatever the label's line count; the writer ignores n2s_label_dy.
    Round 6 reserved one line beside the body (or the top corner for multi-line text) while the writer drew both lines
    elsewhere, so wires ran through 'OPAMP_SE'. A multi-line draw.io copy starts at the same corner (label_style), so
    the box also covers its lines."""
    cw, lh = _g3()
    cell = str(getattr(inst.sym, "cell", "") or "")
    tw2 = max(len(lines[0]) * cw * 0.26 * 48, len(cell) * cw * 0.2 * 48) + 2
    (_, ny), _ = cell_text_xy(inst.sym)
    y0, y1 = inst.y + ny - 3, inst.y + ny + 29      # the drawn text spans 26 units; 3 units of white
    if len(lines) > 1:
        tw2 = max(tw2, max(len(s_) for s_ in lines) * cw * DEVICE_FONT_PX)
        y1 = max(y1, inst.y + ny + len(lines) * lh * DEVICE_FONT_PX)
    if inst.flipH:
        return (inst.x - 4 - tw2, y0, inst.x - 4, y1)
    return (inst.x + inst.sym.w + 4, y0, inst.x + inst.sym.w + 4 + tw2, y1)


def _label_box(inst: Inst):
    """Approximate text box of the instance label (must match drawio emission). One-line boxes are the round-2 boxes;
    multi-line device text ('\\n'-separated, round 3) uses the verifier's estimator (_multiline_box)."""
    if not inst.label or inst.role in ("netlabel", "dot") or inst.role in TEXT_ROLES:
        return None
    lines = inst.label.split("\n")
    if inst.role == "device" and inst.sym.name in CELL_NAMES_SIDE and not _GEOM_R6:
        return _cell_text_box(inst, lines)          # one box whatever the line count (review round 6b)
    if len(lines) > 1 and inst.role == "device":
        b = _multiline_box(inst, lines)
        dy = float(inst.attrs.get("n2s_label_dy", 0))
        return b[0], b[1]+dy, b[2], b[3]+dy
    tw = CHAR_W * max(len(s) for s in lines) + 4
    if inst.role == "device":
        nm = inst.sym.name
        if nm.startswith(("nmos", "pmos", "npn", "pnp")):
            # opposite the gate; 4-terminal MOS: below the bulk pin so the bulk exit stays free
            dy = LABEL_DY_4T if nm in MOS_4T else 0
            g = TEXT_GAP
            if inst.flipH:
                return (inst.x - g - 2 - tw, inst.y + 22 + dy, inst.x - g, inst.y + 38 + dy)
            return (inst.x + inst.sym.w + g, inst.y + 22 + dy, inst.x + inst.sym.w + g + 2 + tw, inst.y + 38 + dy)
        if nm.endswith(("_v", "_v_k", "_v_plus")) or nm in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
            # round 6b: mirrored with flipH like the multi-line box (the house writer draws the text of a flipped
            # instance on the left; the router had kept the right side free and ran wires through the text)
            g = TEXT_GAP
            if inst.flipH and not _GEOM_R6:
                return (inst.x - g - 2 - tw, inst.y + 22, inst.x - g, inst.y + 38)
            return (inst.x + inst.sym.w + g, inst.y + 22, inst.x + inst.sym.w + g + 2 + tw, inst.y + 38)
        if nm in CELL_NAMES_SIDE and _GEOM_R6:
            if inst.flipH:
                return (inst.x - 4 - tw, inst.y + 2, inst.x - 2, inst.y + 18)
            return (inst.x + inst.sym.w + 2, inst.y + 2, inst.x + inst.sym.w + 4 + tw, inst.y + 18)
        if nm.endswith(("_h", "_h_k", "_h_plus")) or nm.startswith(("sub_", "gbox_")):
            cx = inst.x + inst.sym.w / 2            # round 6b: TEXT_GAP above the plates / body (was 2)
            return (cx - tw / 2, inst.y - 14 - TEXT_GAP, cx + tw / 2, inst.y - TEXT_GAP)
    if inst.role == "vdd":
        cx = inst.x + inst.sym.w / 2
        return (cx - tw / 2, inst.y - 14, cx + tw / 2, inst.y + 2)
    if inst.role in ("gnd", "vneg", "body") and inst.label:
        cx = inst.x + inst.sym.w / 2
        return (cx - tw / 2, inst.y + inst.sym.h, cx + tw / 2, inst.y + inst.sym.h + 14)
    if inst.role == "port":
        if inst.flipH:
            return (inst.x + inst.sym.w + 2, inst.y - 4, inst.x + inst.sym.w + 4 + tw, inst.y + 14)
        return (inst.x - 4 - tw, inst.y - 4, inst.x - 2, inst.y + 14)
    return None


def text_lines(inst: Inst):
    """[(x, y, text, anchor)] baseline positions of every visible text line of an instance (render.py and writers:
    one text element per line, inside _label_box / the text-block box)."""
    if not inst.label:
        return []
    lines = inst.label.split("\n")
    cw, lh = _g3()
    if inst.role in TEXT_ROLES:
        step = lh * BLOCK_FONT_PX
        return [(inst.x + BLOCK_PAD, inst.y + BLOCK_PAD + 0.85 * step + step * i, s, "start") for i, s in enumerate(lines)]
    lb = _label_box(inst)
    if lb is None:
        return []
    nm = inst.sym.name
    if inst.role == "device" and (nm.endswith(("_h", "_h_k", "_h_plus")) or nm.startswith(("sub_", "gbox_"))) and \
            nm not in CELL_NAMES_SIDE:
        anchor, tx = "middle", (lb[0] + lb[2]) / 2
    elif inst.role in ("vdd", "gnd", "vneg", "body"):
        anchor, tx = "middle", (lb[0] + lb[2]) / 2
    elif (inst.role == "device" and inst.flipH) or (inst.role == "port" and not inst.flipH):
        anchor, tx = "end", lb[2]
    else:
        anchor, tx = "start", lb[0] + 2
    if len(lines) == 1:
        return [(tx, (lb[1] + lb[3]) / 2 + 4, lines[0], anchor)]
    if anchor == "start":
        tx = lb[0]
    step = lh * DEVICE_FONT_PX
    return [(tx, lb[1] + 0.85 * step + step * i, s, anchor) for i, s in enumerate(lines)]


def _free(box, blocked):
    x0, y0, x1, y1 = box
    for cx in range(int(x0) // G, int(x1) // G + 1):
        for cy in range(int(y0) // G, int(y1) // G + 1):
            if (cx, cy) in blocked:
                return False
    return True


def _stub_free(t: Terminal, dist, avoid):
    ex, ey = DIRS[t.escape]
    return all((t.cell[0] + ex * k, t.cell[1] + ey * k) not in avoid for k in range(1, dist // G + 1))


def _textless_rail(sym, net, rails, named, text) -> bool:
    """Would _place_rail draw this rail's glyph without text (the default ground '0')?"""
    from .netlist import is_ground_by_name
    if text is not None:
        return not (named and not text) and not text
    return sym.name == "gnd" and not named and len(rails["gnd"]) <= 1 and is_ground_by_name(net)


RAIL_JOIN_STUB = 30        # round 6b: stub (units) of a glyph that an inverted sibling rail pin joins


def _rail_inverted(glyph: str, t: Terminal) -> bool:
    """A rail pin facing away from its glyph: a supply pin escaping down / a ground pin escaping up (_place_rail)."""
    return (glyph == "vdd" and t.escape == "D") or (glyph == "gnd" and t.escape == "U")


def _place_rail(sch, t: Terminal, sym: Symbol, net, nid, blocked, rails, avoid, ring=True, named=False, text=None,
                stub=True, min_dist=0):
    """Local rail glyph for terminal t. text=None: the round-2 text rule; else the railspec text (may be '').
    stub=False skips the straight-stub positions (representation 'free'); min_dist (round 6b) = shortest stub."""
    px, py = t.cell[0] * G, t.cell[1] * G
    ex, ey = DIRS[t.escape]
    if text is None:
        from .netlist import is_ground_by_name
        show_label = named or sym.name == "vdd" or (sym.name == "gnd" and (len(rails["gnd"]) > 1 or not is_ground_by_name(net)))
        label = net if show_label else ""
    else:
        label = net if (named and not text) else text
    # round 6: a supply glyph connects at its bottom and a ground glyph at its top; on a pin that points the other way
    # (a vdd pin facing down, e.g. the second terminal of a dummy tied to vdd at both ends) the stub glyph would face
    # away from its pin and the wire would have to wrap around it -> no stub; label at the pin or a glyph nearby
    inverted = (sym.name == "vdd" and t.escape == "D") or (sym.name == "gnd" and t.escape == "U")
    for dist in (tuple(x for x in (10, 20, 30, 40, 60) if x >= min_dist) if stub and not inverted else ()):
        sx, sy = px + ex * dist, py + ey * dist          # where the stub ends
        if sym.name == "vdd":
            x0, y0 = sx - 10, sy - 20 - (0 if t.escape == "U" else 10)
        else:
            x0, y0 = sx - 10, sy + (0 if t.escape == "D" else 10)
        inst = Inst(id=f"rail{nid}", sym=sym, x=x0, y=y0, role=sym.name, net=net, label=label)
        box = (x0, y0, x0 + sym.w, y0 + sym.h)
        lb = _label_box(inst)
        if (not _free(box, avoid) or (lb and not _free(lb, avoid)) or not _stub_free(t, dist, avoid)
                or (sch.meta.get("profile") == "r3" and not _rail_text_clear(inst, sch))):
            continue
        return _commit_rail(sch, inst, lb, blocked, net, nid, sym)
    if not ring:
        return None
    # fallback: nearest free spot around the pin (the router draws the connection)
    esc = "D" if sym.name == "vdd" else "U"
    ax, ay = DIRS[esc]
    for r in range(2, 9):
        ring = [(dx, dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if max(abs(dx), abs(dy)) == r]
        ring.sort(key=lambda d: (abs(d[0]) + abs(d[1]), d))
        for dx, dy in ring:
            sx, sy = (t.cell[0] + dx) * G, (t.cell[1] + dy) * G     # rail pin location
            if sym.name == "vdd":
                x0, y0 = sx - 10, sy - 20
            else:
                x0, y0 = sx - 10, sy
            inst = Inst(id=f"rail{nid}", sym=sym, x=x0, y=y0, role=sym.name, net=net, label=label)
            box = (x0, y0, x0 + sym.w, y0 + sym.h)
            lb = _label_box(inst)
            acc = (sx // G + ax, sy // G + ay)
            if (_free(box, avoid) and (not lb or _free(lb, avoid)) and acc not in avoid
                    and (sch.meta.get("profile") != "r3" or _rail_text_clear(inst, sch))):
                return _commit_rail(sch, inst, lb, blocked, net, nid, sym)
    return None


def _commit_rail(sch, inst, lb, blocked, net, nid, sym):
    sch.add(inst)
    _block_inst(inst, blocked)
    if lb:
        _block_box(lb, blocked)
    rp = inst.pin_xy("t")
    blocked.discard(_cell(rp))
    esc = "D" if sym.name == "vdd" else "U"
    return inst, Terminal(f"{net}#{nid}", _cell(rp), esc, ("pin", inst.id, "t"))


def _bar_corridors(ts, blocked) -> set:
    """Grid cells of the straight runs a net needs between two of its pins on one row that face each other (the left
    pin exits right, the right pin exits left) when every cell in between is still free: the gate bar of a mirrored
    pair is the typical case. A port terminal or its text placed there forces the wire to detour around it."""
    rows = {}
    for t in ts:
        if t.escape in ("L", "R"):
            rows.setdefault(t.cell[1], []).append(t)
    cells = set()
    for y, row in rows.items():
        row.sort(key=lambda t: t.cell[0])
        for a, b in zip(row, row[1:]):
            if a.escape == "R" and b.escape == "L" and b.cell[0] - a.cell[0] > 1:
                run = {(x, y) for x in range(a.cell[0] + 1, b.cell[0])}
                if not run & blocked:
                    cells |= run
    return cells


def _outer_pin(ts, side, mirror=True):
    """The anchor pin of a port on `side`: the outermost pin; on ties the topmost on BOTH sides (round 6b,
    Repr.port_anchor_mirror: mirror nets such as voutn / voutp tap mirrored pins). mirror=False = round 6 (left:
    topmost, right: bottommost)."""
    if side == "L":
        return min(ts, key=lambda t: (t.cell[0], t.cell[1]))
    return max(ts, key=lambda t: (t.cell[0], -t.cell[1]) if mirror else (t.cell[0], t.cell[1]))


def _lead_dy(anchor: Terminal, pin_col, avoid, kmax=5):
    """Round 6b (Repr.port_lead_level; dev audit: U / Z bumps on port wires): for an anchor pin that leaves
    vertically (drain, collector, capacitor plate), the port height dy (px from the pin) of the first level along the
    pin's lead, 1..kmax cells out, whose straight horizontal run from the port pin (column pin_col, exclusive) to the
    lead (inclusive) and the lead itself up to that level are free: the router then draws one straight run ending in
    an L or a T on the lead. None for a horizontal escape (the pin's own height is straight) or no free level."""
    ex, ey = DIRS[anchor.escape]
    if ey == 0:
        return None
    ax, ay = anchor.cell
    run = range(pin_col + 1, ax + 1) if pin_col < ax else range(ax, pin_col)
    for k in range(1, kmax + 1):
        yy = ay + ey * k
        if (ax, yy) in avoid:                       # the lead itself is cut here: no straight level further out
            return None
        if all((x, yy) not in avoid for x in run):
            return ey * k * G
    return None


def _place_port(sch, anchor: Terminal, net, side, blocked, avoid, sym=None, lead=False):
    sym = sym or LIB["port"]
    px, py = anchor.cell[0] * G, anchor.cell[1] * G
    base = (0, -20, 20, -40, 40, -60, 60)
    for dist in (40, 60, 80, 100, 140, 180):
        dys = base
        if lead:                            # round 6b: the anchor's lead level first
            pcol = (px - dist) // G if side == "L" else (px + dist) // G
            d0 = _lead_dy(anchor, pcol, avoid)
            if d0 is not None:
                dys = (d0,) + tuple(d for d in base if d != d0)
        for dy in dys:
            if side == "L":
                inst = Inst(id=f"port_{net}", sym=sym, x=px - dist - sym.w, y=py + dy - 5, role="port", net=net, label=net)
            else:
                inst = Inst(id=f"port_{net}", sym=sym, x=px + dist, y=py + dy - 5, flipH=True, role="port", net=net, label=net)
            if _free(inst.bbox(), avoid) and _free(_label_box(inst), avoid):
                sch.add(inst)
                _block_inst(inst, blocked)
                _block_box(_label_box(inst), blocked)
                blocked.discard(_cell(inst.pin_xy("t")))
                return inst
    return None


def _place_port_edge(sch, anchor: Terminal, net, side, blocked, avoid, sym=None, gap=40, band=60, span=None,
                     lead=False):
    """Round 6 (plan port sides): the port terminal at the drawing's outer edge on `side`, at the anchor's height
    (nearest free height first), beyond every device body; the router joins it to the anchor. Round 6b: `span` puts
    straight taps into the trunk first; `lead` (Repr.port_lead_level) puts the anchor's lead level (_lead_dy) before
    them when the anchor leaves vertically - its own height is no straight tap then."""
    sym = sym or LIB["port"]
    devs = [i for i in sch.insts.values() if i.role == "device"]
    if not devs:
        return None
    # round 6b: the edge is beyond every drawn object (bodies, their text, rail glyphs, net labels), not only the
    # device bodies; other port terminals do not move it (ports line up on one edge)
    objs = devs + [i for i in sch.insts.values() if i.role in ("gnd", "vdd", "vneg", "body", "netlabel")]
    py = anchor.cell[1] * G
    boxes = [(i.x, i.y, i.x + i.sym.w, i.y + i.sym.h) for i in objs] + [b for b in map(_label_box, objs) if b]
    # round 6b: the OUTER CONTOUR at the port's height (objects within +-band of it), not the global extent: a port
    # whose row has nothing further out stands right beside its row instead of pulling a long wire across empty space
    # (designers' 'local' inputs); with nothing at that height the global extent is used
    near = [b for b in boxes if b[1] < py + band and b[3] > py - band]
    use = near or boxes
    x_min, x_max = min(b[0] for b in use), max(b[2] for b in use)
    dys = (0, -20, 20, -40, 40, -60, 60, -80, 80, -120, 120)
    if span is not None:
        # round 6b (dev audit: output ports reached by a bump): heights inside the span of the net's pins in the
        # anchor's column whose straight run to that column is free come first - one straight tap, no jog
        ax = anchor.cell[0]

        def straight(dy):
            r = (py + dy) // G
            if not (span[0] <= r <= span[1]):
                return False
            xs_ = (range(int(x_min) // G - gap // G, ax) if side == "L"
                   else range(ax + 1, -(-int(x_max) // G) + gap // G))
            return not any((x, r) in avoid for x in xs_)
        vert = lead and DIRS[anchor.escape][1] != 0
        dys = tuple(d for d in dys if straight(d) and not (vert and d == 0)) + \
            tuple(d for d in dys if not straight(d) or (vert and d == 0))
    for extra in (0, 20, 40, 60, 80, 120, 160, 200):
        order = dys
        if lead:
            pcol = ((int(x_min) // G) * G - gap - extra) // G if side == "L" else \
                (-(-int(x_max) // G) * G + gap + extra) // G
            d0 = _lead_dy(anchor, pcol, avoid)
            if d0 is not None:
                order = (d0,) + tuple(d for d in dys if d != d0)
        for dy in order:
            if side == "L":
                x0 = (int(x_min) // G) * G - gap - extra - sym.w
                inst = Inst(id=f"port_{net}", sym=sym, x=x0, y=py + dy - 5, role="port", net=net, label=net)
            else:
                x0 = -(-int(x_max) // G) * G + gap + extra
                inst = Inst(id=f"port_{net}", sym=sym, x=x0, y=py + dy - 5, flipH=True, role="port", net=net,
                            label=net)
            if _free(inst.bbox(), avoid) and _free(_label_box(inst), avoid):
                sch.add(inst)
                _block_inst(inst, blocked)
                _block_box(_label_box(inst), blocked)
                blocked.discard(_cell(inst.pin_xy("t")))
                return inst
    return None


def cell_text_xy(sym):
    """Round 6b: where a cell / black-box symbol carries its instance name and cell name (symbol coordinates of the
    two text lines): beside the body's upper part when no pin on that side lies in those rows (amplifiers: the output
    is at mid-height), else above the outer corner (box cells: the first side pin at y=30 must keep its escape).
    Shared by the engine's text box (_label_box) and the xschem house writer."""
    w = sym.w
    side_pins = [py for (px, py) in sym.pins.values() if px >= w - 1e-6]
    if all(py > 36 for py in side_pins):
        return (w + 4, 2), (w + 4, 16)
    return (w + 4, -30), (w + 4, -16)


def _label_pieces(ts, net, pl, port_classes, c=None):
    """Round 6b: partition a labelled net's pin terminals into LOCAL pieces (union-find): pins of one device, devices
    in neighbouring occupied slots (Chebyshev 1 in occupied-column / occupied-row ranks), a current-branch node in one
    column with no device between, or one row with nothing between and at most one empty column. Clock nets (by name
    or role, or nets that only drive switch gates: recognize.clock_like, the predicate the house checker uses too)
    keep one piece per pin (house rule R6.1)."""
    from .recognize import clock_like

    def dev(t):
        o = t.owner
        return o[1][4:] if o and o[0] == "pin" and str(o[1]).startswith("dev_") else None
    by = {d.name: d for d in (c.devices if c is not None else [])}
    switches = {d for d, v in SYMBOL_OVERRIDE.items() if str(v).startswith("switch")}
    if clock_like(net, c, port_classes, switches, on=[dev(t) for t in ts]):
        return [[t] for t in ts]
    if pl is None or not getattr(pl, "col", None):
        return [[t] for t in ts]
    cols = sorted(set(pl.col.values()))
    rows = sorted(set(pl.row.values()))
    cr = {v: i for i, v in enumerate(cols)}
    rr = {v: i for i, v in enumerate(rows)}

    def chan(dn):
        d = by.get(dn)
        if d is None:
            return False
        gate = ("g", "b") if d.kind in ("nmos", "pmos", "npn", "pnp") else ()
        return any(n == net for r, n in d.pins.items() if r not in gate)
    occ = {}
    for d in pl.col:
        occ.setdefault((pl.col[d], pl.row[d]), d)

    def near(a, b):
        if a is None or b is None:
            return False
        if a == b:
            return True
        if a not in pl.col or b not in pl.col:
            return False
        ca, ra, cb, rb = pl.col[a], pl.row[a], pl.col[b], pl.row[b]
        if max(abs(cr[ca] - cr[cb]), abs(rr[ra] - rr[rb])) <= 1:
            return True
        if ca == cb and chan(a) and chan(b):            # a current-branch node: straight vertical in its column
            return not any((ca, r) in occ for r in range(min(ra, rb) + 1, max(ra, rb)))
        if ra == rb and abs(cr[ca] - cr[cb]) <= 2:      # one row, nothing between, at most one empty column apart
            return not any((x, ra) in occ for x in range(min(ca, cb) + 1, max(ca, cb)))
        return False
    par = list(range(len(ts)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i in range(len(ts)):
        for j in range(i + 1, len(ts)):
            if near(dev(ts[i]), dev(ts[j])):
                par[f(i)] = f(j)
    groups = {}
    for i, t in enumerate(ts):
        groups.setdefault(f(i), []).append(t)
    return list(groups.values())


def _place_free_port(sch, net, blocked, sym):
    """A standalone pin glyph for a declared port with no device pin: in the column of the left-edge port pins (or left
    of everything), on the first free row below them."""
    objs = [i for i in sch.insts.values() if i.role != "port"]
    if not objs:
        return None
    left = [i for i in sch.insts.values() if i.role == "port" and not i.flipH]
    # pin coordinates (review round 6b): the pin lands on the 10-unit grid, in the column of the left-edge port PINS
    # whatever the symbol widths (port instances sit 5 above their pin)
    if left:
        xp = min(i.pin_xy("t")[0] for i in left)
        yp = max(i.pin_xy("t")[1] for i in left) + 40
    else:
        xp = (min(i.x for i in objs) // G) * G - 40
        yp = (min(i.y for i in objs) // G) * G
    spx, spy = sym.pins["t"]
    for k in range(60):
        inst = Inst(id=f"port_{net}", sym=sym, x=xp - spx, y=yp + 20 * k - spy, role="port", net=net, label=net)
        if _free(inst.bbox(), blocked) and _free(_label_box(inst), blocked):
            sch.add(inst)
            _block_inst(inst, blocked)
            _block_box(_label_box(inst), blocked)
            sch.meta.setdefault("unconnected_ports", []).append(net)
            return inst
    return None


def _col_span(ts, anchor):
    """grid rows spanned by the net's pins in the anchor's column (the trunk a port taps)"""
    col = [t.cell[1] for t in ts if t.cell[0] == anchor.cell[0]]
    return (min(col), max(col)) if col else None


def _crossed(t, side, blocked, terms, own, skip=()):
    """round 6b: another wired net must cross the port's row between the drawing's edge and the anchor pin t - it has
    pins above and below the row and one of them lies outward of the anchor (label nets get no wires)"""
    xs = [c[0] for c in blocked]
    if not xs:
        return False
    y = t.cell[1]
    lo, hi = (min(xs) - 1, t.cell[0]) if side == "L" else (t.cell[0], max(xs) + 1)
    for key, ts in (terms or {}).items():
        if key == own or key in skip or len(ts) < 2:
            continue
        up = [u for u in ts if u.cell[1] < y]
        dn = [u for u in ts if u.cell[1] > y]
        if up and dn and (any(lo < u.cell[0] < hi for u in up) or any(lo < u.cell[0] < hi for u in dn)):
            return True
    return False


def _run_clear(t, side, blocked, terms=None, own=None, skip=()):
    """round 6b: the straight run from pin t outward to the drawing's extent (grid cells at the pin's row) is free of
    bodies, texts and glyphs, and no other net is predicted to cross it"""
    xs = [c[0] for c in blocked]
    if not xs:
        return True
    y = t.cell[1]
    rng = range(min(xs) - 1, t.cell[0]) if side == "L" else range(t.cell[0] + 1, max(xs) + 2)
    if any((x, y) in blocked for x in rng):
        return False
    return not _crossed(t, side, blocked, terms, own, skip)


OPP = {"L": "R", "R": "L", "U": "D", "D": "U"}


def _place_label(sch, t: Terminal, net, blocked, avoid=None):
    """Net label at the end of a short stub leaving terminal t along its escape direction.
    The label's anchor point is its 't' pin; text extends away from the stub."""
    avoid = blocked if avoid is None else avoid
    ex, ey = DIRS[t.escape]
    sym = _netlabel_symbol(net)
    px, py = t.cell[0] * G, t.cell[1] * G
    if t.escape in ("L", "R"):          # text continues the stub; above or below the wire line
        variants = [(t.escape == "L", False), (t.escape == "L", True)]
    else:                               # text beside the stub end; right or left of it
        variants = [(False, t.escape == "D"), (True, t.escape == "D")]
    for dist in (10, 20, 30, 40, 60, 80):
        sx, sy = px + ex * dist, py + ey * dist
        if not _stub_free(t, dist, avoid):
            continue
        for flipH, flipV in variants:
            x0 = sx - sym.w if flipH else sx
            y0 = sy if flipV else sy - sym.h
            box = (x0, y0 - (0 if flipV else 4), x0 + sym.w, y0 + sym.h + (4 if flipV else 0))
            bx = set()
            _block_box(box, bx)
            bx.discard((sx // G, sy // G))      # the anchor cell is where the wire ends
            if all(cc not in avoid for cc in bx):
                k = sch.meta.get("_lab_n", 0) + 1      # per-schematic counter: ids depend only on this drawing
                sch.meta["_lab_n"] = k
                inst = Inst(id=f"lab{k}", sym=sym, x=x0, y=y0, flipH=flipH, flipV=flipV,
                            role="netlabel", net=net, label=net)
                sch.add(inst)
                blocked.update(bx)
                return inst
    return None


def _place_label_near(sch, pins, edges, net, blocked, avoid):
    """Label for an already-routed piece of a net: hang it off a straight wire cell (or a pin
    if the piece has no wire yet). Returns (label_terminal, label_inst) or None."""
    deg, nbrs = {}, {}
    for a, b in edges:
        for u, v in ((a, b), (b, a)):
            deg[u] = deg.get(u, 0) + 1
            nbrs.setdefault(u, []).append(v)
    cands = []
    for cc, k in deg.items():
        if k == 2:
            (a, b) = nbrs[cc]
            if a[0] == b[0]:          # vertical run -> branch left/right
                cands += [Terminal(net, cc, "R", None), Terminal(net, cc, "L", None)]
            elif a[1] == b[1]:
                cands += [Terminal(net, cc, "U", None), Terminal(net, cc, "D", None)]
    if not edges:
        cands = list(pins)
    elif not _GEOM_R6:                  # round 6b: nearest the middle of the routed piece first (a bias bar is
        cells = [c for e in edges for c in e]   # named at its middle, as designers do); round-6 order under
        # round6_text_geometry (the rule search selects as round 6; profiles other than r3)
        cx = (min(c[0] for c in cells) + max(c[0] for c in cells)) / 2
        cy = (min(c[1] for c in cells) + max(c[1] for c in cells)) / 2
        cands.sort(key=lambda t: (abs(t.cell[0] - cx) + abs(t.cell[1] - cy), t.escape != "U"))
    for t in cands:
        lab = _place_label(sch, t, net, blocked, avoid)
        if lab is not None:
            return label_terminal(lab, t, net), lab
    return None


def label_terminal(lab: Inst, t_from: Terminal, net):
    return Terminal(net, _cell(lab.pin_xy("t")), OPP[t_from.escape], ("pin", lab.id, "t"))


def _optimize_flips(sch, c, st, passes=3):
    """Local search over gate/base sides using real pin coordinates (net half-perimeter).
    Channel pins stay on the column axis; symmetric pairs flip jointly (mirrored)."""
    from .netlist import is_ground, is_supply
    insts = {d.name: sch.insts[f"dev_{d.name}"] for d in c.devices if f"dev_{d.name}" in sch.insts}
    flippable = {n for n, i in insts.items() if i.sym.name.startswith(("nmos", "pmos", "npn", "pnp"))}
    net_pins = {}
    dev_nets = {}
    for d in c.devices:
        if d.name not in insts:
            continue
        inst = insts[d.name]
        for srole, drole in inst.pin_map.items():
            net = d.pins[drole]
            if is_ground(net) or is_supply(net):
                continue
            net_pins.setdefault(net, []).append((inst, srole))
            dev_nets.setdefault(d.name, set()).add(net)

    def hp(net):
        pts = [i.pin_xy(r) for i, r in net_pins[net]]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    def toggle(name):
        i = insts[name]
        xc = i.x + i.sym.w if not i.flipH else i.x
        i.flipH = not i.flipH
        i.x = xc if i.flipH else xc - i.sym.w

    pairs = [(a, b) for a, b in st.sym_pairs if a in flippable and b in flippable]
    in_pair = {d for p in pairs for d in p}
    for _ in range(passes):
        improved = False
        for name in sorted(flippable - in_pair):
            nets = dev_nets.get(name, set())
            before = sum(hp(n) for n in nets)
            toggle(name)
            if sum(hp(n) for n in nets) < before:
                improved = True
            else:
                toggle(name)
        for a, b in pairs:
            nets = dev_nets.get(a, set()) | dev_nets.get(b, set())
            before = sum(hp(n) for n in nets)
            toggle(a)
            toggle(b)
            if sum(hp(n) for n in nets) < before:
                improved = True
            else:
                toggle(a)
                toggle(b)
        if not improved:
            break


# ============================================================================================ text blocks
def _legend_lines(c, plan=None):
    """Legend block lines: display.legend_lines(c, plan) (WP-B/FE1: one '<model> (<kind>): k=v ...' line per group plus
    the units footer); without it, the same line format from display.legend(c)."""
    from . import display
    fn = getattr(display, "legend_lines", None)
    if fn is not None:
        return [str(x) for x in fn(c, plan)]
    legend = display.legend
    out = []
    for (kind, model), kv in sorted(legend(c).items(), key=lambda x: (str(x[0][1]), str(x[0][0]))):
        if not kv:
            continue
        out.append(f"{_ctext(model) if model else '-'} ({kind}): " + " ".join(f"{k}={_ctext(v)}" for k, v in kv.items()))
    return out


def _directive_lines(c):
    """C1 / C2 cards as SPICE statements (re-parsed by the front end): .param, .model, .global, .option / .temp,
    K couplings, then the kept-verbatim statements in file order."""
    out = []
    for name, v in (c.params or {}).items():
        out.append(f".param {name}={_ctext(v)}")
    for name, m in (c.models or {}).items():
        raw = getattr(m, "params_raw", None) or {}
        body = " ".join(f"{k}={v}" for k, v in raw.items())
        typ = getattr(m, "type", "") or ""
        out.append(f".model {name} {typ}" + (f" ({body})" if body else ""))
    glob = sorted(n for n in (c.globals or set()) if n != "0")
    if glob:
        out.append(".global " + " ".join(glob))
    for k, v in (c.options or {}).items():
        out.append(f".option {k}={_ctext(v)}")
    if "temp" in (c.sim_context or {}):
        out.append(f".temp {_ctext(c.sim_context['temp'])}")
    for d in c.devices:
        if d.kind == "coupling":
            refs = d.refs or {}
            ls = " ".join("/".join(r) if isinstance(r, tuple) else str(r) for r in refs.get("l") or [])
            out.append(f"{d.name} {ls} {_ctext(refs.get('k', ''))}".strip())
    for s in c.directives or []:
        raw = getattr(s, "raw", None)
        out.append(raw.strip() if isinstance(raw, str) else str(s))
    return [ln for ln in out if ln]


def _text_box_inst(iid, role, lines, x, y):
    """A text block (legend / directives / alias) as an Inst whose box holds every line under the G3 estimator at
    BLOCK_FONT_PX (writer: text cell, fontSize=11, align=left, verticalAlign=top, spacing=BLOCK_PAD, html=0)."""
    cw, lh = _g3()
    w = int(max(60, cw * BLOCK_FONT_PX * max(len(s) for s in lines) + 2 * BLOCK_PAD + 1))
    h = int(lh * BLOCK_FONT_PX * len(lines) + 2 * BLOCK_PAD + 1)
    w += (-w) % G
    h += (-h) % G
    return Inst(id=iid, sym=Symbol(f"text_{role}", w, h, {}, []), x=x, y=y, label="\n".join(lines), role=role)


def _text_blocks(sch, c, cfg, rs, plan=None):
    """Legend, railspec alias cells and the directives box, stacked below the routed drawing (outside every routing
    and label cell, so they never change the routing)."""
    x0, y0, x1, y1 = sch.bounds()
    for inst in sch.insts.values():
        lb = _label_box(inst)
        if lb:
            x0, y0, x1, y1 = min(x0, lb[0]), min(y0, lb[1]), max(x1, lb[2]), max(y1, lb[3])
    for cont in sch.containers.values():
        x0, y0 = min(x0, cont.x), min(y0, cont.y)
        x1, y1 = max(x1, cont.x + cont.w), max(y1, cont.y + cont.h)
    x = int(x0) - int(x0) % G
    y = int(y1) + BLOCK_GAP
    y += (-y) % G
    blocks = []
    if cfg.text_policy == "dl":
        lines = _legend_lines(c, plan)
        if lines:
            blocks.append(("legend", "legend", lines))
    for i, leg in enumerate(rs.legend):
        blocks.append((f"alias{i + 1}", "alias", [str(leg)]))
    if cfg.text_policy == "dl":
        lines = _directive_lines(c)
        if lines:
            blocks.append(("directives", "directives", lines))
    for iid, role, lines in blocks:
        inst = _text_box_inst(iid, role, lines, x, y)
        sch.add(inst)
        y += inst.sym.h + G


# ============================================================================================ containers
def _blocks_of(blocks, hierarchy):
    """Normalized block list [{'id', 'role', 'label', 'devices'}]: explicit blocks, else the hierarchy's leaves."""
    if blocks:
        out = []
        for i, b in enumerate(blocks):
            role = b.get("role") or "other"
            out.append({"id": str(b.get("id") or f"blk{i + 1}"), "role": role,
                        "label": b.get("label") or (f"{role} stage" if role not in ("other", "testbench") else role),
                        "devices": list(b.get("devices") or [])})
        return out
    out = []
    for i, node in enumerate(hierarchy.leaves()):
        role = getattr(node, "role", "other") or "other"
        out.append({"id": f"blk{i + 1}", "block": getattr(node, "id", ""), "role": role,
                    "label": f"{role} stage" if role not in ("other", "testbench") else role,
                    "devices": list(getattr(node, "devices", []) or []), "path": getattr(node, "path", ())})
    return out


def _owned_insts(sch, devs):
    """Inst ids owned by a block: its devices, their local rail glyphs and their pin labels (geometrically attached:
    the glyph / label pin within 60 px of a member pin along its stub)."""
    ids = [f"dev_{d}" for d in devs if f"dev_{d}" in sch.insts]
    pins = [sch.insts[i].pin_xy(r) for i in ids for r in sch.insts[i].sym.pins]
    for inst in sch.insts.values():
        if inst.role in ("gnd", "vdd", "vneg", "body", "netlabel") and inst.id.startswith(("rail", "lab")):
            q = inst.pin_xy("t")
            for p in pins:
                if (abs(p[0] - q[0]) <= 1 and abs(p[1] - q[1]) <= 60) or (abs(p[1] - q[1]) <= 1 and abs(p[0] - q[0]) <= 60):
                    ids.append(inst.id)
                    break
    return ids


def _container_plan(sch, c, blocks):
    """Container boxes (members + margin + header band) for blocks of >= 3 devices; None when two boxes intersect
    (containers need block-wise placement; recorded in sch.meta['containers_skipped'])."""
    plan = []
    for b in blocks:
        devs = [d for d in b["devices"] if f"dev_{d}" in sch.insts]
        if len(devs) < 3:
            continue
        ids = _owned_insts(sch, devs)
        xs0, ys0, xs1, ys1 = [], [], [], []
        for iid in ids:
            inst = sch.insts[iid]
            for box in (inst.bbox(), _label_box(inst)):
                if box:
                    xs0.append(box[0])
                    ys0.append(box[1])
                    xs1.append(box[2])
                    ys1.append(box[3])
        bx0 = int(min(xs0)) - CONT_MARGIN
        by0 = int(min(ys0)) - CONT_MARGIN - CONT_HEADER
        bx1 = int(max(xs1)) + CONT_MARGIN
        by1 = int(max(ys1)) + CONT_MARGIN
        bx0 -= bx0 % G
        by0 -= by0 % G
        bx1 += (-bx1) % G
        by1 += (-by1) % G
        plan.append(dict(b, members=ids, box=(bx0, by0, bx1, by1)))
    if not plan:
        return None
    for i, a in enumerate(plan):
        for b in plan[i + 1:]:
            (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = a["box"], b["box"]
            if ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1:
                sch.meta["containers_skipped"] = f"overlap:{a['id']},{b['id']}"
                return None
    # no foreign device inside a box
    member_dev = {iid for p in plan for iid in p["members"]}
    for p in plan:
        x0, y0, x1, y1 = p["box"]
        for inst in sch.insts.values():
            if inst.role != "device" or inst.id in p["members"]:
                continue
            cx, cy = inst.x + inst.sym.w / 2, inst.y + inst.sym.h / 2
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                sch.meta["containers_skipped"] = f"foreign:{p['id']}:{inst.id}" + ("" if inst.id in member_dev else "")
                return None
    return plan


def _regions(conts, c):
    """I6 region cost: interior cells of each container; a net belongs to a block iff all its device pins do."""
    cell_block, owner = {}, {}
    for p in conts:
        x0, y0, x1, y1 = p["box"]
        for cx in range(x0 // G + 1, x1 // G):
            for cy in range(y0 // G + 1, y1 // G):
                cell_block[(cx, cy)] = p["id"]
        for d in p["devices"]:
            owner[d] = p["id"]
    net_block = {}
    for d in c.devices:
        for n in d.pins.values():
            b = owner.get(d.name)
            if n not in net_block:
                net_block[n] = b
            elif net_block[n] != b:
                net_block[n] = None
    return {"cell_block": cell_block, "net_block": {n: b for n, b in net_block.items() if b is not None},
            "weight": REGION_WEIGHT}


def _cross_points(pts, box):
    """Points where a polyline crosses the border of an axis-aligned box (in order along the polyline)."""
    x0, y0, x1, y1 = box

    def inside(p):
        return x0 < p[0] < x1 and y0 < p[1] < y1
    out = []
    for a, b in zip(pts, pts[1:]):
        if inside(a) == inside(b):
            continue
        o = b if inside(a) else a                      # the endpoint outside (or on) the border
        if a[0] == b[0]:            # vertical
            out.append((a, b, (a[0], y0 if o[1] <= y0 else y1)))
        else:
            out.append((a, b, (x0 if o[0] <= x0 else x1, a[1])))
    return out


def _emit_containers(sch, conts):
    """Containers + boundary ports: every wire crossing a container border is cut there and an hport (value = net
    name) is inserted at the cut; wires wholly inside a container are listed in sch.meta['wire_parent']."""
    for p in conts:
        x0, y0, x1, y1 = p["box"]
        cid = f"blk_{p['id']}"
        sch.containers[cid] = Container(id=cid, label=p["label"], role=p["role"], block=p.get("block", ""),
                                        path=tuple(p.get("path") or ()), x=x0, y=y0, w=x1 - x0, h=y1 - y0,
                                        members=list(p["members"]))
    hp = 0
    new_wires = []
    for w in sch.wires:
        pieces = [list(w.pts)]
        for cid, cont in sch.containers.items():
            box = (cont.x, cont.y, cont.x + cont.w, cont.y + cont.h)
            nxt = []
            for pts in pieces:
                cuts = _cross_points(pts, box)
                if not cuts:
                    nxt.append(pts)
                    continue
                cur = [pts[0]]
                ci = 0
                for a, b in zip(pts, pts[1:]):
                    while ci < len(cuts) and cuts[ci][0] == a and cuts[ci][1] == b:
                        q = cuts[ci][2]
                        if q != cur[-1]:
                            cur.append(q)
                        nxt.append(cur)
                        hp += 1
                        hid = f"hp{hp}"
                        sch.hports[hid] = HPort(id=hid, container=cid, net=w.net, x=q[0], y=q[1])
                        cur = [q]
                        ci += 1
                    cur.append(b)
                nxt.append(cur)
            pieces = nxt
        for pts in pieces:
            if len(pts) >= 2 and pts[0] != pts[-1] or len(pts) > 2:
                new_wires.append(Wire(net=w.net, pts=pts, a=w.a, b=w.b))
    sch.wires = new_wires
    parent = {}
    for k, w in enumerate(sch.wires):
        for cid, cont in sch.containers.items():
            x0, y0, x1, y1 = cont.x, cont.y, cont.x + cont.w, cont.y + cont.h
            if all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in w.pts):
                parent[k] = cid
                break
    sch.meta["wire_parent"] = parent
    sch.meta["n_hports"] = hp


# ============================================================================================ direction normalization
def normalize(sch: Schematic, direction=None, *, seeds=None, sinks=None) -> Schematic:
    """METHOD_V3 M16: mirror the routed drawing horizontally iff the mean x-centre of the direction's seed devices
    exceeds that of its sinks (direction = hierarchy.Direction or anything with .seeds / .sinks). A geometric
    reflection: symbols toggle flipH (pins mirror exactly), text is never mirrored (labels keep reading left to
    right), wires, dots, containers and hports are reflected; crossings, bends and connectivity are unchanged by
    construction. Returns the same object (mirrored in place) and records sch.meta['dir_mirrored']."""
    seeds = list(seeds if seeds is not None else getattr(direction, "seeds", ()) or ())
    sinks = list(sinks if sinks is not None else getattr(direction, "sinks", ()) or ())

    def mean_x(names):
        xs = [sch.insts[f"dev_{n}"].x + sch.insts[f"dev_{n}"].sym.w / 2 for n in names if f"dev_{n}" in sch.insts]
        return sum(xs) / len(xs) if xs else None
    ms, mk = mean_x(seeds), mean_x(sinks)
    mirror = ms is not None and mk is not None and ms > mk
    sch.meta["dir_mirrored"] = bool(mirror)
    if not mirror:
        return sch
    xs = []
    for i in sch.insts.values():
        if i.role in TEXT_ROLES:
            continue
        xs += [i.x, i.x + i.sym.w]
    for w in sch.wires:
        xs += [p[0] for p in w.pts]
    for cont in sch.containers.values():
        xs += [cont.x, cont.x + cont.w]
    if not xs:
        return sch
    s = min(xs) + max(xs)                                 # x -> s - x
    s -= s % G
    for i in sch.insts.values():
        if i.role in TEXT_ROLES:
            continue
        i.x = s - (i.x + i.sym.w)
        i.flipH = not i.flipH
    sch.wires = [Wire(net=w.net, pts=[(s - x, y) for x, y in w.pts], a=w.a, b=w.b) for w in sch.wires]
    sch.dots = {k: (s - x, y, n) for k, (x, y, n) in sch.dots.items()}
    for cont in sch.containers.values():
        cont.x = s - (cont.x + cont.w)
    for h in sch.hports.values():
        h.x = s - h.x
    return sch


__all__ = ["PX", "PY", "OX", "OY", "LABEL_DY_4T", "MOS_4T", "LINE_H", "realize", "choose_symbol", "three_terminal_ok",
           "bulk_only_nets",
           "device_attrs", "normalize", "text_lines", "label_terminal"]
