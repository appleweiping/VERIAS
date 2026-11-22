"""Run studio arms (n2s.studio.drivers.run_fixed) on benchmark pairs, with the same evaluation as run7.py.

Arms (record labels; every record carries harness "run_studio"):
  draft arms      llm_draft_loop, llm_draft, draft_only, draft_plan_only; ablation knobs as arm-name suffixes,
                  e.g. llm_draft_loop-noprior-norules
  exemplar_copy   LLM-free: candidate C (the gated exemplar transfer, LLM_SPEC R1) when it exists and is deliverable,
                  else the rules engine
  controls        prior_full (the studio's full proposal: relations + orientation + label nets + port sides; NOT
                  run7.py's `prior`, which draws the prior's relations only - `rules`, `prior` and `oracle` are
                  run7.py's arms and refused here), prior_bon<k>, prior_bon~<arm> (k per pair = the n_candidates of
                  <arm>'s record of the pair), llm_plan, llm_loop, random_edits (n_edits = the llm_plan record of the
                  pair; refused without one unless --n-edits), draft_random_fix[-knobs] (n_edits = the look -> fix
                  operations the llm_draft_loop[-knobs] record of the pair APPLIED, n_look_ops_applied (records
                  before LLM_SPEC R3: the operations it asked for); same draft through the replay cache)
Several arms: --arm a,b,c.

Per (pair, label): the job directory <out-root>/<split>/<label>/<pair>/ (the session: v<k>/, tools.jsonl,
provenance.jsonl, run.json, final/) and one record appended to <out-root>/<split>/<label>.jsonl with the fields
analyze7.py reads for every arm (pair, arm, split, deliverable, df_named, df_best, compact, compact_ref, rung,
xs_named_ok, xs_iso, findings, calls, out_tokens, time, ...). df_named is n2s.fidelity.score with the identity
device map on the delivered drawing READ BACK from its saved file (sha checked); a pair with nothing deliverable has
df_named None and keeps the fidelity of its last version under df_last (it counts 0 in DF_X_all). Arms with several
candidates also get 'o2' (evaluation only): the fidelity of every deliverable candidate and the selection regret.

llm_draft_loop also emits the records of the arms it contains (draft_only, draft_plan_only, llm_draft, with the same
knobs), DERIVED from the same run and labelled <arm>@<source> (e.g. draft_only@llm_draft_loop): their own
<label>.jsonl and <out-root>/<split>/<label>/<pair>/ (final/ holds the delivered version; the last version goes to
v<k>/ when nothing was delivered), so a standalone run of the same arm never shares a file or directory with them.
llm_draft and llm_draft_loop (without -nocopy) also emit llm_draft+C (candidate C under the prefer_c policy) and
llm_draft+C_learned (the learned score over A, B, C), with o2 over A, B and C (n2s.studio.drivers.derived_arms).

Code version: every record carries code_version (git HEAD, plus '+dirty.<hash of the diff and untracked files>' when
src/ scripts/ configs/ models/ data/r7_bench/ differ from HEAD), git_commit, dirty, and claude_version for model
arms. A dirty tree is refused unless --allow-dirty. --resume skips a pair only when its last record has the same
code_version and no infra_error (an infrastructure failure of the model call is re-run, never counted as done).
A job directory is deleted only when it holds a run_studio record of the same kind (standalone vs derived from the
same source); anything else (run7.py's jobs, another harness) is refused and left alone.
Matched controls (prior_bon~<arm>, random_edits, draft_random_fix without --n-edits) take their count only from a
source record of the run's code_version without infra_error or error (refused otherwise) and name it in
matched_source (arm, code_version, record key, count); --resume re-runs a control whose source record changed.

Learned prior: dev runs use models/r7/layout_prior_devholdout.pkl (trained without the families of the dev
evaluation subsets, EXPERIMENT_PROTOCOL.md hold-out); val / test use models/r7/layout_prior.pkl. --prior overrides;
on dev another prior is refused unless --i-know-prior-leaks (then every record carries prior_leak). Every record
names the prior file (relative to the repository root) and its sha256; analyze7 refuses an arm whose records used
several priors, and arms side by side that used different ones.

Model calls: --profile (default claude-code-opus), replay cache $N2S_CACHE_DIR (default runs/r7/llm_cache: identical
requests replay), model ledger <out-root>/<split>/<label>_ledger.jsonl. The learned prior is loaded once.

Usage:
  python scripts/r7/run_studio.py --split dev --arm llm_draft_loop --per-tier 10 --jobs 2 --render
  python scripts/r7/run_studio.py --split dev --arm llm_draft_loop --ids ar-4369,ar-510 --out-root /tmp/smoke \\
      --allow-dirty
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

from n2s.benches import BENCH, LOCKED, manifest as _manifest, reference  # noqa: E402 - r7, Core40, ALIGN (round 8)
MANIFEST = ROOT / "data/r7_bench/manifest.json"
SUBSETS = ROOT / "data/r7_bench/TEST_SUBSETS.json"
RUNS = ROOT / "runs/r7"
PRIOR = ROOT / "models/r7/layout_prior.pkl"                 # fitted on all of dev: val / test runs
PRIOR_DEV = ROOT / "models/r7/layout_prior_devholdout.pkl"  # without the dev evaluation subsets' families: dev runs
CACHE = RUNS / "llm_cache"
TIERS = ("simple", "medium", "complex")
HARNESS = "run_studio"
ALIASES = {"prior_full": "prior"}               # harness label -> driver arm (a name of its own: not run7's prior)
REFUSED = {"rules": "run7.py's rules arm (the engineering reference); run it with run7.py",
           "prior": "run7.py's prior arm draws the prior's relations only; the studio's full proposal is 'prior_full'",
           "oracle": "the oracle is evaluation-only and run by run7.py"}


# ===================================================================================================== pairs
def manifest() -> dict:
    return {r["id"]: r for r in _manifest()["pairs"]}


def select_ids(split: str, *, ids=None, ids_file=None, per_tier: int = 0, limit: int = 0, model_arm: bool = False,
               frozen: bool = False, man: dict | None = None) -> list:
    """The pairs of a run: the split's pairs (exact references for --per-tier, as run_direct.py), narrowed by --ids /
    --ids-file, stratified by --per-tier (first N per complexity tier in sha256(id) order) or cut by --limit (first N
    in sha256(id) order). Test: refused unless frozen; model arms only on the pre-registered test_llm subset."""
    man = man if man is not None else manifest()
    if split in LOCKED and not frozen:
        raise PermissionError(f"the {split} split is locked until the freeze (pass --i-am-frozen at the frozen tag)")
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
    from n2s import amschem_metrics as AM

    out = {"deliverable": delivered is not None}
    idx = delivered if delivered is not None else _last_drawn(s, last)
    if idx is None:
        return {**out, "df_named": None, "scored_version": None}
    v = s.versions[idx]
    c = v.checks or {}
    out.update({"scored_version": idx, "scored_tag": v.tag, "rung": v.rung, "xs_named_ok": c.get("named_ok"),
                "xs_iso": c.get("iso"), "stable": c.get("stable"), "xs_named_diffs": (c.get("diffs") or [])[:10],
                "gate_error": c.get("error"), "findings": c.get("findings"), "gate_failed": c.get("gate_failed"),
                "cells": v.metrics.get("cells"), "couplings_added": c.get("couplings_added"), "sha": v.sha,
                "t_stage": v.t_stage, "gen_time": v.metrics.get("gen_time")})
    if delivered is not None:
        dr = _readback(v)
        out["readback"] = "saved file"
    else:
        dr = s.drawing(idx)
        out["readback"] = "drawing.json"
    out["amschem"] = AM.scores(dr, ref, deliverable=delivered is not None)   # AMSchem Eq. 14-16 (round 8)
    if ref is None:                    # a reference-free pair (benchmark B3): no fidelity, the drawing's own counts
        out["compact" if delivered is not None else "compact_last"] = F.compactness(dr)
        return {**out, "df_named": None, "reference_free": True}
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
    """Cost of a run (record fields). 'time' is wall time inside the driver (run_fixed: no session set-up, no
    evaluation; time_basis says so); compare harnesses on model_latency_s, the summed model-call latency (a replayed
    call keeps its original latency)."""
    sp = sp or {}
    return {"calls": sp.get("calls", 0), "calls_answered": sp.get("answered", sp.get("calls", 0)),
            "calls_infra_failed": sp.get("infra_failed", 0), "calls_cached": sp.get("cached", 0),
            "in_tokens": sp.get("input_tokens", 0), "out_tokens": sp.get("output_tokens", 0),
            "cache_read": sp.get("cache_read", 0), "cache_write": sp.get("cache_write", 0),
            "model_latency_s": sp.get("latency_s", 0.0), "cost_usd_notional": sp.get("cost_usd", 0.0),
            "time": sp.get("wall_s"), "time_s": sp.get("wall_s"), "time_basis": "driver wall time",
            "actions": sp.get("actions"), "tool_calls": sp.get("tool_calls")}


RUN_KEYS = ("config", "selection", "final_selection", "fallbacks", "notes", "n_edits", "edits", "rounds", "candidates",
            "n_versions", "n_distinct", "n_distinct_deliverable", "loop_base", "n_candidates", "n_look_ops",
            "n_look_ops_applied", "n_edits_applied", "random_fix",
            "n_answered", "n_retries", "infra_error", "infra_errors", "exemplar_c", "selection_c", "delivered_from")
# what a derived arm is, whatever the loop's config says (look rounds, realisation, selection)
# the configuration keys a derived arm does not share with its source: as its standalone run records them (merge
# review finding 11: draft_only@ / draft_plan_only@ inherited the loop's exemplar copy, C policy and gate, and
# draft_only@ its mirror policy, which their candidates never used)
NO_COPY = {"exemplar_copy": False, "c_policy": None, "c_gate": None, "look_verify": None, "look_wiring": None}
DERIVED_CONFIG = {"draft_only": {"realise": False, "plan_attached": False, "look_rounds": 0, "look_kinds": [],
                                 "selection": "none: candidate A (the last deliverable draft)",
                                 "prior_in_selection": False, "mirror": None, **NO_COPY},
                  "draft_plan_only": {"look_rounds": 0, "look_kinds": [],
                                      "selection": "none: candidate B (the realised draft plan)",
                                      "prior_in_selection": False, **NO_COPY},
                  "llm_draft": {"look_rounds": 0, "look_kinds": [], "look_verify": None, "look_wiring": None},
                  "llm_draft+C": {"look_rounds": 0, "look_kinds": [], "c_policy": "prefer_c",
                                  "selection": "prefer_c: candidate C when it exists and is deliverable, else the "
                                               "A / B choice"},
                  "llm_draft+C_learned": {"look_rounds": 0, "look_kinds": [], "c_policy": "learned",
                                          "selection": "learned: the selection score over A, B and C"}}


def _draft_summary(rr: dict) -> dict | None:
    d = rr.get("draft")
    if not isinstance(d, dict):
        return None
    return {k: d.get(k) for k in ("A", "B", "C", "versions", "plan_source", "plan_attached_to", "plan_dropped",
                                  "rounds", "exemplars", "coverage", "plan_rejected", "B_adherence", "B_unmirrored",
                                  "mirror")}


def _copy_version(s, idx: int, dest: Path) -> None:
    src = Path(s.versions[idx].dir)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)


def o2(s, cands, selected, ref, exclude=()) -> dict | None:
    """Oracle selection over an arm's candidates (protocol O2; evaluation only, never seen by a generator): DF-X of
    every deliverable candidate against the official drawing, the best one, the selected one and the regret.
    `exclude`: versions the arm can never deliver (a loop arm's B_unmirrored, final_selection.excluded), left out of
    the candidates (merge review finding 7: o2 could name one as the best, overstating the regret) and recorded."""
    from n2s import fidelity as F

    if ref is None:                     # a reference-free pair: no oracle
        return None
    ds = {}
    skip = {x for x in exclude if x is not None}
    for i in dict.fromkeys(x for x in cands if x is not None and x not in skip):
        v = s.versions[i]
        if not v.deliverable:
            continue
        try:
            dr = s.drawing(i)
            ident = {n: n for n in dr.devices if n in ref.devices}
            ds[i] = F.score(dr, ref, ident)["DF_X"] if ident else None
        except Exception:  # noqa: BLE001 - a candidate that cannot be scored is left out (recorded as None)
            ds[i] = None
    ok = {i: x for i, x in ds.items() if isinstance(x, (int, float))}
    if not ok:
        return None
    best = max(ok, key=lambda i: (ok[i], -i))
    sel = ok.get(selected) if selected is not None else None
    return {"df": {f"v{i}": (round(x, 4) if x is not None else None) for i, x in ds.items()}, "best": best,
            "best_df": round(ok[best], 4), "selected": selected,
            "selected_df": round(sel, 4) if sel is not None else None,
            "regret": round(ok[best] - (sel if sel is not None else 0.0), 4), "n": len(ok),
            "excluded": sorted(skip)}


# ===================================================================================================== provenance
def code_version(model: bool = False) -> dict:
    """n2s.provenance.code_version: {code_version, git_commit, dirty[, claude_version]} of this checkout."""
    from n2s.provenance import code_version as cv

    return cv(model)


def file_sha(path) -> str | None:
    from n2s.provenance import file_sha as fs

    return fs(path)


def prior_file(split: str, given: str = "") -> Path:
    """The prior a run uses: --prior, else the dev hold-out prior for dev, the all-dev prior for val / test."""
    if given:
        return Path(given)
    return PRIOR_DEV if split == "dev" else PRIOR


def prior_leak(split: str, ppath: Path) -> str | None:
    """Why `ppath` must not be used on `split` (None: it may): on dev only the hold-out prior keeps the dev
    evaluation pairs' families out of the prior (EXPERIMENT_PROTOCOL.md, hold-out); any other prior (the all-dev
    prior, a file of its own) may have been fitted on them (merge review finding 5)."""
    if split == "dev" and Path(ppath).resolve() != PRIOR_DEV.resolve():
        return (f"on dev the prior must be the hold-out prior {rel_path(PRIOR_DEV)}, not {rel_path(ppath)}: another "
                "prior may be fitted on the dev evaluation pairs (pass --i-know-prior-leaks to run anyway; recorded)")
    return None


def rel_path(p) -> str:
    """A path as records name it: relative to the repository root when inside it, else absolute."""
    p = Path(p).resolve()
    try:
        return str(p.relative_to(ROOT.resolve()))
    except ValueError:
        return str(p)


def guard_dir(path: Path, derived_from=None) -> str | None:
    """Why `path` must not be deleted (None: it may be): it holds a record of another harness, or of the other kind
    (standalone vs derived from another source), or files that are not a studio job."""
    path = Path(path)
    if not path.exists():
        return None
    rj = path / "record.json"
    if rj.exists():
        try:
            r = json.loads(rj.read_text())
        except ValueError:
            return f"{path} holds an unreadable record.json"
        h = r.get("harness") or (HARNESS if ((path / "studio.json").exists() or "derived_from" in r or "steps" in r)
                                 else "another harness")
        if h != HARNESS:
            return f"{path} holds a record of {h} (not {HARNESS})"
        if r.get("derived_from") != derived_from:
            kind = lambda src: f"derived from {src}" if src else "of a standalone run"
            return f"{path} holds a record {kind(r.get('derived_from'))}, not one {kind(derived_from)}"
        return None
    if (path / "studio.json").exists() or not any(path.iterdir()):
        return None
    return f"{path} holds files that are not a {HARNESS} job"


# ===================================================================================================== arms
def resolve_arm(label: str, k: int | None = None, exemplars: int | None = None) -> dict:
    """{label, driver, name, knobs, match, exemplars} of a harness label (module docstring). Raises ValueError for
    run7.py's arms and malformed labels. An exemplar count other than the arm's default (0 for llm_plan / llm_loop, 3
    for the draft arms, 0 under -noex) is part of the label ('+ex<n>', e.g. llm_loop+ex3, the no-draft ablation), so
    two configurations never share a record file."""
    from n2s.studio import drivers as D

    label = str(label).strip()
    if "~" in label:
        base, match = label.split("~", 1)
        if base != "prior_bon":
            raise ValueError(f"'{label}': only prior_bon takes a matched count (prior_bon~<arm>)")
        arm_, _, src = match.partition("@")       # a label of its own, or a derived label <arm>@<source>
        D._parse_arm(arm_)
        if src:
            resolve_arm(src)
        else:
            resolve_arm(match)
        return {"label": f"prior_bon~{match}", "driver": None, "name": "prior_bon", "knobs": (), "match": match}
    if "+ex" in label:
        label, _, n = label.partition("+ex")
        if not n.isdigit() or (exemplars is not None and int(n) != exemplars):
            raise ValueError(f"'{label}+ex{n}': the exemplar count must be a number (and agree with --exemplars)")
        exemplars = int(n)
    base0, _, rest = label.partition("-")
    if base0 in REFUSED:
        raise ValueError(f"'{label}' is refused here: {REFUSED[base0]}")
    if base0 in ALIASES:
        driver = D.canonical_arm(ALIASES[base0] + ("-" + rest if rest else ""), k)
        lab = base0 + driver[len(ALIASES[base0]):]
    else:
        driver = lab = D.canonical_arm(label, k)
    name, _k, knobs = D._parse_arm(driver)
    if name not in D.ARMS:
        raise ValueError(f"unknown arm '{label}'; arms: {', '.join(D.ARMS)} (+ prior_full, prior_bon~<arm>)")
    default = (0 if "noex" in knobs else D.DRAFT_EXEMPLARS) if name in D.DRAFT_ARMS + D.CONTROL_ARMS else 0
    if exemplars is not None and (name not in D.MODEL_ARMS or "noex" in knobs):
        exemplars = None                            # the model-free arms and -noex show no exemplars
    if exemplars is not None and int(exemplars) != default:
        lab += f"+ex{int(exemplars)}"
    return {"label": lab, "driver": driver, "name": name, "knobs": knobs, "match": None, "exemplars": exemplars}


def _last_record(out_root: Path, split: str, label: str, pid: str) -> dict | None:
    p = Path(out_root) / split / f"{label}.jsonl"
    r = None
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                x = json.loads(line)
                if x.get("pair") == pid:
                    r = x
    return r


# A matched control's count comes from the source arm's last record of the pair, and only from one made at the run's
# code version without an infrastructure or harness failure (merge review finding 4: a stale or infra-failed source
# record gave its count, and --resume kept the control after the source was re-run). The control's record names
# that source record (matched_source: arm, code_version, record key, count); --resume re-runs a control whose
# source record changed, and analyze7 refuses a control whose source is no longer the one it matched.
RECORD_KEY_FIELDS = ("pair", "arm", "code_version", "sha", "time", "time_total", "calls", "n_candidates",
                     "n_versions", "n_look_ops_applied", "n_look_ops", "n_edits", "infra_error", "error")


def record_key(r: dict) -> str:
    """A record's identity for the matched controls: a hash of the fields a re-run changes (its code version, the
    delivered file's sha, wall time, call and candidate counts, failures), not of the fidelity fields, so an offline
    re-score (rescore_dfx.py) keeps it. analyze7.record_key is the same function."""
    return hashlib.sha256(json.dumps({k: r.get(k) for k in RECORD_KEY_FIELDS}, sort_keys=True, default=str)
                          .encode()).hexdigest()[:16]


def source_record(out_root: Path, split: str, label: str, pid: str, code_version: str | None = None) -> tuple:
    """(record, None): the last `label` record of the pair, usable as a matched control's source - made at
    `code_version` (when given) and without infra_error, error or refusal; else (None, why)."""
    r = _last_record(out_root, split, label, pid)
    if r is None:
        return None, f"no {label} record of {pid}: run it first"
    if code_version is not None and r.get("code_version") != code_version:
        return None, (f"the last {label} record of {pid} is of code version {r.get('code_version')}, not "
                      f"{code_version}: re-run {label} first")
    if r.get("infra_error"):
        return None, (f"the last {label} record of {pid} has infra_error ({str(r['infra_error'])[:120]}): re-run "
                      f"{label} first (--resume)")
    if r.get("error") or r.get("refused"):
        return None, f"the last {label} record of {pid} failed ({str(r.get('error'))[:120]}): re-run {label} first"
    return r, None


def _look_ops(r: dict) -> int:
    n = r.get("n_look_ops_applied")              # LLM_SPEC R3: the operations the loop APPLIED (refused ones not)
    if not isinstance(n, int):                    # records before R3: the operations it asked for
        n = r.get("n_look_ops")
    if not isinstance(n, int):
        n = sum(len(x.get("ops") or []) for x in r.get("rounds") or [])
    return n


def matched_n_edits(out_root: Path, split: str, pid: str, code_version: str | None = None):
    """n_edits of the llm_plan record of this pair (the matched control's count; a record whose plan edits fell back
    to the proposal counts 0), or None without a usable record (source_record)."""
    r, _why = source_record(out_root, split, "llm_plan", pid, code_version)
    if r is None:
        return None
    return r["n_edits"] if isinstance(r.get("n_edits"), int) else 0


def matched_look_ops(out_root: Path, split: str, pid: str, knobs=(), suffix: str = "",
                     code_version: str | None = None) -> tuple:
    """(number of look -> fix operations, source label) of the llm_draft_loop[-knobs][+ex<n>] record of this pair,
    or (None, label) without a usable one (source_record)."""
    label = loop_source(knobs, suffix)
    r, _why = source_record(out_root, split, label, pid, code_version)
    if r is None:
        return None, label
    return _look_ops(r), label


def matched_k(out_root: Path, split: str, pid: str, label: str, code_version: str | None = None):
    """The number of candidates (versions made) of `label`'s record of this pair, or None without a usable record
    (source_record)."""
    r, _why = source_record(out_root, split, label, pid, code_version)
    if r is None:
        return None
    n = r.get("n_candidates", r.get("n_versions"))
    return int(n) if isinstance(n, int) and n > 0 else None


def loop_source(knobs=(), suffix: str = "") -> str:
    """The llm_draft_loop label a draft_random_fix[-knobs][+ex<n>] control matches."""
    return "-".join(["llm_draft_loop", *knobs]) + suffix


def control_source(info: dict, label: str, n_edits: int | None = None) -> str | None:
    """The source arm a matched control of `info` (resolve_arm) takes its count from, or None (not a control, or a
    fixed --n-edits)."""
    if info.get("match"):
        return info["match"]
    if n_edits is None and info.get("name") == "random_edits":
        return "llm_plan"
    if n_edits is None and info.get("name") == "draft_random_fix":
        return loop_source(info.get("knobs") or (), label[label.find("+ex"):] if "+ex" in label else "")
    return None


def resume_done(out_root: Path, split: str, info: dict, code_version: str, n_edits: int | None = None) -> set:
    """The pairs --resume skips for arm `info` (resolve_arm): the last record has this code_version and no
    infra_error, and - a matched control - still names its source's last record (control_is_current)."""
    label = info["label"]
    log = Path(out_root) / split / f"{label}.jsonl"
    if not log.exists():
        return set()
    last = {}
    for x in log.read_text().splitlines():
        if x.strip():
            r = json.loads(x)
            last[r["pair"]] = r
    done = {p for p, r in last.items() if r.get("code_version") == code_version and not r.get("infra_error")}
    src = control_source(info, label, n_edits)
    if src is not None:                  # a matched control is done only while its source record is still the last
        done = {p for p in done if control_is_current(out_root, split, src, p, last[p])}
    return done


