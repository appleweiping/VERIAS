"""I3 -- Is the LLM needed for label selection?  Reproduction tests (round 3).

These tests assert the properties a FAIR no-LLM label control must have; they FAIL on the round-2 code:

  1. decision space: every net the LLM may label (agent.validate_intent) must be selectable by the no-LLM control.
     Today run_bench.heuristic_labels only takes input/bias/clock-named nets with fan-out >= 3, while validate_intent
     accepts every non-auto-named, non-rail net (bias of fan-out 2, clocks of fan-out 1, 'other' and output nets).
  2. search opportunities: with the SAME label set, the no-LLM pool (rules_bonl) and the LLM pool (agent_labels) must
     request the same realizations (label set x placement seed).  Today agent_labels realizes the label set at seeds
     {0,1,2} plus one unlabeled default at seed 0, rules_bonl realizes it at seeds {2,3} plus unlabeled seeds {0,1}.
  3. strong no-LLM controls must exist as benchmark methods (topology/congestion rule, greedy crossing reduction,
     budget-matched local search).  Today run_bench.run_one raises ValueError for them.

No LLM call and no placement/routing is performed: agent.chat is replaced by a canned planner reply and
realize_intent by a recorder (the tests check which candidates each method REQUESTS, not their quality).

Run (server):  PYTHONPATH=<dev>/src <python> -m pytest -q test_I3_label_controls.py
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve()
for cand in (os.environ.get("N2S_REPO"), str(_HERE.parents[2]) if len(_HERE.parents) > 2 else None,
             "/media/lenovo/data2/netlist2schematic/dev"):
    if cand and (Path(cand) / "scripts" / "run_bench.py").exists():
        sys.path.insert(0, str(Path(cand) / "src"))
        sys.path.insert(0, str(Path(cand) / "scripts"))
        break

import run_bench as RB  # noqa: E402
import n2s.agent as A  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.schematic import Schematic  # noqa: E402

# Two-stage Miller op-amp as AnalogGenie/ALIGN name nets: a named bias line of fan-out 2 (vbias), a reset clock of
# fan-out 1 (clk), named internal nodes (ntail, vcomp: class 'other'), differential inputs and an output.
TWO_STAGE_FAN2 = """* two-stage op-amp, bias fan-out 2
M1 n1 vinn ntail 0 nmos
M2 n2 vinp ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbias 0 0 nmos
M8 vout clk 0 0 nmos
Cc n2 vcomp 1p
Rz vcomp vout 1k
CL vout 0 2p
.end"""

# same circuit with a third device on the bias line -> heuristic_labels selects vbias (fan-out 3)
TWO_STAGE_FAN3 = TWO_STAGE_FAN2.replace(".end", "M9 vout vbias 0 0 nmos\n.end")


def _item(text, cid):
    return {"id": cid, "circuit": parse_netlist(text, cid), "caption": "two-stage op-amp", "source": "test"}


def _llm_eligible(c):
    """Every net agent.validate_intent lets the LLM draw as a label."""
    return set(A.validate_intent({"label_nets": c.nets()}, c)["label_nets"])


@pytest.fixture
def recorder(monkeypatch):
    """Replace realize_intent (in both modules) by a recorder and agent.chat by a canned planner reply."""
    calls = []

    def fake_realize(c, st, intent, time_limit=10.0, seed=0):
        labels = tuple(sorted((intent or {}).get("label_nets") or ()))
        calls.append((labels, seed))
        ev = {"exact_strict": True, "symbol_overlaps": 0, "wire_through_symbol": 0, "collinear_overlaps": 0,
              "dangling_ends": 0, "crossings": 3 - (1 if labels else 0) + (seed % 2), "bends": 10, "wirelength": 1000.0,
              "convention_score": 1.0, "n_labels": 2 * len(labels), "area_per_dev": 1e4, "n_dev": len(c.devices),
              "label_wire_syms": 2 * len(labels)}
        return Schematic(name="stub"), ev

    state = {"label_nets": ["vbias"]}

    def fake_chat(model, msgs, **kw):
        plan = {"circuit_type": "two-stage op-amp", "ports": {"inputs": ["vinp", "vinn"], "outputs": ["vout"],
                                                              "bias": ["vbias"], "clocks": ["clk"]},
                "rails": {"supply": ["vdd"], "ground": ["0"]}, "blocks": [], "block_order": [], "symmetry_pairs": [],
                "axis_devices": [], "rows": {}, "cols": {}, "relations": [], "label_nets": state["label_nets"]}
        return {"text": json.dumps(plan), "usage": {"in": 0, "out": 0}, "latency": 0.0, "cached": True}

    monkeypatch.setattr(RB, "realize_intent", fake_realize)
    monkeypatch.setattr(A, "realize_intent", fake_realize)
    monkeypatch.setattr(A, "chat", fake_chat)
    return calls, state


def _pool(calls, method, item, tmp_path):
    calls.clear()
    row = RB.run_one(item, method, "stub-llm", tmp_path, False, 2, 4)
    assert "error" not in row, row.get("error")
    return list(calls)


# ----------------------------------------------------------------------------------------------- 1. decision space
def test_no_llm_control_can_select_every_llm_eligible_net():
    """The no-LLM label control must have the LLM's decision space (same eligibility function)."""
    c = parse_netlist(TWO_STAGE_FAN2, "two_fan2")
    llm_space = _llm_eligible(c)
    ctrl_space = set(RB.heuristic_labels(c))
    assert llm_space == {"ntail", "vinn", "vinp", "vbias", "vout", "clk", "vcomp"}   # sanity: what the LLM may label
    missing = sorted(llm_space - ctrl_space)
    assert not missing, (f"the LLM may label {missing}, which the no-LLM control (heuristic_labels -> {sorted(ctrl_space)}) "
                         f"can never select: decision spaces differ")


