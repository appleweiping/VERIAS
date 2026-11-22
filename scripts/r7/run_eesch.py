"""Run the EEschematic baseline (Liu & Chitnis, arXiv 2510.17002; our re-implementation) on benchmark pairs under the
same conditions as our arms: same input deck, same model (profile claude-code-opus, the protocol's model through
Claude Code on the subscription), same replay cache and ledger, same gate (xschem save/reopen/netlist/verify) and
the same evaluation (DF-X against the official drawing, as run7.py / run_direct.py). The model budget is the
exception: the protocol's 5-call cap does not apply (the published call structure needs many more calls; see
refine-logs/round7/BASELINES.md and EXPERIMENT_PROTOCOL.md, Budget); a matched-budget row runs with --max-calls 5.

Usage:
  python scripts/r7/run_eesch.py --split dev --subset dev_probe30 --jobs 2
  python scripts/r7/run_eesch.py --split dev --ids ag-52,ag-217 --out-root /tmp/ee_smoke --allow-dirty
  python scripts/r7/run_eesch.py --split dev --subset dev_probe30 --jobs 2 --max-calls 5   # matched budget (replays)
Writes <out-root>/<split>/<arm>/<pair>/ (the session: v0/, final/ when deliverable, eeschematic.json = the
pipeline's netlist, final JSON schema and info; record.json) and appends one record per pair to
<out-root>/<split>/<arm>.jsonl; model calls go to <out-root>/<split>/<arm>_ledger.jsonl. <arm> is 'eeschematic' at
the default call guard and 'eeschematic+calls<N>' at any other (arm_label), so two budgets never share a table.

Per pair (n2s.baselines.eeschematic7.run): the deck flattened as the original reads it -> the EEschematic pipeline
(placement, optimisation, ports, deterministic wiring, <= 10 placement VCoT rounds, <= 20 wiring rounds as 4 x 5,
junctions, source column), every model call through the model layer -> its drawing with its own symbol geometry ->
place_ports (ensure_ports with a connectivity guard) -> Session.from_drawing (the gate) -> finalize when deliverable.
The record has the keys analyze7 reads (pair, arm, split, harness, code_version, deliverable, xs_named_ok, xs_iso,
stable, xs_named_diffs, gate_error, df_named, df_best, compact, calls, calls_answered, calls_cached, out_tokens,
in_tokens, model_latency_s, time, cost_usd_notional, infra_error, steps, couplings_added, budget_hit) plus:
  * ee: the pipeline's own figures (VCoT rounds, its own check verdicts, JSON fallbacks, duplicate glyphs, device-type
    mismatches, ports by name / stubbed, ...);
  * hierarchy (flattened decks); unsupported (devices without an EEschematic model: the pair fails without a model
    call); failure (why a pair is not deliverable);
  * device_scope: 'release' (MOSFETs and V sources only, as the release models them) or 'extension' (the deck needs
    our R/C/L/D/BJT extension);
  * df_named / df_best / compact are scored on the delivered drawing read back from its saved file, or - nothing
    deliverable - on the staged version (as run_direct.py; analyze7 counts such a pair 0 in DF_X_all);
  * hierarchical_flat marks a hierarchical deck drawn flat: its name-bound DF-X covers the top-level devices only
    (df_scope: n_common of the n_ref reference devices and of the n_cand drawn ones); analyze7 reports hierarchical
    and flat pairs apart;
  * df_x_without_port_terms: DF-X without port_side and label_f1 (this arm's ports are placed by our heuristic, not by
    EEschematic);
  * couplings_added: the K cards the framework completed - the gate's top-level completions plus the flattened
    sub-circuit K cards (couplings_flattened, written before the gate);
  * python_hash_seed: $PYTHONHASHSEED of the run (None when unset). Before the merge review (finding 3) the
    wire_correct prompts listed a set in hash order, so a re-run under another seed missed the replay cache there.

Budget: the paper's VCoT caps are fixed (eeschematic7.MAX_PLACE_ITERS / MAX_WIRE_ITERS); --max-calls (default 150, round
6b's guard) stops the pipeline after that many answered calls, the drawing then goes on as it stands (recorded:
config.max_calls, budget_hit). No wall-clock guard: a time cut would make a replayed run differ from the live one.
A run at another --max-calls is its own arm (arm_label); run after the full run, it replays its calls from the cache.

Provenance and resume: as run_direct.py - every record carries code_version (a dirty tree is refused without
--allow-dirty), git_commit, claude_version and harness "run_eesch"; without --resume every selected pair is re-run
(appended; analyze7 keeps the last record per pair); --resume skips a pair only when its last record has this
code_version and no infra_error. A model call that failed for infrastructure reasons after the retries (timeout, usage
limit, ...) stops the pipeline and marks the record infra_error (re-run on --resume; analyze7 lists it apart, never as
a method failure).

Pairs: --ids a,b | --subset <name> (data/r7_bench/DEV_SUBSETS.json: dev_probe30, dev_confirm90; with --i-am-frozen,
TEST_SUBSETS.json: test_llm, test_ablation) | --per-tier N (run_direct.py's rule) | --limit N. One of them is required
(a whole split at about 50 calls per pair would use up the subscription). The test split is refused unless
--i-am-frozen and then restricted to the pre-registered test_llm subset (a model-in-the-loop arm).
The VCoT renderer is checked before the first pair (eeschematic7.render_check; refused without cairosvg); a render that
fails during a pair stops its pipeline and marks the record infra_error ('render: ...').
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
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

from n2s.benches import BENCH, LOCKED, manifest as _manifest, reference  # noqa: E402 - r7, Core40, ALIGN (round 8)
MANIFEST = ROOT / "data/r7_bench/manifest.json"
DEV_SUBSETS = ROOT / "data/r7_bench/DEV_SUBSETS.json"
TEST_SUBSETS = ROOT / "data/r7_bench/TEST_SUBSETS.json"
RUNS = ROOT / "runs/r7"
CACHE = RUNS / "llm_cache"
HARNESS = "run_eesch"
ARM = "eeschematic"
TIERS = ("simple", "medium", "complex")


# ===================================================================================================== pairs
def select_ids(split: str, *, ids: str = "", subset: str = "", per_tier: int = 0, limit: int = 0,
               frozen: bool = False) -> list:
    """The pairs of a run (module docstring). Raises PermissionError for a locked test split, ValueError for unknown
    pairs or subsets."""
    if split in LOCKED and not frozen:
        raise PermissionError(f"the {split} split is locked until the freeze (pass --i-am-frozen at the frozen tag)")
    if not (ids or subset or per_tier or limit):
        raise ValueError("no pairs selected: pass --ids, --subset, --per-tier or --limit (a whole split is never "
                         "run by default)")
    man = [r for r in _manifest()["pairs"] if r["split"] == split]
    if split == "test":
        allowed = set(json.loads(TEST_SUBSETS.read_text())["test_llm"])
        man = [r for r in man if r["id"] in allowed]
    ok = {r["id"] for r in man}
    want = None
    if subset:
        f = TEST_SUBSETS if split == "test" else DEV_SUBSETS
        subs = json.loads(f.read_text())
        if subset not in subs or not isinstance(subs[subset], list):
            raise ValueError(f"unknown subset {subset!r} in {f.name}")
        want = list(subs[subset])
    if ids:
        want = (want or []) + [x.strip() for x in ids.split(",") if x.strip()]
    if want is not None:
        bad = [x for x in want if x not in ok]
        if bad:
            raise ValueError(f"not {split} pairs{' of test_llm' if split == 'test' else ''}: {bad[:10]}")
        return list(dict.fromkeys(want))
    h = lambda r: hashlib.sha256(r["id"].encode()).hexdigest()  # noqa: E731
    if per_tier:
        out = []
        for tier in TIERS:
            t = sorted([r for r in man if r["complexity"] == tier and str(r.get("reference", "")).startswith("exact")],
                       key=h)
            out += [r["id"] for r in t[:per_tier]]
        return out
    man = sorted(man, key=h)
    return [r["id"] for r in (man[:limit] if limit else man)]


def arm_label(max_calls: int) -> str:
    """The arm name of a run: ARM at the default call guard, ARM+calls<N> at any other (module docstring)."""
    from n2s.baselines import eeschematic7 as E7

    return ARM if int(max_calls) == E7.MAX_CALLS else f"{ARM}+calls{int(max_calls)}"


def last_records(log: Path) -> dict:
    last = {}
    if log.exists():
        for line in log.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                last[r["pair"]] = r
    return last


def resume_done(log: Path, code_version: str) -> set:
    """Pairs whose last record has this code_version and no infra_error (run_direct.py's rule)."""
    return {p for p, r in last_records(log).items() if r.get("code_version") == code_version
            and not r.get("infra_error")}


def guard_dir(path: Path, harness: str | None = None) -> str | None:
    """Why `path` must not be deleted (None: it may be): it holds a record of another harness than `harness`
    (default: this one; run_amschem passes its own, so it may re-run its own failed pairs)."""
    harness = harness or HARNESS
    rj = Path(path) / "record.json"
    if not rj.exists():
        return None
    try:
        h = json.loads(rj.read_text()).get("harness")
    except ValueError:
        return f"{path} holds an unreadable record.json"
    return None if h == harness else f"{path} holds a record of {h or 'another harness'} (not {harness})"


# ===================================================================================================== one pair
def failure(res: dict) -> str | None:
    """Why the pair is not deliverable (None when it is)."""
    if res.get("deliverable"):
        return None
    if res.get("unsupported"):
        return "unsupported devices (no EEschematic device model): " + "; ".join(res["unsupported"])[:400]
    if res.get("infra_error") and res.get("version") is None:
        return f"infrastructure failure before a drawing: {res['infra_error']}"
    if res.get("no_drawing"):
        return res["no_drawing"][:400]
    v = res.get("version")
    if v is None:
        return "no version staged"
    c = v.checks or {}
    if c.get("error"):
        return f"gate error: {str(c['error'])[:300]}"
    ee = res.get("ee") or {}
    why = []
    if ee.get("duplicate_devices"):
        why.append("EEschematic drew a device more than once (" + ", ".join(
            f"{n} x{k}" for n, k in sorted(ee["duplicate_devices"].items()))[:200] + ")")
    if ee.get("kind_mismatches"):
        why.append("EEschematic drew another device type (" + "; ".join(ee["kind_mismatches"])[:200] + ")")
    if not c.get("named_ok"):
        why.append("name-bound comparison failed")
    if not c.get("iso"):
        why.append("not isomorphic")
    if not c.get("stable"):
        why.append("round trip not stable")
    if c.get("gate_failed"):
        why.append("drawcheck gate error")
    return "; ".join(why) or "not deliverable"


def evaluate(s, v, delivered: bool, ref) -> dict:
    """run7.py's fidelity fields for the staged version: the delivered drawing read back from its saved file (sha
    checked), else the staged version's read-back drawing.json."""
    from n2s import fidelity as F
    from n2s import amschem_metrics as AM
    from n2s.io import xschem as XS
    from n2s.studio.session import sha256

    out = {}
    if v is None or not (Path(v.dir) / "drawing.json").exists():
        return {"df_named": None, "scored_version": None}
    if delivered:
        if sha256(v.sch) != v.sha:
            raise RuntimeError(f"v{v.idx}: the saved file changed after verification")
        dr = XS.read_xschem(v.sch, extra_dirs=[Path(v.dir)])
        out["readback"] = "saved file"
        fin = Path(s.out) / "final" / "design.sch"
        out["final_sha_ok"] = fin.exists() and sha256(fin) == v.sha
    else:
        dr = s.drawing(v.idx)
        out["readback"] = "drawing.json"
    out["scored_version"] = v.idx
    out["amschem"] = AM.scores(dr, ref, deliverable=bool(delivered))   # AMSchem Eq. 14-16 (round 8)
    if ref is None:                    # a reference-free pair (benchmark B3): no fidelity, the drawing's own counts
        return {**out, "df_named": None, "reference_free": True, "compact": F.compactness(dr)}
    ident = {n: n for n in dr.devices if n in ref.devices}
    out["df_named"] = F.score(dr, ref, ident) if ident else None
    out["df_identity_devices"] = len(ident)
    try:
        out["df_best"] = F.best_score(dr, ref)
    except Exception as e:  # noqa: BLE001
        out["df_best_error"] = f"{type(e).__name__}: {str(e)[:120]}"
    out["compact"] = F.compactness(dr)
    out["compact_ref"] = F.compactness(ref)
    d = out["df_named"] or {}
    out["df_scope"] = {"n_cand": len(dr.devices), "n_ref": len(ref.devices), "n_common": len(ident),
                       "coverage_ref": round(len(ident) / max(1, len(ref.devices)), 4),
                       "coverage_drawn": round(len(ident) / max(1, len(dr.devices)), 4)}
    rest = [k for k in (d.get("df_terms") or []) if k not in ("port_side", "label_f1") and d.get(k) is not None]
    out["df_x_without_port_terms"] = sum(d[k] for k in rest) / len(rest) if rest else None
    return out


def cost_fields(calls: list) -> dict:
    """Cost of a pair from its call records (run_studio.py's cost fields): every attempt counts in 'calls',
    infrastructure failures also in calls_infra_failed; a replayed call keeps its original tokens and latency
    (cached)."""
    from n2s.studio import drivers as D

    sp = D.spent({"model_calls": calls})
    return {"calls": sp["calls"], "calls_answered": sp["answered"], "calls_infra_failed": sp["infra_failed"],
            "calls_cached": sp["cached"], "in_tokens": sp["input_tokens"], "out_tokens": sp["output_tokens"],
            "cache_read": sp["cache_read"], "cache_write": sp["cache_write"], "model_latency_s": sp["latency_s"],
            "cost_usd_notional": sp["cost_usd"], "steps": D.step_costs({"model_calls": calls})}


def device_scope(ee: dict) -> str:
    """'release' when every device is of a kind the release models (MOSFET, V source), else 'extension'."""
    return "extension" if (ee or {}).get("extended_devices") else "release"


def run_pair(pid: str, split: str, out_root, client_factory, *, code: dict | None = None, profile: str = "",
             max_calls: int | None = None, render: bool = True, time_limit: float = 5.0) -> dict:
    """One pair -> its record (written to <out>/record.json; the caller appends it to the arm's .jsonl). A record with
    'refused' was not run (its directory belongs to another harness) and must not be written."""
    from n2s.baselines import eeschematic7 as E7

    max_calls = E7.MAX_CALLS if max_calls is None else int(max_calls)
    arm = arm_label(max_calls)
    out = Path(out_root) / split / arm / pid
    rec = {"pair": pid, "arm": arm, "split": split, "harness": HARNESS, **(code or {}), "profile": profile,
           "config": E7.config(max_calls),
           # the prompts no longer depend on it (merge review finding 3); recorded for the pairs run before
           "python_hash_seed": os.environ.get("PYTHONHASHSEED")}
    why = guard_dir(out)
    if why:
        return {**rec, "refused": why, "error": f"refused: {why}"}
    t0 = time.time()
    try:
        from n2s.drawing import Drawing

        if out.exists():
            shutil.rmtree(out)
        deck = (BENCH / pid / "input.sp").read_text()
        ref = reference(pid)                           # None on a reference-free benchmark (B3: ALIGN)
        client = client_factory()
        res = E7.run(deck, out, client, pid, max_calls=max_calls, render=render, time_limit=time_limit)
        s, v = res["session"], res["version"]
        c = (v.checks or {}) if v is not None else {}
        gate_k = list(c.get("couplings_added") or [])                  # '<cell>/<K>' entries: cell schematics
        rec.update({"deliverable": bool(res["deliverable"]), "failure": failure(res),
                    "xs_named_ok": c.get("named_ok"), "xs_iso": c.get("iso"), "stable": c.get("stable"),
                    "xs_named_diffs": (c.get("diffs") or [])[:10], "gate_error": c.get("error"),
                    "findings": c.get("findings"), "gate_failed": c.get("gate_failed"),
                    "cells": v.metrics.get("cells") if v is not None else None,
                    "couplings_added": ([k for k in gate_k if "/" not in k] + list(res["couplings_flattened"]))
                    if v is not None else None, "couplings_gate": gate_k,
                    "couplings_flattened": res["couplings_flattened"], "ports_added": res["ports_added"],
                    "sha": v.sha if v is not None else None, "t_stage": v.t_stage if v is not None else None,
                    "rung": None, "selected": res["final"]})
        rec.update(cost_fields(res["calls"]))
        rec["infra_error"] = str(res["infra_error"])[:300] if res["infra_error"] else None
        h = res["hierarchy"]
        rec.update({"budget_hit": (res["ee"] or {}).get("budget_hit"), "unsupported": res["unsupported"],
                    "hierarchy": h, "hierarchical_flat": bool(h.get("hierarchical") and h.get("flattened")),
                    "device_scope": device_scope(res["ee"]) if not res["unsupported"] else None,
                    "renamed": res["renamed"], "ee": res["ee"], "pipeline_s": res["pipeline_s"]})
        rec.update(evaluate(s, v, bool(res["deliverable"]), ref))
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1500:]
    rec["time"] = round(time.time() - t0, 2)
    rec["time_basis"] = "harness wall time (session set-up, pipeline incl. model calls, gate, evaluation)"
    out.mkdir(parents=True, exist_ok=True)
    (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
    return rec


# ===================================================================================================== main
def main(argv=None, client_factory=None, code: dict | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--split", default="dev")
    ap.add_argument("--ids", default="")
    ap.add_argument("--subset", default="", help="DEV_SUBSETS.json name (dev_probe30, dev_confirm90)")
    ap.add_argument("--per-tier", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=2, help="pairs in parallel (threads; model calls are subprocesses)")
    ap.add_argument("--max-calls", type=int, default=None, help="answered-call guard per pair (default 150)")
    ap.add_argument("--profile", default="claude-code-opus")
    ap.add_argument("--no-render", action="store_true", help="no picture of the staged version (the pipeline's "
                                                                 "own VCoT renders are always made)")
    ap.add_argument("--time-limit", type=float, default=5.0)
    ap.add_argument("--resume", action="store_true",
                    help="skip pairs whose last record has this code version and no infra_error")
    ap.add_argument("--allow-dirty", action="store_true", help="run from a tree that differs from HEAD (recorded)")
    ap.add_argument("--out-root", default=str(RUNS), help="runs root (default runs/r7); smoke runs use a scratch root")
    ap.add_argument("--cache-dir", default="", help="replay cache (default $N2S_CACHE_DIR, else runs/r7/llm_cache)")
    ap.add_argument("--cache-mode", default="", help="readwrite | read | write | off (default $N2S_CACHE_MODE)")
    ap.add_argument("--i-am-frozen", action="store_true")
    a = ap.parse_args(argv)

    if a.split in LOCKED and not a.i_am_frozen:
        print(f"refused: the {a.split} split is locked until the freeze (pass --i-am-frozen at the frozen tag)")
        return 2
    from n2s.baselines import eeschematic7 as E7

    max_calls = E7.MAX_CALLS if a.max_calls is None else a.max_calls
    if not 0 < max_calls < E7.SAMPLE_STRIDE - 1:
        print(f"refused: --max-calls must be in 1..{E7.SAMPLE_STRIDE - 2}")
        return 2
    why = E7.render_check()
    if why:
        print(f"refused: EEschematic's VCoT renderer (render.to_svg + cairosvg) does not run here: {why}")
        return 2
    arm = arm_label(max_calls)
    if code is None:
        from n2s.provenance import code_version
        code = code_version(model=True)
    if code.get("dirty") and not a.allow_dirty:
        print(f"refused: the tree differs from HEAD ({code['code_version']}); commit, or pass --allow-dirty")
        return 2
    try:
        ids = select_ids(a.split, ids=a.ids, subset=a.subset, per_tier=a.per_tier, limit=a.limit,
                         frozen=a.i_am_frozen)
    except (PermissionError, ValueError) as e:
        print(f"refused: {e}")
        return 2
    out_root = Path(a.out_root)
    log = out_root / a.split / f"{arm}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    if a.resume:
        done = resume_done(log, code["code_version"])
        ids = [i for i in ids if i not in done]
    ledger = str(out_root / a.split / f"{arm}_ledger.jsonl")
    if client_factory is None:
        cache = a.cache_dir or os.environ.get("N2S_CACHE_DIR") or str(CACHE)
        mode = a.cache_mode or os.environ.get("N2S_CACHE_MODE") or None

        def client_factory():
            from n2s.model import get_client
            return get_client(a.profile, cache_dir=cache, cache_mode=mode, ledger=ledger)
    E7.xschem_symbols()                     # register the generated symbols before the worker threads start
    print(f"{arm} {a.split}: {len(ids)} pairs ({code['code_version']}; max_calls {max_calls}; jobs {a.jobs})",
          flush=True)
    lock = threading.Lock()
    with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex:
        futs = [ex.submit(run_pair, pid, a.split, out_root, client_factory, code=code, profile=a.profile,
                          max_calls=max_calls, render=not a.no_render, time_limit=a.time_limit) for pid in ids]
        for f in cf.as_completed(futs):
            rec = f.result()
            if rec.get("refused"):
                print(f"{rec['pair']}: REFUSED ({rec['refused']}); nothing written", flush=True)
                continue
            with lock, log.open("a") as fh:
                fh.write(json.dumps(rec, default=str) + "\n")
            df = (rec.get("df_named") or {}).get("DF_X")
            print(f"{rec['pair']}: deliverable {rec.get('deliverable')} DF_X {None if df is None else round(df, 3)} "
                  f"calls {rec.get('calls')} (cached {rec.get('calls_cached')}) model {rec.get('model_latency_s')} s "
                  f"time {rec.get('time')} s {rec.get('infra_error') or rec.get('error') or rec.get('failure') or ''}",
                  flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
