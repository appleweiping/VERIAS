"""The AMSchem re-implementation (n2s.baselines.amschem7) offline: building blocks, the IR validator, and the three
stages with a scripted model through our xschem gate."""
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from n2s.baselines import amschem7 as AM  # noqa: E402
from n2s.bench7 import load_design  # noqa: E402
from n2s.model import ScriptedClient  # noqa: E402

DECK = """.subckt dut VDD IN OUT
M1 OUT IN 0 0 nmos
R1 VDD OUT 1k
.ends dut
.end
"""
GOOD_IR = {"instances": [{"id": "M1", "symbol": "n2s_nmos4.sym", "x": 100, "y": 100, "rot": 0, "flip": 0},
                         {"id": "R1", "symbol": "n2s_res_v.sym", "x": 130, "y": 0, "rot": 0, "flip": 0}],
           "wires": [{"net": "OUT", "points": [[140, 60], [140, 100]]},
                     {"net": "0", "points": [[140, 130], [160, 130], [160, 160], [140, 160]]}],
           "labels": [{"net": "VDD", "x": 140, "y": 0, "kind": "power"},
                      {"net": "0", "x": 140, "y": 160, "kind": "ground"},
                      {"net": "IN", "x": 100, "y": 130, "kind": "port"},
                      {"net": "OUT", "x": 140, "y": 80, "kind": "port"}]}


def test_building_blocks_find_a_mirror_a_diff_pair_and_a_cs_device():
    deck = """.subckt t VDD VSS INP INN OUT
M1 a INP tail VSS nmos
M2 OUT INN tail VSS nmos
M5 tail bias VSS VSS nmos
M6 bias bias VSS VSS nmos
M3 a a VDD VDD pmos
M4 OUT a VDD VDD pmos
.ends t
.end
"""
    c = load_design(deck, "t", flatten=True)
    types = {b["type"]: b["devices"] for b in AM.match_blocks(c)}
    assert types["pmos_mirror2"] == ["M3", "M4"]
    assert types["nmos_diff_pair_tail"] == ["M1", "M2", "M5"]
    assert types["nmos_mirror2"] == ["M5", "M6"]
    assert len(AM.BLOCKS) == 18


def test_validator_reports_each_error_family():
    c = load_design(DECK, "dut", flatten=True)
    from n2s.io import xschem as XS
    syms = dict(XS.HOUSE)
    dr, rule = AM.ir_to_drawing(GOOD_IR, c, syms)
    assert not rule and AM.n_issues(AM.validate(dr, c, rule)) == 0, AM.validate(dr, c, rule)
    bad = json.loads(json.dumps(GOOD_IR))
    bad["wires"][0]["points"] = [[140, 60], [150, 100]]                      # not Manhattan, and misses the pin
    bad["instances"].append({"id": "X9", "symbol": "n2s_res_v.sym", "x": 0, "y": 0})
    dr, rule = AM.ir_to_drawing(bad, c, syms)
    iss = AM.validate(dr, c, rule)
    assert any("Manhattan" in m for m in iss["rule"]) and any("X9" in m for m in iss["rule"])
    assert iss["net"]                                                          # OUT no longer joined


@pytest.mark.skipif(shutil.which("xschem") is None, reason="needs xschem")
def test_full_pipeline_with_a_scripted_model_is_deliverable(tmp_path):
    plan = {"prototype": {"rows": [["R1"], ["M1"]], "signal_flow": "IN -> M1 -> OUT", "symmetry": [],
                          "port_sides": {"IN": "L", "OUT": "R"}}, "principles": ["current flows down"]}
    replies = [json.dumps(plan), json.dumps(plan), json.dumps(GOOD_IR), json.dumps({"issues": []})]
    cl = ScriptedClient(replies)
    r = AM.run(DECK, tmp_path / "a", cl, "dut", render=False)
    assert r["deliverable"], (r["stages"], r["version"].checks if r["version"] else None)
    assert r["stages"]["valid_ir"] and r["stages"]["validator_issues"] == [0]
    assert [c["step"] for c in r["calls"]] == ["plan", "refine", "ground", "critic1"]
    assert "Building blocks" in cl.calls[0].messages[0].text and "DrawingIntent" in cl.calls[2].messages[0].text


@pytest.mark.skipif(shutil.which("xschem") is None, reason="needs xschem")
def test_direct_ir_is_one_call_and_a_repair_round_fixes_an_invalid_ir(tmp_path):
    cl = ScriptedClient([json.dumps(GOOD_IR)])
    r = AM.run(DECK, tmp_path / "d", cl, "dut", mode="direct", render=False)
    assert r["deliverable"] and [c["step"] for c in r["calls"]] == ["ground"]
    bad = json.loads(json.dumps(GOOD_IR))
    bad["wires"][0]["points"] = [[140, 60], [140, 90]]                        # OUT not joined to M1.d
    plan = {"prototype": {"rows": [["R1"], ["M1"]]}, "principles": []}
    cl2 = ScriptedClient([json.dumps(plan), json.dumps(plan), json.dumps(bad), json.dumps(GOOD_IR),
                          json.dumps({"issues": []})])
    r2 = AM.run(DECK, tmp_path / "f", cl2, "dut", render=False)
    assert r2["stages"]["validator_issues"][0] > 0 and r2["stages"]["validator_issues"][-1] == 0
    assert r2["deliverable"] and "repair1" in [c["step"] for c in r2["calls"]]
    assert "E_net" in cl2.calls[3].messages[0].text


@pytest.mark.skipif(shutil.which("xschem") is None, reason="needs xschem")
def test_runner_writes_a_record_for_a_dev_pair_with_an_invalid_reply(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_amschem", Path(__file__).resolve().parents[2]
                                                  / "scripts/r8/run_amschem.py")
    ra = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ra)
    rec = ra.run_pair("ag-1047", "dev", tmp_path, lambda: ScriptedClient([json.dumps({"instances": []})]),
                      "amschem_direct", code={"code_version": "t"}, render=False)
    assert rec["arm"] == "amschem_direct" and rec["deliverable"] is False and not rec.get("error"), rec.get("trace")
    assert rec["stages"]["validator_issues"][0] > 0 and rec["calls"] == 1
    assert (tmp_path / "dev" / "amschem_direct" / "ag-1047" / "record.json").exists()


def test_official_drawing_converts_to_ir_for_few_shot():
    from n2s.benches import BENCH
    from n2s.drawing import Drawing
    ir = AM.drawing_to_ir(Drawing.from_json((BENCH / "ag-1047" / "reference.json").read_text()))
    assert ir is None or (ir["instances"] and all({"id", "symbol", "x", "y", "rot", "flip"} <= set(i)
                                                   for i in ir["instances"]))
