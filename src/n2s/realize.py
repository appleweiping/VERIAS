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
               unconnected declared terminals remain separate named port symbols, outside the physical rail plan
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
OX, OY = 120, 80           # origin offset (px)
LINE_H = 16                # round-2 one-line text box height (px)
CHAR_W = 7                 # round-2 px per character of a one-line text box
# multi-line text (round 3) is sized with the verifier's G3 estimator (display.CHAR_W x font, display.LINE_H x font per
# line; FE1 request to WP-G) at the writer's font sizes, so G4 / G5 judge the same boxes the router avoided
DEVICE_FONT_PX = 12.0      # device text (drawio writer: fontSize=12)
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
def three_terminal_ok(dev, planned_rails) -> bool:
    """Generator side of the ONE implied-bulk rule (I2 §3.6): the MOS may be drawn 3-terminal iff
    binding.implied_bulk(kind, planned_rails) names its bulk net. planned_rails = {name: 'low' | 'high'} for the rail
    nets the realization draws as rail glyphs."""
    from .binding import implied_bulk
    return dev.kind in ("nmos", "pmos") and implied_bulk(dev.kind, planned_rails) == dev.pins.get("b")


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


def swap_ds_attrs(a: dict) -> dict:
    """Round 7 (generality): a MOS drawn with its drain and source exchanged (pin_map d -> s, realize's 'swap')
    keeps each per-terminal parameter with its terminal (n2s.semantics.PIN_ATTACHED: 'pin-attached keys travel with
    their terminal'): the stored ad <-> as, pd <-> ps, nrd <-> nrs (raw, evaluated and scope attributes). Without it
    the drawn drain carried the source's diffusion area and the certificate rejected every candidate (sky130 cells,
    whose ad / as differ by terminal: nf+1 vs nf+2)."""
    pairs = {"ad": "as", "as": "ad", "pd": "ps", "ps": "pd", "nrd": "nrs", "nrs": "nrd"}
    out = {}
    for k, v in a.items():
        for pre in ("n2s_p_", "n2s_v_", "n2s_x_"):
            if k.startswith(pre) and k[len(pre):].lower() in pairs:
                key = k[len(pre):]
                other = pairs[key.lower()]
                k = pre + (other.upper() if key.isupper() else other)
                break
        out[k] = v
    return out


def text_plan(c, cfg, rep=None):
    """One display plan per circuit (display.display_plan, WP-B/FE1) under text_policy 'dl'; None otherwise or when the
    display module has no plans. rep (round 7, generality): the representation in force (Repr.size_text,
    Repr.quiet_cards change spellings only; the display grammar reads them back to the same data)."""
    if cfg.text_policy != "dl":
        return None
    from . import display
    fn = getattr(display, "display_plan", None)
    if fn is None:
        return None
    if getattr(rep, "size_text", False) or getattr(rep, "quiet_cards", False):
        return fn(c, "dl", size_text=bool(getattr(rep, "size_text", False)),
                  bare_colon=not getattr(rep, "quiet_cards", False))
    return fn(c, "dl")


def text_pitch(texts):
    """Pitch rung for multi-line device text (I1 §4.9): (max(160, 40 + 6 + text_w_p90 + 20),
    140 + 12 x (lines_p90 - 1)), text width under the G3 estimator at DEVICE_FONT_PX, rounded up to the 10 px grid."""
    texts = [t for t in texts if t]
    if not texts:
        return PX, PY
    cw, _ = _g3()
    widths = sorted(max(len(s) for s in t.split("\n")) * cw * DEVICE_FONT_PX for t in texts)
    lines = sorted(len(t.split("\n")) for t in texts)

    def p90(v):
        return v[min(len(v) - 1, int(math.ceil(0.9 * len(v))) - 1)]
    px = max(PX, 40 + 6 + p90(widths) + 20)
    py = PY + 12 * (p90(lines) - 1)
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
_PHASE_RE = re.compile(r"^(phi|ph|phase)_?\d+(_?(b|bar|n))?$", re.I)


def is_phase_net(net) -> bool:
    """A non-overlapping clock phase (phi1, phi2_bar, ph2b ...): MOS gated by it are drawn as switches (round 5)."""
    return bool(_PHASE_RE.match(str(net or "")))


def choose_symbol(dev, info, rails, *, bulk_rule: str = "r2", planned=None, bulk_on_pin=True, switch=False,
                  glyph=None, body_source=False, rung=False):
    """(symbol, pin_map) of a device. bulk_rule 'r2' = round 2 (3-terminal iff the bulk is the only ground / supply
    rail of its polarity); 'implied_bulk' = I2 §3.6 (three_terminal_ok with the planned rail glyphs and the bulk on a
    non-bulk pin); 'bulk4' = always 4-terminal.
    rung (round 7, flag rungs): a rung member drawn across the symmetry axis (Placement.rung_dirs): a MOS gets the
    horizontal switch glyph (its left pin = info.upper), a passive with substrate / centre-tap pins its horizontal
    variant."""
    k = dev.kind
    if k in ("nmos", "pmos"):
        b = dev.pins["b"]
        if bulk_rule == "r2":
            implied = (k == "nmos" and is_ground(b) and len(rails["gnd"]) == 1) or \
                      (k == "pmos" and is_supply(b) and len(rails["vdd"]) == 1)
        elif bulk_rule == "implied_bulk":
            implied = bool(bulk_on_pin) and three_terminal_ok(dev, planned or {})
        elif bulk_rule == "bulk4":
            implied = False
        else:
            raise ValueError(f"unknown bulk_rule {bulk_rule!r}")
        sym = LIB[f"{k}3"] if implied else LIB[f"{k}4"]
        if switch and is_phase_net(dev.pins.get("g")):       # round 5: phase-gated MOS drawn as a switch
            sym = LIB[f"{k}_sw3"] if implied else LIB[f"{k}_sw4"]
            if info is not None and not info.vertical:      # review 2: in a horizontal chain (upper = left net)
                sym = LIB[f"sw_{k}{3 if implied else 4}_h"]
        if rung and info is not None and not info.vertical:     # round 7 (rungs): a switch across the axis
            sym = LIB[f"sw_{k}{3 if implied else 4}_h"]
        # drawn drain/source follow the (possibly swapped) orientation from place.analyze_devices;
        # MOS drain/source are interchangeable under our 'ds' role matching
        top_role = "d" if k == "nmos" else "s"
        swap = (info is not None and info.upper is not None and dev.pins[top_role] != info.upper
                and dev.pins["d"] != dev.pins["s"])
        dr, sr = ("s", "d") if swap else ("d", "s")
        if (body_source and not implied and b == dev.pins.get("s") and not swap
                and not sym.name.startswith(("nmos_sw", "pmos_sw", "sw_"))):
            # round 6 (ALIGN primitives): bulk tied to the device's own source -> the 3-terminal '_lt3' glyph, whose
            # shape says 'bulk = source' to every reader (only when the drawn source pin is the device's source)
            return LIB[f"{k}_lt3"], {"d": dr, "g": "g", "s": sr}
        pm = {"d": dr, "g": "g", "s": sr} if implied else {"d": dr, "g": "g", "s": sr, "b": "b"}
        return sym, pm
    if k in ("npn", "pnp"):
        return LIB[k], {"c": "c", "b": "b", "e": "e"}
    if k in ("res", "cap", "ind", "diode"):
        name = f"{k}_{'v' if info.vertical else 'h'}"
        extra = [r for r in ("ct", "b") if r in dev.pins and k != "diode"]
        if extra:                      # round 5: substrate / centre-tap pins drawn (3/4-terminal PDK passives); always
            # the vertical variant: extra pins exit sideways (round 7, rungs: a rung member's horizontal variant)
            hz = rung and not info.vertical
            sym = LIB[k + "".join(f"_{r}" for r in extra) + ("_h" if hz else "_v")]
            return sym, {r: r for r in ("p", "n", *extra)}
        if getattr(dev, "oriented", False) and k != "diode":
            name += "_k" if k == "ind" else "_plus"
        sym = LIB[name]
        roles = ("a", "k") if k == "diode" else ("p", "n")
        return sym, {roles[0]: roles[0], roles[1]: roles[1]}
    if k in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        return LIB[k], {r: r for r in LIB[k].pins}
    if k in ("blackbox", "generic") or getattr(dev, "blackbox", False) or getattr(dev, "generic", False):
        roles = list(dev.pins)
        labels = list(dev.pin_names) if getattr(dev, "pin_names", None) and len(dev.pin_names) == len(roles) else roles
        sym = generic_symbol(re.sub(r"\W", "_", str(dev.model or getattr(dev, "letter", "") or k)), roles, labels)
        return sym, {r: r for r in roles}
    if glyph is not None:                                    # round 5: gate / amplifier glyph of a kept cell
        from .sc_template import formal_cell_glyph
        cname, fn, ports = glyph
        return formal_cell_glyph(dev, cname, fn, ports), {r: r for r in dev.pins}
    if k == "subckt" and tuple(dev.pins) != tuple(f"p{i}" for i in range(len(dev.pins))):
        from dataclasses import replace
        from .sc_template import formal_role_map
        ports = tuple(getattr(dev, "pin_names", None) or ())
        if formal_role_map(dev, ports) is None:
            raise ValueError(f"{dev.name}: incomplete or ambiguous named subcircuit interface")
        symbol = generic_symbol(re.sub(r"\W", "_", str(dev.model or "X")), list(dev.pins), list(ports))
        symbol = replace(symbol, name=f"sub_{dev.model or 'X'}_{len(dev.pins)}")
        return symbol, {r: r for r in dev.pins}
    sym = subckt_symbol(dev.model or "X", len(dev.pins))
    return sym, {r: r for r in dev.pins}


def _port_axis(sch, pl, ts, dev_cx):
    """Round 7 (Repr.port_axis): (reference x for port_outward, is_bias_bar). A port net whose only pins are the two
    facing gates of one mirror pair in one row (a bias gate bar) keeps the default pin on the bar (is_bias_bar). A net
    whose pins all sit on devices with placed mirror partners is judged against those pairs' own axis (the mean of the
    partners' midpoints), not against the centre of the whole drawing."""
    mp = getattr(pl, "mirror_partner", None) or {}
    if not mp:
        return dev_cx, False

    def dev(t):
        o = t.owner
        if o and o[0] == "pin" and str(o[1]).startswith("dev_"):
            return str(o[1])[4:], o[2]
        return None, None
    owned = [dev(t) for t in ts]
    if len(ts) == 2 and all(d is not None and r == "g" for d, r in owned) and mp.get(owned[0][0]) == owned[1][0] \
            and ts[0].cell[1] == ts[1].cell[1]:
        lt, rt = sorted(ts, key=lambda t: t.cell[0])
        if lt.escape == "R" and rt.escape == "L":
            return dev_cx, True

    def cx(name):
        i = sch.insts.get(f"dev_{name}")
        return None if i is None else (i.x + i.sym.w / 2) / G
    mids = []
    for d, _ in owned:
        if d is None or d not in mp:
            return dev_cx, False
        ia, ib = sch.insts.get(f"dev_{d}"), sch.insts.get(f"dev_{mp[d]}")
        # only a pair drawn as a mirror image (one row, opposite flips) defines an axis; a soft pair the placement
        # did not mirror says nothing about which side is outward
        if ia is None or ib is None or ia.y != ib.y or bool(ia.flipH) == bool(ib.flipH):
            return dev_cx, False
        mids.append((cx(d) + cx(mp[d])) / 2)
    if not mids or max(mids) - min(mids) > 1:      # the pins' pairs must share one axis
        return dev_cx, False
    return sum(mids) / len(mids), False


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


def _bulk_on_pins(c):
    """Nets that appear on a non-bulk pin of some device."""
    out = set()
    for d in c.devices:
        for r, n in d.pins.items():
            if not (d.kind in ("nmos", "pmos") and r == "b"):
                out.add(n)
    return out


