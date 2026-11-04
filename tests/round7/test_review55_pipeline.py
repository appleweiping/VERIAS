"""Strict 55-case review reuses production arms and retains independent evidence scopes."""
import hashlib
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_all_55_actual_source_reference_bindings_and_crop_recipes(tmp_path):
    from scripts.make_align_review_slides import reference_provenance
    original = json.loads((ROOT / "data/align_pairs/manifest.json").read_text())
    assert len(original["pairs"]) == 55
    bound = {}
    for pair in original["pairs"]:
        # Reference choice must come from the prepared/audited case when images are ambiguous.
        image = pair["images"][0]
        file = ROOT / "data/align_pairs" / pair["id"] / image["file"]
        provenance, crop = reference_provenance(original, pair, {}, image, file)
        assert provenance["source"]["file"] == pair["primary_netlist"]
        assert provenance["reference"]["local_sha256"] == hashlib.sha256(file.read_bytes()).hexdigest()
        if image.get("crop"):
            assert provenance["reference"]["crop_status"] == "already_cropped_verified"
            assert crop is None
        bound[pair["id"]] = provenance
    assert bound["prim_ccp"]["source"]["commit"].startswith("b143b125")
    assert bound["prim_ccp"]["reference"]["commit"].startswith("8d3cc2e9")
    assert "2019-01-ALIGN" in bound["a2019_telescopic_ota_visio"]["source"]["repo"]
    assert bound["a2019_telescopic_ota_visio"]["reference"]["commit"].startswith("931263ce")


def test_reference_crop_is_never_guessed_on_unrecognized_bytes(tmp_path):
    from scripts.make_align_review_slides import reference_provenance
    file = tmp_path / "image.png"
    Image.new("RGB", (30, 30), "white").save(file)
    pair = {"id": "crop", "primary_netlist": "input.sp"}
    image = {"file": "image.png", "crop": [1, 1, 10, 10], "sha256": "other", "crop_sha256": "another"}
    with pytest.raises(ValueError, match="neither full-image nor crop hash"):
        reference_provenance({"commit": "rev"}, pair, {}, image, file)


def test_synthetic_55_deck_keeps_every_status_origin_and_full_source_notes(tmp_path):
    from scripts.make_align_review_slides import build
    original, run = {"commit": "defaultrev", "source_repo": "https://example/modern", "pairs": []}, {"pairs": []}
    for n in range(55):
        pid = f"case{n:02d}"
        directory = tmp_path / pid
        directory.mkdir()
        source = "* literal source retained in notes\n.subckt dut a b\nR1 a b rval\n.ends dut\n"
        (directory / "input.sp").write_text(source)
        Image.new("RGB", (30, 30), "white").save(directory / "ref.png")
        entry = {"file": "input.sp", "commit": "historical" if n == 54 else "modernrev",
                 "repo": "https://example/historical" if n == 54 else "https://example/modern"}
        original["pairs"].append({"id": pid, "primary_netlist": "input.sp", "source_dir": pid,
                                  "netlists": [entry], "images": [{"file": "ref.png", "commit": "imagerev"}]})
        run["pairs"].append({"id": pid, "source_preparation": {"input_status": "blocked" if n < 8 else "parsed",
            "normalized_path": str(directory / "input.sp"), "n_devices": 1, "scope": "declared_dut",
            "official_match_status": "unresolved", "reference_image": "ref.png"},
            "pipeline_status": "blocked", "generation": {"status": "blocked", "reason": "synthetic binding test",
                "arm": "rules+r5+r7", "target": 24, "n_unique": 0},
            "layout_audit": {"status": "unreviewed"}, "designer_fidelity": {"status": "not_assessed"}})
    (tmp_path / "original.json").write_text(json.dumps(original))
    (tmp_path / "run.json").write_text(json.dumps(run))
    build(tmp_path / "original.json", tmp_path / "run.json", tmp_path / "draft.pptx")
    prs = Presentation(tmp_path / "draft.pptx")
    manifest = json.loads((tmp_path / "SLIDE_MANIFEST.json").read_text())
    assert len(prs.slides) == 55 and manifest["original_pair_count"] == 55
    assert all(page["page_kind"] == "comparison" and page["generated"] is None for page in manifest["slides"])
    assert manifest["slides"][-1]["provenance"]["source"]["commit"] == "historical"
    assert manifest["slides"][-1]["provenance"]["reference"]["commit"] == "imagerev"
    for slide in prs.slides:
        assert "* literal source retained in notes" in slide.notes_slide.notes_text_frame.text
        text = "\n".join(s.text for s in slide.shapes if s.has_text_frame)
        assert "models/bench unvalidated" in text and "does not prove full pin correspondence" in text


