"""Round 4: slides of the ALIGN-Ref TEST circuits - the SPICE netlist on the left, the generated schematic on the right.

The style follows the earlier deck (E:/DAC_ANCHOR/slides/Netlist2Schematic_12_Slides.pptx): white 13.33 x 7.5 in
slides, bold black titles over a thin rule, a grey netlist box, the drawing on the right, a source line and the page
number at the bottom. Drawings are the round-4 deliverables (rule-intent designer-aware search, seed 0, production
display copy with node names; results/round4_final/deliverables_rules_s0/). Netlists are the ALIGN-public input decks
(results/round3b_final/formal_v4/inputs/); comment lines are omitted and parameters shared by every device are
printed once under the box. Facts (certificate, independent check, DF) come from MANIFEST.json, the analysis CSVs
and summary.json; nothing is typed by hand.

usage: python scripts/r4_make_slides.py --out DECK.pptx [--jobs results/round4_final/designer_jobs.csv]
       [--img-dir results/round4_final/deliverables_rules_s0/png3000]
       (designer_jobs.csv = copy of runs/r4_final/designer/analysis/jobs.csv from the server)
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import tempfile
from pathlib import Path

from PIL import Image, ImageChops
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
R4 = ROOT / "results/round4_final"
DECKS = ROOT / "results/round3b_final/formal_v4/inputs"
IMG = R4 / "deliverables_rules_s0"          # rendered drawings (main --img-dir: higher-resolution renders)
TEST = [("five_transistor_ota", "Five-transistor OTA"), ("sc_dc_dc_converter", "Switched-capacitor DC-DC converter"),
        # (titles are '<name> (TEST)'; keep names short enough for one 30 pt line)
        ("current_mirror_ota", "Current-mirror OTA"), ("cascode_current_mirror_ota", "Cascode current-mirror OTA"),
        ("telescopic_ota_with_bias", "Telescopic OTA with bias network")]
# extra ALIGN-public examples (results/round4_extra; no designer drawing, so no DF), simplest first
EXTRA_DIR = ROOT / "results/round4_extra"
EXTRA = [("inverter_v1", "CMOS inverter"), ("common_source", "Common-source amplifier"),
         ("inverter_v3", "Inverter with an extra NMOS"), ("block_spacing_bug", "Differential pair with tail"),
         ("buffer", "Two-inverter buffer"), ("vga_stage", "VGA gain stage with switch"),
         ("five_transistor_ota_Bulk", "Five-transistor OTA, bulk variant"),
         ("five_transistor_ota_high_frequency", "Five-transistor OTA with bias mirror"),
         ("inverter_current_starved", "Current-starved inverter"),
         ("single_to_differential_converter", "Single-to-differential converter"),
         ("telescopic_ota_multi_connection", "Telescopic OTA, multi-connection"),
         ("telescopic_ota_guard_ring", "Telescopic OTA, guard-ring variant"),
         ("adder", "Analog adder"), ("powertrain_thermo", "Thermometer-coded power train"),
         ("fixed_height", "Logic chain (NAND, INV, BUF cells)"), ("VCO_type2_65", "Ring VCO, eight stages"),
         ("powertrain", "Power-train cell")]
SANS, MONO = "Arial", "Consolas"
INK, RULE, MUTED, BOX, BLUE = "111111", "222222", "555555", "F4F4F4", "1F5FA8"
W, H = 13.333, 7.5
X0, XR = 0.58, 12.75                      # left margin, right edge of content (old deck)
CHAR_EM, LINE_EM = 0.55, 1.18             # Consolas advance and line pitch, in ems


def rgb(h):
    return RGBColor.from_string(h)


def text(slide, x, y, w, h, runs, size, bold=False, color=INK, font=SANS, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None):
    """A text box; `runs` is a string or a list of lines (each a string or a list of (text, overrides) runs)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = runs if isinstance(runs, list) else [runs]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for t, o in (line if isinstance(line, list) else [(line, {})]):
            r = p.add_run()
            r.text = t
            f = r.font
            f.name, f.size, f.bold = o.get("font", font), Pt(o.get("size", size)), o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = rgb(o.get("color", color))
    return tb


