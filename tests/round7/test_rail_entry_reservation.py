"""Later boundary placement must preserve actual rail glyph entry corridors."""
import importlib

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.netlist import parse_top
from n2s.pipeline import evaluate
from n2s.place import place
from n2s.recognize import recognize
from n2s.route import RouteKey, Terminal
from n2s.schematic import Inst, Schematic
from n2s.symbols import LIB

R = importlib.import_module("n2s.realize")


def _five_transistor():
    from scripts.verify_align_ngspice import diagnostic_fixture
    deck, top, bench = diagnostic_fixture("five_transistor")
    c = parse_top(deck, top, top=top, profile="r3", title=True)
    cfg = profile("r3").replace(containers="off", bulk_rule="bulk4")
    st = recognize(c, cfg=cfg)
    pl = place(c, st, cfg=cfg, seed=0, time_limit=0.3)
    return c, cfg, st, pl, deck, top, bench


@pytest.mark.parametrize("mode", ["bbox", "tree_l1"])
def test_later_port_cannot_seal_bulk_rail_entry_and_disabling_guard_reproduces_failure(mode, monkeypatch, tmp_path):
    c, cfg, st, pl, _, _, _ = _five_transistor()
    fixed = R.realize(c, pl, st, cfg=cfg, route_kw={"tree_heuristic": mode})
    (tmp_path / "preserved.drawio").write_text(to_drawio(fixed))
    assert evaluate(c, read_drawio(to_drawio(fixed)), cfg=cfg)["verified"]
    # Same source, placement and router, with only this reservation removed.
    monkeypatch.setattr(R, "_reserve_rail_exits", lambda *args: None)
    broken = R.realize(c, pl, st, cfg=cfg, route_kw={"tree_heuristic": mode})
    (tmp_path / "unreserved.drawio").write_text(to_drawio(broken))
    verdict = evaluate(c, read_drawio(to_drawio(broken)), cfg=cfg)
    assert not verdict["verified"]
    assert any(i["code"] == "UnattachedPin" and i["ref"] == "MP4.b" for i in verdict["issue_details"])
    # This is an actual obstacle, rather than a metadata-only change.
    blocked = set()
    R._block_inst(broken.insts["port_von"], blocked)
    rail = broken.insts["rail4"]
    x, y = rail.pin_xy("t")
    assert (x // 10, y // 10 + 1) in blocked
    fixed_blocked = set()
    R._block_inst(fixed.insts["port_von"], fixed_blocked)
    assert (x // 10, y // 10 + 1) not in fixed_blocked


def test_actual_rail_exit_uses_literal_net_and_preserves_foreign_reservations():
    sch = Schematic("rails")
    rail = Inst("rail", LIB["vdd"], 0, 0, role="vdd", net="vdd!")
    device = Inst("dev", LIB["nmos4"], 0, 0, role="device")
    sch.insts = {"rail": rail, "dev": device}
    terminals = {RouteKey("vdd!", "rail", 1): [
        Terminal("vdd!", (3, 4), "D", ("pin", "rail", "t")),
        Terminal("vdd!", (9, 9), "R", ("pin", "dev", "d")),
    ]}
    reserved = {(3, 6): "other"}
    R._reserve_rail_exits(sch, terminals, set(), reserved)
    assert reserved == {(3, 5): "vdd!", (3, 6): "other"}
    reserved = {}
    R._reserve_rail_exits(sch, terminals, {(3, 5)}, reserved)
    assert reserved == {(3, 6): "vdd!"}


def test_explicit_r2_does_not_call_new_reservation_under_r3_environment(monkeypatch):
    monkeypatch.setenv("N2S_PROFILE", "r3")
    monkeypatch.setattr(R, "_reserve_rail_exits", lambda *a: pytest.fail("R3 rail guard entered from R2"))
    c = parse_top("M1 out gate 0 0 nmos\n", "legacy", profile="r2", title=False)
    cfg = profile("r2")
    st = recognize(c, cfg=cfg)
    R.realize(c, place(c, st, cfg=cfg, seed=0, time_limit=0.3), st, cfg=cfg)
