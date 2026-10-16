"""FE1 (WP-B part 1) -- semantics: Canon, canonical parameters, signatures, pin records, relations, cards, totals, diffs.

The scenarios are the attribute halves of the WP-B acceptance tests (test_I1_param_equivalence.py A,
test_I1_contract_r3.py A-C, test_I1_final_contract.py B-D/K, test_I7_identity_and_names.py orientation): wherever the
acceptance test needs `equivalent(a, b)` to be False because of an attribute, the signatures (or pin records,
references, cards) of the two parses must differ here; wherever it must stay True (GUARDs), they must be equal. The
graph engine (VER-G) turns these values into node/edge labels and pseudo-nets.

Devices come from the round-2 parser (raw string params, dialect None) or are built by hand with the round-3 fields,
because both must work (ROUND3_DECISIONS K3).

Run: PYTHONPATH=src python -m pytest -q -p no:cacheprovider tests/round3/test_FE1_semantics.py
"""
from __future__ import annotations

import pickle
import sys
from decimal import Decimal as D
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if (ROOT / "src" / "n2s").exists():
    sys.path.insert(0, str(ROOT / "src"))

from n2s import semantics as S  # noqa: E402
from n2s.netlist import Circuit, Device, ModelCard, parse_netlist  # noqa: E402
from n2s.semantics import Canon, canon_value  # noqa: E402
from n2s.spice.ledger import Statement  # noqa: E402
from n2s.spice.numbers import AmbiguousScale  # noqa: E402


def sigs(text, dialect=None):
    c = parse_netlist(text, "t")
    return {d.name: S.signature(d, dialect) for d in c.devices}


def same(a, b, dialect=None):
    return sigs(a, dialect) == sigs(b, dialect)


# ============================================================================================ Canon
def test_canon_equality_is_semantic():
    assert canon_value("1k", "spice") == canon_value("1000", "spice") == canon_value("1e3", "spice")
    assert hash(canon_value("1k", "spice")) == hash(canon_value("1e3", "spice"))
    assert canon_value("1M", "spectre") == canon_value("1Meg", "spice")
    assert canon_value("1M", "spectre") != canon_value("1M", "spice")
    assert canon_value("{rb}", "spice") == canon_value("rb", "spice") == canon_value("'rb'", "spice")
    assert canon_value("{rb}", "spice") != canon_value("{rc}", "spice")
    assert canon_value("{rb}", "spice", env={"rb": "20k"}) == canon_value("20k", "spice")
    assert canon_value("{rb}", "spice", env={"rb": "20k"}).kind == "expr"
    assert Canon("id", "NCH", dialect="spice") == Canon("id", "nch", dialect="spice")
    assert Canon("id", "NCH", dialect="spectre") != Canon("id", "nch", dialect="spectre")
    assert str(canon_value("{rb}", "spice")) == "{rb}"
    assert S.canon_model("NCH_lvt", "nmos").lower() == "nch_lvt" and canon_value("1k").upper() == "1K"
    assert canon_value("1k") != "1k"                                 # a bare str has no dialect: never equal
    with pytest.raises(ValueError):
        Canon("float", "1")


def test_canon_evaluated_expressions_compare_at_relative_1e12():
    one_third_times_3 = canon_value("{1/3*3}", "spice")
    assert one_third_times_3.value is not None and one_third_times_3 == canon_value("1", "spice")
    assert canon_value("{w*2}", "spice", env={"w": "1u"}) == canon_value("2u", "spice")


def test_canon_strict_rejects_ambiguous_numbers_and_lenient_keeps_text():
    with pytest.raises(AmbiguousScale):
        canon_value("4k7", "spice")
    t = canon_value("4k7", "spice", strict=False)
    assert t.kind == "text" and t != canon_value("4.7k", "spice") and t != canon_value("4k", "spice")
    assert canon_value("4k7", "ltspice") == canon_value("4.7k", "spice")


def test_canon_survives_pickle_and_is_hashable_in_sets():
    c = canon_value("{rb}", "spice", env={"rb": "20k"})
    assert pickle.loads(pickle.dumps(c)) == c          # round trip of our own object (worker processes), no foreign data
    assert len({canon_value("1k", "spice"), canon_value("1000", "spice"), canon_value("2k", "spice")}) == 2


