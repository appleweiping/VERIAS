"""FE2 (WP-A) -- strict SPICE front end and IR behaviour (ROUND3_PLAN.md §2.2, §3.2 WP-A; I7 §4.1-4.5).

Unit tests of n2s.spice.{lexer,grammar,params,ledger} and n2s.netlist beyond the acceptance files listed in
tests/round3/ACCEPTANCE.md (WP-A row). They also pin the lead's decisions K1 (Device.path includes the device name,
hierarchy keyed by path tuples) and K3 (round-2 value types by default, Canon under profile='r3'), and the corrected
form of two acceptance assertions that conflict with §2.2 or contain a typo (see requests/FE2_to_WP0.md).

Run: PYTHONPATH=src python -m pytest -q tests/round3/test_FE2_frontend.py
"""
from __future__ import annotations

import re
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s import netlist as NL  # noqa: E402
from n2s.netlist import parse_netlist, flatten_circuit, topology_view  # noqa: E402
from n2s.spice import lexer as LX, params as PR  # noqa: E402
from n2s.spice.ledger import ROLES, TitleAmbiguityError, UnsupportedNetlistError  # noqa: E402


def _names(c):
    return {d.name for d in c.devices}


# ============================================================================================ A. lexer and ledger
def test_every_physical_line_has_one_owner_and_every_token_a_role():
    text = ("* title-less fragment\n\nR1 a b 1k ; inline\n* between\n+ tc1=0.1 $ trailing\nV1 a 0 DC 1\n"
            ".tran 1n 10n\n.control\nrun\n.endc\n.end\nafter the end\n\n")
    c = parse_netlist(text, "t")
    led = c.ledger
    n = len(text.splitlines())
    assert sorted(led.line_owner) == list(range(1, n + 1))
    assert led.complete and not led.coverage_errors
    for s in led.statements:
        for t in s.tokens:
            assert t.role in ROLES, (s.raw, t)
    r1 = c.device("R1")
    assert r1.params == {"value": "1k", "tc1": "0.1"}           # '+' line joined across the comment line


def test_continuation_comment_is_a_comment_token_not_a_parameter():
    c = parse_netlist("R1 a b\n+ 1k ; was r=2k before trim\n.end", "t")
    st = next(s for s in c.ledger.statements if s.cls == "element")
    roles = {t.text: t.role for t in st.tokens}
    assert roles["; was r=2k before trim"] == "comment" and roles["+"] == "continuation"
    assert c.device("R1").params == {"value": "1k"}


def test_backslash_continuation_joins_ports_and_parameters():
    c = parse_netlist(".subckt s a b \\\n c\nR1 a b 1k\nR2 b c 1k\n.ends\nX1 n1 n2 n3 s \\\n w=1\n.end", "t")
    assert c.subckts["s"].ports == ["a", "b", "c"]
    assert c.device("X1").params == {"w": "1"} and list(c.device("X1").pins.values()) == ["n1", "n2", "n3"]


def test_tokenizer_keeps_groups_whole_and_merges_spaced_assignments():
    toks = [t.text for t in LX.tokenize("M1 d g s b nch w = 1u l= 2u ad='a * b' as={c + d} x=V(o, p)", 1)]
    assert toks == ["M1", "d", "g", "s", "b", "nch", "w=1u", "l=2u", "ad='a * b'", "as={c + d}", "x=V(o, p)"]


def test_dollar_inside_a_token_is_rejected_in_strict_mode_and_named():
    with pytest.raises(UnsupportedNetlistError) as ei:
        parse_netlist("R1 a b 1k$x\n.end", "t")
    assert "R1" in str(ei.value) and "$" in str(ei.value)


