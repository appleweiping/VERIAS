"""Round-4 designer search: an intent (n2s.intent, from rules or an LLM) is compiled into proposals and into the
selection objective; generation, routing and the saved-file gate are the unchanged production engine.

Differences from the R3b unique search (`unique_search.run_unique_method`), each switchable for ablation:
  * proposals   intent-compiled arrangements are ADDED to the control's proposals (R3b replaced them);
  * labels      intent label nets (clocks, biases) seed the label set of intent proposals and are free in the
                objective (R3b charged every label symbol);
  * pairs       intent pairs that are recognizer candidates are soft-enforced (never against a hard pair);
  * compose     band blocks share the host's symmetry axis (`ProbeConfig.coaxial`);
  * selection   verified -> fewest hard defects -> fewest severe visual defects -> lowest designer cost (DCO,
                n2s.designer_objective) -> S; moves/labels expand the best candidates under the same key.
The candidate budget, refill grammar, attempt cap and time boundary are those of R3b.
"""
from __future__ import annotations

import time
import copy
import hashlib
import json
from collections import deque
from dataclasses import dataclass, replace

from . import hierarchy as H
from .drawing import normalize, resolve_direction
from .place import apply_move, make_state
from .roles import soft_edit
from .search import Evaluator, _row
from .unique_search import UniqueBudget, UniquePool, _arr_attempt, _common_proxy, common_grammar, common_pairsets


def review_fallback_penalty(metrics):
    """Known normal realization = 0; full-label or untrusted provenance = 1.

    This is a representation preference, not a count of physical label cuts.
    Historical numeric rungs are accepted when no explicit mode was recorded.
    """
    kind, rung = metrics.get("fallback_kind"), metrics.get("rung")
    normal_rung = type(rung) is int and 0 <= rung <= 3
    fallback_rung = type(rung) is int and rung in (4, 5)
    if kind in ("all_signal_labels", "all_signal_and_rail_labels") or fallback_rung:
        return 1
    if kind == "wire_routing" and (rung is None or normal_rung or
                                           (type(rung) is int and 7 <= rung <= 14)):
        return 0
    if kind is None and normal_rung:
        return 0
    return 1


def selection_policy(selection):
    """JSON-ready description of the explicit selection profile; no score changes."""
    terms = ["unverified", "hard", "visual_severe"]
    if selection == "review_wired":
        terms.append("full_label_or_unknown_realization")
    terms += ["K" if selection == "j" else "DCO", "S", "idx"]
    policy = {"profile": selection, "lexicographic_order": terms}
    if selection == "review_wired":
        policy["representation_rule"] = (
            "Explicit wire_routing at rungs 0..3/7..14 or historical rung 0..3: 0; all-signal-label modes/rung 4..5, "
            "missing or conflicting provenance: 1. Verification and hard/severe defects precede this preference.")
    return policy


def _uses_actual_direction(pool):
    """Keep legacy helper callers independent of the full DesignerPool API."""
    return getattr(pool, "direction_frame", "legacy_anticipated") == "resolved_actual"


# ----------------------------------------------------------------------------------------------- intent compiler
def _block_of_groups(ctx, it):
    """Stage -> intent group id by majority of member devices (stages are the engine's atomic units)."""
    h = ctx.h
    gof = {d.lower(): g for d, g in it.group_of().items()}
    out = {}
    for s in h.stage_ids:
        votes = {}
        for d in h.units[s].devices:
            g = gof.get(d.lower())
            if g is not None:
                votes[g] = votes.get(g, 0) + 1
        if votes:
            out[s] = max(sorted(votes), key=lambda g: votes[g])
    return out


def vertical_stage_relations(ctx, it) -> list:
    """Round 7 (flag branchcols): [(stages of the upper group, stages of the lower group), ...] from the intent's
    above / below relations (the stacked halves of one core) - compose maps a band block's branches over its series
    partners only in a main-band block the intent puts it above (below)."""
    st = {}
    for s, g in sorted(_block_of_groups(ctx, it).items()):
        st.setdefault(g, set()).add(s)
    out = []
    for a, r, c in it.relations:
        if r in ("above", "below") and a in st and c in st and a != c:
            up, lo = (a, c) if r == "above" else (c, a)
            out.append((frozenset(st[up]), frozenset(st[lo])))
    return out


def _topo(nodes, edges):
    """Stable topological order (edges a -> b means a before b); cycles broken by node order."""
    indeg = {n: 0 for n in nodes}
    for a, b in edges:
        if a in indeg and b in indeg and a != b:
            indeg[b] += 1
    out, ready = [], [n for n in nodes if indeg[n] == 0]
    seen = set()
    while ready:
        n = ready.pop(0)
        if n in seen:
            continue
        seen.add(n)
        out.append(n)
        for a, b in edges:
            if a == n and b in indeg:
                indeg[b] -= 1
                if indeg[b] == 0:
                    ready.append(b)
    out += [n for n in nodes if n not in seen]
    return out


