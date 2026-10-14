"""I4 -- the fixed selection score's label term (agent.score, `0.3 * n_labels`) is not the quantity the paper reports
and has no reader-side justification.

* The penalty counts EVERY net-label symbol (n_labels), including single name tags that replace no wire, while the
  paper's reader-cost metric is L_w (symbols on nets drawn with >= 2 labels instead of a wire). On AG-test ANCHOR
  draws 1.16 single tags per circuit (Rules-BoN 0.08), all charged as if they were wire replacements.
* The exchange rate (one label symbol = 0.3 crossing) is a hard-coded literal: it cannot be swept, calibrated from
  reader data, or reported. The offline sweep in r3/I4/I4_analysis.py shows the ANCHOR-vs-Rules-BoN conclusion flips
  around 0.25 crossings per label symbol, so the constant is decisive and must be an explicit, calibrated parameter.

These tests assert the CORRECT behaviour and therefore fail on the current code.
"""
from __future__ import annotations

import inspect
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


sys.path.insert(0, str(_repo() / "src"))
from n2s.agent import score  # noqa: E402

BASE = dict(exact_strict=True, crossings=3, bends=20, wirelength=2000.0, convention_score=0.9, symbol_overlaps=0,
            wire_through_symbol=0, collinear_overlaps=0, dangling_ends=0, area_per_dev=20000.0, n_dev=10,
            n_labels=0, label_wire_syms=0, label_wire_nets=0)


def test_single_name_tags_are_not_charged_as_wire_replacing_labels():
    plain = dict(BASE)
    tagged = dict(BASE, n_labels=3)            # three nets named by one tag each; no wire replaced (L_w = 0)
    assert score(tagged) == pytest.approx(score(plain)), \
        "single name tags (L_w unchanged) change the selection score; the label term must charge L_w, not n_labels"


def test_wire_replacing_labels_are_charged():
    plain = dict(BASE)
    labelled = dict(BASE, n_labels=4, label_wire_syms=4, label_wire_nets=2)
    assert score(labelled) > score(plain)


def test_label_exchange_rate_is_an_explicit_calibratable_parameter():
    params = inspect.signature(score).parameters
    assert "label_weight" in params, "score() hard-codes 0.3 per label symbol; it must take the (calibrated) weight"
    lw = dict(BASE, crossings=2, n_labels=4, label_wire_syms=4, label_wire_nets=2)   # one crossing traded for 4 labels
    wired = dict(BASE, crossings=3)
    # with a reader cost of 0.5 crossing per label symbol the wired drawing must win; with 0.1 the labelled one
    assert score(wired, label_weight=0.5) < score(lw, label_weight=0.5)
    assert score(lw, label_weight=0.1) < score(wired, label_weight=0.1)
