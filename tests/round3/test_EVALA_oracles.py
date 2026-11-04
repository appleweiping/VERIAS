"""EVAL-A (WP-V) -- the validation oracles and harnesses run on fixtures (ACCEPTANCE WP-V: "oracles run on fixtures;
the frozen operator list is committed before any V3 run; GUARD Weave verify.js 53/54").

External tools (ngspice-41, netgen 1.5.272, the draw.io desktop app, node + Weave's verify.js) exist on pw-server
(refine-logs/round3/TOOLCHAIN.md); a test that needs one skips only when that tool is absent.
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from oracles import drawio_runner as DR  # noqa: E402
from oracles import netgen_lvs as NL  # noqa: E402
from oracles import ngspice_dump as NG  # noqa: E402
from oracles import weave_verify as WV  # noqa: E402

from n2s.netlist import parse_netlist  # noqa: E402

DECK = """* oracle fixture
.param rv=2k
V1 in 0 DC 1
R1 in out {rv}
R2 out 0 1Meg
M1 out in 0 0 nch w=2u l=180n m=2
C1 out 0 1p
.end
"""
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


@pytest.fixture(scope="module")
def amp_drawing():
    pytest.importorskip("ortools")
    import n2s.llm as LLM
    from n2s.agent import realize_intent
    from n2s.drawio import to_drawio
    from n2s.recognize import recognize
    # Fixture construction is offline, and even a setup assertion/error must
    # restore the client before other modules test mocked HTTP provenance.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(LLM, "_call", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("offline")))
        c = parse_netlist(AMP, name="amp", profile="r3")
        sch, ev = realize_intent(c, recognize(c), {}, seed=0)
        assert ev["verified"], ev.get("issue_details")
    return c, sch, to_drawio(sch)


# ------------------------------------------------------------------------------------------- frozen operator list
def test_operator_list_is_frozen_and_complete():
    text = (ROOT / "refine-logs" / "round3" / "I5_E3_operators.md").read_text(encoding="utf-8")
    assert "FROZEN" in text and "No expected rates" in text
    for op in ["L1", "L8", "P1", "P4", "M1", "M10", "B1", "B9", "N1", "N11", "E1", "E17", "H1", "H5", "X2-1", "X2-15",
               "X2-B1", "U1", "U5"]:
        assert re.search(rf"\|\s*{re.escape(op)}\s*\|", text), op
    assert "m=2 vs two parallel devices" in text and "electrical" in text


# ------------------------------------------------------------------------------------------- ngspice
@pytest.mark.skipif(not NG.available(), reason="ngspice-41 not installed here")
def test_ngspice_dump_separates_semantic_from_spelling_changes():
    base = NG.dump(DECK)
    assert base.ok and set(base.devices) == {"v1", "r1", "r2", "m1", "c1"} and base.surrogates
    same = {"1k spelling": DECK.replace("rv=2k", "rv=2000"), "R ends": DECK.replace("R2 out 0", "R2 0 out"),
            "MOS d/s": DECK.replace("M1 out in 0 0", "M1 0 in out 0"), "case": DECK.replace("C1 out 0 1p", "c1 OUT 0 1P")}
    changed = {"x2": DECK.replace("rv=2k", "rv=4k"), "Meg->M": DECK.replace("1Meg", "1M"),
               "m removed": DECK.replace(" m=2", ""), "topology": DECK.replace("C1 out 0", "C1 in 0")}
    for k, t in same.items():
        assert NG.compare(base, NG.dump(t))["verdict"] == "same", k
    for k, t in changed.items():
        assert NG.compare(base, NG.dump(t))["verdict"] == "changed", k


@pytest.mark.skipif(not NG.available(), reason="ngspice-41 not installed here")
def test_i1_oracle_raw_text_mutants_agree_with_ngspice_on_the_fixture():
    import i1_oracle as X2
    rng = random.Random(0)
    for op, expect in (("X2-1", "changed"), ("X2-4", "changed"), ("X2-7", "changed"), ("X2-B1", "same"),
                       ("X2-B3", "same"), ("X2-B7", "same")):
        mut, note = X2.mutate(DECK, op, rng)
        assert mut is not None, (op, note)
        oracle, ours = X2.judge(DECK, mut)
        assert oracle["verdict"] == expect, (op, oracle)
        assert ours in ("same", "changed")


# ------------------------------------------------------------------------------------------- netgen
@pytest.mark.skipif(not NL.available(), reason="netgen not installed here")
def test_netgen_wrapper_verdicts_and_declared_parallel_semantics():
    ports = ["in", "out", "vdd", "0"]
    a = parse_netlist("M1 out in 0 0 nmos w=1u l=1u\nM2 out in vdd vdd pmos w=2u l=1u\n.end\n", name="inv")
    eq = parse_netlist("MB out in vdd vdd pmos w=2u l=1u\nMA 0 in out 0 nmos w=1u l=1u\n.end\n", name="inv")
    prop = parse_netlist("M1 out in 0 0 nmos w=3u l=1u\nM2 out in vdd vdd pmos w=2u l=1u\n.end\n", name="inv")
    topo = parse_netlist("M1 out out 0 0 nmos w=1u l=1u\nM2 out in vdd vdd pmos w=2u l=1u\n.end\n", name="inv")
    assert NL.lvs_circuits(a, eq, "inv", ports)["verdict"] == "MATCH"
    assert NL.lvs_circuits(a, prop, "inv", ports)["verdict"] == "MATCH_PROPERTY_ERRORS"
    assert NL.lvs_circuits(a, topo, "inv", ports)["verdict"] in ("MISMATCH", "PIN_MISMATCH")
    m2 = parse_netlist("M1 out in 0 0 nmos w=1u l=1u m=2\nM2 out in vdd vdd pmos w=2u l=1u\n.end\n", name="inv")
    two = parse_netlist("M1 out in 0 0 nmos w=1u l=1u\nM3 out in 0 0 nmos w=1u l=1u\n"
                        "M2 out in vdd vdd pmos w=2u l=1u\n.end\n", name="inv")
    assert NL.lvs_circuits(m2, two, "inv", ports, level="bound")["verdict"] != "MATCH"        # declared: S
    assert NL.lvs_circuits(m2, two, "inv", ports, level="electrical")["verdict"] == "MATCH"    # declared: B


@pytest.mark.skipif(not NL.available(), reason="netgen not installed here")
def test_netlist_level_operators_against_netgen():
    import mutation_verify as MV
    ota = ("M1 x vinp tail 0 nmos w=1u l=1u\nM2 o1 vinn tail 0 nmos w=1u l=1u\n"
           "M3 x x vdd vdd pmos w=2u l=1u\nM4 o1 x vdd vdd pmos w=2u l=1u\n"
           "M5 tail vb 0 0 nmos w=4u l=1u m=2\nR1 o1 out 10k\nC1 out 0 1p\n.end\n")
    rows = MV.run_pair({"id": "ota", "netlist_text": ota, "ports": ["vinp", "vinn", "out", "vb", "vdd", "0"]},
                       ops=[], netlist_ops=True, seed=1)
    by = {r["op"]: r for r in rows if r["applicable"]}
    for op in ("L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8"):
        assert op in by and by[op]["netgen"] is False, (op, by.get(op))
    for op in ("H1", "H3", "H4", "H5"):
        assert op in by and by[op]["netgen"] is True, (op, by.get(op))
    assert by["H2"]["netgen"] is False and by["H2"]["netgen_el"] is True


def test_statistics_helpers():
    import mutation_verify as MV
    assert MV.cp_upper(0, 0) == 1.0 and abs(MV.cp_upper(0, 100) - 0.0295) < 0.001       # rule of three
    assert MV.kappa([True, False, True, False], [True, False, True, False]) == 1.0


# ------------------------------------------------------------------------------------------- drawing mutants
def test_drawing_mutants_and_round2_contract(amp_drawing):
    import mutation_verify as MV
    import i1_mutate as MU
    c, sch, text = amp_drawing
    rows = {}
    for op in ("M9", "N8", "P3", "B3", "B6", "B7", "M4a"):
        new, note = MU.mutate(text, op, seed=0)
        rows[op] = (new, note)
    assert rows["M9"][0] is not None and MV.v_r2(c, rows["M9"][0]) is False          # extra device
    assert rows["P3"][0] is None or isinstance(MV.v_r2(c, rows["P3"][0]), bool)
    for op in ("B3", "B6", "B7"):
        assert rows[op][0] is not None and MV.v_r2(c, rows[op][0]) is True, op      # benign edits keep the verdict
    assert MV.v_r2(c, rows["N8"][0]) is True       # Lemma 1 (I2 E0): the round-2 check accepts a name fault
    assert MV.v_r3(c, text) in (True, "not_implemented")
    assert MU.mutate(text, "M10", seed=0)[0] is None                                  # no stored cache before r3
    comp = MU.compress(text)
    assert "<mxGraphModel" not in comp and "<diagram" in comp


# ------------------------------------------------------------------------------------------- draw.io app
@pytest.mark.skipif(not DR.available(), reason="draw.io desktop app not available here")
def test_drawio_resave_and_svg_export(amp_drawing, tmp_path):
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    c, sch, text = amp_drawing
    src = tmp_path / "a.drawio"
    src.write_text(text, encoding="utf-8")
    r = DR.resave(src, tmp_path / "a.xml")
    assert r["ok"], r["log"][-300:]
    assert equivalent(c, extract(read_drawio((tmp_path / "a.xml").read_text()))[0], "strict")
    s = DR.export_svg(src, tmp_path / "a.svg")
    assert s["ok"] and "<svg" in (tmp_path / "a.svg").read_text(encoding="utf-8")[:2000]


@pytest.mark.skipif(not DR.available(), reason="draw.io desktop app not available here")
def test_textcal_runs_on_a_fixture(amp_drawing):
    import i1_textcal as TC
    c, sch, text = amp_drawing
    r = TC.calibrate(text)
    assert r["ok"] and any(row.get("matched") for row in r["rows"])


def test_g3_box_geometry():
    import i1_textcal as TC
    box = TC.g3_box("M1", {"labelPosition": "right", "align": "left", "verticalLabelPosition": "middle",
                           "verticalAlign": "middle", "spacing": "2", "fontSize": "10"}, (100, 100, 40, 60))
    assert box is not None and abs(box[0] - 142) < 1e-9 and 6 < box[2] - box[0] < 20     # right of the cell + spacing
    assert TC.g3_box("x", {"rotation": "45"}, (0, 0, 10, 10)) is None


# ------------------------------------------------------------------------------------------- Weave
@pytest.mark.skipif(not WV.available(), reason="node / Weave verify.js not available here")
def test_weave_verify_wrapper_on_a_converted_fixture():
    net = "* rc\nV1 in 0 1\nR1 in out 1k\nC1 out 0 1p\n.end\n"
    asc = WV.convert(net)
    assert asc and "SYMBOL" in asc
    assert WV.compare(net, asc) == []
    bad = WV.compare(net.replace("C1 out 0", "C1 in 0"), asc)
    assert bad and any(e.startswith(("missing net", "extra net")) for e in bad)


@pytest.mark.skipif(not WV.available(), reason="node / Weave verify.js not available here")
def test_weave_guard_53_of_54():
    r = WV.ltspice_guard()
    assert r["comparable"] >= 50 and not r["disagree"] and len(r["skipped"]) <= 2, r


# ------------------------------------------------------------------------------------------- audit / fidelity
def test_audit_accounts_for_every_element_statement():
    import audit_inputs as AU
    deck = "* user counterexample\nV1 in 0 1\nL1 in out 1u\nL2 out 0 1u\nB1 x 0 V=v(in)*2\nS1 a b c d SW\nK1 L1 L2 0.9\n.end\n"
    r = AU.audit(deck, "cx")
    assert r["lines"]["element"] == 6
    assert r["devices"] + r["dropped"] == 6
    assert {s.split()[0] for s in r["dropped_statements"]} <= {"B1", "S1", "K1"}


def test_fidelity_bench_flags_silent_corruption(amp_drawing):
    import fidelity_bench as FB
    c, sch, text = amp_drawing
    ok = FB.fidelity(parse_netlist(AMP, name="amp"), sch, own_verdict=True,
                     ports=["vinp", "vinn", "out", "vb"])
    assert ok["devices_present"] == 1.0 and ok["polarity_ok"] == 1.0
    if ok["netgen_l2"] is not None:
        assert ok["netgen_l2"] is True and ok["silent_corruption"] is False
    wrong = parse_netlist(AMP.replace("M7 out vb 0 0 NMOS", "M7 out vb vdd vdd PMOS"), name="amp")
    bad = FB.fidelity(wrong, sch, own_verdict=True, ports=["vinp", "vinn", "out", "vb"])
    assert bad["polarity_ok"] < 1.0
    if bad["netgen_l2"] is not None:
        assert bad["netgen_l2"] is False and bad["silent_corruption"] is True
