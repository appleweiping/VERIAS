"""Studio operations (round 7): the named changes an engineer makes to a design, in one registry, two executors.

    plan ops   change the engine plan (the single currency of every decision source) and re-realise it:
               the base version's plan is copied, edited and drawn by the engine (`Session.from_plan`)
    edit ops   change the base version's SAVED drawing in the xschem editor: each op is compiled to a Tcl call of
               the helper procs in `tcl_lib`, run headless by xschem on a copy of the saved .sch, saved, and the result
               staged with `Session.from_sch` (save -> reopen -> re-netlist -> verify, twice)

Device-moving edit ops (move, flip, swap, align) have two compiled modes, tried in order until one is clean (no new
connectivity / gate / wire-end problem, no new drawing observation, no worse routes: no new crossing, no new wire
through a device's text, no detour), else the best is kept and what got worse is said in its reason: `stretch` (the
Tcl procs move the part and stretch its wires in place) and `reroute` (`plan_reroute`, planned in Python on the saved
file and emitted as `n2s_place` + `n2s_replace_wires`: pins the change leaves in place keep their wires; labels and
markers that hang only on the part move with it, its other wire chains - and any other net's wire it would land on or
newly cover - are ripped up, stubs left dangling are pruned, and every wire piece the change split is joined again by
a lattice A* that never enters a part or a label, never runs along, ends on or bends on another net's wire and
crosses it only straight across). move / align try stretch first (it keeps the drawn routes), flip / swap re-route
first. An edit that changes nothing is refused.

`apply_ops(session, base, ops) -> (Version, [OpResult])`, OpResult = {op, status: applied|refused|failed, reason,
blame}. Every op is validated against the circuit first (unknown device / net, wrong kind, bad value -> refused with
the reason). Plan ops that the engine does not honour stay applied in the plan but are reported (`honoured: False`,
`v.metrics['plan_unhonoured']`), never silently dropped; a decision that a later op of the same call replaced is
reported as superseded by that op (`superseded_by`), not as the engine's failure. Plan ops redraw an engine plan
(`plan_base`): on an editor version they start from the plan its edits came from, the edits that cannot carry over
are named in every plan op's reason (orientation changes carry over as orient decisions); on a drawing the engine
did not make (an import, a draft) they are refused. Edit ops run one at a time; after each, the edited file is
re-read and compared name-bound with the circuit and checked for new gate-eligible drawing errors and new wire ends
that touch nothing / wires that reach no part: an edit that breaks connectivity (or creates a structural error) is
`failed` with the blame (split / merged nets with their terminals, or the finding's objects and box, or the
dangling points) and is undone before the next op; the surviving edits are staged once, through the full session
gate. When the base's own saved drawing cannot be staged again (`restage_error`, checked on the unedited copy first)
the edits are `failed` as an infrastructure failure (blame kind restage_error, edit_blamed False) without running
them or making a version. Nothing that fails a check is ever delivered (only deliverable versions finalize).

`adherence(plan, drawing)` is the plan-adherence readback (the idea of virtuoso-bridge's `verify_readback`, applied to
our drawing IR): one entry per plan decision, {decision, id, honoured, detail}. Relations by device centres with a
0.35-pitch tie (pitch = median nearest-neighbour distance of device centres, as in the DF-X metric); orientation by
`drawing.orientation_descriptor`; label / wire nets by `drawing.label_nets`; port sides by the side of the device
extent nearest to the port glyph. It feeds the decision ledger.

Plan keys beyond the engine plan of engine7 (all honoured by place.py / realize.py, empty = unchanged behaviour):
    orient     {dev: {"gate": "L"|"R", "flip_v": bool}}   flip_v: upside down relative to the symbol's convention
                                                          (NMOS/NPN drain/collector up, PMOS/PNP source/emitter up,
                                                          diode anode / source + terminal up)
    port_side  {net: "L"|"R"|"T"|"B"}
    pairs      [[a, b], ...]       mirror pairs (mirror_pair): same row, one symmetry axis, opposite gate sides
    wire_nets  [net, ...]          nets the plan wants drawn as one wire tree (wire_net): never auto-labelled
    islands    true | false        (islands) whether the label nets cut the circuit into islands placed side by side;
                                   default (key absent): false when the plan has rows / cols, else true
                                   (place.plan_islands). Not visible in a drawing: its readback is the placement record
                                   of the version that drew the plan (Version.metrics["islands"])
    axis       {dev: "V"|"H"}      (axis) two-terminal parts drawn vertically / horizontally; read back from the drawn pins
    first      {dev: role | net}   (axis ... first) the pin (role, or the net on it) drawn on top / on the left (switches:
                                   on the left); stored as the role. Both keys are honoured by the soft placer and by
                                   pinned plans (n2s.pinplace.two_terminal_pose)
    label_policy {rate, span} | "none"  (label_policy) long multi-pin nets labelled after placement (n2s.labelpolicy);
                                   default (key absent): on with {rate 0.2, span 4} when the plan has no label_nets
                                   key, off when it has one; given thresholds add to label_nets. A label_net op on a
                                   plan without label_nets writes the default thresholds into the plan, so the policy's
                                   labels stay (the note says so); wire_net keeps a net out of it. Its readback is the
                                   label-policy record of the version that drew the plan (Version.metrics
                                   ["label_policy"]: the nets it chose) against the drawn label nets
    port_policy {tail, pull, free} | "none"  (port_policy) how port_side is honoured (n2s.portpolicy, readability step
                                   s4): port tails capped at `tail` pitches (a requested side that needs more is drawn
                                   at the net's outermost pin and recorded unmet), the outermost device of a port_side
                                   net pulled toward its side in placement with weight `pull` per slot beyond `free`;
                                   default (key absent) {tail 3, pull 0, free 2}; "none": no cap, no pull. Its readback
                                   is the port record of the version that drew the plan (Version.metrics["ports"]: the
                                   settings the engine used, the unmet sides) and the longest port tail drawn
    compact "full" | "lines" | "off"  (compact) the compaction after routing (n2s.compact, readability steps s5, s6):
                                   "lines" removes every grid row and column on which nothing lies, keeping one empty
                                   line per gap; "full" then packs parts, wires and labels closer by constraint
                                   compaction (minimum wire length; slot rows and columns stay aligned, texts stay
                                   clear, the drawing reads as the same rows and columns); "off" keeps the drawing as
                                   routed; default (key absent): n2s.compact.DEFAULT. Its readback is the compaction
                                   record of the version that drew the plan (Version.metrics["compact"]: the mode the
                                   engine used, the stage whose drawing passed the engine's checks and was kept)
    text_clear true | false        (text_clear) whether the routing grid reserves every text xschem draws (device names
                                   and values, marker and port names, port glyphs; n2s.realize, readability step s5) so
                                   no wire runs through one; default (key absent) false: the round-2 name boxes. Its
                                   readback is the record of the version that drew the plan (Version.metrics
                                   ["text_clear"]: whether the engine reserved them)
    rails  {supply: [net], ground: [net]} | "auto"  (rail, rails) nets drawn as supply / ground rails besides those
                                   named as such (n2s.railpolicy, readability step s7), e.g. a regulator's VIN; "auto":
                                   the engine's supply-like detector names them; default (key absent): none. A rail op
                                   on a plan with "auto" writes the detector's list into the plan first (the note says
                                   so). Read back from the drawing: markers of the role on the net, or rail-name labels
                                   at its pins (a rail beside a rail of the same role named as such is drawn with
                                   labels: n2s.realize.rail_label_nets); "auto" from the rails record of the version
                                   that drew the plan (Version.metrics["rails"]: the mode and the nets)
    axis_policy {min_devices, levels, bridge} | "none"  (axis_policy) the axis and top net of the two-terminal parts
                                   that axis / first do not name (n2s.axispolicy, readability step s8): in circuits of
                                   at least min_devices devices, levels through R / L chains and the bridge rule after
                                   placement (a part lies horizontally only where it bridges two columns at its own
                                   row); missing settings {min_devices 11, levels, bridge}; default (key absent,
                                   n2s.axispolicy.DEFAULT_ON False) and "none": the round-2 rule. Refused on pinned
                                   plans. Its readback is the axis-policy record of the version
                                   that drew the plan (Version.metrics["axis_policy"]: the mode, whether it applied,
                                   the bridge decisions)
    label_pitch "keep" | "first"    (label_pitch) when the plan's own label nets do not all fit as labels at the
                                   tightest exact pitch (n2s.labelpitch, review fix): "keep" draws at a wider pitch
                                   where fewer roll back to wires; "first" (default) the tightest exact pitch. Its
                                   readback is the record of the version that drew the plan
                                   (Version.metrics["label_pitch"]: the mode, the rungs tried, the nets rolled back)
    route_tree "centroid" | "extreme" | "cheapest"  (route_tree) how the router grows each net's wire tree (n2s.route,
                                   readability step s8): from the pin nearest the pins' centroid, nearest pin next
                                   (default, round 2); from the pin at one end of the net's longer extent; or the pin
                                   whose connection costs least next. Its readback is the record of the version that
                                   drew the plan (Version.metrics["route_tree"]: the mode the router used)
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from ..drawing import DDevice, Drawing, label_nets as _drawn_label_nets, orientation_descriptor
from ..netlist import is_ground, is_supply
from .tcl_lib import edit_script, tcl_list, tcl_quote

REL_OPS = ("left_of", "right_of", "above", "below", "same_row", "same_col")
X_OPS = frozenset({"left_of", "right_of", "same_col"})
Y_OPS = frozenset({"above", "below", "same_row"})
SIDES = ("L", "R", "T", "B")
GATE_KINDS = ("nmos", "pmos", "npn", "pnp")
CONVENTIONAL_DRAIN = {"nmos": "U", "pmos": "D", "npn": "U", "pnp": "D"}   # engine symbols: d / c of the default
POLAR_FIRST = {"diode": "a", "vsrc": "p", "isrc": "p", "cccs": "p", "ccvs": "p"}
FLIPV_KINDS = tuple(CONVENTIONAL_DRAIN) + tuple(POLAR_FIRST)
TIE = 0.35                 # row / column tie in device pitches (as fidelity.TIE)
GRID = 10
EDIT_TIMEOUT = 60.0
MAX_SCRIPT = 20000
DEFAULT_REL_WEIGHT = None  # None: the engine's plan weight for [a, op, b] (place.py: W_PLAN * 2)


# ============================================================================================ registry
@dataclass(frozen=True)
class OpSpec:
    name: str
    kind: str                  # "plan" | "edit"
    schema: dict               # JSON schema of the op's arguments (the "op" key itself excluded)
    help: str
    params: tuple = ()         # positional order for {"op": name, "args": [...]}


def _S(props: dict, required) -> dict:
    props = {**props, "reason": {"type": "string", "description": "why (kept with the op for the decision ledger)"}}
    return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}


_DEV = {"type": "string", "description": "device name as in the netlist (XM6) or as drawn (M6)"}
_NET = {"type": "string", "description": "net name as in the netlist"}
_INT10 = {"type": "integer", "description": "schematic units, a multiple of 10 (one grid step); y grows downward"}
_PT = {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2, "description": "[x, y]"}

OPS: dict = {}


def _reg(name, kind, props, required, help_, params=()):
    OPS[name] = OpSpec(name, kind, _S(props, required), help_, tuple(params or required))


_reg("relate", "plan", {"a": _DEV, "rel": {"type": "string", "enum": list(REL_OPS)}, "b": _DEV,
                         "w": {"type": "integer", "minimum": 1, "description": "optional weight (default: plan weight)"}},
     ("a", "rel", "b"),
     "relative placement of two devices: a left_of / right_of / above / below / same_row / same_col b. Replaces any "
     "relation between the same two devices on the same axis.", ("a", "rel", "b", "w"))
_reg("place", "plan", {"dev": _DEV, "row": {"type": "integer", "minimum": 0}, "col": {"type": "integer", "minimum": 0}},
     ("dev", "row", "col"), "soft slot target of a device (row 0 at the top, column 0 at the left)")
_reg("group", "plan", {"name": {"type": "string"}, "devices": {"type": "array", "items": _DEV, "minItems": 1}},
     ("name", "devices"), "a functional block drawn together (replaces a block of that name; a device belongs to one "
     "block only)")
_reg("order_groups", "plan", {"names": {"type": "array", "items": {"type": "string"}, "minItems": 2}}, ("names",),
     "left-to-right order of blocks (signal flow)")
_reg("mirror_pair", "plan", {"a": _DEV, "b": _DEV}, ("a", "b"),
     "two devices of one kind drawn as a mirror image: same row, symmetric about one axis, opposite gate sides")
_reg("stack", "plan", {"upper": _DEV, "lower": _DEV}, ("upper", "lower"),
     "two devices in one column, upper directly above lower")
_reg("orient", "plan", {"dev": _DEV, "gate": {"type": "string", "enum": ["L", "R"]}, "flip_v": {"type": "boolean"}},
     ("dev",), "gate/base side of a transistor (L|R) and/or flip_v: draw it upside down relative to the symbol's "
     "convention (NMOS/NPN drain/collector up, PMOS/PNP source/emitter up, diode anode / source + up)",
     ("dev", "gate", "flip_v"))
_reg("label_net", "plan", {"net": _NET}, ("net",), "draw a net with name labels instead of one wire tree")
_reg("wire_net", "plan", {"net": _NET}, ("net",), "draw a net as one wire tree (never labelled automatically)")
_reg("port_side", "plan", {"net": _NET, "side": {"type": "string", "enum": list(SIDES)}}, ("net", "side"),
     "side of the drawing (L R T B) where a port's pin glyph goes")
_reg("islands", "plan", {"value": {"type": "boolean", "description": "true: cut into islands; false: one placement"}},
     ("value",), "true: the label nets (and automatic bridge labels on in/bias/clk nets) cut the circuit into islands "
     "placed side by side; false: one placement of every device, label nets still drawn as labels (default without "
     "this op: false when the plan has rows/cols, else true)")
_reg("axis_policy", "plan", {"mode": {"type": "string", "enum": ["on", "none"],
                                       "description": "on (default): the policy with the settings given; none: off"},
                              "min_devices": {"type": "integer", "minimum": 0,
                                              "description": "smallest circuit it applies to (default 11)"},
                              "levels": {"type": "boolean", "description": "levels through R / L chains (default "
                                                                           "true)"},
                              "bridge": {"type": "boolean", "description": "the bridge rule after placement, then "
                                                                           "placement again (default true)"}},
     (), "two-terminal parts that axis / first do not name: in circuits of at least min_devices devices, nets reached "
     "through resistor / inductor chains are levelled (the part stands vertically, higher net on top; a diode with "
     "its cathode on a supply-like port cathode up), and after placement a part not on a rail lies horizontally only "
     "where it bridges two columns at its own row, else it stands vertically with the net that attaches higher on "
     "top. mode none: the round-2 rule (also the default without this op)", ("mode", "min_devices", "levels", "bridge"))
_reg("label_pitch", "plan", {"mode": {"type": "string", "enum": ["keep", "first"]}}, ("mode",),
     "when some of the plan's label nets do not fit as labels at the tightest pitch: keep draws at a wider pitch where "
     "they fit (compaction removes the extra room); first (default) keeps the tightest pitch and draws them as wires")
_reg("route_tree", "plan", {"mode": {"type": "string", "enum": ["centroid", "extreme", "cheapest"]}}, ("mode",),
     "how the router grows each net's wire tree: centroid (default, round 2) from the pin nearest the pins' centroid, "
     "nearest pin next; extreme from the pin at one end of the net's longer extent; cheapest: the pin whose "
     "connection costs least (length, bends, crossings) next")
_reg("label_policy", "plan", {"mode": {"type": "string", "enum": ["on", "none"],
                                        "description": "on (default): the policy with rate / span; none: off"},
                               "rate": {"type": "number", "minimum": 0, "maximum": 1,
                                        "description": "official label rate of the net's class and fan-out (default "
                                                       "0.2)"},
                               "span": {"type": "integer", "minimum": 0,
                                        "description": "slot span of its devices, rows + columns (default 4)"}},
     (), "the engine's label policy after placement: label every long multi-pin net that official drawings usually "
     "label (rate) and whose devices lie far apart (span), in addition to label_nets; never rails, wire_nets, "
     "port_side nets or supply-like nets. mode none turns it off (without this op it is on only when the plan has no "
     "label_nets)", ("mode", "rate", "span"))
_reg("port_policy", "plan", {"mode": {"type": "string", "enum": ["on", "none"],
                                       "description": "on (default): cap and pull as given; none: neither"},
                              "tail": {"type": "number", "exclusiveMinimum": 0,
                                       "description": "longest port tail, in device pitches (default 3)"},
                              "pull": {"type": "integer", "minimum": 0, "maximum": 20,
                                       "description": "placement weight toward the requested side (default 0: off)"},
                              "free": {"type": "integer", "minimum": 0, "maximum": 50,
                                       "description": "slots from the side that the pull leaves free (default 2)"}},
     (), "how port_side is honoured: port tails at most `tail` pitches (a side that needs more is drawn at the net's "
     "outermost pin and reported unmet), and with pull > 0 the net's outermost device pulled toward its side in "
     "placement. mode none: every requested side drawn whatever the tail, no pull", ("mode", "tail", "pull", "free"))
_reg("compact", "plan", {"mode": {"type": "string", "enum": ["full", "lines", "off"],
                                   "description": "full: pack parts and wires closer; lines: remove the empty grid "
                                                  "lines; off: as routed"}},
     ("mode",), "compaction after routing: mode lines removes every grid row and column on which nothing lies (no "
     "part, text, wire bend or wire along it), keeping one empty line per gap; full then packs parts, wires and "
     "labels closer (minimum wire length, slot rows and columns kept aligned, texts kept clear); off keeps the "
     "drawing as routed", ("mode",))
_reg("text_clear", "plan", {"value": {"type": "boolean",
                                      "description": "true: wires keep off every text; false: round-2 name boxes"}},
     ("value",), "true: the routing grid reserves every text xschem draws (device names and values, marker and port "
     "names, port glyphs), so no wire runs through one; false (default without this op): the round-2 name boxes")
_reg("rail", "plan", {"net": _NET, "role": {"type": "string", "enum": ["supply", "ground", "none"],
                                            "description": "supply (markers, on top), ground (at the bottom) or none "
                                                           "(a signal net again)"}},
     ("net", "role"), "draw a net as a supply or ground rail besides the rails named as such (e.g. a regulator's VIN, "
     "a battery Vbat), or none: as a signal net. A rail leaves wire_nets, label_nets and port_side. On a plan with "
     "rails auto, the detector's list is written into the plan first")
_reg("rails", "plan", {"mode": {"type": "string", "enum": ["auto", "none"],
                                "description": "auto: the engine's supply-like detector names the extra rails; none: "
                                               "no extra rail"}},
     ("mode",), "auto: the engine names the supply-like ports (declared ports that only feed transistors from above, "
     "e.g. a regulator's VIN) and draws them as supply rails; none: only the rails named as such (the default)")
_reg("axis", "plan", {"dev": _DEV, "axis": {"type": "string", "enum": ["V", "H"]},
                     "first": {"type": "string", "description": "pin role (p/n; diode a/k) or the net on that pin"}},
     ("dev",), "two-terminal part (R, C, L, diode, source): drawn vertically (V) or horizontally (H; not sources), "
     "and/or `first`: the pin drawn on top (V) or on the left (H), as its role or its net (e.g. the VDD end on top); "
     "a switch takes first only (the pin drawn on the left)", ("dev", "axis", "first"))
_reg("move", "edit", {"dev": _DEV, "dx": _INT10, "dy": _INT10}, ("dev", "dx", "dy"),
     "move a device in the saved drawing; its wires stretch (a jog or a moved corner keeps them orthogonal)")
_reg("flip", "edit", {"dev": _DEV}, ("dev",),
     "mirror a device left/right about its channel axis (the gate goes to the other side); wires stretch")
_reg("swap", "edit", {"a": _DEV, "b": _DEV}, ("a", "b"), "exchange the places of two devices; wires stretch")
_reg("align", "edit", {"devs": {"type": "array", "items": _DEV, "minItems": 2},
                       "axis": {"type": "string", "enum": ["row", "col"]}}, ("devs", "axis"),
     "row: move devices to the first one's height (pin-box centre); col: onto the first one's channel axis")
_reg("nudge_wire", "edit", {"net": _NET, "at": _PT, "dx": _INT10, "dy": _INT10}, ("net", "at", "dx", "dy"),
     "shift the wire segment of `net` through point `at` across itself (vertical segment: dx, horizontal: dy); "
     "its neighbours stretch, attached pins keep a connector")
_reg("move_label", "edit", {"net": _NET, "dx": _INT10, "dy": _INT10, "at": _PT,
                            "label": {"type": "string", "description": "label instance name (when a net has several)"}},
     ("net", "dx", "dy"), "move a net label / port / supply marker of `net`; its stub wire stretches. With several "
     "labels on the net give `at` (the nearest one) or `label`", ("net", "dx", "dy", "at", "label"))
_reg("tcl", "edit", {"script": {"type": "string", "description": "Tcl run in a safe interpreter (expert)"}},
     ("script",), "expert: a raw xschem editor script. Available: n2s_move NAME DX DY, n2s_moveto, n2s_move_set "
     "{{NAME DX DY} ..}, n2s_flip, n2s_swap, n2s_align {NAMES} row|col, n2s_nudge_seg X1 Y1 X2 Y2 DX DY, "
     "n2s_addwire, n2s_delwire, n2s_wire_list, n2s_pins, n2s_anchor, and `xschem` limited to read/edit commands "
     "(no load/save/exit/netlist, no files, no exec)")

PLAN_OPS = tuple(k for k, s in OPS.items() if s.kind == "plan")
EDIT_OPS = tuple(k for k, s in OPS.items() if s.kind == "edit")


def ops_help() -> str:
    lines = ["Plan operations (the engine redraws the plan; reported when it cannot honour a decision):"]
    lines += [f"  {s.name}({', '.join(s.params)}): {s.help}" for s in OPS.values() if s.kind == "plan"]
    lines += ["Edit operations (xschem editor scripts on the saved drawing; checked after every op, a connectivity "
              "break is refused with its blame):"]
    lines += [f"  {s.name}({', '.join(s.params)}): {s.help}" for s in OPS.values() if s.kind == "edit"]
    return "\n".join(lines)


def result(op, status: str, reason: str = "", blame=None, **extra) -> dict:
    """An OpResult: {op, status: applied|refused|failed, reason, blame, ...extra}."""
    return {"op": op, "status": status, "reason": reason, "blame": list(blame or []), **extra}


def normalize(op) -> tuple:
    """(name, args) of an op dict ({"op": name, ...} or {"op": name, "args": [...]}); raises ValueError."""
    if not isinstance(op, dict):
        raise ValueError(f"an op is a dict with an 'op' key, got {type(op).__name__}")
    name = op.get("op")
    if name not in OPS:
        raise ValueError(f"unknown op {name!r}; known: {', '.join(OPS)}")
    spec = OPS[name]
    args = {k: v for k, v in op.items() if k not in ("op", "args")}
    if "args" in op:
        pos = op["args"]
        if not isinstance(pos, (list, tuple)) or len(pos) > len(spec.params):
            raise ValueError(f"{name}: args must be a list of at most {len(spec.params)} values {list(spec.params)}")
        for k, v in zip(spec.params, pos):
            args.setdefault(k, v)
    if name == "relate" and "rel" not in args:
        for alias in ("relation", "op_rel", "kind"):
            if alias in args:
                args["rel"] = args.pop(alias)
    unknown = [k for k in args if k not in spec.schema["properties"] and k not in ("why",)]
    if unknown:
        raise ValueError(f"{name}: unknown argument(s) {unknown}; arguments: {list(spec.schema['properties'])}")
    missing = [k for k in spec.schema["required"] if args.get(k) is None]
    if missing:
        raise ValueError(f"{name}: missing argument(s) {missing}")
    return name, args


# ============================================================================================ names
class Names:
    """Device and net names of a circuit, resolved exactly, then case-insensitively, then by display name (M6 for a
    PDK device card XM6)."""

    def __init__(self, circuit):
        from ..io.xschem import display_name
        self.c = circuit
        self.devs = {d.name: d for d in circuit.devices}
        self._dfold: dict = {}
        for n, d in self.devs.items():
            self._dfold.setdefault(n.casefold(), set()).add(n)
            dn = display_name(DDevice(name=n, kind=d.kind))
            if dn != n:
                self._dfold.setdefault(dn.casefold(), set()).add(n)
        self.nets = set(circuit.nets())
        self._nfold: dict = {}
        for n in self.nets:
            self._nfold.setdefault(n.casefold(), set()).add(n)

    @staticmethod
    def _pick(name, exact, fold, what, known):
        if not isinstance(name, str) or not name:
            raise ValueError(f"{what} name must be a non-empty string, got {name!r}")
        if name in exact:
            return name
        c = fold.get(name.casefold(), set())
        if len(c) == 1:
            return next(iter(c))
        if len(c) > 1:
            raise ValueError(f"{what} {name!r} is ambiguous: {sorted(c)}")
        ks = sorted(known)
        more = f" ... ({len(ks)} in all)" if len(ks) > 40 else ""
        raise ValueError(f"unknown {what} {name!r}; {what}s: {', '.join(ks[:40])}{more}")

    def dev(self, name) -> str:
        return self._pick(name, self.devs, self._dfold, "device", self.devs)

    def net(self, name) -> str:
        return self._pick(name, self.nets, self._nfold, "net", self.nets)

    def kind(self, dev: str) -> str:
        return self.devs[dev].kind

    def port_nets(self) -> set:
        from ..recognize import classify_port
        rails = {n for n in self.nets if is_ground(n) or is_supply(n)}
        return {n for n in self.nets if classify_port(n) in ("in", "out", "bias", "clk")} | \
            {p for p in (self.c.ports or []) if p and p not in rails}


def _is_rail(net) -> bool:
    return is_ground(net) or is_supply(net)


def _plan_rails(plan) -> set:
    """The nets a plan's `rails` key draws as rails (n2s.railpolicy); empty without the key."""
    r = (plan or {}).get("rails")
    return {n for k in ("supply", "ground") for n in (r.get(k) or [] if isinstance(r, dict) else [])}


