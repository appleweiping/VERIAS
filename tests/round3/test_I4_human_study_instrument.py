"""I4 -- the prepared human study cannot answer "are label-heavy drawings easier to understand?".

human_study/study.html (built by scripts/make_human_study.py) only asks raters which of two drawings they would rather
use (A / B / about the same). There is no task with a right answer (identify the differential pair, trace a feedback
loop, follow a signal path, locate a wiring error), so neither accuracy nor time-to-answer can be measured; the page
does log per-pair milliseconds, but scripts/analyze_human_study.py discards them and reports only win/tie/loss,
Krippendorff's alpha and judge kappa. Nothing has been collected yet (no human_study/responses/).

These tests assert the CORRECT behaviour and therefore fail on the current code / instrument.

RETIRED (tests/round3/ACCEPTANCE.md S8/S9; ROUND3_DECISIONS.md U2): the human comprehension study is not run, so the
human-study instrument is not built. The assertions that carry over to the VLM task battery (task ground truth from the
netlist or annotation, accuracy per condition) live in tests/round3/test_EVALA_vlm_battery.py.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skip(reason="retired: ROUND3_DECISIONS U2")

TASKS = {"trace_connection", "identify_diff_pair", "trace_feedback", "signal_path", "locate_error"}


def _repo():
    here = Path(__file__).resolve()
    for p in (here.parents[2], Path(os.environ.get("N2S_REPO", "/media/lenovo/data2/netlist2schematic/dev"))):
        if (p / "src" / "n2s").exists():
            return p
    raise RuntimeError("cannot locate the repository (set N2S_REPO)")


REPO = _repo()


def _study_key():
    for p in (REPO / "human_study" / "study_key.json",
              Path("/media/lenovo/data2/netlist2schematic/runs/human_study_v2/study_key.json")):
        if p.exists():
            return json.loads(p.read_text())
    pytest.skip("no study_key.json available on this host")


def test_study_contains_comprehension_tasks_with_ground_truth():
    key = _study_key()
    tasks = [v for v in key.values() if isinstance(v, dict) and v.get("task") and "answer" in v]
    assert tasks, (f"all {len(key)} study items are pairwise preferences (fields {sorted(next(iter(key.values())))}); "
                   "none has a task with a ground-truth answer")
    assert TASKS <= {v["task"] for v in tasks}


def test_study_items_pair_conditions_that_isolate_the_label_decision():
    """Each comprehension item must exist in the label-heavy (ANCHOR) and the same-engine unlabeled (Rules-BoN)
    condition, so that a time/accuracy difference can be attributed to the labels."""
    key = _study_key()
    conds = {}
    for v in key.values():
        if isinstance(v, dict) and v.get("task"):
            conds.setdefault((v["circuit"], v["task"]), set()).add(v.get("condition"))
    assert conds and all({"agent_labels", "rules_bon"} <= s for s in conds.values())


def test_analysis_reports_accuracy_and_response_time(tmp_path):
    key = {"p1": {"circuit": "c1", "x": "ours", "y": "rules_bon", "n_dev": 12, "set": "ag_test"},
           "p2": {"circuit": "c2", "x": "ours", "y": "rules_bon", "n_dev": 20, "set": "ag_test"}}
    (tmp_path / "key.json").write_text(json.dumps(key))
    resp = tmp_path / "responses"
    resp.mkdir()
    for alias, ms in (("r1", (4000, 30000)), ("r2", (5000, 42000))):
        ans = [{"pair": "p1", "shown_left": "x", "choice": "A", "preferred": "x", "ms": ms[0], "note": ""},
               {"pair": "p2", "shown_left": "y", "choice": "B", "preferred": "x", "ms": ms[1], "note": ""}]
        (resp / f"study_{alias}.json").write_text(json.dumps({"alias": alias, "experience": "3-10 yrs", "answers": ans}))
    out = subprocess.run([sys.executable, str(REPO / "scripts" / "analyze_human_study.py"), "--key", str(tmp_path / "key.json"),
                          "--responses", str(resp)], capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    text = out.stdout.lower()
    assert "time" in text, "response times are recorded per item but never analysed"
    assert "accuracy" in text, "no accuracy is (or can be) reported: the study has no items with a correct answer"
