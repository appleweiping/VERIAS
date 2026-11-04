"""Strict binding agrees with actual glyph/label semantics for a resolved global net."""
from __future__ import annotations

import os
import shutil

import pytest

from n2s.binding import VerifyPolicy, verify_file
from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.netlist import Interface, parse_netlist, parse_top
from n2s.pipeline import evaluate, generate
from n2s.realize import _netlabel_symbol
from n2s.reverify import _components, reverify
from n2s.schematic import Inst, Schematic
from n2s.symbols import LIB, Symbol


DECK = ".subckt divider vin vout\nR1 vin vout 1k\nR2 vout 0 2k\nC1 vout 0 1p\n.ends divider\n.end\n"
XSCHEM = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
NGSPICE = os.environ.get("N2S_NGSPICE") or shutil.which("ngspice")


def mixed_divider():
    c = parse_top(DECK, "mixed_zero_divider", top="divider", profile="r3", title=False)
    sch, _, _ = generate(c, cfg=profile("r3"), seed=0, time_limit=0.3)
    grounds = [i for i in sch.insts.values() if i.role == "gnd"]
    assert len(grounds) == 2 and all(not i.label for i in grounds)
    first, second = grounds
    point = first.pin_xy("t")
    assert point != second.pin_xy("t")  # Physically separate branches share global node 0 by visible convention.
    sym = _netlabel_symbol("0")
    sch.insts[first.id] = Inst(first.id, sym, point[0], point[1] - sym.h,
                               role="netlabel", net="0", label="0")
    return c, sch, first.id


@pytest.mark.parametrize("path", ("fast", "vf2"))
def test_blank_ground_and_explicit_zero_label_bind_as_one_actual_net(path):
    c, sch, _ = mixed_divider()
    saved = read_drawio(to_drawio(sch), c.name)
    report = verify_file(c, saved, VerifyPolicy(force_path=path))
    assert report.sound and report.verified
    actual, stats = extract(saved, c.name)
    assert not stats["unattached_pins"] and not stats["dangling_ends"]
    assert {d.name: d.pins for d in actual.devices} == {d.name: d.pins for d in c.devices}
    assert evaluate(c, saved, cfg=profile("r3"))["verified"]
    assert reverify(to_drawio(saved), source=c).verified


def test_frozen_single_ground_comparison_retains_its_original_separate_components():
    c, sch, _ = mixed_divider()
    assert not verify_file(c, read_drawio(to_drawio(sch)),
                           VerifyPolicy(ground_glyph="single_ground")).sound


@pytest.mark.parametrize("name", ("wrong_ground", "vout"))
def test_wrong_explicit_label_cannot_be_treated_as_the_resolved_ground(name):
    c, sch, ident = mixed_divider()
    sch.insts[ident].label = sch.insts[ident].net = name
    report = verify_file(c, read_drawio(to_drawio(sch)), VerifyPolicy())
    assert not report.sound
    assert any(i.code in ("UnknownName", "NoCorrespondence", "AliasConflict") for i in report.issues)
    assert not reverify(to_drawio(sch), source=c).verified


def test_unresolved_supply_glyph_does_not_merge_with_explicit_zero():
    c, sch, _ = mixed_divider()
    rail = next(i for i in sch.insts.values() if i.role == "gnd")
    point = rail.pin_xy("t")
    sch.insts[rail.id] = Inst(rail.id, LIB["vdd"], point[0] - 10, point[1] - 20,
                              role="vdd", label="", net="")
    report = verify_file(c, read_drawio(to_drawio(sch)))
    assert not report.sound and any(i.code == "TextlessSupplyGlyph" for i in report.issues)
    assert not reverify(to_drawio(sch), source=c).verified


def test_zero_vss_and_agnd_remain_distinct_and_a_wrong_short_is_rejected():
    deck = (".subckt domains vin out vss agnd\nR1 vin out 1k\nR2 out 0 2k\n"
            "C1 out vss 1p\nR3 out agnd 3k\n.ends domains\n.end\n")
    c = parse_top(deck, "ground_domains", top="domains", profile="r3", title=False)
    sch, _, _ = generate(c, cfg=profile("r3"), seed=0, time_limit=0.3)
    saved = read_drawio(to_drawio(sch), c.name)
    assert verify_file(c, saved).sound
    actual, _ = extract(saved, c.name)
    assert {d.name: d.pins for d in actual.devices} == {d.name: d.pins for d in c.devices}
    vss = next(i for i in saved.insts.values() if i.role == "gnd" and i.label == "vss")
    vss.label = vss.net = "0"
    assert not verify_file(c, saved).sound
    assert not reverify(to_drawio(saved), source=c).verified


def test_deleted_explicit_zero_label_remains_a_real_missing_connection():
    c, sch, ident = mixed_divider()
    del sch.insts[ident]
    assert not verify_file(c, read_drawio(to_drawio(sch))).sound
    assert not reverify(to_drawio(sch), source=c).verified


