"""Actual routing/fallback diagnostics and output-policy unique accounting."""
from collections import Counter
from dataclasses import replace
from types import SimpleNamespace as NS

import pytest

from n2s.drawio import read_drawio, to_drawio
from probe.m3 import drawing as DR, hierarchy as H, place as PL, search as S
from probe.m3 import unique_search as U
from probe.m3.config import ProbeConfig
from probe.m3.testing import ctx_of


@pytest.fixture(scope="module")
def prepared():
    cfg = ProbeConfig(production=True, gate="verified", label_port="keep")
    ctx = ctx_of("fx_ota5", cfg)
    state = PL.make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, 0, ctx.cache, cfg)
    placement, _, _ = PL.placement(ctx, state, cfg)
    return ctx, cfg, state, placement


def forced_gate(monkeypatch, reject_count):
    actual_verify = DR.verify
    calls = []

    def verify(ctx, sch, mode):
        # Every rung still realizes, serializes, extracts and actually verifies.
        verified, text = actual_verify(ctx, sch, mode)
        if len(calls) < reject_count:
            sch.meta["production_verdict"] = dict(sch.meta.get("production_verdict", {}), verified=False,
                issue_details=[{"code": "ForcedLadderRejection", "severity": "error", "ref": "M1.d",
                                "cell": "dev_M1", "detail": "test gate rejected this actual realization"}])
            verified = False
        calls.append((sch, text, verified))
        return verified, text

    monkeypatch.setattr(DR, "verify", verify)
    return calls


@pytest.mark.parametrize("production", [False, True])
def test_diagnostics_leave_verified_bytes_and_metrics_unchanged(prepared, monkeypatch, production):
    ctx, cfg, _, placement = prepared
    if not production:
        monkeypatch.setenv("N2S_PROFILE", "r2")
        cfg = replace(cfg, production=False, gate="strict")
    calls = forced_gate(monkeypatch, 0)
    sch, rung, ok, text = DR.draw(ctx, placement, (), cfg)
    assert ok and rung == 0 and len(calls) == 1
    assert text == calls[0][1] == to_drawio(sch)
    assert sch.meta["fallback_kind"] == "wire_routing"
    assert sch.meta["selected_realization_attempt"] == 0
    attempt, = sch.meta["realization_attempts"]
    assert attempt["pitch"] == [160, 140] and not attempt["rail_labels"]
    assert attempt["verified"] and attempt["rejection_issues"] == []
    assert attempt["route_failed_nets"] == sch.meta["route_failed_nets"]
    metrics = DR.measure(ctx, sch, text, ok, rung, (), cfg)
    for key in DR.PROVENANCE_FIELDS:
        sch.meta.pop(key, None)
    plain = DR.measure(ctx, sch, text, ok, rung, (), cfg)
    for key in ("X", "Lw", "J", "Jp", "K", "S", "B", "WL", "area", "verified", "rung", "draw_hash"):
        assert metrics[key] == plain[key]
    assert to_drawio(sch) == text


@pytest.mark.parametrize("rejections,expected_kind", [(4, "all_signal_labels"), (5, "all_signal_and_rail_labels")])
def test_real_label_fallback_records_requested_vs_actual_and_search_rows(prepared, monkeypatch, rejections, expected_kind):
    ctx, cfg, state, _ = prepared
    calls = forced_gate(monkeypatch, rejections)
    pool = S.Pool(ctx, cfg, S.Evaluator(), "provenance")
    candidate = pool.evaluate(state, (), "forced_ladder", "arr")
    metrics, sch = candidate.m, candidate.ev.sch
    assert metrics["verified"] and metrics["rung"] == rejections
    assert metrics["requested_label_nets"] == []
    with ctx.rails_ctx():
        from n2s.netlist import is_ground, is_supply
        expected_policy = sorted(n for n in ctx.c.nets() if not (is_ground(n) or is_supply(n)))
    assert metrics["realization_label_nets"] == expected_policy
    assert metrics["fallback_kind"] == expected_kind
    assert metrics["selected_realization_attempt"] == rejections
    attempts = metrics["realization_attempts"]
    assert len(attempts) == len(calls) == rejections + 1
    assert [a["rung"] for a in attempts] == list(range(rejections + 1))
    assert [a["verified"] for a in attempts] == [False] * rejections + [True]
    assert all(a["rejection_issues"][0]["code"] == "ForcedLadderRejection" for a in attempts[:-1])
    assert attempts[0]["rejection_issues"][0]["ref"] == "M1.d"
    assert attempts[-1]["rail_labels"] == (rejections == 5)
    actual = Counter(i.label.strip() for i in read_drawio(candidate.ev.text).insts.values() if i.role == "netlabel")
    assert actual and metrics["readback_emitted_label_counts"] == dict(actual)
    assert metrics["label_nets"] == []  # legacy metrics and row labels retain the request
    brief = S._brief(ctx, candidate, sch, {}, False)
    row = S._row(ctx, cfg, pool, candidate, sch, "test", None, "test", {}, False, True)
    for output in (brief, row):
        assert output["labels"] == []
        for key in DR.PROVENANCE_FIELDS:
            assert output[key] == metrics[key]
    assert to_drawio(sch) == candidate.ev.text


