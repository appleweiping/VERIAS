"""Round 6: what the model did inside the loop - review actions, which revisions were exact and better, what the
engine could not honour from the first plan, how many plan entries had to be repaired, which version was delivered.

  python scripts/r6_loop_stats.py --run runs/r6_final --eval runs/r6_final/eval.jsonl --out results/r6/loop_stats
         [--arms plan_loop,review,direct_loop,...] [--split test]

Per arm (sessions = flat jobs and every cell of a hierarchical job): versions per session, share of exact versions,
review actions (revise / edit / accept / failed call), per review round whether the new version is exact, lowers
the house score of its parent, and (flat pairs, eval --versions) changes DF; first-plan fidelity (fully honoured,
labels rolled back, gate sides not honoured, port sides not honoured, label fallback); plan repairs reported by
the validator (unknown devices, slot collisions, rails as labels ...); delivered version (first / later).
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def sessions(arm_dir: Path):
    if (arm_dir / "design.json").exists():
        d = json.loads((arm_dir / "design.json").read_text())
        return [(c, arm_dir / "cells" / c) for c in d.get("cells", [])]
    return [(None, arm_dir)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--eval", default="")
    ap.add_argument("--out", default="results/r6/loop_stats")
    ap.add_argument("--arms", default="plan_loop,review,direct_loop,plan_loop_noimg,plan_loop_norules,"
                                      "plan_loop_nobrief,plan_loop_tcl,rules_fix")
    ap.add_argument("--split", default="test")
    ap.add_argument("--bench", default="data/r6_bench")
    a = ap.parse_args()
    run = Path(a.run)
    man = {p["pair_id"]: p for p in json.loads((Path(a.bench) / "manifest.json").read_text())["pairs"]}
    vdf = {}
    if a.eval and Path(a.eval).exists():
        for ln in Path(a.eval).read_text().splitlines():
            if ln.strip():
                r = json.loads(ln)
                if r.get("version_DF"):
                    vdf[(r["pair"], r["arm"])] = {int(k): v for k, v in r["version_DF"].items()}
    S = {}
    for arm in a.arms.split(","):
        st = defaultdict(list)
        acts = Counter()
        rep_kinds = Counter()
        for pd in sorted(p for p in run.iterdir() if p.is_dir() and man.get(p.name, {}).get("split") == a.split):
            ad = pd / arm
            if not ((ad / "session.json").exists() or (ad / "design.json").exists()):
                continue
            for cell, sd in sessions(ad):
                sj = sd / "session.json"
                if not sj.exists():
                    continue
                s = json.loads(sj.read_text())
                vs = s.get("versions", [])
                st["versions"].append(len(vs))
                st["exact_share"].append(sum(bool(v.get("electrical_ok")) for v in vs) / len(vs) if vs else 0)
                for e in s.get("events", []):
                    if "review_round" in e:
                        acts[e.get("action") or "none"] += 1
                    if "autofix_round" in e:
                        acts["autofix:" + ("none" if not e.get("actions") else "act")] += 1
                    if "plan_failed" in e:
                        acts["plan_failed"] += 1
                byidx = {v["idx"]: v for v in vs}
                dfs = vdf.get((pd.name, arm), {}) if cell is None else {}
                for j, v in enumerate(vs[1:], start=1):
                    # the version this one revised: recorded parent, else the latest earlier version that was built
                    # (a review revises the drawing it was shown; older records have no parent field)
                    if v.get("parent") is not None and v.get("parent") in byidx:
                        par = byidx[v["parent"]]
                    else:
                        built = [x for x in vs[:j] if x.get("electrical_ok") is not None and x.get("sha256")]
                        par = built[-1] if built else vs[0]
                    st["rev_exact"].append(bool(v.get("electrical_ok")))
                    if v.get("electrical_ok") and par.get("electrical_ok"):
                        st["rev_better_house"].append((v.get("score") or 0) < (par.get("score") or 0) - 1e-9)
                        if v["idx"] in dfs and par["idx"] in dfs:
                            st["rev_dDF"].append(dfs[v["idx"]] - dfs[par["idx"]])
                if vs:
                    fid = vs[0].get("fidelity") or {}
                    if fid:
                        st["fid_honoured"].append(bool(fid.get("honoured")))
                        st["fid_label_rollbacks"].append(len(fid.get("label_rollbacks") or []))
                        st["fid_gate_mismatch"].append(len(fid.get("gate_mismatch") or []))
                        st["fid_port_side_mismatch"].append(len(fid.get("port_side_mismatch") or []))
                        st["fid_fallback_labels"].append(bool(fid.get("fallback_labels")))
                sel = s.get("selected")
                st["delivered_first"].append(sel == (vs[0]["idx"] if vs else None))
                st["delivered_none"].append(sel is None)
            log = ad / "job.log"
            if log.exists():
                for m in re.finditer(r"plan: ok=\S+ score=\S+ repairs=(\d+)", log.read_text(errors="replace")):
                    st["plan_repairs"].append(int(m.group(1)))
        if not st:
            continue
        mean = lambda xs: (sum(xs) / len(xs)) if xs else None  # noqa: E731
        S[arm] = {"sessions": len(st["versions"]), "versions_mean": mean(st["versions"]),
                  "exact_version_share": mean(st["exact_share"]), "actions": dict(acts),
                  "revisions": len(st["rev_exact"]), "revision_exact": mean([float(x) for x in st["rev_exact"]]),
                  "revision_better_house": mean([float(x) for x in st["rev_better_house"]]),
                  "revision_dDF_mean": mean(st["rev_dDF"]), "revision_dDF_n": len(st["rev_dDF"]),
                  "revision_dDF_up": sum(x > 0.01 for x in st["rev_dDF"]),
                  "revision_dDF_down": sum(x < -0.01 for x in st["rev_dDF"]),
                  "first_plan_honoured": mean([float(x) for x in st["fid_honoured"]]),
                  "label_rollbacks_mean": mean(st["fid_label_rollbacks"]),
                  "gate_mismatch_mean": mean(st["fid_gate_mismatch"]),
                  "port_side_mismatch_mean": mean(st["fid_port_side_mismatch"]),
                  "label_fallback_share": mean([float(x) for x in st["fid_fallback_labels"]]),
                  "plan_repairs_mean": mean(st["plan_repairs"]), "plan_repairs_n": len(st["plan_repairs"]),
                  "plans_with_repairs": sum(x > 0 for x in st["plan_repairs"]),
                  "delivered_first_version": mean([float(x) for x in st["delivered_first"]]),
                  "delivered_none": sum(st["delivered_none"])}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(S, indent=1))
    keys = ["sessions", "versions_mean", "exact_version_share", "revisions", "revision_exact", "revision_better_house",
            "revision_dDF_mean", "revision_dDF_up", "revision_dDF_down", "first_plan_honoured", "label_rollbacks_mean",
            "gate_mismatch_mean", "port_side_mismatch_mean", "plan_repairs_mean", "plans_with_repairs",
            "delivered_first_version", "delivered_none"]
    lines = [f"# Loop statistics ({a.split} split)", "", "| arm | " + " | ".join(keys) + " | actions |",
             "|" + "---|" * (len(keys) + 2)]
    for arm, d in S.items():
        cells = [(f"{d[k]:.3f}" if isinstance(d[k], float) else str(d[k])) for k in keys]
        lines.append(f"| {arm} | " + " | ".join(cells) + f" | {d['actions']} |")
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
