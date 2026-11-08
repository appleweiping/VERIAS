"""Round 6b: aggregate a visual-audit workflow result (scripts/workflows/r6b_visual_audit.js) into counts by verdict,
complexity and category, with every claim re-checked: a regression / defect / 'worse' / 'acceptable' / 'better'
counts only if the second reviewer confirmed it.

  python scripts/r6b_audit_aggregate.py --result RESULT.json --batches results/r6b/audit/m2/batches.json --out DIR
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--batches", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = json.loads(Path(a.result).read_text(encoding="utf-8"))
    meta = {x["pair"]: x for b in json.loads(Path(a.batches).read_text(encoding="utf-8")) for x in b}
    rows = []
    import re
    for b in res:
        # the claims as the workflow sent them (same order), matched to the re-check by their number ('k. ...'); a
        # claim echoed verbatim also matches by text
        sent = []
        for p in b["audit"]["pairs"]:
            sent += [(p["pair"], f"regression: {r}") for r in p.get("regressions") or []]
            sent += [(p["pair"], f"defect in AFTER: {d}") for d in p.get("defects_after") or []]
            if p.get("after_vs_before") == "worse":
                sent.append((p["pair"], "AFTER is overall worse than BEFORE"))
            if p.get("after_acceptable"):
                sent.append((p["pair"], "AFTER is acceptable to a designer without rework"))
            if p.get("after_vs_before") == "better":
                sent.append((p["pair"], "AFTER is overall better than BEFORE"))
        ok = {}
        for c in b.get("checks", []):
            m = re.match(r"\s*(\d+)\.\s", c.get("claim", ""))
            if m and 1 <= int(m.group(1)) <= len(sent):
                ok[sent[int(m.group(1)) - 1]] = c["holds"]
            ok[(c["pair"], c["claim"])] = c["holds"]
        for p in b["audit"]["pairs"]:
            pid = p["pair"]

            def held(claim):
                return ok.get((pid, claim), False)
            verdict = p["after_vs_before"]
            if verdict == "worse" and not held("AFTER is overall worse than BEFORE"):
                verdict = "same (worse not confirmed)"
            if verdict == "better" and not held("AFTER is overall better than BEFORE"):
                verdict = "same (better not confirmed)"
            rows.append({"pair": pid, **{k: meta.get(pid, {}).get(k) for k in ("category", "complexity", "dataset")},
                         "verdict": verdict,
                         "acceptable": bool(p["after_acceptable"]) and held("AFTER is acceptable to a designer "
                                                                            "without rework"),
                         "regressions": [r for r in p["regressions"] if held(f"regression: {r}")],
                         "defects": [d for d in p["defects_after"] if held(f"defect in AFTER: {d}")],
                         "improvements": p["improvements"], "deviations": p["deviations_from_official"],
                         "reading": p["circuit_reading"]})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "audit.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    by = defaultdict(Counter)
    for r in rows:
        for g in ("all", f"cx:{r['complexity']}", f"cat:{r['category']}"):
            by[g][r["verdict"].split(" ")[0]] += 1
            by[g]["acceptable"] += int(r["acceptable"])
            by[g]["n"] += 1
    L = ["# Visual audit (confirmed claims only)", "", "| group | n | better | same | mixed | worse | acceptable |",
         "|---|---|---|---|---|---|---|"]
    for g, c in sorted(by.items(), key=lambda x: (x[0] != "all", x[0])):
        L.append(f"| {g} | {c['n']} | {c['better']} | {c['same']} | {c['mixed']} | {c['worse']} | {c['acceptable']} |")
    L += ["", "## Per pair"]
    for r in sorted(rows, key=lambda r: (r["complexity"] or "", r["pair"])):
        L.append(f"- **{r['pair']}** ({r['category']}, {r['complexity']}): {r['verdict']}; acceptable "
                 f"{'yes' if r['acceptable'] else 'no'}")
        for k in ("improvements", "regressions", "defects", "deviations"):
            if r[k]:
                L.append(f"  - {k}: " + "; ".join(r[k][:5]))
    (out / "audit.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:20]))


if __name__ == "__main__":
    main()
