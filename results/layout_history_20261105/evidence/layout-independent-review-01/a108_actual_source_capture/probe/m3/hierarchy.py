"""Stages, arrangements, Z-src and the zero-LLM arrangement generators.  Port target: `n2s/hierarchy.py` (WP-H).

METHOD_V3 §2.2 (objects), §2.3 (`decorate`), §2.4 (Z-src and generators), §2.5 (`from_plan`).

Units. An arrangement's partition is a tuple of blocks; each block is a sorted tuple of *unit* ids.
  - Stage units `S<i>`: the I6 prototype stages after block-size control (`refine_blocks`: tiny-stage merge T_min 2,
    split above K_max 16). Every LLM block and every `part`/`rand`/`prox`/ZS/ZLO block is a union of stage units.
  - Level units `L<k>`: the devices of BFS level k (accepted pairs share the smaller level). Only ZL and ZLM use them;
    they are device-level by definition (judge 2 `J1_lvl.py`), so they also cover relation devices.
  - Relation devices: devices that the I6 prototype leaves outside every stage (capacitors bridging stages,
    `refine_blocks` 'loose'). They are owned by the parent level and placed by `place.compose` between the blocks
    they join (§2.8). A partition never needs to cover them.
Stage ids are canonical: stages are sorted by (role-free WL signature, smallest canonical device rank).
"""
from __future__ import annotations

import hashlib
import json
import random
import statistics
from collections import deque
from dataclasses import dataclass, field, replace

K_MAX = 16
T_MIN = 2
ROLE_RANK = {"bias": 0, "reference": 0, "input": 1, "gain": 2, "output": 3, "other": 4}
# round 7 (rf R7): 'aux' = the auxiliary block of inert devices (only built with flag gatenet), drawn in the bottom band
BAND_ROLES = ("bias", "reference", "aux")
PROX_MAX = 256


# --------------------------------------------------------------------------------------------- units / hierarchy
@dataclass(frozen=True)
class Unit:
    id: str
    devices: tuple            # canonical order
    role: str
    sig: tuple                # sorted WL colours (I6 dk) of the members: name-free
    n_core: int               # non-capacitor devices


@dataclass
class Hierarchy:
    units: dict                       # id -> Unit (stage units S*, later also level units L*)
    stage_ids: list                   # canonical order
    relations: tuple                  # relation devices (owned by the design level)
    stage_of: dict                    # device -> stage id (relation devices absent)
    kind_of: dict                     # device -> kind

    def devices_of(self, block) -> list:
        out = []
        for u in block:
            out.extend(self.units[u].devices)
        return out

    def n_core(self, block) -> int:
        return sum(self.units[u].n_core for u in block)

    def block_sig(self, block) -> tuple:
        return tuple(sorted(self.units[u].sig for u in block))


def _passive_cell(c, d) -> bool:
    """Round 7 (rf R7): a kept subcircuit instance whose definition holds only resistors, capacitors and inductors
    (or such cells): a resistor / capacitor network drawn as one block."""
    if d.kind != "subckt":
        return d.kind in ("res", "cap", "ind")
    name = str(getattr(d.model, "text", d.model)).lower()
    sub = next((v for k, v in (c.subckts or {}).items() if str(k).lower() == name), None)
    if sub is None or not sub.devices:
        return False
    return all(x.kind in ("res", "cap", "ind") or (x.kind == "subckt" and _passive_cell(c, x)) for x in sub.devices)


def gate_network_owners(c, rails, stage_of) -> dict:
    """Round 7 (rf R7): {device: owner stage} - a passive (or passive cell) whose non-rail nets are only gate nets that
    nothing but transistor gates and passives touch (no channel, source or active cell drives them) plus ports - an
    input coupling capacitor, a gate-bias resistor network - belongs to the stage of the transistors whose gates it
    drives (all in one stage). Only devices whose current stage (stage_of, None = loose) differs are returned."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    rails = set(rails) | {"0"}
    ports = {p.name for p in (getattr(getattr(c, "interface", None), "ports", None) or [])}
    on = {}
    for d in c.devices:
        for r, n in d.pins.items():
            on.setdefault(n, []).append((d, r))

    def ctrl(d, r):
        return (d.kind in ("nmos", "pmos") and r == "g") or (d.kind in ("npn", "pnp") and r == "b")

    def is_gate_net(n):
        if n in rails or is_ground(n) or is_supply(n):
            return False
        ts = on.get(n, [])
        if not any(ctrl(d, r) for d, r in ts):
            return False
        return all(ctrl(d, r) or (d.kind in ("res", "cap", "ind") and r in ("p", "n"))
                   or (d.kind == "subckt" and _passive_cell(c, d)) for d, r in ts)
    out = {}
    for d in c.devices:
        if not d.pins or not _passive_cell(c, d):
            continue
        nets = {n for r, n in d.pins.items() if r not in ("b", "ct")} - rails
        nets = {n for n in nets if not (is_ground(n) or is_supply(n))}
        gates = {n for n in nets if is_gate_net(n)}
        if not gates or any(n not in gates and n not in ports for n in nets):
            continue
        owners = {stage_of.get(t.name) for n in gates for t, r in on.get(n, []) if ctrl(t, r)}
        if len(owners) != 1 or None in owners:
            continue
        o = owners.pop()
        if stage_of.get(d.name) != o:
            out[d.name] = o
    return out


def inert_devices(c, rails) -> list:
    """Round 7 (rf R7): devices that carry no signal - every pin on a rail or on a non-port net that no other device
    touches (dummies, shorted decaps, dangling resistors). Empty when every device is inert (no core to keep apart)."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    rails = set(rails) | {"0"}
    ports = {p.name for p in (getattr(getattr(c, "interface", None), "ports", None) or [])}
    count = {}
    for d in c.devices:
        for n in set(d.pins.values()):
            count[n] = count.get(n, 0) + 1
    out = [d.name for d in c.devices if d.pins and all(
        n in rails or is_ground(n) or is_supply(n) or (count.get(n, 0) == 1 and n not in ports)
        for n in d.pins.values())]
    return out if len(out) < len([d for d in c.devices if d.pins]) else []