@pytest.mark.parametrize("declared,shown", ((True, True), (True, False), (False, True)))
def test_nonzero_ground_alias_requires_both_declared_meaning_and_actual_alias_cell(declared, shown):
    deck = ".global VSS\n" + DECK.replace(" 0 ", " VSS ")
    c = parse_top(deck, "declared_ground", top="divider", profile="r3", title=False)
    c.interface.ground_alias = "VSS" if declared else None
    sch, _, _ = generate(c, cfg=profile("r3"), seed=0, time_limit=0.3)
    grounds = [i for i in sch.insts.values() if i.role == "gnd"]
    assert len(grounds) == 2
    blank, named = grounds
    blank.label = ""
    for ident in [i.id for i in sch.insts.values() if i.role == "alias"]:
        del sch.insts[ident]
    point = named.pin_xy("t")
    sym = _netlabel_symbol("VSS")
    sch.insts[named.id] = Inst(named.id, sym, point[0], point[1] - sym.h,
                               role="netlabel", net="VSS", label="VSS")
    if shown:
        sch.add(Inst("shown_ground_alias", Symbol("text", 120, 20, {}, []), -300, -100,
                     role="alias", label="ground = VSS"))
    saved = read_drawio(to_drawio(sch), c.name)
    expected = declared and shown
    assert verify_file(c, saved).sound == expected
    uf, _ = _components(saved, c.interface)
    assert (uf.find(("pin", blank.id, "t")) == uf.find(("pin", named.id, "t"))) == expected
    assert reverify(to_drawio(saved), source=c).verified == expected


def test_lint_name_and_wire_identity_use_the_frontend_registered_ground_alias():
    c = parse_netlist("* actual SPICE parser ground alias\nR1 vin vout 1k\n"
                      "R2 vout gnd 2k\nC1 vout 0 1p\n.end\n",
                      "parser_alias", profile="r3", dialect="ngspice")
    assert c.interface.aliases == {"gnd": "0"}
    sch, _, _ = generate(c, cfg=profile("r3"), seed=0, time_limit=0.3)
    ground = next(i for i in sch.insts.values() if i.role == "gnd")
    point = ground.pin_xy("t")
    sym = _netlabel_symbol("gnd")
    sch.insts[ground.id] = Inst(ground.id, sym, point[0], point[1] - sym.h,
                                role="netlabel", net="gnd", label="gnd")
    for wire in sch.wires:
        if point in wire.pts:
            wire.net = "gnd"
    saved = read_drawio(to_drawio(sch), c.name)
    assert verify_file(c, saved).sound
    report = reverify(to_drawio(saved), source=c)
    assert not any(i.code in ("LabelConflict", "NetNameConflict") for i in report.issues), report.issues


def test_component_name_keys_preserve_spectre_case_identity():
    sch = Schematic("case_identity")
    sym = _netlabel_symbol("A")
    sch.add(Inst("upper", sym, 0, 0, role="netlabel", net="A", label="A"))
    sch.add(Inst("lower", sym, 100, 0, role="netlabel", net="a", label="a"))
    uf, _ = _components(sch, Interface(dialect="spectre"))
    assert uf.find(("pin", "upper", "t")) != uf.find(("pin", "lower", "t"))
    uf, _ = _components(sch, Interface(dialect="spice"))
    assert uf.find(("pin", "upper", "t")) == uf.find(("pin", "lower", "t"))


@pytest.mark.skipif(not (XSCHEM and NGSPICE), reason="actual xschem and ngspice required")
def test_actual_native_and_numerical_divider_agreement_with_mixed_ground_names(tmp_path):
    from scripts import verify_align_ngspice as H

    c, sch, label_id = mixed_divider()
    path = tmp_path / "mixed_zero.drawio"
    path.write_text(to_drawio(sch))
    bench = H.Testbench(
        label="Explicit RC-only mixed-ground diagnostic; no PDK claim",
        body="Vdrive vin 0 DC 1.8 AC 1 PULSE(1.8 0 10n 1n 1n 30n 60n)\nXdut vin vout {dut}",
        models="* Explicit resistor/capacitor fixture; no semiconductor model needed",
        analyses=("op", "ac", "tran"), scope="diagnostic_generic")
    report = H.verify_saved_drawing(c, path, source_deck=DECK, top="divider",
                                    out_dir=tmp_path / "native", testbench=bench)
    for field in ("drawing", "native", "structure", "pin_fidelity", "ports"):
        assert report[field]["status"] == "passed", (field, report[field])
    assert report["simulation"]["status"] == "passed", report["simulation"]
    assert report["simulation"]["comparison"]["compared"] > 0
    # A visible edit that shorts one ground branch onto vout must change the
    # actual native circuit/numbers; the source is not used to repair its pins.
    sch.insts[label_id].label = sch.insts[label_id].net = "vout"
    wrong = tmp_path / "wrong_zero.drawio"
    wrong.write_text(to_drawio(sch))
    rejected = H.verify_saved_drawing(c, wrong, source_deck=DECK, top="divider",
                                      out_dir=tmp_path / "wrong_native", testbench=bench)
    assert rejected["drawing"]["status"] == "failed"
    assert rejected["pin_fidelity"]["status"] == "failed"
    assert rejected["simulation"]["status"] == "failed", rejected["simulation"]
    assert rejected["simulation"]["comparison"]["agree"] is False
