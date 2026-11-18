"""Studio operations (round 7): the named changes an engineer makes to a design, in one registry, two executors.

    plan ops   change the engine plan (the single currency of every decision source) and re-realise it:
               the base version's plan is copied, edited and drawn by the engine (`Session.from_plan`)
    edit ops   change the base version's SAVED drawing in the xschem editor: each op is compiled to a Tcl call of
               the helper procs in `tcl_lib`, run headless by xschem on a copy of the saved .sch, saved, and the result
               staged with `Session.from_sch` (save -> reopen -> re-netlist -> verify, twice)

`apply_ops(session, base, ops) -> (Version, [OpResult])`, OpResult = {op, status: applied|refused|failed, reason,
blame}. Every op is validated against the circuit first (unknown device / net, wrong kind, bad value -> refused with
the reason). Plan ops that the engine does not honour stay applied in the plan but are reported (`honoured: False`,
`v.metrics['plan_unhonoured']`), never silently dropped. Edit ops run one at a time; after each, the edited file is
re-read and compared name-bound with the circuit and checked for new gate-eligible drawing errors: an edit that
breaks connectivity (or creates a structural error) is `failed` with the blame (split / merged nets with their
terminals, or the finding's objects and box) and is undone before the next op; the surviving edits are staged once,
through the full session gate. Nothing that fails a check is ever delivered (only deliverable versions finalize).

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


def _bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)) and v in (0, 1):
        return bool(v)
    if isinstance(v, str) and v.strip().lower() in ("true", "false", "1", "0", "yes", "no"):
        return v.strip().lower() in ("true", "1", "yes")
    raise ValueError(f"flip_v must be true or false, got {v!r}")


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
    for d in out:
        d["id"] = decision_id(d)
    return out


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


def adherence(plan: dict, drawing: Drawing) -> list[dict]:
    """Plan-adherence readback: one entry {decision, id, honoured, detail} per plan decision (see the module doc)."""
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
                add(dec, g is not None and g == str(dec["gate"]).upper()[:1], f"drawn gate side {g}")
            else:
                f = _flipped(dev)
                add(dec, f is not None and f == bool(dec["flip_v"]),
                    f"drawn {'upside down' if f else 'upright' if f is not None else 'orientation unknown'} ({desc})")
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
            add(dec, sides[0] == want, f"port drawn on side {sides[0]}" + (f" (all: {sides})" if len(sides) > 1 else ""))
        else:
            add(dec, False, f"unknown decision type {t!r}")
    return out


def annotate_adherence(session, v):
    """Adherence of a version's plan on its read-back drawing: written to <version>/adherence.json and summarised in
    v.metrics['plan_adherence'] / v.metrics['plan_unhonoured']. Returns the entries (None without plan/drawing)."""
    if not v.plan:
        return None
    try:
        dr = session.drawing(v.idx)
    except (OSError, ValueError, KeyError):
        return None
    adh = adherence(v.plan, dr)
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


def apply_plan_ops(plan: dict, ops: list, circuit) -> tuple:
    """Apply plan ops to a copy of `plan`. Returns (new plan, [OpResult]); every applied result lists the ids of
    the decisions it made (`decisions`). Invalid ops are refused with the reason, never guessed."""
    p = copy.deepcopy(plan or {})
    nm = Names(circuit)
    results = []
    for op in ops:
        try:
            name, a = normalize(op)
            if OPS[name].kind != "plan":
                raise ValueError(f"{name} is an edit op")
            decs, note = [], ""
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
                ln = [x for x in p.get("label_nets") or [] if x != n]
                wn = [x for x in p.get("wire_nets") or [] if x != n]
                (ln if name == "label_net" else wn).append(n)
                p["label_nets"], p["wire_nets"] = ln, wn
                if not wn:
                    p.pop("wire_nets")
                decs.append({"type": "label" if name == "label_net" else "wire", "net": n})
            elif name == "port_side":
                n = nm.net(a["net"])
                s = _side(a["side"])
                if _is_rail(n):
                    raise ValueError(f"{n} is a supply/ground rail: rails are drawn with supply/ground markers")
                if n not in nm.port_nets():
                    raise ValueError(f"{n} is not a port of the cell (ports: {', '.join(sorted(nm.port_nets()))})")
                p.setdefault("port_side", {})[n] = s
                decs.append({"type": "port_side", "net": n, "side": s})
                if n in (p.get("label_nets") or []):
                    note = f"{n} is a label net: the engine draws its port as a name pin (use wire_net first)"
            for d in decs:
                d["id"] = decision_id(d)
            results.append(result(op, "applied", note, decisions=[d["id"] for d in decs]))
        except (KeyError, TypeError, ValueError) as e:
            results.append(result(op, "refused", str(e) or type(e).__name__))
    return p, results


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


def precheck(circuit, path) -> dict:
    """Connectivity and structural check of an edited file, as the gate does it but on our reader's connectivity
    (no xschem netlisting): name-bound comparison with the circuit and the drawing checker's gate errors."""
    from .. import drawcheck as DC
    from .. import verify as V
    from ..io import xschem as XS

    dr = XS.read_xschem(path)
    nr = V.compare_named(circuit, XS.drawing_circuit(dr), labels=dr)
    gate = [f for f in DC.check(dr) if f.get("gate")]
    return {"named_ok": bool(nr.ok), "diffs": list(nr.diffs), "keys": {str(x) for x in nr.diffs},
            "gate": gate, "gate_counts": Counter(f["code"] for f in gate)}