def _gate_net_blocks(c, rm, blocks, loose, kmax):
    """Round 7 (rf R7, flag gatenet): stage blocks after (a) each gate-network passive joined its gate owner's stage
    (`gate_network_owners`, when the owner stays within kmax) and (b) the inert devices (`inert_devices`) were taken
    out of their stages into one auxiliary stage (role 'aux': the bottom band, away from the core)."""
    rails = set(rm.supply) | set(rm.ground)
    kind = {d.name: d.kind for d in c.devices}
    blocks = [dict(b, devices=set(b["devices"])) for b in blocks]
    loose = list(loose)
    where = {d: i for i, b in enumerate(blocks) for d in b["devices"]}
    for d, o in sorted(gate_network_owners(c, rails, where).items()):
        tgt = blocks[o]
        if sum(1 for x in tgt["devices"] if kind[x] != "cap") + (kind[d] != "cap") > kmax:
            continue
        if d in where:
            blocks[where[d]]["devices"].discard(d)
        elif d in loose:
            loose.remove(d)
        tgt["devices"].add(d)
        where[d] = o
    inert = set(inert_devices(c, rails))
    if inert:
        for b in blocks:
            b["devices"] -= inert
        loose = [d for d in loose if d not in inert]
        aux = sorted(inert)
        core = [d for d in aux if kind[d] != "cap"]
        k = max(1, -(-len(core) // kmax))        # chunks of at most kmax non-capacitor devices
        for i in range(k):
            part = aux[i::k]
            blocks.append({"role": "aux", "devices": set(part), "part": ""})
    return [b for b in blocks if b["devices"]], loose


def bias_diode_chains(c, res) -> list:
    """Round 7 (flag biaschain; official cascode current-mirror OTA: each bias generator m1nup / m1ndown, m1pup /
    m1pdown is drawn as its own small sub-drawing): [sorted devices, ...] of the raw I6 bias stages that are exactly a
    chain of >= 2 diode-connected MOS of one kind (every drain = its gate) in series from a rail - each device's lower
    channel node is the next one's upper node and only chain devices touch it. Such a chain is a complete structure,
    never merged into an amplifier stage as a tiny block."""
    rails = set(res["rails"].supply) | set(res["rails"].ground)
    by = {d.name: d for d in c.devices}
    on = {}
    for d in c.devices:
        for n in d.pins.values():
            on.setdefault(n, set()).add(d.name)

    def up(d):
        return d.pins.get("d") if d.kind == "nmos" else d.pins.get("s")

    def lo(d):
        return d.pins.get("s") if d.kind == "nmos" else d.pins.get("d")
    out = []
    for b in res["stages"]["blocks"]:
        ds = sorted(b["devices"])
        if b.get("role") != "bias" or len(ds) < 2 or any(x not in by for x in ds):
            continue
        devs = [by[x] for x in ds]
        if len({d.kind for d in devs}) != 1 or devs[0].kind not in ("nmos", "pmos"):
            continue
        if any(d.pins.get("d") is None or d.pins.get("d") != d.pins.get("g") for d in devs):
            continue
        nxt = {x.name: [y.name for y in devs if y is not x and lo(x) == up(y)] for x in devs}
        if any(len(v) > 1 for v in nxt.values()):
            continue
        heads = [x for x in devs if not any(x.name in v for v in nxt.values())]
        if len(heads) != 1:
            continue
        chain, cur = [heads[0].name], heads[0].name
        while nxt[cur] and nxt[cur][0] not in chain:
            cur = nxt[cur][0]
            chain.append(cur)
        if len(chain) != len(devs):
            continue
        inner = [lo(by[x]) for x in chain[:-1]]
        if any(n in rails or not on.get(n, set()) <= set(ds) for n in inner):
            continue
        if up(by[chain[0]]) not in rails and lo(by[chain[-1]]) not in rails:
            continue
        out.append(ds)
    return out


def _move_bias_copies(c, rm, blocks, kmax):
    """Round 7 (flag biascopy): the mirror copies of `n2s.intent.bias_copies` join their reference's bias block (when
    that block stays within kmax non-capacitor devices and the block they leave keeps a device)."""
    from n2s.intent import bias_copies
    blocks = [dict(b, devices=set(b["devices"])) for b in blocks]
    kind = {d.name: d.kind for d in c.devices}
    for names, src, dst in bias_copies(c, blocks, set(rm.supply) | set(rm.ground)):
        size = sum(1 for x in blocks[dst]["devices"] if kind[x] != "cap")
        if size + len(names) > kmax or not blocks[src]["devices"] - set(names):
            continue
        blocks[src]["devices"] -= set(names)
        blocks[dst]["devices"] |= set(names)
    return [b for b in blocks if b["devices"]]


def build_hierarchy(c, rm, rank, kmax=K_MAX, tmin=T_MIN, gate_nets=False, bias_chains=False,
                    bias_copies=False, complete_gain_keep=()) -> Hierarchy:
    from ._vendor.common_I6r import refine_blocks
    # round 7 (flag biaschain): bias diode chains are complete blocks (never merged into an amplifier stage)
    keep = bias_diode_chains(c, rm.res) if bias_chains else ()
    if complete_gain_keep:
        keep = tuple(keep) + tuple(complete_gain_keep)
    blocks, loose = refine_blocks(c, rm.res, kmax=kmax, tmin=tmin, keep=keep)
    if bias_copies:                           # round 7 (flag biascopy): a bias mirror's copy feeding a diode generator
        blocks = _move_bias_copies(c, rm, blocks, kmax)
    if gate_nets:                             # round 7 (rf R7, flag gatenet)
        blocks, loose = _gate_net_blocks(c, rm, blocks, loose, kmax)
    dk = rm.res["dk"]
    kind = {d.name: d.kind for d in c.devices}
    raw = []
    for b in blocks:
        devs = sorted(b["devices"], key=lambda d: rank[d])
        sig = tuple(sorted(str(dk.get(d, "")) for d in devs))
        raw.append((sig, rank[devs[0]], devs, b["role"] or "other"))
    raw.sort(key=lambda t: (t[0], t[1]))
    units, ids, stage_of = {}, [], {}
    for i, (sig, _, devs, role) in enumerate(raw):
        uid = f"S{i + 1}"
        units[uid] = Unit(uid, tuple(devs), role, sig, sum(1 for d in devs if kind[d] != "cap"))
        ids.append(uid)
        for d in devs:
            stage_of[d] = uid
    rel = tuple(sorted(loose, key=lambda d: rank[d]))
    return Hierarchy(units=units, stage_ids=ids, relations=rel, stage_of=stage_of, kind_of=kind)


# --------------------------------------------------------------------------------------------- arrangement objects
@dataclass(frozen=True)
class Arrangement:
    partition: tuple                  # blocks; each block = sorted tuple of unit ids
    titles: tuple                     # one I6 role word per block (both arms)
    order: tuple                      # main-band block indices, left to right
    top: tuple = ()
    bottom: tuple = ()
    mirror: frozenset = frozenset()
    satellites: tuple = ()            # (block, host_block, side 'L'|'R')
    col_mode: str = "free"            # 'free' | 'level'
    source: str = ""
    rank: int = 0
    bsig: tuple = ()                  # per-block name-free signature (key input)

    def key(self) -> str:
        """Canonical hash: name-free (block signatures), so equal keys are one arrangement up to WL ties."""
        s = self.bsig
        payload = {"order": [s[i] for i in self.order],
                   "top": sorted(s[i] for i in self.top), "bottom": sorted(s[i] for i in self.bottom),
                   "mirror": sorted(s[i] for i in self.mirror),
                   "sat": sorted((s[b], s[h], side) for b, h, side in self.satellites),
                   "col": self.col_mode}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, default=list).encode()).hexdigest()[:16]

    def blocks_in_band(self):
        return list(self.order) + list(self.top) + list(self.bottom)


