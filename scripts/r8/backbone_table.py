"""Backbone pilot table (round 8): the same arms on the same pairs, one run root per Claude-family backbone.

    python3 scripts/r8/backbone_table.py --ids-file runs/r8_backbone_029c670a/pilot.ids \
        --root opus55=runs/r8_probe_83eefe70 \
        --root sonnet55=runs/r8_backbone_029c670a/claude-code-sonnet55 \
        --root haiku55=runs/r8_backbone_029c670a/claude-code-haiku55 \
        --arms llm_draft_loop,draft_only@llm_draft_loop,draft_plan_only@llm_draft_loop,llm_direct,amschem \
        --out results/r8/backbone_pilot.md

DF-X is the endpoint (version 2, read from `df_named` as analyze7 reads it); a pair an arm failed counts 0. The AMSchem
metrics are read from each record's `amschem` block (invalid outputs score 0 on the S_* terms, as in analyze7).
Paired differences are within a backbone, ours (the first arm) minus each other arm, over the same pairs.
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


def load(root: Path, split: str, arm: str) -> dict:
    p = root / split / f"{arm}.jsonl"
    rows = {}
    if not p.exists():
        return rows
    for line in p.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["pair"]] = r          # the last record of a pair wins (a --resume re-run)
    return rows


def mean(v):
    v = [x for x in v if x is not None]
    return S.mean(v) if v else None


def f3(x):
    return "–" if x is None else f"{x:.3f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids-file", required=True)
    ap.add_argument("--root", action="append", required=True, help="NAME=run root (repeatable, in table order)")
    ap.add_argument("--arms", required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--out")
    a = ap.parse_args()
    ids = [x.strip() for x in Path(a.ids_file).read_text().split() if x.strip()]
    arms = a.arms.split(",")
    roots = [(n, Path(p)) for n, p in (r.split("=", 1) for r in a.root)]
    out = [f"# Backbone pilot ({len(ids)} dev pairs: {', '.join(ids)})", "",
           "DF-X version 2 (the endpoint); failures count 0. Same code for every backbone (the method and harness "
           "files are identical between the run commits); only the model profile differs.", "",
           "| backbone | arm | n | deliverable | DF_X_all | calls | out_tokens | Valid % | S_cross | S_bend | S_rel | "
           "S_orient | code |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    paired = []
    for name, root in roots:
        per_arm = {}
        for arm in arms:
            rows = load(root, a.split, arm)
            rs = [rows.get(p) for p in ids]
            have = [r for r in rs if r is not None]
            if not have:
                out.append(f"| {name} | {arm} | 0 | – | – | – | – | – | – | – | – | – | – |")
                continue
            dfx = [(A.df(r) or 0.0) if A.success(r) else 0.0 for r in have]
            per_arm[arm] = {r["pair"]: d for r, d in zip(have, dfx)}
            am = [r.get("amschem") or {} for r in have]
            valid = [bool(m.get("valid_amschem")) for m in am]

            def s(t):
                return mean([(m.get(t) or 0.0) if v else 0.0 for m, v in zip(am, valid)])
            codes = sorted({str(r.get("code_version"))[:8] for r in have})
            out.append(f"| {name} | {arm} | {len(have)} | {sum(A.success(r) for r in have)}/{len(have)} | "
                       f"{f3(mean(dfx))} | {f3(mean([r.get('calls') for r in have]))} | "
                       f"{mean([r.get('out_tokens') for r in have]) or 0:.0f} | {100 * mean(valid):.0f} | "
                       f"{f3(s('S_cross'))} | {f3(s('S_bend'))} | {f3(s('S_rel'))} | {f3(s('S_orient'))} | "
                       f"{','.join(codes)} |")
        ours = per_arm.get(arms[0]) or {}
        for arm in arms[1:]:
            other = per_arm.get(arm) or {}
            common = [p for p in ids if p in ours and p in other]
            if not common:
                continue
            d = [ours[p] - other[p] for p in common]
            w = sum(x > 1e-9 for x in d)
            l = sum(x < -1e-9 for x in d)
            paired.append(f"| {name} | {arms[0]} − {arm} | {len(common)} | {S.mean(d):+.3f} | {w}/{len(d) - w - l}/{l} |")
    out += ["", "## Paired, within a backbone (ours minus the arm; wins/ties/losses for ours)", "",
            "| backbone | difference | n | mean | w/t/l |", "|---|---|---|---|---|"] + paired
    out += ["", "Five pairs is a pilot: it shows whether the ordering of the arms survives a change of backbone, not "
            "a significant difference."]
    text = "\n".join(out) + "\n"
    if a.out:
        Path(a.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
