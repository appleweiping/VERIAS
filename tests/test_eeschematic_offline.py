"""Offline tests for the EEschematic baseline port (no network / no real LLM calls).

1. Deterministic steps reproduce the runs printed in the official notebooks byte-for-byte
   (test_action_test_inv.ipynb and test_action_test_ota1.ipynb, commit 71c6c78):
   node table, place_port, extract_wire_connections + connection, the +4 shift + re-wire,
   Step 7 junction conversion and source_placement.
2. JSON -> IR conversion: the notebook's final OTA schematic (after its VCoT wiring loop) and our
   LLM-free inverter / common-source runs extract (also via draw.io) to circuits equivalent to the netlist.
3. The VCoT control flow with a scripted fake LLM (verify -> Modify -> modify -> good; identify -> fix ->
   []), budget exhaustion and LLM failures never raise.

Run:  python tests/test_eeschematic_offline.py      (or pytest)
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from n2s.baselines import eeschematic as ee  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.graph import equivalent  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

# ----------------------------------------------------------------------------- fixtures (from the notebooks)
INV_NET = """M1 out in vdd vdd pmos W=1u L=0.09u
M2 out in 0 0 nmos W=1u L=0.09u

Vin in 0 DC 0.9
vdd vdd 0 1.8"""

OTA_NET = """M3 out1 out1 vdd vdd pmos W=1u L=0.09u
M4 out2 out1 vdd vdd pmos W=1u L=0.09u
M1 out1 in1 midp 0 nmos W=1u L=0.09u
M2 out2 in2 midp 0 nmos W=1u L=0.09u
M5 midp bias 0 0 nmos W=1u L=0.09u
Vin1 in1 0 DC 0.9
Vin2 in2 0 DC 0.9
Vbias bias 0 DC 0.9
vdd vdd 0 1.8"""


def comp(t, name, x, y, flip="none", value="", rot="0"):
    return {"typeName": t, "name": name, "value": value, "origin": {"x": x, "y": y}, "rotation": rot, "flip": flip}


# Gemini placement of the inverter (test_action_test_inv.ipynb, cell 19); optimise kept it unchanged
INV_PLACE = {"componentInstances": [comp("pFET", "M1", 0, 20, value="pmos W=1u L=0.09u"),
                                    comp("nFET", "M2", 0, 0, value="nmos W=1u L=0.09u"),
                                    comp("VDD", "VDD", 0, 40), comp("GND", "GND", 0, -20)]}
# Gemini placement + optimisation of the OTA (test_action_test_ota1.ipynb, cells 19 / 22)
OTA_PLACE = {"componentInstances": [comp("pFET", "M3", -15, 40, value="pmos W=1u L=0.09u"),
                                    comp("pFET", "M4", 15, 40, value="pmos W=1u L=0.09u"),
                                    comp("nFET", "M1", -15, 15, value="nmos W=1u L=0.09u"),
                                    comp("nFET", "M2", 15, 15, value="nmos W=1u L=0.09u"),
                                    comp("nFET", "M5", 0, -10, value="nmos W=1u L=0.09u"),
                                    comp("VDD", "VDD", 0, 60), comp("GND", "GND", 0, -30)]}
OTA_OPT = json.loads(json.dumps(OTA_PLACE))
OTA_OPT["componentInstances"][0]["flip"] = "horizontal"   # M3
OTA_OPT["componentInstances"][3]["flip"] = "horizontal"   # M2

# printed outputs (compact wire = [start 'T_inst', end 'T_inst' | 'J(x,y)', 'v-3 h2 ...', netName])
INV_WIRES = [["VDD_VDD", "S_M1", "v-3 h2 v-12", "VDD"], ["VDD_VDD", "B_M1", "v-3 h4 v-17 h-2", "VDD"],
             ["G_M1", "G_M2", "h-2 v-20 h2", "G_M1"], ["G_M1", "io_pVin", "h-10", "G_M1"],
             ["GND_GND", "S_M2", "v2 h2 v12", "GND"], ["GND_GND", "B_M2", "v2 h4 v17 h-2", "GND"],
             ["D_M1", "D_M2", "v-10", "D_M1"]]
INV_NODES = {"S_M1": (2, 25, 2, 27), "B_M1": (2, 20, 4, 20), "D_M1": (2, 15, 2, 13), "G_M1": (-3, 20, -5, 20),
             "D_M2": (2, 5, 2, 7), "B_M2": (2, 0, 4, 0), "S_M2": (2, -5, 2, -7), "G_M2": (-3, 0, -5, 0),
             "VDD_VDD": (0, 40, 0, 37), "GND_GND": (0, -19, 0, -17), "io_pVin": (-13, 20, -13, 20)}
OTA_PORTS = [comp("port", "pVin1", -33, 15, value="in1"), comp("port", "pVin2", 33, 15, "horizontal", "in2"),
             comp("port", "pVbias", -18, -10, value="bias")]
OTA_WIRES_COMPLETE = [  # cell 34
    ["D_M4", "D_M2", "v-2 h-4 v-13", "D_M4"], ["D_M5", "S_M1", "v2 h-15 v13", "D_M5"], ["D_M5", "S_M2", "v2 h11 v13", "D_M5"],
    ["VDD_VDD", "S_M3", "v-3 h-17 v-12", "VDD"], ["VDD_VDD", "B_M3", "v-3 h-19 v-17 h2", "VDD"],
    ["VDD_VDD", "S_M4", "v-3 h17 v-12", "VDD"], ["VDD_VDD", "B_M4", "v-3 h19 v-17 h-2", "VDD"],
    ["G_M1", "io_pVin1", "h-15", "G_M1"], ["GND_GND", "B_M1", "v2 h-11 v42 h-2", "GND"],
    ["GND_GND", "B_M2", "v2 h11 v42 h2", "GND"], ["GND_GND", "S_M5", "v2 h2 v12", "GND"],
    ["GND_GND", "B_M5", "v2 h4 v17 h-2", "GND"], ["G_M5", "io_pVbias", "h-15", "G_M5"], ["G_M2", "io_pVin2", "h15", "G_M2"],
    ["G_M3", "D_M1", "h-1 v-20", "G_M3"], ["G_M3", "G_M4", "h24", "G_M3"], ["D_M3", "D_M1", "v-2 h4 v-13", "D_M3"]]
OTA_WIRES_SHIFTED = [  # cell 45 (after the +4 shift of flipped FETs)
    ["D_M4", "D_M2", "v-15", "D_M4"], ["D_M5", "S_M1", "v2 h-15 v13", "D_M5"], ["D_M5", "S_M2", "v2 h15 v13", "D_M5"],
    ["VDD_VDD", "S_M3", "v-3 h-13 v-12", "VDD"], ["VDD_VDD", "B_M3", "v-3 h-15 v-17 h2", "VDD"],
    ["VDD_VDD", "S_M4", "v-3 h17 v-12", "VDD"], ["VDD_VDD", "B_M4", "v-3 h19 v-17 h-2", "VDD"],
    ["G_M1", "io_pVin1", "h-15", "G_M1"], ["GND_GND", "B_M1", "v2 h-11 v42 h-2", "GND"],
    ["GND_GND", "B_M2", "v2 h15 v42 h2", "GND"], ["GND_GND", "S_M5", "v2 h2 v12", "GND"],
    ["GND_GND", "B_M5", "v2 h4 v17 h-2", "GND"], ["G_M5", "io_pVbias", "h-15", "G_M5"], ["G_M2", "io_pVin2", "h11", "G_M2"],
    ["G_M3", "G_M4", "h20", "G_M3"], ["G_M3", "D_M1", "h-5 v-20", "G_M3"], ["D_M3", "D_M1", "v-15", "D_M3"]]
# state after the notebook's VCoT wiring loop (cell 74, iteration 5): components and wires
OTA_FINAL_COMPS = [comp("pFET", "M3", -11, 40, "horizontal", "pmos W=1u L=0.09u"), comp("pFET", "M4", 15, 40, value="pmos W=1u L=0.09u"),
                   comp("nFET", "M1", -15, 15, value="nmos W=1u L=0.09u"), comp("nFET", "M2", 19, 15, "horizontal", "nmos W=1u L=0.09u"),
                   comp("nFET", "M5", 0, -10, value="nmos W=1u L=0.09u"), comp("VDD", "VDD", 0, 60), comp("GND", "GND", 2, -29),
                   comp("port", "pVin1", -25, 15, value="in1"), comp("port", "pVin2", 27, 15, "horizontal", "in2"),
                   comp("port", "pVbias", -5, -10, value="bias")]
OTA_FINAL_WIRES = [
    ["D_M4", "D_M2", "v-15", "D_M4"], ["D_M5", "S_M1", "v2 h-15 v13", "D_M5"], ["D_M5", "S_M2", "v2 h15 v13", "D_M5"],
    ["VDD_VDD", "S_M3", "v-3 h-13 v-12", "VDD"], ["VDD_VDD", "B_M3", "v-3 h-15 v-17 h2", "VDD"],
    ["VDD_VDD", "S_M4", "v-3 h17 v-12", "VDD"], ["VDD_VDD", "B_M4", "v-3 h19 v-17 h-2", "VDD"],
    ["G_M1", "io_pVin1", "h-7", "G_M1"], ["GND_GND", "B_M1", "v2 h-13 v41 h-2", "GND"],
    ["GND_GND", "B_M2", "v2 h13 v41 h2", "GND"], ["GND_GND", "S_M5", "v13", "GND"],
    ["GND_GND", "B_M5", "v2 h2 v16 h-2", "GND"], ["G_M5", "io_pVbias", "h-2", "G_M5"], ["G_M2", "io_pVin2", "h5", "G_M2"],
    ["G_M3", "G_M4", "h20", "G_M3"], ["G_M3", "D_M1", "h2 v-18 h-7 v-2", "G_M3"],
    ["D_M3", "D_M1", "v-2 h6 v-11 h-6 v-2", "D_M3"]]
OTA_START = [("D_M4", 17, 35, 17, 33), ("D_M5", 2, -5, 2, -3), ("D_M5", 2, -5, 2, -3)] + [("VDD_VDD", 0, 60, 0, 57)] * 4 + \
    [("G_M3", -8, 40, -6, 40)] * 3 + [("G_M1", -18, 15, -20, 15)] + [("GND_GND", 2, -28, 2, -26)] * 4 + \
    [("G_M5", -3, -10, -5, -10), ("G_M2", 22, 15, 24, 15)]
OTA_END = [("D_M2", 17, 20, 17, 22), ("S_M1", -13, 10, -13, 8), ("S_M2", 17, 10, 17, 8), ("S_M3", -13, 45, -13, 47),
           ("B_M3", -13, 40, -15, 40), ("S_M4", 17, 45, 17, 47), ("B_M4", 17, 40, 19, 40), ("D_M3", -13, 35, -13, 33),
           ("G_M4", 12, 40, 10, 40), ("D_M1", -13, 20, -13, 22), ("io_pVin1", -25, 15, -25, 15), ("B_M1", -13, 15, -11, 15),
           ("B_M2", 17, 15, 15, 15), ("S_M5", 2, -15, 2, -17), ("B_M5", 2, -10, 4, -10), ("io_pVbias", -5, -10, -5, -10),
           ("io_pVin2", 27, 15, 27, 15)]
OTA_JUNCTIONS = [  # cell 79
    [("D_M5", "S_M1"), ("D_M5", "S_M2"), (2, -3)], [("VDD_VDD", "S_M3"), ("VDD_VDD", "B_M3"), (-13, 57)],
    [("VDD_VDD", "S_M4"), ("VDD_VDD", "B_M4"), (17, 57)], [("GND_GND", "B_M5"), ("GND_GND", "B_M2"), (4, -26)],
    [("G_M3", "G_M4"), ("G_M3", "D_M1"), (-6, 40)], [("D_M3", "D_M1"), ("G_M3", "D_M1"), (-13, 22)],
    [("VDD_VDD", "B_M4"), ("VDD_VDD", "B_M3"), (0, 57)], [("GND_GND", "B_M1"), ("GND_GND", "B_M2"), (2, -26)]]
OTA_STEP7 = [  # cell 81 (ordered)
    ["S_M2", "J(2,-3)", "v-13 h-15", "D_M5"], ["B_M3", "J(-13,57)", "h-2 v17 h2", "VDD"],
    ["B_M4", "J(17,57)", "h2 v17 h-2", "VDD"], ["B_M2", "J(4,-26)", "h-2 v-41 h-11", "GND"],
    ["D_M1", "J(-6,40)", "v2 h7 v18", "G_M3"], ["D_M1", "J(-13,22)", "v2", "D_M3"],
    ["B_M3", "J(0,57)", "h-2 v17 h15", "VDD"], ["B_M2", "J(2,-26)", "h-2 v-41 h-13", "GND"],
    ["D_M4", "D_M2", "v-15", "D_M4"], ["D_M5", "S_M1", "v2 h-15 v13", "D_M5"], ["VDD_VDD", "S_M3", "v-3 h-13 v-12", "VDD"],
    ["VDD_VDD", "S_M4", "v-3 h17 v-12", "VDD"], ["G_M1", "io_pVin1", "h-7", "G_M1"],
    ["GND_GND", "B_M1", "v2 h-13 v41 h-2", "GND"], ["GND_GND", "S_M5", "v13", "GND"], ["GND_GND", "B_M5", "v2 h2 v16 h-2", "GND"],
    ["G_M5", "io_pVbias", "h-2", "G_M5"], ["G_M2", "io_pVin2", "h5", "G_M2"], ["G_M3", "G_M4", "h20", "G_M3"],
    ["D_M3", "D_M1", "v-2 h6 v-11 h-6 v-2", "D_M3"]]
OTA_SOURCE_COMPS = [  # cell 84 (appended components)
    comp("vdc", "vin1", -40, -11, value="DC 0.9"), comp("GND", "GND0", -40, -28), comp("port", "pVin1_1", -40, 6, value="in1", rot="270"),
    comp("vdc", "vin2", -40, 40, value="DC 0.9"), comp("GND", "GND1", -40, 23), comp("port", "pVin2_1", -40, 60, value="in2", rot="270"),
    comp("vdc", "vbias", -50, -11, value="DC 0.9"), comp("GND", "GND2", -50, -28), comp("port", "pVbias_1", -50, 6, value="bias", rot="270"),
    comp("vdc", "vdd", -50, 40, value="DC 0.9"), comp("GND", "GND3", -50, 23), comp("VDD", "vdd1", -50, 60, value="1.8")]
OTA_SOURCE_WIRES = [["io_pVin1_1", "pos_vin1", "v-13", "vin1"], ["neg_vin1", "GND_GND0", "v-12", "GND0"],
                    ["io_pVin2_1", "pos_vin2", "v-16", "vin2"], ["neg_vin2", "GND_GND1", "v-12", "GND1"],
                    ["io_pVbias_1", "pos_vbias", "v-13", "vbias"], ["neg_vbias", "GND_GND2", "v-12", "GND2"],
                    ["VDD_vdd1", "pos_vdd", "v-16", "vdd"], ["neg_vdd", "GND_GND3", "v-12", "GND3"]]


# ----------------------------------------------------------------------------- helpers
def cw(w):
    s = w["startLocation"]["prop"]
    e = w["endLocation"]
    if e["type"] == "junction":
        jp = e["prop"]["junctionPosition"]
        ek = f"J({jp['x']},{jp['y']})"
    else:
        ek = f"{e['prop']['terminalName']}_{e['prop']['instanceName']}"
    return [f"{s['terminalName']}_{s['instanceName']}", ek, " ".join(f"{p['direction']}{p['length']}" for p in w["relativePaths"]),
            w["netName"]]


def expand(c):
    sk, ek, path, net = c
    t, i = sk.split("_", 1)
    et, ei = ek.split("_", 1)
    rel = [{"direction": p[0], "length": int(p[1:])} for p in path.split()]
    return {"startLocation": {"type": "terminal", "prop": {"instanceName": i, "terminalName": t}}, "relativePaths": rel,
            "endLocation": {"type": "terminal", "prop": {"instanceName": ei, "terminalName": et}}, "netName": net}


def ms(lst):
    return Counter(tuple(x) for x in lst)


def wires_for(netlist, schema):
    nodes, _ = ee.get_device_info(schema["componentInstances"])
    return ee.connection(*ee.extract_wire_connections(netlist, nodes))


def wire_ends_on_pins(sch):
    """Every wire end lies on a pin, a dot or another wire (no dangling ends)."""
    _, st = extract(sch)
    return st["dangling_ends"] == 0


def roundtrip(sch):
    return read_drawio(to_drawio(sch), name=sch.name)


# ----------------------------------------------------------------------------- tests
def test_assets_loaded():
    assert ee.PROMPTS["place_new"] and "Please remain unflip and unrotate." in ee.PROMPTS["place_new"]
    assert ee.PROMPTS["optimise"] and ee.PROMPTS["modify"] and ee.PROMPTS["wire_correction"]
    assert "\r" not in ee.PROMPTS["optimise"]
    for k in ("place", "optimise_query", "optimise_check", "modify_suggest", "modify_action", "verify_examples", "verify",
              "wire_examples_gd", "wire_correct", "wire_examples", "wire_identify"):
        assert k in ee.TEMPLATES, k
    for img in ("place_good.png", "place_bad.png", "wiring_good.png", "wiring_bad.png"):
        assert ee._image(img)[:4] == b"\x89PNG"
    # template substitution reproduces the f-string
    p = ee._fill(ee.TEMPLATES["place"], {"prompt_for_placing": "SYS", "netlist_generated_clean": "NET"})
    assert p == "\nsystem:SYS\nuser: NET\n"


def test_extract_code():
    assert ee.extract_code("bla\n'''Modify'''\n") == "Modify"
    assert ee.extract_code("Step3 ... '''Modify'''\n```json\n{}\n```") != "Modify"   # any other block -> 'good'
    assert json.loads(ee.extract_code("x ```json\n{\"a\": 1}\n``` y")) == {"a": 1}
    assert ee.extract_code("```python\n['Wire from G_M1']  # c\n```").strip() == "['Wire from G_M1']"
    assert ee.extract_code("no code") == ""


def test_inverter_matches_notebook():
    nodes, rows = ee.get_device_info(INV_PLACE["componentInstances"])
    port = ee.place_port(INV_NET, nodes, rows, INV_PLACE, offset=10)       # inv notebook used 10 grid
    nodes_p, _ = ee.get_device_info(port["componentInstances"])
    assert nodes_p == INV_NODES, nodes_p
    assert ms(cw(w) for w in wires_for(INV_NET, port)) == ms(INV_WIRES)


def test_ota_ports_and_wiring_match_notebook():
    nodes, rows = ee.get_device_info(OTA_OPT["componentInstances"])
    port = ee.place_port(OTA_NET, nodes, rows, OTA_OPT)
    assert port["componentInstances"][7:] == OTA_PORTS
    complete = dict(port, wires=wires_for(OTA_NET, port))
    assert ms(cw(w) for w in complete["wires"]) == ms(OTA_WIRES_COMPLETE)
    shifted = ee.position_modify_shift(complete)
    assert [c["origin"]["x"] for c in shifted["componentInstances"][:5]] == [-11, 15, -15, 19, 0]
    assert ms(cw(w) for w in wires_for(OTA_NET, shifted)) == ms(OTA_WIRES_SHIFTED)


def test_ota_step7_and_sources_match_notebook():
    wires = [expand(c) for c in OTA_FINAL_WIRES]
    junc = ee.check_segment_segment_overlap(wires, OTA_START, OTA_END)
    assert [[j["segment1"], j["segment2"], j["turning_junction"][0]] for j in junc] == [list(x) for x in OTA_JUNCTIONS]
    upd = ee.clean_and_merge_paths(ee.update_wires_to_junctions(wires, OTA_START, OTA_END, junc))
    assert [cw(w) for w in upd] == OTA_STEP7
    schema = {"componentInstances": OTA_FINAL_COMPS, "wires": upd}
    nodes, _ = ee.get_device_info(OTA_FINAL_COMPS)
    out = ee.source_placement(OTA_NET, nodes, schema)
    assert out["componentInstances"][10:] == OTA_SOURCE_COMPS
    assert [cw(w) for w in out["wires"][len(upd):]] == OTA_SOURCE_WIRES


def test_ota_final_schematic_to_ir_is_equivalent():
    """The notebook's final OTA (after its wiring VCoT + Step 7 + sources) converted to our IR."""
    wires = [expand(c) for c in OTA_FINAL_WIRES]
    junc = ee.check_segment_segment_overlap(wires, OTA_START, OTA_END)
    upd = ee.clean_and_merge_paths(ee.update_wires_to_junctions(wires, OTA_START, OTA_END, junc))
    nodes, _ = ee.get_device_info(OTA_FINAL_COMPS)
    final = ee.source_placement(OTA_NET, nodes, {"componentInstances": OTA_FINAL_COMPS, "wires": upd})
    c = parse_netlist(OTA_NET, "ota")
    ctx = ee.normalize(c)
    sch = ee.to_schematic(final, ctx)
    kinds = Counter(i.sym.name for i in sch.insts.values() if i.role == "device")
    assert kinds == Counter({"nmos_ee": 3, "pmos_ee": 2, "vsrc_ee": 4}), kinds
    assert {i.label for i in sch.insts.values() if i.role == "device"} == {d.name for d in c.devices}
    assert len(sch.dots) == 8
    assert wire_ends_on_pins(sch)
    ext, st = extract(sch)
    assert st["unattached_pins"] == 0, st
    assert equivalent(c, ext, "strict")
    ext2, _ = extract(roundtrip(sch))
    assert equivalent(c, ext2, "strict")


