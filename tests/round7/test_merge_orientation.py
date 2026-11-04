"""Merged switch conventions must serialize literal source terminal identities."""
from dataclasses import replace

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.netlist import parse_top
from n2s.place import DevInfo, Placement
from n2s.realize import realize
from n2s.recognize import recognize


def _switch_drawing(kind, horizontal, reverse_channel, template_flip, bulk="0"):
    c = parse_top(
        f".model channel {kind}\n.subckt top dnet phi1 snet{' bnet' if bulk == 'bnet' else ''}\n"
        f"M1 dnet phi1 snet {bulk} channel w=1u l=1u ad=2p as=3p pd=4u ps=5u nrd=6 nrs=7\n"
        ".ends top\n", "switch_roles", top="top", profile="r3", title=False,
    )
    cfg = profile("r3").replace(bulk_rule="bulk4", containers="off", gate_side="none")
    rep = replace(cfg.representation, switches=True, label_port="keep")
    top_role = "d" if kind == "nmos" else "s"
    upper = c.devices[0].pins[("s" if top_role == "d" else "d") if reverse_channel else top_role]
    pl = Placement(
        row={"M1": 0}, col={"M1": 0}, flipH={"M1": False}, flipV={"M1": template_flip},
        info={"M1": DevInfo("M1", kind, upper=upper, vertical=not horizontal)},
        status="LADDER_TEMPLATE" if horizontal else "SWITCH_TEMPLATE",
    )
    sch = realize(c, pl, recognize(c, cfg=cfg), cfg=cfg, representation=rep, label_nets=set(c.nets()))
    return c, cfg, sch


@pytest.mark.parametrize("kind", ["nmos", "pmos"])
@pytest.mark.parametrize("horizontal", [False, True])
@pytest.mark.parametrize("reverse_channel", [False, True])
@pytest.mark.parametrize("template_flip", [False, True])
def test_switch_reflection_survives_saved_pin_and_terminal_attribute_readback(
    kind, horizontal, reverse_channel, template_flip
):
    c, cfg, sch = _switch_drawing(kind, horizontal, reverse_channel, template_flip)
    inst = sch.insts["dev_M1"]
    assert inst.pin_map == {r: r for r in inst.sym.pins}
    assert inst.flipH == (reverse_channel if horizontal else False)
    assert inst.flipV == (template_flip if horizontal else template_flip ^ reverse_channel)
    # A horizontal template's gate-side reflection and channel reflection are independent.
    if horizontal:
        assert (inst.pin_xy("g")[1] < inst.pin_xy("d")[1]) == template_flip
    saved = read_drawio(to_drawio(sch), c.name)
    actual, stats = extract(saved)
    assert not stats["unattached_pins"] and not stats["dangling_ends"]
    device, = actual.devices
    source, = c.devices
    assert device.pins == source.pins
    for key in ("ad", "as", "pd", "ps", "nrd", "nrs"):
        assert device.params[key] == source.params[key].text


def test_unused_formal_rails_are_single_isolated_ports_in_merged_realization():
    c = parse_top(
        ".global vdd!\n.subckt top a y vdd vss spare\n"
        "mn y a 0 0 nmos w=1u l=1u\nmp y a vdd! vdd! pmos w=2u l=1u\n.ends top\n",
        "unused_formals", top="top", profile="r3", title=False,
    )
    from n2s.place import place
    cfg = profile("r3").replace(containers="off")
    st = recognize(c, cfg=cfg)
    sch = realize(c, place(c, st, cfg=cfg, time_limit=0.3, seed=0), st, cfg=cfg)
    saved = read_drawio(to_drawio(sch), c.name)
    for net in ("vdd", "vss", "spare"):
        terminals = [i for i in saved.insts.values() if i.net == net and i.role in ("port", "vdd", "gnd")]
        assert len(terminals) == 1
        terminal, = terminals
        assert terminal.role == "port"
        assert not any(terminal.pin_xy("t") in wire.pts for wire in saved.wires)
    assert not any(i.id.startswith("unused_") for i in saved.insts.values())


