"""ENG1 (WP-H / WP-P) contract tests that do not depend on the environment profile: roles, port names, hierarchy
instance level, round-3 placement protocol and record, placement cache, rule L1, and the container checks on a
synthetic container drawing. Also carries the K1-adjusted flatten test (ACCEPTANCE.md K1/K7; needs WP-A flatten).

Run: PYTHONPATH=src python -m pytest -q tests/round3/test_ENG1_contract.py
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pytest

_root = Path(__file__).resolve().parents[2]
if (_root / "src" / "n2s").exists():
    sys.path.insert(0, str(_root / "src"))

import n2s.place as P  # noqa: E402
from n2s.config import profile  # noqa: E402
from n2s.hierarchy import build_hierarchy  # noqa: E402
from n2s.netlist import Circuit, Device, HInst, parse_netlist  # noqa: E402
from n2s.recognize import _classify_port_r3, classify_port, recognize  # noqa: E402
from n2s.roles import declare, from_rail_context, infer_roles  # noqa: E402

R3 = profile("r3")

TRI = """* three MOS sharing a tail + clean second stage
M1 o1 va t 0 nmos
M2 o2 vb t 0 nmos
M3 o3 vc t 0 nmos
M4 t vbn 0 0 nmos
R1 vdd o1 10k
R2 vdd o2 10k
R3 vdd o3 10k
M5 p1 o1 t2 0 nmos
M6 p2 o2 t2 0 nmos
M7 t2 vbn 0 0 nmos
M8 p1 p1 vdd vdd pmos
M9 p2 p1 vdd vdd pmos
.end"""

BIAS_AMP = """* bias generator + two-stage amplifier
I1 n10 0 10u
M8 n10 n10 vdd vdd pmos
M9 vbn n10 vdd vdd pmos
M10 vbn vbn 0 0 nmos
M1 n1 vinp tail 0 nmos
M2 n2 vinn tail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 tail vbn 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbn 0 0 nmos
Cc n2 vout 1p
.end"""

HIER_P = """* hierarchical with instance parameters
.subckt ota inp inn out vbn
M1 n1 inp tail 0 nmos
M2 out inn tail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 out n1 vdd vdd pmos
M5 tail vbn 0 0 nmos
.ends
.subckt bias vbn
I1 vdd vbn 10u
M8 vbn vbn 0 0 nmos
.ends
XB vbn bias
X1 a b o1 vbn ota m=2
X2 o1 c o2 vbn ota
.end"""


def _c(txt, name="c"):
    return parse_netlist(txt, name)


def _mirrored(groups, pl):
    for g in groups:
        if len({pl.col[a] + pl.col[b] for a, b in g}) != 1:
            return False
        if any(pl.row[a] != pl.row[b] or pl.col[a] == pl.col[b] for a, b in g):
            return False
    return True


# ------------------------------------------------------------------------------------------------ roles
def test_r2_rail_needs_a_parsed_pure_dc_value():
    dc = _c("V1 vx 0 3.3\nM1 o1 a vx vx pmos\nM2 o2 b vx vx pmos\nR1 o1 0 1k\nR2 o2 0 1k\n.end")
    wave = _c("V1 vx 0 SINE(0 1 1k)\nM1 o1 a vx vx pmos\nM2 o2 b vx vx pmos\nR1 o1 0 1k\nR2 o2 0 1k\n.end")
    empty = _c("V1 vx 0\nM1 o1 a vx vx pmos\nM2 o2 b vx vx pmos\nR1 o1 0 1k\nR2 o2 0 1k\n.end")
    assert infer_roles(dc).role("vx") == "supply"
    # R3 also fires on vx here (two PMOS with source and bulk), so the stimulus case uses an NMOS-free hub
    hub_dc = _c("V1 vx 0 5\nR1 vx o1 1k\nR2 vx o2 1k\nR3 vx o3 1k\n.end")
    hub_wave = _c("V1 vx 0 PULSE(0 5 0 1n 1n 1u 2u)\nR1 vx o1 1k\nR2 vx o2 1k\nR3 vx o3 1k\n.end")
    assert infer_roles(hub_dc).role("vx") == "supply"
    assert infer_roles(hub_wave).role("vx") not in ("supply", "ground")
    assert infer_roles(wave).role("vx") == "supply"          # R3: PMOS sources + bulks (topology, not the value)
    assert infer_roles(empty).role("vx") == "supply"


def test_declared_and_name_free_modes():
    c = _c(BIAS_AMP, "ba")
    assert declare(c, "declared").supply == frozenset({"vdd"})
    assert declare(c, "name_free").supply == frozenset()
    rm = infer_roles(c, mode="name_free")
    assert rm.role("vdd") == "supply" and rm.roles["vdd"].rule in ("R1", "R3") and rm.roles["vdd"].margin < float("inf")
    assert infer_roles(c).roles["vdd"].rule == "declared"


def test_from_rail_context_declares_the_given_rails():
    c = _c("M1 o a VIN VIN pmos\nR1 o 0 1k\n.end")
    rm = from_rail_context(supply=["VIN"], c=c)
    assert rm.role("VIN") == "supply" and rm.roles["VIN"].rule == "declared"
    assert from_rail_context(["VX"], ["G"]).is_ground("G")


def test_rolemap_key_is_stable_and_mode_aware():
    c = _c(BIAS_AMP)
    a, b = infer_roles(c), infer_roles(c)
    assert a.key() == b.key() and a.key() != infer_roles(c, mode="name_free").key()


# ------------------------------------------------------------------------------------------------ port names
@pytest.mark.parametrize("net,cls", [("vin1", "in"), ("inp", "in"), ("VINN", "in"), ("in_3", "in"), ("vout", "out"),
                                     ("out_n", "out"), ("o1", "out"), ("clk", "clk"), ("phi2", "clk"), ("vbn", "bias"),
                                     ("vbias_p", "bias"), ("VREF", "bias"), ("drain", "other"), ("vmain", "other"),
                                     ("sink", "other"), ("xmn0_inet3", "other"), ("net12", None), ("vdd", "rail")])
def test_classify_port_token_rules(net, cls):
    assert _classify_port_r3(net) == cls
    assert classify_port(net, cfg=R3) == cls


def test_classify_port_excludes_hierarchical_and_generated_nets():
    c = Circuit("x", [Device("M1", "nmos", {"d": "X1/inp", "g": "vin", "s": "0", "b": "0"})])
    c.net_origin = {"vin": "generated"}
    assert _classify_port_r3("X1/inp", c) is None and _classify_port_r3("vin", c) is None


def test_classify_port_r2_keeps_the_round2_regex():
    assert classify_port("drain", cfg=profile("r2")) == "in"


# ------------------------------------------------------------------------------------------------ hierarchy
def test_instance_level_from_device_paths():
    """K1 (plan §2.2): Device.path includes the device name; the hierarchy reads path[:-1] and Circuit.hierarchy."""
    devs = []
    for inst in ("X1", "X2"):
        for name, pins in (("M1", {"d": "n1", "g": "inp", "s": "tail", "b": "0"}),
                           ("M2", {"d": "out", "g": "inn", "s": "tail", "b": "0"}),
                           ("M3", {"d": "n1", "g": "n1", "s": "vdd", "b": "vdd"}),
                           ("M4", {"d": "out", "g": "n1", "s": "vdd", "b": "vdd"}),
                           ("M5", {"d": "tail", "g": "vbn", "s": "0", "b": "0"})):
            local = {r: (n if n in ("0", "vdd", "vbn") else f"{inst}/{n}") for r, n in pins.items()}
            if inst == "X1":
                local = {r: {"X1/inp": "a", "X1/inn": "b", "X1/out": "o1"}.get(n, n) for r, n in local.items()}
            else:
                local = {r: {"X2/inp": "o1", "X2/inn": "c", "X2/out": "o2"}.get(n, n) for r, n in local.items()}
            devs.append(Device(f"{inst}/{name}", "nmos" if name in ("M1", "M2", "M5") else "pmos",
                               local, path=(inst, name)))
    c = Circuit("hier", devs)
    c.hierarchy = {("X1",): HInst(("X1",), "ota"), ("X2",): HInst(("X2",), "ota")}
    st = recognize(c, mode="declared")
    h = build_hierarchy(c, st)
    insts = [n for n in h.walk() if n.kind == "instance"]
    assert sorted(n.path for n in insts) == [("X1",), ("X2",)]
    assert all(n.role == "ota" for n in insts)
    for n in insts:
        leaf_devs = {d for x in n.children if x.kind == "stage" for d in x.devices}
        assert leaf_devs and all(d.startswith(n.path[0] + "/") for d in leaf_devs)
    own = Counter(d for n in h.walk() for d in n.devices)
    assert all(v == 1 for v in own.values()) and set(own) == {d.name for d in c.devices}


@pytest.mark.xfail(reason="K1 / K7: needs WP-A flatten (Device.path = instance path + device, Circuit.hierarchy keyed "
                          "by path tuples); adjusted form of test_I6_final_contract.py::"
                          "test_flatten_keeps_path_and_instance_parameters", strict=False)
def test_flatten_keeps_path_and_instance_parameters_k1():
    c = parse_netlist(HIER_P, "hier", flatten=True)
    d = next(x for x in c.devices if x.name.endswith("M1") and "X1" in x.name)
    assert d.path[:-1] == ("X1",) and d.path[-1] == "M1"
    hier = c.hierarchy
    assert hier[("X1",)].cell == "ota" and hier[("X1",)].params_inst.get("m") in ("2", 2)
    assert all(x.path for x in c.devices)


def test_boundary_nets_and_ports():
    c = _c(BIAS_AMP, "ba")
    h = build_hierarchy(c, recognize(c, mode="declared"))
    by_role = {n.role: n for n in h.leaves()}
    assert h.boundary_nets(by_role["output"]) == {"n2", "vbn", "vout"}       # vout also reaches the design-level Cc
    assert "vbn" in h.boundary_nets(by_role["bias"]) and by_role["bias"].ports["vbn"] in ("out", "bias", "inout")
    assert not any(n in ("vdd", "0") for leaf in h.leaves() for n in h.boundary_nets(leaf))


# ------------------------------------------------------------------------------------------------ placement (r3)
def test_r3_flat_record_fields():
    c = _c(TRI, "tri")
    st = recognize(c, mode="declared")
    pl = P.place(c, st, time_limit=2.0, seed=0, cfg=R3)
    assert pl.relaxed == [] and pl.budget_exhausted is False and pl.time_capped is False
    assert {tuple(sorted(p)) for p in pl.symmetry_enforced} == {tuple(sorted(p)) for p in st.sym_pairs}
    assert pl.symmetry_softened == [] and pl.symmetry_dropped == {}
    assert _mirrored(st.axis_groups, pl) and pl.n_solves >= 1 and pl.det_time >= 0


def test_unknown_twice_returns_the_constructive_witness(monkeypatch):
    Orig = P.cp_model.CpSolver

    class AlwaysUnknown(Orig):
        def Solve(self, *a, **k):  # noqa: N802 -- ortools API name
            return P.cp_model.UNKNOWN
    c = _c(TRI, "tri")
    st = recognize(c, mode="declared")
    monkeypatch.setattr(P.cp_model, "CpSolver", AlwaysUnknown)
    # This checks the retry protocol of one solve. The integrated r3 default is
    # blockwise and correctly records two UNKNOWN events for each leaf instead.
    pl = P.place(c, st, seed=0, cfg=R3.replace(place_mode="flat", containers="off"))
    assert pl.status == "CONSTRUCTIVE" and pl.budget_exhausted is True and pl.relaxed == []
    assert sum("unknown" in f for f in pl.fallbacks) == 2
    assert _mirrored(st.axis_groups, pl)


def test_infeasible_is_a_bug_not_a_fallback(monkeypatch):
    Orig = P.cp_model.CpSolver

    class Infeasible(Orig):
        def Solve(self, *a, **k):  # noqa: N802
            return P.cp_model.INFEASIBLE
    c = _c(TRI, "tri")
    st = recognize(c, mode="declared")
    monkeypatch.setattr(P.cp_model, "CpSolver", Infeasible)
    with pytest.raises(P.PlacementBug):
        P.place(c, st, seed=0, cfg=R3)


def test_softsym_and_nosym_are_recorded():
    c = _c(TRI, "tri")
    st = recognize(c, mode="declared")
    soft = P.place(c, st, time_limit=1.0, seed=0, cfg=R3.replace(symmetry="soft"))
    off = P.place(c, st, time_limit=1.0, seed=0, cfg=R3.replace(symmetry="off"))
    assert soft.symmetry_enforced == [] and len(soft.symmetry_softened) == len(st.sym_pairs)
    assert off.symmetry_enforced == [] and all("ablation" in r for r in off.symmetry_dropped.values())


def test_cache_hit_is_an_identical_copy_and_labels_do_not_count():
    c = _c(BIAS_AMP, "ba")
    st = recognize(c, mode="declared")
    cache = P.PlacementCache()
    a = P.place(c, st, plan={"label_nets": ["vbn"]}, time_limit=1.0, seed=0, cfg=R3, cache=cache)
    b = P.place(c, st, plan={"label_nets": ["n2", "vout"]}, time_limit=1.0, seed=0, cfg=R3, cache=cache)
    assert cache.n_solves == 1 and cache.hits == 1 and b.cache_hit and not a.cache_hit
    assert (a.row, a.col, a.flipH) == (b.row, b.col, b.flipH)
    b.row["M1"] = 99
    c2 = P.place(c, st, time_limit=1.0, seed=0, cfg=R3, cache=cache)
    assert c2.row["M1"] != 99


def test_island_split_shim_ignores_labels_and_names():
    c = _c(BIAS_AMP, "ba")
    rm = infer_roles(c)
    parts, auto = P.island_split(c, ["vbn", "n2"], cfg=R3, roles=rm)
    assert auto == set() and len(parts) == 1 and set(parts[0]) == {d.name for d in c.devices}


def test_disconnected_components_are_siblings():
    c = _c("M1 a in1 0 0 nmos\nR1 vdd a 1k\nM2 b in2 0 0 nmos\nR2 vdd b 1k\n.end", "two")
    st = recognize(c, mode="declared")
    pl = P.place(c, st, time_limit=1.0, seed=0, cfg=R3)
    left = {d for d in ("M1", "R1")}
    cols = {d: pl.col[d] for d in pl.col}
    assert max(cols[d] for d in left) < min(cols[d] for d in ("M2", "R2")) or \
        max(cols[d] for d in ("M2", "R2")) < min(cols[d] for d in left)
    assert getattr(pl, "n_islands", 1) == 2


def test_plan_targets_far_out_of_range_keep_symmetry():
    c = _c(TRI, "tri")
    st = recognize(c, mode="declared")
    pl = P.place(c, st, plan={"cols": {"M1": 10 ** 4, "M8": -500}, "rows": {"M6": 60},
                              "relations": [["M1", "left_of", "M2"], ["M2", "left_of", "M1"]]},
                 time_limit=1.0, seed=0, cfg=R3)
    assert pl.relaxed == [] and _mirrored(st.axis_groups, pl)


def test_compaction_keeps_every_group_axis():
    row = {"a": 0, "b": 0, "c": 1, "d": 1, "e": 0}
    col = {"a": 0, "b": 6, "c": 2, "d": 4, "e": 9}
    r2, c2, nr, nc = P._compact(row, col, [[("a", "b"), ("c", "d")]])
    assert c2["a"] + c2["b"] == c2["c"] + c2["d"] and c2["e"] == max(c2.values()) and nc < 10


# ------------------------------------------------------------------------------------------------ containers
def _container_drawing():
    from n2s.schematic import Container, HPort, Inst, Schematic, Wire
    from n2s.symbols import LIB
    c = Circuit("chain", [Device(f"R{i}", "res", {"p": f"n{i - 1}", "n": f"n{i}"}, params={"value": "1k"})
                          for i in range(1, 7)])
    sch = Schematic(name="chain")
    sym = LIB["res_h"]
    insts = []
    for i in range(1, 7):
        x = 100 * i + (60 if i > 3 else 0)
        inst = Inst(id=f"dev_R{i}", sym=sym, x=x, y=100, role="device", dev=f"R{i}", label=f"R{i}",
                    pin_map={"p": "p", "n": "n"})
        sch.add(inst)
        insts.append(inst)
    for a, b in zip(insts, insts[1:]):
        p, q = a.pin_xy("n"), b.pin_xy("p")
        sch.wires.append(Wire(net="", pts=[p, q]))
    y = insts[0].pin_xy("p")[1]
    xa = insts[2].bbox()[2] + 10
    xb = insts[3].bbox()[0] - 10
    sch.containers["A"] = Container(id="A", label="input", x=80, y=60, w=xa - 80, h=100,
                                    members=["dev_R1", "dev_R2", "dev_R3"])
    sch.containers["B"] = Container(id="B", label="output", x=xb, y=60, w=900 - xb, h=100,
                                    members=["dev_R4", "dev_R5", "dev_R6"])
    sch.hports["hA"] = HPort(id="hA", container="A", net="n3", x=xa, y=y)
    sch.hports["hB"] = HPort(id="hB", container="B", net="n3", x=xb, y=y)
    blocks = [["R1", "R2", "R3"], ["R4", "R5", "R6"]]
    return c, sch, blocks


def test_quotient_check_passes_on_a_bound_drawing():
    from n2s.containers import quotient_check
    c, sch, blocks = _container_drawing()
    rep = quotient_check(sch, c, blocks)
    assert rep["ok"] is True, rep["issues"]


def test_quotient_check_fails_on_misnamed_missing_ports_and_membership():
    import copy

    from n2s.containers import quotient_check
    c, sch, blocks = _container_drawing()
    bad = copy.deepcopy(sch)
    bad.hports["hA"].net = "n2"
    rep = quotient_check(bad, c, blocks)
    assert rep["ok"] is False and rep["misbound"] == ["hA"]
    bad = copy.deepcopy(sch)
    del bad.hports["hA"]
    rep = quotient_check(bad, c, blocks)
    assert rep["ok"] is False and rep["unported"] >= 1 and ("A", "n3") in rep["missing_ports"]
    bad = copy.deepcopy(sch)
    bad.containers["A"].members = ["dev_R1", "dev_R2"]
    assert quotient_check(bad, c, blocks)["membership_ok"] is False


def test_view_check_reports_collapsed_containers():
    import copy

    from n2s.containers import view_check
    c, sch, _ = _container_drawing()
    assert view_check(sch, c)["ok"] is True
    col = copy.deepcopy(sch)
    col.containers["B"].collapsed = True
    rep = view_check(col, c)
    assert rep["collapsed_containers"] == ["B"] and rep["ok"] is False
    from n2s.schematic import Schematic
    assert view_check(Schematic(name="x"), c)["ok"] is None
