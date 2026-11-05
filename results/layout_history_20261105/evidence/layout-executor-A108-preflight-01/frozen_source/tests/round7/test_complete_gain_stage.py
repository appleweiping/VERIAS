"""A108 regression controls use the already exposed A106 dual, never a new blind claim."""
from copy import deepcopy
import hashlib
from pathlib import Path

import pytest

from n2s.intent import complete_gain_stage_keep
from n2s.netlist import Device, parse_top
from probe.m3.designer_search import compile_intent
from r4_run_designer import build_arm
from test_single_ended_gain_stage import OTA, circuit


SOURCE = Path(__file__).parent / "fixtures/a108_exposed_dual.cir"


def dual():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == "21d476393e714ea96ed8cdfde82c2977aadfd053809e8399ccc7293d5b0af4d0"
    return parse_top(SOURCE.read_text(), name="independent_dual", top="independent_dual",
                     profile="r3", dialect="spice")


def arm(c, preserve=False, gain=True, name="rules+r5+r7"):
    return build_arm({"id": "exposed-gain-stage-control", "circuit": c}, name,
                     single_ended_gain_stage=gain, preserve_complete_gain_stage=preserve)


def test_existing_raw_complete_output_is_preserved_before_z_and_intent():
    c = dual(); before = deepcopy(c)
    oldctx, _, old, _ = arm(c)
    ctx, _, it, _ = arm(c, True)
    report = ctx._r7_complete_gain_stage_report
    assert c == before and report["applied"]
    assert report["keep_core"] == ["M407", "M408"]
    assert report["raw_output_members"] == ["M407", "M408"]
    assert oldctx.h.stage_of["M401"] == oldctx.h.stage_of["M407"]
    output, driver = ctx.h.stage_of["M407"], ctx.h.stage_of["M401"]
    assert output != driver and set(ctx.h.units[output].devices) == {"M407", "M408"}
    assert set(ctx.h.units[driver].devices) == {"M401", "M402", "M403", "M404", "M405"}
    assert ctx.h.relations == ("C409",)
    assert sorted(d for s in ctx.h.stage_ids for d in ctx.h.units[s].devices) + ["C409"] == sorted(d.name for d in c.devices if d.name != "C409") + ["C409"]
    assert [output, "right_of", driver] in it.relations
    assert (output, driver) in ctx._r7_side_stages and ctx.cache.ctx is ctx
    assert all(s in ctx.h.units for part in ctx.z.ZS.partition for s in part)
    assert it.port_roles == old.port_roles and it.split_nets == old.split_nets == []
    assert compile_intent(ctx, it)["report"]["dropped_relations"] == []


@pytest.mark.parametrize("cid", [OTA, "cdb_lfa_comparator_not_clocked",
                                    "cdb_tb_single_ended_ota_testbench_5t_ota",
                                    "cdb_wl_double_tail_sense_amplifier",
                                    "cdb_lfa_cascode_current_mirror_ota"])
def test_actual_default_and_declined_contexts_keep_h_z_config_and_specs(cid):
    c = circuit(cid); before = deepcopy(c)
    oldctx, oldcfg, old, oldopts = arm(c)
    explicitctx, explicitcfg, explicit, explicitopts = arm(c, False)
    ctx, cfg, it, opts = arm(c, True)
    assert c == before and oldctx.h == explicitctx.h == ctx.h
    assert oldctx.z == explicitctx.z == ctx.z
    assert oldcfg == explicitcfg == cfg and oldopts == explicitopts == opts
    assert old.to_json() == explicit.to_json() == it.to_json()
    assert compile_intent(oldctx, old) == compile_intent(ctx, it)
    if cid == OTA:
        assert ctx._r7_complete_gain_stage_report["applied"]
    else:
        assert not ctx._r7_complete_gain_stage_report["applied"]


@pytest.mark.parametrize("mode", ["dependency", "r4", "r2"])
def test_dependency_and_profile_declines_leave_context_unchanged(mode):
    c = dual()
    if mode == "r2":
        c.dialect = None
    name = "rules" if mode == "r4" else "rules+r5+r7"
    gain = mode != "dependency"
    oldctx, oldcfg, old, oldopts = arm(c, gain=gain, name=name)
    ctx, cfg, it, opts = arm(c, True, gain=gain, name=name)
    assert oldctx.h == ctx.h and oldctx.z == ctx.z and oldcfg == cfg and oldopts == opts
    assert old.to_json() == it.to_json() and not ctx._r7_complete_gain_stage_report["applied"]