def test_pin_geometry_flip_and_rotation():
    """IR pins land exactly on their pin model (1 grid = 10 px, y flipped) for every supported orientation."""
    ctx = ee.normalize(parse_netlist("M1 d g s b nmos\nM2 d g s b pmos\n", "t"))
    cases = [("nFET", "M1", 3, -7, "none", "0"), ("nFET", "M1", 3, -7, "horizontal", "0"), ("nFET", "M1", 3, -7, "vertical", "0"),
             ("nFET", "M1", 3, -7, "none", "180"), ("pFET", "M2", -4, 9, "horizontal", "0"), ("pFET", "M2", -4, 9, "none", "180")]
    for t, n, x, y, f, r in cases:
        cs = [comp(t, n, x, y, f, rot=r)]
        nodes, _ = ee.get_device_info(cs)
        sch = ee.to_schematic({"componentInstances": cs, "wires": []}, ctx)
        inst = next(iter(sch.insts.values()))
        for role in "dgsb":
            gx, gy = nodes[f"{role.upper()}_{n}"][:2]
            assert inst.pin_xy(role) == (gx * 10, -gy * 10), (t, f, r, role, inst.pin_xy(role), (gx, gy))
        # survives the draw.io round trip
        rt = roundtrip(sch)
        i2 = next(iter(rt.insts.values()))
        for role in "dgsb":
            a, b = inst.pin_xy(role), i2.pin_xy(role)
            assert abs(a[0] - b[0]) < 1e-3 and abs(a[1] - b[1]) < 1e-3
    # unsupported orientation: no pins in their model -> no wires
    nodes, _ = ee.get_device_info([comp("nFET", "M1", 0, 0, rot="90")])
    assert nodes == {}


