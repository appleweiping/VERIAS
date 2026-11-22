"""Supply-like rails (readability round 7, step s7; spec C6).

The engine knew rails by name only (netlist.is_supply_by_name / is_ground_by_name: VDD, VCC, GND, VSS, ...). A deck
whose supply has another name - an LDO's VIN feeding fourteen PMOS sources, a battery Vbat, V+, +5V, VS, VLINE - had
that net drawn as a signal: one wire tree across the whole sheet (on the dev probe, rules ag-2455 VIN: 17 bends and 11
crossings; the official drawings use 1-3 bends and none) or one label per pin. The official drawings draw most such
nets as a supply: power markers, or one rail line along the top.

`detect(c)` names the declared ports of a deck that are supply-like. A net is supply-like when all of these hold
(spec C6, with the refinements that keep the false positives of the spec's diagnosis out, marked *):
  1. a declared port, not a rail by its name;
  2. never on a control pin: a transistor's gate / base, a switch's or controlled source's control pins;
  3. every transistor terminal on it (MOS bulks aside) is an upper terminal - the terminal a supply feeds: PMOS /
     PJFET source, NMOS / NJFET drain, NPN collector, PNP emitter - and there is at least one;
  4. no passive (R, C, L) ties it to a rail named as such or (*) to another declared port (an output pulled up to
     the deck's real supply, e.g. IO_PIN or PWROK pulled up to +3.3 / +3V_DUAL);
  5. not an 'out'-class name (recognize.classify_port);
  6. the deck has no supply named as such on a pin other than a MOS bulk (a deck with VDD on its sources has its
     supply already);
  7. (*) at least 2 pins, MOS bulks not counted (a one-pin net has no wire to save: it stays a port);
  8. (*) supply evidence, at least one of: a p-type upper terminal (PMOS / PJFET source, PNP emitter), the bulk of a
     MOS that is not tied to its own channel, two or more transistor upper terminals, three or more pins, the +
     terminal of an independent source. A net whose only evidence is one NMOS drain or NPN collector and one other
     pin is where an output sits (the X / Y outputs of a resistively fed stage, an open-collector output).
Only supplies are detected (ground-like nets have no comparable evidence); a plan names grounds itself.

Plan key `rails` (n2s.studio.tools MODEL_PLAN_SCHEMA):
  absent                              no rail besides those named as such (DEFAULT_DETECT False). The spec's default -
                                      the detector's supplies for a plan that does not lay the circuit out (no rows, no
                                      cols, not pinned: the rules arm's empty plan, the prior's relations, every
                                      hierarchical cell) - failed the step-s7 gate on dev_probe30: the rules arm's
                                      area per device rose 4.3% in the complex tier (limit 3%), because the rail costs
                                      put every device the supply feeds in the top row (refine-logs/round7/
                                      READABILITY.md, step s7). DEFAULT_DETECT = True restores it.
  "auto"                              the detector's supplies (whatever the plan's rows)
  {"supply": [net], "ground": [net]}  these nets are drawn as supply / ground rails (markers at their pins, kept off
                                      the wiring), in addition to the rails named as such; the detector is off. Empty
                                      lists: no extra rail.
plan_from_drawing (n2s.studio.draft) fills the key from a drawing's power / ground markers on nets that are not rails
by name (the oracle plans of the official drawings).

The engine (engine7.realize_plan) draws the plan inside `netlist.rail_context(supply, ground)`: placement, the
structures, realize and the exactness ladder see these nets as rails; the metrics are computed outside it. When the
plan has rows the CP-SAT rail costs (W_RAIL / W_GND, n2s.place) are off for these rails (the plan's own rows decide
where their devices go; the costs pulled them, row agreement fell in the spec's diagnosis); rails named as such keep
them. Every candidate drawing is still verified by the engine ladder (markers carry the net's name, so the rail is
joined by name), and the xschem gate is the final judge.
"""
from __future__ import annotations

from collections import defaultdict

from .netlist import Circuit, is_ground_by_name, is_supply_by_name

UPPER = {"pmos": "s", "nmos": "d", "npn": "c", "pnp": "e", "njfet": "d", "pjfet": "s"}   # the terminal a supply feeds
P_UPPER = {"pmos": "s", "pnp": "e", "pjfet": "s"}           # ... through a p-type device: the classic supply pin
CONTROL = {"nmos": ("g",), "pmos": ("g",), "npn": ("b",), "pnp": ("b",), "njfet": ("g",), "pjfet": ("g",),
           "switch": ("cp", "cn"), "vcvs": ("cp", "cn"), "vccs": ("cp", "cn")}
