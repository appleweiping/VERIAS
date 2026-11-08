"""Edit operations (round 6b): the small, named changes a reviewer asks for, in one list, two executors.

    plan ops     change the floor plan; the engine redraws it exactly (placement, routing, certificate)
    drawing ops  change the SAVED drawing in xschem through a generated editor script; connectivity-neutral by
                 construction (a label's anchor and a device's pins never move), and the result goes through the
                 same save / re-open / re-netlist / name-bound + Netgen check as every version

Round 6 offered raw coordinate Tcl (n2s_move / n2s_wire ...): "moving a device does not move its wires", so a model
had to re-wire by hand; it was never used in the main loop and as an ablation it added warnings. The operations here
are what reviewers actually asked for (move or swap a device, shift a block, turn a gate, put a port on an edge,
label or wire a net, open a routing column, flip a label's text, move a device's text off a wire), each validated
against the circuit, each reported back when it cannot be applied.

    apply_plan_ops(plan_dict, ops, c) -> (new_plan_dict, applied, rejected)
    compile_drawing_ops(sch_path, ops, workdir) -> (tcl, applied, rejected)
    split_ops(ops) -> (plan_ops, drawing_ops, unknown)
"""
from __future__ import annotations

import copy
import re
from pathlib import Path

PLAN_OPS = {
    "move": "move a device to a free slot: {op, device, col, row}",
    "swap": "exchange the slots of two devices: {op, a, b}",
    "shift": "move a group of devices together (a block): {op, devices: [..], dcol, drow}; the target slots must be "
             "free or inside the group",
    "gate": "side a transistor's gate/base faces: {op, device, side: left|right}",
    "orient": "two-terminal device or switch-drawn MOS: {op, device, orient: v|h}",
    "up": "the net drawn at the top terminal of a vertical device: {op, device, net}",
    "left": "the net at the LEFT end of a horizontal two-terminal device or horizontal switch: {op, device, net}",
    "switch": "draw a MOS as a switch glyph or back as a transistor: {op, device, on: true|false}",
    "label": "draw a net as name labels (one per local piece; a clock at every pin): {op, net}",
    "wire": "draw a labelled net as a wire again: {op, net}",
    "port": "port glyph side: {op, net, side: left|right|auto}",
    "pair": "declare a matched pair drawn symmetric: {op, a, b}",
    "unpair": "drop a declared pair: {op, a, b}",
    "insert_col": "open an empty column (routing room) before column `at` (devices left of it stay): {op, at, n?}",
    "spacing": "slot pitch the engine tries first: {op, value: compact|normal|wide}",
}
DRAWING_OPS = {
    "label_flip": "put a net label's text on the other side of its anchor (left <-> right): {op, label} where label "
                  "is the label's instance name (as in the checks, e.g. n2s_n4) or a net name (every label of it)",
    "label_below": "put a net label's text below / above its wire (toggles): {op, label}",
    "text_shift": "move a device's text block up or down by dy units (multiple of 10, |dy| <= 40): {op, device, dy}",
}


def ops_help() -> str:
    L = ['## Edit operations (action "ops": {"ops": [ {...}, ... ]})',
         "Plan operations change the floor plan and the engine redraws it exactly; drawing operations change the saved",
         "drawing in the xschem editor and never change a connection. Every result is saved, re-opened, re-netlisted",
         "and checked like any version. Operations that cannot be applied are reported back, the others are applied.",
         "Plan operations:"]
    L += [f"  {k}: {v}" for k, v in PLAN_OPS.items()]
    L += ["Drawing operations (on the current saved drawing; applied after the plan operations of the same action, "
          "to the redrawn drawing):"]
    L += [f"  {k}: {v}" for k, v in DRAWING_OPS.items()]
    return "\n".join(L)


def split_ops(ops):
    p, d, u = [], [], []
    for o in ops or []:
        k = (o or {}).get("op") if isinstance(o, dict) else None
        (p if k in PLAN_OPS else d if k in DRAWING_OPS else u).append(o)
    return p, d, u


# ---------------------------------------------------------------------------------------------- plan operations
def _lc(names):
    return {str(n).lower(): n for n in names}


