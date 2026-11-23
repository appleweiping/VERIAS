"""Results deck (PPT): netlist, our drawing before and after, and the official drawing, by dataset and circuit type.

For every selected pair one slide: the netlist (left), the official figure, the "before" drawing (e.g. the rules
engine) and the "after" drawing (the final method) with their DF-X and verification status. Complex circuits get an
extra slide with the official figure and the final drawing enlarged, plus two magnified crops of the final drawing,
so the details can be inspected. Sections follow dataset -> circuit type; an overview slide holds the summary table.

Usage:
  python scripts/r7/make_deck.py --split dev --before rules --after llm_draft_loop --per-group 2 --out deck.pptx
Pictures are taken from <root>/<split>/<arm>/<pair>/final/design.png (else the last v*/design.png); --root (default
runs/r7) selects a one-commit runs root such as runs/r7_<commit>.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from n2s.benches import BENCH, manifest as _manifest  # noqa: E402 - r7 pairs and AMSchem Core40 (round 8)
W, H = Inches(13.333), Inches(7.5)
RUNS = ROOT / "runs/r7"                  # the runs root (--root)


def picture_of(split, arm, pid):
    d = RUNS / split / arm / pid
    p = d / "final" / "design.png"
    if p.exists():
        return p
    vs = sorted(d.glob("v*/design.png"), key=lambda q: int(q.parent.name[1:]))
    return vs[-1] if vs else None


def official_figure(rec, tmp=None):
    """The official figure: the published raster when we have it, else a rendering of the reference drawing IR (an
    exact-geometry redraw of the official figure: every device, wire, label and port at the figure's coordinates),
    marked as such on the slide. The redraw carries the deck's K-card annotation column below the drawing, as every
    arm's picture does (render_reference; a published raster does not: crop that column when a blind comparison
    uses rasters)."""
    src = rec["source"]
    if src.startswith("r6_"):
        p = ROOT / "data/r6_bench" / rec["id"][3:] / "reference.png"
        if p.exists():
            return p
    for p in (ROOT / "data/external/gallery" / src / "figures").glob(f"{rec['id']}.*"):
        return p
    ref = BENCH / rec["id"] / "reference.json"
    if tmp is not None and ref.exists():
        out = Path(tmp) / f"{rec['id']}_reference.png"
        if not out.exists():
            try:
                sys.path.insert(0, str(ROOT / "src"))
                render_reference(rec["id"], out)
            except Exception as e:  # noqa: BLE001
                print(f"{rec['id']}: reference rendering failed: {type(e).__name__}: {str(e)[:120]}")
                return None
        return out
    return None


def render_reference(pid, out):
    """Redraw of the reference IR with the deck's K-card annotations in the column every arm's picture has
    (xschem.completed_couplings: same slots below the drawing; the reference IR carries no couplings), by xschem
    when the IR's geometry fits the house symbols, else by the Python renderer, which draws them too."""
    from n2s.bench7 import load_design
    from n2s.drawing import Drawing
    from n2s.io.render import render
    from n2s.io.xschem import completed_couplings

    dr = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    circ = load_design((BENCH / pid / "input.sp").read_text(), pid, flatten=False)
    dr.couplings = completed_couplings(dr, circ)[0]
    return render(dr, out, circuit=circ)


def official_title(rec, path):
    return "Official drawing" + (" (redraw from the reference IR)" if path and "_reference.png" in str(path) else "")


def record(split, arm, pid):
    p = RUNS / split / f"{arm}.jsonl"
    if not p.exists():
        return {}
    last = {}
    for line in p.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("pair") == pid:
                last = r
    return last


