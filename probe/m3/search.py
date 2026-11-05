"""Verified arrangement search: Pool, slots, route-only moves, label stage, (K, S) selection, tie-break, methods.
Port target: `n2s/search.py` (WP-J).  METHOD_V3 §2.3, §2.6, §2.7, §5.1, §5.2.

Accounting (§5.1): every arm spends E = 28 routed evaluations (8 arrangement-stage, E_move = 12, E_lab = 8) plus the
twin's latency bonus; requested evaluations are counted per arm whether or not the engine-wide evaluation cache
already holds the result, so an arm's counts and effort are those of a standalone run. Leaf solves are charged once
per distinct leaf spec an arm uses (det_sum, det_max).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field, replace

from . import hierarchy as H
from .config import BONUS_R2, ProbeConfig
from .drawing import PROVENANCE_FIELDS, agree, centres, draw, measure, needs_mirror, normalize, tau_designer
from .labels import crossing_nets
from .place import (apply_move, block_moves, device_moves, make_flat_state, make_state, placement, placement_hash,
                    proxy_score)


# --------------------------------------------------------------------------------------------- evaluation cache
@dataclass
class Eval:
    ph: str
    labels: frozenset
    m: dict
    sch: object
    text: str
    cross: dict
    pl: object
    geom: dict
    block_of: dict
    t: float


class Evaluator:
    """Exact evaluation cache keyed by (placement hash, label set, drawing configuration); shared by every arm run on
    one circuit (engine-wide), so mixes that share candidates do not re-route them."""

    def __init__(self):
        self.store = {}
        self.n_computed = 0

    def __call__(self, ctx, state, labels, cfg) -> Eval:
        from n2s.layout_contracts import required, observation_passes, ReferenceCandidateRejected
        from n2s.saved_layout_observer import observe_saved_reference
        pl, geom, block_of = placement(ctx, state, cfg)
        if getattr(cfg, "rail_intent", False):   # round 7 (rails-fallback): the arrangement source, for drawing._rail_rungs
            pl.arr_source = str(getattr(getattr(state, "arr", None), "source", "") or "")
        ph = placement_hash(pl)
        key = (ph, frozenset(labels), cfg.gate, cfg.bulk4, cfg.rrr_iters, cfg.rung0, cfg.production,
               getattr(cfg, "tree_heuristic", "bbox"))
        if getattr(ctx, "reference_contract", None) is not None:
            from n2s.layout_contracts import digest
            key += (ctx.reference_contract.hash, ctx.reference_intent_binding.adjusted_digest, digest(vars(cfg)))
        if key in self.store:
            cached = self.store[key]
            if required(ctx) and not observation_passes(ctx.reference_contract, cached.text,
                                                       cached.m.get("reference_layout")):
                raise ReferenceCandidateRejected("stale_cached_observer", "evaluation_cache", ctx.reference_contract.hash)
            return cached
        t0 = time.perf_counter()
        sch, rung, ok, text = draw(ctx, pl, labels, cfg)
        m = measure(ctx, sch, text, ok, rung, labels, cfg)
        if getattr(ctx, "reference_contract", None) is not None:
            m["reference_layout"] = observe_saved_reference(ctx.reference_contract, text)
        t = time.perf_counter() - t0
        e = Eval(ph, frozenset(labels), m, sch, text, crossing_nets(sch), pl, geom, block_of, t)
        self.store[key] = e
        self.n_computed += 1
        return e


@dataclass
class Cand:
    idx: int
    state: object
    labels: frozenset
    ev: Eval
    source: str
    stage: str                        # 'arr' | 'move' | 'label'
    parent: int | None = None
    slot: str = ""

    @property
    def m(self):
        return self.ev.m

    @property
    def KS(self):
        return (self.m["K"], self.m["S"], self.idx)


def better(a: Cand, b: Cand) -> bool:
    """Acceptance (§2.6): a replaces b iff dK < 0, or dK == 0 and dS < 0."""
    ka, kb = a.m["K"], b.m["K"]
    if ka < kb:
        return True
    return ka == kb and a.m["S"] < b.m["S"]


# --------------------------------------------------------------------------------------------- the pool
class Pool:
    def __init__(self, ctx, cfg: ProbeConfig, evaluator: Evaluator, arm: str, reserve=None):
        from n2s.layout_contracts import required
        if required(ctx) and not hasattr(self, "admit_candidate"):
            raise ValueError("required reference layout unsupported by fixed-slot Pool")
        self.ctx, self.cfg, self.ev, self.arm = ctx, cfg, evaluator, arm
        self.cands = []
        self.keys = set()                 # structural keys, retained for reserve exclusion and n_arr
        self.arr_inputs = set()           # arrangement + constraint fingerprints already placed as a slot
        self.phs = set()                  # placement hashes of arrangement-stage candidates
        self.reserve = reserve or H.ReserveStream(ctx)
        self.n_eval = 0
        self.n_eval_stage = {"arr": 0, "move": 0, "label": 0}
        self.n_refill_dup = 0
        self.n_refill_short = 0
        self.n_dup_eval = 0
        self.leaf_keys = set()
        self.eval_keys = set()
        self.t_first_verified = None
        self.t0 = time.perf_counter()
        self.snapshot = None
        self.log = []
        self.selection_filter = None      # opt-in production quality scope; legacy selection remains unchanged
        self.selection_meta = {}

    # ---------------------------------------------------------------- evaluation
    def _charge_leaves(self, state):
        for lf in state.leaves.values():
            self.leaf_keys.add(lf.spec_key)

    def evaluate(self, state, labels, source, stage, parent=None, slot=""):
        e = self.ev(self.ctx, state, labels, self.cfg)
        self._charge_leaves(state)
        self.eval_keys.add((e.ph, e.labels))
        c = Cand(len(self.cands), state, frozenset(labels), e, source, stage, parent, slot)
        self.cands.append(c)
        self.n_eval += 1
        self.n_eval_stage[stage] += 1
        if self.t_first_verified is None and e.m["verified"]:
            self.t_first_verified = round(time.perf_counter() - self.t0, 3)
        return c

    # ---------------------------------------------------------------- selection helpers
    def verified(self, upto=None):
        cs = self.cands if upto is None else self.cands[:upto]
        return [c for c in cs if c.m["verified"]]

    def best(self, upto=None, stage=None) -> Cand | None:
        cs = self.cands if upto is None else self.cands[:upto]
        if stage:
            cs = [c for c in cs if c.stage == stage]
        if not cs:
            return None
        return min(cs, key=lambda c: c.KS)

    def top_distinct(self, n, upto=None):
        cs = sorted(self.cands if upto is None else self.cands[:upto], key=lambda c: c.KS)
        out, seen = [], set()
        for c in cs:
            if c.ev.ph in seen or not c.m["verified"]:
                continue
            seen.add(c.ev.ph)
            out.append(c)
            if len(out) >= n:
                break
        if not out and cs:
            out = cs[:1]
        return out

    # ---------------------------------------------------------------- arrangement stage
    @staticmethod
    def _arr_input(a, pairs):
        return (a.key(), pairs.hard_hash(), pairs.soft_hash())

    def seen_arr(self, a, pairs):
        return self._arr_input(a, pairs) in self.arr_inputs

    def _make_arr_state(self, a, pairs, seed):
        self.keys.add(a.key())
        self.arr_inputs.add(self._arr_input(a, pairs))
        return make_state(self.ctx, a, pairs, seed, self.ctx.cache, self.cfg)

    def add_arr(self, a, pairs, seeds, slot, refill_pairs=None):
        """Place every new arrangement/constraint input before comparing final geometry.

        Repeated complete inputs or placement hashes use the shared structural reserve (default pairs).
        Soft-edited proposals and matched controls therefore cannot be dropped solely for sharing an arrangement.
        """
        ctx, cfg = self.ctx, self.cfg
        refill_pairs = refill_pairs or ctx.pairs0
        out = []
        if a is not None and self.seen_arr(a, pairs):
            self.n_refill_dup += 1
            r = self.reserve.take(1, self.keys)
            a, pairs = (r[0], refill_pairs) if r else (None, pairs)
        if a is None:
            return out
        self.keys.add(a.key())
        for s in seeds:
            aa, pp = a, pairs
            state = self._make_arr_state(aa, pp, s)
            pl, _, _ = placement(ctx, state, cfg)
            ph = placement_hash(pl)
            tries = 0
            while ph in self.phs and tries < 6:
                self.n_refill_dup += 1
                tries += 1
                r = self.reserve.take(1, self.keys)
                if not r:
                    break
                aa, pp = r[0], refill_pairs
                state = self._make_arr_state(aa, pp, s)
                pl, _, _ = placement(ctx, state, cfg)
                ph = placement_hash(pl)
            if ph in self.phs:
                self.n_dup_eval += 1
            self.phs.add(ph)
            out.append(self.evaluate(state, (), aa.source or slot, "arr", slot=slot))
        return out

    def add_flat(self, pairs, seeds, slot="flat"):
        out = []
        for s in seeds:
            state = make_flat_state(self.ctx, pairs, s, self.ctx.cache, self.cfg)
            c = self.evaluate(state, (), "flat", "arr", slot=slot)
            self.phs.add(c.ev.ph)
            out.append(c)
        return out

    def beam_eval(self, pairs, n=2, slot="beam"):
        """beam<k>: each evaluation routes the next first-improvement neighbour of the current best routed
        arrangement (block swap, band move, block mirror, satellite on/off) at the best candidate's seed."""
        out = []
        for _ in range(n):
            cur = min((c for c in self.cands if c.stage == "arr" and c.state.arr is not None), key=lambda c: c.KS,
                      default=None)
            if cur is None:
                break
            nb = [a for a in H.arrangement_neighbours(cur.state.arr, self.ctx)
                  if not self.seen_arr(a, pairs)]
            state = None
            src = "beam"
            for cand in nb:                      # skip neighbours whose placement is already in the pool (no cost)
                cand = replace(cand, source="beam")
                st = self._make_arr_state(cand, pairs, cur.state.seed)
                pl, _, _ = placement(self.ctx, st, self.cfg)
                if placement_hash(pl) in self.phs:
                    continue
                state = st
                break
            if state is None:
                r = self.reserve.take(1, self.keys)
                if not r:
                    break
                self.n_refill_short += 1
                state = self._make_arr_state(r[0], self.ctx.pairs0, cur.state.seed)
                src = r[0].source
            c = self.evaluate(state, (), src, "arr", parent=cur.idx, slot=slot)
            self.phs.add(c.ev.ph)
            out.append(c)
        return out

    # ---------------------------------------------------------------- moves (M10)
    def _scores(self, cand):
        cn = cand.ev.cross
        dscore = {d: sum(cn.get(n, 0) for n in self.ctx.by[d].pins.values()) for d in self.ctx.by}
        bscore = {}
        for d, b in cand.ev.block_of.items():
            if isinstance(b, int):
                bscore[b] = bscore.get(b, 0) + dscore.get(d, 0)
        return dscore, bscore

    def _move_queue(self, cand):
        dscore, bscore = self._scores(cand)
        mv = device_moves(self.ctx, cand.state, cand.ev.pl, cand.ev.block_of, dscore) + \
            block_moves(self.ctx, cand.state, bscore)
        return [m for _, m in sorted(mv, key=lambda t: (-t[0], repr(t[1])))]

    def move_search(self, starts, E, snapshot_at=None):
        """Route-only moves, round-robin over the start candidates, first improvement under (K, S). A move whose
        child placement equals one already evaluated in this pool is skipped without spending an evaluation.
        Returns (spent, accepted)."""
        cfg = self.cfg
        tracks = [{"cur": s, "queue": None, "alive": True} for s in starts]
        spent = acc = 0
        seen = {(c.ev.ph, c.labels) for c in self.cands}
        if snapshot_at == 0:
            self.snapshot = len(self.cands)
        while spent < E and any(t["alive"] for t in tracks):
            for t in tracks:
                if spent >= E:
                    break
                if not t["alive"]:
                    continue
                child = None
                while True:
                    if t["queue"] is None:
                        t["queue"] = self._move_queue(t["cur"])
                    if not t["queue"]:
                        t["alive"] = False
                        break
                    mv = t["queue"].pop(0)
                    st2 = apply_move(self.ctx, t["cur"].state, mv)
                    pl, _, _ = placement(self.ctx, st2, cfg)
                    ph = placement_hash(pl)
                    if (ph, t["cur"].labels) in seen:
                        continue
                    seen.add((ph, t["cur"].labels))
                    child = self.evaluate(st2, t["cur"].labels, f"move:{mv[0]}", "move", parent=t["cur"].idx)
                    break
                if child is None:
                    continue
                spent += 1
                if snapshot_at is not None and spent == snapshot_at:
                    self.snapshot = len(self.cands)
                ok = better(child, t["cur"])
                if ok and cfg.moves == "bguard" and child.m["K"] < t["cur"].m["K"]:
                    ok = child.m["B"] <= t["cur"].m["B"] + 1
                if ok:
                    t["cur"], t["queue"] = child, None
                    acc += 1
        if snapshot_at is not None and self.snapshot is None:
            self.snapshot = len(self.cands)
        return spent, acc

    # ---------------------------------------------------------------- labels (M12)
    def label_stage(self, start, E):
        """Greedy whole-net labels in eligible(c), ordered by crossing participation on the current best drawing
        (ties canonical), accepted iff dK < 0 or (dK == 0 and dS < 0); stops at E evaluations or when no candidate
        net crosses anything. XL prunes to the 12 most congested nets at the start."""
        ctx = self.ctx
        cur = start
        spent = acc = 0
        tried = set()
        elig = list(ctx.eligible)
        if ctx.tier == "XL":
            cn0 = start.ev.cross
            elig = sorted(elig, key=lambda n: (-cn0.get(n, 0), ctx.net_rank.get(n, 0)))[:12]
        while spent < E:
            cn = cur.ev.cross
            cands = [n for n in elig if cn.get(n, 0) > 0 and n not in cur.labels and n not in tried]
            if not cands:
                break
            cands.sort(key=lambda n: (-cn[n], ctx.net_rank.get(n, 0)))
            n = cands[0]
            tried.add(n)
            child = self.evaluate(cur.state, cur.labels | {n}, "label", "label", parent=cur.idx)
            spent += 1
            if better(child, cur):
                cur = child
                acc += 1
        return cur, spent, acc

    # ---------------------------------------------------------------- selection (§2.6)
    def select(self, order_sem, direction, cands=None):
        cfg = self.cfg
        cs = cands if cands is not None else self.cands
        ver = [c for c in cs if c.m["verified"]]
        if not ver:
            return min(cs, key=lambda c: c.KS), {"tie_fired": False, "n_tied": 0}
        if self.selection_filter is not None:
            filtered, self.selection_meta = self.selection_filter(ver)
            allowed_ids = {id(c) for c in ver}
            if not filtered or any(id(c) not in allowed_ids for c in filtered):
                raise ValueError("Selection filter must return a nonempty subset of verified candidates")
            ver = filtered
        dstar = min(ver, key=lambda c: c.KS)
        n_tied_all = len({c.m["draw_hash"] for c in ver if c.m["K"] == dstar.m["K"]})   # distinct drawings
        if cfg.tie == "none":
            return dstar, {"tie_fired": False, "n_tied": n_tied_all}
        T = [c for c in ver if c.m["K"] == dstar.m["K"] and c.m["B"] <= dstar.m["B"] + cfg.bend_cap]

        def ag(c):
            cen = centres(c.ev.sch)
            mir = cfg.direction and needs_mirror(cen, direction)
            return agree(cen, order_sem, mir)
        scored = sorted(T, key=lambda c: (-round(ag(c), 9), c.m["S"], c.idx))
        ch = scored[0]
        return ch, {"tie_fired": ch.m["draw_hash"] != dstar.m["draw_hash"], "n_tied": n_tied_all,
                    "n_tie_set": len({c.m["draw_hash"] for c in T})}


