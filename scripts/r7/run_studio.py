"""Run studio arms (n2s.studio.drivers.run_fixed) on benchmark pairs, with the same evaluation as run7.py.

Arms: the draft arms (llm_draft_loop, llm_draft, draft_only, draft_plan_only; ablation knobs as arm-name suffixes,
e.g. llm_draft_loop-noprior-norules), and the matched-budget controls prior_bon<k>, llm_plan, llm_loop and
random_edits (its n_edits is read from the llm_plan record of the same pair when there is one). Several arms:
--arm a,b,c.

Per (pair, arm): the job directory <out-root>/<split>/<arm>/<pair>/ (the session: v<k>/, tools.jsonl,
provenance.jsonl, run.json, final/) and one record appended to <out-root>/<split>/<arm>.jsonl with the fields
analyze7.py reads for every arm (pair, arm, split, deliverable, df_named, df_best, compact, compact_ref, rung,
xs_named_ok, xs_iso, findings, calls, out_tokens, time, ...). df_named is n2s.fidelity.score with the identity
device map on the delivered drawing READ BACK from its saved file (sha checked); a pair with nothing deliverable has
df_named None and keeps the fidelity of its last version under df_last (it counts 0 in DF_X_all).

llm_draft_loop also emits the records of the arms it contains (draft_only, draft_plan_only, llm_draft, with the same
knobs; tagged derived_from), each with the cost spent up to its checkpoint, to their own <arm>.jsonl, and copies
each one's delivered version into <out-root>/<split>/<derived arm>/<pair>/final/ (the last version into v<k>/ when
nothing was delivered), where scripts/r7/make_deck.py finds design.png.

Model calls: --profile (default claude-code-opus), replay cache $N2S_CACHE_DIR (default runs/r7/llm_cache: identical
requests replay), model ledger <out-root>/<split>/<arm>_ledger.jsonl. The learned prior is loaded once.

Usage:
  python scripts/r7/run_studio.py --split dev --arm llm_draft_loop --per-tier 10 --jobs 2 --render
  python scripts/r7/run_studio.py --split dev --arm llm_draft_loop --ids ar-4369,ar-510 --out-root /tmp/smoke
The test split is refused unless --i-am-frozen; model arms then run only on TEST_SUBSETS.json test_llm.
"""
from __future__ import annotations

import os

# Before numpy / sklearn load: the prior's HistGradientBoosting uses OpenMP, and on a machine already busy with other
# jobs one predict_proba of ten pairs takes 6-50 s with the default thread count instead of ~10 ms with one thread.
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("N2S_CPSAT_WORKERS", "1")

import argparse
import concurrent.futures as cf
import hashlib
import json
import shutil
import sys
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

BENCH = ROOT / "data/external/r7_bench"
MANIFEST = ROOT / "data/r7_bench/manifest.json"
SUBSETS = ROOT / "data/r7_bench/TEST_SUBSETS.json"
RUNS = ROOT / "runs/r7"
PRIOR = ROOT / "models/r7/layout_prior.pkl"
CACHE = RUNS / "llm_cache"
TIERS = ("simple", "medium", "complex")


# ===================================================================================================== pairs
def manifest() -> dict:
    return {r["id"]: r for r in json.loads(MANIFEST.read_text())["pairs"]}


def select_ids(split: str, *, ids=None, ids_file=None, per_tier: int = 0, limit: int = 0, model_arm: bool = False,
               frozen: bool = False, man: dict | None = None) -> list:
    """The pairs of a run: the split's pairs (exact references for --per-tier, as run_direct.py), narrowed by --ids /
    --ids-file, stratified by --per-tier (first N per complexity tier in sha256(id) order) or cut by --limit (first N
    in sha256(id) order). Test: refused unless frozen; model arms only on the pre-registered test_llm subset."""
    man = man if man is not None else manifest()
    if split == "test" and not frozen:
        raise PermissionError("the test split is locked until the freeze (pass --i-am-frozen at the frozen tag)")
    pool = [r for r in man.values() if r["split"] == split]
    if split == "test" and model_arm:
        sub = set(json.loads(SUBSETS.read_text())["test_llm"])
        pool = [r for r in pool if r["id"] in sub]
    want = None
    if ids:
        want = [x.strip() for x in (ids.split(",") if isinstance(ids, str) else ids) if x.strip()]
    if ids_file:
        txt = Path(ids_file).read_text().strip()
        got = json.loads(txt) if txt.startswith("[") else [x.strip() for x in txt.splitlines()]
        want = (want or []) + [x for x in got if x and not x.startswith("#")]
    if want is not None:
        ok = {r["id"] for r in pool}
        bad = [x for x in want if x not in ok]
        if bad:
            raise ValueError(f"not {split} pairs{' of test_llm' if split == 'test' and model_arm else ''}: {bad[:10]}")
        return list(dict.fromkeys(want))
    h = lambda r: hashlib.sha256(r["id"].encode()).hexdigest()
    if per_tier:
        out = []
        for tier in TIERS:
            t = sorted([r for r in pool if r["complexity"] == tier and str(r.get("reference", "")).startswith("exact")],
                       key=h)
            out += [r["id"] for r in t[:per_tier]]
        return out
    pool = sorted(pool, key=h)
    return [r["id"] for r in (pool[:limit] if limit else pool)]


