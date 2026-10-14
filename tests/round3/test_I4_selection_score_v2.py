"""I4 (final design) -- selection-score contract after review: decision (a).

The published configuration (agent_labels, 0.3 x n_labels) stays FROZEN as the pre-registered result: the default
behaviour of n2s.agent.score must reproduce every stored selection score bit-for-bit. The label basis (n_labels | lw)
and the exchange rate are explicit, versioned parameters (configs/reader_cost.json) that are only used opt-in, for
sweeps, or by a new, separately reported method version after calibration.

Supersedes test_I4_selection_score.py::test_single_name_tags_are_not_charged_as_wire_replacing_labels, which required
the DEFAULT to stop charging single name tags (that would silently change 195/1080 AG-test candidate scores and the
published selection; see refine-logs/round3/I4_design.md, section 4.7). The other two tests of that file stay valid.

Status today: test_default_reproduces_published_scores passes (guard); the others fail (no parameters, no config).
"""
from __future__ import annotations

import inspect
import json
import os
import sys
from pathlib import Path

import pytest


def _repo():
    here = Path(__file__).resolve()
    for p in (here.parents[2], Path(os.environ.get("N2S_REPO", "/media/lenovo/data2/netlist2schematic/dev"))):
        if (p / "src" / "n2s").exists():
            return p
    raise RuntimeError("cannot locate the repository (set N2S_REPO)")


REPO = _repo()
sys.path.insert(0, str(REPO / "src"))
from n2s.agent import score  # noqa: E402

BASE = dict(exact_strict=True, crossings=3, bends=20, wirelength=2000.0, convention_score=0.9, symbol_overlaps=0,
            wire_through_symbol=0, collinear_overlaps=0, dangling_ends=0, area_per_dev=20000.0, n_dev=10,
            n_labels=0, label_wire_syms=0, label_wire_nets=0)
RESULTS = Path("/media/lenovo/data2/netlist2schematic/runs/A3_test/results.jsonl")


def test_default_reproduces_published_scores():
    """Guard: the default score() equals the stored sel_score of every exact AG-test row (all methods)."""
    if not RESULTS.exists():
        pytest.skip("saved runs only on the experiment server")
    n = 0
    for line in RESULTS.read_text().splitlines():
        r = json.loads(line)
        if r.get("error") or r.get("sel_score") is None:
            continue
        assert score(r) == pytest.approx(r["sel_score"], abs=1e-9), (r["id"], r["method"])
        n += 1
    assert n > 500


def test_lw_basis_is_opt_in_and_ignores_single_tags():
    params = inspect.signature(score).parameters
    assert "label_basis" in params and "label_weight" in params
    tagged = dict(BASE, n_labels=3)                       # three single name tags; no wire replaced (Lw = 0)
    assert score(tagged, label_basis="lw") == pytest.approx(score(BASE, label_basis="lw"))
    assert score(tagged) == pytest.approx(score(BASE) + 0.9)   # default = published n_labels basis, weight 0.3


def test_exchange_rate_comes_from_a_versioned_config_with_provenance():
    cfg = json.loads((REPO / "configs" / "reader_cost.json").read_text())
    pub = cfg["published"]
    assert pub["label_basis"] == "n_labels" and pub["label_weight"] == 0.3
    assert pub["provenance"] and pub.get("calibrated") is False
    assert cfg["default"] == "published", "the default must stay the frozen, published configuration"