def test_inverter_offline_pipeline_is_equivalent():
    c = parse_netlist(INV_NET, "inv")
    sch, final = ee.finish_from_placement(c, INV_PLACE)
    assert wire_ends_on_pins(sch)
    ext, _ = extract(sch)
    assert equivalent(c, ext, "strict")
    ext2, _ = extract(roundtrip(sch))
    assert equivalent(c, ext2, "strict")


def test_normalisation_and_extension_passives():
    """Arbitrary names + a resistor (extension): helper vdd source, renamed V source, names mapped back."""
    net = """* cs amp
MN_1 Vout VIN gnd gnd nmos
R_L VDD Vout 1k
V_in VIN gnd DC 0.9
.end"""
    c = parse_netlist(net, "cs")
    ctx = ee.normalize(c)
    assert ctx.helpers == {"vdd"} and "vdd vdd 0 1.8" in ctx.netlist
    assert "Vvin vin 0 DC 0.9" in ctx.netlist and "MN1 vout vin 0 0 NMOS" in ctx.netlist and "RL vdd vout 1k" in ctx.netlist
    assert ctx.extended == ["R_L"]
    place = {"componentInstances": [comp("nFET", "MN1", 0, 0, value="nmos"), comp("resistor", "RL", 2, 14, value="1k", rot="90"),
                                    comp("VDD", "VDD", 2, 30), comp("GND", "GND", 2, -15)]}
    sch, final = ee.finish_from_placement(c, place)
    names = {i.label for i in sch.insts.values() if i.role == "device"}
    assert names == {"MN_1", "R_L", "V_in"}, names            # helper supply source is not drawn
    assert any(i.sym.name == "res_ee_v" for i in sch.insts.values())
    assert wire_ends_on_pins(sch)
    ext, _ = extract(roundtrip(sch))
    assert equivalent(c, ext, "strict")