# --------------------------------------------------------------------------------------------- generators per pool
def parse_mix(mix: str):
    out = []
    for part in mix.split("+"):
        part = part.strip()
        k = 1
        if part[0].isdigit():
            k, part = int(part[0]), part[1:]
        out += [part] * k
    return out


def prox_ranked(ctx, cfg, k_max=6):
    """prox<k>: compose every candidate of `hierarchy.prox_enumerate` (cached leaves, seed b, default pairs) without
    routing and rank by (straight-line crossings of per-net pin MSTs, inter-block HPWL). Cached on the context;
    returns (ranked arrangements, t_prox seconds, n_enumerated)."""
    memo = getattr(ctx, "_prox_memo", None)
    if memo is not None and memo[0] == (cfg.align_rows, cfg.gate_side, cfg.sym):
        return memo[1]
    t0 = time.perf_counter()
    cands = H.prox_enumerate(ctx)
    scored = []
    for a in cands:
        st = make_state(ctx, a, ctx.pairs0, ctx.seed_block, ctx.cache, cfg)
        pl, geom, block_of = placement(ctx, st, cfg)
        X, hp = proxy_score(ctx, pl, block_of)
        scored.append(((X, hp, a.key()), a))
    scored.sort(key=lambda t: t[0])
    ranked = [replace(a, source=f"prox{i}") for i, (_, a) in enumerate(scored[:max(k_max, 3)])]
    res = (ranked, round(time.perf_counter() - t0, 3), len(cands))
    ctx._prox_memo = ((cfg.align_rows, cfg.gate_side, cfg.sym), res)
    return res