@dataclass(frozen=True)
class Direction:
    seeds: tuple                      # devices on signal-in nets / sources
    sinks: tuple                      # devices on signal-out nets
    source: str                       # 'llm' | 'zsrc'


def block_title(h: Hierarchy, block) -> str:
    """Role of the block's largest stage (by non-capacitor devices, ties canonical stage order). For level-unit
    blocks: the role of the stage that contributes most devices."""
    counts = {}
    for d in h.devices_of(block):
        s = h.stage_of.get(d)
        if s is not None:
            counts[s] = counts.get(s, 0) + (0 if h.kind_of[d] == "cap" else 1) + 1e-3
    if not counts:
        return "other"
    order = {s: i for i, s in enumerate(h.stage_ids)}
    best = max(counts, key=lambda s: (counts[s], -order[s]))
    return h.units[best].role


def make_arr(h: Hierarchy, partition, order, top=(), bottom=(), mirror=(), satellites=(), col_mode="free",
             source="", rank=0) -> Arrangement:
    partition = tuple(tuple(sorted(b, key=_uid_key)) for b in partition)
    titles = tuple(block_title(h, b) for b in partition)
    bsig = tuple(h.block_sig(b) for b in partition)
    return Arrangement(partition=partition, titles=titles, order=tuple(order), top=tuple(top), bottom=tuple(bottom),
                       mirror=frozenset(mirror), satellites=tuple(satellites), col_mode=col_mode, source=source,
                       rank=rank, bsig=bsig)