def _int10(v, what) -> int:
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise ValueError(f"{what} must be a number, got {v!r}") from None
    if abs(f - round(f)) > 1e-9 or int(round(f)) % GRID:
        raise ValueError(f"{what}={v!r} is off the {GRID}-unit grid (use a multiple of {GRID})")
    return int(round(f))


def _side(v) -> str:
    s = str(v or "").strip().upper()
    s = {"LEFT": "L", "RIGHT": "R", "TOP": "T", "BOTTOM": "B", "UP": "T", "DOWN": "B"}.get(s, s)
    if s not in SIDES:
        raise ValueError(f"side must be one of L R T B, got {v!r}")
    return s


def _gate(v):
    if v is None:
        return None
    s = str(v).strip().upper()
    s = {"LEFT": "L", "RIGHT": "R"}.get(s, s)
    if s not in ("L", "R"):
        raise ValueError(f"gate must be L or R, got {v!r}")
    return s


def _bool(v, what: str = "flip_v"):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)) and v in (0, 1):
        return bool(v)
    if isinstance(v, str) and v.strip().lower() in ("true", "false", "1", "0", "yes", "no"):
        return v.strip().lower() in ("true", "1", "yes")
    raise ValueError(f"{what} must be true or false, got {v!r}")


# ============================================================================================ decisions
def decision_id(dec: dict) -> str:
    t = dec["type"]
    if t == "relation":
        return f"relation:{dec['a']}:{dec['op']}:{dec['b']}"
    if t in ("row", "col"):
        return f"{t}:{dec['dev']}"
    if t == "block":
        return f"block:{dec['name']}"
    if t == "block_order":
        return f"block_order:{dec['a']}<{dec['b']}"
    if t in ("label", "wire"):
        return f"{t}:{dec['net']}"
    if t == "orient":
        return f"orient:{dec['dev']}:{'gate' if 'gate' in dec else 'flip_v'}"
    if t == "pair":
        return f"pair:{dec['a']}:{dec['b']}"
    if t == "port_side":
        return f"port_side:{dec['net']}"
    if t == "islands":
        return "islands"
    if t == "label_policy":
        return "label_policy"
    if t == "axis_policy":
        return "axis_policy"
    if t == "route_tree":
        return "route_tree"
    if t == "label_pitch":
        return "label_pitch"
    if t == "port_policy":
        return "port_policy"
    if t == "compact":
        return "compact"
    if t == "text_clear":
        return "text_clear"
    if t in ("axis", "first"):
        return f"{t}:{dec['dev']}"
    if t == "rail":
        return f"rail:{dec['net']}"
    if t == "rails":
        return "rails"
    return f"{t}:{json.dumps(dec, sort_keys=True, default=str)}"


def plan_decisions(plan: dict) -> list[dict]:
    """Every decision of a plan, as typed records (the units of the adherence readback and the decision ledger)."""
    plan = plan or {}
    out = []
    for r in plan.get("relations") or []:
        try:
            a, op, b = r[0], r[1], r[2]
        except (TypeError, IndexError, KeyError):
            continue
        d = {"type": "relation", "a": a, "op": op, "b": b}
        if len(r) > 3:
            d["w"] = r[3]
        out.append(d)
    for k in ("rows", "cols"):
        for dev, v in (plan.get(k) or {}).items():
            out.append({"type": k[:-1], "dev": dev, "target": v})
    for b in plan.get("blocks") or []:
        out.append({"type": "block", "name": b.get("name"), "devices": list(b.get("devices") or [])})
    order = list(plan.get("block_order") or [])
    for a, b in zip(order, order[1:]):
        out.append({"type": "block_order", "a": a, "b": b})
    for n in plan.get("label_nets") or []:
        out.append({"type": "label", "net": n})
    for n in plan.get("wire_nets") or []:
        out.append({"type": "wire", "net": n})
    for dev, o in (plan.get("orient") or {}).items():
        if not isinstance(o, dict):
            continue
        if o.get("gate") is not None:
            out.append({"type": "orient", "dev": dev, "gate": o["gate"]})
        if o.get("flip_v") is not None:
            out.append({"type": "orient", "dev": dev, "flip_v": bool(o["flip_v"])})
    for p in plan.get("pairs") or []:
        try:
            out.append({"type": "pair", "a": p[0], "b": p[1]})
        except (TypeError, IndexError, KeyError):
            continue
    for n, s in (plan.get("port_side") or {}).items():
        out.append({"type": "port_side", "net": n, "side": s})
    if isinstance(plan.get("islands"), bool):
        out.append({"type": "islands", "value": plan["islands"]})
    if isinstance(plan.get("label_policy"), (dict, str)):
        out.append({"type": "label_policy", "value": copy.deepcopy(plan["label_policy"])})
    if isinstance(plan.get("axis_policy"), (dict, str)):
        out.append({"type": "axis_policy", "value": copy.deepcopy(plan["axis_policy"])})
    if isinstance(plan.get("route_tree"), str):
        out.append({"type": "route_tree", "value": plan["route_tree"]})
    if isinstance(plan.get("label_pitch"), str):
        out.append({"type": "label_pitch", "value": plan["label_pitch"]})
    if isinstance(plan.get("port_policy"), (dict, str)):
        out.append({"type": "port_policy", "value": copy.deepcopy(plan["port_policy"])})
    if isinstance(plan.get("compact"), str):
        out.append({"type": "compact", "value": plan["compact"]})
    if isinstance(plan.get("text_clear"), bool):
        out.append({"type": "text_clear", "value": plan["text_clear"]})
    for key in ("axis", "first"):
        v = plan.get(key)
        for dev, x in (v.items() if isinstance(v, dict) else ()):
            out.append({"type": key, "dev": dev, key: x})
    rails = plan.get("rails")
    if rails == "auto":
        out.append({"type": "rails", "value": "auto"})
    for role in ("supply", "ground"):
        for n in (rails.get(role) or [] if isinstance(rails, dict) else []):
            out.append({"type": "rail", "net": n, "role": role})
    for d in out:
        d["id"] = decision_id(d)
    return out


def decision_value_key(dec: dict) -> tuple:
    """The identity of a decision WITH its value (decision_id names the slot only: orient:M1:gate holds L or R): two
    decisions with the same key state the same thing (a relation's weight and a pair's order do not matter)."""
    t = dec.get("type")
    if t == "relation":
        return (t, dec.get("a"), dec.get("op"), dec.get("b"))
    if t == "block":
        return (t, dec.get("name"), tuple(sorted(map(str, dec.get("devices") or []))))
    if t == "pair":
        return (t, tuple(sorted(map(str, (dec.get("a"), dec.get("b"))))))
    if t == "orient":
        k = "gate" if "gate" in dec else "flip_v"
        return (t, dec.get("dev"), k, dec.get(k))
    if t in ("row", "col"):
        return (t, dec.get("dev"), dec.get("target"))
    if t == "port_side":
        return (t, dec.get("net"), dec.get("side"))
    if t == "block_order":
        return (t, dec.get("a"), dec.get("b"))
    if t in ("label", "wire"):
        return (t, dec.get("net"))
    if t in ("islands", "compact", "text_clear", "route_tree", "label_pitch"):
        return (t, dec.get("value"))
    if t in ("label_policy", "port_policy", "axis_policy"):
        return (t, json.dumps(dec.get("value"), sort_keys=True, default=str))
    if t in ("axis", "first"):
        return (t, dec.get("dev"), dec.get(t))
    if t == "rail":
        return (t, dec.get("net"), dec.get("role"))
    if t == "rails":
        return (t, dec.get("value"))
    return (t, json.dumps({k: v for k, v in dec.items() if k != "id"}, sort_keys=True, default=str))


# ============================================================================================ adherence readback
def _device_extent(dr: Drawing):
    xs, ys = [], []
    for d in dr.devices.values():
        if d.bbox:
            xs += [d.bbox[0], d.bbox[2]]
            ys += [d.bbox[1], d.bbox[3]]
        for p in d.pins.values():
            xs.append(p.x)
            ys.append(p.y)
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def port_side_of(dr: Drawing, x: float, y: float) -> str:
    """Side of the device extent nearest to (x, y) (outside a side counts as nearest to it); ties L, R, T, B."""
    ext = _device_extent(dr)
    if ext is None:
        return "L"
    x0, y0, x1, y1 = ext
    dists = {"L": x - x0, "R": x1 - x, "T": y - y0, "B": y1 - y}
    return min(SIDES, key=lambda s: (dists[s], SIDES.index(s)))


def _flipped(dev: DDevice):
    """True/False: drawn upside down relative to the symbol convention; None when not applicable / unknown."""
    desc = orientation_descriptor(dev)
    if dev.kind in CONVENTIONAL_DRAIN:
        dd = desc.get("drain")
        return None if dd not in ("U", "D") else dd != CONVENTIONAL_DRAIN[dev.kind]
    if dev.kind in POLAR_FIRST:
        if desc.get("axis") != "V" or not desc.get("first"):
            return None
        return desc["first"] != POLAR_FIRST[dev.kind]
    return None


def _drawn_two_pose(dev: DDevice) -> tuple:
    """(axis, first) of a drawn two-terminal part or switch from its two pins (p/n; diode a/k): axis 'V' when they
    differ at least as much in y as in x (drawing.orientation_descriptor), first = the role of the pin on top (V) / on
    the left (H); (None, None) without both pins."""
    r1, r2 = ("a", "k") if dev.kind == "diode" else ("p", "n")
    a, b = dev.pins.get(r1), dev.pins.get(r2)
    if a is None or b is None:
        return None, None
    ax = "V" if abs(a.y - b.y) >= abs(a.x - b.x) else "H"
    return ax, (r1 if ((a.y < b.y) if ax == "V" else (a.x < b.x)) else r2)


def _wanted_role(dev: DDevice, value):
    """The pin role a plan's `first` value names for a drawn device: the role itself, or the role of the one drawn
    pin whose net it names (exactly, else case-insensitively); None when neither."""
    r1, r2 = ("a", "k") if dev.kind == "diode" else ("p", "n")
    if value in (r1, r2):
        return value
    if not isinstance(value, str):
        return None
    tests = [lambda n: n == value] + ([] if value in ("p", "n", "a", "k") else
                                      [lambda n: n.casefold() == value.casefold()])
    for same in tests:
        hit = [r for r in (r1, r2) if dev.pins.get(r) is not None and isinstance(dev.pins[r].net, str)
               and same(dev.pins[r].net)]
        if len(hit) == 1:
            return hit[0]
        if len(hit) == 2:
            return None
    return None


