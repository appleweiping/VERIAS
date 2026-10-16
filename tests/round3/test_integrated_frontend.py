"""Regression checks at the strict parser / dataset / native writer integration boundaries."""
from decimal import Decimal

from n2s.datasets import load_spice_top
from n2s.eda.spice_out import write_spice
from n2s.netlist import Circuit, Device, parse_netlist
from n2s.semantics import canon_value, signature


def test_dataset_top_keeps_deck_audit_models_and_declared_ports():
    text = (".model nch nmos level=1\n.param ww=2u\n"
            ".subckt cell vin vout vdd vss\n"
            "M1 vout vin vss vss nch w={ww} l=1u\nR1 vdd vout 1k\n.ends\n")
    c = load_spice_top(text, "cell", profile="r3", dialect="hspice")
    assert c.ledger.complete and not c.ledger.rejected()
    assert "nch" in c.models and "ww" in c.params
    assert [p.name for p in c.interface.ports] == ["vin", "vout", "vdd", "vss"]
    assert c.device("M1").params["w"].value == Decimal("2e-6")
    assert c.subckts["cell"].drawn is True
    from n2s.semantics import ctx_items
    assert not any(item[0] == "subckt" for item in ctx_items(c)[0])


def test_writer_name_map_decodes_spaces_and_matches_folded_emitted_nets():
    source = Circuit("mapped", [
        Device("bias/source", "vsrc", {"p": "VIN A", "n": "0"}, params={"value": "1"}),
        Device("R a", "res", {"p": "VIN A", "n": "0"}, params={"value": "1k"}),
        Device("gain/source", "cccs", {"p": "OUT B", "n": "0"},
               params={"value": "2", "ctrl": "bias/source"}, refs={"ctrl": ("bias", "source")}),
    ])
    restored = parse_netlist(write_spice(source))
    assert {d.name: d.pins for d in restored.devices} == {d.name: d.pins for d in source.devices}
    assert restored.device("gain/source").refs["ctrl"] == ("bias", "source")


def test_spectre_instance_export_keeps_scale_and_case_sensitive_model():
    source = parse_netlist("I5 (out mid) TRANSMISSION_GATE\nR1 (mid 0) resistor r=1M\n", "spectre")
    restored = parse_netlist(write_spice(source))
    assert signature(restored.device("I5")) == signature(source.device("I5"))
    assert canon_value(restored.device("R1").params["r"], "spice").value == Decimal("1e6")


def test_declared_subcircuit_body_takes_precedence_over_pdk_name_pattern():
    text = (".subckt nfet2x d g s b\nM1 d g mid b nfet w=1u l=20n\n"
            "M2 mid g s b nfet w=1u l=20n\n.ends\n"
            ".subckt top out inp vss\nX1 out inp vss vss nfet2x\n.ends\n")
    for instance in ("X1 out inp vss vss nfet2x", "X1 (out inp vss vss) nfet2x"):
        c = load_spice_top(text.replace("X1 out inp vss vss nfet2x", instance), "top", profile="r3")
        assert {d.name for d in c.devices} == {"X1/M1", "X1/M2"}
        assert c.device("X1/M1").pins["s"] == c.device("X1/M2").pins["d"]
        assert all(s.drawn for s in c.subckts.values())
    external = parse_netlist("XM1 d g 0 0 sky130_fd_pr__nfet_01v8 w=1u l=150n\n", profile="r3")
    assert external.device("XM1").kind == "nmos" and external.device("XM1").kind_source == "registry"


def test_selected_top_scope_and_instance_bindings_survive_flat_export():
    text = (".subckt nfet2x d g s b\n.param p1=2\n"
            "M1 d g s b nfet w=1u l=20n nf=p1 m=2\n.ends\n"
            ".subckt top out inp vss\n.param small=4 large=6\n"
            "X1 out inp vss vss nfet2x p1=small m=3\n"
            "X2 out inp vss vss nfet2x p1=large\n.ends\n")
    c = load_spice_top(text, "top", profile="r3", dialect="hspice")
    assert c.device("X1/M1").params["nf"].value == 4
    assert c.device("X2/M1").params["nf"].value == 6
    assert c.device("X1/M1").params["m"].value == 6
    assert c.device("X1/M1").params_raw["nf"] == "p1"
    assert c.device("X1/M1").param_scope["nf"] == "p1@X1"
    from n2s.eda.spice_out import read_spice
    from n2s.display import render_text
    emitted = write_spice(c)
    assert "\n.subckt " not in emitted
    restored = read_spice(emitted, profile="r3", dialect="hspice")
    assert {d.name: signature(d) for d in restored.devices} == {d.name: signature(d) for d in c.devices}
    assert [p.name for p in restored.interface.ports] == ["out", "inp", "vss"]
    assert "nf=4" in " ".join(render_text(c.device("X1/M1"), c, policy="all"))
    assert "nf=6" in " ".join(render_text(c.device("X2/M1"), c, policy="all"))


def test_same_named_instance_override_reads_parent_binding_without_false_cycle():
    text = (".subckt leaf out\n.param p=1\nR1 out 0 {p}\n.ends\n"
            ".subckt top out\n.param p=4\nX1 out leaf p=p\n.ends\n")
    c = load_spice_top(text, "top", profile="r3", dialect="hspice")
    assert c.device("X1/R1").params["value"].value == 4


def test_specialized_values_remain_checked_and_unbound_expressions_remain_preserved():
    from n2s import semantics as sem
    from n2s.eda.spice_out import read_spice
    c = load_spice_top(".subckt top out\n.param r=4\nR1 out 0 {r}\n.ends\n", "top", profile="r3")
    restored = read_spice(write_spice(c), profile="r3")
    assert sem.expr_items(c) == sem.expr_items(restored) == {}
    assert sem.attr_diff(c, restored, {"R1": "R1"}) == []
    restored.device("R1").params["value"] = sem.canon_value("5")
    assert any(part == "A" for part, *_ in sem.attr_diff(c, restored, {"R1": "R1"}))
    unbound = parse_netlist("R1 out 0 {external_r}\n", profile="r3")
    renamed = parse_netlist("R1 out 0 {different_r}\n", profile="r3")
    assert sem.expr_items(unbound) != sem.expr_items(renamed)
    global_expr = load_spice_top(".param rload=1k\n.subckt top out\nR1 out 0 {rload}\n.ends\n",
                                 "top", profile="r3")
    global_rt = read_spice(write_spice(global_expr), profile="r3")
    assert global_expr.device("R1").specialized_params == set()
    assert sem.expr_items(global_expr) == sem.expr_items(global_rt) == {("dev", "r1", "value", "rload"): 1}
    frozen = parse_netlist(".param rload=1k\nR1 out 0 1k\n", profile="r3")
    assert any(part == "expr" for part, *_ in sem.attr_diff(global_expr, frozen, {"R1": "R1"}))