def test_title_policies():
    t = "My amplifier\nR1 a 0 1k\n.end"
    assert parse_netlist(t, "t", title=True).title == "My amplifier"
    assert parse_netlist(t, "t", title="auto").title == "My amplifier"
    with pytest.raises(UnsupportedNetlistError):
        parse_netlist(t, "t")                                   # library default: line 1 must parse
    with pytest.raises(TitleAmbiguityError) as ei:
        parse_netlist("R0 x 0 1k\nR1 a 0 1k\n.end", "t", title="auto")
    assert "R0" in str(ei.value) and "title" in str(ei.value)
    c = parse_netlist("R0 x 0 1k\nR1 a 0 1k\n.end", "t", title="auto", strict=False)
    assert _names(c) == {"R0", "R1"}


def test_lenient_mode_keeps_the_rejections_in_the_ledger():
    c = parse_netlist("R1 a 0 1k\nO1 a 0 b 0 LOSSY\n.option foo=1\n.end", "t", strict=False)
    assert _names(c) == {"R1"} and c.ledger.complete is False
    rej = c.ledger.rejected()
    assert [s.lines[0] for s in rej] == [2, 3]
    assert "lossy transmission line" in rej[0].reason and "foo" in rej[1].reason
    assert c.ledger.summary()["rejected"] == 2


@pytest.mark.parametrize("line,why", [
    ("A1 a b XMOD", "XSPICE"), ("N1 a b 0 0 osdi", "OSDI"), ("E1 a 0 POLY(2) b 0 c 0 0 1 1", "POLY"),
    (".if (a)", "not supported"), (".data t", "not supported"), (".func f(x) {x}", "LTspice"),
    (".lib mylib", "section"), (".option scale=1u", "scale"), (".connect a b", "unknown directive"),
])
def test_mvp_rejections_name_the_statement(line, why):
    with pytest.raises(UnsupportedNetlistError) as ei:
        parse_netlist(f"R1 a 0 1k\n{line}\n.end", "t")
    assert ":2:" in str(ei.value) and why.lower() in str(ei.value).lower(), str(ei.value)


def test_ltspice_func_is_kept_verbatim_and_flags_the_circuit():
    c = parse_netlist(".func f(x) {x*2}\nR1 a 0 1k\n.end", "t", dialect="ltspice")
    assert "func" in c.requires and [s.cls for s in c.directives] == ["func"]


# ============================================================================================ B. elements
def test_spectre_instance_syntax_sets_the_statement_dialect():
    c = parse_netlist("M0 (d g s b) nmos4\nR1 (d s) resistor r=1M\nI5 (d g) TRANSMISSION_GATE\n", "ag")
    assert {d.name: d.dialect for d in c.devices} == {"M0": "spectre", "R1": "spectre", "I5": "spectre"}
    assert c.device("I5").kind == "subckt" and c.device("I5").letter == "X"
    c3 = parse_netlist("R1 (d s) resistor r=1M\n", "ag", profile="r3")
    assert c3.device("R1").params["r"].value == Decimal("1E+6")          # Spectre M = mega


def test_numbers_that_differ_between_simulators_are_rejected():
    with pytest.raises(UnsupportedNetlistError) as ei:
        parse_netlist("R1 a 0 4k7\n.end", "t")
    assert "4k7" in str(ei.value)
    c = parse_netlist("R1 a 0 4k7\n.end", "t", dialect="ltspice", profile="r3")
    assert c.device("R1").params["value"].value == Decimal("4700")


def test_model_is_an_identifier_never_a_number():
    c = parse_netlist("D1 a k 1N4148\nQ1 c b e 2N3904\n.end", "t")
    assert c.device("D1").model == "1N4148" and c.device("Q1").model == "2N3904"
    assert c.device("Q1").kind == "npn" and c.device("Q1").kind_source == "part_table"


def test_bjt_kind_from_the_model_card_and_heuristic_is_marked():
    c = parse_netlist(".model qx pnp\nQ1 c b e qx\nQ2 c b e weird\n.end", "t")
    assert (c.device("Q1").kind, c.device("Q1").kind_source) == ("pnp", "model_card")
    assert c.device("Q2").kind_source == "heuristic"