def adherence(plan: dict, drawing: Drawing, placement: dict | None = None, labels: dict | None = None,
              ports: dict | None = None, compaction: dict | None = None, text: dict | None = None,
              rails: dict | None = None, axis: dict | None = None, tree: dict | None = None,
              lpitch: dict | None = None) -> list[dict]:
    """Plan-adherence readback: one entry {decision, id, honoured, detail} per plan decision (see the module doc).
    `placement` is the placement record of the version that drew the plan ({"cut": bool, "n": islands}; engine7
    Realized.info["islands"]): the islands decision is read from it (a drawing does not show it); without it that
    decision is reported not honoured ('no placement record'). `labels` is that version's label-policy record
    (engine7 Realized.info["label_policy"]: mode, rate, span, nets): the label_policy decision is honoured when the
    engine ran the policy as asked and every net it chose is drawn with labels. `ports` is that version's port record
    (engine7 Realized.info["ports"]: mode, tail, pull, free, unmet): the port_policy decision is honoured when the
    engine used the settings asked and no port tail of the drawing is longer than the cap (n2s.portcheck), and not
    when it asks for a pull (> 0) on a drawing that pinned placement drew (placement record pinned: no placer pulls).
    `compaction` is that version's compaction record (engine7 Realized.info["compact"]: mode, applied, removed lines,
    stage, full): the compact decision is honoured when the engine ran the mode asked and, for "lines", the compacted
    drawing was kept (or there was nothing to remove), for "full", the constraint-compacted drawing was kept. `text` is that version's text record (engine7 Realized.info["text_clear"]:
    {"on": bool}): the text_clear decision is honoured when the engine reserved the texts as asked. `rails` is that
    version's rails record (engine7 Realized.info["rails"]: mode, supply, ground): rails "auto" is honoured when the
    engine ran the detector; a rail decision is read from the drawing. `axis` is that version's axis-policy record
    (engine7 Realized.info["axis_policy"]: mode, applied, min_devices, levels, bridge, decisions): axis_policy is
    honoured when the engine ran the policy with the settings asked ("none": off). `tree` is that version's router
    record (engine7 Realized.info["route_tree"]: {"mode"}): route_tree is honoured when the router used the mode.
    `lpitch` is that version's label-pitch record (engine7 Realized.info["label_pitch"]: mode, tries, rolled_back):
    label_pitch is honoured when the engine used the mode and, for "keep", none of the plan's label nets rolled back
    (or no wider rung drew fewer)."""
    from ..fidelity import cluster_ranks, pitch

    dr = drawing
    cen = {n: d.center() for n, d in dr.devices.items()}
    p = pitch(cen, fallback=6.0 * (dr.unit or 10.0)) or 1.0
    tie = TIE * p
    lnets = _drawn_label_nets(dr)
    nets = dr.nets() | {lab.net for lab in dr.labels if lab.net}
    out = []

    def add(dec, ok, detail):
        out.append({"decision": dec, "id": dec["id"], "honoured": bool(ok), "detail": detail})

    def missing(*ds):
        return [d for d in ds if d not in cen]

    ranks = {"row": cluster_ranks({n: c[1] / p for n, c in cen.items()}, TIE),
             "col": cluster_ranks({n: c[0] / p for n, c in cen.items()}, TIE)}
    targets = {"row": (plan or {}).get("rows") or {}, "col": (plan or {}).get("cols") or {}}
    for dec in plan_decisions(plan):
        t = dec["type"]
        if t == "relation":
            a, op, b = dec["a"], dec["op"], dec["b"]
            m = missing(a, b)
            if m:
                add(dec, False, f"not drawn: {', '.join(map(str, m))}")
                continue
            dx, dy = cen[b][0] - cen[a][0], cen[b][1] - cen[a][1]
            ok = {"left_of": dx > tie, "right_of": dx < -tie, "above": dy > tie, "below": dy < -tie,
                  "same_row": abs(dy) <= tie, "same_col": abs(dx) <= tie}.get(op)
            if ok is None:
                add(dec, False, f"unknown relation {op!r}")
                continue
            add(dec, ok, f"{b} - {a}: dx {dx / p:+.2f}, dy {dy / p:+.2f} pitch (tie {TIE})")
        elif t in ("row", "col"):
            dev = dec["dev"]
            if missing(dev):
                add(dec, False, f"not drawn: {dev}")
                continue
            tg = {d: v for d, v in targets[t].items() if d in cen}
            rk = ranks[t]
            others = [e for e in tg if e != dev]
            try:
                want = int(dec["target"])
            except (TypeError, ValueError):
                add(dec, False, f"bad target {dec['target']!r}")
                continue
            if others:
                bad = [e for e in others
                       if (rk[dev] > rk[e]) - (rk[dev] < rk[e]) != (want > int(tg[e])) - (want < int(tg[e]))]
                add(dec, not bad, f"drawn {t} rank {rk[dev]} (target {want})" +
                    (f"; order differs from {', '.join(bad[:6])}" if bad else "; consistent with the other targets"))
            else:
                add(dec, rk[dev] == want, f"drawn {t} rank {rk[dev]} (target {want})")
        elif t == "block":
            ds = [d for d in dec["devices"] if d in cen]
            if not ds:
                add(dec, False, "no device of the block is drawn")
                continue
            xs = [cen[d][0] for d in ds]
            ys = [cen[d][1] for d in ds]
            x0, x1, y0, y1 = min(xs) - tie / 2, max(xs) + tie / 2, min(ys) - tie / 2, max(ys) + tie / 2
            intr = sorted(o for o, c in cen.items() if o not in dec["devices"] and x0 < c[0] < x1 and y0 < c[1] < y1)
            add(dec, not intr, "together" if not intr else f"other devices inside the block: {', '.join(intr[:8])}")
        elif t == "block_order":
            blocks = {b.get("name"): [d for d in b.get("devices") or [] if d in cen]
                      for b in (plan or {}).get("blocks") or []}
            da, db = blocks.get(dec["a"]), blocks.get(dec["b"])
            if not da or not db:
                add(dec, False, "block missing or not drawn")
                continue
            ca = sum(cen[d][0] for d in da) / len(da)
            cb = sum(cen[d][0] for d in db) / len(db)
            add(dec, cb - ca > tie, f"centroid x {dec['b']} - {dec['a']}: {(cb - ca) / p:+.2f} pitch")
        elif t == "label":
            n = dec["net"]
            add(dec, n in lnets, "drawn with labels" if n in lnets else
                ("drawn as one wire tree" if n in nets else "net not in the drawing"))
        elif t == "wire":
            n = dec["net"]
            add(dec, n in nets and n not in lnets, "drawn with labels" if n in lnets else
                ("drawn as one wire tree" if n in nets else "net not in the drawing"))
        elif t == "orient":
            dev = dr.devices.get(dec["dev"])
            if dev is None:
                add(dec, False, f"not drawn: {dec['dev']}")
                continue
            desc = orientation_descriptor(dev)
            if "gate" in dec:
                g = desc.get("gate")
                want = str(dec["gate"]).upper()[:1]
                add(dec, g is not None and g == want, f"drawn gate side {g} (wanted {want})")
            else:
                f = _flipped(dev)
                want = "upside down" if bool(dec["flip_v"]) else "upright"
                add(dec, f is not None and f == bool(dec["flip_v"]),
                    f"drawn {'upside down' if f else 'upright' if f is not None else 'orientation unknown'} "
                    f"(wanted {want}; {desc})")
        elif t == "pair":
            a, b = dec["a"], dec["b"]
            m = missing(a, b)
            if m:
                add(dec, False, f"not drawn: {', '.join(map(str, m))}")
                continue
            dx, dy = cen[b][0] - cen[a][0], cen[b][1] - cen[a][1]
            ga = orientation_descriptor(dr.devices[a]).get("gate")
            gb = orientation_descriptor(dr.devices[b]).get("gate")
            row_ok = abs(dy) <= tie and abs(dx) > tie
            gate_ok = ga is None or gb is None or ga != gb
            add(dec, row_ok and gate_ok, f"dy {dy / p:+.2f} pitch, dx {dx / p:+.2f}; gates {ga}/{gb}")
        elif t == "port_side":
            n = dec["net"]
            labs = [lab for lab in dr.labels if lab.kind == "port" and lab.net == n]
            if not labs:
                add(dec, False, "no port glyph for the net")
                continue
            sides = [port_side_of(dr, lab.x, lab.y) for lab in labs]
            want = str(dec["side"]).upper()[:1]
            add(dec, sides[0] == want, f"port drawn on side {sides[0]} (wanted {want})" +
                (f" (all: {sides})" if len(sides) > 1 else ""))
        elif t == "islands":
            want = bool(dec["value"])
            if not isinstance(placement, dict) or "cut" not in placement:
                add(dec, False, "no placement record for this version (islands are a placement mode, not visible in "
                                "a drawing)")
                continue
            cut, n_isl = bool(placement["cut"]), placement.get("n")
            add(dec, cut == want, (f"placed as {n_isl} island(s) (cut at the label nets)" if cut else
                                   "placed as one placement (no island cut)") +
                ("" if cut == want else ("; a pinned plan is always one placement" if placement.get("pinned") else "")))
        elif t == "label_policy":
            want = dec["value"]
            if not isinstance(labels, dict) or "mode" not in labels:
                add(dec, False, "no label-policy record for this version (the policy's choice is made by the engine "
                                "that drew the plan)")
                continue
            if want == "none":
                ok = labels.get("mode") == "none" and not labels.get("nets")
                add(dec, ok, "policy off" if ok else f"policy ran ({labels.get('mode')}): {labels.get('nets')}")
                continue
            want = want if isinstance(want, dict) else {}
            asked = {"rate": float(want.get("rate", 0.2)), "span": int(want.get("span", 4))}
            ran = labels.get("mode") == "explicit" and labels.get("rate") is not None and \
                abs(float(labels["rate"]) - asked["rate"]) < 1e-9 and labels.get("span") == asked["span"]
            chosen = list(labels.get("nets") or [])
            wired = [n for n in chosen if n not in lnets]
            add(dec, ran and not wired,
                (f"policy rate {labels.get('rate')}, span {labels.get('span')}: labelled {chosen or 'no net'}"
                 if ran else f"policy not run as asked (record: {labels.get('mode')}, rate {labels.get('rate')}, "
                             f"span {labels.get('span')})") +
                (f"; drawn as wires: {wired}" if wired else "") +
                (f"; kept as wires: {sorted(labels.get('excluded') or {})}" if labels.get("excluded") else ""))
        elif t == "port_policy":
            from ..portpolicy import params as _port_params
            from ..portcheck import port_report
            want, mode = _port_params({"port_policy": dec["value"]})
            if not isinstance(ports, dict) or "mode" not in ports:
                add(dec, False, "no port record for this version (the cap and the pull are applied by the engine "
                                "that drew the plan)")
                continue
            ran = ports.get("mode") == mode and ports.get("tail") == want["tail"] and \
                ports.get("pull") == want["pull"] and ports.get("free") == want["free"]
            rep = port_report(dr)
            over = rep["tails_over_cap"] if want["tail"] is None else \
                [r_["net"] for r_ in rep["ports"] if (r_["tail_pitch"] or 0.0) > want["tail"] + 1e-9]
            unmet = [f"{u.get('net')} ({u.get('side') or '-'}, {u.get('why')})" for u in ports.get("unmet") or []]
            # pinned placement (n2s.pinplace) has no placer to pull: a pull > 0 does nothing on a pinned drawing (the
            # placement record says pinned; a plan relaxed to the soft placer is not pinned and is pulled)
            no_pull = isinstance(placement, dict) and placement.get("pinned") is True and (want["pull"] or 0) > 0
            add(dec, ran and not no_pull and not (want["tail"] is not None and over),
                ("pinned: no placement pull; " if no_pull else "") +
                (f"engine settings tail {ports.get('tail')}, pull {ports.get('pull')}, free {ports.get('free')}"
                 if ran else f"not run as asked (record: {ports.get('mode')}, tail {ports.get('tail')}, pull "
                             f"{ports.get('pull')}, free {ports.get('free')})") +
                f"; longest port tail {rep['max_tail_pitch']:.2f} pitch" +
                (f"; tails above the cap: {over}" if want["tail"] is not None and over else "") +
                (f"; requested sides drawn otherwise: {', '.join(unmet)}" if unmet else ""))
        elif t == "text_clear":
            if not isinstance(text, dict) or "on" not in text:
                add(dec, False, "no text record for this version (the reservation is made by the engine that drew "
                                "the plan)")
                continue
            add(dec, bool(text.get("on")) == bool(dec["value"]),
                "the routing grid reserved every text xschem draws" if text.get("on") else
                "the round-2 name boxes were reserved")
        elif t == "compact":
            from ..compact import params as _compact_params
            want, _how = _compact_params({"compact": dec["value"]})
            if not isinstance(compaction, dict) or "mode" not in compaction:
                add(dec, False, "no compaction record for this version (compaction is applied by the engine that "
                                "drew the plan)")
                continue
            ran = compaction.get("mode") == want
            full = compaction.get("full") if isinstance(compaction.get("full"), dict) else {}
            if want == "full":                 # readability step s6: the constraint-compacted drawing was kept
                kept = compaction.get("stage") == "full"
            else:
                kept = want == "off" or bool(compaction.get("applied")) or \
                    not (compaction.get("removed_cols") or compaction.get("removed_rows"))
            add(dec, ran and kept,
                (f"engine mode {compaction.get('mode')}" if ran else
                 f"not run as asked (record: {compaction.get('mode')})") +
                (f"; removed {compaction.get('removed_cols', 0)} grid columns and {compaction.get('removed_rows', 0)}"
                 f" rows" if want in ("lines", "full") and compaction.get("removed_cols", 0) + compaction.get(
                     "removed_rows", 0) and compaction.get("applied") else "") +
                (f"; constraint compaction kept at device spacing {full.get('spacing')} px" if want == "full" and
                 full.get("applied") else "") +
                (f"; {compaction.get('why')}" if compaction.get("why") else "") +
                (f"; {full.get('why')}" if want == "full" and full.get("why") else ""))
        elif t == "label_pitch":
            if not isinstance(lpitch, dict) or "mode" not in lpitch:
                add(dec, False, "no label-pitch record for this version (the pitch is chosen by the engine that drew "
                                "the plan)")
                continue
            rb = list(lpitch.get("rolled_back") or [])
            add(dec, lpitch.get("mode") == dec["value"],
                f"label pitch {lpitch.get('mode')}: rung {lpitch.get('rung')}" +
                (f" (first exact rung {lpitch.get('rung_first')})" if lpitch.get("wider") else "") +
                (f"; plan label nets drawn as wires: {rb}" if rb else ""))
        elif t == "route_tree":
            if not isinstance(tree, dict) or "mode" not in tree:
                add(dec, False, "no router record for this version (the tree start is chosen by the engine that drew "
                                "the plan)")
                continue
            add(dec, tree.get("mode") == dec["value"], f"router tree start: {tree.get('mode')}")
        elif t == "axis_policy":
            from ..axispolicy import params as _axis_params
            if not isinstance(axis, dict) or "mode" not in axis:
                add(dec, False, "no axis-policy record for this version (the policy runs in the engine that drew the "
                                "plan)")
                continue
            want, wmode = _axis_params({"axis_policy": dec["value"]})
            if want is None:
                ok = axis.get("mode") == "none" and not axis.get("applied")
                add(dec, ok, "policy off" if ok else f"not run as asked (record: {axis.get('mode')})")
                continue
            ran = axis.get("mode") == wmode and axis.get("min_devices") == want["min_devices"]
            if ran and axis.get("applied"):
                ran = axis.get("levels") == want["levels"] and axis.get("bridge") == want["bridge"]
            dd = axis.get("decisions") or {}
            add(dec, ran, (("applied: " + (f"{len(dd)} part(s) decided by the bridge rule" if dd else
                                           "no part decided by the bridge rule")) if axis.get("applied") else
                           "not applied (circuit below min_devices, or every two-terminal part named by the plan)")
                if ran else f"not run as asked (record: {axis.get('mode')}, min_devices {axis.get('min_devices')})")
        elif t == "rails":
            if not isinstance(rails, dict) or "mode" not in rails:
                add(dec, False, "no rails record for this version (the detector runs in the engine that drew the "
                                "plan)")
                continue
            named = list(rails.get("supply") or []) + list(rails.get("ground") or [])
            add(dec, rails.get("mode") == "auto",
                (f"the detector named {named}" if named else "the detector named no supply-like port")
                if rails.get("mode") == "auto" else f"not run as asked (record: {rails.get('mode')})")
        elif t == "rail":
            n, role = dec["net"], dec["role"]
            kinds = {lab.kind for lab in dr.labels if lab.net == n}
            want = "power" if role == "supply" else "ground"
            if want in kinds:
                add(dec, True, f"drawn with {role} markers")
            elif n in lnets and not kinds & {"power", "ground"}:
                add(dec, True, f"drawn with rail-name labels at its pins (a {role} named as such is in the deck: its "
                               "markers stay the drawing's one marker net of that kind)")
            else:
                add(dec, False, "not in the drawing" if n not in nets else
                    f"drawn with {'ground' if role == 'supply' else 'supply'} markers" if kinds & {"power", "ground"}
                    else "drawn as one wire tree")
        elif t in ("axis", "first"):
            dev = dr.devices.get(dec["dev"])
            if dev is None:
                add(dec, False, f"not drawn: {dec['dev']}")
                continue
            ax, fi = _drawn_two_pose(dev)
            if ax is None:
                add(dec, False, f"{dec['dev']} has no two drawn pins (p/n or a/k)")
                continue
            if t == "axis":
                want = str(dec["axis"]).upper()[:1]
                add(dec, ax == want, f"drawn {'vertically' if ax == 'V' else 'horizontally'} (wanted {want})")
            else:
                want = _wanted_role(dev, dec["first"])
                where = "on top" if ax == "V" else "on the left"
                add(dec, want is not None and fi == want,
                    f"pin {fi} drawn {where} (wanted {want if want is not None else repr(dec['first'])})")
        else:
            add(dec, False, f"unknown decision type {t!r}")
    return out


def placement_record(session, v, key: str = "islands") -> dict | None:
    """The placement record (Version.metrics["islands"], set by Session.from_plan; `key` "label_policy": the label
    policy's record) of the version that drew `v`'s drawing: `v`'s own, else the nearest ancestor's (an editor version
    keeps its base's placement and labels)."""
    seen = set()
    cur = v
    while cur is not None and cur.idx not in seen:
        seen.add(cur.idx)
        rec = (cur.metrics or {}).get(key)
        if isinstance(rec, dict):
            return rec
        if cur.parent is None:
            return None
        try:
            cur = session.versions[cur.parent]
        except (IndexError, TypeError, AttributeError):
            return None
    return None


def annotate_adherence(session, v):
    """Adherence of a version's plan on its read-back drawing: written to <version>/adherence.json and summarised in
    v.metrics['plan_adherence'] / v.metrics['plan_unhonoured']. Returns the entries (None without plan/drawing)."""
    if not v.plan:
        return None
    try:
        dr = session.drawing(v.idx)
    except (OSError, ValueError, KeyError):
        return None
    adh = adherence(v.plan, dr, placement_record(session, v), placement_record(session, v, "label_policy"),
                    placement_record(session, v, "ports"), placement_record(session, v, "compact"),
                    placement_record(session, v, "text_clear"), placement_record(session, v, "rails"),
                    placement_record(session, v, "axis_policy"), placement_record(session, v, "route_tree"),
                    placement_record(session, v, "label_pitch"))
    try:
        (Path(v.dir) / "adherence.json").write_text(json.dumps(adh, indent=1, default=str))
    except OSError:
        pass
    un = [{"id": a["id"], "detail": a["detail"]} for a in adh if not a["honoured"]]
    v.metrics["plan_adherence"] = {"decisions": len(adh), "honoured": len(adh) - len(un)}
    v.metrics["plan_unhonoured"] = un
    return adh