def _uid_key(u):
    return (u[0], int(u[1:]))


def undecorated(a: Arrangement) -> Arrangement:
    """The same partition with every block in the main band (satellites and bands removed), order kept: satellites
    are re-inserted next to their host on their side, band blocks after the main band in canonical order."""
    order = list(a.order)
    for b, hst, side in a.satellites:
        if hst in order:
            i = order.index(hst)
            order.insert(i if side == "L" else i + 1, b)
        else:
            order.append(b)
    order += sorted(a.top) + sorted(a.bottom)
    return replace(a, order=tuple(order), top=(), bottom=(), satellites=())


# --------------------------------------------------------------------------------------------- Z-src
@dataclass
class Zsrc:
    seeds: tuple
    seed_rule: str                    # 'sources+ports' | 'sources+names' | 'sources' | 'gate_ext' | 'input_stages' | 'role_order'
    levels: dict                      # device -> BFS level
    sinks: tuple
    direction: Direction
    main_path: frozenset              # nets on the shortest seed -> sink path
    order: dict                       # device -> semantic rank (Z-src level)
    ZS: Arrangement = None
    ZL: Arrangement = None
    ZLO: Arrangement = None
    ZLM: Arrangement = None


def _rail(n, rails):
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    return n in rails or is_ground(n) or is_supply(n) or n == "0"


def bfs_levels(c, starts, rails, pairs, body=frozenset()):
    """judge 2 `J1_lvl.py::bfs_levels`: hop distance over non-rail nets from the seed devices; unreached devices get
    max + 1; both members of an accepted pair take the smaller level. Bodies are never traversed (MOS bulk pins and
    body nets are skipped)."""
    net_devs = {}
    for d in c.devices:
        for r, n in d.pins.items():
            if _rail(n, rails) or n in body or (d.kind in ("nmos", "pmos") and r == "b"):
                continue
            net_devs.setdefault(n, []).append(d.name)
    dn = {d.name: d for d in c.devices}
    dist = {s: 0 for s in starts}
    q = deque(starts)
    while q:
        u = q.popleft()
        for r, n in dn[u].pins.items():
            if _rail(n, rails) or n in body or (dn[u].kind in ("nmos", "pmos") and r == "b"):
                continue
            for v in net_devs.get(n, []):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
    mx = max(dist.values()) if dist else 0
    lv = {d.name: dist.get(d.name, mx + 1) for d in c.devices}
    for a, b in pairs:
        if a in lv and b in lv:
            m = min(lv[a], lv[b])
            lv[a] = lv[b] = m
    return lv


def zsrc_seeds(c, rm, sroles_nameless, h, rank, use_names=True):
    """METHOD_V3 §2.4 seed precedence. Sources are always seeds; declared in-ports (non bias_ref) are added, else
    (C-raw only) devices on 'in'-named nets; then the name-free fallbacks."""
    from n2s.recognize import classify_port
    canon = sorted(c.devices, key=lambda d: rank[d.name])
    s1 = [d.name for d in canon if d.kind in ("vsrc", "isrc")]
    decl = [p.name for p in getattr(getattr(c, "interface", None), "ports", []) or []
            if getattr(p, "direction", None) == "in" and getattr(p, "source", "") in ("declared", "cli")]
    decl = [n for n in decl if sroles_nameless.get(n) != "bias_ref" and not _rail(n, rm.rails)]
    s2 = [d.name for d in canon if any(n in decl for n in d.pins.values())]
    s3 = []
    if not s2 and use_names:
        ins = {n for n in c.nets() if not _rail(n, rm.rails) and classify_port(n) == "in"}
        s3 = [d.name for d in canon if any(n in ins for n in d.pins.values())]
    seeds = list(dict.fromkeys(s1 + (s2 or s3)))
    rule = ("sources+ports" if s2 else "sources+names" if s3 else "sources") if seeds else None
    if not seeds:
        ext = {n for n, r in sroles_nameless.items() if r in ("gate_ext", "sig_in")}
        seeds = [d.name for d in canon if d.kind in ("nmos", "pmos", "npn", "pnp", "vcvs", "vccs")
                 and any(n in ext for r, n in d.pins.items() if r in ("g", "b", "cp", "cn"))]
        rule = "gate_ext" if seeds else None
    if not seeds:
        seeds = [d for s in h.stage_ids if h.units[s].role == "input" for d in h.units[s].devices]
        rule = "input_stages" if seeds else "role_order"
    return tuple(seeds), rule


def zsrc_sinks(c, rm, levels, rank, use_names=True):
    from n2s.recognize import classify_port
    canon = sorted(c.devices, key=lambda d: rank[d.name])
    decl = [p.name for p in getattr(getattr(c, "interface", None), "ports", []) or []
            if getattr(p, "direction", None) == "out" and getattr(p, "source", "") in ("declared", "cli")]
    sk = [d.name for d in canon if any(n in decl for n in d.pins.values())]
    if not sk and use_names:
        outs = {n for n in c.nets() if not _rail(n, rm.rails) and classify_port(n) == "out"}
        sk = [d.name for d in canon if any(n in outs for n in d.pins.values())]
    if not sk and levels:
        mx = max(levels.values())
        sk = [d.name for d in canon if levels[d.name] == mx]
    return tuple(sk)


