"""Round 5 (review 2): layout agreement of our drawings with the official ALIGN drawings, per pair.

For every pair with an annotation of its official drawing (data/align_pairs/annotations/<id>.json: device centres in
our device names, mirror pairs, rows, columns, groups, port anchors), the delivered drawing is scored with the
designer-fidelity metric of round 4 (src/n2s/designer_fidelity.py): DF = mean of tau_x_inv (left/right order),
tau_y (top/bottom order), ari_row / ari_col (row / column grouping), pair_recall (official mirror pairs drawn
mirrored), port_side, label_f1. The annotations are evaluation data only; the generator never reads them.

usage:
  python scripts/r5_layout_fidelity.py --drawings DIR [--baseline DIR] [--json OUT.json] [--md OUT.md]
DIR is a deliverables directory (<id>.drawio) or a run directory (al_<id>__<arm>__s0/selected.drawio).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
ANN = ROOT / "data/align_pairs/annotations"
TERMS = ("DF", "tau_x_inv", "tau_y", "ari_row", "ari_col", "pair_recall", "port_side", "label_f1")


def drawing_of(d: Path, cid: str):
    p = d / f"{cid}.drawio"
    if p.exists():
        return p
    hits = sorted(d.glob(f"al_{cid}__*__s0/selected.drawio"))
    return hits[0] if hits else None


def score_dir(d: Path) -> dict:
    from n2s.designer_fidelity import layout_from_drawio, load_reference, score
    recs = json.loads((ROOT / "data/align_pairs/inputs.json").read_text(encoding="utf-8"))["pairs"]
    out = {}
    for r in recs:
        cid = r["id"]
        a = ANN / f"{cid}.json"
        p = drawing_of(d, cid)
        if not a.exists() or p is None:
            out[cid] = None
            continue
        ref = load_reference(a, netlist=ROOT / "data/align_pairs/inputs" / f"{cid}.sp")
        s = score(layout_from_drawio(p, rails=ref.rails), ref)
        out[cid] = {k: s.get(k) for k in TERMS + ("coverage", "n_common", "n_ref", "mirror_chosen")}
    return out


def fmt(v):
    return "-" if v is None else f"{v:.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drawings", required=True)
    ap.add_argument("--baseline", default="")
    ap.add_argument("--json", default="")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    cur = score_dir(Path(a.drawings))
    base = score_dir(Path(a.baseline)) if a.baseline else {}
    lines = ["| pair | DF | " + " | ".join(TERMS[1:]) + (" | baseline DF | change |" if base else " |"),
             "|---|" + "---|" * len(TERMS) + ("---|---|" if base else "")]
    vals, bvals = [], []
    for cid, s in cur.items():
        if s is None:
            continue
        b = (base.get(cid) or {}).get("DF") if base else None
        vals.append(s["DF"])
        if b is not None:
            bvals.append(b)
        row = f"| {cid} | {fmt(s['DF'])} | " + " | ".join(fmt(s[k]) for k in TERMS[1:])
        if base:
            ch = "" if b is None or s["DF"] is None else f"{s['DF'] - b:+.2f}"
            row += f" | {fmt(b)} | {ch} |"
        else:
            row += " |"
        lines.append(row)
    n = len([v for v in vals if v is not None])
    mean = sum(v for v in vals if v is not None) / max(1, n)
    lines.append(f"\n{n} pairs scored; mean DF {mean:.3f}" +
                 (f" (baseline {sum(bvals) / max(1, len(bvals)):.3f})" if bvals else ""))
    text = "\n".join(lines)
    print(text)
    if a.md:
        Path(a.md).write_text(text + "\n", encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps({"current": cur, "baseline": base}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
