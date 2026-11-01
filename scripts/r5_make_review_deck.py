"""Round 5: the plain review deck. One slide per ALIGN pair: the generation-input netlist (left), our framework's
drawing (middle), the official drawing (right), the pair id and the verification status. Nothing else.

Reads only files:
  data/align_pairs/inputs.json            recipe per pair (order, official image, notes)
  data/align_pairs/inputs/<id>.sp         the netlist the framework drew
  data/align_pairs/<id>/<official>        the official drawing (PDF: page given after '#', rendered with pdftoppm)
  <deliverables>/<id>.svg|png + MANIFEST.json   our drawing and its verification record

usage: python scripts/r5_make_review_deck.py --deliverables DIR --out DECK.pptx [--title "..."]
"""
from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ROOT / "data/align_pairs"

SLIDE_W, SLIDE_H = 13.333, 7.5          # inches, 16:9
MARGIN, TOP, GAP = 0.15, 0.55, 0.12
NET_W = 3.55


def netlist_lines(path: Path) -> list:
    keep = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        t = line.strip()
        if not t or t.startswith(("*", "//")) or t.lower().startswith((".option", ".temp", "+ ", "simulator ")):
            continue
        keep.append(line.rstrip().replace("\t", "    "))
    return keep


def autocrop(img, pad=12):
    """Crop uniform margins (white or black background) of a raster drawing."""
    from PIL import ImageChops, Image
    rgb = img.convert("RGB")
    bg = Image.new("RGB", rgb.size, rgb.getpixel((0, 0)))
    diff = ImageChops.difference(rgb, bg).convert("L").point(lambda v: 255 if v > 40 else 0)
    box = diff.getbbox()
    if not box:
        return rgb
    x0, y0, x1, y1 = box
    return rgb.crop((max(0, x0 - pad), max(0, y0 - pad), min(rgb.width, x1 + pad), min(rgb.height, y1 + pad)))


def official_image(rec: dict):
    from PIL import Image
    name = rec["official"]
    page = 1
    if "#" in name:
        name, page = name.split("#")[0], int(name.split("#")[1])
    p = PAIRS / rec["id"] / name
    if p.suffix.lower() == ".pdf":
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(["pdftoppm", "-png", "-r", "200", "-f", str(page), "-l", str(page), str(p),
                            str(Path(td) / "pg")], check=True)
            img = Image.open(next(Path(td).glob("pg*.png"))).copy()
            m = max(8, int(0.02 * min(img.size)))          # PDF pages may carry a frame: trim it before cropping
            img = img.crop((m, m, img.width - m, img.height - m))
    else:
        img = Image.open(p).copy()
    return autocrop(img)


TEXT_ROLES = ("legend", "alias", "directives", "header")


def ours_image(deliv: Path, cid: str, text_boxes: bool = False):
    """Our drawing as an image: the delivered drawing re-rendered without its legend / directive text boxes (they stay in
    the delivered files; on a slide they only shrink the circuit), or the delivered SVG as is (text_boxes=True)."""
    from PIL import Image
    dr = deliv / f"{cid}.drawio"
    if dr.exists() and not text_boxes:
        import cairosvg
        sys.path[:0] = [str(ROOT / "src")]
        from n2s.drawio import read_drawio
        from n2s.render import to_svg
        sch = read_drawio(dr.read_text(encoding="utf-8"), cid)
        for k in [k for k, i in sch.insts.items() if i.role in TEXT_ROLES]:
            del sch.insts[k]
        import re
        svg = re.sub(r'stroke-width="([\d.]+)"', lambda m: f'stroke-width="{float(m.group(1)) * 1.7:.2f}"', to_svg(sch))
        png = cairosvg.svg2png(bytestring=svg.encode(), output_width=2400, background_color="white")   # slide-weight lines
        return autocrop(Image.open(io.BytesIO(png)))
    svg = deliv / f"{cid}.svg"
    if svg.exists():
        import cairosvg
        png = cairosvg.svg2png(url=str(svg), output_width=2400, background_color="white")
        return autocrop(Image.open(io.BytesIO(png)))
    png = deliv / f"{cid}.png"
    return autocrop(Image.open(png)) if png.exists() else None