def main_path(c, rails, seeds, sinks, rank):
    """Nets on the shortest seed -> sink path in the device-net graph (BFS in canonical order; first sink reached)."""
    if not seeds or not sinks:
        return frozenset()
    dn = {d.name: d for d in c.devices}
    net_devs = {}
    for d in sorted(c.devices, key=lambda d: rank[d.name]):
        for r, n in d.pins.items():
            if _rail(n, rails) or (d.kind in ("nmos", "pmos") and r == "b"):
                continue
            net_devs.setdefault(n, []).append(d.name)
    sinks_s = set(sinks)
    par = {s: None for s in seeds}
    q = deque(sorted(seeds, key=lambda x: rank[x]))
    hit = next((s for s in q if s in sinks_s), None)
    while q and hit is None:
        u = q.popleft()
        for r, n in sorted(dn[u].pins.items()):
            if _rail(n, rails) or (dn[u].kind in ("nmos", "pmos") and r == "b"):
                continue
            for v in net_devs.get(n, []):
                if v not in par:
                    par[v] = (u, n)
                    if v in sinks_s:
                        hit = v
                        break
                    q.append(v)
            if hit:
                break
    if hit is None:
        return frozenset()
    nets = set()
    v = hit
    while par[v] is not None:
        u, n = par[v]
        nets.add(n)
        v = u
    return frozenset(nets)


def zsrc(c, rm, st, groups, h: Hierarchy, rank, sroles_nameless, use_names=True) -> Zsrc:
    pairs = [tuple(p) for g in groups for p in g]
    seeds, rule = zsrc_seeds(c, rm, sroles_nameless, h, rank, use_names)
    if rule == "role_order":
        lv = {}
        for s in h.stage_ids:
            for d in h.units[s].devices:
                lv[d] = ROLE_RANK.get(h.units[s].role, 4)
        mx = max(lv.values()) if lv else 0
        for d in c.devices:
            lv.setdefault(d.name, mx + 1)
    else:
        lv = bfs_levels(c, list(seeds), rm.rails, pairs, rm.body)
    sinks = zsrc_sinks(c, rm, lv, rank, use_names)
    z = Zsrc(seeds=seeds, seed_rule=rule, levels=lv, sinks=sinks,
             direction=Direction(seeds=seeds, sinks=sinks, source="zsrc"),
             main_path=main_path(c, rm.rails, seeds, sinks, rank), order=dict(lv))
    z.ZS, z.ZL, z.ZLO, z.ZLM = zs_arrangement(h, lv), zl_arrangement(c, h, lv, rank), zlo_arrangement(h, lv), \
        zlm_arrangement(c, h, lv, rank)
    return z


def _stage_key(h, lv, s):
    ds = h.units[s].devices
    return (sum(lv[d] for d in ds) / len(ds), h.units[s].sig)


def zs_arrangement(h, lv) -> Arrangement:
    """ZS: the I6 stages ordered by (mean member level, canonical WL signature); no mirrors; undecorated."""
    order = sorted(h.stage_ids, key=lambda s: _stage_key(h, lv, s))
    part = [(s,) for s in order]
    return make_arr(h, part, range(len(part)), source="zsrc")


def _level_units(c, h, lv, rank):
    """Level units L<k> (all devices incl. relation devices), registered in h.units."""
    from collections import defaultdict
    by = defaultdict(list)
    for d in c.devices:
        by[lv[d.name]].append(d.name)
    ids = []
    dk = {}
    for s in h.units.values():
        if s.id.startswith("S"):
            for i, d in enumerate(s.devices):
                dk[d] = s.sig[i] if i < len(s.sig) else ""
    for L in sorted(by):
        devs = tuple(sorted(by[L], key=lambda d: rank[d]))
        uid = f"L{L}"
        if uid not in h.units:
            sig = tuple(sorted(["lvl", str(L)] + [h.kind_of[d] for d in devs]))
            h.units[uid] = Unit(uid, devs, "other", sig, sum(1 for d in devs if h.kind_of[d] != "cap"))
        ids.append(uid)
    return ids


def zl_arrangement(c, h, lv, rank) -> Arrangement:
    """ZL: blocks = BFS levels (accepted pairs atomic through the shared level), ordered by level; undecorated."""
    ids = _level_units(c, h, lv, rank)
    part = [(u,) for u in ids]
    return make_arr(h, part, range(len(part)), source="zl")


def zlo_arrangement(h, lv) -> Arrangement:
    """ZLO: the ZS blocks, main-band order by (min member level, median member level, WL signature), col_mode
    'level' (soft in-leaf column precedence by Z-src level); undecorated."""
    def key(s):
        ds = h.units[s].devices
        lvs = [lv[d] for d in ds]
        return (min(lvs), statistics.median(lvs), h.units[s].sig)
    order = sorted(h.stage_ids, key=key)
    part = [(s,) for s in order]
    return make_arr(h, part, range(len(part)), col_mode="level", source="zlo")