@pytest.mark.parametrize("rung0", [False, True])
def test_all_rejected_returns_original_normal_rung_without_fake_sentinel_attempt(prepared, monkeypatch, rung0):
    ctx, cfg, _, placement = prepared
    cfg = replace(cfg, rung0=rung0)
    calls = forced_gate(monkeypatch, 99)
    sch, rung, ok, text = DR.draw(ctx, placement, (), cfg)
    selected, count = (0, 1) if rung0 else (3, 6)
    assert not ok and rung == (0 if rung0 else 6)
    assert len(calls) == len(sch.meta["realization_attempts"]) == count
    assert sch is calls[selected][0] and text == calls[selected][1]
    assert sch.meta["selected_realization_attempt"] == selected
    assert sch.meta["fallback_kind"] == "no_verified_rung"
    assert sch.meta["realization_label_nets"] == []
    assert all(not a["verified"] and a["rung"] < 6 for a in sch.meta["realization_attempts"])
    assert to_drawio(sch) == text


def test_actual_label_rollback_is_not_an_effective_policy_or_emitted_label(prepared, monkeypatch):
    import n2s.realize as RZ
    ctx, cfg, _, placement = prepared
    actual_place_label = RZ._place_label
    monkeypatch.setattr(RZ, "_place_label", lambda sch, terminal, net, *a, **kw:
                        None if net == "tail" else actual_place_label(sch, terminal, net, *a, **kw))
    sch, rung, ok, text = DR.draw(ctx, placement, {"tail"}, cfg)
    assert ok and rung == 0
    metrics = DR.measure(ctx, sch, text, ok, rung, {"tail"}, cfg)
    assert metrics["requested_label_nets"] == metrics["label_nets"] == ["tail"]
    assert metrics["label_rollbacks"] == ["tail"]
    assert metrics["realization_label_nets"] == []
    assert "tail" not in metrics["readback_emitted_label_counts"]
    attempt, = metrics["realization_attempts"]
    assert attempt["attempt_label_nets"] == ["tail"] and attempt["realization_label_nets"] == []


def test_singleton_names_are_separate_from_label_policy_and_counted_from_text():
    from n2s.config import profile
    from n2s.netlist import parse_top
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    circuit = parse_top(".subckt DUT a y vdd vss\nMN y a vss vss nch w=1u l=1u\n"
                        "MP y a vdd vdd pch w=1u l=1u\nMX y a solo vss nch w=1u l=1u\n.ends DUT\n",
                        "singleton", top="DUT", profile="r3", title=False)
    cfg = profile("r3").replace(containers="off", bulk_rule="bulk4")
    structures = recognize(circuit, cfg=cfg)
    placement = place(circuit, structures, cfg=cfg, seed=0, time_limit=0.3)
    sch = realize(circuit, placement, structures, cfg=cfg)
    metrics = DR.measure(NS(c=circuit), sch, to_drawio(sch), True, 0, ())
    assert metrics["label_nets"] == [] and metrics["singleton_named_nets"] == ["solo"]
    assert metrics["readback_emitted_label_counts"] == {"solo": 1}


def unique_pool(monkeypatch):
    monkeypatch.setattr(U.H, "ReserveStream", lambda ctx: None)
    monkeypatch.setattr(U, "placement", lambda ctx, state, cfg: ("same_placement", {}, {}))
    monkeypatch.setattr(U, "placement_hash", lambda placement: placement)

    def evaluate(ctx, state, labels, cfg):
        return NS(ph="same_placement", labels=frozenset(labels),
                  m={"draw_hash": state.drawing, "verified": True, "J": 0,
                     "label_rollbacks": ["rolled_back"], "realization_label_nets": state.policy})

    pairs = NS(edits=(), hard_hash=lambda: "hard", soft_hash=lambda: "soft")
    factory = lambda policy, drawing: NS(pairs=pairs, seed=0, arr=None, leaves={}, policy=policy, drawing=drawing)
    return U.UniquePool(NS(), NS(), evaluate, "test", U.UniqueBudget(target=4, max_attempts=8)), factory


def test_unique_pool_uses_observed_policy_without_predicting_fallback_from_new_request(monkeypatch):
    pool, state = unique_pool(monkeypatch)
    first = pool.propose(lambda: state(["all_signals"], "A"), "first", labels=())
    assert first is not None
    # Its request happens to equal the prior output policy, but its actual output
    # differs: it must reach the evaluator instead of being predicted duplicate.
    second = pool.propose(lambda: state(["different_policy"], "B"), "second", labels={"all_signals"})
    assert second is not None
    assert pool.attempts[0]["effective_labels"] == ["all_signals"]
    assert pool.attempts[0]["requested_effective_labels"] == []
    assert pool.attempts[1]["requested_effective_labels"] == ["all_signals"]
    assert pool.attempts[1]["effective_labels"] == ["different_policy"]
    assert pool.actual_keys == {("same_placement", frozenset({"all_signals"})),
                                ("same_placement", frozenset({"different_policy"}))}
    assert pool.n_eval == pool.n_routed_requests == 2


def test_unique_pool_same_fallback_policy_cannot_buy_more_candidates(monkeypatch):
    pool, state = unique_pool(monkeypatch)
    assert pool.propose(lambda: state(["fallback"], "A"), "first", labels=()) is not None
    assert pool.propose(lambda: state(["fallback"], "B"), "second", labels={"different_request"}) is None
    assert pool.attempts[-1]["status"] == "duplicate_routed_output"
    assert pool.attempts[-1]["effective_labels"] == ["fallback"]
    assert pool.attempts[-1]["requested_effective_labels"] == ["different_request"]
    assert pool.n_eval == 1 and pool.n_routed_requests == 2
