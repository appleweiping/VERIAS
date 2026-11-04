"""Arrangement objects and zero-LLM arrangement generators (WP-H; METHOD_V3 §2.2-2.5, §7.1 WP-H row).

Re-exported by n2s.hierarchy (METHOD_V3 §2.2 places these objects there). Ported from the probe engine
(branch r3/M3, probe/m3/hierarchy.py and the pair classes of probe/m3/roles.py, commit 3965d98) onto the production
recognizer (recognize.py, I6) and hierarchy (hierarchy.build_hierarchy); the functions keep the probe's names and
semantics so the C-matrix decisions transfer (METHOD_V3 §6.1). Differences from the probe, all deliberate:
  * stage units come from the production hierarchy leaves (canonical CP-SAT min-cut split instead of the prototype's
    Kernighan-Lin), rails / body nets from the explicit RoleMap (no name fallback in name_free mode);
  * split_union uses the canonical balanced min-cut on the stage graph (METHOD_V3 §2.5 table "I6's canonical
    min-cut"); the probe approximates it with Kernighan-Lin;
  * the structural net roles used by the Z-src seed precedence default to the RoleMap's S8 roles (bias -> bias_ref,
    signal_in -> sig_in, control_in -> gate_ext) when the caller does not pass labels.struct_roles (WP-J).

Units. An arrangement's partition is a tuple of blocks; each block is a sorted tuple of unit ids.
  - Stage units S<i>: the hierarchy leaves, in canonical order (sorted WL colours of the members, then the smallest
    canonical device rank). Every LLM block and every part / rand / prox / ZS / ZLO block is a union of stage units.
  - Level units L<k>: the devices of Z-src BFS level k (accepted pairs share the smaller level); only ZL and ZLM use
    them; they also cover relation devices.
  - Relation devices: devices owned by the design / instance level (capacitors bridging stages); placed by
    place.compose between the blocks they join (§2.8). A partition never needs to cover them.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import statistics
from collections import defaultdict, deque
from dataclasses import dataclass, field, replace

K_MAX = 16
T_MIN = 2
HARD_MARGIN = 0.5
ROLE_RANK = {"bias": 0, "reference": 0, "input": 1, "gain": 2, "output": 3, "other": 4}
BAND_ROLES = ("bias", "reference")
PROX_MAX = 256
FUNCTION_WORDS = ("bias", "reference", "input", "gain", "load", "output", "cmfb", "compensation", "startup", "switch",
                  "clock", "source", "other")


# --------------------------------------------------------------------------------------------- pair classes (M7)
def _pkey(p):
    return tuple(sorted(p))


@dataclass(frozen=True)
class PairClasses:
    hard: tuple                        # accepted diff / cc seeds with margin >= HARD_MARGIN (sorted pairs)
    soft: tuple                        # every other accepted pair (derived = mirror loads, low-margin seeds)
    unenforced: tuple                  # candidates not accepted, sharing no device with an accepted pair (matching)
    score: dict                        # pair -> score (accepted seed +margin, derived 0, rejected -margin, bank 0)
    kind: dict                         # pair -> 'diff' | 'cc' | 'derived' | 'bank'


def classify_pairs(st) -> PairClasses:
    """M7 pair classes from the I6 candidates (METHOD_V3 §3.1 M7; probe roles.classify_pairs)."""
    hard, soft, score, kind = [], [], {}, {}
    accepted_devs = {d for p in st.sym_pairs for d in p}
    cands = getattr(st, "candidates", None) or []
    for k in cands:
        if k.kind not in ("diff", "cc"):
            continue
        p = _pkey(k.devices)
        kind[p] = k.kind
        m = k.margin if k.margin != math.inf else 1e6
        if k.status == "accepted":
            score[p] = m
            (hard if m >= HARD_MARGIN else soft).append(p)
        elif k.status == "bank":
            score[p] = 0.0
            kind[p] = "bank"
        else:
            score[p] = -m
    for k in cands:
        if k.kind != "derived":
            continue
        p = _pkey(k.devices)
        kind.setdefault(p, "derived")
        if k.status == "accepted":
            score.setdefault(p, 0.0)
            if p not in hard and p not in soft:
                soft.append(p)
        else:
            score.setdefault(p, -abs(k.margin or 0.0))
    acc = set(hard) | set(soft)
    unenf = [p for p in sorted(score) if p not in acc and not (accepted_devs & set(p))]
    used, unenf2 = set(), []
    for p in sorted(unenf, key=lambda q: (-score[q], q)):
        if used & set(p):
            continue
        used.update(p)
        unenf2.append(p)
    return PairClasses(hard=tuple(sorted(hard)), soft=tuple(sorted(soft)), unenforced=tuple(sorted(unenf2)),
                       score=score, kind=kind)


@dataclass(frozen=True)
class PairSet:
    """Per-candidate pair set (METHOD_V3 §2.2): hard pairs identical in both arms; `soft` = W_SYM set after edits."""
    hard: frozenset
    soft: frozenset
    edits: tuple = ()                  # ((a, b), 'drop' | 'add', 'llm' | 'matched')

    def hard_hash(self) -> str:
        return hashlib.sha256(repr(sorted(self.hard)).encode()).hexdigest()[:12]

    def soft_hash(self) -> str:
        return hashlib.sha256(repr(sorted(self.soft)).encode()).hexdigest()[:12]

    @property
    def n_soft_edits(self) -> int:
        return len(self.edits)

    def all_pairs(self):
        return sorted(self.hard | self.soft)


def default_pairset(pc: PairClasses, sym: str = "hard_soft") -> PairSet:
    """sym: 'hard_soft' (M7 default), 'soft_all' (M7 redesign), 'off' (M7 ablation), 'hard_all' (I6 flat rule)."""
    if sym == "off":
        return PairSet(frozenset(), frozenset())
    if sym == "soft_all":
        return PairSet(frozenset(), frozenset(pc.hard) | frozenset(pc.soft))
    if sym == "hard_all":
        return PairSet(frozenset(pc.hard) | frozenset(pc.soft), frozenset())
    return PairSet(frozenset(pc.hard), frozenset(pc.soft))


def soft_edit(base: PairSet, pc: PairClasses, verdicts, source: str = "llm") -> PairSet:
    """Apply validated soft-pair verdicts [(pair, 'mirror' | 'do_not_mirror')] (never on hard pairs)."""
    soft = set(base.soft)
    edits = []
    for p, v in verdicts:
        p = _pkey(p)
        if p in base.hard:
            continue
        if v == "do_not_mirror" and p in soft:
            soft.discard(p)
            edits.append((p, "drop", source))
        elif v == "mirror" and p not in soft and p in pc.unenforced:
            soft.add(p)
            edits.append((p, "add", source))
    return PairSet(base.hard, frozenset(soft), tuple(edits))


def matched_edit(base: PairSet, pc: PairClasses, n_drop: int, n_add: int) -> PairSet:
    """Zero-LLM matched soft edit (§2.5): drop the n_drop lowest-score soft pairs, soft-enforce the n_add
    highest-score unenforced candidates (ties: canonical by pair names)."""
    drops = sorted(base.soft, key=lambda p: (pc.score.get(p, 0.0), p))[:max(0, n_drop)]
    adds = sorted((p for p in pc.unenforced if p not in base.soft), key=lambda p: (-pc.score.get(p, 0.0), p))[:max(0, n_add)]
    v = [(p, "do_not_mirror") for p in drops] + [(p, "mirror") for p in adds]
    return soft_edit(base, pc, v, source="matched")


# --------------------------------------------------------------------------------------------- stage units
@dataclass(frozen=True)
class Unit:
    id: str
    devices: tuple            # canonical order
    role: str
    sig: tuple                # sorted WL colours of the members: name-free
    n_core: int               # non-capacitor devices


@dataclass
class StageView:
    """Stage units of a production Hierarchy (probe 'Hierarchy')."""
    units: dict                       # id -> Unit (stage units S*, later also level units L*)
    stage_ids: list                   # canonical order
    relations: tuple                  # relation devices (owned by the design / instance level)
    stage_of: dict                    # device -> stage id (relation devices absent)
    kind_of: dict                     # device -> kind
    node_of: dict = field(default_factory=dict)   # stage id -> HNode id

    def devices_of(self, block) -> list:
        out = []
        for u in block:
            out.extend(self.units[u].devices)
        return out

    def n_core(self, block) -> int:
        return sum(self.units[u].n_core for u in block)

    def block_sig(self, block) -> tuple:
        return tuple(sorted(self.units[u].sig for u in block))


def stage_view(c, hier, rank, colours) -> StageView:
    """Stage units S1..Sn from the hierarchy leaves, sorted by (WL signature, smallest canonical rank)."""
    kind = {d.name: d.kind for d in c.devices}
    raw = []
    for leaf in hier.leaves():
        devs = sorted(leaf.devices, key=lambda d: rank[d])
        sig = tuple(sorted(str(colours.get(d, "")) for d in devs))
        raw.append((sig, rank[devs[0]], devs, leaf.role or "other", leaf.id))
    raw.sort(key=lambda t: (t[0], t[1]))
    units, ids, stage_of, node_of = {}, [], {}, {}
    for i, (sig, _, devs, role, nid) in enumerate(raw):
        uid = f"S{i + 1}"
        units[uid] = Unit(uid, tuple(devs), role, sig, sum(1 for d in devs if kind[d] != "cap"))
        ids.append(uid)
        node_of[uid] = nid
        for d in devs:
            stage_of[d] = uid
    rel = tuple(sorted((d for n in hier.walk() if n.kind in ("design", "instance") for d in n.devices),
                       key=lambda d: rank[d]))
    return StageView(units=units, stage_ids=ids, relations=rel, stage_of=stage_of, kind_of=kind, node_of=node_of)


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


def _uid_key(u):
    return (u[0], int(u[1:]))


def block_title(h: StageView, block) -> str:
    """Role of the block's largest stage (non-capacitor devices, ties canonical stage order); for level-unit blocks the
    stage that contributes most devices."""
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


def make_arr(h: StageView, partition, order, top=(), bottom=(), mirror=(), satellites=(), col_mode="free",
             source="", rank=0) -> Arrangement:
    partition = tuple(tuple(sorted(b, key=_uid_key)) for b in partition)
    titles = tuple(block_title(h, b) for b in partition)
    bsig = tuple(h.block_sig(b) for b in partition)
    return Arrangement(partition=partition, titles=titles, order=tuple(order), top=tuple(top), bottom=tuple(bottom),
                       mirror=frozenset(mirror), satellites=tuple(satellites), col_mode=col_mode, source=source,
                       rank=rank, bsig=bsig)


def undecorated(a: Arrangement) -> Arrangement:
    """The same partition with every block in the main band: satellites re-inserted next to their host on their side,
    band blocks after the main band in canonical order."""
    order = list(a.order)
    for b, hst, side in a.satellites:
        if hst in order:
            i = order.index(hst)
            order.insert(i if side == "L" else i + 1, b)
        else:
            order.append(b)
    order += sorted(a.top) + sorted(a.bottom)
    return replace(a, order=tuple(order), top=(), bottom=(), satellites=())


# --------------------------------------------------------------------------------------------- context
@dataclass
class ArrCtx:
    """Per-circuit analysis context of the arrangement search (probe Ctx, production objects)."""
    cid: str
    c: object
    st: object
    rm: object                        # roles.RoleMap
    hier: object                      # hierarchy.Hierarchy
    h: StageView
    rank: dict
    by: dict
    rails: frozenset
    body: frozenset
    pc: PairClasses
    pairs0: PairSet
    seed_block: int = 0
    z: object = None
    cfg: object = None                # flags: decorate (bool), decorate_band (bool)
    side_fn: object = None            # satellite side from the host's cached leaf (place.ensure_place_ctx sets it)
    sroles: dict = field(default_factory=dict)    # structural net roles used by the Z-src seed precedence
    # placement attributes (place.ensure_place_ctx): device infos, global row count, axis groups, tails, leaf cache
    infos: dict = None
    R: int = 1
    groups: list = None
    selfs: dict = None
    cache: object = None

    def part_target(self) -> int:
        """Target block count of part(ii): METHOD_V3 §2.4 uses the median LLM block count on T; until it exists
        ceil(k/2) of the k ZS blocks (as the probe)."""
        k = len(self.z.ZS.partition)
        return max(2, math.ceil(k / 2))


def build_ctx(c, st=None, hier=None, *, roles=None, seed_block: int = 0, sym: str = "hard_soft", cfg=None,
              sroles=None, use_names: bool = True, cid: str | None = None) -> ArrCtx:
    """ArrCtx for circuit `c`: I6 structures (declared mode unless `roles`), hierarchy, canonical rank, pair classes,
    Z-src (seeds, levels, ZS, ZL, ZLO, ZLM)."""
    from .canon import canonical_order, device_colours
    from .hierarchy import build_hierarchy
    from .recognize import recognize
    if st is None or getattr(st, "version", "r2") != "r3":
        st = recognize(c, roles=roles) if roles is not None else recognize(c, mode="declared")
    rm = roles if roles is not None else st.roles
    hier = hier if hier is not None else build_hierarchy(c, st, rm)
    order = canonical_order(c, rm)
    rank = {n: i for i, n in enumerate(order)}
    col = device_colours(c, rm)
    rails = frozenset(n for n, r in rm.roles.items() if r.role in ("supply", "ground"))
    body = frozenset(n for n, r in rm.roles.items() if r.role == "body")
    pc = classify_pairs(st)
    ctx = ArrCtx(cid=cid or c.name, c=c, st=st, rm=rm, hier=hier, h=stage_view(c, hier, rank, col), rank=rank,
                 by={d.name: d for d in c.devices}, rails=rails, body=body, pc=pc, pairs0=default_pairset(pc, sym),
                 seed_block=seed_block, cfg=cfg)
    if sroles is None:
        sroles = {n: {"bias": "bias_ref", "signal_in": "sig_in", "control_in": "gate_ext"}.get(r.role, r.role)
                  for n, r in rm.roles.items()}
    ctx.sroles = dict(sroles)
    groups = [[p] for p in sorted(ctx.pairs0.hard | ctx.pairs0.soft)]
    ctx.z = zsrc(c, ctx, groups, sroles, use_names=use_names)
    return ctx


def with_blocks(ctx, blocks, roles_of=None) -> ArrCtx:
    """A copy of ctx whose stage units are the given device blocks (roles from oles_of {block index: role}, else
    the role of the hierarchy leaf contributing most devices); devices outside every block become relation devices;
    Z-src arrangements recomputed on the new units."""
    from .canon import device_colours
    col = device_colours(ctx.c, ctx.rm)
    leaf_role = {d: n.role for n in ctx.hier.leaves() for d in n.devices}
    kind = {d.name: d.kind for d in ctx.c.devices}
    raw = []
    for i, b in enumerate(blocks):
        devs = sorted(set(b), key=lambda d: ctx.rank[d])
        if not devs:
            continue
        if roles_of and i in roles_of:
            role = roles_of[i]
        else:
            cnt = defaultdict(int)
            for d in devs:
                cnt[leaf_role.get(d, "other")] += 1
            role = max(sorted(cnt), key=lambda r: cnt[r])
        raw.append((tuple(sorted(str(col.get(d, "")) for d in devs)), ctx.rank[devs[0]], devs, role))
    raw.sort(key=lambda t: (t[0], t[1]))
    units, ids, stage_of = {}, [], {}
    for i, (sig, _, devs, role) in enumerate(raw):
        uid = f"S{i + 1}"
        units[uid] = Unit(uid, tuple(devs), role, sig, sum(1 for d in devs if kind[d] != "cap"))
        ids.append(uid)
        for d in devs:
            stage_of[d] = uid
    rel = tuple(sorted((d for d in kind if d not in stage_of), key=lambda d: ctx.rank[d]))
    new = replace(ctx, h=StageView(units=units, stage_ids=ids, relations=rel, stage_of=stage_of, kind_of=kind),
                  infos=None, cache=None, side_fn=None)
    groups = [[p] for p in sorted(new.pairs0.hard | new.pairs0.soft)]
    new.z = zsrc(new.c, new, groups, new.sroles)
    return new


# --------------------------------------------------------------------------------------------- Z-src (§2.4)
@dataclass
class Zsrc:
    seeds: tuple
    seed_rule: str                    # sources+ports | sources+names | sources | gate_ext | input_stages | role_order
    levels: dict                      # device -> BFS level
    sinks: tuple
    direction: Direction
    main_path: frozenset              # nets on the shortest seed -> sink path
    order: dict                       # device -> semantic rank (Z-src level)
    ZS: Arrangement = None
    ZL: Arrangement = None
    ZLO: Arrangement = None
    ZLM: Arrangement = None


def _skip(d, r, n, rails, body):
    return n in rails or n in body or (d.kind in ("nmos", "pmos") and r == "b")


def bfs_levels(c, starts, rails, pairs, body=frozenset()):
    """judge 2 J1_lvl.py::bfs_levels: hop distance over non-rail, non-body nets (MOS bulk pins skipped) from the seed
    devices; unreached devices get max + 1; both members of an accepted pair take the smaller level."""
    net_devs = {}
    for d in c.devices:
        for r, n in d.pins.items():
            if _skip(d, r, n, rails, body):
                continue
            net_devs.setdefault(n, []).append(d.name)
    dn = {d.name: d for d in c.devices}
    dist = {s: 0 for s in starts}
    q = deque(starts)
    while q:
        u = q.popleft()
        for r, n in dn[u].pins.items():
            if _skip(dn[u], r, n, rails, body):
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


def zsrc_seeds(c, ctx, sroles, use_names=True):
    """METHOD_V3 §2.4 seed precedence: sources; declared in-ports (not bias_ref) else (C-raw only) devices on
    'in'-named nets; then the name-free fallbacks (gate-only external nets, input stages, role order)."""
    from .recognize import _classify_port_r3
    rank, rails = ctx.rank, ctx.rails
    canon = sorted(c.devices, key=lambda d: rank[d.name])
    s1 = [d.name for d in canon if d.kind in ("vsrc", "isrc")]
    decl = [p.name for p in getattr(getattr(c, "interface", None), "ports", []) or []
            if getattr(p, "direction", None) == "in" and getattr(p, "source", "") in ("declared", "cli")]
    decl = [n for n in decl if sroles.get(n) != "bias_ref" and n not in rails]
    s2 = [d.name for d in canon if any(n in decl for n in d.pins.values())]
    s3 = []
    if not s2 and use_names:
        ins = {n for n in c.nets() if n not in rails and _classify_port_r3(n, c) == "in"}
        s3 = [d.name for d in canon if any(n in ins for n in d.pins.values())]
    seeds = list(dict.fromkeys(s1 + (s2 or s3)))
    rule = ("sources+ports" if s2 else "sources+names" if s3 else "sources") if seeds else None
    if not seeds:
        ext = {n for n, r in sroles.items() if r in ("gate_ext", "sig_in")}
        seeds = [d.name for d in canon if d.kind in ("nmos", "pmos", "npn", "pnp", "vcvs", "vccs")
                 and any(n in ext for r, n in d.pins.items() if r in ("g", "b", "cp", "cn"))]
        rule = "gate_ext" if seeds else None
    if not seeds:
        h = ctx.h
        seeds = [d for s in h.stage_ids if h.units[s].role == "input" for d in h.units[s].devices]
        rule = "input_stages" if seeds else "role_order"
    return tuple(seeds), rule


def zsrc_sinks(c, ctx, levels, use_names=True):
    from .recognize import _classify_port_r3
    rank, rails = ctx.rank, ctx.rails
    canon = sorted(c.devices, key=lambda d: rank[d.name])
    decl = [p.name for p in getattr(getattr(c, "interface", None), "ports", []) or []
            if getattr(p, "direction", None) == "out" and getattr(p, "source", "") in ("declared", "cli")]
    sk = [d.name for d in canon if any(n in decl for n in d.pins.values())]
    if not sk and use_names:
        outs = {n for n in c.nets() if n not in rails and _classify_port_r3(n, c) == "out"}
        sk = [d.name for d in canon if any(n in outs for n in d.pins.values())]
    if not sk and levels:
        mx = max(levels.values())
        sk = [d.name for d in canon if levels[d.name] == mx]
    return tuple(sk)


def main_path(c, rails, seeds, sinks, rank, body=frozenset()):
    """Nets on the shortest seed -> sink path in the device-net graph (BFS in canonical order; first sink reached)."""
    if not seeds or not sinks:
        return frozenset()
    dn = {d.name: d for d in c.devices}
    net_devs = {}
    for d in sorted(c.devices, key=lambda d: rank[d.name]):
        for r, n in d.pins.items():
            if _skip(d, r, n, rails, body):
                continue
            net_devs.setdefault(n, []).append(d.name)
    sinks_s = set(sinks)
    par = {s: None for s in seeds}
    q = deque(sorted(seeds, key=lambda x: rank[x]))
    hit = next((s for s in q if s in sinks_s), None)
    while q and hit is None:
        u = q.popleft()
        for r, n in sorted(dn[u].pins.items()):
            if _skip(dn[u], r, n, rails, body):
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


def zsrc(c, ctx, groups, sroles, use_names=True) -> Zsrc:
    """Z-src seeds, BFS levels, sinks, direction, main path and the ZS / ZL / ZLO / ZLM arrangements."""
    h = ctx.h
    pairs = [tuple(p) for g in groups for p in g]
    seeds, rule = zsrc_seeds(c, ctx, sroles, use_names)
    if rule == "role_order":
        lv = {}
        for s in h.stage_ids:
            for d in h.units[s].devices:
                lv[d] = ROLE_RANK.get(h.units[s].role, 4)
        mx = max(lv.values()) if lv else 0
        for d in c.devices:
            lv.setdefault(d.name, mx + 1)
    else:
        lv = bfs_levels(c, list(seeds), ctx.rails, pairs, ctx.body)
    sinks = zsrc_sinks(c, ctx, lv, use_names)
    z = Zsrc(seeds=seeds, seed_rule=rule, levels=lv, sinks=sinks,
             direction=Direction(seeds=seeds, sinks=sinks, source="zsrc"),
             main_path=main_path(c, ctx.rails, seeds, sinks, ctx.rank, ctx.body), order=dict(lv))
    z.ZS, z.ZL, z.ZLO, z.ZLM = zs_arrangement(h, lv), zl_arrangement(c, h, lv, ctx.rank), zlo_arrangement(h, lv), \
        zlm_arrangement(c, h, lv, ctx.rank)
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
    by = defaultdict(list)
    for d in c.devices:
        by[lv[d.name]].append(d.name)
    ids = []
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
    """ZLO: the ZS blocks ordered by (min, median member level, WL signature), col_mode 'level'; undecorated."""
    def key(s):
        ds = h.units[s].devices
        lvs = [lv[d] for d in ds]
        return (min(lvs), statistics.median(lvs), h.units[s].sig)
    order = sorted(h.stage_ids, key=key)
    part = [(s,) for s in order]
    return make_arr(h, part, range(len(part)), col_mode="level", source="zlo")


def zlm_arrangement(c, h, lv, rank, kmax=K_MAX) -> Arrangement:
    """ZLM: consecutive BFS levels merged greedily, left to right, into blocks of <= K_max non-capacitor devices;
    ordered by level; undecorated."""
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
def shared_nets(by, h, b1, b2, rails):
    n1 = {n for d in h.devices_of(b1) for n in by[d].pins.values() if n not in rails}
    n2 = {n for d in h.devices_of(b2) for n in by[d].pins.values() if n not in rails}
    return n1 & n2


def _satellite_rule(a: Arrangement, ctx, side_fn=None):
    """Each block with <= 2 non-capacitor devices attaches to the larger block (> 2) with which it shares the most
    non-rail nets; ties: nearest in the arrangement's order, then canonical (block signature). Side from side_fn (the
    host's cached leaf), else left iff the satellite came first. Returns [(block, host, side)] sorted."""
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
            sh = shared_nets(ctx.by, h, a.partition[i], a.partition[j], ctx.rails)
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