def compile_intent(ctx, it, k_max=H.K_MAX):
    """{arrangements, pairs, labels, direction, report} for an Intent. Arrangements (deduplicated, <= 3):
    'stack'  intent groups as blocks; 'above'/'below' relations put blocks in the top/bottom bands of the tier that
             holds the largest block; left_of/right_of order the main band;
    'merge'  the groups of each axis group merged into one block when the union fits a leaf (one CP-SAT axis);
    'flat'   all intent groups side by side in the main band, ordered by relations / Z-src level."""
    h = ctx.h
    lv = ctx.z.levels
    sg = _block_of_groups(ctx, it)
    gids = [g["id"] for g in it.groups]
    blocks, bid = [], {}
    for g in gids:
        st = tuple(s for s in h.stage_ids if sg.get(s) == g)
        if st:
            bid[g] = len(blocks)
            blocks.append(list(st))
    for s in h.stage_ids:                                   # stages no intent group claims stay separate blocks
        if s not in sg:
            blocks.append([s])
    rep = {"n_blocks": len(blocks), "unclaimed_stages": [s for s in h.stage_ids if s not in sg],
           "dropped_relations": []}

    def mean_level(b):
        ds = h.devices_of(blocks[b])
        return sum(lv.get(d, 0) for d in ds) / max(1, len(ds))
    nb = list(range(len(blocks)))
    hz = [(bid[a], bid[c]) if r == "left_of" else (bid[c], bid[a]) for a, r, c in it.relations
          if r in ("left_of", "right_of") and a in bid and c in bid and bid[a] != bid[c]]
    vt = [(bid[a], bid[c]) if r == "above" else (bid[c], bid[a]) for a, r, c in it.relations
          if r in ("above", "below") and a in bid and c in bid and bid[a] != bid[c]]
    rep["dropped_relations"] = [r for r in it.relations if r[0] not in bid or r[2] not in bid or bid[r[0]] == bid[r[2]]]
    arrs = []
    conv = [bid[g] for g in getattr(it, "flow_rtl", None) or () if g in bid]
    if conv:
        # round 7 (flag converge): two input paths converging on the output stage - one band in the relations'
        # order, the second path's blocks mirrored (its signal runs right to left), leaf columns by signal level;
        # proposed first (the search may stop on its time limit after a few candidates)
        arrs.append(("converge", blocks, _topo(sorted(nb, key=lambda b: (mean_level(b), b)), hz), [], [],
                     frozenset(conv), "level"))
    # stack: tiers from vertical relations; the tier of the largest block is the main band
    bandfix = getattr(ctx, "_r7_bandfix", False)
    if vt:
        order_v = _topo(sorted(nb, key=lambda b: (mean_level(b), b)), vt)
        tier = {}
        # round 7 (flag bandfix, telescopic R2): only blocks in a vertical relation get a tier, and the main band is
        # the tier of the largest of them; every other block (left_of / right_of only, e.g. a bias generator beside
        # the core) keeps the main tier - before, such a block got tier 0 and joined the TOP band when the main block
        # sat below another one
        in_vt = {x for e in vt for x in e} if bandfix else set(nb)
        for b in order_v:
            if b not in in_vt:
                continue
            preds = [a for a, c in vt if c == b and a in tier]
            tier[b] = (max(tier[a] for a in preds) + 1) if preds else 0
        main_t = tier[max(sorted(in_vt), key=lambda b: (h.n_core(blocks[b]), -b))]
        main = [b for b in nb if tier.get(b, main_t) == main_t]
        top = [b for b in nb if tier.get(b, main_t) < main_t]
        bottom = [b for b in nb if tier.get(b, main_t) > main_t]
        main = _topo(sorted(main, key=lambda b: (mean_level(b), b)), hz)
        arrs.append(("stack", blocks, main, top, bottom))
    # merge: one block per axis group when it fits a leaf
    merged, used = [], set()
    merged_bs = []                                          # round 7 (bandfix): the blocks each merged block holds
    for ag in it.axis_groups:
        bs = sorted({bid[g] for g in ag if g in bid})
        if len(bs) >= 2 and h.n_core([s for b in bs for s in blocks[b]]) <= k_max:
            merged.append([s for b in bs for s in blocks[b]])
            merged_bs.append(bs)
            used |= set(bs)
    if merged:
        mblocks = merged + [blocks[b] for b in nb if b not in used]
        mb = list(range(len(mblocks)))
        lvl = lambda b: sum(lv.get(d, 0) for d in h.devices_of(mblocks[b])) / max(1, len(h.devices_of(mblocks[b])))  # noqa: E731
        mtop, mbot = [], []
        if bandfix:
            # round 7 (flag bandfix): a block outside the merged axis groups keeps its above / below relation to a
            # merged block (top / bottom band); before, 'merge' put every block in the main band
            new_of = {b: k for k, bs in enumerate(merged_bs) for b in bs}
            new_of.update({b: len(merged) + j for j, b in enumerate(b for b in nb if b not in used)})
            for a, c in vt:                                 # a above c
                na, nc = new_of[a], new_of[c]
                if na < len(merged) <= nc and nc not in mtop + mbot:
                    mbot.append(nc)
                elif nc < len(merged) <= na and na not in mtop + mbot:
                    mtop.append(na)
        arrs.append(("merge", mblocks, [b for b in sorted(mb, key=lambda b: (lvl(b), b)) if b not in mtop + mbot],
                     mtop, mbot))
    arrs.append(("flat", blocks, _topo(sorted(nb, key=lambda b: (mean_level(b), b)), hz), [], []))
    # round 7 (rf R7, flag gatenet): the auxiliary block of inert devices goes to the bottom band, away from the core
    for k, (name, part, order, top, bottom, *mc) in enumerate(arrs):     # (*mc: the converge arrangement's extras)
        aux = [b for b in range(len(part)) if part[b] and all(h.units[s].role == "aux" for s in part[b])]
        if aux and len(aux) < len(part):
            arrs[k] = (name, part, [b for b in order if b not in aux], [b for b in top if b not in aux],
                       [b for b in bottom if b not in aux] + [b for b in aux if b in order or b in top or b in bottom],
                       *mc)
    out, seen = [], set()
    for name, part, order, top, bottom, *mc in arrs:
        if mc:          # round 7 (converge): mirrored blocks and column mode
            a = H.make_arr(h, part, order, top, bottom, mirror=mc[0], col_mode=mc[1], source=f"intent_{name}")
        else:
            a = H.make_arr(h, part, order, top, bottom, source=f"intent_{name}")
        k = (a.partition, a.order, a.top, a.bottom) + ((a.mirror, a.col_mode) if conv else ())
        if k not in seen:
            seen.add(k)
            out.append(a)
    # pairs: soft-enforce intent pairs that the recognizer offers as candidates; never touch hard pairs
    want = {tuple(sorted(p)) for p in it.pairs}
    verdicts = [(p, "mirror") for p in ctx.pc.unenforced if tuple(sorted(p)) in want]
    pairs = soft_edit(ctx.pairs0, ctx.pc, verdicts, source=it.source) if verdicts else ctx.pairs0
    elig_nets = {n for d in ctx.c.devices for n in d.pins.values()} - set(ctx.rm.rails)
    labels = frozenset(n for n in it.label_nets if n in elig_nets)
    seeds = tuple(sorted(d.name for d in ctx.c.devices
                         if any(it.port_roles.get(n) == "signal_in" for n in d.pins.values())))
    sinks = tuple(sorted(d.name for d in ctx.c.devices
                         if any(it.port_roles.get(n) == "signal_out" for n in d.pins.values())))
    direction = H.Direction(seeds=seeds, sinks=sinks, source=it.source) if seeds and sinks else ctx.z.direction
    rep.update(arrangements=[a.source for a in out], pair_adds=[list(p) for p, _ in verdicts],
               labels=sorted(labels), direction_source=direction.source)
    return {"arrangements": out[:3], "pairs": pairs, "labels": labels, "direction": direction, "report": rep}


class RefillState:
    """Resumable state of the shared refill stream (grammar, soft-pair stream, move/label queues)."""

    def __init__(self, ctx):
        self.grammar = iter(common_grammar(ctx))
        self.pair_stream = common_pairsets(ctx)
        self.arr_pending = deque()
        self.move_queues, self.label_queues = {}, {}
        self.round_no = 0


def refill(pool, ctx, cfg, st):
    """R3b refill rounds (move, label, arrangement) until the pool's budget stops it; candidates are expanded in
    designer-key order. Resumable through `st`."""
    empty = 0
    while pool.can_attempt():
        kind = ("move", "label", "arr")[st.round_no % 3]
        st.round_no += 1
        proposal = None
        if kind == "arr":
            if not st.arr_pending:
                a = next(st.grammar, None)
                if a is not None:
                    pp = next(st.pair_stream)
                    st.arr_pending.extend((a, s, pp) for s in (ctx.seed_block, ctx.seed_block + 1))
            if st.arr_pending:
                a, seed, pp = st.arr_pending.popleft()
                proposal = (lambda a=a, seed=seed, pp=pp: _arr_attempt(pool, a, pp, seed))
        else:
            for c in sorted(pool.cands, key=pool.key):
                if kind == "move":
                    q = st.move_queues.setdefault(c.idx, deque(pool._move_queue(c)))
                    if not q:
                        continue
                    mv = q.popleft()
                    key = ("move", c.ev.ph, tuple(sorted(c.labels)), c.state.pairs.hard_hash(),
                           c.state.pairs.soft_hash(), repr(mv))
                    proposal = (lambda c=c, mv=mv, key=key: pool.propose(lambda: apply_move(ctx, c.state, mv), key,
                                                                         c.labels, "move:" + mv[0], "move", c.idx))
                else:
                    if c.idx not in st.label_queues:
                        st.label_queues[c.idx] = deque(sorted(
                            (n for n in ctx.eligible if n not in c.labels and c.ev.cross.get(n, 0) > 0),
                            key=lambda n: (-c.ev.cross.get(n, 0), ctx.net_rank.get(n, 0))))
                    q = st.label_queues[c.idx]
                    if not q:
                        continue
                    n = q.popleft()
                    labels = c.labels | {n}
                    key = ("label", c.ev.ph, tuple(sorted(labels)), c.state.pairs.hard_hash(),
                           c.state.pairs.soft_hash())
                    proposal = (lambda c=c, labels=labels, key=key:
                                pool.propose(lambda: c.state, key, labels, "label", "label", c.idx))
                break
        if proposal is None:
            empty += 1
            if empty >= 3:
                pool.stop_reason = "space_exhausted"
                break
        else:
            empty = 0
            proposal()

# ----------------------------------------------------------------------------------------------- side mirror (r5)
def has_directional_glyphs(sch) -> bool:
    """Gate / amplifier glyphs (round 5) carry their pin sides (inputs left); a global mirror would flip them, so a
    drawing with one is never mirrored by the side rule."""
    return any(i.role == "device" and str(i.sym.name).startswith("sub_") for i in sch.insts.values())


