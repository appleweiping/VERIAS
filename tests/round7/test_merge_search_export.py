"""Merged R7 representations preserve the actual selection and bounded final transform."""
from dataclasses import replace
import hashlib
import json
from types import SimpleNamespace as NS

import pytest

from n2s.drawio import read_drawio, to_drawio
from probe.m3 import designer_search as DS, drawing as DR
from probe.m3.unique_search import UniqueBudget


@pytest.mark.parametrize("rung", [7, 10, 11, 14])
def test_rail_alternatives_need_explicit_wired_provenance(rung):
    assert DS.review_fallback_penalty({"rung": rung, "fallback_kind": "wire_routing"}) == 0
    assert DS.review_fallback_penalty({"rung": rung}) == 1
    assert DS.review_fallback_penalty({"rung": rung, "fallback_kind": "all_signal_labels"}) == 1


@pytest.mark.parametrize("preference", ["template", "replicas", "sides"])
def test_r7_conventions_cannot_override_review_representation(preference):
    wired = NS(idx=0, source="control", m={"verified": True, "hard": 0, "visual_severe": 0,
                 "fallback_kind": "wire_routing", "rung": 11, "S": 0})
    labels = NS(idx=1, source="template_cell" if preference == "template" else "intent",
                m=dict(wired.m, fallback_kind="all_signal_labels", rung=4))
    pool = DS.DesignerPool.__new__(DS.DesignerPool)
    pool.cands, pool.conventions, pool.cfg = [wired, labels], "r5", None
    pool.ctx = NS(_r7_replica_devs=["m1"] if preference == "replicas" else None,
                  _r7_side_stages=[("a", "b")] if preference == "sides" else None)
    pool.dco = lambda c: {"DCO": 10 if c is wired else 20}
    pool.replicas_in_order = lambda c, r: c is labels
    pool.stages_beside = lambda c, r: c is labels
    pool.selection = "review_wired"
    assert pool.select_designer() is wired
    pool.selection = "designer"
    assert pool.select_designer() is labels  # historical convention preference retained


DECK = ".subckt cell in out vdd\nM1 out in tail tail nmos w=2u l=1u\nR1 tail 0 1k\nR2 vdd out 1k\n.ends cell\n"


@pytest.fixture(scope="module")
def actual():
    from n2s.netlist import parse_top
    from n2s.intent import rule_intent
    from probe.m3.context import build_ctx
    from probe.m3.config import ProbeConfig
    c = parse_top(DECK, "cell", top="cell", profile="r3", title=False)
    cfg = ProbeConfig(production=True, gate="verified", label_port="keep", body_final=True)
    ctx = build_ctx({"id": "body", "circuit": c, "caption": None, "source": "fixture"}, cfg)
    row = DS.run_designer_method(ctx, cfg, rule_intent(ctx), budget=UniqueBudget(target=1), selection="review_wired")
    assert row["verified"] and row["body_tie_final"]["applied"], row.get("body_tie_final")
    return ctx, cfg, row


def saved(sch):
    return read_drawio(to_drawio(sch))


def test_actual_body_final_preserves_both_process_local_final_aliases(actual):
    ctx, _, row = actual
    assert row["_sch"] is row["_final_sch"]
    assert row["_sch"] is not row["_normalized_sch"]
    assert row["draw_hash"] == row["_pool"].cands[row["selected_idx"]].m["draw_hash"]
    assert row["final_artifact_metrics"]["draw_hash"] == hashlib.sha256(to_drawio(row["_sch"]).encode()).hexdigest()[:16]
    assert row["final_artifact_metrics"]["draw_hash"] != row["draw_hash"]
    rep = DS.validate_body_transform(ctx.c, saved(row["_normalized_sch"]), saved(row["_sch"]))
    assert rep["converted_devices"] == [{"device": "m1", "before_shape": "nmos4", "after_shape": "nmos_lt3"}]
    assert rep["changed_wires"] > 0


@pytest.mark.parametrize("mutation", ["move", "model", "noneligible", "port_order", "rail_identity", "attribute_only_bulk"])
def test_body_transform_rejects_changes_outside_authorized_glyph(actual, mutation):
    ctx, _, row = actual
    before, final = saved(row["_normalized_sch"]), saved(row["_sch"])
    mos = next(i for i in final.insts.values() if i.dev == "M1")
    if mutation == "move":
        mos.x += 10
    elif mutation == "model":
        mos.attrs["n2s_model"] = "other"
    elif mutation == "noneligible":
        next(i for i in final.insts.values() if i.dev == "R1").flipH ^= True
    elif mutation == "port_order":
        ports = [i for i in final.insts.values() if i.role == "port"]
        assert len(ports) >= 2
        item = final.insts.pop(ports[0].id)
        final.insts[item.id] = item
    elif mutation == "rail_identity":
        next(i for i in final.insts.values() if i.role == "vdd").net = "vdd!"
    else:
        from n2s.symbols import LIB
        mos.sym = LIB["nmos3"]
        mos.attrs["n2s_bulk"] = "tail"  # metadata alone cannot supply the physical body-tie glyph
    with pytest.raises(ValueError):
        DS.validate_body_transform(ctx.c, before, final)


