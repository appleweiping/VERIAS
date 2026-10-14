"""I4 (final design) -- contract of the comprehension study instrument after review (must-fix 1, 3, 5, 7).

Supersedes two assertions of test_I4_human_study_instrument.py:
  * test_study_contains_comprehension_tasks_with_ground_truth required all five task types; the MVP study uses the
    netlist-computed connectivity tasks (trace_connection, net_members) as primary outcomes, signal_path /
    identify_diff_pair only where the answer is stable or annotated, and drops locate_error;
  * test_study_items_pair_conditions_that_isolate_the_label_decision paired ANCHOR with Rules-BoN; that contrast also
    changes placement and seeds. Primary items pair ANCHOR (agent_labels) with the same-placement toggle
    (agent_labels_wired); Rules-BoN is a separate, secondary whole-pipeline block.
test_analysis_reports_accuracy_and_response_time of the old file stays valid.

Key file: human_study/comprehension_key.json  = {"meta": {...}, "items": [ {...}, ... ]}
Fails today (no comprehension study exists).

RETIRED (tests/round3/ACCEPTANCE.md S9; ROUND3_DECISIONS.md U2): no human study, no study key. The assertions that carry
over to the VLM battery (netlist/annotation ground truth, connectivity as the primary tasks, same-placement label toggle
pairs) are re-written in tests/round3/test_EVALA_vlm_battery.py.
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skip(reason="retired: ROUND3_DECISIONS U2")


def _repo():
    here = Path(__file__).resolve()
    for p in (here.parents[2], Path(os.environ.get("N2S_REPO", "/media/lenovo/data2/netlist2schematic/dev"))):
        if (p / "src" / "n2s").exists():
            return p
    raise RuntimeError("cannot locate the repository (set N2S_REPO)")


REPO = _repo()
KEY = REPO / "human_study" / "comprehension_key.json"
PRIMARY = {"trace_connection", "net_members"}


def _key():
    assert KEY.exists(), "no comprehension study key (scripts/make_comprehension_study.py) exists"
    return json.loads(KEY.read_text())


def test_primary_items_pair_same_placement_label_toggle():
    items = [it for it in _key()["items"] if it["block"] in ("main_test", "calibration_dev") and it["stratum"] == "toggled"]
    assert items
    for it in items:
        c = it["conditions"]
        assert {"agent_labels", "agent_labels_wired"} <= set(c)
        assert c["agent_labels"]["placement_hash"] == c["agent_labels_wired"]["placement_hash"]
        # the answer path traverses a net drawn as labels in C1 and as a wire in C1w
        assert any(c["agent_labels"]["style"][n] == "label" and c["agent_labels_wired"]["style"][n] == "wire"
                   for n in it["touches"])


def test_tasks_have_ground_truth_from_netlist_or_annotation_and_primary_tasks_are_connectivity():
    items = _key()["items"]
    assert PRIMARY <= {it["task"] for it in items}
    for it in items:
        assert "answer" in it and it["answer_source"] in ("netlist", "annotation")
        if it["task"] in PRIMARY:
            assert it["answer_source"] == "netlist"


def test_blocks_strata_and_controls():
    k = _key()
    items = k["items"]
    blocks = {it["block"] for it in items}
    assert {"main_test", "calibration_dev"} <= blocks, "w* must be fitted on a separate dev-circuit block"
    assert {"toggled", "null", "known_answer"} <= {it["stratum"] for it in items}
    dev = {it["circuit"] for it in items if it["block"] == "calibration_dev"}
    test = {it["circuit"] for it in items if it["block"] == "main_test"}
    assert not dev & test
    assert k["meta"].get("preregistration"), "the key must reference the frozen pre-registration (OSF id + hash)"
    assert k["meta"].get("renderer_freeze"), "stimuli must record the frozen renderer commit/style"


def test_analysis_reports_joint_outcome_and_an_inconclusive_branch(tmp_path):
    k = _key()
    rng = random.Random(0)
    resp = tmp_path / "responses"
    resp.mkdir()
    for p in range(6):
        ans = []
        for it in k["items"]:
            cond = rng.choice(sorted(it["conditions"]))
            ans.append({"item": it["item_id"], "condition": cond, "answer": it["answer"], "rt_ms": rng.randint(4000, 60000),
                        "confidence": 3, "cant_tell": False})
        (resp / f"p{p}.json").write_text(json.dumps({"alias": f"p{p}", "experience_years": 3, "answers": ans}))
    out = subprocess.run([sys.executable, str(REPO / "scripts" / "analyze_comprehension_study.py"), "--key", str(KEY),
                          "--responses", str(resp)], capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr
    t = out.stdout.lower()
    for word in ("accuracy", "log rt", "time-to-correct", "inconclusive"):
        assert word in t, word
