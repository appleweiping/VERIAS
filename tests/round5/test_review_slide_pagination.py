"""Readable source pagination and an honestly labelled enlarged-detail appendix."""
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.util import Pt

from scripts.make_align_review_slides import (
    CODE_BOTTOM_IN, CODE_LINE_PT, CODE_SIZE, CODE_WIDTH_IN, build, code_font, detail_views, paginate_source,
)


def test_long_source_is_measured_pre_wrapped_and_bounded_in_height():
    source = "\n".join(f"M{n}\t" + "node_1234567890 " * 24 for n in range(70))
    pages = paginate_source(source)
    assert len(pages) > 1
    assert "".join(line for page in pages for line in page) == "".join(source.expandtabs(4).splitlines())
    for page in pages:
        assert len(page) * CODE_LINE_PT <= (CODE_BOTTOM_IN - 1.30 - .04) * 72 - CODE_LINE_PT
        assert all(code_font().getlength(line) <= (CODE_WIDTH_IN - .08) * 144 for line in page)
    assert len(paginate_source(source, 1.70)[0]) < len(pages[0])


def test_saved_deck_keeps_source_notes_placeholder_notice_and_fixed_spacing(tmp_path):
    pair_dir = tmp_path / "case"
    pair_dir.mkdir()
    source = "* Entire original source retained in notes\n" + "\n".join(
        f"M{i} " + "net_1234567 " * 8 for i in range(80))
    (pair_dir / "source.sp").write_text(source)
    Image.new("RGB", (100, 100), "white").save(pair_dir / "reference.png")
    original = {"commit": "original", "pairs": [{"id": "case", "source_dir": "official/case",
                 "primary_netlist": "source.sp", "images": [{"file": "reference.png"}]}]}
    prep = {"input_status": "parsed", "normalized_path": str(pair_dir / "source.sp"), "scope": "declared_dut",
            "n_devices": 80, "parameter_authority": "upstream_placeholder_context"}
    run = {"pairs": [{"id": "case", "source_preparation": prep, "pipeline_status": "blocked",
                      "generation": {"status": "failed", "reason": "No verified artifact",
                                     "target": 2, "n_unique": 2, "selected_idx": 1,
                                     "selection_profile": "review_wired"}}]}
    (tmp_path / "manifest.json").write_text(json.dumps(original))
    (tmp_path / "run.json").write_text(json.dumps(run))
    build(tmp_path / "manifest.json", tmp_path / "run.json", tmp_path / "review.pptx")
    prs = Presentation(tmp_path / "review.pptx")
    assert len(prs.slides) > 1
    visible_source = []
    for slide in prs.slides:
        assert source in slide.notes_slide.notes_text_frame.text
        assert 'Candidate search scope: {"n_unique": 2, "selected_idx": 1, "selection_profile": "review_wired", "target": 2}' \
            in slide.notes_slide.notes_text_frame.text
        assert any("Upstream placeholder sizing context; structural only" in s.text
                   for s in slide.shapes if s.has_text_frame)
        code, = (s for s in slide.shapes if s.has_text_frame and s.left < 914400
                 and s.text_frame.paragraphs[0].runs
                 and s.text_frame.paragraphs[0].runs[0].font.name == "DejaVu Sans Mono")
        assert not code.text_frame.word_wrap
        assert all(p.line_spacing == Pt(CODE_LINE_PT) for p in code.text_frame.paragraphs)
        assert all(p.runs[0].font.size == Pt(CODE_SIZE) for p in code.text_frame.paragraphs)
        visible_source.extend(code.text.splitlines())
    assert visible_source == [line for chunk in paginate_source(source, 1.70) for line in chunk]
    manifest = json.loads((tmp_path / "SLIDE_MANIFEST.json").read_text())
    assert all(row["candidate_scope"]["target"] == 2 for row in manifest["slides"])


def test_unreadable_overview_details_use_svg_geometry_and_cover_the_image(tmp_path):
    generated = tmp_path / "drawing.png"
    Image.new("RGB", (200, 40), "white").save(generated)
    generated.with_suffix(".svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="5000" height="300" viewBox="0 0 5000 300">'
        '<path d="M0 100H5000" stroke="black"/><text x="10" y="90" font-size="10">LEFT</text>'
        '<text x="4800" y="90" font-size="10">RIGHT</text></svg>')
    views = detail_views(generated, tmp_path)
    assert len(views) > 1
    assert min(v["viewport"][0] for v in views) == 0
    assert max(v["viewport"][0] + v["viewport"][2] for v in views) == 5000
    assert all(v["minimum_font_px_at_1600"] >= 8 - 1e-6 for v in views)
    assert all(Path(v["detail_image"]).is_file() for v in views)


def test_blocked_case_never_receives_invented_generated_details(tmp_path):
    assert detail_views(tmp_path / "absent.png", tmp_path) == []
