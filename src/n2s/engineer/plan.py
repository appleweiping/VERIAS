"""Floor plan: the drawing decisions of an analog engineer, at device level (round 6).

A plan fixes WHERE every device goes and HOW it faces; the engine only routes, names and verifies. This replaces
the round-4 intent (groups mapped by majority vote onto recognizer stages, compiled into proposals that a search
could ignore): every plan field reaches the drawing, and `fidelity()` reports anything the engine could not honour.

    {
      "devices": {"m9": {"col": 0, "row": 0, "gate": "right"},          # slot grid: col left->right, row top->bottom
                  "r1": {"col": 4, "row": 2, "orient": "h", "up": "vout"}},
      "labels":  ["clk", "vbiasn"],              # nets drawn by name labels instead of wires (never rails)
      "ports":   {"vinp": "left", "voutp": "right", "vbiasn": "auto"},  # left/right = pin glyph at that outer
                                                 # edge of the drawing, at the pin's height; auto = the outer edge
                                                 # if a straight run reaches it, else an edge pin + a name on the net
      "port_dirs": {"vinp": "in", "voutp": "out"},     # pin glyph (in / out / inout); display only
      "groups":  [{"name": "input pair", "devices": ["m3", "m4"]}],     # functional groups (checked: contiguity)
      "pairs":   [["m3", "m4"]],                 # mirrored pairs (checked: same row, mirrored, common axis)
      "notes":   "free text"
    }
gate (MOS / BJT): the side the gate (base) faces, 'left' | 'right'. orient (R/C/L/D): 'v' | 'h'.
up (two-terminals, sources, MOS): the net drawn at the top terminal.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field

SIDES = {"left": "L", "right": "R", "l": "L", "r": "R", "auto": "auto"}
DIRS = ("in", "out", "inout")
GATED = ("nmos", "pmos", "npn", "pnp")
TWO_TERM = ("res", "cap", "ind", "diode")


@dataclass
class Plan:
    devices: dict = field(default_factory=dict)
    labels: list = field(default_factory=list)
    ports: dict = field(default_factory=dict)
    port_dirs: dict = field(default_factory=dict)
    groups: list = field(default_factory=list)
    pairs: list = field(default_factory=list)
    notes: str = ""
    spacing: str = "normal"          # compact | normal | wide (slot pitch the engine tries first)
    repairs: list = field(default_factory=list)
    source: str = ""

    def to_dict(self) -> dict:
        return {"devices": self.devices, "labels": self.labels, "ports": self.ports, "port_dirs": self.port_dirs,
                "groups": self.groups, "pairs": self.pairs, "spacing": self.spacing, "notes": self.notes}

    def to_json(self, indent=1) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def copy(self) -> "Plan":
        return copy.deepcopy(self)


def _lc(names):
    return {str(n).lower(): n for n in names}


def validate(raw: dict, c, rails=(), source: str = "model") -> Plan:
    """Plan from an untrusted record. Names match case-insensitively; anything unknown, ill-typed or conflicting is
    dropped or repaired and logged in `repairs` (never guessed silently). Devices the plan omits are placed by
    `complete()` and logged too."""
    raw = raw or {}
    devs = _lc(d.name for d in c.devices if d.pins)
    kind = {d.name: d.kind for d in c.devices}
    nets = _lc(c.nets())
    ports = _lc(getattr(p, "name", p) for p in (getattr(getattr(c, "interface", None), "ports", None) or [])) \
        or _lc(c.ports or [])
    rails = {r.lower() for r in rails}
    pl = Plan(source=source, notes=str(raw.get("notes", ""))[:4000])
    sp = str(raw.get("spacing", "normal")).lower()
    pl.spacing = sp if sp in ("compact", "normal", "wide") else "normal"
    rep = pl.repairs
    taken = {}
    for k, v in (raw.get("devices") or {}).items():
        d = devs.get(str(k).lower())
        if d is None:
            rep.append(f"unknown device {k!r} dropped")
            continue
        if not isinstance(v, dict):
            rep.append(f"{d}: entry is not an object")
            continue
        try:
            col, row = int(v.get("col")), int(v.get("row"))
        except (TypeError, ValueError):
            rep.append(f"{d}: col/row missing or not integers")
            continue
        if col < 0 or row < 0 or col > 200 or row > 200:
            rep.append(f"{d}: slot ({col},{row}) out of range")
            continue
        e = {"col": col, "row": row}
        g = str(v.get("gate", "")).lower()
        if g:
            if kind[d] in GATED and g in ("left", "right"):
                e["gate"] = g
            else:
                rep.append(f"{d}: gate {g!r} ignored")
        o = str(v.get("orient", "")).lower()
        sy = str(v.get("symbol", "")).lower()
        if sy:
            if kind[d] in ("nmos", "pmos") and sy == "switch":
                e["symbol"] = "switch"
            else:
                rep.append(f"{d}: symbol {sy!r} ignored")
        if o:
            # round 6b: a MOS drawn as a switch may lie horizontally in a signal path (orient 'h')
            if (kind[d] in TWO_TERM or e.get("symbol") == "switch") and o in ("v", "h", "vertical", "horizontal"):
                e["orient"] = o[0]
            else:
                rep.append(f"{d}: orient {o!r} ignored (two-terminal devices and switch-drawn MOS only)")
        u = v.get("up")
        if u:
            dev = next(x for x in c.devices if x.name == d)
            pins = {str(n).lower(): n for n in dev.pins.values()}
            # round 6b: 'up' only where the engine can honour it (strict fidelity audit: 'up' on BJTs, cells /
            # black boxes, horizontal two-terminals, or a MOS net that is not its drain/source was silently ignored)
            chan = {str(dev.pins.get(r)).lower() for r in ("d", "s")} if kind[d] in ("nmos", "pmos") else None
            if kind[d] in ("npn", "pnp", "subckt", "blackbox"):
                rep.append(f"{d}: up ignored ({kind[d]} symbols are drawn in one fixed orientation)")
            elif kind[d] in TWO_TERM and e.get("orient") == "h":
                rep.append(f"{d}: up ignored for a horizontal {kind[d]}")
            elif str(u).lower() not in pins:
                rep.append(f"{d}: up net {u!r} is not one of its nets")
            elif chan is not None and str(u).lower() not in chan:
                rep.append(f"{d}: up {u!r} ignored (only its drain or source net can be drawn at the top)")
            else:
                e["up"] = pins[str(u).lower()]
        lf = v.get("left")
        if lf:
            # round 6b: which net a HORIZONTAL two-terminal / switch has on its left end (the engine otherwise turns
            # it toward its connections); dev M1: the model asked for this through 'up' on horizontal capacitors
            dev = next(x for x in c.devices if x.name == d)
            ends = [dev.pins.get(r) for r in (("d", "s") if kind[d] in ("nmos", "pmos") else tuple(dev.pins)[:2])]
            ends = {str(n).lower(): n for n in ends if n is not None}
            if e.get("orient") != "h":
                rep.append(f"{d}: left ignored (only for devices drawn horizontally, orient 'h')")
            elif str(lf).lower() not in ends:
                rep.append(f"{d}: left net {lf!r} is not one of its two ends")
            else:
                e["left"] = ends[str(lf).lower()]
        if (col, row) in taken:
            rep.append(f"{d}: slot ({col},{row}) already holds {taken[(col, row)]}; moved later")
            e["_conflict"] = True
        taken.setdefault((col, row), d)
        pl.devices[d] = e
    for n in raw.get("labels") or []:
        k = str(n).lower()
        if k not in nets:
            rep.append(f"label net {n!r} unknown")
        elif k in rails:
            rep.append(f"rail {n!r} is never a label net")
        else:
            pl.labels.append(nets[k])
    for n, s in (raw.get("ports") or {}).items():
        k = str(n).lower()
        if k not in ports:
            rep.append(f"port side for non-port {n!r} ignored")
        elif str(s).lower() not in SIDES:
            rep.append(f"port {n}: side {s!r} must be left/right/auto")
        else:
            pl.ports[ports[k]] = str(s).lower()
    for n, s in (raw.get("port_dirs") or {}).items():
        k = str(n).lower()
        if k in ports and str(s).lower() in DIRS:
            pl.port_dirs[ports[k]] = str(s).lower()
        else:
            rep.append(f"port_dir {n}={s} ignored")
    seen = set()
    for g in raw.get("groups") or []:
        if not isinstance(g, dict):
            continue
        mem = []
        for x in g.get("devices") or []:
            d = devs.get(str(x).lower())
            if d and d not in seen:
                seen.add(d)
                mem.append(d)
        if mem:
            pl.groups.append({"name": str(g.get("name", ""))[:60], "devices": mem})
    used = set()
    for p in raw.get("pairs") or []:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            continue
        a, b = devs.get(str(p[0]).lower()), devs.get(str(p[1]).lower())
        if a and b and a != b and kind[a] == kind[b] and not ({a, b} & used):
            used |= {a, b}
            pl.pairs.append([a, b])
        else:
            rep.append(f"pair {p!r} ignored")
    complete(pl, c)
    return pl


def complete(pl: Plan, c):
    """Resolve slot conflicts and place devices the plan omits (next free slot right of the occupied area, in the row
    of their most connected placed neighbour). Every change is logged in pl.repairs."""
    occ = {}
    order = sorted(pl.devices, key=lambda d: (pl.devices[d].get("_conflict", False), d))
    fixed = {}
    for d in order:
        e = pl.devices[d]
        e.pop("_conflict", None)
        s = (e["col"], e["row"])
        while s in occ:
            s = (s[0] + 1, s[1])
        if s != (e["col"], e["row"]):
            pl.repairs.append(f"{d}: moved from ({e['col']},{e['row']}) to free slot {s}")
            e["col"], e["row"] = s
        occ[s] = d
        fixed[d] = e
    pl.devices = fixed
    nets_of = {d.name: set(d.pins.values()) for d in c.devices}
    maxc = max([e["col"] for e in pl.devices.values()] or [-1])
    for d in c.devices:
        if not d.pins or d.name in pl.devices:
            continue
        best = None
        for o, e in pl.devices.items():
            k = len(nets_of[d.name] & nets_of.get(o, set()))
            if k and (best is None or k > best[0]):
                best = (k, e["row"])
        row = best[1] if best else 0
        col = maxc + 1
        while (col, row) in occ:
            col += 1
        occ[(col, row)] = d.name
        pl.devices[d.name] = {"col": col, "row": row}
        pl.repairs.append(f"{d.name}: not in the plan; placed at ({col},{row})")
    return pl


def compile_placement(pl: Plan, ctx):
    """Plan -> engine Placement (n2s.place.Placement): slots as given (empty rows removed, column gaps kept), gate
    sides as flipH, orientation / top net into a per-plan copy of the device infos. Devices without a gate side get
    the engine's orientation heuristic afterwards (see Engine.draw_plan)."""
    import n2s.place as P
    rows_used = sorted({e["row"] for e in pl.devices.values()})
    rr = {r: i for i, r in enumerate(rows_used)}
    c0 = min([e["col"] for e in pl.devices.values()] or [0])
    infos = {k: copy.copy(v) for k, v in ctx.infos.items()}
    row, col, flipH = {}, {}, {}
    for d, e in pl.devices.items():
        if d not in infos:
            continue
        row[d], col[d] = rr[e["row"]], e["col"] - c0
        if "gate" in e:
            flipH[d] = e["gate"] == "right"
        elif getattr(ctx.by.get(d), "kind", "") == "subckt":
            flipH[d] = bool(e.get("flip", False))
        inf = infos[d]
        if e.get("orient") in ("v", "h") and e.get("symbol") != "switch":
            inf.vertical = e["orient"] == "v"
        if e.get("up"):
            dev = ctx.by[d]
            nets = list(dev.pins.values())
            inf.upper = e["up"]
            others = [n for n in nets if n != e["up"]]
            inf.lower = others[0] if others else inf.lower
    pl_ = P.Placement(row=row, col=col, flipH=flipH, info=infos, n_rows=len(rows_used),
                      n_cols=(max(col.values()) + 1) if col else 0, status="PLAN")
    pl_.auto_labels = set()
    pl_.left = {d: e["left"] for d, e in pl.devices.items() if e.get("left") and d in col}     # round 6b
    return pl_