def undecorated_sat_only(a: Arrangement) -> Arrangement:
    """Satellites off: satellite blocks return to the main band next to their host (their side)."""
    order = list(a.order)
    for b, hst, side in a.satellites:
        if hst in order:
            i = order.index(hst)
            order.insert(i if side == "L" else i + 1, b)
        else:
            order.append(b)
    return replace(a, order=tuple(order), satellites=())


def with_satellites(a: Arrangement, ctx, side_fn=None) -> Arrangement:
    """Apply the satellite rule to `a` without touching its bands (beam's 'satellite on' move)."""
    a = undecorated_sat_only(a)
    sats = _satellite_rule(a, ctx, side_fn)
    ss = {s[0] for s in sats}
    return replace(a, order=tuple(b for b in a.order if b not in ss), top=tuple(b for b in a.top if b not in ss),
                   bottom=tuple(b for b in a.bottom if b not in ss),
                   mirror=frozenset(b for b in a.mirror if b not in ss), satellites=tuple(sats))


def _all_devices_bias(h, block):
    ds = [d for d in h.devices_of(block) if d in h.stage_of]
    return bool(ds) and all(h.units[h.stage_of[d]].role in BAND_ROLES for d in ds)


def decorate(a: Arrangement, ctx, side_fn=None, satellites=True, band=True) -> Arrangement:
    """M17 zero-LLM satellite + band rule (§2.3); never applied to an LLM slot. The input is first undecorated, then
    satellites, then the band rule: a block whose stages all have the I6 role bias / reference goes to the bottom band
    (unless that would empty the main band). cfg.decorate False (M17 ablation) returns the undecorated arrangement;
    cfg.decorate_band False (redesign 'satonly') keeps satellites only."""
    h = ctx.h
    a = undecorated(a)
    cfg = getattr(ctx, "cfg", None)
    if cfg is not None and not _flag(cfg, "decorate", True):
        return a
    if cfg is not None and _flag(cfg, "decorate_band", True) is False:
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


