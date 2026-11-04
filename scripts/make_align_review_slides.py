"""Build a plain, evidence-driven netlist | generated | official review deck.

All 39 original IDs remain visible, including blocked/failed cases. Long netlists
continue on clearly labelled detail pages rather than becoming unreadably small.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import textwrap
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
CODE_FONT = "DejaVu Sans Mono"
CODE_SIZE = 9
CODE_LINE_PT = 11.5
CODE_WIDTH_IN = 4.8
CODE_BOTTOM_IN = 7.9
DETAIL_BOX = (.4, 1.3, 15.2, 6.25)
DETAIL_FONT_PX = 8


def textbox(slide, x, y, w, h, content, size=12, font="Arial", bold=False, *,
            word_wrap=True, line_height=None):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.word_wrap = word_wrap
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.margin_left = frame.margin_right = Inches(0.04)
    frame.margin_top = frame.margin_bottom = Inches(0.02)
    lines = content.splitlines() or [""]
    for i, line in enumerate(lines):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.space_before = p.space_after = Pt(0)
        p.line_spacing = Pt(line_height) if line_height else 1.05
        run = p.add_run()
        run.text = line
        run.font.name, run.font.size, run.font.bold = font, Pt(size), bold
        run.font.color.rgb = RGBColor(20, 20, 20)
    return shape


@lru_cache(maxsize=1)
def code_font():
    # Same installed font as the PPT uses, measured at twice 72-dpi point resolution.
    return ImageFont.truetype("DejaVuSansMono.ttf", CODE_SIZE * 2)


def paginate_source(full_text, top=1.30):
    inner_px = (CODE_WIDTH_IN - .08) * 144
    width = int(inner_px / code_font().getlength("M")) - 1
    lines = []
    for line in full_text.splitlines():
        if not line.strip() or line.lstrip().startswith(("*", "//")):
            continue
        lines.extend(textwrap.wrap(line.expandtabs(4), width=width, replace_whitespace=False,
                                   drop_whitespace=False, break_on_hyphens=False) or [""])
    if any(code_font().getlength(line) > inner_px for line in lines):
        raise ValueError("Source text exceeds its measured monospace panel width")
    # Fixed paragraph leading, physical margins, and an extra baseline of clearance above the footer.
    capacity = math.floor(((CODE_BOTTOM_IN - top - .04) * 72 - CODE_LINE_PT) / CODE_LINE_PT)
    if capacity < 1:
        raise ValueError("Source panel has no room for a line")
    return [lines[i:i + capacity] for i in range(0, len(lines), capacity)] or [["(empty input)"]]


def detail_views(generated, cache):
    """Enlarge only the demonstrably unreadable overviews, using existing SVG geometry, never the tiny PNG."""
    if not generated.is_file():
        return []
    svg = generated.with_suffix(".svg")
    if not svg.is_file():
        return []
    root = ET.fromstring(svg.read_text(encoding="utf-8"))
    x0, y0, width, height = map(float, root.get("viewBox").split())
    sizes = [float(t.get("font-size")) for t in root.iter("{http://www.w3.org/2000/svg}text")
             if t.text and t.get("font-size")]
    if not sizes:
        return []
    font_size = min(sizes)
    overview_px = font_size * min(480 / width, 600 / height)
    if overview_px >= 2:
        return []
    import cairosvg

    max_w = DETAIL_BOX[2] * 100 * font_size / DETAIL_FONT_PX
    max_h = DETAIL_BOX[3] * 100 * font_size / DETAIL_FONT_PX
    overlap_x, overlap_y = min(60, max_w * .05), min(60, max_h * .05)
    cols = max(1, math.ceil((width - overlap_x) / (max_w - overlap_x)))
    rows = max(1, math.ceil((height - overlap_y) / (max_h - overlap_y)))
    tile_w = (width + (cols - 1) * overlap_x) / cols
    tile_h = (height + (rows - 1) * overlap_y) / rows
    views = []
    for row in range(rows):
        for col in range(cols):
            vx, vy = x0 + col * (tile_w - overlap_x), y0 + row * (tile_h - overlap_y)
            root.set("viewBox", f"{vx} {vy} {tile_w} {tile_h}")
            root.set("width", str(tile_w))
            root.set("height", str(tile_h))
            scale = min(DETAIL_BOX[2] * 100 / tile_w, DETAIL_BOX[3] * 100 / tile_h)
            dest = cache / f"{generated.parent.name}_detail_r{row + 1}_c{col + 1}.png"
            cairosvg.svg2png(bytestring=ET.tostring(root), write_to=str(dest),
                            output_width=round(tile_w * scale * 3), background_color="white")
            with Image.open(dest) as image:
                ink = ImageChops.difference(image.convert("RGB"), Image.new("RGB", image.size, "white"))
                if not ink.getbbox():
                    continue  # Only completely empty whitespace is omitted; wires and text remain evidence.
            views.append({"detail_image": str(dest), "source_svg": str(svg),
                          "viewport": [vx, vy, tile_w, tile_h], "grid": [row + 1, col + 1, rows, cols],
                          "minimum_font_px_at_1600": font_size * scale,
                          "overview_minimum_font_px_at_1600": overview_px})
    return views


def render_reference(source, cache, page=1):
    was_pdf = source.suffix.lower() == ".pdf"
    if was_pdf:
        dest = cache / (source.parent.name + "_" + source.stem + f"_page{page}")
        subprocess.run(["pdftoppm", "-f", str(page), "-singlefile", "-scale-to", "2400", "-png",
                        str(source), str(dest)], check=True, capture_output=True)
        source = dest.with_suffix(".png")
    with Image.open(source) as image:
        image = image.convert("RGB")
        if was_pdf:
            # Some official PDFs contain only a circuit near the bottom of a
            # full-page printer frame. Remove an isolated perimeter-only frame
            # before whitespace cropping, never a component entering the page.
            import numpy as np
            from scipy.ndimage import find_objects, label
            pixels = np.array(image)
            ink = pixels.min(axis=2) < 220
            labels, _ = label(ink)
            objects = find_objects(labels)
            py, px = max(2, image.height // 50), max(2, image.width // 50)
            for idx, bounds in enumerate(objects, 1):
                if bounds is None:
                    continue
                yy, xx = bounds
                if xx.start == 0 and yy.start == 0 and xx.stop == image.width and yy.stop == image.height:
                    component = labels == idx
                    if not component[py:-py, px:-px].any():
                        pixels[component] = 255
            image = Image.fromarray(pixels)
        box = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
        if box:
            x0, y0, x1, y1 = box
            image = image.crop((max(x0 - 10, 0), max(y0 - 10, 0),
                                min(x1 + 10, image.width), min(y1 + 10, image.height)))
        dest = cache / (source.parent.name + "_" + source.stem + "_trim.png")
        image.save(dest)
    return dest


def picture(slide, path, x, y, w, h):
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                             width=Inches(pw), height=Inches(ph))


def short_status(record):
    gen = record.get("generation", {})
    status = gen.get("status", "not_run")
    presentation = record.get("presentation", {})
    parts = ["Saved/native checks: " + record.get("pipeline_status", "not_run"), "Generation: " + status]
    if presentation.get("status"):
        parts.append("Saved file: " + str(presentation.get("reverified", False)))
        parts.append("Visibility: " + str(presentation.get("visible_full", False)))
    native = record.get("native_extraction", {})
    if "structure" in native:
        parts.append("Native structure: " + native["structure"].get("status", "not_run"))
        port_status = native["ports"].get("status", "not_run")
        parts.append("Source ports: " + ("not declared" if port_status == "not_declared" else port_status))
    simulation = record.get("simulation", {}).get("status", "not_run")
    parts.append("ngspice: " + ("no model/bench" if simulation == "not_simulatable" else simulation))
    return " | ".join(parts)


def build(original_manifest, run_manifest, output, pair_check=None):
    original = json.loads(original_manifest.read_text(encoding="utf-8"))
    run = json.loads(run_manifest.read_text(encoding="utf-8"))
    records = {r["id"]: r for r in run["pairs"]}
    audits = {}
    if pair_check and pair_check.is_file():
        audits = {r["id"]: r for r in json.loads(pair_check.read_text(encoding="utf-8"))["pairs"]}
    pairs = original["pairs"]
    if len({p["id"] for p in pairs}) != len(pairs):
        raise ValueError("original manifest has duplicate IDs")
    if set(records) != {p["id"] for p in pairs}:
        raise ValueError("review deck requires a completed status record for every original pair")
    # Put the small, inspectable DUTs first, while retaining all original IDs.
    pairs = sorted(pairs, key=lambda p: (
        records[p["id"]]["source_preparation"].get("n_devices", 1000000), p["id"]))
    output.parent.mkdir(parents=True, exist_ok=True)
    cache = output.parent / "slide-assets"
    cache.mkdir(exist_ok=True)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(16), Inches(9)
    slide_manifest = []
    appendix = []
    for pair in pairs:
        pid = pair["id"]
        rec = records[pid]
        prep = rec["source_preparation"]
        audit = audits.get(pid, {})
        pair_dir = original_manifest.parent / pid
        source = Path(prep.get("normalized_path", ""))
        if prep.get("input_status") != "parsed" or not source.is_file():
            source = pair_dir / pair["primary_netlist"]
        full_text = source.read_text(encoding="utf-8", errors="replace")
        placeholder = prep.get("parameter_authority") == "upstream_placeholder_context"
        source_top = 1.70 if placeholder else 1.30
        chunks = paginate_source(full_text, source_top)
        selected_reference = prep.get("reference_image")
        audited_reference = Path(audit["reference_image"]).name if audit.get("reference_image") else None
        if audited_reference and selected_reference and audited_reference != selected_reference:
            raise ValueError(f"{pid}: prepared and visually audited reference choices differ")
        selected_reference = audited_reference or selected_reference
        available = {entry["file"] for entry in pair["images"]}
        if selected_reference is None:
            if len(available) != 1:
                raise ValueError(f"{pid}: multiple official images require an explicit reference_image decision")
            selected_reference = next(iter(available))
        if selected_reference not in available:
            raise ValueError(f"{pid}: reference_image is not in the original source manifest")
        reference_file = pair_dir / selected_reference
        reference_page = audit.get("reference_page", audit.get("page", prep.get("reference_page", 1)))
        reference = render_reference(reference_file, cache, reference_page)
        generated = Path(rec.get("artifacts", {}).get("png", ""))
        details = detail_views(generated, cache)
        scope_note = prep.get("official_match_notes", [])
        if isinstance(scope_note, list):
            scope_note = "; ".join(scope_note)
        reference_status = audit.get("status", prep.get("official_match_status", "unreviewed"))
        reference_label = {"visible_topology_match": "visible topology only", "core_only": "core only",
                           "mismatch": "source/reference conflict", "unresolved": "not resolved"}.get(
                               reference_status, reference_status)
        if audit:
            scope_note = audit.get("reference_scope", scope_note)
        generation = rec.get("generation", {})
        candidate_scope = {key: generation[key] for key in
                           ("target", "n_unique", "selected_idx", "budget_status", "selection_profile", "tree_heuristic")
                           if key in generation}
        notes = (
            "Pair: " + pid + "\nOriginal source: " + str(pair_dir / pair["primary_netlist"]) +
            "\nDisplayed source: " + str(source) + "\nOfficial reference: " + str(reference_file) +
            "\nCandidate search scope: " + json.dumps(candidate_scope, sort_keys=True) +
            "\nFull displayed netlist:\n" + full_text + "\n\nStatus:\n" + json.dumps(rec, indent=2) +
            "\n\nVisual reference audit (provisional):\n" + json.dumps(audit, indent=2, ensure_ascii=False))
        common = {"pair_id": pid, "source": str(source), "reference": str(reference_file),
                  "reference_page": reference_page, "reference_review": reference_status,
                  "generated": str(generated) if generated.is_file() else None,
                  "generation_status": rec["generation"]["status"], "candidate_scope": candidate_scope}
        if details:
            appendix.append((common, details, notes, rec))
        for part, chunk in enumerate(chunks):
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            title = pid + (f" — netlist continuation {part + 1}/{len(chunks)}" if part else "")
            textbox(slide, .35, .20, 15.3, .55, title, 18, bold=True)
            source_label = ("Audited DUT netlist" if prep.get("scope") == "declared_dut"
                            else "Audited netlist (whole deck)")
            textbox(slide, .4, .88, 4.8, .3, source_label if prep["input_status"] == "parsed"
                    else "Original netlist (blocked input)", 13, bold=True)
            if placeholder:
                textbox(slide, .4, 1.15, 4.8, .42,
                        "Upstream placeholder sizing context; structural only", 9, bold=True)
            textbox(slide, 5.6, .88, 4.8, .3, "Our generated schematic", 13, bold=True)
            textbox(slide, 10.8, .88, 4.8, .3, "Official ALIGN reference", 13, bold=True)
            textbox(slide, .4, source_top, CODE_WIDTH_IN, CODE_BOTTOM_IN - source_top,
                    "\n".join(chunk), CODE_SIZE, CODE_FONT, word_wrap=False, line_height=CODE_LINE_PT)
            if generated.is_file():
                picture(slide, generated, 5.6, 1.30, 4.8, 6.0)
            else:
                reason = rec.get("generation", {}).get("error") or rec.get("generation", {}).get("reason") \
                    or prep.get("blocked_reason") or "No verified generated artifact"
                reason_lines = textwrap.wrap(str(reason).replace("\n", " "), width=48)
                if len(reason_lines) > 12:
                    reason_lines = reason_lines[:12] + ["... Full diagnostics are retained in the case report."]
                textbox(slide, 5.7, 2.3, 4.6, 3.8, "\n".join(reason_lines), 12)
            picture(slide, reference, 10.8, 1.30, 4.8, 6.0)
            textbox(slide, 5.6, 7.35, 10.0, .62,
                    "Reference review: " + reference_label +
                    ("; " + scope_note if scope_note else "") +
                    (". Overview only; enlarged excerpts in appendix. Layout readability is not established."
                     if details else ". Visual audit is provisional."), 9)
            textbox(slide, .4, 8.02, 15.2, .35, short_status(rec), 9)
            textbox(slide, .4, 8.43, 15.2, .34,
                    f"ALIGN {original['commit'][:12]} | {pair['source_dir']} | "
                    f"source preserved; page {len(prs.slides)}", 8)
            slide.notes_slide.notes_text_frame.text = notes
            slide_manifest.append({**common, "slide": len(prs.slides), "part": part + 1,
                                   "parts": len(chunks), "page_kind": "comparison" if not part else "source_continuation",
                                   "source_lines": len(chunk), "source_line_spacing_pt": CODE_LINE_PT})
    # Preserve the ordinary three-column case browsing order; enlarged technical excerpts follow every case.
    for common, details, notes, rec in appendix:
        for index, detail in enumerate(details, 1):
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            textbox(slide, .35, .20, 15.3, .55,
                    f"{common['pair_id']} — generated detail {index}/{len(details)}", 18, bold=True)
            textbox(slide, .4, .88, 15.2, .3,
                    "Existing generated geometry, enlarged excerpt; full three-column comparison appears earlier.", 12)
            picture(slide, Path(detail["detail_image"]), *DETAIL_BOX)
            x, y, w, h = detail["viewport"]
            textbox(slide, .4, 7.60, 15.2, .33,
                    f"SVG viewport x={x:.0f}, y={y:.0f}, width={w:.0f}, height={h:.0f}. "
                    "Excerpts retain the original layout; electrical checks do not establish readability.", 9)
            textbox(slide, .4, 8.02, 15.2, .35, short_status(rec), 9)
            textbox(slide, .4, 8.43, 15.2, .34,
                    f"ALIGN {original['commit'][:12]} | generated detail appendix | page {len(prs.slides)}", 8)
            slide.notes_slide.notes_text_frame.text = notes + "\n\nGenerated excerpt:\n" + json.dumps(detail, indent=2)
            slide_manifest.append({**common, **detail, "slide": len(prs.slides), "page_kind": "generated_detail",
                                   "part": None, "parts": None, "detail_part": index, "detail_parts": len(details)})
    prs.save(output)
    check = Presentation(output)
    if len(check.slides) != len(slide_manifest):
        raise ValueError("saved PPTX slide count differs")
    (output.parent / "SLIDE_MANIFEST.json").write_text(json.dumps({
        "original_pair_count": len(pairs), "slides": slide_manifest,
        "meaning": "Evidence review deck, including failures and unreviewed official correspondence",
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {output}: {len(pairs)} original pairs, {len(check.slides)} slides")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--original", type=Path, default=ROOT / "data/align_pairs/manifest.json")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pair-check", type=Path, default=ROOT / "data/align_pairs/pair_check.json")
    args = ap.parse_args()
    build(args.original, args.run, args.out, args.pair_check)


if __name__ == "__main__":
    main()