# ============================================================================================ plan ops
def _drop_axis_relations(plan, a, b, axis_ops):
    keep, dropped = [], []
    for r in plan.get("relations") or []:
        try:
            ra, rop, rb = r[0], r[1], r[2]
        except (TypeError, IndexError, KeyError):
            keep.append(r)
            continue
        if {ra, rb} == {a, b} and rop in axis_ops:
            dropped.append(list(r))
        else:
            keep.append(r)
    plan["relations"] = keep
    return dropped


def _add_relation(plan, a, op, b, w=None):
    axis = X_OPS if op in X_OPS else Y_OPS
    dropped = _drop_axis_relations(plan, a, b, axis)
    plan["relations"].append([a, op, b] if w is None else [a, op, b, int(w)])
    return dropped, {"type": "relation", "a": a, "op": op, "b": b}


def _pose_check(dev, kind: str, ax, first) -> tuple:
    """(axis error, first error, first's role) of an `axis` op (n2s.pinplace: two_terminal_pose honours both keys in
    both placers; the same rules as draft.sanitize_plan / tools.plan_problems)."""
    from ..pinplace import FIRST_KINDS, HORIZONTAL_OK, TWO_TERMINAL, first_role

    ax_err = fi_err = ""
    role = None
    if ax is not None:
        if ax not in ("V", "H"):
            ax_err = f"axis must be V or H, got {ax!r}"
        elif kind not in TWO_TERMINAL:
            ax_err = (f"{dev.name} is a {kind}: axis applies to two-terminal parts (R, C, L, diode, source)"
                      + ("; a switch is drawn horizontal, give first only" if kind == "switch" else ""))
        elif ax == "H" and kind not in HORIZONTAL_OK:
            ax_err = f"{dev.name} is a {kind}: sources are drawn vertical (no horizontal symbol)"
    if first is not None:
        if kind not in FIRST_KINDS:
            fi_err = f"{dev.name} is a {kind}: first applies to two-terminal parts and switches"
        else:
            role, why = first_role(dev, first)
            if role is None:
                fi_err = why
    return ax_err, fi_err, role


PINNED_SOFT = ("the plan is pinned (rows / cols are hard slots: the drawn arrangement is kept exactly), so {what} "
               "would not change the drawing; move devices with place {{dev, row, col}} (the drawn grid's row and "
               "column, row 0 at the top)")


def apply_plan_ops(plan: dict, ops: list, circuit) -> tuple:
    """Apply plan ops to a copy of `plan`. Returns (new plan, [OpResult]); every applied result lists the ids of
    the decisions it made (`decisions`). Invalid ops are refused with the reason, never guessed.

    A decision that a later op of the same list replaces or removes (orient gate L, then gate R; a mirror_pair that
    drops an earlier gate side; place twice) is not in the returned plan: its result lists it under `superseded`
    as {"id", "by": index of the op (in `ops`) after which it was gone}, so the readback never credits or blames the
    engine for it."""
    p = copy.deepcopy(plan or {})
    nm = Names(circuit)
    pinned = bool(p.get("pin"))         # n2s.pinplace: rows / cols are hard slots; soft relations do nothing
    results = []
    made: list = []                      # (result index, decision dict, value key)
    gone: dict = {}                      # made index -> op index after which the decision was (last) gone
    for oi, op in enumerate(ops):
        _track_superseded(p, made, gone, oi - 1)
        try:
            name, a = normalize(op)
            if OPS[name].kind != "plan":
                raise ValueError(f"{name} is an edit op")
            decs, note = [], ""
            if pinned and name in ("relate", "group", "order_groups", "stack", "islands", "axis_policy"):
                raise ValueError(PINNED_SOFT.format(what={"relate": "a relation", "group": "a block",
                                                          "order_groups": "a block order",
                                                          "stack": "a stack", "islands": "an island setting",
                                                          "axis_policy": "an axis policy"}[name]))
            if name == "relate":
                x, y = nm.dev(a["a"]), nm.dev(a["b"])
                rel = str(a["rel"]).strip().lower()
                if rel not in REL_OPS:
                    raise ValueError(f"relation must be one of {', '.join(REL_OPS)}, got {a['rel']!r}")
                if x == y:
                    raise ValueError("a relation needs two different devices")
                w = a.get("w")
                if w is not None and (not isinstance(w, (int, float)) or int(w) < 1):
                    raise ValueError(f"weight must be a positive integer, got {w!r}")
                dropped, d = _add_relation(p, x, rel, y, w)
                decs.append(d)
                if dropped:
                    note = f"replaced {dropped}"
            elif name == "place":
                dev = nm.dev(a["dev"])
                row, col = a["row"], a["col"]
                if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in (row, col)):
                    raise ValueError(f"row and col must be integers >= 0, got {row!r}, {col!r}")
                p.setdefault("rows", {})[dev] = row
                p.setdefault("cols", {})[dev] = col
                decs += [{"type": "row", "dev": dev, "target": row}, {"type": "col", "dev": dev, "target": col}]
                if pinned:
                    if isinstance(p.get("xy"), dict):
                        p["xy"].pop(dev, None)           # where it used to be drawn must not steer a split
                    note = ("pinned plan: a hard slot; if the cell is taken, the devices in it are split into "
                            "adjacent columns in name order")
            elif name == "group":
                bname = str(a["name"]).strip()
                if not bname:
                    raise ValueError("a block needs a name")
                devs = a["devices"]
                if not isinstance(devs, (list, tuple)) or not devs:
                    raise ValueError("devices must be a non-empty list")
                ds = []
                for d in devs:
                    d = nm.dev(d)
                    if d not in ds:
                        ds.append(d)
                moved = []
                blocks = []
                for b in p.get("blocks") or []:
                    if b.get("name") == bname:
                        continue
                    left = [d for d in b.get("devices") or [] if d not in ds]
                    if len(left) != len(b.get("devices") or []):
                        moved.append(b.get("name"))
                    if left:
                        blocks.append(dict(b, devices=left))
                blocks.append({"name": bname, "devices": ds})
                p["blocks"] = blocks
                names = {b["name"] for b in blocks}
                if p.get("block_order"):
                    p["block_order"] = [b for b in p["block_order"] if b in names]
                decs.append({"type": "block", "name": bname, "devices": ds})
                if moved:
                    note = f"devices taken from block(s) {moved}"
            elif name == "order_groups":
                names = a["names"]
                if not isinstance(names, (list, tuple)) or len(names) < 2:
                    raise ValueError("names must list at least two blocks")
                have = [b.get("name") for b in p.get("blocks") or []]
                unknown = [b for b in names if b not in have]
                if unknown:
                    raise ValueError(f"unknown block(s) {unknown}; blocks: {have or '(none: use group first)'}")
                if len(set(names)) != len(names):
                    raise ValueError("a block is listed twice")
                p["block_order"] = list(names)
                decs += [{"type": "block_order", "a": x, "b": y} for x, y in zip(names, names[1:])]
            elif name == "mirror_pair":
                x, y = nm.dev(a["a"]), nm.dev(a["b"])
                if x == y:
                    raise ValueError("a mirror pair needs two different devices")
                if nm.kind(x) != nm.kind(y):
                    raise ValueError(f"a mirror pair needs two devices of one kind ({x}: {nm.kind(x)}, "
                                     f"{y}: {nm.kind(y)})")
                old = [q for q in p.get("pairs") or [] if set(q[:2]) & {x, y}]
                p["pairs"] = [q for q in p.get("pairs") or [] if not (set(q[:2]) & {x, y})] + [[x, y]]
                if pinned:                               # mirrored gate sides in their slots; no same_row relation
                    decs.append({"type": "pair", "a": x, "b": y})
                    note = ("pinned plan: the pair is drawn mirrored (opposite gate sides) in its current slots; "
                            "same_row is not applied - put both in one row with place")
                else:
                    _drop_axis_relations(p, x, y, {"same_col"})
                    dropped, d = _add_relation(p, x, "same_row", y)
                    decs += [{"type": "pair", "a": x, "b": y}, d]
                o = p.get("orient") or {}
                gx, gy = (o.get(x) or {}).get("gate"), (o.get(y) or {}).get("gate")
                if gx is not None and gx == gy:
                    p["orient"][y] = {k: v for k, v in p["orient"][y].items() if k != "gate"} or {}
                    if not p["orient"][y]:
                        p["orient"].pop(y)
                    note = f"dropped {y}'s gate side (a mirror pair has opposite gate sides)"
                if old:
                    note = (note + "; " if note else "") + f"replaced pair(s) {old}"
            elif name == "stack":
                x, y = nm.dev(a["upper"]), nm.dev(a["lower"])
                if x == y:
                    raise ValueError("stack needs two different devices")
                pairs = [q for q in p.get("pairs") or [] if set(q[:2]) == {x, y}]
                if pairs:
                    p["pairs"] = [q for q in p["pairs"] if set(q[:2]) != {x, y}]
                    note = f"dropped the mirror pair {pairs[0]}"
                _, d1 = _add_relation(p, x, "same_col", y)
                _, d2 = _add_relation(p, x, "above", y)
                decs += [d1, d2]
            elif name == "orient":
                dev = nm.dev(a["dev"])
                kind = nm.kind(dev)
                g = _gate(a.get("gate"))
                fv = None if a.get("flip_v") is None else _bool(a["flip_v"])
                if g is None and fv is None:
                    raise ValueError("orient needs gate (L|R) and/or flip_v")
                if g is not None and kind not in GATE_KINDS:
                    raise ValueError(f"{dev} is a {kind}: only MOS and bipolar transistors have a gate side")
                if fv is not None and kind not in FLIPV_KINDS:
                    raise ValueError(f"{dev} is a {kind}: flip_v applies to transistors, diodes and two-terminal "
                                     "sources only")
                cur = dict((p.get("orient") or {}).get(dev) or {})
                if g is not None:
                    cur["gate"] = g
                    decs.append({"type": "orient", "dev": dev, "gate": g})
                if fv is not None:
                    cur["flip_v"] = fv
                    decs.append({"type": "orient", "dev": dev, "flip_v": fv})
                p.setdefault("orient", {})[dev] = cur
            elif name in ("label_net", "wire_net"):
                n = nm.net(a["net"])
                if _is_rail(n):
                    raise ValueError(f"{n} is a supply/ground rail: rails are drawn with their markers")
                if n in _plan_rails(p):
                    raise ValueError(f"{n} is a rail of the plan (rails): rail {n} none first")
                had_labels = "label_nets" in p
                ln = [x for x in p.get("label_nets") or [] if x != n]
                wn = [x for x in p.get("wire_nets") or [] if x != n]
                (ln if name == "label_net" else wn).append(n)
                p["wire_nets"] = wn
                if not wn:
                    p.pop("wire_nets")
                # a plan without its own label list gets the engine's label policy (n2s.labelpolicy); giving it one
                # would turn the policy off, so a label_net writes the default thresholds into the plan (the policy's
                # labels stay) and a wire_net leaves the list absent
                if had_labels or ln:
                    p["label_nets"] = ln
                if name == "label_net" and not had_labels and "label_policy" not in p:
                    from ..labelpolicy import DEFAULT as _LP_DEFAULT
                    p["label_policy"] = dict(_LP_DEFAULT)
                    decs.append({"type": "label_policy", "value": dict(_LP_DEFAULT)})
                    note = (f"the plan had no label list, so the engine's label policy labelled its long nets; it "
                            f"stays on (label_policy {dict(_LP_DEFAULT)} written into the plan; label_policy "
                            f"mode none turns it off)")
                decs.append({"type": "label" if name == "label_net" else "wire", "net": n})
            elif name == "port_side":
                n = nm.net(a["net"])
                s = _side(a["side"])
                if _is_rail(n):
                    raise ValueError(f"{n} is a supply/ground rail: rails are drawn with supply/ground markers")
                if n in _plan_rails(p):
                    raise ValueError(f"{n} is a rail of the plan (rails): its pin is joined by name; rail {n} none "
                                     "first")
                if n not in nm.port_nets():
                    raise ValueError(f"{n} is not a port of the cell (ports: {', '.join(sorted(nm.port_nets()))})")
                p.setdefault("port_side", {})[n] = s
                decs.append({"type": "port_side", "net": n, "side": s})
                if n in (p.get("label_nets") or []):
                    note = (f"{n} is a label net: its port glyph takes the place of the label of its outermost pin "
                            f"toward {s} (use wire_net to draw it as one wire tree)")
            elif name == "islands":
                val = _bool(a["value"], "value")
                p["islands"] = val
                decs.append({"type": "islands", "value": val})
            elif name == "label_policy":
                mode = str(a.get("mode") or "on").strip().lower()
                if mode not in ("on", "none"):
                    raise ValueError(f"mode must be on or none, got {a.get('mode')!r}")
                rate, span = a.get("rate"), a.get("span")
                if mode == "none":
                    if rate is not None or span is not None:
                        raise ValueError("mode none takes no rate / span")
                    val = "none"
                else:
                    from ..labelpolicy import DEFAULT as _LP_DEFAULT
                    val = dict(_LP_DEFAULT)
                    if rate is not None:
                        if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0 <= rate <= 1:
                            raise ValueError(f"rate must be a number in [0, 1], got {rate!r}")
                        val["rate"] = float(rate)
                    if span is not None:
                        if isinstance(span, bool) or not isinstance(span, int) or span < 0:
                            raise ValueError(f"span must be a whole number >= 0, got {span!r}")
                        val["span"] = span
                p["label_policy"] = val
                decs.append({"type": "label_policy", "value": val})
            elif name == "label_pitch":
                from ..labelpitch import MODES as _LP_MODES
                mode = str(a.get("mode") or "").strip().lower()
                if mode not in _LP_MODES:
                    raise ValueError(f"mode must be one of {', '.join(_LP_MODES)}, got {a.get('mode')!r}")
                p["label_pitch"] = mode
                decs.append({"type": "label_pitch", "value": mode})
                if mode == "keep" and not p.get("label_nets"):
                    note = "the plan has no label_nets: the pitch is chosen as before"
            elif name == "route_tree":
                from ..route import TREE_MODES as _TREE_MODES
                mode = str(a.get("mode") or "").strip().lower()
                if mode not in _TREE_MODES:
                    raise ValueError(f"mode must be one of {', '.join(_TREE_MODES)}, got {a.get('mode')!r}")
                p["route_tree"] = mode
                decs.append({"type": "route_tree", "value": mode})
            elif name == "axis_policy":
                mode = str(a.get("mode") or "on").strip().lower()
                if mode not in ("on", "none"):
                    raise ValueError(f"mode must be on or none, got {a.get('mode')!r}")
                given = {k: a.get(k) for k in ("min_devices", "levels", "bridge") if a.get(k) is not None}
                if mode == "none":
                    if given:
                        raise ValueError("mode none takes no min_devices / levels / bridge")
                    val = "none"
                else:
                    from ..axispolicy import DEFAULT as _AP_DEFAULT, sanitize as _ap_sanitize
                    keep, probs = _ap_sanitize(given)
                    if probs:
                        raise ValueError("; ".join(probs))
                    val = {**_AP_DEFAULT, **keep}
                p["axis_policy"] = val
                decs.append({"type": "axis_policy", "value": val})
            elif name == "port_policy":
                mode = str(a.get("mode") or "on").strip().lower()
                if mode not in ("on", "none"):
                    raise ValueError(f"mode must be on or none, got {a.get('mode')!r}")
                given = {k: a.get(k) for k in ("tail", "pull", "free") if a.get(k) is not None}
                if mode == "none":
                    if given:
                        raise ValueError("mode none takes no tail / pull / free")
                    val = "none"
                else:
                    from ..portpolicy import DEFAULT as _PP_DEFAULT, sanitize as _pp_sanitize
                    keep, probs = _pp_sanitize(given)
                    if probs:
                        raise ValueError("; ".join(probs))
                    val = {**_PP_DEFAULT, **keep}
                p["port_policy"] = val
                decs.append({"type": "port_policy", "value": val})
                if pinned and mode != "none":
                    note = "pinned plan: the tail cap applies; the pull acts only if the plan is relaxed to the soft placer"
            elif name == "text_clear":
                val = _bool(a["value"], "value")
                p["text_clear"] = val
                decs.append({"type": "text_clear", "value": val})
            elif name == "compact":
                from ..compact import MODES as _CMODES
                mode = str(a.get("mode") or "").strip().lower()
                if mode not in _CMODES:
                    raise ValueError(f"mode must be one of {', '.join(_CMODES)}, got {a.get('mode')!r}")
                p["compact"] = mode
                decs.append({"type": "compact", "value": mode})
            elif name == "rail":
                from ..netlist import is_ground_by_name, is_supply_by_name
                from ..railpolicy import clean as _rails_clean, params as _rails_params
                n = nm.net(a["net"])
                role = str(a.get("role") or "").strip().lower()
                if role not in ("supply", "ground", "none"):
                    raise ValueError(f"role must be supply, ground or none, got {a.get('role')!r}")
                if is_ground_by_name(n) or is_supply_by_name(n):
                    raise ValueError(f"{n} is a {'ground' if is_ground_by_name(n) else 'supply'} rail by its name")
                if isinstance(p.get("rails"), dict):
                    cur, _probs = _rails_clean(nm.c, p["rails"])
                else:                                    # "auto" / the engine's default, written into the plan
                    cur, mode, _rep = _rails_params(nm.c, p)
                    seeded = [x for x in cur["supply"] + cur["ground"] if x != n]
                    if seeded:
                        note = (f"the engine's supply-like detector drew {seeded} as rails for this plan; they stay "
                                f"(written into the plan)")
                        decs += [{"type": "rail", "net": x, "role": r_} for r_ in ("supply", "ground")
                                 for x in cur[r_] if x != n]
                sup = [x for x in cur["supply"] if x != n] + ([n] if role == "supply" else [])
                gnd = [x for x in cur["ground"] if x != n] + ([n] if role == "ground" else [])
                p["rails"] = {"supply": sup, "ground": gnd}
                if role != "none":
                    decs.append({"type": "rail", "net": n, "role": role})
                    # a rail is drawn with its markers: the plan's wire / label / port-side decisions for it go (the
                    # engine would drop them silently; tools.plan_problems rejects a plan that keeps them)
                    moved = []
                    for key in ("wire_nets", "label_nets"):
                        if n in (p.get(key) or []):
                            p[key] = [x for x in p[key] if x != n]
                            moved.append(key)
                    if not p.get("wire_nets"):
                        p.pop("wire_nets", None)
                    if n in (p.get("port_side") or {}):
                        p["port_side"].pop(n)
                        moved.append("port_side")
                    if moved:
                        note = (note + "; " if note else "") + (
                            f"{n} removed from {', '.join(moved)}: a rail is drawn with its markers (its port pin "
                            f"joined by name)")
                else:
                    note = (note + "; " if note else "") + f"{n} is drawn as a signal net"
            elif name == "rails":
                mode = str(a.get("mode") or "").strip().lower()
                if mode not in ("auto", "none"):
                    raise ValueError(f"mode must be auto or none, got {a.get('mode')!r}")
                if mode == "auto":
                    p["rails"] = "auto"
                    decs.append({"type": "rails", "value": "auto"})
                else:
                    p["rails"] = {"supply": [], "ground": []}
                    note = "only the rails named as such"
            elif name == "axis":
                dev = nm.dev(a["dev"])
                kind = nm.kind(dev)
                ax = None if a.get("axis") is None else str(a["axis"]).strip().upper()[:1]
                fv = a.get("first")
                if ax is None and fv is None:
                    raise ValueError("axis needs axis (V|H) and/or first (the pin role or net drawn on top / left)")
                ax_err, fi_err, role = _pose_check(nm.devs[dev], kind, ax, fv)
                if ax_err or fi_err:
                    raise ValueError(ax_err or fi_err)
                if ax is not None:
                    p.setdefault("axis", {})[dev] = ax
                    decs.append({"type": "axis", "dev": dev, "axis": ax})
                if role is not None:
                    p.setdefault("first", {})[dev] = role
                    decs.append({"type": "first", "dev": dev, "first": role})
                    if role != fv:
                        note = f"first {fv!r} is pin {role} of {dev}"
            for d in decs:
                d["id"] = decision_id(d)
                made.append((len(results), d, decision_value_key(d)))
            results.append(result(op, "applied", note, decisions=[d["id"] for d in decs]))
        except (KeyError, TypeError, ValueError) as e:
            results.append(result(op, "refused", str(e) or type(e).__name__))
    _track_superseded(p, made, gone, len(ops) - 1)
    final = {decision_value_key(d) for d in plan_decisions(p)}
    for mi, (ri, d, key) in enumerate(made):
        if key not in final:
            results[ri].setdefault("superseded", []).append({"id": d["id"], "by": gone.get(mi, ri)})
    return p, results