def apply_plan_ops(plan: dict, ops, c):
    """Apply plan operations to a plan dict (as Plan.to_dict()). Returns (new plan dict, applied, rejected) with
    rejected = [(op, reason)]. Unknown names, occupied slots and ill-typed values are rejected, never guessed."""
    p = copy.deepcopy(plan)
    p.setdefault("devices", {})
    p.setdefault("labels", [])
    p.setdefault("ports", {})
    p.setdefault("pairs", [])
    devs = _lc(p["devices"])
    nets = _lc(c.nets())
    kind = {d.name.lower(): d.kind for d in c.devices}
    applied, rejected = [], []

    def slot_of(d):
        e = p["devices"][d]
        return (int(e["col"]), int(e["row"]))

    def occupied(exclude=()):
        return {slot_of(d): d for d in p["devices"] if d not in exclude}

    def dev(name):
        return devs.get(str(name or "").lower())

    def net(name):
        return nets.get(str(name or "").lower())

    for o in ops or []:
        k = o.get("op")
        try:
            if k == "move":
                d = dev(o.get("device"))
                col, row = int(o["col"]), int(o["row"])
                if d is None:
                    raise ValueError(f"unknown device {o.get('device')!r}")
                if col < 0 or row < 0:
                    raise ValueError("col/row must be >= 0")
                occ = occupied(exclude=(d,))
                if (col, row) in occ:
                    raise ValueError(f"slot ({col},{row}) is taken by {occ[(col, row)]} (use swap)")
                p["devices"][d]["col"], p["devices"][d]["row"] = col, row
            elif k == "swap":
                a, b = dev(o.get("a")), dev(o.get("b"))
                if a is None or b is None or a == b:
                    raise ValueError("swap needs two different known devices")
                sa, sb = slot_of(a), slot_of(b)
                p["devices"][a]["col"], p["devices"][a]["row"] = sb
                p["devices"][b]["col"], p["devices"][b]["row"] = sa
            elif k == "shift":
                group = [dev(x) for x in (o.get("devices") or [])]
                if not group or any(g is None for g in group):
                    raise ValueError("shift needs a list of known devices")
                dc, dr = int(o.get("dcol", 0)), int(o.get("drow", 0))
                new = {g: (slot_of(g)[0] + dc, slot_of(g)[1] + dr) for g in group}
                if any(x < 0 or y < 0 for x, y in new.values()):
                    raise ValueError("the shift moves a device to a negative column/row (insert_col first, or shift the other devices)")
                occ = occupied(exclude=set(group))
                clash = [f"{g}->{new[g]} ({occ[new[g]]})" for g in group if new[g] in occ]
                if clash:
                    raise ValueError("target slots taken: " + ", ".join(clash[:4]))
                for g in group:
                    p["devices"][g]["col"], p["devices"][g]["row"] = new[g]
            elif k == "gate":
                d = dev(o.get("device"))
                side = str(o.get("side", "")).lower()
                if d is None or kind.get(d.lower()) not in ("nmos", "pmos", "npn", "pnp") or side not in ("left", "right"):
                    raise ValueError("gate needs a transistor and side left|right")
                p["devices"][d]["gate"] = side
            elif k == "orient":
                d = dev(o.get("device"))
                ori = str(o.get("orient", "")).lower()[:1]
                if d is None or ori not in ("v", "h"):
                    raise ValueError("orient needs a device and v|h")
                if kind.get(d.lower()) in ("nmos", "pmos") and p["devices"][d].get("symbol") != "switch":
                    raise ValueError(f"{d} is drawn as a transistor; only switch-drawn MOS can be oriented")
                p["devices"][d]["orient"] = ori
            elif k in ("up", "left"):
                d, n = dev(o.get("device")), net(o.get("net"))
                if d is None or n is None:
                    raise ValueError(f"{k} needs a known device and net")
                horiz = p["devices"][d].get("orient") == "h"
                if k == "up" and horiz:
                    raise ValueError(f"{d} is horizontal: use left (the net at its left end)")
                if k == "left" and not horiz:
                    raise ValueError(f"{d} is vertical: use up (the net at its top)")
                cd = next(x for x in c.devices if x.name.lower() == d.lower())
                if n not in cd.pins.values():
                    raise ValueError(f"{n} is not a terminal net of {d}")
                p["devices"][d][k] = n
            elif k == "switch":
                d = dev(o.get("device"))
                if d is None or kind.get(d.lower()) not in ("nmos", "pmos"):
                    raise ValueError("switch needs a MOS device")
                if o.get("on", True):
                    p["devices"][d]["symbol"] = "switch"
                else:
                    p["devices"][d].pop("symbol", None)
                    p["devices"][d].pop("orient", None)
            elif k in ("label", "wire"):
                n = net(o.get("net"))
                if n is None:
                    raise ValueError(f"unknown net {o.get('net')!r}")
                if k == "label" and n not in p["labels"]:
                    p["labels"].append(n)
                if k == "wire":
                    p["labels"] = [x for x in p["labels"] if x != n]
            elif k == "port":
                n = net(o.get("net"))
                side = str(o.get("side", "")).lower()
                if n is None or side not in ("left", "right", "auto"):
                    raise ValueError("port needs a known net and side left|right|auto")
                p["ports"][n] = side
            elif k in ("pair", "unpair"):
                a, b = dev(o.get("a")), dev(o.get("b"))
                if a is None or b is None or a == b:
                    raise ValueError(f"{k} needs two different known devices")
                key = sorted((a, b))
                p["pairs"] = [x for x in p["pairs"] if sorted(x) != key]
                if k == "pair":
                    p["pairs"].append([a, b])
            elif k == "insert_col":
                # (no insert_row: empty rows are removed when a plan is drawn - use spacing for vertical room)
                at, n = int(o.get("at", 0)), max(1, int(o.get("n", 1)))
                cols = [int(e["col"]) for e in p["devices"].values()]
                if not any(cc < at for cc in cols) or not any(cc >= at for cc in cols):
                    raise ValueError(f"column {at} has no devices on both sides: inserting there opens no room")
                for d in p["devices"]:
                    if int(p["devices"][d]["col"]) >= at:
                        p["devices"][d]["col"] = int(p["devices"][d]["col"]) + n
            elif k == "spacing":
                val = str(o.get("value", "")).lower()
                if val not in ("compact", "normal", "wide"):
                    raise ValueError("spacing value compact|normal|wide")
                p["spacing"] = val
            else:
                raise ValueError(f"unknown plan operation {k!r}")
            applied.append(o)
        except (KeyError, TypeError, ValueError, StopIteration) as e:
            rejected.append((o, str(e) or type(e).__name__))
    return p, applied, rejected


