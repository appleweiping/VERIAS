"""Round 7: analog-canvas Gallery reader (src/n2s/io/gallery.py) and batch converter (scripts/r7/build_gallery_ir.py).

Fixtures: tests/round7/fixtures/gallery (4 harvested entries, AnalogGenie MIT / CircuitThink Apache-2.0; see the
README there). No network, no LLM.
"""
from __future__ import annotations

import importlib.util
import itertools
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import DLabel, Drawing, DWire, net_components, transform  # noqa: E402
from n2s.graph import equivalent  # noqa: E402
from n2s.io.gallery import (  # noqa: E402
    _netlister_aliases, _norm_name, _path_points, _role_of, _split_card, canvas_transform, check_drawing,
    full_circuit, geometric_connectivity, ir_orientation, load_entry, read_gallery_project,
)
from n2s.netlist import parse_netlist  # noqa: E402

FIX = ROOT / "tests" / "round7" / "fixtures" / "gallery"
ENTRIES = {
    "ag-589": FIX / "analoggenie" / "entries" / "ag-589.json.gz",
    "ag-1044": FIX / "analoggenie" / "entries" / "ag-1044.json.gz",
    "ag-1128": FIX / "analoggenie" / "entries" / "ag-1128.json.gz",
    "ct-019": FIX / "circuitthink" / "entries" / "ct-019.json.gz",
}
SOURCE_NETLISTS = {
    "ag-589": FIX / "analoggenie" / "source_netlists" / "ag-589.json.gz",
    "ct-019": FIX / "circuitthink" / "source_netlists" / "ct-019.json.gz",
}


@pytest.fixture(scope="module")
def entries():
    return {k: load_entry(p) for k, p in ENTRIES.items()}


@pytest.fixture(scope="module")
def drawings(entries):
    return {k: read_gallery_project(e) for k, e in entries.items()}


def _project(entry):
    p = json.loads(entry["projectText"])
    doc = next(d for d in p["documents"] if d["id"] == p["topDocumentId"])
    return p, doc


def _close(a, b, tol=1e-6):
    return abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol


# ============================================================================ transform convention
@pytest.mark.parametrize("rot", [0, 90, 180, 270, 45, 315])
@pytest.mark.parametrize("mirror", ["none", "horizontal", "vertical", "both"])
def test_ir_orientation_reproduces_canvas_transform(rot, mirror):
    """drawing.transform with the IR (rot, mirror) equals the canvas rule (clockwise rotation, then mirror)."""
    for px, py in [(10, -20), (-20, 0), (20, 0), (7.5, 3.25), (0, 30)]:
        a = canvas_transform(px, py, rot, mirror)
        b = transform(px, py, *ir_orientation(rot, mirror))
        assert _close(a, b, 1e-9), (rot, mirror, (px, py), a, b)


def test_canvas_transform_is_clockwise_then_mirror():
    # screen coordinates (y down): 'up' (0,-1) rotated 90 deg clockwise points right (+x)
    assert _close(canvas_transform(0, -10, 90, "none"), (10, 0))
    assert _close(canvas_transform(10, 0, 90, "none"), (0, 10))
    # mirror is applied after the rotation
    assert _close(canvas_transform(0, -10, 90, "horizontal"), (-10, 0))
    assert _close(canvas_transform(10, -20, 0, "vertical"), (10, 20))
    assert _close(canvas_transform(10, -20, 0, "both"), (-10, 20))
    assert ir_orientation(0, "vertical") == (180, True)
    assert ir_orientation(90, "both") == (270, False)
    assert ir_orientation(270, "horizontal") == (270, True)


def test_pins_follow_symbol_offsets_in_every_fixture(entries, drawings):
    """Every drawn pin = instance origin + drawing.transform(symbol offset, rot, mirror) (auxiliary offset for a
    hidden pin that a route ends on)."""
    n = 0
    for key, entry in entries.items():
        project, doc = _project(entry)
        defs = {cd["symbol"]["id"]: cd for cd in project["componentDefinitions"]}
        by_name = {i.get("name"): i for i in doc["instances"] if i.get("name")}
        for dev in drawings[key].devices.values():
            sym = defs[dev.symbol]["symbol"]
            offsets = {p["name"]: p["at"] for p in sym["pins"]}
            for v in sym.get("variants", []):
                for ap in v.get("auxiliaryPins", []):
                    offsets.setdefault("aux:" + ap["name"], ap["at"])
            inst = by_name[dev.name]
            assert (dev.x, dev.y) == tuple(float(c) for c in inst["coordinate"])
            for role, pin in dev.pins.items():
                cands = [(a["x"], a["y"]) for a in offsets.values()]
                got = (pin.x - dev.x, pin.y - dev.y)
                assert any(_close(transform(ax, ay, dev.rot, dev.mirror), got) for ax, ay in cands), (key, dev.name, role)
                n += 1
    assert n > 40