def _g_nr(sch, c):
    """METHOD_V3 G_nr: rail glyphs on non-supply rail nets (e.g. a DC bias source net treated as a rail) drawn with
    >= 2 glyphs (J' = J + G_nr is a guard outcome)."""
    from collections import Counter
    from .netlist import is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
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
            blocks=None, hierarchy=None, roles=None, caption_block_clearance=None, caption_contract=None) -> Schematic:
    """rail_labels (last-resort fallback only): rail pins get rail-name labels first, and any rail symbol that is
    still needed carries the rail's name, so every rail connection is made by name.
    router / representation override cfg.router.name / cfg.representation; blocks = [{'id', 'role', 'label',
    'devices'}] (or hierarchy=Hierarchy, its leaves) for containers; roles is reserved for the RoleMap (WP-H)."""
    from .config import EngineConfig
    from .routers import LEVEL, ROUTERS
    cfg = EngineConfig.active(cfg)
    rep = representation or cfg.representation
    rname = router or cfg.router.name
    level = LEVEL.get(rname)
    caption_mode = (getattr(cfg, "caption_block_clearance", "legacy")
                    if caption_block_clearance is None else caption_block_clearance)
    if caption_mode not in ("legacy", "preserve_envelope"):
        raise ValueError("unknown caption_block_clearance mode")
    caption_plan = None
    if caption_mode == "preserve_envelope":
        from .caption_envelope import (CaptionContentContract, CaptionSourceBlocked,
                                       CaptionRealizationRejected, plan_caption_envelopes,
                                       require_saved_caption_envelopes, refine_device_text_guarded)
        if not isinstance(caption_contract, CaptionContentContract):
            raise CaptionSourceBlocked("caption_source_contract_missing")
        if cfg.profile != "r3" or cfg.writer != "object" or rname not in ("anchor", "anchor_rrr0", "blind0"):
            raise CaptionSourceBlocked("caption_envelope_requires_canonical_r3_anchor")
    if cfg.canonical_order:
        from dataclasses import replace
        # Rail jobs, routing terminals and passive orientation share this order.
        # Netlist statement order must not change routing after placement is fixed.
        c = replace(c, devices=sorted(c.devices, key=lambda d: (pl.row.get(d.name, float("inf")),
                                                               pl.col.get(d.name, float("inf")), d.name)))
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
    sch = Schematic(name=c.name)
    if cfg.profile == "r3":
        # An explicit config must survive serialization outside its environment.
        # Otherwise the legacy writer flattens the attribute text into the name.
        sch.meta.update(writer=cfg.writer, profile="r3")
    rs = _Rails(c, cfg)
    rails = rs.r2
    plan = text_plan(c, cfg, rep)
    planned = rs.planned(c, rail_labels) if cfg.bulk_rule == "implied_bulk" else None
    on_pins = _bulk_on_pins(c) if cfg.bulk_rule == "implied_bulk" else None
    texts = {d.name: _device_text(d, c, cfg, plan) for d in c.devices if d.pins}
    if cfg.text_policy == "dl":                     # pitch rung: the base pitch fits the device text (I1 §4.9)
        tpx, tpy = text_pitch(texts.values())
        px_, py_ = max(px_, tpx), max(py_, tpy)
        sch.meta["text_pitch"] = (tpx, tpy)

    # ---------------------------------------------------------------- device instances
    port_vertical = bool(getattr(pl, "port_vertical", False))     # round 6: primitive cells (n2s.cell_template)
    ladder_tpl = getattr(pl, "status", "") == "LADDER_TEMPLATE"   # round 7 (flag scladder): n2s.sc_template ladder
    glyphs = {}
    if getattr(rep, "cell_glyphs", False):        # round 5: kept standard cells -> their glyph
        from .cell_symbols import cell_function
        for cname, cell in (c.subckts or {}).items():
            fn = cell_function(cell)
            if fn:
                glyphs[str(cname).lower()] = (cell.name, fn, tuple(cell.ports))
    rung_dirs = getattr(pl, "rung_dirs", None) or {}              # round 7 (rungs): rung members across the axis
    for d in c.devices:
        if not d.pins:                      # K couplings and other pin-less records: drawn as text (directives)
            continue
        info = pl.info[d.name]
        glyph = glyphs.get(str(d.model).lower()) if d.kind == "subckt" else None
        if glyph is not None and len(glyph[2]) != len(d.pins):
            glyph = None
        if cfg.profile == "r3" and d.kind in ("npn", "pnp"):
            bjt_roles = set(d.pins)
            if bjt_roles not in ({"c", "b", "e"}, {"c", "b", "e", "s"}):
                raise NotImplementedError(f"R3 BJT {d.name}: unsupported pin roles {sorted(bjt_roles)}; "
                                          "only c,b,e or explicit c,b,e,s are supported")
            sym = LIB[d.kind + ("4" if "s" in bjt_roles else "")]
            pm = {r: r for r in ("c", "b", "e", "s") if r in bjt_roles}
        elif cfg.bulk_rule == "r2":
            sym, pm = choose_symbol(d, info, rails, rung=d.name in rung_dirs)
        else:
            sym, pm = choose_symbol(d, info, rails, bulk_rule=cfg.bulk_rule, planned=planned,
                                    bulk_on_pin=(d.pins.get("b") in on_pins) if on_pins is not None else True,
                                    switch=getattr(rep, "switches", False), glyph=glyph,
                                    body_source=getattr(rep, "body_source", False) or port_vertical,
                                    rung=d.name in rung_dirs)
        xc = OX + pl.col[d.name] * px_
        top = OY + pl.row[d.name] * py_
        flipH = bool(pl.flipH.get(d.name, False)) and glyph is None     # glyphs are never mirrored (inputs left)
        # review 2: a template may mirror a switch glyph vertically (the lower half of a switched-capacitor network)
        flipV = bool(pl.flipV.get(d.name, False)) and sym.name.startswith(("nmos_sw", "pmos_sw"))
        if ladder_tpl and sym.name.startswith("sw_"):
            # round 7 (flag scladder): a line switch of the ladder template may be mirrored vertically too (gate and
            # bulk lead above the line, towards a supply glyph); only the ladder placement ever asks for it
            flipV = bool(pl.flipV.get(d.name, False))
        if glyph is not None and getattr(rep, "gate_flip", False) and glyph[1].get("kind") in ("inv", "nand", "nor"):
            # round 7 (flags logicloop / converge): an inverter / NAND / NOR glyph may point left (its output facing the
            # gate it drives) and be drawn upside down (the lower gate of a latch); its pins mirror with it
            # (Symbol.pin), amplifier and block glyphs never do
            flipH = bool(pl.flipH.get(d.name, False))
            flipV = bool(pl.flipV.get(d.name, False))
        if d.name in rung_dirs and sym.name.startswith("sw_"):
            flipV = bool(pl.flipV.get(d.name, False))   # round 7 (rungs): the switch's gate above its channel
        if cfg.profile == "r3" and d.kind in ("nmos", "pmos"):
            # Serialized symbols must retain literal source D/G/S/B roles. Reflect
            # along the channel's axis instead of keeping an invisible role swap;
            # horizontal switch glyphs exchange their endpoints under H, not V.
            if pm.get("d") == "s":
                if sym.name.startswith("sw_") and sym.name.endswith("_h"):
                    flipH = not flipH
                else:
                    flipV = not flipV
            pm = {role: role for role in pm}
        if sym.name.startswith(("nmos", "pmos", "npn", "pnp")):
            x0 = xc if flipH else xc - sym.w
            y0 = top
        elif sym.name.endswith("_v") or sym.name in ("vsrc", "isrc", "cccs", "ccvs") or \
                sym.name.endswith(("_v_k", "_v_plus")):
            x0, y0 = xc - sym.w // 2, top
            first = list(pm)[0]
            if info.upper is not None and d.pins[first] != info.upper:
                flipV = True
        elif sym.name.endswith("_h") or sym.name.endswith(("_h_k", "_h_plus")):
            x0, y0 = xc - sym.w // 2, top + 20
            if d.name in rung_dirs and flipV and sym.name.startswith("sw_"):
                y0 = top                    # round 7 (rungs): gate above, channel leads level with the passives' pins
        elif sym.name.startswith(("sub_", "gbox_")):
            x0, y0 = xc - sym.w // 2, top
            x0 -= x0 % G
        else:
            x0, y0 = xc - sym.w // 2, top
        inst = Inst(id=f"dev_{d.name}", sym=sym, x=x0, y=y0, flipH=flipH, flipV=flipV,
                    label=texts[d.name], role="device", dev=d.name, pin_map=pm)
        inst.attrs = device_attrs(d, c)
        if glyph is not None and glyph[1].get("kind") == "ota":
            captions = _clear_adjacent_pin_captions(inst, profile=cfg.profile)
            if captions:
                sch.meta.setdefault("pin_caption_clearance", []).extend(captions)
        if cfg.profile == "r3" and glyph is not None and glyph[1].get("kind") in ("inv", "nand", "nor"):
            clearance = _clear_logic_label_pins(inst)
            if clearance:
                sch.meta.setdefault("logic_label_clearance", []).append(clearance)
        if cfg.profile == "r3" and d.kind in ("nmos", "pmos") and pm.get("d") == "s":
            inst.attrs = swap_ds_attrs(inst.attrs)
        sch.add(inst)
    drawn = [d for d in c.devices if d.pins]

    if cfg.gate_side == "heuristic+local":
        _optimize_flips(sch, c, st)

    # horizontal passives: put pin 'p' toward the side of its other connections (not in a template placement, whose
    # info already says which net is left: n2s.sc_template)
    templ = str(getattr(pl, "status", "")).endswith("_TEMPLATE")
    for d in drawn:
        inst = sch.insts[f"dev_{d.name}"]
        if templ:
            if ladder_tpl:
                continue    # round 7 (flag scladder): mirror flags as the ladder placement gives them (no pin swaps)
            left_net = pl.info[d.name].upper if d.name in pl.info else None
            if inst.sym.name.endswith(("_h", "_h_k", "_h_plus")) and left_net is not None:
                left = min(inst.pin_map, key=lambda r: (inst.sym.pins[r][0], list(inst.pin_map).index(r)))
                inst.flipH = d.pins[inst.pin_map[left]] != left_net and left_net in d.pins.values()
            continue
        if inst.sym.name.endswith(("_h", "_h_k", "_h_plus")) and d.name not in rung_dirs:
            # (round 7, rungs: a rung member is already turned towards its neighbours, place.orient_rungs)
            # the symbol's left pin (smallest x) and its DEVICE role (pin_map: symbol role -> device role; identity
            # for passives, d/s may be swapped for a horizontal switch; equals the first role for every passive)
            left = min(inst.pin_map, key=lambda r: (inst.sym.pins[r][0], list(inst.pin_map).index(r)))
            net0 = d.pins[inst.pin_map[left]]
            tw = (getattr(pl, "toward", None) or {}).get(d.name)
            if tw is not None and tw in d.pins.values():
                # round 7 (R4, flag invcolumn): a feedback element's end on the column's middle node faces the column
                # (its input end faces away, in line with the input pin); the mean-x rule cannot tell when both of its
                # nets continue on the same side
                xs_tw = [sch.insts[f"dev_{o.name}"].x + sch.insts[f"dev_{o.name}"].sym.w / 2 for o in drawn
                         if o.name != d.name and tw in o.pins.values()]
                if xs_tw:
                    right = sum(xs_tw) / len(xs_tw) > inst.x + inst.sym.w / 2
                    inst.flipH = (net0 == tw) == right
                    continue
            xs_other = [sch.insts[f"dev_{o.name}"].x for o in drawn if o.name != d.name and net0 in o.pins.values()]
            if xs_other and sum(xs_other) / len(xs_other) > inst.x + inst.sym.w / 2:
                inst.flipH = True

    if getattr(rep, "cell_glyphs", False):           # round 5: a glyph wider / taller than its slot widens its column / row
        _expand_for_glyphs(sch, pl, px_, py_)
    if cfg.profile == "r3":
        _expand_for_text(sch, pl, px_, py_)
    if getattr(pl, "align", None):                   # round 5 (review 2): template alignment (n2s.sc_template)
        _apply_align(sch, pl)

    if caption_mode == "preserve_envelope":
        caption_plan = plan_caption_envelopes(sch, caption_contract)

    # ---------------------------------------------------------------- blocked cells (bodies + labels)
    blocked = set()
    for inst in list(sch.insts.values()):
        _block_inst(inst, blocked)
        lb = _label_box(inst)
        if lb:
            # glyph names (round 5) sit in a pin-free band above the glyph: block every cell they touch, so a port or
            # label text placed next to the glyph cannot graze them (review 2: cdb SC filter, OTA name vs vbiasp1)
            # (amplifier glyphs only: 160 px tall; gate glyphs are <= 80 px and keep their corner rail pins reachable)
            glyph = (inst.role == "device" and str(inst.sym.name).startswith("sub_") and inst.sym.h >= 120
                     and getattr(rep, "cell_glyphs", False))
            _block_box(lb, blocked, lattice=cfg.profile == "r3" and not glyph)

    # ---------------------------------------------------------------- terminals per net
    terms = {}
    port_dir = {}
    preserve_declared_boundary = port_nets is None
    if port_nets is None:
        if cfg.port_policy == "interface":
            port_nets, port_dir, icls = _interface_ports(c)
            port_classes = {**icls, **(port_classes or {})}
        else:
            port_nets = {n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")}
    port_nets = set(port_nets)
    label_nets = set(label_nets)
    rail_jobs = []
    reserved = {}          # pin exit cells (2 deep) -> owning net; keeps pins reachable
    pin_terms = []         # round 7 (Repr.rail_runs): every device pin (terminal, net), for the bus runs
    for d in drawn:
        inst = sch.insts[f"dev_{d.name}"]
        for srole, drole in inst.pin_map.items():
            net = d.pins[drole]
            p = inst.pin_xy(srole)
            t = Terminal(net, _cell(p), _escape(inst, srole), ("pin", inst.id, srole))
            pin_terms.append((t, net))
            ex, ey = DIRS[t.escape]
            for k in (1, 2):
                cc = (t.cell[0] + ex * k, t.cell[1] + ey * k)
                if cc not in blocked:
                    reserved.setdefault(cc, net)
            if rs.is_rail(net) and rep.rails != "routed":
                rail_jobs.append((t, net))
            else:
                terms.setdefault(k_net(net), []).append(t)

    def avoid(net):
        """cells a new symbol/label for `net` must not cover"""
        return blocked | {cc for cc, n in reserved.items() if n != net}

    def rail_text(net):
        return rs.text_of.get(net) if rs.mode == "railspec" else None

    # rails: a local power symbol per rail pin, along the pin's escape direction
    nid = 0
    bus_edges = {}
    # review 2: a device whose EVERY pin is on one rail net (a dummy / tie device) is drawn tied: its pins are wired
    # together to ONE rail glyph (four local glyphs around one small symbol rarely fit; a pin left without one used to
    # push the whole drawing to the all-label fallback)
    tied = {}
    for t, net in rail_jobs:
        own = t.owner[1] if isinstance(t.owner, tuple) and len(t.owner) > 2 else None
        tied.setdefault((own, net), []).append(t)
    kind_of = {d.name: d.kind for d in drawn}

    def _ds_on_rail(iid, ts):
        # round 7 (generality, Repr.ds_rail): a MOS whose drain AND source sit on this rail (a dummy 'M9 0 0 0 sub',
        # a MOS decoupling capacitor d = s = b = vdd) is tied too, with its gate / bulk wired elsewhere as usual: its
        # drain glyph rarely fits beside the source's, and the pin left without one fell to an unconnected wire piece,
        # so every routed rung failed and the whole drawing became the all-label fallback
        inst = sch.insts[iid]
        roles = {inst.pin_map.get(t.owner[2], t.owner[2]) for t in ts}
        return kind_of.get(inst.dev) in ("nmos", "pmos") and {"d", "s"} <= roles

    tied = {k: ts for k, ts in tied.items()
            if k[0] is not None and len(ts) >= 2 and sch.insts[k[0]].role == "device"
            and (len(ts) == len(sch.insts[k[0]].pin_map)
                 or (getattr(rep, "ds_rail", False) and _ds_on_rail(k[0], ts)))}
    if tied and getattr(rep, "rail_bus", False):
        ids = {id(t) for ts in tied.values() for t in ts}
        rail_jobs = [(t, n) for t, n in rail_jobs if id(t) not in ids]
        for (own, net), ts in sorted(tied.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
            sym = LIB[rs.glyph_of[net]]
            placed = None
            for ring in (False, True):
                for t in sorted(ts, key=lambda t: (t.escape not in ("U", "D"), t.cell)):
                    placed = _place_rail(sch, t, sym, net, nid + 1, blocked, rails, avoid(net), ring=ring,
                                         text=rail_text(net))
                    if placed is not None:
                        break
                if placed is not None:
                    break
            if placed is None:                     # no glyph fits: the pins go back to the per-pin rule
                rail_jobs.extend((t, net) for t in ts)
                continue
            nid += 1
            rinst, rterm = placed
            rterm.net = k_rail(net, nid)
            terms.setdefault(k_rail(net, nid), []).extend(list(ts) + [rterm])
    # round 7 (flag logicloop): the supply pins of a template's gate glyphs are named stubs (rail-name labels at the
    # pins, the official logic diagrams' style): kept out of the row buses, labelled first (a rail glyph only when no
    # label fits); a vertically mirrored gate's supply pin points down, where a supply glyph cannot sit on its stub
    named_rail = {f"dev_{d}" for d in (getattr(pl, "rail_names", None) or ())}
    named_ids = {id(t) for t, n in rail_jobs if isinstance(t.owner, tuple) and len(t.owner) > 2
                 and t.owner[1] in named_rail}
    named_jobs = [(t, n) for t, n in rail_jobs if id(t) in named_ids]
    if named_jobs:
        rail_jobs = [(t, n) for t, n in rail_jobs if id(t) not in named_ids]
    if getattr(rep, "rail_bus", False) and not rail_labels and rep.rails == "stub" and \
            not getattr(rep, "rail_tees", False):          # round 7: rail_tees = a local glyph per pin, no buses
        rail_jobs, nid = _rail_buses(sch, rail_jobs, rs, blocked, avoid, rail_text, k_rail, bus_edges, nid,
                                     others=pin_terms if getattr(rep, "rail_runs", False) else None)  # round 7
    rail_jobs = named_jobs + rail_jobs
    for t, net in rail_jobs:
        nid += 1
        sym = LIB[rs.glyph_of[net]]
        if rail_labels or id(t) in named_ids:
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is not None:
                terms[k_raillab(net, nid)] = [t, label_terminal(lab, t, k_raillab(net, nid))]
                continue
        # 1) rail symbol on a straight stub, 2) rail-name label at the pin, 3) rail symbol nearby, 4) wire
        placed = None
        if rep.rails != "free":
            placed = _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=False, named=rail_labels,
                                 text=rail_text(net))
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

    # routed rails: one labelled glyph per rail net, routed as an ordinary multi-pin net (I5 §5.4.6)
    if rep.rails == "routed":
        nid = _place_routed_rails(sch, c, rs, terms, k_net, blocked, avoid, nid)

    if cfg.profile == "r3":
        _reserve_rail_exits(sch, terms, blocked, reserved)

    # ports: one terminal symbol per port net, near its outermost pin, along that pin's exit
    _dx = [(i.x + i.sym.w / 2) / G for i in sch.insts.values() if i.role == "device"]
    dev_cx = (min(_dx) + max(_dx)) / 2 if _dx else None      # round 5 port_outward: the drawing's centre line
    glyph_drv = _glyph_driven(c, sch) if getattr(rep, "glyph_ports", False) else {}   # round 7 (flag glyphio)

    def add_port(net):
        cls = (port_classes or {}).get(net) or classify_port(net)
        ts = terms[k_net(net)]
        if port_vertical and rep.ports != "label" and not port_dir.get(net):
            # round 6 (ALIGN primitives): a drain's pin hangs above it, a source's below it, a gate's at its side
            vert = [t for t in ts if t.escape == "U"] or [t for t in ts if t.escape == "D"]
            horiz = [t for t in ts if t.escape in ("L", "R")]
            outward = [t for t in horiz if dev_cx is not None and
                       ((t.escape == "L" and t.cell[0] * G < dev_cx * G) or (t.escape == "R" and t.cell[0] * G > dev_cx * G))]
            anchor = side = None
            if vert:
                anchor = min(vert, key=lambda t: (t.cell[0], t.cell[1]))
                side = anchor.escape
            elif not outward and len(horiz) >= 2 and len({t.cell[1] for t in horiz}) == 1:
                # a gate net shared by two facing gates: its pin stands above the middle of the gate wire (below it
                # runs the source bar of a common-source pair)
                xs = sorted(t.cell[0] for t in horiz)
                anchor = Terminal(net, ((xs[0] + xs[-1]) // 2, horiz[0].cell[1]), "U", ("virtual", net, "mid"))
                side = "U"
            if anchor is not None:
                pinst = _place_port(sch, anchor, net, side, blocked, avoid(net),
                                    sym=LIB["port_up" if side == "U" else "port_down"])
                if pinst is not None:
                    ts.append(Terminal(net, _cell(pinst.pin_xy("t")), "D" if side == "U" else "U",
                                       ("pin", pinst.id, "t")))
                    return
            if not outward and len(horiz) == 1:
                outward = horiz             # a lone inward gate (CMFB's GB): its lead points into the middle
            if outward:                     # a gate entered from outside: its pin at that side
                anchor = min(outward, key=lambda t: (t.escape != "L", t.cell[0]))
                pinst = _place_port(sch, anchor, net, anchor.escape, blocked, avoid(net), sym=LIB["port"])
                if pinst is not None:
                    ts.append(Terminal(net, _cell(pinst.pin_xy("t")), "L" if pinst.flipH else "R",
                                       ("pin", pinst.id, "t")))
                    return
        rg = [t for t in ts if t.escape == "U" and isinstance(t.owner, tuple) and len(t.owner) > 2
              and str(t.owner[1]).startswith("dev_") and str(t.owner[1])[4:] in rung_dirs and t.owner[2] == "g"]
        if rg and len(rg) == len(ts) and rep.ports != "label":
            # round 7 (rungs): the control pin of a switch across the axis stands above-left of its gate (the official
            # equalisers: s0 / s1 above-left of their switches, a wire right and down to the gate), else right above
            # it - never beside the gate on the channel's line. 'Left' is the side that the final mirror decision
            # turns left (Placement.rung_pin_side: the half of the intent's left port)
            anchor = min(rg, key=lambda t: (t.cell[0], t.cell[1]))
            psym = LIB[PORT_DIR.get(port_dir.get(net), "port")]
            pside = (getattr(pl, "rung_pin_side", None) or {}).get(str(anchor.owner[1])[4:], "L")
            pinst = _place_port(sch, anchor, net, pside, blocked, avoid(net), sym=psym, dys=(-40, -60, -80))
            if pinst is None:
                pinst = _place_port(sch, anchor, net, "U", blocked, avoid(net), sym=LIB["port_up"])
            if pinst is not None:
                if port_dir.get(net):
                    pinst.attrs["n2s_dir"] = port_dir[net]
                sch.meta.setdefault("port_rungs", []).append(net)
                esc = "D" if pinst.sym.name == "port_up" else ("L" if pinst.flipH else "R")
                ts.append(Terminal(net, _cell(pinst.pin_xy("t")), esc, ("pin", pinst.id, "t")))
                return
        rn = [t for t in ts if t.escape in ("L", "R") and isinstance(t.owner, tuple) and len(t.owner) > 2
              and str(t.owner[1]).startswith("dev_") and str(t.owner[1])[4:] in rung_dirs]
        if len(rn) == len(ts) == 2 and rn[0].cell[1] == rn[1].cell[1] and rep.ports != "label":
            # round 7 (rungs): the node between a rung's two members (vtune between the varactors) takes its pin
            # right above (else below) the middle of their wire, on the axis
            xs = sorted(t.cell[0] for t in rn)
            for side in ("U", "D"):
                anchor = Terminal(net, ((xs[0] + xs[1]) // 2, rn[0].cell[1]), side, ("virtual", net, "mid"))
                pinst = _place_port(sch, anchor, net, side, blocked, avoid(net),
                                    sym=LIB["port_up" if side == "U" else "port_down"])
                if pinst is not None:
                    if port_dir.get(net):
                        pinst.attrs["n2s_dir"] = port_dir[net]
                    sch.meta.setdefault("port_rungs", []).append(net)
                    ts.append(Terminal(net, _cell(pinst.pin_xy("t")), "D" if side == "U" else "U",
                                       ("pin", pinst.id, "t")))
                    return
        ud = (getattr(pl, "port_updown", None) or {}).get(net)
        if ud and rep.ports != "label":
            # round 7 (R4 part c, flag biastee): a bias-tee pin stands above (below) its vertical resistor, at the
            # drawing's edge, not beside it
            vt = [t for t in ts if t.escape == ud]
            if vt:
                anchor = min(vt, key=lambda t: ((t.cell[1] if ud == "U" else -t.cell[1]), t.cell[0]))
                pinst = _place_port(sch, anchor, net, ud, blocked, avoid(net),
                                    sym=LIB["port_up" if ud == "U" else "port_down"])
                if pinst is not None:
                    if port_dir.get(net):
                        pinst.attrs["n2s_dir"] = port_dir[net]
                    sch.meta.setdefault("port_updown", []).append(net)
                    ts.append(Terminal(net, _cell(pinst.pin_xy("t")), "D" if ud == "U" else "U",
                                       ("pin", pinst.id, "t")))
                    return
        ends = (getattr(pl, "port_ends", None) or {}).get(net)
        if ends and rep.ports != "label":
            # round 7 (R4, flag invcolumn): the input of an inverter-like column enters on the column's horizontal
            # line - in line with the one two-terminal element on its net (the TIA's feedback resistor), or midway
            # between two such elements stacked in one column (the adder's coupling capacitors)
            own = [t for t in ts if isinstance(t.owner, tuple) and len(t.owner) > 2
                   and t.owner[1] in {f"dev_{e}" for e in ends} and t.escape in ("L", "R")]
            anchor = None
            if len(own) == 1:
                anchor = own[0]
            elif len(own) >= 2 and len({(t.cell[0], t.escape) for t in own}) == 1:
                ys = sorted(t.cell[1] for t in own)
                anchor = Terminal(net, (own[0].cell[0], (ys[0] + ys[-1]) // 2), own[0].escape, ("virtual", net, "mid"))
            if anchor is not None:
                pinst = _place_port(sch, anchor, net, anchor.escape, blocked, avoid(net),
                                    sym=LIB[PORT_DIR.get(port_dir.get(net), "port")])
                if pinst is not None:
                    if port_dir.get(net):
                        pinst.attrs["n2s_dir"] = port_dir[net]
                    sch.meta.setdefault("port_lines", []).append(net)
                    ts.append(Terminal(net, _cell(pinst.pin_xy("t")), "L" if pinst.flipH else "R",
                                       ("pin", pinst.id, "t")))
                    return
        if net in glyph_drv and rep.ports != "label":
            # round 7 (flag glyphio): a port driven only by a gate glyph's output is an output: its pin leaves on the
            # side the output points to, beyond every device of the net (official clock generator: A-D right of the
            # gates they come from and of the delay chains they feed), at the output's height; port_outward and the
            # port axis do not move it
            anchor = _glyph_port_anchor(sch, net, ts, glyph_drv[net])
            if anchor is not None:
                side = anchor.escape
                bars = _bar_corridors(ts, blocked) if getattr(rep, "port_bar", False) else set()
                pinst = _place_port(sch, anchor, net, side, blocked, avoid(net) | bars,
                                    sym=LIB[PORT_DIR.get(port_dir.get(net), "port")])
                if pinst is not None:
                    if port_dir.get(net):
                        pinst.attrs["n2s_dir"] = port_dir[net]
                    sch.meta.setdefault("glyph_ports", []).append(net)
                    ts.append(Terminal(net, _cell(pinst.pin_xy("t")), "L" if pinst.flipH else "R",
                                       ("pin", pinst.id, "t")))
                    return
        if cls == "out":
            anchor = max(ts, key=lambda t: (t.escape == "R", t.cell[0]))
            side = "R"
        else:
            anchor = min(ts, key=lambda t: (t.escape != "L", t.cell[0]))
            side = "L"
        if anchor.escape in ("L", "R"):
            side = anchor.escape
        ref_cx, bar = dev_cx, False
        if getattr(rep, "port_axis", False) and dev_cx is not None:
            ref_cx, bar = _port_axis(sch, pl, ts, dev_cx)
        if getattr(rep, "port_outward", False) and ref_cx is not None and not bar:
            mx = sum(t.cell[0] for t in ts) / len(ts)
            if all(t.cell[0] < ref_cx for t in ts) or (mx < ref_cx - 2 and cls != "out"):
                anchor, side = min(ts, key=lambda t: (t.cell[0], t.escape != "L")), "L"
            elif all(t.cell[0] > ref_cx for t in ts) or mx > ref_cx + 2:
                anchor, side = max(ts, key=lambda t: (t.cell[0], t.escape == "R")), "R"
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
        if getattr(rep, "port_tap", False) and side in ("L", "R"):
            # round 6: a pin of a net joining two stacked devices (a bottom pin straight above a top pin, facing each
            # other: the output node of a cascode stack) is tapped from the middle of the wire between them, as the
            # official drawings draw an output, not hung off one transistor pin (whose side its text may block)
            tap = None
            for up in ts:
                for lo in ts:
                    if (up is not lo and up.escape == "D" and lo.escape == "U" and up.cell[0] == lo.cell[0]
                            and up.cell[0] == anchor.cell[0] and lo.cell[1] - up.cell[1] >= 4
                            and not any(t.cell[0] == up.cell[0] and up.cell[1] < t.cell[1] < lo.cell[1] for t in ts)):
                        tap = (up, lo)
            if tap is not None:
                up, lo = tap
                mid = Terminal(net, (up.cell[0], (up.cell[1] + lo.cell[1]) // 2), side, ("virtual", net, "tap"))
                pinst = _place_port(sch, mid, net, side, blocked, avoid(net) | bars, sym=psym)
                if pinst is not None:
                    sch.meta.setdefault("port_taps", []).append(net)
        if bars and pinst is None:                  # round 4: keep the net's gate bars free of its port terminal
            pinst = _place_port(sch, anchor, net, side, blocked, avoid(net) | bars, sym=psym)
            if pinst is None:                       # no room off the bar: a terminal on it beats losing the port pin
                sch.meta.setdefault("port_on_bar", []).append(net)
        if pinst is None:
            pinst = _place_port(sch, anchor, net, side, blocked, avoid(net), sym=psym)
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
    for net in sorted(port_nets):
        if k_net(net) not in terms or net in label_nets:
            continue
        add_port(net)

    # A one-pin internal source net still needs a visible named stub. Without a second
    # terminal the router emits no edge, leaving the device pin unattached in saved geometry.
    # Explicit ports/rails keep their own representation; requested label cuts handle themselves.
    if cfg.profile == "r3":
        boundary_nets = set(c.ports or ()) | {p.name for p in (c.interface.ports or ())}
        # port_nets=set() intentionally suppresses boundary names; those pins do not
        # become internal merely because the caller requested an anonymous drawing.
        if cfg.port_policy == "interface":
            boundary_nets.update(_interface_ports(c)[0])
        else:
            boundary_nets.update(n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk"))
        for net in sorted(c.nets()):
            ts = terms.get(k_net(net), ())
            if (rs.is_rail(net) or net in port_nets or net in boundary_nets or net in label_nets
                    or len(ts) != 1):
                continue
            terminal = ts[0]
            if terminal.owner[0] != "pin" or not terminal.owner[1].startswith("dev_"):
                continue
            lab = _place_label(sch, terminal, net, blocked, avoid(net))
            if lab is None:
                sch.meta.setdefault("singleton_unresolved", []).append(net)
                continue
            ts.append(label_terminal(lab, terminal, k_net(net)))
            sch.meta.setdefault("singleton_named_nets", []).append(net)

    # nets requested as labels: each pin gets its own label -- all-or-nothing, otherwise the
    # net stays a routed wire (a pin without its label would silently drop out of the net)
    for net in sorted(label_nets):
        if k_net(net) not in terms:
            continue
        snapshot = set(blocked)
        new = []
        keep_port = net in port_nets and getattr(rep, "label_port", "drop") == "keep" and rep.ports != "label"
        port_term = None
        if keep_port:                       # round 4: one pin of a labelled port net takes the port terminal
            ts = terms[k_net(net)]
            cls = (port_classes or {}).get(net) or classify_port(net)
            if cls == "out":
                anchor = max(ts, key=lambda t: (t.escape == "R", t.cell[0]))
            else:
                anchor = min(ts, key=lambda t: (t.escape != "L", t.cell[0]))
            go = [t for t in ts if net in glyph_drv and t.owner[0] == "pin"
                  and (t.owner[1], t.owner[2]) == glyph_drv[net]]
            if go and go[0].escape in ("L", "R"):
                anchor = go[0]              # round 7 (flag glyphio): the port terminal at the driving glyph's output
            side = anchor.escape if anchor.escape in ("L", "R") else ("R" if cls == "out" else "L")
            pinst = _place_port(sch, anchor, net, side, blocked, avoid(net),
                                sym=LIB[PORT_DIR.get(port_dir.get(net), "port")])
            if pinst is not None:
                if port_dir.get(net):
                    pinst.attrs["n2s_dir"] = port_dir[net]
                port_term = (anchor, pinst)
        for t in terms[k_net(net)]:
            if port_term is not None and t is port_term[0]:
                continue
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is None:
                break
            new.append((t, lab))
        need = len(terms[k_net(net)]) - (1 if port_term is not None else 0)
        if len(new) < need:
            for _, lab in new:
                sch.insts.pop(lab.id, None)
            if port_term is not None:
                sch.insts.pop(port_term[1].id, None)
            blocked.clear()
            blocked.update(snapshot)
            sch.meta.setdefault("label_rollbacks", []).append(net)
            if net in port_nets:            # drawn as wire after all: it still needs its port terminal (name)
                add_port(net)
            continue
        terms.pop(k_net(net))
        for i, (t, lab) in enumerate(new):
            terms[k_lab(net, i)] = [t, label_terminal(lab, t, k_lab(net, i))]
        if port_term is not None:           # the anchor pin is wired to the port terminal; labels join by name
            anchor, pinst = port_term
            pt = Terminal(net, _cell(pinst.pin_xy("t")), "L" if pinst.flipH else "R", ("pin", pinst.id, "t"))
            terms[k_lab(net, len(new))] = [anchor, pt]
            sch.meta.setdefault("label_ports_kept", []).append(net)

    # ---------------------------------------------------------------- split nets (round 6)
    split_toward = {}
    split_wired = set(getattr(pl, "split_wired", None) or ())     # round 7 (latch-side): see below
    post_far = []
    # a net joining two drawn blocks (Placement.split_nets = {net: devices of the far block}, n2s.logic_template.
    # block_beside): each far-block pin is named by a label at the pin, the near piece is wired as usual and named
    # once after routing - two pieces joined by name, as the official ALIGN comparator joins its NOR latch to its core
    for net, far in sorted((getattr(pl, "split_nets", None) or {}).items()):
        key = k_net(net)
        ts = terms.get(key)
        if not ts:
            continue
        far_ts = [t for t in ts if isinstance(t.owner, tuple) and t.owner[0] == "pin"
                  and t.owner[1] in sch.insts and sch.insts[t.owner[1]].dev in far]
        near_ts = [t for t in ts if t not in far_ts]
        if not far_ts or not near_ts:
            continue
        if net in split_wired and len(far_ts) >= 2:
            # round 7 (latch-side, flag sidesplit; Placement.split_wired): the far block's pins on the net are wired
            # as one piece of their own and, like the near piece, named once after routing - one name per block, as
            # the official unclocked comparator joins its output buffer to the latch by Vop / Von - not a label per pin
            fkey = k_lab(net, 2000)
            terms[key] = near_ts
            terms[fkey] = far_ts
            post_far.append((net, fkey, (sum(t.cell[0] for t in near_ts) / len(near_ts),
                                         sum(t.cell[1] for t in near_ts) / len(near_ts))))
            if net not in port_nets:
                split_toward[net] = (sum(t.cell[0] for t in far_ts) / len(far_ts),
                                     sum(t.cell[1] for t in far_ts) / len(far_ts))
                post_name.append(net)
            sch.meta.setdefault("split_nets", []).append(net)
            continue
        snapshot = set(blocked)
        new = []
        for t in far_ts:
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is None:
                break
            new.append((t, lab))
        if len(new) < len(far_ts):
            for _, lab in new:
                sch.insts.pop(lab.id, None)
            blocked.clear()
            blocked.update(snapshot)
            sch.meta.setdefault("split_rollbacks", []).append(net)
            continue
        terms[key] = near_ts
        for i, (t, lab) in enumerate(new):
            terms[k_lab(net, 1000 + i)] = [t, label_terminal(lab, t, k_lab(net, 1000 + i))]
        if net not in port_nets:
            # the near piece is named after routing, on its wire nearest the far block (a label placed on a pin
            # before routing can close a channel of the denser block)
            split_toward[net] = (sum(t.cell[0] for t in far_ts) / len(far_ts), sum(t.cell[1] for t in far_ts) / len(far_ts))
            post_name.append(net)
        sch.meta.setdefault("split_nets", []).append(net)
    # round 7 (flag biasnames): a bias voltage generated in one block and used as a gate bias in others (Placement.
    # split_named = {net: devices of the generator block}) is drawn as two wired pieces - the generator's and the gate
    # bar(s) of the other blocks - each named once by a label (after routing; a one-pin piece at its pin), as the
    # official drawings join a bias generator to the cascode gates by name; a port terminal of the net stays with the
    # piece of its nearest device pin
    post_named = []
    for net, far in sorted((getattr(pl, "split_named", None) or {}).items()):
        key = k_net(net)
        ts = terms.get(key)
        if not ts or net in (getattr(pl, "split_nets", None) or {}):   # a split net of the loop above stays as it is
            continue
        dev_of = {id(t): sch.insts[t.owner[1]].dev for t in ts if isinstance(t.owner, tuple) and t.owner[0] == "pin"
                  and t.owner[1] in sch.insts and sch.insts[t.owner[1]].role == "device"}
        far_ts = [t for t in ts if dev_of.get(id(t)) in far]
        near_ts = [t for t in ts if id(t) in dev_of and dev_of[id(t)] not in far]
        if not far_ts or not near_ts:
            continue
        for t in ts:
            if id(t) not in dev_of:
                d_far = min(abs(u.cell[0] - t.cell[0]) + abs(u.cell[1] - t.cell[1]) for u in far_ts)
                d_near = min(abs(u.cell[0] - t.cell[0]) + abs(u.cell[1] - t.cell[1]) for u in near_ts)
                (far_ts if d_far < d_near else near_ts).append(t)
        snapshot = set(blocked)
        done, placed, ok = [], [], True
        for pkey, piece, other in ((key, near_ts, far_ts), (k_lab(net, 2000), far_ts, near_ts)):
            toward = (sum(t.cell[0] for t in other) / len(other), sum(t.cell[1] for t in other) / len(other))
            if len(piece) == 1:
                lab = _place_label(sch, piece[0], net, blocked, avoid(net))
                if lab is None:
                    ok = False
                    break
                placed.append(lab)
                done.append((pkey, [piece[0], label_terminal(lab, piece[0], pkey)], None))
            else:
                done.append((pkey, list(piece), toward))
        if not ok:
            for lab in placed:
                sch.insts.pop(lab.id, None)
            blocked.clear()
            blocked.update(snapshot)
            sch.meta.setdefault("split_rollbacks", []).append(net)
            continue
        terms.pop(key)
        for pkey, piece, toward in done:
            terms[pkey] = piece
            if toward is not None:
                post_named.append((pkey, net, toward))
        sch.meta.setdefault("split_named", []).append(net)

    # ---------------------------------------------------------------- lone pins (round 5)
    if getattr(rep, "lone_labels", False):
        for key in sorted(terms, key=str):
            ts = terms[key]
            if len(ts) != 1 or not (isinstance(ts[0].owner, tuple) and ts[0].owner[0] == "pin"):
                continue
            net = base_net(key)
            lab = _place_label(sch, ts[0], net, blocked, avoid(net))
            if lab is not None:
                terms[key] = [ts[0], label_terminal(lab, ts[0], key)]
                sch.meta.setdefault("lone_pin_labels", []).append(net)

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
    ctx = {"route_kw": route_kw, "regions": regions}
    if caption_plan is not None:
        # Include every fixed rail/label/container in the pre-route check. No
        # pin escape is allowed to carve a channel through the text envelope.
        final_plan = plan_caption_envelopes(sch, caption_contract)
        if final_plan.index != caption_plan.index:
            raise CaptionRealizationRejected("caption_plan_changed_before_routing")
        guard = caption_plan.index
        for terminals in [list(t for t,_ in pin_terms), *terms.values()]:
            for terminal in terminals:
                ex, ey = DIRS[terminal.escape]
                p = (terminal.cell[0]*G, terminal.cell[1]*G)
                q = ((terminal.cell[0]+ex)*G, (terminal.cell[1]+ey)*G)
                if not guard.edge_clear(p,q):
                    raise CaptionRealizationRejected("caption_blocks_pin_escape")
        from .route import Router, RoutingRejection
        prebuilt_guard = Router(bounds,set(),caption_guard=guard)
        for key,(edges,_) in bus_edges.items():
            try:
                prebuilt_guard.validate_edges(key,edges)
            except RoutingRejection as exc:
                raise CaptionRealizationRejected("caption_fixed_bus_collision") from exc
        ctx["caption_guard"] = guard
    if rname not in ("anchor", "anchor_rrr0", "blind0"):
        ctx["insts"] = sch.insts
    res = ROUTERS[rname](terms, blocked, bounds, reserved, cfg.router, **ctx)
    rt = res.router
    if caption_plan is not None and res.failed:
        # Existing explicit source/intended label cuts were already represented
        # in terms. New emergency signal cuts cannot rescue guarded failures.
        raise CaptionRealizationRejected("caption_route_unconnected", routed=True,
                                         report={"failed": sorted(map(str,res.failed))})
    for key, (edges, keep_cells) in bus_edges.items():      # pre-drawn rail buses (rail_bus)
        if caption_plan is not None:
            try:
                rt.validate_edges(key,edges)
                rt._caption_edges.setdefault(key,set()).update(edges)
            except RoutingRejection as exc:
                raise CaptionRealizationRejected("caption_fixed_bus_collision",routed=True) from exc
        res.net_edges[key] = set(edges)
        terms.setdefault(key, [])
        sch.meta.setdefault("_bus_keep", {})[key] = keep_cells

    # unroutable leftovers -> net labels on every disconnected piece (connectivity stays exact)
    unresolved = []
    prune = getattr(rep, "rail_prune", False)       # round 7 (generality follow-up), see below

    def _glyph_term(t):
        from .schematic import RAIL_ROLES
        own = t.owner
        return (isinstance(own, tuple) and len(own) > 2 and own[0] == "pin" and own[1] in sch.insts
                and sch.insts[own[1]].role in RAIL_ROLES)
    for key, leftovers in res.failed.items():
        net = base_net(key)
        edges = res.net_edges.setdefault(key, set())
        connected = [t for t in terms[key] if t not in leftovers]
        if prune:
            # round 7 (generality follow-up, Repr.rail_prune): a rail glyph the router could not join to its pins (the
            # D = S tie glyph of NSX-dev c_e93952bb6c34; a per-pin glyph beside a kept block in some ALIGN mixer
            # candidates) is removed, not named: the pins' piece takes the rail name by a label like every failed
            # piece, and a glyph attached to nothing, or only to a label of its own, reads as a connection not drawn
            alone = bool(connected) and not edges and all(_glyph_term(t) for t in connected)
            gone = [t for t in leftovers if _glyph_term(t)] + (connected if alone else [])
            leftovers = [t for t in leftovers if not _glyph_term(t)]
            if alone:
                connected = []
            for t in gone:
                sch.insts.pop(t.owner[1], None)
                sch.meta.setdefault("pruned_rail_glyphs", []).append(net)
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
        lab = _place_label_near(sch, terms[k_net(net)], edges, net, blocked, avoid(net) | _wire_cells(res),
                                toward=split_toward.get(net))
        if lab is not None:
            lt0, lab_inst = lab
            if connect_to_tree(rt, k_net(net), lt0, edges, terms[k_net(net)]):
                continue
            sch.insts.pop(lab_inst.id, None)
        sch.meta.setdefault("unnamed_ports", []).append(net)
    for net, fkey, toward in post_far:          # round 7 (latch-side): each wired far piece named once, near side
        if fkey in res.failed or fkey not in terms:
            continue                            # a failed piece is already named piece by piece above
        edges = res.net_edges.setdefault(fkey, set())
        lab = _place_label_near(sch, terms[fkey], edges, net, blocked, avoid(net) | _wire_cells(res), toward=toward)
        if lab is not None:
            lt0, lab_inst = lab
            if connect_to_tree(rt, fkey, lt0, edges, terms[fkey]):
                continue
            sch.insts.pop(lab_inst.id, None)
        sch.meta.setdefault("unnamed_split_pieces", []).append(net)
    for key, net, toward in post_named:     # round 7 (flag biasnames): each wired piece of a split bias net, one name
        if key in res.failed or key not in terms:
            continue
        edges = res.net_edges.setdefault(key, set())
        lab = _place_label_near(sch, terms[key], edges, net, blocked, avoid(net) | _wire_cells(res), toward=toward)
        if lab is not None:
            lt0, lab_inst = lab
            if connect_to_tree(rt, key, lt0, edges, terms[key]):
                continue
            sch.insts.pop(lab_inst.id, None)
        sch.meta.setdefault("unnamed_split", []).append(net)
    if unresolved:
        sch.meta["unresolved"] = sorted(set(unresolved))

    # ---------------------------------------------------------------- wires + dots
    dot_id = 0
    for key, edges in res.net_edges.items():
        net = base_net(key)
        keep = {t.cell for t in terms.get(key, [])} | set(sch.meta.get("_bus_keep", {}).get(key, ()))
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
    if "_bus_keep" in sch.meta:
        sch.meta["rail_buses"] = len(sch.meta.pop("_bus_keep"))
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
        _text_blocks(sch, c, cfg, rs, plan, rep)
    if cfg.profile == "r3":
        if caption_plan is not None:
            refine_device_text_guarded(sch, caption_contract)
        else:
            _refine_device_text(sch)
        if cfg.port_policy == "interface":
            if not preserve_declared_boundary:
                sch.meta["explicit_port_nets_override"] = sorted(port_nets)
            _unconnected_interface_ports(sch, c, include_used=preserve_declared_boundary)
    if caption_plan is not None:
        from .drawio import to_drawio
        sch.meta["whole_caption_envelope_clear"] = require_saved_caption_envelopes(
            to_drawio(sch,writer="object"), caption_contract)
    return sch


def _reserve_rail_exits(sch, terms, blocked, reserved):
    """Keep later port/label bodies out of placed rail terminals' entry corridors."""
    for key, terminals in terms.items():
        for t in terminals:
            if not isinstance(t.owner, tuple) or len(t.owner) < 3:
                continue
            inst = sch.insts.get(t.owner[1])
            if inst is None or inst.role not in ("gnd", "vdd", "vneg", "body"):
                continue
            ex, ey = DIRS[t.escape]
            for k in (1, 2):
                cell = (t.cell[0] + k * ex, t.cell[1] + k * ey)
                if cell not in blocked:
                    reserved.setdefault(cell, base_net(key))


def _unconnected_interface_ports(sch, c, *, include_used=False):
    """Preserve declared boundaries after rail pruning and named-label recovery.

    Unused formals remain isolated. A used formal whose last typed carrier was
    pruned gets an actual port and named stub only when its net is already named
    visibly; source fields never stand in for a drawn connection.
    """
    from .netlist import PortDecl
    from .binding import _read_view
    from . import railspec

    declared = [p for p in (c.interface.ports or []) if p.source in ("declared", "cli")]
    if not declared:
        declared = [PortDecl(n, i, source="declared") for i, n in enumerate(c.ports)]
    if not declared:
        return
    key = lambda n: railspec.key(n, c.interface)
    connected = {key(n) for n in c.nets()}
    view = _read_view(sch)
    named, boundary = set(), set()
    for item in view.items:
        if item.kind not in ("label", "port", "rail"):
            continue
        name = (railspec.resolve(item.glyph, item.text, c.interface, view.alias_cells)
                if item.kind == "rail" else item.text)
        if not isinstance(name, str) or not name:
            continue
        named.add(key(name))
        if item.kind in ("port", "rail"):
            boundary.add(key(name))
    missing = [p for p in declared if key(p.name) not in boundary
               and (key(p.name) not in connected or include_used)]
    if not missing:
        return
    x0, _, _, y1 = sch.bounds()
    for inst in sch.insts.values():
        box = _label_box(inst)
        if box:
            x0, y1 = min(x0, box[0]), max(y1, box[3])
    x, y = int(x0) - int(x0) % G, int(y1) + BLOCK_GAP
    y += (-y) % G
    for port in missing:
        k = key(port.name)
        if k in boundary:
            continue
        used = k in connected
        if used and k not in named:
            sch.meta.setdefault("interface_boundary_unresolved", []).append(port.name)
            continue
        sym = LIB[PORT_DIR.get(port.direction, "port")]
        iid = f"port_{port.name}"
        while iid in sch.insts:
            iid += "_boundary"
        # Used boundaries get an on-grid terminal and a visible same-net stub.
        iy = y - sym.pins["t"][1] if used else y
        inst = Inst(iid, sym, x, iy, label=port.name, role="port", net=port.name)
        if port.direction:
            inst.attrs["n2s_dir"] = port.direction
        sch.add(inst)
        if used:
            px, py = inst.pin_xy("t")
            ex, ey = DIRS[_escape(inst, "t")]
            end = (px + 4 * G * ex, py + 4 * G * ey)
            label_sym = _netlabel_symbol(port.name)
            lx, ly = label_sym.pins["t"]
            lid = f"boundary_label_{port.name}"
            while lid in sch.insts:
                lid += "_boundary"
            sch.add(Inst(lid, label_sym, end[0] - lx, end[1] - ly,
                         role="netlabel", net=port.name, label=port.name))
            sch.wires.append(Wire(port.name, [(px, py), end]))
            sch.meta.setdefault("preserved_interface_ports", []).append(port.name)
        boundary.add(k)
        y += max(sym.h, 2 * G) + BLOCK_GAP
        y += (-y) % G


# ============================================================================================ rail buses (round 5)
def _bus_runs(ts, net, esc, y, others):
    """Round 7 (Repr.rail_runs): the pins `ts` of one bus group (sorted by x) cut into runs at every pin of another net
    that leaves the same pin row y the same way (esc) between two of them. Such a pin's exit is reserved only 2 cells
    deep, so a bus over it sits 3+ cells away and closes it in between the bus and the neighbouring stubs (the official
    drawings give those rail pins their own tee). Returns [[Terminal, ...], ...] in x order."""
    cut = sorted({t.cell[0] for t, n in others if n != net and t.escape == esc and t.cell[1] == y})
    runs, cur = [], [ts[0]]
    for a, b in zip(ts, ts[1:]):
        if any(a.cell[0] < x < b.cell[0] for x in cut):
            runs.append(cur)
            cur = []
        cur.append(b)
    runs.append(cur)
    return runs


def _rail_buses(sch, rail_jobs, rs, blocked, avoid, rail_text, k_rail, bus_edges, nid, others=None):
    """Join the rail pins of one row into one bus (designer style). Pins of one rail net whose escape is the glyph's
    side (supply 'U', ground 'D') and whose cells share a row form a group; a group of >= 2 pins gets straight stubs to
    a horizontal bus k cells away (k = 2..6, the first with every cell free) and ONE glyph on the bus. Wires are drawn
    here (edges injected after routing, cells blocked before it); a group that does not fit keeps its local glyphs.
    others (round 7, Repr.rail_runs): every device pin as (terminal, net); each group is then cut into runs
    (`_bus_runs`), each run of >= 2 pins gets its own bus and a lone pin keeps its local glyph. None = round 5.
    Returns (remaining rail_jobs, nid)."""
    groups = {}
    for t, net in rail_jobs:
        g = rs.glyph_of.get(net)
        want = "U" if g == "vdd" else "D" if g in ("gnd", "vneg") else None
        own = sch.insts.get(t.owner[1]) if isinstance(t.owner, tuple) and len(t.owner) > 2 else None
        if own is not None and str(own.sym.name).startswith("sw_") and t.owner[2] == "b":
            continue                 # review 2: a horizontal chain switch keeps a local bulk glyph (no bus under the chain)
        if want and t.escape == want:
            groups.setdefault((net, t.escape, t.cell[1]), []).append(t)
    if others is not None:          # round 7 (rail_runs): each run of a group is a group of its own (key + run index)
        groups = {(*key, i): run for key, ts in groups.items()
                  for i, run in enumerate(_bus_runs(sorted(ts, key=lambda t: t.cell[0]), *key, others)
                                          if len({t.cell[0] for t in ts}) == len(ts) else [ts])}
    used = set()
    for (net, esc, y, *_), ts in sorted(groups.items(), key=lambda kv: (str(kv[0][0]), *kv[0][1:])):  # round 7: *_
        if len(ts) < 2:
            continue
        ts = sorted(ts, key=lambda t: t.cell[0])
        xs = [t.cell[0] for t in ts]
        if len(set(xs)) != len(xs):
            continue
        ey = -1 if esc == "U" else 1
        sym = LIB[rs.glyph_of[net]]
        av = avoid(net)
        done = False
        for k in range(2, 7):
            yb = y + ey * k
            stubs = [(x, y + ey * j) for x in xs for j in range(1, k + 1)]
            bus = [(x, yb) for x in range(xs[0], xs[-1] + 1)]
            if any(cc in av for cc in stubs + bus):
                continue
            mid = (xs[0] + xs[-1]) / 2
            for xg in sorted(range(xs[0], xs[-1] + 1), key=lambda x: (abs(x - mid), x)):
                if sym.name == "vdd":
                    x0, y0 = xg * G - 10, yb * G - sym.h
                else:
                    x0, y0 = xg * G - 10, yb * G
                text = rail_text(net)
                inst = Inst(id=f"rail{nid + 1}", sym=sym, x=x0, y=y0, role=sym.name, net=net,
                            label=(net if text is None else text))
                box = (x0, y0 + (0 if sym.name == "vdd" else G), x0 + sym.w, y0 + sym.h - (G if sym.name == "vdd" else 0))
                lb = _label_box(inst)
                if not _free(box, av) or (lb and not _free(lb, av)) or \
                        (sch.meta.get("profile") == "r3" and not _rail_text_clear(inst, sch)):
                    continue
                nid += 1
                if _cell(inst.pin_xy("t")) != (xg, yb):
                    nid -= 1
                    continue
                sch.add(inst)
                _block_inst(inst, blocked)
                if lb:
                    _block_box(lb, blocked)
                edges = set()
                for x in xs:
                    for j in range(0, k):
                        a, b = (x, y + ey * j), (x, y + ey * (j + 1))
                        edges.add((min(a, b), max(a, b)))
                for x in range(xs[0], xs[-1]):
                    edges.add(((x, yb), (x + 1, yb)))
                blocked.update(stubs + bus)
                bus_edges[k_rail(net, nid)] = (edges, {t.cell for t in ts} | {(xg, yb)})
                used.update(id(t) for t in ts)
                done = True
                break
            if done:
                break
    return [(t, n) for t, n in rail_jobs if id(t) not in used], nid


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


def _expand_for_glyphs(sch, pl, px, py):
    """Round 5: a symbol wider (taller) than its slot (a gate / amplifier glyph) widens its own column (row) only:
    columns right of it move right by the excess, its own column by half of it (the symbol stays centred in the wider
    slot); rows below a tall symbol move down. Order, rows and mirror axes of every other device are kept."""
    devices = [i for i in sch.insts.values() if i.role == "device" and i.dev in pl.col]
    ex_c, ex_r = {}, {}
    for i in devices:
        c, r = pl.col[i.dev], pl.row[i.dev]
        over_w = i.sym.w - (px - 60)
        over_h = i.sym.h - (py - 60)
        if over_w > 0:
            ex_c[c] = max(ex_c.get(c, 0), over_w)
        if over_h > 0:
            ex_r[r] = max(ex_r.get(r, 0), over_h)
    if not ex_c and not ex_r:
        return

    def snap(v):
        return int(math.ceil(v / (2 * G)) * 2 * G)
    ex_c = {k: snap(v) for k, v in ex_c.items()}
    ex_r = {k: snap(v) for k, v in ex_r.items()}
    for i in devices:
        c, r = pl.col[i.dev], pl.row[i.dev]
        i.x += sum(v for k, v in ex_c.items() if k < c) + ex_c.get(c, 0) // 2
        i.y += sum(v for k, v in ex_r.items() if k < r)
    sch.meta["glyph_clearance"] = {"cols": ex_c, "rows": ex_r}


def _apply_align(sch, pl):
    """Vertical alignment rules of a template placement (Placement.align), after the glyph / text clearances and
    before any cell is blocked: 'center_between' puts a symbol's centre halfway between two pins (an amplifier on
    the mirror axis of its two halves), 'pin_to_pin' moves a symbol so that one of its pins is level with an anchor
    pin (a capacitor on the amplifier input line). Only y changes; columns and the left/right order are kept."""
    def inst(d):
        return sch.insts.get(f"dev_{d}")

    def pin_y(d, role):
        i = inst(d)
        if i is None:
            return None
        for srole, drole in (i.pin_map or {}).items():
            if drole == role:
                return i.pin_xy(srole)[1]
        return None
    done = []
    for rule in pl.align:
        if rule[0] == "center_between":
            _, dev, (a, ra), (b, rb) = rule
            i, ya, yb = inst(dev), pin_y(a, ra), pin_y(b, rb)
            if i is None or ya is None or yb is None:
                continue
            i.y = int(round(((ya + yb) / 2 - i.sym.h / 2) / G)) * G
        elif rule[0] == "pin_to_pin":
            _, dev, role, anchor, arole = rule
            i, ya, yb = inst(dev), pin_y(anchor, arole), pin_y(dev, role)
            if i is None or ya is None or yb is None:
                continue
            i.y += ya - yb
        else:
            continue
        done.append(rule[0] + ":" + str(rule[1]))
    sch.meta["template_align"] = done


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


def _refine_device_text(sch, *, edge_fallback=False, line_gap_fallback=False,
                        profile=None, caption_source_xml=None):
    """One bounded, geometry-checked text-only repair pass after routing.

    Padding all wire obstacles also blocks legitimate MOS terminal escapes.
    Instead, try vertical text offsets up to 12 px without moving any terminal,
    wire, dot or device. Accept only a strict improvement under unchanged G1-G6,
    counting all scene text so a repair cannot transfer a collision to a port.
    The explicit R3-only edge_fallback adds finite obstacle-edge proposals after
    the legacy passes; normal drawing/search callers keep their existing result.
    """
    from dataclasses import replace
    from .display import (check_lines, scene_from_drawio, visual_diagnostics, text_box,
                          rect_distance, OWN_MARGIN_PX)
    from .drawio import to_drawio
    if edge_fallback and line_gap_fallback:
        raise ValueError("caption fallbacks cannot be combined")
    if (edge_fallback or line_gap_fallback) and (profile != "r3" or sch.meta.get("profile") == "r2"):
        raise ValueError("caption fallback requires an explicit R3 profile context")
    if line_gap_fallback:
        if sch.meta.get('profile') not in (None,'r3'):
            raise ValueError("caption fallback requires an explicit R3 profile context")
        _line_gap_preflight(sch, caption_source_xml)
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
    fallback = []
    if sch.meta.get("profile") != "r2":
        for iid in sorted(sch.insts):
            inst = sch.insts[iid]
            own = checks.get(iid, [])
            if inst.role != "device" or "\n" not in inst.label or not any(
                    reason.startswith("G4:") for line in own for reason in line.reasons):
                continue
            cell = next((t for t in scene.texts if t.id == iid), None)
            body = scene.bodies.get(iid)
            box = text_box(cell) if cell is not None else None
            if body is None or box is None:
                continue
            before = current
            original_attrs = dict(inst.attrs)
            best = None
            tried = 0

            def acceptable(cs, bound):
                if not cs.get(iid) or any(line.reasons for line in cs[iid]) or score(cs) >= bound:
                    return False
                return all(cid in checks and line.index < len(checks[cid]) and
                           set(line.reasons).issubset(checks[cid][line.index].reasons)
                           for cid, lines in cs.items() if cid != iid for line in lines)

            for anchor, dx, dy in _body_text_anchors(body, box):
                tried += 1
                trial_cell = replace(cell, offset=(cell.offset[0] + dx, cell.offset[1] + dy))
                trial = replace(scene, texts=[trial_cell if t.id == iid else t for t in scene.texts])
                checked = check_lines(trial)
                bound = best[0] if best is not None else current
                if not acceptable(checked, bound):
                    continue
                # A scene-only alternative is not accepted until the actual
                # writer offsets have been serialized and checked again.
                if dx:
                    inst.attrs["n2s_label_dx"] = str(float(original_attrs.get("n2s_label_dx", 0)) + dx)
                if dy:
                    inst.attrs["n2s_label_dy"] = str(float(original_attrs.get("n2s_label_dy", 0)) + dy)
                try:
                    actual_scene = scene_from_drawio(to_drawio(sch, writer="object"))
                    actual_checks = check_lines(actual_scene)
                    if acceptable(actual_checks, bound):
                        best = (score(actual_checks), anchor, dx, dy, actual_scene, actual_checks, dict(inst.attrs))
                finally:
                    inst.attrs.clear()
                    inst.attrs.update(original_attrs)
                if best is not None and best[0] == (0, 0):
                    break
            record = {"cell": iid, "proposals_checked": tried, "accepted": best is not None,
                      "before": before, "before_issues": [
                          {"line": line.index, "reasons": list(line.reasons)} for line in own if line.reasons]}
            if best is not None:
                current, anchor, dx, dy, scene, checks, accepted_attrs = best
                inst.attrs.clear()
                inst.attrs.update(accepted_attrs)
                record.update(anchor=anchor, dx=dx, dy=dy, after=current, after_issues=[],
                              actual_serialized_scene_checked=True)
            fallback.append(record)
            if current == (0, 0):
                break
    edges = []
    if edge_fallback:
        for iid in sorted(sch.insts):
            inst = sch.insts[iid]
            own = checks.get(iid, [])
            if inst.role != "device" or "\n" not in inst.label or not any(
                    reason.startswith("G4:") for line in own for reason in line.reasons):
                continue
            cell = next((t for t in scene.texts if t.id == iid), None)
            body = scene.bodies.get(iid)
            box = text_box(cell) if cell is not None else None
            if body is None or box is None:
                continue
            own_distance = rect_distance(box, body)
            blockers = sorted((rect_distance(box, b), b, bid) for bid, b in scene.bodies.items()
                              if bid != iid and rect_distance(box, b) - own_distance < OWN_MARGIN_PX)
            considered = blockers[:4]
            original_attrs = dict(inst.attrs)
            before = current
            best = None
            tried = 0

            def edge_acceptable(cs, bound):
                if not cs.get(iid) or any(line.reasons for line in cs[iid]) or score(cs) >= bound:
                    return False
                return all(cid in checks and line.index < len(checks[cid]) and
                           set(line.reasons).issubset(checks[cid][line.index].reasons)
                           for cid, lines in cs.items() if cid != iid for line in lines)

            for formula, bid, dx, dy in _obstacle_edge_text_anchors(body, box, considered):
                tried += 1
                trial_cell = replace(cell, offset=(cell.offset[0] + dx, cell.offset[1] + dy))
                trial = replace(scene, texts=[trial_cell if t.id == iid else t for t in scene.texts])
                bound = best[0] if best is not None else current
                if not edge_acceptable(check_lines(trial), bound):
                    continue
                if dx:
                    inst.attrs["n2s_label_dx"] = str(float(original_attrs.get("n2s_label_dx", 0)) + dx)
                if dy:
                    inst.attrs["n2s_label_dy"] = str(float(original_attrs.get("n2s_label_dy", 0)) + dy)
                try:
                    actual_scene = scene_from_drawio(to_drawio(sch, writer="object"))
                    actual_checks = check_lines(actual_scene)
                    if edge_acceptable(actual_checks, bound):
                        best = (score(actual_checks), formula, bid, dx, dy, actual_scene,
                                actual_checks, dict(inst.attrs))
                finally:
                    inst.attrs.clear()
                    inst.attrs.update(original_attrs)
                if best is not None and best[0] == (0, 0):
                    break
            record = {"cell": iid, "blockers": [
                {"cell": bid, "box": b, "distance": distance} for distance, b, bid in blockers],
                "considered_blockers": len(considered), "blockers_capped": len(blockers) > 4,
                "proposals_checked": tried, "accepted": best is not None, "before": before,
                "before_issues": [{"line": line.index, "reasons": list(line.reasons)}
                                  for line in own if line.reasons]}
            if best is not None:
                current, formula, bid, dx, dy, scene, checks, accepted_attrs = best
                inst.attrs.clear()
                inst.attrs.update(accepted_attrs)
                record.update(formula=formula, blocker=bid, dx=dx, dy=dy, after=current,
                              after_issues=[], actual_serialized_scene_checked=True)
            else:
                record["after_issues"] = record["before_issues"]
            edges.append(record)
            if current == (0, 0):
                break
    sch.meta["text_refinement"] = {"max_shift": 12, "changes": changes, "final_score": current,
                                    "wire_geometry_changed": False}
    if fallback:
        sch.meta["text_refinement"]["local_max_shift"] = sch.meta["text_refinement"].pop("max_shift")
        sch.meta["text_refinement"]["body_relative_fallback"] = {
            "mode": "finite_body_relative", "max_proposals_per_cell": 24, "cells": fallback}
    if edges:
        sch.meta["text_refinement"]["obstacle_edge_fallback"] = {
            "mode": "finite_obstacle_edges", "max_blockers_per_cell": 4,
            "max_proposals_per_cell": 32, "cells": edges}
    if line_gap_fallback:
        _refine_line_gap_captions(sch)


def _line_gap_preflight(sch, source_xml):
    """Validate original styles before the legacy passes can mutate the scene."""
    from .display import scene_from_drawio, style_dict, line_boxes
    from .drawio import read_drawio, to_drawio, _parse_xml
    from .font_ink import font_provenance
    if not isinstance(source_xml, str):
        raise ValueError("line_gap_fallback requires caption_source_xml")
    source = read_drawio(source_xml, scene=True)
    if (source.header.get('n2s_version') != '3' or source.header.get('n2s_writer') != 'object' or
            source.meta.get('mode') != 'n2s' or source.meta.get('pages') != 1 or
            source.meta.get('unrecognized_cells') or source.meta.get('issues') or
            sch.meta.get('mode','n2s') != 'n2s'):
        raise ValueError('line_gap_fallback requires a canonical R3 saved source')
    if (sch.insts != source.insts or sch.wires != source.wires or sch.dots != source.dots or
            sch.hports != source.hports or sch.containers != source.containers or
            sch.header != source.header):
        raise ValueError('caption_source_xml does not match the actual schematic')
    original = scene_from_drawio(source_xml)
    canonical = {t.id:t for t in scene_from_drawio(to_drawio(sch,writer='object')).texts}
    for element in _parse_xml(source_xml).iter('mxCell'):
        st = style_dict(element.get('style',''))
        if element.get('edge') == '1' and (float(st.get('strokeWidth',1)) != 1.6 or
                st.get('curved','0') != '0' or st.get('rounded','0') != '0'):
            raise ValueError('unsupported original wire stroke style')
    for cell in original.texts:
        known = canonical.get(cell.id)
        st = style_dict(cell.style)
        expected = style_dict(known.style) if known else {}
        if (known is None or line_boxes(cell) != line_boxes(known) or
                any(st.get(k,default) != expected.get(k,default) for k,default in (
                    ('fontFamily','Arial'),('fontStyle','0'),('fontColor','#000000'),
                    ('rotation','0'),('horizontal','1'),('opacity','100'),('textOpacity','100'))) or
                float(st.get('fontSize',12)) != float(expected.get('fontSize',12))):
            raise ValueError('unsupported original text rendering style')
        if cell.role != "device" or len(cell.lines) < 2:
            continue
        inst = sch.insts.get(cell.id)
        plain = re.sub(r"<br\s*/?>", "\n", cell.html, flags=re.I)
        supported = {'shape','html','strokeWidth','n2s','labelPosition','align',
                     'verticalLabelPosition','verticalAlign','spacing','flipH','flipV',
                     'fontSize','fontFamily','fontStyle','fontColor','rotation','horizontal'}
        if (inst is None or inst.lines() != cell.lines or '<' in plain or '>' in plain or
                set(st)-supported or
                st.get('align','center') not in ('left','center','right') or
                st.get('labelPosition','center') not in ('left','center','right') or
                st.get('verticalLabelPosition','middle') not in ('top','middle','bottom') or
                st.get('verticalAlign','middle') not in ('top','middle','bottom') or
                float(st.get('strokeWidth',1)) != 1.6 or
                st.get('fontFamily', 'Arial') != 'Arial' or st.get('fontStyle', '0') != '0' or
                st.get('fontColor', '#000000').lower() not in ('#000000', 'black') or
                float(st.get('fontSize', 12)) != DEVICE_FONT_PX or
                float(st.get('rotation', 0)) % 360 or st.get('horizontal', '1') != '1' or
                not cell.visible or cell.page != 1):
            raise ValueError("unsupported original caption style or text")
    try:
        font_provenance()
        # Resolve every obstacle's actual glyph and font before legacy passes
        # can change offsets, including italic net annotations and text cards.
        _caption_ink_obstacles(sch, None)
    except Exception as exc:
        raise ValueError("actual scene glyph/font extents unavailable") from exc


def _caption_tokens(value):
    """Split only whitespace outside complete quotations and bracketed values."""
    out, current, stack, quote, escaped = [], [], [], None, False
    close = {'}': '{', ')': '(', ']': '['}
    for ch in value:
        if quote:
            current.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            current.append(ch)
        elif ch in '{([':
            stack.append(ch)
            current.append(ch)
        elif ch in '})]':
            if not stack or stack.pop() != close[ch]:
                return None
            current.append(ch)
        elif ch.isspace() and not stack:
            if current:
                out.append(''.join(current))
                current = []
        else:
            current.append(ch)
    if quote or stack or escaped:
        return None
    if current:
        out.append(''.join(current))
    return out


def _caption_layouts(inst, dialect='spice'):
    from .display import parse_text
    lines = inst.lines()
    if not 2 <= len(lines) <= 8:
        return []
    layouts = [lines]
    tokens = _caption_tokens('\n'.join(lines[1:]))
    first = _caption_tokens(lines[0])
    if tokens is None or first != [lines[0]]:
        return layouts
    unpacked = [lines[0]] + tokens
    kind = inst.attrs.get('n2s_kind', '')
    before = parse_text(lines, kind, dialect)
    after = parse_text(unpacked, kind, dialect)
    if (unpacked != lines and len(unpacked) <= 8 and not before['errors'] and
            before == after and _caption_tokens('\n'.join(unpacked[1:])) == tokens):
        layouts.append(unpacked)
    return layouts


def _minus_y(intervals, low, high):
    """Subtract a forbidden interval; boundary points never become proposals."""
    out = []
    for a, b in intervals:
        if high <= a or low >= b:
            out.append((a, b))
        else:
            if a < low:
                out.append((a, low))
            if high < b:
                out.append((high, b))
    return out


def _caption_line_geometry(inst):
    """Estimated line boxes and actual ink relative to whole-box top left."""
    from .font_ink import line_ink
    from .display import line_boxes, scene_from_drawio, text_box
    from .drawio import to_drawio
    from .schematic import Schematic
    holder = Schematic('caption', meta={'profile': 'r3'})
    holder.add(inst)
    cell = next(t for t in scene_from_drawio(to_drawio(holder, writer='object')).texts if t.id == inst.id)
    box = text_box(cell)
    estimated = [(a-box[0], b-box[1], c-box[0], d-box[1]) for a, b, c, d in line_boxes(cell)]
    ink = []
    for x, y, literal, anchor in text_lines(inst):
        # Re-query the actual anchor; CairoSVG's end/middle use text extents,
        # not the final character advance or the G3 estimator width.
        a, b, c, d = line_ink(literal, DEVICE_FONT_PX, anchor)
        ink.append((x+a-box[0], y+b-box[1], x+c-box[0], y+d-box[1]))
    return cell, box, estimated, ink


def _caption_ink_obstacles(sch, target):
    """Conservative actual SVG stroke/ink envelopes, including the owner."""
    from .font_ink import line_ink
    result = []
    for w in sch.wires:
        for p, q in zip(w.pts, w.pts[1:]):
            result.append((min(p[0],q[0])-.8, min(p[1],q[1])-.8,
                           max(p[0],q[0])+.8, max(p[1],q[1])+.8))
    for x, y, _ in sch.dots.values():
        result.append((x-3, y-3, x+3, y+3))
    for p in sch.hports.values():
        result.append((p.x-3.5, p.y-3.5, p.x+3.5, p.y+3.5))
    for inst in sch.insts.values():
        if inst.role == 'helper':
            continue
        if inst.role in TEXT_ROLES and not (inst.role == 'annot' and inst.attrs.get('n2s_annot') == 'net'):
            a,b,c,d = inst.bbox()
            # render.to_svg draws this transparent card's border at 0.8px.
            result.extend([(a-.4,b-.4,c+.4,b+.4),(a-.4,d-.4,c+.4,d+.4),
                           (a-.4,b-.4,a+.4,d+.4),(c-.4,b-.4,c+.4,d+.4)])
        def world(p):
            x,y=p
            return (inst.x+(inst.sym.w-x if inst.flipH else x),
                    inst.y+(inst.sym.h-y if inst.flipV else y))
        for kind,data in inst.sym.prims:
            if kind in ('line','fill'):
                pts=[world(p) for p in data]
                # SVG uses round joins for lines; polygon's default 4x miter
                # limit with a one-pixel stroke is conservatively enclosed.
                pad=.8 if kind=='line' else 2
                result.append((min(p[0] for p in pts)-pad,min(p[1] for p in pts)-pad,
                               max(p[0] for p in pts)+pad,max(p[1] for p in pts)+pad))
            elif kind=='circle':
                x,y,r,_=data
                x,y=world((x,y))
                result.append((x-r-.8,y-r-.8,x+r+.8,y+r+.8))
            elif kind=='arcs':
                for p,q in data:
                    p,q=world(p),world(q)
                    r=max(abs(p[0]-q[0]),abs(p[1]-q[1]))/2+.8
                    result.append((min(p[0],q[0])-r,min(p[1],q[1])-r,
                                   max(p[0],q[0])+r,max(p[1],q[1])+r))
            elif kind=='text':
                x,y,literal,fs=data
                x,y=world((x,y))
                a,b,c,d=line_ink(literal,fs,'middle')
                result.append((x+a,y+fs*.35+b,x+c,y+fs*.35+d))
            else:
                raise ValueError('unsupported actual glyph primitive')
        if inst.id == target:
            continue
        fs = 11 if inst.role in ('vdd','gnd','vneg','body') or inst.role in TEXT_ROLES else 12
        italic = inst.role == 'annot' and inst.attrs.get('n2s_annot') == 'net'
        if italic:
            from .net_annotations import FONT_PX
            fs = FONT_PX
            positions = [(inst.x, inst.y+.85*1.2*fs, inst.label, 'start')]
        elif inst.role == 'netlabel':
            px,py = inst.pin_xy('t')
            right = (px-inst.x)>inst.sym.w/2 if inst.sym.w else inst.flipH
            top = (py-inst.y)<inst.sym.h/2 if inst.sym.h else inst.flipV
            fs = 11
            positions = [(px+(-3 if right else 3),py+(12 if top else -3),inst.label,'end' if right else 'start')]
        else:
            positions = text_lines(inst)
        for x,y,literal,anchor in positions:
            if literal:
                a,b,c,d = line_ink(literal,fs,anchor,italic)
                result.append((x+a,y+b,x+c,y+d))
    for c in sch.containers.values():
        # Transparent frames are strokes, not filled interiors.
        a,b,d,e = c.x,c.y,c.x+c.w,c.y+c.h
        result.extend([(a-.5,b-.5,d+.5,b+.5),(a-.5,e-.5,d+.5,e+.5),
                       (a-.5,b-.5,a+.5,e+.5),(d-.5,b-.5,d+.5,e+.5),
                       (a-.5,b+19.5,d+.5,b+20.5)])
        if c.label:
            x0,y0,x1,y1=line_ink(c.label,11,'middle')
            result.append(((a+d)/2+x0,b+14+y0,(a+d)/2+x1,b+14+y1))
    return result


def _caption_gap_xs(scene, body, box, ink):
    """Frozen source-independent gap order, capped before any checks."""
    width = box[2]-box[0]
    preferred = 'left' if box[2] <= body[0] else 'right'
    levels = {}
    for pl in scene.wires:
        for p,q in zip(pl,pl[1:]):
            if p[1] == q[1]:
                levels.setdefault(p[1],[]).append(sorted((p[0],q[0])))
    height=box[3]-box[1]
    levels = sorted(((y,segs) for y,segs in levels.items()
                     if body[1]-height <= y <= body[3]+height),
                    key=lambda item:(abs(item[0]-(box[1]+box[3])/2),item[0]))[:4]
    candidates = []
    for side in ('left','right'):
        lo,hi = ((body[0]-40-width,body[0]-width) if side=='left' else (body[2],body[2]+40))
        near = hi if side=='left' else lo
        positive = near-1.8-max(0,max(b[2] for b in ink)-width) if side=='left' else near+1.8-min(0,min(b[0] for b in ink))
        candidates.extend([(side,positive,-1.,-1,-1),(side,box[0],-1.,-1,-1)])
        for y,segments in levels:
            merged = []
            for a,b in sorted(segments):
                if merged and a <= merged[-1][1]:
                    merged[-1][1] = max(b,merged[-1][1])
                else:
                    merged.append([a,b])
            # Include the finite owner-neighbourhood boundaries, never an
            # unbounded external gap masquerading as a measured wire gap.
            gaps = [(max(lo,a[1]+1.8),min(hi+width,b[0]-1.8))
                    for a,b in zip(merged,merged[1:]) if a[1]+1.8 < b[0]-1.8]
            gaps = sorted((g for g in gaps if g[0] < g[1]),key=lambda g:(min(abs(g[0]-near),abs(g[1]-near)),g))[:2]
            for gi,(a,b) in enumerate(gaps):
                for li,line in enumerate(ink):
                    if b-a < line[2]-line[0]:
                        continue
                    for x in ((a+b-line[0]-line[2])/2,
                              b-line[2] if side=='left' else a-line[0]):
                        candidates.append((side,x,y,gi,li))
    candidates.sort(key=lambda v:(v[0]!=preferred,abs(v[1]-box[0]),v[2],v[3],v[4],v[1]))
    out,seen = [],set()
    for side,x,y,gi,li in candidates:
        x = round(x,3)
        g = body[0]-(x+width) if side=='left' else x-body[2]
        if not 0 <= g <= 40 or (side,x) in seen:
            continue
        if side=='left' and x+max(b[2] for b in ink)+1 > body[0]-.8:
            continue
        if side=='right' and x+min(b[0] for b in ink)-1 < body[2]+.8:
            continue
        seen.add((side,x))
        out.append((side,x,g))
        if len(out)==16:
            break
    return out


def _caption_y_intervals(scene, iid, x, g, width, height, estimated, ink, obstacles, old_top):
    """Exact whole-box G4 side-region intervals plus conservative ink/G5."""
    from .display import OWN_MARGIN_PX, COLLISION_TOL_PX, line_boxes
    body = scene.bodies[iid]
    intervals = [(body[1]-height,body[3])]
    for bid,b in scene.bodies.items():
        if bid == iid:
            continue
        dx = max(b[0]-(x+width),x-b[2],0)
        if dx < g+OWN_MARGIN_PX:
            q = math.sqrt((g+OWN_MARGIN_PX)**2-dx**2)
            intervals = _minus_y(intervals,b[1]-height-q,b[3]+q)
    # G5 retains the estimator and its existing tolerance.
    boxes = [b for bid,b in scene.bodies.items() if bid!=iid]
    boxes += [b for t in scene.texts if t.id!=iid for b in (line_boxes(t) or [])]
    boxes += [(min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1]))
              for pl in scene.wires for p,q in zip(pl,pl[1:])]
    for a,b,c,d in estimated:
        tol = COLLISION_TOL_PX
        if c-a <= 2*tol or d-b <= 2*tol:
            continue
        for ob in boxes:
            if x+a+tol <= ob[2] and x+c-tol >= ob[0]:
                intervals = _minus_y(intervals,ob[1]-d+tol,ob[3]-b-tol)
    for a,b,c,d in ink:
        for ob in obstacles:
            if x+a-1 <= ob[2] and x+c+1 >= ob[0]:
                intervals = _minus_y(intervals,ob[1]-d-1,ob[3]-b+1)
    if scene.page_bounds:
        a,b,c,d = scene.page_bounds
        if x < a or x+width > c:
            return []
        intervals = [(max(lo,b),min(hi,d-height)) for lo,hi in intervals]
    return sorted(((a,b) for a,b in intervals if b-a>.002),
                  key=lambda v:(-(v[1]-v[0]),abs((v[0]+v[1])/2-old_top),v[0]))[:2]


def _caption_ink_clear(x,top,ink,obstacles):
    return all(x+a-1 >= ob[2] or x+c+1 <= ob[0] or top+b-1 >= ob[3] or top+d+1 <= ob[1]
               for a,b,c,d in ink for ob in obstacles)


def _refine_line_gap_captions(sch):
    from copy import deepcopy
    from .display import check_lines, scene_from_drawio, visual_diagnostics
    from .drawio import to_drawio, _n
    from .font_ink import font_provenance
    def score(checks):
        d = visual_diagnostics(checks)
        return d['visual_severe'],d['visual_severe']+d['visual_warnings']
    scene = scene_from_drawio(to_drawio(sch,writer='object'))
    checks = check_lines(scene)
    records = []
    for iid in sorted(sch.insts):
        inst = sch.insts[iid]
        if inst.role != 'device' or '\n' not in inst.label or not any(
                r.startswith('G4:') for line in checks.get(iid,[]) for r in line.reasons):
            continue
        original_label,original_attrs = inst.label,dict(inst.attrs)
        layouts = _caption_layouts(inst, sch.header.get('n2s_dialect', 'spice'))
        baseline = score(checks)
        obstacles = _caption_ink_obstacles(sch,iid)
        accepted,proposals = [],[]
        for layout_index,lines in enumerate(layouts):
            trial = deepcopy(inst)
            trial.label = '\n'.join(lines)
            cell,box,estimated,ink = _caption_line_geometry(trial)
            width,height = box[2]-box[0],box[3]-box[1]
            for side,x,g in _caption_gap_xs(scene,scene.bodies[iid],box,ink):
                intervals = _caption_y_intervals(scene,iid,x,g,width,height,estimated,ink,obstacles,box[1])
                for lo,hi in intervals:
                    top = float(_n((lo+hi)/2))
                    if not lo < top < hi:
                        continue
                    dx,dy = float(_n(x-box[0])),float(_n(top-box[1]))
                    attrs = dict(original_attrs)
                    attrs['n2s_label_dx'] = _n(float(attrs.get('n2s_label_dx',0))+dx)
                    attrs['n2s_label_dy'] = _n(float(attrs.get('n2s_label_dy',0))+dy)
                    proposal = dict(index=len(proposals),layout=layout_index,side=side,x=x,top=top,
                                    interval=[lo,hi],dx=dx,dy=dy,accepted=False)
                    proposals.append(proposal)
                    inst.label,inst.attrs = trial.label,attrs
                    try:
                        actual = scene_from_drawio(to_drawio(sch,writer='object'))
                        tested = check_lines(actual)
                        _,actual_box,_,actual_ink = _caption_line_geometry(inst)
                        safe = _caption_ink_clear(actual_box[0],actual_box[1],actual_ink,obstacles)
                        others = all(set(line.reasons).issubset(checks[cid][line.index].reasons)
                                     for cid,ls in tested.items() if cid!=iid for line in ls)
                        if safe and others and score(tested)<baseline and tested.get(iid) and all(l.ok for l in tested[iid]):
                            proposal['accepted'] = True
                            accepted.append((score(tested),layout_index,dx*dx+dy*dy,proposal['index'],
                                             inst.label,dict(attrs),actual,tested))
                    finally:
                        inst.label,inst.attrs = original_label,dict(original_attrs)
        assert len(proposals)<=64
        record = dict(cell=iid,layout_count=len(layouts),proposals_checked=len(proposals),
                      proposals=proposals,accepted=bool(accepted))
        if accepted:
            best = min(accepted,key=lambda v:v[:4])
            _,li,_,pi,inst.label,inst.attrs,scene,checks = best
            record.update(selected_proposal=pi,selected_layout=li)
        records.append(record)
    # Combined scene is rechecked; all acceptance still uses unchanged G1-G6.
    final_checks = check_lines(scene_from_drawio(to_drawio(sch,writer='object')))
    sch.meta['text_refinement']['line_gap_fallback'] = dict(
        mode='finite_line_gaps',max_layouts=2,max_lines=8,max_x_per_layout=16,
        max_y_per_x=2,max_proposals_per_cell=64,ink_margin=1,
        font=font_provenance(),cells=records,final_score=score(final_checks))
    sch.meta['text_refinement']['final_score'] = score(final_checks)


def _obstacle_edge_text_anchors(body, box, blockers):
    """Eight owner-contact/foreign-clearance placements per considered blocker."""
    from .display import OWN_MARGIN_PX
    x0, y0, x1, y1 = body
    width, height = box[2] - box[0], box[3] - box[1]
    seen = set()
    for _, (bx0, by0, bx1, by1), bid in blockers:
        proposals = []
        for side, x in (("left", x0 - width), ("right", x1)):
            for clearance, y in (("above", by0 - OWN_MARGIN_PX - height),
                                 ("below", by1 + OWN_MARGIN_PX)):
                proposals.append((f"owner_{side}_blocker_{clearance}", x, y))
        for side, y in (("above", y0 - height), ("below", y1)):
            for clearance, x in (("left", bx0 - OWN_MARGIN_PX - width),
                                 ("right", bx1 + OWN_MARGIN_PX)):
                proposals.append((f"owner_{side}_blocker_{clearance}", x, y))
        for formula, x, y in proposals:
            if (x, y) not in seen:
                seen.add((x, y))
                yield formula, bid, x - box[0], y - box[1]


def _body_text_anchors(body, box):
    """At most 24 deterministic anchors derived only from actual body/text boxes."""
    x0, y0, x1, y1 = body
    width, height = box[2] - box[0], box[3] - box[1]
    for gap in (2, 6):
        for align, x in (("left", x0), ("center", (x0 + x1 - width) / 2), ("right", x1 - width)):
            for side, y in (("above", y0 - gap - height), ("below", y1 + gap)):
                yield f"{side}_{align}_{gap}", x - box[0], y - box[1]
        for align, y in (("top", y0), ("center", (y0 + y1 - height) / 2), ("bottom", y1 - height)):
            for side, x in (("left", x0 - gap - width), ("right", x1 + gap)):
                yield f"{side}_{align}_{gap}", x - box[0], y - box[1]


def _multiline_box(inst: Inst, lines):
    """Text block of multi-line device text under the G3 estimator at DEVICE_FONT_PX, placed as label_style() makes
    draw.io place it: transistors top-anchored opposite the gate (4-terminal MOS: below the bulk exit), vertical
    two-terminals and sources centred on the side selected by flipH, horizontal passives and boxes above the symbol."""
    cw, lh = _g3()
    tw = max(len(s) for s in lines) * cw * DEVICE_FONT_PX
    th = len(lines) * lh * DEVICE_FONT_PX
    nm = inst.sym.name
    if nm.startswith(("nmos", "pmos", "npn", "pnp")):
        top = inst.y + 22 + (LABEL_DY_4T if nm in ("nmos4", "pmos4", "nmos_sw4", "pmos_sw4", "npn4", "pnp4") else 0)
        if inst.flipH:
            return (inst.x - 2 - tw, top, inst.x - 2, top + th)
        return (inst.x + inst.sym.w + 2, top, inst.x + inst.sym.w + 2 + tw, top + th)
    if nm.endswith(("_v", "_v_k", "_v_plus")) or nm in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        cy = inst.y + inst.sym.h / 2
        if inst.flipH:
            return (inst.x - 2 - tw, cy - th / 2, inst.x - 2, cy + th / 2)
        return (inst.x + inst.sym.w + 2, cy - th / 2, inst.x + inst.sym.w + 2 + tw, cy + th / 2)
    cx = inst.x + inst.sym.w / 2
    if _name_below(inst):                # round 7 (flag scladder): a vertically mirrored line switch, text below
        return (cx - tw / 2, inst.y + inst.sym.h + 2, cx + tw / 2, inst.y + inst.sym.h + 2 + th)
    return (cx - tw / 2, inst.y - 2 - th, cx + tw / 2, inst.y - 2)


def _name_below(inst: Inst) -> bool:
    """Round 7 (flag scladder): a horizontal switch glyph mirrored vertically (only the ladder template asks for it:
    its gate and bulk leads then point up) carries its device text BELOW the symbol, clear of the gate lead."""
    return bool(inst.flipV) and str(inst.sym.name).startswith("sw_")


def label_style(inst: Inst):
    """(draw.io label style fragment, (dx, dy) label offset) that places a multi-line device text exactly in
    _label_box(inst) under display.line_boxes; None = keep the round-2 label style (one-line text). For the
    <object> writer (WP-D)."""
    if inst.role != "device" or not inst.label or "\n" not in inst.label:
        return None
    dx = float(inst.attrs["n2s_label_dx"]) if "n2s_label_dx" in inst.attrs else 0
    nm = inst.sym.name
    if nm.startswith(("nmos", "pmos", "npn", "pnp")):
        side = "labelPosition=left;align=right;" if inst.flipH else "labelPosition=right;align=left;"
        dy = 20 + (LABEL_DY_4T if nm in ("nmos4", "pmos4", "nmos_sw4", "pmos_sw4", "npn4", "pnp4") else 0)
        return side + "verticalLabelPosition=middle;verticalAlign=top;spacing=2;", (dx, dy + float(inst.attrs.get("n2s_label_dy", 0)))
    if nm.endswith(("_v", "_v_k", "_v_plus")) or nm in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        side = "labelPosition=left;align=right;" if inst.flipH else "labelPosition=right;align=left;"
        return side + "verticalLabelPosition=middle;verticalAlign=middle;spacing=2;", (dx, float(inst.attrs.get("n2s_label_dy", 0)))
    if _name_below(inst):                # round 7 (flag scladder): text below a vertically mirrored line switch
        return "labelPosition=center;align=center;verticalLabelPosition=bottom;verticalAlign=top;spacing=2;", (dx, float(inst.attrs.get("n2s_label_dy", 0)))
    return "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;spacing=2;", (dx, float(inst.attrs.get("n2s_label_dy", 0)))


def _label_box(inst: Inst):
    """Approximate text box of the instance label (must match drawio emission). One-line boxes are the round-2 boxes;
    multi-line device text ('\\n'-separated, round 3) uses the verifier's estimator (_multiline_box)."""
    if not inst.label or inst.role in ("netlabel", "dot") or inst.role in TEXT_ROLES:
        return None
    lines = inst.label.split("\n")
    if len(lines) > 1 and inst.role == "device":
        b = _multiline_box(inst, lines)
        dx = float(inst.attrs.get("n2s_label_dx", 0))
        dy = float(inst.attrs.get("n2s_label_dy", 0))
        return b[0]+dx, b[1]+dy, b[2]+dx, b[3]+dy
    tw = CHAR_W * max(len(s) for s in lines) + 4
    if inst.role == "device":
        nm = inst.sym.name
        if nm.startswith(("nmos", "pmos", "npn", "pnp")):
            # opposite the gate; 4-terminal MOS: below the bulk pin so the bulk exit stays free
            dy = LABEL_DY_4T if nm in ("nmos4", "pmos4", "nmos_sw4", "pmos_sw4", "npn4", "pnp4") else 0
            if inst.flipH:
                return (inst.x - 4 - tw, inst.y + 22 + dy, inst.x - 2, inst.y + 38 + dy)
            return (inst.x + inst.sym.w + 2, inst.y + 22 + dy, inst.x + inst.sym.w + 4 + tw, inst.y + 38 + dy)
        if nm.endswith(("_v", "_v_k", "_v_plus")) or nm in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
            return (inst.x + inst.sym.w + 2, inst.y + 22, inst.x + inst.sym.w + 4 + tw, inst.y + 38)
        if nm.endswith(("_h", "_h_k", "_h_plus")) or nm.startswith(("sub_", "gbox_")):
            cx = inst.x + inst.sym.w / 2
            if _name_below(inst):        # round 7 (flag scladder): gate lead above -> the name below the symbol
                return (cx - tw / 2, inst.y + inst.sym.h + 2, cx + tw / 2, inst.y + inst.sym.h + 16)
            return (cx - tw / 2, inst.y - 16, cx + tw / 2, inst.y - 2)
    if inst.role == "vdd":
        cx = inst.x + inst.sym.w / 2
        return (cx - tw / 2, inst.y - 14, cx + tw / 2, inst.y + 2)
    if inst.role in ("gnd", "vneg", "body") and inst.label:
        cx = inst.x + inst.sym.w / 2
        return (cx - tw / 2, inst.y + inst.sym.h, cx + tw / 2, inst.y + inst.sym.h + 14)
    if inst.role == "port":
        if inst.sym.name in ("port_up", "port_down"):
            # round 6: a vertical pin's name starts one grid cell right of the circle, so the lead's column stays free
            return (inst.x + inst.sym.w + 6, inst.y - 4, inst.x + inst.sym.w + 8 + tw, inst.y + 14)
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
    if inst.role == "device" and (nm.endswith(("_h", "_h_k", "_h_plus")) or nm.startswith(("sub_", "gbox_"))):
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


def _rail_pin_escape_clear(inst, label_box, terminal):
    """Candidate glyph/text must leave the original pin's first routing step accessible."""
    occupied = set()
    _block_inst(inst, occupied)
    if label_box:
        _block_box(label_box, occupied)
    occupied.discard(_cell(inst.pin_xy("t")))  # _commit_rail leaves its actual terminal open too.
    ex, ey = DIRS[terminal.escape]
    return (terminal.cell[0] + ex, terminal.cell[1] + ey) not in occupied


def _clear_adjacent_pin_captions(inst, *, profile):
    """Separate colliding boundary captions without moving a physical terminal.

    The existing OTA stencil writes each caption just right of its pin. For a
    proven same-row collision, use the left side of the preceding pin instead,
    only when that position is inside the glyph and clear of every other caption.
    """
    if profile != "r3":
        return []
    from dataclasses import replace
    cw, _ = _g3()
    prims = list(inst.sym.prims)
    rows = {}
    for index, (kind, data) in enumerate(prims):
        if kind != "text":
            continue
        x, y, text, size = data
        if size != 7 or y not in (8, inst.sym.h - 8):
            continue
        edge = 0 if y == 8 else inst.sym.h
        # Caption identity and associated column come from the actual stencil;
        # no net/source metadata supplies or changes an electrical terminal.
        column = x - 3 - 2.6 * len(text)
        if not any(abs(px - column) < .001 and py == edge for px, py in inst.sym.pins.values()):
            continue
        rows.setdefault(y, []).append((column, index, cw * size * len(text)))
    changes = []
    for row in rows.values():
        row.sort()
        def interval(item):
            _, index, width = item
            x = prims[index][1][0]
            return x - width / 2, x + width / 2
        for left, right in zip(row, row[1:]):
            if interval(left)[1] + 2 <= interval(right)[0]:
                continue
            column, index, width = left
            proposed = column - 3 - width / 2
            lo, hi = proposed - width / 2, proposed + width / 2
            if lo < 0 or hi > inst.sym.w or any(
                    other != left and not (hi + 2 <= interval(other)[0] or lo >= interval(other)[1] + 2)
                    for other in row):
                continue
            _, (old_x, y, text, size) = prims[index]
            prims[index] = ("text", (proposed, y, text, size))
            changes.append({"device": inst.dev, "caption": text, "before": [old_x, y],
                            "after": [proposed, y], "physical_pins_changed": False})
    if changes:
        inst.sym = replace(inst.sym, prims=prims)
    return changes


def _clear_logic_label_pins(inst):
    """Keep full gate text clear of its actual upward pin exits.

    Widen only an obstructed logic glyph's existing output lead. The real pin
    constraints and lead primitives move together; serialized geometry therefore
    retains the clearance without new text offsets or hidden pin-map hints.
    """
    from dataclasses import replace
    box = _label_box(inst)
    if box is None:
        return None
    occupied = set()
    _block_box(box, occupied, lattice=True)
    up = [role for role in inst.sym.pins if _escape(inst, role) == "U"]
    obstructed = [role for role in up if any(
        (_cell(inst.pin_xy(role))[0], _cell(inst.pin_xy(role))[1] - step) in occupied for step in (1, 2))]
    if not obstructed:
        return None
    old = inst.sym
    inset = max(min(old.pins[role][0], old.w - old.pins[role][0]) for role in up)
    width = max(old.w + G, int(math.ceil((box[2] - box[0] + 2 * (inset + G)) / G) * G))
    endpoints = {xy: (width, xy[1]) for xy in old.pins.values() if xy[0] == old.w and 0 < xy[1] < old.h}
    if not endpoints:
        raise ValueError(f"{inst.dev}: recognized gate has no extendable output lead")
    prims = []
    for kind, data in old.prims:
        if kind == "line" and len(data) == 2 and tuple(data[-1]) in endpoints:
            data = [data[0], endpoints[tuple(data[-1])]]
        prims.append((kind, data))
    inst.sym = replace(old, w=width, pins={r: endpoints.get(xy, xy) for r, xy in old.pins.items()},
                       prims=prims, label_xy=(width / 2, old.label_xy[1]))
    if inst.flipH:
        # Widening a reflected symbol must preserve its body/input/power world
        # positions. Only the output lead and its terminal extend to the left.
        inst.x -= width - old.w
    return {"device": inst.dev, "old_width": old.w, "new_width": width, "obstructed_roles": obstructed,
            "policy": "actual full text retained; output lead and physical pin extended together"}


def _rail_ring_connected(sch, terminal, candidate, label_box, blocked, budget):
    """Conservative ring-placement legality probe, never a routed wire path.

    The free graph is a superset of router choices: ignore costs/reservations
    and open every actual terminal. Only an exhausted closed component proves
    disconnection. A frame touch or the per-placement cumulative cap is unknown.
    """
    from collections import deque
    occupied = set(blocked)
    _block_inst(candidate, occupied)
    if label_box:
        _block_box(label_box, occupied)
    pins = {_cell(inst.pin_xy(role)) for inst in sch.insts.values() for role in inst.sym.pins}
    target = _cell(candidate.pin_xy("t"))
    occupied.difference_update(pins | {terminal.cell, target})
    ex, ey = DIRS[terminal.escape]
    source = (terminal.cell[0] + ex, terminal.cell[1] + ey)
    if source in occupied:
        return None  # Other terminal openings may only be known by the router.
    if source == target:
        return True
    cells = occupied | pins | {source, target}
    x0, x1 = min(p[0] for p in cells) - 8, max(p[0] for p in cells) + 8
    y0, y1 = min(p[1] for p in cells) - 8, max(p[1] for p in cells) + 8
    queues, seen, frame = [deque([target]), deque([source])], [{target}, {source}], [False, False]
    while queues[0] or queues[1]:
        for side in (0, 1):
            if not queues[side]:
                if not frame[side]:
                    return False
                continue
            if budget["remaining"] <= 0:
                return None
            point = queues[side].popleft()
            budget["remaining"] -= 1
            budget["visited"] += 1
            if point in seen[1 - side]:
                return True
            if point[0] in (x0, x1) or point[1] in (y0, y1):
                frame[side] = True
                if all(frame):
                    return None
                continue
            for dx, dy in DIRS.values():
                nxt = (point[0] + dx, point[1] + dy)
                if nxt not in occupied and nxt not in seen[side]:
                    seen[side].add(nxt)
                    queues[side].append(nxt)
    return None


def _place_rail(sch, t: Terminal, sym: Symbol, net, nid, blocked, rails, avoid, ring=True, named=False, text=None,
                stub=True):
    """Local rail glyph for terminal t. text=None: the round-2 text rule; else the railspec text (may be '').
    stub=False skips the straight-stub positions (representation 'free')."""
    px, py = t.cell[0] * G, t.cell[1] * G
    ex, ey = DIRS[t.escape]
    if text is None:
        from .netlist import is_ground_by_name
        show_label = named or sym.name == "vdd" or (sym.name == "gnd" and (len(rails["gnd"]) > 1 or not is_ground_by_name(net)))
        label = net if show_label else ""
    else:
        label = net if (named and not text) else text
    for dist in ((10, 20, 30, 40, 60) if stub else ()):
        sx, sy = px + ex * dist, py + ey * dist          # where the stub ends
        if sym.name == "vdd":
            x0, y0 = sx - 10, sy - 20 - (0 if t.escape == "U" else 10)
        else:
            x0, y0 = sx - 10, sy + (0 if t.escape == "D" else 10)
        inst = Inst(id=f"rail{nid}", sym=sym, x=x0, y=y0, role=sym.name, net=net, label=label)
        box = (x0, y0, x0 + sym.w, y0 + sym.h)
        lb = _label_box(inst)
        if (not _free(box, avoid) or (lb and not _free(lb, avoid)) or not _stub_free(t, dist, avoid)
                or (sch.meta.get("profile") == "r3"
                    and (not _rail_text_clear(inst, sch) or not _rail_pin_escape_clear(inst, lb, t)))):
            continue
        return _commit_rail(sch, inst, lb, blocked, net, nid, sym)
    if not ring:
        return None
    # fallback: nearest free spot around the pin (the router draws the connection)
    esc = "D" if sym.name == "vdd" else "U"
    ax, ay = DIRS[esc]
    connectivity_budget = {"remaining": 100000, "visited": 0}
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
                    and (sch.meta.get("profile") != "r3"
                         or (_rail_text_clear(inst, sch) and _rail_pin_escape_clear(inst, lb, t)))):
                if sch.meta.get("profile") == "r3":
                    connected = _rail_ring_connected(sch, t, inst, lb, blocked, connectivity_budget)
                    if connected is not True:
                        sch.meta.setdefault("rail_ring_connectivity", []).append({
                            "net": str(net), "owner": t.owner, "candidate": [sx, sy],
                            "status": "proven_disconnected" if connected is False else "unknown_preserve_candidate",
                            "cumulative_visited": connectivity_budget["visited"]})
                    if connected is False:
                        continue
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


def _glyph_driven(c, sch) -> dict:
    """Round 7 (flag glyphio): {net: (instance id, output pin role)} of the nets driven by exactly one drawn inverter /
    NAND / NOR glyph output and by nothing else (n2s.cell_symbols.glyph_driven)."""
    from .cell_symbols import glyph_driven
    return {n: (f"dev_{d}", r) for n, (d, r) in glyph_driven(c).items() if f"dev_{d}" in sch.insts}


def _glyph_port_anchor(sch, net, ts, owner):
    """Round 7 (flag glyphio): virtual anchor for the port of a glyph-driven net - at the driving output's row, just
    beyond the extent of every device with a pin on the net, on the side the output points to; None when the output
    pin is not among the net's terminals or does not point sideways."""
    go = [t for t in ts if t.owner[0] == "pin" and (t.owner[1], t.owner[2]) == owner]
    if not go or go[0].escape not in ("L", "R"):
        return None
    side = go[0].escape
    boxes = [sch.insts[t.owner[1]].bbox() for t in ts if t.owner[0] == "pin" and t.owner[1] in sch.insts]
    if side == "R":
        x = max([t.cell[0] for t in ts] + [-(-b[2] // G) for b in boxes])
    else:
        x = min([t.cell[0] for t in ts] + [b[0] // G for b in boxes])
    return Terminal(net, (int(x), go[0].cell[1]), side, ("virtual", net, "glyph_out"))


def _port_escape_clear(inst, avoid):
    """A new terminal must be reachable through the router's forced first step.

    The candidate body may fit beside another pin while its entry cell lies in
    that pin's reserved escape corridor. Reject that placement before routing.
    """
    cx, cy = _cell(inst.pin_xy("t"))
    ex, ey = DIRS[_escape(inst, "t")]
    return (cx + ex, cy + ey) not in avoid


def _place_port(sch, anchor: Terminal, net, side, blocked, avoid, sym=None, dys=(0, -20, 20, -40, 40, -60, 60)):
    """dys (round 7, rungs): the vertical offsets tried for a left / right terminal, in order (default as before)."""
    sym = sym or LIB["port"]
    px, py = anchor.cell[0] * G, anchor.cell[1] * G
    if side in ("U", "D"):          # round 6: a vertical pin (port_up above a top pin, port_down below a bottom pin)
        for dist in (40, 60, 80, 100):
            for dx in (0, -20, 20, -40, 40):
                if side == "U":
                    inst = Inst(id=f"port_{net}", sym=sym, x=px + dx - 5, y=py - dist - 10, flipH=True, role="port",
                                net=net, label=net)
                else:
                    inst = Inst(id=f"port_{net}", sym=sym, x=px + dx - 5, y=py + dist, flipH=True, role="port",
                                net=net, label=net)
                if (_free(inst.bbox(), avoid) and _free(_label_box(inst), avoid)
                        and (sch.meta.get("profile") != "r3" or _port_escape_clear(inst, avoid))):
                    sch.add(inst)
                    _block_inst(inst, blocked)
                    _block_box(_label_box(inst), blocked)
                    blocked.discard(_cell(inst.pin_xy("t")))
                    return inst
        return None
    for dist in (40, 60, 80, 100, 140, 180):
        for dy in dys:
            if side == "L":
                inst = Inst(id=f"port_{net}", sym=sym, x=px - dist - sym.w, y=py + dy - 5, role="port", net=net, label=net)
            else:
                inst = Inst(id=f"port_{net}", sym=sym, x=px + dist, y=py + dy - 5, flipH=True, role="port", net=net, label=net)
            if (_free(inst.bbox(), avoid) and _free(_label_box(inst), avoid)
                        and (sch.meta.get("profile") != "r3" or _port_escape_clear(inst, avoid))):
                sch.add(inst)
                _block_inst(inst, blocked)
                _block_box(_label_box(inst), blocked)
                blocked.discard(_cell(inst.pin_xy("t")))
                return inst
    return None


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


def _place_label_near(sch, pins, edges, net, blocked, avoid, toward=None):
    """Label for an already-routed piece of a net: hang it off a straight wire cell (or a pin
    if the piece has no wire yet). Returns (label_terminal, label_inst) or None. toward (round 6): a cell the label
    should be near (the far block of a split net): candidates nearest to it first, branching toward it."""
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
    if toward is not None:
        tx, ty = toward
        cands.sort(key=lambda t: (abs(t.cell[0] - tx) + abs(t.cell[1] - ty),
                                  not ((t.escape == "R" and tx > t.cell[0]) or (t.escape == "L" and tx < t.cell[0])
                                       or (t.escape == "D" and ty > t.cell[1]) or (t.escape == "U" and ty < t.cell[1]))))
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


def _directive_lines(c, skip_models=()):
    """C1 / C2 cards as SPICE statements (re-parsed by the front end): .param, .model, .global, .option / .temp,
    K couplings, then the kept-verbatim statements in file order. skip_models (round 7, generality): models whose
    type-only card the devices carry (Repr.quiet_cards)."""
    out = []
    for name, v in (c.params or {}).items():
        out.append(f".param {name}={_ctext(v)}")
    for name, m in (c.models or {}).items():
        if name in skip_models:
            continue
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
        txt = raw.strip() if isinstance(raw, str) else str(s)
        out.append(re.sub(r"\s*\n\s*\+\s*", " ", txt))    # round 5: a continued statement stays one card line
    # round 5: definitions that the drawing does not expand (cells drawn as blocks / glyphs, '*n2s:keep') are C1
    # cards: the drawing carries each one's content (the certificate compares it with the source definition), as a
    # hierarchical schematic carries its cells. Same lines as the SPICE writer's (eda.spice_out._subckt_lines).
    if any(d.kind == "subckt" for d in c.devices):
        from .eda import names as _N
        from .eda.spice_out import _subckt_lines
        out += _subckt_lines(c, _N.NameMap("spice"), "spice")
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


def _text_blocks(sch, c, cfg, rs, plan=None, rep=None):
    """Legend, railspec alias cells and the directives box, stacked below the routed drawing (outside every routing
    and label cell, so they never change the routing). rep.quiet_cards (round 7, generality): type-only `.model`
    cards (display.type_only_cards) leave the directives box; every device of such a model carries the card's type
    (attribute n2s_model_type, read back by extract)."""
    quiet = {}
    if cfg.text_policy == "dl" and getattr(rep, "quiet_cards", False):
        from .display import type_only_cards
        quiet = type_only_cards(c)
        low = {k.lower(): t for k, t in quiet.items()}
        for d in c.devices:
            t = low.get(str(getattr(d.model, "text", d.model) or "").strip().lower())
            inst = sch.insts.get(f"dev_{d.name}")
            if t is not None and inst is not None:
                inst.attrs["n2s_model_type"] = t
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
        lines = _directive_lines(c, quiet)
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


__all__ = ["PX", "PY", "OX", "OY", "LABEL_DY_4T", "LINE_H", "realize", "choose_symbol", "three_terminal_ok",
           "device_attrs", "normalize", "text_lines", "label_terminal"]