def test_source_specs():
    src = lambda t, d="spice": S.canon_source(t, d)  # noqa: E731
    assert src("DC 1.8") == src("1.8") == src("dc=1.8")
    assert src("DC 1.8") != src("DC 3.3")
    assert src("") == src("0") == src("DC 0")
    assert src("0 AC 1") == src("DC 0 AC 1 0") != src("0 AC 2")
    assert src("SINE(0 1 1k)", "ltspice") == src("SIN(0,1,1000)")
    assert src("PULSE(0 1.8 0 1n 1n 5n 10n)") != src("PULSE(0 1.8 0 1n 1n 5n 20n)")
    assert S.render_source(src("DC 0 AC 1 SIN(0 1 1k)")) == "DC 0 AC 1 SIN(0,1,1k)"
    assert S.canon_source(S.render_source(src("DC 0 AC 1 SIN(0 1 1k)"))) == src("DC 0 AC 1 SIN(0 1 1k)")


# ============================================================================================ attribute changes
@pytest.mark.parametrize("a,b,what", [
    ("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1Meg\nV1 a 0 1", "resistor 1k -> 1Meg"),
    ("R1 a 0 1Meg\nV1 a 0 1", "R1 a 0 1M\nV1 a 0 1", "resistor 1Meg -> 1M (SPICE M = milli)"),
    ("C1 a 0 1p\nV1 a 0 1", "C1 a 0 10p\nV1 a 0 1", "capacitor 1p -> 10p"),
    ("V1 a 0 DC 1.8\nR1 a 0 1k", "V1 a 0 DC 3.3\nR1 a 0 1k", "supply 1.8 V -> 3.3 V"),
    ("D1 a 0 D1N4148\nV1 a 0 1", "D1 a 0 BAT54\nV1 a 0 1", "diode model"),
    ("M1 d g 0 0 nch_lvt W=1u L=180n", "M1 d g 0 0 nch_hvt W=1u L=180n", "MOS model"),
    ("M1 d g 0 0 nch W=1u L=180n", "M1 d g 0 0 nch W=2u L=180n", "MOS width"),
    ("M1 d g 0 0 nch W=1u L=180n m=8", "M1 d g 0 0 nch W=1u L=180n m=16", "MOS m"),
    ("M1 d g 0 0 nch W=1u L=180n nf=2", "M1 d g 0 0 nch W=1u L=180n nf=4", "MOS nf"),
    ("E1 o 0 i 0 10", "E1 o 0 i 0 100", "VCVS gain"),
    ("G1 o 0 i 0 1m", "G1 o 0 i 0 2m", "VCCS gm"),
    ("H1 o 0 V1 1k\nV1 i 0 1", "H1 o 0 V1 2k\nV1 i 0 1", "CCVS rm"),
    ("X1 a b 0 opamp gain=100", "X1 a b 0 opamp gain=10", "subckt instance parameter"),
    ("Q1 c b 0 2N3904", "Q1 c b 0 2N3906", "BJT model token is an identifier"),
    ("M1 d g 0 0 nch W=1u L=1u m=2", "M1 d g 0 0 nch W=1u L=1u", "m=2 is not m=1"),
])
def test_attribute_change_changes_the_signature(a, b, what):
    assert not same(a, b), what


def test_GUARD_equal_values_in_different_spellings_have_equal_signatures():
    assert same("R1 a 0 1k", "R1 a 0 1000") and same("R1 a 0 1k", "R1 a 0 1e3") and same("C1 a 0 1p", "C1 a 0 1e-12")
    assert same("V1 a 0 1", "V1 a 0 DC 1")
    assert same("M1 d g 0 0 nch W=1u L=1u m=1 nf=1", "M1 d g 0 0 nch W=1u L=1u")      # defaults removed
    assert same("M1 d g 0 0 NCH W=1U L=1U", "M1 d g 0 0 nch w=1u l=1u")              # SPICE is case-insensitive
    # A missing BJT model is not a valid SPICE statement under the strict front end; test this IR default directly.
    q = parse_netlist("Q1 c b 0 npn", "q").device("Q1")
    assert S.signature(q) == S.signature(Device("Q1", "npn", dict(q.pins)))           # bare keyword = no model


