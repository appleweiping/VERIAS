"""Tests for n2s.exact_geometry (round 7): exact transfer of a reference drawing onto our symbol set."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from n2s.drawing import DDevice, DLabel, DPin, DWire, Drawing, net_components, orientation_descriptor  # noqa: E402
from n2s.exact_geometry import (  # noqa: E402
    ExactGeometryError,
    Placement,
    choose_orientation,
    geometry_audit,
    oracle_layout,
    round2_targets,
    suggest_scale,
    transfer,
)


# ---------------------------------------------------------------- reference-symbol helpers (a foreign symbol set)
def ref_mos(name, kind, x, y, nets, gate_right=False):
    """Reference MOS symbol: gate 20 left of the channel, d/s 30 above/below (nmos drain up, pmos source up)."""
    gx = 20 if gate_right else -20
    if kind == "nmos":
        rel = {"g": (gx, 0), "d": (0, -30), "s": (0, 30)}
    else:
        rel = {"g": (gx, 0), "s": (0, -30), "d": (0, 30)}
    pins = {r: DPin(r, x + dx, y + dy, nets[r]) for r, (dx, dy) in rel.items()}
    return DDevice(name, kind, x=x, y=y, mirror=gate_right, pins=pins)


def ref_two(name, kind, pts, nets, roles=("p", "n")):
    pins = {r: DPin(r, float(px), float(py), nets[r]) for r, (px, py) in zip(roles, pts)}
    return DDevice(name, kind, pins=pins)


def segments(dr):
    for w in dr.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            yield w.net, a, b


def five_t_ota() -> Drawing:
    dr = Drawing("ota5t", unit=10.0)
    for d in (
        ref_mos("M3", "pmos", 100, 100, {"g": "x", "d": "x", "s": "vdd"}, gate_right=True),
        ref_mos("M4", "pmos", 200, 100, {"g": "x", "d": "out", "s": "vdd"}),
        ref_mos("M1", "nmos", 100, 200, {"g": "inp", "d": "x", "s": "tail"}),
        ref_mos("M2", "nmos", 200, 200, {"g": "inn", "d": "out", "s": "tail"}, gate_right=True),
        ref_mos("M5", "nmos", 150, 290, {"g": "vbias", "d": "tail", "s": "0"}),
    ):
        dr.devices[d.name] = d
    W = DWire
    dr.wires = [
        W("vdd", [(100, 70), (200, 70)]),
        W("vdd", [(150, 70), (150, 50)]),
        W("x", [(120, 100), (180, 100)]),
        W("x", [(120, 100), (120, 130), (100, 130)]),
        W("x", [(100, 130), (100, 170)]),
        W("out", [(200, 130), (200, 170)]),
        W("out", [(200, 150), (240, 150)]),
        W("tail", [(100, 230), (100, 250), (200, 250), (200, 230)]),
        W("tail", [(150, 260), (150, 250)]),
        W("0", [(150, 320), (150, 340)]),
        W("inp", [(80, 200), (60, 200)]),
        W("inn", [(220, 200), (240, 200)]),
        W("vbias", [(130, 290), (110, 290)]),
    ]
    dr.junctions = [(100, 130, "x"), (120, 100, "x"), (200, 150, "out"), (150, 250, "tail")]
    dr.labels = [
        DLabel("vdd", 150, 50, "power", "vdd"),
        DLabel("0", 150, 340, "ground", "0"),
        DLabel("inp", 60, 200, "port", "inp", "in"),
        DLabel("inn", 240, 200, "port", "inn", "in"),
        DLabel("out", 240, 150, "port", "out", "out"),
        DLabel("vbias", 110, 290, "port", "vbias", "in"),
    ]
    return dr


# ---------------------------------------------------------------- 1. two devices, offsets differ: wire stays horizontal
def test_two_device_wire_stays_horizontal():
    ref = Drawing("pair", unit=10.0)
    # reference resistors drawn vertically, pins 40 apart; wire joins R1.n -> R2.n horizontally at y=140
    ref.devices["R1"] = ref_two("R1", "res", [(100, 100), (100, 140)], {"p": "a", "n": "m"})
    ref.devices["R2"] = ref_two("R2", "res", [(200, 100), (200, 140)], {"p": "b", "n": "m"})
    ref.wires = [DWire("m", [(100, 140), (200, 140)])]
    # our symbols differ: R1 has pins 60 apart, R2 has pins 80 apart and offset sideways
    target = {"R1": {"p": (10, 0), "n": (10, 60)}, "R2": {"p": (0, 0), "n": (0, 80)}}
    res = transfer(ref, target, orient={"R1": (0, False), "R2": (0, False)})
    dr = res.drawing
    (a, b), = [(w.pts[0], w.pts[-1]) for w in dr.wires]
    assert len(dr.wires[0].pts) == 2
    assert a[1] == b[1], "the wire must stay horizontal"
    assert (a[0], a[1]) == (dr.devices["R1"].pins["n"].x, dr.devices["R1"].pins["n"].y)
    assert (b[0], b[1]) == (dr.devices["R2"].pins["n"].x, dr.devices["R2"].pins["n"].y)
    assert b[0] > a[0]
    assert res.ok and res.audit["violations"] == []
    assert res.audit["horizontal_edges"] == 1 and res.audit["y_equations"] == 1
    # every coordinate on the 10-grid
    for d in dr.devices.values():
        for p in d.pins.values():
            assert p.x % 10 == 0 and p.y % 10 == 0


# ---------------------------------------------------------------- 2. 5T OTA onto round-2 symbols
def test_five_t_ota_round2_symbols_exact():
    ref = five_t_ota()
    pins, boxes, names = round2_targets(ref)
    assert names["M1"] == "nmos3" and names["M3"] == "pmos3"
    res = transfer(ref, pins, target_boxes=boxes, symbols=names)
    dr, audit = res.drawing, res.audit
    assert audit["violations"] == [], audit["violations"]
    assert audit["overlaps"] == []
    assert audit["order_inversions"] == []
    assert res.doglegs == []

    # orientation follows the reference: gate side and drain direction
    for name, dev in ref.devices.items():
        assert orientation_descriptor(dr.devices[name]) == orientation_descriptor(dev), name
        assert dr.devices[name].symbol == names[name]

    # every reference axis relation is kept on every wire (same wire / point indexing: no dogleg happened)
    for wr, wo in zip(ref.wires, dr.wires):
        assert len(wo.pts) == len(wr.pts)
        for (ra, rb), (oa, ob) in zip(zip(wr.pts, wr.pts[1:]), zip(wo.pts, wo.pts[1:])):
            assert (ra[0] == rb[0]) == (oa[0] == ob[0]), (wr, wo)
            assert (ra[1] == rb[1]) == (oa[1] == ob[1]), (wr, wo)
            # and the direction of every run is kept (no fold or collapse)
            for ax in (0, 1):
                assert (rb[ax] > ra[ax]) == (ob[ax] > oa[ax]) and (rb[ax] < ra[ax]) == (ob[ax] < oa[ax])

    # wire ends sit exactly on our pins; connectivity is unchanged
    assert net_components(dr) == net_components(ref)
    assert geometry_audit(dr, ref) == []
    for net, a, b in segments(dr):
        assert a[0] == b[0] or a[1] == b[1]

    # left/right order of devices preserved (pairs clearly apart in the reference)
    c = {n: d.center() for n, d in dr.devices.items()}
    assert c["M3"][0] < c["M4"][0] and c["M1"][0] < c["M2"][0]
    assert c["M3"][1] < c["M1"][1] < c["M5"][1]
    # the differential pair and the load stay level
    assert c["M1"][1] == c["M2"][1] and c["M3"][1] == c["M4"][1]

    # labels follow their wires (port stubs keep their side)
    lab = {l.text: l for l in dr.labels}
    m1g, m2g = dr.devices["M1"].pins["g"], dr.devices["M2"].pins["g"]
    assert lab["inp"].y == m1g.y and lab["inp"].x < m1g.x
    assert lab["inn"].y == m2g.y and lab["inn"].x > m2g.x
    assert lab["0"].x == dr.devices["M5"].pins["s"].x and lab["0"].y > dr.devices["M5"].pins["s"].y

    # junctions stay on their nets' geometry, tail junction on the tail bar and above M5.d
    jt = [j for j in dr.junctions if j[2] == "tail"][0]
    assert jt[0] == dr.devices["M5"].pins["d"].x
    assert dr.devices["M1"].pins["s"].x < jt[0] < dr.devices["M2"].pins["s"].x

    # all on grid, deterministic
    assert audit["offgrid_pins"] == []
    res2 = transfer(five_t_ota(), pins, target_boxes=boxes, symbols=names)
    assert res2.drawing.to_dict() == dr.to_dict()


def test_five_t_ota_stubs_keep_reference_length_without_repair():
    """Label/port stubs form equality components without devices; they follow what they are wired to, so even
    without the repair stage nothing collapses and every stub keeps its reference length."""
    ref = five_t_ota()
    pins, boxes, _ = round2_targets(ref)
    res = transfer(ref, pins, target_boxes=boxes, repair=False)
    assert res.audit["repair"]["status"] == "disabled"
    assert res.audit["violations"] == []
    for wr, wo in zip(ref.wires, res.drawing.wires):
        if wr.net in ("inp", "inn", "vbias", "0"):
            (ra, rb), (oa, ob) = wr.pts, wo.pts
            assert (rb[0] - ra[0], rb[1] - ra[1]) == (ob[0] - oa[0], ob[1] - oa[1])


def test_fold_is_reported_without_repair_and_removed_with_repair():
    ref = Drawing("fold", unit=10.0)
    ref.devices["A"] = ref_two("A", "res", [(100, 100), (100, 160)], {"p": "p1", "n": "m"})
    ref.devices["B"] = ref_two("B", "res", [(110, 100), (110, 160)], {"p": "p2", "n": "m"})
    ref.wires = [DWire("m", [(100, 160), (110, 160)])]          # 10 long, to the right
    target = {"A": {"p": (0, 0), "n": (40, 60)}, "B": {"p": (0, 0), "n": (0, 60)}}
    orient = {"A": (0, False), "B": (0, False)}
    raw = transfer(ref, target, orient=orient, repair=False)
    kinds = [v["kind"] for v in raw.audit["violations"]]
    assert "fold" in kinds and not raw.ok
    fixed = transfer(ref, target, orient=orient)
    assert fixed.ok, fixed.audit["violations"]
    (a, b), = [(w.pts[0], w.pts[-1]) for w in fixed.drawing.wires]
    assert a[1] == b[1] and b[0] > a[0]
    assert fixed.audit["repair"]["rounds"] >= 1
    assert fixed.audit["repair"]["moved_components"]["x"] >= 1


def test_oracle_layout_matches_transfer():
    ref = five_t_ota()
    pins, boxes, _ = round2_targets(ref)
    lay = oracle_layout(ref, pins, target_boxes=boxes)
    res = transfer(ref, pins, target_boxes=boxes)
    assert set(lay) == set(ref.devices)
    for name, pl in lay.items():
        assert isinstance(pl, Placement)
        d = res.drawing.devices[name]
        assert pl == Placement((d.x, d.y), d.rot, d.mirror)


# ---------------------------------------------------------------- 3. inconsistent cycle raises with the edge
def _inconsistent_ref():
    ref = Drawing("cycle", unit=10.0)
    ref.devices["A"] = ref_two("A", "res", [(100, 100), (100, 160)], {"p": "t", "n": "b"})
    ref.devices["B"] = ref_two("B", "res", [(200, 100), (200, 160)], {"p": "t", "n": "b"})
    ref.wires = [DWire("t", [(100, 100), (200, 100)]), DWire("b", [(100, 160), (200, 160)])]
    return ref


def test_inconsistent_cycle_raises():
    ref = _inconsistent_ref()
    target = {"A": {"p": (0, 0), "n": (0, 60)}, "B": {"p": (0, 0), "n": (0, 80)}}
    with pytest.raises(ExactGeometryError) as ei:
        transfer(ref, target, orient={"A": (0, False), "B": (0, False)})
    err = ei.value
    assert err.axis == "y"
    assert err.edge["kind"] == "wire" and err.edge["net"] in ("t", "b")
    assert "inconsistent exact Y" in str(err)
    # the oracle placement still answers (independent per-device fallback) unless asked to be strict
    lay = oracle_layout(ref, target, orient={"A": (0, False), "B": (0, False)})
    assert set(lay) == {"A", "B"}
    with pytest.raises(ExactGeometryError):
        oracle_layout(ref, target, orient={"A": (0, False), "B": (0, False)}, fallback=False)


def test_consistent_cycle_does_not_raise():
    ref = _inconsistent_ref()
    target = {"A": {"p": (0, 0), "n": (0, 60)}, "B": {"p": (0, 0), "n": (0, 60)}}
    res = transfer(ref, target, orient={"A": (0, False), "B": (0, False)})
    assert res.ok
    w0, w1 = res.drawing.wires
    assert w0.pts[0][1] == w0.pts[1][1] and w1.pts[0][1] == w1.pts[1][1]


# ---------------------------------------------------------------- 4. wire over a foreign pin gets a dogleg
def _foreign_pin_ref(chained: bool):
    """Vertical wire `a` from R1.n down to R2.p; X (drawn horizontally) has its n pin 10 left of the wire. Our X is 10
    longer, so X.n lands on the wire. With `chained`, X's x is tied to the wire's x by equalities (X.p -> Y.p
    vertical, Y horizontal, Y.n -> R2.n vertical), so only a dogleg can clear the pin."""
    ref = Drawing("dogleg", unit=10.0)
    ref.devices["R1"] = ref_two("R1", "res", [(100, 0), (100, 60)], {"p": "top", "n": "a"})
    ref.devices["R2"] = ref_two("R2", "res", [(100, 200), (100, 260)], {"p": "a", "n": "bot"})
    ref.devices["X"] = ref_two("X", "res", [(20, 130), (90, 130)], {"p": "c", "n": "d"})
    ref.wires = [DWire("a", [(100, 60), (100, 200)])]
    target = {
        "R1": {"p": (10, 0), "n": (10, 60)},
        "R2": {"p": (10, 0), "n": (10, 60)},
        "X": {"p": (0, 0), "n": (80, 0)},
    }
    boxes = {"R1": (0, 0, 20, 60), "R2": (0, 0, 20, 60), "X": (0, -10, 80, 10)}
    orient = {"R1": (0, False), "R2": (0, False), "X": (0, False)}
    if chained:
        ref.devices["Y"] = ref_two("Y", "res", [(20, 300), (100, 300)], {"p": "c", "n": "bot"})
        ref.wires += [DWire("c", [(20, 130), (20, 300)]), DWire("bot", [(100, 260), (100, 300)])]
        target["Y"] = {"p": (0, 10), "n": (80, 10)}
        boxes["Y"] = (0, 0, 80, 20)
        orient["Y"] = (0, False)
    return ref, target, boxes, orient


def test_wire_over_foreign_pin_gets_dogleg():
    from n2s.exact_geometry import _on_open_axis_segment
    ref, target, boxes, orient = _foreign_pin_ref(chained=True)
    res = transfer(ref, target, orient=orient, target_boxes=boxes)
    dr = res.drawing
    xn = dr.devices["X"].pins["n"]
    r1n, r2p = dr.devices["R1"].pins["n"], dr.devices["R2"].pins["p"]
    assert xn.x == r1n.x == r2p.x and r1n.y < xn.y < r2p.y, "test setup: the foreign pin is on the straight run"
    assert len(res.doglegs) == 1
    dl = res.doglegs[0]
    assert dl["foreign_pins"] == ["X.n"] and dl["resolved"] and dl["net"] == "a" and dl["wire"] == 0
    assert dl["terminal"] in ("R1.n", "R2.p") and dl["rule"] == "terminal-shift"
    assert res.audit["doglegs"] == 1 and res.audit["unresolved_doglegs"] == 0
    # no segment of net a passes over the foreign pin any more; the wire still joins both terminals
    for net, a, b in segments(dr):
        assert a[0] == b[0] or a[1] == b[1]
        assert not _on_open_axis_segment((xn.x, xn.y), a, b)
    w = dr.wires[0]
    assert len(w.pts) == 4
    assert w.pts[0] == (r1n.x, r1n.y) and w.pts[-1] == (r2p.x, r2p.y)
    assert net_components(dr) == net_components(ref)
    assert res.ok, res.audit["violations"]
    # deterministic: same dogleg on a rerun
    assert transfer(ref, target, orient=orient, target_boxes=boxes).doglegs == res.doglegs


def test_foreign_pin_on_wire_repaired_by_shift_else_dogleg():
    """When the foreign pin's device is free to move, the repair restores the reference separation (no extra bends);
    without the repair the VB dogleg clears the pin."""
    ref, target, boxes, orient = _foreign_pin_ref(chained=False)
    res = transfer(ref, target, orient=orient, target_boxes=boxes)
    assert res.doglegs == [] and res.ok
    xn, r1n = res.drawing.devices["X"].pins["n"], res.drawing.devices["R1"].pins["n"]
    assert xn.x < r1n.x
    raw = transfer(ref, target, orient=orient, target_boxes=boxes, repair=False)
    assert len(raw.doglegs) == 1 and raw.doglegs[0]["resolved"] and raw.ok


def test_dogleg_without_terminal_bumps_locally():
    """A run between two corners (no terminal on it) that hosts a same-net T: local bump around the foreign pins,
    away from their device; the T stays attached."""
    from n2s.exact_geometry import _on_open_axis_segment, apply_doglegs
    dr = Drawing("bump", unit=10.0)
    dr.devices["X"] = DDevice("X", "res", pins={"p": DPin("p", 100, 100, "c"), "n": DPin("n", 160, 100, "d")},
                              bbox=(100, 90, 160, 110))
    dr.devices["Y"] = DDevice("Y", "res", pins={"p": DPin("p", 0, 0, "a"), "n": DPin("n", 200, 0, "a")})
    dr.devices["Z"] = DDevice("Z", "res", pins={"p": DPin("p", 50, 150, "a"), "n": DPin("n", 50, 210, "e")})
    dr.wires = [DWire("a", [(0, 0), (0, 100), (200, 100), (200, 0)]), DWire("a", [(50, 100), (50, 150)])]
    log = apply_doglegs(dr, clearance=10)
    assert [e["rule"] for e in log] == ["bump"] and log[0]["resolved"]
    assert sorted(log[0]["foreign_pins"]) == ["X.n", "X.p"]
    for _, a, b in segments(dr):
        assert a[0] == b[0] or a[1] == b[1]
        assert not _on_open_axis_segment((100, 100), a, b) and not _on_open_axis_segment((160, 100), a, b)
    assert net_components(dr)["a"] == 1
    # the bump goes away from X's body (X's centre is on the run, so the default side is used) and is local
    w = dr.wires[0]
    assert (50, 100) in [p for p in w.pts] or any(_on_open_axis_segment((50, 100), p, q)
                                                  for p, q in zip(w.pts, w.pts[1:]))


# ---------------------------------------------------------------- 5. orientation choice and audits
def test_choose_orientation_mos():
    from n2s.symbols import LIB
    nm = LIB["nmos3"]
    offsets = {r: (float(x), float(y)) for r, (x, y) in nm.pins.items()}
    box = (0.0, 0.0, 40.0, 60.0)
    # gate right, drain down -> rot 180 (gate right, drain down) or a mirror: must match the descriptor
    dev = DDevice("M", "nmos", pins={"g": DPin("g", 20, 0), "d": DPin("d", 0, 30), "s": DPin("s", 0, -30)})
    rot, mir = choose_orientation(dev, offsets, box)
    from n2s.drawing import transform
    pins = {r: DPin(r, *transform(*offsets[r], rot, mir)) for r in offsets}
    assert orientation_descriptor(DDevice("M", "nmos", pins=pins)) == orientation_descriptor(dev)
    # horizontal resistor -> rotated vertical symbol
    r = DDevice("R", "res", pins={"p": DPin("p", 0, 0), "n": DPin("n", 60, 0)})
    rot, mir = choose_orientation(r, {"p": (10.0, 0.0), "n": (10.0, 60.0)}, (0, 0, 20, 60))
    assert rot in (90, 270)
    p = transform(10, 0, rot, mir)
    n = transform(10, 60, rot, mir)
    assert p[0] < n[0] and p[1] == n[1]


def test_overlap_and_order_reported_without_repair():
    """Two devices side by side in the reference; our symbols put their bodies on the other side of the pins, so
    they overlap and swap order. Reported (not raised) without repair; removed by the repair stage."""
    ref = Drawing("wide", unit=10.0)
    ref.devices["A"] = ref_two("A", "res", [(100, 100), (100, 160)], {"p": "p1", "n": "n1"})
    ref.devices["B"] = ref_two("B", "res", [(130, 100), (130, 160)], {"p": "p2", "n": "n2"})
    target = {"A": {"p": (0, 0), "n": (0, 60)}, "B": {"p": (80, 0), "n": (80, 60)}}
    boxes = {"A": (0, 0, 80, 60), "B": (0, 0, 80, 60)}
    orient = {"A": (0, False), "B": (0, False)}
    raw = transfer(ref, target, orient=orient, target_boxes=boxes, repair=False, pitch=40)
    assert [(o["a"], o["b"]) for o in raw.audit["overlaps"]] == [("A", "B")]
    assert [(i["a"], i["b"], i["axis"]) for i in raw.audit["order_inversions"]] == [("A", "B", "x")]
    assert raw.ok                      # overlaps / inversions are not exactness violations
    fixed = transfer(ref, target, orient=orient, target_boxes=boxes, pitch=40)
    assert fixed.audit["overlaps"] == [] and fixed.audit["order_inversions"] == []
    a, b = fixed.drawing.devices["A"].bbox, fixed.drawing.devices["B"].bbox
    assert a[2] <= b[0]
    assert a[1] == b[1]                # still level


def test_diagonal_keeps_direction_sign():
    ref = Drawing("diag", unit=10.0)
    ref.devices["A"] = ref_two("A", "res", [(0, 0), (0, 60)], {"p": "t", "n": "m"})
    ref.devices["B"] = ref_two("B", "res", [(100, 100), (100, 160)], {"p": "m", "n": "u"})
    ref.wires = [DWire("m", [(0, 60), (100, 100)])]          # diagonal: right and down
    target = {"A": {"p": (0, 0), "n": (0, 90)}, "B": {"p": (0, 0), "n": (0, 60)}}
    res = transfer(ref, target, orient={"A": (0, False), "B": (0, False)})
    (a, b), = [(w.pts[0], w.pts[-1]) for w in res.drawing.wires]
    assert b[0] > a[0] and b[1] > a[1]
    assert res.audit["diagonal_edges"] == 1
    assert [v for v in res.audit["violations"] if v["kind"] == "diagonal"] == []


def test_missing_target_role_raises_and_unmapped_device_kept():
    ref = Drawing("roles", unit=10.0)
    ref.devices["M1"] = ref_mos("M1", "nmos", 100, 100, {"g": "g", "d": "d", "s": "s"})
    with pytest.raises(ValueError):
        transfer(ref, {"M1": {"g": (0, 30), "d": (40, 0)}})
    res = transfer(ref, {})
    assert res.audit["kept_reference_symbols"] == ["M1"]
    pins = {r: (p.x, p.y) for r, p in res.drawing.devices["M1"].pins.items()}
    assert pins == {r: (p.x, p.y) for r, p in ref.devices["M1"].pins.items()}


def test_json_roundtrip_of_output():
    ref = five_t_ota()
    pins, boxes, names = round2_targets(ref)
    dr = transfer(ref, pins, target_boxes=boxes, symbols=names).drawing
    again = Drawing.from_json(dr.to_json())
    assert again.to_dict() == Drawing.from_json(again.to_json()).to_dict()
    assert again.to_circuit().devices and {d.name for d in again.to_circuit().devices} == set(ref.devices)


def test_suggest_scale_and_scaled_transfer():
    ref = five_t_ota()                       # reference MOS: drain-source 60, gate 20 from the channel
    pins, boxes, names = round2_targets(ref)
    assert suggest_scale(ref, pins) == 1.0
    small = Drawing.from_dict(ref.to_dict())
    for d in small.devices.values():      # the same drawing at 2/3 size (drain-source 40, as in the Gallery)
        for p in d.pins.values():
            p.x, p.y = p.x * 2 / 3, p.y * 2 / 3
    for w in small.wires:
        w.pts = [(x * 2 / 3, y * 2 / 3) for x, y in w.pts]
    small.junctions = [(x * 2 / 3, y * 2 / 3, n) for x, y, n in small.junctions]
    for lab in small.labels:
        lab.x, lab.y = lab.x * 2 / 3, lab.y * 2 / 3
    sc = suggest_scale(small, pins)
    assert sc == 1.5
    res = transfer(small, pins, target_boxes=boxes, scale=sc)
    assert res.ok and res.audit["overlaps"] == [] and res.audit["order_inversions"] == []
    assert net_components(res.drawing) == net_components(small)
    assert res.audit["offgrid_pins"] == []


# ---------------------------------------------------------------- 6. review fixes: diagonal shorts, unwired pins, Ts
def _diag_short_drawing():
    """A net-B wire end and a net-C pin on the interior of a net-A diagonal (xschem joins both to net A)."""
    dr = Drawing("diag", unit=10.0)
    dr.devices["R1"] = DDevice("R1", "res", pins={"p": DPin("p", 0, -60, "top"), "n": DPin("n", 0, 0, "A")})
    dr.devices["R2"] = DDevice("R2", "res", pins={"p": DPin("p", 50, 200, "B"), "n": DPin("n", 50, 260, "bot")})
    dr.devices["R3"] = DDevice("R3", "res", pins={"p": DPin("p", 30, 30, "C"), "n": DPin("n", 30, 90, "c2")})
    dr.devices["R4"] = DDevice("R4", "res", pins={"p": DPin("p", 100, 100, "A"), "n": DPin("n", 100, 160, "e")})
    dr.wires = [DWire("A", [(0, 0), (100, 100)]), DWire("B", [(50, 50), (50, 200)])]
    return dr


def test_point_on_foreign_diagonal_is_audited_and_kinked():
    from n2s.exact_geometry import _on_open_segment, apply_doglegs
    dr = _diag_short_drawing()
    found = {(v["kind"], v["a"]) for v in geometry_audit(dr)}
    assert ("foreign_pin", "R3.p") in found and ("short", "w1.0") in found
    before = net_components(dr)
    log = apply_doglegs(dr, clearance=10)
    assert [(e["rule"], e["resolved"]) for e in log] == [("diagonal-kink", True)]
    assert log[0]["foreign_pins"] == ["R3.p"] and log[0]["foreign_points"] == ["w1.0"]
    w = dr.wires[0]
    assert w.pts[0] == (0, 0) and w.pts[-1] == (100, 100) and len(w.pts) == 3
    for a, b in zip(w.pts, w.pts[1:]):          # both halves keep the diagonal's DX/DY signs
        assert b[0] > a[0] and b[1] > a[1]
        assert not _on_open_segment((30, 30), a, b) and not _on_open_segment((50, 50), a, b)
    assert geometry_audit(dr) == []
    assert net_components(dr) == before
    assert apply_doglegs(_diag_short_drawing(), clearance=10) == log      # deterministic


def _diag_transfer_ref(inside: bool):
    """Diagonal net-a wire A.n (0,0) -> B.p (100,100). A net-c stub end moves onto it after the transfer: with
    `inside` it starts strictly inside the diagonal's box (only the output kink can clear it), else on the box edge
    (the shift repair keeps it at or beyond the edge)."""
    ref = Drawing("diagx", unit=10.0)
    ref.devices["A"] = ref_two("A", "res", [(0, -60), (0, 0)], {"p": "t", "n": "a"})
    ref.devices["B"] = ref_two("B", "res", [(100, 100), (100, 160)], {"p": "a", "n": "u"})
    target = {"A": {"p": (0, 0), "n": (0, 60)}, "B": {"p": (0, 0), "n": (0, 60)}}
    if inside:
        ref.devices["C"] = ref_two("C", "res", [(60, -100), (60, -40)], {"n": "d", "p": "c"}, roles=("n", "p"))
        ref.wires = [DWire("a", [(0, 0), (100, 100)]), DWire("c", [(60, -40), (60, 50)])]
        ref.labels = [DLabel("c", 60, 50, "net", "c")]
        target["C"] = {"n": (0, 0), "p": (0, 70)}          # longer: C.p, and the stub end with it, move down 10
    else:
        ref.devices["C"] = ref_two("C", "res", [(140, 50), (200, 50)], {"p": "c", "n": "e"})
        ref.wires = [DWire("a", [(0, 0), (100, 100)]), DWire("c", [(140, 50), (100, 50)])]
        target["C"] = {"p": (0, 0), "n": (160, 0)}         # longer: C.p, and the stub end with it, move left 50
    orient = {n: (0, False) for n in ref.devices}
    return ref, target, orient


def _points_on_foreign_wires(dr):
    from n2s.exact_geometry import _on_open_segment
    pts = [(p.x, p.y, p.net) for d in dr.devices.values() for p in d.pins.values()]
    pts += [(x, y, w.net) for w in dr.wires for x, y in w.pts] + [(l.x, l.y, l.net) for l in dr.labels]
    return [(x, y, n) for x, y, n in pts for net, a, b in segments(dr) if n != net and _on_open_segment((x, y), a, b)]


def test_transfer_point_landing_on_foreign_diagonal_without_repair_is_violation():
    """The raw solve (no repair, no output stage) puts the stub end on the diagonal; the audit must see it."""
    from n2s.exact_geometry import _Transfer
    ref, target, orient = _diag_transfer_ref(inside=True)
    tr = _Transfer(ref, target, orient, 1.0, 10.0, None, None, None, False, None, None, None, 1)
    tr.setup()
    tr.solve()
    ev = tr.evaluate()
    assert any(v["kind"] == "short" and not v.get("in_reference") for v in ev["violations"])
    dr = Drawing("raw", devices={}, wires=[DWire(w.net, [tr.point(tr.groups[tr.item_group[("wire", i, k)]].expr)
                                                         for k in range(len(w.pts))]) for i, w in enumerate(ref.wires)])
    assert dr.wires[1].pts[-1] == (60.0, 60.0)
    assert [v["kind"] for v in geometry_audit(dr)] == ["short"]


def test_transfer_kinks_diagonal_over_foreign_point():
    ref, target, orient = _diag_transfer_ref(inside=True)
    res = transfer(ref, target, orient=orient)
    assert res.ok, res.audit["violations"]
    assert [(d["rule"], d["resolved"], d["net"]) for d in res.doglegs] == [("diagonal-kink", True, "a")]
    w = res.drawing.wires[0]
    assert len(w.pts) == 3 and all(b[0] > a[0] and b[1] > a[1] for a, b in zip(w.pts, w.pts[1:]))
    assert _points_on_foreign_wires(res.drawing) == []
    assert net_components(res.drawing) == net_components(ref)
    # the label keeps its reference side of the diagonal (above it): the kink bends away from the stub's wire
    lab = res.drawing.labels[0]
    (x0, y0), (x1, y1) = [(a, b) for a, b in zip(w.pts, w.pts[1:]) if a[0] <= lab.x <= b[0]][0]
    assert lab.y < y0 + (y1 - y0) * (lab.x - x0) / (x1 - x0)


def test_transfer_repair_keeps_point_off_diagonal():
    ref, target, orient = _diag_transfer_ref(inside=False)
    raw = transfer(ref, target, orient=orient, repair=False)
    assert raw.doglegs and raw.doglegs[0]["rule"] == "diagonal-kink"     # without repair only the kink helps
    res = transfer(ref, target, orient=orient)
    assert res.ok and res.doglegs == [], (res.audit["violations"], res.doglegs)
    assert res.audit["repair"]["rounds"] >= 1
    assert _points_on_foreign_wires(res.drawing) == []
    end = res.drawing.wires[1].pts[-1]
    bp = res.drawing.devices["B"].pins["p"]
    assert end[0] >= bp.x                      # at or beyond the diagonal's right edge, as in the reference
    assert net_components(res.drawing) == net_components(ref)


def _implicit_ref():
    """A VCCS drawn with its output pins only (the reader hid cp/cn: nets in meta['implicit_pins']); R1 joins in and
    0 by wire, ground marker on 0."""
    ref = Drawing("vccs", unit=10.0, meta={"implicit_pins": {"G1": {"cp": "in", "cn": "0"}}})
    ref.devices["G1"] = ref_two("G1", "vccs", [(200, 100), (200, 160)], {"p": "out", "n": "0"})
    ref.devices["R1"] = ref_two("R1", "res", [(100, 100), (100, 160)], {"p": "in", "n": "0"})
    ref.devices["R2"] = ref_two("R2", "res", [(300, 100), (300, 160)], {"p": "out", "n": "0"})
    ref.devices["R3"] = ref_two("R3", "res", [(100, 0), (100, 60)], {"p": "vdd", "n": "in"})
    ref.wires = [DWire("out", [(200, 100), (300, 100)]), DWire("0", [(100, 160), (300, 160)]),
                 DWire("0", [(200, 160), (200, 180)]), DWire("in", [(100, 60), (100, 100)])]
    ref.junctions = [(200, 160, "0")]
    ref.labels = [DLabel("0", 200, 180, "ground", "0"), DLabel("vdd", 100, 0, "power", "vdd")]
    return ref


def test_implicit_pins_get_labels_else_unwired_violation():
    ref = _implicit_ref()
    pins, boxes, names = round2_targets(ref)
    assert set(pins["G1"]) == {"p", "n", "cp", "cn"}
    bare = transfer(ref, pins, target_boxes=boxes, symbols=names, implicit_labels=False)
    unwired = sorted(v["id"] for v in bare.audit["violations"] if v["kind"] == "unwired_pin")
    assert unwired == ["G1.cn", "G1.cp"] and not bare.ok
    res = transfer(ref, pins, target_boxes=boxes, symbols=names)
    assert res.ok, res.audit["violations"]
    dr = res.drawing
    added = {(a["pin"], a["net"], a["kind"], a["reason"]) for a in res.audit["added_labels"]}
    assert ("G1.cp", "in", "net", "implicit-pin") in added
    assert ("G1.cn", "0", "ground", "implicit-pin") in added          # follows the reference's marker kind
    assert any(a[1] == "in" and a[3] == "join-implicit-pin" for a in added)   # the wired 'in' piece is named too
    assert dr.meta["added_labels"] == res.audit["added_labels"]
    for a in res.audit["added_labels"]:
        lab = dr.labels[a["label"]]
        assert (lab.net, lab.kind, (lab.x, lab.y)) == (a["net"], a["kind"], a["at"])
    cp = dr.devices["G1"].pins["cp"]
    assert any((l.x, l.y, l.net) == (cp.x, cp.y, "in") for l in dr.labels)
    assert len(dr.labels) == len(ref.labels) + len(res.audit["added_labels"])
    assert geometry_audit(dr, ref) == []
    # no-ref audit of the bare output flags the isolated pins too
    assert {v["id"] for v in geometry_audit(bare.drawing) if v["kind"] == "unwired_pin"} == {"G1.cn", "G1.cp"}


def test_move_end_dogleg_never_detaches_same_net_tee():
    """The free corner of wire 'a' may not be moved (shortening its neighbour) when a same-net T sits on the part
    the move removes; a jog is used instead and the net stays one piece."""
    from n2s.exact_geometry import _on_open_segment, apply_doglegs
    dr = Drawing("mv", unit=10.0)
    dr.devices["R2"] = DDevice("R2", "res", pins={"p": DPin("p", 100, 200, "a"), "n": DPin("n", 100, 260, "b")})
    dr.devices["R0"] = DDevice("R0", "res", pins={"p": DPin("p", 200, 100, "a"), "n": DPin("n", 200, 40, "q")})
    dr.devices["X"] = DDevice("X", "res", pins={"p": DPin("p", 40, 150, "c"), "n": DPin("n", 100, 150, "d")})
    dr.devices["W"] = DDevice("W", "res", pins={"p": DPin("p", 110, 150, "e"), "n": DPin("n", 110, 170, "e2")})
    dr.devices["V"] = DDevice("V", "res", pins={"p": DPin("p", 90, 150, "f"), "n": DPin("n", 90, 170, "f2")})
    dr.devices["Z"] = DDevice("Z", "res", pins={"p": DPin("p", 110, 50, "a"), "n": DPin("n", 110, -10, "z")})
    dr.wires = [DWire("a", [(200, 100), (100, 100), (100, 200)]), DWire("a", [(110, 50), (110, 100)])]
    before = net_components(dr)
    log = apply_doglegs(dr, clearance=10)
    assert len(log) == 1 and log[0]["resolved"] and log[0]["rule"] != "move-end"
    assert net_components(dr) == before and before["a"] == 1
    assert any(_on_open_segment((110, 100), a, b) for _, a, b in segments(dr) if _ == "a")
    assert not any(_on_open_segment((100, 150), a, b) for _, a, b in segments(dr) if _ == "a")
    assert geometry_audit(dr) == []
    # without the T the free corner is moved (VB move-end) and the neighbour simply gets shorter
    dr2 = Drawing("mv2", unit=10.0, devices={k: v for k, v in dr.devices.items() if k != "Z"},
                  wires=[DWire("a", [(200, 100), (100, 100), (100, 200)])])
    log2 = apply_doglegs(dr2, clearance=10)
    assert [e["rule"] for e in log2] == ["move-end"] and log2[0]["resolved"]
    assert net_components(dr2)["a"] == 1


def _diag_tee_drawing():
    dr = _diag_short_drawing()
    dr.wires = [DWire("A", [(0, 0), (100, 100)]), DWire("A", [(70, 70), (70, 150)])]       # a same-net T on it
    dr.devices["R5"] = DDevice("R5", "res", pins={"p": DPin("p", 70, 150, "A"), "n": DPin("n", 70, 210, "g")})
    del dr.devices["R2"]
    return dr


def test_diagonal_kink_never_detaches_same_net_tee(monkeypatch):
    import n2s.exact_geometry as eg
    dr = _diag_tee_drawing()
    log = eg.apply_doglegs(dr, clearance=10)
    assert [(e["rule"], e["resolved"]) for e in log] == [("diagonal-kink", False)]
    assert dr.wires[0].pts == [(0, 0), (100, 100)]                  # unchanged: the T stays attached
    assert [v["kind"] for v in geometry_audit(dr)] == ["foreign_pin"]  # and the short is still reported
    # safety net: hide the T from the kink's own check; the split is detected and the wire restored
    real = eg._on_open_segment
    monkeypatch.setattr(eg, "_on_open_segment", lambda p, a, b, eps=1e-6: False if tuple(p) == (70, 70)
                        else real(p, a, b, eps))
    dr2 = _diag_tee_drawing()
    log2 = eg.apply_doglegs(dr2, clearance=10)
    assert [(e["rule"], e["resolved"], e.get("reverted")) for e in log2] == [("diagonal-kink", False, "split")]
    assert dr2.wires[0].pts == [(0, 0), (100, 100)]
    assert net_components(dr2)["A"] == 1