class SlotStreams:
    def __init__(self, ctx, cfg, pool, pairs=None):
        self.ctx, self.cfg, self.pool = ctx, cfg, pool
        self.pairs = pairs if pairs is not None else ctx.pairs0
        self._rand = None
        self._part = None
        self._prox = None
        self.t_prox = 0.0
        self.n_prox = 0

    def next(self, g):
        ctx = self.ctx
        if g == "rand":
            if self._rand is None:
                self._rand = H.gen_rand(ctx, 16)
            return self._pop(self._rand)
        if g == "part":
            if self._part is None:
                self._part = H.gen_part(ctx, 3)
            return self._pop(self._part)
        if g == "prox":
            if self._prox is None:
                ranked, t, n = prox_ranked(ctx, self.cfg)
                self._prox, self.t_prox, self.n_prox = list(ranked), t, n
            return self._pop(self._prox)
        if g in ("zlo", "zlm", "zl"):
            a = {"zlo": ctx.z.ZLO, "zlm": ctx.z.ZLM, "zl": ctx.z.ZL}[g]
            d = H.decorate(a, ctx, ctx.side_fn)
            return d if not self.pool.seen_arr(d, self.pairs) else None
        if g == "zs":
            return H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
        raise ValueError(g)

    def _pop(self, lst):
        while lst:
            a = lst.pop(0)
            if not self.pool.seen_arr(a, self.pairs):
                return a
        return None


