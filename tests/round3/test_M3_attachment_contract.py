"""Production satellite contract: original DEV input, real placement, and saved search audit."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path

import pytest

pytest.importorskip("ortools")

from probe.m3 import agent as AG
from probe.m3 import place as PL
from n2s.search import arrangement_context, run_arrangement
from probe.m3.unique_search import UniqueBudget
from scripts.run_align_deepseek import load_item

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).with_name("fixtures") / "dev_linear_side_plan.json"


@pytest.fixture(scope="module")
def linear():
    record = json.loads(FIXTURE.read_text(encoding="utf-8"))
    raw = record["plan"]
    assert hashlib.sha256(json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()).hexdigest() == \
        record["provenance"]["plan_sha256"]
    item = load_item(ROOT / "data/raw/align_examples/linear_equalizer.sp")
    return item, arrangement_context(item), raw


def test_original_dev_bottom_attachment_preserves_three_arrangements(linear):
    _, ctx, raw = linear
    before = deepcopy(raw)
    sp = AG.validate_plan(raw, ctx)
    assert raw == before  # original model response is immutable evidence
    assert sp.status == "ok"
    assert sp.repairs["attach_rejected"] == sp.repairs["side_invalid"] == 1
    assert sp.repairs["attachment_precedence"] == 0
    assert len({a.key() for a in sp.arrangements}) == 3
    assert all(not a.satellites for a in sp.arrangements)
    assert sp.arrangements[0].bottom == (1,)
    assert sp.arrangements[1].order == (1, 0)
    assert sp.arrangements[2].top == (1,)
    audit = sp.repairs["attachment_audit"][1]
    assert (audit["requested_side"], audit["status"], audit["reason"]) == ("bottom", "rejected", "unknown_side")
    assert audit["effective_side"] is None and audit["effective_attach_to"] is None
    assert [a["effective_location"] for a in audit["arrangements"]] == ["bottom", "main", "top"]
    assert all(a["precedence"] == "arrangement_fields_after_rejected_attachment" for a in audit["arrangements"])


@pytest.mark.parametrize("side,expected", [("left", "L"), ("L", "L"), ("right", "R"), ("R", "R")])
def test_legal_sides_reach_actual_leaf_precedence_and_placement(linear, side, expected):
    _, ctx, original = linear
    raw = deepcopy(original)
    raw["blocks"][1]["side"] = side
    sp = AG.validate_plan(raw, ctx)
    a = sp.arrangements[0]
    assert a.satellites == ((1, 0, expected),)
    assert not a.top and not a.bottom and a.order == (0,)
    assert sp.repairs["attach_rejected"] == sp.repairs["side_invalid"] == 0
    assert sp.repairs["attachment_precedence"] == 3
    audit = sp.repairs["attachment_audit"][1]
    assert audit["requested_side"] == side and audit["effective_side"] == expected
    assert [v["overridden_fields"] for v in audit["arrangements"]] == [["bottom"], ["order"], ["top"]]
    spec = PL.block_leaf_specs(ctx, a, ctx.pairs0, 0, ctx.cfg)[0]
    sd = tuple(sorted(ctx.h.devices_of(a.partition[1]), key=ctx.rank.get))
    hd = tuple(sorted(ctx.h.devices_of(a.partition[0]), key=ctx.rank.get))
    assert spec.prec == (((sd, hd) if expected == "L" else (hd, sd)),)
    state = PL.make_state(ctx, a, ctx.pairs0, 0, ctx.cache, ctx.cfg)
    pl, _, _ = PL.compose(ctx, state, ctx.cfg.align_rows)
    sx, hx = [pl.col[d] for d in sd], [pl.col[d] for d in hd]
    assert max(sx) < min(hx) if expected == "L" else min(sx) > max(hx)
    # Local side flips with the host, exactly as stated in the prompt/audit.
    raw["primary"]["mirror"] = ["B1"]
    flipped = AG.validate_plan(raw, ctx)
    note = flipped.repairs["attachment_audit"][1]["arrangements"][0]
    assert note["host_mirrored"] is True
    assert note["side_after_host_mirror"] == ("R" if expected == "L" else "L")
    pl2, _, _ = PL.compose(ctx, replace(state, arr=flipped.arrangements[0]), ctx.cfg.align_rows)
    sx2, hx2 = [pl2.col[d] for d in sd], [pl2.col[d] for d in hd]
    assert min(sx2) > max(hx2) if expected == "L" else max(sx2) < min(hx2)


@pytest.mark.parametrize("side", [None, "top", "bottom", "leftover", "up", 4])
def test_unknown_side_never_defaults_to_right(linear, side):
    _, ctx, original = linear
    raw = deepcopy(original)
    raw["blocks"][1]["side"] = side
    sp = AG.validate_plan(raw, ctx)
    assert sp.repairs["attach_rejected"] == sp.repairs["side_invalid"] == 1
    assert sp.repairs["attachment_audit"][1]["requested_side"] == side
    assert len({a.key() for a in sp.arrangements}) == 3
    assert all(not a.satellites for a in sp.arrangements)


def test_invalid_target_keeps_accurate_reason_and_band(linear):
    _, ctx, original = linear
    raw = deepcopy(original)
    raw["blocks"][1].update(attach_to="missing", side="left")
    sp = AG.validate_plan(raw, ctx)
    assert sp.repairs["attach_rejected"] == 1 and sp.repairs["side_invalid"] == 0
    audit = sp.repairs["attachment_audit"][1]
    assert audit["reason"] == "unknown_target" and audit["requested_attach_to"] == "missing"
    assert sp.arrangements[0].bottom == (1,)


def test_production_prompt_contract_and_historical_oracle(linear):
    _, ctx, raw = linear
    text = AG.render_plan_v3(ctx)[1]["content"]
    assert "left|right|L|R or null" in text
    assert "never side=top/bottom" in text and "not absolute page-left/right" in text
    assert "attachments take precedence" in text
    # Historical nonproduction context remains reproducible, including its old
    # coercion behavior. It is not the supported R3 production contract.
    from types import SimpleNamespace
    old = SimpleNamespace(**vars(ctx))
    old.cfg = replace(ctx.cfg, production=False)
    oldtext = AG.render_plan_v3(old)[1]["content"]
    assert oldtext.endswith(AG.SCHEMA) and AG.INSTRUCTION in oldtext
    legacy = AG.validate_plan(raw, old)
    assert all(a.satellites == ((1, 0, "R"),) for a in legacy.arrangements)
    assert "attachment_audit" not in legacy.repairs
    del old.cfg  # lightweight validator-only contexts historically need no cfg
    assert AG.validate_plan(raw, old).arrangements == legacy.arrangements


def test_real_search_row_preserves_raw_and_serializes_attachment_audit(linear, tmp_path):
    item, ctx, raw = linear
    before = deepcopy(raw)
    stem = tmp_path / "linear"
    # One actual routed candidate is sufficient for the serialization contract;
    # the separate tests above execute both left/right model leaf constraints.
    row = run_arrangement(item, method="anchor_v3", context=ctx,
                          plan_record={"plan": raw}, artifact_stem=stem,
                          unique_budget=UniqueBudget(target=1, max_attempts=1, max_seconds=120, proxy_candidates=0))
    decoded = json.loads(json.dumps(row))
    stem.with_suffix(".row.json").write_text(json.dumps(decoded, indent=2) + "\n", encoding="utf-8")
    assert raw == before
    assert decoded["validation_repairs"]["attachment_audit"][1]["reason"] == "unknown_side"
    assert decoded["validation_repairs"]["side_invalid"] == 1
    proposals = decoded["planning_audit"]["validated_proposals"]
    assert len(proposals) == 3 and all(not a["satellites"] for a in proposals)
    assert proposals[0]["bottom"] == [1] and proposals[1]["order"] == [1, 0] and proposals[2]["top"] == [1]
    assert stem.with_suffix(".drawio").is_file() and stem.with_suffix(".candidates.json").is_file()
    assert decoded["n_routed_requests"] == 1
