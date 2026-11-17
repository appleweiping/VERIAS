"""Verification v2 (src/n2s/verify.py): name-bound comparison with blame, anonymous isomorphism, partial credit,
Netgen LVS and the stage-twice determinism gate. Fast, deterministic, no network, no LLM."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from n2s import verify as V  # noqa: E402
from n2s.drawing import DDevice, DLabel, DPin, Drawing  # noqa: E402
from n2s.netlist import Circuit, Device, parse_netlist  # noqa: E402

OTA = """* 5T OTA with a feedback RC
M1 n1 inp tail 0 nmos w=1u l=0.5u
M2 out inn tail 0 nmos w=1u l=0.5u
M3 n1 n1 vdd vdd pmos w=2u l=0.5u
M4 out n1 vdd vdd pmos w=2u l=0.5u
M5 tail bias 0 0 nmos w=4u l=1u
R1 out fb 10k
C1 fb 0 1p
.end
"""

HIER = """* two inverters
.subckt inv in out vdd gnd
M1 out in gnd gnd nmos w=1u l=0.18u
M2 out in vdd vdd pmos w=2u l=0.18u
.ends inv
X1 a b vdd 0 inv
X2 b c vdd 0 inv
.end
"""


def ota():
    return parse_netlist(OTA, "ota")


def rename_nets(c: Circuit, mapping: dict) -> Circuit:
    c = copy.deepcopy(c)
    for d in c.devices:
        d.pins = {r: mapping.get(n, n) for r, n in d.pins.items()}
    c.ports = [mapping.get(p, p) for p in c.ports]
    return c


def swap(c: Circuit, dev: str, a: str, b: str) -> None:
    d = c.device(dev)
    d.pins[a], d.pins[b] = d.pins[b], d.pins[a]


# ============================================================================ numbers
@pytest.mark.parametrize("tok,val", [("1u", 1e-6), ("1e-6", 1e-6), ("1MEG", 1e6), ("1meg", 1e6), ("1m", 1e-3),
                                     ("1M", 1e-3), ("10pF", 1e-11), ("2.5ns", 2.5e-9), ("1mil", 25.4e-6),
                                     ("5V", 5.0), ("10k", 1e4), (".5", 0.5), ("-3", -3.0)])
def test_parse_number(tok, val):
    assert V.parse_number(tok) == pytest.approx(val, rel=1e-12)


@pytest.mark.parametrize("tok", ["1x", "4k7", "1e", "w*2", "{w}", "", "2N3904"])
def test_parse_number_rejects(tok):
    assert V.parse_number(tok) is None


def test_values_equal():
    assert V.values_equal("1u", "1e-6")
    assert not V.values_equal("1u", "2u")
    assert not V.values_equal("1meg", "1m")
    assert V.values_equal("1MEG", "1e6")
    assert V.values_equal("DC 1.8", "dc 1800m")
    assert V.values_equal("{W*2}", "{w*2}")           # expressions textually, SPICE case-insensitive
    assert not V.values_equal("{wn}", "{wp}")
    assert not V.values_equal("{2*w}", "{w*2}")


# ============================================================================ compare_named
def test_identity_ok():
    src = ota()
    r = V.compare_named(src, copy.deepcopy(src))
    assert r.ok and bool(r) and r.diffs == []
    assert r.counts["devices"] == 7 and r.counts["nets"] == 9
    assert r.swapped == [] and r.renamed == []
    i = V.iso(src, copy.deepcopy(src))
    assert i.exact is True and i.mapping["devices"]["M3"] == "M3"
    assert V.device_type_f1(src, src) == 1.0 and V.connection_f1(src, src) == 1.0


def test_renamed_internal_nets_ok():
    src = ota()
    dr = rename_nets(src, {"n1": "net7", "tail": "x_tail", "fb": "net3"})
    r = V.compare_named(src, dr)
    assert r.ok, [str(d) for d in r.diffs]
    assert ("n1", "net7") in r.renamed and r.net_map["tail"] == "x_tail"
    assert V.iso(src, dr).exact is True


def test_swapped_ds_and_rcl_ends_ok():
    src = ota()
    dr = copy.deepcopy(src)
    swap(dr, "M3", "d", "s")
    swap(dr, "M1", "d", "s")
    swap(dr, "R1", "p", "n")
    swap(dr, "C1", "p", "n")
    r = V.compare_named(src, dr)
    assert r.ok, [str(d) for d in r.diffs]
    assert r.swapped == ["C1", "M1", "M3", "R1"]
    assert V.iso(src, dr).exact is True
    strict = V.iso(src, dr, strict_ds=True)
    assert strict.exact is False and strict.mode == "strict"
    assert V.iso(src, dr).mode == "lenient"


def test_transmission_gate_orientation_search():
    """Parallel NMOS/PMOS between the same two nets, only one drawn swapped: the orientations must be searched
    jointly (binding both straight would contradict the injective map)."""
    src = parse_netlist("M1 a ctl b 0 nmos\nM2 a ctlb b vdd pmos\nR1 b c 1k\n.end\n")
    dr = copy.deepcopy(src)
    swap(dr, "M2", "d", "s")
    dr = rename_nets(dr, {"a": "p", "b": "q"})
    r = V.compare_named(src, dr)
    assert r.ok, [str(d) for d in r.diffs]
    assert r.swapped == ["M2"]


def test_orientation_backtracking():
    """No fixed pin pins the resistor chain: a straight first guess for R1 dead-ends and must be undone."""
    src = parse_netlist("R1 a b 1k\nR2 b c 1k\n.end\n")
    dr = Circuit("d", [Device("R1", "res", {"p": "x", "n": "y"}, "", {"value": "1k"}),
                       Device("R2", "res", {"p": "x", "n": "z"}, "", {"value": "1k"})])
    r = V.compare_named(src, dr)
    assert r.ok, [str(d) for d in r.diffs]
    assert r.swapped == ["R1"] and r.net_map == {"a": "y", "b": "x", "c": "z"}


def test_split_net_blamed():
    src = ota()
    dr = copy.deepcopy(src)
    dr.device("M4").pins["g"] = "n_stray"          # M4 gate cut off from the mirror node
    r = V.compare_named(src, dr)
    assert not r.ok
    splits = r.by_kind("split_net")
    assert len(splits) == 1 and not r.by_kind("merged_net")
    sp = splits[0]
    assert sp.src_net == "n1"
    assert list(sp.groups) == ["n1", "n_stray"]
    assert sp.groups["n_stray"] == [("M4", "g")]
    assert sorted(sp.groups["n1"]) == [("M1", "d"), ("M3", "d"), ("M3", "g")]
    assert sp.blame() == ["M4.g"] and r.blame() == ["M4.g"]
    assert "n_stray" in str(sp)


def test_merged_net_blamed():
    src = ota()
    dr = rename_nets(src, {"inn": "inp"})           # the two inputs shorted
    r = V.compare_named(src, dr)
    assert not r.ok and not r.by_kind("split_net")
    (mg,) = r.by_kind("merged_net")
    assert mg.drawn_net == "inp" and mg.src_nets == ["inn", "inp"]
    assert mg.terminals_by_src == {"inp": [("M1", "g")], "inn": [("M2", "g")]}
    assert mg.blame() == ["M2.g"]


def test_moved_terminal_gives_split_and_merge():
    src = ota()
    dr = copy.deepcopy(src)
    dr.device("M2").pins["d"] = "n1"                # M2 drain wired to the mirror node instead of out
    r = V.compare_named(src, dr)
    kinds = sorted(d.kind for d in r.diffs)
    assert kinds == ["merged_net", "split_net"]
    (sp,) = r.by_kind("split_net")
    (mg,) = r.by_kind("merged_net")
    assert sp.src_net == "out" and sp.groups["n1"] == [("M2", "d")]
    assert mg.drawn_net == "n1" and mg.blame() == ["M2.d"]


def test_unconnected_drawn_pin_is_a_split():
    src = ota()
    dr = copy.deepcopy(src)
    dr.device("M5").pins["g"] = ""
    dr.device("M1").pins["g"] = ""
    r = V.compare_named(src, dr)
    # bias and inp have one terminal each: an open pin there is a dangling net (no split); nothing else changes
    assert r.ok, [str(d) for d in r.diffs]
    dr.device("M2").pins["d"] = ""                  # out has three terminals: one open pin splits it
    r = V.compare_named(src, dr)
    (sp,) = r.by_kind("split_net")
    assert sp.src_net == "out" and sp.blame() == ["M2.d"]


def test_params_reported():
    src = ota()
    dr = copy.deepcopy(src)
    dr.device("M1").params["w"] = "1e-6"            # equal by value
    dr.device("M2").params["w"] = "2u"              # differs
    dr.device("R1").params["value"] = "10K"         # equal
    dr.device("M5").params["m"] = "1"               # default multiplier: equal
    dr.device("M3").params["inst"] = "dev_M3"       # provenance key added by the round-2 extractor: ignored
    r = V.compare_named(src, dr)
    (pm,) = r.diffs
    assert isinstance(pm, V.ParamMismatch)
    assert (pm.device, pm.name, pm.src, pm.drawn) == ("M2", "w", "1u", "2u") and pm.blame() == ["M2"]
    assert V.compare_named(src, dr, params=False).ok

    rsrc = parse_netlist("R1 a b 1meg\nR2 b 0 1m\n.end\n")
    rdr = copy.deepcopy(rsrc)
    rdr.device("R1").params["value"] = "1m"
    rdr.device("R2").params["value"] = "1MEG"
    r = V.compare_named(rsrc, rdr)
    assert sorted((d.device, d.src, d.drawn) for d in r.by_kind("param_mismatch")) == \
        [("R1", "1meg", "1m"), ("R2", "1m", "1MEG")]

    dr = copy.deepcopy(src)
    del dr.device("M3").params["l"]
    dr.device("M4").params["nf"] = "2"
    r = V.compare_named(src, dr)
    got = sorted((d.device, d.name, d.src, d.drawn) for d in r.diffs)
    assert got == [("M3", "l", "0.5u", None), ("M4", "nf", None, "2")]


def test_device_level_diffs():
    src = ota()
    dr = copy.deepcopy(src)
    dr.devices = [d for d in dr.devices if d.name != "M5"]
    dr.devices.append(Device("M6", "nmos", {"d": "tail", "g": "bias", "s": "0", "b": "0"}, "nmos", {}))
    dr.device("M1").model = "nch"
    c1 = dr.device("C1")
    c1.kind = "res"
    r = V.compare_named(src, dr)
    kinds = sorted(d.kind for d in r.diffs)
    assert kinds == ["extra_device", "kind_mismatch", "missing_device", "model_mismatch"], [str(d) for d in r.diffs]
    assert r.by_kind("missing_device")[0].device == "M5"
    assert r.by_kind("extra_device")[0].device == "M6"
    km = r.by_kind("kind_mismatch")[0]
    assert (km.device, km.src, km.drawn) == ("C1", "cap", "res")
    mm = r.by_kind("model_mismatch")[0]
    assert (mm.device, mm.src, mm.drawn) == ("M1", "nmos", "nch")
    assert sorted(r.blame()) == ["C1", "M1", "M5", "M6"]
    d = r.to_dict()
    assert d["ok"] is False and {x["kind"] for x in d["diffs"]} == set(kinds)


def test_names_case_and_element_letter():
    src = parse_netlist("M1 d g 0 0 nmos\nR5 d vdd 1k\n.end\n")
    dr = copy.deepcopy(src)
    dr.device("M1").name = "m1"
    src2 = copy.deepcopy(src)
    src2.device("R5").name = "5"                    # Spectre-style name without the element letter
    assert V.compare_named(src, dr).ok
    assert V.compare_named(src2, src).ok


def test_rails_keep_their_names():
    src = parse_netlist("M1 out in vdd vdd pmos\nM2 out in 0 0 nmos\n.end\n")
    r = V.compare_named(src, rename_nets(src, {"vdd": "n_sup"}))
    (rm,) = r.diffs
    assert isinstance(rm, V.RailMismatch) and (rm.src_net, rm.drawn_net) == ("vdd", "n_sup")
    assert sorted(rm.blame()) == ["M1.b", "M1.s"]
    assert V.compare_named(src, rename_nets(src, {"vdd": "n_sup"}), rails=False).ok
    # a supply and a signal trading names (one terminal moved across a d/s pair) is caught
    src = parse_netlist("M0 vout g vss vss nmos\nM1 vdd g vout vss nmos\n.end\n")
    dr = copy.deepcopy(src)
    dr.device("M0").pins["d"] = "vdd"
    assert {d.kind for d in V.compare_named(src, dr).diffs} == {"rail_mismatch"}
    assert V.iso(src, dr).exact is False


def test_rail_seeds_steer_symmetric_orientation():
    """R, L and C in parallel between a signal and ground, all drawn with their ends exchanged: the only consistent
    maps are 'all straight' or 'all swapped'; the ground must keep its name, so the right one is chosen."""
    src = parse_netlist("R0 iin1 vss 1k\nL0 iin1 vss 1n\nC0 iin1 vss 1p\n.end\n")
    dr = copy.deepcopy(src)
    for name in ("R0", "L0", "C0"):
        swap(dr, name, "p", "n")
    r = V.compare_named(src, dr)
    assert r.ok and r.net_map == {"iin1": "iin1", "vss": "vss"} and r.swapped == ["C0", "L0", "R0"]


def test_ports_checked():
    src = parse_netlist(HIER).subckts["inv"]
    assert src.ports == ["in", "out", "vdd", "gnd"]
    assert V.compare_named(src, copy.deepcopy(src)).ok

    dr = copy.deepcopy(src)
    dr.ports = ["in", "out", "gnd"]
    r = V.compare_named(src, dr)
    assert [(d.kind, d.port) for d in r.diffs] == [("port_missing", "vdd")]

    dr = rename_nets(src, {"in": "out", "out": "in"})   # same pins, but the nets they name are exchanged
    dr.ports = ["in", "out", "vdd", "gnd"]
    r = V.compare_named(src, dr)
    pn = sorted((d.port, d.expected, d.actual) for d in r.by_kind("port_net_mismatch"))
    assert pn == [("in", "out", "in"), ("out", "in", "out")]

    dr = copy.deepcopy(src)
    dr.ports = ["in", "out", "vdd", "gnd", "spare"]
    r = V.compare_named(src, dr)
    assert [(d.kind, d.port) for d in r.diffs] == [("extra_port", "spare")]


def test_ground_aliases_only_exact():
    src = parse_netlist("M1 d1 g1 0 0 nmos\nM2 d2 g2 gnd gnd nmos\n.end\n")
    dr = rename_nets(src, {"gnd": "0"})
    assert V.compare_named(src, dr).ok                # 0 and gnd are one node
    assert V.iso(src, dr).exact is True

    src = parse_netlist("M1 d1 g1 0 0 nmos\nM2 d2 g2 vss vss nmos\n.end\n")
    dr = rename_nets(src, {"vss": "0"})
    r = V.iso(src, dr)
    assert r.exact is False                           # vss kept distinct from 0 when both appear
    (mg,) = V.compare_named(src, dr).by_kind("merged_net")
    assert mg.src_nets == ["0", "vss"]

    only_vss = parse_netlist("M1 d1 g1 vss vss nmos\n.end\n")
    only_0 = parse_netlist("M1 d1 g1 0 0 nmos\n.end\n")
    assert V.iso(only_vss, only_0).exact is True      # a single ground in either spelling: same rail class
    assert V.iso(only_0, parse_netlist("M1 d1 g1 n7 n7 nmos\n.end\n")).exact is False   # rail vs signal


# ============================================================================ iso: bodies, budget
CASCODE = "M1 x g1 tail {b1} nmos\nM2 out g2 x {b2} nmos\nM3 out pb vdd vdd pmos\nM4 tail bias 0 0 nmos\n.end\n"


def test_body_auto_rule():
    conv = parse_netlist(CASCODE.format(b1="0", b2="0"))              # bodies on their rail
    src_tied = parse_netlist(CASCODE.format(b1="tail", b2="x"))       # bodies tied to sources
    other = parse_netlist(CASCODE.format(b1="tail", b2="tail"))       # different non-rail bodies

    r = V.iso(conv, src_tied, body="compare")
    assert r.exact is False and r.bodies_only is True and not r.bodies_ignored
    r = V.iso(conv, src_tied)                          # auto: one side has all bodies on their rail -> ignored
    assert r.exact is True and r.bodies_ignored
    assert V.iso(conv, src_tied, body="ignore").exact is True

    r = V.iso(src_tied, other)                         # auto: neither side default -> bodies compared
    assert r.exact is False and r.bodies_only is True and not r.bodies_ignored

    unwritten = copy.deepcopy(src_tied)
    for d in unwritten.devices:
        del d.pins["b"]
    r = V.iso(other, unwritten)                        # auto: one side leaves bodies unwritten -> ignored
    assert r.exact is True and r.bodies_ignored
    r = V.iso(other, unwritten, body="compare")
    assert r.exact is False and r.bodies_only is True
    assert V.ignore_bodies(conv, conv) and not V.ignore_bodies(src_tied, other)
    with pytest.raises(ValueError):
        V.iso(conv, conv, body="maybe")


def test_iso_rejects_real_difference():
    src = ota()
    dr = copy.deepcopy(src)
    dr.device("M4").pins["g"] = "out"
    r = V.iso(src, dr)
    assert r.exact is False and not r.budget_exceeded and r.bodies_only is False and r.reason


def ring(n: int, prefix: str = "n") -> Circuit:
    """A ring oscillator of n identical inverters: rotationally symmetric, so colour refinement cannot tell the
    stages apart and the search has to choose."""
    lines = []
    for i in range(n):
        a, b = f"{prefix}{i}", f"{prefix}{(i + 1) % n}"
        lines += [f"MN{i} {b} {a} 0 0 nmos w=1u", f"MP{i} {b} {a} vdd vdd pmos w=2u"]
    return parse_netlist("\n".join(lines) + "\n.end\n")


def test_iso_budget_is_not_a_mismatch():
    src = ring(5)
    r = V.iso(src, ring(5, "x"), budget=3)
    assert r.exact is None and r.budget_exceeded is True and r.mapping is None
    assert not bool(r) and r.exact is not False and "budget" in r.reason
    assert V.iso(src, src).budget_exceeded is False


def test_iso_symmetric_ring():
    """Rings: exact (VF2 on refined colours, individualization-refinement if VF2 runs long); a broken ring or a
    ring of a different length is a mismatch, not a budget hit."""
    src = ring(9)
    dr = ring(9, "x")
    dr.devices = dr.devices[5:] + dr.devices[:5]
    r = V.iso(src, dr)
    assert r.exact is True and len(r.mapping["devices"]) == 18
    bad = copy.deepcopy(dr)
    bad.device("MP3").pins["g"] = "x5"
    r = V.iso(src, bad)
    assert r.exact is False and not r.budget_exceeded
    assert V.iso(ring(6), parse_netlist(ring(3).to_spice() + "\n" + ring(3, "y").to_spice())).exact is False


def test_iso_individualization_fallback_direct():
    """The individualization-refinement engine alone (as used after a VF2 budget slice) on a symmetric ring."""
    ga = V.iso_graph(ring(7))
    gb = V.iso_graph(ring(7, "z"))
    ref = V._refine_labels(ga, gb, {n: a["col"] for n, a in ga.nodes(data=True)},
                           {n: a["col"] for n, a in gb.nodes(data=True)})
    assert ref is not None and len(set(ref[0].values())) < ga.number_of_nodes()     # not discrete: symmetric
    found, visits = V._ir_search(ga, gb, ref[0], ref[1], 100_000)
    assert isinstance(found, dict) and len(found) == ga.number_of_nodes() and visits > 0
    for u1, u2, e in ga.edges(data=True):
        assert gb[found[u1]][found[u2]]["lab"] == e["lab"]
    assert V._ir_search(ga, gb, ref[0], ref[1], 1)[0] is None                      # budget, not a verdict


def test_iso_symmetric_chain_fast():
    """50 identical inverters in a chain: exact within the default budget, quickly."""
    lines = []
    for i in range(50):
        lines += [f"M{i}n n{i + 1} n{i} 0 0 nmos w=1u", f"M{i}p n{i + 1} n{i} vdd vdd pmos w=2u"]
    src = parse_netlist("\n".join(lines) + "\n.end\n")
    dr = copy.deepcopy(src)
    dr.devices.reverse()
    dr = rename_nets(dr, {f"n{i}": f"w{i}" for i in range(1, 50)})
    assert V.iso(src, dr).exact is True
    assert V.compare_named(src, dr).ok


# ============================================================================ hierarchy
def test_hierarchy_flattened_and_by_definition():
    src = parse_netlist(HIER)
    r = V.compare_named(src, copy.deepcopy(src))
    assert r.ok and r.scopes == ["", "inv"] and r.counts["devices"] == 4
    assert V.iso(src, copy.deepcopy(src)).exact is True

    dr = copy.deepcopy(src)
    dr.subckts["inv"].device("M2").pins["g"] = "out"   # error inside the definition
    r = V.compare_named(src, dr)
    assert not r.ok
    scopes = {d.scope for d in r.diffs}
    assert scopes == {"", "inv"}
    inv = [d for d in r.diffs if d.scope == "inv"]
    assert {d.kind for d in inv} == {"split_net", "merged_net"}
    assert any("M2.g" in d.blame() for d in inv)
    flat = [d for d in r.diffs if d.scope == ""]
    assert any("X1.M2.g" in d.blame() for d in flat) and any("X2.M2.g" in d.blame() for d in flat)
    ir = V.iso(src, dr)
    assert ir.exact is False and ir.scopes["inv"].exact is False

    flat_drawing = V.cell(src, "inv")                 # a drawn cell checked against the deck's definition
    assert V.compare_named(flat_drawing, copy.deepcopy(flat_drawing)).ok
    dr = copy.deepcopy(src)
    dr.subckts["inv"].ports = ["out", "in", "vdd", "gnd"]
    r = V.compare_named(src, dr)
    assert "port_order" in {d.kind for d in r.diffs if d.scope == "inv"}


def test_hierarchy_definition_missing():
    src = parse_netlist(HIER)
    dr = copy.deepcopy(src)
    dr.subckts["buf"] = dr.subckts.pop("inv")
    for d in dr.devices:
        d.model = "buf"
    r = V.compare_named(src, dr)
    kinds = {d.kind for d in r.diffs}
    assert {"missing_subckt", "extra_subckt"} <= kinds
    assert V.iso(src, dr).exact is False


# ============================================================================ drawing IR integration
def test_drawing_to_circuit_roundtrip():
    src = parse_netlist("M1 out in 0 0 nmos w=1u\nR1 out vdd 10k\n.end\n")
    dr = Drawing("inv_r")
    dr.devices["M1"] = DDevice("M1", "nmos", pins={r: DPin(r, x, y, n) for r, x, y, n in
                                                     (("d", 0, 0, "out"), ("g", -20, 20, "in"),
                                                      ("s", 0, 40, "0"), ("b", 20, 20, "0"))},
                               model="nmos", params={"w": "1e-6"})
    dr.devices["R1"] = DDevice("R1", "res", pins={"p": DPin("p", 0, -60, "vdd"), "n": DPin("n", 0, -20, "out")},
                               params={"value": "10K"})
    dr.labels.append(DLabel("in", -40, 20, "port"))
    r = V.compare_named(src, dr.to_circuit())
    assert r.ok, [str(d) for d in r.diffs]
    assert r.swapped == ["R1"]


# ============================================================================ partial credit
def test_partial_credit_f1():
    src = ota()
    dr = copy.deepcopy(src)
    dr.device("M4").pins["g"] = "out"
    assert V.device_type_f1(src, dr) == 1.0
    cf = V.connection_f1(src, dr)
    assert 0.5 < cf < 1.0
    dr2 = copy.deepcopy(src)
    dr2.devices = dr2.devices[:-1]
    assert V.device_type_f1(src, dr2) == pytest.approx(2 * 6 / 13)
    assert V.connection_f1(src, dr2) < 1.0
    assert V.connection_f1(src, rename_nets(src, {"n1": "zz"})) == 1.0


# ============================================================================ Netgen
NG_A = """* a
.subckt inv in out vdd gnd
M1 out in gnd gnd nmos w=1u l=0.18u
M2 out in vdd vdd pmos w=2u l=0.18u
R1 out gnd 10k
.ends inv
.end
"""
NG_B = """* b: other order, d/s and R ends swapped, values spelled differently
.subckt inv in out vdd gnd
R1 gnd out 1e4
M2 vdd in out vdd pmos w=2e-6 l=0.18u
M1 out in gnd gnd nmos w=1u l=180n
.ends inv
.end
"""

needs_netgen = pytest.mark.skipif(V.find_netgen() is None, reason="netgen not installed")


@needs_netgen
def test_netgen_equivalent_decks():
    r = V.netgen_lvs(NG_A, NG_B, "inv", "inv")
    assert r["ran"] is True and r["match"] is True and r["verdict"] == "MATCH", r["report_tail"]


@needs_netgen
def test_netgen_mismatch_and_flat_decks():
    bad = NG_B.replace("M2 vdd in out", "M2 vdd out in")
    r = V.netgen_lvs(NG_A, bad, "inv", "inv")
    assert r["ran"] is True and r["match"] is False and r["verdict"] == "MISMATCH"
    prop = NG_B.replace("w=2e-6", "w=3u")
    r = V.netgen_lvs(NG_A, prop, "inv", "inv")
    assert r["verdict"] == "MATCH_PROPERTY_ERRORS" and r["match"] is False and r["topology_match"] is True
    fa = "* flat\nM1 out in 0 0 nmos w=1u\nR1 out vdd 10k\n.end\n"
    fb = "* flat\nR1 vdd out 1e4\nM1 out in 0 0 nmos w=1e-6\n.end\n"
    r = V.netgen_lvs(fa, fb, "top", "top")             # cells not defined: the flat decks are wrapped
    assert r["match"] is True, r["report_tail"]


@needs_netgen
def test_netgen_circuits_export():
    src = parse_netlist(HIER)
    r = V.netgen_circuits(src, copy.deepcopy(src), cell="top")
    assert r["match"] is True, r["report_tail"]
    dr = copy.deepcopy(src)
    dr.subckts["inv"].device("M2").pins["g"] = "out"
    assert V.netgen_circuits(src, dr, cell="top")["match"] is False


def test_netgen_missing_binary(monkeypatch):
    monkeypatch.setenv("N2S_NETGEN", "/nonexistent/netgen")
    assert V.find_netgen() is None
    r = V.netgen_lvs(NG_A, NG_B, "inv", "inv")
    assert r["ran"] is False and r["match"] is None and r["verdict"] == "UNAVAILABLE" and "not found" in r["log_tail"]


def test_lvs_spice_export_text():
    src = parse_netlist(HIER)
    txt = V.lvs_spice(src, "top")
    assert ".subckt inv in out vdd gnd" in txt and ".subckt top" in txt and "X1 a b vdd 0 inv" in txt
    back = V.cell(parse_netlist(txt), "top")
    r = V.compare_named(src, back)                     # the export round-trips: flattened and per definition
    assert r.ok and r.scopes == ["", "inv"], [str(d) for d in r.diffs]
    spectre = Circuit("s", [Device("5", "res", {"p": "a", "n": "b"}, "", {"value": "1k"})])
    assert "R5 a b 1k" in V.lvs_spice(spectre, "s")   # element letter added where the name lacks it


# ============================================================================ stage twice
def test_stage_twice_deterministic(tmp_path):
    src = ota()

    def build():
        p = tmp_path / "ota.spice"
        p.write_text(V.lvs_spice(src, "ota"))
        return p, V.cell(parse_netlist(p.read_text()), "ota")

    st = V.stage_twice(build, src)
    assert st.ok and st.identical and st.same_artifact, st.summary
    assert len(st.passes) == 2 and st.passes[0]["named"] == st.passes[1]["named"]


def test_stage_twice_catches_nondeterminism_and_failures(tmp_path):
    src = ota()
    bad = copy.deepcopy(src)
    bad.device("M2").params["w"] = "2u"

    def flaky(k):
        p = tmp_path / f"pass{k}.spice"
        p.write_text(f"pass {k}\n")
        return p, (src if k == 1 else bad)

    st = V.stage_twice(flaky, src)
    assert not st.ok and not st.identical and "results differ" in st.summary

    def broken():
        raise RuntimeError("xschem crashed")

    st = V.stage_twice(broken, src)
    assert not st.ok and "xschem crashed" in st.error

    st = V.stage_twice(lambda: (tmp_path / "never_written.sch", src), src)
    assert not st.ok and "not on disk" in st.error

    def wrong():
        p = tmp_path / "w.spice"
        p.write_text("x")
        return p, bad

    st = V.stage_twice(wrong, src)
    assert st.identical and not st.ok and "fails verification" in st.summary


# ============================================================================ review fixes (round 7, verify review)
FLAT_OTA = """* 5T OTA, flat, no ports (AnalogGenie style)
M1 n1 inp tail 0 nmos w=1u l=0.5u
M2 out inn tail 0 nmos w=1u l=0.5u
M3 n1 n1 vdd vdd pmos w=2u l=0.5u
M4 out n1 vdd vdd pmos w=2u l=0.5u
M5 tail bias 0 0 nmos w=4u l=1u
.end
"""


def test_swapped_labels_on_flat_source_are_blamed():
    src = parse_netlist(FLAT_OTA)
    assert not src.ports
    dr = rename_nets(src, {"inp": "inn", "inn": "inp", "out": "n1", "n1": "out"})
    dr.ports = ["inn", "inp", "out"]
    r = V.compare_named(src, dr)
    assert not r.ok
    nm = {d.drawn_net: d for d in r.by_kind("net_name_mismatch")}
    assert set(nm) == {"inn", "inp", "n1", "out"}
    assert nm["inn"].src_net == "inp" and nm["inn"].owner == "inn" and nm["inn"].blame() == ["M1.g"]
    assert nm["out"].src_net == "n1" and sorted(nm["out"].blame()) == ["M1.d", "M3.d", "M3.g", "M4.g"]
    assert not r.by_kind("port_net_mismatch")              # one diff per drawn net, no double report
    assert V.verify_pair(src, dr)["ok"] is False
    assert V.DIFF_KINDS["net_name_mismatch"] is V.NetNameMismatch
    assert nm["inn"].to_dict()["kind"] == "net_name_mismatch"


def test_fresh_names_and_editor_auto_names_stay_free():
    src = parse_netlist(FLAT_OTA)
    assert V.compare_named(src, rename_nets(src, {"inp": "vin_p", "n1": "mirror", "tail": "net7"})).ok
    # xschem-style renumbering of unlabelled nets may reuse the name of another source net: not a mislabel
    s2 = parse_netlist("* t\nM1 net1 net2 0 0 nmos\nM2 net2 net1 vdd vdd pmos\nR1 net1 net3 1k\n.end\n")
    d2 = rename_nets(s2, {"net1": "net2", "net2": "net3", "net3": "net1"})
    assert V.compare_named(s2, d2).ok
    assert V.is_auto_net("net12") and V.is_auto_net("_u3") and V.is_auto_net("N001") and V.is_auto_net("X1.net4")
    assert not V.is_auto_net("out") and not V.is_auto_net("inp")
    # ...unless the caller says the name is a visible label (names, or a Drawing with labels)
    r = V.compare_named(s2, d2, labels={"net2"})
    assert [(d.drawn_net, d.src_net) for d in r.diffs] == [("net2", "net1")]
    dr = Drawing("t", labels=[DLabel("net2", 0, 0, "net")])
    assert [d.drawn_net for d in V.compare_named(s2, d2, labels=dr).diffs] == ["net2"]
    # an explicit label set also exempts names that are not labelled
    assert V.compare_named(src, rename_nets(src, {"n1": "tail", "tail": "n1"}), labels=set()).ok
    assert not V.compare_named(src, rename_nets(src, {"n1": "tail", "tail": "n1"})).ok


def test_drawn_port_on_flat_source_checked():
    src = parse_netlist(FLAT_OTA)
    dr = rename_nets(src, {"out": "o2"})
    dr.ports = ["out"]                                     # port label 'out' on a net with no device terminal
    r = V.compare_named(src, dr)
    assert [(d.kind, d.port, d.expected) for d in r.diffs] == [("port_net_mismatch", "out", "o2")]
    dr.ports = ["o2"]                                      # the port renames the net: free
    assert V.compare_named(src, dr).ok


def test_source_open_pin_drawn_connected_is_a_merge():
    src = Circuit("s", [Device("M1", "nmos", {"d": "out", "g": "in", "s": "0", "b": "0"}, "nmos", {}),
                        Device("M2", "nmos", {"d": "out", "g": "", "s": "0", "b": "0"}, "nmos", {}),
                        Device("R1", "res", {"p": "out", "n": "vdd"}, "", {"value": "1k"})])
    assert V.compare_named(src, copy.deepcopy(src)).ok          # open on both sides
    dr = copy.deepcopy(src)
    dr.device("M2").pins["g"] = "out"
    r = V.compare_named(src, dr)
    assert not r.ok
    (m,) = r.by_kind("merged_net")
    assert m.drawn_net == "out" and m.blame() == ["M2.g"]
    rev = V.compare_named(dr, src)                                # the reverse direction: a split
    assert [d.blame() for d in rev.by_kind("split_net")] == [["M2.g"]]
    # a resistor with one open end may still be drawn end-swapped
    s3 = Circuit("s", [Device("R1", "res", {"p": "a", "n": ""}, "", {"value": "1k"}),
                       Device("M1", "nmos", {"d": "a", "g": "g", "s": "0", "b": "0"}, "nmos", {})])
    d3 = copy.deepcopy(s3)
    swap(d3, "R1", "p", "n")
    r3 = V.compare_named(s3, d3)
    assert r3.ok and r3.swapped == ["R1"] and r3.renamed == [], [str(d) for d in r3.diffs]


def test_instance_pins_bound_by_role_not_order():
    src = parse_netlist(HIER)
    dr = copy.deepcopy(src)
    for d in dr.devices:                                   # role-keyed pins in another order (as from a drawing)
        d.pins = dict(sorted(d.pins.items()))
    assert list(dr.devices[0].pins) == ["gnd", "in", "out", "vdd"]
    r = V.compare_named(src, dr)
    assert r.ok, [str(d) for d in r.diffs]
    assert V.iso(src, dr).exact is True and V.connection_f1(src, dr) == 1.0
    assert "X1 a b vdd 0 inv" in V.lvs_spice(dr, "top")   # the export is positional: port order restored
    bad = copy.deepcopy(src)
    bad.devices[1].pins["extra"] = "a"                     # a pin the definition does not have
    pm = V.compare_named(src, bad).by_kind("pin_mismatch")
    assert [(d.device, d.scope) for d in pm] == [("X2", "")]


def test_lvs_spice_skips_provenance_params():
    src = parse_netlist(FLAT_OTA)
    dr = copy.deepcopy(src)
    for d in dr.devices:
        d.params["inst"] = "dev_" + d.name                 # round-2 extract provenance key
    assert V.compare_named(src, dr).ok
    assert "inst=" not in V.lvs_spice(dr, "top")


def test_title_line_detection():
    for t in ("Resistor divider with bias network", "Two-stage OTA", "5T OTA", "Current mirror", "Miller OTA",
              "Folded cascode OTA with gain boosting", "Voltage reference with 1.2 V output", "Bandgap reference"):
        assert V._is_title_line(t), t
    for c in ("M1 out in 0 0 nmos w=1u", "M1 d g s nmos", "R0 vdd net4 resistor", "C1 a b 1p", "Q1 c b e npn",
              "V1 a 0 PULSE(0 1.8 0 1n 1n 5n 10n)", "V1 a 0 DC 1.8", "E1 out 0 inp inn 10", "B1 out 0 V=v(a)*2",
              "X1 a b inv", "K1 L1 L2 0.9", "* comment", ".subckt inv a b", "+ w=1u"):
        assert not V._is_title_line(c), c
    assert V._detitle("Resistor divider\nR1 a b 1k\n") == "* Resistor divider\nR1 a b 1k\n"
    assert V._detitle("M1 d g 0 0 nmos\n.end\n") == "M1 d g 0 0 nmos\n.end\n"


def test_verdict_classification_from_report_text():
    pins = ("Subcircuit summary:\nNumber of devices: 3   |Number of devices: 3\nNetlists match uniquely.\n"
            "Circuits match correctly.\n\nSubcircuit pins:\nCircuit 1: top |Circuit 2: top\n"
            "b      |c **Mismatch**\na      |a\n----\nCell pin lists are equivalent.\nCircuits match uniquely.\n")
    assert V._verdict(pins) == "PIN_MISMATCH"
    topo = ("Subcircuit summary:\nNumber of devices: 4 **Mismatch**  |Number of devices: 3 **Mismatch**\n"
            "Number of nets: 5 **Mismatch**  |Number of nets: 4 **Mismatch**\nNetlists do not match.\n")
    assert V._verdict(topo) == "MISMATCH"
    ok = "Subcircuit summary:\nNetlists match uniquely.\nCircuits match correctly.\nCircuits match uniquely.\n"
    assert V._verdict(ok) == "MATCH"
    assert V._verdict(ok + "Property errors were found.\n") == "MATCH_PROPERTY_ERRORS"
    assert V._verdict("Final result: Top level cell failed pin matching.\n") == "PIN_MISMATCH"
    assert V._verdict("") == "ERROR"


def test_generic_setup_classes():
    s = V.generic_setup("* t\nR1 a b rpoly w=1u l=2u\nC1 a b 1p\nR2 a b {rval}\n", "")
    assert "permute capacitors" in s and "property parallel none" in s
    for cl in ("r", "c", "rpoly"):
        assert f"property {{-circuit1 {cl}}} series disable" in s and f"property {{-circuit2 {cl}}} series disable" in s
    assert "rval" not in s and "{-circuit1 l}" not in s          # only classes that occur
    assert "series" not in V.generic_setup("* t\nM1 a b c d nmos\n")


@needs_netgen
def test_netgen_verdicts_on_flat_decks():
    a = "* a\nM1 out in 0 0 nmos w=1u\nM2 out in vdd vdd pmos w=2u\nR1 out x 1k\nR2 x 0 1k\n.end\n"
    short = "* b\nM1 out in 0 0 nmos w=1u\nM2 out in vdd vdd pmos w=2u\nR1 out out 1k\nR2 out 0 1k\n.end\n"
    missing = "* b\nM1 out in 0 0 nmos w=1u\nM2 out in vdd vdd pmos w=2u\nR1 out x 1k\n.end\n"
    for b in (short, missing):
        r = V.netgen_lvs(a, b, "top", "top")
        assert r["ran"] and r["verdict"] == "MISMATCH" and r["match"] is False, r["report_tail"]
    pa = "* t\n.subckt top a b c\nR1 a x 1k\nR2 x b 1k\nC1 x c 1p\n.ends\n.end\n"
    pb = "* t\n.subckt top a b c\nR1 a x 1k\nR2 x c 1k\nC1 x b 1p\n.ends\n.end\n"
    assert V.netgen_lvs(pa, pb, "top", "top")["verdict"] == "PIN_MISMATCH"


@needs_netgen
def test_netgen_title_line_and_first_card():
    a = "Resistor divider with bias network\nR1 a b 1k\nR2 b 0 1k\nM1 b g 0 0 nmos w=1u\n.end\n"
    b = "* Resistor divider with bias network\nR1 a b 1k\nR2 b 0 1k\nM1 b g 0 0 nmos w=1u\n.end\n"
    r = V.netgen_lvs(a, b, "top", "top")
    assert r["verdict"] == "MATCH", r["report_tail"]
    frag = "M0 iout net4 vss vss nmos4\nR0 vdd net4 resistor\nR1 net4 vss resistor\n"   # no title: first card kept
    assert V.netgen_lvs(frag, "* t\n" + frag, "top", "top")["verdict"] == "MATCH"
    assert V.netgen_lvs(frag, "* t\n" + frag.split("\n", 1)[1], "top", "top")["verdict"] == "MISMATCH"


@needs_netgen
def test_netgen_capacitor_ends_and_series_devices():
    a = "* t\nR1 a x 1k\nR2 x b 1k\nC1 a 0 1p\nM1 a g 0 0 nmos w=1u\n.end\n"
    b = "* t\nR2 b x 1k\nR1 x a 1k\nC1 0 a 1p\nM1 0 g a 0 nmos w=1u\n.end\n"
    assert V.netgen_lvs(a, b, "top", "top")["verdict"] == "MATCH"          # C ends permute like R ends
    one = "* t\nR1 a b 2k\nC1 a 0 1p\nM1 a g 0 0 nmos w=1u\n.end\n"         # two series R drawn as one
    assert V.netgen_lvs(a, one, "top", "top")["verdict"] == "MISMATCH"
    val = a.replace("R2 x b 1k", "R2 x b 2k")                               # a series R value changed
    assert V.netgen_lvs(a, val, "top", "top")["verdict"] == "MATCH_PROPERTY_ERRORS"


@needs_netgen
def test_netgen_circuits_ignores_provenance_params():
    src = parse_netlist(FLAT_OTA)
    dr = copy.deepcopy(src)
    for d in dr.devices:
        d.params["inst"] = "dev_" + d.name
    r = V.netgen_circuits(src, dr, cell="top")
    assert r["verdict"] == "MATCH", r["report_tail"]


def test_stage_twice_with_labels(tmp_path):
    s2 = parse_netlist("* t\nM1 net1 net2 0 0 nmos\nM2 net2 net1 vdd vdd pmos\nR1 net1 net3 1k\n.end\n")
    d2 = rename_nets(s2, {"net1": "net2", "net2": "net3", "net3": "net1"})
    p = tmp_path / "d.spice"
    p.write_text("x")
    assert V.stage_twice(lambda: (p, d2), s2).ok                    # unlabelled auto names: free
    st = V.stage_twice(lambda: (p, d2, {"net2"}), s2)              # build reports its visible labels
    assert not st.ok and st.identical and "fails verification" in st.summary
    assert not V.stage_twice(lambda: (p, d2), s2, labels=["net2"]).ok


def test_lvs_spice_open_pins_keep_card_shape():
    src = parse_netlist("* t\nM1 out in 0 0 nmos w=1u\nR1 out x 1k\nC1 x 0 1p\n.end\n")
    dr = copy.deepcopy(src)
    dr.device("M1").pins["g"] = ""
    dr.device("R1").pins["p"] = ""
    txt = V.lvs_spice(dr, "top")
    assert "M1 out n2s_open_M1_g 0 0 nmos" in txt and "R1 n2s_open_R1_p x 1k" in txt
    back = V.cell(parse_netlist(txt), "top")
    assert back.device("R1").params.get("value") == "1k" and back.device("M1").pins["s"] == "0"
    assert V.compare_named(dr, back).ok                    # a dangling one-terminal net equals an open pin
    assert V.is_auto_net("n2s_open_M1_g")


def test_net_names_case_insensitive():
    src = parse_netlist("* t\nM1 out in 0 0 nmos w=1u\nM2 out in vdd vdd pmos w=2u\n.end\n")
    dr = copy.deepcopy(src)
    dr.device("M2").pins["d"] = "OUT"                      # one SPICE node, spelled two ways
    assert V.compare_named(src, dr).ok and V.iso(src, dr).exact is True and V.connection_f1(src, dr) == 1.0


def test_stage_twice_ignores_device_order_and_search_effort(tmp_path):
    lines = []
    for i in range(5):                                     # a ring: many automorphisms, order-dependent search
        lines += [f"MN{i} n{(i + 1) % 5} n{i} 0 0 nmos w=1u", f"MP{i} n{(i + 1) % 5} n{i} vdd vdd pmos w=2u"]
    src = parse_netlist("* ring\n" + "\n".join(lines) + "\n.end\n")
    p = tmp_path / "ring.spice"
    p.write_text(V.lvs_spice(src, "ring"))

    def build(k):
        c = V.cell(parse_netlist(p.read_text()), "ring")
        if k == 2:
            c.devices.reverse()                            # same file and circuit, devices read in another order
        return p, c

    st = V.stage_twice(build, src)
    assert st.ok and st.identical, st.summary


def test_stage_twice_build_signatures(tmp_path):
    src = parse_netlist("* t\nM1 out in 0 0 nmos w=1u\nR1 out vdd 1k\n.end\n")

    def kwonly(*, out_dir=tmp_path):                       # options are not the pass number
        q = out_dir / "a.sp"
        q.write_text(V.lvs_spice(src, "t"))
        return q, V.cell(parse_netlist(q.read_text()), "t")

    def defaulted(out_dir=tmp_path):
        return kwonly(out_dir=Path(out_dir))

    calls = []

    def numbered(k):
        calls.append(k)
        return kwonly()

    assert V.stage_twice(kwonly, src).ok and V.stage_twice(defaulted, src).ok
    assert V.stage_twice(numbered, src).ok and calls == [1, 2]


@needs_netgen
def test_netgen_one_sided_global_is_not_a_pin_mismatch():
    deck = ("* t\n.global vdd!\n.subckt amp inp out\nM1 out inp 0 0 nmos w=1u\nM2 out out vdd! vdd! pmos w=2u\n"
            ".ends amp\n.end\n")
    src = V.cell(parse_netlist(deck), "amp")
    exp = V.lvs_spice(src, "amp")                         # a Circuit keeps no .global
    assert ".global" not in exp
    r = V.netgen_lvs(deck, exp, "amp", "amp")
    assert r["verdict"] == "MATCH", r["report_tail"]
    i5 = parse_netlist("* t\nI5 vdd net2 DC=10e-6\nM1 net2 net2 0 0 nmos\n.end\n")
    assert V.compare_named(i5, V.cell(parse_netlist(V.lvs_spice(i5, "t")), "t")).ok   # keyed source values kept
