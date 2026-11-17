"""Round 7: drawing checker (src/n2s/drawcheck.py): each rule fires on a minimal case and stays silent on a clean
drawing."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawcheck import (  # noqa: E402
    ERRORS, INFOS, WARNINGS, bend_points, chains, check, crossing_points, gate_failed, overlap_box, resolve_nets,
    summary,
)
from n2s.drawing import DDevice, DLabel, DPin, Drawing, DWire  # noqa: E402

U = 10.0


def mos(name, kind, cx, cy, nets, gate="L", drain_up=None):
    if drain_up is None:
        drain_up = kind == "nmos"
    sg = -1 if gate == "L" else 1
    chx = cx - sg * U
    dy = cy - 3 * U if drain_up else cy + 3 * U
    sy = cy + 3 * U if drain_up else cy - 3 * U
    pins = {"d": DPin("d", chx, dy, nets["d"]), "g": DPin("g", cx + sg * 2 * U, cy, nets["g"]),
            "s": DPin("s", chx, sy, nets["s"])}
    return DDevice(name, kind, cx, cy, pins=pins, bbox=(cx - 2 * U, cy - 3 * U, cx + 2 * U, cy + 3 * U))


def res(name, cx, cy, p, n):
    return DDevice(name, "res", cx, cy, pins={"p": DPin("p", cx, cy - 3 * U, p), "n": DPin("n", cx, cy + 3 * U, n)},
                   bbox=(cx - U, cy - 3 * U, cx + U, cy + 3 * U))


def drawing(devs=(), wires=(), junctions=(), labels=()):
    d = Drawing(name="t", unit=U)
    for dev in devs:
        d.devices[dev.name] = dev
    d.wires = [DWire(n, [tuple(p) for p in pts]) for n, pts in wires]
    d.junctions = list(junctions)
    d.labels = [DLabel(n, x, y, k, n) for n, x, y, k in labels]
    return d


def clean_ota():
    """5T OTA drawn cleanly (mirror load, diode-connected M3, ports, one supply rail, one ground marker)."""
    devs = [
        mos("M3", "pmos", 10, 0, {"d": "x", "g": "x", "s": "vdd"}, gate="R"),
        mos("M4", "pmos", 90, 0, {"d": "out", "g": "x", "s": "vdd"}, gate="L"),
        mos("M1", "nmos", -10, 80, {"d": "x", "g": "inp", "s": "tail"}, gate="L"),
        mos("M2", "nmos", 110, 80, {"d": "out", "g": "inm", "s": "tail"}, gate="R"),
        mos("M5", "nmos", 40, 170, {"d": "tail", "g": "vb", "s": "gnd"}, gate="L"),
    ]
    wires = [
        ("x", [(30, 0), (70, 0)]), ("x", [(0, 30), (0, 50)]), ("x", [(50, 0), (50, 40), (0, 40)]),
        ("out", [(100, 30), (100, 50)]), ("out", [(100, 40), (140, 40)]),
        ("vdd", [(0, -30), (0, -40), (100, -40), (100, -30)]),
        ("tail", [(0, 110), (0, 120), (100, 120), (100, 110)]), ("tail", [(50, 120), (50, 140)]),
        ("gnd", [(50, 200), (50, 210)]),
        ("inp", [(-30, 80), (-50, 80)]), ("inm", [(130, 80), (150, 80)]), ("vb", [(20, 170), (0, 170)]),
    ]
    junctions = [(50, 0, "x"), (0, 40, "x"), (100, 40, "out"), (50, 120, "tail")]
    labels = [("vdd", 50, -40, "power"), ("gnd", 50, 210, "ground"), ("inp", -50, 80, "port"),
              ("inm", 150, 80, "port"), ("vb", 0, 170, "port"), ("out", 140, 40, "port")]
    return drawing(devs, wires, junctions, labels)


def codes(d):
    return [f["code"] for f in check(d)]


# ---------------------------------------------------------------------------------------------- clean drawings
def test_clean_drawing_is_silent():
    assert check(clean_ota()) == []
    assert check(drawing()) == []
    s = summary(check(clean_ota()))
    assert s == {"errors": 0, "warnings": 0, "info": 0, "gate_failed": False, "by_code": {}}


def test_finding_shape():
    d = clean_ota()
    d.wires.append(DWire("zz", [(-20, 80), (-40, 80)]))          # runs along the inp lead
    fs = check(d)
    assert fs
    for f in fs:
        assert set(f) == {"code", "severity", "gate", "objects", "box", "message"}
        assert f["severity"] in ("error", "warning", "info") and isinstance(f["gate"], bool)
        assert f["gate"] == (f["severity"] == "error")
        assert len(f["box"]) == 4 and f["box"][0] <= f["box"][2] and f["box"][1] <= f["box"][3]
        assert f["code"] in ERRORS + WARNINGS + INFOS
    sev = [f["severity"] for f in fs]
    assert sev == sorted(sev, key=["error", "warning", "info"].index)
    assert gate_failed(fs)


# ---------------------------------------------------------------------------------------------- errors
def test_terminal_on_foreign_wire():
    d = drawing([res("R1", 0, 30, "a", "b")], wires=[("c", [(-20, 0), (20, 0)])])
    fs = [f for f in check(d) if f["code"] == "terminal_on_foreign_wire"]
    assert len(fs) == 1 and fs[0]["gate"] and "pin:R1.p" in fs[0]["objects"]
    d2 = clean_ota()
    d2.wires.append(DWire("vb", [(0, 170), (0, 50), (-10, 50)]))   # passes M1.d (net x) at (0, 50)
    assert "terminal_on_foreign_wire" in codes(d2)


def test_wire_end_on_foreign_wire():
    d = drawing(wires=[("a", [(0, 0), (0, 50)]), ("b", [(-30, 20), (0, 20)])])
    assert codes(d) == ["wire_end_on_foreign_wire"]


def test_overlapping_nets():
    d = drawing(wires=[("a", [(0, 0), (50, 0)]), ("b", [(20, 0), (80, 0)])])
    c = codes(d)
    assert "overlapping_nets" in c and "wire_end_on_foreign_wire" not in c
    f = next(f for f in check(d) if f["code"] == "overlapping_nets")
    assert f["box"][0] <= 20 and f["box"][2] >= 50


def test_ambiguous_junction():
    d = drawing(wires=[("a", [(0, 0), (50, 0)])], junctions=[(20, 0, "b")])
    assert codes(d) == ["ambiguous_junction"]


def test_device_overlap_but_not_touching_pins():
    a = mos("M1", "nmos", 0, 0, {"d": "d1", "g": "g1", "s": "s1"})
    b = mos("M2", "nmos", 10, 10, {"d": "d2", "g": "g2", "s": "s2"})
    assert "device_overlap" in codes(drawing([a, b]))
    # stacked on one node (source of the upper part = drain of the lower): touching, not overlapping
    top = mos("M1", "nmos", 0, 0, {"d": "d1", "g": "g1", "s": "mid"})
    bot = mos("M2", "nmos", 0, 60, {"d": "mid", "g": "g2", "s": "s2"})
    assert check(drawing([top, bot])) == []
    # a resistor hung one grid below a BJT's base on the base net (as in official Image2Net redraws): the resistor's
    # zigzag clips the empty corner of the BJT box at a pin-to-pin joint, which is box slack, not an overlap ...
    q = DDevice("Q1", "npn", pins={"b": DPin("b", 0, 20, "nb"), "c": DPin("c", 30, 0, "nc"),
                                   "e": DPin("e", 30, 40, "ne")}, bbox=(0, 0, 30, 40))

    def hung(net):
        return DDevice("R1", "res", pins={"p": DPin("p", 0, 30, net), "n": DPin("n", 0, 70, "x")},
                       bbox=(-5.4, 30, 5.4, 70))
    assert "device_overlap" not in codes(drawing([q, hung("nb")], wires=[("nb", [(0, 20), (0, 30)])]))
    # ... but it is one when the two parts share no net there
    assert "device_overlap" in codes(drawing([q, hung("zz")]))


# ---------------------------------------------------------------------------------------------- warnings
def test_wire_through_device():
    m = mos("M1", "nmos", 0, 0, {"d": "d1", "g": "g1", "s": "s1"})
    fs = [f for f in check(drawing([m], wires=[("zz", [(-50, 10), (50, 10)])])) if f["code"] == "wire_through_device"]
    assert len(fs) == 1 and fs[0]["severity"] == "warning" and "M1" in fs[0]["objects"]
    # a wire of the device's own net running back across it is info only
    fs = check(drawing([m], wires=[("g1", [(-20, 0), (-20, -10), (30, -10)])]))
    own = [f for f in fs if f["code"] == "wire_through_device"]
    assert len(own) == 1 and own[0]["severity"] == "info"


def test_short_segment():
    d = drawing(wires=[("a", [(0, 0), (5, 0)])])
    assert codes(d) == ["short_segment"]


def test_jog_within_and_across_wires():
    d = drawing(wires=[("a", [(0, 0), (50, 0), (50, 10), (100, 10)])])
    assert codes(d) == ["jog"]
    d2 = drawing(wires=[("a", [(0, 0), (50, 0)]), ("a", [(50, 0), (50, 10)]), ("a", [(50, 10), (100, 10)])])
    assert codes(d2) == ["jog"]
    # a U-turn (runs in opposite directions) and a long step are not jogs
    assert check(drawing(wires=[("a", [(0, 0), (50, 0), (50, 10), (0, 10)])])) == []
    assert check(drawing(wires=[("a", [(0, 0), (50, 0), (50, 40), (100, 40)])])) == []


def test_near_row_and_near_col():
    a = mos("M1", "nmos", 0, 0, {"d": "d1", "g": "g1", "s": "s1"})
    b = mos("M2", "nmos", 80, 5, {"d": "d2", "g": "g2", "s": "s2"}, gate="R")   # mirrored twin, half a grid low
    assert codes(drawing([a, b])) == ["near_row"]
    c = mos("M2", "nmos", 80, 0, {"d": "d2", "g": "g2", "s": "s2"}, gate="R")
    assert check(drawing([a, c])) == []                                           # aligned
    e = mos("M2", "nmos", 5, 80, {"d": "d2", "g": "g2", "s": "s2"})
    assert codes(drawing([a, e])) == ["near_col"]
    f = mos("M2", "pmos", 80, 5, {"d": "d2", "g": "g2", "s": "s2"})               # other kind: not compared
    assert check(drawing([a, f])) == []


def test_close_dots():
    d = drawing(wires=[("a", [(0, 0), (100, 0)]), ("a", [(40, 0), (40, 30)]), ("a", [(50, 0), (50, -30)])],
                junctions=[(40, 0, "a"), (50, 0, "a")])
    assert codes(d) == ["close_dots"]


def test_wire_loop():
    d = drawing(wires=[("a", [(0, 0), (50, 0), (50, 50), (0, 50), (0, 0)])])
    assert codes(d) == ["wire_loop"]
    # two parallel paths between the same two pins
    r1, r2 = res("R1", 0, 0, "a", "b"), res("R2", 100, 0, "a", "c")
    d2 = drawing([r1, r2], wires=[("a", [(0, -30), (0, -50), (100, -50), (100, -30)]),
                                  ("a", [(0, -30), (20, -30), (20, -40), (100, -40), (100, -30)])])
    assert "wire_loop" in codes(d2)


def test_same_net_overlap():
    d = drawing(wires=[("a", [(0, 0), (50, 0)]), ("a", [(20, 0), (80, 0)])])
    assert codes(d) == ["same_net_overlap"]
    # a bundle of three overlapping wires is one finding naming all three segments
    d2 = drawing(wires=[("a", [(0, 0), (50, 0)]), ("a", [(20, 0), (80, 0)]), ("a", [(10, 0), (60, 0)])])
    fs = check(d2)
    assert [f["code"] for f in fs] == ["same_net_overlap"]
    assert fs[0]["objects"] == ["wire:0/0", "wire:1/0", "wire:2/0"]


def test_label_collision():
    d = drawing(labels=[("a", 0, 0, "net"), ("b", 5, 0, "net")])
    assert codes(d) == ["label_collision"]
    m = mos("M1", "nmos", 0, 0, {"d": "d1", "g": "g1", "s": "s1"})
    d2 = drawing([m], labels=[("q", 25, 0, "net")])                    # half a grid right of the body
    assert codes(d2) == ["label_collision"]
    d3 = drawing([m], labels=[("g1", -20, 0, "net")])                  # attached to its own pin: fine
    assert check(d3) == []


# ---------------------------------------------------------------------------------------------- info
def test_detached_marker():
    d = clean_ota()
    d.labels.append(DLabel("gnd", 300, 300, "ground", "gnd"))
    fs = [f for f in check(d) if f["code"] == "detached_marker"]
    assert len(fs) == 1 and fs[0]["severity"] == "info" and not fs[0]["gate"]
    assert not gate_failed(check(d))


# ---------------------------------------------------------------------------------------------- geometry helpers
def test_geometry_helpers():
    d = clean_ota()
    assert crossing_points(d) == []
    assert len(bend_points(d)) == 5
    d.wires.append(DWire("zz", [(25, -60), (25, 60)]))
    assert len(crossing_points(d)) == 2
    ch = chains(drawing(wires=[("a", [(0, 0), (50, 0)]), ("a", [(50, 0), (50, 10)]), ("a", [(50, 10), (100, 10)])]))
    assert len(ch) == 1
    assert ch[0][2] in ([(0, 0), (50, 0), (50, 10), (100, 10)], [(100, 10), (50, 10), (50, 0), (0, 0)])


def test_unknown_nets():
    # a dot read back without a net takes the net of the wire it sits on
    d = drawing(wires=[("a", [(0, 0), (100, 0)]), ("a", [(50, 0), (50, 40)])], junctions=[(50, 0, None)])
    assert check(d) == []
    # ... and is ambiguous when it touches wires of two nets
    d2 = drawing(wires=[("a", [(0, 0), (100, 0)]), ("b", [(50, -40), (50, 40)])], junctions=[(50, 0, "")])
    assert "ambiguous_junction" in codes(d2)
    # wires of unknown net take the net of what they touch, so the same-net rules see them ...
    d3 = drawing(wires=[("", [(0, 0), (50, 0)]), ("", [(20, 0), (80, 0)]), ("a", [(30, 0), (90, 0)])])
    c3 = codes(d3)
    assert "same_net_overlap" in c3 and "overlapping_nets" not in c3 and "wire_end_on_foreign_wire" not in c3
    # ... and two different wire objects of unknown net touching nothing named crossing count as a crossing, unless
    # a dot marks a joint
    d4 = drawing(wires=[("", [(0, 0), (100, 0)]), ("", [(50, -40), (50, 40)])])
    assert len(crossing_points(d4)) == 1
    d4.junctions = [(50, 0, "")]
    assert crossing_points(d4) == []


def test_resolve_nets():
    """Wires, dots and markers read back without nets take the net of the named objects they touch."""
    r1, r2 = res("R1", 0, 0, "a", "b"), res("R2", 100, 0, "a", "c")
    d = drawing([r1, r2], wires=[("", [(0, -30), (0, -50), (50, -50)]), ("", [(50, -50), (100, -50), (100, -30)]),
                                 ("", [(50, -50), (50, -70)]), ("", [(200, 0), (200, 50), (250, 50)])],
                junctions=[(50, -50, "")], labels=[("", 50, -70, "power"), ("", 0, 30, "ground")])
    out, rep = resolve_nets(d)
    assert [w.net for w in out.wires] == ["a", "a", "a", "?w3"]          # dangling group: pseudo net
    assert out.junctions == [(50, -50, "a")]
    assert [lab.net for lab in out.labels] == ["a", "b"]
    assert rep["wires_resolved"] == 3 and rep["wires_unresolved"] == 1 and rep["labels_resolved"] == 2
    assert rep["complete"] and d.wires[0].net == ""                        # the input is not modified
    assert len(bend_points(out)) == 3 and bend_points(d) == []
    # a group of unknown net touching two nets is a conflict: it keeps the unknown net (or a pseudo net on request)
    d.wires.append(DWire("", [(100, 30), (100, 60), (0, 60), (0, 30)]))    # joins R2.n (c) and R1.n (b)
    out, rep = resolve_nets(d)
    assert out.wires[-1].net == "" and not rep["complete"]
    assert rep["wire_conflicts"][0]["nets"] == ["b", "c"] and rep["wire_conflicts"][0]["wires"] == [4]
    assert resolve_nets(d, pseudo_conflicts=True)[0].wires[-1].net == "?w4"
    fs = [f for f in check(d) if f["code"] == "ambiguous_wire"]
    assert len(fs) == 1 and fs[0]["gate"] and fs[0]["objects"] == ["wire:4"]
    # a fully named drawing is unchanged
    out, rep = resolve_nets(clean_ota())
    assert [w.net for w in out.wires] == [w.net for w in clean_ota().wires] and rep["wires_unknown"] == 0


def test_terminal_on_foreign_pin():
    # stacked parts abutting pin to pin on different nets: reads as a connection that is not one
    top = mos("M1", "nmos", 0, 0, {"d": "d1", "g": "g1", "s": "mid"})
    bot = mos("M2", "nmos", 0, 60, {"d": "other", "g": "g2", "s": "s2"})
    fs = check(drawing([top, bot]))
    assert [f["code"] for f in fs] == ["terminal_on_foreign_pin"]
    assert fs[0]["gate"] and fs[0]["objects"] == ["pin:M1.s", "pin:M2.d"]
    bot.pins["d"].net = "mid"                                                # the same net: a proper joint
    assert check(drawing([top, bot])) == []


def test_label_on_foreign_net():
    d = drawing(wires=[("b", [(0, 0), (100, 0)])], labels=[("a", 50, 0, "net")])
    fs = check(d)
    assert [f["code"] for f in fs] == ["label_on_foreign_net"] and fs[0]["gate"]
    assert fs[0]["objects"] == ["label:0", "wire:0/0"]
    # a ground marker on a pin of another net, a power marker at the end of a wire of another net
    assert codes(drawing([res("R1", 0, 0, "out", "x")], labels=[("gnd", 0, -30, "ground")])) == \
        ["label_on_foreign_net"]
    assert codes(drawing(wires=[("out", [(0, 0), (100, 0)])], labels=[("vdd", 100, 0, "power")])) == \
        ["label_on_foreign_net"]
    # on its own net: fine; a marker touching nothing at all is only detached (info)
    assert check(drawing(wires=[("vdd", [(0, 0), (100, 0)])], labels=[("vdd", 100, 0, "power")])) == []
    assert codes(drawing(labels=[("vdd", 100, 0, "power")])) == ["detached_marker"]


def test_block_overlap_keeps_the_body():
    """An op-amp keeps its full ink box away from its pins: a part drawn across its body overlaps it."""
    oa = DDevice("X1", "opamp", pins={"inp": DPin("inp", -40, -10, "a"), "inn": DPin("inn", -40, 10, "b"),
                                      "out": DPin("out", 40, 0, "o")}, bbox=(-40, -40, 40, 40))
    assert overlap_box(oa, U) == (-40, -40, 40, 40)
    r = DDevice("R1", "res", pins={"p": DPin("p", -30, -30, "x"), "n": DPin("n", 30, -30, "y")},
                bbox=(-30, -35, 30, -25))
    assert codes(drawing([oa, r])) == ["device_overlap"]
    # a part beside the body, reaching at most one grid into its box (the empty corner of the triangle): slack
    m = mos("M1", "nmos", 55, 50, {"d": "d1", "g": "o2", "s": "s1"})       # box (35..75, 20..80): 0.5 grid deep
    assert "device_overlap" not in codes(drawing([oa, m]))
    # transistors and two-terminal parts keep the pin trimming (unchanged behaviour)
    assert overlap_box(mos("M2", "nmos", 0, 0, {"d": "d", "g": "g", "s": "s"}), U) == (-20, -30, 10, 30)


def test_large_drawing_is_fast():
    import time
    devs, wires = [], []
    for i in range(300):
        r, c = divmod(i, 20)
        devs.append(res(f"R{i}", c * 60, r * 100, f"n{i}", f"m{i}"))
        wires.append((f"n{i}", [(c * 60, r * 100 - 30), (c * 60, r * 100 - 45)]))
    t = time.time()
    check(drawing(devs, wires))
    assert time.time() - t < 20
