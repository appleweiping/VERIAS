"""A112 bounded physical-role controls; no search, routing or reference positions."""
from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.netlist import Device
from n2s.schematic import Inst, Schematic
from n2s.symbols import LIB, Symbol
from probe.m3.place import compensation_bridge, compensation_drain_side_actual, placement_hash
from r4_run_designer import build_arm
from test_compensation_bridge import context as legacy_context, facts, slots
from test_complete_gain_stage import dual
from test_single_ended_gain_stage import circuit


def context(c=None, **kw):
    return build_arm({"id": "physical-role-control", "circuit": c or circuit()},
                     single_ended_gain_stage=True, preserve_complete_gain_stage=True,
                     compensation_bridge=True, compensation_row_mode="gain_drain_side", **kw)


def processed(c=None, **kw):
    ctx, cfg, _, _ = context(c)
    pl, geom, groups = slots(ctx)
    return ctx, cfg, compensation_bridge(ctx, pl, geom, groups, cfg=cfg, **kw)


@pytest.mark.parametrize("single", [False, True])
@pytest.mark.parametrize("flip", [False, True])
def test_polarity_dual_uses_actual_drain_direction_and_preserves_nonpath(single, flip):
    c = dual() if single else circuit()
    ctx, cfg, _, _ = context(c)
    old, geom, groups = slots(ctx)
    old.flipH = dict.fromkeys(old.row, flip)
    before = facts(old); source = deepcopy(c)
    out, geom2, groups2 = compensation_bridge(ctx, old, geom, groups, cfg=cfg)
    r = out.compensation_bridge_report
    assert r["applied"] and c == source and facts(old) == before
    physical = r["drain_side"]
    assert physical["rows_after"] and r["common_row"] in physical["rows_after"]
    assert min(physical["gain_row"], physical["load_row"]) < r["common_row"] < max(
        physical["gain_row"], physical["load_row"])
    # Upper PMOS gain points down; lower NMOS gain points up. The actual
    # source-role pins supply that distinction, regardless of instance names.
    roles = next(iter(physical["glyphs"].values()))[r["source_proof"]["gain"]]
    dy = roles["row_y_offsets"]["d"] - roles["row_y_offsets"]["g"]
    assert (dy > 0) != single
    for d in set(old.row) - set(r["path"]):
        assert out.row[d] == old.row[d]
        assert out.col[d] == old.col[d] + (len(r["path"]) if old.col[d] > r["insertion_boundary"] else 0)
        assert out.info[d] == old.info[d] and out.flipH[d] == old.flipH[d] and out.flipV[d] == old.flipV[d]
    assert compensation_bridge(ctx, out, geom2, groups2, cfg=cfg) == (out, geom2, groups2)


def test_only_row_selection_changes_from_legacy_bridge():
    oldctx, oldcfg, _, _ = legacy_context()
    ctx, cfg, _, _ = context()
    legacy, lg, lb = compensation_bridge(oldctx, *slots(oldctx))
    current, cg, cb = compensation_bridge(ctx, *slots(ctx), cfg=cfg)
    path = current.compensation_bridge_report["path"]
    assert legacy.col == current.col and legacy.info == current.info
    assert legacy.flipH == current.flipH and legacy.flipV == current.flipV
    assert legacy.rung_dirs == current.rung_dirs and lg == cg and lb == cb
    assert {d: r for d, r in legacy.row.items() if d not in path} == {
        d: r for d, r in current.row.items() if d not in path}
    assert current.compensation_bridge_report["median_target"] == legacy.compensation_bridge_report["median_target"]
    # More than one legal interior row: retain the old median order.
    assert current.compensation_bridge_report["common_row"] == 1
    assert current.compensation_bridge_report["drain_side"]["rows_after"] == [1, 2, 3]
    original, geom, groups = slots(ctx)
    original.row["m1"] = 3
    tied, _, _ = compensation_bridge(ctx, original, geom, groups, cfg=cfg)
    assert tied.compensation_bridge_report["median_target"] == 1.5
    assert tied.compensation_bridge_report["common_row"] == 1


@pytest.mark.parametrize("changed", ["no_cfg", "nonproduction", "strict_gate", "same_row", "no_interior",
                                      "outward_gain", "horizontal", "bad_pin", "custom"])
def test_unsupported_physical_profiles_decline_without_partial_changes(changed, monkeypatch):
    import n2s.realize as rz
    ctx, cfg, _, _ = context()
    pl, geom, groups = slots(ctx)
    if changed == "no_cfg": cfg = None
    elif changed == "nonproduction": cfg = replace(cfg, production=False)
    elif changed == "strict_gate": cfg = replace(cfg, gate="strict")
    elif changed == "same_row": pl.row["m6"] = pl.row["m7"]
    elif changed == "no_interior": pl.row["m6"] = 1
    elif changed == "outward_gain":
        pl.info["m7"].upper, pl.info["m7"].lower = pl.info["m7"].lower, pl.info["m7"].upper
    elif changed == "horizontal": pl.info["m7"].vertical = False
    else:
        original = rz.choose_symbol
        def wrong(dev, *a, **kw):
            sym, pm = original(dev, *a, **kw)
            if dev.name == "m7":
                if changed == "bad_pin": pm["g"] = "b"
                else: sym = Symbol("custom", sym.w, sym.h, sym.pins, sym.prims)
            return sym, pm
        monkeypatch.setattr(rz, "choose_symbol", wrong)
    before = facts(pl)
    out = compensation_bridge(ctx, pl, geom, groups, cfg=cfg)
    assert out == (pl, geom, groups) and facts(pl) == before
    assert not pl.compensation_bridge_report["applied"]


