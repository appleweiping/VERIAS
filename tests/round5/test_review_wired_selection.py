"""Review representation preference is explicit; historical designer/j remain unchanged."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from probe.m3.designer_search import DesignerPool, review_fallback_penalty, selection_policy


FIXTURE = Path(__file__).parent / "fixtures/review_wired_metrics.json"


def candidates():
    fixture = json.loads(FIXTURE.read_text())
    return [NS(idx=row["idx"], m=deepcopy(row["metrics"]), dco={"DCO": row["DCO"]}) for row in fixture["candidates"]]


def pool(selection, values):
    result = DesignerPool.__new__(DesignerPool)
    result.selection, result.cands = selection, values
    result.dco = lambda c: c.dco
    return result


def test_actual_archived_inventory_vs_wired_preserves_cost_and_changes_only_explicit_selection():
    inventory, wired = candidates()
    assert inventory.m["Lw"] == 140 and inventory.dco["DCO"] == 148.0864
    assert wired.m["Lw"] == 0 and wired.dco["DCO"] == 178.4275
    old = pool("designer", [inventory, wired])
    assert old.key(inventory) == (0, 0, 0, 148.0864, 188.2484, 2)
    assert old.key(wired) == (0, 0, 0, 178.4275, 300.4864, 0)
    assert old.select_designer() is inventory
    new = pool("review_wired", [inventory, wired])
    assert new.key(wired) == (0, 0, 0, 0, 178.4275, 300.4864, 0)
    assert new.key(inventory) == (0, 0, 0, 1, 148.0864, 188.2484, 2)
    assert new.select_designer() is wired
    assert wired.dco["DCO"] > inventory.dco["DCO"]  # no fabricated numerical improvement
    legacy_j = pool("j", [inventory, wired])
    assert legacy_j.key(wired) == (0, 0, 0, 120, 300.4864, 0)
    assert legacy_j.select_designer() is wired


@pytest.mark.parametrize("defect", ["hard", "visual_severe", "verified"])
def test_existing_gate_and_defect_priorities_precede_representation(defect):
    inventory, wired = candidates()
    wired.m[defect] = False if defect == "verified" else 1
    assert pool("review_wired", [inventory, wired]).select_designer() is inventory
    if defect == "verified":
        assert pool("designer", []).key(wired) == (1, 0, 0, float("inf"), float("inf"), 0)
        assert pool("j", []).key(wired) == (1, 0, 0, float("inf"), float("inf"), 0)


@pytest.mark.parametrize("metrics,expected", [
    ({"fallback_kind": "wire_routing", "rung": 0}, 0),
    ({"fallback_kind": "wire_routing", "rung": 3}, 0),
    ({"fallback_kind": "wire_routing"}, 0),
    ({"rung": 2}, 0),
    ({"fallback_kind": "all_signal_labels", "rung": 4}, 1),
    ({"fallback_kind": "all_signal_and_rail_labels", "rung": 5}, 1),
    ({"rung": 4}, 1), ({"rung": 5}, 1), ({}, 1),
    ({"fallback_kind": "unknown", "rung": 0}, 1),
    ({"fallback_kind": "wire_routing", "rung": 4}, 1),
    ({"fallback_kind": "all_signal_labels", "rung": 0}, 1),
    ({"fallback_kind": "no_verified_rung", "rung": 0}, 1),
    ({"rung": 6}, 1), ({"rung": "0"}, 1), ({"rung": False}, 1),
])
def test_realization_provenance_is_conservative(metrics, expected):
    assert review_fallback_penalty(metrics) == expected


def test_missing_provenance_cannot_outrank_known_wired_via_a_cheaper_dco_and_ties_stay_stable():
    _, wired = candidates()
    unknown = NS(idx=1, m={"verified": True, "hard": 0, "S": 0}, dco={"DCO": 0})
    assert pool("review_wired", [unknown, wired]).select_designer() is wired
    duplicate = deepcopy(wired)
    duplicate.idx = 10
    assert pool("review_wired", [duplicate, wired]).select_designer() is wired


def test_compact_fixture_keeps_separate_raw_hashes_and_observed_two_seed_uniqueness():
    fixture = json.loads(FIXTURE.read_text())
    inventory, wired = fixture["candidates"]
    assert inventory["candidate_artifact_sha256"] == "98f9d035d6d2f69a5196de0fe494eb888f626bfee95d9153005c2a618606dfee"
    assert wired["candidate_artifact_sha256"] == "8a6db184259695cf25d95d90266239c5828fcbb00fc00d0f0e23ad3ecae196f0"
    seeds = fixture["run10_initial_two_candidates"]
    assert [row["idx"] for row in seeds] == [0, 1]
    assert all(row["device_count"] == 76 for row in seeds)
    assert len({row["sha256"] for row in seeds}) == len({row["device_geometry_sha256"] for row in seeds}) == 2
    assert seeds[0]["sha256"] != wired["candidate_artifact_sha256"]


def test_small_actual_search_library_defaults_and_optin_row_contract():
    from n2s.intent import rule_intent
    from probe.m3.config import ProbeConfig
    from probe.m3.designer_search import run_designer_method
    from probe.m3.testing import ctx_of
    from probe.m3.unique_search import UniqueBudget
    cfg = ProbeConfig(production=True, gate="verified", label_port="keep")
    ctx = ctx_of("fx_ota5", cfg)
    for selection in ("designer", "j", "review_wired"):
        row = run_designer_method(ctx, cfg, rule_intent(ctx), budget=UniqueBudget(target=1), selection=selection)
        assert row["verified"] and row["n_unique"] == 1
        if selection == "review_wired":
            assert row["selection_profile"] == "review_wired"
            assert row["selection_policy"] == selection_policy("review_wired")
            assert row["selected_fallback_penalty"] == 0
        else:
            assert not {"selection_profile", "selection_policy", "selected_fallback_penalty"} & row.keys()


def test_review_runner_default_is_explicit_and_forwards_the_profile(tmp_path, monkeypatch):
    from n2s.align_inputs import prepare_pair
    import probe.m3.designer_search as search
    from scripts.run_align_review import generate_pair
    source = tmp_path / "source"
    source.mkdir()
    (source / "fixture.sp").write_text(".subckt CELL vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.ends CELL\n")
    meta = prepare_pair(source, {"id": "fixture", "primary_netlist": "fixture.sp", "images": []},
                        tmp_path / "prepared", decision={"source_file": "fixture.sp", "top": "CELL",
                        "scope": "declared_dut", "official_match_status": "unreviewed", "official_match_notes": []})
    actual, seen = search.run_designer_method, []

    def recorded(*args, **kwargs):
        seen.append(kwargs["selection"])
        return actual(*args, **kwargs)

    monkeypatch.setattr(search, "run_designer_method", recorded)
    for selection in (None, "designer", "j"):
        extra = {} if selection is None else {"selection_profile": selection}
        result = generate_pair(meta, tmp_path / str(selection), target=1, max_seconds=30, **extra)
        expected = selection or "review_wired"
        assert result["generation"]["status"] == "passed", result
        assert seen[-1] == result["generation"]["selection_profile"] == expected
        assert result["generation"]["selection_policy"] == selection_policy(expected)
        assert result["generation"]["requested_budget"] == {"target": 1, "max_attempts": 256, "max_seconds": 30}
        assert result["generation"]["search_wall_seconds"] > 0