PASSIVE = ("res", "cap", "ind")
SOURCES = ("vsrc", "isrc")
MOS = ("nmos", "pmos")
ROLES = ("supply", "ground")
AUTO = "auto"
DEFAULT_DETECT = False          # key absent: no detector (the step-s7 gate; module doc)

# the plan key's schema (n2s.studio.tools MODEL_PLAN_SCHEMA / PLAN_SCHEMA)
SCHEMA = {"type": ["object", "string"],
          "description": "nets drawn as rails besides those named as such (VDD, VCC, GND, VSS...): {supply: [...], "
                         "ground: [...]} (supply: power markers, on top; ground: ground markers, at the bottom), e.g. "
                         "{\"supply\": [\"VIN\"]} for a regulator's input, or \"auto\": the engine's supply-like "
                         "detector names them (declared ports that only feed transistors from above). Default: none",
          "properties": {"supply": {"type": "array", "items": {"type": "string"}},
                         "ground": {"type": "array", "items": {"type": "string"}}},
          "additionalProperties": False}


def named_rail(net) -> bool:
    return bool(net) and (is_ground_by_name(net) or is_supply_by_name(net))


def _bulk(d, role) -> bool:
    return d.kind in MOS and role == "b"


def net_pins(c: Circuit) -> dict:
    """net -> [(device, role)], every pin (MOS bulks included)."""
    out: dict = defaultdict(list)
    for d in c.devices:
        for r, n in d.pins.items():
            if n:
                out[n].append((d, r))
    return out


def named_supply_on_channel(c: Circuit) -> bool:
    """The deck has a supply named as such (VDD, VCC, ...) on a pin other than a MOS bulk."""
    return any(is_supply_by_name(n) for d in c.devices for r, n in d.pins.items() if n and not _bulk(d, r))


def verdict(c: Circuit, net: str, *, pins=None, named_supply: bool | None = None) -> tuple[bool, str]:
    """(supply-like, why): the evidence when it is, the first condition it fails when it is not (module doc)."""
    if net not in (c.ports or []):
        return False, "not a declared port"
    if named_rail(net):
        return False, "a rail by its name"
    allp = pins if pins is not None else net_pins(c).get(net, [])
    nb = [(d, r) for d, r in allp if not _bulk(d, r)]
    ctrl = [f"{d.name}.{r}" for d, r in nb if r in CONTROL.get(d.kind, ())]
    if ctrl:
        return False, f"on a control pin ({', '.join(ctrl[:3])})"
    lower = [f"{d.name}.{r}" for d, r in nb if d.kind in UPPER and r != UPPER[d.kind]]
    if lower:
        return False, f"on a lower transistor terminal ({', '.join(lower[:3])})"
    upper = [(d, r) for d, r in nb if d.kind in UPPER and r == UPPER[d.kind]]
    if not upper:
        return False, "no transistor upper terminal"
    ports = set(c.ports or []) - {net}
    for d, r in nb:
        if d.kind in PASSIVE:
            other = [n for rr, n in d.pins.items() if rr != r]
            tie = next((n for n in other if named_rail(n) or n in ports), None)
            if tie is not None:
                return False, f"a passive ({d.name}) ties it to {'the rail' if named_rail(tie) else 'the port'} {tie}"
    from .recognize import classify_port
    if classify_port(net) == "out":
        return False, "an output name"
    if named_supply is None:
        named_supply = named_supply_on_channel(c)
    if named_supply:
        return False, "the deck has a supply named as such on a non-bulk pin"
    if len(nb) < 2:
        return False, "one pin (MOS bulks aside): no wire to save"
    ev = []
    p_up = [d.name for d, r in upper if P_UPPER.get(d.kind) == r]
    if p_up:
        ev.append(f"p-type upper terminal ({', '.join(p_up[:3])})")
    bulks = [d.name for d, r in allp if _bulk(d, r) and net not in (d.pins.get("d"), d.pins.get("s"))]
    if bulks:
        ev.append(f"MOS bulk ({', '.join(bulks[:3])})")
    if len(upper) >= 2:
        ev.append(f"{len(upper)} transistor upper terminals")
    if len(nb) >= 3:
        ev.append(f"{len(nb)} pins")
    src = [d.name for d, r in nb if d.kind in SOURCES and r == "p"]
    if src:
        ev.append(f"source + terminal ({', '.join(src[:3])})")
    if not ev:
        return False, "no supply evidence (one n-type upper terminal and one other pin: an output node)"
    return True, "; ".join(ev)


def supply_like(c: Circuit, net: str) -> str | None:
    """The evidence that `net` is a supply-like port (module doc), or None."""
    ok, why = verdict(c, net)
    return why if ok else None


