"""Net roles and rail inference (WP-H; I6 §4.2-4.3, §4.8; ROUND3_PLAN.md §2.1 item 6 "Roles are explicit").

A RoleMap (mode 'declared' | 'name_free' | 'gold') is passed as an argument everywhere that today calls
netlist.is_supply / is_ground (recognize, place.analyze_devices / symmetry_groups / _place_single / place,
realize.choose_symbol / _place_rail, route, metrics / pipeline.evaluate, hierarchy.build_hierarchy); there is no
ambient context variable (netlist.rail_context becomes a shim that builds a RoleMap, `from_rail_context`).

Fixed inference order (I6 §4.2): S1 declare -> S2 rails R0 (body), R1, R2 (only with parsed pure-DC values), R3 ->
... -> S8 control-net roles. Declared rails are never removed by topology; inferred supplies keep their name and become
separate supply domains; body nets are drawn as named nets (railspec 'body').

Rules (I6 §4.3; side S = P for a supply candidate, N for a ground candidate; terminal classes g, Ps/Pb/Pd, Ns/Nb/Nd,
R (two-terminal element), X (subckt pin)):
  R0 body   a non-declared net whose terminals are all MOS bulks -> 'body' (not a rail, not a supply domain)
  R1 well   foreign_S >= 2 (or >= 1 with an S-source), no S-drain, no opposite source/bulk, no X pin; or foreign_S >= 2
            and dominant (>= 4 S-sources, odd terminals <= 1/4 of the own terminals)
  R2 source an ideal V source to an anchor rail with a parsed, pure DC value (no waveform, no AC spec), no gate, no
            S-drain, >= 2 other terminals. Disabled whenever the value is unavailable (empty)
  R3 multi  no S-drain, no R/L/I element to a same-side anchor or a stronger R3 candidate, no R/L element to a non-rail
            node (round 6b: fed from an internal node = internal), no gate and no opposite
            source/bulk unless dominant, an opposite-drain node with <= 3 S-devices is externally fed; and >= 2 devices
            with source and bulk on the net, or >= 3 devices with an S-source/bulk or an opposite drain
  R4 (passive hub) is removed.
  Ambiguity: a non-rail net fed by exactly one S-channel device from a rail, carrying >= 2 S-sources including a diode
  reference, is recorded with alternatives ('switched local supply', 'tail'); it is never a rail.
Margins: declared inf; R1/R2/R3 log1p(#own terminals) - log1p(#odd terminals); R0 log1p(#bulks); ambiguous 0.
confidence = logistic(margin) (uncalibrated; RoleMap.calibrated says so).

S8 control roles (I6 §4.8), on undriven nets (only gates/bases/sense pins; capacitors ignored):
  signal_in  gates a device of an accepted differential seed or a bank (checked first)
  bias       gates >= 1 tail, mirror member, cascode upper or shared-gate accepted pair, otherwise only rail-sourced
             devices
  control_in everything else (switch gates, clocks, single-ended inputs)
Driven nets are 'internal' ('signal_out' is assigned by the hierarchy, S10).

Naming note: I6 §4.2 calls the declaration record `RailDecl`; it is `DeclaredRails` here because netlist.RailDecl
(ROUND3_PLAN.md §2.2) is the per-net interface record.

Contract note (WP0 skeleton test): every function of this module raises NotImplementedError for an unsupported mode.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from typing import Mapping

NET_ROLES = ("supply", "ground", "body", "bias", "signal_in", "control_in", "signal_out", "internal")
RULES = ("declared", "R0", "R1", "R2", "R3", "S8", "S10", "gold")
MODES = ("declared", "name_free", "gold")
RAIL_ROLES = ("supply", "ground")
INF = float("inf")

_MOS = ("nmos", "pmos")
_BJT = ("npn", "pnp")
_TR = _MOS + _BJT
# a parsed pure-DC source value: optional 'dc', one number with an optional SPICE scale / unit suffix
_DC_VALUE = re.compile(r"^\s*(dc\s*)?[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?[a-z]*\s*$", re.I)


def logistic(margin: float) -> float:
    """Uncalibrated confidence of a margin score (1.0 for an infinite margin)."""
    if margin == INF:
        return 1.0
    if margin == -INF:
        return 0.0
    if margin != margin:                     # NaN: no evidence either way
        raise NotImplementedError("roles.logistic: margin is NaN")
    return 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, margin))))


@dataclass(frozen=True)
class NetRole:
    net: str
    role: str                     # one of NET_ROLES
    rule: str                     # one of RULES
    margin: float = float("inf")  # evidence margin (uncalibrated); inf for declared
    confidence: float = 1.0       # logistic(margin) until calibrated (RoleMap.calibrated says which)
    alternatives: tuple = ()      # (role, reason) pairs
    domain: str | None = None     # supply domain (I2), e.g. 'VIN1'


@dataclass(frozen=True)
class RoleMap:
    mode: str                                         # one of MODES
    roles: Mapping = field(default_factory=dict)      # net -> NetRole
    calibrated: bool = False

    def role(self, n: str) -> str | None:
        if self.mode not in MODES:
            raise NotImplementedError(f"RoleMap mode {self.mode!r} (known: {MODES})")
        r = self.roles.get(n)
        return r.role if r is not None else None

    def is_supply(self, n: str) -> bool:
        if self.mode not in MODES:
            raise NotImplementedError(f"RoleMap mode {self.mode!r} (known: {MODES})")
        r = self.roles.get(n)
        return r is not None and r.role == "supply"

    def is_ground(self, n: str) -> bool:
        if self.mode not in MODES:
            raise NotImplementedError(f"RoleMap mode {self.mode!r} (known: {MODES})")
        r = self.roles.get(n)
        return r is not None and r.role == "ground"

    def is_rail(self, n: str) -> bool:
        if self.mode not in MODES:
            raise NotImplementedError(f"RoleMap mode {self.mode!r} (known: {MODES})")
        r = self.roles.get(n)
        return r is not None and r.role in RAIL_ROLES

    def is_body(self, n: str) -> bool:
        if self.mode not in MODES:
            raise NotImplementedError(f"RoleMap mode {self.mode!r} (known: {MODES})")
        r = self.roles.get(n)
        return r is not None and r.role == "body"

    def rails(self) -> tuple:
        """(supply nets, ground nets) as sorted tuples."""
        if self.mode not in MODES:
            raise NotImplementedError(f"RoleMap mode {self.mode!r} (known: {MODES})")
        sup = sorted(n for n, r in self.roles.items() if r.role == "supply")
        gnd = sorted(n for n, r in self.roles.items() if r.role == "ground")
        return tuple(sup), tuple(gnd)

    def key(self) -> str:
        """Stable hash for caches and result rows (mode + every (net, role, rule))."""
        if self.mode not in MODES:
            raise NotImplementedError(f"RoleMap mode {self.mode!r} (known: {MODES})")
        items = sorted((n, r.role, r.rule) for n, r in self.roles.items())
        blob = repr((self.mode, items)).encode()
        return hashlib.sha256(blob).hexdigest()[:16]


@dataclass(frozen=True)
class DeclaredRails:
    """S1 output (I6 §4.2 'RailDecl'): declared ground / supply nets with their logged source."""
    ground: frozenset = frozenset()
    supply: frozenset = frozenset()
    source: Mapping = field(default_factory=dict)     # net -> 'node0' | 'global' | 'i2_spec' | 'name_list' | ...


# ------------------------------------------------------------------------------------------------ terminal classes
# pin helpers live in recognize.py (module-level helpers of this stub module would trip the WP0 skeleton check)
from .recognize import _conns, _ctrl, _drn, _other_end, _side, _src  # noqa: E402


def term_class(d, r) -> str:
    """g (senses the net), Ps/Pb/Pd, Ns/Nb/Nd (transistor terminals by polarity), R (element), X (subckt pin)."""
    k = d.kind
    if k in _MOS:
        if r not in ("d", "g", "s", "b"):
            raise NotImplementedError(f"roles.term_class: MOS pin role {r!r}")
        return "g" if r == "g" else _side(d) + r
    if k in _BJT:
        if r == "b":
            return "g"
        return _side(d) + ("s" if r == "e" else "d")
    if k in ("vcvs", "vccs") and r in ("cp", "cn"):
        return "g"
    if k in ("subckt", "blackbox", "generic"):
        return "X"
    return "R"


def is_pure_dc(d) -> bool:
    """True iff the source carries a parsed, pure DC value (R2 gate; an empty value is not DC)."""
    v = (d.params or {}).get("value", "")
    v = getattr(v, "text", v)          # Canon (WP-B) or raw text
    if v is not None and not isinstance(v, (str, int, float)):
        raise NotImplementedError(f"roles.is_pure_dc: value of type {type(v).__name__}")
    return bool(_DC_VALUE.match("" if v is None else str(v)))


# ------------------------------------------------------------------------------------------------ S1 declare
def declare(c, mode: str = "declared", i2_spec=None) -> DeclaredRails:
    """S1: node 0, .global nets, the I2 port-binding spec's domains and (declared mode) the rail name lists.

    `i2_spec` may be a mapping {'supply': [...], 'ground': [...]} given explicitly by the user (cli / I2 spec); in
    name_free mode only node 0 and such an explicit spec (plus interface rails of source declared / cli / i2_spec)
    are declared. Gold mode reads `c.meta['gold_roles']` ({net: role}) or `i2_spec`."""
    if mode not in MODES:
        raise NotImplementedError(f"roles.declare mode {mode!r} (known: {MODES})")
    from .netlist import is_ground_by_name, is_supply_by_name
    nets = set(c.nets())
    ground, supply, source = set(), set(), {}

    def add(n, side, src):
        if n not in nets or n in ground or n in supply:
            return
        (ground if side == "ground" else supply).add(n)
        source[n] = src

    if "0" in nets:
        add("0", "ground", "node0")
    if mode == "gold":
        gold = dict((getattr(c, "meta", None) or {}).get("gold_roles") or {})
        if not gold and i2_spec is None:
            raise NotImplementedError("gold roles need an annotation source (c.meta['gold_roles'] or i2_spec; WP-I)")
        for n, r in sorted(gold.items()):
            if r in ("supply", "ground"):
                add(n, r, "gold")
    explicit = ("declared", "cli", "i2_spec")
    iface = getattr(c, "interface", None)
    if iface is not None:
        for n, rd in sorted((getattr(iface, "rails", None) or {}).items()):
            kind = getattr(rd, "kind", None)
            src = getattr(rd, "source", "declared")
            if mode == "name_free" and src not in explicit:
                continue
            if kind in ("ground", "negsupply"):
                add(n, "ground", src)
            elif kind == "supply":
                add(n, "supply", src)
        for p in getattr(iface, "ports", None) or []:
            src = getattr(p, "source", "inferred")
            if mode == "name_free" and src not in explicit:
                continue
            if getattr(p, "role", None) in ("ground", "negsupply"):
                add(p.name, "ground", src)
            elif getattr(p, "role", None) == "supply":
                add(p.name, "supply", src)
    if i2_spec is not None:
        spec = i2_spec if isinstance(i2_spec, Mapping) else {"supply": getattr(i2_spec, "supply", ()),
                                                              "ground": getattr(i2_spec, "ground", ())}
        for n in sorted(spec.get("ground") or ()):
            add(n, "ground", "i2_spec")
        for n in sorted(spec.get("supply") or ()):
            add(n, "supply", "i2_spec")
    if mode == "declared":
        glob = set(getattr(c, "globals", None) or ())
        for n in sorted(nets):
            if is_ground_by_name(n):
                add(n, "ground", "global" if n in glob else "name_list")
            elif is_supply_by_name(n):
                add(n, "supply", "global" if n in glob else "name_list")
    return DeclaredRails(frozenset(ground), frozenset(supply), dict(source))


# ------------------------------------------------------------------------------------------------ S2 rails
def infer_roles(c, decl: DeclaredRails | None = None, mode: str = "declared") -> RoleMap:
    """S1-S2: rail part of the RoleMap (R0 body, R1, R2 gated on parsed DC values, R3) plus ambiguity records.

    Nets that are neither rails, body nets nor ambiguous are absent from the returned map (control_roles adds them)."""
    if mode not in MODES:
        raise NotImplementedError(f"roles.infer_roles mode {mode!r} (known: {MODES})")
    decl = decl if decl is not None else declare(c, mode)
    cn = _conns(c)
    allnets = sorted(cn)
    supply = {n for n in decl.supply if n in cn}
    ground = {n for n in decl.ground if n in cn}
    evidence = {}                                   # net -> (side, rule, margin)
    cnts = {n: Counter(term_class(d, r) for d, r in cn[n]) for n in allnets}

    # R0 body: every terminal is a MOS bulk (declared rails are never re-typed)
    body = {}
    for n in allnets:
        if n in supply or n in ground:
            continue
        if cn[n] and all(d.kind in _MOS and r == "b" for d, r in cn[n]):
            body[n] = math.log1p(len(cn[n]))
    nets = [n for n in allnets if n not in supply and n not in ground and n not in body]

    def anchors(side):
        return supply if side == "P" else ground

    def excl(n, side):
        cnt = cnts[n]
        opp = "N" if side == "P" else "P"
        return bool(cnt[opp + "b"] or cnt[opp + "s"] or cnt["X"])

    def dominant(n, side):
        cnt = cnts[n]
        opp = "N" if side == "P" else "P"
        own = cnt[side + "s"] + cnt[side + "b"]
        odd = cnt["g"] + cnt[opp + "s"] + cnt[opp + "b"] + cnt[side + "d"]
        return cnt[side + "s"] >= 4 and 4 * odd <= own and not cnt["X"]

    def margin(n, side):
        cnt = cnts[n]
        own = cnt[side + "s"] + cnt[side + "b"]
        odd = sum(cnt.values()) - own
        return math.log1p(own) - math.log1p(odd)

    def r1(n, side):
        cnt = cnts[n]
        foreign = sum(1 for d, r in cn[n] if term_class(d, r) == side + "b" and _src(d) != n and _drn(d) != n)
        ok = (foreign >= 2 or (foreign >= 1 and cnt[side + "s"] >= 1)) and not cnt[side + "d"] and not excl(n, side)
        return ok or (foreign >= 2 and dominant(n, side))

    def r2(n, side):
        cnt = cnts[n]
        if cnt["g"] or excl(n, side) or cnt[side + "d"]:
            return False
        rails = supply | ground
        vs = [d for d, r in cn[n] if d.kind == "vsrc" and _other_end(d, r) in rails and is_pure_dc(d)]
        if not vs or len(cn[n]) - len(vs) < 2:
            return False
        has_pol = cnt["Ps"] + cnt["Pb"] + cnt["Ns"] + cnt["Nb"]
        return bool(cnt[side + "s"] + cnt[side + "b"]) or (not has_pol and side == "P")

    def tail_test(n, side, extra=()):
        anc = anchors(side) | set(extra)
        return any(d.kind in ("res", "ind", "isrc") and _other_end(d, r) in anc for d, r in cn[n])

    def fed_from_node(n):
        # round 6b (dev ag_642: net42, the tied sources of M7/M8, fed through R2 from the internal node net8, was a
        # supply and the brief called it a rail): a net fed through a resistor / inductor from a non-rail node is an
        # internal node, not a separate supply domain
        rails_now = supply | ground
        return any(d.kind in ("res", "ind") and _other_end(d, r) not in rails_now for d, r in cn[n])

    def r3(n, side, extra=()):
        cnt = cnts[n]
        opp = "N" if side == "P" else "P"
        if cnt[side + "d"] or tail_test(n, side, extra) or fed_from_node(n):
            return 0
        if (cnt["g"] or excl(n, side)) and not dominant(n, side):
            return 0
        own = {d.name for d, r in cn[n] if term_class(d, r) in (side + "s", side + "b")}
        tied = {d.name for d, r in cn[n] if d.kind in _MOS and _side(d) == side and r == "s" and d.pins.get("b") == n}
        fol = {d.name for d, r in cn[n] if term_class(d, r) == opp + "d"}
        if fol and len(own) <= 3 and not dominant(n, side):
            return 0
        return len(own) if len(tied) >= 2 else (len(own | fol) if len(own | fol) >= 3 else 0)

    while True:                       # monotone fixpoint (R2 only gains from new anchors): order-independent
        new = {}
        for n in nets:
            if n in supply or n in ground:
                continue
            for side in ("P", "N"):
                if r1(n, side):
                    new[n] = (side, "R1")
                    break
                if r2(n, side):
                    new[n] = (side, "R2")
                    break
        if not new:
            break
        for n, (side, rule) in sorted(new.items()):
            anchors(side).add(n)
            evidence[n] = (side, rule, margin(n, side))
    cand = {}
    for n in nets:
        if n in supply or n in ground:
            continue
        for side in ("P", "N"):
            k = r3(n, side)
            if k:
                cand[n] = (side, k)
                break
    accepted_r3 = []
    for n, (side, k) in sorted(cand.items()):
        stronger = {m for m, (s2, k2) in cand.items() if s2 == side and k2 > k}
        if r3(n, side, stronger):
            accepted_r3.append((n, side))
    for n, side in accepted_r3:
        anchors(side).add(n)
        evidence[n] = (side, "R3", margin(n, side))
    rails = supply | ground
    ambiguous = {}
    for n in nets:
        if n in rails:
            continue
        for side in ("P", "N"):
            cnt = cnts[n]
            feeders = [d for d, r in cn[n] if term_class(d, r) == side + "d"]
            if cnt["g"] or len(feeders) != 1 or cnt[side + "s"] < 2:
                continue
            f = feeders[0]
            if _src(f) not in rails:
                continue
            ref = [d for d, r in cn[n] if r in ("s", "e") and d.kind in _TR and _ctrl(d) == _drn(d)]
            if ref:
                desc = (f"{side}: fed by one {f.kind} from rail {_src(f)}, carries {cnt[side + 's']} sources incl. a "
                        f"diode reference")
                ambiguous[n] = (("switched local supply", desc), ("tail", desc))
                break
    roles = {}
    for n in allnets:
        if n in decl.supply:
            roles[n] = NetRole(n, "supply", "declared", INF, 1.0, (), n)
        elif n in decl.ground:
            roles[n] = NetRole(n, "ground", "declared", INF, 1.0, (), n)
        elif n in evidence:
            side, rule, m = evidence[n]
            role = "supply" if side == "P" else "ground"
            roles[n] = NetRole(n, role, rule, m, logistic(m), (), n)
        elif n in body:
            roles[n] = NetRole(n, "body", "R0", body[n], logistic(body[n]), (), None)
        elif n in ambiguous:
            roles[n] = NetRole(n, "internal", "R3", 0.0, 0.5, ambiguous[n], None)
    return RoleMap(mode, roles)


# ------------------------------------------------------------------------------------------------ S8 control roles
def control_roles(c, st, rm: RoleMap) -> RoleMap:
    """S8: signal_in / bias / control_in roles of undriven nets from the accepted structures; every other non-rail,
    non-body net becomes 'internal'. Rails, body nets and ambiguity records of `rm` are kept."""
    if rm.mode not in MODES:
        raise NotImplementedError(f"roles.control_roles mode {rm.mode!r} (known: {MODES})")
    cn = _conns(c)
    by = {d.name: d for d in c.devices}
    cands = getattr(st, "candidates", None) or []
    in_pair = {d for k in cands if k.kind == "diff" and k.status in ("accepted", "bank") for d in k.devices}
    in_pair |= {d for b in (getattr(st, "banks", None) or []) for d in b.get("devices", ())}
    mir = {x for m in (getattr(st, "mirrors", None) or []) for x in m[0]}
    casc_up = {u for _, u in (getattr(st, "cascodes", None) or [])}
    shared_gate = {d for a, b in (getattr(st, "sym_pairs", None) or []) for d in (a, b)
                   if a in by and b in by and by[a].kind in _TR and _ctrl(by[a]) == _ctrl(by[b])}
    biasdev = set(getattr(st, "tails", None) or []) | mir | casc_up | shared_gate
    out = {}
    for n in sorted(cn):
        old = rm.roles.get(n)
        if old is not None and old.role in ("supply", "ground", "body"):
            out[n] = old
            continue
        alts = old.alternatives if old is not None else ()
        cs = cn[n]
        senses = [d for d, r in cs if term_class(d, r) == "g"]
        driven = [d for d, r in cs if term_class(d, r) != "g" and d.kind != "cap"]
        if driven:
            out[n] = NetRole(n, "internal", "S8", INF, 1.0, alts, None)
            continue
        gated = {d.name for d in senses}
        railsrc = {d.name for d in senses if d.kind in _TR and rm.is_rail(_src(d))}
        if gated & in_pair:
            m = float(len(gated & in_pair))
            out[n] = NetRole(n, "signal_in", "S8", m, logistic(m), alts, None)
        elif gated and gated & biasdev and gated <= biasdev | railsrc:
            m = float(len(gated & biasdev))
            out[n] = NetRole(n, "bias", "S8", m, logistic(m), alts, None)
        elif gated:
            out[n] = NetRole(n, "control_in", "S8", 0.0, 0.5, alts, None)
        else:
            out[n] = NetRole(n, "internal", "S8", INF, 1.0, alts, None)
    return RoleMap(rm.mode, out, rm.calibrated)


def with_roles(rm: RoleMap, updates: Mapping) -> RoleMap:
    """A copy of `rm` with some NetRole records replaced (S10: signal_out from the hierarchy)."""
    if rm.mode not in MODES:
        raise NotImplementedError(f"roles.with_roles mode {rm.mode!r} (known: {MODES})")
    d = dict(rm.roles)
    d.update(updates)
    return replace(rm, roles=d)


def from_rail_context(supply=(), ground=(), c=None) -> RoleMap:
    """Shim for the deprecated netlist.rail_context: a RoleMap with the given rails declared (plus, when the circuit
    is given, the name-list rails and the topological inference of infer_roles)."""
    if c is None:
        roles = {n: NetRole(n, "supply", "declared", INF, 1.0, (), n) for n in supply}
        roles.update({n: NetRole(n, "ground", "declared", INF, 1.0, (), n) for n in ground})
        return RoleMap("declared", roles)
    if not hasattr(c, "nets"):
        raise NotImplementedError("roles.from_rail_context needs a Circuit (or None)")
    base = declare(c, "declared")
    nets = set(c.nets())
    src = dict(base.source)
    g = set(base.ground) | {n for n in ground if n in nets}
    s = (set(base.supply) | {n for n in supply if n in nets}) - g
    for n in list(ground) + list(supply):
        src.setdefault(n, "context")
    return infer_roles(c, DeclaredRails(frozenset(g), frozenset(s), src), "declared")


def default_roles(c, roles=None, mode: str = "declared") -> RoleMap:
    """`roles` if given, else the inferred rail part for `mode` (callers that need control roles use recognize)."""
    if roles is not None:
        if getattr(roles, "mode", None) not in MODES:
            raise NotImplementedError(f"roles.default_roles: not a RoleMap: {roles!r}")
        return roles
    return infer_roles(c, mode=mode)


__all__ = ["NET_ROLES", "RULES", "MODES", "NetRole", "RoleMap", "DeclaredRails", "declare", "infer_roles",
           "control_roles", "from_rail_context", "with_roles", "default_roles", "term_class", "is_pure_dc",
           "logistic"]
