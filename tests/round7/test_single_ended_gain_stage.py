"""A106 uses the actual declared OTA and preserves the source and old conventions."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from n2s.align_inputs import load_prepared
from n2s.intent import _single_ended_gain_stage, rule_intent
from probe.m3.designer_search import compile_intent
from r4_run_designer import build_arm


ROOT = Path(__file__).resolve().parents[2]
OTA = "cdb_tb_single_ended_ota_testbench_2s_ota"


def circuit(cid=OTA):
    source = ROOT / "results/align_review_20261104/cases" / cid / "source"
    meta = json.loads((source / "prepared_metadata.original.json").read_text())
    meta["normalized_path"] = str(source / "normalized.sp")
    return load_prepared(meta)


def arm(c, enabled=False, name="rules+r5+r7", **kwargs):
    return build_arm({"id": "source-gain-stage-control", "circuit": c}, name,
                     single_ended_gain_stage=enabled, **kwargs)


def test_real_declared_source_adds_only_supported_stage_convention():
    c = circuit(); before = deepcopy(c)
    oldctx, _, old, _ = arm(c)
    ctx, _, it, _ = arm(c, True)
    assert c == before and [p.name for p in c.interface.ports] == ["vp", "vn", "vout", "vdd", "vss", "ibias"]
    report = ctx._r7_gain_stage_report
    assert report["applied"] and report["layout_only"]
    assert (report["gain"], report["load"], report["reference"]) == ("m7", "m6", "m4")
    assert report["compensation"]["intermediate"] == "net2"
    assert [d["device"] for d in report["compensation"]["devices"]] == ["c0", "r0"]
    assert it.relations == old.relations + [["S1", "right_of", "S2"]]
    assert it.axis_groups == old.axis_groups + [["S1"]]
    assert ctx._r7_side_stages == [("S1", "S2")] and not hasattr(oldctx, "_r7_side_stages")
    assert it.groups == old.groups and it.pairs == old.pairs
    assert it.port_roles == old.port_roles and it.port_sides == old.port_sides
    assert it.split_nets == old.split_nets and it.label_nets == old.label_nets
    assert ctx.h.stage_of["r0"] == "S1" and "c0" not in ctx.h.stage_of
    comp = compile_intent(ctx, it)
    assert comp["report"]["dropped_relations"] == []
    assert comp["report"]["arrangements"] == ["intent_flat"]


@pytest.mark.parametrize("cid", [OTA, "cdb_lfa_comparator_not_clocked",
                                    "cdb_tb_single_ended_ota_testbench_5t_ota",
                                    "cdb_wl_double_tail_sense_amplifier"])
def test_default_false_and_other_actual_sources_are_unchanged(cid):
    c = circuit(cid); before = deepcopy(c)
    ctx, cfg, old, opts = arm(c)
    ctx2, cfg2, explicit, opts2 = arm(c, False)
    assert old.to_json() == explicit.to_json() and cfg == cfg2 and opts == opts2
    assert not hasattr(ctx2, "_r7_gain_stage_report")
    if cid != OTA:
        newctx, _, new, _ = arm(c, True)
        assert new.to_json() == old.to_json() and not newctx._r7_gain_stage_report["applied"]
    assert c == before


def test_a105_inferred_comparator_path_is_unchanged_when_both_options_requested():
    c = circuit("cdb_lfa_comparator_not_clocked")
    _, _, old, _ = arm(c, infer_undeclared_terminal_stage=True)
    ctx, _, new, _ = arm(c, True, infer_undeclared_terminal_stage=True)
    assert old.to_json() == new.to_json() and ctx._r7_terminal_stage_report["applied"]
    assert not ctx._r7_gain_stage_report["applied"]


@pytest.mark.parametrize("mode", ["r4", "r2", "inferred", "inverter", "multiout"])
def test_unsupported_boundaries_decline(mode):
    ctx, _, _, _ = arm(circuit())
    if mode == "r2":
        ctx.c.dialect = None
    elif mode == "inferred":
        ctx.c.interface.source = "inferred"
    elif mode == "inverter":
        ctx.by["m7"].pins["g"] = "ibias"
    elif mode == "multiout":
        from n2s.netlist import PortDecl
        ctx.c.interface.ports.append(PortDecl("out2", 6, source="declared"))
        ctx.c.ports.append("out2")
    conv = "r4" if mode == "r4" else "r5"
    old = rule_intent(ctx, conv)
    before = deepcopy(ctx.c)
    new = rule_intent(ctx, conv, single_ended_gain_stage=True)
    assert old.to_json() == new.to_json() and ctx.c == before
    assert not ctx._r7_gain_stage_report["applied"]


@pytest.mark.parametrize("change", ["diode", "branch", "reader", "ambiguous_gain", "same_gate",
                                    "extra_link", "unknown_link", "bulk", "wrong_rc_endpoint"])
def test_complete_incidences_decline_ambiguities_without_source_edits(change):
    from n2s.netlist import Device
    ctx, _, it, _ = arm(circuit())
    by, c = ctx.by, ctx.c
    if change == "diode":
        by["m4"].pins["g"] = "bad"
    elif change == "branch":
        c.devices.append(Device("extra", "res", {"p": "net2", "n": "vss"}))
    elif change == "reader":
        by["m0"].pins["g"] = "vout"
    elif change == "ambiguous_gain":
        d = deepcopy(by["m4"]); d.name = "other_reference"; d.pins["d"] = d.pins["g"] = "net3"
        d.kind = "pmos"; d.pins["s"] = d.pins["b"] = "vdd"; c.devices.append(d)
    elif change == "same_gate":
        by["m7"].pins["g"] = "ibias"
    elif change in ("extra_link", "unknown_link"):
        c.devices.append(Device("extra", "cap" if change == "extra_link" else "subckt",
                                {"p": "net1", "n": "net2"}))
    elif change == "bulk":
        by["m6"].pins["b"] = "net1"
    else:
        by["r0"].pins["n"] = "vss"
    before = deepcopy(c); report = {}
    assert _single_ended_gain_stage(ctx, it.port_roles, set(ctx.rm.supply) | set(ctx.rm.ground), report) is None
    assert report["decline_reason"] and c == before


def test_internal_names_order_and_passive_orientation_preserve_recognition():
    c = circuit(); formal = {p.name for p in c.interface.ports}
    rename = {n: f"internal_{i}" for i, n in enumerate(sorted(set(c.nets()) - formal))}
    devices = {d.name: f"device_{i}" for i, d in enumerate(c.devices)}
    for d in c.devices:
        d.pins = {r: rename.get(n, n) for r, n in d.pins.items()}
        if d.kind in ("cap", "res"):
            d.pins["p"], d.pins["n"] = d.pins["n"], d.pins["p"]
        d.name = devices[d.name]
    c.devices.reverse(); before = deepcopy(c)
    ctx, _, _, _ = arm(c, True)
    report = ctx._r7_gain_stage_report
    assert report["applied"] and report["gain"] == devices["m7"]
    assert report["driver_node"] == rename["net3"] and c == before
