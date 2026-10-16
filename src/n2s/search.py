"""Production METHOD_V3 entry points: arrangement_context and run_arrangement.

They reuse the tested probe/m3 arrangement backend with the complete r3 renderer,
input ledger, name/parameter/card checks and emitted-file verification. The old
label-set-only design below is RETIRED by METHOD_V3: its unimplemented skeletons
are compatibility records, not required components of the active framework.

Historical label-set design (WP-J; I3 §6.2, §6.4-6.6, §6.11; ROUND3_DECISIONS.md amendment 3:
matched-space zero-LLM search (greedy_all_cap) and zero-LLM local search at the LLM's budget are primary controls).

  CandidateEvaluator(c, st=None, time_limit=10.0)(S, seed) -> CandEval; .pkey(S, seed) the placement key computed
      without placing ((partition(S), seed) on the round-2 engine; (seed,) under rule L1). One code path with
      agent.place_for + agent.realize_checked; auto-labels recomputed per S.
  pool_select(ev, S, shape=ANCHOR_POOL, sym_budget=None) -> (Cand, list[Cand]): [(S, s) for s in lab_seeds] +
      [(empty, s) for s in unl_seeds]; first minimum of agent.score wins; a symbol budget removes labelled candidates.
  run_selector(c, ev, sel, L=None) -> (LabelDecision, Cand, list[Cand]); run_suite(c, selectors) -> dict.
  Searches inside Omega = labels.label_space(c, gate, mode): greedy, greedy_pa, beam(3), oracle (|Omega| <= 7),
  greedy_cap (<= 4 placements, <= E_CAP[tier] evaluations incl. the pool), local_search, cong, greedy_dx.

WP0 skeleton: records are data; functions raise NotImplementedError.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PoolShape:
    lab_seeds: tuple = (0, 1, 2)
    unl_seeds: tuple = (0,)


ANCHOR_POOL = PoolShape()


@dataclass
class CandEval:
    score: float
    ev: dict
    sch: object                       # schematic.Schematic
    pkey: tuple
    drawn_labels: list = field(default_factory=list)
    drawn_wire: list = field(default_factory=list)
    rollbacks: list = field(default_factory=list)
    auto: list = field(default_factory=list)


@dataclass
class Cand:
    """One pool member: kind 'lab' (requested set S) or 'unl' (empty set) at a seed."""
    kind: str
    seed: int
    nets: frozenset = frozenset()
    ce: CandEval | None = None

    @property
    def score(self) -> float:
        raise NotImplementedError("WP-J: search.Cand.score (I3 §6.4)")


@dataclass(frozen=True)
class ComputeBudget:
    max_placements: int | None = None   # including the final pool
    max_evals: int | None = None        # including the final pool


# 4 + floor(Sonnet planner latency / median evaluation time) per tier (I3 §6.6); the formula is pre-registered and
# re-applied after the freeze with t_eval re-measured one job at a time.
E_CAP = {"S": 77, "M": 15, "L": 8, "XL": 8}


class CandidateEvaluator:
    """(S, seed) -> CandEval with a placement cache keyed by pkey (F3 common placements)."""

    def __init__(self, c, st=None, time_limit: float = 10.0, cfg=None):
        raise NotImplementedError("WP-J: search.CandidateEvaluator (I3 §6.4)")

    def pkey(self, S, seed: int) -> tuple:
        raise NotImplementedError("WP-J: search.CandidateEvaluator.pkey (I3 §6.4)")

    def __call__(self, S, seed: int) -> CandEval:
        raise NotImplementedError("WP-J: search.CandidateEvaluator.__call__ (I3 §6.4)")


def pool_select(ev, S, shape: PoolShape = ANCHOR_POOL, sym_budget=None) -> tuple:
    raise NotImplementedError("WP-J: search.pool_select (I3 §6.4)")


def pool_value(ev, T, shape: PoolShape = ANCHOR_POOL) -> float:
    """min(min_s score(T, s), score(empty, 0)): what the pool would select for T."""
    raise NotImplementedError("WP-J: search.pool_value (I3 §6.4)")


def run_selector(c, ev, sel, L=None) -> tuple:
    raise NotImplementedError("WP-J: search.run_selector (I3 §6.4)")


def run_suite(c, selectors) -> dict:
    raise NotImplementedError("WP-J: search.run_suite (I3 §6.4)")


def saved_label_set(run_dir, item_id: str, model: str, suffix: str = ""):
    """label_nets of a saved intent.json (None for a missing or empty file; R3_abl_s1 ag2459 is 0 bytes)."""
    raise NotImplementedError("WP-J: search.saved_label_set (I3 §6.4)")


__all__ = ["PoolShape", "ANCHOR_POOL", "CandEval", "Cand", "ComputeBudget", "E_CAP", "CandidateEvaluator",
           "pool_select", "pool_value", "run_selector", "run_suite", "saved_label_set"]


def arrangement_context(item, *, seed_block=0):
    """Production entry point for METHOD_V3's tested arrangement-search backend.

    The probe defaults stay unchanged. This bridge retains the complete source IR
    and uses the production emitted-file contract inside every candidate evaluation.
    """
    from probe.m3.config import ProbeConfig
    from probe.m3.context import build_ctx
    cfg = ProbeConfig(seed_block=seed_block, gate="verified", production=True, llm_pairs="on")
    return build_ctx(item, cfg)


def run_arrangement(item, *, method="anchor_v3_twinE", seed_block=0, plan_record=None,
                    artifact_stem=None, context=None, unique_budget=None, selection_filter=None):
    """Run one r3 arm with full verification and an explicit search budget.

    Omitted unique_budget retains the historical 8/12/8 caps. Round3b passes a
    UniqueBudget to count actual distinct routed outcomes and uses an independent
    topology-only control; historical matched-edit controls remain reproducible.

    Plans are supplied explicitly; this function never silently calls an API.
    API/parse failures use the same no-LLM refill stream and remain recorded in
    the ANCHOR arm. The returned verified flag describes the saved final file.
    """
    import hashlib
    import json
    from pathlib import Path
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.pipeline import evaluate
    from probe.m3.drawing import mirror_schematic
    from probe.m3.agent import anchor_slots
    from probe.m3.roles import matched_edit
    from probe.m3.search import Evaluator, run_method
    ctx = context or arrangement_context(item, seed_block=seed_block)
    if not ctx.cfg.production or ctx.cfg.gate != "verified":
        raise ValueError("Production arrangement search requires the full verification gate")
    raw = (plan_record or {}).get("plan", {}) if unique_budget is None or method == "anchor_v3" else {}
    slots = anchor_slots(ctx, ctx.cfg, raw=raw)
    edits = slots["pairs"].edits
    drops = sum(e[1] == "drop" for e in edits)
    adds = sum(e[1] == "add" for e in edits)
    control_pairs = matched_edit(ctx.pairs0, ctx.pc, drops, adds)
    if unique_budget is not None:
        from probe.m3.unique_search import run_unique_method
        def progress(record):
            if artifact_stem is not None:
                p = Path(artifact_stem).with_suffix('.attempts.jsonl')
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('a',encoding='utf-8') as f:
                    f.write(json.dumps(record,default=repr)+'\n')
        row = run_unique_method(ctx,method,ctx.cfg,budget=unique_budget,plan=raw,keep_pool=True,
                                selection_filter=selection_filter,progress=progress)
    else:
        row = run_method(ctx, method, ctx.cfg, Evaluator(), plan=raw, keep_pool=True) if method == "anchor_v3" else \
            run_method(ctx, method, ctx.cfg, Evaluator(), pairs=control_pairs, keep_pool=True)
    pool = row.pop("_pool")
    candidates = [c for c in pool.cands if c.ev.ph == row["pl_hash"] and sorted(c.labels) == row["labels"]]
    if not candidates:
        raise RuntimeError("Selected arrangement is absent from its candidate pool")
    selected = next((c for c in candidates if c.idx == row.get('selected_idx')),candidates[0])
    sch = mirror_schematic(selected.ev.sch) if row.get("dir_mirrored") else selected.ev.sch
    text = to_drawio(sch)
    verdict = evaluate(item["circuit"], sch, cfg=profile("r3"))
    row.update({k: verdict.get(k) for k in ("verified", "exact_bound", "interface_complete", "exact_attr",
               "verify_undecided", "issues", "issue_details", "input_complete", "visible_full", "lint_clean",
               "attr_total", "attr_preserved", "ref_total", "ref_preserved", "ctx_total", "ctx_preserved",
               "visual_severe", "visual_warnings", "visual_details")})
    row.update(
               draw_hash=hashlib.sha256(text.encode()).hexdigest(), engine="r3-arrangement",
               verification_contract="name-bound+attributes+cards+visible",
               input_sha256=item.get("sha256"), llm_soft_pairs="matched_add_drop_counts_common_hard_pairs",
               soft_edit_budget={"drop": drops, "add": adds},
               hard_pair_hash=ctx.pairs0.hard_hash(), control_pair_edits=list(control_pairs.edits),
               requested_pair_edits=list(edits),
               proposal_slots=len(slots["slots"] or []), proposal_status=slots["status"],
               plan_field_consumption={
                   "blocks.stages;primary;alternatives": "arrangement partition/order/bands/mirror",
                   "blocks.attach_to;blocks.side": "satellite placement when validated",
                   "signal_in;signal_out": "final direction normalization when valid",
                   "primary.order": "semantic candidate tie-break",
                   "pair_verdicts": "soft pair constraints; control add/drop counts matched",
                   "function;blocks.function;port_roles": "diagnostic only"})
    if unique_budget is not None:
        row.update(llm_soft_pairs="independent_control_shared_legal_soft_search",
                   model_conditioned_control=False,soft_edit_budget=None,
                   control_pair_edits=list(selected.state.pairs.edits) if method != 'anchor_v3' else [],
                   requested_pair_edits=list(edits) if method == 'anchor_v3' else [])
        row['plan_field_consumption']['pair_verdicts'] = (
            'model initial proposal soft constraints; independent shared legal soft-edit search in both arms')
    if method == "anchor_v3":
        rec = plan_record or {}
        row.update(llm_model=rec.get("model"), llm_status=rec.get("status", "missing_plan"),
                   llm_prompt_sha256=rec.get("prompt_sha256"), llm_usage=rec.get("usage", {}),
                   llm_latency=rec.get("latency", 0), llm_cached=rec.get("cached", False),
                   llm_live_calls=rec.get("live_calls", 0))
    if artifact_stem is not None:
        stem = Path(artifact_stem)
        stem.parent.mkdir(parents=True, exist_ok=True)
        stem.with_suffix(".drawio").write_text(text, encoding="utf-8")
        trace = [{"index": c.idx, "parent": c.parent, "slot": c.slot,
                  "stage": c.stage, "source": c.source, "seed": c.state.seed,
                  "placement_hash": c.ev.ph,
                  "arrangement_key": repr(c.state.arr.key()) if c.state.arr is not None else None,
                  "pairs_hard_hash": c.state.pairs.hard_hash(), "pairs_soft_hash": c.state.pairs.soft_hash(),
                  "pair_edits": list(c.state.pairs.edits),
                  "selected": c.idx == selected.idx,
                  "labels": sorted(c.labels), "verified": c.m["verified"],
                  "visible_full": c.ev.sch.meta.get("production_verdict", {}).get("visible_full"),
                  "issues": c.ev.sch.meta.get("production_verdict", {}).get("issues"),
                  "J": c.m["J"], "K": c.m["K"], "S": c.m["S"]} for c in pool.cands]
        for record,c in zip(trace,pool.cands):
            record.update({k:c.m.get(k) for k in ('visual_severe','visual_warnings','visible_full','X','Lw','hard','B','WL','area')})
            record['route_elapsed'] = c.ev.t
            if unique_budget is not None and c.state.arr is not None:
                from dataclasses import asdict
                record['arrangement'] = asdict(c.state.arr)
        stem.with_suffix(".candidates.json").write_text(json.dumps(trace, indent=2, default=list), encoding="utf-8")
        if row["verified"]:
            from n2s.junctions import write_presentation
            display_path = stem.with_suffix(".display.drawio")
            presentation = write_presentation(item["circuit"], sch, display_path)
            row["presentation"] = {
                "file": display_path.name, "ok": presentation["presentation_ok"],
                "verified": presentation["after"]["verified"],
                "visible_full": presentation["after"]["visible_full"],
                "visual_severe": presentation["after"].get("visual_severe"),
                "visual_warnings": presentation["after"].get("visual_warnings"),
                "crossings": presentation["after"]["crossings"],
                "label_wire_syms": presentation["after"]["label_wire_syms"],
                "wirelength": presentation["after"]["wirelength"],
                "output_sha256": presentation["output_sha256"]}
    return row


__all__ += ["arrangement_context", "run_arrangement"]