def _flag(cfg, name, default):
    if isinstance(cfg, dict):
        return cfg.get(name, default)
    if hasattr(cfg, name):
        return getattr(cfg, name)
    if hasattr(cfg, "has") and name in ("decorate", "decorate_band"):     # EngineConfig: N2S_ABL nodecorate / satonly
        if name == "decorate":
            return not cfg.has("nodecorate")
        return not cfg.has("satonly")
    return default


# --------------------------------------------------------------------------------------------- generators
def _rng(ctx, tag):
    s = hashlib.sha256(f"{ctx.cid}|{ctx.seed_block}|{tag}".encode()).hexdigest()
    return random.Random(int(s[:16], 16))


def arrangements_random(ctx, k, exclude=(), tag="rand", base=None, max_draws=400):
    """rand<k>: uniformly random permutations of the ZS blocks, decorated, deduplicated by Arrangement.key."""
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


gen_rand = arrangements_random


class ReserveStream:
    """Shared refill stream (both arms; MF14): rand over the decorated ZS blocks with seed
    sha256(circuit | seed block | 'reserve'); keys already in the pool are skipped; draws logged."""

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
    """part (i): the best merge of two ZS-adjacent stages sharing non-rail nets (most shared nets, union within K_max;
    ties leftmost)."""
    h, zs = ctx.h, ctx.z.ZS
    blocks = [zs.partition[i] for i in zs.order]
    best = None
    for i in range(len(blocks) - 1):
        u = blocks[i] + blocks[i + 1]
        if h.n_core(u) > K_MAX:
            continue
        sh = len(shared_nets(ctx.by, h, blocks[i], blocks[i + 1], ctx.rails))
        if sh and (best is None or sh > best[0]):
            best = (sh, i)
    if best is None:
        return None
    i = best[1]
    return blocks[:i] + [blocks[i] + blocks[i + 1]] + blocks[i + 2:]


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
            sh = len(shared_nets(ctx.by, h, blocks[i], blocks[i + 1], ctx.rails))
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
    """part<k> partitions: (i) merge alternative, (ii) agglomerative to the target block count, (iii) ZLM. Accepted
    pairs atomic, K_max 16, ordered by Z-src level; undecorated."""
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
    """beam neighbourhood: adjacent block swap, band move (main <-> top / bottom), block mirror, satellite on/off.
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


def prox_enumerate(ctx, limit=PROX_MAX):
    """prox candidate set (§2.4; ranking by place.proxy_score in WP-P): main-band orders (all if <= 5 blocks, else the
    base order, its adjacent swaps (<= 32) and 64 random orders) x band of bias/reference blocks {main, bottom} x
    mirror subsets of <= 2 blocks x satellites on/off, over the ZS, ZLM and part(ii) partitions. Deterministic; at
    most `limit` distinct keys (excess sampled with the circuit's 'prox' stream, the first kept)."""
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
        head, rest = cands[:1], cands[1:]
        rng.shuffle(rest)
        cands = head + rest[:limit - 1]
    return cands


# --------------------------------------------------------------------------------------------- from_plan (LLM slots)
def split_union(ctx, units, kmax=K_MAX):
    """Split a stage union above K_max along stage boundaries: canonical balanced min-cut on the stage graph (CP-SAT,
    one worker, seed 0; edge weight = shared non-rail nets; first unit fixed to side 0), recursively."""
    from .hierarchy import _min_cut
    h = ctx.h
    units = sorted(units, key=lambda u: (h.units[u].sig, _uid_key(u)))
    if h.n_core(units) <= kmax or len(units) <= 1:
        return [tuple(sorted(units, key=_uid_key))]
    macs = [set(h.units[u].devices) for u in units]

    class _RM:
        @staticmethod
        def is_rail(n):
            return n in ctx.rails

        @staticmethod
        def is_body(n):
            return n in ctx.body
    side = _min_cut(macs, ctx.by, _RM, kmax, [h.units[u].sig for u in units])
    A = [u for u, s in zip(units, side) if s == 0]
    B = [u for u, s in zip(units, side) if s == 1]
    if not A or not B:
        return [tuple(sorted(units, key=_uid_key))]
    return split_union(ctx, A, kmax) + split_union(ctx, B, kmax)


def from_plan(raw, ctx) -> dict:
    """Structural part of METHOD_V3 validate_plan (§2.5 table; WP-J adds names, direction, port roles and status):
    blocks cover the stages exactly once (first occurrence wins; unknown ids dropped), uncovered stages appended as
    singleton blocks by Z-src rank, unions above K_max split on stage boundaries, attach_to accepted only for blocks of
    <= 2 non-capacitor devices next to a larger block, orders made permutations (missing blocks appended by Z-src
    rank), pair verdicts kept only on soft candidates (hard-pair verdicts dropped and counted). Returns {'blocks',
    'arrangements', 'pair_verdicts', 'order', 'coverage', 'repairs', 'valid'}."""
    rep = {"unknown_stage": 0, "dup_stage": 0, "uncovered_stages": 0, "split_unions": 0, "unknown_block": 0,
           "order_appended": 0, "attach_rejected": 0, "llm_hard_verdicts_dropped": 0, "llm_new_pairs_dropped": 0,
           "invalid_reason": None}
    out = {"blocks": [], "arrangements": [], "pair_verdicts": [], "order": {}, "coverage": 0.0, "repairs": rep,
           "valid": False, "block_words": []}
    if not isinstance(raw, dict):
        rep["invalid_reason"] = "parse"
        return out
    h, pc = ctx.h, ctx.pc
    stages = set(h.stage_ids)
    seen, blocks = set(), []
    for b in raw.get("blocks") or []:
        if not isinstance(b, dict):
            continue
        st_ = []
        for s in b.get("stages") or []:
            if s not in stages:
                rep["unknown_stage"] += 1
                continue
            if s in seen:
                rep["dup_stage"] += 1
                continue
            seen.add(s)
            st_.append(s)
        w = str(b.get("function") or "other").lower()
        out["block_words"].append(w if w in FUNCTION_WORDS else "other")
        if st_:
            blocks.append({"id": str(b.get("id", f"B{len(blocks) + 1}")), "stages": st_, "function": w,
                           "attach_to": b.get("attach_to"), "side": b.get("side")})
    coverage = len(seen) / max(1, len(stages))
    out["coverage"] = coverage
    if coverage < 0.5:
        rep["invalid_reason"] = f"coverage {coverage:.2f}"
        return out
    lv = ctx.z.levels

    def zrank(units):
        ds = h.devices_of(units)
        return (sum(lv[d] for d in ds) / max(1, len(ds)), h.block_sig(units))
    for s in sorted(stages - seen, key=lambda s: zrank((s,))):
        rep["uncovered_stages"] += 1
        blocks.append({"id": f"U{s}", "stages": [s], "function": "other", "attach_to": None, "side": None})
    blocks2 = []
    for b in blocks:
        parts = split_union(ctx, b["stages"]) if h.n_core(b["stages"]) > K_MAX else [tuple(b["stages"])]
        if len(parts) > 1:
            rep["split_unions"] += 1
        for k, p in enumerate(parts):
            blocks2.append(dict(b, id=b["id"] if k == 0 else f"{b['id']}.{k}", stages=list(p),
                                attach_to=b["attach_to"] if len(parts) == 1 else None))
    out["blocks"] = blocks2
    idx = {b["id"]: i for i, b in enumerate(blocks2)}
    part = [tuple(b["stages"]) for b in blocks2]
    sats = []
    for i, b in enumerate(blocks2):
        t = b.get("attach_to")
        if t is None:
            continue
        if h.n_core(part[i]) > 2 or t not in idx or idx[t] == i or h.n_core(part[idx[t]]) <= 2:
            rep["attach_rejected"] += 1
            continue
        side = "L" if str(b.get("side") or "").lower().startswith("l") else "R"
        sats.append((i, idx[t], side))
    satset = {s[0] for s in sats}

    def arr_from(spec, k):
        if not isinstance(spec, dict):
            return None
        top = [idx[x] for x in spec.get("top") or [] if x in idx and idx[x] not in satset]
        bottom = [idx[x] for x in spec.get("bottom") or [] if x in idx and idx[x] not in satset and idx[x] not in top]
        order = []
        for x in spec.get("order") or []:
            if x not in idx:
                rep["unknown_block"] += 1
                continue
            j = idx[x]
            if j in satset or j in top or j in bottom or j in order:
                continue
            order.append(j)
        missing = [j for j in range(len(part)) if j not in order and j not in top and j not in bottom and j not in satset]
        if missing:
            rep["order_appended"] += len(missing)
        order += sorted(missing, key=lambda j: zrank(part[j]))
        if not order and (top or bottom):
            order, top, bottom = top + bottom, [], []
        mirror = [idx[x] for x in spec.get("mirror") or [] if x in idx and idx[x] not in satset]
        return make_arr(h, part, order, top, bottom, mirror, sats, source=f"llm{k}", rank=k)
    arrs = []
    a0 = arr_from(raw.get("primary") or {}, 0)
    if a0 is not None:
        arrs.append(a0)
    for k, alt in enumerate((raw.get("alternatives") or [])[:2]):
        a = arr_from(alt, k + 1)
        if a is not None:
            arrs.append(a)
    out["arrangements"] = arrs
    soft_q = set(pc.soft) | set(pc.unenforced)
    for v in raw.get("pair_verdicts") or []:
        if not isinstance(v, dict):
            continue
        p = tuple(sorted((str(v.get("a")), str(v.get("b")))))
        verdict = v.get("verdict")
        if p in pc.hard:
            rep["llm_hard_verdicts_dropped"] += 1
            continue
        if p not in soft_q or verdict not in ("mirror", "do_not_mirror"):
            rep["llm_new_pairs_dropped"] += 1
            continue
        out["pair_verdicts"].append((p, verdict))
    if arrs:
        a = arrs[0]
        pos = {b: i for i, b in enumerate(list(a.order) + list(a.top) + list(a.bottom))}
        for b, hst, _ in a.satellites:
            pos[b] = pos.get(hst, len(pos))
        for b, units in enumerate(a.partition):
            for d in h.devices_of(units):
                out["order"][d] = pos.get(b, len(pos))
    out["valid"] = bool(arrs)
    return out


def arrangement_blocks(ctx, a: Arrangement) -> list:
    """Device lists of the arrangement's blocks (partition order)."""
    return [list(ctx.h.devices_of(b)) for b in a.partition]


__all__ = ["K_MAX", "T_MIN", "HARD_MARGIN", "ROLE_RANK", "PairClasses", "classify_pairs", "PairSet",
           "default_pairset", "soft_edit", "matched_edit", "Unit", "StageView", "stage_view", "Arrangement",
           "Direction", "make_arr", "block_title", "undecorated", "ArrCtx", "build_ctx", "Zsrc", "bfs_levels",
           "zsrc_seeds", "zsrc_sinks", "main_path", "zsrc", "zs_arrangement", "zl_arrangement", "zlo_arrangement",
           "zlm_arrangement", "shared_nets", "decorate", "with_satellites", "undecorated_sat_only",
           "arrangements_random", "gen_rand", "ReserveStream", "merge_alternatives", "agglomerate", "alt_partitions",
           "gen_part", "arrangement_neighbours", "prox_enumerate", "split_union", "from_plan", "arrangement_blocks",
           "with_blocks", "FUNCTION_WORDS"]
