"""Round 5 (review 2): no-regression gate between two deliverable sets of the 39 ALIGN pairs.

A pair passes when its new drawing is certified (pipeline.evaluate on the saved file), re-verified from the saved
bytes (n2s.reverify) and independently name-bound (xschem + Netgen, scripts/r4_native_lvs.py), AND its layout
agreement with the official drawing (designer fidelity DF, scripts/r5_layout_fidelity.py) is not lower than the
baseline's by more than --tol. The gate also reports the routing rung (0-3 wired, 4-5 all-label fallbacks).

usage: python scripts/r5_gate.py --new DELIV_DIR --base DELIV_DIR [--tol 0.02] [--md OUT.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src"), str(ROOT)]


def manifest(d: Path) -> dict:
    p = d / "MANIFEST.json"
    return {r["circuit"]: r for r in json.loads(p.read_text(encoding="utf-8"))} if p.exists() else {}


def certified(m: dict | None) -> bool:
    return bool(m and not m.get("error") and m.get("verified") and m.get("reverify_verified")
                and m.get("native_name_bound"))


def rung_of(m: dict | None):
    """Routing rung of a delivered drawing, from the run's row.json next to its source drawing."""
    if not m or not m.get("source_drawing"):
        return None
    src = Path(m["source_drawing"])
    p = (src if src.is_absolute() else ROOT / src).parent / "row.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("rung")
    except (OSError, ValueError):
        return None


def main():
    from r5_layout_fidelity import score_dir
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--tol", type=float, default=0.02)
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    new, base = Path(a.new), Path(a.base)
    mn, mb = manifest(new), manifest(base)
    dn, db = score_dir(new), score_dir(base)
    recs = json.loads((ROOT / "data/align_pairs/inputs.json").read_text(encoding="utf-8"))["pairs"]
    rows, fails, better, worse = [], [], 0, 0
    for r in recs:
        cid = r["id"]
        cn, cb = certified(mn.get(cid)), certified(mb.get(cid))
        fn, fb = (dn.get(cid) or {}).get("DF"), (db.get(cid) or {}).get("DF")
        rung_n, rung_b = rung_of(mn.get(cid)), rung_of(mb.get(cid))
        why = []
        if not cn:
            why.append("not certified/re-verified/name-bound")
        if fn is not None and fb is not None and fn < fb - a.tol:
            why.append(f"DF {fb:.2f} -> {fn:.2f}")
        if fn is not None and fb is not None:
            better += fn > fb + a.tol
            worse += fn < fb - a.tol
        if why:
            fails.append((cid, why))
        f = lambda v: "-" if v is None else f"{v:.2f}"  # noqa: E731
        rows.append(f"| {cid} | {'yes' if cb else 'NO'} | {'yes' if cn else 'NO'} | {rung_b} -> {rung_n} | {f(fb)} | {f(fn)} | "
                    f"{'' if fn is None or fb is None else f'{fn - fb:+.2f}'} | {'; '.join(why)} |")
    vals = [(dn[c] or {}).get("DF") for c in dn if dn.get(c)]
    bvals = [(db[c] or {}).get("DF") for c in db if db.get(c)]
    mean = lambda v: sum(x for x in v if x is not None) / max(1, len([x for x in v if x is not None]))  # noqa: E731
    out = ["| pair | base certified | new certified | rung | base DF | new DF | change | gate |",
           "|---|---|---|---|---|---|---|---|", *rows,
           f"\nmean DF {mean(bvals):.3f} -> {mean(vals):.3f}; better {better}, worse {worse} (tol {a.tol}); "
           f"gate failures: {len(fails)}"]
    text = "\n".join(out)
    print(text)
    for cid, why in fails:
        print("FAIL", cid, "; ".join(why))
    if a.md:
        Path(a.md).write_text(text + "\n", encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
