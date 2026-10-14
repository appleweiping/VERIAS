"""I4 -- a comprehension task battery needs ground truth computed from the NETLIST, independently of the generator.

The current readability evidence (crossings, bends, convention score) is computed by our own code, and the convention
score even reuses n2s.recognize, the same structure recognizer that drives placement. A task-based evaluation (for
VLM readers as a proxy and for human designers) needs answers that do not depend on how any method -- ours included --
interprets the circuit. This file pins the minimal contract of such a module (n2s.comprehension, missing today):

  same_net(c, (dev, pin), (dev, pin))      -> bool     pin-to-pin connection question ("are these connected?")
  net_members(c, net)                      -> set      all (device, pin) incidences of a net (bulk excluded)
  channel_devices(c, net)                  -> set      devices whose d/s/c/e/passive terminal is on the net
  signal_path(c, src_net, dst_net)         -> list     devices on a shortest directed path in the transfer graph
                                                       (gate->drain/source, base->collector/emitter, passives both
                                                       ways, MOS source->drain); [] if none
  has_feedback(c, out_net, in_nets)        -> bool     out_net reaches the gate/base of a device driven by in_nets

and that it does not import the recognizer. Functional labels (which pair is THE input differential pair, which loop is
the CMFB loop) come from expert annotation stored with the benchmark, never from n2s.recognize.

These tests fail today (module missing).
"""
from __future__ import annotations

import ast
import importlib
import os
import sys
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
# same amplifier in non-inverting feedback: resistive divider from out to the inverting input
AMP_FB = AMP.replace("M2 o1 vinn tail", "M2 o1 fb tail").replace(".end", "R1 out fb 10k\nR2 fb 0 10k\n.end")


def _comp():
    return importlib.import_module("n2s.comprehension")


def test_connection_questions():
    comp = _comp()
    c = parse_netlist(AMP)
    assert comp.same_net(c, ("M1", "s"), ("M2", "s")) is True
    assert comp.same_net(c, ("M1", "g"), ("M2", "g")) is False
    assert comp.net_members(c, "vb") == {("M5", "g"), ("M7", "g")}
    assert comp.channel_devices(c, "o1") == {"M2", "M4"}


def test_signal_path_and_feedback():
    comp = _comp()
    c, cfb = parse_netlist(AMP), parse_netlist(AMP_FB)
    assert comp.signal_path(c, "vinn", "out") == ["M2", "M6"]
    assert comp.has_feedback(c, "out", ("vinp", "vinn")) is False
    assert comp.has_feedback(cfb, "out", ("vinp", "fb")) is True


def test_ground_truth_does_not_use_the_recognizer():
    comp = _comp()
    tree = ast.parse(Path(comp.__file__).read_text(encoding="utf-8"))
    mods = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
           {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not any("recognize" in m or m.endswith("metrics") for m in mods), mods
