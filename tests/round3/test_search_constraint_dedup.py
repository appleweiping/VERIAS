"""Development regression: structural identity must not discard a new solver input.

These tests run the real leaf solver and placement. The evaluator stops before routing;
the separate saved smoke covers the production drawing/verification path.
"""
from dataclasses import replace

import pytest

pytest.importorskip("ortools")

from probe.m3 import hierarchy as H
from probe.m3 import search as S
from probe.m3.config import ProbeConfig
from probe.m3.roles import matched_edit, soft_edit
from probe.m3.testing import ctx_of


class Reserve:
    def __init__(self, arrangements=()):
        self.remaining = list(arrangements)
        self.exclusions = []

    def take(self, n, keys):
        self.exclusions.append(set(keys))
        result = [a for a in self.remaining if a.key() not in keys][:n]
        self.remaining = [a for a in self.remaining if a not in result]
        return result


class PlacementOnly:
    def __call__(self, ctx, state, labels, cfg):
        pl, geom, blocks = S.placement(ctx, state, cfg)
        return S.Eval(S.placement_hash(pl), frozenset(labels),
                      {"verified": True, "K": 0, "S": 0}, None, "", {}, pl, geom, blocks, 0)


@pytest.fixture(scope="module")
def ctx():
    context = ctx_of("fx_multi")
    assert context.pairs0.hard and context.pairs0.soft
    return context


def edits(ctx, source):
    if source == "matched":
        return matched_edit(ctx.pairs0, ctx.pc, 1, 0)
    verdicts = [(p, "do_not_mirror") for p in (*ctx.pc.hard, *ctx.pc.soft)]
    return soft_edit(ctx.pairs0, ctx.pc, verdicts, "llm")


def trace_states(monkeypatch):
    actual, seen = S.make_state, []

    def traced(ctx, a, pairs, seed, cache, cfg):
        state = actual(ctx, a, pairs, seed, cache, cfg)
        seen.append(state)
        return state

    monkeypatch.setattr(S, "make_state", traced)
    return seen


@pytest.mark.parametrize("source", ["llm", "matched"])
def test_same_structure_new_soft_set_reaches_real_solver(ctx, monkeypatch, source):
    seen = trace_states(monkeypatch)
    base = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    proposal = replace(base, source=source)
    changed = edits(ctx, source)
    assert changed.hard == ctx.pairs0.hard and changed.soft != ctx.pairs0.soft
    pool = S.Pool(ctx, ProbeConfig(), PlacementOnly(), source, reserve=Reserve())
    pool.add_arr(base, ctx.pairs0, (0,), "zs")
    pool.add_arr(proposal, changed, (0,), source)
    assert [(s.pairs.soft_hash(), s.seed) for s in seen] == [
        (ctx.pairs0.soft_hash(), 0), (changed.soft_hash(), 0)]
    assert all(s.pairs.hard_hash() == ctx.pairs0.hard_hash() for s in seen)
    assert {leaf.spec_key for leaf in seen[0].leaves.values()} != {
        leaf.spec_key for leaf in seen[1].leaves.values()}
    assert len(pool.keys) == 1 and len(pool.arr_inputs) == 2


def test_same_constraint_slot_keeps_legacy_seed_and_provenance_dedup(ctx, monkeypatch):
    seen = trace_states(monkeypatch)
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    llm, matched = edits(ctx, "llm"), edits(ctx, "matched")
    assert llm.soft == matched.soft and llm.edits != matched.edits
    reserve = Reserve()
    pool = S.Pool(ctx, ProbeConfig(), PlacementOnly(), "llm", reserve=reserve)
    pool.add_arr(a, llm, (0, 1), "llm")
    pool.add_arr(a, matched, (0,), "matched")
    assert len(seen) == 2  # the slot retains both seeds; proposer identity is not an input
    pool.add_arr(a, matched, (2,), "matched")
    assert [s.seed for s in seen] == [0, 1]
    assert len(pool.arr_inputs) == 1  # a different seed alone does not create a new arrangement slot
    assert reserve.exclusions and all(a.key() in keys for keys in reserve.exclusions)


def test_geometry_dedup_still_refills_with_default_pairs_after_solver(ctx, monkeypatch):
    seen = trace_states(monkeypatch)
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    replacement = next(v for v in H.arrangement_neighbours(a, ctx) if v.key() != a.key())
    reserve = Reserve([replacement])
    pool = S.Pool(ctx, ProbeConfig(), PlacementOnly(), "llm", reserve=reserve)
    pool.add_arr(a, ctx.pairs0, (0,), "zs")
    actual = S.placement_hash
    first_hash = next(iter(pool.phs))
    count = 0

    def force_first_duplicate(pl):
        nonlocal count
        count += 1
        return first_hash if count == 1 else actual(pl)

    monkeypatch.setattr(S, "placement_hash", force_first_duplicate)
    changed = edits(ctx, "llm")
    pool.add_arr(a, changed, (0,), "llm")
    assert seen[1].pairs == changed  # candidate is solved before geometric deduplication
    assert seen[2].arr.key() == replacement.key() and seen[2].pairs == ctx.pairs0
    assert reserve.exclusions[0] == {a.key()}  # reserve still receives structural keys
    assert pool.n_refill_dup >= 1


def test_control_stream_and_beam_use_same_complete_input_rule(ctx, monkeypatch):
    a = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    changed = edits(ctx, "matched")
    pool = S.Pool(ctx, ProbeConfig(), PlacementOnly(), "control", reserve=Reserve())
    pool.add_arr(a, ctx.pairs0, (0,), "zs")
    stream = S.SlotStreams(ctx, ProbeConfig(), pool, changed)
    assert stream._pop([a]) is a
    seen = trace_states(monkeypatch)
    monkeypatch.setattr(H, "arrangement_neighbours", lambda *args: [a])
    pool.beam_eval(changed, n=1)
    assert seen and seen[0].pairs == changed
    assert stream._pop([a]) is None
