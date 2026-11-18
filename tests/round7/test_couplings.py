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
    # every K card is kept (review finding: malformed cards were dropped on both sides); what is wrong is recorded
    k = parse_coupling("K1 L1 0.5")
    assert k == Coupling("K1", ("L1",), "0.5") and "1 inductor reference" in k.problem
    assert parse_coupling("K2 L9 X1.LP 0.5") == Coupling("K2", ("L9", "X1.LP"), "0.5")      # hierarchical reference
    assert parse_coupling("K1 L1 L2 Lk") == Coupling("K1", ("L1", "L2"), "Lk")               # a bare parameter
    assert parse_coupling("K9 L1,L2 1") == Coupling("K9", ("L1,L2",), "1")
    assert parse_coupling("K1 mutual_inductor coupling=0.9 ind1=L1 ind2=L2") == Coupling("K1", ("L1", "L2"), "0.9")
    assert parse_coupling("R1 a b 1k") is None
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


# ============================================================================================ review fixes (malformed K)
NOK = """* no K card
L1 vdd a 1n
M1 a in 0 0 nmos
L2 out b 1n
R1 b 0 1k
R2 a out 1k
.end
"""


def _draft(s, v0, extra, tag, keep_k=True):
    sch = Path(v0.sch).read_text()
    if not keep_k:
        sch = "".join(ln for ln in sch.splitlines(True) if "n2s_k.sym" not in ln)
    p = Path(v0.dir) / f"{tag}.sch"
    p.write_text(sch + extra + "\n")
    return s.from_sch(p, tag=tag, parent=None, source="llm")


@needs_xschem
@pytest.mark.parametrize("attrs,kind,needle", [
    ('name=K9 inductors="L1 R1" value=0.5', "malformed_coupling", "R1 is a res device, not an inductor"),
    ('name=K9 inductors="L1" value=0.5', "malformed_coupling", "1 inductor reference"),
    ('name=K9 inductors="L1 L2" value=""', "malformed_coupling", "no coefficient"),
    ('name=K9 inductors=L1,L2 value=1', "malformed_coupling", "L1,L2 is not a device of this scope"),
    ('name=K9 inductors="L1 L2" value=0.5', "extra_coupling", "K9 is in the drawing but not in the source"),
])
def test_drawn_malformed_coupling_is_never_dropped(tmp_path, attrs, kind, needle):
    """Review finding: a drawn K card that parse_coupling could not read was skipped on the drawing's side, so a
    drawing that adds an invalid card was delivered name-bound exact and isomorphic."""
    from n2s.studio.session import Session

    s = Session(NOK, tmp_path / "job", "d", render=False)
    v0 = s.from_plan({}, tag="rules")
    assert v0.deliverable, v0.checks
    v = _draft(s, v0, "C {n2s_k.sym} 0 -300 0 0 {%s}" % attrs, "draft")
    assert not v.deliverable and v.checks["named_ok"] is False and v.checks["iso"] is False
    assert any(needle in d for d in v.checks["diffs"]), v.checks["diffs"]
    drawn = X.xschem_circuit(v.sch, extra_dirs=[v.dir])
    nr = V.compare_named(s.circuit, drawn)
    assert [x.kind for x in nr.diffs] == [kind]
    assert all(x.kind in V.DIFF_KINDS for x in nr.diffs)


@needs_xschem
def test_drawn_second_card_of_a_deck_name_is_reported(tmp_path):
    from n2s.studio.session import Session

    s = Session(NOK.replace(".end", "K1 L1 L2 0.9\n.end"), tmp_path / "job", "d", render=False)
    v0 = s.from_plan({}, tag="rules")
    assert v0.deliverable and v0.checks["couplings_added"] == ["K1"]
    v = _draft(s, v0, 'C {n2s_k.sym} 0 -300 0 0 {name=K1 inductors="L1 R1"}', "dup")
    assert not v.deliverable
    assert v.checks["diffs"] == ["K1 is drawn more than once: this one (couples L1 R1, k=1) is not in the source"]
    # the contradicting card alone (the deck's card left out): a mismatch, not "missing in the drawing"
    v = _draft(s, v0, 'C {n2s_k.sym} 0 -300 0 0 {name=K1 inductors="L1 R1" value=0.9}', "only", keep_k=False)
    assert not v.deliverable and v.checks["diffs"] == ["K1 couples L1 R1 in the drawing, L1 L2 in the source"]
    assert "couplings_added" not in v.checks
    # the deck's card drawn without a coefficient
    v = _draft(s, v0, 'C {n2s_k.sym} 0 -300 0 0 {name=K1 inductors="L1 L2" value=""}', "noval", keep_k=False)
    assert v.checks["diffs"] == ["K1: coefficient 0.9 in the source is drawn without a coefficient"]