@pytest.mark.parametrize("arm", ["rules", "rules+r5+r7"])
def test_strict_runner_reuses_arm_builder_and_cli_budget_actual_saved_selection(tmp_path, monkeypatch, arm):
    from n2s.align_inputs import prepare_pair
    import r4_run_designer as shared
    import probe.m3.designer_search as search
    from scripts.run_align_review import generate_pair
    source = tmp_path / "source"
    source.mkdir()
    (source / "fixture.sp").write_text(".subckt CELL vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.ends CELL\n")
    meta = prepare_pair(source, {"id": "fixture", "primary_netlist": "fixture.sp", "images": []},
                        tmp_path / "prepared", decision={"source_file": "fixture.sp", "top": "CELL",
                        "scope": "declared_dut", "official_match_status": "unreviewed", "official_match_notes": []})
    actual_builder, actual_search = shared.build_arm, search.run_designer_method
    built, calls = [], []
    def builder(item, requested_arm, seed):
        result = actual_builder(item, requested_arm, seed)
        built.append((item["circuit"], requested_arm, result,
                      [(d.name, dict(d.pins), dict(d.params), d.model) for d in item["circuit"].devices]))
        return result
    def searched(ctx, cfg, intent, **kw):
        calls.append((ctx, cfg, intent, kw))
        return actual_search(ctx, cfg, intent, **kw)
    monkeypatch.setattr(shared, "build_arm", builder)
    monkeypatch.setattr(search, "run_designer_method", searched)
    monkeypatch.setattr(shared, "FV4", tmp_path / "must_not_read_fixed_twelve")
    rec = generate_pair(meta, tmp_path / "out", target=1, max_attempts=7, max_seconds=30, arm=arm)
    assert rec["generation"]["status"] == "passed", rec
    assert built[0][1] == arm and calls[0][0] is built[0][2][0]
    assert [(d.name, dict(d.pins), dict(d.params), d.model) for d in built[0][0].devices] == built[0][3]
    assert calls[0][3]["budget"].target == 1 and calls[0][3]["budget"].max_attempts == 7
    assert calls[0][3]["conventions"] == ("r5" if "+r5" in arm else "r4")
    assert calls[0][1].body_final == ("+r7" in arm)
    out = tmp_path / "out/fixture"
    row = json.loads((out / "search.json").read_text())
    assert row["selected_artifact"]["normalized_file"] == "selected_normalized.drawio"
    assert rec["selected_provenance"]["source_selection"] == "saved_final"
    assert row["final_artifact_metrics"]["draw_hash"] and not any(k.startswith("_") for k in row)
    assert (out / "candidates.json").is_file() and (out / "selected_normalized.drawio").is_file()


def test_failed_selection_binding_keeps_native_diagnostics_and_fails_case(tmp_path, monkeypatch):
    from n2s.align_inputs import prepare_pair
    import r4_export_deliverables as selection
    import verify_align_ngspice as native
    from scripts.run_align_review import generate_pair
    source = tmp_path / "source"
    source.mkdir()
    (source / "fixture.sp").write_text(".subckt CELL vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.ends CELL\n")
    meta = prepare_pair(source, {"id": "fixture", "primary_netlist": "fixture.sp", "images": []},
                        tmp_path / "prepared", decision={"source_file": "fixture.sp", "top": "CELL",
                        "scope": "declared_dut", "official_match_status": "unreviewed", "official_match_notes": []})
    meta["requires_registry"] = True
    monkeypatch.setattr(selection, "read_selected", lambda *a: (_ for _ in ()).throw(ValueError("snapshot mismatch")))
    seen = []
    def native_report(c, path, **kw):
        from n2s.align_inputs import align_registry
        assert kw["registry"] is align_registry
        seen.append(path)
        return {**{k: {"status": "passed"} for k in ("native", "structure", "name_bound", "ports", "pin_fidelity")},
                "simulation": {"status": "not_simulatable"}}
    monkeypatch.setattr(native, "verify_saved_drawing", native_report)
    rec = generate_pair(meta, tmp_path / "out", target=1, max_seconds=30)
    assert seen and rec["native_extraction"]["native"]["status"] == "passed"
    assert rec["selection_binding"]["status"] == "failed" and "snapshot mismatch" in rec["selection_binding"]["error"]
    assert rec["pipeline_status"] == rec["generation"]["status"] == "failed"