def side_mirror_vote(lay, intent):
    """Round 5: +1 if the global left/right mirror image puts more of the intent's left/right ports on their side
    (port anchor left / right of the drawing's device centre), -1 if fewer, 0 on a tie. Ports with several anchors
    count by their mean x."""
    want = {k.lower(): v for k, v in (intent.port_sides or {}).items() if v in ("left", "right")}
    if not want or not lay.centers:
        return 0
    roles = {k.lower(): v for k, v in (intent.port_roles or {}).items()}
    xs = {}
    for net, anchors in lay.ports.items():
        if net.lower() in want and anchors:
            xs[net.lower()] = sum(a[0] for a in anchors) / len(anchors)

    def vote(nets):
        """per net: +1 if the mirror image puts it on its side, -1 if it already is. A pair with one port intended
        left and one right is judged against each other (left one left of the right one) - robust when the pair is
        not centred in the drawing - and the remaining ports against the device centre."""
        score = 0
        lefts = [n for n in nets if want[n] == "left"]
        rights = [n for n in nets if want[n] == "right"]
        if len(lefts) == 1 and len(rights) == 1:
            return (-1 if xs[lefts[0]] < xs[rights[0]] else 1 if xs[lefts[0]] > xs[rights[0]] else 0) * 2
        cx = sum(p[0] for p in lay.centers.values()) / len(lay.centers)
        for n in nets:
            if abs(xs[n] - cx) < 1e-6:
                continue
            here = "left" if xs[n] < cx else "right"
            score += -1 if here == want[n] else 1
        return score
    ins = [n for n in xs if roles.get(n) == "signal_in"]
    outs = [n for n in xs if roles.get(n) != "signal_in"]
    score = 2 * vote(ins) + vote(outs)          # the input pair anchors the symmetry axis: it counts double
    return (score > 0) - (score < 0)


# ----------------------------------------------------------------------------------------------- designer pool
FLOAT_RAIL_SEVERITY = 1000        # round 7 (generality follow-up): one floating rail glyph outweighs any text defect count


def validate_direction_context(source, direction_frame, execution_config, cfg=None):
    """Reject unsupported opt-ins before source/context/cache mutation."""
    if direction_frame not in ("legacy_anticipated", "resolved_actual"):
        raise ValueError("unknown direction_frame: " + str(direction_frame))
    if direction_frame == "legacy_anticipated":
        return
    from n2s.config import EngineConfig
    from n2s.netlist import Circuit, _is_r2_circuit
    from n2s.semantics import Canon
    if not isinstance(execution_config, EngineConfig) or not (
            execution_config.profile == "r3" and execution_config.writer == "object"
            and execution_config.gate == "cert" and execution_config.port_policy == "interface"):
        raise ValueError("resolved_actual requires an explicit supported R3 EngineConfig")
    if (not isinstance(source, Circuit) or _is_r2_circuit(source)
            or source.meta.get("value_types") != "canon"):
        raise ValueError("resolved_actual requires an actual canonical R3 Circuit")
    for circuit in [source, *(source.subckts or {}).values()]:
        for dev in circuit.devices:
            if ((dev.model is not None and not isinstance(dev.model, Canon))
                    or any(not isinstance(v, Canon) for v in dev.params.values())):
                raise ValueError("resolved_actual requires canonical model/parameter values")
    if cfg is not None and not (cfg.production and cfg.gate == "verified"):
        raise ValueError("resolved_actual requires production verified execution")


@dataclass
class AcceptedView:
    sch: object
    text: str
    layout: object
    metrics: dict
    decision: dict
    raw_sha256: str
    sha256: str
    error: str | None = None
    dco: dict | None = None