# ----------------------------------------------------------------------------- VCoT control flow (scripted fake LLM)
SEG_FIX = json.dumps([{"startlocation": "D_M3", "start": [-13, 35], "end": [-13, 33]}, {"start": [-13, 33], "end": [-7, 33]},
                      {"start": [-7, 33], "end": [-7, 22]}, {"start": [-7, 22], "end": [-13, 22]},
                      {"endlocation": "D_M1", "start": [-13, 22], "end": [-13, 20]}], indent=2)


def make_fake(script):
    calls = []

    def fake_chat(model, messages, temperature=0.0, max_tokens=4096, sample_id=0, tag="", **kw):
        what = tag.split(":")[-1]
        content = messages[0]["content"]
        n_img = sum(1 for p in content if isinstance(p, dict) and p.get("type") == "image_url") if isinstance(content, list) else 0
        calls.append((what, n_img, sample_id))
        r = script[what]
        text = r(len([c for c in calls if c[0] == what])) if callable(r) else r
        if isinstance(text, Exception):
            raise text
        return {"text": text, "usage": {"in": 100, "out": 10}, "latency": 0.1, "cached": False, "model": model}
    return fake_chat, calls


def default_script():
    return {
        "place": "```json\n" + json.dumps(OTA_PLACE, indent=2) + "\n```",
        "optimise_query": '{"sub_circuits": [{"name": "current_mirror", "transistors": ["M3", "M4"]}]}',
        "optimise": "Step 4\n```json\n" + json.dumps(OTA_OPT, indent=2) + "\n```",
        "verify_examples": "A GOOD Place should make the devices aligned.",
        "verify": lambda k: "The ports are too close.\n'''Modify'''" if k == 1 else "good",
        "modify_suggest": "'''\nGND needs to move to (2,-29) to align with S_M5\n'''",
        "modify_action": "```json\n" + json.dumps({"componentInstances": OTA_FINAL_COMPS, "wires": []}) + "\n```",
        "wire_examples_gd": "A GOOD G TO D WIRING starts from the gate ...",
        "wire_correct": "Step6\n```json\n" + SEG_FIX + "\n```",
        "wire_examples": "A GOOD WIRING starts from the pin ...",
        "wire_identify": lambda k: "```python\n['Wire from D_M3 to D_M1 should be modified']\n```" if k == 1 else "```python\n[]\n```",
    }