def control_is_current(out_root: Path, split: str, src: str, pid: str, rec: dict) -> bool:
    """Whether a control record still matches its source: it names the source's current last record."""
    cur = _last_record(out_root, split, src, pid)
    ms = rec.get("matched_source") or {}
    return cur is not None and ms.get("arm") == src and ms.get("record") == record_key(cur)


# ===================================================================================================== one pair
def run_pair(pid: str, arm: str, split: str, out_root, *, client_factory=None, prior=None, render: bool = False,
             rounds: int = 2, repair: int | None = None, time_limit: float = 5.0, k: int | None = None,
             n_edits: int | None = None, seed: int = 0, budget=None, profile: str = "", exemplars: int | None = None,
             code: dict | None = None, prior_path=None) -> list:
    """Run one (pair, label) and return its records: [the arm's record] (+ the derived arms' records for
    llm_draft_loop). `client_factory()` gives the model client of a model arm. A record with 'refused' was not run
    (its directory belongs to something else) and must not be written."""
    from n2s.drawing import Drawing
    from n2s.studio import drivers as D
    from n2s.studio.session import Session
    from n2s.studio.tools import JOB_FILE, Budget

    out_root = Path(out_root)
    info = resolve_arm(arm, k, exemplars)
    label, name, knobs = info["label"], info["name"], info["knobs"]
    exemplars = info.get("exemplars", exemplars)
    model = name in D.MODEL_ARMS
    code = code if code is not None else code_version(model)
    out = out_root / split / label / pid
    t0 = time.time()
    base = {"pair": pid, "arm": label, "driver_arm": info["driver"], "split": split, "harness": HARNESS,
            "profile": profile if model else None, **code,
            "prior_file": rel_path(prior_path) if prior_path else None,
            "prior_sha": file_sha(prior_path) if prior_path else None}
    rec = dict(base)
    why = guard_dir(out)
    if why:
        return [{**rec, "refused": why, "error": f"refused: {why}"}]
    recs = [rec]
    s = rr = None
    try:
        driver = info["driver"]
        src = control_source(info, label, n_edits)
        if src is not None:                        # a matched control: its count from the source's usable record
            srec, why = source_record(out_root, split, src, pid, code.get("code_version"))
            if srec is None:
                raise ValueError(why + ("" if info["match"] else " or pass --n-edits"))
        if info["match"]:                          # prior_bon~<arm>: k = that arm's candidate count for this pair
            kk = matched_k(out_root, split, pid, info["match"], code.get("code_version"))
            if kk is None:
                raise ValueError(f"the {info['match']} record of {pid} has no candidate count to match")
            driver, rec["k_from"] = f"prior_bon{kk}", f"n_candidates of {info['match']}"
            rec["driver_arm"] = driver
            count = kk
        if name == "random_edits" and n_edits is None:
            n_edits = count = matched_n_edits(out_root, split, pid, code.get("code_version"))
            rec["n_edits_from"] = "llm_plan record"
        if name == "draft_random_fix" and n_edits is None:
            n_edits, _src = matched_look_ops(out_root, split, pid, knobs, label[label.find("+ex"):] if "+ex" in label
                                             else "", code.get("code_version"))
            count = n_edits
            rec["n_edits_from"] = f"{src} record (look -> fix operations)"
        if src is not None:
            rec["matched_source"] = {"arm": src, "code_version": srec.get("code_version"),
                                     "record": record_key(srec), "count": count}
        bk = D._parse_arm(driver)[1] if name == "prior_bon" else None
        b = budget or Budget()
        if bk and bk > b.max_actions:                # prior_bon<k> gets the drawing actions its k needs
            b = Budget(max_actions=bk, max_calls=max(b.max_calls, bk + 4))
        if out.exists():
            shutil.rmtree(out)
        deck = (BENCH / pid / "input.sp").read_text()
        ref = reference(pid)                           # None on a reference-free benchmark (B3: ALIGN)
        render = bool(render or model)                 # the model looks at the picture (repair, look -> fix)
        s = Session(deck, out, pid, render=render, time_limit=time_limit)
        if model:                                       # the drafting mechanics this pair's prompts carry
            from n2s.baselines.llm_direct7 import mechanics_sha
            base["mechanics_sha"] = rec["mechanics_sha"] = mechanics_sha(s.circuit)
        (out / JOB_FILE).write_text(json.dumps({"deck": str(BENCH / pid / "input.sp"), "name": pid,   # open_job
                                                "created": time.time(), "render": render, "harness": HARNESS},
                                               indent=1))
        client = client_factory() if (client_factory and model) else None
        rr = D.run_fixed(s, client, driver, b, prior=prior, seed=seed, n_edits=n_edits, rounds=rounds,
                         repair=repair, exemplars=exemplars)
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
        dr_ = rr.get("draft") or {}
        cands = ([dr_.get("A"), dr_.get("B")] if name == "llm_draft" else
                 list(range(len(s.versions))) if name in ("llm_draft_loop", "draft_random_fix", "prior_bon",
                                                          "llm_loop") else [])
        if cands:
            excl = list((rr.get("final_selection") or {}).get("excluded") or [])
            if name in ("llm_draft_loop", "draft_random_fix") and dr_.get("B_unmirrored") is not None:
                excl.append(dr_["B_unmirrored"])
            rec["o2"] = o2(s, cands, rr.get("selected"), ref, exclude=excl)
        if rr.get("derived"):
            rec["derived"] = rr.get("derived")
            for dname, ent in (rr.get("derived") or {}).items():
                if dname == name:
                    continue
                dlabel = f"{ent['arm']}@{label}"
                drec = {**base, "arm": dlabel, "base_arm": ent["arm"], "driver_arm": None, "derived_from": label,
                        "render": render}
                try:
                    dd = out_root / split / dlabel / pid
                    why = guard_dir(dd, derived_from=label)
                    if why:
                        raise RuntimeError(f"refused: {why}")
                    drec.update(evaluate(s, ent["version"], ent.get("last"), ref))
                    drec.update(cost_fields(ent.get("spent")))
                    n = (ent.get("spent") or {}).get("calls", 0)
                    drec["steps"] = D.step_costs({"model_calls": rr["model_calls"][:n]})
                    drec.update({"config": {**(rr.get("config") or {}), **DERIVED_CONFIG.get(dname, {}),
                                            "arm": dname, "derived_from": label},
                                 "selected": ent["version"], "derived_sha": ent.get("sha"),
                                 "n_candidates": ent.get("n_candidates")})
                    if ent.get("infra_error"):           # the model call failed before this arm's checkpoint
                        drec["infra_error"] = ent["infra_error"]
                    if dsum is not None:
                        drec["draft"] = dsum
                    if dname == "llm_draft":
                        drec["selection"] = rr.get("selection")
                        drec["o2"] = o2(s, [dr_.get("A"), dr_.get("B")], ent["version"], ref)
                    if dname in D.C_DERIVED.values():
                        drec["selection"] = rr.get("selection")
                        drec["selection_c"] = rr.get("selection_c")
                        drec["exemplar_c"] = rr.get("exemplar_c")
                        drec["o2"] = o2(s, [dr_.get("A"), dr_.get("B"), dr_.get("C")], ent["version"], ref)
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
        if len(recs) == 1:                    # the derived arms failed with it (same denominators)
            sfx = "".join("-" + x for x in knobs)
            for dname in D.derived_arms(name, knobs):
                recs.append({**base, "arm": f"{dname}{sfx}@{label}", "base_arm": dname + sfx, "driver_arm": None,
                             "derived_from": label, "error": rec["error"]})
    rec["time_total"] = round(time.time() - t0, 2)
    if rec.get("time") is None:
        rec["time"] = rec["time_s"] = rec["time_total"]
        rec["time_basis"] = "harness wall time (the run failed)"
    out.mkdir(parents=True, exist_ok=True)
    (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
    return recs


# ===================================================================================================== main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--split", default="dev")
    ap.add_argument("--arm", default="llm_draft_loop", help="arm label(s), comma-separated")
    ap.add_argument("--ids", default="")
    ap.add_argument("--ids-file", default="")
    ap.add_argument("--per-tier", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=2, help="pairs in parallel (threads; model calls are subprocesses)")
    ap.add_argument("--profile", default="claude-code-opus")
    ap.add_argument("--rounds", type=int, default=2, help="look -> fix rounds of the loop arms")
    ap.add_argument("--repair", type=int, default=None, help="repair rounds of the draft (default 2)")
    ap.add_argument("--exemplars", type=int, default=None,
                    help="exemplars in the request (default: 3 for the draft arms, 0 for llm_plan / llm_loop; the "
                         "no-draft ablation of the method is llm_loop with --exemplars 3)")
    ap.add_argument("--k", type=int, default=None, help="k of prior_bon without a number")
    ap.add_argument("--n-edits", type=int, default=None,
                    help="random_edits / draft_random_fix: fixed count instead of the matched one")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--time-limit", type=float, default=5.0)
    ap.add_argument("--render", action="store_true", help="render every version (model arms always render)")
    ap.add_argument("--resume", action="store_true",
                    help="skip pairs whose last record has this code_version and no infra_error")
    ap.add_argument("--allow-dirty", action="store_true", help="run from a tree that differs from HEAD (recorded)")
    ap.add_argument("--out-root", default=str(RUNS), help="runs root (default runs/r7); smoke runs use a scratch root")
    ap.add_argument("--cache-dir", default="", help="replay cache (default $N2S_CACHE_DIR, else runs/r7/llm_cache)")
    ap.add_argument("--cache-mode", default="", help="readwrite | read | write | off (default $N2S_CACHE_MODE)")
    ap.add_argument("--prior", default="", help="prior file (default: dev -> the dev hold-out prior, else the "
                                                "all-dev prior); on dev another prior is refused")
    ap.add_argument("--i-know-prior-leaks", action="store_true",
                    help="run dev with a prior other than the hold-out prior (recorded as prior_leak in every record)")
    ap.add_argument("--i-am-frozen", action="store_true")
    a = ap.parse_args(argv)

    from n2s.studio import drivers as D

    try:
        infos = [resolve_arm(x.strip(), a.k, a.exemplars) for x in a.arm.split(",") if x.strip()]
    except ValueError as e:
        print(f"refused: {e}")
        return 2
    model = any(i["name"] in D.MODEL_ARMS for i in infos)
    code = code_version(model)
    if code.get("dirty") and not a.allow_dirty:
        print(f"refused: the tree differs from HEAD ({code['code_version']}); commit, or pass --allow-dirty (recorded "
              "in every record; a table never mixes code versions)")
        return 2
    try:
        ids = select_ids(a.split, ids=a.ids or None, ids_file=a.ids_file or None, per_tier=a.per_tier,
                         limit=a.limit, model_arm=model, frozen=a.i_am_frozen)
    except PermissionError as e:
        print(f"refused: {e}")
        return 2
    ppath = prior_file(a.split, a.prior)
    if not ppath.exists():
        print(f"refused: prior {ppath} not found" + (" (train it: scripts/r7/train_prior.py --holdout)"
                                                     if ppath == PRIOR_DEV else ""))
        return 2
    leak = prior_leak(a.split, ppath)
    if leak and not a.i_know_prior_leaks:
        print(f"refused: {leak}")
        return 2
    if leak:
        code = {**code, "prior_leak": leak}             # every record of this run says so
    out_root = Path(a.out_root)
    cache = a.cache_dir or os.environ.get("N2S_CACHE_DIR") or str(CACHE)
    os.environ["N2S_CACHE_DIR"] = cache
    if a.cache_mode:
        os.environ["N2S_CACHE_MODE"] = a.cache_mode

    # shared, loaded once in this thread (the pair threads only read them)
    from n2s.studio.tools import load_prior
    prior = load_prior(ppath)
    try:
        from n2s import topo_sim
        topo_sim.load_index()
        topo_sim._family_of(ids[0] if ids else None)
        topo_sim.dev_ids()
    except Exception as e:  # noqa: BLE001
        print(f"exemplar index not warmed up: {type(e).__name__}: {e}")
    D.load_conventions()

    lock = threading.Lock()
    for info in infos:
        label, name = info["label"], info["name"]
        cv = {**code, **({} if name in D.MODEL_ARMS else {"claude_version": None})}
        log = out_root / a.split / f"{label}.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        done = resume_done(out_root, a.split, info, code["code_version"], a.n_edits) if a.resume else set()
        todo = [i for i in ids if i not in done]
        ledger = str(out_root / a.split / f"{label}_ledger.jsonl")

        def factory(ledger=ledger):
            from n2s.model import get_client
            return get_client(a.profile, cache_dir=cache, ledger=ledger)

        def write(r):
            p = out_root / a.split / f"{r['arm']}.jsonl"
            with lock, p.open("a") as fh:
                fh.write(json.dumps(r, default=str) + "\n")

        print(f"{label} {a.split}: {len(todo)} pairs (cache {cache}; {code['code_version']}; prior {ppath.name})",
              flush=True)
        with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex:
            futs = {ex.submit(run_pair, pid, label, a.split, out_root, client_factory=factory, prior=prior,
                              render=a.render, rounds=a.rounds, repair=a.repair, time_limit=a.time_limit, k=a.k,
                              n_edits=a.n_edits, seed=a.seed, profile=a.profile if name in D.MODEL_ARMS else "",
                              exemplars=a.exemplars, code=cv, prior_path=ppath): pid
                    for pid in todo}
            for f in cf.as_completed(futs):
                for r in f.result():
                    if r.get("refused"):
                        print(f"{r['pair']} {r['arm']}: REFUSED ({r['refused']}); nothing written", flush=True)
                        continue
                    write(r)
                    df = (r.get("df_named") or {}).get("DF_X")
                    print(f"{r['pair']} {r['arm']}: deliverable {r.get('deliverable')} DF_X "
                          f"{None if df is None else round(df, 3)} calls {r.get('calls')} out_tokens "
                          f"{r.get('out_tokens')} time {r.get('time')} {r.get('infra_error') or r.get('error', '')}",
                          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
