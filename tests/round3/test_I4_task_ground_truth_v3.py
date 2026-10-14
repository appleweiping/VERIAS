"""I4 (final design, review B must-fix 6/7) -- well-defined answers for the ground-truth task layer n2s.comprehension.

Adds to test_I4_task_ground_truth.py and _v2.py (which stay valid):
  * rails AND independent sources are excluded from the transfer graph (a differential source between vinp and vinn
    is a stimulus, not a signal path);
  * compensation (Miller Cc + Rz), load capacitors and CMFB loops are NOT input feedback; the graph rule does fire on
    them as candidate loops (graph_loop_devices), which is exactly why loop TYPE comes only from annotation;
  * candidate loops are computed per control edge by reachability (polynomial), never by cycle enumeration;
  * ambiguous signal paths are answered with a SET of accepted answers;
  * locate_error (T6) items are valid only if exactly one device location admits a single-pin edit that restores
    name-anchored, port-bound equivalence with the reference netlist.
Prototype of these semantics on the same circuits: r3/I4/I4_fin2_stats.py part G (I4_fin2_stats.out):
  Miller open-loop  has_feedback(out->vinp,vinn)=False, reaches(out->o1)=True, graph_loop_devices=[M4, M6]
  Miller closed-loop has_feedback(out->vinp,fb)=True;  FD+CMFB has_feedback(outp->vinp,vinn)=False, loops [M3,M4,M6,M9]
Fails today: module n2s.comprehension does not exist.
"""
from __future__ import annotations

import importlib
import os
import sys
import time
from pathlib import Path


def _repo():
    here = Path(__file__).resolve()
    for p in (here.parents[2], Path(os.environ.get("N2S_REPO", "/media/lenovo/data2/netlist2schematic/dev"))):
        if (p / "src" / "n2s").exists():
            return p
    raise RuntimeError("cannot locate the repository (set N2S_REPO)")


REPO = _repo()
sys.path.insert(0, str(REPO / "src"))
from n2s.netlist import parse_netlist  # noqa: E402

MILLER = """* two-stage Miller OTA, open loop, nulling resistor, load cap, bias diode
M1 x vinp tail 0 NMOS
M2 o1 vinn tail 0 NMOS
M3 x x vdd vdd PMOS
M4 o1 x vdd vdd PMOS
M5 tail vb 0 0 NMOS
M6 out o1 vdd vdd PMOS
M7 out vb 0 0 NMOS
Rz o1 nz 2k
Cc nz out 1p
CL out 0 2p
M8 vb vb 0 0 NMOS
Ib vdd vb 10u
.end
"""
CLOSED = MILLER.replace("M2 o1 vinn tail", "M2 o1 fb tail").replace(".end", "R1 out fb 10k\nR2 fb 0 10k\n.end")
CMFB = """* fully differential OTA with resistive CMFB
M1 outn vinp tail 0 NMOS
M2 outp vinn tail 0 NMOS
M3 outn vcmfb vdd vdd PMOS
M4 outp vcmfb vdd vdd PMOS
M5 tail vb 0 0 NMOS
R1 outp cm 100k
R2 outn cm 100k
M6 y cm ct 0 NMOS
M7 vcmfb vcm ct 0 NMOS
M8 y y vdd vdd PMOS
M9 vcmfb y vdd vdd PMOS
M10 ct vb 0 0 NMOS
CLp outp 0 1p
CLn outn 0 1p
.end
"""


def _comp():
    return importlib.import_module("n2s.comprehension")


def test_compensation_and_load_caps_are_not_input_feedback():
    comp = _comp()
    c = parse_netlist(MILLER)
    assert comp.has_feedback(c, "out", ("vinp", "vinn")) is False
    assert comp.reaches(c, "out", ("o1",)) is True          # through Cc/Rz: a local (compensation) loop exists
    assert "M6" in comp.graph_loop_devices(c)               # ... and the graph rule flags it as a CANDIDATE loop
    cl = parse_netlist(CLOSED)
    assert comp.has_feedback(cl, "out", ("vinp", "fb")) is True


def test_cmfb_loop_is_not_input_feedback():
    comp = _comp()
    c = parse_netlist(CMFB)
    assert comp.has_feedback(c, "outp", ("vinp", "vinn")) is False
    assert comp.reaches(c, "outp", ("vcmfb",)) is True
    assert {"M3", "M4"} <= comp.graph_loop_devices(c)


def test_rails_and_independent_sources_are_not_traversable():
    comp = _comp()
    c = parse_netlist("Vd vinp vinn AC 1\nR1 vinp a 1k\nR2 vinn b 1k\nR3 a 0 1k\nR4 b 0 1k\n.end\n")
    assert comp.reaches(c, "vinn", ("vinp",)) is False       # source is a stimulus, not a path
    assert comp.reaches(c, "a", ("b",)) is False             # not through ground
    for e in comp.transfer_edges(parse_netlist(MILLER)):
        assert e.u not in ("0", "vdd") and e.v not in ("0", "vdd")


def test_loop_types_come_only_from_annotation():
    comp = _comp()
    c = parse_netlist(MILLER)
    assert comp.feedback_items(c, annotation=None) == []     # no T4 item is ever derived from the graph alone
    ann = {"loops": [{"type": "compensation", "from": "out", "to": ["o1"], "closing_device": "Cc"},
                     {"type": "global", "from": "out", "to": ["vinn"], "closing_device": "R1"}]}
    checked = comp.check_loop_annotation(c, ann)
    assert checked[0]["graph_consistent"] is True            # out reaches o1
    assert checked[1]["graph_consistent"] is False           # open loop: annotation error is flagged, not used


def test_candidate_loops_are_polynomial_not_enumerated():
    comp = _comp()
    lines = []
    for i in range(30):
        for j in range(30):
            if j < 29:
                lines.append(f"RH{i}_{j} n{i}_{j} n{i}_{j + 1} 1k")
            if i < 29:
                lines.append(f"RV{i}_{j} n{i}_{j} n{i + 1}_{j} 1k")
    for k in range(30):
        lines.append(f"M{k} n{k}_0 n{29 - k}_29 0 0 NMOS")    # every control edge closes a loop through the mesh
    mesh = parse_netlist("\n".join(lines) + "\n.end\n")
    t0 = time.time()
    loops = comp.graph_loop_devices(mesh)
    assert len(loops) == 30
    assert time.time() - t0 < 5.0


def test_ambiguous_signal_path_has_an_answer_set():
    comp = _comp()
    par = parse_netlist("R1 vin out 1k\nR2 vin out 2k\nR3 out 0 1k\n.end\n")
    acc = comp.accepted_answers(par, "signal_path", "vin", "out")
    assert acc == {("R1",), ("R2",)}
    assert comp.is_correct(par, "signal_path", ("vin", "out"), ["R2"]) is True
    assert comp.is_correct(par, "signal_path", ("vin", "out"), ["R3"]) is False


def test_locate_error_items_require_a_unique_fault_location():
    comp = _comp()
    ref = parse_netlist(MILLER)
    bad = parse_netlist(MILLER.replace("M7 out vb 0 0 NMOS", "M7 o1 vb 0 0 NMOS"))   # one pin moved
    assert comp.fault_locations(ref, bad) == {"M7"}
    assert comp.t6_item_valid(ref, bad) is True
    same = parse_netlist(MILLER.replace("M7 out vb 0 0 NMOS", "M7 0 vb out 0 NMOS"))   # d/s swapped: no fault
    assert comp.t6_item_valid(ref, same) is False