HIER_K = """* top-level K card with a hierarchical reference
.subckt tri a b c
La a 0 1n
Lb b 0 1n
LC c 0 1n
Ktri La Lb Lc 0.5
.ends tri
X1 n1 n2 n3 tri
Lt n1 0 1n
R1 n2 n3 1k
R2 n3 0 1k
Kx Lt X1.La 0.3
.end
"""


@needs_xschem
def test_unrecognised_deck_cards_are_kept_and_compared(tmp_path):
    """Review finding (deck side): K cards in forms the parser did not know were removed from the deck and the
    drawing alike, so a drawing that lost them passed. Now every card is kept, carried into the drawing verbatim
    and compared; a drawn top-level copy of a cell's coupling is reported."""
    from n2s.studio.session import Session

    c = load_design(HIER_K, "h", flatten=False)
    assert [k.card() for k in c.couplings] == ["Kx Lt X1.La 0.3"] and "X1.La" in c.couplings[0].problem
    s = Session(HIER_K, tmp_path / "hier", "h", render=False)
    v0 = s.from_plan({}, tag="rules")
    assert v0.deliverable, v0.checks
    assert v0.checks["couplings_added"] == ["Kx", "tri/Ktri"]
    lines = [ln.strip() for ln in X.netlist_xschem(v0.sch, extra_dirs=[v0.dir]).splitlines()]
    assert "Kx Lt X1.La 0.3" in lines and "Ktri La Lb Lc 0.5" in lines
    bare = _draft(s, v0, "", "bare", keep_k=False)          # the top-level card left out: completed, not dropped
    assert bare.deliverable and bare.checks["couplings_added"] == ["Kx", "tri/Ktri"]
    v = _draft(s, v0, 'C {n2s_k.sym} 0 -300 0 0 {name=X1.Ktri inductors="X1.La X1.Lb X1.LC" value=0.5}', "top")
    assert not v.deliverable and any("KX1.Ktri is drawn more than once" in d for d in v.checks["diffs"])
    for deck, card in [("K1 L1 L2 Lk", "K1 L1 L2 Lk"), ("K1 L1 L2", "K1 L1 L2"),
                       ("K1 mutual_inductor coupling=0.9 ind1=L1 ind2=L2", "K1 L1 L2 0.9")]:
        text = "L1 a 0 1n\nL2 b 0 1n\nR1 a b 1k\nR2 b 0 1k\n" + deck + "\n.end\n"
        s = Session(text, tmp_path / f"k{len(card)}", "k", render=False)
        assert [k.card() for k in s.circuit.couplings] == [card]
        v0 = s.from_plan({}, tag="rules")
        assert v0.deliverable, (deck, v0.checks)
        assert card in [ln.strip() for ln in X.netlist_xschem(v0.sch, extra_dirs=[v0.dir]).splitlines()]
        bare = _draft(s, v0, "", "bare", keep_k=False)
        assert bare.deliverable and bare.checks["couplings_added"] == ["K1"]


def test_check_couplings_settles_a_missing_coefficient():
    c = parse_netlist("L1 a 0 1n\nL2 b 0 1n\nR1 a b 1k\nK1 L1 L2\nK2 L1 R1 0.5\nK3 L1 L2 Lk\n.end\n", "c")
    got = {k.name: (k.inductors, k.value, k.problem) for k in c.couplings}
    assert got["K1"] == (("L1", "L2"), "", "no coefficient")
    assert got["K2"][2] == "R1 is a res device, not an inductor"
    assert got["K3"] == (("L1", "L2"), "Lk", "")


def test_to_spice_spells_coupling_references_like_the_devices():
    """Review finding: a flattened circuit's K card pointed at `X1.LP` while the device was written `LX1.LP`."""
    deck = ".subckt xf p1 p2 s1 s2\nLP p1 p2 1n\nLS s1 s2 1n\nK1 LP LS 1\n.ends xf\nX1 a 0 b 0 xf\nR1 a b 1k\n.end\n"
    f = flatten_circuit(parse_netlist(deck, "t"))
    text = f.to_spice()
    assert "LX1.LP a 0 1n" in text and "KX1.K1 LX1.LP LX1.LS 1" in text
    back = parse_netlist(text, "r")
    assert [k.problem for k in back.couplings] == [""]
    assert V.compare_named(f, back).ok and V.iso(f, back).exact is True


def test_coupling_coefficient_keeps_its_delimiters():
    """Review finding: values_equal strips outer braces / quotes, so a bare `kk` passed for `{kk}`."""
    assert not V.coupling_values_equal("{kk}", "kk")
    assert not V.coupling_values_equal("'k*0.5'", "{k*0.5}")
    assert V.coupling_values_equal("{ k * 0.5 }", "{K*0.5}")
    assert V.coupling_values_equal("0.5", "500m") and V.coupling_values_equal("{0.5}", "0.5")
    src = parse_netlist("L1 a 0 1n\nL2 b 0 1n\nK1 L1 L2 {kk}\n.end\n", "s")
    d = copy.deepcopy(src)
    d.couplings[0].value = "kk"
    assert [str(x) for x in V.compare_named(src, d).diffs] == ["K1: coefficient {kk} in the source is drawn as kk"]