def test_original_39_source_records_are_available_for_legacy_deck():
    current = json.loads((ROOT / "data/align_pairs/manifest.json").read_text())
    legacy = json.loads((ROOT / "data/align_pairs/manifest_r5.json").read_text())
    assert len(legacy["pairs"]) == 39 and current["pairs"][:39] == legacy["pairs"]


def test_visible_status_keeps_actual_candidate_budget_scope():
    from scripts.make_align_review_slides import short_status
    status = short_status({"generation": {"status": "passed", "n_unique": 2, "target": 24,
                                          "budget_status": "time_limit"}})
    assert "Pool: 2/24 time_limit" in status
    assert "24/24" not in status


def test_supplement_caption_cannot_promote_strict_blocked_profile():
    from scripts.make_align_review_slides import short_status, df_caption
    record = {"generation": {"status": "blocked"}, "pipeline_status": "blocked",
              "supplemental_display": {"status": "passed"},
              "supplemental_generation": {"target": 4, "n_unique": 4, "budget_status": "target_reached"},
              "native_extraction": {"structure": {"status": "passed"}}}
    text = short_status(record)
    assert "Strict source: blocked" in text and "Supplemental structure: passed" in text
    assert "Original model simulation: unavailable" in text and "Pool: 4/4" in text
    assert "Generation: passed" not in text
    assert df_caption({"status": "computed_layout_only", "metrics": {"DF": .5, "n_common": 4, "n_ref": 5}}) == "0.500 (4/5 reference items)"
    assert df_caption({"status": "scope_mismatch", "metrics": {"DF": 1}}) == "not comparable (scope differs)"


def test_supplement_detail_views_enlarge_tall_diagram_without_cropping(tmp_path):
    from scripts.make_align_review_slides import detail_views
    png = tmp_path / 'tall.png'
    Image.new('RGB', (500, 1100), 'white').save(png)
    png.with_suffix('.svg').write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="1100" viewBox="0 0 500 1100">'
        '<path d="M20 0V1100" stroke="black"/><text x="25" y="50" font-size="10">BODY</text>'
        '<text x="25" y="1090" font-size="10">TAIL</text></svg>')
    assert not detail_views(png, tmp_path)
    views = detail_views(png, tmp_path, force=True)
    assert len(views) >= 2
    assert min(v['viewport'][1] for v in views) == 0
    assert max(v['viewport'][1] + v['viewport'][3] for v in views) == 1100
    assert all(v['minimum_font_px_at_1600'] >= 8 - 1e-6 for v in views)


