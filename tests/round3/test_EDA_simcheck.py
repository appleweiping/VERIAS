"""WP-E (EDA): simulation checks with ngspice (I7 §4.10): E2 front-end conformance against ngspice's expanded listing,
E3b simulation agreement of the source deck and xschem's netlist of the drawing (rel 1e-6, abs 1e-9).
ngspice/xschem tests skip only without the binaries (N2S_NGSPICE / N2S_XSCHEM from tools/eda_env.sh).
Run (server): bash eda_t.sh -q tests/round3/test_EDA_simcheck.py
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s import simcheck as SC  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

NG = os.environ.get("N2S_NGSPICE") or shutil.which("ngspice")
XS = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
needs_ng = pytest.mark.skipif(not NG, reason="ngspice not installed on this host")

RAW = """Title: * t
Date: x
Plotname: AC Analysis
Flags: complex
No. Variables: 2
No. Points: 2
Variables:
\t0\tfrequency\tfrequency grid=3
\t1\tv(out)\tvoltage
Values:
 0\t1.0e+01,0.0e+00
\t5.0e-01,-1.0e-01

 1\t1.0e+02,0.0e+00
\t2.5e-01,-2.0e-01
"""

DIVIDER = """* divider driving a sized device
V1 vin 0 DC 1.8 AC 1
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch W=1u L=0.18u m=2
C1 vout 0 1p
.tran 1n 10n
.end"""

HIER = """* two inverters
.subckt inv a y vdd vss
MN0 y a vss vss nch W=1u L=0.18u
MP0 y a vdd vdd pch W=2u L=0.18u
R1 y vss 10k
.ends inv
V1 vdd 0 1.8
V2 in 0 0.9
xI0 in mid vdd 0 inv
xI1 mid out vdd 0 inv
.end"""


def test_parse_raw_ascii():
    p = SC.parse_raw_ascii(RAW)
    assert len(p) == 1 and p[0]["vars"] == ["frequency", "v(out)"] and p[0]["points"][1][1] == complex(0.25, -0.2)


@needs_ng
def test_conformance_of_our_flatten_with_ngspice_listing():
    rep = SC.conformance(HIER)
    assert rep["ok"], rep
    assert rep["ours"] == rep["ngspice"] == 8


@needs_ng
def test_conformance_catches_a_wrong_reading():
    rep = SC.conformance(HIER.replace("R1 y vss 10k", "R1 y vss 10k\nR2 y vss 1e"))   # '1e' is not a number to us
    assert not rep["ok"]


@needs_ng
def test_sim_agree_on_identical_and_on_changed_decks():
    ok = SC.sim_agree(DIVIDER, DIVIDER)
    assert ok["agree"] and ok["compared"] > 20 and ok["surrogates"] == [".model nch nmos level=1"]
    bad = SC.sim_agree(DIVIDER, DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 2.001k"))
    assert not bad["agree"] and bad["worst"] is not None


@needs_ng
@pytest.mark.skipif(not XS, reason="xschem not installed on this host")
def test_source_deck_and_xschem_netlist_simulate_alike():
    """E3b: the source deck vs xschem's own netlist of our drawing (names restored by the sidecar map)."""
    pytest.importorskip("ortools")
    from n2s.agent import realize_intent
    from n2s.eda.xschem import renetlist, write_sch
    from n2s.recognize import recognize
    from n2s.reverify import reverify
    c = parse_netlist(DIVIDER, "div")
    sch, _ = realize_intent(c, recognize(c), {}, seed=0)
    text = write_sch(sch, c)
    ren = renetlist(text, exe=XS)
    r = SC.sim_agree(DIVIDER, ren.meta["xschem_netlist"], rename=ren.meta["net_rename"])
    assert r["agree"], r
    rep = reverify(text, source=c, sim=True)
    assert rep.verified and rep.lint["sim"]["agree"], rep.lint.get("sim")
