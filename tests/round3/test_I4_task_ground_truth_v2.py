"""I4 (final design) -- revised contract of the ground-truth task layer n2s.comprehension (review must-fix 6).

Additional requirements beyond test_I4_task_ground_truth.py (whose three tests stay valid):
  * rails are SINKS: a path may end on a rail but never continues through it (out -> RL -> 0 -> RB -> vinp is not
    feedback);
  * answers must not depend on the SPICE drain/source order, which the project's own IR treats as interchangeable
    (graph._role_label maps d,s -> 'ds'). Measured on AG-test: with a directed s->d channel edge, 61/87 input->output
    shortest-path answers and 33/71 output->input reachability answers change when every MOS has d/s swapped
    (r3/I4/I4_fin_dirs.out);
  * signal paths report ambiguity; stable_answer() returns an answer only if it is unique and identical under the
    orientation-free model and both directed channel orientations (28/87 AG-test input->output queries are ambiguous);
  * no simple-cycle enumeration (feedback is a reachability query; loops come from annotation).
These tests fail today (module missing).
"""
from __future__ import annotations

import ast
import importlib
import os
import re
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

AMP = """* two-stage amplifier, open loop
M1 x vinp tail 0 NMOS
M2 o1 vinn tail 0 NMOS
M3 x x vdd vdd PMOS
M4 o1 x vdd vdd PMOS
M5 tail vb 0 0 NMOS
M6 out o1 vdd vdd PMOS
M7 out vb 0 0 NMOS
.end
"""
AMP_FB = AMP.replace("M2 o1 vinn tail", "M2 o1 fb tail").replace(".end", "R1 out fb 10k\nR2 fb 0 10k\n.end")
AMP_LOADS = AMP.replace(".end", "RL out 0 10k\nRB vinp 0 1Meg\n.end")    # load and input-bias resistors to ground


def _swap_ds(text):
    out = []
    for line in text.splitlines():
        t = line.split()
        if t and t[0][0] in "Mm" and len(t) >= 5:
            t[1], t[3] = t[3], t[1]
        out.append(" ".join(t))
    return "\n".join(out) + "\n"


def _comp():
    return importlib.import_module("n2s.comprehension")


def test_rails_are_sinks():
    comp = _comp()
    c = parse_netlist(AMP_LOADS)
    assert comp.has_feedback(c, "out", ("vinp", "vinn")) is False


def test_answers_do_not_depend_on_drain_source_order():
    comp = _comp()
    for text, q in ((AMP, ("vinn", "out")), (AMP_FB, ("fb", "out"))):
        a, b = parse_netlist(text), parse_netlist(_swap_ds(text))
        assert comp.signal_path(a, *q) == comp.signal_path(b, *q)
    a, b = parse_netlist(AMP_FB), parse_netlist(_swap_ds(AMP_FB))
    assert comp.has_feedback(a, "out", ("vinp", "fb")) is comp.has_feedback(b, "out", ("vinp", "fb")) is True


def test_ambiguous_paths_are_flagged_and_have_no_stable_answer():
    comp = _comp()
    par = parse_netlist("R1 vin out 1k\nR2 vin out 2k\nR3 out 0 1k\n.end\n")
    ans = comp.signal_paths(par, "vin", "out")
    assert ans.unique is False and len(ans.paths) == 2
    assert comp.stable_answer(par, "signal_path", "vin", "out") is None
    amp = parse_netlist(AMP)
    assert comp.stable_answer(amp, "signal_path", "vinn", "out") == ["M2", "M6"]


def test_feedback_is_reachability_not_cycle_enumeration():
    comp = _comp()
    src = Path(comp.__file__).read_text(encoding="utf-8")
    assert "simple_cycles" not in src and "cycle_basis" not in src
    # 30x30 resistor mesh (bidirectional passives: exponential number of simple cycles) answers instantly
    lines = []
    for i in range(30):
        for j in range(30):
            if j < 29:
                lines.append(f"RH{i}_{j} n{i}_{j} n{i}_{j + 1} 1k")
            if i < 29:
                lines.append(f"RV{i}_{j} n{i}_{j} n{i + 1}_{j} 1k")
    lines.append("M1 n29_29 vin 0 0 NMOS")
    mesh = parse_netlist("\n".join(lines) + "\n.end\n")
    t0 = time.time()
    assert comp.has_feedback(mesh, "n0_0", ("vin",)) is False
    assert time.time() - t0 < 2.0


def test_ground_truth_module_imports_only_the_netlist_ir():
    comp = _comp()
    tree = ast.parse(Path(comp.__file__).read_text(encoding="utf-8"))
    mods = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
           {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    own = {re.sub(r"^\.+", "", m).split(".")[-1] for m in mods if m.startswith(".") or m.startswith("n2s")}
    assert own <= {"netlist", ""}, own