# ===================================================================================================== evaluation
def _readback(v):
    """The drawing in version v's saved file, read back by xschem I/O after checking the file is the verified one."""
    from n2s.io import xschem as XS
    from n2s.studio.session import sha256

    if not v.sch or not Path(v.sch).exists():
        raise FileNotFoundError(f"v{v.idx} has no saved file")
    if sha256(v.sch) != v.sha:
        raise RuntimeError(f"v{v.idx}: the saved file changed after verification")
    return XS.read_xschem(v.sch, extra_dirs=[Path(v.dir)])


def _last_drawn(s, last):
    """The latest version up to `last` with a read-back drawing (drawing.json), else None."""
    for i in range(last if last is not None else len(s.versions) - 1, -1, -1):
        if (Path(s.versions[i].dir) / "drawing.json").exists():
            return i
    return None


def evaluate(s, delivered, last, ref) -> dict:
    """run7.py's record fields for the delivered version (or, when nothing was delivered, the last drawn version up
    to `last`, whose fidelity goes to df_last)."""
    from n2s import fidelity as F

    out = {"deliverable": delivered is not None}
    idx = delivered if delivered is not None else _last_drawn(s, last)
    if idx is None:
        return {**out, "df_named": None, "scored_version": None}
    v = s.versions[idx]
    c = v.checks or {}
    out.update({"scored_version": idx, "scored_tag": v.tag, "rung": v.rung, "xs_named_ok": c.get("named_ok"),
                "xs_iso": c.get("iso"), "stable": c.get("stable"), "xs_named_diffs": (c.get("diffs") or [])[:10],
                "gate_error": c.get("error"), "findings": c.get("findings"), "gate_failed": c.get("gate_failed"),
                "cells": v.metrics.get("cells"), "sha": v.sha, "t_stage": v.t_stage,
                "gen_time": v.metrics.get("gen_time")})
    if delivered is not None:
        dr = _readback(v)
        out["readback"] = "saved file"
    else:
        dr = s.drawing(idx)
        out["readback"] = "drawing.json"
    ident = {n: n for n in dr.devices if n in ref.devices}
    df = F.score(dr, ref, ident) if ident else None
    out["compact_ref"] = F.compactness(ref)
    if delivered is None:
        out.update({"df_named": None, "df_last": df, "df_last_version": idx, "compact_last": F.compactness(dr)})
        return out
    out["df_named"] = df
    try:
        out["df_best"] = F.best_score(dr, ref)
    except Exception as e:  # noqa: BLE001
        out["df_best_error"] = f"{type(e).__name__}: {str(e)[:120]}"
    out["compact"] = F.compactness(dr)
    return out


def cost_fields(sp: dict) -> dict:
    sp = sp or {}
    return {"calls": sp.get("calls", 0), "calls_cached": sp.get("cached", 0), "in_tokens": sp.get("input_tokens", 0),
            "out_tokens": sp.get("output_tokens", 0), "cache_read": sp.get("cache_read", 0),
            "cache_write": sp.get("cache_write", 0), "model_latency_s": sp.get("latency_s", 0.0),
            "cost_usd_notional": sp.get("cost_usd", 0.0), "time": sp.get("wall_s"), "time_s": sp.get("wall_s"),
            "actions": sp.get("actions"), "tool_calls": sp.get("tool_calls")}


RUN_KEYS = ("config", "selection", "final_selection", "fallbacks", "notes", "n_edits", "edits", "rounds", "candidates",
            "n_versions", "n_distinct", "n_distinct_deliverable", "loop_base")


def _draft_summary(rr: dict) -> dict | None:
    d = rr.get("draft")
    if not isinstance(d, dict):
        return None
    return {k: d.get(k) for k in ("A", "B", "versions", "plan_source", "plan_attached_to", "plan_dropped", "rounds",
                                  "exemplars")}


def _copy_version(s, idx: int, dest: Path) -> None:
    src = Path(s.versions[idx].dir)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)


# ===================================================================================================== one pair
def matched_n_edits(out_root: Path, split: str, pid: str):
    """n_edits of the llm_plan record of this pair (the matched control's count), or None."""
    p = Path(out_root) / split / "llm_plan.jsonl"
    n = None
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("pair") == pid and isinstance(r.get("n_edits"), int):
                    n = r["n_edits"]
    return n