class DesignerPool(UniquePool):
    """UniquePool whose candidates carry a designer cost under one intent (direction-normalized as delivered)."""

    def __init__(self, ctx, cfg, evaluator, arm, budget, intent, direction, progress=None, *,
                 direction_frame="legacy_anticipated", execution_config=None):
        validate_direction_context(ctx.c, direction_frame, execution_config, cfg)
        from n2s.layout_contracts import validate_reference_context, required
        validate_reference_context(ctx, intent)
        if required(ctx) and direction_frame != "resolved_actual":
            raise ValueError("required reference layout needs resolved_actual")
        super().__init__(ctx, cfg, evaluator, arm, budget, progress)
        self.intent, self.direction = intent, direction
        self.direction_frame, self.execution_config = direction_frame, execution_config
        self._accepted = {}
        self.direction_stats = {"resolved": 0, "cache_hits": 0, "requested": 0, "accepted": 0,
                                "rejected": 0, "errors": 0, "seconds": 0.0}
        self.selection = "designer"          # designer | j (legacy) | review_wired (explicit review profile)
        self.conventions = "r4"              # r5: accepted port-side/layout conventions
        self._dco = {}
        self.nets = {}
        for d in ctx.c.devices:
            for n in d.pins.values():
                self.nets.setdefault(n.lower(), set()).add(d.name.lower())

    def uses_actual(self):
        return _uses_actual_direction(self)

    def accepted_view(self, c):
        """Resolve once per actual payload/config, leaving shared Eval objects untouched."""
        from n2s.drawio import read_drawio, to_drawio
        from n2s.designer_fidelity import layout_from_schematic
        from n2s.pipeline import evaluate
        from .drawing import PROVENANCE_FIELDS, measure
        validate_direction_context(self.ctx.c, self.direction_frame, self.execution_config, self.cfg)
        from n2s.layout_contracts import validate_reference_context, required
        validate_reference_context(self.ctx, self.intent)
        started = time.perf_counter()
        raw, raw_sha, key = "", "", None
        error, cost, layout = None, None, None
        decision = {}
        try:
            raw = to_drawio(c.ev.sch, cfg=self.execution_config)
            raw_sha = hashlib.sha256(raw.encode()).hexdigest()
            binding = json.dumps([raw, c.ev.text, c.m, sorted(c.labels), c.source, self.conventions,
                                  self.intent.to_json(), repr(self.direction), vars(self.cfg),
                                  repr(self.execution_config), self.ctx.c.to_spice()], sort_keys=True, default=repr)
            if getattr(self.ctx, "reference_contract", None) is not None:
                binding += self.ctx.reference_contract.hash + self.ctx.reference_intent_binding.adjusted_digest
            key = hashlib.sha256(binding.encode()).hexdigest()
            if key in self._accepted:
                self.direction_stats["cache_hits"] += 1
                self.direction_stats["seconds"] += time.perf_counter() - started
                return self._accepted[key]
            sch = copy.deepcopy(c.ev.sch)
            vote = side_mirror_vote(layout_from_schematic(sch), self.intent) if self.conventions == "r5" else 0
            sch, _, mirrored, norm_ok = resolve_direction(
                self.ctx, sch, self.direction, self.cfg, conventions=self.conventions,
                source=c.source, side_vote=vote, directional_glyphs=has_directional_glyphs(sch),
                execution_config=self.execution_config, normalizer=normalize)
            decision = copy.deepcopy(sch.meta.get("direction_normalization_report") or
                                     {"requested": False, "applied": False, "reason": "direction_disabled"})
            decision.update(mirrored=mirrored, norm_ok=norm_ok)
            text = to_drawio(sch, cfg=self.execution_config)
            saved = read_drawio(text, sch.name)
            # Only runtime provenance is carried over. Geometry and verification
            # are read from this exact saved view, never from the raw candidate.
            for field in (*PROVENANCE_FIELDS, "label_rollbacks"):
                if field in c.ev.sch.meta:
                    saved.meta[field] = copy.deepcopy(c.ev.sch.meta[field])
            saved.meta["direction_normalization_report"] = decision
            verdict = evaluate(self.ctx.c, saved, via_drawio=False, cfg=self.execution_config)
            saved.meta["production_verdict"] = verdict
            metrics = measure(self.ctx, saved, text, bool(c.m.get("verified") and verdict["verified"]),
                              c.m["rung"], c.labels, self.cfg)
            if getattr(self.ctx, "reference_contract", None) is not None:
                from n2s.saved_layout_observer import observe_saved_reference
                metrics["reference_layout"] = observe_saved_reference(self.ctx.reference_contract, text)
            sch = saved
            layout = layout_from_schematic(sch)
            cost = self.cost_actual(sch, layout, metrics, c.source)
        except Exception as exc:  # fail closed; no hypothetical score or raw validity promotion
            error = f"{type(exc).__name__}: {exc}"
            if key is None:
                # A malformed object may fail before serialization. Bind that
                # failure to its current payload, never just its reusable idx.
                key = "error:" + hashlib.sha256(repr((c.ev.sch, c.ev.text, c.m, c.labels, c.source,
                    self.intent, self.direction, vars(self.cfg), self.execution_config)).encode()).hexdigest()
                if key in self._accepted:
                    self.direction_stats["cache_hits"] += 1
                    self.direction_stats["seconds"] += time.perf_counter() - started
                    return self._accepted[key]
            sch, text, layout = None, raw, None
            metrics = dict(c.m, verified=False, K=float("inf"), S=float("inf"))
            decision = dict(decision, normalization_decision=copy.deepcopy(decision), applied=False,
                            error=error, reason="accepted_view_error", mirrored=False, norm_ok=False)
            cost = {"DCO": float("inf"), "error": error}
        view = AcceptedView(sch, text, layout, metrics, decision,
                            raw_sha, hashlib.sha256(text.encode()).hexdigest(), error, cost)
        self._accepted[key] = view
        stats = self.direction_stats
        stats["resolved"] += 1
        requested = bool(decision.get("requested"))
        stats["requested"] += int(requested)
        stats["accepted"] += int(bool(decision.get("applied")))
        stats["rejected"] += int(requested and not decision.get("applied"))
        stats["errors"] += int(error is not None)
        stats["seconds"] += time.perf_counter() - started
        return view

    def reference_admissible(self, c):
        from n2s.layout_contracts import required, observation_passes
        if not required(getattr(self, "ctx", None)):
            return True
        view = self.accepted_view(c)
        return (not view.error and view.metrics.get("verified") and
                observation_passes(self.ctx.reference_contract, view.text, view.metrics.get("reference_layout")))

    def admit_candidate(self, candidate, record):
        super().admit_candidate(candidate, record)
        from n2s.layout_contracts import required, ReferenceCandidateRejected
        if required(self.ctx):
            view = self.accepted_view(candidate)
            self.reference_diagnostics[record["attempt"]]["accepted"] = view.text
            record.update(accepted_text_sha256=view.sha256,
                          accepted_reference_layout=view.metrics.get("reference_layout"),
                          accepted_view_error=view.error)
            if not self.reference_admissible(candidate):
                raise ReferenceCandidateRejected("accepted_view_failed", "accepted_view",
                    self.ctx.reference_contract.hash, record["accepted_reference_layout"])
        return True

    def metrics(self, c):
        return self.accepted_view(c).metrics if self.uses_actual() else c.m

    def schematic(self, c):
        return self.accepted_view(c).sch if self.uses_actual() else c.ev.sch

    def dco(self, c) -> dict:
        if self.uses_actual():
            view = self.accepted_view(c)
            if view.dco is None:
                view.dco = ({"DCO": float("inf"), "error": view.error} if view.error else
                            self.cost_actual(view.sch, view.layout, view.metrics, c.source))
            return view.dco
        if c.idx not in self._dco:
            from n2s.designer_fidelity import layout_from_schematic, mirror_layout
            from n2s.designer_objective import designer_cost_layout
            lay = layout_from_schematic(c.ev.sch)
            d = self.direction
            vote = side_mirror_vote(lay, self.intent) if self.conventions == "r5" else 0
            if vote and has_directional_glyphs(c.ev.sch):
                vote = -1                     # delivered as drawn (glyphs are never mirrored)
            if getattr(c, "source", "") == "template_cell":
                vote = -1                     # round 7 (review record): a primitive cell is delivered as drawn
            if vote > 0:
                lay = mirror_layout(lay)
            elif vote < 0:
                pass
            elif d is not None:
                xs = [lay.centers[x.lower()][0] for x in d.seeds if x.lower() in lay.centers]
                xt = [lay.centers[x.lower()][0] for x in d.sinks if x.lower() in lay.centers]
                if xs and xt and sum(xs) / len(xs) > sum(xt) / len(xt):
                    lay = mirror_layout(lay)
            rd = {"crossings": c.m.get("X", 0), "bends": c.m.get("B", 0)}
            self.__dict__.setdefault("_lay", {})[c.idx] = lay      # round 7 (R2): the layout as delivered
            self._dco[c.idx] = designer_cost_layout(lay, self.intent, rd, c.ev.sch, self.nets,
                                                    port_labels=self.conventions == "r5",
                                                    extent=self.conventions == "r5",
                                                    flow=not str(getattr(c, "source", "")).startswith("template"))
        return self._dco[c.idx]

    def cost_actual(self, sch, layout, metrics, source):
        from n2s.designer_objective import designer_cost_layout
        return designer_cost_layout(layout, self.intent,
                                    {"crossings": metrics.get("X", 0), "bends": metrics.get("B", 0)},
                                    sch, self.nets, port_labels=self.conventions == "r5",
                                    extent=self.conventions == "r5", flow=not str(source).startswith("template"))

    def key(self, c):
        m = self.metrics(c)
        if not m.get("verified"):
            return ((1, 0, 0, 1, float("inf"), float("inf"), c.idx) if self.selection == "review_wired" else
                    (1, 0, 0, float("inf"), float("inf"), c.idx))
        if self.selection == "j":
            return (0, m.get("hard") or 0, m.get("visual_severe") or 0, m.get("K", 0), m.get("S", 0), c.idx)
        sev = m.get("visual_severe") or 0
        cfg = getattr(self, "cfg", None)
        if getattr(cfg, "severe_steps", False):
            sev = self.severe_step(sev)
        if getattr(cfg, "float_rail", False):
            sev += FLOAT_RAIL_SEVERITY * (m.get("float_rails") or 0)
        if self.selection == "review_wired":
            return (0, m.get("hard") or 0, sev, review_fallback_penalty(m),
                    self.dco(c)["DCO"], m.get("S", 0), c.idx)
        return (0, m.get("hard") or 0, sev, self.dco(c)["DCO"], m.get("S", 0), c.idx)

    def severe_step(self, sev):
        """Round 7 (latch-side, flag sevstep; the unclocked comparator: every candidate has 3-18 severe text lines and
        a 3-line difference - one device's text - outranked every layout difference): when every verified candidate
        has severe text defects, a count within one device text of the pool minimum ranks as the minimum, larger
        counts in further steps of one device text. One device text = the most common number of lines of a device's
        text in the pool's drawings. While some verified candidate is clean the count is returned unchanged."""
        ver = [x for x in self.cands if self.reference_admissible(x) and self.metrics(x).get("verified")]
        lo = min(((self.metrics(x).get("visual_severe") or 0) for x in ver), default=0)
        if lo <= 0:
            return sev
        if sev <= lo:
            return 0
        return (sev - lo - 1) // self.device_text_lines(ver)

    def device_text_lines(self, cands) -> int:
        """Round 7 (latch-side): the most common line count of a device text (name and parameter lines) over the
        device symbols of the first candidate's drawing (one circuit: the same texts in every candidate); at least 1."""
        if self.uses_actual() or getattr(self, "_dev_lines", None) is None:
            cnt = {}
            for x in cands[:1]:
                for i in self.schematic(x).insts.values():
                    if i.role == "device" and i.label:
                        k = len(str(i.label).split("\n"))
                        cnt[k] = cnt.get(k, 0) + 1
            self._dev_lines = max(1, max(sorted(cnt), key=lambda k: cnt[k]) if cnt else 1)
        return self._dev_lines

    def select_designer(self):
        from n2s.layout_contracts import NoReferenceAdmissibleCandidate
        eligible = [c for c in self.cands if self.reference_admissible(c)]
        if not eligible:
            from n2s.layout_contracts import required
            if required(self.ctx):
                raise NoReferenceAdmissibleCandidate(self)
            return min(self.cands, key=self.key)
        best = min(eligible, key=self.key)
        prefix = 4 if self.selection == "review_wired" else 3
        if getattr(self, "conventions", "r4") == "r5":
            # round 6: a recognized primitive cell is drawn by its convention (n2s.cell_template), as ALIGN's library
            # draws its primitives, whenever that drawing is as sound (verified, hard, severe visual) as the best one
            cells = [c for c in eligible if c.source == "template_cell"]
            if cells:
                t = min(cells, key=self.key)
                if self.key(t)[:prefix] <= self.key(best)[:prefix]:
                    return t
            reps = getattr(self.ctx, "_r7_replica_devs", None)
            if reps:
                # round 7 (R2, flag replicas): as for primitive cells - replica cells drawn by their convention (side
                # by side, in drawing order, as delivered, their intent relations kept) win whenever that drawing is as
                # sound as the best one; the bus crossings of the side-by-side order otherwise lose to interleaved or
                # reordered cells
                conv = [c for c in eligible if self.metrics(c).get("verified") and self.replicas_in_order(c, reps)]
                if conv:
                    t = min(conv, key=self.key)
                    if self.key(t)[:prefix] <= self.key(best)[:prefix]:
                        return t
            sides = getattr(self.ctx, "_r7_side_stages", None)
            if sides:
                # round 7 (latch-side, flag latchside): as for replica cells - the drawing that keeps a mirror-fed latch
                # and the side-out stage beside their drivers (same rows, left to right, the intent relations of these
                # stages kept) wins whenever it is as sound as the best one; a refinement that moves the side-out stage
                # into a band below keeps 'right_of' by its centroid but costs fewer crossings
                conv = [c for c in eligible if self.metrics(c).get("verified") and self.stages_beside(c, sides)]
                if conv:
                    t = min(conv, key=self.key)
                    if self.key(t)[:prefix] <= self.key(best)[:prefix]:
                        return t
        return best

    def stages_beside(self, c, pairs) -> bool:
        """Round 7 (latch-side): for every (right stage, left stage) of `pairs`, in the layout as delivered (as the
        designer cost sees it), the right stage's devices lie strictly right of the left stage's devices and the two
        stages share rows (their vertical extents overlap: one band, not stacked); and no intent relation that
        involves one of these stages is violated."""
        d = self.dco(c)
        stages = {s for p in pairs for s in p}
        if any(r[0] in stages or r[2] in stages for r in (d.get("details") or {}).get("relation_violations", [])):
            return False
        lay = self.accepted_view(c).layout if _uses_actual_direction(self) else self.__dict__.get("_lay", {}).get(c.idx)
        if lay is None:
            return False
        h = self.ctx.h
        for right, left in pairs:
            pr = [lay.centers[x.lower()] for x in h.units[right].devices if x.lower() in lay.centers]
            pl = [lay.centers[x.lower()] for x in h.units[left].devices if x.lower() in lay.centers]
            if not pr or not pl:
                return False
            if not max(p[0] for p in pl) < min(p[0] for p in pr):
                return False
            if not (min(p[1] for p in pr) <= max(p[1] for p in pl) and min(p[1] for p in pl) <= max(p[1] for p in pr)):
                return False
        return True

    def replicas_in_order(self, c, reps) -> bool:
        """Round 7 (R2): every replica cell's devices lie in their own x-range, the ranges left to right in drawing
        order, in the layout as delivered (after the left / right decision the designer cost uses), and no intent
        relation that involves a replica stage is violated (the bias block left of the first cell)."""
        d = self.dco(c)
        stages = set(getattr(self.ctx, "_r7_replicas", None) or ())
        if any(r[0] in stages or r[2] in stages for r in (d.get("details") or {}).get("relation_violations", [])):
            return False
        lay = self.accepted_view(c).layout if _uses_actual_direction(self) else self.__dict__.get("_lay", {}).get(c.idx)
        if lay is None:
            return False
        spans = []
        for rd in reps:
            xs = [lay.centers[d.lower()][0] for d in rd if d.lower() in lay.centers]
            if not xs:
                return False
            spans.append((min(xs), max(xs)))
        return all(a[1] < b[0] for a, b in zip(spans, spans[1:]))