def test_spectre_primitives_match_spice_elements():
    sp_r = Device("R1", "res", {"p": "a", "n": "0"}, model="resistor", params={"r": "1M"}, dialect="spectre")
    sp_v = Device("V1", "vsrc", {"p": "a", "n": "0"}, model="vsource", params={"dc": "1", "type": "dc"},
                  dialect="spectre")
    p = {d.name: d for d in parse_netlist("V1 a 0 1\nR1 a 0 1Meg\nR2 a 0 1M", "p").devices}
    assert S.signature(sp_r) == S.signature(p["R1"])
    assert S.signature(sp_r) != S.signature(p["R2"])
    assert S.signature(sp_v) == S.signature(p["V1"])


def test_kind_keywords_and_extract_helpers_are_not_attributes():
    ag = parse_netlist("M1 n1 vinp nt 0 nmos\nM2 vout vinn nt 0 nmos\nM3 n1 n1 vdd vdd pmos\n"
                       "M4 vout n1 vdd vdd pmos\nM5 nt vb 0 0 nmos\n", "ag_like")
    assert S.attr_total(ag) == 0 and S.ref_total(ag) == 0 and S.ctx_total(ag) == 0
    drawn = Device("R1", "res", {"p": "a", "n": "0"}, params={"inst": "dev_R1", "value": "1k"})
    assert S.canon_params(drawn) == {"value": canon_value("1k", "spice")}
    # AnalogGenie X instances: the cell name is topology (sub:<cell>), not an attribute; instance parameters are
    ag_x = parse_netlist("I5 (a b c d) TRANSMISSION_GATE\nM1 a b 0 0 nmos4\n", "ag_x")
    assert S.attr_total(ag_x) == 0
    assert S.attr_total(parse_netlist("X1 a b 0 opamp gain=100", "x")) == 1
    assert S.signature(ag_x.device("I5")) != S.signature(Device("I5", "subckt", {}, model="INVERTER"))


def test_attr_totals():
    div = parse_netlist("V1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\n.end", "div")
    assert S.attr_total(div) == 3
    ota = parse_netlist("mn1 tail vbias vss vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=8\n"
                        "mp4 von vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4\n", "ota")
    assert S.attr_total(ota) == 2 * 6                                    # model + w l nfin nf m


# ============================================================================================ pin-attached records
MOS_AD = "M1 {d} g {s} 0 nch W=1u L=1u ad={ad} as={as_}\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k\n"


def _inc(text):
    d = parse_netlist(text, "t").devices[0]
    return S.signature(d), S.incidence_records(d)


def test_GUARD_drain_source_swap_with_areas_swapped_keeps_the_records_on_their_nets():
    a = _inc(MOS_AD.format(d="d", s="s", ad="1p", as_="2p"))
    b = _inc(MOS_AD.format(d="s", s="d", ad="2p", as_="1p"))
    assert a == b


def test_drain_source_swap_without_swapping_areas_moves_the_records():
    a = _inc(MOS_AD.format(d="d", s="s", ad="1p", as_="2p"))
    b = _inc(MOS_AD.format(d="s", s="d", ad="1p", as_="2p"))
    assert a[0] == b[0] and a[1] != b[1]


def test_drain_source_areas_on_one_net_compare_as_a_multiset():
    a = _inc("M1 x g x 0 nch W=1u L=1u ad=1p as=2p")
    b = _inc("M1 x g x 0 nch W=1u L=1u ad=2p as=1p")
    c = _inc("M1 x g x 0 nch W=1u L=1u ad=1p as=1p")
    assert a == b and a != c


def test_round3_pin_params_are_read_like_round2_params():
    r2 = parse_netlist("M1 d g s 0 nch W=1u L=1u ad=1p as=2p pd=3u", "t").devices[0]
    r3 = Device("M1", "nmos", dict(r2.pins), model="nch", params={"w": canon_value("1u"), "l": canon_value("1u")},
                pin_params={"d": frozenset({("ad", "1p"), ("pd", "3u")}), "s": frozenset({("as", "2p")})},
                dialect="spice")
    assert S.incidence_records(r2) == S.incidence_records(r3) and S.signature(r2) == S.signature(r3)


# ============================================================================================ relations
FDECK = "V1 a 0 1\nV2 b 0 1\nR1 a 0 1k\nR2 b 0 1k\nF1 out 0 {} 2\nR3 out 0 1k\n.end"


