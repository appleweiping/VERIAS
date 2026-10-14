"""VER-G (WP-B part 2) -- the graph / verification engine of src/n2s/graph.py.

Unit tests of the pieces ROUND3_PLAN.md §3.2 (row WP-B, graph part) asks for, independent of the other work packages
(round-2 parser, hand-built devices where the round-3 front end will produce them: K couplings, B/E/G references):
  A. 'topo' modes = round-2 semantics, WL-pruned, one shared mapping, timeout -> None
  B. 'full' graphs: bipartite, pseudo-nets for relations, name + signature labels, oriented roles
  C. equivalent(mode, binding): explicit modes, interface anchors, attributes / relations / cards
  D. the name-pinned engine: fast path with a checked witness == VF2, orbit enumeration and cap, undecided
  E. verify(): levels and counters; the unbound diagnostic
  F. round-2 call sites keep round-2 semantics (profile 'r2' bit-identity)
Run: PYTHONPATH=src python -m pytest -q tests/round3/test_VERG_engine.py
"""
from __future__ import annotations

import random
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if (ROOT / "src" / "n2s").exists():
    sys.path.insert(0, str(ROOT / "src"))

from n2s import graph as G  # noqa: E402
from n2s import semantics as S  # noqa: E402
from n2s.netlist import Circuit, Device, parse_netlist  # noqa: E402
from n2s.verdict import VerifyPolicy  # noqa: E402

OTA = """* 5T OTA
M1 n1 vinp ntail 0 nmos
M2 vout vinn ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 vout n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
.end"""
OTA_SWAPPED = OTA.replace("M1 n1 vinp", "M1 n1 vinX").replace("M2 vout vinn", "M2 vout vinp").replace("vinX", "vinn")
ISLAND = "V1 in 0 1\nR1 in 0 1k\nC1 a b 1p\nC2 a b 1p\n.end"
DIV = "V1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\n.end"
FDECK = "V1 a 0 1\nV2 b 0 1\nR1 a 0 1k\nR2 b 0 1k\nF1 out 0 V1 2\nR3 out 0 1k\n.end"


def P(text, name="c"):
    return parse_netlist(text, name)


def clone(c, ren=None, swap_ds=(), order=None, rename_dev=None, name=None):
    """Copy of c with nets renamed, MOS d/s exchanged on the named devices, devices reordered / renamed."""
    ren, rename_dev = ren or {}, rename_dev or {}
    devs = []
    for d in c.devices:
        pins = {r: ren.get(n, n) for r, n in d.pins.items()}
        if d.name in swap_ds and d.kind in ("nmos", "pmos"):
            pins["d"], pins["s"] = pins["s"], pins["d"]
        devs.append(Device(rename_dev.get(d.name, d.name), d.kind, pins, d.model, dict(d.params),
                           refs=dict(d.refs), letter=d.letter))
    if order is not None:
        devs = [devs[i] for i in order]
    return Circuit(name=name or c.name, devices=devs, ports=list(c.ports or []))


def trafo(k="0.99", l2=("b", "0"), with_k=True):
    devs = [Device("V1", "vsrc", {"p": "a", "n": "0"}, params={"value": "SINE(0 1 1k)"}),
            Device("L1", "ind", {"p": "a", "n": "0"}, params={"value": "10u"}),
            Device("L2", "ind", {"p": l2[0], "n": l2[1]}, params={"value": "10u"}),
            Device("R1", "res", {"p": "b", "n": "0"}, params={"value": "1k"})]
    if with_k:
        devs.append(Device("K1", "coupling", {}, refs={"l": [("L1",), ("L2",)], "k": S.canon_value(k)}, letter="K"))
    return Circuit("t", devs)


# ===================================================================================== A. topo modes (round 2, WL)
def _mutants(c, rng):
    """Pairs (variant, expected round-2 verdict unknown) used to compare WL-pruned VF2 with the round-2 VF2."""
    nets = c.nets()
    out = []
    for _ in range(6):
        ren = {n: f"x{rng.randrange(10 ** 6)}" for n in nets if n not in ("0",)}
        order = list(range(len(c.devices)))
        rng.shuffle(order)
        sw = {d.name for d in c.devices if rng.random() < 0.5}
        out.append(clone(c, ren=ren, swap_ds=sw, order=order))
    for d in c.devices:                                     # move one pin to another net
        for role in d.pins:
            for n in nets[:3]:
                if d.pins[role] != n:
                    m = clone(c)
                    next(x for x in m.devices if x.name == d.name).pins[role] = n
                    out.append(m)
                    break
            break
    return out


