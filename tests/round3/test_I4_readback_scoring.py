"""I4 -- the read-back ("visual round-trip") evidence for readability is scored too leniently to measure comprehension.

n2s.evals.visual_roundtrip asks a VLM to transcribe the drawing using the device names and net labels printed in it, but
scores the transcription by NAME-AGNOSTIC graph isomorphism (graph.equivalent / connection_f1 with a bipartite node
assignment). A reader who swaps the two differential inputs, or who confuses which transistor is which, is credited
with an exact read-back. For a comprehension measure (and for the label-vs-wire question in particular: a label is
only useful if the reader resolves it by NAME) the reader's netlist must be checked against the names in the drawing.

These tests assert the CORRECT behaviour and therefore fail on the current code. They never call an API: the VLM
answer is injected by monkeypatching n2s.evals.chat.
"""
from __future__ import annotations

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

import n2s.evals as E  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

# two-stage amplifier: 5T OTA (mirror load, vinp on the diode side) + common-source second stage;
# the bias net vb fans out to the tail (M5) and the second-stage sink (M7)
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

# the reader swapped the two input labels (drawn: non-inverting from vinp to o1; read: inverting)
SWAPPED_INPUTS = AMP.replace("vinp", "@@").replace("vinn", "vinp").replace("@@", "vinn")
# the reader attached the names M1 and M2 to each other's symbols (connectivity right, identities wrong)
SWAPPED_NAMES = AMP.replace("M1 ", "@@ ").replace("M2 ", "M1 ").replace("@@ ", "M2 ")


def _fake_chat(text):
    def chat(model, messages, **kw):  # noqa: ARG001
        return {"text": f"```spice\n{text}```", "usage": {"in": 0, "out": 0}, "latency": 0.0, "cached": True,
                "model": model}
    return chat


@pytest.mark.parametrize("reading, what", [(SWAPPED_INPUTS, "vinp/vinn swapped"),
                                           (SWAPPED_NAMES, "M1/M2 identities swapped")])
def test_readback_misreading_names_is_not_exact(monkeypatch, reading, what):
    c = parse_netlist(AMP, name="amp")
    monkeypatch.setattr(E, "chat", _fake_chat(reading))
    out = E.visual_roundtrip(b"not-a-real-png", c, model="offline-reader")
    assert out["vrt_exact"] is False, f"read-back with {what} is scored as an exact reading"
    assert out["vrt_f1"] < 1.0, f"read-back with {what} gets connection F1 = {out['vrt_f1']}"


def test_readback_control_exact_reading_stays_exact(monkeypatch):
    c = parse_netlist(AMP, name="amp")
    monkeypatch.setattr(E, "chat", _fake_chat(AMP))
    out = E.visual_roundtrip(b"not-a-real-png", c, model="offline-reader")
    assert out["vrt_exact"] is True and out["vrt_f1"] == 1.0


def test_readback_reports_per_net_outcomes_by_drawing_style(monkeypatch):
    """To test the label-vs-wire trade-off the read-back must say WHICH nets were misread and how each net was drawn
    (wire, label set, single name tag, rail). Today visual_roundtrip only sees the PNG and returns circuit totals."""
    from n2s.agent import realize_intent
    from n2s.recognize import recognize

    c = parse_netlist(AMP, name="amp")
    sch, ev = realize_intent(c, recognize(c), {"label_nets": ["vb"]})   # the bias net drawn as two labels
    assert ev["verified"] is True and ev["label_wire_syms"] >= 2
    monkeypatch.setattr(E, "chat", _fake_chat(AMP))
    out = E.visual_roundtrip(b"not-a-real-png", c, model="offline-reader", drawing=sch)
    nets = {r["net"]: r for r in out["vrt_nets"]}
    assert nets["vb"]["style"] == "label" and nets["vb"]["correct"] is True
    assert nets["x"]["style"] == "wire" and nets["x"]["correct"] is True
