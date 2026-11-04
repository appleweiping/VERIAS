"""Close retained public contracts while preserving the frozen R2 paths."""
from collections import Counter
import copy

import pytest

from n2s.agent import intent_to_plan, score, validate_intent
from n2s.config import profile
from n2s.metrics import crossing_breakdown, readability
from n2s.netlist import parse_netlist
from n2s.pipeline import evaluate
from n2s.recognize import Structures
from n2s.schematic import Schematic, Wire


def crossing():
    drawing = Schematic(name="crossing")
    drawing.wires = [Wire(net="", pts=[(0, 50), (100, 50)]),
                     Wire(net="", pts=[(50, 0), (50, 100)])]
    return drawing


def test_readability_r3_exposes_existing_decomposition_and_r2_dict_is_exact(monkeypatch):
    monkeypatch.setenv("N2S_PROFILE", "r3")
    drawing = crossing()
    legacy = readability(drawing, cfg=profile("r2"))
    assert legacy == {"crossings": 1, "collinear_overlaps": 0, "bends": 0,
                      "oblique_segments": 0, "wirelength": 200.0,
                      "wirelength_per_dev": 200.0, "area_per_dev": 10000,
                      "aspect": 1.0, "symbol_overlaps": 0, "wire_through_symbol": 0,
                      "n_labels": 0, "n_dots": 0}
    detail = crossing_breakdown(drawing)
    assert detail == {"crossings_diffnet": 1, "crossings_same_net": 0,
                      "crossings_rail": 0, "netless_wires": 2}
    assert readability(drawing) == {**legacy, **detail}
    assert readability(drawing, cfg=profile("r3")) == {**legacy, **detail}


@pytest.mark.parametrize("config", ["r2", "r3"])
def test_pipeline_keeps_decomposition_on_r3_file_even_with_explicit_r2_config(config):
    drawing = crossing()
    drawing.meta["profile"] = "r3"
    source = parse_netlist("", "crossing", profile="r3")
    result = evaluate(source, drawing, via_drawio=False, cfg=profile(config))
    assert {key: result[key] for key in crossing_breakdown(drawing)} == crossing_breakdown(drawing)


def published(ev):
    if not ev.get("exact_strict"):
        return 1e9
    hard = ev["symbol_overlaps"] + ev["wire_through_symbol"] + ev["collinear_overlaps"] + ev["dangling_ends"]
    return (ev["crossings"] + 0.2 * ev["bends"] + 0.001 * ev["wirelength"]
            + 10 * (1 - ev["convention_score"]) + 5 * hard + 0.3 * ev["n_labels"]
            + 0.000002 * ev["area_per_dev"] * ev["n_dev"])


def metrics():
    return {"exact_strict": True, "symbol_overlaps": 1, "wire_through_symbol": 2,
            "collinear_overlaps": 3, "dangling_ends": 4, "crossings": 7,
            "bends": 11, "wirelength": 1234, "convention_score": 0.83,
            "n_labels": 5, "area_per_dev": 23456, "n_dev": 6}


def test_score_default_is_exact_and_exclusions_never_remove_hard_or_equivalence():
    values = metrics()
    original = copy.deepcopy(values)
    assert score(values) == score(values, exclude=()) == published(values)
    assert score(values) - score(values, exclude=("crossings",)) == 7
    soft = ("crossings", "bends", "wirelength", "convention_score", "n_labels", "area_per_dev")
    assert score(values, exclude=soft) == 5 * 10  # all hard defects remain
    assert score({**values, "exact_strict": False}, exclude=soft) == 1e9
    assert values == original


@pytest.mark.parametrize("excluded", ["exact_strict", "verified", "symbol_overlaps",
                                      "wire_through_symbol", "collinear_overlaps",
                                      "dangling_ends", "n_dev", "unknown"])
def test_score_rejects_nonsoft_exclusions(excluded):
    with pytest.raises(ValueError, match="only soft score terms"):
        score(metrics(), exclude=(excluded,))


def pair_source():
    return parse_netlist("\n".join(f"M{k} d{k} g{k} 0 0 nmos" for k in range(1, 7)),
                         "pairs", profile="r3")


def test_r3_adapter_reuses_one_partner_matching_and_records_the_actual_repair():
    source = pair_source()
    structures = Structures(version="r3", sym_pairs=[("M3", "M4"), ("M5", "M6")])
    original = copy.deepcopy(structures)
    intent = validate_intent({"symmetry_pairs": [["M1", "M2"], ["M1", "M3"]]}, source)
    plan, result, _ = intent_to_plan(intent, source, structures)
    assert result.sym_pairs == [("M1", "M2"), ("M3", "M4"), ("M5", "M6")]
    assert max(Counter(d for pair in result.sym_pairs for d in pair).values()) == 1
    assert any("device reused in pairs M1,M3" in note for note in plan["repairs"])
    assert structures == original


def test_explicit_r2_structure_adapter_retains_the_original_union_even_under_r3_env(monkeypatch):
    monkeypatch.setenv("N2S_PROFILE", "r3")
    source = pair_source()
    structures = Structures(version="r2", sym_pairs=[("M3", "M4"), ("M5", "M6")])
    intent = {"symmetry_pairs": [["M1", "M2"], ["M1", "M3"]]}
    plan, result, ports = intent_to_plan(intent, source, structures)
    assert result.sym_pairs == [("M1", "M2"), ("M1", "M3"), ("M5", "M6")]
    assert plan == {"rows": {}, "cols": {}, "relations": [], "label_nets": [],
                    "blocks": [], "block_order": []}
    assert ports == {}
