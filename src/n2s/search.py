"""Candidate evaluation, pools and label-set search (WP-J; I3 §6.2, §6.4-6.6, §6.11; ROUND3_DECISIONS.md amendment 3:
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