def add_picture_fit(slide, img, x, y, w, h):
    from pptx.util import Inches
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    ar = img.width / img.height
    if w / h > ar:
        ph, pw = h, h * ar
    else:
        pw, ph = w, w / ar
    slide.shapes.add_picture(buf, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def add_text(slide, x, y, w, h, lines, size, font="Consolas", bold=False, color=(0, 0, 0)):
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = False
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    for i, line in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = para.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.name = font
        run.font.bold = bold
        run.font.color.rgb = RGBColor(*color)
        para.space_after = 0
        para.space_before = 0
    return tb


def netlist_block(slide, lines, x, y, w, h):
    """Netlist text scaled to fit; two columns when it is long."""
    ncol = 2 if len(lines) > 56 else 1
    per = -(-len(lines) // ncol)
    colw = (w - 0.08 * (ncol - 1)) / ncol
    longest = max((len(s) for s in lines), default=1)
    size = min(9.0, (h * 72) / (per * 1.18), (colw * 72) / (longest * 0.60))
    size = max(size, 3.0)
    for k in range(ncol):
        part = lines[k * per:(k + 1) * per]
        add_text(slide, x + k * (colw + 0.08), y, colw, h, part, round(size, 1))


def status_of(m: dict | None, df: dict | None = None) -> str:
    if m is None:
        return "no drawing"
    if not m.get("presentation_ok", True) or m.get("error"):
        return "NOT certified: " + str(m.get("error", ""))[:80]
    bits = [f"{m.get('n_devices', '?')} devices",
            "verified" if m.get("verified") else "NOT verified",
            "re-verified from file" if m.get("reverify_verified") else "re-verify FAILED"]
    if m.get("native_netgen") is not None:
        bits.append(f"Netgen {m['native_netgen']}")
    if df and df.get("current") is not None:      # review 2: layout agreement with the official drawing (DF, 0..1)
        b = df.get("baseline")
        bits.append(f"layout DF {df['current']:.2f}" + (f" (round 1: {b:.2f})" if b is not None else ""))
    return " | ".join(bits)


def main():
    from pptx import Presentation
    from pptx.util import Inches
    ap = argparse.ArgumentParser()
    ap.add_argument("--deliverables", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="ALIGN netlist -> schematic: our framework vs. the official drawing")
    ap.add_argument("--ids", default="")
    ap.add_argument("--df", default="", help="JSON of scripts/r5_layout_fidelity.py --json (current / baseline DF)")
    a = ap.parse_args()
    dfs = {}
    if a.df:
        dj = json.loads(Path(a.df).read_text(encoding="utf-8"))
        for cid, v in (dj.get("current") or {}).items():
            dfs[cid] = {"current": (v or {}).get("DF"), "baseline": ((dj.get("baseline") or {}).get(cid) or {}).get("DF")}
    deliv = Path(a.deliverables)
    man = {}
    mp = deliv / "MANIFEST.json"
    if mp.exists():
        for r in json.loads(mp.read_text(encoding="utf-8")):
            man[r["circuit"]] = r
    recipes = json.loads((PAIRS / "inputs.json").read_text(encoding="utf-8"))["pairs"]
    if a.ids:
        want = a.ids.split(",")
        recipes = [r for r in recipes if r["id"] in want]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SLIDE_W), Inches(SLIDE_H)
    blank = prs.slide_layouts[6]
    s = prs.slides.add_slide(blank)
    add_text(s, 0.6, 2.6, 12, 0.6, [a.title], 24, font="Arial", bold=True)
    add_text(s, 0.6, 3.4, 12, 1.6, [
        f"{len(recipes)} pairs from ALIGN-public (commit 8d3cc2e). Each slide: netlist given to the framework (left),",
        "the framework's drawing (middle), the official drawing shipped with ALIGN (right).",
        "Status line: device count, project certificate on the saved drawing, re-verification from the saved file,",
        "and (review 2) layout agreement DF with the official drawing (0..1, from an annotation of the official drawing).",
        "Our drawings are shown without their legend / directive text boxes (present in the delivered files)."],
        14, font="Arial")
    img_w = (SLIDE_W - 2 * MARGIN - NET_W - 2 * GAP) / 2
    body_h = SLIDE_H - TOP - 0.45
    for k, rec in enumerate(recipes, 1):
        cid = rec["id"]
        s = prs.slides.add_slide(blank)
        add_text(s, MARGIN, 0.08, 7.2, 0.3, [f"{k}. {cid}"], 15, font="Arial", bold=True)
        add_text(s, 7.4, 0.12, SLIDE_W - 7.4 - MARGIN, 0.3, [status_of(man.get(cid), dfs.get(cid))], 9, font="Arial",
                 color=(0x33, 0x33, 0x33))
        xs = [MARGIN, MARGIN + NET_W + GAP, MARGIN + NET_W + GAP + img_w + GAP]
        for x, wd, cap in ((xs[0], NET_W, "Netlist (framework input)"), (xs[1], img_w, "Our framework"),
                           (xs[2], img_w, "Official drawing (ALIGN)")):
            add_text(s, x, TOP - 0.2, wd, 0.2, [cap], 10, font="Arial", bold=True, color=(0x44, 0x44, 0x44))
        netlist_block(s, netlist_lines(PAIRS / "inputs" / f"{cid}.sp"), xs[0], TOP + 0.05, NET_W, body_h)
        ours = ours_image(deliv, cid)
        if ours is not None:
            add_picture_fit(s, ours, xs[1], TOP + 0.05, img_w, body_h)
        else:
            add_text(s, xs[1], TOP + 1, img_w, 0.5, ["(no drawing produced)"], 14, font="Arial")
        add_picture_fit(s, official_image(rec), xs[2], TOP + 0.05, img_w, body_h)
        foot = rec.get("notes") or ""
        if foot:
            add_text(s, MARGIN, SLIDE_H - 0.33, SLIDE_W - 2 * MARGIN, 0.25, ["Note: " + foot[:230]], 8,
                     font="Arial", color=(0x55, 0x55, 0x55))
    prs.save(a.out)
    print(f"wrote {a.out}: {len(recipes) + 1} slides")


if __name__ == "__main__":
    sys.exit(main())
