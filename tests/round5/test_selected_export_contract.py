"""The delivered input is the actual final selection, including its direction transform."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from n2s.drawio import read_drawio, to_drawio
from probe.m3.drawing import centres, mirror_schematic, normalize
from scripts.r4_export_deliverables import read_selected

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/round3/fixtures/readability"


@pytest.fixture(scope="module")
def reflected_case():
    from n2s.search import arrangement_context
    from scripts.run_align_deepseek import load_item

    item = load_item(FIXTURE / "linear_equalizer.sp")
    ctx = arrangement_context(item, seed_block=100)
    # Real selected geometry from the readability regression, reflected back to its candidate direction.
    candidate = mirror_schematic(read_drawio((FIXTURE / "linear_equalizer_mirrored.drawio").read_text()))
    final, _, mirrored, ok = normalize(ctx, candidate, ctx.z.direction, ctx.cfg)
    assert mirrored and ok
    return item, ctx, candidate, final


def save_selection(tmp_path, case, *, final_artifact=True, mirrored=True):
    _, _, candidate, final = case
    (tmp_path / "cand_003.drawio").write_text(to_drawio(candidate), encoding="utf-8")
    row = {"cid": "al_linear_equalizer", "arm": "rules", "seed": 100, "selected_idx": 3,
           "verified": True, "dir_mirrored": mirrored, "dir_ok": True}
    if final_artifact:
        (tmp_path / "selected.drawio").write_text(to_drawio(final if mirrored else candidate), encoding="utf-8")
        row["selected_artifact"] = {"file": "selected.drawio", "candidate_idx": 3,
                                    "candidate_file": "cand_003.drawio", "direction_mirrored": mirrored}
    return row


@pytest.mark.parametrize("mirrored", [True, False])
def test_saved_final_matches_actual_direction_and_preserves_candidate(tmp_path, reflected_case, mirrored):
    row = save_selection(tmp_path, reflected_case, mirrored=mirrored)
    before = (tmp_path / "cand_003.drawio").read_bytes()
    sch, provenance = read_selected(tmp_path, row, reflected_case[0]["circuit"])
    candidate_centres = centres(read_drawio(before.decode()))
    assert (centres(sch) != candidate_centres) is mirrored
    assert centres(sch) == centres(reflected_case[3] if mirrored else reflected_case[2])
    assert provenance["source_selection"] == "saved_final"
    assert provenance["source_drawing"] == str(tmp_path / "selected.drawio")
    assert provenance["source_candidate_drawing"] == str(tmp_path / "cand_003.drawio")
    assert (tmp_path / "cand_003.drawio").read_bytes() == before


def test_unmirrored_file_cannot_claim_to_be_final_mirror(tmp_path, reflected_case):
    row = save_selection(tmp_path, reflected_case)
    (tmp_path / "selected.drawio").write_bytes((tmp_path / "cand_003.drawio").read_bytes())
    with pytest.raises(ValueError, match="does not match"):
        read_selected(tmp_path, row, reflected_case[0]["circuit"])


def test_missing_final_cannot_silently_fall_back_to_candidate(tmp_path, reflected_case):
    row = save_selection(tmp_path, reflected_case)
    (tmp_path / "selected.drawio").unlink()
    with pytest.raises(FileNotFoundError):
        read_selected(tmp_path, row, reflected_case[0]["circuit"])


@pytest.mark.parametrize("field,value", [("candidate_idx", 4), ("direction_mirrored", False)])
def test_provenance_cannot_refer_to_a_different_selection(tmp_path, reflected_case, field, value):
    row = save_selection(tmp_path, reflected_case)
    row["selected_artifact"][field] = value
    with pytest.raises(ValueError, match="provenance disagrees"):
        read_selected(tmp_path, row, reflected_case[0]["circuit"])


@pytest.mark.parametrize("mirrored", [True, False])
def test_legacy_reconstruction_is_verified_and_explicit(tmp_path, reflected_case, mirrored):
    row = save_selection(tmp_path, reflected_case, final_artifact=False, mirrored=mirrored)
    sch, provenance = read_selected(tmp_path, row, reflected_case[0]["circuit"])
    assert centres(sch) == centres(reflected_case[3] if mirrored else reflected_case[2])
    assert provenance["source_selection"] == ("legacy_mirror_reconstruction" if mirrored else "legacy_candidate")
    assert not (tmp_path / "selected.drawio").exists()


@pytest.mark.parametrize("field,value", [("dir_mirrored", None), ("dir_mirrored", "false"),
                                         ("dir_ok", None), ("dir_ok", False)])
def test_incomplete_or_failed_legacy_mirror_is_not_exportable(tmp_path, reflected_case, field, value):
    row = save_selection(tmp_path, reflected_case, final_artifact=False)
    row[field] = value
    with pytest.raises(ValueError, match="direction"):
        read_selected(tmp_path, row, reflected_case[0]["circuit"])


def test_legacy_mirror_must_pass_actual_electrical_readback(tmp_path, reflected_case):
    row = save_selection(tmp_path, reflected_case, final_artifact=False)
    broken = read_drawio((tmp_path / "cand_003.drawio").read_text())
    del broken.insts["dev_C4"]
    (tmp_path / "cand_003.drawio").write_text(to_drawio(broken))
    with pytest.raises(ValueError, match="electrical verification"):
        read_selected(tmp_path, row, reflected_case[0]["circuit"])


def test_legacy_mirror_must_retain_normalization_visibility_guard(tmp_path, reflected_case, monkeypatch):
    import probe.m3.drawing as drawing

    row = save_selection(tmp_path, reflected_case, final_artifact=False)
    broken = read_drawio(to_drawio(reflected_case[3]))
    # Reproduce the original passive-label mirror regression; its circuit still verifies.
    broken.insts["dev_C4"].flipH = False
    broken.insts["dev_R3"].flipH = False
    monkeypatch.setattr(drawing, "mirror_schematic", lambda _: broken)
    with pytest.raises(ValueError, match="visibility regression"):
        read_selected(tmp_path, row, reflected_case[0]["circuit"])


def test_runner_saves_final_schematic_without_replacing_candidate(tmp_path, reflected_case, monkeypatch):
    import n2s.search
    import probe.m3.designer_search as search
    import scripts.r4_run_designer as runner

    _, ctx, candidate, final = reflected_case
    cand = SimpleNamespace(idx=3, source="intent_test", stage="arr", parent=None, labels=[], m={},
                           ev=SimpleNamespace(sch=candidate))
    pool = SimpleNamespace(cands=[cand])
    monkeypatch.setattr(n2s.search, "arrangement_context", lambda *a, **k: ctx)
    monkeypatch.setattr(search, "run_designer_method", lambda *a, **k: {
        "_pool": pool, "_sch": final, "_normalized_sch": final, "_final_sch": final, "selected_idx": 3, "dir_mirrored": True, "dir_ok": True})
    (tmp_path / "manifest.json").write_text(json.dumps({"budget": {"target": 1}}))
    monkeypatch.setattr(runner, "FV4", tmp_path)
    result = runner.job("al_linear_equalizer", "rules", 100, str(tmp_path / "run"), str(FIXTURE))
    assert result["ok"], result
    jd = tmp_path / "run/al_linear_equalizer__rules__s100"
    row = json.loads((jd / "row.json").read_text())
    assert "_sch" not in row and "_pool" not in row
    assert row["selected_artifact"]["candidate_idx"] == row["selected_idx"] == 3
    sch, _ = read_selected(jd, row, ctx.c)
    assert centres(sch) == centres(final) != centres(candidate)


@pytest.mark.parametrize("final_artifact", [True, False])
def test_export_presents_the_final_direction_and_records_origin(tmp_path, reflected_case, monkeypatch,
                                                              final_artifact):
    import r4_native_lvs
    import scripts.r4_export_deliverables as exporter

    jd = tmp_path / "run/job"
    jd.mkdir(parents=True)
    row = save_selection(jd, reflected_case, final_artifact=final_artifact)
    (jd / "row.json").write_text(json.dumps(row))
    # Native tools have a separate actual CLI acceptance run; keep this test deterministic.
    monkeypatch.setattr(r4_native_lvs, "check", lambda *a, **k: {
        "verdict_original_deck": "MATCH", "name_bound_ok": True})
    monkeypatch.setattr("sys.argv", ["export", "--run", str(jd.parent), "--arm-suffix", "rules", "--seed", "100",
                                     "--inputs", str(FIXTURE), "--out", str(tmp_path / "out")])
    exporter.main()
    rec, = json.loads((tmp_path / "out/MANIFEST.json").read_text())
    assert rec["presentation_ok"] and rec["reverify_verified"] and rec["native_name_bound"]
    assert rec["source_selection"] == ("saved_final" if final_artifact else "legacy_mirror_reconstruction")
    exported = read_drawio((tmp_path / "out/linear_equalizer.drawio").read_text())
    assert centres(exported) == centres(reflected_case[3]) != centres(reflected_case[2])


def test_missing_declared_final_is_recorded_as_failed_export(tmp_path, reflected_case, monkeypatch):
    import scripts.r4_export_deliverables as exporter

    jd = tmp_path / "run/job"
    jd.mkdir(parents=True)
    row = save_selection(jd, reflected_case)
    (jd / "selected.drawio").unlink()
    (jd / "row.json").write_text(json.dumps(row))
    monkeypatch.setattr("sys.argv", ["export", "--run", str(jd.parent), "--arm-suffix", "rules", "--seed", "100",
                                     "--inputs", str(FIXTURE), "--out", str(tmp_path / "out")])
    exporter.main()
    rec, = json.loads((tmp_path / "out/MANIFEST.json").read_text())
    assert not rec["presentation_ok"] and not rec["verified"] and not rec["reverify_verified"]
    assert rec["error"].startswith("FileNotFoundError:")
    assert not (tmp_path / "out/linear_equalizer.drawio").exists()


def test_designer_returns_the_actual_normalization_result(monkeypatch):
    """Exercise the real search return contract, including the final normalization call."""
    import probe.m3.designer_search as search
    from n2s.intent import rule_intent
    from n2s.search import arrangement_context
    from probe.m3.unique_search import UniqueBudget
    from scripts.run_align_deepseek import load_item

    ctx = arrangement_context(load_item(ROOT / "results/round3b_final/formal_v4/inputs/five_transistor_ota.sp"))
    called = []
    original = search.normalize

    def capture(*args, **kwargs):
        result = original(*args, **kwargs)
        called.append(result)
        return result

    monkeypatch.setattr(search, "normalize", capture)
    row = search.run_designer_method(ctx, ctx.cfg, rule_intent(ctx), budget=UniqueBudget(target=1))
    assert len(called) == 1
    assert row["_sch"] is called[0][0]
    assert row["dir_mirrored"] is called[0][2]
    assert row["dir_ok"] is called[0][3]
