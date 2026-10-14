"""VLM evaluations over saved artifacts (WP-L; I4 §4.5, §4.8; ROUND3_DECISIONS U2): read-back, pairwise preference and
the VLM task battery, plus an offline report of the battery.

Read-back + preference over the PNG artifacts of a run_bench output dir:
  python scripts/run_evals.py --run runs/pilot2 --set ag_strat --per-tier 8 \
      --vrt-methods rules,weave,agent_vis,direct --reader gpt-6-astra \
      --pairs agent_vis:weave,agent_vis:rules --judges gpt-6-astra,grok-4.6 --workers 6
  Read-backs are scored name-anchored with the drawing's net styles (evals.score_reading; records carry
  vrt_scoring='named'); --legacy-vrt writes the round-2 record instead. Preference records carry the both-order
  consistency class (win / loss / tie / position_biased / mixed).
VLM task battery (items: scripts/make_tasks.py, stimuli: scripts/make_stimuli.py):
  python scripts/run_evals.py --tasks data/tasks/ag_test.jsonl --manifest stimuli/manifest.json \
      --conditions agent_labels,agent_labels_wired,rules_bon,posctl_easy,posctl_hard \
      --readers gpt-6-astra,claude-opus-5-5 --set ag_test --per-tier 30 --seed 1 --out battery.jsonl
Report (offline; no API call):
  python scripts/run_evals.py --report battery.jsonl --compare agent_labels:agent_labels_wired,agent_labels:rules_bon
  Accuracy per reader and condition with circuit-bootstrap 95% CIs; the positive-control gate (posctl_hard less
  accurate than posctl_easy, exact one-sided McNemar p <= --alpha) comes first and no condition contrast is inferred
  unless the battery detects it; decisions are better / worse / inconclusive -- never 'equivalent' (the battery is
  proxy evidence and not powered for equivalence; VLM readers transcribe label-drawn nets better, a known bias stated
  next to every number).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

lock = threading.Lock()
BIAS_NOTE = "known bias: VLM readers transcribe label-drawn nets better; proxy evidence only, never comprehension"


def png_path(art: Path, cid: str, method: str, model: str, no_llm=()):
    tag = method if method in no_llm else model
    p = art / f"{cid}__{method}__{tag}.png"
    return p if p.exists() else None


def _done(out: Path):
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            if line.strip():
                done.add(tuple(json.loads(line)["key"]))
    return done


def load_items(a):
    from run_bench import load_set
    items = load_set(a.set, a.per_tier, a.seed)
    if a.tiers:
        from n2s.datasets import size_tier
        keep = set(a.tiers.split(","))
        items = [it for it in items if size_tier(len(it["circuit"].devices)) in keep]
    if a.ids:
        keep_ids = set(a.ids.split(","))
        items = [it for it in items if it["id"] in keep_ids]
    if a.max_dev:
        items = [it for it in items if len(it["circuit"].devices) <= a.max_dev]
    return items


def _execute(jobs, work, out, workers, show):
    with ThreadPoolExecutor(workers) as ex:
        for k, f in enumerate(as_completed([ex.submit(work, j) for j in jobs])):
            rec = f.result()
            if "error" not in rec:
                with lock, open(out, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
            print(f"[{k + 1}/{len(jobs)}] {rec['key']} {show(rec)} {rec.get('error', '')[:80]}", flush=True)


# ----------------------------------------------------------------------------------------------- read-back / preference
def run_vrt_pref(a):
    from n2s.drawio import read_drawio
    from n2s.evals import preference, visual_roundtrip
    from run_bench import NO_LLM
    run = Path(a.run)
    art = run / "artifacts"
    out = Path(a.out) if a.out else run / "evals.jsonl"
    done = _done(out)
    jobs = []
    for it in load_items(a):
        cid = it["id"]
        for m in [x for x in a.vrt_methods.split(",") if x]:
            for reader in a.reader.split(","):
                key = ("vrt", cid, m, reader)
                p = png_path(art, cid, m, a.model, NO_LLM)
                if p and key not in done:
                    jobs.append((key, it, p, None))
        for pr in [x for x in a.pairs.split(",") if x]:
            mx, my = pr.split(":")
            px, py = png_path(art, cid, mx, a.model, NO_LLM), png_path(art, cid, my, a.model, NO_LLM)
            if not (px and py):
                continue
            for j in a.judges.split(","):
                key = ("pref", cid, f"{mx}>{my}", j)
                if key not in done:
                    jobs.append((key, it, px, py))
    print(f"{len(jobs)} eval jobs", flush=True)

    def work(job):
        key, it, p1, p2 = job
        rec = {"key": list(key), "id": it["id"], "n_dev": len(it["circuit"].devices)}
        try:
            if key[0] == "vrt":
                dr = p1.with_suffix(".drawio")
                sch = read_drawio(dr.read_text(encoding="utf-8")) if (dr.exists() and not a.legacy_vrt) else None
                rec.update(visual_roundtrip(p1.read_bytes(), it["circuit"], model=key[3], tag=f"vrt:{it['id']}",
                                            drawing=sch, legacy=a.legacy_vrt))
                rec["method"] = key[2]
            else:
                s, votes, cons = preference(p1.read_bytes(), p2.read_bytes(), key[3], tag=f"judge:{it['id']}",
                                            with_consistency=True)
                rec.update(pair=key[2], judge=key[3], score=s, votes=votes, consistent=cons)
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)[:300]
        return rec

    _execute(jobs, work, out, a.workers, lambda r: r.get("vrt_exact", r.get("score")))


# ----------------------------------------------------------------------------------------------- task battery
def run_tasks(a):
    from n2s.evals import ask_task, score_task
    tasks = [json.loads(x) for x in Path(a.tasks).read_text().splitlines() if x.strip()]
    man = json.loads(Path(a.manifest).read_text())
    base = Path(a.manifest).parent
    stim = {(e["circuit"], e["condition"]): e for e in man.get("entries", [])}
    circuits = {it["id"]: it["circuit"] for it in load_items(a)}
    conds = [x for x in a.conditions.split(",") if x]
    out = Path(a.out)
    done = _done(out)
    jobs = []
    for item in tasks:
        cid = item["circuit"]
        if cid not in circuits:
            continue
        if item.get("block") == "positive_control":
            want = [x for x in conds if x.startswith("posctl")]
        elif item.get("conditions"):
            want = [x for x in conds if x in item["conditions"] and not x.startswith("posctl")]
        else:
            want = [x for x in conds if not x.startswith("posctl")]
        for cond in want:
            e = stim.get((cid, cond))
            if e is None:
                continue
            for reader in a.readers.split(","):
                key = ("task", item["item_id"], cond, reader)
                if key not in done:
                    jobs.append((key, item, cond, e, reader))
    print(f"{len(jobs)} task-battery jobs", flush=True)

    def work(job):
        key, item, cond, e, reader = job
        rec = {"key": list(key), "item_id": item["item_id"], "circuit": item["circuit"], "task": item["task"],
               "block": item.get("block"), "stratum": item.get("stratum"), "condition": cond, "reader": reader,
               "png_sha256": e.get("png_sha256")}
        try:
            c = circuits[item["circuit"]]
            r = ask_task((base / e["png"]).read_bytes(), item, reader, c, tag=f"task:{item['item_id']}:{cond}")
            rec.update(answer=r["answer"], confidence=r["confidence"], parse_ok=r["parse_ok"], usage=r["usage"],
                       **score_task(c, item, r["answer"]))
        except Exception as e2:  # noqa: BLE001
            rec["error"] = repr(e2)[:300]
        return rec

    _execute(jobs, work, out, a.workers, lambda r: r.get("correct"))


# ----------------------------------------------------------------------------------------------- report
def mcnemar_exact(b: int, c: int, one_sided: bool = False) -> float:
    """Exact McNemar p from the discordant counts b (first condition right, second wrong) and c; the one-sided test is
    b > c."""
    n = b + c
    if n == 0:
        return 1.0
    if one_sided:
        return min(1.0, sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n)
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n)


def cluster_ci(recs, boot, seed=20261014):
    import numpy as np
    by = defaultdict(list)
    for r in recs:
        by[r["circuit"]].append(1.0 if r.get("correct") else 0.0)
    keys = sorted(by)
    if not keys:
        return float("nan"), float("nan"), float("nan"), 0
    s = np.array([sum(by[k]) for k in keys])
    n = np.array([len(by[k]) for k in keys])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(keys), size=(boot, len(keys)))
    lo, hi = np.percentile(s[idx].sum(1) / n[idx].sum(1), [2.5, 97.5])
    return float(s.sum() / n.sum()), float(lo), float(hi), int(n.sum())


def paired(recs, ca, cb, reader):
    by = defaultdict(dict)
    for r in recs:
        if r["reader"] == reader:
            by[r["item_id"]][r["condition"]] = bool(r.get("correct"))
    pairs = [(v[ca], v[cb]) for v in by.values() if ca in v and cb in v]
    return len(pairs), sum(1 for x, y in pairs if x and not y), sum(1 for x, y in pairs if y and not x)


def report(path: str, compare: str, boot: int = 2000, alpha: float = 0.05, min_n: int = 48, out=print) -> dict:
    recs = [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
    recs = [r for r in recs if "error" not in r]
    readers = sorted({r["reader"] for r in recs})
    out(f"# VLM task battery report ({len(recs)} answers; {BIAS_NOTE})")
    out("## accuracy by reader and condition (circuit-cluster bootstrap 95% CI)")
    for rd in readers:
        for cond in sorted({r["condition"] for r in recs if r["reader"] == rd}):
            est, lo, hi, n = cluster_ci([r for r in recs if r["reader"] == rd and r["condition"] == cond], boot)
            out(f"  {rd} {cond}: accuracy {est:.3f} 95% CI [{lo:.3f}, {hi:.3f}] (n={n})")
    out(f"## positive control (gate: posctl_hard less accurate than posctl_easy, exact one-sided McNemar, "
        f"alpha {alpha})")
    gate = {}
    pc = [r for r in recs if r.get("block") == "positive_control"]
    for rd in readers:
        n, b, c = paired(pc, "posctl_easy", "posctl_hard", rd)
        p = mcnemar_exact(b, c, one_sided=True)
        gate[rd] = n > 0 and b > c and p <= alpha
        out(f"  positive control {rd}: n={n} items, easy-only correct {b}, hard-only correct {c}, p={p:.3g} -> "
            f"{'detected' if gate[rd] else 'NOT detected'}")
    out(f"## decisions (better / worse / inconclusive; equivalence is never concluded; any equivalence claim would "
        f"need n >= {min_n})")
    main_recs = [r for r in recs if r.get("block") != "positive_control"]
    for pr in [x for x in compare.split(",") if x]:
        ca, cb = pr.split(":")
        for rd in readers:
            n, b, c = paired(main_recs, ca, cb, rd)
            p = mcnemar_exact(b, c)
            if not gate.get(rd):
                verdict = "no inference (positive control not detected)"
            elif p <= alpha:
                verdict = "better" if b > c else "worse"
            else:
                verdict = "inconclusive"
            note = f"; n={n} below {min_n}" if n < min_n else ""
            out(f"decision {rd} {ca} vs {cb}: {verdict} (paired items {n}, discordant {b}/{c}, McNemar p={p:.3g}{note})")
    return gate


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", default="")
    ap.add_argument("--set", default="ag_strat")
    ap.add_argument("--per-tier", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default="claude-sonnet-5", help="model whose LLM-method artifacts to use")
    ap.add_argument("--vrt-methods", default="")
    ap.add_argument("--reader", default="gpt-6-astra")
    ap.add_argument("--legacy-vrt", action="store_true", help="round-2 read-back record (name-agnostic scoring)")
    ap.add_argument("--pairs", default="")
    ap.add_argument("--judges", default="gpt-6-astra")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--tiers", default="", help="comma list of size tiers to include (default: all)")
    ap.add_argument("--ids", default="", help="comma list of circuit ids to include (default: all)")
    ap.add_argument("--max-dev", type=int, default=0, help="only circuits with at most this many devices")
    ap.add_argument("--tasks", default="", help="task-battery items (scripts/make_tasks.py)")
    ap.add_argument("--manifest", default="", help="stimulus manifest (scripts/make_stimuli.py)")
    ap.add_argument("--conditions", default="agent_labels,agent_labels_wired,rules_bon,posctl_easy,posctl_hard")
    ap.add_argument("--readers", default="gpt-6-astra,claude-opus-5-5")
    ap.add_argument("--out", default="")
    ap.add_argument("--report", default="", help="battery results to report on (offline)")
    ap.add_argument("--compare", default="agent_labels:agent_labels_wired,agent_labels:rules_bon")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--equivalence-min-n", type=int, default=48)
    a = ap.parse_args(argv)
    if a.report:
        report(a.report, a.compare, a.boot, a.alpha, a.equivalence_min_n)
        return 0
    if a.tasks:
        if not (a.manifest and a.out):
            ap.error("--tasks needs --manifest and --out")
        run_tasks(a)
        return 0
    if not a.run:
        ap.error("one of --run, --tasks or --report is required")
    run_vrt_pref(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
