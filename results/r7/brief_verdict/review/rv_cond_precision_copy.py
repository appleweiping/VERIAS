"""Conditional precision of brief-v2 claims as would-be checks, on LLM-direct's dev_confirm90 drafts (offline, read-only).

For every dev_confirm90 pair: the brief-v2 claims (claim_adherence.v2_claims, current code), tested on the official
drawing and on LLM-direct's scored draft (runs/r7/dev/llm_direct, no brief / hints / exemplars). For each kind:
how often the draft breaks the claim, and of those, how often the official drawing follows it (= the precision of a
check that fires whenever the draft breaks the claim). Also the existing arrangement checks' aligned flags.
Split: the 30 probe pairs vs the 60 others (held out from every probe-based choice).
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import claim_adherence as CA  # noqa: E402

ROOT = CA.ROOT
RUN = ROOT / "runs/r7/dev"


def session_of(pid):
    from n2s.bench7 import load_design
    from n2s.recognize import recognize
    deck = (CA.BENCH / pid / "input.sp").read_text()
    c = load_design(deck, pid, flatten=False)
    return SimpleNamespace(circuit=c, st=recognize(c), deck_text=deck, name=pid)


def scored(pid, rec):
    from n2s.drawing import Drawing
    k = rec["scored_version"]
    p = RUN / "llm_direct" / pid / f"v{k}" / "drawing.json"
    if not p.exists():
        p = RUN / "llm_direct" / pid / "final" / "drawing.json"
    return Drawing.from_json(p.read_text())


def main():
    from n2s.studio.arrangecheck import findings as ac_findings
    from n2s.studio.brief import brief_data, conventions
    from n2s.studio.briefclaims import Geo
    from n2s.studio.tools import load_prior

    conv = conventions()
    prior = load_prior(CA.PRIOR)
    sub = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())
    probe = set(sub["dev_probe30"])
    recs = CA.load(RUN / "llm_direct.jsonl")
    rows, skipped = [], Counter()
    for pid in sub["dev_confirm90"]:
        rec = recs[pid]
        if rec.get("scored_version") is None:
            skipped["no_scored"] += 1
            continue
        try:
            s = session_of(pid)
            data = brief_data(s)
            cls, _hidden, _funcs = CA.v2_claims(s, data, conv)
            D = {"official": CA.official(pid), "draft": scored(pid, rec)}
        except Exception as e:  # noqa: BLE001
            skipped[f"err:{type(e).__name__}"] += 1
            continue
        G = {k: Geo(d) for k, d in D.items()}
        pred = prior.predict_pairs(s.circuit, s.st)
        fs = ac_findings(D["draft"], s.circuit, st=s.st, conv=conv, mode="draft", pred=pred, rationale=False)["findings"]
        for cl, meta in cls:
            res = {k: CA.test(cl, G[k], D[k]) for k in D}
            if any(v is None for v in res.values()):
                skipped["unanswerable"] += 1
                continue
            fol = {k: v[0] for k, v in res.items()}
            anchors = CA.anchor_pairs(cl)
            touch = [f for f in fs if f["code"] in ("mirror_same_side", "prior_conflict")
                     and frozenset(f["devices"][:2]) in anchors]
            al = [f for f in touch if not fol["draft"] and CA.aligned(cl, f, res["draft"][1], G["draft"])]
            rows.append({"pair": pid, "probe": pid in probe, "kind": cl["kind"], "qual": cl.get("qual"),
                         "rate": meta.get("rate"), "f_official": fol["official"], "f_draft": fol["draft"],
                         "aligned": bool(al)})
    (HERE / "cond_precision_dev90.json").write_text(json.dumps({"rows": rows, "skipped": dict(skipped)}, indent=0))
    out = [f"rows {len(rows)}; skipped {dict(skipped)}"]
    for name, sel in (("all90", lambda r: True), ("probe30", lambda r: r["probe"]), ("other60", lambda r: not r["probe"])):
        R = [r for r in rows if sel(r)]
        br = [r for r in R if not r["f_draft"]]
        fl = [r for r in br if r["aligned"]]
        out.append(f"{name}: claims {len(R)}, draft follows {sum(r['f_draft'] for r in R)}, official follows "
                   f"{sum(r['f_official'] for r in R)}; draft breaks {len(br)}, official follows those "
                   f"{sum(r['f_official'] for r in br)} ({sum(r['f_official'] for r in br) / max(1, len(br)):.2f}); "
                   f"aligned flags {len(fl)}, right {sum(r['f_official'] for r in fl)}")
        for lo, hi in ((0.85, 9), (0.8, 0.85), (0.7, 0.8), (0, 0.7)):
            b = [r for r in br if r["rate"] is not None and lo <= r["rate"] < hi]
            if b:
                out.append(f"   stated rate [{lo},{hi}): breaks {len(b)}, official follows {sum(r['f_official'] for r in b)}"
                           f" ({sum(r['f_official'] for r in b) / len(b):.2f})")
    out.append("by kind@qual, other60 / all90: breaks, official follows those, precision")
    t = defaultdict(lambda: Counter())
    for r in rows:
        if not r["f_draft"]:
            for scope in (("all90",) + (() if r["probe"] else ("other60",))):
                key = (r["kind"], r["qual"], scope)
                t[key]["n"] += 1
                t[key]["o"] += r["f_official"]
                t[key]["fl"] += r["aligned"]
                t[key]["flo"] += r["aligned"] and r["f_official"]
    kinds = sorted({(k, q) for (k, q, _s) in t}, key=lambda kq: -t[(kq[0], kq[1], "all90")]["n"])
    for k, q in kinds:
        a, o = t[(k, q, "all90")], t[(k, q, "other60")]
        if a["n"] >= 3:
            out.append(f"  {k}@{q}: other60 {o['n']}/{o['o']} ({o['o'] / max(1, o['n']):.2f}) | all90 {a['n']}/{a['o']} "
                       f"({a['o'] / max(1, a['n']):.2f}); aligned flags all90 {a['fl']} right {a['flo']}")
    txt = "\n".join(out)
    (HERE / "cond_precision_dev90.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
