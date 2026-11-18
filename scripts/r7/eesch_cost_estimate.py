"""Cost estimate of the EEschematic arm (scripts/r7/run_eesch.py) from the round-6b run of the same pipeline on the
same model and CLI (runs/r6b_final/ledger.jsonl, meta.baseline 'eeschematic'; no model call here).

Round 6b: per pair the last run of the pipeline whose calls all succeeded (runs cut by the subscription's usage limit
are infrastructure failures and left out); answered calls and live model latency per pair, and the size of the netlist
EEschematic was shown (non-comment lines of eeschematic.json's 'netlist': devices, V sources, the helper supply).
Prediction: calls per pair = the round-6b mean of the pair's size bin (<= 8, 9-16, > 16 netlist lines), capped at
--max-calls; latency = calls x the round-6b mean live latency per call; plus a fixed per-pair overhead for the session,
the gate and the evaluation. Pairs EEschematic cannot express (eeschematic.cannot_express on the flattened deck,
including the round-7 rule for I sources) cost no call. Dev subsets: the decks are read (dev only), and the coverage
figures of BASELINES.md are printed per subset ('coverage': expressible pairs that need only the release's device
kinds, extension devices by kind, pairs with I sources, hierarchical pairs, pairs above 30 flattened devices).
Test subset: manifest metadata only (kinds of the top cell, n_dev_flat; a hierarchical pair is expressible with the
dev hierarchical rate) - no test deck or reference is read.

Usage: python scripts/r7/eesch_cost_estimate.py --r6b /path/to/runs/r6b_final [--jobs 2] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import statistics as S
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

BINS = ((0, 8), (9, 16), (17, 10 ** 6))
SUPPORTED = {"nmos", "pmos", "vsrc", "res", "cap", "ind", "diode", "npn", "pnp"}   # isrc: cannot_express
OVERHEAD_S = 15.0          # session set-up, the pipeline's own renders, the gate (xschem x2, render), DF-X


def r6b_pairs(run_dir: Path) -> list:
    """[(pair, answered calls, live latency s, netlist lines or None, out tokens, notional cost)] of the last
    complete run per pair."""
    led = [json.loads(x) for x in (run_dir / "ledger.jsonl").read_text().splitlines() if x.strip()]
    ee = [r for r in led if (r.get("meta") or {}).get("baseline") == "eeschematic"]
    runs, cur = defaultdict(list), {}
    for r in ee:
        cid = r["tag"].split(":")[1]
        if r["meta"].get("call") == 0 and r["meta"].get("step") == "place":
            cur[cid] = cur.get(cid, -1) + 1
        runs[(cid, cur.get(cid, 0))].append(r)
    last = {}
    for (cid, k), rs in runs.items():
        if all(r["ok"] for r in rs) and rs and (cid not in last or k > last[cid][0]):
            last[cid] = (k, rs)
    out = []
    for cid, (_k, rs) in sorted(last.items()):
        p = run_dir / cid / "eeschematic" / "eeschematic.json"
        n = None
        if p.exists():
            net = json.loads(p.read_text()).get("netlist") or ""
            n = sum(1 for ln in net.splitlines() if ln.strip() and ln.strip()[0] not in "*.")
        live = [r for r in rs if not r["cached"]]
        out.append((cid, len(rs), sum(r["latency_s"] for r in live), n,
                    sum(r["usage"]["output_tokens"] for r in live), sum(r["cost_usd"] or 0.0 for r in live)))
    return out


def bin_of(n: int) -> int:
    return next(i for i, (lo, hi) in enumerate(BINS) if lo <= n <= hi)


def model(pairs: list) -> dict:
    sized = [p for p in pairs if p[3] is not None]
    by = defaultdict(list)
    for p in sized:
        by[bin_of(p[3])].append(p[1])
    live = [p for p in pairs if p[2] > 0]
    calls_live = sum(p[1] for p in live)
    return {"n_pairs": len(pairs), "n_sized": len(sized),
            "calls_mean": S.mean(p[1] for p in pairs), "calls_median": S.median(p[1] for p in pairs),
            "calls_max": max(p[1] for p in pairs),
            "bins": {f"{lo}-{hi if hi < 10 ** 6 else 'inf'}": {
                "n": len(by[i]), "mean": S.mean(by[i]) if by[i] else None,
                "median": S.median(by[i]) if by[i] else None, "max": max(by[i]) if by[i] else None}
                for i, (lo, hi) in enumerate(BINS)},
            "bin_mean": [S.mean(by[i]) if by[i] else S.mean(p[1] for p in pairs) for i in range(len(BINS))],
            "latency_per_call_s": sum(p[2] for p in live) / calls_live,
            "out_tokens_per_call": sum(p[4] for p in live) / calls_live,
            "cost_per_call_usd": sum(p[5] for p in live) / calls_live,
            "latency_per_pair_mean_s": S.mean(p[2] for p in live)}


def dev_sizes(subset: str) -> list:
    """[(pair, netlist lines EEschematic is shown or None when it cannot express the deck, hierarchical)]."""
    from n2s.baselines import eeschematic as ee
    from n2s.bench7 import load_design

    ids = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())[subset]
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    out = []
    for pid in ids:
        deck = (ROOT / "data/external/r7_bench" / pid / "input.sp").read_text()
        flat = load_design(deck, pid, flatten=True)
        if ee.cannot_express(flat, True):
            out.append((pid, None, man[pid]["hierarchical"]))
            continue
        net = ee.normalize(flat).netlist
        out.append((pid, sum(1 for ln in net.splitlines() if ln.strip() and ln.strip()[0] not in "*."),
                    man[pid]["hierarchical"]))
    return out


def dev_coverage(subset: str) -> dict:
    """Coverage of the EEschematic arm on a dev subset (decks read, dev only): see the module docstring."""
    from collections import Counter

    from n2s.baselines import eeschematic as ee
    from n2s.bench7 import load_design

    ids = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())[subset]
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    out = {"pairs": len(ids), "expressible": 0, "release_only": [], "extension_devices": Counter(), "isrc_pairs": [],
           "hierarchical_expressible": [], "over_30_flat_devices": 0, "not_expressible": {}}
    for pid in ids:
        deck = (ROOT / "data/external/r7_bench" / pid / "input.sp").read_text()
        flat = load_design(deck, pid, flatten=True)
        why = ee.cannot_express(flat, True)
        if why:
            out["not_expressible"][pid] = sorted({w.split("(", 1)[1].split(":", 1)[0] for w in why})
            if any(d.kind == "isrc" for d in flat.devices):
                out["isrc_pairs"].append(pid)
            continue
        out["expressible"] += 1
        ext = [d.kind for d in flat.devices if d.kind in ee.EXT_KINDS]
        out["extension_devices"].update(ext)
        if not ext:
            out["release_only"].append(pid)
        if man[pid]["hierarchical"]:
            out["hierarchical_expressible"].append(pid)
        out["over_30_flat_devices"] += len(flat.devices) > 30
    out["extension_devices"] = dict(sorted(out["extension_devices"].items()))
    return out


def test_sizes(subset: str, hier_rate: float) -> list:
    """Manifest metadata only: [(pair, netlist lines or None, hierarchical, weight)]; a hierarchical pair whose top
    kinds are supported counts with weight hier_rate (its sub-circuits are not looked at)."""
    ids = json.loads((ROOT / "data/r7_bench/TEST_SUBSETS.json").read_text())[subset]
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    out = []
    for pid in ids:
        r = man[pid]
        kinds = set(r["kinds"]) - {"subckt"}
        ok = kinds <= SUPPORTED
        n = int(r["n_dev_flat"]) + (0 if "vsrc" in r["kinds"] else 1)       # + the helper supply source
        out.append((pid, n if ok else None, r["hierarchical"], hier_rate if r["hierarchical"] else 1.0))
    return out


def estimate(rows: list, m: dict, jobs: int, max_calls: int) -> dict:
    calls = lat = wall = 0.0
    n_ok = 0.0
    for row in rows:
        n, w = row[1], (row[3] if len(row) > 3 else 1.0)
        if n is None:
            wall += 1.0
            continue
        c = min(m["bin_mean"][bin_of(n)], max_calls)
        calls += w * c
        lat += w * c * m["latency_per_call_s"]
        wall += w * (c * m["latency_per_call_s"] + OVERHEAD_S) + (1 - w) * 1.0
        n_ok += w
    return {"pairs": len(rows), "expressible": round(n_ok, 1), "calls": round(calls),
            "model_hours": round(lat / 3600, 1), "wall_hours_at_jobs": round(wall / jobs / 3600, 1),
            "out_tokens_M": round(calls * m["out_tokens_per_call"] / 1e6, 2),
            "notional_usd": round(calls * m["cost_per_call_usd"])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--r6b", required=True, help="the round-6b run directory (holds ledger.jsonl)")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--max-calls", type=int, default=150)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    pairs = r6b_pairs(Path(a.r6b))
    m = model(pairs)
    out = {"r6b": m}
    dev = {s: dev_sizes(s) for s in ("dev_probe30", "dev_confirm90")}
    hier = [x for x in dev["dev_confirm90"] if x[2]]
    rate = sum(1 for x in hier if x[1] is not None) / len(hier) if hier else 1.0
    out["dev_hierarchical_expressible_rate"] = round(rate, 3)
    for s, rows in dev.items():
        out[s] = estimate(rows, m, a.jobs, a.max_calls)
        out[s]["sizes"] = {"median": S.median([x[1] for x in rows if x[1] is not None]),
                           "max": max(x[1] for x in rows if x[1] is not None)}
        out[s]["not_expressible"] = [x[0] for x in rows if x[1] is None]
        out[s]["coverage"] = dev_coverage(s)
    out["test_ablation"] = estimate(test_sizes("test_ablation", rate), m, a.jobs, a.max_calls)
    print(json.dumps(out, indent=1))
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
