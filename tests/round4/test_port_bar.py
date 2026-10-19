"""Round 4 (mentor, 2026-10-19): a port terminal must not sit on a gate bar, the straight run between two pins of its
net that face each other on one row; with representation.port_bar the run stays free and is drawn as one straight
wire. Example from the frozen run: telescopic_ota_with_bias, port d1 between the gates of m15 and m12."""
from __future__ import annotations

import pytest

pytest.importorskip("ortools")          # n2s.realize imports the CP-SAT placer


def _terms():
    from n2s.route import Terminal
    # m15 gate (left pin, exits right) and m12 gate (right pin, exits left) on grid row 113, as in the frozen drawing
    return [Terminal("d1", (35, 113), "R", ("pin", "dev_m15", "g")),
            Terminal("d1", (46, 113), "L", ("pin", "dev_m12", "g")),
            Terminal("d1", (35, 145), "R", ("pin", "dev_m15s", "g")),
            Terminal("d1", (46, 145), "L", ("pin", "dev_m12s", "g"))]


def test_corridor_is_the_free_run_between_facing_pins():
    from n2s.realize import _bar_corridors
    cells = _bar_corridors(_terms(), blocked=set())
    assert cells == {(x, 113) for x in range(36, 46)} | {(x, 145) for x in range(36, 46)}


def test_no_corridor_when_blocked_or_not_facing():
    from n2s.realize import _bar_corridors
    from n2s.route import Terminal
    assert _bar_corridors(_terms()[:2], blocked={(40, 113)}) == set()
    same_way = [Terminal("n", (10, 5), "L", None), Terminal("n", (20, 5), "L", None)]
    assert _bar_corridors(same_way, blocked=set()) == set()
    back_to_back = [Terminal("n", (10, 5), "L", None), Terminal("n", (20, 5), "R", None)]
    assert _bar_corridors(back_to_back, blocked=set()) == set()


def _port_cells(inst):
    from n2s.realize import G, _block_box, _label_box
    cells = set()
    _block_box(inst.bbox(), cells)
    lb = _label_box(inst)
    if lb:
        _block_box(lb, cells)
    return cells


def test_port_leaves_the_gate_bar_free():
    from n2s.realize import _bar_corridors, _place_port
    from n2s.schematic import Schematic
    ts = _terms()
    anchor = ts[1]                      # what add_port picks for an input port: the leftmost pin that exits left
    old = _place_port(Schematic("old"), anchor, "d1", "L", set(), set())
    assert _port_cells(old) & _bar_corridors(ts, set()), "the frozen behaviour put d1 on the bar"
    corridor = _bar_corridors(ts, set())
    new = _place_port(Schematic("new"), anchor, "d1", "L", set(), corridor)
    assert new is not None
    assert not _port_cells(new) & corridor


def test_no_room_off_the_bar_still_places_the_port():
    """When every position off the bar is taken, the port still gets its terminal (on the bar, as before): a port
    drawn only as a label would drop the subcircuit pin (the R3b interface defect)."""
    from n2s.realize import _bar_corridors, _place_port
    from n2s.schematic import Schematic
    ts = _terms()
    corridor = _bar_corridors(ts, set())
    old = _place_port(Schematic("old"), ts[1], "d1", "L", set(), set())
    free = _port_cells(old) | corridor            # the only room left is the old spot on the bar
    taken = {(x, y) for x in range(0, 80) for y in range(90, 140)} - free
    assert _place_port(Schematic("off_bar"), ts[1], "d1", "L", set(), taken | corridor) is None
    fallback = _place_port(Schematic("fallback"), ts[1], "d1", "L", set(), taken)
    assert fallback is not None and (fallback.x, fallback.y) == (old.x, old.y)


def test_default_keeps_rounds_2_and_3_unchanged():
    from n2s.config import Repr, profile
    assert Repr().port_bar is False
    assert profile("r2").representation.port_bar is False
    assert profile("r3").representation.port_bar is False