def zlm_arrangement(c, h, lv, rank, kmax=K_MAX) -> Arrangement:
    """ZLM: consecutive BFS levels merged greedily, left to right, into blocks of <= K_max non-capacitor devices
    (accepted pairs are atomic: pair members share a level); ordered by level; undecorated."""
    ids = _level_units(c, h, lv, rank)
    part, cur, n = [], [], 0
    for u in ids:
        k = h.units[u].n_core
        if cur and n + k > kmax:
            part.append(tuple(cur))
            cur, n = [], 0
        cur.append(u)
        n += k
    if cur:
        part.append(tuple(cur))
    return make_arr(h, part, range(len(part)), source="zlm")


# --------------------------------------------------------------------------------------------- decorate (M17)
def shared_nets(c_by, h, b1, b2, rails):
    n1 = {n for d in h.devices_of(b1) for n in c_by[d].pins.values() if not _rail(n, rails)}
    n2 = {n for d in h.devices_of(b2) for n in c_by[d].pins.values() if not _rail(n, rails)}
    return n1 & n2


def _satellite_rule(a: Arrangement, ctx, side_fn=None):
    """Satellites of `a` as placed (main order, then top, then bottom): each block with <= 2 non-capacitor devices
    attaches to the larger block (> 2 non-capacitor devices) with which it shares the most non-rail nets; ties:
    nearest in the arrangement's order, then canonical (block signature). Side from side_fn (the host's cached leaf),
    else left iff the satellite came first. Returns [(block, host, side)] sorted."""
    h = ctx.h
    seq = list(a.order) + list(a.top) + list(a.bottom)
    pos = {b: i for i, b in enumerate(seq)}
    n_core = [h.n_core(b) for b in a.partition]
    hosts = [j for j in seq if n_core[j] > 2]
    sats = []
    if not hosts:
        return sats
    for i in sorted(seq, key=lambda b: (a.bsig[b], b)):
        if n_core[i] > 2:
            continue
        best = None
        for j in hosts:
            sh = shared_nets(ctx.by, h, a.partition[i], a.partition[j], ctx.rm.rails)
            if not sh:
                continue
            k = (-len(sh), abs(pos[i] - pos[j]), a.bsig[j], j)
            if best is None or k < best[0]:
                best = (k, j, sh)
        if best is None:
            continue
        j, sh = best[1], best[2]
        side = side_fn(j, sh, a) if side_fn else ("L" if pos[i] < pos[j] else "R")
        sats.append((i, j, side))
    return sorted(sats)


def with_satellites(a: Arrangement, ctx, side_fn=None) -> Arrangement:
    """Apply the satellite rule to `a` without touching its bands (beam's 'satellite on' move)."""
    a = undecorated_sat_only(a)
    sats = _satellite_rule(a, ctx, side_fn)
    ss = {s[0] for s in sats}
    return replace(a, order=tuple(b for b in a.order if b not in ss), top=tuple(b for b in a.top if b not in ss),
                   bottom=tuple(b for b in a.bottom if b not in ss),
                   mirror=frozenset(b for b in a.mirror if b not in ss), satellites=tuple(sats))


def decorate(a: Arrangement, ctx, side_fn=None, satellites=True, band=True) -> Arrangement:
    """M17 zero-LLM satellite + band rule (§2.3). Applied to every zero-LLM generator output and the reserve stream,
    never to an LLM slot. The input is first undecorated (bands and satellites back into the main order), then:
    satellites (see `_satellite_rule`), then the band rule: a block whose stages all have the I6 role bias or
    reference goes to the bottom band (unless that would empty the main band). `ctx.cfg.decorate == False` (the
    M17 ablation) returns the undecorated arrangement."""
    h = ctx.h
    a = undecorated(a)
    cfg = getattr(ctx, "cfg", None)
    if cfg is not None and not getattr(cfg, "decorate", True):
        return a
    if cfg is not None and getattr(cfg, "decorate_band", True) is False:
        band = False
    pos = {b: i for i, b in enumerate(a.order)}
    sats = _satellite_rule(a, ctx, side_fn) if satellites else []
    satset = {s[0] for s in sats}
    main = [b for b in a.order if b not in satset]
    bottom = []
    if band:
        bb = []
        for b in main:
            units = a.partition[b]
            if any(u.startswith("S") for u in units):
                ok = all(h.units[u].role in BAND_ROLES for u in units if u.startswith("S"))
            else:
                ok = _all_devices_bias(h, units)
            if ok:
                bb.append(b)
        bb = sorted(bb, key=lambda b: pos[b])
        if bb and len(bb) < len(main):
            bottom = bb
            main = [b for b in main if b not in bb]
    return replace(a, order=tuple(main), bottom=tuple(bottom), satellites=tuple(sats),
                   mirror=frozenset(b for b in a.mirror if b not in satset))


def _all_devices_bias(h, block):
    ds = [d for d in h.devices_of(block) if d in h.stage_of]
    return bool(ds) and all(h.units[h.stage_of[d]].role in BAND_ROLES for d in ds)


# --------------------------------------------------------------------------------------------- generators
def _rng(ctx, tag):
    s = hashlib.sha256(f"{ctx.cid}|{ctx.seed_block}|{tag}".encode()).hexdigest()
    return random.Random(int(s[:16], 16))