@pytest.mark.parametrize("kind", ["nmos", "pmos"])
@pytest.mark.parametrize("bulk", ["0", "bnet"])
def test_horizontal_switch_actual_native_keeps_bulk_and_asymmetric_terminal_parameters(kind, bulk, tmp_path):
    from n2s.eda.xschem import renetlist, write_bundle
    from n2s.pipeline import evaluate
    import copy
    import shutil
    if not shutil.which("xschem"):
        pytest.skip("actual xschem is required")
    c, cfg, sch = _switch_drawing(kind, True, True, True, bulk=bulk)
    saved = read_drawio(to_drawio(sch), c.name)
    drawn, _ = extract(saved)
    bundle = write_bundle(saved, drawn, tmp_path / "native")
    actual = renetlist(bundle.parent)
    (tmp_path / "saved.drawio").write_text(to_drawio(saved))
    (tmp_path / "actual-native.sp").write_text(actual.meta["xschem_netlist"])
    device, = actual.devices
    source, = c.devices
    assert device.pins == source.pins
    for key in ("ad", "as", "pd", "ps", "nrd", "nrs"):
        assert device.params[key].value == source.params[key].value
    # Changing only actual glyph geometry leaves old wires on the wrong roles.
    # The source bulk differs from both channel endpoints, so it cannot disappear
    # under D/S symmetry or an implied bulk convention.
    assert evaluate(c, saved, cfg=cfg)["verified"]
    wrong = copy.deepcopy(saved)
    wrong.insts["dev_M1"].flipH = not wrong.insts["dev_M1"].flipH
    assert not evaluate(c, wrong, cfg=cfg)["verified"]


@pytest.mark.parametrize("kind", ["nmos", "pmos"])
def test_four_formal_switch_passes_production_pitch_ladder_and_actual_native(kind, tmp_path):
    import types
    from probe.m3.config import ProbeConfig
    from probe.m3.drawing import draw
    from n2s.eda.xschem import renetlist, write_bundle
    from n2s.pipeline import evaluate
    from n2s.reverify import reverify
    c, cfg, _ = _switch_drawing(kind, True, False, True, bulk="bnet")
    upper = c.devices[0].pins["d" if kind == "nmos" else "s"]
    pl = Placement(row={"M1": 0}, col={"M1": 0}, flipH={"M1": False}, flipV={"M1": True},
                   info={"M1": DevInfo("M1", kind, upper=upper, vertical=False)}, status="LADDER_TEMPLATE")
    ctx = types.SimpleNamespace(c=c, st=recognize(c, cfg=cfg), rm=types.SimpleNamespace(supply=[], ground=["0"]))
    pcfg = ProbeConfig(production=True, gate="verified", glyphs=True, label_port="keep")
    sch, rung, ok, text = draw(ctx, pl, frozenset(), pcfg)
    assert ok and rung == 0 and sch.meta["fallback_kind"] == "wire_routing"
    assert not sch.meta["route_failed_nets"]
    saved = read_drawio(text, c.name)
    assert evaluate(c, saved, cfg=cfg)["verified"]
    checked = reverify(text, source=c)
    assert checked.verified, checked
    drawn, stats = extract(saved)
    assert not stats["unattached_pins"]
    assert {net for net, _, _ in drawn.meta["drawn"].ports} == {"dnet", "phi1", "snet", "bnet"}
    bundle = write_bundle(saved, drawn, tmp_path / "native")
    actual = renetlist(bundle.parent)
    device, = actual.devices
    assert device.pins == c.devices[0].pins
    assert {p.name for p in actual.interface.ports} == {"dnet", "phi1", "snet", "bnet"}
    (tmp_path / "saved.drawio").write_text(text)
    (tmp_path / "actual-native.sp").write_text(actual.meta["xschem_netlist"])


def test_r2_keeps_original_asymmetric_terminal_attribute_storage():
    from n2s.realize import device_attrs
    c, _, _ = _switch_drawing("nmos", False, False, False)
    cfg = profile("r2")
    pl = Placement(row={"M1": 0}, col={"M1": 0}, info={"M1": DevInfo("M1", "nmos", upper="snet")})
    sch = realize(c, pl, recognize(c, cfg=cfg), cfg=cfg)
    inst = sch.insts["dev_M1"]
    assert not inst.flipV and inst.pin_map["d"] == "s"
    assert inst.attrs["n2s_p_ad"] == device_attrs(c.devices[0], c)["n2s_p_ad"] == "2p"
    assert inst.attrs["n2s_p_as"] == "3p"


@pytest.mark.parametrize("profile_name", ["r2", "r3"])
@pytest.mark.parametrize("foreign_escape", [False, True])
def test_port_candidate_checks_foreign_first_step_only_in_r3(profile_name, foreign_escape):
    from n2s.realize import _place_port
    from n2s.route import Terminal
    from n2s.schematic import Schematic
    sch = Schematic(name="port_escape")
    if profile_name == "r3":
        sch.meta["profile"] = "r3"
    avoid = {(12, 10)} if foreign_escape else set()
    inst = _place_port(sch, Terminal("bnet", (15, 10), "U", ("pin", "M1", "b")),
                       "bnet", "L", set(), avoid)
    assert inst is not None
    first_choice_retained = inst.pin_xy("t") == (110, 100)
    assert first_choice_retained == (profile_name == "r2" or not foreign_escape)
