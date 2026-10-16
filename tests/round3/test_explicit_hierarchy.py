"""Explicit definitions/instances and controlled expansion, independent of inferred functional stages."""
from pathlib import Path

from n2s.design_hierarchy import parse_design, flatten_view, verify_view


SMALL = """.global supply
.param shared=2
.subckt leaf inp out size=1
.param local=3
M1 out inp VSS VSS nch w={size*1u} l=20n m=2
R1 VDD out {local}
R2 supply VDD {shared}
.ends
.subckt middle inp out scale=4
X1 inp out leaf size=scale m=3
X2 inp out leaf size={scale+1}
.ends
.subckt top inp out
Xleft inp out middle scale=6 m=2
Xright out inp middle scale=8
.ends
"""


def test_definitions_instances_ordered_ports_and_local_supply_names():
    design = parse_design(SMALL, "top", dialect="hspice")
    assert design.root.path == () and design.root.cell == "top"
    assert design.definitions["leaf"].ordered_ports == ("inp", "out")
    assert design.definitions["leaf"].defaults == {"size": "1"}
    assert design.definitions["leaf"].local_params == {"local": "3"}
    assert {"VDD", "VSS"} <= set(design.definitions["leaf"].local_nets)
    assert design.definitions["leaf"].global_nets == ("supply",)
    left = design.instances[("Xleft", "X1")]
    right = design.instances[("Xright", "X1")]
    assert left.raw_overrides == {"size": "scale", "m": "3"}
    assert left.effective_params["size"] == 6 and right.effective_params["size"] == 8
    assert left.multiplicity == 6
    assert left.net_map["VSS"] != right.net_map["VSS"]
    assert left.net_map["supply"] == right.net_map["supply"] == "supply"
    assert list(left.port_map) == ["inp", "out"]


def test_stepwise_and_selective_expansion_preserve_attributes_and_bindings():
    design = parse_design(SMALL, "top", dialect="hspice")
    root = design.view()
    assert [d.name for d in root.circuit.devices] == ["Xleft", "Xright"]
    assert root.visible_instances == {"Xleft": ("Xleft",), "Xright": ("Xright",)}
    assert list(root.circuit.device("Xleft").pins) == ["inp", "out"]
    expanded = root.expand(("Xleft",))
    assert set(expanded.visible_instances) == {"Xleft/X1", "Xleft/X2", "Xright"}
    for view in (root, expanded, design.view(depth=1), design.view(depth=2), design.view(("Xleft",))):
        result = verify_view(view)
        assert result.verified, [(i.code, i.detail) for i in result.issues]
    final = flatten_view(root)
    from n2s.graph import verify
    assert verify(design.flatten(), final).verified
    assert final.device("Xleft/X1/M1").params["w"].value == design.flatten().device("Xleft/X1/M1").params["w"].value
    assert final.device("Xleft/X1/M1").params["m"].value == 12
    assert "Xleft/X1/VDD" in final.nets() and "Xright/X1/VDD" in final.nets()


def test_port_and_parameter_edits_are_not_hidden_by_original_hierarchy():
    design = parse_design(SMALL, "top", dialect="hspice")
    changed = design.view()
    changed.circuit.device("Xleft").pins["inp"] = "out"
    assert not verify_view(changed).verified
    changed = design.view()
    changed.circuit.device("Xleft").params_raw["scale"] = "99"
    assert not verify_view(changed).verified
    changed = design.view()
    pins = changed.circuit.device("Xleft").pins
    changed.circuit.device("Xleft").pins = dict(reversed(list(pins.items())))
    assert not verify_view(changed).verified  # X connections are positional; unordered name sets are insufficient


def test_unresolved_override_is_not_replaced_by_definition_default():
    design = parse_design(".subckt leaf inp out\n.param size=2\nM1 out inp 0 0 nch w=size\n.ends\n"
                          ".subckt top inp out\nX1 inp out leaf size=external_size\n.ends\n", "top")
    assert design.flatten().device("X1/M1").params["w"].value is None
    assert "size" in design.instances[("X1",)].unresolved_params
    for depth in (0, 1):
        view = design.view(depth=depth)
        assert flatten_view(view).device("X1/M1").params["w"].value is None
        assert verify_view(view).verified


def test_align_vco_multilevel_repeated_instances_and_scope_pages():
    source = Path(__file__).resolve().parents[2] / "data/raw/align_examples/vco_dtype_12_hierarchical.sp"
    if not source.exists():
        source = Path(__file__).resolve().parents[2] / "results/round3_hierarchy/cases/align_vco.sp"
    design = parse_design(source.read_text(), "vco_dtype_12_hierarchical", dialect="hspice")
    stats = design.stats()
    assert stats["definition_count"] == 4 and stats["instance_count"] == 26
    assert stats["max_instance_depth"] == 2 and stats["flat_device_count"] == 144
    assert stats["instances_per_definition"]["three_terminal_inv"] == 16
    assert len(design.root.ordered_ports) == 27
    for depth, count, macros in ((0, 10, 10), (1, 96, 16), (2, 144, 0)):
        view = design.view(depth=depth)
        assert len(view.circuit.devices) == count and len(view.visible_instances) == macros
        result = verify_view(view)
        assert result.verified, [(i.code, i.detail) for i in result.issues]
    page = design.view(("xI1", "xI1<1>"))
    assert [d.name for d in page.circuit.devices] == ["MN34", "MN33", "MP34", "MP33"]
    assert page.circuit.device("MN34").params["nfin"].value == 4
    assert page.circuit.device("MN34").params["nf"].value == 24
    from n2s.graph import verify
    assert verify(design.flatten(), flatten_view(design.view())).verified
    assert design.to_dict()["definitions"]["three_terminal_inv"]["ordered_ports"] == [
        "VDD", "VSS", "VBIAS", "VIN", "VOUT"]
