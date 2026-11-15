"""Round 6b: aggregate the blind pairwise-preference judgments (scripts/workflows/r6b_pref_audit.js) with the key
written by scripts/r6b_pref_batches.py.

  python scripts/r6b_pref_aggregate.py --result <workflow result json> --key results/r6b/pref/key.json \
         --out results/r6b/pref/summary.json

Per pair and criterion ('official', 'readable') each of the two judges (X/Y swapped) votes for method a, method b or
a tie; the pair's verdict is the sum (+1 a, -1 b, 0 tie per vote): > 0 a wins, < 0 b wins, 0 tie. Also: the share of
pairs where the two judges agree (position-bias check), acceptability per method (both judges / either judge), and
the verdicts by dataset, category and complexity.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = json.loads(Path(a.result).read_text(encoding="utf-8"))
    res = res.get("judgments", res)
    K = json.loads(Path(a.key).read_text(encoding="utf-8"))
    ma, mb, key, meta = K["a"], K["b"], K["key"], K.get("meta", {})
    votes = defaultdict(lambda: defaultdict(list))      # pair -> criterion -> [+1/-1/0]
    acc = defaultdict(lambda: {ma: [], mb: []})
    reasons = defaultdict(list)
    for r in res:
        j = r["judge"]
        for e in r.get("pairs", []):
            pid = e.get("pair")
            if pid not in key:
                continue
            km = key[pid][j]
            for crit in ("official", "readable"):
                v = e.get(crit)
                votes[pid][crit].append(0 if v == "tie" else (1 if km.get(v) == ma else -1))
            acc[pid][km["X"]].append(bool(e.get("x_acceptable")))
            acc[pid][km["Y"]].append(bool(e.get("y_acceptable")))
            reasons[pid].append({"judge": j, "official": e.get("official"), "readable": e.get("readable"),
                                 "X": km["X"], "Y": km["Y"], "reason": e.get("reason")})
    per = {}
    for pid, cv in votes.items():
        row = {"meta": meta.get(pid, {})}
        for crit, vs in cv.items():
            s = sum(vs)
            row[crit] = "a" if s > 0 else "b" if s < 0 else "tie"
            row[f"{crit}_agree"] = len(vs) == 2 and vs[0] == vs[1]
            row[f"{crit}_votes"] = vs
        row["acceptable"] = {m: {"both": len(v) == 2 and all(v), "either": any(v)} for m, v in acc[pid].items()}
        per[pid] = row

    def tally(rows):
        out = {"n": len(rows)}
        for crit in ("official", "readable"):
            w = sum(r.get(crit) == "a" for r in rows)
            l_ = sum(r.get(crit) == "b" for r in rows)
            out[crit] = {"a_wins": w, "ties": len(rows) - w - l_, "b_wins": l_,
                         "judges_agree": round(sum(bool(r.get(f"{crit}_agree")) for r in rows) / max(1, len(rows)), 3)}
        for m in (ma, mb):
            out[f"acceptable_both:{m}"] = sum(r["acceptable"].get(m, {}).get("both", False) for r in rows)
            out[f"acceptable_either:{m}"] = sum(r["acceptable"].get(m, {}).get("either", False) for r in rows)
        return out
    rows = list(per.values())
    summ = {"a": ma, "b": mb, "all": tally(rows), "skipped": K.get("skipped", [])}
    for g in ("dataset", "category", "complexity"):
        grp = defaultdict(list)
        for r in rows:
            grp[str(r["meta"].get(g))].append(r)
        summ[f"by_{g}"] = {k: tally(v) for k, v in sorted(grp.items())}
    summ["per_pair"] = per
    summ["reasons"] = reasons
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(summ, indent=1), encoding="utf-8")
    t = summ["all"]
    print(f"{ma} vs {mb}: n={t['n']}")
    for crit in ("official", "readable"):
        c = t[crit]
        print(f"  {crit:9s} {ma} {c['a_wins']} / tie {c['ties']} / {mb} {c['b_wins']}  (judges agree {c['judges_agree']})")
    print(f"  acceptable (both judges): {ma} {t[f'acceptable_both:{ma}']}, {mb} {t[f'acceptable_both:{mb}']}")
    for g in ("category", "complexity", "dataset"):
        for k, v in summ[f"by_{g}"].items():
            print(f"  {g}={k:22s} n={v['n']:3d} official {v['official']['a_wins']}/{v['official']['ties']}/"
                  f"{v['official']['b_wins']} readable {v['readable']['a_wins']}/{v['readable']['ties']}/"
                  f"{v['readable']['b_wins']}")


if __name__ == "__main__":
    main()
