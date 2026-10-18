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
    from .netlist import is_ground, is_supply
    rails = set(it.supply) | set(it.ground) | {n for n in nets.values() if is_supply(n) or is_ground(n)}
    for x in raw.get("label_nets") or []:
        n = net(x)
        if n and n not in rails:
            it.label_nets.append(n)
    it.label_nets = sorted(set(it.label_nets))
    return it


def _halves(it: Intent, c) -> dict:
    """Two-colouring of the paired devices into the two halves of a differential path: the members of a pair are in
    opposite halves; two paired devices joined by a non-rail net that does not also reach their partners are in the
    same half (a private series or drive connection). Returns {device: 0|1} for a consistent colouring, else {}."""
    from .netlist import is_ground, is_supply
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
    for s in names:
        if s in col:
            continue
        col[s] = 0
        stack = [s]
        while stack:
            x = stack.pop()
            for y, diff in adj[x]:
                want = col[x] ^ diff
                if y not in col:
                    col[y] = want
                    stack.append(y)
                elif col[y] != want:
                    return {}
    return col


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


def rule_intent(ctx) -> Intent:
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
    for n in ports:
        if n in ctx.rm.supply:
            it.port_roles[n] = "supply"
        elif n in ctx.rm.ground:
            it.port_roles[n] = "ground"
        else:
            k = classify_port(n)
            it.port_roles[n] = {"clk": "clock", "out": "signal_out", "in": "signal_in", "bias": "bias"}.get(k, "other")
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
    from n2s.place import analyze_devices
    with ctx.rails_ctx():
        infos, lvl = analyze_devices(c)

    def mean_row(s):
        """Mean current-flow level of the stage's upper nets (supply 0, growing downward)."""
        lv = [lvl[infos[d].upper] for d in h.units[s].devices
              if d in infos and infos[d].upper in lvl]
        return sum(lv) / len(lv) if lv else 0.0
    for ag in it.axis_groups:
        srt = sorted(ag, key=lambda s: (mean_row(s), s))
        for a, b in zip(srt, srt[1:]):
            it.relations.append([a, "above", b])
    core = [s for s in h.stage_ids if h.units[s].role not in ("bias", "reference")]
    for s in h.stage_ids:
        if h.units[s].role in ("bias", "reference") and core:
            it.relations.append([s, "left_of", core[0]])
    sig_in = sorted(n for n, r in it.port_roles.items() if r == "signal_in")
    sig_out = sorted(n for n, r in it.port_roles.items() if r == "signal_out")
    for group, single in ((sig_in, "left"), (sig_out, "right")):
        if len(group) == 2:
            it.port_sides[group[0]], it.port_sides[group[1]] = "left", "right"
        else:
            for n in group:
                it.port_sides[n] = single
    pins = {}
    for d in c.devices:
        for n in d.pins.values():
            pins[n] = pins.get(n, 0) + 1
    it.label_nets = sorted(n for n, r in it.port_roles.items() if r == "clock" and pins.get(n, 0) >= 2)
    return it


__all__ = ["Intent", "validate", "apply_skills", "rule_intent", "ROLES", "RELS", "SIDES"]