def from_placement(pl, labels=(), port_sides=None, port_dirs=None, source="engine") -> Plan:
    """Export an engine Placement (e.g. the rule-search draft) as a plan the model can edit."""
    p = Plan(source=source)
    for d in sorted(pl.row, key=lambda d: (pl.row[d], pl.col[d])):
        e = {"col": int(pl.col[d]), "row": int(pl.row[d])}
        inf = pl.info.get(d)
        if inf is not None and inf.kind in GATED:
            e["gate"] = "right" if pl.flipH.get(d) else "left"
        if inf is not None and inf.kind in TWO_TERM:
            e["orient"] = "v" if inf.vertical else "h"
        p.devices[d] = e
    p.labels = sorted(labels)
    p.ports = dict(port_sides or {})
    p.port_dirs = dict(port_dirs or {})
    return p


def grid_text(pl: Plan, c=None) -> str:
    """ASCII view of the slot grid for prompts and logs: one cell per slot, '<' / '>' = gate side."""
    if not pl.devices:
        return "(empty plan)"
    kind = {d.name: d.kind for d in c.devices} if c is not None else {}
    cols = sorted({e["col"] for e in pl.devices.values()})
    rows = sorted({e["row"] for e in pl.devices.values()})
    cell = {}
    for d, e in pl.devices.items():
        mark = ""
        if e.get("gate") == "left":
            mark = "<"
        elif e.get("gate") == "right":
            mark = ">"
        if e.get("orient") == "h":
            mark = "~"
        k = kind.get(d, "")
        k = {"nmos": "n", "pmos": "p", "res": "R", "cap": "C", "ind": "L", "diode": "D", "npn": "Q", "pnp": "Q"}.get(k, "")
        cell[(e["col"], e["row"])] = f"{mark}{d}({k})" if k else f"{mark}{d}"
    cmin, cmax = cols[0], cols[-1]
    w = max(len(v) for v in cell.values()) + 2
    head = "row\\col".ljust(8) + "".join(str(x).center(w) for x in range(cmin, cmax + 1))
    lines = [head]
    for r in rows:
        lines.append(str(r).ljust(8) + "".join(cell.get((x, r), ".").center(w) for x in range(cmin, cmax + 1)))
    lines.append("('<' gate/base faces left, '>' faces right, '~' horizontal two-terminal; (n)/(p) MOS type)")
    return "\n".join(lines)


__all__ = ["Plan", "validate", "complete", "compile_placement", "from_placement", "grid_text"]