def _track_superseded(p: dict, made: list, gone: dict, oi: int):
    """After op `oi`: every decision made so far that is no longer in the plan is (last) gone after op oi."""
    if not made or oi < 0:
        return
    keys = {decision_value_key(d) for d in plan_decisions(p)}
    for mi, (_ri, _d, key) in enumerate(made):
        if key not in keys and mi not in gone:
            gone[mi] = oi
        elif key in keys:
            gone.pop(mi, None)


# ============================================================================================ edit ops
def _lab_insts(doc):
    from ..io.xschem import LABEL_TYPES
    out = []
    for inst in doc.insts:
        if inst.sd is not None and inst.sd.type in LABEL_TYPES and inst.sd.pins:
            x, y = inst.t(next(iter(inst.sd.pins.values())))
            out.append((str(inst.props.get("name", "")), str(inst.attr("lab", "") or ""), x, y, inst.sd.type,
                        Path(inst.sym).name))
    return out


def _dev_insts(doc) -> set:
    from ..io.xschem import LABEL_TYPES
    return {str(i.props.get("name", "")) for i in doc.insts if i.sd is not None and i.sd.type not in LABEL_TYPES}


def _seg_dist(p, a, b) -> float:
    (x, y), (x0, y0), (x1, y1) = p, a, b
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 <= 0 else max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
    return ((x - (x0 + t * dx)) ** 2 + (y - (y0 + t * dy)) ** 2) ** 0.5


# ============================================================================================ edit planner (re-route)
class PlanError(ValueError):
    """The re-route planner cannot express an edit (off-grid geometry, a collision, no free route)."""


BEND_COST = 4              # lattice router: a bend costs as much as 4 grid steps
CROSS_COST = 2             # crossing another net's wire
HUG_COST = 2               # running along a device box edge
TEXT_COST = 3              # running through a device's text (name, value)
BOX_INSET = 1.5            # device box inset (drawcheck wire_through_device: 0.15 grid)
CHAR_W, TEXT_H = 7.0, 13.0  # estimated glyph width / line height of xschem text at size 0.25 (schematic units)
ROUTE_MARGIN = 8           # lattice steps around the drawing the router may use
MAX_EXPAND = 300000


def _snap(v: float) -> int:
    return int(round(v / GRID)) * GRID


def _anchor(pins: list) -> tuple:
    """Anchor of an instance from its pin points (as the Tcl n2s_anchor): x = the x shared by most pins (a
    transistor's channel axis; >= 2 pins and a unique maximum), else the middle of the pins; y = middle of the pins."""
    xs = [p[0] for p in pins]
    ys = [p[1] for p in pins]
    cnt = Counter(round(x, 3) for x in xs)
    top = cnt.most_common()
    if len(top) and top[0][1] >= 2 and (len(top) == 1 or top[1][1] < top[0][1]):
        ax = top[0][0]
    else:
        ax = (min(xs) + max(xs)) / 2.0
    return (ax, (min(ys) + max(ys)) / 2.0)


@dataclass(frozen=True)
class Xform:
    """A rigid change of one instance: translation by (dx, dy), or (mirror=True) a left/right mirror about x = ax."""
    dx: float = 0.0
    dy: float = 0.0
    mirror: bool = False
    ax: float = 0.0

    def pt(self, p):
        return (2 * self.ax - p[0], p[1]) if self.mirror else (p[0] + self.dx, p[1] + self.dy)

    def inst(self, x, y, rot, flip) -> tuple:
        if self.mirror:
            return (2 * self.ax - x, y, (4 - rot) % 4, 1 - flip)
        return (x + self.dx, y + self.dy, rot, flip)

    def null(self) -> bool:
        return not self.mirror and abs(self.dx) < 1e-9 and abs(self.dy) < 1e-9


def inst_text_boxes(inst) -> list:
    """Estimated boxes of an xschem instance's visible texts (@attributes substituted), as placed."""
    out = []
    for txt, tx, ty, _trot, tflip, size, tp in (inst.sd.texts if inst.sd is not None else []):
        t = re.sub(r"@(\w+)", lambda m: str(inst.attr(m.group(1), "") or ""), str(txt)).strip()
        if not t:
            continue
        k = (size or 0.25) / 0.25
        rows = t.split("\n")
        w, h = max(len(r) for r in rows) * CHAR_W * k, len(rows) * TEXT_H * k
        if str(tp.get("hcenter", "")).lower() == "true":
            x0, x1 = tx - w / 2, tx + w / 2
        elif tflip:
            x0, x1 = tx - w, tx
        else:
            x0, x1 = tx, tx + w
        y0, y1 = (ty - h / 2, ty + h / 2) if str(tp.get("vcenter", "")).lower() == "true" else (ty, ty + h)
        pts = [inst.t((x, y)) for x in (x0, x1) for y in (y0, y1)]
        out.append((min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts),
                    max(q[1] for q in pts)))
    return out


def _on_grid(v) -> bool:
    return abs(v / GRID - round(v / GRID)) < 1e-6


def _L(p) -> tuple:
    return (int(round(p[0] / GRID)), int(round(p[1] / GRID)))


def _same(p, q) -> bool:
    return abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6


def _interior(p, a, b) -> bool:
    if _same(p, a) or _same(p, b):
        return False
    if abs(a[0] - b[0]) < 1e-6:
        return abs(p[0] - a[0]) < 1e-6 and min(a[1], b[1]) < p[1] < max(a[1], b[1])
    if abs(a[1] - b[1]) < 1e-6:
        return abs(p[1] - a[1]) < 1e-6 and min(a[0], b[0]) < p[0] < max(a[0], b[0])
    return False


class EditGeometry:
    """The saved drawing as the edit planner sees it: device and label instances (xschem placement), their pins and
    label points with nets, wires with nets, in the file's order (`read_sch` + `read_xschem` of the same file)."""

    def __init__(self, sch_path):
        from ..io import xschem as XS

        self.path = Path(sch_path)
        self.doc = XS.read_sch(self.path)
        self.dr = XS.read_xschem(self.path)
        self.inst: dict = {}            # instance name -> SInst (devices and labels)
        self.devices: list = []         # device instance names
        self.pins: dict = {}            # ("p", dev, pin) -> (x, y)
        self.labels: dict = {}          # ("l", name) -> (x, y)
        self.net: dict = {}             # element key -> net
        self.wires: dict = {}           # ("w", i) -> ((x1, y1), (x2, y2))
        labs = iter(self.dr.labels)
        for inst in self.doc.insts:
            sd = inst.sd
            if sd is None:
                continue
            name = str(inst.props.get("name", "") or "")
            if sd.type in XS.LABEL_TYPES:
                if not sd.pins:
                    continue
                lab = next(labs, None)
                if not name or name in self.inst:
                    raise PlanError(f"a label instance without a unique name ({name!r})")
                self.inst[name] = inst
                key = ("l", name)
                self.labels[key] = inst.t(next(iter(sd.pins.values())))
                self.net[key] = lab.net if lab is not None else str(inst.attr("lab", "") or "")
            elif name in self.dr.devices and sd.pins:
                if name in self.inst:
                    raise PlanError(f"two instances named {name}")
                self.inst[name] = inst
                self.devices.append(name)
                dd = self.dr.devices[name]
                for pn, xy in inst.pins().items():
                    key = ("p", name, pn)
                    self.pins[key] = xy
                    self.net[key] = next((p.net for p in dd.pins.values() if _same((p.x, p.y), xy)), "")
        for i, (w, dw) in enumerate(zip(self.doc.wires, self.dr.wires)):
            key = ("w", i)
            self.wires[key] = ((w.x1, w.y1), (w.x2, w.y2))
            self.net[key] = dw.net

    def inst_pins(self, name, place=None) -> dict:
        """{pin: (x, y)} of an instance, at its own placement or at `place` = (x, y, rot, flip)."""
        inst = self.inst[name]
        if place is not None:
            from dataclasses import replace
            inst = replace(inst, x=place[0], y=place[1], rot=place[2], flip=place[3])
        return inst.pins()

    def device_box(self, name, place=None):
        """drawcheck.device_box of the instance (ink box with the pin box) at its placement or at `place`."""
        from dataclasses import replace
        inst = self.inst[name]
        if place is not None:
            inst = replace(inst, x=place[0], y=place[1], rot=place[2], flip=place[3])
        x0, y0, x1, y1 = inst.bbox()
        for x, y in inst.pins().values():
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
        return (x0, y0, x1, y1)

    def _at(self, name, place=None):
        from dataclasses import replace
        inst = self.inst[name]
        return inst if place is None else replace(inst, x=place[0], y=place[1], rot=place[2], flip=place[3])

    def ink_box(self, name, place=None):
        """The symbol's own drawing (lines, shapes, pins) of an instance, as placed."""
        return self._at(name, place).bbox()

    def text_boxes(self, name, place=None) -> list:
        """Estimated boxes of the instance's visible texts (@attributes substituted), as placed."""
        return inst_text_boxes(self._at(name, place))

    def anchor(self, name) -> tuple:
        pins = list(self.inst_pins(name).values())
        if not pins:
            i = self.inst[name]
            return (i.x, i.y)
        return _anchor(pins)

    def place_of(self, name) -> tuple:
        i = self.inst[name]
        return (i.x, i.y, i.rot, i.flip)


def _pieces(points: dict, segs: dict) -> dict:
    """Wire-connected pieces (xschem's geometric rules, names ignored): element key -> piece root."""
    from ..io.xschem import connectivity
    uf = connectivity(list(points.items()), [(k, a, b) for k, (a, b) in segs.items()], [])
    return {k: uf.find(k) for k in list(points) + list(segs)}


def plan_reroute(geo: EditGeometry, moves: dict) -> dict:
    """Plan an edit that moves / mirrors instances (`moves`: {device name: Xform}) by rip-up and re-route.

    Every wire chain from a moved pin is followed through plain corners: a chain that ends at a label / marker /
    port touching nothing else, at a pin of the same device or nowhere moves rigidly with the device (labels and
    supply markers stay attached the way they were drawn); any other chain (ending at a junction, another part, a
    wire interior) is ripped up. Each wire-connected piece of the drawing that the change split is then joined again
    by lattice routes (A*, grid steps, bend / crossing / box-edge costs) that never run along, end on or bend on
    another net's wire, never touch another net's pin, wire end or label, never enter a device box (inset 0.15 grid)
    and may cross other nets' wires straight across. Returns {"places": [(name, x, y, rot, flip)], "dels": [((x1, y1),
    (x2, y2))], "adds": [...], "routes": n}. Raises PlanError when the change cannot be planned."""
    moves = {d: x for d, x in moves.items() if not x.null()}
    if not moves:
        raise PlanError("nothing moves")
    for p in list(geo.pins.values()) + list(geo.labels.values()):
        if not (_on_grid(p[0]) and _on_grid(p[1])):
            raise PlanError(f"off-grid point {p}: the re-route planner works on the {GRID}-unit grid")
    for a, b in geo.wires.values():
        if not all(_on_grid(v) for v in (*a, *b)) or not (abs(a[0] - b[0]) < 1e-6 or abs(a[1] - b[1]) < 1e-6):
            raise PlanError(f"wire {a}-{b} is off-grid or not axis-aligned")

    ends_at: dict = {}
    for k, (a, b) in geo.wires.items():
        for p in (a, b):
            ends_at.setdefault(_L(p), []).append(k)
    pins_at: dict = {}
    for k, p in geo.pins.items():
        pins_at.setdefault(_L(p), []).append(k)
    labs_at: dict = {}
    for k, p in geo.labels.items():
        labs_at.setdefault(_L(p), []).append(k)

    def interiors(p, skip=()):
        return [k for k, (a, b) in geo.wires.items() if k not in skip and _interior(p, a, b)]

    ripped, rigid, rigid_labels = set(), {}, {}            # rigid: wire -> device; rigid_labels: label -> device
    for d, xf in sorted(moves.items()):
        for pn, P in sorted(geo.inst_pins(d).items()):
            if _same(xf.pt(P), P):
                continue                                    # the change leaves this pin in place: so are its wires
            E = list(ends_at.get(_L(P), []))
            I = interiors(P)
            other = [k for k in pins_at.get(_L(P), []) if k != ("p", d, pn)]
            L = list(labs_at.get(_L(P), []))
            if not E and not I and not other:
                for lk in L:
                    rigid_labels[lk] = d
                continue
            if len(E) != 1 or I or other or L:
                continue                                    # the pin is a junction: nothing to rip, re-join below
            walked, cur, w = [E[0]], P, E[0]
            while True:
                a, b = geo.wires[w]
                Q = b if _same(a, cur) else a
                EQ = [k for k in ends_at.get(_L(Q), []) if k != w]
                IQ = interiors(Q, skip=(w,))
                PQ = pins_at.get(_L(Q), [])
                own = [k for k in PQ if k[1] == d]
                oth = [k for k in PQ if k[1] != d]
                LQ = labs_at.get(_L(Q), [])
                if not EQ and not IQ and not oth:
                    for k in walked:
                        rigid.setdefault(k, d)
                    if not own:
                        for lk in LQ:
                            rigid_labels[lk] = d
                    break
                if len(EQ) == 1 and not IQ and not PQ and not LQ and EQ[0] not in walked:
                    cur, w = Q, EQ[0]
                    walked.append(w)
                    continue
                ripped.update(walked)
                break
    for k in list(rigid):
        if k in ripped or rigid[k] not in moves:
            rigid.pop(k)
    ripped -= set(rigid)

    # ---- the new state
    places, new_place = [], {}
    for d, xf in sorted(moves.items()):
        new_place[d] = xf.inst(*geo.place_of(d))
        places.append((d, *new_place[d]))
    pins = dict(geo.pins)
    for d in moves:
        for pn, xy in geo.inst_pins(d, new_place[d]).items():
            if not (_on_grid(xy[0]) and _on_grid(xy[1])):
                raise PlanError(f"{d}.{pn} would land off the grid at {xy}")
            pins[("p", d, pn)] = xy
    labels = dict(geo.labels)
    for lk, d in sorted(rigid_labels.items()):
        name = lk[1]
        pl = moves[d].inst(*geo.place_of(name))
        places.append((name, *pl))
        labels[lk] = moves[d].pt(geo.labels[lk])
    wires = {}
    for k, (a, b) in geo.wires.items():
        if k in ripped:
            continue
        wires[k] = (moves[rigid[k]].pt(a), moves[rigid[k]].pt(b)) if k in rigid else (a, b)
    ripped |= _clear_landing(geo, moves, new_place, pins, labels, wires, rigid, rigid_labels)
    ripped |= _prune_dangling(geo, moves, pins, labels, wires, ripped | set(rigid))
    dels = [geo.wires[k] for k in sorted(ripped | set(rigid))]
    adds = [wires[k] for k in sorted(rigid)]

    # ---- pieces before and after: each piece the change split is joined again
    pts0 = {**geo.pins, **geo.labels}
    piece0 = _pieces(pts0, geo.wires)
    pts1 = {**pins, **labels}
    piece1 = _pieces(pts1, wires)
    members: dict = {}
    for k, r in piece1.items():
        members.setdefault(r, []).append(k)
    join: dict = {}                                      # union of original pieces merged by the new geometry

    def jfind(x):
        join.setdefault(x, x)
        while join[x] != x:
            join[x] = join[join[x]]
            x = join[x]
        return x

    for r, ks in members.items():
        olds = sorted({piece0[k] for k in ks}, key=str)
        nets = {geo.net.get(k, "") for k in ks} - {""}
        if len(nets) > 1:
            raise PlanError(f"the moved parts land on other nets: {', '.join(sorted(nets))} would touch")
        for o in olds[1:]:
            ra, rb = jfind(olds[0]), jfind(o)
            if ra != rb:
                join[ra] = rb
    groups: dict = {}
    for r, ks in members.items():
        groups.setdefault(jfind(piece0[ks[0]]), []).append(r)
    moved_pins = {("p", d, pn) for d in moves for pn in geo.inst_pins(d)}
    lab_place = {pl[0]: tuple(pl[1:]) for pl in places}
    boxes = [geo.device_box(d, new_place.get(d)) for d in geo.devices]          # hard: devices,
    for k in geo.labels:                                                        # labels / markers and their text
        boxes.append(geo.ink_box(k[1], lab_place.get(k[1])))
        boxes += geo.text_boxes(k[1], lab_place.get(k[1]))
    soft = [b for d in geo.devices for b in geo.text_boxes(d, new_place.get(d))]  # soft: device names / values
    n_routes = 0
    for g in sorted(groups, key=str):
        subs = [set(members[r]) for r in groups[g]]
        if len(subs) < 2:
            continue
        net = next((geo.net[k] for s in subs for k in s if geo.net.get(k)), "")
        while len(subs) > 1:
            subs.sort(key=lambda s: (not (s & moved_pins), len(s), str(min(map(str, s)))))
            src = subs[0]
            others = set().union(*subs[1:])
            piece_keys = set().union(*subs)
            path = _route_piece(src, others, piece_keys, pins, labels, wires, boxes, soft)
            if path is None:
                raise PlanError(f"no free route to join net {net or '?'} again")
            segs = _path_segments(path)
            reached = next((i for i, s in enumerate(subs[1:], start=1)
                            if _touches_piece(path[-1], s, pins, labels, wires)), None)
            if reached is None:
                raise PlanError(f"a route for net {net or '?'} ended off its piece")
            for s in segs:
                k = ("r", n_routes, len(adds))
                wires[k] = s
                adds.append(s)
                geo.net[k] = net
                src.add(k)
            n_routes += 1
            subs[0] = src | subs[reached]
            del subs[reached]
    return {"places": places, "dels": dels, "adds": adds, "routes": n_routes}