def test_references_are_typed_and_checked():
    c = parse_netlist("V1 a 0 1\nR1 a b 1k\nF1 b 0 V1 2\nL1 a 0 1u\nL2 b 0 1u\nK1 L1 L2 0.5\n"
                      "B1 c 0 I=I(V1)*V(a,b)\n.end", "t")
    assert c.device("F1").refs == {"ctrl": ("V1",)} and c.device("F1").params["ctrl"] == "V1"
    assert c.device("K1").refs["l"] == [("L1",), ("L2",)] and c.device("K1").pins == {}
    assert c.device("B1").refs == {"v_nodes": ["a", "b"], "i_branches": [("V1",)]}
    assert c.device("L1").oriented and c.device("L2").oriented and not c.device("R1").oriented
    assert c.device("V1").kind == "vsrc" and "K" in c.requires
    with pytest.raises(UnsupportedNetlistError) as ei:
        parse_netlist("V1 a 0 1\nR1 a b 1k\nF1 b 0 R1 2\n.end", "t")
    assert "not a voltage source" in str(ei.value)
    with pytest.raises(UnsupportedNetlistError):
        parse_netlist("L1 a 0 1u\nR1 a 0 1\nK1 L1 R1 0.5\n.end", "t")


def test_generic_boxes_are_exact_and_positional():
    c = parse_netlist("J1 d g s JMOD 2\nS1 a b c 0 SMOD off\nT1 a 0 b 0 Z0=50 TD=1n\nW1 a b V1 WMOD\nV1 c 0 1\n"
                      "R1 d 0 1\nR2 g 0 1\nR3 s 0 1\n.end", "t")
    j = c.device("J1")
    assert (j.kind, j.generic, j.letter, j.model, j.pins, j.pin_names, j.params) == \
        ("generic", True, "J", "JMOD", {"p0": "d", "p1": "g", "p2": "s"}, ("d", "g", "s"), {"area": "2"})
    assert c.device("W1").refs == {"ctrl": ("V1",)}
    assert c.device("T1").params == {"z0": "50", "td": "1n"}


def test_ic_and_nodeset_are_c1_statements_in_directives():
    deck = (".param rb=20k\n.model dmod d(is=1e-14 n=1.05)\n.temp 27\nV1 a 0 DC 1.8\nR1 a b {rb}\nD1 b 0 dmod\n"
            ".ic v(b)=0.5\n.nodeset v(a)=1\n.tran 1n 100n\n.end")
    c = parse_netlist(deck, "deck")
    assert [s.cls for s in c.directives] == ["ic", "nodeset", "analysis"]
    assert c.sim_context == {"temp": "27"} and c.models["dmod"].params_raw == {"is": "1e-14", "n": "1.05"}
    assert c.params["rb"].value == Decimal("20000")
    from n2s.semantics import ctx_items
    c1, c2 = ctx_items(c)
    assert sum(c1.values()) >= 4 and sum(c2.values()) >= 1


def test_pdk_x_cards_are_typed_and_keep_their_prefix():
    c = parse_netlist("XM1 d g s b sky130_fd_pr__nfet_01v8 L=0.15 W=1 nf=2 ad='int((nf+1)/2) * W/nf * 0.29'\n"
                      "XR1 a b sky130_fd_pr__res_xhigh_po_0p35 L=3.5\n.end", "t")
    m = c.device("XM1")
    assert (m.kind, m.kind_source, m.letter, m.spiceprefix) == ("nmos", "registry", "X", "X")
    assert m.pin_params == {"d": frozenset({("ad", "'int((nf+1)/2) * W/nf * 0.29'")})}
    assert c.device("XR1").pins == {"p": "a", "n": "b"}


def test_ground_alias_is_parser_semantics_and_recorded():
    c = parse_netlist("R1 a gnd 1k\nR2 a GND 2k\n.end", "t")
    assert set(c.nets()) == {"a", "0"} and c.interface.aliases == {"gnd": "0", "GND": "0"}
    assert c.interface.rails["0"].source == "node0"
    c2 = parse_netlist("R1 a gnd 1k\n.end", "t", dialect="ltspice")
    assert "gnd" in c2.nets()