@pytest.mark.parametrize("text", [OTA, OTA_SWAPPED, ISLAND, DIV, FDECK,
                                  "M1 o i 0 0 nmos\nM2 o i vdd vdd pmos\nM3 o2 o 0 0 nmos\nM4 o2 o vdd vdd pmos\n"
                                  "M5 o3 o2 0 0 nmos\nM6 o3 o2 vdd vdd pmos\nM7 i o3 0 0 nmos\nM8 i o3 vdd vdd pmos\n"])
@pytest.mark.parametrize("mode", ["strict", "nobulk"])
def test_topo_equivalent_reproduces_round2_verdicts(text, mode):
    c = P(text)
    rng = random.Random(3)
    for v in _mutants(c, rng):
        assert G.topo_equivalent(c, v, mode) == G._r2_equivalent(c, v, mode)
        assert G.equivalent(c, v, "topo" if mode == "strict" else "topo_nobulk") == G._r2_equivalent(c, v, mode)


def test_topo_shared_mapping_is_an_isomorphism():
    c = P(OTA)
    v = clone(c, ren={"n1": "q1", "ntail": "q2", "vinp": "q3", "vinn": "q4"}, swap_ds={"M1", "M4"}, order=[4, 2, 0, 3, 1])
    tm = G.topo_match(c, v, "strict")
    assert tm.equivalent is True and tm.mapping is not None
    assert sorted(tm.mapping) == sorted(v.nets()) and sorted(tm.mapping.values()) == sorted(c.nets())
    back = clone(v, ren=tm.mapping)                        # renaming v's nets through the mapping gives c's graph
    assert G._r2_equivalent(c, back, "strict")
    assert G.topo_match(c, P(OTA.replace("M5 ntail vbias 0 0", "M5 ntail vbias vdd 0")), "strict").equivalent is False


def test_topo_timeout_gives_none_never_false():
    c = P(OTA)
    tm = G.topo_match(c, clone(c, order=[4, 3, 2, 1, 0]), "strict", timeout_s=0.0)
    assert tm.equivalent is None and tm.mapping is None
    assert G.topo_equivalent(c, c, "nobulk", timeout_s=0.0) is None
    assert G.equivalent(c, c, "topo", timeout_s=0.0) is False      # a timeout never counts as equivalent


def test_topo_rejects_on_colour_multisets_without_search():
    a = P("R1 a b 1k\nR2 b c 1k\nR3 c a 1k\nR4 d e 1k\nR5 e f 1k\nR6 f d 1k\n")     # two triangles
    b = P("R1 a b 1k\nR2 b c 1k\nR3 c d 1k\nR4 d e 1k\nR5 e f 1k\nR6 f a 1k\n")     # one hexagon
    tm = G.topo_match(a, b, "strict")
    assert tm.equivalent is False and G._r2_equivalent(a, b, "strict") is False


def test_topo_and_round2_graphs_are_identical():
    c = P(OTA)
    for m in ("strict", "nobulk"):
        g1, g2 = G.circuit_graph(c, m), G._topo_graph(c, m)
        assert list(g1.nodes(data=True)) == list(g2.nodes(data=True))
        assert list(g1.edges(data=True)) == list(g2.edges(data=True))
    assert list(G.circuit_graph(c, "topo_nobulk").edges(data=True)) == list(G._topo_graph(c, "nobulk").edges(data=True))


# ===================================================================================== B. full graphs
def test_full_graph_is_bipartite_with_ctrl_pseudo_net():
    g = G.circuit_graph(P(FDECK, "f"), "full")
    assert all((u[0] == "D") != (v[0] == "D") for u, v in g.edges())
    shared = set(g[("D", "F1")]) & set(g[("D", "V1")])
    assert [n for n in shared if str(g.nodes[n]["label"]).startswith("ctrl")]
    pk = next(n for n in shared if n[0] == "C")
    assert g[("D", "F1")][pk]["label"][0] == ("ctrl",) and g[("D", "V1")][pk]["label"][0] == ("sense",)