def _pt_on(p, a, b) -> bool:
    return _same(p, a) or _same(p, b) or _interior(p, a, b)


def _seg_touch(s, t) -> bool:
    """Two axis-aligned wires connect (xschem): an end of one on any point of the other."""
    return _pt_on(s[0], *t) or _pt_on(s[1], *t) or _pt_on(t[0], *s) or _pt_on(t[1], *s)


def _through_box(a, b, box) -> bool:
    """An axis-aligned wire runs through the inside of a box (inset by BOX_INSET)."""
    x0, y0, x1, y1 = box[0] + BOX_INSET, box[1] + BOX_INSET, box[2] - BOX_INSET, box[3] - BOX_INSET
    if abs(a[0] - b[0]) < 1e-6:
        return x0 < a[0] < x1 and max(min(a[1], b[1]), y0) < min(max(a[1], b[1]), y1)
    if abs(a[1] - b[1]) < 1e-6:
        return y0 < a[1] < y1 and max(min(a[0], b[0]), x0) < min(max(a[0], b[0]), x1)
    return False


def _elem_name(k) -> str:
    return {"p": lambda: f"{k[1]}.{k[2]}", "l": lambda: f"label {k[1]}", "w": lambda: f"wire {k[1]}"}.get(
        k[0], lambda: str(k))()


def _wire_chain(k0, wires: dict, pins: dict, labels: dict, stop: set) -> set:
    """The wire `k0` with its continuations through plain corners (a point with exactly one other wire end and no
    pin, label or wire interior), up to the branch points on both sides."""
    chain = {k0}
    todo = [wires[k0][0], wires[k0][1]]
    pts = list(pins.values()) + list(labels.values())
    while todo:
        Q = todo.pop()
        ends = [j for j, (a, b) in wires.items() if j not in chain and (_same(a, Q) or _same(b, Q))]
        if len(ends) != 1 or ends[0] in stop or any(_same(x, Q) for x in pts) or \
                any(_interior(Q, a, b) for j, (a, b) in wires.items() if j not in chain):
            continue
        j = ends[0]
        chain.add(j)
        a, b = wires[j]
        todo.append(b if _same(a, Q) else a)
    return chain


def _clear_landing(geo, moves, new_place, pins, labels, wires, rigid, rigid_labels) -> set:
    """Where the moved parts (their pins, the labels and wires moving with them) land on another net's wire, or
    another net's wire now runs through a moved device's box, that wire's chain is ripped up as well (removed from
    `wires`; its piece is re-routed like the moved part's own). Landing on another net's pin or label cannot be
    cleared: PlanError. Returns the ripped keys."""
    moved_pts = [(k, p) for k, p in pins.items() if k[1] in moves] + [(k, labels[k]) for k in rigid_labels]
    moved_segs = [(k, wires[k]) for k in rigid if k in wires]
    moved_keys = {k for k, _ in moved_pts} | {k for k, _ in moved_segs}
    boxes = [(geo.device_box(d, new_place[d]), geo.device_box(d)) for d in sorted(moves)]
    fixed_pts = [(k, p) for k, p in list(pins.items()) + list(labels.items()) if k not in moved_keys]
    out: set = set()
    for _ in range(8):
        hits, fatal = set(), []
        for mk, p in moved_pts:
            n = geo.net.get(mk, "")
            hits.update(k for k, s in wires.items() if k not in moved_keys and geo.net.get(k) != n and _pt_on(p, *s))
            fatal += [(mk, k) for k, q in fixed_pts if geo.net.get(k) != n and _same(p, q)]
            fatal += [(mk, k) for k, q in moved_pts if k != mk and geo.net.get(k) != n and _same(p, q)]
        for mk, s in moved_segs:
            n = geo.net.get(mk, "")
            hits.update(k for k, t in wires.items() if k not in moved_keys and geo.net.get(k) != n and _seg_touch(s, t))
            fatal += [(mk, k) for k, q in fixed_pts + moved_pts if geo.net.get(k) != n and _pt_on(q, *s)]
        for box, old in boxes:              # a wire the part now covers (one it covered already stays as drawn)
            hits.update(k for k, s in wires.items() if k not in moved_keys and _through_box(*s, box)
                        and not (k in geo.wires and _through_box(*geo.wires[k], old)))
        if fatal:
            a, b = fatal[0]
            raise PlanError(f"the moved parts land on other nets: {_elem_name(a)} ({geo.net.get(a, '?')}) would touch "
                            f"{_elem_name(b)} ({geo.net.get(b, '?')})")
        if not hits:
            return out
        for k in sorted(hits):
            if k in wires:
                for c in _wire_chain(k, wires, pins, labels, moved_keys):
                    wires.pop(c, None)
                    out.add(c)
    raise PlanError("the moved parts keep landing on other nets' wires")


def _prune_dangling(geo, moves, pins, labels, wires, taken: set) -> set:
    """Wires left with a free end (touching no wire, pin or label) at a point the edit vacated (an end of a removed
    or moved wire, an old pin position of a moved part) are removed, repeatedly: a stub that led to a junction or a
    pin that is no longer there. Returns the removed keys (they are taken out of `wires`)."""
    freed = {_L(p) for k in taken for p in geo.wires[k]}
    freed |= {_L(p) for k, p in geo.pins.items() if k[1] in moves}
    out: set = set()
    pts = list(pins.values()) + list(labels.values())
    changed = True
    while changed:
        changed = False
        for k, (a, b) in sorted(wires.items()):
            if k[0] != "w" or k in taken:
                continue
            for e in (a, b):
                if _L(e) not in freed:
                    continue
                if any(_same(e, q) for q in pts):
                    continue
                if any(j != k and _pt_on(e, *s) for j, s in wires.items()):
                    continue
                wires.pop(k)
                out.add(k)
                freed |= {_L(a), _L(b)}
                changed = True
                break
            if changed:
                break
    return out


def _touches_piece(p, keys, pins, labels, wires) -> bool:
    P = (p[0] * GRID, p[1] * GRID)
    for k in keys:
        if k in pins and _same(pins[k], P):
            return True
        if k in labels and _same(labels[k], P):
            return True
        if k in wires:
            a, b = wires[k]
            if _same(a, P) or _same(b, P) or _interior(P, a, b):
                return True
    return False


def _lattice_of_wire(a, b):
    """Lattice points of an axis-aligned wire, ends first: (end points, interior points, edges)."""
    A, B = _L(a), _L(b)
    pts = []
    if A[0] == B[0]:
        lo, hi = sorted((A[1], B[1]))
        pts = [(A[0], j) for j in range(lo, hi + 1)]
        edges = [((A[0], j), "v") for j in range(lo, hi)]
    else:
        lo, hi = sorted((A[0], B[0]))
        pts = [(i, A[1]) for i in range(lo, hi + 1)]
        edges = [((i, A[1]), "h") for i in range(lo, hi)]
    ends = {A, B}
    return ends, [p for p in pts if p not in ends], edges