def test_optional_validation_page_has_its_own_scope_and_hash_bound_plot(tmp_path):
    from scripts.make_align_review_slides import build
    case = tmp_path / "case"
    case.mkdir()
    (case / "source.sp").write_text("R1 a 0 1k\n")
    Image.new('RGB', (30, 30), 'white').save(case / 'ref.png')
    original = {'commit': 'source', 'pairs': [{'id': 'case', 'source_dir': 'case', 'primary_netlist': 'source.sp',
                 'images': [{'file': 'ref.png'}]}]}
    run = {'pairs': [{'id': 'case', 'source_preparation': {'input_status': 'blocked'},
                     'generation': {'status': 'blocked'}, 'pipeline_status': 'blocked'}]}
    (tmp_path / 'original.json').write_text(json.dumps(original))
    (tmp_path / 'run.json').write_text(json.dumps(run))
    validation = tmp_path / 'validation'
    validation.mkdir()
    Image.new('RGB', (300, 100), 'white').save(validation / 'response.png')
    digest = hashlib.sha256((validation / 'response.png').read_bytes()).hexdigest()
    (validation / 'SHA256SUMS.json').write_text(json.dumps({'files': [{'path': 'response.png', 'sha256': digest}]}))
    (validation / 'closure.json').write_text(json.dumps({k: {'status': 'passed'} for k in
        ['drawing', 'native', 'structure', 'name_bound', 'pin_fidelity', 'ports', 'simulation']}))
    index = {'scope': 'open_pdk_synthetic', 'passed': True,
             'final_binding_closure': {'accepted': True, 'report': 'closure.json'}, 'response_plot': 'response.png',
             'summary': {'compared_all_vector_values': 9, 'rejected_mutations': 2}}
    (validation / 'RUN_INDEX.json').write_text(json.dumps(index))
    build(tmp_path / 'original.json', tmp_path / 'run.json', tmp_path / 'review.pptx',
          validation_index=validation / 'RUN_INDEX.json')
    pages = json.loads((tmp_path / 'SLIDE_MANIFEST.json').read_text())
    assert pages['original_pair_count'] == 1 and len(pages['slides']) == 2
    assert pages['slides'][-1]['page_kind'] == 'validation_appendix' and pages['slides'][-1]['pair_id'] is None
    slide = Presentation(tmp_path / 'review.pptx').slides[-1]
    text = '\n'.join(s.text for s in slide.shapes if s.has_text_frame)
    assert 'synthetic SKY130' in text and '9 actual raw vector values' in text
    assert 'outside the 1-case comparison denominator' in text
    (validation / 'response.png').write_bytes(b'changed')
    with pytest.raises(ValueError, match='artifact hash'):
        build(tmp_path / 'original.json', tmp_path / 'run.json', tmp_path / 'bad.pptx',
              validation_index=validation / 'RUN_INDEX.json')


def test_original_source_context_error_cannot_inherit_old_native_pass_caption():
    from scripts.make_align_review_slides import short_status
    caption = short_status({'pipeline_status': 'passed', 'generation': {'status': 'passed', 'target': 24, 'n_unique': 24},
        'native_extraction': {'structure': {'status': 'passed'}}, 'original_source_validation': {'status': 'pending'}})
    assert 'Original source context: pending' in caption
    assert 'original-source acceptance unresolved' in caption
    assert 'Native structure: passed' not in caption


def test_hierarchy_child_is_hash_bound_and_keeps_fixed_budget_scope(tmp_path):
    from scripts.make_align_review_slides import build
    case = tmp_path / 'case'
    case.mkdir()
    (case / 'source.sp').write_text('.subckt top a b\nX1 a b child\n.ends\n.subckt child a b\nR1 a b 1k\n.ends\n')
    Image.new('RGB', (50, 50), 'white').save(case / 'ref.png')
    Image.new('RGB', (50, 50), 'white').save(case / 'child.png')
    (case / 'child.drawio').write_text('actual saved child')
    (case / 'child.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 50 50"/>')
    child = dict(key='child1', cell='child', ordered_ports=['a', 'b'], port_map={'a': 'a', 'b': 'b'},
                 **{k: str(case / ('child.' + k)) for k in ['drawio', 'svg', 'png']})
    child['sha256'] = {k: hashlib.sha256(Path(child[k]).read_bytes()).hexdigest() for k in ['drawio', 'svg', 'png']}
    original = {'commit': 'rev', 'pairs': [{'id': 'case', 'primary_netlist': 'source.sp', 'images': [{'file': 'ref.png'}]}]}
    run = {'pairs': [{'id': 'case', 'source_preparation': {'input_status': 'parsed', 'normalized_path': str(case / 'source.sp')},
        'generation': {'status': 'passed', 'target': 1, 'n_unique': 1}, 'pipeline_status': 'passed',
        'hierarchy_display': {'status': 'passed', 'children': [child],
            'flat_baseline_budget': {'target': 24, 'n_unique': 5, 'budget_status': 'time_limit'}}}]}
    (tmp_path / 'original.json').write_text(json.dumps(original))
    (tmp_path / 'run.json').write_text(json.dumps(run))
    build(tmp_path / 'original.json', tmp_path / 'run.json', tmp_path / 'review.pptx')
    pages = json.loads((tmp_path / 'SLIDE_MANIFEST.json').read_text())
    assert pages['original_pair_count'] == 1
    assert [p['page_kind'] for p in pages['slides']] == ['comparison', 'hierarchy_child']
    prs = Presentation(tmp_path / 'review.pptx')
    text = '\n'.join(s.text for slide in prs.slides for s in slide.shapes if s.has_text_frame)
    assert 'Fixed 1 candidate/page' in text and 'Flat baseline: 5/24 time_limit' in text
    assert 'Actual child implementation from source hierarchy' in text
    assert 'port_map' in prs.slides[-1].notes_slide.notes_text_frame.text
    (case / 'child.drawio').write_text('changed')
    with pytest.raises(ValueError, match='hierarchy child drawio bytes changed'):
        build(tmp_path / 'original.json', tmp_path / 'run.json', tmp_path / 'bad.pptx')