def test_full_graph_k_coupling_and_behavioural_references():
    g = G.circuit_graph(trafo(), "full")
    assert all((u[0] == "D") != (v[0] == "D") for u, v in g.edges())
    for lm in ("L1", "L2"):
        shared = set(g[("D", "K1")]) & set(g[("D", lm)])
        assert len(shared) == 1 and str(g.nodes[next(iter(shared))]["label"]).startswith("kref")
    # inductors coupled by K keep their p/n order; the uncoupled transformer does not
    assert {lab[0] for _, _, lab in g.edges(("D", "L2"), data="label")} == {("p",), ("n",), ("coupled",)}
    g0 = G.circuit_graph(trafo(with_k=False), "full")
    assert {lab[0] for _, _, lab in g0.edges(("D", "L2"), data="label")} == {("t",)}
    b = Device("B1", "generic", {"p": "o", "n": "0"}, letter="B", expr="I(V1)*2+V(a)",
               refs={"i_branches": [("V1",)], "v_nodes": ["A"]})      # V(A) names net 'a' (SPICE: case-insensitive)
    c = Circuit("b", [Device("V1", "vsrc", {"p": "a", "n": "0"}, params={"value": "1"}),
                      Device("R1", "res", {"p": "o", "n": "0"}, params={"value": "1k"}), b])
    gb = G.circuit_graph(c, "full")
    assert all((u[0] == "D") != (v[0] == "D") for u, v in gb.edges())
    lab = {v: d["label"][0] for _, v, d in gb.edges(("D", "B1"), data=True)}
    assert lab[("N", "a")] == ("vnode",) and any(r == ("isense",) for r in lab.values())


def test_full_graph_labels_carry_signatures_and_pin_records():
    a = P("M1 x g y 0 nch W=1u L=1u ad=1p as=2p\nV1 g 0 1\nR1 x 0 1k\nR2 y 0 1k\n")
    g = G.circuit_graph(a, "full")
    assert "nch" in g.nodes[("D", "M1")]["label"] and "w" in g.nodes[("D", "M1")]["label"]
    recs = {g[("D", "M1")][("N", n)]["label"][1] for n in ("x", "y")}
    assert recs == {("area=(v,1E-12)",), ("area=(v,2E-12)",)}


# ===================================================================================== C. equivalent modes
def test_equivalence_modes_are_explicit():
    a, b = P(OTA, "a"), P(OTA_SWAPPED, "b")
    assert G.equivalent(a, b, "topo") and G.topo_equivalent(a, b, "strict")
    assert G.equivalent(a, b, "strict") is False and G.equivalent(a, b, "bound") is False
    assert G.equivalent(a, P(OTA.replace("ntail", "tailnode"), "c"), "strict")
    assert G.equivalent(a, P(OTA.replace("n1", "zz1").replace("ntail", "zz2"), "c"), "strict")
    with pytest.raises(ValueError):
        G.equivalent(a, a, "exact")


@pytest.mark.parametrize("a,b", [
    ("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1Meg\nV1 a 0 1"),
    ("R1 a 0 1Meg\nV1 a 0 1", "R1 a 0 1M\nV1 a 0 1"),
    ("M1 d g 0 0 nch W=1u L=180n m=8\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch W=1u L=180n m=16\nV1 d 0 1\nV2 g 0 1"),
    ("H1 o 0 V1 1k\nV1 i 0 1\nR1 i 0 1k\nR2 o 0 1k", "H1 o 0 V1 2k\nV1 i 0 1\nR1 i 0 1k\nR2 o 0 1k"),
    ("V1 a 0 1\nR1 a 0 1k\nV2 b 0 2\nR2 b 0 3k\nF1 o 0 V1 2\nR3 o 0 1k",
     "V1 a 0 1\nR1 a 0 1k\nV2 b 0 2\nR2 b 0 3k\nF1 o 0 V2 2\nR3 o 0 1k"),
    ("V1 a 0 1\nR1 a b 1k\nC1 b 0 1p ic=0.5", "V1 a 0 1\nR1 a b 1k\nC1 0 b 1p ic=0.5"),
    ("M1 d g s 0 nch W=1u L=1u ad=1p as=2p\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k",
     "M1 s g d 0 nch W=1u L=1u ad=1p as=2p\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k"),
    ("M1 d g 0 0 nch W=1u L=1u m=2\nV1 d 0 1\nV2 g 0 1", "M1a d g 0 0 nch W=1u L=1u\nM1b d g 0 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1"),
])
def test_attribute_relation_and_orientation_changes_are_not_equivalent(a, b):
    assert G.equivalent(P(a, "a"), P(b, "b"), "strict") is False