def test_case_insensitive_names_keep_the_first_spelling():
    c = parse_netlist("M1 D1 g1 0 0 nmos\nM2 d1 g2 0 0 nmos\n.end", "t")
    assert c.device("M1").pins["d"] == c.device("M2").pins["d"] == "D1"


def test_duplicates_rename_policy_reproduces_round2_names():
    t = "R1 a b 1k\nR1 b 0 2k\nR1 b 0 3k\n.end"
    c = parse_netlist(t, "t", duplicates="rename")
    assert [d.name for d in c.devices] == [d.name for d in parse_netlist(t, "t", profile="r2").devices] \
        == ["R1", "R1_1", "R1_2"]
    assert "renamed" in c.ledger.statements[1].reason and c.ledger.complete


# ============================================================================================ C. parameters
@pytest.mark.parametrize("expr,want", [
    ("{2*3+1}", "7"), ("{2**3}", "8"), ("{2^3}", "8"), ("'sqrt(16)'", "4"), ("{max(1,2,3)}", "3"),
    ("{1 > 2 ? 5 : 6}", "6"), ("{int(2.7)}", "2"), ("{1u*2}", "0.000002"), ("{pwr(-2,2)}", "-4"),
    ("{if(1, 2, 3)}", "2"), ("{a + b}", "3"),
])
def test_safe_evaluator(expr, want):
    assert PR.safe_eval(expr, {"a": "1", "b": Decimal(2)}) == Decimal(want)


@pytest.mark.parametrize("expr", ["{__import__('os')}", "{a.b}", "{unknown}", "{4k7}", "{x}"])
def test_safe_evaluator_refuses(expr):
    with pytest.raises(PR.ParamError):
        PR.safe_eval(expr, {"x": "{x+1}"})


PARHIER = ("* precedence of a global .param over a subckt default\n.param w=5u\n.subckt cs d g s b w=1u\n"
           "M1 d g s b nch W={w} L=0.1u\n.ends cs\nX1 out in 0 0 cs\n.end")


@pytest.mark.parametrize("dialect,extra,want", [("hspice", "", "5u"), ("hspice", ".option parhier=local\n", "1u"),
                                                ("ngspice", "", "1u"), ("spice", ".option parhier=global\n", "5u")])
def test_parhier_option_on_its_own_line(dialect, extra, want):
    """Corrected form of test_I7_param_precedence_follows_the_dialect[hspice-.option parhier=local]: the acceptance
    test inserts the option into the comment on line 1 (str.replace hits '.param' in the comment first)."""
    text = PARHIER.replace("\n.param", "\n" + extra + ".param", 1)
    c = parse_netlist(text, "p", flatten=True, dialect=dialect)
    (m1,) = c.devices
    assert m1.params["w"] == want and m1.params_raw["w"] == "{w}" and m1.param_scope["w"] == "{w}@X1"


def test_qualified_param_names_on_scope_collision():
    t = (".param p1=7\n.subckt a x\n.param p1=1\nR1 x 0 {p1}\n.ends\n.subckt b x\n.param p1=2\nR1 x 0 {p1}\n.ends\n"
         "X1 n a\nX2 n b\n.end")
    c = parse_netlist(t, "q", dialect="ngspice")
    assert sorted(c.params) == ["p1", "p1__a", "p1__b"] and c.params["p1__b"].scope == "b/"
    f = parse_netlist(t, "q", dialect="ngspice", flatten=True)
    assert {d.name: d.params["value"] for d in f.devices} == {"X1/R1": "1", "X2/R1": "2"}


