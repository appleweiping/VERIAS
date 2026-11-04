"""Broad R3 ground names must not change explicit frozen-R2 execution."""
from __future__ import annotations

import pytest

from n2s.config import profile
from n2s.netlist import (
    Circuit, Device, is_ground, is_ground_by_name, is_ground_by_name_r3,
    is_ground_r3, parse_netlist, rail_context,
)


@pytest.fixture(autouse=True)
def r3_environment(monkeypatch):
    # Exercise explicit R2 under the production environment, not by switching
    # the environment back to R2 before inspecting shared helpers.
    monkeypatch.setenv("N2S_PROFILE", "r3")


def legacy_mos():
    return parse_netlist("M1 out in vss_ota vss_ota nmos w=1u l=1u\n", "legacy", profile="r2")


@pytest.mark.parametrize("name", ["vss_ota", "gnd_core", "avss1", "dgnd_analog!"])
def test_explicit_ground_predicates_keep_profile_contracts(name):
    assert not is_ground_by_name(name) and not is_ground(name)
    assert is_ground_by_name_r3(name) and is_ground_r3(name)


@pytest.mark.parametrize("name", ["local_return", "my_vss_ota", "ground_ctrl", "v_ss"])
def test_broader_r3_rule_does_not_invent_other_ground_names(name):
    assert not is_ground_by_name(name) and not is_ground_by_name_r3(name)


def test_explicit_rail_context_is_respected_without_expanding_legacy_names():
    with rail_context([], ["local_return"]):
        assert is_ground("local_return") and is_ground_r3("local_return")
        assert not is_ground_by_name("local_return") and not is_ground_by_name_r3("local_return")
        assert not is_ground("vss_ota") and is_ground_r3("vss_ota")


def test_r2_ground_glyph_and_implied_bulk_remain_legacy_in_r3_environment():
    from n2s.place import DevInfo
    from n2s.realize import _Rails, choose_symbol
    c = legacy_mos()
    cfg = profile("r2")
    rs = _Rails(c, cfg)
    assert not c.ground_nets()
    assert rs.r2 == {"gnd": [], "vdd": []}
    assert not rs.glyph_of
    symbol, _ = choose_symbol(c.devices[0], DevInfo("M1", "nmos", upper="out"), rs.r2, bulk_rule=cfg.bulk_rule)
    assert symbol.name == "nmos4"


def test_r2_topology_keeps_extended_ground_name_in_signal_class():
    from n2s.graph import equivalent, net_class
    c = legacy_mos()
    renamed = Circuit(name="renamed", devices=[Device(name="M1", kind="nmos", model="nmos",
        pins={"d": "out", "g": "in", "s": "local_return", "b": "local_return"},
        params=dict(c.devices[0].params))])
    assert net_class("vss_ota") == "sig"
    assert equivalent(c, renamed, "topo")


def test_r2_hierarchical_flatten_does_not_short_local_extended_ground_names():
    c = parse_netlist(
        ".subckt child x\nR1 x vss_ota 1k\n.ends child\nX1 a child\nX2 b child\n",
        "hierarchy", profile="r2", flatten=True,
    )
    returns = [d.pins["n"] for d in c.devices]
    assert len(returns) == 2 and len(set(returns)) == 2
    assert "vss_ota" not in returns
    assert all(n.endswith("vss_ota") for n in returns)


def test_r3_role_binding_and_bulk_inference_keep_extended_ground_names():
    from n2s import railspec
    from n2s.binding import _is_ground_like, required_names
    from n2s.graph import interface_names
    from n2s.place import DevInfo
    from n2s.realize import _Rails, choose_symbol
    from n2s.recognize import _classify_port_r3
    from n2s.roles import declare
    c = legacy_mos()
    assert declare(c).ground == frozenset({"vss_ota"})
    assert railspec.rail_class("vss_ota") == "ground"
    assert _classify_port_r3("vss_ota", c) == "rail"
    assert _is_ground_like("vss_ota")
    assert "vss_ota" in interface_names(c)
    _, required_rails, _ = required_names(c)
    assert required_rails["vss_ota"].kind == "ground"
    rs = _Rails(c, profile("r3"))
    assert rs.glyph_of["vss_ota"] == "gnd"
    symbol, _ = choose_symbol(c.devices[0], DevInfo("M1", "nmos", upper="out"), rs.r2,
                             bulk_rule="implied_bulk", planned=rs.planned(c), bulk_on_pin=True)
    assert symbol.name == "nmos3"


def test_r3_wire_annotation_and_guard_count_classify_extended_ground_name():
    from n2s.extract import wire_nets
    from n2s.net_annotations import named_nets
    from n2s.realize import _g_nr, _netlabel_symbol
    from n2s.schematic import Inst, Schematic, Wire
    from n2s.symbols import LIB
    sch = Schematic(name="modern")
    sch.meta.update(profile="r3", writer="object")
    lab = Inst("lab", _netlabel_symbol("vss_ota"), 0, 0, role="netlabel", net="vss_ota", label="vss_ota")
    sch.add(lab)
    x, y = lab.pin_xy("t")
    sch.wires.append(Wire("vss_ota", [(x, y), (x + 40, y)]))
    assert wire_nets(sch)[0] == ("vss_ota", True)
    # A second named rail without a glyph also needs no ordinary node annotation.
    sch.wires.append(Wire("gnd_core", [(200, 0), (240, 0)]))
    assert "gnd_core" in named_nets(sch)
    sch.add(Inst("g1", LIB["gnd"], 500, 0, role="gnd", net="vss_ota", label="vss_ota"))
    sch.add(Inst("g2", LIB["gnd"], 600, 0, role="gnd", net="vss_ota", label="vss_ota"))
    assert _g_nr(sch, legacy_mos()) == 0


def test_r3_probe_declared_rails_and_label_space_keep_extended_grounds():
    from probe.m3._vendor.common_I6r import declared
    from probe.m3.labels import label_space
    c = Circuit(name="modern", devices=[
        Device("R1", "res", {"p": "vss_ota", "n": "shared"}),
        Device("R2", "res", {"p": "vss_ota", "n": "shared"}),
    ])
    ground, _ = declared(c)
    assert ground == ("vss_ota",)
    assert label_space(c) == ["shared"]
