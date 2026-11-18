"""Round 7: mutual inductance (SPICE K cards) end to end - parsing per scope, flattening, the drawing IR, the xschem
annotation symbol (writer completion, reader, xschem's own netlist), the name-bound and anonymous comparisons, the
session's completion of drafts that lack a coupling, the brief and the drafting prompts.

The xschem tests are skipped when xschem is not installed.
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import verify as V  # noqa: E402
from n2s.bench7 import load_design  # noqa: E402
from n2s.drawing import DCoupling, Drawing  # noqa: E402
from n2s.io import xschem as X  # noqa: E402
from n2s.netlist import Coupling, coupling_groups, flatten_circuit, parse_coupling, parse_netlist  # noqa: E402

HAS_XSCHEM = X.find_xschem() is not None
needs_xschem = pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")

DECK = """\
* transformer-coupled test cell
.subckt xfmr p1 p2 s1 s2 params: k=1
LP p1 p2 1n
LS s1 s2 1n
K1 LP ls {k}
.ends xfmr
.subckt dut in out vdd vss
L1 vdd a 1n
M1 a in vss vss nmos
L2 out b 1n
L3 out c 1n
R1 b vss 1k
R2 c vss 1k
K12 L1 L2 {k}
K13 l1 L3 0.5
X1 a vss out vss xfmr k=1
.ends dut
.end
"""

FLAT = """\
L1 vdd a 1n
M1 a in 0 0 nmos
L2 out b 1n
L3 out c 1n
R1 b 0 1k
R2 c 0 1k
K12 L1 L2 {k}
K123 L1 L2 L3 0.9
.end
"""


@pytest.fixture(autouse=True)
def _no_display(monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)


def _cards(ks):
    return sorted(k.card() for k in ks)


# ============================================================================================ parsing
def test_parse_couplings_per_scope():
    c = load_design(DECK, "dut", flatten=False)
    assert c.name == "dut"
    assert [(k.name, k.inductors, k.value) for k in c.couplings] == [("K12", ("L1", "L2"), "{k}"),
                                                                     ("K13", ("l1", "L3"), "0.5")]
    assert [(k.name, k.inductors, k.value) for k in c.subckts["xfmr"].couplings] == [("K1", ("LP", "ls"), "{k}")]
    assert not any(d.name.upper().startswith("K") for d in c.devices)        # a coupling is not a device
    assert len(c.devices) == 7


def test_parse_coupling_forms():
    k = parse_coupling("K1 L1 L2 L3   { k * 2 }")
    assert k == Coupling("K1", ("L1", "L2", "L3"), "{ k * 2 }")            # 2+ inductors, value verbatim
    assert parse_coupling("k L2A L2B 1") == Coupling("k", ("L2A", "L2B"), "1")
    assert parse_coupling("K1 L1 0.5") is None                               # one inductor: not a coupling
    assert parse_coupling("K1 L1 L2") is None                                # no coefficient
    c = parse_netlist(FLAT, "flat")
    assert _cards(c.couplings) == ["K12 L1 L2 {k}", "K123 L1 L2 L3 0.9"]
    assert "K123 L1 L2 L3 0.9" in c.to_spice()


def test_flatten_renames_coupled_inductors():
    c = load_design(DECK, "dut", flatten=False)
    f = flatten_circuit(c)
    names = {d.name for d in f.devices}
    assert {"X1.LP", "X1.LS"} <= names
    got = {k.name: (k.inductors, k.value) for k in f.couplings}
    # the definition's coupling is renamed like its devices, references spelled like the devices (ls -> LS)
    assert got["X1.K1"] == (("X1.LP", "X1.LS"), "{k}")
    assert got["K12"] == (("L1", "L2"), "{k}") and got["K13"] == (("L1", "L3"), "0.5")


def test_coupling_groups():
    ks = [Coupling("KTF3", ("Lp1a", "Ls"), "1"), Coupling("KTF1", ("Lb1", "Lb3"), "1"),
          Coupling("KTF4", ("Lp1b", "ls"), "1"), Coupling("KTF5", ("Lp2", "Ls"), "1")]
    g = coupling_groups(ks)
    assert [(m, [k.name for k in kk]) for m, kk in g] == [(["Lp1a", "Lp1b", "Lp2", "Ls"], ["KTF3", "KTF4", "KTF5"]),
                                                          (["Lb1", "Lb3"], ["KTF1"])]


# ============================================================================================ drawing IR
def test_drawing_ir_couplings_roundtrip():
    dr = Drawing("x")
    assert "couplings" not in dr.to_dict()               # drawings without couplings serialise as before
    dr.couplings.append(DCoupling("K12", ["L1", "L2"], "{k}", 10.0, 200.0))
    back = Drawing.from_json(dr.to_json())
    assert back.couplings == dr.couplings
    assert back.to_circuit().couplings == [Coupling("K12", ("L1", "L2"), "{k}")]


# ============================================================================================ verification
def _drawn():
    return copy.deepcopy(load_design(DECK, "dut", flatten=False))


def test_compare_named_couplings_equal_and_case_insensitive():
    src = load_design(DECK, "dut", flatten=False)
    assert V.compare_named(src, _drawn()).ok
    d = _drawn()
    d.couplings = [Coupling("k12", ("l2", "l1"), "{K}"), Coupling("K13", ("L3", "L1"), "500m")]
    nr = V.compare_named(src, d)
    assert nr.ok, [str(x) for x in nr.diffs]             # names, sets and values compare like SPICE
    assert nr.counts["couplings"] == 3                    # flattened top: K12, K13, X1.K1


def test_compare_named_coupling_diffs():
    src = load_design(DECK, "dut", flatten=False)
    d = _drawn()
    d.couplings = [Coupling("K13", ("L1", "L2"), "0.7"), Coupling("K99", ("L2", "L3"), "1")]
    nr = V.compare_named(src, d)
    msgs = sorted(str(x) for x in nr.diffs)
    assert not nr.ok
    assert "K12 is missing in the drawing (couples L1 L2, k={k})" in msgs
    assert "K13 couples L1 L2 in the drawing, L1 L3 in the source" in msgs   # references spelled as devices
    assert "K13: coefficient 0.5 in the source is drawn as 0.7" in msgs
    assert "K99 is in the drawing but not in the source (couples L2 L3)" in msgs
    kinds = {x.kind for x in nr.diffs}
    assert kinds == {"missing_coupling", "coupling_mismatch", "extra_coupling"}
    assert all(b.startswith("coupling:") for x in nr.diffs for b in x.blame())
    assert all(x.kind in V.DIFF_KINDS for x in nr.diffs)


def test_compare_named_definition_coupling():
    src = load_design(DECK, "dut", flatten=False)
    d = _drawn()
    d.subckts["xfmr"].couplings = []
    nr = V.compare_named(src, d)
    msgs = sorted(str(x) for x in nr.diffs)
    assert "[xfmr] K1 is missing in the drawing (couples LP ls, k={k})" in msgs   # the definition, by name
    assert "X1.K1 is missing in the drawing (couples X1.LP X1.LS, k={k})" in msgs  # and the flattened top


def test_iso_couplings():
    src = load_design(DECK, "dut", flatten=False)
    ok = V.iso(src, _drawn())
    assert ok.exact is True
    assert set(ok.mapping["couplings"]) == {"K12", "K13", "X1.K1"}
    d = _drawn()
    d.couplings = d.couplings[:1]                         # a lost coupling
    assert V.iso(src, d).exact is False
    d = _drawn()
    d.couplings = [Coupling("K12", ("L1", "L2"), "1"), Coupling("K13", ("L1", "L2"), "1")]   # re-attached
    assert V.iso(src, d).exact is False
    d = _drawn()
    d.couplings = [Coupling("K12", ("L1", "L2"), "1"), Coupling("K13", ("L1", "L9"), "1")]   # dangling reference
    assert V.iso(src, d).exact is False


# ============================================================================================ xschem writer / reader
@pytest.fixture(scope="module")
def flat_drawing():
    from n2s.engine7 import realize_plan
    c = parse_netlist(FLAT, "flat")
    return c, realize_plan(c, {}, time_limit=5.0).drawing


def test_writer_completes_couplings_below_the_drawing(flat_drawing, tmp_path):
    c, dr = flat_drawing
    assert dr.couplings == []
    _w, recs = X.drawing_to_records(dr, c)
    ks = [r for r in recs if r.sym == X.COUPLING_SYM]
    assert [(r.props["name"], r.props["inductors"], r.props["value"]) for r in ks] == \
        [("K12", "L1 L2", "{k}"), ("K123", "L1 L2 L3", "0.9")]
    x0, _y0, _x1, y1 = dr.bounds()
    assert all(r.y >= y1 + X.COUPLING_MARGIN - 1e-9 and r.x <= x0 and r.x % 10 == 0 and r.y % 10 == 0 for r in ks)
    assert ks[1].y - ks[0].y == X.COUPLING_PITCH
    text = X.to_sch_text(dr, c)
    assert "C {n2s_k.sym}" in text and r"value=\{k\}" in text and 'inductors="L1 L2 L3"' in text
    p = X.write_xschem(dr, tmp_path / "flat.sch", circuit=c)
    assert not (tmp_path / X.COUPLING_SYM).exists()       # shipped in the house library
    back = X.read_xschem(p)
    assert [(k.name, k.inductors, k.value) for k in back.couplings] == \
        [("K12", ["L1", "L2"], "{k}"), ("K123", ["L1", "L2", "L3"], "0.9")]
    assert set(back.devices) == set(dr.devices)            # no device for an annotation
    assert _cards(X.drawing_circuit(back).couplings) == _cards(c.couplings)
    assert X.completed_couplings(back, c)[1] == []          # nothing left to add


def test_writer_keeps_a_contradicting_drawn_coupling(flat_drawing):
    c, dr = flat_drawing
    d2 = copy.deepcopy(dr)
    d2.couplings.append(DCoupling("k12", ["L1", "L3"], "0.3", 0.0, -200.0))
    allk, added = X.completed_couplings(d2, c)
    assert added == ["K123"]                               # K12 is drawn (case-insensitive): never overwritten
    assert [(k.name, k.inductors, k.value) for k in allk][0] == ("k12", ["L1", "L3"], "0.3")


def test_house_library_has_the_coupling_symbol():
    assert (X.HOUSE_DIR / X.COUPLING_SYM).is_file()
    assert X.house_library_up_to_date() == []
    sd = X.parse_sym((X.HOUSE_DIR / X.COUPLING_SYM).read_text(), X.COUPLING_SYM)
    assert sd.type == "coupler" and not sd.pins and sd.props["format"] == "@name @inductors @value"


@needs_xschem
def test_xschem_netlists_the_coupling_lines(flat_drawing, tmp_path):
    c, dr = flat_drawing
    p = X.write_xschem(dr, tmp_path / "flat.sch", circuit=c)
    text = X.netlist_xschem(p)
    lines = [ln.strip() for ln in text.splitlines()]
    assert "K12 L1 L2 {k}" in lines and "K123 L1 L2 L3 0.9" in lines   # name, inductors, value; braces survive
    assert X.roundtrip_xschem(p)["identical"]              # xschem's save is byte-identical
    got = X.parse_xschem_netlist(text)
    assert _cards(got.couplings) == _cards(c.couplings)
    nr = V.compare_named(c, got)
    assert nr.ok, [str(x) for x in nr.diffs]
    assert V.iso(c, got).exact is True


@needs_xschem
def test_stock_k_symbol_is_read(flat_drawing, tmp_path):
    c, dr = flat_drawing
    body = X.to_sch_text(dr, None)                         # no completion without a circuit
    assert X.COUPLING_SYM not in body
    p = tmp_path / "stock.sch"
    p.write_text(body + "C {k.sym} 0 400 0 0 {name=K12 L1=L1 L2=L2 K=0.9}\n")
    back = X.read_xschem(p)
    assert [(k.name, k.inductors, k.value) for k in back.couplings] == [("K12", ["L1", "L2"], "0.9")]
    assert "K12 L1 L2 0.9" in [ln.strip() for ln in X.netlist_xschem(p).splitlines()]


# ============================================================================================ session
@needs_xschem
def test_session_engine_and_draft_completion(tmp_path):
    from n2s.studio.session import Session

    s = Session(DECK, tmp_path / "job", "dut", render=False)
    v0 = s.from_plan({}, tag="rules")
    assert v0.deliverable, v0.checks
    assert v0.checks["couplings_added"] == ["K12", "K13", "xfmr/K1"]
    sch = Path(v0.sch).read_text()
    assert sch.count("C {n2s_k.sym}") == 2
    assert "C {n2s_k.sym}" in (Path(v0.dir) / "xfmr.sch").read_text()
    # a draft without the annotations: the framework completes them and says so
    bare = Path(v0.dir) / "bare.sch"                      # next to the cell symbol xfmr.sym it instantiates
    bare.write_text("".join(ln for ln in sch.splitlines(True) if "n2s_k.sym" not in ln))
    v1 = s.from_sch(bare, tag="draft", parent=None, source="llm")
    assert v1.deliverable, v1.checks
    assert v1.checks["couplings_added"] == ["K12", "K13", "xfmr/K1"]
    assert "couplings added by the framework: K12, K13" in v1.note
    # a draft whose K12 contradicts the deck: kept, reported, not deliverable; only K13 is completed
    bad = Path(v0.dir) / "bad.sch"
    bad.write_text(bare.read_text() + 'C {n2s_k.sym} 0 -300 0 0 {name=K12 inductors="L1 L2" value=0.3}\n')
    v2 = s.from_sch(bad, tag="draft2", parent=None, source="llm")
    assert not v2.deliverable
    assert v2.checks["couplings_added"] == ["K13", "xfmr/K1"]
    assert any("K12: coefficient {k} in the source is drawn as 0.3" in d for d in v2.checks["diffs"])
    assert v2.checks["iso"] is True                        # anonymous structure is intact; the value is not
    # a draft whose K13 couples the wrong inductors fails the isomorphism too
    wrong = Path(v0.dir) / "wrong.sch"
    wrong.write_text(bare.read_text() + 'C {n2s_k.sym} 0 -300 0 0 {name=K13 inductors="L1 L2" value=0.5}\n')
    v3 = s.from_sch(wrong, tag="draft3", parent=None, source="llm")
    assert not v3.deliverable and v3.checks["iso"] is False
    assert any("K13 couples L1 L2 in the drawing, L1 L3 in the source" in d for d in v3.checks["diffs"])


# ============================================================================================ brief and prompts
def test_brief_reports_coupled_windings():
    from n2s.studio.brief import brief, brief_data, windings

    w = windings([Coupling("KTF3", ("Lp1a", "Ls"), "1"), Coupling("KTF4", ("Lp1b", "Ls"), "1"),
                  Coupling("KTF5", ("Lp2", "Ls"), "1")])
    assert w[0]["text"] == "Lp1a, Lp1b, Lp2 share winding Ls (KTF3, KTF4, KTF5; k=1)" and w[0]["hub"] == "Ls"
    c = load_design(DECK, "dut", flatten=False)
    text = brief(c)
    assert "coupled windings (mutual inductance, K cards; not wires): transformer: L2, L3 share winding L1 " \
        "(K12, K13; K12 k={k}, K13 k=0.5)" in text
    assert "coupled windings in cell xfmr: LP and LS coupled (K1; k={k})" in text
    d = brief_data(c)
    assert [x["name"] for x in d["facts"]["couplings"]] == ["K12", "K13"]
    tr = [s_ for s_ in d["structures"] if s_["type"] == "transformer"]
    assert tr and tr[-1] is d["structures"][-1] and tr[0]["confidence"] == "high"


def test_prompts_list_the_coupling_symbol_only_for_k_decks():
    from n2s.baselines.llm_direct7 import COUPLING_NOTE, instance_attributes, symbol_table

    c = load_design(DECK, "dut", flatten=False)
    plain = parse_netlist("R1 a b 1k\n.end\n", "p")
    assert symbol_table(plain) == symbol_table()           # unchanged for decks without K cards (prompt caches)
    assert COUPLING_NOTE not in symbol_table()
    t = symbol_table(c)
    assert t.endswith(COUPLING_NOTE) and "need not write them" in t
    a = instance_attributes(c)
    assert re.search(r"K12 \[couples L1, L2; optional.*\]: C \{n2s_k\.sym\} x y 0 0 "
                     r"\{name=K12 inductors=\"L1 L2\" value=\\\{k\\\}\}", a)
    assert "K12" not in instance_attributes(plain)