def frame(slide, title, source, page):
    """Title, rule, source line and page number: identical position on every content slide."""
    text(slide, X0, 0.44, XR - X0, 0.65, title, 30, bold=True, name="title", anchor=MSO_ANCHOR.BOTTOM)
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X0), Inches(1.29), Inches(XR - X0), Inches(0.02))
    rule.fill.solid()
    rule.fill.fore_color.rgb = rgb(RULE)
    rule.line.fill.background()
    rule.shadow.inherit = False
    rule.name = "header-rule"
    text(slide, X0, 6.96, 11.4, 0.25, source, 10.5, color=MUTED, name="source-footer")
    text(slide, 12.25, 6.93, 0.5, 0.29, f"{page:02d}", 12, color="444444", align=PP_ALIGN.RIGHT, name="page-number")


def netlist_lines(path: Path):
    """Device lines of a deck with comments dropped, `+` continuations for long headers, and the key=value
    parameters shared by every device moved to one note."""
    raw = [re.sub(r"=\s+", "=", ln.strip()) for ln in path.read_text(encoding="utf-8").splitlines()]
    raw = [ln for ln in raw if ln and not ln.startswith("*") and ln.upper() != ".END"]
    devs = [ln for ln in raw if ln[:1].lower() == "m"]           # MOS lines: the parameters shared by every MOS
    kv = [dict(t.split("=", 1) for t in ln.split() if "=" in t) for ln in devs]
    shared = {k: v for k, v in kv[0].items() if all(d.get(k) == v for d in kv)} if kv else {}
    out = []
    for ln in raw:
        if ln.startswith("."):
            toks, cur = ln.split(), ""
            for t in toks:                       # wrap long .subckt headers with SPICE continuations
                if len(cur) + len(t) + 1 > 52 and cur:
                    out.append(cur)
                    cur = "+ " + t
                else:
                    cur = (cur + " " + t).strip()
            out.append(cur)
        else:
            mos = ln[:1].lower() == "m"
            out.append(" ".join(t for t in ln.split() if not (mos and "=" in t and t.split("=", 1)[0] in shared)))
    note = " ".join(f"{k}={v}" for k, v in shared.items())
    return out, note


