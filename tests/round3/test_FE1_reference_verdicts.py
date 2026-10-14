"""FE1 (WP-B part 1) -- the semantics are SUFFICIENT for the attribute verdicts of the WP-B acceptance tests.

A 40-line reference verifier (anonymous, attribute-labelled VF2; not the production graph.py, which is VER-G's) builds
its labels ONLY from n2s.semantics: device node = signature_label(signature(dev)), edge = (sorted role labels,
incidence_records), MOS d/s -> 'ds', non-oriented R/C/L ends -> 't' (semantics.oriented keeps K members and ic= caps
ordered), relations as pseudo-net nodes ('ctrl:<V>', 'kref:<L>') so the graph stays bipartite. Every attribute case of
test_I1_param_equivalence.py A, test_I1_contract_r3.py A-C, test_I1_final_contract.py B/G/K and
test_I7_identity_and_names.py section 6 gets the verdict the acceptance test requires. Netlists come from the round-2
parser (dialect set by hand where the round-3 front end will set it: Spectre syntax; K devices built by hand because
the round-2 parser drops K lines).

Run: PYTHONPATH=src python -m pytest -q -p no:cacheprovider tests/round3/test_FE1_reference_verdicts.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import networkx as nx
import pytest
from networkx.algorithms import isomorphism as iso

ROOT = Path(__file__).resolve().parents[2]
if (ROOT / "src" / "n2s").exists():
    sys.path.insert(0, str(ROOT / "src"))

from n2s import semantics as S  # noqa: E402
from n2s.netlist import Circuit, Device, parse_netlist  # noqa: E402


def ref_graph(c):
    g = nx.Graph()
    for d in c.devices:
        dn = ("D", d.name)
        g.add_node(dn, label=S.signature_label(S.signature(d)))
        recs = S.incidence_records(d)
        ori = S.oriented(d, c)
        for role, net in d.pins.items():
            lab = "ds" if d.kind in ("nmos", "pmos") and role in ("d", "s") else \
                  ("t" if d.kind in ("res", "cap", "ind") and not ori else role)
            nn = ("N", net)
            g.add_node(nn, label="gnd" if net == "0" else "net")
            roles = tuple(sorted(g[dn][nn]["roles"] + (lab,))) if g.has_edge(dn, nn) else (lab,)
            g.add_edge(dn, nn, roles=roles, label=(roles, recs.get(net, ())))
        byname = {x.name.lower(): x for x in c.devices}
        for rel, val in S.raw_refs(d).items():
            for t in ([val] if rel == "ctrl" else val):
                tgt = byname.get(t.lower())
                pn = ("C", f"{'ctrl' if rel == 'ctrl' else 'kref'}:{t.lower()}")
                g.add_node(pn, label=pn[1].split(":")[0])
                g.add_edge(dn, pn, label=((rel,), ()))
                if tgt is not None:
                    g.add_edge(("D", tgt.name), pn, label=(("sense" if rel == "ctrl" else "coupled",), ()))
    return g


def ref_equivalent(a, b) -> bool:
    ga, gb = ref_graph(a), ref_graph(b)
    if (ga.number_of_nodes(), ga.number_of_edges()) != (gb.number_of_nodes(), gb.number_of_edges()):
        return False
    for u, v in ga.edges():
        assert (u[0] == "D") != (v[0] == "D"), "device-device edge: not bipartite"
    return iso.GraphMatcher(ga, gb, node_match=lambda x, y: x["label"] == y["label"],
                            edge_match=lambda x, y: x["label"] == y["label"]).is_isomorphic()


def P(text, name="c", dialect=None):
    c = parse_netlist(text, name)
    if dialect:                                    # what the round-3 front end (WP-A) records per statement
        for d in c.devices:
            d.dialect = dialect
    return c


def eq(a, b, **kw):
    return ref_equivalent(P(a, "a", **kw), P(b, "b", **kw))


# --------------------------------------------------------------------------------- test_I1_param_equivalence.py A
@pytest.mark.parametrize("a,b,what", [
    ("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1Meg\nV1 a 0 1", "resistor 1k -> 1Meg"),
    ("R1 a 0 1Meg\nV1 a 0 1", "R1 a 0 1M\nV1 a 0 1", "resistor 1Meg -> 1M (SPICE M = milli)"),
    ("C1 a 0 1p\nV1 a 0 1", "C1 a 0 10p\nV1 a 0 1", "capacitor 1p -> 10p"),
    ("V1 a 0 DC 1.8\nR1 a 0 1k", "V1 a 0 DC 3.3\nR1 a 0 1k", "supply 1.8 V -> 3.3 V"),
    ("D1 a 0 D1N4148\nV1 a 0 1", "D1 a 0 BAT54\nV1 a 0 1", "diode model"),
    ("M1 d g 0 0 nch_lvt W=1u L=180n\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch_hvt W=1u L=180n\nV1 d 0 1\nV2 g 0 1",
     "MOS model (threshold flavour)"),
    ("M1 d g 0 0 nch W=1u L=180n\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch W=2u L=180n\nV1 d 0 1\nV2 g 0 1", "MOS width"),
    ("M1 d g 0 0 nch_lvt W=1u L=180n\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch_hvt W=4u L=180n\nV1 d 0 1\nV2 g 0 1",
     "MOS model and width (user example)"),
    ("M1 d g 0 0 nch W=1u L=180n m=8\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch W=1u L=180n m=16\nV1 d 0 1\nV2 g 0 1",
     "MOS multiplicity m"),
    ("M1 d g 0 0 nch W=1u L=180n nf=2\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch W=1u L=180n nf=4\nV1 d 0 1\nV2 g 0 1",
     "MOS fingers nf"),
    ("E1 o 0 i 0 10\nV1 i 0 1\nR1 o 0 1k", "E1 o 0 i 0 100\nV1 i 0 1\nR1 o 0 1k", "VCVS gain"),
    ("G1 o 0 i 0 1m\nV1 i 0 1\nR1 o 0 1k", "G1 o 0 i 0 2m\nV1 i 0 1\nR1 o 0 1k", "VCCS transconductance"),
    ("H1 o 0 V1 1k\nV1 i 0 1\nR1 i 0 1k\nR2 o 0 1k", "H1 o 0 V1 2k\nV1 i 0 1\nR1 i 0 1k\nR2 o 0 1k", "CCVS transresistance"),
    ("X1 a b 0 opamp gain=100\nV1 a 0 1\nR1 b 0 1k", "X1 a b 0 opamp gain=10\nV1 a 0 1\nR1 b 0 1k",
     "subcircuit instance parameter"),
])
def test_attribute_change_is_not_equivalent(a, b, what):
    assert not eq(a, b), what


def test_cccs_controlling_source_is_part_of_the_circuit():
    base = "V1 a 0 1\nR1 a 0 1k\nV2 b 0 2\nR2 b 0 3k\nF1 o 0 {} 2\nR3 o 0 1k"
    assert not eq(base.format("V1"), base.format("V2"))
    assert eq(base.format("V1"), base.format("V1"))


def test_param_aware_isomorphism_without_names():
    assert not eq("V1 vin 0 1.8\nR1 vin vout 1k\nR2 vout 0 2k", "Vs n1 0 1.8\nRa n1 n2 2k\nRb n2 0 1k")
    assert eq("V1 vin 0 1.8\nR1 vin vout 1k\nR2 vout 0 2k", "Vs n1 0 1.8\nRa n1 n2 1k\nRb n2 0 2k")


def test_GUARD_equal_values_in_different_spellings_stay_equivalent():
    assert eq("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1000\nV1 a 0 1")
    assert eq("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1e3\nV1 a 0 1")
    assert eq("C1 a 0 1p\nV1 a 0 1", "C1 a 0 1e-12\nV1 a 0 1")


def test_GUARD_mos_drain_source_symmetry_kept():
    assert eq("M1 d g s 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k",
              "M1 s g d 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k")


# --------------------------------------------------------------------------------- test_I1_contract_r3.py A-C
SPECTRE_1M = "simulator lang=spectre\nV1 (a 0) vsource dc=1\nR1 (a 0) resistor r=1M\n"


def test_spectre_capital_M_is_mega_not_milli():
    s = P(SPECTRE_1M, "s", dialect="spectre")
    assert not ref_equivalent(s, P("V1 a 0 1\nR1 a 0 1M", "p"))
    assert ref_equivalent(s, P("V1 a 0 1\nR1 a 0 1Meg", "p"))                        # GUARD


def test_spectre_scale_factors_are_case_sensitive():
    a = P("simulator lang=spectre\nV1 (a 0) vsource dc=1\nR1 (a 0) resistor r=1m\n", "a", dialect="spectre")
    b = P(SPECTRE_1M, "b", dialect="spectre")
    assert not ref_equivalent(a, b)


def test_GUARD_spice_scale_factors_are_case_insensitive():
    assert eq("V1 a 0 1\nR1 a 0 1M", "V1 a 0 1\nR1 a 0 1m")


def test_bjt_model_token_is_an_identifier_not_a_number():
    base = "V1 vcc 0 5\nR1 vcc c 1k\nR2 vcc b 100k\nQ1 c b 0 {}\n"
    assert not eq(base.format("2N3904"), base.format("2N3906"))


def _trafo(k="0.99", l2=("b", "0"), with_k=True):
    devs = [Device("V1", "vsrc", {"p": "a", "n": "0"}, params={"value": "SINE(0 1 1k)"}),
            Device("L1", "ind", {"p": "a", "n": "0"}, params={"value": "10u"}),
            Device("L2", "ind", {"p": l2[0], "n": l2[1]}, params={"value": "10u"}),
            Device("R1", "res", {"p": "b", "n": "0"}, params={"value": "1k"})]
    if with_k:
        devs.append(Device("K1", "coupling", {}, refs={"l": [("L1",), ("L2",)], "k": S.canon_value(k)}, letter="K"))
    return Circuit("t", devs)


def test_k_coupling_is_part_of_the_circuit():
    assert not ref_equivalent(_trafo(), _trafo(with_k=False))
    assert not ref_equivalent(_trafo(), _trafo("0.5"))
    assert ref_equivalent(_trafo(), _trafo())


def test_I7_reversed_transformer_winding_is_not_equivalent():
    assert not ref_equivalent(_trafo(), _trafo(l2=("0", "b")))
    assert ref_equivalent(_trafo(with_k=False), _trafo(l2=("0", "b"), with_k=False))   # uncoupled: orientation-free


def test_I7_capacitor_with_initial_condition_is_oriented():
    base = "V1 a 0 1\nR1 a b 1k\n{C1}\n.end"
    assert not eq(base.format(C1="C1 b 0 1p ic=0.5"), base.format(C1="C1 0 b 1p ic=0.5"))
    assert eq(base.format(C1="C1 b 0 1p"), base.format(C1="C1 0 b 1p"))


def test_I7_GUARD_uncoupled_passives_stay_orientation_free():
    base = "V1 a 0 1\n{R1}\nL1 b 0 1u\n.end"
    assert eq(base.format(R1="R1 a b 1k"), base.format(R1="R1 b a 1k"))


MOS_AD = "M1 {d} g {s} 0 nch W=1u L=1u ad={ad} as={as_}\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k\n"


def test_GUARD_drain_source_swap_with_areas_swapped_is_equivalent():
    assert eq(MOS_AD.format(d="d", s="s", ad="1p", as_="2p"), MOS_AD.format(d="s", s="d", ad="2p", as_="1p"))


def test_drain_source_swap_without_swapping_areas_is_a_change():
    assert not eq(MOS_AD.format(d="d", s="s", ad="1p", as_="2p"), MOS_AD.format(d="s", s="d", ad="1p", as_="2p"))


def test_GUARD_multiplier_is_not_parallel_devices():
    assert not eq("M1 d g 0 0 nch W=1u L=1u m=2\nV1 d 0 1\nV2 g 0 1\n",
                  "M1a d g 0 0 nch W=1u L=1u\nM1b d g 0 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1\n")


# --------------------------------------------------------------------------------- test_I1_final_contract.py B, G, K
def test_ctrl_relation_is_a_pseudo_net_and_graph_stays_bipartite():
    g = ref_graph(P("V1 a 0 1\nV2 b 0 1\nR1 a 0 1k\nR2 b 0 1k\nF1 out 0 V1 2\nR3 out 0 1k\n.end", "f"))
    assert all((u[0] == "D") != (v[0] == "D") for u, v in g.edges())
    shared = set(g[("D", "F1")]) & set(g[("D", "V1")])
    assert [n for n in shared if g.nodes[n]["label"].startswith("ctrl")]


def test_spectre_instance_syntax_sets_dialect_without_simulator_line():
    s = P("V1 (a 0) vsource dc=1\nR2 (a 0) resistor r=1M\n", "s", dialect="spectre")
    assert ref_equivalent(s, P("V1 a 0 1\nR2 a 0 1Meg", "p"))
    assert not ref_equivalent(s, P("V1 a 0 1\nR2 a 0 1M", "p"))


def test_drain_source_areas_on_one_net_compare_as_a_multiset():
    a = P("M1 x g x 0 nch W=1u L=1u ad=1p as=2p\nV1 g 0 1\nR1 x 0 1k\n.end", "a")
    b = P("M1 x g x 0 nch W=1u L=1u ad=2p as=1p\nV1 g 0 1\nR1 x 0 1k\n.end", "b")
    c = P("M1 x g x 0 nch W=1u L=1u ad=1p as=1p\nV1 g 0 1\nR1 x 0 1k\n.end", "c")
    assert ref_equivalent(a, b) and not ref_equivalent(a, c)
