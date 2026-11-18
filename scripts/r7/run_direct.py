"""Run the LLM-direct baseline (model writes the xschem file; same gate and fix rounds) on a benchmark sample.

Usage: python scripts/r7/run_direct.py --split dev --per-tier 10 --jobs 2 [--rules path/to/house_rules.md]
Writes runs/r7/<split>/llm_direct/<pair>/... and runs/r7/<split>/llm_direct.jsonl (one record per pair, with the
fidelity of the delivered drawing - or of the last version when nothing was deliverable - against the reference).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

BENCH = ROOT / "data/external/r7_bench"


def one(pid, split, rules_text, rounds, profile, ledger):
    from n2s import fidelity as F
    from n2s.baselines.llm_direct7 import run
    from n2s.drawing import Drawing
    from n2s.model import get_client

    out = ROOT / "runs/r7" / split / "llm_direct" / pid
    rec = {"pair": pid, "arm": "llm_direct", "split": split}
    t0 = time.time()
    try:
        cl = get_client(profile, ledger=ledger)
        r = run((BENCH / pid / "input.sp").read_text(), out, cl, rules_text, rounds=rounds, name=pid)
        rec.update({k: v for k, v in r.items() if k != "rounds"})
        rec["calls"] = len(r["rounds"])
        rec["out_tokens"] = sum((x.get("usage") or {}).get("output_tokens") or 0 for x in r["rounds"])
        rec["cost_usd_notional"] = round(sum(x.get("cost_usd") or 0 for x in r["rounds"]), 4)
        vs = [json.loads(l) for l in (out / "versions.jsonl").read_text().splitlines()] if (out / "versions.jsonl").exists() else []
        rec["named_ok_any"] = any(v["checks"].get("named_ok") for v in vs)
        rec["iso_any"] = any(v["checks"].get("iso") for v in vs)
        idx = r["final"] if r["final"] is not None else (len(vs) - 1 if vs else None)
        if idx is not None and (out / f"v{idx}" / "drawing.json").exists():
            d = Drawing.from_json((out / f"v{idx}" / "drawing.json").read_text())
            ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
            ident = {n: n for n in d.devices if n in ref.devices}
            rec["df_named"] = F.score(d, ref, ident) if ident else None
            rec["compact"] = F.compactness(d)
            rec["scored_version"] = idx
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1200:]
    rec["time"] = round(time.time() - t0, 1)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--per-tier", type=int, default=10)
    ap.add_argument("--ids", default="")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--rules", default="")
    ap.add_argument("--profile", default="claude-code-opus")
    a = ap.parse_args()
    if a.split == "test":
        print("refused: test is locked")
        return 2
    rules = Path(a.rules).read_text() if a.rules else ""
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())
    pool = [r for r in man["pairs"] if r["split"] == a.split and r["reference"].startswith("exact")]
    if a.ids:
        ids = a.ids.split(",")
    else:
        ids = []
        for tier in ("simple", "medium", "complex"):
            t = sorted([r for r in pool if r["complexity"] == tier], key=lambda r: hashlib.sha256(r["id"].encode()).hexdigest())
            ids += [r["id"] for r in t[: a.per_tier]]
    log = ROOT / "runs/r7" / a.split / "llm_direct.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    if log.exists():                      # resume: skip pairs already recorded (a pair's directory is rebuilt)
        done = {json.loads(line)["pair"] for line in log.read_text().splitlines() if line.strip()}
        ids = [i for i in ids if i not in done]
    ledger = str(ROOT / "runs/r7" / a.split / "llm_direct_ledger.jsonl")
    with cf.ThreadPoolExecutor(a.jobs) as ex, log.open("a") as fh:
        futs = [ex.submit(one, pid, a.split, rules, a.rounds, a.profile, ledger) for pid in ids]
        for f in cf.as_completed(futs):
            rec = f.result()
            fh.write(json.dumps(rec, default=str) + "\n")
            fh.flush()
            df = (rec.get("df_named") or {}).get("DF_X")
            print(rec["pair"], "deliverable", rec.get("deliverable"), "DF_X", None if df is None else round(df, 3),
                  "calls", rec.get("calls"), rec.get("error", ""), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