def _route_piece(src: set, tgt: set, piece: set, pins: dict, labels: dict, wires: dict, boxes: list,
                 soft: list = ()):
    """Lattice A* from the elements `src` to the elements `tgt` of one wire piece; everything outside `piece` is
    another net's (or another piece's) geometry. `boxes` are never entered (inset 0.15 grid), `soft` boxes cost
    TEXT_COST per step. Returns the lattice path [(i, j), ...] or None."""
    import heapq

    blocked, hpass, vpass, bedges = set(), set(), set(), set()
    S, T = set(), set()
    for k, p in pins.items():
        (S if k in src else T if k in tgt else blocked).add(_L(p))
    for k, p in labels.items():
        if k in src:
            S.add(_L(p))
        elif k in tgt:
            T.add(_L(p))
        elif k not in piece:
            blocked.add(_L(p))
    for k, (a, b) in wires.items():
        ends, inner, edges = _lattice_of_wire(a, b)
        if k in piece:
            bedges.update(edges)                     # never run along a wire of the own piece
            (S if k in src else T).update(ends | set(inner))
            continue
        blocked.update(ends)
        bedges.update(edges)
        (vpass if _L(a)[0] == _L(b)[0] else hpass).update(inner)
    bad = blocked | hpass | vpass
    S -= bad
    T -= bad
    both = S & T
    S -= both
    T -= both
    if not S or not T:
        return None
    pts = [p for s in (S, T, blocked, hpass, vpass) for p in s]
    for x0, y0, x1, y1 in boxes:
        pts += [_L((x0, y0)), _L((x1, y1))]
    I0 = min(p[0] for p in pts) - ROUTE_MARGIN
    I1 = max(p[0] for p in pts) + ROUTE_MARGIN
    J0 = min(p[1] for p in pts) - ROUTE_MARGIN
    J1 = max(p[1] for p in pts) + ROUTE_MARGIN

    inside_pt, inside_e, hug_e = set(), set(), set()
    e = BOX_INSET
    for x0, y0, x1, y1 in boxes:
        for i in range(int(x0 // GRID) - 1, int(x1 // GRID) + 2):
            for j in range(int(y0 // GRID) - 1, int(y1 // GRID) + 2):
                X, Y = i * GRID, j * GRID
                if x0 + e < X < x1 - e and y0 + e < Y < y1 - e:
                    inside_pt.add((i, j))
                for (mx, my, key) in ((X + GRID / 2, Y, ((i, j), "h")), (X, Y + GRID / 2, ((i, j), "v"))):
                    if x0 + e < mx < x1 - e and y0 + e < my < y1 - e:
                        inside_e.add(key)
                    elif x0 - 0.5 <= mx <= x1 + 0.5 and y0 - 0.5 <= my <= y1 + 0.5:
                        hug_e.add(key)
    soft_pt = set()
    for x0, y0, x1, y1 in soft:
        for i in range(int(x0 // GRID), int(x1 // GRID) + 2):
            for j in range(int(y0 // GRID), int(y1 // GRID) + 2):
                if x0 <= i * GRID <= x1 and y0 <= j * GRID <= y1:
                    soft_pt.add((i, j))
    S -= inside_pt
    T -= inside_pt
    if not S or not T:
        return None
    ti0, ti1 = min(p[0] for p in T), max(p[0] for p in T)
    tj0, tj1 = min(p[1] for p in T), max(p[1] for p in T)

    def h(p):
        return max(ti0 - p[0], 0, p[0] - ti1) + max(tj0 - p[1], 0, p[1] - tj1)

    D = ((1, 0), (0, 1), (-1, 0), (0, -1))
    heap, best, parent, n = [], {}, {}, 0
    for s in sorted(S):
        st = (s, -1)
        best[st] = 0
        heapq.heappush(heap, (h(s), 0, n, s, -1))
        n += 1
    expanded = 0
    while heap:
        _f, g, _, p, d = heapq.heappop(heap)
        if best.get((p, d), 1 << 60) < g:
            continue
        if p in T and d >= 0:
            path, st = [p], (p, d)
            while st in parent:
                st = parent[st]
                path.append(st[0])
            return path[::-1]
        expanded += 1
        if expanded > MAX_EXPAND:
            return None
        passing = p in hpass or p in vpass
        for nd, (di, dj) in enumerate(D):
            if d >= 0 and nd == (d + 2) % 4:
                continue
            if passing and nd != d:
                continue
            q = (p[0] + di, p[1] + dj)
            if not (I0 <= q[0] <= I1 and J0 <= q[1] <= J1):
                continue
            ek = (min(p, q), "h" if dj == 0 else "v")
            if ek in bedges or ek in inside_e or q in blocked or q in S or q in inside_pt:
                continue
            horiz = dj == 0
            if (q in hpass and horiz) or (q in vpass and not horiz) or (q in hpass and q in vpass):
                continue
            c = 1 + (BEND_COST if d >= 0 and nd != d else 0) + (CROSS_COST if q in hpass or q in vpass else 0) + \
                (HUG_COST if ek in hug_e else 0) + (TEXT_COST if q in soft_pt else 0)
            g2 = g + c
            st = (q, nd)
            if g2 < best.get(st, 1 << 60):
                best[st] = g2
                parent[st] = (p, d)
                heapq.heappush(heap, (g2 + h(q), g2, n, q, nd))
                n += 1
    return None


def _path_segments(path: list) -> list:
    """Lattice path -> wire segments in schematic units (one segment per straight run)."""
    corners = [path[0]]
    for k in range(1, len(path) - 1):
        a, b, c = path[k - 1], path[k], path[k + 1]
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            corners.append(b)
    corners.append(path[-1])
    return [((p[0] * GRID, p[1] * GRID), (q[0] * GRID, q[1] * GRID)) for p, q in zip(corners, corners[1:])
            if p != q]


def edit_moves(op_name: str, a: dict, geo: EditGeometry, nm: "Names") -> dict:
    """{device: Xform} of a device-moving edit op (move, flip, swap, align) on the saved drawing, with the same
    anchors as the Tcl procs (channel axis x, pin-box centre y; displacements snapped to the grid)."""
    def dev(name):
        d = nm.dev(name)
        if d not in geo.devices:
            raise ValueError(f"device {d} is not in the saved drawing")
        return d

    if op_name == "move":
        return {dev(a["dev"]): Xform(_int10(a["dx"], "dx"), _int10(a["dy"], "dy"))}
    if op_name == "flip":
        d = dev(a["dev"])
        return {d: Xform(mirror=True, ax=geo.anchor(d)[0])}
    if op_name == "swap":
        x, y = dev(a["a"]), dev(a["b"])
        (ax, ay), (bx, by) = geo.anchor(x), geo.anchor(y)
        dx, dy = _snap(bx - ax), _snap(by - ay)
        return {x: Xform(dx, dy), y: Xform(-dx, -dy)}
    if op_name == "align":
        names = [dev(d) for d in a["devs"]]
        ax = "col" if str(a["axis"]).strip().lower() in ("col", "column", "v", "vertical", "x") else "row"
        rx, ry = geo.anchor(names[0])
        out = {}
        for d in names[1:]:
            x, y = geo.anchor(d)
            out[d] = Xform(_snap(rx - x), 0) if ax == "col" else Xform(0, _snap(ry - y))
        return out
    raise ValueError(f"{op_name} does not move devices")


def reroute_body(op_name: str, a: dict, nm: "Names", sch_path) -> str:
    """The Tcl body of a device-moving edit op planned by rip-up and re-route (`plan_reroute`)."""
    geo = EditGeometry(sch_path)
    plan = plan_reroute(geo, edit_moves(op_name, a, geo, nm))
    from ..io.xschem import _n

    def seg(s):
        (x1, y1), (x2, y2) = s
        return "{" + " ".join(_n(v) for v in (x1, y1, x2, y2)) + "}"

    lines = [f"n2s_place {tcl_quote(n)} {_n(x)} {_n(y)} {int(r)} {int(f)}" for n, x, y, r, f in plan["places"]]
    lines.append("n2s_replace_wires {" + " ".join(seg(s) for s in plan["dels"]) + "} {" +
                 " ".join(seg(s) for s in plan["adds"]) + "}")
    return "\n".join(lines)


def compile_edit(op_name: str, a: dict, nm: Names, sch_path) -> str:
    """The Tcl body of one edit op on the drawing saved at `sch_path` (validated against it; raises ValueError)."""
    from ..io import xschem as XS

    doc = XS.read_sch(sch_path)
    devs = _dev_insts(doc)

    def dev(name):
        d = nm.dev(name)
        if d not in devs:
            raise ValueError(f"device {d} is not in the saved drawing")
        return d

    if op_name == "move":
        d = dev(a["dev"])
        dx, dy = _int10(a["dx"], "dx"), _int10(a["dy"], "dy")
        if dx == 0 and dy == 0:
            raise ValueError("move by (0, 0) changes nothing")
        return f"n2s_move {tcl_quote(d)} {dx} {dy}"
    if op_name == "flip":
        return f"n2s_flip {tcl_quote(dev(a['dev']))}"
    if op_name == "swap":
        x, y = dev(a["a"]), dev(a["b"])
        if x == y:
            raise ValueError("swap needs two different devices")
        return f"n2s_swap {tcl_quote(x)} {tcl_quote(y)}"
    if op_name == "align":
        ds = a["devs"]
        if not isinstance(ds, (list, tuple)) or len(ds) < 2:
            raise ValueError("align needs a list of at least two devices")
        names = []
        for d in ds:
            d = dev(d)
            if d in names:
                raise ValueError(f"{d} is listed twice")
            names.append(d)
        ax = str(a["axis"]).strip().lower()
        ax = {"row": "row", "h": "row", "horizontal": "row", "y": "row",
              "col": "col", "column": "col", "v": "col", "vertical": "col", "x": "col"}.get(ax)
        if ax is None:
            raise ValueError(f"axis must be row or col, got {a['axis']!r}")
        try:
            geo = EditGeometry(sch_path)
        except PlanError:
            geo = None
        if geo is not None and all(x.null() for x in edit_moves("align", {**a, "axis": ax}, geo, nm).values()):
            raise ValueError(f"{', '.join(names)} are already aligned ({ax}): nothing to change")
        return f"n2s_align {tcl_list(names)} {ax}"
    if op_name == "nudge_wire":
        n = nm.net(a["net"])
        at = a["at"]
        if not isinstance(at, (list, tuple)) or len(at) != 2:
            raise ValueError("at must be [x, y]")
        pt = (float(at[0]), float(at[1]))
        dx, dy = _int10(a["dx"], "dx"), _int10(a["dy"], "dy")
        dr = XS.read_xschem(sch_path)
        segs = [(i, w.pts[0], w.pts[-1]) for i, w in enumerate(dr.wires) if w.net == n and len(w.pts) >= 2]
        if not segs:
            raise ValueError(f"net {n} has no wire in the saved drawing")
        near = [(_seg_dist(pt, s, e), i, s, e) for i, s, e in segs]
        near = [t for t in near if t[0] <= GRID / 2]
        if not near:
            raise ValueError(f"no wire of {n} at {list(at)}; its segments: " +
                             "; ".join(f"{s}-{e}" for _, s, e in segs[:12]))

        def across(s, e):
            vert = abs(s[0] - e[0]) < 1e-6
            return (vert and dx != 0) or (not vert and dy != 0)

        cand = [t for t in near if across(t[2], t[3])] or near
        best = min(t[0] for t in cand)
        cand = [t for t in cand if t[0] - best <= 1e-6]
        if len(cand) > 1:
            raise ValueError(f"{list(at)} is on several segments of {n}: " +
                             "; ".join(f"{s}-{e}" for _, _, s, e in cand) + " (give a point inside one)")
        _, _, s, e = cand[0]
        vert = abs(s[0] - e[0]) < 1e-6
        if (vert and dx == 0) or (not vert and dy == 0):
            raise ValueError(f"segment {s}-{e} is {'vertical' if vert else 'horizontal'}: it moves only by "
                             f"{'dx' if vert else 'dy'}")
        return "n2s_nudge_seg " + " ".join(XS._n(v) for v in (s[0], s[1], e[0], e[1])) + f" {dx} {dy}"
    if op_name == "move_label":
        try:
            n = nm.net(a["net"])
        except ValueError:
            n = str(a["net"])                       # a drawn name the netlist does not have (checked below)
        dx, dy = _int10(a["dx"], "dx"), _int10(a["dy"], "dy")
        if dx == 0 and dy == 0:
            raise ValueError("move by (0, 0) changes nothing")
        labs = [lb for lb in _lab_insts(doc) if lb[1] == n] or \
            [lb for lb in _lab_insts(doc) if lb[1].casefold() == n.casefold()]
        if not labs:
            raise ValueError(f"no label, port or marker of net {n} in the saved drawing")
        if a.get("label"):
            pick = [lb for lb in labs if lb[0] == a["label"]]
            if not pick:
                raise ValueError(f"no label {a['label']!r} on {n}; labels: {[lb[0] for lb in labs]}")
        elif a.get("at") is not None:
            at = a["at"]
            if not isinstance(at, (list, tuple)) or len(at) != 2:
                raise ValueError("at must be [x, y]")
            dmin = min(abs(lb[2] - float(at[0])) + abs(lb[3] - float(at[1])) for lb in labs)
            pick = [lb for lb in labs if abs(lb[2] - float(at[0])) + abs(lb[3] - float(at[1])) - dmin <= 1e-6]
        else:
            pick = labs
        if len(pick) != 1:
            raise ValueError(f"net {n} has {len(pick)} labels: " +
                             "; ".join(f"{lb[0]} ({lb[4]}) at [{XS._n(lb[2])}, {XS._n(lb[3])}]" for lb in pick) +
                             " (give at or label)")
        return f"n2s_move {tcl_quote(pick[0][0])} {dx} {dy}"
    if op_name == "tcl":
        s = a["script"]
        if not isinstance(s, str) or not s.strip():
            raise ValueError("script must be a non-empty string")
        if len(s) > MAX_SCRIPT:
            raise ValueError(f"script longer than {MAX_SCRIPT} characters")
        return f"n2s_run_user {tcl_quote(s)}"
    raise ValueError(f"{op_name} is not an edit op")


MOVE_OPS = ("move", "flip", "swap", "align")
REROUTE_FIRST = ("flip", "swap")          # a mirrored or exchanged part needs new wires more often than stretched ones


def compile_edit_modes(op_name: str, a: dict, nm: Names, sch_path) -> list:
    """Candidate Tcl bodies of one edit op, in the order they are tried: [{"mode", "tcl"} | {"mode", "error"}].

    Device-moving ops (move, flip, swap, align) have two modes: `stretch` (the Tcl procs stretch the attached wires
    in place) and `reroute` (plan_reroute: exclusive labels / markers move with the part, the other attached wire
    chains are ripped up and re-routed on the grid); move and align try stretch first, flip and swap re-route first.
    Every other op has one mode, `script`. Raises ValueError when the op is invalid on this drawing."""
    body = compile_edit(op_name, a, nm, sch_path)
    if op_name not in MOVE_OPS:
        return [{"mode": "script", "tcl": body}]
    modes = [{"mode": "stretch", "tcl": body}]
    try:
        modes.append({"mode": "reroute", "tcl": reroute_body(op_name, a, nm, sch_path)})
    except PlanError as e:
        modes.append({"mode": "reroute", "error": f"re-route not possible: {e}"})
    except Exception as e:  # noqa: BLE001 - a planner defect must not cost the stretch mode
        modes.append({"mode": "reroute", "error": f"re-route planner error: {type(e).__name__}: {str(e)[:200]}"})
    if op_name in REROUTE_FIRST:
        modes.reverse()
    return modes


def _unchanged(a, b) -> bool:
    """Same drawing: the same wires and the same instances (wire `lab=` attributes are xschem's output-only net
    names, rewritten on every save after an edit, so they are ignored)."""
    from ..io.xschem import sch_signature

    def sig(p):
        wires, insts = sch_signature(Path(p).read_text(encoding="utf-8"))
        return Counter({k[:4]: n for k, n in wires.items()}), insts
    return sig(a) == sig(b)


_AUTO_NET = re.compile(r"^#?net\d+$")


def restore_net_hints(path, circuit) -> dict:
    """After an xschem edit, unlabelled nets come back as `#netN`: give each drawn net that touches exactly one
    source net (by its device pins) that source net's name as the wires' `lab=` hint (display only; hints never
    join nets, so a split or merge is still found). Returns {drawn name: source name}."""
    from ..io import xschem as XS

    path = Path(path)
    dr = XS.read_xschem(path)
    by = {d.name: d for d in circuit.devices}
    src: dict = {}
    for name, dd in dr.devices.items():
        cd = by.get(name)
        if cd is None:
            continue
        for role, pin in dd.pins.items():
            sn = cd.pins.get(role)
            if sn is not None and pin.net:
                src.setdefault(pin.net, set()).add(sn)
    labelled = {lab.net for lab in dr.labels if lab.net}
    ren = {dn: next(iter(s)) for dn, s in src.items() if len(s) == 1 and _AUTO_NET.match(dn) and dn not in labelled}
    cnt = Counter(ren.values())
    taken = dr.nets() | labelled
    ren = {k: v for k, v in ren.items() if cnt[v] == 1 and v not in taken}
    if not ren:
        return {}
    lines = path.read_text(encoding="utf-8").split("\n")
    nidx = [i for i, ln in enumerate(lines) if ln.startswith("N ")]
    if len(nidx) != len(dr.wires):
        return {}
    for k, i in enumerate(nidx):
        net = dr.wires[k].net
        if net in ren:
            lines[i] = re.sub(r"\{[^{}]*\}\s*$", "{lab=" + XS._q(ren[net]) + "}", lines[i]) \
                if lines[i].rstrip().endswith("}") else lines[i] + " {lab=" + XS._q(ren[net]) + "}"
    path.write_text("\n".join(lines), encoding="utf-8")
    return ren


def blame_of(diff) -> dict:
    """A verify Diff as JSON-ready blame: kind, message, the terminals / devices to look at, and its fields."""
    d = diff.to_dict()
    return {**d, "message": diff.message(), "blame": diff.blame()}


PT_TOL = 0.5                 # schematic units: two points are one
EDIT_PROBLEMS = ("dangling_wire", "floating_wire")   # structural problems an edit may add that the gate does not see


def wire_defects(dr: Drawing) -> dict:
    """Wire ends that touch nothing and wires that reach no part, on a read-back drawing:
    {"dangling": [(x, y, net)] - a wire end on no other wire (end or interior), pin or label;
     "floating": [(net, (x, y))] - a wire-connected piece of wires (and labels) with no device pin}."""
    from ..io.xschem import connectivity

    segs = [((wi, si), tuple(a), tuple(b)) for wi, w in enumerate(dr.wires) for si, (a, b) in
            enumerate(zip(w.pts, w.pts[1:])) if abs(a[0] - b[0]) > 1e-9 or abs(a[1] - b[1]) > 1e-9]
    pins = [(("p", d.name, r), (p.x, p.y)) for d in dr.devices.values() for r, p in d.pins.items()]
    labs = [(("l", i), (lab.x, lab.y)) for i, lab in enumerate(dr.labels)]
    pts = [xy for _, xy in pins + labs]

    def on(p, a, b):
        return _seg_dist(p, a, b) <= PT_TOL

    dangling = []
    for wi, w in enumerate(dr.wires):
        if len(w.pts) < 2:
            continue
        for e in (tuple(w.pts[0]), tuple(w.pts[-1])):
            if any(abs(e[0] - q[0]) <= PT_TOL and abs(e[1] - q[1]) <= PT_TOL for q in pts):
                continue
            if any(k[0] != wi and on(e, a, b) for k, a, b in segs):
                continue
            dangling.append((e[0], e[1], w.net))
    floating = []
    if segs:
        uf = connectivity(pins + labs, [(("w",) + k, a, b) for k, a, b in segs], [])
        roots_with_pin = {uf.find(k) for k, _ in pins}
        seen = set()
        for k, a, _b in segs:
            r = uf.find(("w",) + k)
            if r not in roots_with_pin and r not in seen:
                seen.add(r)
                floating.append((dr.wires[k[0]].net, a))
    return {"dangling": dangling, "floating": floating}


def route_metrics(path, dr: Drawing) -> dict:
    """How the wires read: crossings of different nets (drawcheck.crossing_points), total wire length, and wire
    segments running through a device's text (name / value; estimated text boxes of the saved instances)."""
    from .. import drawcheck as DC
    from ..io import xschem as XS

    out = {"crossings": len(DC.crossing_points(dr)),
           "wire_len": round(sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for w in dr.wires
                                 for a, b in zip(w.pts, w.pts[1:])), 3)}
    try:
        doc = XS.read_sch(path)
        boxes = [b for inst in doc.insts if inst.sd is not None and inst.sd.type not in XS.LABEL_TYPES
                 for b in inst_text_boxes(inst)]
        out["text_hits"] = sum(1 for w in doc.wires for b in boxes if _through_box((w.x1, w.y1), (w.x2, w.y2), b))
    except Exception:  # noqa: BLE001 - an estimate only; a file our reader cannot box is not an edit problem
        out["text_hits"] = None
    return out


def precheck(circuit, path) -> dict:
    """Connectivity and structural check of an edited file, as the gate does it but on our reader's connectivity
    (no xschem netlisting): name-bound comparison with the circuit and the drawing checker's gate errors; plus the
    wire-end defects the gate does not see (wire_defects) and the route metrics (route_metrics)."""
    from .. import drawcheck as DC
    from .. import verify as V
    from ..io import xschem as XS

    dr = XS.read_xschem(path)
    nr = V.compare_named(circuit, XS.drawing_circuit(dr), labels=dr)
    findings = DC.check(dr)
    gate = [f for f in findings if f.get("gate")]
    return {"named_ok": bool(nr.ok), "diffs": list(nr.diffs), "keys": {str(x) for x in nr.diffs},
            "gate": gate, "gate_counts": Counter(f["code"] for f in gate),
            "counts": Counter(f["code"] for f in findings if not f.get("gate")),
            **wire_defects(dr), "route": route_metrics(path, dr)}


def _new_observations(before: dict, after: dict) -> dict:
    """Non-gate drawing findings (warnings, info) an edit added: {code: increase}."""
    b = before.get("counts") or Counter()
    return {c: n - b.get(c, 0) for c, n in sorted((after.get("counts") or {}).items()) if n > b.get(c, 0)}


def _xy(x, y) -> str:
    return f"({_snap_txt(x)}, {_snap_txt(y)})"


def _snap_txt(v) -> str:
    return str(int(round(v))) if abs(v - round(v)) < 1e-6 else f"{v:g}"


def _new_problems(before: dict, after: dict) -> list:
    blame = [blame_of(d) for d in after["diffs"] if str(d) not in before["keys"]]
    for code, n in after["gate_counts"].items():
        if n > before["gate_counts"].get(code, 0):
            for f in after["gate"]:
                if f["code"] == code:
                    blame.append({"kind": code, "message": f.get("message", ""), "objects": list(f.get("objects") or []),
                                  "box": list(f.get("box") or [])})
    bd, ad = before.get("dangling") or [], after.get("dangling") or []
    if len(ad) > len(bd):
        old = {(round(x), round(y)) for x, y, _n in bd}
        new = [t for t in ad if (round(t[0]), round(t[1])) not in old] or ad
        blame.append({"kind": "dangling_wire", "objects": sorted({n for _x, _y, n in new if n}),
                      "points": [[x, y] for x, y, _n in new],
                      "message": f"the edit leaves {len(ad) - len(bd)} more wire end(s) touching nothing: " +
                                 ", ".join(f"{n or '?'} at {_xy(x, y)}" for x, y, n in new[:6])})
    bf, af = before.get("floating") or [], after.get("floating") or []
    if len(af) > len(bf):
        old = {(round(p[0]), round(p[1])) for _n, p in bf}
        new = [t for t in af if (round(t[1][0]), round(t[1][1])) not in old] or af
        blame.append({"kind": "floating_wire", "objects": sorted({n for n, _p in new if n}),
                      "points": [list(p) for _n, p in new],
                      "message": f"the edit adds {len(af) - len(bf)} wire piece(s) that reach no part: " +
                                 ", ".join(f"{n or '?'} at {_xy(*p)}" for n, p in new[:6])})
    return blame


LEN_ALLOW, LEN_MIN_ALLOW = 0.10, 8 * GRID     # wire-length growth an edit may cause before it counts as a detour
ROUTE_WEIGHT = {"crossings": 3, "text_hits": 2}


def _route_delta(before: dict, after: dict) -> dict:
    """{crossings, text_hits, wire_len: after - before} (keys whose metric is unknown are left out)."""
    b, a = before.get("route") or {}, after.get("route") or {}
    return {k: round(a[k] - b[k], 3) for k in ("crossings", "text_hits", "wire_len")
            if a.get(k) is not None and b.get(k) is not None}


def _route_cost(before: dict, delta: dict) -> float:
    """0 when the edit adds no crossing, no wire through device text and no detour (wire growth beyond
    max(10 %, 8 grid)); else crossings x3 + text x2 + one per 10 grid of excess wire."""
    allow = max(LEN_ALLOW * ((before.get("route") or {}).get("wire_len") or 0.0), LEN_MIN_ALLOW)
    return sum(w * max(0, delta.get(k, 0)) for k, w in ROUTE_WEIGHT.items()) + \
        max(0.0, delta.get("wire_len", 0.0) - allow) / (10 * GRID)


def _route_note(before: dict, after: dict) -> str:
    """What got worse in the routes (empty when nothing did)."""
    b, a = before.get("route") or {}, after.get("route") or {}
    d = _route_delta(before, after)
    parts = []
    if d.get("crossings", 0) > 0:
        parts.append(f"crossings {b['crossings']} -> {a['crossings']}")
    allow = max(LEN_ALLOW * (b.get("wire_len") or 0.0), LEN_MIN_ALLOW)
    if d.get("wire_len", 0) > allow:
        pct = f" (+{100 * d['wire_len'] / b['wire_len']:.0f}%)" if b.get("wire_len") else ""
        parts.append(f"wire length {_snap_txt(b['wire_len'])} -> {_snap_txt(a['wire_len'])}{pct}")
    if d.get("text_hits", 0) > 0:
        parts.append(f"wires through device text {b['text_hits']} -> {a['text_hits']}")
    return ", ".join(parts)


def _summary(blame: list) -> str:
    parts = [b.get("message") or b.get("kind", "") for b in blame[:4]]
    more = f" (+{len(blame) - 4} more)" if len(blame) > 4 else ""
    return "; ".join(parts) + more


def run_edit(cur: Path, nxt: Path, body: str, workdir: Path, timeout: float = EDIT_TIMEOUT) -> tuple:
    """Run one compiled edit in a headless xschem: load `cur`, run `body`, save `nxt`. Returns (ok, error, log)."""
    from ..io import xschem as XS

    script = edit_script(Path(cur).resolve(), Path(nxt).resolve(), body)
    (workdir / f"{Path(nxt).stem}.tcl").write_text(body + "\n", encoding="utf-8")
    try:
        log = XS.run_tcl(script, workdir, timeout=timeout)
    except XS.XschemError as e:
        return False, f"xschem failed: {str(e)[:300]}", ""
    m = re.search(r"N2S_ERROR: (.*)", log)
    if m:
        return False, m.group(1).strip()[:400], log
    if "N2S_DONE ok" not in log or not Path(nxt).exists():
        return False, f"xschem did not save the edited drawing: {log[-300:]}", log
    return True, "", log


OBS_WEIGHT = {"wire_through_device": 3, "same_net_overlap": 3, "label_collision": 3, "short_segment": 2,
              "wire_loop": 2}   # others (jog, near_row / near_col, close_dots, detached_marker): 1


def _obs_cost(new: dict) -> int:
    return sum(OBS_WEIGHT.get(c, 1) * n for c, n in new.items())


CONN_KINDS = frozenset({"split_net", "merged_net", "missing_device", "extra_device", "pin_mismatch", "port_missing",
                        "port_net_mismatch", "extra_port", "rail_mismatch", "net_name_mismatch"})


def _run_candidates(session, op, name, cands, cur, state, wd, step) -> tuple:
    """Run the candidate modes of one edit op on `cur` until one is clean (no new connectivity / gate / wire-end
    problem, no new drawing observation, and no worse routes: no new crossing, no new wire through device text, no
    detour - see _route_cost); otherwise keep the best (fewest problems, then the weighted new observations plus the
    route cost). What got worse is said in the result's reason. Returns (OpResult, edited file or None, its precheck
    or None). A failure is undone: the caller keeps `cur`."""
    tried = []
    for ci, c in enumerate(cands):
        if "tcl" not in c:
            tried.append({"mode": c["mode"], "error": c.get("error", "")})
            continue
        nxt = wd / f"step{step}{'' if ci == 0 else chr(ord('a') + ci)}.sch"
        ok, err, _log = run_edit(cur, nxt, c["tcl"], wd)
        if not ok:
            tried.append({"mode": c["mode"], "tcl": c["tcl"], "error": err})
            continue
        if _unchanged(cur, nxt):
            tried.append({"mode": c["mode"], "tcl": c["tcl"], "unchanged": True})
            continue
        restore_net_hints(nxt, session.circuit)
        after = precheck(session.circuit, nxt)
        delta = _route_delta(state, after)
        t = {"mode": c["mode"], "tcl": c["tcl"], "sch": nxt, "after": after, "blame": _new_problems(state, after),
             "new": _new_observations(state, after), "route": delta, "route_cost": _route_cost(state, delta)}
        tried.append(t)
        if not t["blame"] and not t["new"] and t["route_cost"] <= 0:
            break
    done = [t for t in tried if "sch" in t]
    modes = [{"mode": t["mode"], **({"error": t["error"]} if t.get("error") else {}),
              **({"unchanged": True} if t.get("unchanged") else {}),
              **({"problems": len(t["blame"]), "new_observations": t["new"], "route_delta": t["route"]}
                 if "sch" in t else {})} for t in tried]
    if not done:
        if any(t.get("unchanged") for t in tried) and not any(t.get("error") and "tcl" in t for t in tried):
            return result(op, "refused", "the edit changes nothing in the drawing", modes=modes), None, None
        err = next((t["error"] for t in tried if t.get("error") and "tcl" in t), None) or \
            next((t["error"] for t in tried if t.get("error")), "no mode could run")
        tcl = next((t["tcl"] for t in tried if "tcl" in t), "")
        return result(op, "failed", err, tcl=tcl, modes=modes), None, None
    best = min(done, key=lambda t: (bool(t["blame"]), len(t["blame"]), _obs_cost(t["new"]) + t["route_cost"],
                                    done.index(t)))
    extra = {"tcl": best["tcl"], "mode": best["mode"], "modes": modes}
    if best["blame"]:
        blame = best["blame"]
        conn = any(b.get("kind") in CONN_KINDS for b in blame)
        what = "the edit changes connectivity" if conn else "the edit creates a structural drawing error"
        hint = ""
        if name in MOVE_OPS and conn:
            hint = (" - nets that must cross need re-routing: a plan op (relate / place / mirror_pair / orient) "
                    "re-realises the drawing with the router")
        tried_modes = "/".join(t["mode"] for t in done)
        return result(op, "failed", f"{what} ({tried_modes}): {_summary(blame)} (undone){hint}", blame,
                      sch=str(best["sch"]), **extra), None, None
    notes = []
    if best["new"]:
        notes.append("new drawing observations: " + ", ".join(f"{c} +{n}" for c, n in best["new"].items()))
    rn = _route_note(state, best["after"])
    if rn:
        notes.append("routes got worse: " + rn)
    if notes and len(done) > 1:
        notes.append(f"the best of the {'/'.join(t['mode'] for t in done)} modes")
    return result(op, "applied", "; ".join(notes), **extra), best["sch"], best["after"]


def _gate_blame(session, v) -> list:
    """Structured blame of a staged version that failed the gate: name-bound diffs on xschem's own netlist of the
    saved file, then the drawing checker's gate errors."""
    from .. import verify as V
    from ..io import xschem as XS

    out = []
    if v.checks.get("error"):
        return [{"kind": "stage_error", "message": v.checks["error"]}]
    if not (v.checks.get("named_ok") and v.checks.get("iso")):
        try:
            ports = {m: s.ports for m, s in (session.circuit.subckts or {}).items()}
            drawn = XS.xschem_circuit(v.sch, ports=ports, models=getattr(session, "models", ""))
            nr = V.compare_named(session.circuit, drawn, labels=XS.read_xschem(v.sch))
            out += [blame_of(d) for d in nr.diffs]
        except Exception as e:  # noqa: BLE001
            out.append({"kind": "verify_error", "message": f"{type(e).__name__}: {str(e)[:200]}"})
        if not out:
            out.append({"kind": "iso", "message": f"anonymous isomorphism: {v.checks.get('iso')}"})
    if not v.checks.get("stable", True):
        out.append({"kind": "unstable", "message": "save/reopen/re-netlist was not stable over two passes"})
    try:
        findings = json.loads((Path(v.dir) / "findings.json").read_text())
        out += [{"kind": f["code"], "message": f.get("message", ""), "objects": f.get("objects", []),
                 "box": f.get("box", [])} for f in findings if f.get("gate")]
    except (OSError, ValueError):
        pass
    return out


# ============================================================================================ re-staging probe
_RESTAGE: dict = {}          # probe key -> "" (re-stages) | the error


def _probe(key, fn) -> str:
    if key not in _RESTAGE:
        try:
            fn()
            _RESTAGE[key] = ""
        except Exception as e:  # noqa: BLE001 - any writer failure means: this file cannot be staged again
            _RESTAGE[key] = f"{type(e).__name__}: {str(e)[:300]}"
    return _RESTAGE[key]


def restage_error(session, sch_path) -> str | None:
    """None when the drawing saved at `sch_path` can be staged again (`Session.from_sch` reads it back and the stage
    writes it: write_design for a hierarchical design, write_xschem otherwise); else that writer's error. Run on the
    UNEDITED copy of an edit base: when it fails, no editor version of that base can pass the gate, whatever the
    edits do, so the edits are not blamed (an infrastructure failure).

    Flat design: write_xschem of the read-back drawing, cached per file content. Hierarchical design: the top's
    records (drawing_to_records, per file content) and the full write_design (cell schematics and subcircuit symbols:
    it draws every cell with the engine, so it is cached per session and set of instance symbols, which is what it
    depends on beyond the top's geometry)."""
    import hashlib
    import tempfile

    from ..io import xschem as XS
    from ..io.xschem_hier import drawable_cells, write_design

    p = Path(sch_path)
    out = str(Path(session.out).resolve())
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    try:
        dr = XS.read_xschem(p)
    except Exception as e:  # noqa: BLE001
        return f"{type(e).__name__}: {str(e)[:300]}"
    cells = drawable_cells(session.circuit, session.deck_text)

    def write(fn):
        def run():
            with tempfile.TemporaryDirectory(prefix="restage_", dir=p.parent) as td:
                fn(Path(td))
        return run

    # the session's role blocks, as Session.stage writes it (per thread: merge review finding 1)
    with XS.using_role_blocks(getattr(session, "blocks", None)):
        if not cells:
            return _probe((out, "flat", sha), write(
                lambda td: XS.write_xschem(dr, td / "probe.sch", circuit=session.circuit))) or None
        err = _probe((out, "top", sha), lambda: XS.drawing_to_records(dr, session.circuit))
        if err:
            return err
        syms = tuple(sorted({str(d.symbol or "") for d in dr.devices.values() if d.kind == "subckt"}))
        return _probe((out, "cells", syms), write(
            lambda td: write_design(dr, session.circuit, session.deck_text, td, top_name="probe",
                                    time_limit=session.time_limit))) or None


# ============================================================================================ plan base
def _brief(op) -> str:
    """op as a short call: orient(dev=XM4, gate=R)."""
    if not isinstance(op, dict):
        return str(op)[:100]
    args = []
    for k, x in op.items():
        if k in ("op", "reason", "why"):
            continue
        s = json.dumps(x, separators=(",", ":"), default=str) if isinstance(x, (list, dict)) else str(x)
        args.append(f"{k}={s[:60]}")
    return f"{op.get('op', '?')}({', '.join(args)})"[:160]


def plan_base(session, base: int) -> dict:
    """What plan ops on version `base` start from. A plan op redraws an engine plan, so:

      * base drawn by the engine: its plan;
      * base made by editor ops (source tcl, a chain of edit versions down to an engine version `anc`): anc's plan
        (the plan the edits came from). The editor edits are NOT in the redrawn drawing: they are listed (`dropped`)
        and said in every plan op's result; orientation changes they made (a flip: the gate side; flip_v) are
        carried into the plan as orient decisions (`carried`), each the side the base version draws;
      * base drawn any other way (an imported or drafted drawing, from_drawing): refused - a redraw would discard it.

    Returns {"plan", "anc", "dropped", "carried", "note", "refuse"} ("refuse": the reason, else "")."""
    vs = session.versions
    v = vs[base]
    out = {"plan": {}, "anc": base, "dropped": [], "carried": [], "note": "", "refuse": ""}
    chain, seen, cur = [], set(), v
    while cur.source != "engine":
        seen.add(cur.idx)
        if cur.source != "tcl" or not cur.ops or cur.parent is None or cur.parent in seen:
            hint, p, s2 = None, cur.parent, set(seen)
            while p is not None and p not in s2:
                s2.add(p)
                if vs[p].source == "engine":
                    hint = p
                    break
                p = vs[p].parent
            what = f"source {v.source}" + ("" if v.plan is not None else ", no plan")
            if cur is not v:
                what += f"; v{cur.idx} in its lineage is a {cur.source} drawing"
            out["refuse"] = (f"v{base} was not drawn by the engine ({what}): a plan op redraws an engine plan and "
                             "would discard this drawing; edit it with edit ops" +
                             (f", or apply plan ops to v{hint} (the nearest engine version in its lineage)"
                              if hint is not None else ""))
            return out
        chain.append(cur)
        cur = vs[cur.parent]
    out["plan"] = copy.deepcopy(cur.plan or {})
    out["anc"] = cur.idx
    _pinned_in_drawn_grid(out, cur)
    if not chain:
        return out
    for e in reversed(chain):
        out["dropped"] += [o for o in e.ops if isinstance(o, dict)]
    try:
        d_base, d_anc = session.drawing(base), session.drawing(cur.idx)
    except (OSError, ValueError, KeyError):
        d_base = d_anc = None
    if d_base is not None:
        for dev in sorted(set(d_base.devices) & set(d_anc.devices)):
            a, b = d_base.devices[dev], d_anc.devices[dev]
            if a.kind not in FLIPV_KINDS or dev not in {d.name for d in session.circuit.devices}:
                continue
            c = {}
            if a.kind in GATE_KINDS:
                ga, gb = orientation_descriptor(a).get("gate"), orientation_descriptor(b).get("gate")
                if ga in ("L", "R") and ga != gb:
                    c["gate"] = ga
            fa, fb = _flipped(a), _flipped(b)
            if fa is not None and fb is not None and fa != fb:
                c["flip_v"] = fa
            if c:
                out["carried"].append({"op": "orient", "dev": dev, **c})
    lost = ", ".join(_brief(o) for o in out["dropped"][:8]) + (f" (+{len(out['dropped']) - 8} more)"
                                                                 if len(out["dropped"]) > 8 else "")
    out["note"] = "; ".join(x for x in (
        f"v{base} is an editor version of v{cur.idx}: plan ops redraw v{cur.idx}'s plan with the engine, so these "
        f"editor edits are not in the new drawing: {lost}", out["note"]) if x)
    if out["carried"]:
        out["note"] += "; carried into the plan as orient decisions: " + ", ".join(
            _brief({k: x for k, x in c.items()}) for c in out["carried"])
    return out


def _pinned_in_drawn_grid(out: dict, v) -> None:
    """A pinned plan (n2s.pinplace) whose version recorded its realised slots (metrics["pin"]["slots"]): plan ops start
    from those slots - the grid the drawing shows, after splits of shared cells, filled-in devices and dropped empty
    lines - instead of the source drawing's own indices, and without the drawn centres (xy), which only split shared
    cells and would steer a later split by where a moved device used to be. In place on plan_base's `out`."""
    p = out["plan"]
    slots = ((getattr(v, "metrics", None) or {}).get("pin") or {}).get("slots")
    if not p.get("pin") or not isinstance(slots, dict) or not slots:
        return
    rows = {d: rc[0] for d, rc in slots.items()}
    cols = {d: rc[1] for d, rc in slots.items()}
    changed = rows != (p.get("rows") or {}) or cols != (p.get("cols") or {})
    p["rows"], p["cols"] = rows, cols
    p.pop("xy", None)
    if changed:
        out["note"] = (f"v{v.idx}'s plan is pinned: plan ops use its drawn grid (row 0 at the top, column 0 at the "
                       "left, as realised after splitting shared cells and filling in devices), not the source "
                       "drawing's indices")


# ============================================================================================ entry point
def apply_ops(session, base: int, ops: list, *, tag: str | None = None, seed: int = 0) -> tuple:
    """Apply `ops` to version `base` of `session`. Plan ops first (one re-realised version), then edit ops on the
    saved drawing of that version (or of `base` when there are no plan ops): one staged version for the edits that
    passed. Returns (the last new version, or the base version when nothing new was made; [OpResult] in op order).
    """
    if not 0 <= base < len(session.versions):
        raise IndexError(f"no version {base} (versions 0..{len(session.versions) - 1})")
    ops = list(ops or [])
    t0 = time.time()
    results: list = [None] * len(ops)
    plan_idx, edit_idx = [], []
    for k, op in enumerate(ops):
        try:
            name, _ = normalize(op)
        except ValueError as e:
            results[k] = result(op, "refused", str(e))
            continue
        (plan_idx if OPS[name].kind == "plan" else edit_idx).append(k)
    both = bool(plan_idx) and bool(edit_idx)
    v_base = session.versions[base]
    v = v_base
    created = []

    # ---------------------------------------------------------------- plan ops
    if plan_idx:
        pb = plan_base(session, base)
        if pb["refuse"]:
            for k in plan_idx:
                if results[k] is None:
                    results[k] = result(ops[k], "refused", pb["refuse"])
            plan_idx = []
    if plan_idx:
        start = copy.deepcopy(pb["plan"])
        for c in pb["carried"]:
            start.setdefault("orient", {}).setdefault(c["dev"], {}).update(
                {k: c[k] for k in ("gate", "flip_v") if k in c})
        new_plan, pres = apply_plan_ops(start, [ops[k] for k in plan_idx], session.circuit)
        for k, r in zip(plan_idx, pres):
            results[k] = r
        applied = [ops[k] for k, r in zip(plan_idx, pres) if r["status"] == "applied"]
        if applied:
            vt = (tag or "plan") + ("-plan" if both and tag else "")
            v = session.from_plan(new_plan, vt, parent=base, seed=seed)
            v.ops = applied
            if pb["anc"] != base:
                v.metrics["redraw_of"] = pb["anc"]
                v.metrics["dropped_edits"] = pb["dropped"]
                v.metrics["carried_edits"] = pb["carried"]
                v.note += pb["note"] + "; "
            created.append(v)
            adh = annotate_adherence(session, v) or []
            by_id = {a["id"]: a for a in adh}
            for k, r in zip(plan_idx, pres):
                if r["status"] != "applied":
                    continue
                sup = {s["id"]: plan_idx[s["by"]] if 0 <= s["by"] < len(plan_idx) else k
                       for s in r.pop("superseded", [])}
                entries = []
                for did in r.get("decisions", []):
                    if did in sup:
                        j = sup[did]
                        entries.append({"id": did, "honoured": False, "superseded_by": j,
                                        "detail": f"superseded by op #{j} ({_brief(ops[j])}) of this call: not in the "
                                                  "drawn plan"})
                    elif did in by_id:
                        e = by_id[did]
                        entries.append({"id": e["id"], "honoured": e["honoured"], "detail": e["detail"]})
                    else:
                        entries.append({"id": did, "honoured": False, "detail": "no readback"})
                r["decisions"] = entries
                r["honoured"] = bool(entries) and all(e["honoured"] for e in entries)
                by = sorted({e["superseded_by"] for e in entries if "superseded_by" in e})
                if by:
                    r["superseded_by"] = by
                    r["reason"] = "; ".join(x for x in (r["reason"], "superseded in this call by " + ", ".join(
                        f"op #{j} ({_brief(ops[j])})" for j in by)) if x)
                un = [f"{e['id']} ({e['detail']})" for e in entries if not e["honoured"] and "superseded_by" not in e]
                if un:
                    r["reason"] = "; ".join(x for x in (r["reason"], "the engine did not honour: " + "; ".join(un))
                                            if x)
                if pb["note"]:
                    r["reason"] = "; ".join(x for x in (r["reason"], pb["note"]) if x)
                if not v.deliverable:
                    why = v.checks.get("error") or v.checks.get("diffs") or "gate"
                    r["reason"] = "; ".join(x for x in (r["reason"], f"v{v.idx} is not deliverable ({why})") if x)
                r["reason"] = r["reason"][:900]

    # ---------------------------------------------------------------- edit ops
    if edit_idx:
        eb = v
        nm = Names(session.circuit)
        if not eb.sch or not Path(eb.sch).exists():
            for k in edit_idx:
                results[k] = result(ops[k], "refused", f"v{eb.idx} has no saved drawing to edit")
        else:
            root = Path(session.out) / "edits"
            root.mkdir(parents=True, exist_ok=True)
            n = 0
            while (root / f"v{eb.idx}_{n}").exists():
                n += 1
            wd = root / f"v{eb.idx}_{n}"
            wd.mkdir()
            for sym in Path(eb.dir).glob("*.sym"):
                shutil.copyfile(sym, wd / sym.name)
            cur = wd / "step0.sch"
            shutil.copyfile(eb.sch, cur)
            infra = restage_error(session, cur)
            if infra:
                msg = (f"not the edit's fault: v{eb.idx}'s own saved drawing, unedited, cannot be staged again "
                       f"({infra}), so no editor version of v{eb.idx} can pass the gate; nothing was run (plan ops "
                       "redraw with the engine and are not affected)")
                blame = [{"kind": "restage_error", "message": infra, "edit_blamed": False, "base": eb.idx}]
                for k in edit_idx:
                    try:
                        compile_edit(*normalize(ops[k]), nm, cur)          # an invalid op is still refused
                        results[k] = result(ops[k], "failed", msg, blame, infrastructure=True)
                    except (KeyError, TypeError, ValueError) as e:
                        results[k] = result(ops[k], "refused", str(e) or type(e).__name__)
                edit_idx = []
            state = precheck(session.circuit, cur) if edit_idx else None
            applied = []
            for step, k in enumerate(edit_idx, start=1):
                op = ops[k]
                name, a = normalize(op)
                try:
                    cands = compile_edit_modes(name, a, nm, cur)
                except (KeyError, TypeError, ValueError) as e:
                    results[k] = result(op, "refused", str(e) or type(e).__name__)
                    continue
                r, nxt, after = _run_candidates(session, op, name, cands, cur, state, wd, step)
                results[k] = r
                if r["status"] == "applied":
                    applied.append(op)
                    cur, state = nxt, after
            if applied:
                vt = (tag or "edit") + ("-edit" if both and tag else "")
                v2 = session.from_sch(cur, vt, parent=eb.idx, ops=applied)
                created.append(v2)
                annotate_adherence(session, v2)
                if not v2.deliverable:
                    gb = _gate_blame(session, v2)
                    for k in edit_idx:
                        r = results[k]
                        if r is None or r["status"] != "applied":
                            continue
                        if eb.deliverable:
                            r["status"] = "failed"
                            r["reason"] = f"v{v2.idx} did not pass the gate: {_summary(gb)}"
                            r["blame"] = gb
                        else:
                            r["reason"] = f"applied; v{v2.idx} is not deliverable (nor was its base v{eb.idx})"
                            r["blame"] = gb
                v = v2

    if created:
        v = created[-1]
    _log_call(session, base, v, ops, results, created, time.time() - t0)
    return v, results


def _log_call(session, base, v, ops, results, created, dt):
    try:
        with (Path(session.out) / "ops.jsonl").open("a") as f:
            f.write(json.dumps({"base": base, "versions": [c.idx for c in created], "result_version": v.idx,
                                "results": results, "metrics": {k: v.metrics.get(k) for k in
                                                                ("plan_adherence", "plan_unhonoured")},
                                "deliverable": v.deliverable, "seconds": round(dt, 2)}, default=str) + "\n")
    except OSError:
        pass


__all__ = ["OPS", "OpSpec", "PLAN_OPS", "EDIT_OPS", "MOVE_OPS", "REL_OPS", "SIDES", "EDIT_PROBLEMS", "apply_ops",
           "apply_plan_ops", "adherence", "annotate_adherence", "placement_record", "plan_decisions", "decision_id",
           "decision_value_key",
           "port_side_of", "plan_base", "restage_error", "compile_edit", "compile_edit_modes", "reroute_body",
           "plan_reroute", "edit_moves", "EditGeometry", "Xform", "PlanError", "run_edit", "restore_net_hints",
           "precheck", "wire_defects", "route_metrics", "blame_of", "normalize", "result", "ops_help", "Names"]
