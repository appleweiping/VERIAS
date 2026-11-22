"""A synthetic case in the Core40 format goes through the engine and the xschem gate (no Core40 case is read: the
benchmark is locked until the freeze). It exercises what the import introduces: card letters prepended (PMO ->
MPMO, U1 -> XU1), an opaque op-amp cell with ordered pins p0..p2 (defined ahead of the top cell, one zero-current
behavioural card), a net name with '+', 4-terminal MOS and a current source."""
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from n2s.io import amschem as A  # noqa: E402

SCS = """subckt base_synth VDD VSS Vref Vout+
    U1 (Vout+ net1 net2) opamp
    PMO (net2 net3 VDD VDD) pmos
    M2 (net3 net3 VDD VDD) pmos
    M3 (net3 net1 VSS VSS) nmos
    I1 (net1 VSS) isource
    R1 (Vout+ Vref) resistor
    CL (Vout+ VSS) capacitor
ends base_synth
"""


@pytest.mark.skipif(shutil.which("xschem") is None, reason="needs xschem")
def test_a_core40_style_deck_is_deliverable_through_the_xschem_gate(tmp_path):
    from n2s.studio.session import Session

    deck, ren, bb = A.to_spice(A.read_scs(SCS))
    assert ren["PMO"] == "MPMO" and ren["U1"] == "XU1" and bb == {"opamp": [3]}
    s = Session(deck, tmp_path / "s", "synth", render=False, time_limit=5.0)
    v = s.from_plan({}, tag="rules")
    assert v.deliverable, (v.checks.get("named_diffs"), v.checks)
    names = {d.name for d in s.circuit.devices}
    assert {"XU1", "MPMO", "CL", "I1"} <= names
