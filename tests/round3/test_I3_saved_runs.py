"""I3 -- reproduction on the SAVED round-2 runs (experiment server only; read-only; no LLM call, no re-generation).

The no-LLM label control of the paper (Rules-BoN+L = run_bench.heuristic_labels + rules_bonl pool) must
  (a) be able to choose the nets the LLM actually chose in agent_labels (ANCHOR), and
  (b) get the same number of labeled / unlabeled candidates as ANCHOR's pool.
Both fail on the held-out runs (runs/A3_test): these tests document the counterexamples concretely.

Run (server):  PYTHONPATH=<dev>/src <python> -m pytest -q test_I3_saved_runs.py
"""
import json
import os
import sys
from pathlib import Path

import pytest

RUNS = Path(os.environ.get("N2S_RUNS", "/media/lenovo/data2/netlist2schematic/runs"))
pytestmark = pytest.mark.skipif(not (RUNS / "A3_test" / "artifacts").exists(), reason="saved runs live on the experiment server")

_HERE = Path(__file__).resolve()
for cand in (os.environ.get("N2S_REPO"), str(_HERE.parents[2]) if len(_HERE.parents) > 2 else None,
             "/media/lenovo/data2/netlist2schematic/dev"):
    if cand and (Path(cand) / "scripts" / "run_bench.py").exists():
        sys.path.insert(0, str(Path(cand) / "src"))
        sys.path.insert(0, str(Path(cand) / "scripts"))
        break

MODEL = "claude-sonnet-5"


@pytest.fixture(scope="module")
def heldout():
    from run_bench import load_set
    return {it["id"]: it for it in load_set("ag_test", 30, 1)}


def _art(cid, method, kind):
    return RUNS / "A3_test" / "artifacts" / f"{cid}__{method}__{MODEL if method.startswith('agent') else method}.{kind}.json"


def _llm_labels(cid):
    log = json.loads(_art(cid, "agent_labels", "intent").read_text())["log"]
    plan = [x for x in log["cands"] if x["src"].startswith("plan")]
    return sorted((plan[0].get("intent") or {}).get("label_nets") or []) if plan else []


def test_ag0018_llm_labels_fanout2_bias_net_the_control_cannot(heldout):
    from run_bench import heuristic_labels
    c = heldout["ag0018"]["circuit"]
    L, H = _llm_labels("ag0018"), heuristic_labels(c)
    fan = {n: sum(1 for d in c.devices for x in d.pins.values() if x == n) for n in L}
    assert L == ["VB1"] and fan["VB1"] < 3                            # what the LLM did (saved run)
    assert set(L) <= set(H), f"ANCHOR labeled {L} (fan-out {fan}); the no-LLM control can only label {H}"


def test_ag0313_llm_labels_an_output_net_the_control_cannot(heldout):
    from run_bench import heuristic_labels
    from n2s.recognize import classify_port
    c = heldout["ag0313"]["circuit"]
    L, H = _llm_labels("ag0313"), heuristic_labels(c)
    outs = [n for n in L if classify_port(n) == "out"]
    assert outs, f"sanity: the LLM labeled an output-named net in ag0313 ({L})"
    assert set(outs) <= set(H), f"ANCHOR labeled output net(s) {outs}; heuristic_labels never selects outputs ({H})"


def test_heldout_control_covers_every_llm_label_choice(heldout):
    from run_bench import heuristic_labels
    bad = []
    for cid, it in sorted(heldout.items()):
        L, H = _llm_labels(cid), heuristic_labels(it["circuit"])
        if not set(L) <= set(H):
            bad.append((cid, sorted(set(L) - set(H))))
    assert not bad, (f"on {len(bad)}/{len(heldout)} held-out circuits ANCHOR labels nets outside the control's decision "
                     f"space, e.g. {bad[:5]}")


def test_heldout_pools_have_matched_labeled_candidates(heldout):
    bad = []
    for cid in sorted(heldout):
        a = json.loads(_art(cid, "agent_labels", "intent").read_text())["log"]["cands"]
        b = json.loads(_art(cid, "rules_bonl", "cands").read_text())
        na = sum(1 for x in a if (x.get("intent") or {}).get("label_nets"))
        nb = sum(1 for x in b if x["labels"])
        if na != nb:
            bad.append((cid, na, nb))
    assert not bad, (f"labeled candidates ANCHOR vs Rules-BoN+L differ on {len(bad)}/{len(heldout)} circuits "
                     f"(id, ANCHOR, control): {bad[:6]}")
