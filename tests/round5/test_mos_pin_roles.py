"""MOS orientation must preserve visible D/G/S/B roles after serialization."""
from __future__ import annotations

import shutil

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.netlist import parse_top
from n2s.pipeline import evaluate, generate
from n2s.realize import realize


def circuit(kind):
    if kind == "nmos":
        pins, model = "0 in out 0", "nch"
    else:
        pins, model = "vdd in out vdd", "pch"
    return parse_top(f"* source-oriented MOS\n.model {model} {kind} level=1\n"
                     f"V1 vdd 0 DC 1.8\nV2 in 0 DC 0.8\nR1 vdd out 1k\n"
                     f"M1 {pins} {model} w=1u l=0.18u\n.end", "pin_roles",
                     profile="r3", title=False)


@pytest.mark.parametrize("kind", ("nmos", "pmos"))
@pytest.mark.parametrize("bulk_rule", ("implied_bulk", "bulk4"))
@pytest.mark.parametrize("flip_h", (False, True))
def test_reversed_mos_uses_geometric_reflection_with_source_roles(kind, bulk_rule, flip_h):
    source = circuit(kind)
    cfg = profile("r3").replace(bulk_rule=bulk_rule, containers="off")
    _, structures, placement = generate(source, cfg=cfg, time_limit=0.3, seed=0)
    placement.flipH["M1"] = flip_h
    schematic = realize(source, placement, structures, cfg=cfg)
    inst = schematic.insts["dev_M1"]
    assert inst.flipV and inst.flipH == flip_h
    assert inst.pin_map == {role: role for role in inst.sym.pins}
    assert inst.sym.name.endswith("3" if bulk_rule == "implied_bulk" else "4")
    # The geometric symbol's own roles, without a hidden map, recover the source pins.
    saved = read_drawio(to_drawio(schematic), source.name)
    actual, stats = extract(saved)
    assert not stats["dangling_ends"] and not stats["unattached_pins"]
    assert {d.name: d.pins for d in actual.devices} == {d.name: d.pins for d in source.devices}
    assert evaluate(source, schematic, cfg=cfg)["verified"]


def test_legacy_r2_keeps_its_original_logical_swap():
    source = circuit("nmos")
    cfg = profile("r2")
    schematic, _, _ = generate(source, cfg=cfg, time_limit=0.3, seed=0)
    inst = schematic.insts["dev_M1"]
    assert not inst.flipV
    assert inst.pin_map["d"] == "s" and inst.pin_map["s"] == "d"


@pytest.mark.skipif(not shutil.which("xschem"), reason="native xschem unavailable")
@pytest.mark.parametrize("kind", ("nmos", "pmos"))
def test_actual_xschem_keeps_reversed_mos_pin_roles(kind, tmp_path):
    from n2s.eda.xschem import renetlist, write_bundle
    source = circuit(kind)
    cfg = profile("r3").replace(bulk_rule="bulk4", containers="off")
    schematic, _, _ = generate(source, cfg=cfg, time_limit=0.3, seed=0)
    saved = read_drawio(to_drawio(schematic), source.name)
    drawn, _ = extract(saved)
    native = write_bundle(saved, drawn, tmp_path / "native")
    actual = renetlist(native.read_text())
    assert {d.name: d.pins for d in actual.devices} == {d.name: d.pins for d in source.devices}