@pytest.mark.parametrize("a,b", [
    ("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1000\nV1 a 0 1"),
    ("V1 a 0 1\nR1 a 0 1M", "V1 a 0 1\nR1 a 0 1m"),
    ("M1 d g s 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k", "M1 s g d 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k"),
    ("M1 d g s 0 nch W=1u L=1u ad=1p as=2p\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k",
     "M1 s g d 0 nch W=1u L=1u ad=2p as=1p\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k"),
    ("M1 x g x 0 nch W=1u L=1u ad=1p as=2p\nV1 g 0 1\nR1 x 0 1k", "M1 x g x 0 nch W=1u L=1u ad=2p as=1p\nV1 g 0 1\nR1 x 0 1k"),
    ("V1 a 0 1\nR1 a b 1k\nL1 b 0 1u", "V1 a 0 1\nR1 b a 1k\nL1 b 0 1u"),
    ("V1 a 0 DC 1.8\nR1 a 0 1k", "V1 a 0 1.8\nR1 a 0 1k"),
])
def test_equal_designs_stay_equivalent(a, b):
    assert G.equivalent(P(a, "a"), P(b, "b"), "strict")


def test_drain_source_area_multiset_on_one_net():
    a = P("M1 x g x 0 nch W=1u L=1u ad=1p as=2p\nV1 g 0 1\nR1 x 0 1k\n.end", "a")
    c = P("M1 x g x 0 nch W=1u L=1u ad=1p as=1p\nV1 g 0 1\nR1 x 0 1k\n.end", "c")
    assert not G.equivalent(a, c, "strict") and G.equivalent(a, c, "bound")


def test_k_coupling_orientation_and_coefficient():
    assert G.equivalent(trafo(), trafo(), "strict")
    assert not G.equivalent(trafo(), trafo(with_k=False), "strict")          # K1 missing: device bijection
    assert not G.equivalent(trafo(), trafo("0.5"), "strict")
    assert not G.equivalent(trafo(), trafo(l2=("0", "b")), "strict")         # reversed winding (dot convention)
    assert G.equivalent(trafo(with_k=False), trafo(l2=("0", "b"), with_k=False), "strict")


def test_spectre_syntax_values_read_by_their_dialect():
    s = P("V1 (a 0) vsource dc=1\nR1 (a 0) resistor r=1M\n", "s")
    assert G.value_dialect(next(d for d in s.devices if d.name == "R1")) == "spectre"
    assert G.equivalent(s, P("V1 a 0 1\nR1 a 0 1Meg", "p"), "strict")
    assert not G.equivalent(s, P("V1 a 0 1\nR1 a 0 1M", "p"), "strict")
    sm = P("simulator lang=spectre\nV1 (a 0) vsource dc=1\nR1 (a 0) resistor r=1m\n", "a")
    sM = P("simulator lang=spectre\nV1 (a 0) vsource dc=1\nR1 (a 0) resistor r=1M\n", "b")
    assert not G.equivalent(sm, sM, "strict")
    d = Device("R9", "res", {"p": "a", "n": "0"}, params={"value": "1M"}, dialect="spice")
    assert G.value_dialect(d) == "spice"


def test_interface_names_anchor_ports_and_rails_only():
    a = P(OTA, "a")
    names = G.interface_names(a)
    assert {"vinp", "vinn", "vout", "vbias", "vdd", "0"} <= names and not ({"n1", "ntail"} & names)
    a.ports = ["vinp", "n1"]                                  # declared ports replace the inference
    assert "n1" in G.interface_names(a) and "vinn" not in G.interface_names(a)
    two = P("M1 vo1 vin 0 0 nmos\nM2 vo1 vin dvdd dvdd pmos\nM3 avdd vo1 vout 0 nmos\nR1 vout 0 10k\n", "t")
    sw = P("M1 vo1 vin 0 0 nmos\nM2 vo1 vin avdd avdd pmos\nM3 dvdd vo1 vout 0 nmos\nR1 vout 0 10k\n", "u")
    assert G.topo_equivalent(two, sw) and not G.equivalent(two, sw, "strict")