def _template_attempts(pool, ctx, comp):
    """Round 5 (review 2): drawing templates of designer conventions that the block arrangements cannot express,
    proposed as ordinary candidates (routed, verified and scored like every other one). Today: the switched-capacitor
    template (n2s.sc_template), clock phases drawn by labels."""
    from n2s.cell_template import placement as cell_placement
    from n2s.logic_template import placements as logic_placements
    from n2s.sc_template import phase_label_nets
    from n2s.sc_template import placement as sc_placement
    from .place import PState
    sc = sc_placement(ctx)
    cell = cell_placement(ctx)
    extra_templates = ()
    if getattr(pool.cfg, "sc_ladder", False):     # round 7 (flag scladder): a switch / capacitor network as a ladder
        from n2s.sc_template import ladder_placement
        lad = ladder_placement(ctx)
        if lad is not None:
            extra_templates = (("ladder", [lad], phase_label_nets(ctx.c)),)
    for name, pls, extra in (("sc", [sc] if sc is not None else [], phase_label_nets(ctx.c)),
                             ("logic", logic_placements(ctx), frozenset()),
                             ("cell", [cell] if cell is not None else [], frozenset())) + extra_templates:
        labels = frozenset(comp["labels"]) | extra
        for k, pl in enumerate(pls):
            for lab in sorted({labels, frozenset(comp["labels"])}, key=lambda s: (-len(s), sorted(s))):
                if not pool.can_attempt():
                    return
                pool.propose(lambda pl=pl: PState(None, {}, ctx.pairs0, ctx.seed_block, fixed=pl),
                             ("template", name, k, tuple(sorted(lab))), labels=lab, source=f"template_{name}",
                             stage="arr")


def _block_attempts(pool, ctx, tag="arr"):
    """Round 6: a gate-glyph network beside its transistor core (n2s.logic_template.block_beside), built from the
    placements of the best routed candidates so far, proposed as fixed placements (routed, verified, scored like
    every other candidate)."""
    from n2s.logic_template import block_beside, glyph_gates
    from .place import PState, placement
    if glyph_gates(ctx.c) is None:
        return
    base = sorted((c for c in pool.cands if pool.metrics(c).get("verified")), key=pool.key)[:2]
    rep = pool.__dict__.setdefault("block_report", [])
    for k, c in enumerate(base):
        try:
            pl0, _, _ = placement(ctx, c.state, pool.cfg)
        except Exception as e:  # noqa: BLE001 - a base that cannot be re-placed is skipped (recorded)
            rep.append([tag, c.idx, f"placement failed: {type(e).__name__}: {str(e)[:120]}"])
            continue
        pl = block_beside(ctx, pl0)
        if pl is None or not pool.can_attempt():
            rep.append([tag, c.idx, "no block placement" if pl is None else f"budget: {pool.stop_reason}"])
            continue
        if getattr(pool.cfg, "block_side", False) and core_side_vote(ctx, pl, pool.intent) > 0:
            mirror_core(ctx, pl)              # round 7 (flag blockside): see core_side_vote
            rep.append([tag, c.idx, "core mirrored to the intent's port sides"])
        rep.append([tag, c.idx, "proposed"])
        # nets inside the logic block (gate to gate, e.g. the latch's Q / QB) are wired there, never labelled
        gates = glyph_gates(ctx.c)
        inner = {n for n in (x for g in gates for x in ctx.by[g].pins.values())
                 if all(d.name in gates for d in ctx.c.devices if n in d.pins.values())}
        labels = frozenset(n for n in c.labels if n not in inner)
        pool.propose(lambda pl=pl: PState(None, {}, c.state.pairs, c.state.seed, fixed=pl),
                     ("block", tag, k, c.idx, tuple(sorted(labels))), labels=labels, source="block_logic",
                     stage="arr", parent=c.idx)    # round 7 (review record): provenance = the base candidate


def core_side_vote(ctx, pl, intent) -> int:
    """Round 7 (flag blockside; both official clocked comparators: VINP left, VINN right, the NOR latch right of the
    core). A drawing with gate glyphs is never mirrored at the end (has_directional_glyphs), so a block-beside drawing
    (n2s.logic_template.block_beside) keeps the left / right orientation of the engine placement it is built from -
    for a symmetric core a tie of the leaf solver, unrelated to the ports. The core of the block placement (every
    device but the gate glyphs) is judged by side_mirror_vote, each of the intent's sided ports anchored at the mean
    column of the core devices on its net: +1 when the core's mirror image puts more of them on their side, -1 when
    fewer, 0 on a tie (or no sided port on the core)."""
    from n2s.designer_fidelity import Layout
    from n2s.logic_template import glyph_gates
    gates = set(glyph_gates(ctx.c) or ())
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    core = [d for d in pl.col if d not in gates]
    ports = {}
    for n, s in sorted((intent.port_sides or {}).items()):
        if s not in ("left", "right") or n in rails:
            continue
        cs = [pl.col[d] for d in core if n in ctx.by[d].pins.values()]
        if cs:
            ports[n.lower()] = [(sum(cs) / len(cs), 0.0)]
    if not core or not ports:
        return 0
    return side_mirror_vote(Layout(centers={d.lower(): (float(pl.col[d]), float(pl.row[d])) for d in core},
                                   ports=ports), intent)


