"""Designer intent (round 4): the drawing decisions a designer makes before placing anything, validated against the
netlist. One record type serves two sources so that they can be compared on equal terms:

  * `rule_intent(ctx)`  deterministic, LLM-free (rails/stages/pairs from the I6 recognizer, port roles from names);
  * `validate(raw, c)`  an LLM-authored JSON record, checked field by field (unknown names dropped, every repair logged).

Fields (all optional; an empty field means "no preference"):
  rails          {"supply": [...], "ground": [...]}               corrections of the rail roles
  port_roles     {net: signal_in|signal_out|bias|clock|supply|ground|other}
  groups         [{"id", "name", "devices": [...]}]                functional groups (disjoint)
  pairs          [[a, b], ...]                                      devices drawn as mirror images (same kind)
  axis_groups    [[group ids], ...]                                 groups sharing ONE vertical symmetry axis
  relations      [[gA, above|below|left_of|right_of, gB], ...]      relative placement of groups
  port_sides     {net: left|right|top|bottom}                       where a drawn port should sit
  label_nets     [net, ...]                                         nets drawn by name labels (clocks, biases)

The intent never sets coordinates; the engine places, routes and verifies.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

ROLES = ("signal_in", "signal_out", "bias", "clock", "supply", "ground", "other")
RELS = ("above", "below", "left_of", "right_of")
SIDES = ("left", "right", "top", "bottom")


@dataclass
class Intent:
    source: str = "rules"
    supply: list = field(default_factory=list)
    ground: list = field(default_factory=list)
    port_roles: dict = field(default_factory=dict)
    groups: list = field(default_factory=list)          # [{"id", "name", "devices"}]
    pairs: list = field(default_factory=list)           # [[a, b]]
    axis_groups: list = field(default_factory=list)     # [[gid, ...]]
    relations: list = field(default_factory=list)       # [[gA, rel, gB]]
    port_sides: dict = field(default_factory=dict)
    label_nets: list = field(default_factory=list)
    function: str = ""
    repairs: list = field(default_factory=list)
    pair_axis: str = "vertical"                         # round 5 (review 2): 'horizontal' for switched-capacitor halves
    split_nets: list = field(default_factory=list)      # round 6: nets joining two drawn blocks by name (logic block)
    references: list = field(default_factory=list)      # round 7: [[reference MOS, [its mirror outputs]], ...]
    stacks: list = field(default_factory=list)          # round 7: [[upper, lower], ...] private series stacks
    axis_per_pair: bool = False                         # round 7: axis_excess counted per pair off the main axis
    ends_free: bool = False                             # round 7: a passive pair mirrored with swapped ends counts
    aspect_glyph: bool = False                          # round 7 (R5): aspect of the composition (flip-free, no wires)
    quads: list = field(default_factory=list)           # round 7 (rf R4): [[P1, P2], ...] commutating quads (nested axes)
    flow_rtl: list = field(default_factory=list)        # round 7 (converge): groups whose signal flows right to left
    bias_nets: list = field(default_factory=list)       # round 7 (biasnames): split bias nets, each piece named once

    def group_of(self) -> dict:
        return {d: g["id"] for g in self.groups for d in g["devices"]}

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=1, sort_keys=True)


def _norm(names):
    return {n.lower(): n for n in names}


def validate(raw: dict, c, source: str = "llm") -> Intent:
    """Intent from an untrusted record: names are matched case-insensitively to the circuit; anything that does not
    exist, conflicts or has the wrong type is dropped and logged in `repairs` (never guessed)."""
    raw = raw or {}
    devs = _norm(d.name for d in c.devices)
    nets = _norm(c.nets())
    kind = {d.name: d.kind for d in c.devices}
    it = Intent(source=source, function=str(raw.get("function", ""))[:200])
    rep = it.repairs

    def dev(x):
        k = str(x).strip().lower()
        if k not in devs:
            rep.append(f"unknown device {x!r}")
            return None
        return devs[k]

    def net(x):
        k = str(x).strip().lower()
        if k not in nets:
            rep.append(f"unknown net {x!r}")
            return None
        return nets[k]

    r = raw.get("rails") or {}
    it.supply = sorted({n for n in (net(x) for x in r.get("supply", []) or []) if n})
    it.ground = sorted({n for n in (net(x) for x in r.get("ground", []) or []) if n})
    if set(it.supply) & set(it.ground):
        rep.append(f"net both supply and ground: {sorted(set(it.supply) & set(it.ground))}")
        both = set(it.supply) & set(it.ground)
        it.supply = sorted(set(it.supply) - both)
        it.ground = sorted(set(it.ground) - both)
    for k, v in (raw.get("port_roles") or {}).items():
        n = net(k)
        if n and v in ROLES:
            it.port_roles[n] = v
        elif n:
            rep.append(f"bad role {v!r} for {n}")
    seen = set()
    gids = set()
    for i, g in enumerate(raw.get("groups") or []):
        gid = str(g.get("id") or f"G{i + 1}")
        if gid in gids:
            rep.append(f"duplicate group id {gid}")
            continue
        members = []
        for x in g.get("devices", []) or []:
            d = dev(x)
            if d is None:
                continue
            if d in seen:
                rep.append(f"device {d} in two groups (kept first)")
                continue
            seen.add(d)
            members.append(d)
        if members:
            gids.add(gid)
            it.groups.append({"id": gid, "name": str(g.get("name", ""))[:60], "devices": members})
    used = set()
    for p in raw.get("pairs") or []:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            rep.append(f"bad pair {p!r}")
            continue
        a, b = dev(p[0]), dev(p[1])
        if not a or not b or a == b:
            continue
        if kind[a] != kind[b]:
            rep.append(f"pair of different kinds {a},{b}")
            continue
        if {a, b} & used:
            rep.append(f"device reused in pairs {a},{b}")
            continue
        used |= {a, b}
        it.pairs.append(sorted([a, b]))
    for ag in raw.get("axis_groups") or []:
        keep = [str(x) for x in ag if str(x) in gids]
        if len(keep) != len(ag):
            rep.append(f"axis group with unknown ids {ag!r}")
        if keep:
            it.axis_groups.append(keep)
    for rel in raw.get("relations") or []:
        if not isinstance(rel, (list, tuple)) or len(rel) != 3 or rel[1] not in RELS \
                or str(rel[0]) not in gids or str(rel[2]) not in gids or rel[0] == rel[2]:
            rep.append(f"bad relation {rel!r}")
            continue
        it.relations.append([str(rel[0]), rel[1], str(rel[2])])
    for k, v in (raw.get("port_sides") or {}).items():
        n = net(k)
        if n and v in SIDES:
            it.port_sides[n] = v
        elif n:
            rep.append(f"bad side {v!r} for {n}")
    from .netlist import is_ground_r3 as is_ground, is_supply
    rails = set(it.supply) | set(it.ground) | {n for n in nets.values() if is_supply(n) or is_ground(n)}
    for x in raw.get("label_nets") or []:
        n = net(x)
        if n and n not in rails:
            it.label_nets.append(n)
    it.label_nets = sorted(set(it.label_nets))
    return it


def _halves(it: Intent, c, comps: dict | None = None) -> dict:
    """Two-colouring of the paired devices into the two halves of a differential path: the members of a pair are in
    opposite halves; two paired devices joined by a non-rail net that does not also reach their partners are in the
    same half (a private series or drive connection). Returns {device: 0|1} for a consistent colouring, else {}.
    comps (round 7, cmp-place B): a dict filled with {device: index of its connected component} (each component's
    colouring is fixed only up to swapping its two halves)."""
    from .netlist import is_ground_r3 as is_ground, is_supply
    partner = {}
    for a, b in it.pairs:
        partner[a], partner[b] = b, a
    def rail(n):
        return is_supply(n) or is_ground(n)
    by = {d.name: d for d in c.devices if d.name in partner}
    ds = {x: {n for r, n in d.pins.items() if r not in ("g", "b") and not rail(n)} for x, d in by.items()}
    gate = {x: d.pins.get("g") for x, d in by.items()}
    private = {x: ds[x] - ds[partner[x]] for x in by}
    cross = {x for x in by if gate[x] in ds[partner[x]] and gate[partner[x]] in ds[x]}
    adj = {d: [] for d in partner}
    for a in partner:
        adj[a].append((partner[a], 1))
    names = sorted(partner)
    for x in names:
        for y in names:
            if y == x or y == partner[x]:
                continue
            series = private[x] & ds[y] and not (private[x] & ds[y] & ds[partner[y]])
            drive = gate[y] in private[x] and y not in cross
            if series or drive:
                adj[x].append((y, 0))
                adj[y].append((x, 0))
    col = {}
    for k, s in enumerate(names):
        if s in col:
            continue
        col[s] = 0
        if comps is not None:
            comps[s] = k
        stack = [s]
        while stack:
            x = stack.pop()
            for y, diff in adj[x]:
                want = col[x] ^ diff
                if y not in col:
                    col[y] = want
                    if comps is not None:
                        comps[y] = k
                    stack.append(y)
                elif col[y] != want:
                    return {}
    return col


def axis_halves(it: Intent, c) -> dict:
    """Round 7 (cmp-place B, official drawings: 24 of 25 draw every mirror pair of a differential path on its own
    half): {device: 0|1} - the two-colouring of `_halves`, each connected component oriented so that half 0 holds the
    LEFT port (it.port_sides; signal inputs decide first, then outputs, then any sided port). A component that no
    sided port touches is dropped when there are several (its orientation relative to the others is unknown). {} when
    the colouring is inconsistent (single-ended folds), which switches the convention off."""
    comps = {}
    col = _halves(it, c, comps)
    if not col:
        return {}
    sided = {n: s for n, s in (it.port_sides or {}).items() if s in ("left", "right")}
    order = [n for n in sorted(sided) if it.port_roles.get(n) == "signal_in"] + \
            [n for n in sorted(sided) if it.port_roles.get(n) == "signal_out"] + \
            [n for n in sorted(sided) if it.port_roles.get(n) not in ("signal_in", "signal_out")]
    out = {}
    ks = sorted(set(comps.values()))
    for k in ks:
        mem = sorted(d for d, kk in comps.items() if kk == k)
        flip = None
        for n in order:
            hs = {col[d.name] for d in c.devices if d.name in mem and n in d.pins.values()}
            if len(hs) == 1:
                h = hs.pop()
                flip = (h == 1) if sided[n] == "left" else (h == 0)
                break
        if flip is None and len(ks) > 1:
            continue
        for d in mem:
            out[d] = col[d] ^ int(bool(flip))
    return out


def apply_skills(it: Intent, c) -> Intent:
    """Executable designer conventions applied to any intent (round 4 'skills'): the same textbook rules as the
    knowledge text, but checked on the netlist instead of being left to a prompt. Each change is logged as
    'skill: ...' in `repairs`.
      S1 a net whose every pin is a gate of the two devices of one intent pair is drawn as the pair's gate bar, not
         as labels (a pair-shared bias);
      S2 the two signal inputs (outputs) attached to the two sides of one intent pair go to opposite sides;
      S3 a clock net with >= 2 pins is drawn by labels."""
    pins: dict = {}
    for d in c.devices:
        for role, n in d.pins.items():
            pins.setdefault(n, []).append((d.name, role))
    pair_of = {}
    for a, b in it.pairs:
        pair_of[a], pair_of[b] = (a, b), (a, b)
    keep = []
    for n in it.label_nets:
        p = pins.get(n, [])
        devs = {d for d, _ in p}
        if it.port_roles.get(n) != "clock" and p and all(r == "g" for _, r in p) and len(devs) == 2 \
                and pair_of.get(next(iter(devs))) == tuple(sorted(devs)):
            it.repairs.append(f"skill: S1 {n} is the gate bar of pair {sorted(devs)}, not a label net")
            continue
        keep.append(n)
    it.label_nets = keep
    flip = {"left": "right", "right": "left"}
    half = _halves(it, c)
    ports = sorted(n for n, r in it.port_roles.items() if r in ("signal_in", "signal_out"))
    ph = {}
    for n in ports:
        hs = {half[d.name] for d in c.devices if d.name in half and n in d.pins.values()}
        if len(hs) == 1:
            ph[n] = hs.pop()
    if len(set(ph.values())) == 2:
        ins = [n for n in ports if n in ph and it.port_roles[n] == "signal_in"]
        anchor = next((n for n in ins if it.port_sides.get(n) in flip),
                      next((n for n in ports if n in ph and it.port_sides.get(n) in flip), None))
        if anchor is not None:
            side_of = {ph[anchor]: it.port_sides[anchor], 1 - ph[anchor]: flip[it.port_sides[anchor]]}
            for n, hv in sorted(ph.items()):
                want = side_of[hv]
                if it.port_sides.get(n) != want:
                    it.repairs.append(f"skill: S2 {n} to the {want} (its half of the differential path, as {anchor})")
                    it.port_sides[n] = want
    else:                                   # no consistent halves (single-ended folds): opposite input sides only
        for a, b in it.pairs:
            da = next((d for d in c.devices if d.name == a), None)
            db = next((d for d in c.devices if d.name == b), None)
            if da is None or db is None:
                continue
            ga, gb = da.pins.get("g"), db.pins.get("g")
            if ga != gb and it.port_roles.get(ga) == "signal_in" and it.port_roles.get(gb) == "signal_in" \
                    and it.port_sides.get(ga) in flip and it.port_sides.get(gb) == it.port_sides.get(ga):
                it.port_sides[gb] = flip[it.port_sides[ga]]
                it.repairs.append(f"skill: S2 {gb} to the {it.port_sides[gb]} (opposite {ga} across input pair {a},{b})")
    for n, r in it.port_roles.items():
        if r == "clock" and len(pins.get(n, [])) >= 2 and n not in it.label_nets:
            it.label_nets.append(n)
            it.repairs.append(f"skill: S3 clock {n} drawn by labels")
    it.label_nets = sorted(set(it.label_nets))
    return it


def _signal_distance(c, rails, src_dev, target_nets, block_nets=()):
    """Fewest device hops from `src_dev`'s drain/collector side to a device touching one of `target_nets` (0: the
    device itself touches one). Hops follow drain/source (series, cascode) and gate (next stage) connections over
    non-rail nets; `block_nets` (e.g. the common source of a differential pair) are never crossed."""
    by = {d.name: d for d in c.devices}
    at = {}
    for d in c.devices:
        for r, n in d.pins.items():
            if n not in rails and n not in block_nets:
                at.setdefault(n, []).append((d.name, r))
    targets = set(target_nets)

    def outs(d):
        if d.kind in ("nmos", "pmos"):
            return [d.pins.get("d"), d.pins.get("s")]
        if d.kind in ("npn", "pnp"):
            return [d.pins.get("c"), d.pins.get("e")]
        return list(d.pins.values())
    d0 = by[src_dev]
    if set(d0.pins.values()) & targets and any(n in targets for n in outs(d0)):
        return 0
    start = [d0.pins.get("d") or d0.pins.get("c")] if d0.kind in ("nmos", "pmos", "npn", "pnp") else outs(d0)
    seen, frontier, k = {src_dev}, [n for n in start if n and n not in rails and n not in block_nets], 0
    seen_n = set(frontier)
    while frontier and k < 12:
        k += 1
        nxt = []
        for n in frontier:
            for dn, _r in at.get(n, ()):
                if dn in seen:
                    continue
                seen.add(dn)
                d = by[dn]
                if any(x in targets for x in outs(d)) or (d.kind not in ("nmos", "pmos", "npn", "pnp")
                                                           and set(d.pins.values()) & targets):
                    return k
                for m in outs(d):
                    if m and m not in rails and m not in block_nets and m not in seen_n:
                        seen_n.add(m)
                        nxt.append(m)
        frontier = nxt
    return 99


def _lr_rank(a: str, b: str):
    """(left, right) of two differential names: the first differing character decides n/m/minus/1 before p/plus/2;
    None when the names do not differ that way."""
    la, lb = a.lower(), b.lower()
    i = 0
    while i < min(len(la), len(lb)) and la[i] == lb[i]:
        i += 1
    ca, cb = la[i:i + 1], lb[i:i + 1]
    first = {"n": 0, "m": 0, "1": 0, "p": 1, "2": 1}
    if ca in first and cb in first and first[ca] != first[cb]:
        return (a, b) if first[ca] < first[cb] else (b, a)
    return None


def _refine_roles_r5(c, it, rails, glyph_out=False):
    """Round-5 port roles from topology where names mislead: a 'signal_in' net that reaches a MOS drain/source (or a
    BJT collector/emitter) is an internal node exposed as a pin (DTSA's DIN), not an input -> 'other'; when no port is
    named as an output, ports driven by drains/sources that are neither rails, clocks nor biases are outputs
    (comparator Q / QB). glyph_out (round 7, flag glyphio): the output pin of an inverter / NAND / NOR glyph drives
    its net like a drain (the comparator's Q / QB come from its NOR latch, the clock generator's A-D from gates)."""
    from .realize import is_phase_net
    ds = {}
    for d in c.devices:
        if d.kind in ("nmos", "pmos") and is_phase_net(d.pins.get("g")):
            continue                  # review 2: a clocked switch passes its input on; it does not drive it
        for r, n in d.pins.items():
            if (d.kind in ("nmos", "pmos") and r in ("d", "s")) or (d.kind in ("npn", "pnp") and r in ("c", "e")):
                ds[n] = ds.get(n, 0) + 1
    if glyph_out:                     # round 7 (flag glyphio): gate-glyph outputs drive
        from .cell_symbols import gate_pins
        by = {d.name: d for d in c.devices}
        for g, (_, outs, _) in gate_pins(c).items():
            for r in outs:
                n = by[g].pins.get(r)
                ds[n] = ds.get(n, 0) + 1
    for n, r in list(it.port_roles.items()):
        if r == "signal_in" and ds.get(n):
            it.port_roles[n] = "other"
    if not any(r == "signal_out" for r in it.port_roles.values()):
        for n, r in list(it.port_roles.items()):
            if r == "other" and ds.get(n) and n not in rails:
                it.port_roles[n] = "signal_out"


def _port_sides_r5(c, it, rails):
    """Round-5 port sides (ALIGN review: the official drawings): differential outputs n-left / p-right (1 left, 2
    right); a single output (or a complementary pair such as Q / QB) on the right; each differential input on the side
    of the output its signal path reaches first; single inputs left. Returns {net: side} or None (rule not applicable:
    the round-4 rule stays)."""
    sig_in = sorted(n for n, r in it.port_roles.items() if r == "signal_in")
    sig_out = sorted(n for n, r in it.port_roles.items() if r == "signal_out")
    if not sig_out or len(sig_out) > 2:
        return None
    gate_dist_cap = 2           # the side of an input follows its output only when the output is that close
    sides = {}
    pair = _lr_rank(*sig_out) if len(sig_out) == 2 else None
    if pair:
        sides[pair[0]], sides[pair[1]] = "left", "right"
    else:
        for n in sig_out:
            sides[n] = "right"
    if len(sig_in) == 2:
        gate_of = {}
        for d in c.devices:
            g = d.pins.get("g") or d.pins.get("b") if d.kind in ("nmos", "pmos", "npn", "pnp") else None
            if g in sig_in:
                gate_of.setdefault(g, []).append(d.name)
        if all(gate_of.get(n) for n in sig_in):
            common = set()
            srcs = [{(by_d.pins.get("s") or by_d.pins.get("e")) for by_d in c.devices if by_d.name in gate_of[n]}
                    for n in sig_in]
            common = srcs[0] & srcs[1]
            dist = {n: {o: min(_signal_distance(c, rails, dv, [o], common) for dv in gate_of[n]) for o in sig_out}
                    for n in sig_in}
            a, b = sig_in
            if pair:
                ga = min(sig_out, key=lambda o: (dist[a][o], o))
                gb = min(sig_out, key=lambda o: (dist[b][o], o))
                if ga != gb and min(dist[a][ga], dist[b][gb]) <= gate_dist_cap + 2:
                    sides[a], sides[b] = sides[ga], sides[gb]
                    return sides
            elif len(sig_out) == 1:
                o = sig_out[0]
                if dist[a][o] != dist[b][o] and min(dist[a][o], dist[b][o]) <= gate_dist_cap:
                    near, far = (a, b) if dist[a][o] < dist[b][o] else (b, a)
                    sides[near], sides[far] = "right", "left"
                    return sides
            lr = _lr_rank(a, b)
            if lr is None:
                return None
            sides[lr[1]], sides[lr[0]] = "left", "right"   # tie: p (or 2) left, n (or 1) right
            return sides
        return None
    for n in sig_in:
        sides[n] = "left"
    return sides


def topology_supplies(c) -> list:
    """Round 5 (review 2): positive supplies that no name declares. A port net that is not a signal port by name, is not
    a ground by name, and whose every terminal is a two-terminal load (resistor, inductor, current source; a capacitor
    of a tank, round 7) or a PMOS source / bulk - with at least one load whose other end carries a transistor drain -
    is the positive supply
    (the 'vps' of the ALIGN wireline circuits: NMOS stages with resistor loads). The official drawings put it at the
    top as the supply; without it the rail inference can even take the loaded output nodes for supplies."""
    from n2s.recognize_legacy import classify_port
    from .netlist import is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
    ports = [p.name for p in (getattr(c.interface, "ports", None) or [])]
    drains = {d.pins.get("d") for d in c.devices if d.kind in ("nmos", "pmos")}
    out = []
    for n in ports:
        if is_supply_by_name(n) or is_ground_by_name(n) or classify_port(n) in ("in", "out", "clk", "bias"):
            continue
        terms = [(d, r) for d in c.devices for r, x in d.pins.items() if x == n]
        if not terms:
            continue
        loads = [(d, r) for d, r in terms if d.kind in ("res", "ind", "isrc") and r in ("p", "n")]
        pmos = [(d, r) for d, r in terms if d.kind == "pmos" and r in ("s", "b")]
        # round 7 (generality, NSX diagnosis cause 1): a capacitor is a load when it is part of a tank - its other end
        # is also the other end of a resistor or inductor load from this net (an LC-tank supply such as 'VDC')
        rl_ends = {d.pins.get("n" if r == "p" else "p") for d, r in loads if d.kind in ("res", "ind")}
        tank = [(d, r) for d, r in terms if d.kind == "cap" and r in ("p", "n")
                and d.pins.get("n" if r == "p" else "p") in rl_ends]
        if len(loads) + len(pmos) + len(tank) != len(terms) or not loads:
            continue
        other = [d.pins.get("n" if r == "p" else "p") for d, r in loads]
        if any(o in drains for o in other):
            out.append(n)
    return sorted(out)


def _undeclared_terminal_stage(ctx, rails, report):
    """A105: infer only the demonstrated mirror-fed-latch terminal stage, for layout.

    Every call reads current incidences and stage membership; this evidence is never
    an interface declaration or a cached authorization to change another circuit.
    """
    c, h = ctx.c, ctx.h

    def decline(reason):
        report["decline_reason"] = reason
        return None

    interface = c.interface
    if (c.dialect is None or interface.source != "inferred" or interface.ports or c.ports
            or c.meta.get("value_types") != "canon"):
        return decline("requires_r3_inferred_empty_interface")
    on = {}
    for d in c.devices:
        for role, net in d.pins.items():
            on.setdefault(net, []).append((d, role))

    def incidences(net):
        return [{"device": d.name, "kind": d.kind, "role": r}
                for d, r in sorted(on[net], key=lambda x: (x[0].name, x[1]))]

    candidates = []
    for net, pins in sorted(on.items()):
        if net in rails or len(pins) != 2 or {d.kind for d, _ in pins} != {"nmos", "pmos"}:
            continue
        if any(r != "d" or not {"d", "g", "s", "b"} <= set(d.pins) for d, r in pins):
            continue
        devs = {d.kind: d for d, _ in pins}
        n, p = devs["nmos"], devs["pmos"]
        if (not n.pins.get("g") or n.pins["g"] != p.pins["g"]
                or n.pins["s"] not in ctx.rm.ground or p.pins["s"] not in ctx.rm.supply
                or n.pins["s"] in ctx.rm.supply or p.pins["s"] in ctx.rm.ground
                or n.pins["s"] == p.pins["s"]):
            continue
        candidates.append((net, n, p))
    report["output_candidates"] = [{"net": net, "incidences": incidences(net)}
                                   for net, _, _ in candidates]
    if len(candidates) != 1:
        return decline("requires_unique_terminal_cmos_output")
    output, n, p = candidates[0]
    stages = {h.stage_of.get(d.name) for d in (n, p)}
    if len(stages) != 1 or None in stages:
        return decline("output_devices_not_one_stage")
    terminal = stages.pop()
    if h.units[terminal].role in ("input", "bias", "reference", "aux"):
        return decline("terminal_stage_is_not_downstream_core")
    core = [s for s in h.stage_ids if h.units[s].role not in ("bias", "reference", "aux")]
    evidence = {}
    mos = [ctx.by[x] for x in h.units[terminal].devices if ctx.by[x].kind in ("nmos", "pmos")]
    for i, a in enumerate(mos):
        for b in mos[i + 1:]:
            gates = {a.pins.get("g"), b.pins.get("g")}
            if (a.kind != b.kind or a.pins.get("s") != b.pins.get("s")
                    or a.pins.get("s") in rails or None in gates or len(gates) != 2):
                continue
            driven_by = [{h.stage_of.get(d.name) for d, r in on[g] if d.kind in ("nmos", "pmos")
                          and r in ("d", "s")} for g in gates]
            if any(len(ss) != 1 or None in ss or terminal in ss for ss in driven_by):
                continue
            if driven_by[0] != driven_by[1]:
                continue
            latch = next(iter(driven_by[0]))
            drivers = [s for s in core if s not in (terminal, latch)
                       and latch_fed_by_mirrors(ctx, latch, s, rails) == (latch, s)]
            if len(drivers) == 1:
                key = (latch, drivers[0], tuple(sorted(gates)))
                evidence.setdefault(key, []).append(sorted([a.name, b.name]))
    if len(evidence) != 1:
        return decline("requires_unique_input_pair_from_mirror_fed_latch")
    (latch, driver, cuts), input_pairs = next(iter(evidence.items()))
    far = set(h.units[terminal].devices)
    terminal_nets = {net for d in far for net in ctx.by[d].pins.values()} - rails
    # Compensation passives can live in hierarchy relations rather than a stage.
    # Their real incidences must not disappear through a stage_of lookup.
    if any(d.name not in h.stage_of for net in terminal_nets for d, _ in on[net]):
        return decline("unclassified_terminal_stage_incidence")
    shared = {net for net, pins in on.items() if net not in rails
              and any(d.name in far for d, _ in pins)
              and any(h.stage_of.get(d.name) in core and d.name not in far for d, _ in pins)}
    if shared != set(cuts):
        return decline("additional_core_interstage_connection")
    for net in cuts:
        for d, role in on[net]:
            # The receiving stage reads these nets; all other incidences belong
            # to the proven latch. This also rejects reverse or unknown links.
            if (d.kind not in ("nmos", "pmos") or
                    (d.name in far and role != "g") or
                    (d.name not in far and (h.stage_of.get(d.name) != latch or role not in ("d", "s", "g")))):
                return decline("unsupported_or_reverse_cut_incidence")
    report.update(output=output, output_gate=n.pins["g"],
                  output_devices={"nmos": n.name, "pmos": p.name},
                  rails={"high": p.pins["s"], "low": n.pins["s"]},
                  stages={"terminal": terminal, "latch": latch, "driver": driver},
                  stage_devices={s: sorted(h.units[s].devices) for s in (terminal, latch, driver)},
                  input_pairs=input_pairs, cuts={net: incidences(net) for net in cuts},
                  source_context=[{"device": d.name, "kind": d.kind, "pins": dict(d.pins),
                                   "model": str(d.model), "params": {k: str(v) for k, v in d.params.items()}}
                                  for d in sorted(c.devices, key=lambda d: d.name)])
    return output, terminal, frozenset(cuts)


def _single_ended_gain_stage(ctx, roles, rails, report, *, complete_core=False):
    """A106: a declared, mirror-loaded common-source stage with explicit compensation."""
    c, h = ctx.c, ctx.h

    def decline(reason):
        report["decline_reason"] = reason
        return None

    if (c.dialect is None or c.meta.get("value_types") != "canon"
            or c.interface.source != "declared"):
        return decline("requires_r3_declared_interface")
    formal = {p.name for p in c.interface.ports}
    outs = sorted(n for n in formal - rails if roles.get(n) == "signal_out")
    if len(outs) != 1:
        return decline("requires_one_declared_signal_output")
    on = {}
    for d in c.devices:
        for role, net in d.pins.items():
            on.setdefault(net, []).append((d, role))

    def incidences(net):
        return [{"device": d.name, "kind": d.kind, "role": r}
                for d, r in sorted(on.get(net, []), key=lambda x: (x[0].name, x[1]))]

    inputs = {n for n in formal - rails if on.get(n)
              and all(d.kind in ("nmos", "pmos") and r == "g" for d, r in on[n])}
    if len(inputs) != 2:
        return decline("requires_two_read_only_formal_inputs")
    pairs = []
    mos = [d for d in c.devices if d.kind in ("nmos", "pmos")]
    for i, a in enumerate(mos):
        for b in mos[i + 1:]:
            stage = h.stage_of.get(a.name)
            if (stage is not None and stage == h.stage_of.get(b.name) and a.kind == b.kind
                    and a.pins.get("s") is not None and a.pins["s"] == b.pins.get("s")
                    and a.pins["s"] not in rails
                    and {a.pins.get("g"), b.pins.get("g")} == inputs):
                pairs.append((stage, a, b))
    if len(pairs) != 1:
        return decline("requires_unique_formal_input_pair")
    driver, a, b = pairs[0]
    output = outs[0]
    active = [(d, r) for d, r in on.get(output, []) if d.kind not in ("cap", "res")]
    if (len(active) != 2 or {d.kind for d, _ in active} != {"nmos", "pmos"}
            or any(r != "d" or not {"d", "g", "s", "b"} <= set(d.pins) for d, r in active)):
        return decline("requires_complementary_output_drains_only")
    devices = {d.kind: d for d, _ in active}
    n, p = devices["nmos"], devices["pmos"]
    stage = h.stage_of.get(n.name)
    if (stage is None or stage != h.stage_of.get(p.name) or stage == driver
            or h.units[stage].role in ("input", "bias", "reference", "aux")
            or n.pins["g"] == p.pins["g"]
            or n.pins["s"] not in ctx.rm.ground or n.pins["s"] in ctx.rm.supply
            or p.pins["s"] not in ctx.rm.supply or p.pins["s"] in ctx.rm.ground):
        return decline("requires_distinct_gate_rail_fed_output_stage")
    assignments = []
    for load, gain in ((n, p), (p, n)):
        refs = [d for d in mos if h.stage_of.get(d.name) != stage and d.kind == load.kind
                and d.pins.get("d") == d.pins.get("g") == load.pins["g"]
                and d.pins.get("s") == load.pins["s"] and d.pins.get("b") == load.pins["b"]]
        driven = {h.stage_of.get(d.name) for d, r in on.get(gain.pins["g"], [])
                  if d.kind in ("nmos", "pmos") and r in ("d", "s")}
        if len(refs) == 1 and driven == {driver} and any(
                r == "d" and h.stage_of.get(d.name) == driver for d, r in on[gain.pins["g"]]):
            assignments.append((load, gain, refs[0]))
    if len(assignments) != 1:
        return decline("requires_unique_demonstrated_mirror_load_and_gain_driver")
    load, gain, reference = assignments[0]
    driver_net, bias_net = gain.pins["g"], load.pins["g"]
    paths = []
    passives = [d for d in c.devices if d.kind in ("cap", "res") and set(d.pins) == {"p", "n"}]
    for first in passives:
        ends = set(first.pins.values())
        if driver_net not in ends or len(ends) != 2:
            continue
        middle = next(iter(ends - {driver_net}))
        if middle == output and first.kind == "cap":
            paths.append(([first], None))
        elif middle not in formal | rails and len(on[middle]) == 2:
            for second in passives:
                if ({first.kind, second.kind} == {"cap", "res"}
                        and set(second.pins.values()) == {middle, output}
                        and {d.name for d, _ in on[middle]} == {first.name, second.name}):
                    paths.append(([first, second], middle))
    if len(paths) != 1:
        return decline("requires_unique_explicit_compensation_path")
    path, middle = paths[0]
    path_names = {d.name for d in path}
    if complete_core:
        core = {name for name in h.units[stage].devices if ctx.by[name].kind != "cap"}
        explained = {gain.name, load.name} | {d.name for d in path
                                             if d.kind == "res" and h.stage_of.get(d.name) == stage}
        if core != explained:
            return decline("requires_complete_output_stage_core")
    for net in {driver_net, output}:
        for d, r in on[net]:
            if d.name in path_names:
                continue
            if net == output and (d.name not in {n.name, p.name} or r != "d"):
                return decline("extra_output_incidence")
            if net == driver_net and not (
                    (d.name == gain.name and r == "g") or
                    (d.kind in ("nmos", "pmos") and h.stage_of.get(d.name) == driver and r in ("d", "g"))):
                return decline("unsupported_driver_node_incidence")
    for d, r in on[bias_net]:
        if (d.kind != load.kind or d.pins.get("s") != load.pins["s"]
                or d.pins.get("b") != load.pins["b"] or r not in ("g", "d")
                or (r == "d" and d.name != reference.name)):
            return decline("unsupported_mirror_bias_incidence")
    far = set(h.units[stage].devices)
    terminal_nets = {net for name in far for net in ctx.by[name].pins.values()} - rails
    allowed = {driver_net, bias_net, output} | ({middle} if middle else set())
    for net in terminal_nets:
        if net not in allowed and any(d.name not in far for d, _ in on[net]):
            return decline("unclassified_output_stage_connection")
        for d, _ in on[net]:
            if d.name not in h.stage_of and d.name not in path_names:
                return decline("unclassified_output_stage_incidence")
    report.update(output=output, output_incidences=incidences(output),
                  input_pair=sorted([a.name, b.name]), inputs=sorted(inputs),
                  gain=gain.name, load=load.name, reference=reference.name,
                  driver_node=driver_net, bias_node=bias_net,
                  stages={"output": stage, "driver": driver},
                  stage_devices={s: sorted(h.units[s].devices) for s in (stage, driver)},
                  compensation={"devices": [{"device": d.name, "kind": d.kind,
                                            "pins": dict(d.pins), "params": {k: str(v) for k, v in d.params.items()}}
                                           for d in path], "intermediate": middle},
                  device_roles={d.name: {"pins": dict(d.pins), "model": str(d.model),
                                         "params": {k: str(v) for k, v in d.params.items()}}
                                for d in (gain, load, reference)})
    return stage, driver


def _rule_port_roles(c, rm):
    """The same port-role view for final intent and the read-only raw-stage proof."""
    from n2s.recognize_legacy import classify_port
    roles = {}
    for n in [p.name for p in c.interface.ports] or sorted(c.nets()):
        if n in rm.supply:
            roles[n] = "supply"
        elif n in rm.ground:
            roles[n] = "ground"
        else:
            roles[n] = {"clk": "clock", "out": "signal_out", "in": "signal_in", "bias": "bias"}.get(
                classify_port(n), "other")
    return roles


def complete_gain_stage_keep(c, rm, report, *, glyph_out=False):
    """A108: prove an existing raw block, without splitting or changing source stages."""
    from types import SimpleNamespace
    blocks = rm.res["stages"]["blocks"]
    by = {d.name: d for d in c.devices}
    units, stage_of = {}, {}
    for i, block in enumerate(blocks):
        sid = f"raw_{i}"
        devices = tuple(sorted(block["devices"]))
        if any(name not in by or name in stage_of for name in devices):
            report["decline_reason"] = "invalid_or_overlapping_raw_stage_membership"
            return ()
        units[sid] = SimpleNamespace(devices=devices, role=block["role"])
        stage_of.update({name: sid for name in devices})
    raw = SimpleNamespace(c=c, rm=rm, by=by, h=SimpleNamespace(units=units, stage_of=stage_of))
    rails = set(rm.supply) | set(rm.ground)
    it = Intent(port_roles=_rule_port_roles(c, rm))
    _refine_roles_r5(c, it, rails, glyph_out=glyph_out)
    evidence = {}
    anchor = _single_ended_gain_stage(raw, it.port_roles, rails, evidence, complete_core=True)
    report["raw_blocks"] = [{"role": u.role, "devices": list(u.devices)} for u in units.values()]
    report["proof"] = evidence
    if not anchor:
        report["decline_reason"] = evidence["decline_reason"]
        return ()
    stage, _ = anchor
    core = frozenset(name for name in units[stage].devices if by[name].kind != "cap")
    report.update(keep_core=sorted(core), raw_output_members=list(units[stage].devices))
    return (core,)


def rule_intent(ctx, conventions: str = "r4", *, infer_undeclared_terminal_stage=False,
                single_ended_gain_stage=False) -> Intent:
    """LLM-free intent from the production analysis context (probe.m3.context.Ctx):
    rails = RoleMap; port roles from names (round-2 port regex); groups = I6 stages; pairs = the default PairSet;
    axis groups = stages holding pairs that share a non-rail net (union-find); vertical relations inside an axis group
    by mean current-flow row (upper stage above); bias/reference stages left of the core; differential ports on
    opposite sides (name order), single inputs left, single outputs right; clock nets with >= 2 pins as labels."""
    from n2s.recognize_legacy import classify_port
    c, h = ctx.c, ctx.h
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    it = Intent(source="rules", supply=sorted(ctx.rm.supply), ground=sorted(ctx.rm.ground))
    ports = [p.name for p in getattr(c.interface, "ports", []) or []] or sorted(c.nets())
    it.port_roles = _rule_port_roles(c, ctx.rm)
    for sid in h.stage_ids:
        u = h.units[sid]
        it.groups.append({"id": sid, "name": u.role, "devices": list(u.devices)})
    pairs = sorted(tuple(sorted(p)) for p in ctx.pairs0.all_pairs())
    it.pairs = [list(p) for p in pairs]
    stage_of = h.stage_of
    paired = {}
    for a, b in pairs:
        for d in (a, b):
            if d in stage_of:
                paired.setdefault(stage_of[d], 0)
                paired[stage_of[d]] += 1
    parent = {s: s for s in paired}

    def find(s):
        while parent[s] != s:
            parent[s] = parent[parent[s]]
            s = parent[s]
        return s
    nets_of = {s: {n for d in h.units[s].devices for n in ctx.by[d].pins.values() if n not in rails} for s in paired}
    ss = sorted(paired)
    for i, s in enumerate(ss):
        for t in ss[i + 1:]:
            if nets_of[s] & nets_of[t]:
                parent[find(s)] = find(t)
    comps = {}
    for s in ss:
        comps.setdefault(find(s), []).append(s)
    it.axis_groups = [sorted(v) for v in comps.values()]
    # round 7 (R2, flag replicas): parallel replica cells (n2s.mirror_pairs.replica_cells) share their port nets but are
    # drawn side by side, one axis each: every replica but the first leaves its axis group (the first keeps the group's
    # other stages, e.g. the shared loads above it)
    reps = [s for s in (getattr(ctx, "_r7_replicas", None) or []) if s in h.units]
    if reps:
        new_ag = []
        for ag in it.axis_groups:
            rs = [s for s in reps if s in ag]
            if not rs:
                new_ag.append(ag)
                continue
            new_ag.append(sorted([s for s in ag if s not in rs] + [rs[0]]))
            new_ag += [[s] for s in rs[1:]]
        it.axis_groups = new_ag
        it.repairs.append("r7: replica cells side by side, one axis each: " + ", ".join(reps))
    from n2s.place import analyze_devices
    with ctx.rails_ctx():
        infos, lvl = analyze_devices(c)

    def mean_row(s):
        """Mean current-flow level of the stage's upper nets (supply 0, growing downward)."""
        lv = [lvl[infos[d].upper] for d in h.units[s].devices
              if d in infos and infos[d].upper in lvl]
        return sum(lv) / len(lv) if lv else 0.0
    flow_up = None
    if conventions == "r5":
        # round 5 (official drawings): stages that share a symmetry axis are stacked in signal-flow order; the flow
        # runs away from the input pair's rail: NMOS input pair -> later stages above, PMOS input pair -> below
        ins = [d for d in c.devices if d.kind in ("nmos", "pmos")
               and classify_port(d.pins.get("g", "")) == "in" and d.pins.get("g") in it.port_roles]
        pol = {d.kind for d in ins}
        if len(pol) == 1:
            flow_up = pol == {"nmos"}
    rank = {"input": 0, "gain": 1, "output": 2}
    side_out = []
    terminal_anchor = None
    if infer_undeclared_terminal_stage:
        report = {"requested": True, "applied": False, "layout_only": True, "decline_reason": None}
        ctx._r7_terminal_stage_report = report
        if (conventions == "r5" and getattr(ctx, "_r7_latchside", False)
                and getattr(ctx, "_r7_sidesplit", False)):
            terminal_anchor = _undeclared_terminal_stage(ctx, rails, report)
        else:
            report["decline_reason"] = "requires_r5_latchside_sidesplit"
    if conventions == "r5":
        # review 2 (official drawings): a stage that ends in the ONE single-ended output is drawn to the right of the
        # differential stages that drive it (two-stage amplifiers, the unclocked comparator), not stacked on their
        # axis; a stage with differential outputs (a latch) stays on the shared axis (DTSA, high-speed comparator)
        outs = [n for n in ports if classify_port(n) == "out" and n not in rails]
        if terminal_anchor:
            outs = [terminal_anchor[0]]
        if len(outs) == 1:
            drv = {h.stage_of.get(d.name) for d in c.devices if outs[0] in (d.pins.get("d"), d.pins.get("s"))} - {None}
            def own_input_pair(st, others):
                """the stage holds a differential input pair of its own: two MOS of one kind with a common non-rail
                source (tail) whose gates are two different nets driven by the other stages' drains / sources"""
                driven = {ctx.by[d].pins.get(r) for o in others for d in h.units[o].devices for r in ("d", "s")}
                mos = [ctx.by[d] for d in h.units[st].devices if ctx.by[d].kind in ("nmos", "pmos")]
                for i, a in enumerate(mos):
                    for b in mos[i + 1:]:
                        if (a.kind == b.kind and a.pins.get("s") == b.pins.get("s") and a.pins.get("s") not in rails
                                and a.pins.get("g") != b.pins.get("g") and {a.pins.get("g"), b.pins.get("g")} <= driven):
                            return True
                return False
            for ag in it.axis_groups:
                so = [x for x in ag if x in drv]
                if (len(so) == 1 and len(ag) >= 2 and h.units[so[0]].role != "input"
                        and own_input_pair(so[0], [x for x in ag if x != so[0]])):
                    ag.remove(so[0])
                    side_out.append(so[0])
            it.axis_groups = [ag for ag in it.axis_groups if ag] + [[x] for x in side_out]
            if terminal_anchor and terminal_anchor[1] in side_out:
                report["applied"] = True
            elif terminal_anchor:
                report["decline_reason"] = "terminal_stage_not_in_existing_side_out_axis"
                terminal_anchor = None
    def buffer_stage(st):
        """round 5 (review 2): a stage made only of CMOS inverters (complementary MOS sharing gate and drain), two or
        more: per-half output buffers. The official drawings put each beside its half (left / right edge, at the
        height of the node it buffers), never stacked above the core."""
        devs = [ctx.by[d] for d in h.units[st].devices]
        if len(devs) < 4 or any(d.kind not in ("nmos", "pmos") for d in devs):
            return False
        for d in devs:
            if not any(e is not d and {e.kind, d.kind} == {"nmos", "pmos"} and e.pins.get("g") == d.pins.get("g")
                       and e.pins.get("d") == d.pins.get("d") for e in devs):
                return False
        return True
    latch_side = []                             # round 7 (latch-side, flag latchside): [(latch stage, driver stage)]
    for ag in it.axis_groups:
        srt = sorted(ag, key=lambda s: (mean_row(s), s))
        roles = [rank.get(h.units[s].role) for s in ag]
        if flow_up is not None and None not in roles and len(set(roles)) == len(roles):
            srt = sorted(ag, key=lambda s: rank[h.units[s].role], reverse=flow_up)
        if conventions == "r5":
            srt = [s for s in srt if not buffer_stage(s)]
        for a, b in zip(srt, srt[1:]):
            # round 7 (latch-side, comparator rule D): a latch fed only through mirror copies of the other stage's
            # diode loads is drawn right of that stage on its own axis (below), never above it by the flow rule
            ld = latch_fed_by_mirrors(ctx, a, b, rails) if getattr(ctx, "_r7_latchside", False) else None
            if ld is not None:
                latch_side.append(ld)
                continue
            if getattr(ctx, "_r7_loadmirror", False) and _load_mirror_linked(ctx, h.units[a].devices,
                                                                              h.units[b].devices):
                it.repairs.append(f"r7: {a} / {b} joined by a load mirror: side by side, not stacked")
                continue
            it.relations.append([a, "above", b])
    for latch, drv in latch_side:               # round 7 (latch-side): own axis group, right of its driver
        for ag in it.axis_groups:
            if latch in ag and len(ag) > 1:
                ag.remove(latch)
                it.axis_groups.append([latch])
                break
        it.relations.append([latch, "right_of", drv])
        it.repairs.append(f"r7: {latch} (a latch fed through mirror copies of {drv}'s diode loads) right of {drv}, "
                          f"own axis")
    for a, b in zip(reps, reps[1:]):             # round 7 (R2): replica cells left to right in drawing order
        it.relations.append([a, "left_of", b])
    # round 7 (rf R7): the auxiliary block of inert devices (role 'aux', flag gatenet only) is no core stage
    core = [s for s in h.stage_ids if h.units[s].role not in ("bias", "reference", "aux")]
    if reps:                                    # round 7 (R2): the bias / reference block left of the first replica
        core = reps[:1] + [s for s in core if s != reps[0]]
    for s in h.stage_ids:
        if h.units[s].role in ("bias", "reference") and core:
            it.relations.append([s, "left_of", core[0]])
    for so in side_out:                 # the single-ended output stage right of the stages driving it
        nets_so = {n for d in h.units[so].devices for n in ctx.by[d].pins.values() if n not in rails}
        for s in h.stage_ids:
            if s != so and s in core and nets_so & {n for d in h.units[s].devices for n in ctx.by[d].pins.values()}:
                it.relations.append([so, "right_of", s])
    if latch_side:
        # round 7 (latch-side): the stages drawn beside their drivers, as (right, left) - the mirror-fed latch and the
        # side-out stages - for the selection of the convention drawing (DesignerPool.stages_beside)
        ctx._r7_side_stages = list(latch_side) + [(r[0], r[2]) for r in it.relations
                                                  if r[1] == "right_of" and r[0] in side_out]
    sig_in = sorted(n for n, r in it.port_roles.items() if r == "signal_in")
    sig_out = sorted(n for n, r in it.port_roles.items() if r == "signal_out")
    if conventions == "r5":
        _refine_roles_r5(c, it, rails, glyph_out=getattr(ctx, "_r7_glyphio", False))   # round 7 (flag glyphio)
    if single_ended_gain_stage:
        gain_report = {"requested": True, "applied": False, "layout_only": True, "decline_reason": None}
        ctx._r7_gain_stage_report = gain_report
        preservation = getattr(ctx, "_r7_complete_gain_stage_report", None)
        gain_anchor = _single_ended_gain_stage(
            ctx, it.port_roles, rails, gain_report,
            complete_core=bool(preservation and preservation["applied"])) if conventions == "r5" else None
        if gain_anchor and preservation and preservation["applied"]:
            actual = sorted(h.units[gain_anchor[0]].devices)
            if actual != preservation["raw_output_members"]:
                gain_report["decline_reason"] = "preserved_output_members_changed"
                gain_anchor = None
        if conventions != "r5":
            gain_report["decline_reason"] = "requires_r5"
        if gain_anchor:
            output_stage, driver_stage = gain_anchor
            if not any(output_stage in ag for ag in it.axis_groups):
                it.axis_groups.append([output_stage])
            relation = [output_stage, "right_of", driver_stage]
            if relation not in it.relations:
                it.relations.append(relation)
            ctx._r7_side_stages = list(dict.fromkeys(list(getattr(ctx, "_r7_side_stages", [])) + [gain_anchor]))
            gain_report["applied"] = True
            it.repairs.append(f"a106: compensated common-source stage {output_stage} right of {driver_stage}")
    r5 = _port_sides_r5(c, it, rails) if conventions == "r5" else None
    if r5:
        it.port_sides.update(r5)
    else:
        for group, single in ((sig_in, "left"), (sig_out, "right")):
            if len(group) == 2:
                it.port_sides[group[0]], it.port_sides[group[1]] = "left", "right"
            else:
                for n in group:
                    it.port_sides[n] = single
    if conventions == "r5" and getattr(ctx, "_r7_glyphio", False):
        # round 7 (flag glyphio): an output driven only by a gate glyph leaves on its side (right) when no other rule
        # gave it one (the clock generator's four outputs A-D, beyond the two-output rule of _port_sides_r5)
        from .cell_symbols import glyph_driven
        for n in sorted(glyph_driven(c)):
            if it.port_roles.get(n) == "signal_out" and n not in it.port_sides:
                it.port_sides[n] = "right"
    pins = {}
    for d in c.devices:
        for n in d.pins.values():
            pins[n] = pins.get(n, 0) + 1
    it.label_nets = sorted(n for n, r in it.port_roles.items() if r == "clock" and pins.get(n, 0) >= 2)
    if conventions == "r5":
        _sc_conventions(c, it, rails)
        _logic_block_conventions(c, it, rails)
        if getattr(ctx, "_r7_converge", False):         # round 7 (flag converge): candidate convention (gate pending)
            converging_paths(ctx, it, rails)
        if getattr(ctx, "_r7_biasnames", False) and it.pair_axis != "horizontal":
            # round 7 (flag biasnames): after the template conventions (a switched-capacitor template places the whole
            # network; a logic block's split nets are kept)
            _bias_name_conventions(ctx, it, rails, core)
    if side_out and getattr(ctx, "_r7_sidesplit", False):
        # round 7 (latch-side, flag sidesplit; the official unclocked comparator joins its output buffer to the latch
        # by the labels Vop / Von): a side-out stage (drawn right of its drivers on its own axis, above) is joined to
        # them by name - the non-port, non-rail nets it shares with a driving core stage are split nets (each block
        # wired inside and named once). ctx._r7_split_far = {net: the side-out stage's devices} for the placement.
        joins = {}
        for so in side_out:
            far = frozenset(h.units[so].devices)
            nets_so = {n for d in far for n in ctx.by[d].pins.values() if n not in rails}
            for s in h.stage_ids:
                if s != so and s in core:
                    for n in nets_so & {n for d in h.units[s].devices for n in ctx.by[d].pins.values()}:
                        inferred_cut = terminal_anchor and so == terminal_anchor[1] and n in terminal_anchor[2]
                        if (n not in it.port_roles or inferred_cut) and n not in it.label_nets:
                            joins[n] = far
        if joins:
            it.split_nets = sorted(set(it.split_nets) | set(joins))
            ctx._r7_split_far = joins
            it.repairs.append("r7: side-out stage joined to its driver by name: " + ", ".join(sorted(joins)))
    return it


def _reads_drives(d, gio):
    """Round 7: (nets the device reads, nets it drives) - a transistor reads its gate / base and drives its channel
    ends, a gate glyph reads its inputs and drives its output (n2s.cell_symbols.gate_pins); other devices neither."""
    if d.kind in ("nmos", "pmos"):
        return {d.pins.get("g")} - {None}, {d.pins.get("d"), d.pins.get("s")} - {None}
    if d.kind in ("npn", "pnp"):
        return {d.pins.get("b")} - {None}, {d.pins.get("c"), d.pins.get("e")} - {None}
    if d.name in gio:
        ins, outs, _ = gio[d.name]
        return {d.pins.get(r) for r in ins} - {None}, {d.pins.get(r) for r in outs} - {None}
    return set(), set()


def _undeclared_convergence_anchors(c, it, rails, gio, rd, readers, drivers, report):
    """Conservative layout anchors; never writes the circuit or its interface."""
    def decline(reason):
        report["decline_reason"] = reason
        return None
    if c.interface.source != "inferred" or c.interface.ports:
        return decline("requires_inferred_empty_interface")
    on = {}
    for d in c.devices:
        for role, net in d.pins.items():
            on.setdefault(net, []).append((d, role))
    def read_pin(d, role):
        return ((d.kind in ("nmos", "pmos") and role == "g") or
                (d.kind in ("npn", "pnp") and role == "b") or
                (d.name in gio and role in gio[d.name][0]))
    ins = [n for n, pins in on.items() if n not in rails and n in readers and n not in drivers
           and it.port_roles.get(n) not in ("clock", "bias", "supply", "ground", "signal_out")
           and all(read_pin(d, r) for d, r in pins)]
    report["input_candidates"] = sorted(ins)
    if len(ins) != 2:
        return decline("requires_exactly_two_read_only_controls")
    outs = []
    for n, pins in on.items():
        if n in rails or readers.get(n):
            continue
        active = [(d, r) for d, r in pins if d.kind != "cap"]
        if len(active) != 2 or {d.kind for d, _ in active} != {"pmos", "nmos"}:
            continue
        if not all(r == "d" for _, r in active):
            continue
        loads = [d for d, _ in pins if d.kind == "cap"]
        if any(len(d.pins) != 2 or not any(x in rails for x in d.pins.values()) for d in loads):
            continue
        outs.append((n, {d.kind: d.name for d, _ in active}))
    report["output_candidates"] = sorted(n for n, _ in outs)
    if len(outs) != 1:
        return decline("requires_unique_complementary_drain_sink")
    output, output_devices = outs[0]
    reach = {}
    for n in ins:
        seen, todo = set(readers[n]), list(readers[n])
        while todo:
            x = todo.pop()
            for net in rd[x][1] - set(rails) - {output}:
                for y in readers.get(net, ()):
                    if y not in seen:
                        seen.add(y)
                        todo.append(y)
        reach[n] = seen
    report["reachability"] = {n: sorted(ds) for n, ds in reach.items()}
    ordered = []
    for polarity in ("pmos", "nmos"):
        target = output_devices[polarity]
        matches = [n for n in ins if set(output_devices.values()) & reach[n] == {target}]
        if len(matches) != 1:
            return decline("ambiguous_output_device_reachability")
        ordered.append(matches[0])
    if len(set(ordered)) != 2:
        return decline("controls_do_not_drive_distinct_output_devices")
    report.update(anchors={"inputs_left_to_right": ordered, "output": output,
                           "output_devices": output_devices},
                  incidences={n: [{"device": d.name, "kind": d.kind, "role": r} for d, r in on[n]]
                              for n in ordered + [output]})
    return ordered, [output]


def converging_paths(ctx, it, rails, *, infer_undeclared=False):
    """Round 7 (official ALIGN charge pump): two input paths converging on one output stage. Exactly two input ports
    (not rails, clocks or biases; every pin on the net only reads it - transistor gates, gate-glyph inputs) and one
    signal output driven by one stage (the sink); stage s -> t when s drives a net t reads; cone(p) = the stages
    reachable from the stages reading p. When both cones reach the sink and, without it, are non-empty and disjoint,
    the sink is drawn in the centre: the first declared input's path from the left edge, ordered by depth, the second
    path from the right edge, mirrored so that its signal runs right to left (it.flow_rtl); the inputs get the left /
    right sides, the output loses its 'single output right' side. Relations among these stages are replaced by the
    left-to-right chain. Also records, on ctx, the sink's device sides (devices reading path A / path B nets) for the
    leaf precedence of the 'converge' arrangement, and that gate glyphs face the devices they drive (place.orient).
    With infer_undeclared=True, an inferred empty interface may supply topology-only layout anchors;
    these are recorded on ctx._r7_convergence_report and never become circuit ports.
    Returns True when the convention applies (no change otherwise)."""
    from .cell_symbols import gate_pins
    c, h = ctx.c, ctx.h
    ctx._r7_converge_sink, ctx._r7_glyph_face = None, False      # set again below when the convention applies
    gio = gate_pins(c)
    rd = {d.name: _reads_drives(d, gio) for d in c.devices}
    readers, drivers = {}, {}
    for d in c.devices:
        r_, w_ = rd[d.name]
        for n in r_:
            readers.setdefault(n, set()).add(d.name)
        for n in w_:
            drivers.setdefault(n, set()).add(d.name)
    report = None
    if infer_undeclared:
        report = {"requested": True, "applied": False, "layout_only": True, "decline_reason": None}
        ctx._r7_convergence_report = report
    ports = [p.name for p in getattr(c.interface, "ports", []) or []]
    ins = []
    for n in ports:
        if n in rails or it.port_roles.get(n) in ("supply", "ground", "clock", "bias", "signal_out"):
            continue
        pins = [(d, r) for d in c.devices for r, x in d.pins.items() if x == n]
        if pins and n in readers and n not in drivers and len(readers[n]) == len(pins):
            ins.append(n)
    outs = [n for n in ports if it.port_roles.get(n) == "signal_out"]
    if infer_undeclared and not ports and c.interface.source == "inferred":
        anchors = _undeclared_convergence_anchors(c, it, rails, gio, rd, readers, drivers, report)
        if anchors is None:
            return False
        ins, outs = anchors
    if len(ins) != 2 or len(outs) != 1:
        if report is not None:
            report["decline_reason"] = "requires_two_inputs_one_output_or_inferred_empty_interface"
        return False
    stage = h.stage_of
    sink = {stage.get(x) for x in drivers.get(outs[0], ())} - {None}
    if len(sink) != 1:
        if report is not None:
            report["decline_reason"] = "output_drivers_not_one_stage"
        return False
    sink = sink.pop()
    succ = {s: set() for s in h.stage_ids}
    for n, ws in drivers.items():
        if n in rails:
            continue
        for w in ws:
            for r in readers.get(n, ()):
                a, b = stage.get(w), stage.get(r)
                if a is not None and b is not None and a != b:
                    succ[a].add(b)

    def cone(p):
        start = {stage.get(r) for r in readers.get(p, ())} - {None}
        seen, todo = set(start), list(start)
        while todo:
            s = todo.pop()
            for t in succ[s]:
                if t not in seen:
                    seen.add(t)
                    todo.append(t)
        return seen
    ca, cb = cone(ins[0]), cone(ins[1])
    if report is not None:
        report.update(cones={ins[0]: sorted(ca), ins[1]: sorted(cb)}, sink=sink)
    if sink not in ca or sink not in cb:
        if report is not None:
            report["decline_reason"] = "both_cones_must_reach_sink"
        return False
    pa, pb = ca - {sink}, cb - {sink}
    if not pa or not pb or pa & pb:
        if report is not None:
            report["decline_reason"] = "non_sink_cones_empty_or_intersect"
        return False

    def depth(path):
        """stages of a path by their longest distance from the input inside the path (a stage that reads the input
        and is also fed by another stage of the path comes after it; cycles cut by the iteration cap)"""
        dep = {s: 0 for s in path}
        for _ in range(len(path)):
            for s in sorted(path, key=h.stage_ids.index):
                for t in succ[s]:
                    if t in path and dep[t] < dep[s] + 1 and dep[s] + 1 < len(path):
                        dep[t] = dep[s] + 1
        return sorted(path, key=lambda s: (dep[s], h.stage_ids.index(s)))
    oa, ob = depth(pa), depth(pb)
    chain = oa + [sink] + ob[::-1]
    members = set(chain)
    it.relations = [r for r in it.relations if not (r[0] in members and r[2] in members)]
    it.relations += [[x, "left_of", y] for x, y in zip(chain, chain[1:])]
    it.flow_rtl = list(ob)
    it.port_sides[ins[0]], it.port_sides[ins[1]] = "left", "right"
    it.port_sides.pop(outs[0], None)
    # the sink's devices: those reading nets of path A (or, through the sink, A-side devices) left of those of path B
    da = {x for s in pa for x in h.units[s].devices}
    db = {x for s in pb for x in h.units[s].devices}
    sdev = [x for x in h.units[sink].devices]
    side = {}
    for x in sdev:
        reads = rd[x][0]
        fa = ins[0] in reads or any(drivers.get(n, set()) & da for n in reads)
        fb = ins[1] in reads or any(drivers.get(n, set()) & db for n in reads)
        if fa != fb:
            side[x] = "A" if fa else "B"
    for _ in range(len(sdev)):
        for x in sdev:
            if x in side:
                continue
            via = {side[y] for n in rd[x][0] for y in drivers.get(n, ()) if y in side}
            if len(via) == 1:
                side[x] = via.pop()
    left = tuple(sorted(x for x, v in side.items() if v == "A"))
    right = tuple(sorted(x for x, v in side.items() if v == "B"))
    ctx._r7_converge_sink = (tuple(sorted(sdev)), left, right) if left and right else None
    ctx._r7_glyph_face = True
    if report is not None:
        report.update(applied=True, decline_reason=None)
    it.repairs.append(f"r7: converging paths {ins[0]} -> {' / '.join(oa)} | {sink} | {' / '.join(ob[::-1])} <- {ins[1]}")
    return True


def _logic_block_conventions(c, it, rails):
    """Round 6 (the official ALIGN clocked comparator, both drawings; n2s.logic_template.block_beside): a network of
    gate glyphs driven by a transistor core is drawn as its own block beside the core, joined to it by name - the nets
    between the block and the core are 'split nets' (wired inside each block, a label on each side)."""
    from .logic_template import glyph_gates
    gates = glyph_gates(c)
    if gates is None:
        return
    gate_nets = {n for d in c.devices if d.name in gates for n in d.pins.values()}
    core_nets = {n for d in c.devices if d.name not in gates and d.pins for n in d.pins.values()}
    it.split_nets = sorted(gate_nets & core_nets - set(rails) - {"0"})
    it.repairs.append("r6: logic gates drawn as a block beside the core, joined by name: " + ", ".join(it.split_nets))


def channel_terminals(c) -> dict:
    """Round 7 (bias package): {net: [(device, pin role), ...]} without bulk pins."""
    on = {}
    for e in c.devices:
        for r, m in e.pins.items():
            if r != "b":
                on.setdefault(m, []).append((e, r))
    return on


def split_chain(on, rails, d) -> list:
    """Round 7 (bias package): d and the split-transistor partners below it - each next device has its drain on the
    previous one's source, that node touches nothing else (bulk pins aside), same kind and gate (ALIGN's Mx / Mxs)."""
    out, x = [d], d
    while True:
        sn = x.pins.get("s")
        if sn is None or sn in rails:
            return out
        nxt = [e for e, r in on.get(sn, []) if e is not x and r == "d" and e.kind == x.kind
               and e.pins.get("g") == x.pins.get("g") and e not in out]
        if len(on.get(sn, [])) != 2 or len(nxt) != 1:
            return out
        x = nxt[0]
        out.append(x)


def eff_source(on, rails, d):
    """Round 7 (bias package): the source net of d's split-transistor chain (`split_chain`): a current-mirror output
    shares its reference's effective source even when both are drawn as split transistors."""
    return split_chain(on, rails, d)[-1].pins.get("s")


def bias_split_nets(ctx) -> dict:
    """Round 7 (flag biasnames; official drawings: the stacked telescopic OTA's Vbiasp / Vbiasn, the cascode current-
    mirror OTA's vbiasn / vbiasp): {net: (generator stage, its devices)} - a bias voltage generated inside the netlist
    and distributed by name. (A) The net is the drain = gate node of a diode-connected MOS of a bias-role stage (not a
    rail); every terminal on it outside that stage is a MOS gate - at least one - and none of them belongs to a current-
    mirror output of the diode (same effective source through split-transistor partners). Mirror lines stay wired, as
    every official drawing draws them. (B) The net is the drain of a bias-stage MOS that is no diode, and outside the
    stage it feeds a diode-connected generator: the drain = gate of at least one MOS there, the gates of those diodes'
    split partners, and other MOS gates that are no mirror output of those diodes."""
    c, h = ctx.c, ctx.h
    rails = set(ctx.rm.supply) | set(ctx.rm.ground) | {"0"}
    on = channel_terminals(c)
    mos = ("nmos", "pmos")
    out = {}
    for s in h.stage_ids:
        u = h.units[s]
        if u.role != "bias":
            continue
        mine = set(u.devices)
        for x in u.devices:
            d = ctx.by[x]
            n = d.pins.get("d")
            if d.kind not in mos or n is None or n in rails or n in out:
                continue
            outside = [(e, r) for e in c.devices if e.name not in mine for r, m in e.pins.items() if m == n]
            if not outside:
                continue
            if n == d.pins.get("g"):                                      # (A) a diode of the bias stage
                src = eff_source(on, rails, d)
                if all(e.kind in mos and r == "g" and eff_source(on, rails, e) != src for e, r in outside):
                    out[n] = (s, frozenset(mine))
                continue
            diodes = [e for e, r in outside if r == "d" and e.kind in mos and e.pins.get("g") == n]   # (B)
            if not diodes:
                continue
            own = {y.name for e in diodes for y in split_chain(on, rails, e)}
            srcs = {eff_source(on, rails, e) for e in diodes}
            if all((e.name in own and r in ("d", "g")) or
                   (e.kind in mos and r == "g" and e.name not in own and eff_source(on, rails, e) not in srcs)
                   for e, r in outside):
                out[n] = (s, frozenset(mine))
    return out


def bias_copies(c, blocks, rails) -> list:
    """Round 7 (flag biascopy; official stacked telescopic OTA: m17 / m17s, the copy of the bias mirror m16 / m16s that
    feeds the core's Vbiasn diode stack, is drawn beside m16 in the bias area): [(devices, from block, to block), ...]
    over blocks = [{"role", "devices"}, ...]. A current-mirror output X of a bias block's diode reference R (same kind,
    gate = R's drain = gate node, same effective source through split-transistor partners) that sits in another block
    and whose drain node feeds a diode-connected generator there (every other terminal on the node is a MOS gate, at
    least one MOS has its drain and gate on it) moves to R's block with its split-transistor partners."""
    rails = set(rails) | {"0"}
    on = channel_terminals(c)
    mos = ("nmos", "pmos")
    where = {d: i for i, b in enumerate(blocks) for d in b["devices"]}
    by = {d.name: d for d in c.devices}
    out, moved = [], set()
    for i, b in enumerate(blocks):
        if b.get("role") != "bias":
            continue
        for rn in sorted(b["devices"]):
            R = by[rn]
            n = R.pins.get("d")
            if R.kind not in mos or n is None or n != R.pins.get("g") or n in rails:
                continue
            src = eff_source(on, rails, R)
            for X in sorted((e for e in c.devices if e.kind == R.kind and e.pins.get("g") == n), key=lambda e: e.name):
                if where.get(X.name) in (None, i) or X.name in moved or eff_source(on, rails, X) != src:
                    continue
                m = X.pins.get("d")
                if m is None or m in rails or m == n:
                    continue
                others = [(e, r) for e, r in on.get(m, []) if e is not X]
                if not any(r == "d" and e.kind in mos and e.pins.get("g") == m for e, r in others):
                    continue
                if not all(e.kind in mos and (r == "g" or (r == "d" and e.pins.get("g") == m)) for e, r in others):
                    continue
                chain = split_chain(on, rails, X)
                if any(where.get(y.name) != where[X.name] for y in chain):
                    continue
                names = tuple(sorted(y.name for y in chain))
                moved |= set(names)
                out.append((names, where[X.name], i))
    return out


def _bias_name_conventions(ctx, it, rails, core):
    """Round 7 (flag biasnames): the bias voltages of `bias_split_nets` are split nets drawn as two wired pieces - the
    generator's and the gate bar(s) in the core - each named once (it.bias_nets; realize Placement.split_named). A
    generator stage that shares no other non-rail net with the rest of the circuit is a detached sub-drawing: it is
    drawn below the core (official cascode current-mirror OTA) instead of left of it. Sets ctx._r7_bias_split =
    {net: devices of the generator stage} for the placement."""
    split = bias_split_nets(ctx)
    ctx._r7_bias_split = {n: devs for n, (_, devs) in split.items()}
    if not split:
        return
    it.split_nets = sorted(set(it.split_nets) | set(split))
    it.bias_nets = sorted(split)
    rails = set(rails) | {"0"}
    for s in sorted({st for st, _ in split.values()}):
        mine = set(ctx.h.units[s].devices)
        shared = {n for x in mine for n in ctx.by[x].pins.values() if n not in rails
                  and any(e.name not in mine and n in e.pins.values() for e in ctx.c.devices)}
        if core and shared and shared <= set(split) and s not in core:
            it.relations = [r for r in it.relations if not (r[0] == s and r[1] == "left_of")]
            it.relations.append([s, "below", core[0]])
            it.repairs.append(f"r7: bias generator {s} joined to the core by name only: drawn below it")
    it.repairs.append("r7: bias voltages joined by name: " + ", ".join(it.bias_nets))


def _load_mirror_linked(ctx, da, db) -> bool:
    """Round 7 (official drawings: two stages of one differential path joined by a load current mirror are drawn side
    by side at the same heights, output branches outside the reference branches): x in one stage, y in the other, one
    MOS kind, same gate and source nets, and x or y a reference - diode-connected, or a cascoded diode (its gate is the
    drain of a same-kind device whose source is its own drain)."""
    by = ctx.by

    def is_ref(d):
        if d.pins.get("d") == d.pins.get("g"):
            return True
        return any(e is not d and e.kind == d.kind and e.pins.get("d") == d.pins.get("g")
                   and e.pins.get("s") == d.pins.get("d") for e in ctx.c.devices)
    A = [by[x] for x in da if by[x].kind in ("nmos", "pmos")]
    B = [by[y] for y in db if by[y].kind in ("nmos", "pmos")]
    for x in A:
        for y in B:
            if (x.kind == y.kind and x.pins.get("g") == y.pins.get("g") and x.pins.get("s") == y.pins.get("s")
                    and (is_ref(x) or is_ref(y))):
                return True
    return False


def _mirror_ref(c, d) -> bool:
    """Round 7: a current-mirror reference - diode-connected, or a cascoded diode (its gate is the drain of a same-kind
    device whose source is its own drain), as in `_load_mirror_linked`."""
    if d.pins.get("d") == d.pins.get("g"):
        return True
    return any(e is not d and e.kind == d.kind and e.pins.get("d") == d.pins.get("g")
               and e.pins.get("s") == d.pins.get("d") for e in c.devices)


def latch_fed_by_mirrors(ctx, a, b, rails):
    """Round 7 (latch-side, comparator rule D; the official unclocked comparator draws its decision latch right of the
    preamplifier, on its own axis, the mirror copies face to face with their diodes): (latch, driver) when one of the
    two stages holds a cross-coupled pair (two MOS, each gate on the other's drain / source node, not a rail) and gets
    its inputs from the other stage only through current-mirror copies of that stage's loads - every non-rail net the
    two stages share is the gate net of a mirror whose reference (`_mirror_ref`) lies in the driver and whose copy
    (same kind, gate and source) lies in the latch stage. Else None. From the netlist and the stage partition only."""
    h, by = ctx.h, ctx.by

    def nets(s):
        return {n for d in h.units[s].devices for n in by[d].pins.values() if n not in rails}

    def mos(s):
        return [by[d] for d in h.units[s].devices if by[d].kind in ("nmos", "pmos")]

    def latch_pair(s):
        ms = mos(s)
        for i, x in enumerate(ms):
            for y in ms[i + 1:]:
                gx, gy = x.pins.get("g"), y.pins.get("g")
                if (gx is not None and gy is not None and gx not in rails and gy not in rails
                        and gx in (y.pins.get("d"), y.pins.get("s")) and gy in (x.pins.get("d"), x.pins.get("s"))):
                    return True
        return False
    shared = nets(a) & nets(b)
    if not shared:
        return None
    for latch, drv in ((a, b), (b, a)):
        if not latch_pair(latch):
            continue
        gates = {x.pins.get("g") for x in mos(latch) for r in mos(drv)
                 if x.kind == r.kind and x.pins.get("g") == r.pins.get("g") and x.pins.get("s") == r.pins.get("s")
                 and _mirror_ref(ctx.c, r) and not _mirror_ref(ctx.c, x)}
        if shared <= gates:
            return latch, drv
    return None


def series_stacks(ctx) -> list:
    """Round 7: [[upper, lower], ...] - two devices sharing a private series node (exactly one has its lower terminal
    there and exactly one other its upper terminal; the condition of the leaf placement's stack term)."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    above, below = {}, {}
    for nm, inf in ctx.infos.items():
        if inf.upper is not None and inf.vertical:
            below.setdefault(inf.upper, []).append(nm)
            above.setdefault(inf.lower, []).append(nm)
    out = []
    for net in sorted(above):
        if is_ground(net) or is_supply(net):
            continue
        t, b = above[net], below.get(net, [])
        if len(t) == 1 and len(b) == 1 and t[0] != b[0]:
            out.append([t[0], b[0]])
    return out


def cross_half_gate_nets(ctx) -> list:
    """Round 7 (rf R6, flag splitlabels; official drawings: an LO phase of a commutating quad, an injection gate split
    across the two tank halves are drawn as open labelled gate stubs): [net, ...] - a non-rail gate net that no
    transistor channel drives, on the gates of exactly two MOS that are not mirror partners of each other, each a
    member of a mirror pair of the context, whose drains are the two nodes of one differential pair (detect's net
    map swaps them)."""
    from .mirror_pairs import context_refuse, detect
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    det = detect(ctx.c, rails, getattr(ctx, "_r5_roles", None), r7=getattr(ctx, "_r7_pairs", False),
                 refuse=context_refuse(ctx))
    sigma = det["sigma"]
    pairs = {tuple(sorted(p)) for p in ctx.pairs0.all_pairs()}
    paired = {d for p in pairs for d in p}
    driven = {n for d in ctx.c.devices for r, n in d.pins.items()
              if (d.kind in ("nmos", "pmos") and r in ("d", "s")) or (d.kind in ("npn", "pnp") and r in ("c", "e"))}
    gates = {}
    for d in ctx.c.devices:
        if d.kind in ("nmos", "pmos") and d.pins.get("g") is not None:
            gates.setdefault(d.pins["g"], []).append(d)
    out = []
    for g, ds in sorted(gates.items()):
        if len(ds) != 2 or g in rails or g in driven or g == "0":
            continue
        x, y = ds
        if tuple(sorted((x.name, y.name))) in pairs or x.name not in paired or y.name not in paired:
            continue
        dx, dy = x.pins.get("d"), y.pins.get("d")
        if dx is not None and dy is not None and dx != dy and sigma.get(dx) == dy:
            out.append(g)
    return out


def reference_mirrors(c, rails) -> list:
    """Round 7 (official drawings: the reference of a current mirror is drawn in the row of the transistors it mirrors
    into, left of them, gates facing): [[R, [outputs]], ...]. R is a diode-connected MOS (drain = gate = n, n not a
    rail) whose node n gets its current only from outside the transistor network - every other terminal on n is a MOS
    gate, a capacitor, or a two-terminal current source / resistor (no other MOS drain or source) - and n is a port or
    is fed by such a source / resistor. Its outputs are the MOS of its kind with gate n and R's source net."""
    rails = set(rails) | {"0"}
    ports = {p.name for p in getattr(getattr(c, "interface", None), "ports", []) or []}
    on = {}
    for d in c.devices:
        for role, net in d.pins.items():
            if role != "b":
                on.setdefault(net, []).append((d, role))
    out = []
    for r in sorted(c.devices, key=lambda d: d.name):
        if r.kind not in ("nmos", "pmos"):
            continue
        n = r.pins.get("d")
        if n is None or n != r.pins.get("g") or n in rails or r.pins.get("s") == n:
            continue
        fed, ok = n in ports, True
        for d, role in on.get(n, []):
            if d is r:
                continue
            if d.kind in ("nmos", "pmos"):
                if role != "g":
                    ok = False
                    break
            elif d.kind == "cap":
                continue
            elif d.kind in ("isrc", "res") and len([x for x in d.pins if x != "b"]) == 2:
                fed = True
            else:
                ok = False
                break
        if not ok or not fed:
            continue
        outs = sorted(d.name for d in c.devices if d is not r and d.kind == r.kind and d.pins.get("g") == n
                      and d.pins.get("s") == r.pins.get("s"))
        if outs:
            out.append([r.name, outs])
    return out


def _sc_conventions(c, it, rails):
    """Round 5 (review 2): a switched-capacitor network around one amplifier glyph (n2s.sc_template) is drawn with its
    halves mirrored about the HORIZONTAL axis through the amplifier, every signal input entering from the left and
    every output leaving to the right, clock phases by labels at the switch gates; the stage relations of the
    transistor-level rules do not apply (the template places the network)."""
    from .sc_template import detect, phase_label_nets
    if detect(c, rails, it.port_roles) is None:
        return
    it.pair_axis = "horizontal"
    it.relations = []
    it.axis_groups = []
    from .mirror_pairs import detect as mirror_detect
    by = {d.name: d for d in c.devices}
    it.pairs = [list(p) for p in mirror_detect(c, rails, it.port_roles)["pairs"]
                if not any(by[x].kind in ("subckt", "blackbox") for x in p)]   # the halves' mirror partners
    for n, r in it.port_roles.items():
        if r == "signal_in":
            it.port_sides[n] = "left"
        elif r == "signal_out":
            it.port_sides[n] = "right"
    it.label_nets = sorted(set(it.label_nets) | set(phase_label_nets(c)))
    it.repairs.append("r5: switched-capacitor conventions (horizontal mirror axis, inputs left, outputs right)")


__all__ = ["Intent", "validate", "apply_skills", "rule_intent", "topology_supplies", "ROLES", "RELS", "SIDES"]