def test_cccs_controlling_source_is_a_reference_not_an_attribute():
    f1 = {d.name: d for d in parse_netlist(FDECK.format("V1"), "a").devices}["F1"]
    f2 = {d.name: d for d in parse_netlist(FDECK.format("V2"), "b").devices}["F1"]
    assert S.signature(f1) == S.signature(f2)                         # same gain
    assert S.refs_canon(f1) == {"ctrl": "v1"} and S.refs_canon(f2) == {"ctrl": "v2"}
    assert S.refs_canon(f1, {"devices": {"V1": "Vx"}}) == {"ctrl": "vx"}
    r3 = Device("F1", "cccs", {"p": "out", "n": "0"}, params={"value": canon_value("2")}, refs={"ctrl": ("V1",)},
                dialect="spice")
    assert S.refs_canon(r3) == S.refs_canon(f1) and S.signature(r3) == S.signature(f1)


@pytest.mark.parametrize("ctrl,problem", [("Vmissing", "unresolved"), ("R1", "wrong_kind")])
def test_ctrl_reference_must_resolve_to_a_voltage_source(ctrl, problem):
    # Parsing now rejects invalid references before returning an IR. Keep the semantics unit check by mutating a
    # valid IR, as an edited output file can do, and also assert that the integrated front end fails closed.
    with pytest.raises(ValueError):
        parse_netlist(FDECK.format(ctrl), "f")
    c = parse_netlist(FDECK.format("V1"), "f")
    c.device("F1").refs["ctrl"] = (ctrl,)
    c.device("F1").params["ctrl"] = ctrl
    assert ("F1", "ctrl", ctrl, problem) in S.ref_problems(c)
    assert S.ref_problems(parse_netlist(FDECK.format("V1"), "f")) == []


def test_spectre_cccs_may_probe_any_two_terminal():
    assert "res" in S.allowed_ref_kinds("cccs", "ctrl", "spectre")
    assert S.allowed_ref_kinds("cccs", "ctrl", "spice") == {"vsrc"}


def _trafo(k="0.99", l2=("b", "0")):
    devs = [Device("V1", "vsrc", {"p": "a", "n": "0"}, params={"value": "SINE(0 1 1k)"}),
            Device("L1", "ind", {"p": "a", "n": "0"}, params={"value": "10u"}),
            Device("L2", "ind", {"p": l2[0], "n": l2[1]}, params={"value": "10u"}),
            Device("K1", "coupling", {}, refs={"l": [("L1",), ("L2",)], "k": canon_value(k)}, letter="K"),
            Device("R1", "res", {"p": "b", "n": "0"}, params={"value": "1k"})]
    return Circuit("t", devs)


def test_k_coupling_coefficient_members_and_orientation():
    a, b = _trafo(), _trafo("0.5")
    ka, kb = a.device("K1"), b.device("K1")
    assert S.signature(ka) != S.signature(kb), "coupling coefficient not in K's signature"
    assert S.refs_canon(ka) == {"l": ("l1", "l2")} and S.ref_total(a) == 2
    assert S.oriented(a.device("L2"), a) and S.oriented(a.device("L1"), a)
    assert not S.oriented(a.device("R1"), a)
    assert S.ref_problems(a) == []
    bad = Circuit("t", [Device("L1", "ind", {"p": "a", "n": "0"}),
                        Device("K1", "coupling", {}, refs={"l": [("L1",), ("R9",)], "k": canon_value("1")})])
    assert ("K1", "l", "R9", "unresolved") in S.ref_problems(bad)


def test_capacitor_with_initial_condition_is_oriented_and_ic_is_an_attribute():
    c1 = parse_netlist("V1 a 0 1\nR1 a b 1k\nC1 b 0 1p ic=0.5\n", "c").device("C1")
    c2 = parse_netlist("V1 a 0 1\nR1 a b 1k\nC1 b 0 1p\n", "c").device("C1")
    assert S.oriented(c1) and not S.oriented(c2)
    assert S.signature(c1) != S.signature(c2)
    r = parse_netlist("V1 a 0 1\nR1 a b 1k\n", "r").device("R1")
    assert not S.oriented(r)


# ============================================================================================ cards
def _deck(rb="20k", tran=".tran 1n 100n", temp="27"):
    c = Circuit("deck", [], dialect="spice")
    c.params = {"rb": rb}
    c.models = {"dmod": ModelCard("dmod", "d", params_raw={"is": "1e-14", "n": "1.05"})}
    c.sim_context = {"temp": temp}
    c.directives = [Statement("deck:7", "deck", (7, 7), ".ic v(b)=0.5", "spice", cls="ic"),
                    Statement("deck:8", "deck", (8, 8), tran, "spice", cls="analysis")]
    return c