def mirror_core(ctx, pl) -> None:
    """Round 7 (flag blockside): the core of a block-beside placement reflected left / right in its own columns -
    columns mirrored, every core device's glyph flipped (gate sides, horizontal glyphs), a rung member's left / right
    nets swapped (Placement.rung_dirs); the gate block keeps its place and orientation. In place."""
    from n2s.logic_template import glyph_gates
    gates = set(glyph_gates(ctx.c) or ())
    core = [d for d in pl.col if d not in gates]
    if not core:
        return
    lo, hi = min(pl.col[d] for d in core), max(pl.col[d] for d in core)
    for d in core:
        pl.col[d] = lo + hi - pl.col[d]
        pl.flipH[d] = not bool(pl.flipH.get(d, False))
    rd = getattr(pl, "rung_dirs", None)
    if rd:
        pl.rung_dirs = {d: (b, a) for d, (a, b) in rd.items()}
    ps = getattr(pl, "rung_pin_side", None)
    if ps:
        pl.rung_pin_side = {d: {"L": "R", "R": "L"}.get(v, v) for d, v in ps.items()}


def _block_final(pool, ctx):
    """Round 6: after the search, the logic-block variant of the two best candidates (their refined placements), so
    the block convention competes with the final drawings, not only with the first arrangements. At most two more
    candidates beyond the budget; scored like every other one."""
    from n2s.logic_template import glyph_gates
    if glyph_gates(ctx.c) is None:
        return
    if pool.selection == "review_wired" or _uses_actual_direction(pool):
        before = len(pool.cands)
        if pool.can_attempt():
            _block_attempts(pool, ctx, tag="final")
        pool.__dict__.setdefault("block_report", []).append({
            "stage": "final_budget", "profile": pool.selection, "requested_target": pool.budget.target,
            "effective_target": pool.budget.target, "added": len(pool.cands) - before,
            "skip_reason": pool.stop_reason if len(pool.cands) == before else None,
            **({"direction_frame": pool.direction_frame} if _uses_actual_direction(pool) else {})})
        return
    from dataclasses import replace as _replace
    import time as _time
    old = (pool.budget, pool.stop_reason, pool.t0)
    pool.budget = _replace(pool.budget, target=len(pool.cands) + 2, max_attempts=len(pool.attempts) + 4,
                           max_seconds=max(pool.budget.max_seconds, 120.0))
    pool.stop_reason, pool.t0 = None, _time.perf_counter()
    try:
        _block_attempts(pool, ctx, tag="final")
    finally:
        pool.__dict__.setdefault("block_report", []).append({
            "stage": "final_budget", "profile": pool.selection, "requested_target": old[0].target,
            "effective_target": pool.budget.target, "requested_max_attempts": old[0].max_attempts,
            "effective_max_attempts": pool.budget.max_attempts, "requested_max_seconds": old[0].max_seconds,
            "effective_extension_max_seconds": pool.budget.max_seconds,
            "extension_wall": round(_time.perf_counter() - pool.t0, 3)})
        pool.budget, pool.stop_reason, pool.t0 = old


def _free_ok(e, free) -> bool:
    """Round 7 (cmp-place): an intent proposal drawn by the intent's conventions is kept when its drawing verifies on
    the pitch ladder (a wired drawing, not the all-label fallback) with every intent label net drawn by labels."""
    from .drawing import PITCH_LADDER
    m = e.m
    return bool(m.get("verified")) and (m.get("rung") or 0) < len(PITCH_LADDER) and \
        not (set(free) & set(m.get("label_rollbacks", ())))


def _conv_wanted(cfg, ctx, comp) -> bool:
    """Round 7 (cmp-place): intent proposals are drawn by the conventions only when the circuit gives one of them
    something to do - intent label nets (labelfree), halves of mirror pairs (halves), bridges (bridgeaxis); any other
    circuit runs today's search unchanged (no extra attempt)."""
    return bool((getattr(cfg, "label_free", False) and comp.get("labels"))
                or (getattr(cfg, "keep_halves", False) and getattr(ctx, "_r7_halves", None))
                or (getattr(cfg, "bridge_axis", False) and getattr(ctx, "_r7_bridges", None)))


def validate_body_transform(source, before, after):
    """Bound the authorized body glyph/reroute transform using actual read-back objects.

    This is a geometric/attribute and named-pin guard, not an independent native certificate.
    Native and full literal fidelity remain mandatory at the saved deliverable gate.
    """
    from itertools import zip_longest
    from n2s.extract import extract, _net_alias_keys
    from n2s.schematic import RAIL_ROLES
    aliases = source.interface.aliases
    alias_kw = {"net_aliases": aliases, "net_alias_dialect": source.dialect} if aliases else {}
    key = _net_alias_keys(aliases, source.dialect)[0]
    fold = (lambda x: str(x)) if source.dialect == "spectre" else (lambda x: str(x).lower())
    def devices(sch):
        out = {}
        for i in sch.insts.values():
            if i.role == "device":
                name = fold(i.dev or (i.label or "").split("\n")[0])
                if name in out:
                    raise ValueError("duplicate body-transform device " + name)
                out[name] = i
        return out
    def pins(i):
        return {i.pin_map.get(r, r): i.pin_xy(r) for r in i.sym.pins}
    left, right = devices(before), devices(after)
    src = {fold(d.name): d for d in source.devices}
    if set(left) != set(right) or set(left) != set(src):
        raise ValueError("body transform changes device identities")
    extracted = []
    for sch in (before, after):
        circuit, _ = extract(sch, source.name, naming="r3", ir="canon", **alias_kw)
        ds = {fold(d.name): d for d in circuit.devices}
        if set(ds) != set(src) or len(ds) != len(circuit.devices):
            raise ValueError("body transform extracted identities disagree")
        for name, d in ds.items():
            expected = src[name]
            if set(d.pins) != set(expected.pins) or any(key(d.pins[r]) != key(expected.pins[r]) for r in d.pins):
                raise ValueError("body transform changes source named pin partition: " + name)
        extracted.append(ds)
    converted = []
    for name, a in left.items():
        b, d = right[name], src[name]
        if a.attrs != b.attrs or a.label != b.label:
            raise ValueError("body transform changes device attributes/text: " + name)
        pa, pb = pins(a), pins(b)
        if a.sym != b.sym:
            eligible = (d.kind in ("nmos", "pmos") and key(d.pins["b"]) == key(d.pins["s"])
                        and a.sym.name in (d.kind + "3", d.kind + "4") and b.sym.name == d.kind + "_lt3"
                        and extracted[0][name].kind == extracted[1][name].kind == d.kind
                        and key(extracted[0][name].pins["b"]) == key(extracted[0][name].pins["s"])
                        and key(extracted[1][name].pins["b"]) == key(extracted[1][name].pins["s"]))
            if not eligible or any(pa.get(r) != pb.get(r) for r in ("d", "g", "s")):
                raise ValueError("unauthorized body glyph or moved physical D/G/S: " + name)
            converted.append({"device": name, "before_shape": a.sym.name, "after_shape": b.sym.name})
        elif pa != pb or a.pin_map != b.pin_map or (a.x, a.y, a.flipH, a.flipV) != (b.x, b.y, b.flipH, b.flipV):
            raise ValueError("body transform moves a non-converted device: " + name)
    formal = {key(p.name) for p in source.interface.ports}
    def boundary(sch):
        # Keep actual terminal order and identities. A typed rail can itself be a
        # formal terminal; its geometry may move, its identity/role cannot change.
        return [(i.id, i.role, i.net, i.label, i.attrs) for i in sch.insts.values()
                if i.role in ("port", "alias") or
                (i.role in RAIL_ROLES and key(i.net or i.label or ("0" if i.role == "gnd" else "")) in formal)]
    if boundary(before) != boundary(after):
        raise ValueError("body transform changes boundary roles/names/directions or supply aliases")
    def changes(role):
        a = {k: i for k, i in before.insts.items() if i.role in role}
        b = {k: i for k, i in after.insts.items() if i.role in role}
        return sum(a.get(k) != b.get(k) for k in set(a) | set(b))
    return {"converted_devices": converted,
            "changed_wires": sum(a != b for a, b in zip_longest(before.wires, after.wires)),
            "changed_labels": changes(("netlabel",)), "changed_rails": changes(RAIL_ROLES),
            "changed_ports": changes(("port",)), "guard": "saved geometry/attrs/named pins; native gate pending"}