def test_nested_instances_bind_parameters_through_the_instance_chain():
    t = (".param g=1\n.subckt leaf a w=1u\nM1 a a 0 0 nch w={w*g}\n.ends\n.subckt mid a k=2\nXl a leaf w={k*1u} m=3\n"
         ".ends\nXm n mid k=5 m=2\n.end")
    c = parse_netlist(t, "n", flatten=True, dialect="hspice")
    (m,) = c.devices
    assert m.name == "Xm/Xl/M1" and m.path == ("Xm", "Xl", "M1")
    assert m.params["w"] == "5u" and m.mult == Decimal(6) and m.params["m"] == "6"
    assert set(c.hierarchy) == {("Xm",), ("Xm", "Xl")} and c.hierarchy[("Xm",)].children == [("Xm", "Xl")]
    assert c.hierarchy["Xm/Xl"].m == Decimal(3) and c.legacy_names["devices"]["Xm/Xl/M1"] == "Xm_Xl_M1"


@pytest.mark.parametrize("dialect,want", [("hspice", "6"), ("ngspice", "3"), ("spice", None)])
def test_device_m_inside_an_instance_m_follows_the_dialect(dialect, want):
    """ngspice-41 oracle (r3/wp/FE2/ng/mm.cir): device m=2 inside X m=3 simulates as m=3 (the instance m replaces
    it); HSPICE multiplies (6). Without a dialect the meaning is simulator-dependent: rejected, never guessed."""
    t = ".subckt inv in out\nM1 out in 0 0 nch w=1u m=2\n.ends\nX1 a b inv m=3\n.end"
    if want is None:
        with pytest.raises(UnsupportedNetlistError) as ei:
            parse_netlist(t, "m", flatten=True, dialect=dialect)
        assert "X1/M1" in str(ei.value) and "multiplicity" in str(ei.value)
        return
    (m,) = parse_netlist(t, "m", flatten=True, dialect=dialect).devices
    assert m.params["m"] == want and m.mult == Decimal(want)


# ============================================================================================ D. flatten / identity
HIER_P = ".subckt ota a b m=1\nM1 a b 0 0 nch w=1u\n.ends\nX1 n1 n2 ota m=2\n.end"


def test_k1_device_path_includes_the_device_and_hierarchy_is_keyed_by_path_tuples():
    """Lead decision K1 (plan §2.2): the corrected form of test_I6_final_contract.py::
    test_flatten_keeps_path_and_instance_parameters and of test_I8_pdk_hierarchy_inputs.py::
    test_flattening_keeps_a_structured_hierarchy."""
    c = parse_netlist(HIER_P, "hier", flatten=True)
    d = next(x for x in c.devices if x.name.endswith("M1") and "X1" in x.name)
    assert d.path == ("X1", "M1") and d.path[:-1] == ("X1",) and d.name == "/".join(d.path)
    hier = c.hierarchy
    assert set(hier) == {("X1",)} and hier[("X1",)].cell == "ota" and hier[("X1",)].params_inst.get("m") == "2"
    assert hier["X1"]["cell"] == "ota" and hier["X1"]["params"]["m"] == "2"          # string lookups also work
    assert hier[("X1",)].devices == [("X1", "M1")] and hier[("X1",)].portmap == {"a": "n1", "b": "n2"}


def test_local_nets_are_prefixed_globals_and_ports_are_not():
    t = (".global vbias\n.subckt c in out\nR1 in vdd 1k\nR2 vdd out 1k\nR3 vdd vbias 1k\n.ends\n"
         "X1 a b c\nX2 b d c\n.end")
    c = parse_netlist(t, "g", flatten=True)
    nets = set(c.nets())
    assert nets == {"a", "b", "d", "X1/vdd", "X2/vdd", "vbias"}
    assert c.net_origin["X1/vdd"] == "hier" and c.net_origin["a"] == "user"
    assert c.legacy_names["nets"] == {"X1/vdd": "vdd", "X2/vdd": "vdd"}       # round 2 globalized rail-named nets