# --------------------------------------------------------------------------------------------- one arm
T_EVAL_R2 = {"S": 1.0, "M": 4.49, "L": 6.23, "XL": 6.23}      # E23 medians/means (s per routed evaluation)


def bonus_evals(ctx, cfg, tprox_median=0.0, t_eval_tier=None):
    """Twin latency bonus dE (§2.7): the per-tier constant from the round-2 constants (S 73, M 11, L 4) net of the
    twin's *recorded tier median* proxy time (never the circuit's own wall time: the bonus must not depend on load,
    so runs stay byte-identical). Iteration 0 uses tprox_median = 0 (the pre-registered constants); the measured
    t_prox is logged per circuit for the 10-21 re-estimate. Returns (dE, base)."""
    if cfg.bonus != "dE":
        return 0, 0
    base = BONUS_R2.get(ctx.tier, 4)
    t_eval = t_eval_tier or T_EVAL_R2[ctx.tier]
    net = max(0, base - int(math.floor(tprox_median / t_eval)))
    return net, base


def run_arm(ctx, cfg: ProbeConfig, evaluator: Evaluator, method="anchor_v3_twin", mix=None, arm="twin",
            pairs=None, llm_slots=None, d_sem=None, o_sem=None, llm_status=None, keep_pool=False):
    """One arm of the method on one circuit at seed block cfg.seed_block. Returns a result row (dict); with
    keep_pool the Pool object is attached under '_pool' (tests, diagnostics)."""
    t_all = time.perf_counter()
    b = ctx.seed_block
    seeds = (b, b + 1)
    pool = Pool(ctx, cfg, evaluator, arm)
    pairs = pairs or ctx.pairs0
    mix = mix or cfg.twin_mix
    streams = SlotStreams(ctx, cfg, pool, pairs)
    t_stage = {}
    # ---------------- arrangement stage (8 evaluations)
    t0 = time.perf_counter()
    if method == "c_flat8" or cfg.flat:
        pool.add_flat(pairs, tuple(range(b, b + 8)))
    elif method == "c_struct8" or not cfg.arrangements:
        zs = streams.next("zs")
        pool.keys.add(zs.key())
        for s in range(b, b + 8):
            st = pool._make_arr_state(zs, ctx.pairs0, s)
            pool.evaluate(st, (), "zsrc", "arr", slot="zs")
    else:
        comps = parse_mix(mix) if llm_slots is None else []
        if cfg.zs_slot:
            pool.add_arr(streams.next("zs"), ctx.pairs0, seeds, "zs")
        else:
            comps = [comps[0]] + comps if comps else comps
        if llm_slots is not None:
            for i, a in enumerate(llm_slots[:cfg.n_slots]):
                pool.add_arr(a, pairs, seeds, f"llm{i}")
            short = cfg.n_slots - len(llm_slots[:cfg.n_slots])
            for a in pool.reserve.take(short, pool.keys):
                pool.n_refill_short += 1
                pool.add_arr(a, ctx.pairs0, seeds, "res")
        for i, g in enumerate(comps):
            if g == "beam":
                pool.beam_eval(pairs, n=len(seeds), slot=f"beam{i}")
                continue
            a = streams.next(g)
            if a is None:
                r = pool.reserve.take(1, pool.keys)
                pool.n_refill_short += 1
                if not r:
                    continue
                pool.add_arr(r[0], ctx.pairs0, seeds, f"res:{g}")
            else:
                pool.add_arr(a, pairs, seeds, f"{g}{i}")
    t_stage["arr"] = round(time.perf_counter() - t0, 2)
    arr_best = pool.best()
    ties_pre = len({c.m["draw_hash"] for c in pool.verified() if arr_best and c.m["K"] == arr_best.m["K"]})
    # ---------------- move stage
    t0 = time.perf_counter()
    dE, dE_base = bonus_evals(ctx, cfg)
    E_move = cfg.E_move + dE
    E_lab = cfg.E_lab
    if cfg.moves == "reassign":                 # M10 ablation: 12 evaluations -> 6 more arrangements x 2 seeds
        extra = cfg.E_move // len(seeds)
        comps2 = parse_mix(mix)
        for i in range(extra):
            g = comps2[i % len(comps2)]
            if g == "beam":
                pool.beam_eval(pairs, n=len(seeds), slot=f"beamX{i}")
                continue
            a = streams.next(g) if g != "zs" else None
            if a is None:
                r = pool.reserve.take(1, pool.keys)
                pool.n_refill_short += 1
                a = r[0] if r else None
            if a is not None:
                pool.add_arr(a, pairs, seeds, f"X{g}{i}")
        E_move = dE
    if cfg.labels == "reassign":                # M12 ablation: E_lab -> move stage
        E_move += cfg.E_lab
        E_lab = 0
    starts = pool.top_distinct(2)
    spent, acc = pool.move_search(starts, E_move, snapshot_at=min(cfg.snapshot_at, E_move) if E_move else 0)
    t_stage["move"] = round(time.perf_counter() - t0, 2)
    pre_label_best = pool.best()
    ties_premove_label = len({c.m["draw_hash"] for c in pool.verified()
                              if pre_label_best and c.m["K"] == pre_label_best.m["K"]})
    # ---------------- label stage + selection
    d_sem = d_sem or ctx.z.direction
    o_sem = o_sem or ctx.z.order
    t0 = time.perf_counter()
    lab_spent = lab_acc = 0
    if cfg.tie == "pre":
        T = [c for c in pool.top_distinct(2) if c.m["K"] == pre_label_best.m["K"]]
        finals = []
        for c in T[:2]:
            f, s_, a_ = pool.label_stage(c, E_lab // max(1, len(T[:2])))
            lab_spent += s_
            lab_acc += a_
            finals.append(f)
        chosen, tie = pool.select(o_sem, d_sem, cands=finals or [pre_label_best])
    else:
        final, lab_spent, lab_acc = pool.label_stage(pre_label_best, E_lab)
        chosen, tie = pool.select(o_sem, d_sem)
    t_stage["label"] = round(time.perf_counter() - t0, 2)
    # ---------------- normalization (M16)
    sch = chosen.ev.sch
    mirrored, norm_ok = False, True
    if cfg.direction:
        sch, _, mirrored, norm_ok = normalize(ctx, chosen.ev.sch, d_sem, cfg)
    row = _row(ctx, cfg, pool, chosen, sch, method, mix, arm, tie, mirrored, norm_ok)
    row.update(n_eval_arr=pool.n_eval_stage["arr"], n_eval_move=spent, n_eval_label=lab_spent, move_acc=acc,
               label_moves=lab_acc, bonus_dE=dE, bonus_dE_base=dE_base, bonus_used=max(0, spent - cfg.E_move)
               if cfg.moves != "reassign" else 0, E_move=E_move, E_lab=E_lab,
               ties_arr=ties_pre, ties_prelabel=ties_premove_label, t_stage=t_stage, t_prox=streams.t_prox,
               n_prox=streams.n_prox, llm_status=llm_status, wall=round(time.perf_counter() - t_all, 2),
               arr_best_J=(arr_best.m["J"] if arr_best and arr_best.m["verified"] else None),
               prelabel_best_J=(pre_label_best.m["J"] if pre_label_best and pre_label_best.m["verified"] else None))
    # Z-twin-E (no bonus): the 12-move snapshot + its own label stage (exact prefix)
    if cfg.bonus == "dE" and pool.snapshot is not None:
        snap_best = pool.best(upto=pool.snapshot)
        n_before = len(pool.cands)
        fE, sE, aE = pool.label_stage(snap_best, cfg.E_lab)
        cands_E = pool.cands[:pool.snapshot] + pool.cands[n_before:]
        chE, tieE = pool.select(o_sem, d_sem, cands=cands_E)
        schE = chE.ev.sch
        mirE = False
        if cfg.direction:
            schE, _, mirE, _ = normalize(ctx, chE.ev.sch, d_sem, cfg)
        row["E_variant"] = _brief(ctx, chE, schE, tieE, mirE)
        row["E_variant"]["n_eval"] = pool.n_eval_stage["arr"] + min(spent, cfg.snapshot_at) + sE
    if keep_pool:
        row["_pool"] = pool
    return row


def _brief(ctx, ch, sch, tie, mirrored):
    m = ch.m
    out = {k: m[k] for k in ("J", "Jp", "X", "Lw", "B", "K", "S", "verified", "rung", "draw_hash")}
    out.update(arr_source=(ch.state.arr.source if ch.state.arr is not None else "flat"), pl_hash=ch.ev.ph,
               labels=sorted(ch.labels), tie_fired=tie.get("tie_fired"), dir_mirrored=mirrored)
    out.update({key: m[key] for key in PROVENANCE_FIELDS if key in m})
    if ctx.ref is not None:
        out["tau_x"], out["tau_y"], out["tau"] = tau_designer(sch, ctx.ref)
    return out


def _row(ctx, cfg, pool, ch, sch, method, mix, arm, tie, mirrored, norm_ok):
    m = ch.m
    a = ch.state.arr
    row = {"id": ctx.cid, "n": len(ctx.c.devices), "tier": ctx.tier, "method": method, "mix": mix, "arm": arm,
           "seed_block": ctx.seed_block, "n_stages": len(ctx.h.stage_ids)}
    row.update({k: m[k] for k in ("J", "Jp", "G_nr", "X", "Lw", "B", "WL", "area", "hard", "K", "S", "verified",
                                  "rung", "draw_hash", "label_rollbacks")})
    row.update(arr_source=(a.source if a is not None else "flat"), arr_key=(a.key() if a is not None else None),
               n_blocks=(len(a.blocks_in_band()) if a is not None else 1), stage=ch.stage, pl_hash=ch.ev.ph,
               labels=sorted(ch.labels), n_arr=len(pool.keys), n_eval=pool.n_eval,
               n_leafsets=len({c.idx for c in pool.cands if c.stage == "arr"}), n_leafspecs=len(pool.leaf_keys),
               det_sum=round(sum(_leaf_det(ctx, k) for k in pool.leaf_keys), 3),
               det_max=round(max([_leaf_det(ctx, k) for k in pool.leaf_keys] or [0.0]), 3),
               t_eval_sum=round(sum(e.t for e in _evals(pool)), 2), n_computed_engine=pool.ev.n_computed,
               tie_fired=tie.get("tie_fired"), n_tied=tie.get("n_tied"), n_tie_set=tie.get("n_tie_set"),
               dir_mirrored=mirrored, dir_ok=norm_ok, n_refill_dup=pool.n_refill_dup,
               direction_normalization_report=sch.meta.get("direction_normalization_report"),
               n_refill_short=pool.n_refill_short, n_dup_eval=pool.n_dup_eval,
               pairs_hard_hash=ch.state.pairs.hard_hash(), pairs_soft_hash=ch.state.pairs.soft_hash(),
               n_soft_edits=ch.state.pairs.n_soft_edits, t_first_verified=pool.t_first_verified,
               constructive_leaves=sum(1 for lf in ch.state.leaves.values() if lf.status == "CONSTRUCTIVE"))
    row.update({key: m[key] for key in PROVENANCE_FIELDS if key in m})
    if ctx.ref is not None:
        row["tau_x"], row["tau_y"], row["tau"] = tau_designer(sch, ctx.ref)
    return row


def _leaf_det(ctx, key):
    lf = ctx.cache.store.get(key)
    return lf.det if lf else 0.0


def _evals(pool):
    seen, out = set(), []
    for c in pool.cands:
        k = (c.ev.ph, c.labels)
        if k not in seen:
            seen.add(k)
            out.append(c.ev)
    return out


# --------------------------------------------------------------------------------------------- methods (§5.2)
def run_method(ctx, method, cfg: ProbeConfig, evaluator: Evaluator = None, **kw):
    """anchor_v3_twin (Z-twin, + latency bonus), anchor_v3_twinE (no bonus), c_struct8, c_rand, c_beam, c_part,
    c_proxy, c_level, c_flat8, mix:<twin mix>, anchor_v3 (offline: plan from the cache or ITT fallback)."""
    evaluator = evaluator or Evaluator()
    if method == "anchor_v3_twin":
        return run_arm(ctx, replace(cfg, bonus="dE"), evaluator, method, cfg.twin_mix, "twin", **kw)
    if method == "anchor_v3_twinE":
        return run_arm(ctx, replace(cfg, bonus="none"), evaluator, method, cfg.twin_mix, "twin", **kw)
    fam = {"c_rand": "3rand", "c_beam": "3beam", "c_part": "3part", "c_proxy": "3prox", "c_level": "zlo+zlm+zl"}
    if method in fam:
        return run_arm(ctx, replace(cfg, bonus="none"), evaluator, method, fam[method], "family", **kw)
    if method in ("c_struct8", "c_flat8"):
        return run_arm(ctx, replace(cfg, bonus="none"), evaluator, method, None, "family", **kw)
    if method.startswith("mix:"):
        return run_arm(ctx, cfg, evaluator, method, method[4:], "twin", **kw)
    if method == "anchor_v3":
        from .agent import anchor_slots
        sl = anchor_slots(ctx, cfg, kw.pop("plan", None))
        return run_arm(ctx, replace(cfg, bonus="none"), evaluator, method, cfg.twin_mix, "llm",
                       llm_slots=sl["slots"], pairs=sl["pairs"], d_sem=sl["direction"], o_sem=sl["order"],
                       llm_status=sl["status"], **kw)
    raise ValueError(method)


__all__ = ["Eval", "Evaluator", "Cand", "better", "Pool", "parse_mix", "prox_ranked", "SlotStreams", "bonus_evals",
           "run_arm", "run_method"]
