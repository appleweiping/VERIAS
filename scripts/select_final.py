"""Apply the pre-registered selection rule (refine-logs/SELECTION.md) to the stage-1 development runs.

  python ../dev/scripts/select_final.py --run A3_dev   (from the runs dir)

Rule: mean selection score over the AG dev S-L circuits on which all five configurations are exact (lower is better);
if the best two differ by < 2% of the best mean, prefer fewer LLM calls, then fewer candidates.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

CONFIGS = {"agent_plan": (1, 2), "agent_vis": (3, 4), "agent_seeds": (1, 4), "agent_roles": (1, 4), "agent_labels": (1, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="A3_dev")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(Path(a.run) / "results.jsonl") if l.strip()]
    by = defaultdict(dict)
    for r in rows:
        if r.get("model") in ("-", "claude-sonnet-5") and r.get("tier") != "XL(>45)":
            by[r["method"]][r["id"]] = r
    exact = lambda r: r is not None and "error" not in r and r.get("exact_strict")  # noqa: E731
    print("exactness per method (strict):")
    for m in sorted(by):
        n = len(by[m])
        bad = [i for i, r in by[m].items() if not exact(r)]
        print(f"  {m:14s} {n - len(bad)}/{n}" + (f"  not exact: {bad[:8]}" if bad else ""))
    ids = sorted(set.intersection(*[set(i for i, r in by[m].items() if exact(r)) for m in CONFIGS]))
    print(f"\ncircuits where all five configurations are exact: {len(ids)}")
    res = {m: mean(by[m][i]["sel_score"] for i in ids) for m in CONFIGS}
    for m, v in sorted(res.items(), key=lambda x: x[1]):
        print(f"  {m:14s} mean selection score {v:.3f}   (calls {CONFIGS[m][0]}, candidates {CONFIGS[m][1]})")
    ranked = sorted(res, key=res.get)
    best, second = ranked[0], ranked[1]
    if res[second] - res[best] < 0.02 * res[best]:
        cand = [m for m in ranked if res[m] - res[best] < 0.02 * res[best]]
        final = sorted(cand, key=lambda m: (CONFIGS[m][0], CONFIGS[m][1], res[m]))[0]
        print(f"\nwithin 2%: {cand} -> tie rule (fewer calls, fewer candidates) picks {final}")
    else:
        final = best
    print(f"\nFINAL = {final}")


if __name__ == "__main__":
    main()