def gen_rand(ctx, k, exclude=(), tag="rand", base=None, max_draws=400):
    """rand<k>: uniformly random permutations of the ZS blocks, decorated, deduplicated by key."""
    base = base or ctx.z.ZS
    rng = _rng(ctx, tag)
    seen = set(exclude)
    out = []
    nb = len(base.partition)
    for _ in range(max_draws):
        if len(out) >= k:
            break
        perm = list(range(nb))
        rng.shuffle(perm)
        a = decorate(replace(base, order=tuple(perm), source=f"{tag}{len(out)}"), ctx, ctx.side_fn)
        kk = a.key()
        if kk in seen:
            continue
        seen.add(kk)
        out.append(a)
    return out


class ReserveStream:
    """Shared refill stream (both arms; MF14): rand over the decorated ZS blocks with seed
    sha256(circuit | seed block | 'reserve'); keys already in the pool are skipped."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.rng = _rng(ctx, "reserve")
        self.drawn = []
        self.n = 0

    def _draw(self):
        base = self.ctx.z.ZS
        perm = list(range(len(base.partition)))
        self.rng.shuffle(perm)
        a = decorate(replace(base, order=tuple(perm), source=f"res{self.n}"), self.ctx, self.ctx.side_fn)
        self.n += 1
        self.drawn.append(a.key())
        return a

    def take(self, n, pool_keys, max_draws=200):
        out = []
        seen = set(pool_keys)
        draws = 0
        while len(out) < n and draws < max_draws:
            a = self._draw()
            draws += 1
            if a.key() in seen:
                continue
            seen.add(a.key())
            out.append(a)
        return out


def merge_alternatives(ctx):
    """part (i): the single best merge of two ZS-adjacent stages sharing non-rail nets (most shared nets, union within
    K_max; ties leftmost). Approximates I6's 'smallest-margin merge alternative' (the prototype records none)."""
    h, zs = ctx.h, ctx.z.ZS
    blocks = [zs.partition[i] for i in zs.order]
    best = None
    for i in range(len(blocks) - 1):
        u = blocks[i] + blocks[i + 1]
        if h.n_core(u) > K_MAX:
            continue
        sh = len(shared_nets(ctx.by, h, blocks[i], blocks[i + 1], ctx.rm.rails))
        if sh and (best is None or sh > best[0]):
            best = (sh, i)
    if best is None:
        return None
    i = best[1]
    part = blocks[:i] + [blocks[i] + blocks[i + 1]] + blocks[i + 2:]
    return part


def agglomerate(ctx, target):
    """part (ii): agglomerative merging of adjacent ZS stages by shared non-rail nets down to `target` blocks."""
    h, zs = ctx.h, ctx.z.ZS
    blocks = [zs.partition[i] for i in zs.order]
    while len(blocks) > max(1, target):
        best = None
        for i in range(len(blocks) - 1):
            u = blocks[i] + blocks[i + 1]
            if h.n_core(u) > K_MAX:
                continue
            sh = len(shared_nets(ctx.by, h, blocks[i], blocks[i + 1], ctx.rm.rails))
            if sh and (best is None or sh > best[0]):
                best = (sh, i)
        if best is None:
            break
        i = best[1]
        blocks = blocks[:i] + [blocks[i] + blocks[i + 1]] + blocks[i + 2:]
    return blocks


def _level_ordered(ctx, part, source):
    lv, h = ctx.z.levels, ctx.h

    def key(b):
        ds = h.devices_of(b)
        return (sum(lv[d] for d in ds) / max(1, len(ds)), h.block_sig(b))
    part = sorted(part, key=key)
    return make_arr(h, part, range(len(part)), source=source)


def alt_partitions(ctx):
    """part<k> partitions in order: (i) merge alternative, (ii) agglomerative to the target block count, (iii) ZLM.
    All with accepted pairs atomic, K_max 16, ordered by Z-src level; undecorated."""
    out = []
    p1 = merge_alternatives(ctx)
    if p1:
        out.append(_level_ordered(ctx, p1, "part_merge"))
    p2 = agglomerate(ctx, ctx.part_target())
    if p2 and len(p2) < len(ctx.z.ZS.partition):
        out.append(_level_ordered(ctx, p2, "part_aggl"))
    out.append(replace(ctx.z.ZLM, source="part_zlm"))
    return out


def gen_part(ctx, k, exclude=()):
    seen = set(exclude)
    out = []
    for a in alt_partitions(ctx):
        d = decorate(a, ctx, ctx.side_fn)
        if d.key() in seen:
            continue
        seen.add(d.key())
        out.append(replace(d, source=f"part{len(out)}"))
        if len(out) >= k:
            break
    return out