def test_flatten_of_a_holder_built_by_other_code_sees_the_deck():
    """datasets.load_spice_top builds a fresh Circuit around the top cell's devices: the deck's .param and .global
    still apply (the deck context travels with the subckt cells)."""
    t = ".param wv=3u\n.global vb\n.subckt inv a y\nM1 y a vb 0 nch w={wv}\n.ends\n.subckt top i o\nX1 i o inv\n.ends\n"
    c = parse_netlist(t, "top")
    top = c.subckts["top"]
    holder = NL.Circuit(name="top", devices=list(top.devices), ports=list(top.ports), subckts=c.subckts)
    f = flatten_circuit(holder, sep="_")                       # the round-2 call: its separator spells the names
    (m,) = f.devices
    assert m.name == "X1_M1" and m.path == ("X1", "M1") and m.params["w"] == "3u" and m.pins["s"] == "vb"
    assert f.legacy_names["devices"] == {"X1_M1": "X1_M1"} and "wv" in f.params
    assert flatten_circuit(holder).devices[0].name == "X1/M1"   # no separator given: the §2.2 spelling


def test_undefined_subckt_on_flatten_is_rejected_or_a_recorded_black_box():
    t = "X1 a b nosuch\nR1 a b 1k\n.end"
    with pytest.raises(UnsupportedNetlistError) as ei:
        parse_netlist(t, "u", flatten=True)
    assert "nosuch" in str(ei.value)
    c = parse_netlist(t, "u", flatten=True, allow_blackbox=True)
    assert c.device("X1").kind == "blackbox" and c.device("X1").blackbox


def test_arity_mismatch_against_the_definition_is_rejected():
    with pytest.raises(UnsupportedNetlistError) as ei:
        parse_netlist(".subckt s a b c\nR1 a b 1\nR2 b c 1\n.ends\nX1 n1 n2 s\n.end", "t")
    assert "X1" in str(ei.value) and "3 ports" in str(ei.value)


def test_parse_top_fills_the_declared_interface():
    t = ("** sch_path: /x/amp.sch\n.subckt amp vdd vss inp out\n*.ipin inp\n*.opin out\n*.iopin vdd\n*.iopin vss\n"
         "M1 out inp vss vss nmos\nR1 vdd out 1k\n.ends\n.end")
    c = NL.parse_top(t, "amp")
    ps = {p.name: (p.direction, p.role, p.source) for p in c.interface.ports}
    assert ps == {"vdd": ("inout", "supply", "declared"), "vss": ("inout", "ground", "declared"),
                  "inp": ("in", "signal", "declared"), "out": ("out", "signal", "declared")}
    assert c.interface.source == "declared" and c.ports == ["vdd", "vss", "inp", "out"]
    assert c.top_ports == c.interface.ports


# ============================================================================================ E. profiles / emission
def test_profile_r2_is_the_round2_parser():
    t = "R1 a b 1k\nR1 b 0 2k\nQ1 c b e sub QPNP 2\n.end"
    c = parse_netlist(t, "t", profile="r2")
    assert c.ledger is None and c.dialect is None and all(d.dialect is None and d.path == () for d in c.devices)
    assert [d.name for d in c.devices] == ["R1", "R1_1", "Q1"] and c.device("Q1").model == "sub"     # round-2 bug kept
    with pytest.raises(ValueError):
        parse_netlist(t, "t", profile="r2", title=True)


def test_profile_r3_values_are_canon_with_expression_and_scope():
    from n2s.semantics import Canon
    c = parse_netlist(".param lglob=0.5u\n.subckt inv a y wn=1u\nM1 y a 0 0 nmos W={wn} L={lglob}\n.ends\n"
                      "X1 i o inv wn=3u\nV1 i 0 DC 1.8\n.end", "t", flatten=True, profile="r3")
    m = c.device("X1/M1")
    assert m.model is None                                       # bare kind keyword: not an attribute
    w = m.params["w"]
    assert isinstance(w, Canon) and (w.kind, w.text, w.value, w.scope) == ("expr", "{wn}", Decimal("0.000003"), "X1")
    v = c.device("V1").params["value"]
    assert v.kind == "src" and v.value == Decimal("1.8")


