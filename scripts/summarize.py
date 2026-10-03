"""Summarize a results.jsonl: per method x tier aggregates (mean over circuits)."""
import json
import sys
from collections import defaultdict
from statistics import mean, median

rows = [json.loads(l) for l in open(sys.argv[1])]
group_by_tier = "--no-tier" not in sys.argv
METRICS = ["exact_strict", "exact_nobulk", "ged_sim", "crossings", "bends", "wirelength_per_dev", "area_per_dev",
           "n_labels", "convention_score", "conv_symmetry", "conv_flow_down", "conv_signal_flow", "conv_stack_aligned",
           "symbol_overlaps", "wire_through_symbol", "dangling_ends", "ref_agree", "weave_self_match", "ladder",
           "llm_calls", "llm_in", "llm_out", "wall"]


def agg(rs, k):
    vals = [r[k] for r in rs if r.get(k) is not None and not isinstance(r.get(k), str)]
    if not vals:
        return "-"
    if isinstance(vals[0], bool):
        return f"{100 * sum(vals) / len(vals):.0f}%"
    return f"{mean(vals):.2f}"


groups = defaultdict(list)
for r in rows:
    key = (r["method"], r.get("model", "-"), r.get("tier", "all") if group_by_tier else "all")
    groups[key].append(r)
hdr = ["method", "model", "tier", "n", "err"] + METRICS
print("\t".join(hdr))
for key in sorted(groups):
    rs = groups[key]
    ok = [r for r in rs if "error" not in r]
    print("\t".join([*key, str(len(rs)), str(len(rs) - len(ok))] + [agg(ok, k) for k in METRICS]))
bad = [r for r in rows if r["method"] == "rules" and (not r.get("exact_strict") or "error" in r)]
if bad:
    print("\nNON-EXACT/ERROR rules cases:", [(r["id"], r.get("error", "")[:100]) for r in bad])
