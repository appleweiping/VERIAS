"""Distinct connected rails and unused formal terminals survive a selected DUT drawing."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from n2s.align_inputs import load_prepared, prepare_pair
from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.netlist import parse_top
from n2s.pipeline import evaluate
from n2s.schematic import Wire

ROOT = Path(__file__).resolve().parents[2]
CASE = "cdb_lfa_telescopic_ota_fully_differential_sc_cmfb"


def production_drawing(c):
    from n2s.intent import rule_intent
    from n2s.search import arrangement_context
    from probe.m3.designer_search import run_designer_method
    from probe.m3.unique_search import UniqueBudget

    ctx = arrangement_context({"id": c.name, "circuit": c})
    row = run_designer_method(ctx, ctx.cfg, rule_intent(ctx),
                              budget=UniqueBudget(target=1, max_seconds=120))
    return read_drawio(to_drawio(row["_sch"])), ctx


@pytest.fixture(scope="module")
def sc_cmfb(tmp_path_factory):
    out = tmp_path_factory.mktemp("sc-cmfb-rails")
    pair, = (r for r in json.loads((ROOT / "data/align_pairs/manifest.json").read_text())["pairs"]
             if r["id"] == CASE)
    meta = prepare_pair(ROOT / "data/align_pairs" / CASE, pair, out)
    assert meta["input_status"] == "parsed", meta.get("blocked_reason")
    c = load_prepared(meta)
    return c, *production_drawing(c)


def test_real_sc_cmfb_retains_unused_formal_rails_as_isolated_ports(sc_cmfb):
    c, sch, ctx = sc_cmfb
    assert len(c.devices) == 10
    # The source actually powers devices from globals, despite its unused formal vdd/vss names.
    assert {"vdd!", "0"} <= set(c.nets())
    assert not {"vdd", "vss"} & set(c.nets())
    assert c.globals == {"0", "vdd!"}
    assert ctx.rm.supply == {"vdd!"} and ctx.rm.ground == {"0"}
    assert {p.name for p in c.interface.ports} >= {"vdd", "vss"}
    for name in ("vdd", "vss"):
        port = sch.insts[f"port_{name}"]
        assert port.role == "port" and port.net == port.label == name
        point = port.pin_xy("t")
        assert not any(point in wire.pts for wire in sch.wires)
    assert {i.net for i in sch.insts.values() if i.role == "vdd"} == {"vdd!"}
    assert {i.net for i in sch.insts.values() if i.role == "gnd"} == {""}
    assert ".global vdd!" in sch.insts["directives"].label
    actual = evaluate(c, sch, via_drawio=False, cfg=profile("r3"))
    assert actual["verified"] and actual["visible_full"], actual["issue_details"]


@pytest.mark.parametrize("name", ["vdd", "vss"])
def test_missing_unused_formal_terminal_is_still_rejected(sc_cmfb, name):
    c, original, _ = sc_cmfb
    sch = copy.deepcopy(original)
    del sch.insts[f"port_{name}"]
    actual = evaluate(c, sch, cfg=profile("r3"))
    assert not actual["verified"]
    assert any(i["code"] == "RailMissing" and i["ref"] == name for i in actual["issue_details"])


@pytest.mark.parametrize("formal,physical", [("vdd", "vdd!"), ("vss", "0")])
def test_unused_formal_must_not_be_shorted_to_a_distinct_connected_rail(sc_cmfb, formal, physical):
    c, original, _ = sc_cmfb
    sch = copy.deepcopy(original)
    rail = next(i for i in sch.insts.values()
                if i.role in ("vdd", "gnd") and (i.net or "0") == physical)
    a = sch.insts[f"port_{formal}"].pin_xy("t")
    b = rail.pin_xy("t")
    sch.wires.append(Wire(formal, [a, (a[0], b[1]), b]))
    actual = evaluate(c, sch, cfg=profile("r3"))
    assert not actual["verified"]
    assert any(i["code"] == "AliasConflict" for i in actual["issue_details"])


def test_unused_global_declarations_do_not_become_physical_rails_or_implied_bulks():
    c = parse_top(""".global vdd!
.subckt DUT a y vdd vss
mn y a vss vss nmos w=1u l=1u
mp y a vdd vdd pmos w=1u l=1u
.ends DUT
""", "unused_global", top="DUT", profile="r3", title=False)
    sch, ctx = production_drawing(c)
    assert c.globals == {"0", "vdd!"}
    assert ctx.rm.supply == {"vdd"} and ctx.rm.ground == {"vss"}
    assert not any(i.net in ("vdd!", "0") for i in sch.insts.values() if i.role in ("port", "gnd", "vdd"))
    assert ".global vdd!" in sch.insts["directives"].label
    assert sch.insts["dev_mn"].sym.name == "nmos3"
    assert sch.insts["dev_mp"].sym.name == "pmos3"
    assert evaluate(c, sch, cfg=profile("r3"))["verified"]


def test_two_connected_supply_and_ground_domains_remain_separate():
    c = parse_top(""".global vdd!
.subckt DUT a y z vdd vss
mn y a vss vss nmos w=1u l=1u
mp y a vdd vdd pmos w=1u l=1u
mn2 z a 0 0 nmos w=1u l=1u
mp2 z a vdd! vdd! pmos w=1u l=1u
.ends DUT
""", "two_domains", top="DUT", profile="r3", title=False)
    sch, ctx = production_drawing(c)
    assert ctx.rm.supply == {"vdd", "vdd!"} and ctx.rm.ground == {"0", "vss"}
    assert {i.net for i in sch.insts.values() if i.role == "vdd"} == {"vdd", "vdd!"}
    assert {i.net or "0" for i in sch.insts.values() if i.role == "gnd"} == {"0", "vss"}
    assert all(i.sym.name.endswith("4") for i in sch.insts.values() if i.role == "device")
    assert evaluate(c, sch, cfg=profile("r3"))["verified"]


def test_unused_signal_terminal_keeps_declared_direction():
    from dataclasses import replace

    c = parse_top(".subckt DUT a y spare vdd vss\nmn y a vss vss nmos w=1u l=1u\n"
                  "mp y a vdd vdd pmos w=1u l=1u\n.ends DUT\n", "unused_signal", top="DUT",
                  profile="r3", title=False)
    c.interface.ports = [replace(p, direction="in") if p.name == "spare" else p for p in c.interface.ports]
    sch, _ = production_drawing(c)
    assert sch.insts["port_spare"].attrs["n2s_dir"] == "in"
    assert evaluate(c, sch, cfg=profile("r3"))["verified"]


def test_round2_does_not_emit_new_disconnected_terminals(monkeypatch):
    import n2s.realize as realize
    from n2s.place import place
    from n2s.recognize import recognize

    c = parse_top(".subckt DUT a y spare vdd vss\nmn y a vss vss nmos w=1u l=1u\n"
                  "mp y a vdd vdd pmos w=1u l=1u\n.ends DUT\n", "legacy", top="DUT",
                  profile="r3", title=False)
    def unexpected(*args):
        raise AssertionError("r2 must not use the new disconnected-interface behavior")
    monkeypatch.setattr(realize, "_unconnected_interface_ports", unexpected)
    st = recognize(c, cfg=profile("r2"))
    pl = place(c, st, cfg=profile("r2"), seed=0)
    sch = realize.realize(c, pl, st, cfg=profile("r2"))
    assert "port_spare" not in sch.insts
