"""Benchmark B3 (ALIGN, reference-free) table (EXPERIMENT_PROTOCOL "Benchmark B3"): per arm, by view (as shipped /
flattened) and by size bin (<= 10, 11-25, 26-63, > 63 devices, flattened count): deliverable, valid (deliverable and
R_overlap 0), crossings, bends, R_overlap and util of the delivered drawings, time, calls. A pair without a record
or with an error counts as a failure in every denominator.

    python3 scripts/r8/b3_table.py --root runs/r8_b3_40eb51eb --arms rules,prior,elk,... [--out results/r8/b3_align.md]
"""
from __future__ import annotations

import argparse
import json
import statistics as S
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BINS = (("<=10", 0, 10), ("11-25", 11, 25), ("26-63", 26, 63), (">63", 64, 10 ** 9))


def last_records(p: Path) -> dict:
    out = {}
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["pair"]] = r
    return out


def row(recs: list, pairs: list) -> dict:
    by = {r["pair"]: r for r in recs}
    n = len(pairs)
    ok = [by[p] for p in pairs if p in by and by[p].get("deliverable") and not by[p].get("error")]
    am = [r.get("amschem") or {} for r in ok]
    mean = lambda xs: round(S.mean(xs), 3) if xs else None  # noqa: E731
    return {"n": n, "ran": sum(p in by for p in pairs), "deliverable": len(ok),
            "valid": sum(bool(a.get("valid_amschem")) for a in am),
            "crossings": mean([a["crossings"] for a in am if a.get("crossings") is not None]),
            "bends": mean([a["bends"] for a in am if a.get("bends") is not None]),
            "R_overlap": mean([a["R_overlap"] for a in am if a.get("R_overlap") is not None]),
            "util": mean([(r.get("compact") or {}).get("util") for r in ok if (r.get("compact") or {}).get("util") is not None]),
            "time_s": mean([r.get("time") or 0 for r in recs if r["pair"] in pairs]),
            "calls": mean([r.get("calls") for r in recs if r["pair"] in pairs and r.get("calls") is not None])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    man = json.loads((ROOT / "data/r8_align/manifest.json").read_text())["pairs"]
    root = Path(a.root)
    arms = [x for x in a.arms.split(",") if x]
    recs = {arm: last_records(root / "align" / f"{arm}.jsonl") for arm in arms}
    groups = [("all", [m["id"] for m in man])]
    groups += [(f"view {v}", [m["id"] for m in man if m["view"] == v]) for v in ("hierarchical", "flattened")]
    groups += [(f"size {name}", [m["id"] for m in man if lo <= m["n_dev"] <= hi]) for name, lo, hi in BINS]
    out = ["# B3: ALIGN designs, reference-free (data/r8_align/manifest.json)", "",
           f"Root `{a.root}`. Delivered drawings only for the counts; failures (no record, an error, not deliverable) "
           "stay in every denominator. 'view hierarchical' = the designs as shipped (cells kept).", "",
           "| group | arm | pairs | ran | deliverable | valid | crossings | bends | R_overlap | util | time_s | calls |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for g, pairs in groups:
        for arm in arms:
            r = row(list(recs[arm].values()), pairs)
            f = lambda v: "–" if v is None else v  # noqa: E731
            out.append(f"| {g} | {arm} | {r['n']} | {r['ran']} | {r['deliverable']} | {r['valid']} | {f(r['crossings'])} | "
                       f"{f(r['bends'])} | {f(r['R_overlap'])} | {f(r['util'])} | {f(r['time_s'])} | {f(r['calls'])} |")
    fails = []
    for arm in arms:
        for m in man:
            r = recs[arm].get(m["id"])
            if r is None or r.get("error") or not r.get("deliverable"):
                why = "no record" if r is None else (str(r.get("error"))[:90] if r.get("error") else
                                                     str((r.get("xs_named_diffs") or [r.get("gate_error")])[:1])[:90])
                fails.append(f"| {arm} | {m['id']} | {m['n_dev']} | {why} |")
    out += ["", "## Failures", "", "| arm | pair | devices | why |", "|---|---|---|---|"] + fails
    text = "\n".join(out) + "\n"
    if a.out:
        Path(a.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