@pytest.mark.parametrize("change", ["diode", "reader", "branch", "unknown", "same_gate", "multiout", "internal_output"])
def test_declined_complete_source_proofs_never_change_hierarchy(change):
    from n2s.netlist import PortDecl
    c = dual(); by = {d.name: d for d in c.devices}
    if change == "diode":
        by["M406"].pins["g"] = "bad"
    elif change == "reader":
        d = deepcopy(by["M405"]); d.name = "reader"; d.pins["g"] = "vout"; c.devices.append(d)
    elif change == "branch":
        by["C409"].pins["n"] = "middle"
        c.devices.extend([Device("bridge", "res", {"p": "middle", "n": "vout"}),
                          Device("extra", "res", {"p": "middle", "n": "vss"})])
    elif change == "unknown":
        c.devices.append(Device("unknown", "subckt", {"p": "n412", "n": "vout"}))
    elif change == "same_gate":
        by["M407"].pins["g"] = "ibias"
    elif change == "multiout":
        c.interface.ports.append(PortDecl("out2", 6, source="declared")); c.ports.append("out2")
    else:
        c.interface.ports = [p for p in c.interface.ports if p.name != "vout"]
        c.ports.remove("vout")
    before = deepcopy(c)
    oldctx, _, old, _ = arm(c)
    ctx, _, it, _ = arm(c, True)
    assert c == before and oldctx.h == ctx.h and oldctx.z == ctx.z
    assert old.to_json() == it.to_json() and not ctx._r7_complete_gain_stage_report["applied"]


@pytest.mark.parametrize("change", ["merged", "extra_member", "missing_member", "overlap"])
def test_raw_partition_cannot_be_split_or_weakly_protected(change):
    ctx, _, _, _ = arm(dual())
    blocks = ctx.rm.res["stages"]["blocks"]
    out = next(b for b in blocks if "M407" in b["devices"])
    driver = next(b for b in blocks if "M401" in b["devices"])
    if change == "merged":
        driver["devices"] = set(driver["devices"]) | set(out["devices"]); blocks.remove(out)
    elif change == "extra_member":
        driver["devices"] = set(driver["devices"]) - {"M403"}; out["devices"] = set(out["devices"]) | {"M403"}
    elif change == "missing_member":
        out["devices"] = set(out["devices"]) - {"M408"}
    else:
        driver["devices"] = set(driver["devices"]) | {"M407"}
    before = deepcopy(ctx.rm.res["stages"]); report = {}
    assert complete_gain_stage_keep(ctx.c, ctx.rm, report) == ()
    assert report["decline_reason"] and ctx.rm.res["stages"] == before


def test_exact_keep_unions_existing_bias_chain_protection(monkeypatch):
    import probe.m3.hierarchy as hierarchy
    import probe.m3._vendor.common_I6r as vendor
    ctx, _, _, _ = arm(dual())
    seen = []; original = vendor.refine_blocks

    def capture(*args, **kwargs):
        seen.append({frozenset(x) for x in kwargs["keep"]})
        return original(*args, **kwargs)

    monkeypatch.setattr(hierarchy, "bias_diode_chains", lambda *args: [("M406",)])
    monkeypatch.setattr(vendor, "refine_blocks", capture)
    h = hierarchy.build_hierarchy(ctx.c, ctx.rm, ctx.rank, bias_chains=True,
                                  complete_gain_keep=(frozenset({"M407", "M408"}),))
    assert seen == [{frozenset({"M406"}), frozenset({"M407", "M408"})}]
    assert set(h.units[h.stage_of["M407"]].devices) == {"M407", "M408"}


def test_internal_rename_and_line_order_preserve_complete_source_evidence():
    c = dual(); formal = set(c.ports)
    rename = {n: f"internal_{i}" for i, n in enumerate(sorted(set(c.nets()) - formal))}
    devices = {d.name: f"d{i}" for i, d in enumerate(c.devices)}
    for d in c.devices:
        d.pins = {r: rename.get(n, n) for r, n in d.pins.items()}; d.name = devices[d.name]
    c.devices.reverse(); before = deepcopy(c)
    ctx, _, _, _ = arm(c, True)
    assert ctx._r7_complete_gain_stage_report["applied"] and c == before
    assert set(ctx._r7_complete_gain_stage_report["keep_core"]) == {devices["M407"], devices["M408"]}