def arrangement_neighbours(a: Arrangement, ctx):
    """beam neighbourhood: adjacent block swap, band move (main <-> top/bottom), block mirror, satellite on/off.
    Deterministic order: swaps, bands, mirrors, satellite toggle."""
    out = []
    o = list(a.order)
    for i in range(len(o) - 1):
        o2 = o[:]
        o2[i], o2[i + 1] = o2[i + 1], o2[i]
        out.append(replace(a, order=tuple(o2)))
    for b in o:
        if len(o) <= 1:
            break
        rest = tuple(x for x in o if x != b)
        out.append(replace(a, order=rest, top=tuple(sorted(a.top + (b,)))))
        out.append(replace(a, order=rest, bottom=tuple(sorted(a.bottom + (b,)))))
    for band in ("top", "bottom"):
        for b in getattr(a, band):
            out.append(replace(a, order=tuple(o + [b]), **{band: tuple(x for x in getattr(a, band) if x != b)}))
    for b in a.blocks_in_band():
        out.append(replace(a, mirror=a.mirror ^ {b}))
    if a.satellites:
        out.append(undecorated_sat_only(a))
    else:
        d = with_satellites(a, ctx, ctx.side_fn)
        if d.satellites:
            out.append(d)
    return out


def undecorated_sat_only(a: Arrangement) -> Arrangement:
    """satellites off: satellite blocks return to the main band next to their host (their side)."""
    order = list(a.order)
    for b, hst, side in a.satellites:
        if hst in order:
            i = order.index(hst)
            order.insert(i if side == "L" else i + 1, b)
        else:
            order.append(b)
    return replace(a, order=tuple(order), satellites=())


def prox_enumerate(ctx, limit=PROX_MAX):
    """`prox` candidate set (§2.4): main-band orders (all if <= 5 blocks, else 64 random + the 32 adjacent-swap
    neighbours of ZS... here: + every adjacent swap of the base order, capped at 32), x band of bias/reference blocks
    {main, bottom}, x mirror subsets of <= 2 blocks, x satellites on/off, over the ZS, ZLM and part(ii) partitions.
    Deterministic; at most `limit` distinct keys (excess sampled with the circuit's 'prox' stream)."""
    import itertools
    rng = _rng(ctx, "prox")
    parts = [ctx.z.ZS, ctx.z.ZLM]
    p2 = agglomerate(ctx, ctx.part_target())
    if p2 and len(p2) < len(ctx.z.ZS.partition):
        parts.append(_level_ordered(ctx, p2, "part_aggl"))
    cands, seen = [], set()
    for base in parts:
        nb = len(base.partition)
        idx = list(range(nb))
        if nb <= 5:
            orders = [list(p) for p in itertools.permutations(idx)]
        else:
            orders = [idx[:]]
            for i in range(nb - 1):
                o = idx[:]
                o[i], o[i + 1] = o[i + 1], o[i]
                orders.append(o)
            orders = orders[:33]
            for _ in range(64):
                o = idx[:]
                rng.shuffle(o)
                orders.append(o)
        mir = [frozenset()] + [frozenset([b]) for b in idx] + [frozenset(p) for p in itertools.combinations(idx, 2)]
        for o in orders:
            for sat in (True, False):
                for band in (True, False):
                    a0 = replace(base, order=tuple(o), source="prox")
                    d = decorate(a0, ctx, ctx.side_fn, satellites=sat, band=band)
                    for m in mir:
                        a = replace(d, mirror=frozenset(x for x in m if x in d.blocks_in_band()))
                        k = a.key()
                        if k in seen:
                            continue
                        seen.add(k)
                        cands.append(a)
    if len(cands) > limit:
        head = cands[:1]
        rest = cands[1:]
        rng.shuffle(rest)
        cands = head + rest[:limit - 1]
    return cands


# --------------------------------------------------------------------------------------------- from_plan (LLM slots)
def split_union(ctx, units, kmax=K_MAX):
    """Split a stage union above K_max along stage boundaries: canonical balanced bisection on the stage graph
    (edge weight = shared non-rail nets; Kernighan-Lin with a canonical initial cut, seed 0), recursively."""
    import networkx as nx
    h = ctx.h
    units = sorted(units, key=lambda u: (h.units[u].sig, _uid_key(u)))
    if h.n_core(units) <= kmax or len(units) <= 1:
        return [tuple(units)]
    G = nx.Graph()
    G.add_nodes_from(units)
    for i, u in enumerate(units):
        for v in units[i + 1:]:
            w = len(shared_nets(ctx.by, h, (u,), (v,), ctx.rm.rails))
            if w:
                G.add_edge(u, v, weight=w)
    tot = h.n_core(units)
    A, acc = set(), 0
    for u in units:
        if acc < tot / 2:
            A.add(u)
            acc += h.units[u].n_core
    B = set(units) - A
    if not B:
        B = {units[-1]}
        A -= B
    try:
        A, B = nx.algorithms.community.kernighan_lin_bisection(G, partition=(A, B), weight="weight", seed=0)
    except Exception:  # noqa: BLE001
        pass
    return split_union(ctx, sorted(A, key=_uid_key), kmax) + split_union(ctx, sorted(B, key=_uid_key), kmax)


__all__ = ["K_MAX", "T_MIN", "ROLE_RANK", "Unit", "Hierarchy", "build_hierarchy", "Arrangement", "Direction",
           "bias_diode_chains",
           "make_arr", "block_title", "undecorated", "Zsrc", "bfs_levels", "zsrc", "zsrc_seeds", "main_path",
           "decorate", "with_satellites", "gen_rand", "ReserveStream", "alt_partitions", "gen_part", "arrangement_neighbours",
           "prox_enumerate", "split_union", "agglomerate", "merge_alternatives"]