@pytest.mark.parametrize("role", ["d", "g", "b"])
def test_wrong_source_roles_and_stale_source_decline(role):
    ctx, cfg, _, _ = context()
    pl, geom, groups = slots(ctx)
    ctx.by["m7"].pins[role] = "changed"
    before = facts(pl)
    assert compensation_bridge(ctx, pl, geom, groups, cfg=cfg) == (pl, geom, groups)
    assert facts(pl) == before and not pl.compensation_bridge_report["applied"]


@pytest.mark.parametrize("change", ["gate", "endpoint", "model", "value", "profile", "mode"])
def test_processed_binding_refuses_stale_source_geometry_or_profile(change):
    ctx, cfg, (out, geom, groups) = processed()
    if change == "gate": ctx.by["m7"].pins["g"] = "wrong"
    elif change == "endpoint": ctx.by["c0"].pins["n"] = "wrong"
    elif change == "model": ctx.by["m7"].model = "changed"
    elif change == "value": ctx.by["r0"].params["value"] = "changed"
    elif change == "profile": cfg = replace(cfg, production=False)
    else: ctx._r7_compensation_row_mode = "legacy_median"
    before = facts(out)
    assert compensation_bridge(ctx, out, geom, groups, cfg=cfg) == (out, geom, groups)
    assert facts(out) == before and not out.compensation_bridge_report["applied"]


def test_r3_channel_reflection_uses_source_d_not_kind_or_requested_flip_v():
    ctx, cfg, _, _ = context()
    pl, geom, groups = slots(ctx)
    # Swapping both physical stage rows and channel orientation is a supported
    # V reflection. The PMOS gain now points up, just like the original NMOS dual.
    pl.row["m7"], pl.row["m6"] = 4, 0
    for d in ("m7", "m6"):
        pl.info[d].upper, pl.info[d].lower = pl.info[d].lower, pl.info[d].upper
        pl.flipV[d] = True
    out, _, _ = compensation_bridge(ctx, pl, geom, groups, cfg=cfg)
    assert out.compensation_bridge_report["applied"]
    roles = next(iter(out.compensation_bridge_report["drain_side"]["glyphs"].values()))["m7"]
    assert roles["flipV"] and roles["row_y_offsets"]["d"] < roles["row_y_offsets"]["g"]


def test_every_supported_rung_and_nonnegative_expansion_satisfies_the_proved_inequality():
    from probe.m3.drawing import PITCH_LADDER
    for c in (circuit(), dual()):
        ctx, cfg, (out, _, _) = processed(c)
        r = out.compensation_bridge_report; physical = r["drain_side"]; proof = r["source_proof"]
        for pins in physical["glyphs"].values():
            for _, pitch in PITCH_LADDER:
                for dy in (0, 10, pitch, 10000):
                    py = pitch + dy
                    gd = out.row[proof["gain"]] * py + pins[proof["gain"]]["row_y_offsets"]["d"]
                    gg = out.row[proof["gain"]] * py + pins[proof["gain"]]["row_y_offsets"]["g"]
                    ld = out.row[proof["load"]] * py + pins[proof["load"]]["row_y_offsets"]["d"]
                    for d in r["path"]:
                        for offset in pins[d]["row_y_offsets"].values():
                            y = out.row[d] * py + offset
                            assert min(gd, ld) + 10 <= y <= max(gd, ld) - 10
                            assert (y - gg) * (gd - gg) > 0


def test_actual_serialized_glyph_predicate_rejects_changed_endpoint_or_gate():
    ctx, cfg, (out, _, _) = processed()
    r = out.compensation_bridge_report; pins = next(iter(r["drain_side"]["glyphs"].values()))
    sch = Schematic("synthetic_physical_role_control"); sch.meta.update(writer="object", profile="r3")
    for name, p in pins.items():
        sym = LIB[p["symbol"]]
        inst = Inst("dev_" + name, sym, out.col[name] * 160, out.row[name] * 140 + (20 if name in r["path"] else 0),
                    flipH=p["flipH"], flipV=p["flipV"], dev=name, role="device",
                    pin_map={r: r for r in sym.pins})
        sch.add(inst)
    saved = read_drawio(to_drawio(sch), scene=True)
    assert compensation_drain_side_actual(saved, r)["passed"]
    saved.insts["dev_c0"].y += 10
    assert not compensation_drain_side_actual(saved, r)["passed"]
    saved.insts["dev_c0"].y -= 10
    saved.insts["dev_m7"].flipV = not saved.insts["dev_m7"].flipV
    assert not compensation_drain_side_actual(saved, r)["passed"]