def layout_netlist(lines, w, h):
    """Largest Consolas size (16 -> 9.5 pt) and column count (1 or 2) at which the lines fit a w x h inch box."""
    for size in (16, 15, 14, 13, 12, 11.5, 11, 10.5, 10, 9.5):
        for cols in (1, 2):
            per = -(-len(lines) // cols)
            cw = (w - 0.3 - 0.25 * (cols - 1)) / cols
            if max(len(s) for s in lines) * CHAR_EM * size / 72 <= cw and per * LINE_EM * size / 72 <= h - 0.3:
                return size, cols
    return 9.5, 2


def trimmed(png: Path, tmp: Path) -> Path:
    """Copy of a rendered drawing with its white border trimmed (12 px kept)."""
    im = Image.open(png).convert("RGB")
    bbox = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        im = im.crop((max(0, x0 - 12), max(0, y0 - 12), min(im.width, x1 + 12), min(im.height, y1 + 12)))
    out = tmp / png.name
    im.save(out)
    return out


def df_seed(rows, cid, arm, seed="0"):
    v = [float(r["sel_DF"]) for r in rows if r["cid"] == "al_" + cid and r["arm"] == arm and r["seed"] == seed
         and r.get("sel_DF")]
    return v[0] if v else None


def example_slide(prs, page, cid, name, facts, tmp, deck_dir=None, img_dir=None, tag="TEST",
                  out_rel="results/round4_final/deliverables_rules_s0"):
    """Netlist left, drawing right, facts block. facts: netgen, names, df/df_r3b (None: no designer reference),
    n_dev (optional: flattened device count; default = device lines of the deck)."""
    decks, imgs = Path(deck_dir or DECKS), Path(img_dir or IMG)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    n_dev = facts.get("n_dev") or len([1 for ln in (decks / f"{cid}.sp").read_text(encoding="utf-8").splitlines()
                                       if ln[:1].lower() in "mrcxlvi" and ln.strip()])
    frame(s, f"{name} ({tag})",
          f"Input: ALIGN-public deck ({cid}.sp, comments omitted)   Output: {out_rel}/{cid}.drawio", page)
    img = trimmed(imgs / f"{cid}.png", tmp)
    iw, ih = Image.open(img).size
    top, bottom, gap = 2.05, 6.75, 0.45
    lines, note = netlist_lines(decks / f"{cid}.sp")
    # Wide drawings: the facts block sits under the drawing and the netlist gets the full height.
    # Tall drawings: the drawing gets the full height and the facts sit under the netlist.
    wide = iw / ih >= 1.2
    facts_h = 1.0
    img_avail_h = (bottom - top - facts_h - 0.15) if wide else (bottom - top)
    img_w = min(img_avail_h * iw / ih, 6.6 if wide else 7.0)
    left_w = XR - X0 - img_w - gap
    if left_w < 5.0:                            # keep the netlist at least 5 in wide
        left_w = 5.0
        img_w = XR - X0 - left_w - gap
    img_h = img_w * ih / iw
    xr = X0 + left_w + gap
    text(s, X0, 1.55, left_w, 0.4, f"SPICE netlist ({n_dev} device{'s' if n_dev != 1 else ''})", 18, bold=True,
         name="input-label")
    box_h = (bottom - top - (0.4 if note else 0)) if wide else (bottom - top - facts_h - 0.15 - (0.55 if note else 0))
    size, cols = layout_netlist(lines, left_w, box_h)
    per = -(-len(lines) // cols)
    used_h = per * LINE_EM * size / 72 + 0.3
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X0), Inches(top), Inches(left_w), Inches(used_h))
    bg.fill.solid()
    bg.fill.fore_color.rgb = rgb(BOX)
    bg.line.fill.background()
    bg.shadow.inherit = False
    bg.name = "netlist-box"
    cw = (left_w - 0.3 - 0.25 * (cols - 1)) / cols
    for c in range(cols):
        chunk = lines[c * per:(c + 1) * per]
        if chunk:
            text(s, X0 + 0.15 + c * (cw + 0.25), top + 0.15, cw, used_h - 0.3, chunk, size, font=MONO,
                 name=f"netlist-col{c + 1}")
    if note:
        text(s, X0, top + used_h + 0.12, left_w, 0.3,
             [[("Every MOS device also has ", {}), (note, {"font": MONO, "size": 11})]], 12, color=MUTED, name="shared")
    # a tall, narrow drawing leaves a narrow column: the long heading would wrap into the drawing
    text(s, xr, 1.55, XR - xr, 0.4, "Generated schematic" if XR - xr >= 2.7 else "Schematic", 18, bold=True,
         name="output-label")
    pic = s.shapes.add_picture(str(img), Inches(xr + (XR - xr - img_w) / 2), Inches(top), Inches(img_w), Inches(img_h))
    pic.name = "schematic"
    ng = {"MATCH": "Netgen MATCH", "MATCH_PROPERTY_ERRORS": "Netgen: connectivity matches, expressions not evaluated",
          "MISMATCH": "Netgen: see name-bound check"}.get(facts["netgen"], facts["netgen"])
    rows = [[("Certified ", {"bold": True}), ("from the saved file \u2713", {})],
            [("Independent check ", {"bold": True}), (facts.get("indep") or f"xschem + name-bound \u2713   {ng}", {})]]
    if facts.get("df") is not None:
        rows.append([("DF vs designer drawing ", {"bold": True}), (f"{facts['df']:.2f}", {"bold": True, "color": BLUE}),
                     (f"   (earlier system {facts['df_r3b']:.2f})", {"color": MUTED})])
    if facts["names"]:
        rows.append([("Node names ", {"bold": True}),
                     (f"{facts['names']} internal nodes named", {"color": BLUE, "italic": True})])
    if wide:
        fx, fy, fw = xr, top + img_h + 0.2, XR - xr
    else:                                       # under the netlist box and its note, never touching the note
        fx, fy, fw = X0, max(bottom - facts_h + 0.05, top + used_h + (0.55 if note else 0.15)), left_w
    text(s, fx, fy, fw, facts_h, rows, 12.5, name="facts")
    common = (f"Left: the ALIGN-public input deck. Right: the selected drawing of the designer-aware search with "
              f"rule intent, seed 0, as the production display copy (junction labels for nodes with three or more "
              f"pins, blue italic names for the other internal nodes).")
    if facts.get("df") is not None:
        s.notes_slide.notes_text_frame.text = (
            f"{name} ({cid}), an ALIGN-Ref TEST circuit: its designer reference was scored only after the "
            f"configuration was frozen. {common} DF {facts['df']:.2f} vs {facts['df_r3b']:.2f} for the earlier R3b "
            f"control at the same seed.")
    else:
        s.notes_slide.notes_text_frame.text = (
            f"{name} ({cid}), an extra ALIGN-public example with no designer drawing in ALIGN, so no DF. {common}")