def _run_with(script, **kw):
    fake, calls = make_fake(script)
    orig = ee.chat
    ee.chat = fake
    try:
        sch, info = ee.run(parse_netlist(OTA_NET, "ota"), "fake-model", render_fn=lambda s: b"\x89PNG-fake", **kw)
    finally:
        ee.chat = orig
    return sch, info, calls


def test_vcot_loop_control_flow():
    sch, info, calls = _run_with(default_script())
    assert not info["errors"], info["errors"]
    assert info["place_iters"] == 2 and info["place_modifications"] == 1 and info["place_check_passed"]
    assert info["wire_iters"] == 2 and info["wire_check_passed"] and info["check_passed"]
    n_ov = info["device_overlaps_initial"]
    assert info["llm_calls"] == 15 + 2 * n_ov == len(calls), (info["llm_calls"], n_ov, len(calls))
    assert info["usage"] == {"in": 100 * len(calls), "out": 10 * len(calls)}
    # images: examples are 2 images; the verify call sees the render history; identify sees bad, good + renders
    assert all(n == 2 for w, n, _ in calls if w in ("verify_examples", "wire_examples", "wire_examples_gd"))
    assert [n for w, n, _ in calls if w == "verify"] == [1, 2]
    assert [n for w, n, _ in calls if w == "wire_identify"] == [3, 4]
    assert len({s for _, _, s in calls}) == len(calls)          # every call is a distinct sample
    assert info["wire_corrections_applied"] == n_ov + 1         # one parsed correction per violating / identified wire
    kinds = Counter(i.sym.name for i in sch.insts.values() if i.role == "device")
    assert kinds == Counter({"nmos_ee": 3, "pmos_ee": 2, "vsrc_ee": 4}), kinds