def _body_tie_final(ctx, cfg, chosen, sch, mirrored):
    """Round 7 (flag bodyfinal; the user's question about the body-tie line): every MOS whose bulk is its own source is
    drawn with the body-tied 3-terminal glyph (as the primitive cells are), in every drawing. The glyph is a symbol
    choice, not a layout choice, so it is applied to the CHOSEN placement after selection: the selected candidate is
    redrawn with the same placement and labels and the body-tied glyph, mirrored as the selected drawing was, and the
    redrawing replaces it only if it verifies at no higher rung with no more hard / severe visual defects. Returns
    (delivered sch, report)."""
    import copy
    from dataclasses import replace
    from .drawing import draw, measure
    rep = {"applied": False}
    try:
        cfg2 = replace(cfg, body_source=True)
        pl = copy.deepcopy(chosen.ev.pl)
        sch2, rung2, ok2, text2 = draw(ctx, pl, chosen.labels, cfg2)
        m0 = chosen.ev.m
        if not ok2:
            rep["reason"] = "redrawing_not_verified"
            return sch, rep
        m2 = measure(ctx, sch2, text2, ok2, rung2, chosen.labels, cfg2)
        worse = [k for k in ("rung", "hard", "visual_severe") if (m2.get(k) or 0) > (m0.get(k) or 0)]
        if worse:
            rep.update(reason="redrawing_worse", worse=worse)
            return sch, rep
        n_lt3 = sum(1 for i in sch2.insts.values() if str(getattr(i.sym, "name", "")).endswith("_lt3"))
        if not n_lt3:
            rep["reason"] = "no_body_tied_device"
            return sch, rep
        if mirrored:
            sch3, _, mir, ok3 = normalize(ctx, sch2, None, cfg, force=True)
            if not (mir and ok3):
                rep["reason"] = "mirror_of_redrawing_failed"
                return sch, rep
            sch2 = sch3
        from n2s.drawio import read_drawio, to_drawio
        from n2s.config import profile
        from n2s.pipeline import evaluate
        from .drawing import _visibility_regressions
        before = read_drawio(to_drawio(sch, cfg=profile("r3")), ctx.c.name)
        after = read_drawio(to_drawio(sch2, cfg=profile("r3")), ctx.c.name)
        bounded = validate_body_transform(ctx.c, before, after)
        ev0 = evaluate(ctx.c, before, cfg=profile("r3"))
        ev2 = evaluate(ctx.c, after, cfg=profile("r3"))
        if not ev2["verified"] or _visibility_regressions(ev0, ev2):
            rep["reason"] = "production_or_visibility_regression"
            return sch, rep
        from n2s.layout_contracts import required, observation_passes
        if required(ctx):
            from n2s.saved_layout_observer import observe_saved_reference
            parent_text, proposed_text = to_drawio(before, cfg=profile("r3")), to_drawio(after, cfg=profile("r3"))
            parent = observe_saved_reference(ctx.reference_contract, parent_text)
            proposed = observe_saved_reference(ctx.reference_contract, proposed_text)
            if not observation_passes(ctx.reference_contract, parent_text, parent):
                raise ValueError("invalid reference body-transform parent")
            if not observation_passes(ctx.reference_contract, proposed_text, proposed):
                rep.update(reason="reference_postcondition_failed", parent_reference=parent, proposed_reference=proposed)
                return sch, rep
        rep.update(applied=True, n_body_tied=n_lt3, rung=rung2, **bounded)
        return sch2, rep
    except Exception as e:  # noqa: BLE001 - the selected drawing stays the deliverable; the failure is recorded
        rep["reason"] = f"error: {type(e).__name__}: {str(e)[:160]}"
        return sch, rep