def detail_slide(prs, page, cid, name, tmp):
    """Large drawings: the whole drawing at full height with two marked regions, and the two regions enlarged.
    Nothing is redrawn: the crops are cut from the same rendered file."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, f"{name}: drawing detail", f"Crops of a 3000 px render of results/round4_final/deliverables_rules_s0/{cid}.svg (no redrawing)",
          page)
    img = trimmed(IMG / f"{cid}.png", tmp)
    full = Image.open(img)
    iw, ih = full.size
    top, avail_h = 1.6, 5.15
    fw = avail_h * iw / ih
    s.shapes.add_picture(str(img), Inches(X0), Inches(top), Inches(fw), Inches(avail_h)).name = "full-drawing"
    halves = [("Upper part", 0.0, 0.56), ("Lower part", 0.44, 1.0)]
    xr = X0 + fw + 0.5
    cw = (XR - xr - 0.35) / 2
    for k, (label, a, b) in enumerate(halves):
        crop = full.crop((0, int(a * ih), iw, int(b * ih)))
        path = tmp / f"{cid}_part{k}.png"
        crop.save(path)
        ch = cw * crop.height / crop.width
        if ch > avail_h - 0.5:
            ch = avail_h - 0.5
        cwid = ch * crop.width / crop.height
        x = xr + k * (cw + 0.35)
        text(s, x, top, cw, 0.35, label, 16, bold=True, name=f"part{k + 1}-label")
        pic = s.shapes.add_picture(str(path), Inches(x), Inches(top + 0.45), Inches(cwid), Inches(ch))
        pic.line.color.rgb = rgb(BLUE)
        pic.line.width = Pt(1.25)
        pic.name = f"part{k + 1}"
        mark = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X0), Inches(top + a * avail_h), Inches(fw),
                                  Inches((b - a) * avail_h))
        mark.fill.background()
        mark.line.color.rgb = rgb(BLUE)
        mark.line.width = Pt(1.25)
        mark.shadow.inherit = False
        mark.name = f"mark{k + 1}"
    s.notes_slide.notes_text_frame.text = (
        f"{name}: the 36-device drawing is tall, so the previous slide shows it small. Left: the whole drawing; right: "
        f"its upper and lower parts enlarged from the same image (the parts overlap by 12% of the height).")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", default=str(R4 / "designer_jobs.csv"),
                    help="copy of runs/r4_final/designer/analysis/jobs.csv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--img-dir", default="", help="PNG renders of the same drawings (e.g. 3000 px from the .svg)")
    a = ap.parse_args()
    global IMG
    if a.img_dir:
        IMG = Path(a.img_dir)
    rows = list(csv.DictReader(open(a.jobs, encoding="utf-8")))
    pools = list(csv.DictReader(open(R4 / "r4_pools_jobs.csv", encoding="utf-8")))
    man = {m["circuit"]: m for m in json.loads((R4 / "deliverables_rules_s0/MANIFEST.json").read_text(encoding="utf-8"))}
    summ = json.loads((R4 / "summary.json").read_text(encoding="utf-8"))
    facts = {}
    for cid, _ in TEST:
        m = man[cid]
        facts[cid] = {"df": df_seed(rows, cid, "rules"), "df_r3b": df_seed(pools, cid, "anchor_v3_twinE"),
                      "netgen": m["native_netgen"], "names": m["node_names"] + m["junction_names"],
                      "ok": m["presentation_ok"] and m["reverify_verified"] and m["native_name_bound"]}
        assert facts[cid]["ok"], cid

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # 1 title
        s = prs.slides.add_slide(prs.slide_layouts[6])
        text(s, X0, 1.45, 9, 0.9, "Netlist2Schematic", 44, bold=True, name="title")
        text(s, X0, 2.45, 9, 0.5, "ANCHOR, round 4", 22, bold=True, name="subtitle")
        text(s, X0, 3.15, 10, 1.0, ["ALIGN TEST circuits: SPICE netlist in,", "verified, designer-aware schematic out"],
             26, name="tagline")
        text(s, X0, 5.0, 6, 0.4, "Weiping Yan", 18, name="author")
        text(s, X0, 5.45, 6, 0.4, "Research meeting", 16, color=MUTED, name="occasion")
        text(s, X0, 6.96, 11.4, 0.25, "Results: results/round4_final/ (main branch, October 19, 2026; port terminals "
             "kept off gate bars)", 10.5, color=MUTED, name="source-footer")
        text(s, 12.25, 6.93, 0.5, 0.29, "01", 12, color="444444", align=PP_ALIGN.RIGHT, name="page-number")

        # 2 what the drawings are
        s = prs.slides.add_slide(prs.slide_layouts[6])
        frame(s, "How each drawing on the following slides is made",
              "Designer-aware search, rule intent, seed 0; paper/r4 (draft), refine-logs/round4/HANDOFF.md", 2)
        steps = [("Parse", "strict SPICE front end"), ("Recognize", "rails, matched pairs, stages"),
                 ("Designer intent", "stacking, symmetry, port sides, label nets"),
                 ("Search", "CP-SAT placement + router, 24 distinct drawings"),
                 ("Select", "certified drawings ranked by the designer cost"),
                 ("Check", "xschem + Netgen + name-bound, node names")]
        bw, by, step = 1.86, 1.85, (XR - X0 - 1.86) / 5
        for i, (head, body) in enumerate(steps):
            x = X0 + i * step
            card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(by), Inches(bw), Inches(2.0))
            card.adjustments[0] = 0.08
            card.fill.solid()
            card.fill.fore_color.rgb = rgb("EAF0F7" if i in (2, 4) else BOX)
            card.line.fill.background()
            card.shadow.inherit = False
            card.name = f"step{i + 1}"
            text(s, x + 0.15, by + 0.15, bw - 0.3, 0.6, f"{i + 1}  {head}", 15, bold=True, name=f"step{i + 1}-head")
            text(s, x + 0.15, by + 0.85, bw - 0.3, 1.05, body, 13, color="333333", name=f"step{i + 1}-body")
            if i < 5:
                ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + bw + 0.05), Inches(by + 0.85),
                                        Inches(step - bw - 0.1), Inches(0.3))
                ar.fill.solid()
                ar.fill.fore_color.rgb = rgb("9AA5B1")
                ar.line.fill.background()
                ar.shadow.inherit = False
                ar.name = f"arrow{i + 1}"
        s_all = summ["Rule intent"]["ALL"]
        r_all = summ["R3b control (J)"]["ALL"]
        lvs = [json.loads(x) for f in sorted((R4 / "lvs").glob("*.jsonl")) for x in open(f, encoding="utf-8")
               if x.strip()]
        n_nb = sum(bool(r.get("name_bound_ok")) for r in lvs)
        stats = [(f"{r_all:.2f} \u2192 {s_all:.2f}", "designer fidelity over the nine ALIGN-Ref circuits, earlier system "
                  "vs this search (equal budget)"),
                 (f"{n_nb} / {len(lvs)}", "round-4 drawings re-netlisted by xschem that match their source decks "
                  "under name binding"),
                 ("5", "TEST circuits shown next: their designer drawings were scored only after the configuration "
                  "was frozen")]
        for i, (big, small) in enumerate(stats):
            x = X0 + i * 4.15
            text(s, x, 4.35, 3.8, 0.8, big, 40, bold=True, color=BLUE if i == 0 else INK, name=f"stat{i + 1}")
            text(s, x, 5.2, 3.8, 1.2, small, 14, color="333333", name=f"stat{i + 1}-label")

        # 3.. one slide per TEST circuit (plus a detail slide for drawings too large to read at slide size)
        page = 3
        for cid, name in TEST:
            example_slide(prs, page, cid, name, facts[cid], tmp)
            page += 1
            iw, ih = Image.open(IMG / f"{cid}.png").size
            if ih / iw > 1.4:
                detail_slide(prs, page, cid, name, tmp)
                page += 1

        # summary table
        s = prs.slides.add_slide(prs.slide_layouts[6])
        frame(s, "TEST circuits at a glance", "DF: seed 0, against the ALIGN designer drawing (1.0 = same "
              "placement relations); earlier system = R3b control at the same seed", page)
        hdr = ["Circuit", "Devices", "DF, this search", "DF, earlier system", "Certified", "Independent check"]
        tbl = s.shapes.add_table(len(TEST) + 1, len(hdr), Inches(X0), Inches(1.7), Inches(XR - X0),
                                 Inches(0.5 * (len(TEST) + 1))).table
        widths = [3.9, 1.2, 1.8, 2.0, 1.4, 1.87]
        for j, wd in enumerate(widths):
            tbl.columns[j].width = Inches(wd)
        for j, hh in enumerate(hdr):
            c = tbl.cell(0, j)
            c.text = hh
        for i, (cid, name) in enumerate(TEST, 1):
            f = facts[cid]
            n_dev = len([1 for ln in (DECKS / f"{cid}.sp").read_text(encoding="utf-8").splitlines()
                         if ln[:1].lower() in "mrcxlvi" and ln.strip()])
            vals = [name, str(n_dev), f"{f['df']:.2f}", f"{f['df_r3b']:.2f}", "\u2713",
                    "\u2713 name-bound" + ("" if f["netgen"] == "MATCH" else "*")]
            for j, v in enumerate(vals):
                tbl.cell(i, j).text = v
        for i in range(len(TEST) + 1):
            for j in range(len(hdr)):
                c = tbl.cell(i, j)
                c.fill.solid()
                c.fill.fore_color.rgb = rgb("FFFFFF" if i else "EAF0F7")
                c.margin_left = c.margin_right = Inches(0.12)
                for p in c.text_frame.paragraphs:
                    p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                    for r in p.runs:
                        r.font.name, r.font.size, r.font.bold = SANS, Pt(15), i == 0
                        r.font.color.rgb = rgb(INK)
        text(s, X0, 5.05, XR - X0, 0.6,
             "* Netgen reports the same connectivity but cannot evaluate the deck's parameter expressions; the "
             "name-bound comparison confirms connectivity and the internal certificate checks the parameter "
             "expressions.", 12, color=MUTED, name="table-note")
        text(s, X0, 5.75, XR - X0, 0.9,
             [[("Over all nine references: ", {"bold": True}),
               (f"DF {r_all:.2f} \u2192 {s_all:.2f} at equal budget; most of the gain comes from selecting by the "
                "designer cost. An LLM intent added no further fidelity on these named decks.", {})]],
             15, name="takeaway")
        page += 1
        if (EXTRA_DIR / "deliverables_rules_s0/MANIFEST.json").exists():
            extra_section(prs, page, tmp)
    prs.save(a.out)
    print("wrote", a.out, len(prs.slides), "slides")


def extra_section(prs, page, tmp):
    """More ALIGN-public examples (simple circuits, no designer drawing): a divider, netlist + drawing per circuit,
    and a table. Only drawings that pass the display copy, re-verification and the name-bound check are shown."""
    deliv = EXTRA_DIR / "deliverables_rules_s0"
    man = {m["circuit"]: m for m in json.loads((deliv / "MANIFEST.json").read_text(encoding="utf-8"))}

    def indep(m):
        """The independent check in words; PIN_MISMATCH with a failed name binding is reported, not ticked."""
        if m["native_name_bound"]:
            return None
        if m["native_netgen"] == "PIN_MISMATCH":
            return ("Netgen: devices and nets match; bracketed pin names are renamed by the xschem export "
                    "(on_d[7] → on_d_7_), so pins cannot be paired by name")
        return f"not passed ({m['native_netgen']})"

    # certified and re-verified; the independent check must pass or fail only on renamed pin names
    ok = [(cid, name) for cid, name in EXTRA if cid in man and man[cid]["presentation_ok"]
          and man[cid]["reverify_verified"] and (man[cid]["native_name_bound"]
                                                 or man[cid]["native_netgen"] == "PIN_MISMATCH")]
    ok.sort(key=lambda x: man[x[0]]["n_devices"])      # simplest first (stable for equal sizes)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, "More ALIGN-public examples: simple circuits",
          f"Inputs: {EXTRA_DIR.relative_to(ROOT).as_posix()}/inputs (ALIGN-public examples, same commit); outputs: "
          f"{deliv.relative_to(ROOT).as_posix()}/", page)
    text(s, X0, 1.7, XR - X0, 2.6,
         [[("Why: ", {"bold": True}), ("small circuits are easier to read, so each drawing can be checked by eye "
                                       "against its netlist.", {})],
          [("How: ", {"bold": True}), ("the same framework and settings as the TEST drawings (designer-aware search, "
                                       "rule intent, seed 0, 24 distinct drawings; no LLM call), then the display "
                                       "copy with node names, re-verification and the independent xschem + Netgen "
                                       "check.", {})],
          [("Note: ", {"bold": True}), ("ALIGN-public has no designer drawing for these circuits, so there is no "
                                        "designer-fidelity score.", {})]], 18, name="extra-intro")
    text(s, X0, 4.6, 3.8, 0.8, f"{len(ok)}", 40, bold=True, color=BLUE, name="extra-n")
    text(s, X0, 5.45, 3.8, 0.8, "circuits, from 1 to "
         f"{max(man[c]['n_devices'] for c, _ in ok)} devices", 14, color="333333", name="extra-n-label")
    s.notes_slide.notes_text_frame.text = (
        "Extra ALIGN-public examples chosen for simplicity (requested for the mentor). Same framework configuration as "
        "the TEST drawings; no designer reference exists for them, so only correctness checks and node names are "
        "reported.")
    for cid, name in ok:
        page += 1
        m = man[cid]
        example_slide(prs, page, cid, name, {"netgen": m["native_netgen"], "n_dev": m["n_devices"],
                                             "names": m["node_names"] + m["junction_names"], "df": None,
                                             "indep": indep(m)},
                      tmp, deck_dir=EXTRA_DIR / "inputs", img_dir=deliv / "png3000", tag="ALIGN example",
                      out_rel=deliv.relative_to(ROOT).as_posix())
    page += 1
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, "Extra examples at a glance", "Seed 0, rule intent; Netgen verdict against the original deck "
          "(name-bound comparison for all)", page)
    hdr = ["Circuit", "Devices", "Certified", "Netgen", "Name-bound", "Node names"]
    rows = [hdr] + [[name, str(man[c]["n_devices"]), "✓",
                     {"MATCH": "MATCH", "MATCH_PROPERTY_ERRORS": "match*", "MISMATCH": "see note",
                      "PIN_MISMATCH": "nets match†"}.get(man[c]["native_netgen"], str(man[c]["native_netgen"])),
                     "✓" if man[c]["native_name_bound"] else "–†",
                     str(man[c]["node_names"] + man[c]["junction_names"])] for c, name in ok]
    rh = min(0.36, 4.3 / len(rows))                    # leaves room for the footnote above the footer
    tbl = s.shapes.add_table(len(rows), len(hdr), Inches(X0), Inches(1.6), Inches(XR - X0),
                             Inches(rh * len(rows))).table
    for j, wd in enumerate([4.9, 1.3, 1.4, 1.6, 1.5, 1.47]):
        tbl.columns[j].width = Inches(wd)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(rh)
        for j, v in enumerate(row):
            c = tbl.cell(i, j)
            c.text = v
            c.fill.solid()
            c.fill.fore_color.rgb = rgb("FFFFFF" if i else "EAF0F7")
            c.margin_left = c.margin_right = Inches(0.1)
            c.margin_top = c.margin_bottom = Inches(0.02)
            for p in c.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.name, r.font.size, r.font.bold = SANS, Pt(12), i == 0
                    r.font.color.rgb = rgb(INK)
    text(s, X0, 1.68 + rh * len(rows), XR - X0, 0.75, "* connectivity matches; Netgen cannot evaluate the deck's parameter "
         "expressions (the certificate checks them). 'see note': Netgen cannot pair hierarchical or repeated cells; "
         "the name-bound comparison confirms the connectivity. † devices and nets match; bracketed pin names "
         "(on_d[7]) are renamed by the xschem export, so the pins cannot be paired by name. Not shown: fixed_height "
         "(empty logic cells) and VCO_type2_65 (32 devices), whose selected drawings were not certified.", 11,
         color=MUTED, name="extra-note")


if __name__ == "__main__":
    main()