def test_vertical_and_both_mirrors(drawings):
    dr = drawings["ag-1044"]
    m1, m0 = dr.devices["M1"], dr.devices["M0"]           # M1 mirror 'vertical', M0 mirror 'both', rotation 0
    assert (m1.rot, m1.mirror) == (180, True)
    assert (m0.rot, m0.mirror) == (180, False)
    assert (m1.pins["d"].x, m1.pins["d"].y) == (10.0, 20.0)     # drain offset (10,-20) flipped down
    assert (m1.pins["s"].x, m1.pins["s"].y) == (10.0, -20.0)
    assert (m0.pins["d"].x, m0.pins["d"].y) == (70.0, 20.0)     # (80,0) + (-10, 20)
    assert (m0.pins["g"].x, m0.pins["g"].y) == (100.0, 0.0)     # gate on the right
    assert dr.meta["canvas_orientation"]["M1"] == [0.0, "vertical"]


# ============================================================================ kinds, roles, nets
def test_pin_roles_and_kinds(drawings):
    dr = drawings["ag-589"]
    assert {d.name: d.kind for d in dr.devices.values()} == {
        "M1": "nmos", "M2": "nmos", "M3": "nmos", "L1": "ind", "R1": "res", "R2": "res", "C1": "cap"}
    assert set(dr.devices["M2"].pins) == {"d", "g", "s"}          # textbook 3-terminal symbol: bulk hidden
    assert set(dr.devices["R1"].pins) == {"p", "n"}
    assert set(dr.devices["L1"].pins) == {"p", "n"}
    inv = drawings["ag-1044"].devices["X1"]
    assert inv.kind == "inv" and set(inv.pins) == {"a", "y"} and inv.model == "inverter"
    # a hidden bulk pin that a dashed route ends on is drawn
    d1128 = drawings["ag-1128"]
    assert set(d1128.devices["M1"].pins) == {"d", "g", "s", "b"}
    assert (d1128.devices["M1"].pins["b"].x, d1128.devices["M1"].pins["b"].y) == (4.0, 0.0)
    assert set(d1128.devices["M3"].pins) == {"d", "g", "s"}
    assert d1128.meta["dashed_wires"] and len(d1128.meta["dashed_wires"]) == 2


@pytest.mark.parametrize("kind,pin,names,role", [
    ("nmos", "D", ["D", "G", "S", "B"], "d"), ("pmos", "B", ["D", "G", "S", "B"], "b"),
    ("npn", "C", ["C", "B", "E"], "c"), ("pnp", "E", ["C", "B", "E"], "e"),
    ("diode", "A", ["A", "K"], "a"), ("diode", "K", ["A", "K"], "k"),
    ("isrc", "+", ["+", "-"], "p"), ("vsrc", "-", ["+", "-"], "n"),
    ("res", "1", ["1", "2"], "p"), ("cap", "P2", ["P1", "P2"], "n"),
    ("switch", "CTRL", ["P", "N", "CTRL"], "ctrl"), ("switch", "N", ["P", "N", "CTRL"], "n"),
    ("opamp", "IN+", ["IN+", "IN-", "OUT"], "in+"), ("ctind", "3", ["1", "2", "3"], "3"),
    ("subckt", "A", ["A", "B"], "a"),
])
def test_role_mapping_table(kind, pin, names, role):
    el = {"pinOrder": names} if kind not in ("opamp", "subckt") else {}
    if kind in ("nmos", "pmos"):
        el["deviceClass"] = "mos"
    if kind in ("npn", "pnp"):
        el["deviceClass"] = "bjt"
    assert _role_of(kind, el, pin, names) == role