def run_designer_method(ctx, cfg, intent, *, budget=None, tag="designer", control_proposals=True,
                        intent_proposals=True, intent_labels=True, selection="designer", progress=None,
                        conventions="r4", initial_proposal_order="legacy",
                        direction_frame="legacy_anticipated", execution_config=None):
    """Designer search with a fixed unique budget and optional r5 layout conventions.

    Returns process-local _pool and the actual final schematic under both _sch and _final_sch.
    """
    validate_direction_context(ctx.c, direction_frame, execution_config, cfg)
    from n2s.layout_contracts import validate_reference_context, required, NoReferenceAdmissibleCandidate
    validate_reference_context(ctx, intent)
    if initial_proposal_order not in ("legacy", "converge_first"):
        raise ValueError("unknown initial_proposal_order: " + str(initial_proposal_order))
    budget = budget or UniqueBudget()
    comp = compile_intent(ctx, intent)
    if getattr(cfg, "branch_cols", False):      # round 7 (flag branchcols): the intent's stacked halves (compose)
        ctx._r7_vrel = vertical_stage_relations(ctx, intent)
    if getattr(cfg, "keep_halves", False):
        # round 7 (cmp-place B): the halves of the differential paths, half 0 = the left port's half (leaf_spec,
        # compose and the pair-swap move read them for the states of intent proposals)
        from n2s.intent import axis_halves
        ctx._r7_halves = axis_halves(intent, ctx.c)
    pool = DesignerPool(ctx, cfg, Evaluator(), tag, budget, intent, comp["direction"], progress,
                        direction_frame=direction_frame, execution_config=execution_config)
    pool.selection = selection
    pool.conventions = conventions
    # round 7 (generality): the budget also bounds a drawing in progress (probe.m3.drawing.draw)
    ctx._draw_deadline = pool.t0 + budget.max_seconds
    from .unique_search import arrangement_input_key
    # round 7 (cmp-place): the leaves of an intent proposal follow the intent's drawing conventions - its label nets
    # (clocks, phases) carry no wire length (labelfree), mirror pairs keep their halves (halves), bridges across the
    # halves sit on the axis (bridgeaxis); control proposals keep today's leaves
    conv = _conv_wanted(cfg, ctx, comp)
    def propose_intent(a, pp, labels):
        for seed in (ctx.seed_block, ctx.seed_block + 1):
            if not pool.can_attempt():
                break
            k = arrangement_input_key(a, pp, seed)
            if conv and str(a.source).startswith("intent_"):
                # when that drawing does not verify on the pitch ladder with the intent's label nets drawn as labels
                # (a label rolled back to wires, or only the all-label fallback verifies), or repeats a candidate,
                # the proposal falls back to today's leaves
                got = pool.propose(lambda a=a, pp=pp, seed=seed, fr=labels: make_state(ctx, a, pp, seed, ctx.cache,
                                                                                    cfg, free=fr, conv=True),
                                   ("arr", k, tuple(sorted(labels)), "r7conv"), labels=labels, source=a.source,
                                   stage="arr", accept=lambda e, fr=labels: _free_ok(e, fr))
                if got is not None or not pool.can_attempt():
                    continue
            pool.propose(lambda a=a, pp=pp, seed=seed: make_state(ctx, a, pp, seed, ctx.cache, cfg),
                         ("arr", k, tuple(sorted(labels))), labels=labels, source=a.source, stage="arr")

    order_report = None
    if initial_proposal_order == "converge_first":
        eligible = (intent_proposals and getattr(ctx, "_r7_glyph_face", False)
                    and bool(getattr(intent, "flow_rtl", None)))
        first = next((a for a in comp["arrangements"] if a.source == "intent_converge"), None)
        effective = eligible and first is not None
        order_report = {"requested": initial_proposal_order,
                        "effective": "converge_first" if effective else "legacy",
                        "fallback_reason": None if effective else "validated_convergence_unavailable"}
        if effective:
            conv = True
            propose_intent(first, comp["pairs"], comp["labels"] if intent_labels else frozenset())
            if not pool.cands:
                order_report["fallback_reason"] = "convergence_proposal_did_not_produce_candidate"
    if initial_proposal_order == "legacy" or pool.can_attempt():
        zs = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
        _arr_attempt(pool, zs, ctx.pairs0, ctx.seed_block, "zsrc")
        if pool.can_attempt():
            _arr_attempt(pool, zs, ctx.pairs0, ctx.seed_block + 1, "zsrc")
    if conventions == "r5" and pool.can_attempt():
        _template_attempts(pool, ctx, comp)
    if conventions == "r5" and pool.can_attempt():
        _block_attempts(pool, ctx)
    props = []
    if intent_proposals:
        props += [(a, comp["pairs"], comp["labels"] if intent_labels else frozenset()) for a in comp["arrangements"]]
    if control_proposals and pool.can_attempt():
        prox = _common_proxy(pool, ctx, cfg)
        parts = H.gen_part(ctx, 3)
        props += [(a, ctx.pairs0, frozenset()) for a in (([prox[0]] if prox else []) + parts[:1] + prox[1:2])]
    for a, pp, labels in props:
        propose_intent(a, pp, labels)
    pool.refill_state = RefillState(ctx)
    refill(pool, ctx, cfg, pool.refill_state)
    if order_report is not None:
        order_report.update(first_actual_source=pool.attempts[0]["source"] if pool.attempts else None,
                            n_attempts=len(pool.attempts), n_unique=len(pool.cands),
                            anchor_evidence=getattr(ctx, "_r7_convergence_report", None))
        ctx._initial_proposal_order_report = order_report
        pool.initial_proposal_order_report = order_report
    if not pool.cands:
        if required(ctx):
            raise NoReferenceAdmissibleCandidate(pool)
        raise RuntimeError("Designer search produced no routed candidates: " + str(pool.stop_reason))
    if conventions == "r5":
        _block_final(pool, ctx)
    # round 7: the deadline stays for the body-tie redraw of the chosen placement (bodyfinal): past the budget it tries
    # rung 0 and the all-label fallback only, and replaces the chosen drawing only at no higher rung (as always)
    pool.can_attempt()
    chosen = pool.select_designer()
    if pool.uses_actual():
        accepted = pool.accepted_view(chosen)
        if not accepted.metrics.get("verified"):
            raise ValueError("No verified accepted direction view: " + str(accepted.error or accepted.decision))
        sch = copy.deepcopy(accepted.sch)
        mirrored, norm_ok = accepted.decision["mirrored"], accepted.decision["norm_ok"]
    else:
        from n2s.designer_fidelity import layout_from_schematic
        sch = chosen.ev.sch
        sch, _, mirrored, norm_ok = resolve_direction(
            ctx, sch, comp["direction"], cfg, conventions=conventions, source=chosen.source,
            side_vote=side_mirror_vote(layout_from_schematic(sch), intent) if conventions == "r5" else 0,
            directional_glyphs=has_directional_glyphs(sch) if conventions == "r5" else False,
            normalizer=normalize)
    normalized_sch = sch
    body_final = None
    if getattr(cfg, "body_final", False):
        sch, body_final = _body_tie_final(ctx, cfg, chosen, sch, mirrored)
    if required(ctx):
        from n2s.drawio import to_drawio
        from n2s.saved_layout_observer import observe_saved_reference
        from n2s.layout_contracts import observation_passes, ReferenceCandidateRejected
        final_reference = observe_saved_reference(ctx.reference_contract, to_drawio(sch, cfg=execution_config))
    row = _row(ctx, cfg, pool, chosen, sch, tag, "round4-designer", tag, {"tie_fired": False, "n_tied": 0},
               mirrored, norm_ok)
    if required(ctx):
        row["reference_layout_final_object"] = final_reference
    if body_final is not None:
        row["body_tie_final"] = body_final
    # Historical scores above describe the candidate used for selection. Measure
    # the actual delivered object separately, including any mirror/body redraw.
    from n2s.drawio import to_drawio
    from .drawing import measure
    final_rung = body_final["rung"] if body_final and body_final.get("applied") else chosen.m["rung"]
    row["final_artifact_metrics"] = measure(ctx, sch, to_drawio(sch), bool(chosen.m["verified"]),
                                            final_rung, chosen.labels, cfg)
    row["final_artifact_metrics_scope"] = "actual final schematic readback; historical candidate scores/DCO unchanged"
    if pool.uses_actual():
        from n2s.drawio import read_drawio
        from n2s.pipeline import evaluate
        from n2s.designer_fidelity import layout_from_schematic
        final_text = to_drawio(sch, cfg=execution_config)
        final = read_drawio(final_text, sch.name)
        from .drawing import PROVENANCE_FIELDS
        for field in (*PROVENANCE_FIELDS, "label_rollbacks"):
            if field in sch.meta:
                final.meta[field] = copy.deepcopy(sch.meta[field])
        verdict = evaluate(ctx.c, final, via_drawio=False, cfg=execution_config)
        final.meta["production_verdict"] = verdict
        final_metrics = measure(ctx, final, final_text, bool(accepted.metrics["verified"] and verdict["verified"]),
                                final_rung, chosen.labels, cfg)
        row.update(direction_frame=direction_frame, execution_config={
                       "profile": execution_config.profile, "writer": execution_config.writer,
                       "gate": execution_config.gate},
                   raw_candidate_metrics=copy.deepcopy(chosen.m), selection_metrics=copy.deepcopy(accepted.metrics),
                   raw_candidate_sha256=accepted.raw_sha256,
                   selection_DCO=pool.dco(chosen), DCO_frame="selection_accepted",
                   DCO_artifact_sha256=accepted.sha256, selection_artifact_sha256=accepted.sha256,
                   final_artifact_metrics=final_metrics,
                   final_artifact_metrics_scope="actual final saved readback, separate from selection accepted view",
                   final_artifact_DCO=pool.cost_actual(final, layout_from_schematic(final), final_metrics, chosen.source),
                   final_artifact_DCO_frame="final_saved_readback",
                   final_artifact_sha256=hashlib.sha256(final_text.encode()).hexdigest(),
                   direction_resolution=copy.deepcopy(pool.direction_stats))
    row.update(unique_target=budget.target, n_unique=len(pool.cands), budget_status=pool.stop_reason,
               n_attempts=len(pool.attempts), n_routed_requests=pool.n_routed_requests,
               n_eval_unique=len(pool.actual_keys), n_unique_drawings=len(pool.draw_hashes),
               budget_complete=len(pool.cands) == budget.target, max_attempts=budget.max_attempts,
               max_seconds=budget.max_seconds, selected_idx=chosen.idx, selected_source=chosen.source,
               wall=round(time.perf_counter() - pool.t0, 3), DCO=pool.dco(chosen), intent_source=intent.source,
               compile_report=comp["report"],
               n_intent_unique=sum(c.source.startswith("intent_") for c in pool.cands))
    if selection == "review_wired":
        row.update(selection_profile=selection, selection_policy=selection_policy(selection),
                   selected_fallback_penalty=review_fallback_penalty(pool.metrics(chosen)))
    if order_report is not None:
        order_report.update(first_actual_source=pool.attempts[0]["source"] if pool.attempts else None,
                            n_attempts=len(pool.attempts), n_unique=len(pool.cands),
                            anchor_evidence=getattr(ctx, "_r7_convergence_report", None))
        row["initial_proposal_order"] = order_report
    row["block_report"] = getattr(pool, "block_report", [])
    if getattr(ctx, "reference_contract", None) is not None:
        from dataclasses import asdict
        row["reference_contract"] = asdict(ctx.reference_contract)
        row["reference_contract_hash"] = ctx.reference_contract.hash
        row["reference_intent_binding"] = asdict(ctx.reference_intent_binding)
        row["reference_layout_mode"] = ctx.reference_contract.mode
    row["_pool"] = pool
    row["_normalized_sch"] = normalized_sch
    row["_sch"] = sch
    row["_final_sch"] = sch
    return row


__all__ = ["compile_intent", "vertical_stage_relations", "DesignerPool", "run_designer_method", "RefillState", "refill"]
