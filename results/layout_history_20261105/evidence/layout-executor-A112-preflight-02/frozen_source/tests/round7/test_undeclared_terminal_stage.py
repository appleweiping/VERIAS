"""A105 uses the actual strict whole deck, without the historical port wrapper."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from n2s.align_inputs import load_prepared
from n2s.intent import _undeclared_terminal_stage, rule_intent
from probe.m3.designer_search import compile_intent
from r4_run_designer import build_arm


ROOT = Path(__file__).resolve().parents[2]
CMP = "cdb_lfa_comparator_not_clocked"


def circuit(cid=CMP):
    case = ROOT / "results/align_review_20261104/cases" / cid / "source"
    meta = json.loads((case / "prepared_metadata.original.json").read_text())
    meta["normalized_path"] = str(case / "normalized.sp")
    return load_prepared(meta)


def arm(c, enabled=False, name="rules+r5+r7"):
    return build_arm({"id": "source-layout-control", "circuit": c}, name,
                     infer_undeclared_terminal_stage=enabled)


def test_strict_whole_deck_reuses_existing_latch_and_split_paths():
    c = circuit()
    before = deepcopy(c)
    assert c.interface.source == "inferred" and c.interface.ports == [] and c.ports == []
    oldctx, _, old, _ = arm(c)
    ctx, cfg, it, _ = arm(c, True)
    assert c == before and ctx.c.interface == c.interface
    assert it.port_roles == old.port_roles and it.port_sides == old.port_sides
    assert old.split_nets == [] and ["S4", "above", "S3"] in old.relations
    assert it.relations == [["S4", "right_of", "S2"], ["S1", "left_of", "S2"],
                            ["S3", "right_of", "S4"]]
    assert sorted(it.axis_groups) == [["S2"], ["S3"], ["S4"]]
    assert it.split_nets == ["Von", "Vop"] and cfg.side_split
    assert ctx._r7_side_stages == [("S4", "S2"), ("S3", "S4")]
    assert ctx._r7_split_far == {n: frozenset(ctx.h.units["S3"].devices) for n in ("Von", "Vop")}
    report = ctx._r7_terminal_stage_report
    assert report["applied"] and report["layout_only"] and report["output"] == "Vout"
    assert set(report["cuts"]) == {"Von", "Vop"}
    assert all(len(report["cuts"][n]) == 7 for n in report["cuts"])
    comp = compile_intent(ctx, it)
    assert comp["report"]["dropped_relations"] == []
    assert comp["report"]["arrangements"] == ["intent_flat"]
    assert not hasattr(oldctx, "_r7_terminal_stage_report")


@pytest.mark.parametrize("cid", [CMP, "cdb_tb_single_ended_ota_testbench_2s_ota"])
def test_explicit_false_has_identical_default_intent_and_context(cid):
    c = circuit(cid)
    ctx, cfg, it, opts = arm(c)
    ctx2, cfg2, it2, opts2 = build_arm({"id": "source-layout-control", "circuit": c},
                                     infer_undeclared_terminal_stage=False)
    assert it.to_json() == it2.to_json() and cfg == cfg2 and opts == opts2
    assert compile_intent(ctx, it)["report"] == compile_intent(ctx2, it2)["report"]
    assert not hasattr(ctx2, "_r7_terminal_stage_report")


@pytest.mark.parametrize("declaration", ["empty", "five", "ota"])
def test_declared_interfaces_keep_legacy_behavior(declaration):
    from n2s.netlist import PortDecl
    c = circuit("cdb_tb_single_ended_ota_testbench_2s_ota" if declaration == "ota" else CMP)
    c.interface.source = "declared"
    if declaration != "ota":
        c.ports = [] if declaration == "empty" else ["Vn", "Von", "Vop", "Vout", "Vp"]
        c.interface.ports = [PortDecl(n, i, source="declared") for i, n in enumerate(c.ports)]
    before = deepcopy(c)
    _, _, old, _ = arm(c)
    ctx, _, new, _ = arm(c, True)
    assert c == before and old.to_json() == new.to_json()
    assert not ctx._r7_terminal_stage_report["applied"]


@pytest.mark.parametrize("mode", ["r4", "latch_off", "split_off", "r2"])
def test_inference_requires_explicit_supported_context(mode):
    c = circuit()
    ctx, _, _, _ = arm(c)
    if mode == "r2":
        ctx.c.dialect = None
    if mode == "latch_off":
        ctx._r7_latchside = False
    if mode == "split_off":
        ctx._r7_sidesplit = False
    convention = "r4" if mode == "r4" else "r5"
    before = deepcopy(ctx.c)
    old = rule_intent(ctx, convention)
    new = rule_intent(ctx, convention, infer_undeclared_terminal_stage=True)
    assert old.to_json() == new.to_json() and ctx.c == before
    assert not ctx._r7_terminal_stage_report["applied"]


def test_neutral_names_and_device_order_preserve_structural_evidence():
    c = circuit()
    rename = {n: f"q{i}" for i, n in enumerate(sorted(c.nets()))}
    devrename = {d.name: f"z{i}" for i, d in enumerate(c.devices)}
    for d in c.devices:
        d.pins = {r: rename[n] for r, n in d.pins.items()}
        d.name = devrename[d.name]
    c.devices.reverse()
    c.interface.rails = {}
    c.globals = []
    before = deepcopy(c)
    ctx, _, it, _ = arm(c, True)
    assert c == before
    report = ctx._r7_terminal_stage_report
    assert report["applied"] and report["output"] == rename["Vout"]
    assert set(it.split_nets) == {rename["Von"], rename["Vop"]}
    assert report["output_devices"] == {"nmos": devrename["M16"], "pmos": devrename["M17"]}


@pytest.mark.parametrize("change", ["second_output", "feedback", "same_polarity", "swapped_ds",
                                    "ambiguous_rail", "output_rail", "passive", "unknown",
                                    "extra_link", "extra_passive_link", "broken_latch", "broken_mirror"])
def test_complete_incidence_ambiguities_decline_without_source_changes(change):
    from n2s.netlist import Device
    ctx, _, _, _ = arm(circuit())
    c, by = ctx.c, ctx.by
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    if change == "second_output":
        for original in ("M16", "M17"):
            d = deepcopy(by[original]); d.name += "copy"; d.pins["d"] = "second"
            c.devices.append(d)
    elif change == "feedback":
        by["M0"].pins["g"] = "Vout"
    elif change == "same_polarity":
        by["M17"].kind = "nmos"
    elif change == "swapped_ds":
        d = by["M16"]; d.pins["d"], d.pins["s"] = d.pins["s"], d.pins["d"]
    elif change == "ambiguous_rail":
        ctx.rm.supply = frozenset(set(ctx.rm.supply) | {"cgnd"})
    elif change == "output_rail":
        rails.add("Vout")
    elif change in ("passive", "unknown"):
        c.devices.append(Device("extra", "cap" if change == "passive" else "subckt",
                                {"p": "Vout", "n": "cgnd"}))
    elif change == "extra_link":
        by["M18"].pins["g"] = "net5"
    elif change == "extra_passive_link":
        c.devices.append(Device("extra", "cap", {"p": "net13", "n": "net5"}))
    elif change == "broken_latch":
        by["M10"].pins["g"] = "net44"
        by["M8"].pins["g"] = "net44"
    else:
        by["M3"].pins["g"] = "net44"
    before = deepcopy(c)
    report = {}
    assert _undeclared_terminal_stage(ctx, rails, report) is None
    assert report["decline_reason"] and c == before