def test_nets_come_from_the_entry_netlist(drawings):
    dr = drawings["ag-589"]
    assert dr.devices["M2"].nets() == {"d": "Vout", "g": "P", "s": "Q"}
    assert dr.devices["M3"].nets() == {"d": "net0", "g": "net0", "s": "P"}
    assert dr.devices["C1"].nets() == {"p": "P", "n": "VSS"}
    assert dr.meta["implicit_pins"]["M2"] == {"b": "VSS"}
    assert dr.devices["M2"].model == "sky130_fd_pr__nfet_01v8" and dr.devices["M2"].params["w"] == "1"
    assert dr.devices["R1"].params["value"] == "1k"
    assert dr.meta["subckt_ports"] == ["VDD", "VSS", "Vin", "Vout"]
    ports = {p["name"]: p for p in dr.meta["ports"]}
    assert ports["VDD"]["marker"] == "vdd-port" and ports["Vin"]["marker"] == "port"
    # behavioural block: nodes follow the `.subckt inverter VDD VSS A Y` line; supplies are implicit
    inv = drawings["ag-1044"]
    assert inv.devices["X1"].nets() == {"a": "VCONT1", "y": "net0"}
    assert inv.meta["implicit_pins"]["X1"] == {"vdd": "VDD", "vss": "VSS"}


def test_card_order_reconciled_with_wiring(drawings):
    """K-coupled inductors are written in dot order ('L1 VSS Out+'); the wiring puts pin 1 on Out+."""
    dr = drawings["ag-1128"]
    assert dr.devices["L1"].nets() == {"p": "Out+", "n": "VSS"}
    assert dr.devices["L2"].nets() == {"p": "Out-", "n": "VSS"}
    fixed = dr.meta["parse"]["card_order_fixed"]
    assert set(fixed) == {"L1", "L2"}
    assert dr.meta["parse"]["aux_cards"] == ["k"]
    assert dr.meta["parse"]["canvas_group_conflicts"] == []


def test_device_ink_boxes_contain_their_pins(drawings):
    for key, dr in drawings.items():
        for d in dr.devices.values():
            assert d.bbox is not None, (key, d.name)
            x0, y0, x1, y1 = d.bbox
            assert x0 < x1 and y0 < y1
            for p in d.pins.values():
                assert x0 - 0.5 <= p.x <= x1 + 0.5 and y0 - 0.5 <= p.y <= y1 + 0.5, (key, d.name, p.role)


# ============================================================================ wires, junctions, labels
def test_wire_endpoints(entries, drawings):
    dr = drawings["ag-589"]
    assert DWire("Vout", [(250.0, 90.0), (280.0, 90.0), (280.0, 170.0)]) in dr.wires    # route with a leg
    assert DWire("net0", [(130.0, 120.0), (110.0, 120.0), (110.0, 90.0), (160.0, 90.0)]) in dr.wires
    assert (160.0, 90.0, "net0") in dr.junctions                                        # branch dot
    for key, d in drawings.items():
        assert d.meta["parse"]["route_endpoints_unresolved"] == 0
        assert all(w.net for w in d.wires) and all(j[2] for j in d.junctions)
        _project_, doc = _project(entries[key])
        insts = {i["id"]: i for i in doc["instances"]}
        juncs = {j["id"]: tuple(float(c) for c in j["coordinate"]) for j in doc["junctions"]}
        assert len(doc["routes"]) == len(d.wires)                  # one polyline per route, in route order
        for r, w in zip(doc["routes"], d.wires):
            seq = [r["start"]] + list(r.get("legs") or []) + ([r["end"]] if "end" in r else [])
            assert len(w.pts) == len(seq)
            for e, pt in zip(seq, w.pts):
                if "terminal" in e:
                    inst = insts[e["terminal"][0]]
                    if inst.get("name") in d.devices:          # a device terminal: one of its drawn pins
                        dev = d.devices[inst["name"]]
                        hit = [p for p in dev.pins.values() if _close((p.x, p.y), pt)]
                        assert hit and all(p.net == w.net for p in hit), (key, inst["name"], e)
                    else:                                       # a marker terminal: its label point
                        assert any(_close((lab.x, lab.y), pt) and lab.net == w.net for lab in d.labels), (key, e)
                elif "junction" in e:
                    assert _close(juncs[e["junction"]], pt)
                else:
                    assert _close(tuple(float(c) for c in e["coordinate"]), pt)
        # every wire end touches a pin, marker, dot, other wire or a route-anchor point (free rail ends)
        anchors = [(p.x, p.y) for dev in d.devices.values() for p in dev.pins.values()]
        anchors += [(lab.x, lab.y) for lab in d.labels] + [(x, y) for x, y, _n in d.junctions]
        anchors += list(juncs.values())
        for w in d.wires:
            for end in (w.pts[0], w.pts[-1]):
                on_pin_or_mark = any(_close(end, a) for a in anchors)
                on_wire = any(_on(end, v.pts[k], v.pts[k + 1]) for v in d.wires if v is not w
                              for k in range(len(v.pts) - 1))
                assert on_pin_or_mark or on_wire, (key, w)