def add_picture_fit(slide, path, left, top, width, height):
    if path is None or not Path(path).exists():
        tb = slide.shapes.add_textbox(left, top, width, Inches(0.4))
        tb.text_frame.text = "(no picture)"
        return
    im = Image.open(path)
    iw, ih = im.size
    s = min(width / iw, height / ih)
    w, h = int(iw * s), int(ih * s)
    slide.shapes.add_picture(str(path), left + (width - w) // 2, top + (height - h) // 2, w, h)


def caption(slide, text, left, top, width, size=11, bold=False, color=None):
    tb = slide.shapes.add_textbox(left, top, width, Inches(0.35))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = text
    for p in tf.paragraphs:
        for r in p.runs:
            r.font.size = Pt(size)
            r.font.bold = bold
            if color:
                r.font.color.rgb = color


def status(rec):
    if not rec:
        return "not run"
    ok = rec.get("deliverable")
    df = (rec.get("df_named") or {}).get("DF_X")
    return f"{'verified' if ok else 'NOT verified'}  DF-X {df:.2f}" if isinstance(df, (int, float)) else \
        ("verified" if ok else "NOT verified")


def crop(path, box_frac, out):
    im = Image.open(path)
    w, h = im.size
    x0, y0, x1, y1 = box_frac
    im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h))).save(out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--before", default="rules")
    ap.add_argument("--after", required=True)
    ap.add_argument("--per-group", type=int, default=2, help="cases per (dataset, type) group")
    ap.add_argument("--ids", default="")
    ap.add_argument("--summary", default="", help="markdown table file to show on the overview slide")
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", default="runs/r7", help="runs root (relative to the repository or absolute)")
    a = ap.parse_args()
    global RUNS
    RUNS = Path(a.root) if Path(a.root).is_absolute() else ROOT / a.root
    man = {r["id"]: r for r in _manifest()["pairs"]}
    done_after = set()
    pa = RUNS / a.split / f"{a.after}.jsonl"
    if pa.exists():
        done_after = {json.loads(l)["pair"] for l in pa.read_text().splitlines() if l.strip()}
    ids = a.ids.split(",") if a.ids else sorted(done_after)
    groups = defaultdict(list)
    for pid in ids:
        if pid in man:
            groups[(man[pid]["source"], man[pid]["type"])].append(pid)
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    blank = prs.slide_layouts[6]
    s = prs.slides.add_slide(blank)
    caption(s, "Netlist → professional schematic in xschem: before / after / official drawing", Inches(0.5),
            Inches(0.4), Inches(12), 26, True)
    caption(s, f"split {a.split}; before = {a.before}, after = {a.after}; every drawing saved, reopened and netlisted "
               f"by xschem and checked against the netlist (name-bound + isomorphism)", Inches(0.5), Inches(1.2),
            Inches(12), 14)
    if a.summary and Path(a.summary).exists():
        text = Path(a.summary).read_text()
        rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in text.splitlines()
                if l.strip().startswith("|") and not set(l.replace("|", "").strip()) <= set("-: ")]
        if rows and len({len(r) for r in rows}) == 1:          # a markdown table: drawn as a table
            shape = s.shapes.add_table(len(rows), len(rows[0]), Inches(0.5), Inches(1.9), Inches(12.3),
                                       Inches(0.4) * len(rows))
            for i, row in enumerate(rows):
                for j, val in enumerate(row):
                    cell = shape.table.cell(i, j)
                    cell.text = val
                    for para in cell.text_frame.paragraphs:
                        for r in para.runs:
                            r.font.size = Pt(13 if i == 0 else 12)
                            r.font.bold = i == 0 or j == 0 and "ours" in row[0]
        else:
            tb = s.shapes.add_textbox(Inches(0.5), Inches(1.9), Inches(12.3), Inches(5.3))
            tb.text_frame.word_wrap = True
            tb.text_frame.text = text[:3500]
            for p in tb.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(8)
                    r.font.name = "Courier New"
    tmp = ROOT / "runs/r7/deck_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    for (src, typ), pids in sorted(groups.items()):
        sec = prs.slides.add_slide(blank)
        caption(sec, f"{src} — {typ}", Inches(0.5), Inches(3.2), Inches(12), 32, True)
        pids = sorted(pids, key=lambda p: hashlib.sha256(p.encode()).hexdigest())[: a.per_group]
        for pid in pids:
            m = man[pid]
            rb, ra = record(a.split, a.before, pid), record(a.split, a.after, pid)
            sl = prs.slides.add_slide(blank)
            caption(sl, f"{pid}  ·  {m['title'][:90]}", Inches(0.3), Inches(0.15), Inches(12.7), 16, True)
            caption(sl, f"{src} · {typ} · {m['complexity']} ({m['n_dev']} devices){' · hierarchical' if m['hierarchical'] else ''}",
                    Inches(0.3), Inches(0.55), Inches(12.7), 11)
            net = (BENCH / pid / "input.sp").read_text().splitlines()
            tb = sl.shapes.add_textbox(Inches(0.2), Inches(0.95), Inches(3.1), Inches(6.4))
            tb.text_frame.word_wrap = True
            tb.text_frame.text = "\n".join(l[:60] for l in net[:44]) + ("\n…" if len(net) > 44 else "")
            for p in tb.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(7)
                    r.font.name = "Courier New"
            colw = Inches(3.25)
            off = official_figure(m, tmp)
            for k, (title, path, rec) in enumerate((
                    (official_title(m, off), off, None),
                    (f"Before ({a.before})", picture_of(a.split, a.before, pid), rb),
                    (f"After ({a.after})", picture_of(a.split, a.after, pid), ra))):
                left = Inches(3.4) + k * (colw + Inches(0.05))
                caption(sl, title + ("" if rec is None else "  —  " + status(rec)), left, Inches(0.95), colw, 11, True,
                        RGBColor(0x1f, 0x4e, 0x79) if k == 2 else None)
                add_picture_fit(sl, path, left, Inches(1.35), colw, Inches(5.9))
            if m["complexity"] == "complex":
                z = prs.slides.add_slide(blank)
                caption(z, f"{pid}: enlarged (official | after)", Inches(0.3), Inches(0.15), Inches(12.7), 16, True)
                add_picture_fit(z, off, Inches(0.2), Inches(0.6), Inches(6.4), Inches(6.8))
                add_picture_fit(z, picture_of(a.split, a.after, pid), Inches(6.7), Inches(0.6), Inches(6.4), Inches(6.8))
                pa_ = picture_of(a.split, a.after, pid)
                if pa_:
                    z2 = prs.slides.add_slide(blank)
                    caption(z2, f"{pid}: details of the final drawing (left and right halves, magnified)", Inches(0.3),
                            Inches(0.15), Inches(12.7), 16, True)
                    c1 = crop(pa_, (0.0, 0.0, 0.55, 1.0), tmp / f"{pid}_l.png")
                    c2 = crop(pa_, (0.45, 0.0, 1.0, 1.0), tmp / f"{pid}_r.png")
                    add_picture_fit(z2, c1, Inches(0.2), Inches(0.6), Inches(6.4), Inches(6.8))
                    add_picture_fit(z2, c2, Inches(6.7), Inches(0.6), Inches(6.4), Inches(6.8))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    prs.save(a.out)
    print(f"{len(prs.slides)} slides -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
