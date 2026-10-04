"""Regression tests for the round-2 fixes (run with pytest on the server; Weave/ELK tests need node).

  * SPICE node names are case-insensitive (D1 and d1 are one node)
  * a PMOS bulk on an LLM-declared supply (any name) is extracted onto that rail
  * named ports stay visible by name (port terminal or label), also when label placement rolls back
  * placement is reproducible for a fixed seed
  * the fair rendering of baseline drawings keeps them exact and names their ports
"""
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from n2s.agent import realize_intent  # noqa: E402
from n2s.datasets import HANDMADE  # noqa: E402
from n2s.drawio import to_drawio  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.pipeline import evaluate  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

OTA = HANDMADE["hm_ota5t"]
TWO = HANDMADE["hm_twostage"]


def test_case_insensitive_nodes():
    c = parse_netlist("M1 D1 g1 0 0 nmos\nM2 d1 g2 0 0 nmos\nM3 D1 d1 vdd vdd pmos\n.end", "t")
    nets = {d.name: d.pins["d"] for d in c.devices}
    assert nets["M1"] == nets["M2"]
    assert c.devices[2].pins["g"] == c.devices[2].pins["d"]
    # no collision -> names unchanged
    c2 = parse_netlist(OTA, "ota")
    assert {"out1", "vout", "tail", "vinp", "vinn", "vbn"} <= set(c2.nets())


def test_case_insensitive_subckt_scope():
    text = """.subckt cell D1 in vdd vss
M1 d1 in vss vss nmos
M2 D1 in vdd vdd pmos
.ends
X1 a b vdd 0 cell
.end"""
    c = parse_netlist(text, "top")
    sub = c.subckts["cell"]
    assert sub.devices[0].pins["d"] == sub.devices[1].pins["d"] == "D1"


def test_pmos_bulk_on_declared_supply_is_exact():
    # anonymized two-stage op-amp: supply is n9, ground is 0; the LLM declares n9 as the supply rail
    text = """M1 n1 n2 n3 0 nmos
M2 n4 n5 n3 0 nmos
M3 n1 n1 n9 n9 pmos
M4 n4 n1 n9 n9 pmos
M5 n3 n6 0 0 nmos
M6 n7 n4 n9 n9 pmos
M7 n7 n6 0 0 nmos
.end"""
    c = parse_netlist(text, "anon")
    st = recognize(c)
    sch, ev = realize_intent(c, st, {"rails": {"supply": ["n9"], "ground": ["0"]}})
    assert ev["exact_strict"], ev


def test_ports_named_with_labels():
    c = parse_netlist(TWO, "two")
    st = recognize(c)
    sch, ev = realize_intent(c, st, {"label_nets": ["vbias", "vinp", "vinn"]})
    assert ev["exact_strict"]
    assert ev["ports_named"] == ev["ports_total"], ev["ports_missing"]


def test_ports_named_after_label_rollback(monkeypatch):
    # force every label placement to fail: the port nets must still get named port terminals
    import n2s.realize as R
    monkeypatch.setattr(R, "_place_label", lambda *a, **k: None)
    c = parse_netlist(TWO, "two")
    st = recognize(c)
    sch, ev = realize_intent(c, st, {"label_nets": ["vbias", "vinp", "vinn"]})
    assert ev["exact_strict"]
    assert ev["ports_named"] == ev["ports_total"], ev["ports_missing"]


MULTI = """M1 o1 vbias 0 0 nmos
M2 o2 vbias 0 0 nmos
M3 o3 vbias 0 0 nmos
R1 vdd o1 1k
R2 vdd o2 1k
R3 vdd o3 1k
M4 vout o3 0 0 nmos
R4 vdd vout 1k
.end"""


@pytest.mark.parametrize("labels", [False, True])
def test_port_name_fallback_keeps_multi_pin_net_exact(monkeypatch, labels):
    # no room for any port terminal: the 3-pin port net vbias must stay connected AND named
    import n2s.realize as R
    monkeypatch.setattr(R, "_place_port", lambda *a, **k: None)
    if labels:          # and the label request for vbias rolls back
        orig = R._place_label
        calls = {"n": 0}

        def flaky(sch, t, net, *a, **k):
            if net == "vbias" and calls["n"] < 2:
                calls["n"] += 1
                return orig(sch, t, net, *a, **k) if calls["n"] == 1 else None
            return orig(sch, t, net, *a, **k)
        monkeypatch.setattr(R, "_place_label", flaky)
    c = parse_netlist(MULTI, "multi")
    st = recognize(c)
    sch, ev = realize_intent(c, st, {"label_nets": ["vbias"]} if labels else {})
    assert ev["exact_strict"], ev.get("ports_missing")
    assert ev["ports_named"] == ev["ports_total"], ev["ports_missing"]


def test_rail_on_inverted_pin_is_exact():
    # held-out bandgap (ag2897): Q0 has collector AND emitter on VDD; the emitter points down, where a supply symbol
    # cannot be attached -> the last fallback draws rail connections by name
    text = """Q5 net5 net5 net17 NPN
Q4 net15 net15 VREF1 NPN
Q3 net6 net6 net5 NPN
Q2 VDD VDD net15 NPN
Q1 IB1 VDD net6 NPN
Q0 VDD IB1 VDD NPN
R1 VREF1 VSS
R0 net17 VSS
.end"""
    c = parse_netlist(text, "ag2897")
    sch, ev = realize_intent(c, recognize(c), {})
    assert ev["exact_strict"], ev["ladder"]


def test_reproducible_across_processes():
    import subprocess
    code = ("import sys; sys.path.insert(0, 'src'); from n2s.netlist import parse_netlist; from n2s.recognize import recognize;"
            "from n2s.agent import realize_intent; from n2s.drawio import to_drawio; from n2s.datasets import HANDMADE;"
            "c = parse_netlist(HANDMADE['hm_twostage'], 'two'); s, e = realize_intent(c, recognize(c), {'label_nets': ['vbias']}, seed=5);"
            "print(to_drawio(s))")
    root = Path(__file__).resolve().parents[1]
    outs = []
    for hs in ("0", "123"):
        env = dict(os.environ, PYTHONHASHSEED=hs, N2S_CPSAT_DET="1")
        outs.append(subprocess.run([sys.executable, "-c", code], cwd=root, env=env, capture_output=True, text=True,
                                   timeout=600).stdout)
    assert outs[0] and outs[0] == outs[1]


def test_placement_reproducible():
    os.environ["N2S_CPSAT_DET"] = "1"
    c = parse_netlist(TWO, "two")
    st = recognize(c)
    a = to_drawio(realize_intent(c, st, {}, seed=3)[0])
    b = to_drawio(realize_intent(c, st, {}, seed=3)[0])
    assert a == b


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node + elkjs")
def test_elk_fair_render_names_ports():
    from n2s.baselines import elk
    c = parse_netlist(TWO, "two")
    sch = elk.run(c)
    ev = evaluate(c, sch)
    assert ev["exact_nobulk"]
    assert ev["ports_named"] == ev["ports_total"], ev["ports_missing"]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node + Weave")
def test_weave_fair_render():
    from n2s.baselines import weave
    c = parse_netlist(TWO, "two")
    sch, info = weave.run(c)
    ev = evaluate(c, sch)
    assert ev["exact_nobulk"], info
    assert not any(i.role == "helper" for i in sch.insts.values())
    assert ev["ports_named"] == ev["ports_total"], ev["ports_missing"]
    assert info.get("dots", 0) >= 1