def test_failed_redraw_returns_complete_normalized_snapshot(actual, monkeypatch):
    ctx, cfg, row = actual
    before = row["_normalized_sch"]
    monkeypatch.setattr(DS, "validate_body_transform", lambda *a: (_ for _ in ()).throw(ValueError("DGS moved")))
    chosen = row["_pool"].cands[row["selected_idx"]]
    final, report = DS._body_tie_final(ctx, cfg, chosen, before, row["dir_mirrored"])
    assert final is before and not report["applied"] and "DGS moved" in report["reason"]
    assert to_drawio(final) == to_drawio(before)


def selection_files(tmp_path, actual):
    _, _, row = actual
    idx = row["selected_idx"]
    candidate = row["_pool"].cands[idx].ev.sch
    for name, sch in ((f"cand_{idx:03d}.drawio", candidate), ("selected.drawio", row["_sch"]),
                      ("selected_normalized.drawio", row["_normalized_sch"])):
        (tmp_path / name).write_text(to_drawio(sch))
    rec = {"cid": "body", "selected_idx": idx, "dir_mirrored": row["dir_mirrored"], "dir_ok": row["dir_ok"],
           "body_tie_final": row["body_tie_final"], "selected_artifact": {
               "file": "selected.drawio", "candidate_idx": idx, "candidate_file": f"cand_{idx:03d}.drawio",
               "direction_mirrored": row["dir_mirrored"], "normalized_file": "selected_normalized.drawio",
               "normalized_sha256": hashlib.sha256((tmp_path / "selected_normalized.drawio").read_bytes()).hexdigest()}}
    return rec


def test_export_rechecks_actual_saved_body_glyph_and_snapshot(actual, tmp_path):
    from scripts.r4_export_deliverables import read_selected
    row = selection_files(tmp_path, actual)
    final, provenance = read_selected(tmp_path, row, actual[0].c)
    assert provenance["body_transform"]["converted_devices"]
    assert next(i for i in final.insts.values() if i.dev == "M1").sym.name == "nmos_lt3"
    (tmp_path / "selected_normalized.drawio").write_text(to_drawio(final))
    # Even updating the hash cannot authorize replacing the prebody snapshot.
    row["selected_artifact"]["normalized_sha256"] = hashlib.sha256((tmp_path / "selected_normalized.drawio").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="snapshot differs"):
        read_selected(tmp_path, row, actual[0].c)


def test_production_runner_saves_final_and_prebody_without_json_objects(tmp_path, monkeypatch):
    from scripts import r4_run_designer as runner
    from scripts.r4_export_deliverables import read_selected
    from scripts.run_align_deepseek import load_item
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    (inputs / "body.sp").write_text(DECK)
    (tmp_path / "manifest.json").write_text(json.dumps({"budget": {"target": 1, "max_seconds": 30}}))
    monkeypatch.setattr(runner, "FV4", tmp_path)
    result = runner.job("al_body", "rules+bodyfinal", 0, str(tmp_path / "run"), str(inputs))
    assert result["ok"], result
    jd = tmp_path / "run/al_body__rules+bodyfinal__s0"
    row = json.loads((jd / "row.json").read_text())
    assert not any(k.startswith("_") for k in row)
    assert row["body_tie_final"]["applied"]
    final, provenance = read_selected(jd, row, load_item(inputs / "body.sp")["circuit"])
    assert provenance["body_transform"]["converted_devices"] and final.insts


@pytest.mark.parametrize("mode,expected_rung", [("rail", 11), ("ds", 0)])
def test_successful_r7_attempt_has_its_own_realization_record(actual, monkeypatch, mode, expected_rung):
    ctx, cfg, row = actual
    pl = row["_pool"].cands[0].ev.pl
    cfg = replace(cfg, body_final=False, rail_label_rungs=mode == "rail", ds_rail=mode == "ds")
    monkeypatch.setattr(DR, "has_ds_rail", lambda ctx: True)
    original, calls = DR.verify, []
    def verify(*args):
        ok, text = original(*args)
        calls.append(ok)
        return (ok and len(calls) > (4 if mode == "rail" else 1)), text
    monkeypatch.setattr(DR, "verify", verify)
    sch, rung, ok, _ = DR.draw(ctx, pl, (), cfg)
    assert ok and rung == expected_rung
    attempts = sch.meta["realization_attempts"]
    assert len(attempts) == len(calls) == (5 if mode == "rail" else 2)
    assert sch.meta["selected_realization_attempt"] == len(attempts) - 1
    assert attempts[-1]["repair_kind"] == ("rail_labels" if mode == "rail" else "ds_rail")
    assert attempts[-1]["verified"] and sch.meta["fallback_kind"] == "wire_routing"


