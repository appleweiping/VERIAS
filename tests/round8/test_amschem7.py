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


HIER = """.subckt inv VDD VSS A Y
M1 Y A VSS VSS nmos
M2 Y A VDD VDD pmos
.ends inv
.subckt dut VDD VSS IN OUT
R1 IN a 1k
X1 VDD VSS a OUT inv
.ends dut
.end
"""


def test_a_subcircuit_instance_is_drawn_as_its_block_and_validated_on_that_circuit(tmp_path):
    """Round-8 fix: the IR was validated against the flattened circuit, so the block the symbol table offers was
    'not a netlist device' and every device inside it 'not placed' (5 of 11 probe failures)."""
    from n2s.studio.session import Session
    s = Session(HIER, tmp_path / "h", "dut", render=False)
    syms = AM.symbol_lookup(s)
    block = next(f for f, h in syms.items() if h.kind == "subckt")
    ir = {"instances": [{"id": "X1", "symbol": block, "x": 200, "y": 100, "rot": 0, "flip": 0},
                        {"id": "R1", "symbol": "n2s_res_h.sym", "x": 60, "y": 100, "rot": 0, "flip": 0}],
          "wires": [], "labels": []}
    dr, rule = AM.ir_to_drawing(ir, s.circuit, syms)
    assert not any("not a netlist device" in m or "not placed" in m for m in rule), rule
    assert "X1" in dr.devices and dr.devices["X1"].kind == "subckt"


@pytest.mark.skipif(shutil.which("xschem") is None, reason="needs xschem")
def test_repair_prompt_restates_the_netlist_and_the_current_ir(tmp_path):
    """Round-8 fix: model calls are stateless; a repair prompt with the issue list alone left the model nothing to
    correct (replies came back with no instances)."""
    bad = json.loads(json.dumps(GOOD_IR))
    bad["wires"][0]["points"] = [[140, 60], [140, 90]]
    plan = {"prototype": {"rows": [["R1"], ["M1"]]}, "principles": []}
    cl = ScriptedClient([json.dumps(plan), json.dumps(plan), json.dumps(bad), json.dumps(GOOD_IR),
                         json.dumps({"issues": []})])
    AM.run(DECK, tmp_path / "r", cl, "dut", render=False)
    rep = cl.calls[3].messages[0].text
    assert "M1 OUT IN 0 0 nmos" in rep and "[140, 90]" in rep and "E_net" in rep and "n2s_nmos4.sym" in rep


def test_run_amschem_may_rerun_its_own_failed_pairs_but_not_another_harness(tmp_path):
    """Round 8 fix: run_amschem used run_eesch's guard, which refused every run_amschem job directory, so an
    infrastructure failure could never be re-run."""
    import json as _json
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "scripts" / "r7"))
    import run_eesch as RE
    d = tmp_path / "job"
    d.mkdir()
    (d / "record.json").write_text(_json.dumps({"harness": "run_amschem"}))
    assert RE.guard_dir(d, harness="run_amschem") is None
    assert "not run_eesch" in RE.guard_dir(d)
    (d / "record.json").write_text(_json.dumps({"harness": "run_studio"}))
    assert "run_studio" in RE.guard_dir(d, harness="run_amschem")
