"""I8 -- non-circular readability evaluation. The convention score takes its ground truth from the generator's
own recognizer (metrics.conventions -> recognize()) and is also part of ANCHOR's selection score
(agent.score: 10*(1-convention_score)). These tests assert properties an independent ground truth must have.
Each FAILS on HEAD 6ca9248.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

DEV = Path(os.environ.get("N2S_DEV", "/media/lenovo/data2/netlist2schematic/dev"))
for p in (DEV / "src", DEV / "scripts", Path(__file__).resolve().parents[2] / "src", Path(__file__).resolve().parents[2] / "scripts"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from n2s import datasets as D  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.recognize import classify_port, recognize  # noqa: E402

# three equal NMOS sharing one source node (e.g. a 3-input pair / ring-oscillator stages / 3-phase low side)
THREE_ON_TAIL = """* three transistors on a common tail
M1 o1 a tail 0 nmos
M2 o2 b tail 0 nmos
M3 o3 c tail 0 nmos
M4 tail vbn 0 0 nmos
R1 vdd o1 10k
R2 vdd o2 10k
R3 vdd o3 10k
.end"""


def test_symmetry_ground_truth_is_a_consistent_matching():
    """The 'symmetry' convention is scored against recognize().sym_pairs. With three devices on one tail the
    recognizer emits all three pairwise 'mirror pairs', so no drawing can satisfy the ground truth (max < 1)
    and the reference is internally contradictory. Found in 11/90 AG-dev, 8/90 AG-test, 2/33 ALIGN, 1/54 LTspice."""
    st = recognize(parse_netlist(THREE_ON_TAIL, "t3"))
    seen = {}
    for a, b in st.sym_pairs:
        for x in (a, b):
            seen[x] = seen.get(x, 0) + 1
    assert all(v == 1 for v in seen.values()), f"device in several mirror pairs: {st.sym_pairs}"


@pytest.mark.parametrize("net", ["drain", "vmain", "sink", "xmn0_inet3"])
def test_port_classifier_does_not_call_internal_nets_inputs(net):
    """classify_port defines 'in' by the substring 'in' (recognize.py:74). It drives the signal_flow metric,
    the ports_named check and the no-LLM label rule; flattened internal nets (ALIGN 'xmn0_inet3') become inputs."""
    assert classify_port(net) != "in", f"classify_port({net!r}) == 'in'"


@pytest.mark.skipif(not D.LT_DIR.exists(), reason="Circuits-LTSpice data not present (run on the server)")
def test_convention_score_does_not_rank_rules_above_the_human_reference():
    """On a human-drawn reference (LTspice full-bridge rectifier, drawn as the conventional diamond) the
    convention score must not prefer ANCHOR's rule drawing to the designer's drawing. Today: human 0.675,
    rules 1.000 (flow_down penalizes the diamond: diodes are expected anode-above-cathode)."""
    from n2s.agent import realize_intent
    from n2s.pipeline import evaluate
    item = next(it for it in D.circuits_ltspice() if it["id"] == "lt_Full_bridge_rectifier")
    c = item["circuit"]
    ev_h = evaluate(c, item["ref_schematic"])
    _, ev_r = realize_intent(c, recognize(c), {}, seed=0)
    assert ev_h["convention_score"] >= ev_r["convention_score"], (
        f"convention score prefers the generator: human {ev_h['convention_score']:.3f} "
        f"(flow_down {ev_h['conv_flow_down']}) < rules {ev_r['convention_score']:.3f}")
