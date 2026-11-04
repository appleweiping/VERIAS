"""Explicit source alias interpretation changes only drawn network identity."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
import os
import shutil

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract, extract_drawn
from n2s.netlist import parse_netlist, parse_top
from n2s.pipeline import evaluate, generate
from n2s.realize import _netlabel_symbol
from n2s.reverify import reverify
from n2s.schematic import Inst, Schematic, Wire


FLAT_SOURCE = "R1 vin vout 1k\nR2 vout gnd 2k\nC1 vout 0 1p\n"
# An explicit diagnostic bench scope over this exact literal body. The source
# Circuit below remains the parsed whole deck; no formal interface is inferred.
DECK = ".subckt alias_divider vin vout\n" + FLAT_SOURCE + ".ends alias_divider\n.end\n"
XSCHEM = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
NGSPICE = os.environ.get("N2S_NGSPICE") or shutil.which("ngspice")


@pytest.fixture(scope="module", params=("flat", "declared"))
def mixed_case(request):
    if request.param == "flat":
        source = parse_netlist(FLAT_SOURCE, "source_alias_divider", profile="r3", dialect="ngspice", title=False)
    else:
        source = parse_top(DECK, "source_alias_divider", top="alias_divider", profile="r3",
                           dialect="ngspice", title=False)
    assert source.interface.aliases == {"gnd": "0"}
    drawing, _, _ = generate(source, cfg=profile("r3"), seed=0, time_limit=0.3)
    ground = next(i for i in drawing.insts.values() if i.role == "gnd")
    point = ground.pin_xy("t")
    symbol = _netlabel_symbol("gnd")
    drawing.insts[ground.id] = Inst(ground.id, symbol, point[0], point[1] - symbol.h,
                                    role="netlabel", label="gnd", net="gnd")
    for wire in drawing.wires:
        if point in wire.pts:
            wire.net = "gnd"
    return source, drawing, ground.id, point


def saved_scene(drawing):
    return read_drawio(to_drawio(drawing), scene=True)


def label_scene(*names, dialect="spice"):
    drawing = Schematic("names", header={"n2s_version": "3", "n2s_dialect": dialect})
    for index, name in enumerate(names):
        symbol = _netlabel_symbol(name)
        drawing.add(Inst(f"label{index}", symbol, index * 200, 0,
                         role="netlabel", label=name, net=name))
    return drawing


def test_source_established_alias_fixes_full_saved_pipeline_and_reverify(mixed_case):
    source, drawing, _, _ = mixed_case
    before = dict(source.interface.aliases)
    saved = saved_scene(drawing)
    actual, stats = extract(saved, naming="r3", ir="canon", net_aliases=source.interface.aliases,
                            net_alias_dialect=source.dialect)
    assert {d.name: d.pins for d in actual.devices} == {d.name: d.pins for d in source.devices}
    assert not any(i.severity == "error" for i in actual.meta["issues"])
    assert actual.meta["net_alias_context"] == {"aliases": {"gnd": "0"}, "dialect": "ngspice"}
    assert "gnd" in actual.meta["drawn"].nets["0"].display
    assert not stats["dangling_ends"] and not stats["unattached_pins"]
    assert evaluate(source, saved, via_drawio=False, cfg=profile("r3"))["verified"]
    assert reverify(to_drawio(drawing), source=source).verified
    assert source.interface.aliases == before


def test_no_source_context_does_not_guess_ground_alias(mixed_case):
    source, drawing, _, _ = mixed_case
    actual, _ = extract(saved_scene(drawing), naming="r3", ir="canon")
    assert {"0", "gnd"} <= set(actual.nets())
    from n2s.graph import verify
    assert not verify(source, actual).verified
    assert "net_alias_context" not in actual.meta


@pytest.mark.parametrize("wrong", ("vout", "vss", "agnd"))
def test_source_alias_cannot_repair_changed_existing_or_distinct_net(mixed_case, wrong):
    source, original, ident, _ = mixed_case
    drawing = deepcopy(original)
    drawing.insts[ident].label = drawing.insts[ident].net = wrong
    assert not reverify(to_drawio(drawing), source=source).verified
    assert not evaluate(source, saved_scene(drawing), via_drawio=False, cfg=profile("r3"))["verified"]


def test_real_disconnection_is_not_joined_by_alias_context(mixed_case):
    source, original, _, point = mixed_case
    drawing = deepcopy(original)
    drawing.wires = [wire for wire in drawing.wires if point not in wire.pts]
    assert not reverify(to_drawio(drawing), source=source).verified
    actual, _ = extract(saved_scene(drawing), naming="r3", ir="canon",
                        net_aliases=source.interface.aliases, net_alias_dialect=source.dialect)
    assert any(i.code == "UnattachedPin" for i in actual.meta["issues"])


def test_hidden_alias_hints_never_union_disconnected_physical_components():
    drawing = Schematic("disconnected")
    drawing.wires = [Wire("gnd", [(0, 0), (20, 0)]), Wire("0", [(100, 0), (120, 0)])]
    actual = extract_drawn(drawing, net_aliases={"gnd": "0"})
    assert len(actual.nets) == 2
    assert any(i.code == "NetNameSplit" for i in actual.issues)


def test_alias_chains_self_maps_and_identical_folded_resolutions():
    aliases = {"GND": "zero_alias", "gnd": "0", "zero_alias": "0", "0": "0"}
    before = dict(aliases)
    actual = extract_drawn(label_scene("GND", "0"), net_aliases=aliases)
    assert list(actual.nets) == ["0"]
    assert actual.nets["0"].display == {"GND", "0"}
    assert actual.ports == []  # An ordinary zero label never becomes a formal port.
    assert aliases == before


@pytest.mark.parametrize("aliases", [
    {"gnd": "other", "other": "gnd"},
    {"GND": "0", "gnd": "vss"},
    {"": "0"}, {"gnd": ""}, {"gnd ": "0"}, {"gnd": "two names"},
    {"gnd": "name=bad"}, {"gnd": "0;comment"}, {"gnd": 0}, [],
])
def test_invalid_or_conflicting_context_fails_closed(aliases):
    with pytest.raises(ValueError):
        extract_drawn(label_scene("gnd", "0"), net_aliases=aliases)


def test_source_net_dialect_preserves_spectre_case_despite_foreign_header_default():
    actual = extract_drawn(label_scene("gnd", "GND", "0"), net_aliases={"gnd": "0"},
                           net_alias_dialect="spectre")
    assert set(actual.nets) == {"0", "GND"}
    assert actual.nets["0"].display == {"gnd", "0"}
    without = extract_drawn(label_scene("gnd", "GND", "0", dialect="spectre"))
    assert set(without.nets) == {"gnd", "GND", "0"}


def test_nonaliased_names_and_distinct_ground_domains_keep_original_identity():
    actual = extract_drawn(label_scene("gnd", "0", "vss", "agnd", "UnchangedName"),
                           net_aliases={"gnd": "0"})
    assert set(actual.nets) == {"0", "vss", "agnd", "UnchangedName"}


def test_default_empty_context_and_frozen_r2_results_are_unchanged(mixed_case):
    _, drawing, _, _ = mixed_case
    saved = saved_scene(drawing)
    default = extract_drawn(saved)
    empty = extract_drawn(saved, net_aliases={}, net_alias_dialect="spectre")
    assert asdict(default) == asdict(empty)
    a, astats = extract(saved, naming="r3", ir="canon")
    b, bstats = extract(saved, naming="r3", ir="canon", net_aliases={}, net_alias_dialect="spectre")
    assert repr(a) == repr(b) and astats == bstats and a.meta.keys() == b.meta.keys()
    a2, stats2 = extract(saved, naming="r2")
    b2, other2 = extract(saved, naming="r2", net_aliases={"gnd": "0"})
    assert repr(a2) == repr(b2) and stats2 == other2


def test_alias_context_does_not_rename_device_model_or_parameter_identifiers():
    source = parse_netlist(".model gnd nmos\n.param gnd=3\n"
                           "gnd (drain gate 0 0) gnd w=2u l=1u\n",
                           "identifiers", profile="r3", dialect="spectre", title=False)
    drawing, _, _ = generate(source, cfg=profile("r3"), seed=0, time_limit=0.3)
    actual, _ = extract(drawing, naming="r3", ir="canon", net_aliases={"gnd": "0"},
                        net_alias_dialect="spectre")
    assert actual.devices[0].name == "gnd"
    assert actual.devices[0].model.text == "gnd"
    assert "gnd" in actual.params and "gnd" in actual.models


def test_stored_bulk_net_hint_uses_only_the_explicit_net_alias_context():
    source = parse_netlist("M1 drain gate 0 gnd nmos w=2u l=1u\n", "bulk_alias",
                           profile="r3", dialect="ngspice", title=False)
    assert source.interface.aliases == {"gnd": "0"}
    drawing, _, _ = generate(source, cfg=profile("r3"), seed=0, time_limit=0.3)
    device = next(i for i in drawing.insts.values() if i.role == "device")
    assert "n2s_bulk" in device.attrs
    device.attrs["n2s_bulk"] = "gnd"
    without = extract_drawn(drawing)
    assert any(i.code.startswith("Hidden") and "bulk" in i.detail for i in without.issues)
    actual = extract_drawn(drawing, net_aliases=source.interface.aliases,
                           net_alias_dialect=source.dialect)
    assert not any(i.code.startswith("Hidden") and "bulk" in i.detail for i in actual.issues)
    assert actual.devices[0].pins["b"] == "0"


def test_declared_interface_and_flatten_keep_only_existing_parser_alias_context():
    from n2s.netlist import _declared_interface, _flatten_r3, _holder_for
    deck = parse_netlist(DECK, "parser_context", profile="r3", dialect="ngspice", title=False)
    assert deck.interface.aliases == {"gnd": "0"}
    inherited = _declared_interface(["vin", "vout"], deck, {}, "ngspice")
    assert inherited.aliases == deck.interface.aliases and inherited.aliases is not deck.interface.aliases
    holder = _holder_for(deck, deck.subckts["alias_divider"], "selected_context")
    assert holder.ports and not holder.interface.ports  # Exercise the flatten reconstruction branch.
    actual = _flatten_r3(holder)
    assert actual.interface.aliases == {"gnd": "0"}
    assert actual.interface.aliases is not deck.interface.aliases
    actual.interface.aliases["additional"] = "0"
    assert "additional" not in deck.interface.aliases
    empty = parse_top(DECK.replace(" gnd ", " 0 "), "empty", top="alias_divider", profile="r3",
                      dialect="ngspice", title=False)
    assert empty.interface.aliases == {}


@pytest.mark.parametrize("source_alias", (False, True))
def test_name_bound_uses_each_actual_parser_alias_map_without_mutating_fields(source_alias):
    from n2s.eda.xschem import parse_xschem_netlist
    from scripts.r4_native_lvs import name_bound

    body = FLAT_SOURCE if source_alias else FLAT_SOURCE.replace(" gnd ", " 0 ")
    source = parse_netlist(body, "source", profile="r3", dialect="ngspice", title=False)
    native = ".subckt actual vin vout\n" + FLAT_SOURCE + ".ends actual\n"
    actual = parse_xschem_netlist(native)
    assert source.interface.aliases == ({"gnd": "0"} if source_alias else {})
    assert actual.interface.aliases == {"gnd": "0"}
    before = repr(source), repr(actual)
    assert name_bound(source, native, actual_interface=actual.interface)["ok"]
    assert name_bound(source, native)["ok"]  # Standalone caller parses only actual text.
    assert (repr(source), repr(actual)) == before
    wrong = native.replace("R2 vout gnd", "R2 vout vout")
    assert not name_bound(source, wrong)["ok"]


def test_name_bound_empty_context_keeps_legacy_result_and_formal_port_checks():
    from n2s.eda.xschem import parse_xschem_netlist
    from scripts.r4_native_lvs import name_bound

    source_deck = DECK.replace(" gnd ", " 0 ")
    source = parse_top(source_deck, "source", top="alias_divider", profile="r3", title=False)
    native = source_deck.replace("alias_divider", "actual")
    actual = parse_xschem_netlist(native)
    assert source.interface.aliases == actual.interface.aliases == {}
    expected = {"ok": True, "issues": [], "n_devices": 3,
                "unresolved_params": 0, "n_named_in_xschem": 3}
    assert name_bound(source, native, actual_interface=actual.interface) == expected
    assert name_bound(source, native) == expected
    missing = native.replace(".subckt actual vin vout", ".subckt actual vin")
    assert name_bound(source, missing)["issues"] == ["port vout is not a pin of the drawn cell"]


def test_name_bound_legacy_fallback_does_not_infer_aliases(monkeypatch):
    from n2s.eda import xschem
    from scripts.r4_native_lvs import name_bound

    source = parse_netlist(FLAT_SOURCE, "source", profile="r3", dialect="ngspice", title=False)
    native = ".subckt actual vin vout\n" + FLAT_SOURCE + ".ends actual\n"

    def unavailable(*args, **kwargs):
        raise NotImplementedError("unsupported native reader grammar")

    monkeypatch.setattr(xschem, "parse_xschem_netlist", unavailable)
    # No actual parser context exists: gnd/0 stay distinct rather than using the source map on both sides.
    assert not name_bound(source, native)["ok"]
    literal = native.replace(" gnd ", " 0 ")
    assert name_bound(source, literal)["ok"]


def test_name_bound_aliases_do_not_supply_a_missing_literal_formal_port():
    from scripts.r4_native_lvs import name_bound

    deck = DECK.replace("vin vout\n", "vin vout 0\n", 1)
    source = parse_top(deck, "source", top="alias_divider", profile="r3",
                       dialect="ngspice", title=False)
    native = deck.replace(".subckt alias_divider vin vout 0", ".subckt alias_divider vin vout gnd")
    result = name_bound(source, native)
    assert result["issues"] == ["port 0 is not a pin of the drawn cell"]


@pytest.mark.parametrize("side", ("source", "actual"))
def test_name_bound_rejects_invalid_alias_context_instead_of_ignoring_it(side):
    from n2s.eda.xschem import parse_xschem_netlist
    from scripts.r4_native_lvs import name_bound

    source = parse_netlist(FLAT_SOURCE, "source", profile="r3", dialect="ngspice", title=False)
    native = ".subckt actual vin vout\n" + FLAT_SOURCE + ".ends actual\n"
    actual = parse_xschem_netlist(native)
    circuit = source if side == "source" else actual
    circuit.interface.aliases = {"gnd": "0", "0": "gnd"}
    with pytest.raises(ValueError, match="cyclic"):
        name_bound(source, native, actual_interface=actual.interface)


@pytest.mark.skipif(not (XSCHEM and NGSPICE), reason="actual xschem/ngspice are required")
def test_actual_native_and_numeric_mixed_alias_drawing(mixed_case, tmp_path):
    from scripts import verify_align_ngspice as H
    source, drawing, _, _ = mixed_case
    path = tmp_path / "gnd_alias.drawio"
    path.write_text(to_drawio(drawing))
    bench = H.Testbench(
        label="Explicit parser-established gnd/0 RC alias fixture",
        body="Vdrive vin 0 DC 1.8 AC 1 PULSE(1.8 0 10n 1n 1n 30n 60n)\nXdut vin vout {dut}",
        models="* Explicit RC-only fixture; no semiconductor models required",
        analyses=("op", "ac", "tran"), scope="diagnostic_generic")
    report = H.verify_saved_drawing(source, path, source_deck=DECK, top="alias_divider",
                                    out_dir=tmp_path / "native", testbench=bench)
    for field in ("drawing", "native", "legacy_graph", "structure", "pin_fidelity", "name_bound"):
        assert report[field]["status"] == "passed", (field, report[field])
    if source.interface.source == "inferred":
        assert report["ports"]["status"] == "not_declared"
        assert report["inferred_native_boundary"]["status"] == "passed"
    else:
        assert report["ports"]["status"] == "passed"
    assert H.required_structural_checks_passed(report), report
    assert report["simulation"]["status"] == "passed", report["simulation"]
    assert report["simulation"]["comparison"]["compared"] > 0
    wrong = deepcopy(drawing)
    ident = mixed_case[2]
    wrong.insts[ident].label = wrong.insts[ident].net = "vout"
    bad_path = tmp_path / "wrong_existing_rail.drawio"
    bad_path.write_text(to_drawio(wrong))
    rejected = H.verify_saved_drawing(source, bad_path, source_deck=DECK, top="alias_divider",
                                      out_dir=tmp_path / "wrong_native", testbench=bench)
    assert rejected["drawing"]["status"] == "failed"
    assert rejected["pin_fidelity"]["status"] == "failed"
    assert rejected["name_bound"]["status"] == "failed"
    assert not H.required_structural_checks_passed(rejected), rejected
    assert rejected["simulation"]["status"] == "failed"
    assert rejected["simulation"]["comparison"]["agree"] is False
