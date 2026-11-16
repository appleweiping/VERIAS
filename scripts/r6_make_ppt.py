"""Round 6: the review deck - one plain slide per pair (netlist | before | after | official drawing), grouped by
dataset and circuit type. Medium and complex pairs get a full-height BEFORE | AFTER | OFFICIAL slide; complex pairs
also get enlarged halves of BEFORE and of AFTER; hierarchical pairs a slide with the child cells. Claude's reading of
the circuit (understanding.json) is printed under the AFTER drawing. Every picture is read from the files (no typed
numbers); verification status and DF come from eval.jsonl.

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
    slide.shapes.add_picture(_compact(path), x + (w - pw) // 2, y + (h - ph) // 2, pw, ph)


_CACHE = {}


def _compact(path, max_px: int = 2000):
    """A size-bounded copy for the deck: at most max_px on the long side and a 64-colour palette (line drawings stay
    sharp; the deck stays far below GitHub's file limit). Cached per source file."""
    import hashlib
    import tempfile
    path = str(path)
    if path in _CACHE:
        return _CACHE[path]
    im = Image.open(path).convert("RGB")
    k = max_px / max(im.size)
    if k < 1:
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    im = im.quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    out = Path(tempfile.gettempdir()) / "n2s_deck_img" / (hashlib.sha1(path.encode()).hexdigest()[:16] + ".png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, optimize=True)
    _CACHE[path] = str(out)
    return str(out)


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


def _understanding(run: Path, pair: str, arm: str, n: int = 420) -> str:
    d = run / pair / arm
    if (d / "design.json").exists():
        top = json.loads((d / "design.json").read_text()).get("top")
        d = d / "cells" / top
    f = d / "understanding.json"
    if not f.exists():
        return ""
    try:
        u = json.loads(f.read_text())
    except ValueError:
        return ""
    t = " ".join(str(u.get(k, "")) for k in ("function", "signal_path") if u.get(k))
    return t if len(t) <= n else t[: n - 3].rsplit(" ", 1)[0] + " ..."


def _halves(png: Path, tmp: Path, tag: str = ""):
    im = Image.open(png)
    w, h = im.size
    if w >= h:
        boxes = [(0, 0, w // 2 + w // 20, h), (w // 2 - w // 20, 0, w, h)]
    else:
        boxes = [(0, 0, w, h // 2 + h // 20), (0, h // 2 - h // 20, w, h)]
    out = []
    for k, b in enumerate(boxes):
        p = tmp / f"{png.parent.parent.parent.name}_{png.parent.parent.name}_{tag}_half{k}.png"
        im.crop(b).save(p)
        out.append(p)
    return out


NAMES = {"elk": "ELK layered drawing", "direct_loop": "Claude direct drawing + loop", "rules": "Rule engine (before)",
         "rules_x2": "Rule engine, 2x search", "rules_redraw": "Rule draft redrawn", "rules_fix": "Rules + rule repair",
         "review": "Rules + Claude review", "plan": "Claude floor plan", "plan_loop": "Claude plan + loop (after)"}


def _table(slide, rows, x, y, w, h, size=10, first_w=None):
    from pptx.util import Pt as _Pt
    t = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, h).table
    if first_w is not None:                       # a wide first column keeps long labels on one line
        rest = int((w - first_w) / max(1, len(rows[0]) - 1))
        t.columns[0].width = first_w
        for j in range(1, len(rows[0])):
            t.columns[j].width = rest
    for i in range(len(rows)):
        t.rows[i].height = Inches(0.26)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            cell = t.cell(i, j)
            cell.text = str(v)
            for par in cell.text_frame.paragraphs:
                for run in par.runs:
                    run.font.size = _Pt(size)
                    run.font.bold = i == 0
    return t


def _summary_slides(prs, blank, S):
    f = lambda v, d=2: "--" if v is None else (f"{v:.{d}f}" if isinstance(v, float) else str(v))  # noqa: E731
    s = prs.slides.add_slide(blank)
    _text(s, "Test split: all methods (DF = agreement with the official drawing; exact = electrically exact)",
          Inches(0.4), Inches(0.3), Inches(12.5), Inches(0.6), 18, True)
    rows = [["method", "exact / pairs", "DF", "port sides", "mirror pairs", "warnings", "crossings", "$/circuit",
             "wall s"]]
    for arm, m in (S.get("main") or {}).items():
        rows.append([NAMES.get(arm, arm), f"{m['ok']}/{m['n']}", f(m.get("DF")), f(m.get("port")), f(m.get("pair")),
                     f(m.get("warn"), 1), f(m.get("X"), 1), f(m.get("cost")), f(m.get("wall"), 0)])
    _table(s, rows, Inches(0.4), Inches(1.0), Inches(12.5), Inches(0.35 * len(rows)), 11)
    P = S.get("paired") or {}
    if P:
        s = prs.slides.add_slide(blank)
        _text(s, "Where the gain comes from (paired DF differences; family-clustered CI)", Inches(0.4), Inches(0.3),
              Inches(12.5), Inches(0.6), 18, True)
        rows = [["comparison", "pairs", "mean dDF", "95% CI", "win/tie/loss", "families", "family mean", "family CI"]]
        for k, q in P.items():
            a1, b1 = k.split("-")
            rows.append([f"{NAMES.get(a1, a1)}  vs  {NAMES.get(b1, b1)}", q["n"], f(q.get("mean"), 3),
                         f"[{f(q.get('lo'), 3)}, {f(q.get('hi'), 3)}]", f"{q['w']}/{q['t']}/{q['l']}",
                         q.get("n_fam"), f(q.get("fam_mean"), 3), f"[{f(q.get('fam_lo'), 3)}, {f(q.get('fam_hi'), 3)}]"])
        _table(s, rows, Inches(0.2), Inches(0.9), Inches(12.9), Inches(0.26 * len(rows)), 9, first_w=Inches(4.6))
    B = S.get("by") or {}
    if B:
        s = prs.slides.add_slide(blank)
        _text(s, "By complexity, circuit type and source: DF (exact/pairs)", Inches(0.4), Inches(0.3), Inches(12.5),
              Inches(0.6), 18, True)
        rows = [["group", "rule engine (before)", "Claude direct + loop", "Claude plan + loop (after)"]]
        for g, d in B.items():
            cells = [g.replace("_", " ")]
            for arm in ("rules", "direct_loop", "plan_loop"):
                m = d.get(arm)
                cells.append(f"{f(m.get('DF'))} ({m['ok']}/{m['n']})" if m else "--")
            rows.append(cells)
        _table(s, rows, Inches(0.4), Inches(0.9), Inches(12.5), Inches(0.24 * len(rows)), 8)
    A = S.get("ablation") or {}
    if A:
        s = prs.slides.add_slide(blank)
        _text(s, "Component ablations (stratified subset): remove one component at a time", Inches(0.4), Inches(0.3),
              Inches(12.5), Inches(0.6), 18, True)
        abl = {"plan_loop": "full loop (ours)", "plan": "w/o review loop (first plan)",
               "plan_loop_housesel": "w/o structure-preserving selection", "plan_loop_last": "deliver last version",
               "plan_loop_noimg": "w/o picture", "plan_loop_norules": "w/o house rules",
               "plan_loop_nobrief": "w/o analysis brief", "plan_loop_tcl": "+ editor scripts",
               "direct": "w/o engine (direct, one shot)", "direct_loop": "w/o engine (direct + loop)"}
        rows = [["configuration", "exact / pairs", "DF", "warnings", "crossings", "$/circuit"]]
        for arm, m in A.items():
            rows.append([abl.get(arm, arm), f"{m['ok']}/{m['n']}", f(m.get("DF")), f(m.get("warn"), 1), f(m.get("X"), 1),
                         f(m.get("cost"))])
        _table(s, rows, Inches(0.4), Inches(1.0), Inches(12.5), Inches(0.35 * len(rows)), 11)


def _summary_slides_r6b(prs, blank, S):
    """Round 6b summary (scripts/r6b_make_tables.py): external methods vs ours, component ablations, groups."""
    f = lambda v, d=2: "--" if v is None else (f"{v:.{d}f}" if isinstance(v, float) else str(v))  # noqa: E731
    nm = {"elk": "ELK layered drawing", "eeschematic": "EEschematic (ISCAS 2026, re-implemented)",
          "direct": "LLM editor scripting (one shot)", "direct_loop": "LLM editor scripting + check-and-fix loop",
          "plan_loop": "ours: plan + editor-verified review loop",
          "v2": "ours: 4 plans + exemplars, consensus, review loop",
          "v4": "ours: 4 plans + exemplars, consensus, review loop, script finishing"}
    A = S["arms"]
    # round 6b v4 (test3), v2 (test2) or the frozen first version
    ours = next((m for m in ("v4", "v3", "v2") if m in A), "plan_loop")
    nm.setdefault("v3", nm["v2"])
    s = prs.slides.add_slide(blank)
    _text(s, f"{S['split']} split, {S['n_pairs']} circuits: external methods vs ours (same netlists, checks, metrics)",
          Inches(0.4), Inches(0.3), Inches(12.5), Inches(0.6), 18, True)
    rows = [["method", "exact / pairs", "DF (exact)", "DF all (fail=0)", "errors", "warnings", "crossings",
             "$/circuit", "wall s"]]
    for arm in ("elk", "eeschematic", "direct", "direct_loop", ours):
        if arm in A:
            m = A[arm]
            rows.append([nm[arm], f"{m['exact']}/{m['n']}", f(m["DF"]), f(m["DF_all"]), f(m["errors"], 1),
                         f(m["warnings"], 1), f(m["crossings"], 1), f(m["cost"]), f(m["wall"], 0)])
    _table(s, rows, Inches(0.4), Inches(1.0), Inches(12.5), Inches(0.35 * len(rows)), 11, first_w=Inches(4.2))
    V = S.get("vs_external") or {}
    if V:
        rows = [["ours vs", "pairs", "dDF all", "95% CI", "W/T/L", "both exact", "dDF (both exact)", "95% CI"]]
        for e, v in V.items():
            q, x = v["all"], v["both_exact"]
            rows.append([nm.get(e, e), q["n"], f(q["diff"], 3), f"[{f(q['ci'][0], 3)}, {f(q['ci'][1], 3)}]",
                         f"{q['wins']}/{q['ties']}/{q['losses']}", x["n"], f(x["diff"], 3),
                         f"[{f(x['ci'][0], 3)}, {f(x['ci'][1], 3)}]"])
        _table(s, rows, Inches(0.4), Inches(1.3 + 0.35 * 6), Inches(12.5), Inches(0.3 * len(rows)), 10,
               first_w=Inches(4.2))
    AB = S.get("ablations") or {}
    if AB:
        s = prs.slides.add_slide(blank)
        _text(s, "Component ablations: change one component of ours at a time (paired, failure = 0)", Inches(0.4),
              Inches(0.3), Inches(12.5), Inches(0.6), 18, True)
        o = A[ours]
        rows = [["variant", "exact / pairs", "DF all", "ours minus variant", "95% CI", "W/T/L", "warnings", "$/circuit"],
                ["ours (full)", f"{o['exact']}/{o['n']}", f(o["DF_all"], 3), "", "", "", f(o["warnings"], 1),
                 f(o["cost"])]]
        for arm, v in AB.items():
            m, q = A[arm], v["all"]
            rows.append([v["label"].replace("$\\to$", "->").replace("$\to$", "->"), f"{m['exact']}/{m['n']}",
                         f(m["DF_all"], 3), f(q["diff"], 3), f"[{f(q['ci'][0], 3)}, {f(q['ci'][1], 3)}]",
                         f"{q['wins']}/{q['ties']}/{q['losses']}", f(m["warnings"], 1), f(m["cost"])])
        _table(s, rows, Inches(0.4), Inches(1.0), Inches(12.5), Inches(0.32 * len(rows)), 10, first_w=Inches(4.0))
    G = S.get("groups") or {}
    if G:
        cols = [c for c in ("elk", "eeschematic", "direct", "direct_loop", ours) if c in A]
        short = {"elk": "ELK", "eeschematic": "EEschematic", "direct": "script", "direct_loop": "script+loop",
                 "plan_loop": "ours", "v2": "ours", "v3": "ours", "v4": "ours"}
        keys = list(G)
        for part in range(0, len(keys), 14):
            s = prs.slides.add_slide(blank)
            _text(s, "By dataset, circuit type and complexity: DF all (exact/pairs)", Inches(0.4), Inches(0.3),
                  Inches(12.5), Inches(0.6), 18, True)
            rows = [["group", "n"] + [short[c] for c in cols]]
            for g in keys[part:part + 14]:
                d = G[g]
                n = d[cols[-1]]["n"]
                rows.append([g.replace("_", " ").replace(":", ": "), n] +
                            [f"{f(d[c]['DF_all'])} ({d[c]['exact']}/{d[c]['n']})" for c in cols])
            _table(s, rows, Inches(0.4), Inches(0.9), Inches(12.5), Inches(0.3 * len(rows)), 10, first_w=Inches(3.4))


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
    ap.add_argument("--summary", default="", help="results/r6/summary.json (r6_make_tables): summary slides")
    ap.add_argument("--audit", default="", help="results/r6/visual_audit.json: per-pair notes under the drawings")
    # round 6b: BEFORE and AFTER may be the same arm of two runs (round-6 vs round-6b framework): separate records
    ap.add_argument("--before-eval", nargs="*", default=[], help="eval/metrics records of the BEFORE run")
    ap.add_argument("--after-eval", nargs="*", default=[], help="eval/metrics records of the AFTER run")
    ap.add_argument("--before-label", default="BEFORE: rule engine")
    ap.add_argument("--after-label", default="AFTER: Claude + framework")
    ap.add_argument("--intro", default="")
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
    def _load(files):
        d = {}
        for f in files:
            for ln in Path(f).read_text().splitlines():
                if ln.strip():
                    r = json.loads(ln)
                    d[(r["pair"], r["arm"])] = r
        return d
    ev = _load(a.eval)
    evb = _load(a.before_eval) if a.before_eval else ev
    eva = _load(a.after_eval) if a.after_eval else ev
    pairs.sort(key=lambda p: (ORDER.index(p["dataset"]) if p["dataset"] in ORDER else 9,
                              CAT_ORDER.index(p["category"]) if p["category"] in CAT_ORDER else 99,
                              p.get("n_devices_flat") or 0, p["pair_id"]))
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    blank = prs.slide_layouts[6]
    s = prs.slides.add_slide(blank)
    _text(s, a.title, Inches(0.6), Inches(2.2), Inches(12), Inches(1), 30, True)
    _text(s, (a.intro + "\n" if a.intro else "") +
          f"One slide per pair: input netlist | {a.before_label} | {a.after_label} | OFFICIAL drawing.\nEvery generated drawing is the saved xschem file re-netlisted by "
             "xschem and checked against the netlist (names, connections, models, parameters, ports) and by Netgen.\n"
             "DF = agreement with the official drawing (device order left/right and up/down, rows/columns, mirror "
             "pairs, port sides, label nets).", Inches(0.6), Inches(3.4), Inches(12), Inches(2), 14)
    tmp = Path(a.out).parent / "_ppt_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    audit = {}
    if a.audit and Path(a.audit).exists():
        audit = {q["pair"]: q for q in json.loads(Path(a.audit).read_text()).get("pairs", [])}
    if a.summary and Path(a.summary).exists():
        S = json.loads(Path(a.summary).read_text())
        (_summary_slides_r6b if "vs_external" in S else _summary_slides)(prs, blank, S)
    # failure / regression cases first, so averages cannot hide them
    fails = [p for p in pairs if eva.get((p["pair_id"], aarm)) is not None and
             (not eva[(p["pair_id"], aarm)].get("electrical_ok") or
              (evb.get((p["pair_id"], barm)) or {}).get("DF") is not None and
              eva[(p["pair_id"], aarm)].get("DF") is not None
              and eva[(p["pair_id"], aarm)]["DF"] < evb[(p["pair_id"], barm)]["DF"] - 0.05)]
    if fails:
        s = prs.slides.add_slide(blank)
        _text(s, "Failure and regression cases (AFTER not exact, or AFTER DF lower than BEFORE by > 0.05)",
              Inches(0.4), Inches(0.3), Inches(12.5), Inches(0.6), 20, True)
        rows = [["pair", "dataset", "type", "complexity", "BEFORE", "AFTER"]]
        for p in fails[:22]:
            rb, ra = evb.get((p["pair_id"], barm)) or {}, eva.get((p["pair_id"], aarm)) or {}
            rows.append([p["pair_id"], p["dataset"], p["category"], p["complexity"], _status(rb), _status(ra)])
        _table(s, rows, Inches(0.2), Inches(0.9), Inches(12.9), Inches(0.26 * len(rows)), 9, first_w=Inches(4.0))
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
        rb, ra = evb.get((pid, barm)), eva.get((pid, aarm))
        s = prs.slides.add_slide(blank)
        _text(s, f"{pid}   [{p['dataset']} | {p['category']} | {p['complexity']} | {p.get('n_devices_flat')} devices | "
                 f"{p.get('split')}]", Inches(0.2), Inches(0.05), Inches(13), Inches(0.4), 14, True)
        txt, size = _netlist_text(bench / pid / "input.sp")
        cw = Emu(int((W - Inches(0.4)) / 4))
        y0, ph = Inches(0.75), H - Inches(1.0)
        note = audit.get(pid)
        if note:                        # visual audit: what improved, what still differs (confirmed claims only)
            ph = ph - Inches(0.85)
            imp = "; ".join(note.get("improvements", [])[:2])
            rem = "; ".join((note.get("defects_after", []) + note.get("deviations_from_official", []))[:3])
            _text(s, f"Visual audit: AFTER vs BEFORE = {note['after_vs_before']}"
                     f"{'' if note.get('after_acceptable') else ' (not yet acceptable without rework)'}.\n"
                     f"Improved: {imp[:330]}\nStill open: {rem[:330]}", Inches(0.2) + cw, H - Inches(1.05), cw * 3,
                  Inches(0.95), 7, color=(40, 40, 120))
        _text(s, "Netlist (generation input)", Inches(0.2), Inches(0.42), cw, Inches(0.3), 10, True)
        _text(s, txt, Inches(0.2), y0, cw, ph, size, mono=True)
        for k, (lab, img, rr) in enumerate(((a.before_label, before, rb), (a.after_label, after, ra),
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
        und = _understanding(Path(arun), pid, aarm)
        if und and not note:            # with an audit note, the reading goes into the notes pane (below)
            _text(s, "Claude's reading: " + und, Inches(0.2) + cw * 2, H - Inches(1.25), cw * 2, Inches(0.9), 7,
                  color=(60, 60, 60))
        notes = s.notes_slide.notes_text_frame          # full text for the presenter view
        notes.text = "\n".join(x for x in (
            f"Claude's reading: {und}" if und else "",
            ("Visual audit improvements: " + "; ".join(note.get("improvements", []))) if note else "",
            ("Regressions: " + "; ".join(note.get("regressions", []))) if note else "",
            ("Defects in AFTER: " + "; ".join(note.get("defects_after", []))) if note else "",
            ("Deviations from official: " + "; ".join(note.get("deviations_from_official", []))) if note else "") if x)
        if p.get("complexity") in ("medium", "complex"):
            s4 = prs.slides.add_slide(blank)
            _text(s4, f"{pid}: BEFORE | AFTER | OFFICIAL at full height", Inches(0.2), Inches(0.05), Inches(13),
                  Inches(0.4), 14, True)
            cw3 = Emu(int((W - Inches(0.4)) / 3))
            for k, (lab, img, rr) in enumerate(((a.before_label, before, rb),
                                                (a.after_label, after, ra), ("OFFICIAL", ref, None))):
                x = Inches(0.2) + cw3 * k
                _text(s4, lab + ("" if rr is None and k == 2 else "   (" + _status(rr) + ")"), x, Inches(0.42), cw3,
                      Inches(0.3), 10, True)
                _pic(s4, img, x + Inches(0.03), Inches(0.75), cw3 - Inches(0.06), H - Inches(0.85))
        if p.get("complexity") == "complex" or (p.get("n_devices_flat") or 0) > 25:
            for lab, img in ((a.before_label, before), (a.after_label, after)):
                if not img:
                    continue
                s3 = prs.slides.add_slide(blank)
                _text(s3, f"{pid}: {lab} enlarged - two overlapping halves", Inches(0.2), Inches(0.05), Inches(13),
                      Inches(0.4), 14, True)
                cw2 = Emu(int((W - Inches(0.4)) / 2))
                for k, half in enumerate(_halves(img, tmp, lab.split()[0].strip(":").lower())):
                    _pic(s3, half, Inches(0.2) + cw2 * k, Inches(0.5), cw2 - Inches(0.1), H - Inches(0.6))
    prs.save(a.out)
    print(f"{len(prs.slides._sldIdLst)} slides -> {a.out}")


if __name__ == "__main__":
    main()