def run_pair(pid: str, arm: str, split: str, out_root, *, client_factory=None, prior=None, render: bool = False,
             rounds: int = 2, repair: int | None = None, time_limit: float = 5.0, k: int | None = None,
             n_edits: int | None = None, seed: int = 0, budget=None, profile: str = "") -> list:
    """Run one (pair, arm) and return its records: [the arm's record] (+ the derived arms' records for
    llm_draft_loop). `client_factory()` gives the model client of a model arm."""
    from n2s.drawing import Drawing
    from n2s.studio import drivers as D
    from n2s.studio.session import Session
    from n2s.studio.tools import JOB_FILE, Budget

    out_root = Path(out_root)
    arm = D.canonical_arm(arm)
    name, _k, knobs = D._parse_arm(arm)
    out = out_root / split / arm / pid
    t0 = time.time()
    base = {"pair": pid, "arm": arm, "split": split, "profile": profile if name in D.MODEL_ARMS else None}
    rec = dict(base)
    recs = [rec]
    s = rr = None
    try:
        if out.exists():
            shutil.rmtree(out)
        deck = (BENCH / pid / "input.sp").read_text()
        ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
        render = bool(render or name in D.MODEL_ARMS)     # the model looks at the picture (repair, look -> fix)
        s = Session(deck, out, pid, render=render, time_limit=time_limit)
        (out / JOB_FILE).write_text(json.dumps({"deck": str(BENCH / pid / "input.sp"), "name": pid,   # open_job
                                                "created": time.time(), "render": render}, indent=1))
        client = client_factory() if (client_factory and name in D.MODEL_ARMS) else None
        if name == "random_edits" and n_edits is None:
            n_edits = matched_n_edits(out_root, split, pid)
            rec["n_edits_from"] = "llm plan record" if n_edits is not None else "default (no llm_plan record)"
        rr = D.run_fixed(s, client, arm, budget or Budget(), prior=prior, seed=seed, k=k, n_edits=n_edits,
                         rounds=rounds, repair=repair)
        rec["render"] = render
        rec.update(evaluate(s, rr.get("selected"), len(s.versions) - 1 if s.versions else None, ref))
        if rr.get("selected") is not None:
            fin = out / "final" / "design.sch"
            from n2s.studio.session import sha256
            rec["final_sha_ok"] = fin.exists() and sha256(fin) == s.versions[rr["selected"]].sha
        rec.update(cost_fields(rr.get("spent")))
        rec["steps"] = rr.get("steps")
        rec.update({k_: rr.get(k_) for k_ in RUN_KEYS if k_ in rr})
        if rr.get("error"):
            rec["run_error"] = rr["error"]
        dsum = _draft_summary(rr)
        if dsum is not None:
            rec["draft"] = dsum
        if name == "llm_draft_loop":
            rec["derived"] = rr.get("derived")
            for dname, ent in (rr.get("derived") or {}).items():
                if dname == "llm_draft_loop":
                    continue
                drec = {**base, "arm": ent["arm"], "derived_from": arm, "render": render}
                try:
                    drec.update(evaluate(s, ent["version"], ent.get("last"), ref))
                    drec.update(cost_fields(ent.get("spent")))
                    n = (ent.get("spent") or {}).get("calls", 0)
                    drec["steps"] = D.step_costs({"model_calls": rr["model_calls"][:n]})
                    drec.update({"config": {**(rr.get("config") or {}), "arm": dname, "derived_from": arm},
                                 "selected": ent["version"], "derived_sha": ent.get("sha")})
                    if dsum is not None:
                        drec["draft"] = dsum
                    if dname in ("llm_draft",):
                        drec["selection"] = rr.get("selection")
                    dd = out_root / split / ent["arm"] / pid
                    if dd.exists():
                        shutil.rmtree(dd)
                    dd.mkdir(parents=True)
                    if ent["version"] is not None:
                        _copy_version(s, ent["version"], dd / "final")
                    elif drec.get("scored_version") is not None:
                        _copy_version(s, drec["scored_version"], dd / f"v{drec['scored_version']}")
                    (dd / "record.json").write_text(json.dumps(drec, default=str, indent=1))
                except Exception as e:  # noqa: BLE001
                    drec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
                    drec["trace"] = traceback.format_exc()[-1500:]
                recs.append(drec)
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1500:]
        if name == "llm_draft_loop" and len(recs) == 1:     # the derived arms failed with it (same denominators)
            sfx = "".join("-" + x for x in knobs)
            for dname in ("draft_only", "draft_plan_only", "llm_draft"):
                if dname == "draft_plan_only" and "norealise" in knobs:
                    continue
                recs.append({**base, "arm": dname + sfx, "derived_from": arm, "error": rec["error"]})
    rec["time_total"] = round(time.time() - t0, 2)
    if rec.get("time") is None:
        rec["time"] = rec["time_s"] = rec["time_total"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
    return recs


# ===================================================================================================== main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--split", default="dev")
    ap.add_argument("--arm", default="llm_draft_loop", help="arm(s), comma-separated")
    ap.add_argument("--ids", default="")
    ap.add_argument("--ids-file", default="")
    ap.add_argument("--per-tier", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=2, help="pairs in parallel (threads; model calls are subprocesses)")
    ap.add_argument("--profile", default="claude-code-opus")
    ap.add_argument("--rounds", type=int, default=2, help="look -> fix rounds of the loop arms")
    ap.add_argument("--repair", type=int, default=None, help="repair rounds of the draft (default 2)")
    ap.add_argument("--k", type=int, default=None, help="k of prior_bon without a number")
    ap.add_argument("--n-edits", type=int, default=None, help="random_edits: fixed count instead of the matched one")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--time-limit", type=float, default=5.0)
    ap.add_argument("--render", action="store_true", help="render every version (model arms always render)")
    ap.add_argument("--resume", action="store_true", help="skip pairs already recorded for the arm")
    ap.add_argument("--out-root", default=str(RUNS), help="runs root (default runs/r7); smoke runs use a scratch root")
    ap.add_argument("--cache-dir", default="", help="replay cache (default $N2S_CACHE_DIR, else runs/r7/llm_cache)")
    ap.add_argument("--cache-mode", default="", help="readwrite | read | write | off (default $N2S_CACHE_MODE)")
    ap.add_argument("--prior", default=str(PRIOR))
    ap.add_argument("--i-am-frozen", action="store_true")
    a = ap.parse_args(argv)

    from n2s.studio import drivers as D

    arms = [D.canonical_arm(x.strip(), a.k) for x in a.arm.split(",") if x.strip()]
    for arm in arms:
        if D._parse_arm(arm)[0] not in D.ARMS:
            print(f"unknown arm {arm}; arms: {', '.join(D.ARMS)} (oracle/rules/prior: run7.py)")
            return 2
    model = any(D._parse_arm(x)[0] in D.MODEL_ARMS for x in arms)
    try:
        ids = select_ids(a.split, ids=a.ids or None, ids_file=a.ids_file or None, per_tier=a.per_tier,
                         limit=a.limit, model_arm=model, frozen=a.i_am_frozen)
    except PermissionError as e:
        print(f"refused: {e}")
        return 2
    out_root = Path(a.out_root)
    cache = a.cache_dir or os.environ.get("N2S_CACHE_DIR") or str(CACHE)
    os.environ["N2S_CACHE_DIR"] = cache
    if a.cache_mode:
        os.environ["N2S_CACHE_MODE"] = a.cache_mode

    # shared, loaded once in this thread (the pair threads only read them)
    from n2s.studio.tools import load_prior
    prior = load_prior(a.prior)
    try:
        from n2s import topo_sim
        topo_sim.load_index()
        topo_sim._family_of(ids[0] if ids else None)
        topo_sim.dev_ids()
    except Exception as e:  # noqa: BLE001
        print(f"exemplar index not warmed up: {type(e).__name__}: {e}")
    D.load_conventions()

    lock = threading.Lock()
    for arm in arms:
        name = D._parse_arm(arm)[0]
        log = out_root / a.split / f"{arm}.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        done = set()
        if a.resume and log.exists():
            done = {json.loads(x)["pair"] for x in log.read_text().splitlines() if x.strip()}
        todo = [i for i in ids if i not in done]
        ledger = str(out_root / a.split / f"{arm}_ledger.jsonl")

        def factory(ledger=ledger):
            from n2s.model import get_client
            return get_client(a.profile, cache_dir=cache, ledger=ledger)

        def write(r):
            p = out_root / a.split / f"{r['arm']}.jsonl"
            with lock, p.open("a") as fh:
                fh.write(json.dumps(r, default=str) + "\n")

        print(f"{arm} {a.split}: {len(todo)} pairs (cache {cache})", flush=True)
        with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex:
            futs = {ex.submit(run_pair, pid, arm, a.split, out_root, client_factory=factory, prior=prior,
                              render=a.render, rounds=a.rounds, repair=a.repair, time_limit=a.time_limit, k=a.k,
                              n_edits=a.n_edits, seed=a.seed, profile=a.profile if name in D.MODEL_ARMS else ""): pid
                    for pid in todo}
            for f in cf.as_completed(futs):
                for r in f.result():
                    write(r)
                    df = (r.get("df_named") or {}).get("DF_X")
                    print(f"{r['pair']} {r['arm']}: deliverable {r.get('deliverable')} DF_X "
                          f"{None if df is None else round(df, 3)} calls {r.get('calls')} out_tokens "
                          f"{r.get('out_tokens')} time {r.get('time')} {r.get('error', '')}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