def test_circuit_cards_are_items_compared_by_value():
    c1, c2 = S.ctx_items(_deck())
    assert sum(c1.values()) == 4 and sum(c2.values()) == 1
    kinds = sorted(it[0] for it in c1)
    assert kinds == ["ic", "model", "param", "temp"]
    assert S.ctx_items(_deck(rb="20000")) == S.ctx_items(_deck())                   # same value, other spelling
    assert S.ctx_items(_deck(rb="30k"))[0] != c1
    assert S.ctx_items(_deck(temp="50"))[0] != c1
    assert S.ctx_items(_deck(tran=".TRAN  1n\n+ 100n"))[1] == c2                      # C2 normalization
    assert S.ctx_items(_deck(tran=".tran 1n 200n"))[1] != c2


def test_round2_directive_strings_are_classified():
    c = Circuit("x", [])
    c.directives = [".ic v(out)=1", ".tran 1n 10n", ".meas tran x find v(out) at=1n"]
    c1, c2 = S.ctx_items(c)
    assert sum(c1.values()) == 1 and sum(c2.values()) == 2


def test_undrawn_subckt_definitions_are_cards():
    a = parse_netlist(".subckt inv in out\nM1 out in 0 0 nch w=1u l=1u\n.ends\nX1 a b inv\n", "a")
    b = parse_netlist(".subckt inv in out\nM1 out in 0 0 nch w=2u l=1u\n.ends\nX1 a b inv\n", "b")
    assert S.ctx_items(a)[0] != S.ctx_items(b)[0]
    assert S.ctx_items(a)[0] == S.ctx_items(parse_netlist(
        ".subckt inv in out\nM1 out in 0 0 nch w=1u l=1u\n.ends\nX1 a b inv\n", "c"))[0]


# ============================================================================================ expressions
def test_expression_provenance_items():
    c = parse_netlist(".param rb=20k\nV1 a 0 1\nR1 a b {rb}\nR2 b 0 10k\n.end", "p")
    assert S.expr_items(c) == {("dev", "r1", "value", "rb"): 1}
    frozen = parse_netlist("V1 a 0 1\nR1 a b 20k\nR2 b 0 10k\n.end", "p")
    assert S.expr_items(frozen) == {}


def test_eval_expr():
    assert S.eval_expr("{w*2}", {"w": "1u"}) == D("2e-6")
    assert S.eval_expr("sqrt(4)+2^3", {}) == D(10)
    assert S.eval_expr("{max(p1, 3)}", {"P1": canon_value("5")}) == D(5)
    assert S.eval_expr("{unknown*2}", {}) is None
    assert S.eval_expr("{__import__('os')}", {}) is None
    assert S.eval_expr("{a}", {"a": "{b}", "b": "{a}"}) is None                       # cycles stop


# ============================================================================================ diffs
def test_attr_diff_and_prf():
    a = parse_netlist("V1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\n", "a")
    b = parse_netlist("V1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 1Meg\n", "b")
    diff = S.attr_diff(a, b, {d.name: d.name for d in a.devices})
    assert diff == [("A", "R2.value", "2k", "1Meg")]
    assert S.attr_diff(a, a, {}) == []
    p, r = S.attr_prf(a, b, {d.name: d.name for d in a.devices})
    assert p < 1.0 and r < 1.0
    assert S.attr_prf(a, a) == (1.0, 1.0)


def test_attr_diff_reports_frozen_expression_and_references():
    a = parse_netlist(".param rb=20k\nV1 a 0 1\nR1 a b {rb}\n", "a")
    a.params = {"rb": "20k"}
    b = parse_netlist("V1 a 0 1\nR1 a b 20k\n", "b")
    b.params = {"rb": "20k"}
    for d in a.devices:                                      # the front end (WP-A) stores evaluated Canons
        d.params = S.canon_params(d, env=a.params)
    diff = S.attr_diff(a, b, {})
    assert ("expr", "R1.value", "{rb}", "20k") in diff and not [x for x in diff if x[0] == "A"]
    f1 = parse_netlist(FDECK.format("V1"), "a")
    f2 = parse_netlist(FDECK.format("V2"), "b")
    assert ("R", "F1.ctrl", "v1", "v2") in S.attr_diff(f1, f2, {})