# ---------------------------------------------------------------------------------------------- drawing operations
_VARIANT = re.compile(r"^(?P<base>.+?__t\d+)(?:_d(?P<dy>m?\d+))?\.sym$")


def _dy_of(name):
    m = _VARIANT.match(name)
    if not m:
        return None, None
    dy = m.group("dy")
    return m.group("base"), (0 if dy is None else (-int(dy[1:]) if dy.startswith("m") else int(dy)))


def _shifted_symbol(text: str, dy: float) -> str:
    """The same symbol with every text record moved by dy (pins and graphics unchanged)."""
    out = []
    for ln in text.split("\n"):
        m = re.match(r"^T \{(.*)\} (\S+) (\S+) (.*)$", ln)
        if m:
            y = float(m.group(3)) + dy
            ln = f"T {{{m.group(1)}}} {m.group(2)} {y:g} {m.group(4)}"
        out.append(ln)
    return "\n".join(out)


def compile_drawing_ops(sch_path, ops, workdir):
    """Editor script (Tcl, n2s helper procs) for drawing operations on the saved drawing `sch_path`; symbol files the
    script needs are written into `workdir`. Returns (tcl, applied, rejected)."""
    from ..xs.house import label_symbol_text
    from ..xs.read import read_sch
    doc = read_sch(sch_path)
    wd = Path(workdir)
    insts = {i.name: i for i in doc.insts}
    labels = [i for i in doc.insts if Path(i.sym).stem.startswith("n2s_lab")]
    devices = {i.name.lower(): i for i in doc.insts if i.type in ("nmos", "pmos", "npn", "pnp", "resistor", "capacitor",
                                                                  "inductor", "diode", "vsource", "isource",
                                                                  "primitive", "subcircuit", "vcvs", "vccs", "cccs",
                                                                  "ccvs")}
    lines, applied, rejected = [], [], []
    for name in ("n2s_lab.sym", "n2s_lab_below.sym"):
        if not (wd / name).exists():
            (wd / name).write_text(label_symbol_text(name), encoding="utf-8")

    def targets(spec):
        spec = str(spec or "")
        if spec in insts and insts[spec] in labels:
            return [insts[spec]]
        return [i for i in labels if str(i.props.get("lab", "")).lower() == spec.lower()]

    for o in ops or []:
        k = o.get("op")
        try:
            if k == "label_flip":
                ts = targets(o.get("label"))
                if not ts:
                    raise ValueError(f"no net label {o.get('label')!r}")
                for i in ts:
                    lines.append(f"n2s_flip_at {{{i.name}}}")
            elif k == "label_below":
                ts = targets(o.get("label"))
                if not ts:
                    raise ValueError(f"no net label {o.get('label')!r}")
                for i in ts:
                    new = "n2s_lab.sym" if Path(i.sym).name == "n2s_lab_below.sym" else "n2s_lab_below.sym"
                    lines.append(f"n2s_setsym {{{i.name}}} {{{new}}}")
            elif k == "text_shift":
                i = devices.get(str(o.get("device", "")).lower())
                dy = int(o.get("dy", 0))
                if i is None:
                    raise ValueError(f"unknown device {o.get('device')!r}")
                if dy % 10 or abs(dy) > 40 or dy == 0:
                    raise ValueError("dy must be a non-zero multiple of 10 with |dy| <= 40")
                base, cur = _dy_of(Path(i.sym).name)
                if base is None:
                    raise ValueError(f"{i.name}: its symbol {i.sym} has no movable text")
                ndy = cur + dy
                new = f"{base}" + (f"_d{ndy}".replace("-", "m") if ndy else "") + ".sym"
                src = wd / Path(i.sym).name
                if not src.exists():
                    raise ValueError(f"symbol file {src.name} not found")
                if not (wd / new).exists():
                    (wd / new).write_text(_shifted_symbol(src.read_text(encoding="utf-8"), dy), encoding="utf-8")
                lines.append(f"n2s_setsym {{{i.name}}} {{{new}}}")
            else:
                raise ValueError(f"unknown drawing operation {k!r}")
            applied.append(o)
        except (KeyError, TypeError, ValueError) as e:
            rejected.append((o, str(e) or type(e).__name__))
    return "\n".join(lines), applied, rejected


__all__ = ["PLAN_OPS", "DRAWING_OPS", "ops_help", "split_ops", "apply_plan_ops", "compile_drawing_ops"]
