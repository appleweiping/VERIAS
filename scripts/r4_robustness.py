"""Round 4: robustness of the arm comparison to the definition of designer fidelity (reviewer request).

Every selected drawing of the configured arms (r4_summary_config.json; the drawing the analysis scored, with the
same direction normalization) is re-scored under metric variants:
  primary              DF as reported (mean of the defined terms, mirror-invariant)
  strict               DF on the drawing as drawn (no mirror choice; changes only the port-side term)
  -<term>              DF with one of the seven terms left out (7 variants)
  label_empty_1        label F1 = 1 when neither the reference nor the drawing labels any net (instead of undefined)
  tie_0.25, tie_0.50   row/column clustering gap of 0.25 / 0.5 pitch instead of 0.35 (designer_fidelity.TIE)
  pair_centre          mirror pairs judged by the centre/gate-side rule used for pin-less drawings (pins dropped)
  targeted             mean of the three terms the designer cost acts on directly (pair recall, port side, label F1)
  untargeted           mean of the four position terms (order and grouping), which the cost does not compute
Per variant: per-circuit means over seeds, nine-circuit mean per arm, and the paired comparison of the primary arm
with each comparison arm (mean difference, W/T/L with |d| <= 0.005 as tie). Writes <out>.json and <out>.md.

usage: python scripts/r4_robustness.py --config scripts/server/r4_summary_config.json --out OUT/robustness
                                      [--primary "LLM intent + skills"] [--versus "Rule intent,R3b control (J)"]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

import n2s.designer_fidelity as DFM  # noqa: E402
from n2s.designer_fidelity import (DEV, DF_TERMS, POS_TERMS, TEST, layout_from_drawio, load_reference,  # noqa: E402
                                   reference_paths, rename_layout, score)
from r4_analyze_pools import normalized  # noqa: E402

TARGETED = ("pair_recall", "port_side", "label_f1")


def _mean(v):
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def variants(lay, ref) -> dict:
    s = score(lay, ref)
    terms = {k: s.get(k) for k in DF_TERMS}
    out = {"primary": s.get("DF"), "strict": s.get("DF_strict"),
           "targeted": _mean(terms[k] for k in TARGETED), "untargeted": _mean(terms[k] for k in POS_TERMS)}
    for t in DF_TERMS:
        out[f"-{t}"] = _mean(terms[k] for k in DF_TERMS if k != t)
    lab = dict(terms)
    if lab["label_f1"] is None:
        lab["label_f1"] = 1.0
    out["label_empty_1"] = _mean(lab.values())
    tie0 = DFM.TIE
    try:
        for tie in (0.25, 0.5):
            DFM.TIE = tie
            out[f"tie_{tie:.2f}"] = score(lay, ref).get("DF")
    finally:
        DFM.TIE = tie0
    out["pair_centre"] = score(replace(lay, pins={}), ref).get("DF")
    return out


def selected_drawings(arm) -> list:
    """(cid, seed, drawing, direction, rename map) of the selected drawing of every job of one configured arm."""
    run = Path(arm["run"])
    seeds = {int(s) for s in arm.get("seeds", [0, 100])}
    out = []
    for jd in sorted(p for p in run.iterdir() if (p / "row.json").exists()):
        row = json.loads((jd / "row.json").read_text(encoding="utf-8"))
        if not str(row.get("arm", "")).endswith(arm["arm_suffix"]) or int(row["seed"]) not in seeds:
            continue
        if row.get("selected_idx") is None:
            continue
        out.append((row["cid"], int(row["seed"]), jd / f"cand_{row['selected_idx']:03d}.drawio",
                    (row.get("planning_audit") or {}).get("direction"), arm.get("rename")))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--primary", default="LLM intent + skills")
    ap.add_argument("--versus", default="Rule intent,R3b control (J)")
    ap.add_argument("--refs", default=str(ROOT / "data/raw/align_reference_schematics/annotations"))
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    refs = {"al_" + c: load_reference(p) for c, p in reference_paths(a.refs, "all").items()}
    per = {}                                     # label -> variant -> circuit -> [values]
    rows = []
    for arm in cfg["arms"]:
        lab = arm["label"]
        for cid, seed, path, direction, rename in selected_drawings(arm):
            if cid not in refs or not path.exists():
                continue
            lay = layout_from_drawio(path)
            if rename:
                mp = json.loads((Path(rename) / (cid.removeprefix("al_") + ".map.json")).read_text(encoding="utf-8"))
                lay = rename_layout(lay, mp["devices"], mp["nets"])
            lay, _ = normalized(lay, direction)
            v = variants(lay, refs[cid])
            rows.append({"arm": lab, "cid": cid, "seed": seed, **v})
            for k, x in v.items():
                if x is not None:
                    per.setdefault(lab, {}).setdefault(k, {}).setdefault(cid.removeprefix("al_"), []).append(x)
    pc = {lab: {k: {c: sum(v) / len(v) for c, v in d.items()} for k, d in vs.items()} for lab, vs in per.items()}
    names = list(next(iter(pc.values())).keys()) if pc else []
    res = {"arms": {}, "paired": {}}
    for lab, vs in pc.items():
        res["arms"][lab] = {k: _mean(vs[k].get(c) for c in DEV + TEST) for k in names if k in vs}
    for other in [s.strip() for s in a.versus.split(",") if s.strip()]:
        if a.primary not in pc or other not in pc:
            continue
        res["paired"][other] = {}
        for k in names:
            p, o = pc[a.primary].get(k, {}), pc[other].get(k, {})
            d = [p[c] - o[c] for c in DEV + TEST if c in p and c in o]
            res["paired"][other][k] = {"n": len(d), "mean": _mean(d), "w": sum(x > 0.005 for x in d),
                                       "t": sum(abs(x) <= 0.005 for x in d), "l": sum(x < -0.005 for x in d)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out + ".json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    with open(a.out + "_rows.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=sorted({k for r in rows for k in r}))
        w.writeheader()
        w.writerows(rows)
    f = lambda x: "-" if x is None else f"{x:+.3f}"  # noqa: E731
    g = lambda x: "-" if x is None else f"{x:.3f}"  # noqa: E731
    arms = [a.primary] + [s.strip() for s in a.versus.split(",") if s.strip()]
    lines = ["| variant | " + " | ".join(arms) + " | " +
             " | ".join(f"{a.primary} - {o} (mean, W/T/L)" for o in arms[1:]) + " |",
             "|---|" + "---|" * (2 * len(arms) - 1)]
    for k in names:
        cells = [g(res["arms"].get(x, {}).get(k)) for x in arms]
        for o in arms[1:]:
            q = res["paired"].get(o, {}).get(k)
            cells.append(f"{f(q['mean'])}, {q['w']}/{q['t']}/{q['l']}" if q else "-")
        lines.append(f"| {k} | " + " | ".join(cells) + " |")
    Path(a.out + ".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