def test_attributes_compared_when_both_circuits_carry_them():
    ref = P(DIV, "d")
    bare = Circuit("x", [Device(d.name, d.kind, dict(d.pins), "", {"inst": f"dev_{d.name}"}) for d in ref.devices])
    assert G.carries_attributes(ref) and not G.carries_attributes(bare)
    assert G.equivalent(ref, bare, "strict")                 # no values on one side: bound level
    v = G.verify(ref, bare)
    assert v.sound and v.exact_attr is False and not v.verified   # verify: the drawing lost the values


def test_cards_and_expressions_are_compared():
    a, b = P(DIV, "a"), P(DIV, "b")
    a.params, b.params = {"rb": "20k"}, {"rb": "30k"}
    assert not G.equivalent(a, b, "strict")
    b.params = {"rb": "20k"}
    assert G.equivalent(a, b, "strict")
    e1 = P("V1 a 0 1\nR1 a 0 {rb}\nR2 a 0 20k", "e1")
    e1.params = {"rb": "20k"}
    e2 = P("V1 a 0 1\nR1 a 0 20k\nR2 a 0 20k", "e2")
    e2.params = {"rb": "20k"}
    assert G.equivalent(e1, e1, "strict") and not G.equivalent(e1, e2, "strict")   # frozen expression: expr_preserved


# ===================================================================================== D. engine
def test_fast_path_and_vf2_agree_under_random_relabelings():
    c = P(OTA, "ota")
    rng = random.Random(7)
    for k in range(12):
        ren = {n: f"q{rng.randrange(10 ** 6)}" for n in ("n1", "ntail")}
        d = clone(c, ren=ren, swap_ds={x.name for x in c.devices if rng.random() < 0.5},
                  order=rng.sample(range(5), 5))
        if k % 2:
            d = clone(d, ren={"vinp": "vinn", "vinn": "vinp"})
        a = G.correspond(c, d, force_path="fast")
        b = G.correspond(c, d, force_path="vf2")
        assert (a.sound, a.mapping) == (b.sound, b.mapping), k
        assert a.sound is (k % 2 == 0) and not a.undecided and not b.undecided, k
        if a.sound:
            assert a.path == "fast" and b.path == "vf2" and a.orbit_size == b.orbit_size == 1
            assert {ren.get(n, n): n for n in c.nets()} == a.mapping


def test_orbit_of_a_symmetric_island_is_enumerated():
    c = P(ISLAND, "i")
    for fp in ("fast", "vf2", None):
        m = G.correspond(c, c, force_path=fp)
        assert m.sound and m.orbit_size == 2 and m.orbit_capped is False, fp
        assert m.mapping == {"in": "in", "0": "0", "a": "a", "b": "b"}
        assert {"in": "in", "0": "0", "a": "b", "b": "a"} in m.orbit
    v = G.verify(c, c)
    assert v.orbit_size == 2 and v.verified


def test_orbit_cap():
    text = "V1 in 0 1\nR1 in 0 1k\n" + "".join(f"C{i}a a{i} b{i} 1p\nC{i}b a{i} b{i} 1p\n" for i in range(7))
    c = P(text, "cap")
    m = G.correspond(c, c, orbit_cap=64)
    assert m.sound and m.orbit_size == 64 and m.orbit_capped is True
    m2 = G.correspond(c, c, orbit_cap=200)
    assert m2.orbit_size == 128 and m2.orbit_capped is False


def test_timeout_is_undecided_and_never_sound():
    c = P(OTA, "ota")
    m = G.correspond(c, clone(c, order=[4, 3, 2, 1, 0]), force_path="vf2", timeout_s=0.0)
    assert m.undecided and not m.sound and "VerifyUndecided" in {i.code for i in m.issues}
    v = G.verify(c, c, VerifyPolicy(timeout_s=0.0, force_path="vf2"))
    assert v.undecided and not v.sound and not v.verified


