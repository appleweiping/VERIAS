"""Ring glyph candidates cannot seal a known hard-obstacle pocket."""
from types import SimpleNamespace as NS

from n2s.realize import _rail_ring_connected, _place_rail
from n2s.route import Terminal
from n2s.schematic import Inst, Schematic
from n2s.symbols import LIB


def probe(blocked, budget=None):
    source = Terminal("vdd", (10, 10), "U", ("pin", "device", "p"))
    candidate = Inst("candidate", LIB["vdd"], 30, 80, role="vdd", net="vdd", label="vdd")
    return _rail_ring_connected(NS(insts={}), source, candidate, None, blocked,
                                 budget if budget is not None else {"remaining": 100000, "visited": 0})


def pocket():
    return {(x, y) for x in range(2, 7) for y in range(7, 14)
            if x in (2, 6) or y in (7, 13)}


def test_closed_target_pocket_is_rejected_but_a_real_opening_connects():
    blocked = pocket()
    assert probe(blocked) is False
    blocked.remove((6, 11))
    assert probe(blocked) is True


def test_large_outer_detour_is_unknown_not_a_false_unreachable_proof():
    source = Terminal("vdd", (0, -1), "U", ("pin", "device", "p"))
    candidate = Inst("candidate", LIB["vdd"], -10, 20, role="vdd", net="vdd", label="vdd")
    wall = {(x, 0) for x in range(-100, 101)}
    assert _rail_ring_connected(NS(insts={}), source, candidate, None, wall,
                                 {"remaining": 100000, "visited": 0}) is None


def test_probe_cap_is_cumulative_and_unknown_preserves_existing_candidate_policy():
    budget = {"remaining": 1, "visited": 0}
    assert probe(pocket(), budget) is None
    assert budget == {"remaining": 0, "visited": 1}
    assert probe(pocket(), budget) is None
    assert budget["visited"] == 1


def test_R2_ring_placement_never_calls_the_new_guard(monkeypatch):
    import n2s.realize as R
    monkeypatch.setattr(R, "_rail_ring_connected", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("R2 changed")))
    sch = Schematic("legacy", meta={"profile": "r2"})
    source = Terminal("vdd", (10, 10), "U", ("pin", "device", "p"))
    result = _place_rail(sch, source, LIB["vdd"], "vdd", 1, set(), {"gnd": [], "vdd": ["vdd"]},
                         set(), stub=False)
    assert result[1].cell == (8, 10)
    assert "rail_ring_connectivity" not in sch.meta