# ---- annotation placement (review finding: kept annotations could sit over the drawing)
def test_misplaced_annotation_is_moved_below_the_drawing(flat_drawing):
    c, dr = flat_drawing
    x0, y0, x1, y1 = dr.bounds()
    d2 = copy.deepcopy(dr)
    d2.couplings = [DCoupling("K12", ["L1", "L2"], "{k}", (x0 + x1) / 2, (y0 + y1) / 2),      # over the devices
                    DCoupling("K123", ["L1", "L2", "L3"], "0.9", x0, y1 + 200.0)]          # clear of the drawing
    assert [k.name for k in X.misplaced_couplings(d2)] == ["K12"]
    allk, added = X.completed_couplings(d2, c)
    assert added == []
    got = {k.name: k for k in allk}
    assert (got["K123"].x, got["K123"].y) == (x0, y1 + 200.0)                               # kept where drawn
    b = X.coupling_box(got["K12"])
    assert b[1] > y1 and got["K12"].y >= y1 + X.COUPLING_MARGIN and got["K12"].inductors == ["L1", "L2"]
    assert X.misplaced_couplings(Drawing("empty")) == []
    # the writer's own column is never moved again (a re-read version keeps its annotations)
    d3 = copy.deepcopy(dr)
    d3.couplings = X.completed_couplings(dr, c)[0]
    assert X.misplaced_couplings(d3) == [] and X.completed_couplings(d3, c) == (d3.couplings, [])


@needs_xschem
def test_session_moves_a_drafted_annotation_off_the_drawing(tmp_path):
    from n2s.studio.session import Session

    s = Session(FLAT, tmp_path / "job", "flat", render=False)
    v0 = s.from_plan({}, tag="rules")
    back = X.read_xschem(v0.sch)
    x0, y0, x1, y1 = back.bounds()
    sch = "".join(ln for ln in Path(v0.sch).read_text().splitlines(True) if "n2s_k.sym" not in ln)
    p = Path(v0.dir) / "over.sch"
    p.write_text(sch + 'C {n2s_k.sym} %d %d 0 0 {name=K12 inductors="L1 L2" value=\\{k\\}}\n'
                 % (round((x0 + x1) / 20) * 10, round((y0 + y1) / 20) * 10))
    v = s.from_sch(p, tag="over", parent=None, source="llm")
    assert v.deliverable, v.checks
    assert v.checks["couplings_moved"] == ["K12"] and v.checks["couplings_added"] == ["K123"]
    assert "coupling annotations moved below the drawing: K12" in v.note
    got = X.read_xschem(v.sch)
    assert all(k.y >= got.bounds()[3] + X.COUPLING_MARGIN for k in got.couplings)


def test_svg_renderer_draws_couplings(flat_drawing):
    from n2s.io.render import drawing_to_svg

    c, dr = flat_drawing
    d2 = copy.deepcopy(dr)
    d2.couplings = X.completed_couplings(dr, c)[0]
    svg = drawing_to_svg(d2)
    assert "K12 L1 L2 k={k}" in svg and "K123 L1 L2 L3 k=0.9" in svg
    assert "K12" not in drawing_to_svg(dr)


# ---- brief: cell coefficients resolved per instance (review finding: ct_inductor k=0 was called coupled)
CT = """\
.subckt ct_inductor n1 n2 n3 params: l1=1n l2=1n k=0
L1 n1 n3 {l1}
L2 n3 n2 {l2}
K12 L1 L2 {k}
.ends ct_inductor
.subckt tc a b c params: k=0.5
La a c 1n
Lb c b 1n
Kab La Lb {k}
.ends tc
XL1 i1 i2 VDD ct_inductor l1=1n l2=1n k=0
XL2 q1 q2 VDD ct_inductor l1=1n l2=1n k=0
XT1 i1 q1 VDD tc k=0.3
XT2 i2 q2 VDD tc
R1 i1 q1 1k
.end
"""


def test_brief_resolves_cell_coefficients_per_instance():
    from n2s.studio.brief import brief

    text = brief(parse_netlist(CT, "ct"))
    assert ("coupled windings in cell ct_inductor: L1 and L2 not magnetically coupled: K12 k={k} = 0 in the "
            "definition and in every instance (XL1, XL2)") in text
    assert "coupled windings in cell tc: La and Lb coupled (Kab k={k}; per instance: XT1 0.3, XT2 0.5)" in text
    text = brief(parse_netlist(CT.replace("params: l1=1n l2=1n k=0", "params: l1=1n l2=1n k=1"), "ct"))
    assert "K12 k={k} = 0 in every instance (XL1, XL2)" in text
