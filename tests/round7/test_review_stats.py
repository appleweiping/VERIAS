"""The statistics of scripts/r7/analyze_review.py (review r7-llm): exact sign and Wilcoxon p beside the bootstrap CI,
and the significance rule (at least 6 differing pairs and Wilcoxon p < 0.05, whatever the CI); the id distance of a
query and its exemplar (sibling ids). No data, no model."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load():
    spec = importlib.util.spec_from_file_location("r7_analyze_review", ROOT / "scripts/r7/analyze_review.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_tied_pairs_do_not_make_a_bootstrap_ci_significant():
    an = _load()
    s = an.stats([0.01, 0.02, 0.01, 0.015, 0.005] + [0.0] * 25)          # R3's pilot at w = 4: 5 W / 25 T / 0 L
    assert (s["w"], s["t"], s["l"]) == (5, 25, 0) and s["ci"][0] > 0
    assert s["sign_p"] == pytest.approx(0.0625) and s["wilcoxon_p"] == pytest.approx(0.0625)
    assert s["significant"] is False
    big = an.stats([0.01 * (i + 1) for i in range(8)] + [0.0] * 10)
    assert big["significant"] is True and big["sign_p"] < 0.01
    assert an.stats([])["n"] == 0 and an.paired([1.0, None], [2.0, 3.0])["n"] == 1


def test_id_distance_and_its_bins():
    an = _load()
    assert an.id_distance("ar-2010", "ar-2009") == 1 and an.id_distance("ag-1546", "ag-1547") == 1
    assert an.id_distance("ag-10", "ar-10") == float("inf") and an.id_distance("lt_RC_x", "ag-1") == float("inf")
    assert [an._bin(x) for x in (0, 5, 6, 100, 101, float("inf"))] == \
        ["<=5", "<=5", "6-100", "6-100", ">100 or cross-source", ">100 or cross-source"]
