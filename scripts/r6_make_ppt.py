"""Round 6: the review deck - one plain slide per pair (netlist | before | after | official drawing), grouped by
dataset and circuit type; complex circuits get an extra slide with enlarged halves of the 'after' drawing. Every
picture is read from the files (no typed numbers); verification status and DF come from eval.jsonl.

  python scripts/r6_make_ppt.py --bench data/r6_bench --before RUN:rules --after RUN:plan_loop --eval E1 [E2 ...]
         --out results/r6/review_deck.pptx [--split test] [--ids a,b]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Inches, Pt

W, H = Inches(13.333), Inches(7.5)
ORDER = ["align", "analoggenie", "image2net", "amsbench_topology"]
CAT_ORDER = ["current_mirror", "differential_pair", "amplifier", "comparator", "switched_capacitor",
             "power_management", "oscillator", "rf", "filter", "digital_logic_like", "hierarchical", "other"]


def _final_png(run: Path, pair: str, arm: str):
    d = run / pair / arm
    if (d / "design.json").exists():
        dj = json.loads((d / "design.json").read_text())
        top = dj.get("top")
        p = d / "cells" / top / "final" / "drawing.png"
        return p if p.exists() else None, [d / "cells" / c / "final" / "drawing.png" for c in dj.get("cells", [])[:-1]]
    p = d / "final" / "drawing.png"
    return (p if p.exists() else None), []


def _pic(slide, path, x, y, w, h):
    if not path or not Path(path).exists():
        tb = slide.shapes.add_textbox(x, y, w, Inches(0.4))
        tb.text_frame.text = "(no drawing)"
        return
    im = Image.open(path)
    iw, ih = im.size
    s = min(w / iw, h / ih)
    pw, ph = int(iw * s), int(ih * s)
    slide.shapes.add_picture(str(path), x + (w - pw) // 2, y + (h - ph) // 2, pw, ph)


def _text(slide, text, x, y, w, h, size=10, bold=False, mono=False, color=None):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for k, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        if mono:
            r.font.name = "Consolas"
        if color:
            r.font.color.rgb = RGBColor(*color)
    return tb


def _netlist_text(deck: Path, max_lines: int = 70):
    lines = [l for l in deck.read_text(encoding="utf-8", errors="replace").splitlines()
             if l.strip() and not l.startswith("* r6_bench")]
    extra = len(lines) - max_lines
    lines = lines[:max_lines]
    if extra > 0:
        lines.append(f"... (+{extra} lines)")
    size = 9 if len(lines) <= 30 else 7 if len(lines) <= 50 else 5.5
    return "\n".join(l[:70] for l in lines), size


def _status(r):
    if not r:
        return "not run"
    s = "electrically exact" if r.get("electrical_ok") else "ELECTRICAL CHECK FAILED"
    if r.get("DF") is not None:
        s += f", DF {r['DF']:.2f}"
    return s


def _halves(png: Path, tmp: Path):
    im = Image.open(png)
    w, h = im.size
    if w >= h:
        boxes = [(0, 0, w // 2 + w // 20, h), (w // 2 - w // 20, 0, w, h)]
    else:
        boxes = [(0, 0, w, h // 2 + h // 20), (0, h // 2 - h // 20, w, h)]
    out = []
    for k, b in enumerate(boxes):
        p = tmp / f"{png.parent.parent.parent.name}_{png.parent.parent.name}_half{k}.png"
        im.crop(b).save(p)
        out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", default="data/r6_bench")
    ap.add_argument("--before", required=True, help="RUN:arm")
    ap.add_argument("--after", required=True, help="RUN:arm")
    ap.add_argument("--eval", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--split", default="")
    ap.add_argument("--ids", default="")
    ap.add_argument("--title", default="Netlist to schematic - round 6 review deck")
    a = ap.parse_args()
    bench = Path(a.bench)
    man = json.loads((bench / "manifest.json").read_text())
    pairs = man["pairs"]
    if a.split:
        pairs = [p for p in pairs if p.get("split") == a.split]
    if a.ids:
        want = set(a.ids.split(","))
        pairs = [p for p in pairs if p["pair_id"] in want]
    brun, barm = a.before.split(":")
    arun, aarm = a.after.split(":")
    ev = {}
    for f in a.eval:
        for ln in Path(f).read_text().splitlines():
            if ln.strip():
                r = json.loads(ln)
                ev[(r["pair"], r["arm"])] = r
    pairs.sort(key=lambda p: (ORDER.index(p["dataset"]) if p["dataset"] in ORDER else 9,
                              CAT_ORDER.index(p["category"]) if p["category"] in CAT_ORDER else 99,
                              p.get("n_devices_flat") or 0, p["pair_id"]))
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    blank = prs.slide_layouts[6]
    s = prs.slides.add_slide(blank)
    _text(s, a.title, Inches(0.6), Inches(2.2), Inches(12), Inches(1), 30, True)
    _text(s, "One slide per pair: input netlist | BEFORE (rule engine, round-4 production) | AFTER (Claude + framework, "
             "xschem drawing) | OFFICIAL drawing.\nEvery generated drawing is the saved xschem file re-netlisted by "
             "xschem and checked against the netlist (names, connections, models, parameters, ports) and by Netgen.\n"
             "DF = agreement with the official drawing (device order left/right and up/down, rows/columns, mirror "
             "pairs, port sides, label nets).", Inches(0.6), Inches(3.4), Inches(12), Inches(2), 14)
    tmp = Path(a.out).parent / "_ppt_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    cur = None
    for p in pairs:
        pid = p["pair_id"]
        sec = (p["dataset"], p["category"])
        if sec != cur:
            cur = sec
            s = prs.slides.add_slide(blank)
            _text(s, f"{p['dataset']} - {p['category']}", Inches(0.6), Inches(3.0), Inches(12), Inches(1), 28, True)
        before, _ = _final_png(Path(brun), pid, barm)
        after, kids = _final_png(Path(arun), pid, aarm)
        ref = bench / pid / "reference.png"
        rb, ra = ev.get((pid, barm)), ev.get((pid, aarm))
        s = prs.slides.add_slide(blank)
        _text(s, f"{pid}   [{p['dataset']} | {p['category']} | {p['complexity']} | {p.get('n_devices_flat')} devices | "
                 f"{p.get('split')}]", Inches(0.2), Inches(0.05), Inches(13), Inches(0.4), 14, True)
        txt, size = _netlist_text(bench / pid / "input.sp")
        cw = Emu(int((W - Inches(0.4)) / 4))
        y0, ph = Inches(0.75), H - Inches(1.0)
        _text(s, "Netlist (generation input)", Inches(0.2), Inches(0.42), cw, Inches(0.3), 10, True)
        _text(s, txt, Inches(0.2), y0, cw, ph, size, mono=True)
        for k, (lab, img, rr) in enumerate((("BEFORE: rule engine", before, rb), ("AFTER: Claude + framework", after, ra),
                                            ("OFFICIAL drawing", ref, None))):
            x = Inches(0.2) + cw * (k + 1)
            _text(s, lab, x, Inches(0.42), cw, Inches(0.3), 10, True)
            if rr is not None or k < 2:
                _text(s, _status(rr), x, H - Inches(0.35), cw, Inches(0.3), 9,
                      color=(0, 110, 0) if rr and rr.get("electrical_ok") else (180, 0, 0))
            _pic(s, img, x + Inches(0.05), y0, cw - Inches(0.1), ph - Inches(0.4))
        if kids:
            _text(s, f"hierarchical: {len(kids)} child cell(s) drawn separately (next slide)", Inches(0.2) + cw,
                  H - Inches(0.6), cw * 2, Inches(0.3), 9)
            s2 = prs.slides.add_slide(blank)
            _text(s2, f"{pid}: child cells of the AFTER drawing", Inches(0.2), Inches(0.05), Inches(13), Inches(0.4),
                  14, True)
            n = len(kids)
            for k, kp in enumerate(kids):
                ww = Emu(int((W - Inches(0.4)) / max(1, n)))
                _text(s2, kp.parent.parent.name, Inches(0.2) + ww * k, Inches(0.45), ww, Inches(0.3), 10, True)
                _pic(s2, kp, Inches(0.2) + ww * k, Inches(0.8), ww - Inches(0.1), H - Inches(1.0))
        if after and (p.get("n_devices_flat") or 0) > 25:
            halves = _halves(after, tmp)
            s3 = prs.slides.add_slide(blank)
            _text(s3, f"{pid}: AFTER drawing enlarged (two overlapping halves) and the official drawing",
                  Inches(0.2), Inches(0.05), Inches(13), Inches(0.4), 14, True)
            cw3 = Emu(int((W - Inches(0.4)) / 3))
            for k, img in enumerate(halves + [ref]):
                _pic(s3, img, Inches(0.2) + cw3 * k, Inches(0.5), cw3 - Inches(0.1), H - Inches(0.7))
    prs.save(a.out)
    print(f"{len(prs.slides._sldIdLst)} slides -> {a.out}")


if __name__ == "__main__":
    main()
