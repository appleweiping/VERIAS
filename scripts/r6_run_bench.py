"""Round 6: run arms over the benchmark (data/r6_bench/manifest.json) - one process per (pair, arm) job, resumable.

  python scripts/r6_run_bench.py --run runs/r6_main --arms rules,plan_loop --split test [--ids a,b] [--workers 4]
         [--model claude-code-opus] [--datasets align,analoggenie] [--max-devices 80]
Each job writes <run>/<pair>/<arm>/ (session.json for flat decks, design.json for hierarchical ones) and appends one
line to <run>/jobs.jsonl. Model calls go through the configured profile with a shared replay cache and ledger, so an
identical request (same prompt text and image bytes) is never paid twice (e.g. 'plan' = first step of 'plan_loop').
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "data" / "r6_bench"

JOB = r'''
import json, sys, time, traceback
from pathlib import Path
deck, out, arm, cid, model, cache, ledger, cache_mode = sys.argv[1:9]
t0 = time.time()
try:
    from n2s.engineer.design import run_design
    from n2s.engineer.loop import ARMS
    client = None
    a = ARMS[arm]
    if a.needs_model:                       # model-started, direct-drawing and EEschematic arms, model reviewers
        from n2s.model import get_client
        client = get_client(model, cache_dir=cache, ledger=ledger, cache_mode=cache_mode)
    rec = run_design(deck, out, arm, client=client, cid=cid, log=lambda m: print(m, flush=True))
    res = {k: rec.get(k) for k in ("electrical_ok", "score", "lvs", "model_cost_usd", "wall_s", "selected")}
    res.update(ok=True)
except Exception as e:
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "error.txt").write_text(traceback.format_exc())
    res = {"ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}
res["job_s"] = round(time.time() - t0, 1)
print("N2S_JOB_RESULT " + json.dumps(res, default=str), flush=True)
'''


LIMIT_MARKERS = ("hit your 5-hour limit", "hit your usage limit", "you've hit your", "weekly limit")


def limit_hit(out: Path, log: str = "") -> bool:
    """Round 6b: did the subscription's usage limit stop a model call of this job? (the call returns the limit
    message instead of an answer; the job then records a model failure). Such a job is not a result: the runner
    moves it to <run>/_ratelimited/ and stops scheduling, so a restart after the reset re-runs it."""
    low = log.lower()
    if any(m in low for m in LIMIT_MARKERS):
        return True
    for f in list(out.glob("session.json")) + list(out.glob("cells/*/session.json")) + list(out.glob("design.json")):
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        txt = json.dumps({"mf": s.get("model_failed"), "e": [m.get("error") for m in (s.get("model_calls") or [])
                                                              if m.get("error")]}).lower()
        if any(m in txt for m in LIMIT_MARKERS):
            return True
    return False


def done(out: Path) -> bool:
    """Finished, or being run right now by another runner (fresh job.lock)."""
    if (out / "session.json").exists() or (out / "design.json").exists():
        return True
    lk = out / "job.lock"
    return lk.exists() and time.time() - lk.stat().st_mtime < 3 * 3600


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--split", default="test")
    ap.add_argument("--ids", default="")
    ap.add_argument("--datasets", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--model", default="claude-code-opus")
    ap.add_argument("--max-devices", type=int, default=10 ** 6)
    ap.add_argument("--timeout", type=int, default=5400)
    ap.add_argument("--bench", default=str(BENCH))
    # round 6b: engine-only stages replay the model replies of an earlier run (read: a miss is an error, no call)
    ap.add_argument("--cache", default="", help="model replay cache directory (default: <run>/model_cache)")
    ap.add_argument("--cache-mode", default="readwrite", choices=("readwrite", "read", "write", "off", "replay_tag",
                                                                     "replay_plan"))
    a = ap.parse_args()
    # round 6b: refuse to run without the tool environment (scripts/env_local.sh): without it Netgen is UNAVAILABLE,
    # every check fails closed and the run is wasted (round-6 slip: an env-less runner)
    ng = os.environ.get("N2S_NETGEN")
    if not ng or not Path(ng).exists() or os.environ.get("PYTHONHASHSEED") != "0":
        sys.exit("environment not set: run `source scripts/env_local.sh` first (N2S_NETGEN, PYTHONHASHSEED=0)")
    bench = Path(a.bench)
    man = json.loads((bench / "manifest.json").read_text(encoding="utf-8"))
    pairs = man["pairs"] if isinstance(man, dict) else man
    want = set(a.ids.split(",")) if a.ids else None
    dsets = set(a.datasets.split(",")) if a.datasets else None
    sel = []
    for p in pairs:
        pid = p["pair_id"]
        if want is not None and pid not in want:
            continue
        if want is None and a.split != "all" and p.get("split") != a.split:
            continue
        if dsets and p.get("dataset") not in dsets:
            continue
        if (p.get("n_devices_flat") or 0) > a.max_devices:
            continue
        sel.append(p)
    run = Path(a.run)
    run.mkdir(parents=True, exist_ok=True)
    cache, ledger = Path(a.cache) if a.cache else run / "model_cache", run / "ledger.jsonl"
    # round 6b: pair-major, plan_loop first: the loop ablations (same first-plan request) then replay its cached
    # first plan instead of racing it with a second live call (round 6: ag_1060's ablations had another first plan)
    # round 6b v2: the same for the sampled method 'v2' (its picture ablation replays v2's cached samples)
    arms = sorted(a.arms.split(","), key=lambda x: (x not in ("plan_loop", "v2", "v3", "v4", "v5"), a.arms.split(",").index(x)))
    jobs = [(p, arm) for p in sel for arm in arms if not done(run / p["pair_id"] / arm)]
    print(f"{len(sel)} pairs, {len(jobs)} jobs to run", flush=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{ROOT / 'src'}:{ROOT}:{ROOT / 'scripts'}" + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    import threading
    stop = threading.Event()

    def one(p, arm):
        out = run / p["pair_id"] / arm
        if stop.is_set() or (run / "STOPPED_USAGE_LIMIT").exists():
            stop.set()
            return {"pair": p["pair_id"], "arm": arm, "ok": False, "skipped": "stopped: usage limit"}
        out.mkdir(parents=True, exist_ok=True)
        lk = out / "job.lock"
        if done(out):
            return {"pair": p["pair_id"], "arm": arm, "ok": True, "skipped": "done or locked by another runner"}
        # round 6b: take the lock atomically (two runners that both saw the job free must not both run it - test2
        # restart: ag_867/v2_noex ran twice in one directory); a stale lock (> 3 h, dead runner) is replaced
        try:
            fd = os.open(lk, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
        except FileExistsError:
            if time.time() - lk.stat().st_mtime < 3 * 3600:
                return {"pair": p["pair_id"], "arm": arm, "ok": True, "skipped": "locked by another runner"}
            lk.write_text(str(os.getpid()))
        if (out / "session.json").exists() or (out / "design.json").exists():
            lk.unlink()
            return {"pair": p["pair_id"], "arm": arm, "ok": True, "skipped": "done by another runner"}
        deck = bench / p["pair_id"] / "input.sp"
        t0 = time.time()
        # round 6b: the job's deadline, so an arm with its own time guard (eeschematic) stops calling the model and
        # still checks and records its drawing before the timeout kills the job
        jenv = dict(env, N2S_JOB_DEADLINE=str(round(t0 + a.timeout, 1)))
        try:
            r = subprocess.run([sys.executable, "-c", JOB, str(deck), str(out), arm, p["pair_id"], a.model, str(cache),
                                str(ledger), a.cache_mode], capture_output=True, text=True, timeout=a.timeout, env=jenv,
                               cwd=str(ROOT))
            log = r.stdout + r.stderr
        except subprocess.TimeoutExpired as e:
            log = f"TIMEOUT {a.timeout}s\n{e.stdout or ''}"
        (out / "job.log").write_text(log, encoding="utf-8")
        res = {"ok": False, "error": "no result line"}
        for ln in log.splitlines():
            if ln.startswith("N2S_JOB_RESULT "):
                res = json.loads(ln[len("N2S_JOB_RESULT "):])
        res.update(pair=p["pair_id"], arm=arm, wall=round(time.time() - t0, 1))
        if limit_hit(out, log):
            stop.set()
            (run / "STOPPED_USAGE_LIMIT").write_text(time.strftime("%Y-%m-%dT%H:%M:%S") + f" {p['pair_id']}/{arm}\n")
            dst = run / "_ratelimited" / p["pair_id"] / arm
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                shutil.rmtree(dst)
            shutil.move(str(out), str(dst))
            res.update(ok=False, error="usage limit: job moved to _ratelimited, re-run after the reset")
            with open(run / "jobs.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(res, default=str) + "\n")
            return res
        if lk.exists():
            lk.unlink()
        with open(run / "jobs.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(res, default=str) + "\n")
        return res

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(one, p, arm) for p, arm in jobs]
        for f in as_completed(futs):
            r = f.result()
            if r.get("skipped"):
                continue
            print(json.dumps({k: r.get(k) for k in ("pair", "arm", "ok", "electrical_ok", "score", "model_cost_usd",
                                                     "wall", "error")}), flush=True)


if __name__ == "__main__":
    main()