def test_detail_cache_preserves_distinct_pages_in_same_hierarchy_directory(tmp_path):
    from scripts.make_align_review_slides import detail_views
    paths = []
    for name in ['top', 'child']:
        png = tmp_path / (name + '.png')
        Image.new('RGB', (100, 100), 'white').save(png)
        png.with_suffix('.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            f'<text x="5" y="50" font-size="10">{name}</text></svg>')
        paths.append(detail_views(png, tmp_path, force=True)[0]['detail_image'])
    assert paths[0] != paths[1]
    assert all(Path(p).is_file() for p in paths)


def test_partial_hierarchy_view_is_derived_from_bound_actual_root_only(tmp_path):
    from scripts.make_align_review_slides import hierarchy_view
    svg = tmp_path / 'root.svg'
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100">'
        '<text x="5" y="40" font-size="12">core</text>'
        '<text x="140" y="40" font-size="12">context</text></svg>')
    view = {'name': 'core', 'scope': 'core only; context remains in complete source/root',
            'source_svg': str(svg), 'source_svg_sha256': hashlib.sha256(svg.read_bytes()).hexdigest(),
            'viewport': [0, 0, 100, 100]}
    result = hierarchy_view(view, svg, tmp_path)
    assert result['partial_view'] is True and result['viewport'] == [0, 0, 100, 100]
    assert Path(result['rendered_image']).is_file()
    with pytest.raises(ValueError, match='outside'):
        hierarchy_view({**view, 'viewport': [150, 0, 100, 100]}, svg, tmp_path)
    with pytest.raises(ValueError, match='actual complete'):
        hierarchy_view(view, tmp_path / 'another.svg', tmp_path)
    with pytest.raises(ValueError, match='bytes changed'):
        hierarchy_view({**view, 'source_svg_sha256': 'stale'}, svg, tmp_path)


def test_readable_child_implementation_does_not_add_redundant_detail_page(tmp_path):
    from scripts.make_align_review_slides import detail_views
    png = tmp_path / 'child.png'
    Image.new('RGB', (500, 600), 'white').save(png)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 {height}">'
    body = '<path d="M20 0V{height}" stroke="black"/><text x="25" y="50" font-size="11">BULK</text></svg>'
    png.with_suffix('.svg').write_text((svg + body).format(height=600))
    args = dict(display_size_px=(1520, 625), minimum_overview_font_px=8)
    assert detail_views(png, tmp_path, **args) == []
    png.with_suffix('.svg').write_text((svg + body).format(height=1600))
    assert detail_views(png, tmp_path, **args)


def test_actual_official_pdf_cropbox_selects_ota_and_complete_dtsa_page_one(tmp_path):
    import shutil
    if not shutil.which('pdftoppm'):
        pytest.skip('pdftoppm is needed for actual official PDF rendering')
    from scripts.make_align_review_slides import render_reference
    # Visio's declared CropBox contains only the OTA; its much larger MediaBox also contains an unrelated SC figure.
    ota = ROOT / 'data/align_pairs/a2019_telescopic_ota_visio/Switched_capacitor_filter_ota.pdf'
    image = render_reference(ota, tmp_path, 1)
    with Image.open(image) as im:
        assert .75 < im.width / im.height < .9
    # DTSA page1 is the complete14-MOS reference; page2 is a separate scratch figure.
    dtsa = ROOT / 'data/align_pairs/ex_double_tail_sense_amplifier/double_tail_sense_amplifier.pdf'
    image = render_reference(dtsa, tmp_path, 1)
    with Image.open(image) as im:
        assert 1.3 < im.width / im.height < 1.5
