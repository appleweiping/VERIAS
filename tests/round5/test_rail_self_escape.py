"""A newly placed rail glyph must not block the device pin it is meant to connect."""
from __future__ import annotations

from dataclasses import replace
import shutil

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.netlist import parse_top
from n2s.pipeline import evaluate
from n2s.place import place
from n2s.realize import (DIRS, LIB, _block_inst, _label_box, _place_rail,
                         _rail_pin_escape_clear, realize)
from n2s.recognize import recognize
from n2s.route import Terminal
from n2s.schematic import Inst, Schematic


@pytest.mark.parametrize("rail,escape", (("gnd", "U"), ("gnd", "D"), ("vdd", "D"), ("vdd", "U")))
def test_candidate_rail_keeps_its_original_pin_first_escape_open(rail, escape):
    sch = Schematic("rail_escape")
    sch.meta["profile"] = "r3"
    # A flipped voltage source places n above the body and p below it.
    flip_v = (rail == "gnd" and escape == "U") or (rail == "vdd" and escape == "D")
    dev = Inst("dev_V1", LIB["vsrc"], 100, 720, flipV=flip_v, role="device", dev="V1")
    sch.add(dev)
    role = "n" if rail == "gnd" else "p"
    pin = dev.pin_xy(role)
    t = Terminal("0" if rail == "gnd" else "vdd", (pin[0] // 10, pin[1] // 10),
                 escape, ("pin", dev.id, role))
    blocked = set()
    _block_inst(dev, blocked)
    result = _place_rail(sch, t, LIB[rail], t.net, 1, blocked,
                         {"gnd": ["0"], "vdd": ["vdd"]}, set(blocked), ring=False, text="")
    assert result is not None
    ex, ey = DIRS[escape]
    assert (t.cell[0] + ex, t.cell[1] + ey) not in blocked
    if (rail, escape) in (("gnd", "D"), ("vdd", "U")):
        assert abs(result[1].cell[1] - t.cell[1]) == 1  # Normal facing glyph keeps its close placement.


def test_named_rail_text_is_included_in_the_escape_guard():
    inst = Inst("rail1", LIB["gnd"], 110, 680, role="gnd", net="0", label="0")
    t = Terminal("0", (12, 72), "U", ("pin", "dev_V1", "n"))
    # The first step (120,710) is below the symbol body but inside its visible text.
    assert inst.bbox()[3] == 700
    assert not _rail_pin_escape_clear(inst, _label_box(inst), t)


def test_frozen_r2_keeps_its_legacy_rail_placement():
    sch = Schematic("r2_rail")
    dev = Inst("dev_V1", LIB["vsrc"], 100, 720, flipV=True, role="device", dev="V1")
    sch.add(dev)
    t = Terminal("0", (12, 72), "U", ("pin", dev.id, "n"))
    blocked = set()
    _block_inst(dev, blocked)
    result = _place_rail(sch, t, LIB["gnd"], "0", 1, blocked,
                         {"gnd": ["0"], "vdd": []}, set(blocked), ring=False, text="")
    assert result is not None and result[0].bbox() == (110, 690, 130, 710)


def flipped_source_drawing():
    c = parse_top(".subckt DUT a b\nV1 a 0 DC 0.55\nV2 b 0 DC 1\nR1 a b 1k\n.ends DUT\n",
                  "flipped_sources", top="DUT", profile="r3", title=False)
    cfg = profile("r3").replace(containers="off")
    st = recognize(c, cfg=cfg)
    pl = place(c, st, cfg=cfg, seed=0, time_limit=0.3)
    # Exercise the same valid placement orientation as source v7/v8 in the real SC filter.
    for name in ("V1", "V2"):
        pl.info[name] = replace(pl.info[name], upper="0")
    return c, realize(c, pl, st, cfg=cfg, pitch=(240, 200)), cfg


def test_two_flipped_voltage_sources_retain_polarity_ground_and_saved_geometry():
    c, sch, cfg = flipped_source_drawing()
    assert all(sch.insts[f"dev_{name}"].flipV for name in ("V1", "V2"))
    assert sch.meta["route_stats"]["final_failed"] == 0
    saved = read_drawio(to_drawio(sch), c.name)
    actual, stats = extract(saved, c.name)
    assert not stats["unattached_pins"] and not stats["dangling_ends"]
    assert {d.name: d.pins for d in actual.devices} == {d.name: d.pins for d in c.devices}
    assert all(d.pins["n"] == "0" for d in actual.devices if d.kind == "vsrc")
    assert evaluate(c, saved, cfg=cfg)["verified"]


@pytest.mark.skipif(not shutil.which("xschem"), reason="native xschem unavailable")
def test_actual_native_preserves_both_flipped_sources_and_actual_ground(tmp_path):
    from n2s.eda.xschem import renetlist, write_bundle

    c, sch, _ = flipped_source_drawing()
    saved = read_drawio(to_drawio(sch), c.name)
    drawn, _ = extract(saved, c.name)
    native = write_bundle(saved, drawn, tmp_path)
    actual = renetlist(native.read_text())
    assert {d.name: d.pins for d in actual.devices} == {d.name: d.pins for d in c.devices}
    assert all(d.pins["n"] == "0" for d in actual.devices if d.kind == "vsrc")
