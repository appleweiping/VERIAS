"""Round 7: the plain generality-review deck. One slide per sampled NSX cell: the netlist given to the framework (C-raw,
left), our drawing (middle), the designer's own xschem drawing (right), the cell's status line (certificate,
re-verification, Netgen, ngspice, DF against the designer's drawing) and its source (repository, path, licence).

Reads only files:
  <sample>                       the drawn sample manifest (scripts/r7_nsx/draw_r7.py --out ...): ids and strata
  data/locked/nsx_v1/candidates.json   per-cell repository, path, licence, project (read for the sampled ids only)
  <inputs>/<id>.sp               the C-raw netlist the framework drew
  <deliverables>/<id>.drawio|svg|png + MANIFEST.json   our drawing and its verification record
  <designer>/<id>.png            the designer's drawing rendered by xschem (scripts/r7_nsx/render_sch.py)
  --df / --ngspice               scripts/r7_nsx/layout_fidelity.py --json, scripts/r6_ngspice_check.py ngspice.jsonl

usage: python scripts/r7_nsx/make_deck.py --sample S.json --inputs DIR --deliverables DIR --designer DIR --out D.pptx
       [--df DF.json] [--ngspice ngspice.jsonl] [--intro intro.txt] [--title "..."]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import r5_make_review_deck as D  # noqa: E402  (the plain round-5 deck: same layout and helpers)

# PDK layout-geometry instance parameters (diffusion areas / perimeters, contact counts, stress distances): they do not
# change the circuit drawn and make every MOS line ~240 characters, so the slide shows them as one "..." (display only;
# a comment line on the slide says so). Long lines are then wrapped as SPICE continuation lines.
GEOM = {"ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd"}
WRAP = 62


def display_lines(path):
    import re
    tok = re.compile(r"\S+='[^']*'|\S+=\"[^\"]*\"|\S+")
    out, elided = [], False
    for line in D.netlist_lines(path):
        toks = tok.findall(line)
        keep, gap = [], False
        for t in toks:
            if "=" in t and t.split("=", 1)[0].lower() in GEOM:
                if not gap:
                    keep.append("...")
                gap = elided = True
                continue
            keep.append(t)
            gap = False
        cur = ""
        for t in keep:
            if cur and len(cur) + 1 + len(t) > WRAP:
                out.append(cur)
                cur = "+ " + t
            else:
                cur = f"{cur} {t}" if cur else t
        out.append(cur)
    return (["* ... = layout parameters ad/as/pd/ps/nrd/nrs/sa/sb/sd (not shown)"] if elided else []) + out


def main():
    from PIL import Image
    from pptx import Presentation
    from pptx.util import Inches
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--deliverables", required=True)
    ap.add_argument("--designer", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--df", default="")
    ap.add_argument("--ngspice", default="")
    ap.add_argument("--intro", default="")
    ap.add_argument("--title", default="Generality test: unseen open-PDK circuits - our framework vs. the designer's drawing")
    a = ap.parse_args()
    sample = json.loads(Path(a.sample).read_text(encoding="utf-8"))
    ids = [c["id"] for c in sample["sample"]]
    stratum = {c["id"]: c.get("stratum", "") for c in sample["sample"]}
    cand = json.loads((ROOT / "data/locked/nsx_v1/candidates.json").read_text(encoding="utf-8"))
    info = {c["id"]: c for c in cand["candidates"] if c["id"] in set(ids)}
    deliv = Path(a.deliverables)
    man = {}
    if (deliv / "MANIFEST.json").exists():
        for r in json.loads((deliv / "MANIFEST.json").read_text(encoding="utf-8")):
            man[r["circuit"]] = r
    dfs = {}
    if a.df:
        cur = json.loads(Path(a.df).read_text(encoding="utf-8")).get("current", {})
        dfs = {k: {"current": (v or {}).get("DF"), "baseline": None} for k, v in cur.items()}
    ngs = {}
    if a.ngspice and Path(a.ngspice).exists():
        for line in Path(a.ngspice).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            ngs[r.get("pair") or r.get("id") or r.get("circuit")] = r
    fail = {}
    ip = Path(a.inputs) / "INPUTS.json"
    if ip.exists():
        for r in json.loads(ip.read_text(encoding="utf-8")):
            if not r.get("ok", True) and r.get("id"):
                rej = r.get("reject") or {}
                why = r.get("error") or (rej.get("reason") if isinstance(rej, dict) and rej.get("reason") else None)
                if why is None and isinstance(rej, dict):
                    why = "; ".join(f"{k}: {v}" for k, v in rej.items() if v)
                fail[r["id"]] = "ingest failed - " + str(why)[:110]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(D.SLIDE_W), Inches(D.SLIDE_H)
    blank = prs.slide_layouts[6]
    s = prs.slides.add_slide(blank)
    D.add_text(s, 0.6, 2.4, 12, 0.6, [a.title], 24, font="Arial", bold=True)
    intro = Path(a.intro).read_text(encoding="utf-8").splitlines() if a.intro else [
        f"{len(ids)} cells drawn from the locked NSX-v1 frame (refine-logs/round7/GENERALITY_PROTOCOL.md).",
        "Each slide: netlist given to the framework (left), our drawing (middle), the designer's own xschem drawing (right).",
        "Status line: device count, certificate, re-verification from the saved file, Netgen against the input, ngspice",
        "equivalence, and layout agreement DF with the designer's drawing (0..1)."]
    D.add_text(s, 0.6, 3.2, 12, 3.8, intro, 14, font="Arial")
    img_w = (D.SLIDE_W - 2 * D.MARGIN - D.NET_W - 2 * D.GAP) / 2
    body_h = D.SLIDE_H - D.TOP - 0.45
    for k, cid in enumerate(ids, 1):
        c = info.get(cid, {})
        s = prs.slides.add_slide(blank)
        D.add_text(s, D.MARGIN, 0.08, 7.2, 0.3, [f"{k}. {cid}  ({stratum.get(cid, '')})"], 15, font="Arial", bold=True)
        status = D.status_of(man.get(cid), dfs.get(cid), ngs.get(cid))
        if man.get(cid) is None:                   # round 7: why there is no drawing (ingest / verification)
            why = fail.get(cid)
            if why is None and Path(a.deliverables, "..", "run").exists():
                rows = list(Path(a.deliverables, "..", "run").glob(f"al_{cid}__*__s0/row.json"))
                if rows and not json.loads(rows[0].read_text(encoding="utf-8")).get("verified"):
                    why = "no drawing verified (every candidate failed the certificate)"
            status = "no drawing" + (f": {why}" if why else "")
        D.add_text(s, 7.4, 0.12, D.SLIDE_W - 7.4 - D.MARGIN, 0.3, [status[:150]], 9, font="Arial",
                   color=(0x33, 0x33, 0x33))
        xs = [D.MARGIN, D.MARGIN + D.NET_W + D.GAP, D.MARGIN + D.NET_W + D.GAP + img_w + D.GAP]
        for x, wd, cap in ((xs[0], D.NET_W, "Netlist (framework input, C-raw)"), (xs[1], img_w, "Our framework"),
                           (xs[2], img_w, "Designer's drawing (xschem)")):
            D.add_text(s, x, D.TOP - 0.2, wd, 0.2, [cap], 10, font="Arial", bold=True, color=(0x44, 0x44, 0x44))
        sp = Path(a.inputs) / f"{cid}.sp"
        if sp.exists():
            D.netlist_block(s, display_lines(sp), xs[0], D.TOP + 0.05, D.NET_W, body_h)
        ours = D.ours_image(deliv, cid)
        if ours is not None:
            D.add_picture_fit(s, ours, xs[1], D.TOP + 0.05, img_w, body_h)
        else:
            D.add_text(s, xs[1], D.TOP + 1, img_w, 0.5, ["(no drawing produced)"], 14, font="Arial")
        dp = Path(a.designer) / f"{cid}.png"
        if dp.exists():
            D.add_picture_fit(s, D.autocrop(Image.open(dp)), xs[2], D.TOP + 0.05, img_w, body_h)
        src = f"Source: {c.get('repo', '?')} @ {str(c.get('sha', ''))[:10]}  {c.get('path', '')}  (licence {c.get('license', '?')})"
        D.add_text(s, D.MARGIN, D.SLIDE_H - 0.33, D.SLIDE_W - 2 * D.MARGIN, 0.25, [src[:230]], 8, font="Arial",
                   color=(0x55, 0x55, 0x55))
    prs.save(a.out)
    print(f"wrote {a.out}: {len(prs.slides)} slides")


if __name__ == "__main__":
    sys.exit(main())
