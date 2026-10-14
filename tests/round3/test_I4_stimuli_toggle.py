"""I4 (final design) -- the same-placement label toggle (C1 vs C1w), review must-fix 1.

The label decision changes the PLACEMENT as well as the drawing: place.py:place passes the label nets to island_split
(L454-455), which uses them as cut sets (L428). C1 (ANCHOR) vs C2 (Rules-BoN) therefore confounds 'labels vs wires' with
a different placement and different seeds. The primary contrast is C1 vs C1w: ANCHOR's selected intent and seed, the
SAME placement, and the LLM label nets routed as wires (auto bridge labels unchanged), regenerated offline.

Contract:  realize_intent(c, st, intent, seed=s, wire_label_nets=True) -> (sch, ev)
  * device symbols at identical positions/orientations as realize_intent(c, st, intent, seed=s);
  * every intent label net drawn as a wire (ev['style_by_net'][n] == 'wire'), exact_strict;
  * ev['placement_hash'] identical in both, so the study key can prove the pairing.
Also a determinism guard: re-realizing a logged ANCHOR candidate reproduces its logged metrics (passes today).
"""
from __future__ import annotations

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
from n2s.agent import realize_intent  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

AMP = """* two-stage amplifier
M1 x vinp tail 0 NMOS
M2 o1 vinn tail 0 NMOS
M3 x x vdd vdd PMOS
M4 o1 x vdd vdd PMOS
M5 tail vb 0 0 NMOS
M6 out o1 vdd vdd PMOS
M7 out vb 0 0 NMOS
.end
"""


def _pos(sch):
    return {i.dev: (i.x, i.y, i.flipH, i.flipV) for i in sch.insts.values() if i.role == "device"}


def test_label_toggle_keeps_placement_and_wires_the_label_nets():
    c = parse_netlist(AMP, name="amp")
    intent = {"label_nets": ["vb"]}
    sch_l, ev_l = realize_intent(c, recognize(c), intent, seed=0)
    sch_w, ev_w = realize_intent(c, recognize(c), intent, seed=0, wire_label_nets=True)
    assert ev_l["exact_strict"] and ev_w["exact_strict"]
    assert _pos(sch_l) == _pos(sch_w)
    assert ev_l["placement_hash"] == ev_w["placement_hash"]
    assert ev_l["style_by_net"]["vb"] == "label" and ev_w["style_by_net"]["vb"] == "wire"
    assert ev_w["label_wire_syms"] == 0 < ev_l["label_wire_syms"]


def test_regenerating_a_logged_candidate_is_deterministic(monkeypatch):
    """Regeneration reproduces logged candidates ONLY in the final runs' solver environment
    (scripts/launch_v2_stage1.sh L8: N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1). With the default 4 CP-SAT
    workers, 42/45 AG-test E@0 re-realizations differed from the log (r3/I4/I4_fin_det.out); the stimulus manifest
    must therefore pin the solver environment. ag0053 (22 devices) differs under 4 workers, matches under 2."""
    run = Path("/media/lenovo/data2/netlist2schematic/runs/A3_test/artifacts")
    p = run / "ag0053__agent_labels__claude-sonnet-5.intent.json"
    if not p.exists():
        pytest.skip("saved runs only on the experiment server")
    monkeypatch.setenv("N2S_CPSAT_WORKERS", "2")
    monkeypatch.setenv("N2S_CPSAT_DET", "1")
    sys.path.insert(0, str(REPO / "scripts"))
    from run_bench import load_set
    c = {it["id"]: it["circuit"] for it in load_set("ag_test", 30, 1)}["ag0053"]
    for cand in json.loads(p.read_text())["log"]["cands"]:
        _, ev = realize_intent(c, recognize(c), cand.get("intent") or {}, seed=cand["seed"])
        assert (ev["crossings"], ev["bends"], ev["n_labels"], ev["label_wire_syms"]) == \
               (cand["crossings"], cand["bends"], cand["n_labels"], cand["label_wire_syms"])
