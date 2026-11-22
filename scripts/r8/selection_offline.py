"""Offline selection study (round 8, dev only, no model call): reference-free pickers over heterogeneous candidates of
one pair, scored by the recorded name-bound DF-X of the picked arm.

Candidates (saved drawings of a run root): the method's final drawing, its draft A, its realised draft B, LLM-direct,
the learned prior and the rules engine. Pickers:
  ours        the method's own pick (reference point)
  oracle      the best candidate by DF-X against the reference (upper bound, not a method)
  mbr         the candidate with the highest mean DF-X against the other candidates (consensus)
  prior_agree the LLM candidate with the highest DF-X against the prior's drawing

    python3 scripts/r8/selection_offline.py --root runs/r8_probe_83eefe70 [--split dev] [--out results/r8/selection_offline.md]
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from n2s import fidelity as F  # noqa: E402
from n2s.drawing import Drawing  # noqa: E402

LOOP = "llm_draft_loop"
ARMS = {"ours": LOOP, "A": f"draft_only@{LOOP}", "B": f"draft_plan_only@{LOOP}", "direct": "llm_direct",
        "prior": "prior", "rules": "rules"}
LLM = ("ours", "A", "B", "direct")


def load(root: Path, split: str, arm: str) -> dict:
    p = root / split / f"{arm}.jsonl"
    return {json.loads(l)["pair"]: json.loads(l) for l in p.open()} if p.exists() else {}


def drawing(root: Path, split: str, key: str, rec: dict):
    if not rec or not rec.get("deliverable"):
        return None
    arm = ARMS[key]
    if "@" in arm:              # derived arm: a version of the method's session
        d = root / split / LOOP / rec["pair"] / f"v{rec['scored_version']}" / "drawing.json"
    else:
        d = root / split / arm / rec["pair"] / "final" / "drawing.json"
    return Drawing.from_json(d.read_text()) if d.exists() else None


def agree(a, b) -> float:
    ident = {n: n for n in a.devices if n in b.devices}
    if not ident:
        return 0.0
    return float(F.score(a, b, ident).get("DF_X") or 0.0)


def dfx(rec) -> float:
    return float((rec.get("df_named") or {}).get("DF_X") or 0.0) if rec and rec.get("deliverable") else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--out")
    a = ap.parse_args()
    root = Path(a.root)
    recs = {k: load(root, a.split, arm) for k, arm in ARMS.items()}
    pairs = sorted(recs["ours"])
    picks = {k: [] for k in ("ours", "oracle", "oracle_llm", "mbr", "mbr_llm", "prior_agree")}
    rows = []
    for p in pairs:
        dr = {k: drawing(root, a.split, k, recs[k].get(p)) for k in ARMS}
        sc = {k: dfx(recs[k].get(p)) for k in ARMS}
        have = [k for k in ARMS if dr[k] is not None]
        llm = [k for k in LLM if k in have]
        picks["ours"].append(sc["ours"])
        picks["oracle"].append(max(sc[k] for k in have))
        picks["oracle_llm"].append(max(sc[k] for k in llm))
        cons = {k: st.mean(agree(dr[k], dr[o]) for o in have if o != k) for k in have}
        m = max(have, key=lambda k: cons[k])
        picks["mbr"].append(sc[m])
        cons_l = {k: st.mean(agree(dr[k], dr[o]) for o in llm if o != k) if len(llm) > 1 else 0 for k in llm}
        ml = max(llm, key=lambda k: cons_l[k])
        picks["mbr_llm"].append(sc[ml])
        pa = max(llm, key=lambda k: agree(dr[k], dr["prior"]) if dr["prior"] is not None else 0)
        picks["prior_agree"].append(sc[pa])
        rows.append((p, {k: round(sc[k], 3) for k in ARMS}, m, ml, pa))
    lines = [f"# Offline selection study ({a.root}, split {a.split}, {len(pairs)} pairs; no model call)", "",
             "| picker | mean DF_X | vs ours |", "|---|---|---|"]
    base = st.mean(picks["ours"])
    for k, v in picks.items():
        lines.append(f"| {k} | {st.mean(v):.3f} | {st.mean(v) - base:+.3f} |")
    lines += ["", "| pair | " + " | ".join(ARMS) + " | mbr | mbr_llm | prior_agree |",
              "|" + "---|" * (len(ARMS) + 4)]
    for p, sc, m, ml, pa in rows:
        lines.append(f"| {p} | " + " | ".join(f"{sc[k]:.3f}" for k in ARMS) + f" | {m} | {ml} | {pa} |")
    txt = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(txt)
    print("\n".join(lines[:12]))


if __name__ == "__main__":
    main()
