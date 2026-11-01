"""Rails, roles, structures and the M7 pair classes.  Port target: `n2s/roles.py` + `n2s/recognize.py` (WP-H).

RoleMap(c, mode='declared') is I6 R0-R3: the I6 prototype's topological rail inference started from the declared
(name-listed) rails (I6 'declared rails' policy, `common_I6r.declared`). Structures are the prototype's accepted-only
structures (`common_I6r.structures`). The M7 split (METHOD_V3 §3.1):
  hard       accepted differential / cross-coupled seeds with margin >= 0.5   (hard symmetry, identical in both arms)
  soft       every other accepted pair (derived pairs = mirror loads, low-margin seeds)   (W_SYM term)
  unenforced recognizer candidates that are not accepted (rejected seeds / derived pairs, bank seeds) and share no
             device with an accepted pair: what a soft 'mirror' verdict may add (W_SYM term)
Pair score (used to rank 'lowest-margin soft pairs' and 'highest-margin unenforced candidates', §2.5 matched edit):
  accepted seed -> +margin; derived pair -> 0; rejected seed -> -margin (the cost of accepting it); bank -> 0.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

from ._vendor.common_I6r import declared
from ._vendor.common_I6r import structures as _i6_structures
from ._vendor.proto_I6 import analyze

HARD_MARGIN = 0.5


@dataclass
class RoleMap:
    mode: str
    declared_ground: tuple
    declared_supply: tuple
    supply: frozenset
    ground: frozenset
    body: frozenset
    control: dict                     # net -> I6 control role (supply|ground|body|signal_in|bias|control_in|internal)
    res: dict = field(repr=False)     # the I6 prototype analysis

    @property
    def rails(self) -> frozenset:
        return self.supply | self.ground


def rolemap(c, mode: str = "declared", *, protect_matched=False, extra_supply=(), out_not_rail=False,
            glyph_io=False) -> RoleMap:
    """extra_supply (round 5, review 2): supply nets declared by topology (n2s.intent.topology_supplies) in addition
    to the name-listed ones; empty for every earlier configuration. out_not_rail (round 7): a port whose name says
    output (vout, out1 ...) is never inferred as a rail (three phase-gated switches with their source on the SC
    converter's vout made it a supply). glyph_io (round 7, flag glyphio): kept cells drawn as inverter / NAND / NOR
    glyphs are gates in the recognizer - their inputs read, their output drives (n2s.cell_symbols.gate_pins); a
    circuit without such glyphs is analysed exactly as before."""
    if mode != "declared":
        raise ValueError(f"RoleMap mode {mode!r}: the probe engine implements I6 'declared' rails only")
    g, s = declared(c)
    nets = set(c.nets())
    s = tuple(sorted(set(s) | {n for n in extra_supply if n in nets and n not in g}))
    excl = ()
    if out_not_rail:
        from n2s.recognize_legacy import classify_port
        excl = tuple(sorted(p.name for p in (getattr(c.interface, "ports", None) or [])
                            if classify_port(p.name) == "out" and p.name not in g and p.name not in s))
    gio = None
    if glyph_io:                       # round 7 (flag glyphio)
        from n2s.cell_symbols import gate_pins
        gio = gate_pins(c) or None
    res = analyze(c, g, s, exclude=excl, glyph_io=gio)
    rails = res["rails"]
    if protect_matched:
        from n2s.symmetry import matched_branches
        from ._vendor.proto_I6 import stage_hierarchy
        seeds = [k.key for k in res["seeds"].values()
                 if k.status == "accepted" and k.kind in ("diff", "cc") and k.margin >= HARD_MARGIN]
        mb = matched_branches(c, seeds, res["pairs"], res["groups"],
                              rails.supply | rails.ground | set(getattr(rails, "body", ())))
        res["protected_pairs"], res["symmetry_evidence"] = mb.pairs, mb.evidence
        res["pairs"] = sorted(set(map(tuple, res["pairs"])) | set(mb.pairs))
        res["groups"] = mb.groups
        res["stages"] = stage_hierarchy(c, rails, res["mirrors"], res["pairs"], res["roles"], glyph_io=gio)
    return RoleMap(mode=mode, declared_ground=tuple(g), declared_supply=tuple(s), supply=frozenset(rails.supply),
                   ground=frozenset(rails.ground), body=frozenset(getattr(rails, "body", set()) or ()),
                   control=dict(res["roles"]), res=res)


def _pkey(p):
    return tuple(sorted(p))


@dataclass(frozen=True)
class PairClasses:
    hard: tuple                        # sorted pairs
    soft: tuple
    unenforced: tuple
    score: dict                        # pair -> pair score (see module doc)
    kind: dict                         # pair -> 'diff' | 'cc' | 'derived' | 'bank'
    protected: tuple = ()              # exact matched branches; geometric hard, distinct inference origin
    evidence: tuple = ()


def classify_pairs(res) -> PairClasses:
    seeds = res["seeds"]
    derived = res["derived"]
    hard, soft, score, kind = [], [], {}, {}
    accepted_devs = set()
    for p in res["pairs"]:
        accepted_devs.update(p)
    for k in seeds.values():
        p = _pkey(k.key)
        kind[p] = k.kind
        m = k.margin if k.margin != math.inf else 1e6
        if k.status == "accepted":
            score[p] = m
            (hard if (k.kind in ("diff", "cc") and m >= HARD_MARGIN) else soft).append(p)
        elif k.status == "bank":
            score[p] = 0.0
            kind[p] = "bank"
        else:
            score[p] = -m
    for k in derived.values():
        p = _pkey(k.key)
        kind.setdefault(p, "derived")
        if k.status == "accepted":
            score.setdefault(p, 0.0)
            if p not in hard and p not in soft:
                soft.append(p)
        else:
            score.setdefault(p, -abs(k.margin or 0.0))
    protected = {tuple(sorted(p)) for p in res.get("protected_pairs", ())}
    hard = sorted(set(hard) | protected)
    soft = [p for p in soft if p not in protected]
    for p in protected:
        kind[p] = "matched_branch"
        score[p] = 1e6
    acc = set(hard) | set(soft)
    unenf = []
    for p in sorted(score):
        if p in acc:
            continue
        if accepted_devs & set(p):
            continue
        unenf.append(p)
    # one partner per device among the unenforced list too (highest score first, then canonical by name)
    used, unenf2 = set(), []
    for p in sorted(unenf, key=lambda q: (-score[q], q)):
        if used & set(p):
            continue
        used.update(p)
        unenf2.append(p)
    return PairClasses(hard=tuple(sorted(hard)), soft=tuple(sorted(soft)), unenforced=tuple(sorted(unenf2)),
                       score=score, kind=kind, protected=tuple(sorted(protected)),
                       evidence=tuple(res.get("symmetry_evidence", ())))


@dataclass(frozen=True)
class PairSet:
    """Per-candidate pair set (METHOD_V3 §2.2). `soft` is the W_SYM set after the slot's soft edits."""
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
    """sym: 'hard_soft' (M7 default), 'soft_all' (M7 redesign: every accepted pair soft), 'off' (M7 ablation)."""
    if sym == "off":
        return PairSet(frozenset(), frozenset())
    if sym == "soft_all":
        return PairSet(frozenset(), frozenset(pc.hard) | frozenset(pc.soft))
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


def structures(c, rm: RoleMap):
    """Round-2 `Structures` object from the prototype (accepted-only), the axis groups and the tails per group."""
    return _i6_structures(c, rm.res)


__all__ = ["HARD_MARGIN", "RoleMap", "rolemap", "PairClasses", "classify_pairs", "PairSet", "default_pairset",
           "soft_edit", "matched_edit", "structures"]