def _on(p, a, b, tol=1e-6):
    (x, y), (x0, y0), (x1, y1) = p, a, b
    if not (min(x0, x1) - tol <= x <= max(x0, x1) + tol and min(y0, y1) - tol <= y <= max(y0, y1) + tol):
        return False
    return abs((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) <= tol * max(1.0, math.hypot(x1 - x0, y1 - y0))


def test_wire_nets_agree_with_pin_nets(drawings):
    """A wire touching a pin carries that pin's net (no geometric shorts in the fixtures)."""
    for key, d in drawings.items():
        for dev in d.devices.values():
            for p in dev.pins.values():
                for w in d.wires:
                    if any(_on((p.x, p.y), w.pts[k], w.pts[k + 1]) for k in range(len(w.pts) - 1)):
                        assert w.net == p.net, (key, dev.name, p.role, w.net, p.net)


def test_label_nets_and_positions(drawings):
    dr = drawings["ag-589"]
    labs = {(lab.kind, lab.text, lab.x, lab.y): lab.net for lab in dr.labels}
    # route-anchored net label: t = 0.5 on the leg (330,230)-(330,250)
    assert labs[("net", "Q", 330.0, 240.0)] == "Q"
    # free net label at (150,214) bound to net P: snapped onto the P wire (160,210)-(160,220)
    assert labs[("net", "P", 160.0, 214.0)] == "P"
    assert dr.meta["parse"]["labels_snapped"] == [["P", 10.0]]
    # markers: ground claims '0' on the netlist's ground net; vdd-port and ports carry their cell terminal names
    assert labs[("ground", "0", 330.0, 290.0)] == "VSS"
    assert labs[("power", "VDD", 330.0, 110.0)] == "VDD"
    assert labs[("port", "Vin", 260.0, 270.0)] == "Vin"
    assert labs[("port", "Vout", 370.0, 170.0)] == "Vout"
    # power label anchored on a junction ('object' anchor) resolves through the junction's wiring
    ct = drawings["ct-019"]
    assert DLabel("VDD", 410.0, 30.0, "power", "VDD", "") in ct.labels
    # port directions from the cell terminals
    d44 = {lab.text: lab.direction for lab in drawings["ag-1044"].labels if lab.kind == "port"}
    assert d44 == {"VCONT1": "in", "VCLK1": "in", "VCLK2": "in", "VCLK3": "out", "VCLK4": "out"}


def test_label_joined_nets(drawings):
    # ag-589 draws VSS with two separate ground markers: two wired pieces joined by the marker name
    dr = drawings["ag-589"]
    assert net_components(dr)["VSS"] == 2
    assert dr.meta["check"]["label_joined_nets"] == ["VSS"]
    assert drawings["ct-019"].meta["check"]["label_joined_nets"] == ["VSS"]


# ============================================================================ validation
@pytest.mark.parametrize("key", ["ag-589", "ag-1044", "ag-1128", "ct-019"])
def test_connectivity_check_passes_on_fixtures(drawings, key):
    c = drawings[key].meta["check"]
    assert c["ok"], c
    assert c["unreachable_nets"] == {} and c["shorts"] == [] and c["label_shorts"] == []
    assert c["pins_without_net"] == [] and c["cards_unmapped"] == 0 and c["devices_without_card"] == 0
    assert c["devices"] == c["cards"]
    assert c["axis_aligned_share"] >= 0.9


def test_connectivity_check_flags_a_missing_wire_and_a_short(drawings):
    dr = Drawing.from_json(drawings["ag-589"].to_json())
    # remove the only wire of net Q (M2.s - M1.d); its route-anchored label then floats
    dr.wires = [w for w in dr.wires if w.net != "Q"]
    geo = geometric_connectivity(dr)
    assert geo["unreachable"] == {"Q": 2}
    assert "Q" in geo["floating_labels"]
    assert not check_drawing(dr)["ok"]
    # a wire from M1's gate to M1's source shorts Vin and VSS
    dr2 = Drawing.from_json(drawings["ag-589"].to_json())
    dr2.wires.append(DWire("Vin", [(300.0, 270.0), (300.0, 290.0), (330.0, 290.0)]))
    geo2 = geometric_connectivity(dr2)
    assert ["VSS", "Vin"] in geo2["shorts"]


def test_crossing_wires_do_not_join():
    from n2s.drawing import DDevice, DPin
    dr = Drawing("x")
    dr.devices["R1"] = DDevice("R1", "res", pins={"p": DPin("p", 0, 0, "a"), "n": DPin("n", 0, 100, "b")})
    dr.devices["R2"] = DDevice("R2", "res", pins={"p": DPin("p", 100, 0, "a"), "n": DPin("n", 100, 100, "b")})
    dr.wires = [DWire("a", [(0, 0), (100, 0)]), DWire("b", [(0, 100), (100, 100)]),
                DWire("a", [(50, 0), (50, 200)]),          # T-joint onto net a, crosses b without a dot
                ]
    geo = geometric_connectivity(dr)
    assert geo["unreachable"] == {} and geo["shorts"] == []
    dr.wires.append(DWire("b", [(50, 100), (80, 100)]))    # an end on the crossing point: now a T on both
    assert ["a", "b"] in geometric_connectivity(dr)["shorts"]


# ============================================================================ circuits and equivalence
def test_equivalence_with_dataset_netlist(drawings):
    for key in ("ag-589", "ct-019"):
        ds = parse_netlist(load_entry(SOURCE_NETLISTS[key])["sourceNetlist"], name=key)
        dr = drawings[key]
        assert equivalent(ds, dr.to_circuit(), "nobulk"), key
        assert not equivalent(ds, dr.to_circuit(), "strict"), key          # bulk pins hidden in the drawing
        fc = full_circuit(dr)
        assert all(set(d.pins) == {"d", "g", "s", "b"} for d in fc.devices if d.kind == "nmos")
        assert equivalent(ds, fc, "strict"), key


def _partition(dr):
    groups = {}
    for d in dr.devices.values():
        for r, p in d.pins.items():
            groups.setdefault(p.net or ("", d.name, r), set()).add((d.name, r))
    return {frozenset(v) for v in groups.values()}


def test_bare_project_reading_matches_netlist_reading(entries, drawings):
    """Without the extracted netlist, canvas wiring + name claims give the same nets (only the names differ)."""
    for key, entry in entries.items():
        bare = read_gallery_project(json.loads(entry["projectText"]))
        assert _partition(bare) == _partition(drawings[key]), key
        assert bare.meta["check"]["unreachable_nets"] == {}, key
        assert bare.meta["parse"]["devices_without_card"]            # no cards: reported, not hidden
    bare = read_gallery_project(json.loads(entries["ag-589"]["projectText"]))
    assert bare.devices["M1"].pins["s"].net == "0"                    # ground claim names the ground net


def test_round_trip_json(drawings):
    for key, dr in drawings.items():
        back = Drawing.from_json(dr.to_json())
        assert json.loads(back.to_json()) == json.loads(dr.to_json()), key
        assert back.devices.keys() == dr.devices.keys()
        for name, d in dr.devices.items():
            assert back.devices[name].pins == d.pins and back.devices[name].bbox == d.bbox
        assert back.wires == dr.wires and back.labels == dr.labels
        assert [tuple(j) for j in back.junctions] == dr.junctions
        assert equivalent(back.to_circuit(), dr.to_circuit(), "strict")


# ============================================================================ helpers
@pytest.mark.parametrize("card,n,expect", [
    ("XM1 Q Vin VSS VSS sky130_fd_pr__nfet_01v8 l=0.15 w=1", 4, ("XM1", ["Q", "Vin", "VSS", "VSS"], "sky130_fd_pr__nfet_01v8")),
    ("R1 P Vout 1k", None, ("R1", ["P", "Vout"], "")),
    ("VG net0 VSS DC 1", None, ("VG", ["net0", "VSS"], "")),
    ("S1 VX net0 S1 VSS ideal_switch", None, ("S1", ["VX", "net0", "S1", "VSS"], "ideal_switch")),
    ("G1 D S G S 1m", None, ("G1", ["D", "S", "G", "S"], "")),
    ("X1 VDD VSS VCONT1 net0 inverter td=10p vt=10m", None, ("X1", ["VDD", "VSS", "VCONT1", "net0"], "inverter")),
    ("D1 net3 vin DIODE", None, ("D1", ["net3", "vin"], "DIODE")),
])
def test_split_card(card, n, expect):
    name, nodes, model, _params = _split_card(card, n)
    assert (name, nodes, model) == expect
    assert _split_card("F1 net0 VSS Vsense 1", None)[3] == {"ctrl": "Vsense", "value": "1"}


def test_sense_sources_are_merged():
    lines = [".subckt dut a", "F1 net0 VSS V__icm_sense_1 1", "R1 __icm_sense_node_1 VSS 1k",
             "V__icm_sense_1 net1 __icm_sense_node_1 DC 0", "k L1 L2 1", ".ends dut"]
    alias, aux = _netlister_aliases(lines, {"start": 0, "end": 5})
    assert alias == {"__icm_sense_node_1": "net1"} and aux == {3, 4}


def test_path_points_and_name_normalisation():
    pts = _path_points("M 0 -20 L 0 -8 l 5 2 h 2 v 3 C 1 2 3 4 5 6 Z")
    assert pts == [(0, -20), (0, -8), (5, -6), (7, -6), (7, -3), (1, 2), (3, 4), (5, 6)]
    assert _norm_name("φ3") == _norm_name("phi3") and _norm_name("IN1+") == "in1+"


# ============================================================================ batch converter
def _load_script():
    spec = importlib.util.spec_from_file_location("build_gallery_ir", ROOT / "scripts" / "r7" / "build_gallery_ir.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_build_script_on_fixtures(tmp_path):
    mod = _load_script()
    out, summary = tmp_path / "ir", tmp_path / "summary.json"
    rc = mod.main(["--gallery", str(FIX), "--out", str(out), "--summary", str(summary), "--workers", "1"])
    assert rc == 0
    s = json.loads(summary.read_text())
    assert s["entries"] == 4
    assert s["per_source"]["analoggenie"]["read_ok"] == 3 and s["per_source"]["analoggenie"]["check_ok"] == 3
    assert s["per_source"]["circuitthink"]["check_ok"] == 1
    cell = s["by_source_verdict_parse"]["analoggenie"]["match"]["ok"]
    assert cell["n"] == 1 and cell["nobulk"] == 1 and cell["strict_full"] == 1 and cell.get("strict", 0) == 0
    assert s["by_source_verdict_parse"]["circuitthink"]["match"]["ok"]["loose"] == 1
    rows = {r["id"]: r for r in map(json.loads, (out / "table.jsonl").read_text().splitlines())}
    assert set(rows) == {"ag-589", "ag-1044", "ag-1128", "ct-019"}
    assert rows["ag-589"]["eq"]["nobulk"] is True and rows["ag-589"]["ds_parse"] == "ok"
    assert rows["ag-1128"]["card_order_fixed"] == 2
    assert all(r["canvas_agrees"] is True for r in rows.values())
    dr = Drawing.from_json((out / "analoggenie" / "ag-589.json").read_text())
    assert dr.meta["entry_id"] == "ag-589" and len(dr.devices) == 7


def test_loose_equivalence_ignores_ground_spelling_and_source_polarity():
    mod = _load_script()
    a = parse_netlist("I1 0 x DC 1m\nR1 x gnd 1k\n", "a")
    b = parse_netlist("I1 y VSS DC 1m\nR1 y 0 1k\n", "b")
    assert not equivalent(a, b, "nobulk")
    assert mod.loose_equivalent(a, b)
    c = parse_netlist("I1 y VSS DC 1m\nC1 y 0 1p\n", "c")
    assert not mod.loose_equivalent(a, c)


def test_every_fixture_is_small_and_licensed():
    readme = (FIX / "README.md").read_text()
    assert "MIT" in readme and "Apache-2.0" in readme
    files = list(itertools.chain(FIX.rglob("*.json.gz")))
    assert len(list((FIX).rglob("entries/*.json.gz"))) <= 4
    assert sum(f.stat().st_size for f in files) < 200_000
