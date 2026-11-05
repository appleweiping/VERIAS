"""Real mirror rejection on a committed small fixture; no archive or routing."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.intent import rule_intent
from n2s.pipeline import evaluate
from n2s.search import arrangement_context
from probe.m3 import designer_search, drawing
from probe.m3.search import Evaluator
from probe.m3.unique_search import UniqueBudget
from scripts.run_align_deepseek import load_item


FIXTURES = Path(__file__).resolve().parents[1] / "round3" / "fixtures" / "readability"


@pytest.mark.parametrize("failure", ["visibility", "electrical"])
def test_real_reflection_rejection_keeps_raw_view_and_scoring_frame(failure, tmp_path):
    context = arrangement_context(load_item(FIXTURES / "linear_equalizer.sp"))
    config = replace(context.cfg, body_final=False)
    execution = profile("r3")
    schematic = read_drawio((FIXTURES / "linear_equalizer_mirrored.drawio").read_text())
    if failure == "visibility":
        # The original left-facing caption clears its source lead. Its real
        # reflection keeps these offsets and introduces a G5 wire collision.
        schematic.insts["dev_MN9"].attrs.update(n2s_label_dx="-4", n2s_label_dy="12")
    else:
        # Remove an actual connection, not a verification result or a flag.
        assert schematic.wires[0].pts
        del schematic.wires[0]

    raw_text = to_drawio(schematic, cfg=execution)
    input_path = tmp_path / f"{failure}.drawio"
    input_path.write_text(raw_text)
    schematic = read_drawio(input_path.read_text(), schematic.name)
    before = evaluate(context.c, schematic, via_drawio=False, cfg=execution)
    centers = drawing.centres(schematic)
    ordered = sorted(centers, key=lambda name: centers[name][0])
    direction = SimpleNamespace(seeds=[ordered[-1]], sinks=[ordered[0]])
    pool = designer_search.DesignerPool(
        context, config, Evaluator(), "real-rejection-fixture", UniqueBudget(target=1),
        rule_intent(context), direction, direction_frame="resolved_actual",
        execution_config=execution,
    )
    pool.conventions = "r4"
    pool.selection = "review_wired"
    metrics = drawing.measure(context, schematic, raw_text, before["verified"], 0, [], config)
    evaluation = SimpleNamespace(sch=schematic, text=raw_text, m=metrics)
    candidate = SimpleNamespace(
        idx=0, source="committed_saved_fixture_mutation", stage="arr", parent=None,
        labels=frozenset(), m=metrics, ev=evaluation,
    )
    pool.cands = [candidate]
    original_evaluation = deepcopy(evaluation)
    original_source = context.c.to_spice()

    # No substitute mirror/normalizer or injected pass/fail result is used.
    assert designer_search.normalize is drawing.normalize
    view = pool.accepted_view(candidate)
    decision = view.decision
    expected_reason = ("visibility_regression" if failure == "visibility"
                       else "electrical_verification_failed")
    assert view.error is None and decision["requested"]
    assert not decision["applied"] and not decision["mirrored"] and not decision["norm_ok"]
    assert decision["reason"] == expected_reason
    if failure == "visibility":
        assert before["verified"] and before["visual_severe"] == 0
        assert decision["electrical_verified"] and view.metrics["verified"]
        assert decision["before"]["visual_severe"] == 0
        assert decision["after"]["visual_severe"] == 1
        assert any(
            item["cell"] == "dev_MN9" and "G5: collides with wire" in item["added_reasons"]
            for item in decision["regressions"]
        )
    else:
        assert not before["verified"] and not decision["electrical_verified"]
        assert not view.metrics["verified"]

    assert view.text == raw_text
    assert view.sha256 == view.raw_sha256 == sha256(raw_text.encode()).hexdigest()
    assert decision["before_sha256"] == view.raw_sha256
    assert drawing.centres(view.sch) == centers
    assert evaluation.sch == original_evaluation.sch
    assert evaluation.text == original_evaluation.text and evaluation.m == original_evaluation.m
    assert context.c.to_spice() == original_source
    assert pool.dco(candidate) == pool.cost_actual(view.sch, view.layout, view.metrics, candidate.source)
    assert pool.key(candidate)[0] == (0 if failure == "visibility" else 1)
    assert pool.accepted_view(candidate) is view
    assert pool.direction_stats["resolved"] == pool.direction_stats["rejected"] == 1