def test_final_block_cannot_expand_strict_budget_but_legacy_reports_extension(monkeypatch):
    import n2s.logic_template as LT
    monkeypatch.setattr(LT, "glyph_gates", lambda c: ["g1"])
    pool = NS(selection="review_wired", cands=[1], attempts=[1], budget=UniqueBudget(target=1),
              stop_reason="target_reached", t0=123.0, can_attempt=lambda: False)
    calls = []
    monkeypatch.setattr(DS, "_block_attempts", lambda *a, **k: calls.append((pool.budget, pool.t0)))
    DS._block_final(pool, NS(c=None))
    assert not calls and pool.budget.target == 1 and pool.t0 == 123.0
    assert pool.block_report[-1]["skip_reason"] == "target_reached"
    pool.selection = "designer"
    DS._block_final(pool, NS(c=None))
    assert calls[0][0].target == 3 and calls[0][1] != 123.0
    assert pool.budget.target == 1 and pool.t0 == 123.0
    assert pool.block_report[-1]["requested_target"] == 1
    assert pool.block_report[-1]["effective_target"] == 3


def test_body_final_native_failure_is_a_failed_deliverable(actual, tmp_path, monkeypatch):
    import r4_native_lvs
    import verify_align_ngspice as native
    from scripts import r4_export_deliverables as exporter
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    (inputs / "body.sp").write_text(DECK)
    jd = tmp_path / "run/job"
    jd.mkdir(parents=True)
    row = selection_files(jd, actual)
    # load_item's stable circuit name does not enter the actual named electrical pins.
    row.update(cid="al_body", arm="rules", seed=0)
    (jd / "row.json").write_text(json.dumps(row))
    monkeypatch.setattr(r4_native_lvs, "check", lambda *a, **k: {"name_bound_ok": True})
    seen = []
    def rejected(*args, **kwargs):
        seen.append(args[1])
        return {"drawing": {"status": "passed"}, "native": {"status": "failed"}}
    monkeypatch.setattr(native, "verify_saved_drawing", rejected)
    monkeypatch.setattr("sys.argv", ["export", "--run", str(jd.parent), "--arm-suffix", "rules", "--seed", "0",
                                     "--inputs", str(inputs), "--out", str(tmp_path / "out")])
    exporter.main()
    rec, = json.loads((tmp_path / "out/MANIFEST.json").read_text())
    assert seen and rec["native_name_bound"]  # the historical weak result cannot mask the failed strict gate
    assert not rec["verified"] and not rec["presentation_ok"]


def test_actual_body_final_passes_saved_native_literal_profile(actual, tmp_path):
    import shutil
    if not shutil.which("xschem"):
        pytest.skip("native xschem unavailable")
    from scripts.verify_align_ngspice import verify_saved_drawing, required_structural_checks_passed
    path = tmp_path / "selected.drawio"
    path.write_text(to_drawio(actual[2]["_sch"]))
    report = verify_saved_drawing(actual[0].c, path, source_deck=DECK, top="cell", out_dir=tmp_path / "native")
    assert report["drawing"]["status"] == "passed" and required_structural_checks_passed(report), report


@pytest.mark.parametrize("body_source", [False, True])
def test_bulk4_override_accepts_current_realizer_keyword_contract(actual, body_source):
    ctx, cfg, row = actual
    cfg = replace(cfg, bulk4=True, body_source=body_source, body_final=False)
    sch, rung, ok, text = DR.draw(ctx, row["_pool"].cands[0].ev.pl, (), cfg)
    assert ok and rung == 0
    mos = next(i for i in saved(sch).insts.values() if i.dev == "M1")
    assert mos.sym.name == "nmos4" and set(mos.sym.pins) == {"d", "g", "s", "b"}


def test_bulk4_horizontal_switch_keeps_physical_body_and_native_pin_roles(actual, tmp_path):
    from copy import deepcopy
    import shutil
    from n2s.drawio import read_drawio
    ctx, cfg, row = actual
    pl = deepcopy(row["_pool"].cands[0].ev.pl)
    dev = next(d for d in ctx.c.devices if d.name == "M1")
    pl.info["M1"].vertical = False
    pl.rung_dirs = {"M1": (dev.pins["d"], dev.pins["s"])}
    cfg = replace(cfg, bulk4=True, body_source=True, body_final=False)
    sch, rung, ok, text = DR.draw(ctx, pl, (), cfg)
    assert ok and rung == 0
    mos = next(i for i in read_drawio(text).insts.values() if i.dev == "M1")
    assert mos.sym.name == "sw_nmos4_h" and set(mos.sym.pins) == {"d", "g", "s", "b"}
    if not shutil.which("xschem"):
        pytest.skip("native xschem unavailable")
    from scripts.verify_align_ngspice import verify_saved_drawing, required_structural_checks_passed
    path = tmp_path / "horizontal.drawio"
    path.write_text(text)
    report = verify_saved_drawing(ctx.c, path, source_deck=DECK, top="cell", out_dir=tmp_path / "native")
    assert report["drawing"]["status"] == "passed" and required_structural_checks_passed(report), report