def _new_problems(before: dict, after: dict) -> list:
    blame = [blame_of(d) for d in after["diffs"] if str(d) not in before["keys"]]
    for code, n in after["gate_counts"].items():
        if n > before["gate_counts"].get(code, 0):
            for f in after["gate"]:
                if f["code"] == code:
                    blame.append({"kind": code, "message": f.get("message", ""), "objects": list(f.get("objects") or []),
                                  "box": list(f.get("box") or [])})
    return blame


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
            drawn = XS.xschem_circuit(v.sch, ports=ports)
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
        new_plan, pres = apply_plan_ops(v_base.plan or {}, [ops[k] for k in plan_idx], session.circuit)
        for k, r in zip(plan_idx, pres):
            results[k] = r
        applied = [ops[k] for k, r in zip(plan_idx, pres) if r["status"] == "applied"]
        if applied:
            vt = (tag or "plan") + ("-plan" if both and tag else "")
            v = session.from_plan(new_plan, vt, parent=base, seed=seed)
            v.ops = applied
            created.append(v)
            adh = annotate_adherence(session, v) or []
            by_id = {a["id"]: a for a in adh}
            for k, r in zip(plan_idx, pres):
                if r["status"] != "applied":
                    continue
                entries = [by_id[i] for i in r.get("decisions", []) if i in by_id]
                r["decisions"] = [{"id": e["id"], "honoured": e["honoured"], "detail": e["detail"]} for e in entries]
                r["honoured"] = bool(entries) and all(e["honoured"] for e in entries)
                if not r["honoured"]:
                    un = [f"{e['id']} ({e['detail']})" for e in entries if not e["honoured"]] or ["no readback"]
                    r["reason"] = ("; ".join(x for x in (r["reason"], "the engine did not honour: " + "; ".join(un))
                                             if x))
                if not v.deliverable:
                    r["reason"] = ("; ".join(x for x in (r["reason"], f"v{v.idx} is not deliverable "
                                                         f"({v.checks.get('error') or v.checks.get('diffs') or 'gate'})")
                                             if x))[:600]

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
            state = precheck(session.circuit, cur)
            applied = []
            for step, k in enumerate(edit_idx, start=1):
                op = ops[k]
                name, a = normalize(op)
                try:
                    body = compile_edit(name, a, nm, cur)
                except (KeyError, TypeError, ValueError) as e:
                    results[k] = result(op, "refused", str(e) or type(e).__name__)
                    continue
                nxt = wd / f"step{step}.sch"
                ok, err, _log = run_edit(cur, nxt, body, wd)
                if not ok:
                    results[k] = result(op, "failed", err, tcl=body)
                    continue
                restore_net_hints(nxt, session.circuit)
                after = precheck(session.circuit, nxt)
                blame = _new_problems(state, after)
                if blame:
                    conn = any(b.get("kind") in ("split_net", "merged_net", "missing_device", "extra_device",
                                                 "pin_mismatch", "port_missing", "port_net_mismatch", "extra_port",
                                                 "rail_mismatch", "net_name_mismatch") for b in blame)
                    what = "the edit changes connectivity" if conn else "the edit creates a structural drawing error"
                    hint = ""
                    if name in ("swap", "align", "move") and conn:
                        hint = (" - nets that must cross need re-routing: a plan op (relate / place / mirror_pair) "
                                "re-realises the drawing with the router")
                    results[k] = result(op, "failed", f"{what}: {_summary(blame)} (undone){hint}", blame, tcl=body,
                                        sch=str(nxt))
                    continue
                results[k] = result(op, "applied", "", tcl=body)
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


__all__ = ["OPS", "OpSpec", "PLAN_OPS", "EDIT_OPS", "REL_OPS", "SIDES", "apply_ops", "apply_plan_ops", "adherence",
           "annotate_adherence", "plan_decisions", "decision_id", "port_side_of", "compile_edit", "run_edit",
           "restore_net_hints", "precheck", "blame_of", "normalize", "result", "ops_help", "Names"]