def test_rules_bonl_offers_a_labeled_candidate_when_llm_labels_a_fanout2_bias_net(recorder, tmp_path):
    """Saved runs: the LLM labels 96.6% of bias-named nets, 68% of its label nets have fan-out < 3.  On such a
    circuit the 'label control' must still contain labeled candidates; today it degenerates to Rules-BoN."""
    calls, state = recorder
    item = _item(TWO_STAGE_FAN2, "two_fan2")
    state["label_nets"] = ["vbias", "clk", "ntail", "vcomp"]          # the LLM's typical choice (bias/clock/other)
    agent = _pool(calls, "agent_labels", item, tmp_path)
    bonl = _pool(calls, "rules_bonl", item, tmp_path)
    assert any(lab for lab, _ in agent), "sanity: the LLM pool contains labeled candidates"
    assert any(lab for lab, _ in bonl), (f"rules_bonl pool has no labeled candidate at all ({bonl}); "
                                         f"heuristic_labels={RB.heuristic_labels(item['circuit'])}")


# ----------------------------------------------------------------------------------------------- 2. search opportunities
def test_same_label_set_gets_same_realizations(recorder, tmp_path):
    """Give the LLM exactly the heuristic's label set: both pools must then request identical realizations."""
    calls, state = recorder
    item = _item(TWO_STAGE_FAN3, "two_fan3")
    H = RB.heuristic_labels(item["circuit"])
    assert H == ["vbias"]                                               # sanity
    state["label_nets"] = H
    agent = _pool(calls, "agent_labels", item, tmp_path)
    bonl = _pool(calls, "rules_bonl", item, tmp_path)
    assert Counter(agent) == Counter(bonl), (
        f"same label set, different search: agent_labels requests {sorted(agent)}, rules_bonl requests {sorted(bonl)}")


def test_labeled_and_unlabeled_candidate_counts_match(recorder, tmp_path):
    calls, state = recorder
    item = _item(TWO_STAGE_FAN3, "two_fan3")
    state["label_nets"] = RB.heuristic_labels(item["circuit"])
    agent = _pool(calls, "agent_labels", item, tmp_path)
    bonl = _pool(calls, "rules_bonl", item, tmp_path)

    def shape(pool):
        return {"labeled": sum(1 for lab, _ in pool if lab), "unlabeled": sum(1 for lab, _ in pool if not lab),
                "labeled_seeds": sorted(sd for lab, sd in pool if lab), "distinct_seeds": len({sd for _, sd in pool})}
    assert shape(agent) == shape(bonl), f"pool shapes differ: agent_labels {shape(agent)} vs rules_bonl {shape(bonl)}"


# ----------------------------------------------------------------------------------------------- 3. strong controls exist
@pytest.mark.parametrize("method", ["labels_topo", "labels_greedy", "labels_ls"])
def test_strong_no_llm_label_controls_are_benchmark_methods(recorder, tmp_path, method):
    """Topology/congestion-based selection, greedy selection by crossing reduction and budget-matched local search
    must be runnable benchmark methods (no LLM) on the same candidate budget."""
    calls, _ = recorder
    item = _item(TWO_STAGE_FAN2, "two_fan2")
    row = RB.run_one(item, method, "stub-llm", tmp_path, False, 2, 4)
    assert "error" not in row, f"{method}: {row.get('error')}"
    assert method in RB.NO_LLM, f"{method} must be registered as a no-LLM method"