def test_explicit_mode_dependency_and_old_default_hash_payload():
    with pytest.raises(ValueError, match="explicit compensation_bridge"):
        build_arm({"id": "x", "circuit": circuit()}, compensation_row_mode="gain_drain_side")
    with pytest.raises(ValueError, match="unknown compensation_row_mode"):
        build_arm({"id": "x", "circuit": circuit()}, compensation_row_mode="unknown")
    oldctx, _, _, _ = legacy_context(); pl, geom, groups = slots(oldctx)
    old, _, _ = compensation_bridge(oldctx, pl, geom, groups)
    currentctx, _, _, _ = build_arm({"id": "x", "circuit": circuit()}, single_ended_gain_stage=True,
                                    preserve_complete_gain_stage=True, compensation_bridge=True,
                                    compensation_row_mode="legacy_median")
    current, _, _ = compensation_bridge(currentctx, *slots(currentctx))
    assert placement_hash(old) == placement_hash(current) and facts(old) == facts(current)


def test_group_metadata_is_type_aware_and_hash_seed_stable(tmp_path):
    script = '''
from test_gain_drain_side_bridge import context
from test_compensation_bridge import slots
from probe.m3.place import compensation_bridge, placement_hash
import json
ctx,cfg,_,_=context();pl,geom,groups=slots(ctx)
groups={d: (1 if pl.col[d]<2 else 'named') for d in pl.row}
geom={1:(0,1),'named':(2,4)}
pl.blocks=[('old',list(pl.row))];pl.block_boxes={'old':(0,4,0,4)}
out,g,b=compensation_bridge(ctx,pl,geom,groups,cfg=cfg)
assert out.compensation_bridge_report['applied']
print(repr((out.blocks,list(out.block_boxes.items()),list(g.items()),out.row,out.col,placement_hash(out))))
'''
    env = dict(os.environ)
    root = Path(__file__).resolve().parents[2]
    env["PYTHONPATH"] = os.pathsep.join([str(Path(__file__).parent), str(root / "src"), str(root), str(root / "scripts")])
    results = [subprocess.check_output([sys.executable, "-c", script], env=dict(env, PYTHONHASHSEED=str(seed)), text=True)
               for seed in (0, 1, 99)]
    assert results[0] == results[1] == results[2]


def test_bool_integer_group_collision_declines_without_partial_shift():
    ctx, cfg, _, _ = context(); pl, geom, groups = slots(ctx)
    groups["m7"] = True; before = facts(pl)
    assert compensation_bridge(ctx, pl, geom, groups, cfg=cfg) == (pl, geom, groups)
    assert facts(pl) == before and pl.compensation_bridge_report["decline_reason"] == "unsupported_bridge_group_key"


def test_integer_string_serialization_collision_declines_without_partial_shift():
    ctx, cfg, _, _ = context(); pl, geom, groups = slots(ctx)
    groups["m7"], groups["m6"] = 1, "1"; before = facts(pl)
    assert compensation_bridge(ctx, pl, geom, groups, cfg=cfg) == (pl, geom, groups)
    assert facts(pl) == before and pl.compensation_bridge_report["decline_reason"] == "bridge_group_serialization_collision"


def test_r2_source_and_unproved_load_decline_without_geometry_mutation():
    for variant in ("r2", "load"):
        c = circuit()
        if variant == "r2": c.dialect = None
        ctx, cfg, _, _ = context(c); pl, geom, groups = slots(ctx)
        if variant == "load": ctx.by["m4"].pins["g"] = "changed"
        before = facts(pl)
        assert compensation_bridge(ctx, pl, geom, groups, cfg=cfg) == (pl, geom, groups)
        assert facts(pl) == before and not pl.compensation_bridge_report["applied"]


def test_bulk4_glyph_receipt_matches_actual_drawing_patch_even_with_body_source():
    import n2s.realize as rz
    from probe.m3.drawing import _patched
    from n2s.netlist import rail_context
    ctx, cfg, _, _ = context()
    cfg = replace(cfg, bulk4=True, body_source=True, body_final=True)
    out, _, _ = compensation_bridge(ctx, *slots(ctx), cfg=cfg)
    report = out.compensation_bridge_report
    assert report["applied"]
    with rail_context(ctx.rm.supply, ctx.rm.ground), _patched(cfg):
        rs = rz._Rails(ctx.c, profile("r3"))
        for rail_labels in (False, True):
            for name in (report["source_proof"]["gain"], report["source_proof"]["load"]):
                actual, pm = rz.choose_symbol(ctx.by[name], out.info[name], rs.r2,
                                             bulk_rule="implied_bulk", planned=rs.planned(ctx.c, rail_labels),
                                             body_source=True)
                glyph = report["drain_side"]["glyphs"][f"rail_labels={rail_labels},body_source=False"][name]
                assert actual.name.endswith("4") and glyph["symbol"] == actual.name
                assert glyph["source_role_to_glyph_pin"] == {v: k for k, v in pm.items()}