def test_topology_view_is_the_round2_text():
    t = "* x\nM1 a b 0 0 nch w=1u\nR1 a b 1k\nV1 b 0 DC 1\n.end"
    r2 = parse_netlist(t, "t", profile="r2")
    assert topology_view(r2) == r2.to_spice()
    r3 = parse_netlist(t, "t")
    assert topology_view(r3) == r2.to_spice()
    flat = parse_netlist(".subckt s a\nR1 a 0 1k\nL1 a 0 1u\nL2 a 0 1u\nK1 L1 L2 1\n.ends\nX1 n s\n.end", "f",
                         flatten=True)
    assert topology_view(flat).splitlines()[1:] == ["RX1_R1 n 0 1k", "LX1_L1 n 0 1u", "LX1_L2 n 0 1u", ".end"]


def test_to_spice_round_trip_restores_names_and_values():
    c = parse_netlist("M0 (out in VSS VSS) nmos4\nI5 (out mid) TRANSMISSION_GATE\nR1 (mid VSS) resistor r=1M\n", "ag")
    c2 = parse_netlist(c.to_spice(), "rt")
    assert _names(c2) == _names(c)
    from n2s.semantics import canon_value
    assert canon_value(c2.device("R1").params["r"], "spice").value == Decimal("1E+6")


# ============================================================================================ F. rails and shims
def test_true_ground_and_negative_supply_are_split():
    assert NL.is_true_ground("vss") and not NL.is_true_ground("vee") and NL.is_neg_supply("VEE")
    assert NL.is_ground("vee")                                   # round-2 predicate unchanged (profile r2)
    assert [NL.rail_kind(n) for n in ("0", "vee", "VDD", "out")] == ["ground", "negsupply", "supply", None]
    iface = NL.Interface(rails={"vin1": NL.RailDecl("vin1", "supply", "R1", "vin1")})
    assert NL.rail_kind("vin1", iface) == "supply"


def test_rail_context_shim_keeps_the_round2_behaviour():
    with NL.rail_context(supply=["n9"], ground=["vss_x"]) as rm:
        assert NL.is_supply("n9") and NL.is_ground("vss_x") and NL.current_rails()[0] == frozenset({"n9"})
    assert not NL.is_supply("n9")
    assert rm is None or hasattr(rm, "__class__")


def test_includes_resolve_with_sha256_and_ledger_ownership(tmp_path):
    (tmp_path / "models.inc").write_text(".model nch nmos level=1\n.param wv=2u\n")
    (tmp_path / "lib.l").write_text(".lib tt\n.model pch pmos level=1\n.endl\n.lib ff\n.model pch pmos level=2\n.endl\n")
    deck = tmp_path / "top.sp"
    deck.write_text("* top\n.include 'models.inc'\n.lib 'lib.l' ff\nM1 d g 0 0 nch w={wv}\nM2 d g v v pch\n.end\n")
    c = NL.parse_deck(deck)
    assert c.models["pch"].level == "2" and c.device("M1").kind == "nmos" and c.device("M2").kind == "pmos"
    inc = [s for s in c.directives if s.cls in ("include", "lib")]
    assert len(inc) == 2 and all(len(s.sha256) == 64 for s in inc)
    assert sorted(c.ledger.line_owner) == list(range(1, 7)) and c.ledger.include_owner
    (tmp_path / "a.inc").write_text(".include 'b.inc'\n")
    (tmp_path / "b.inc").write_text(".include 'a.inc'\n")
    with pytest.raises(UnsupportedNetlistError) as ei:
        parse_netlist(".include 'a.inc'\nR1 x 0 1\n.end", "c", base_dir=tmp_path)
    assert "cycle" in str(ei.value)


def test_unresolved_pdk_library_is_an_external_reference_when_every_device_resolves():
    t = ".lib '/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice' tt\nXM1 d g s b sky130_fd_pr__nfet_01v8 L=0.15 W=1\n.end"
    c = parse_netlist(t, "x")
    st = c.ledger.statements[0]
    assert st.disposition == "external_ref" and c.ledger.complete