def detect(c: Circuit) -> tuple[list, dict]:
    """(supply-like nets, {declared port: (supply-like, why)}) over the declared ports that are not rails by name."""
    pins = net_pins(c)
    named = named_supply_on_channel(c)
    rep, out = {}, []
    for p in c.ports or []:
        if not p or named_rail(p) or p in rep:
            continue
        ok, why = verdict(c, p, pins=pins.get(p, []), named_supply=named)
        rep[p] = (ok, why)
        if ok:
            out.append(p)
    return sorted(out), rep


def lays_out(plan: dict | None) -> bool:
    """The plan lays the circuit out (rows, cols or pinned): with DEFAULT_DETECT on, the detector is not its default."""
    p = plan or {}
    return bool(p.get("rows") or p.get("cols") or p.get("pin"))


def clean(c: Circuit, value) -> tuple[dict | None, list]:
    """(rails, dropped) of a plan's `rails` value: {"supply": [...], "ground": [...]} with the circuit's own nets only
    (exact name, else the one net equal ignoring case), each once; dropped = [(role, item, why)] for every entry
    removed (not a net of the circuit, a rail by its name, listed twice or in both roles). rails None when the value
    is not an object."""
    if not isinstance(value, dict):
        return None, [(None, value, "rails must be an object {supply: [net], ground: [net]}")]
    nets = list(c.nets())
    have = set(nets)
    fold: dict = {}
    for n in nets:
        fold.setdefault(n.casefold(), []).append(n)
    out = {"supply": [], "ground": []}
    dropped = []
    for k, v in value.items():
        if k not in ROLES:
            dropped.append((k, v, f"unknown role {k!r} (supply, ground)"))
    seen: dict = {}
    for role in ROLES:
        v = value.get(role)
        if v is None:
            continue
        if not isinstance(v, (list, tuple)):
            dropped.append((role, v, "expected a list of nets"))
            continue
        for item in v:
            n = item if isinstance(item, str) and item in have else None
            if n is None and isinstance(item, str) and len(fold.get(item.casefold(), [])) == 1:
                n = fold[item.casefold()][0]
            if n is None:
                dropped.append((role, item, "not a net of the circuit"))
                continue
            if is_ground_by_name(n) or is_supply_by_name(n):
                dropped.append((role, item, f"a {'ground' if is_ground_by_name(n) else 'supply'} rail by its name"))
                continue
            if n in seen:
                dropped.append((role, item, "listed twice" if seen[n] == role else f"also listed as {seen[n]}"))
                continue
            seen[n] = role
            out[role].append(n)
    return out, dropped


def params(c: Circuit, plan: dict | None) -> tuple[dict, str, dict]:
    """({"supply": [...], "ground": [...]}, mode, detector report) of a plan: mode 'plan' (the plan's `rails`, cleaned
    as by `clean`; detector off), 'auto' ("auto": the detector's supplies), 'off' (no key: none), 'default' (no key
    with DEFAULT_DETECT on and a plan that does not lay the circuit out: the detector's supplies), 'layout' (no key
    with DEFAULT_DETECT on, a plan that lays the circuit out: none). A malformed value counts as absent
    (draft.sanitize_plan drops it; tools.plan_problems rejects it). The report maps each declared port the detector
    checked to "supply-like: <evidence>" or "<why not>" (modes 'auto' and 'default' only)."""
    p = plan or {}
    v = p.get("rails")
    if isinstance(v, dict):
        rails, _dropped = clean(c, v)
        return rails, "plan", {}
    if isinstance(v, str) and v.strip().lower() == AUTO:
        mode = "auto"
    elif not DEFAULT_DETECT:
        return {"supply": [], "ground": []}, "off", {}
    elif lays_out(p):
        return {"supply": [], "ground": []}, "layout", {}
    else:
        mode = "default"
    sup, rep = detect(c)
    return {"supply": sup, "ground": []}, mode, {
        n: (f"supply-like: {why}" if ok else why) for n, (ok, why) in sorted(rep.items())}


def drawing_rails(dr, circuit: Circuit | None = None) -> dict:
    """{"supply": [...], "ground": [...]}: the nets a drawing marks with power / ground markers that are not rails by
    their name (a net with both kinds is a ground, as fidelity reads it); only the circuit's nets when given."""
    have = set(circuit.nets()) if circuit is not None else None
    kinds: dict = {}
    for lab in dr.labels:
        n = lab.net
        if not n or lab.kind not in ("power", "ground") or named_rail(n) or (have is not None and n not in have):
            continue
        kinds.setdefault(n, set()).add(lab.kind)
    return {"supply": sorted(n for n, k in kinds.items() if "ground" not in k),
            "ground": sorted(n for n, k in kinds.items() if "ground" in k)}