def test_forced_contradiction_is_decided_by_the_fast_path():
    a, b = P(OTA, "a"), P(OTA_SWAPPED, "b")
    m = G.correspond(a, b, force_path="fast")
    assert m.sound is False and m.undecided is False and m.path in ("fast", "pre")
    assert any("vinp" in d or "M1" in d for d in m.diagnostics), m.diagnostics


def test_device_bijection_errors():
    c = P(OTA, "ota")
    codes = lambda d: {i.code for i in G.correspond(c, d).issues}      # noqa: E731
    assert "DeviceMissing" in codes(Circuit("x", [x for x in clone(c).devices if x.name != "M5"]))
    assert "DeviceUnknown" in codes(clone(c, rename_dev={"M5": "M9"}))
    assert "DeviceDuplicate" in codes(clone(c, rename_dev={"M5": "M4"}))
    bad = clone(c)
    bad.devices[0].kind = "pmos"
    assert "DeviceKindMismatch" in codes(bad)
    assert G.correspond(c, clone(c, rename_dev={d.name: d.name.lower() for d in c.devices})).sound   # case-insensitive


def test_explicit_binding_anchors_drawn_nets_by_visible_name():
    c = P(OTA, "ota")
    ids = {n: f"#{i}" for i, n in enumerate(c.nets())}
    d = clone(c, ren=ids)                                    # drawn net ids carry no name
    vis = {ids[n]: n for n in ("vinp", "vinn", "vout", "vdd", "0")}
    m = G.correspond(c, d, {"devices": {}, "nets": vis})
    assert m.sound and m.mapping == {v: k for k, v in ids.items()}
    wrong = dict(vis)
    wrong[ids["vinp"]], wrong[ids["vinn"]] = "vinn", "vinp"   # visible names exchanged on the drawing
    assert G.correspond(c, d, {"devices": {}, "nets": wrong}).sound is False
    assert G.correspond(c, d, {"devices": {}, "nets": {}}).sound    # nothing visible: nets free


def test_drawn_references_resolve_through_the_device_binding():
    ref = P(FDECK, "f")
    ids = {d.name: f"cell{i}" for i, d in enumerate(ref.devices)}
    drawn = clone(ref, rename_dev=ids)          # drawn devices are cell ids; F1's ctrl still names V1 (reference name)
    b = {"devices": {v: k for k, v in ids.items()}, "nets": {n: n for n in ref.nets()}}
    assert G.correspond(ref, drawn, b, attrs=True).sound
    wrong = dict(b, devices={**b["devices"], ids["V1"]: "V2", ids["V2"]: "V1"})
    assert G.correspond(ref, drawn, wrong, attrs=False).sound is False   # anchored nets a/b no longer fit


def test_name_pinned_engine_is_fast_on_a_large_circuit():
    lines = ["V1 vdd 0 1.8", "Vin in0 0 0.9"]
    for i in range(200):
        lines.append(f"M{i}a x{i} in{i} 0 0 nch W={1 + i % 3}u L=1u")      # x<i>: internal nets (not anchored)
        lines.append(f"M{i}b x{i} in{i} vdd vdd pch W={2 + i % 5}u L=1u")
        lines.append(f"R{i} x{i} in{i + 1} 1k")
        lines.append(f"C{i} in{i + 1} 0 {1 + i % 7}p")
    c = P("\n".join(lines), "big")
    d = clone(c, ren={f"x{i}": f"n{i}" for i in range(200)}, swap_ds={f"M{i}a" for i in range(0, 200, 3)},
              order=list(reversed(range(len(c.devices)))))
    t0 = time.perf_counter()
    v = G.verify(c, d)
    assert v.verified and v.stats["path"] == "fast"
    assert time.perf_counter() - t0 < 10.0
    t0 = time.perf_counter()
    assert G.correspond(c, d, force_path="vf2", attrs=True).sound
    assert time.perf_counter() - t0 < 20.0


