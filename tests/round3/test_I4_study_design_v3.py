"""I4 (final design, review B must-fix 1, 3, 4, 5) -- study-key contract additions to test_I4_study_design_v2.py.

  * LLM-label-effect strata use ONLY circuits whose selected ANCHOR drawing contains LLM label nets. On AG-test 57/90
    qualify; 22 more had LLM label proposals that the selection score rejected (unlabelled default selected) and 11 had
    none; 29 of those 33 drawings are identical to Rules-BoN and 4 differ by seed noise alone (r3/I4/I4_fin2_stats.out C).
  * a POSITIVE-CONTROL block (same item and renderer; the hard drawing, an ELK layout of the same circuit, has >= 3
    (target >= 5) more crossings on the answer path; circuits disjoint from the main block) and a pre-registered gate:
    no C1-vs-C1w / C1-vs-C3 / C1-vs-C2 inference unless the battery detects the positive control;
  * an ORTHOGONAL 2x2 calibration block (full version; MVP only if the drawing editor passes its gate): N1 drawn as
    labels/wire x N1's crossers wired/'bridged', built by editing ONE drawing so N1's wire geometry and label positions
    are unchanged. Router-based toggles do not hold the geometry fixed (r3/I4/I4_fin2_factorial*.out);
  * the exchange-rate method is pre-registered: Fieller CI, task-mix weights, and a fallback (published weight stays);
  * the MVP cannot claim equivalence: below the pre-registered N for TOST the decision is never 'equivalent';
  * timing starts at image onset AFTER the question is shown; 'can't tell' handling is pre-registered.
Key: human_study/comprehension_key.json. Fails today (no comprehension study exists).

RETIRED (tests/round3/ACCEPTANCE.md S9; ROUND3_DECISIONS.md U2): no human study, no study key. The assertions that carry
over to the VLM battery (positive control gate, small-n analysis never concludes equivalence, orthogonal edit cells with
fixed geometry) are re-written in tests/round3/test_EVALA_vlm_battery.py.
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


def _key():
    assert KEY.exists(), "no comprehension study key (scripts/make_comprehension_study.py) exists"
    return json.loads(KEY.read_text())


def test_llm_effect_items_come_only_from_circuits_with_llm_labels_in_the_selected_drawing():
    items = _key()["items"]
    eff = [it for it in items if it["block"] in ("main_test", "calibration_dev", "pipeline") and it["stratum"] == "toggled"]
    assert eff
    for it in eff:
        assert it["selected_llm_label_nets"], it["item_id"]
        if it["block"] in ("main_test", "calibration_dev"):
            assert {n.lower() for n in it["touches"]} <= {n.lower() for n in it["selected_llm_label_nets"]}
    nulls = [it for it in items if it["stratum"] == "null"]
    assert nulls and all(it["drawings_identical"] for it in nulls)


def test_positive_control_block_and_gate():
    k = _key()
    pc = [it for it in k["items"] if it["block"] == "positive_control"]
    assert len(pc) >= 8
    for it in pc:
        e, h = it["conditions"]["posctl_easy"], it["conditions"]["posctl_hard"]
        assert e["renderer"] == h["renderer"], "positive control must use the same symbols/renderer/scale"
        assert h["path"]["crossings"] - e["path"]["crossings"] >= 3
        assert it["circuit"] not in {x["circuit"] for x in k["items"] if x["block"] == "main_test"}
    gate = k["meta"]["gates"]["positive_control"]
    assert gate["direction"] == "hard slower or less accurate" and gate["alpha"] <= 0.05
    assert {"H1", "H2", "H4"} <= set(gate["required_before"])


def test_orthogonal_calibration_block():
    items = [it for it in _key()["items"] if it["block"] == "calibration_dev" and it["stratum"] == "factorial"]
    assert len(items) >= 16
    for it in items:
        c = it["conditions"]
        assert set(c) == {"WW", "WB", "LW", "LB"}             # (N1 form: Wire/Label) x (crossers: Wired/Bridged)
        assert len({v["placement_hash"] for v in c.values()}) == 1
        assert c["WW"]["n1_path_hash"] == c["WB"]["n1_path_hash"]       # N1's wire geometry unchanged
        assert c["LW"]["n1_label_hash"] == c["LB"]["n1_label_hash"]     # N1's label positions unchanged
        assert c["WW"]["path"]["crossings"] > c["WB"]["path"]["crossings"] == 0
        assert c["LW"]["path"]["label_hops"] >= 1 and c["WW"]["path"]["label_hops"] == 0
        assert c["WW"]["edited_from"] == c["WB"]["edited_from"] == c["LW"]["edited_from"] == c["LB"]["edited_from"]


def test_preregistered_exchange_rate_method_and_mvp_claims():
    m = _key()["meta"]
    cal = m["calibration"]
    assert cal["ratio_ci"] in ("fieller", "fieller+bootstrap")
    assert cal["fallback"] == "published weight stays; report beta_X and beta_hop with CIs only"
    assert abs(sum(cal["task_mix"].values()) - 1.0) < 1e-9 and set(cal["task_mix"]) <= {"trace_connection", "net_members"}
    assert m["timing"] == "question_first_then_image_onset"
    assert m["cant_tell"] in ("incorrect_and_censored", "separate_outcome")
    assert m["claims"]["equivalence_min_n"] >= 48


def test_small_n_analysis_never_concludes_equivalence(tmp_path):
    k = _key()
    rng = random.Random(1)
    resp = tmp_path / "responses"
    resp.mkdir()
    for p in range(8):
        ans = []
        for it in k["items"]:
            cond = rng.choice(sorted(it["conditions"]))
            ans.append({"item": it["item_id"], "condition": cond, "answer": it["answer"], "t_question_ms": 0,
                        "t_image_ms": 3000, "t_submit_ms": 3000 + rng.randint(4000, 9000), "confidence": 3,
                        "cant_tell": False})
        (resp / f"p{p}.json").write_text(json.dumps({"alias": f"p{p}", "experience_years": 3, "answers": ans}))
    out = subprocess.run([sys.executable, str(REPO / "scripts" / "analyze_comprehension_study.py"), "--key", str(KEY),
                          "--responses", str(resp)], capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr
    dec = [ln.lower() for ln in out.stdout.splitlines() if ln.lower().startswith("decision")]
    assert dec, "the analysis must print its pre-registered decision lines"
    assert not any("equivalent" in ln for ln in dec)
    assert "positive control" in out.stdout.lower()