def test_budget_and_failures_never_raise():
    sch, info, calls = _run_with(default_script(), max_llm_calls=2)   # place + optimise query only
    assert len(calls) == 2 and info["llm_calls"] == 2
    assert any("max_llm_calls" in e for e in info["errors"])
    assert len([i for i in sch.insts.values() if i.role == "device"]) == 9 and sch.wires     # still wired + sources
    s2 = default_script()
    s2["place"] = RuntimeError("LLM call failed (fake): HTTP 500")
    sch, info, _ = _run_with(s2)
    assert not sch.insts and info["errors"] and info["llm_failed"] == 1
    s3 = default_script()
    s3["place"] = "I cannot draw this."
    sch, info, _ = _run_with(s3)
    assert not sch.insts and info["json_failures"] == 1
    s4 = default_script()
    s4["optimise"] = "```json\n{broken\n```"
    s4["wire_correct"] = "```json\n[{not json\n```"
    sch, info, _ = _run_with(s4)
    assert info["json_failures"] == 1 and any("wire_correction_action" in e for e in info["errors"])
    assert len([i for i in sch.insts.values() if i.role == "device"]) == 9


if __name__ == "__main__":
    import time
    import traceback
    ok = 0
    tests = [(k, v) for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        t0 = time.time()
        try:
            fn()
            ok += 1
            print(f"PASS {name} ({time.time() - t0:.1f}s)")
        except Exception:  # noqa: BLE001
            print(f"FAIL {name}")
            traceback.print_exc()
    print(f"{ok}/{len(tests)} passed")
    sys.exit(0 if ok == len(tests) else 1)