# ===================================================================================== E. verify
def test_verify_levels_and_counters():
    ref = P(DIV, "div")
    v = G.verify(ref, P(DIV, "div"))
    assert v.sound and v.exact_attr is True and v.verified and v.mapping == {"vin": "vin", "vout": "vout", "0": "0"}
    st = v.stats
    assert st["attr_total"] == st["attr_preserved"] == 3 and st["attr_precision"] == st["attr_recall"] == 1.0
    v2 = G.verify(ref, P(DIV.replace("R2 vout 0 2k", "R2 vout 0 1Meg"), "div"))
    assert v2.sound and v2.exact_attr is False and not v2.verified
    assert "AttrMismatch" in v2.codes() and v2.stats["attr_preserved"] == 2
    assert any("R2" in str(x) for x in v2.stats["attr_mismatches"])
    ag = P("M1 n1 vinp nt 0 nmos\nM2 vout vinn nt 0 nmos\nM3 n1 n1 vdd vdd pmos\nM4 vout n1 vdd vdd pmos\n"
           "M5 nt vb 0 0 nmos\n", "ag")
    va = G.verify(ag, ag)
    assert va.exact_attr is None and va.verified and va.stats["attr_total"] == 0
    assert G.verify(ref, clone(ref, rename_dev={"R1": "R2", "R2": "R1"})).sound is False   # anchored nets: unsound
    par = P("M1 d g s 0 nch W=1u L=1u\nM2 d g s 0 nch W=4u L=1u\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k\n", "par")
    vs = G.verify(par, clone(par, rename_dev={"M1": "M2", "M2": "M1"}))   # texts swapped between parallel devices
    assert vs.sound and vs.exact_attr is False and not vs.verified      # topology fits, sizes do not
    vn = G.verify(P(OTA, "a"), P(OTA_SWAPPED, "b"))
    assert not vn.sound and "NoCorrespondence" in vn.codes() and vn.stats["diagnostics"]


def test_unbound_diagnostic_never_needs_names():
    ref = P(DIV, "div")
    anon = clone(ref, rename_dev={"V1": "u1", "R1": "u2", "R2": "u3"})
    assert G.verify(ref, anon).sound is False
    assert G.unbound_equivalent(ref, anon) is True
    assert G.unbound_equivalent(ref, clone(P(DIV.replace("1k", "2k").replace("R2 vout 0 2k", "R2 vout 0 1k")),
                                           rename_dev={"V1": "u1", "R1": "u2", "R2": "u3"})) is False


# ===================================================================================== F. round-2 call sites
def _call_as(module_name, src, **ns):
    g = {"__name__": module_name, **ns}
    exec(compile(src, f"<{module_name}>", "exec"), g)
    return g["out"]


@pytest.mark.parametrize("module", sorted(G.LEGACY_CALLERS))
def test_round2_call_sites_keep_round2_semantics(module):
    a, b = P(OTA, "a"), P(OTA_SWAPPED, "b")
    src = "from n2s.graph import equivalent, iso_net_mapping\nout = (equivalent(a, b, 'strict'), " \
          "equivalent(a, b, 'nobulk'), iso_net_mapping(a, b, 'strict'))"
    eq_s, eq_n, mp = _call_as(module, src, a=a, b=b)
    assert eq_s is True and eq_n is True and mp == G._r2_iso_net_mapping(a, b, "strict")
    assert _call_as(module, "from n2s.graph import equivalent\nout = equivalent(a, b, 'attr')", a=a, b=b) is False


def test_round3_call_sites_get_the_contract():
    a, b = P(OTA, "a"), P(OTA_SWAPPED, "b")
    out = _call_as("n2s.binding", "from n2s.graph import equivalent\nout = equivalent(a, b, 'strict')", a=a, b=b)
    assert out is False and G.equivalent(a, b, "strict") is False


def test_iso_net_mapping_respects_names():
    fd = P("M1 voutn vinp ntail 0 nmos\nM2 voutp vinn ntail 0 nmos\nR1 vdd voutn 10k\nR2 vdd voutp 10k\n"
           "M5 ntail vbias 0 0 nmos\n", "fd")
    m = G.iso_net_mapping(fd, clone(fd, order=[1, 0, 2, 3, 4]), "strict")
    assert m is not None and all(k == v for k, v in m.items())
    assert G.iso_net_mapping(P(OTA), P(OTA_SWAPPED), "strict") is None
    assert G.iso_net_mapping(P(OTA), P(OTA_SWAPPED), "topo") is not None


def test_secondary_metrics_stay_topological():
    a = P(DIV, "a")
    b = P(DIV.replace("R1 vin vout 1k", "R1 vin vout 7k"), "b")
    assert G.ged_similarity(a, b, "strict") == 100.0 and G.connection_f1(a, b, "strict") == 1.0
