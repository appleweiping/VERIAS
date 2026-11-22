"""Paired comparison of two record files of the same arm kind (round 8; e.g. an engine variant replayed from the same
cached drafts): DF-X (the endpoint; failures count 0) and the readability counts of the delivered drawings, with the
protocol's statistics (bootstrap 95% CI, Wilcoxon, sign test; significant only with >= 6 differing pairs and
Wilcoxon p < 0.05) and the readability non-inferiority margins (EXPERIMENT_PROTOCOL: crossings CI upper <= +0.5,
bends CI upper <= +2.0, util CI lower >= -0.02).

    python3 scripts/r8/paired_records.py --a runs/X/first/dev/draft_plan_only.jsonl --b runs/X/keep/dev/draft_plan_only.jsonl \
        [--label-a first --label-b keep] [--out results/r8/....md]
"""
from __future__ import annotations

import argparse
import json
import statistics as S
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "r7"))
import analyze7 as A  # noqa: E402

MARGINS = {"crossings": ("upper", 0.5), "bends": ("upper", 2.0), "util": ("lower", -0.02)}


def load(p) -> dict:
    out = {}
    for line in Path(p).read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["pair"]] = r
    return out


def metric(r, key):
    if key == "DF_X":
        return (A.df(r) or 0.0) if A.success(r) else 0.0
    if not A.success(r):
        return None
    if key in ("crossings", "bends"):
        return (r.get("amschem") or {}).get(key)
    if key == "util":
        return (r.get("compact") or {}).get("util")
    if key == "port_side":
        return A.term(r.get("df_named") or {}, "port_side")
    if key in ("S_cross", "S_bend", "S_rel", "S_orient"):
        return (r.get("amschem") or {}).get(key)
    return None


def compare(a: dict, b: dict, key: str) -> dict:
    pairs = sorted(set(a) & set(b))
    d = []
    for p in pairs:
        x, y = metric(a[p], key), metric(b[p], key)
        if x is not None and y is not None:
            d.append(y - x)
    lo, hi = A.boot_ci(d)
    nz = [x for x in d if abs(x) > 1e-9]
    return {"n": len(d), "mean_a": S.mean([metric(a[p], key) for p in pairs if metric(a[p], key) is not None] or [0]),
            "mean_b": S.mean([metric(b[p], key) for p in pairs if metric(b[p], key) is not None] or [0]),
            "diff": S.mean(d) if d else None, "lo": lo, "hi": hi, "w": sum(x > 1e-9 for x in d),
            "l": sum(x < -1e-9 for x in d), "t": len(d) - len(nz), "wilcoxon": A.wilcoxon_p(d) if nz else None,
            "sign": A.sign_p(d) if nz else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--label-a", default="a")
    ap.add_argument("--label-b", default="b")
    ap.add_argument("--out")
    x = ap.parse_args()
    a, b = load(x.a), load(x.b)
    common = sorted(set(a) & set(b))
    out = [f"# {x.label_b} vs {x.label_a} ({len(common)} common pairs)", "",
           f"- a: `{x.a}` ({len(a)} records, code {sorted({str(r.get('code_version'))[:12] for r in a.values()})})",
           f"- b: `{x.b}` ({len(b)} records, code {sorted({str(r.get('code_version'))[:12] for r in b.values()})})",
           f"- deliverable: a {sum(A.success(a[p]) for p in common)}/{len(common)}, "
           f"b {sum(A.success(b[p]) for p in common)}/{len(common)}", "",
           "| metric | n | a | b | b − a | 95% CI | b > a / ties / b < a | Wilcoxon p | margin |",
           "|---|---|---|---|---|---|---|---|---|"]
    for key in ("DF_X", "port_side", "crossings", "bends", "util", "S_cross", "S_bend", "S_rel", "S_orient"):
        c = compare(a, b, key)
        if not c["n"]:
            continue
        m = ""
        if key in MARGINS:
            side, lim = MARGINS[key]
            ok = (c["hi"] is not None and c["hi"] <= lim) if side == "upper" else (c["lo"] is not None and c["lo"] >= lim)
            m = f"{side} {lim:+} {'met' if ok else 'NOT met'}"
        f = lambda v: "–" if v is None else f"{v:.4f}"
        out.append(f"| {key} | {c['n']} | {f(c['mean_a'])} | {f(c['mean_b'])} | {f(c['diff'])} | [{f(c['lo'])}, "
                   f"{f(c['hi'])}] | {c['w']} / {c['t']} / {c['l']} | {f(c['wilcoxon'])} | {m} |")
    text = "\n".join(out) + "\n"
    if x.out:
        Path(x.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
