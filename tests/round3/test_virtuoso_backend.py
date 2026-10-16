"""Offline backend checks: these do NOT assert native Virtuoso execution."""
from copy import deepcopy
import json

import pytest

from n2s.eda.virtuoso import (MappingError, compare_native_dump, compile_skill, design_ir,
                            fit_master, mapping_template, write_package)
from n2s.netlist import parse_top
from n2s.schematic import Inst, Schematic, Wire
from n2s.symbols import LIB


def fixture():
    circuit = parse_top(".subckt divider vin vout vss\nR1 vin vout 1k\nR2 vout vss 2k\n.ends", "divider", profile="r3")
    sch = Schematic("divider")
    sch.add(Inst("r1", LIB["res_v"], 100, 100, dev="R1"))
    sch.add(Inst("r2", LIB["res_v"], 100, 200, dev="R2"))
    sch.wires.append(Wire("vout", [sch.insts["r1"].pin_xy("n"), sch.insts["r2"].pin_xy("p")]))
    design = design_ir({"divider": (circuit, sch)}, top="divider")
    mapping = mapping_template(design)
    mapping.update(confirmed=True, target_library="OFFLINE_TEST_ONLY", coordinate_scale=.01, snap_grid=.1,
                   pin_master=dict(library="MEASURE_IN_LAB", cell="iopin", view="symbol"),
                   symbol_pin_master=dict(library="MEASURE_IN_LAB", cell="sympin", view="symbol"))
    for spec in mapping["masters"].values():
        spec.update(confirmed=True, library="OFFLINE_FIXTURE", cell="res", view="symbol")
        spec["bbox"] = [0, -.6, .2, 0]
        spec["pins"] = {r: dict(terminal=r, xy=[x*.01, -y*.01]) for r, (x, y) in LIB["res_v"].pins.items()}
        spec["properties"] = {"value": dict(name="r", type="string", transform="identity")}
    return design, mapping


def test_package_is_explicitly_pending_native_execution(tmp_path):
    design, mapping = fixture()
    status = write_package(design, tmp_path, mapping)
    assert status == dict(native_execution="not_run", native_netlist_verified=False,
                          mapping="compiled", executable=True)
    script = (tmp_path / "import.il").read_text()
    assert "schCheck(cv) dbSave(cv) n2sDumpCell(cv)" in script
    assert "n2sAssertPin" in script and "Cellview already exists" in script
    assert "schCreateWire" in script and "schCreateSymbolPin" in script
    assert json.loads((tmp_path / "design.json").read_text())["cells"]["divider"]["devices"][0]["params"] == {"value": "1k"}


def test_actual_dump_detects_miswire_value_and_missing_port():
    design, mapping = fixture()
    _, expected, _ = compile_skill(design, mapping)
    text = "\n".join("\t".join(row) for row in expected)
    assert compare_native_dump(expected, text)["db_contract_ok"]
    assert not compare_native_dump(expected, text)["native_netlist_verified"]
    for changed in (text.replace("1k", "2k"), text.replace("\tvin", "\tvout"),
                    "\n".join(line for line in text.splitlines() if "\tPORT\t" not in line)):
        assert not compare_native_dump(expected, changed)["db_contract_ok"]


@pytest.mark.parametrize("change", ["unconfirmed", "wrong_pin", "wrong_geometry", "missing_param", "global", "context"])
def test_mapping_errors_fail_before_emitting_an_import(change):
    design, mapping = fixture()
    spec = next(iter(mapping["masters"].values()))
    if change == "unconfirmed": mapping["confirmed"] = False
    if change == "wrong_pin": spec["pins"].pop("n")
    if change == "wrong_geometry": spec["pins"]["n"]["xy"][0] += 1
    if change == "missing_param": spec["properties"] = {}
    if change == "global": design["cells"]["divider"]["globals"].append("vdd")
    if change == "context": design["cells"]["divider"]["source_context"]["params"] = {"rload": "1k"}
    with pytest.raises(MappingError): compile_skill(design, mapping)


def test_mirror_transform_preserves_all_routed_pin_positions():
    pins = {"d": (1, 2), "g": (-1, 0), "s": (1, -2), "b": (0, 0)}
    targets = {r: (10-x, 20+y) for r, (x, y) in pins.items()}
    assert fit_master(pins, targets) == ([10, 20], "MY")


def test_native_hierarchy_creates_symbols_and_actual_references():
    design, mapping = fixture()
    child = deepcopy(design["cells"]["divider"])
    child["ports"] = child["ports"][:2]
    parent = deepcopy(child)
    parent["devices"] = [dict(name="x1", kind="subckt", model="divider", pins={"p0": "vin", "p1": "vout"},
                                pin_positions={"p0": [100, 100], "p1": [200, 100]}, params={}, refs={},
                                child_cell="child", path=["x1"], source_params={}, visible_text="x1")]
    parent["wires"] = []
    design["cells"] = {"divider": parent, "child": child}
    script, expected, names = compile_skill(design, mapping)
    assert f'"{names["cells"]["child"]}" "symbol"' in script
    assert any(r[1] == "PIN" and r[2] == names["instances"]["divider"]["x1"] for r in expected)
    parent["devices"][0]["params"] = {"gain": "2"}
    with pytest.raises(MappingError, match="overrides"):
        compile_skill(design, mapping)
