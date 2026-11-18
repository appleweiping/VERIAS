"""Engine readability gate (round 7, dev split only): realise each pair's plan with the engine ladder, measure the
drawing against the official one, and compare two such runs pair by pair against the readability gate.

    run      per pair and arm: the plan exactly as scripts/r7/run7.py make_plan builds it (rules {}, prior = learned
             relations (dev hold-out prior, tau 0.7), oracle = plan_from_drawing(ref, c), oracle_pin = the same
             pinned), realised by n2s.engine7.realize_plan (time_limit 5.0, seed 0, one CP-SAT worker, deterministic
             time). No xschem round trip: the engine ladder's exactness (strict equivalence + bound ports) is what
             is recorded; the xschem gate (n2s.studio.session) stays the final judge of a deliverable.
             Writes DIR/<arm>.jsonl (one record per pair, sorted by pair), DIR/dr/<arm>_<pair>.json (the drawing)
             and DIR/meta.json (code version of this checkout, tree hash of the code paths, prior file and sha,
             parameters, pair set).
    compare  BASE NEW: paired per-pair deltas per arm (overall, by tier, by circuit type): DF-X_all (a pair the
             ladder could not draw exactly counts 0), paired bootstrap 95% CI, wins / ties / losses, worst pairs,
             bends, crossings, area and wire per device, the DF-X terms, rung changes, label rollbacks, ports
             joined by name; and the gate verdict (GATE below). Writes markdown + JSON.
    table    DIR: the per-arm summary (overall and by tier) of one run, with the official drawings' values.
    same     A B: determinism - the records of two runs agree except wall time, and the drawings are identical.
    render   DIR --arm A --pairs P,.. [--base BASE] [--review compare.json]: [base |] new | official side by side
             (PNG, xschem renderer) for the visual review of pairs below the review threshold.
    ports    [BASE] NEW: the port glyphs of every drawing (n2s.portcheck, readability step s4): floating glyphs of
             drawn signal nets, of rails and of nets drawn nowhere, port tails (longest, number above TAIL_CAP
             pitches, their bends) and the requested sides the engine recorded as unmet; per arm, base -> new.
             Exit 0 when NEW has no floating signal-port glyph and no tail above the cap, else 3. Floating rail glyphs
             (VDD / VSS and named rails joined by name in a corner column) are listed as an open checklist failure
             (spec visual check 3: no corner column); they do not set the exit code.
    text     [BASE] NEW (review fix): the xschem texts of every drawing, written with the Session's writer
             (scripts/r7/text_overlap.py text_measures): wires through device / label texts, text-on-text overlaps
             between instances, label texts over another device's symbol, and the area per device with and without
             the text boxes; per arm and tier, base -> new.

GATE (per arm; compare against the last accepted step's run dir: same harness, same pairs, same prior)
  exact      every pair exact with the engine ladder (rung changes, label_rollbacks, port_labelled reported)
  types      no circuit type loses more than TYPE_TOL (0.02) mean DF-X_all (a singleton type: its one pair);
             pairs below REVIEW_TOL (-0.05) are listed for visual review next to the official drawing
  bends,     targeted arms (--targets): the mean falls overall and in the complex tier; the other arms: the mean
  crossings  rises by at most NOISE (3%) overall and in the complex tier
  area       per device, every tier and overall: --area-rule rise10 (before compaction: at most +10%), fall (the
             compaction step: strictly lower; a group whose base area is already below the official drawings' is
             capped at "no rise" instead, review fix), noise (after compaction: at most +3%)
  labels     (review fix) the mean distance of a pair's label count from the official drawing's, |labels - official|,
             rises by at most NOISE (3%) overall and in the complex tier, in every arm: wires turned into labels beyond
             the official count are not a readability gain the bends / crossings checks may reward
--split SUBSET (review fix): the pairs in SUBSET (e.g. dev_probe30 inside a dev_confirm90 run) and the others are also
compared on their own; the others' checks are binding (part of the verdict), the subset's are reported. A pair whose
DF-X rose while its crossings rose by >= HIDE_X or its bends by >= HIDE_B (and HIDE_BR of the base) is listed under
"hidden_rises" for review: a DF-X gain must not hide a wiring regression.
The verdict is machine-readable (JSON "verdict"); pairs listed for review do not fail the gate but must be looked at.

Measurement (ported from the round-7 diagnosis harness): DF-X and its terms from n2s.fidelity.score with the
identity device map (as run7's df_named); bends / crossings = fidelity's bends_cand / crossings_cand (and _ref);
area per device = ink box / s^2 / devices and wire per device = Manhattan wire length / s / devices, s = median
device ink size; labels = net labels drawn.

Usage:
  python scripts/r7/engine_gate.py run --arms rules,prior,oracle,oracle_pin --pairs dev_probe30 --out runs/gate/x
  python scripts/r7/engine_gate.py compare runs/gate/s0_probe runs/gate/x --targets rules,prior
  python scripts/r7/engine_gate.py table runs/gate/s0_probe
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import statistics
import subprocess
import sys
import time
import traceback
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/external/r7_bench"
MANIFEST = ROOT / "data/r7_bench/manifest.json"
SUBSETS = ROOT / "data/r7_bench/DEV_SUBSETS.json"
HOLDOUT_PRIOR = ROOT / "models/r7/layout_prior_devholdout.pkl"

HARNESS = "engine_gate/1"
ARMS = ("rules", "prior", "oracle", "oracle_pin")
TIERS = ("simple", "medium", "complex")
TERMS = ("tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1")
KEY_TERMS = ("label_f1", "port_side", "orient_inv")
TIME_LIMIT, SEED, TAU = 5.0, 0, 0.7
# fields that may differ between two runs of the same code (wall clock); everything else must be identical
VOLATILE = ("time", "place_solve_time")

TYPE_TOL = 0.02          # a circuit type may lose at most this much mean DF-X_all
REVIEW_TOL = -0.05       # a pair below this DF-X delta is rendered next to the official drawing and explained
NOISE = 0.03             # non-targeted arms: bends / crossings may rise by at most 3 %
AREA_RISE = 0.10         # before compaction: area per device may rise by at most 10 % in any tier
HIDE_X, HIDE_B, HIDE_BR = 3, 5, 0.20   # hidden rises: crossings +3, or bends +5 and +20 %, on a pair whose DF-X rose
TIE = 1e-9
BOOT_N, BOOT_SEED = 2000, 0


# ============================================================================ environment (run only)
def _pin_environment() -> dict:
    """One BLAS/OpenMP thread, one deterministic CP-SAT worker, no ablation switches. Called before n2s / numpy are
    imported (the thread variables are read at import)."""
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[v] = "1"
    os.environ["N2S_CPSAT_WORKERS"] = "1"
    os.environ["N2S_CPSAT_DET"] = "1"
    cleared = {k: os.environ.pop(k) for k in ("N2S_ABL", "N2S_DROP") if k in os.environ}
    src = str(ROOT / "src")
    if sys.path[0] != src:
        sys.path.insert(0, src)
    return cleared


def _git(*args) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def code_tree() -> str | None:
    """Hash of HEAD's tree under the provenance code paths: two commits that differ only outside them (e.g. a log
    or a spec) share it, so a baseline stays valid across documentation commits."""
    from n2s.provenance import CODE_PATHS
    t = _git("ls-tree", "-r", "HEAD", "--", *CODE_PATHS)
    return hashlib.sha256(t.encode()).hexdigest()[:16] if t is not None else None


# ============================================================================ pairs
def manifest() -> dict:
    return {p["id"]: p for p in json.loads(MANIFEST.read_text())["pairs"]}


def resolve_pairs(spec: str, man: dict | None = None) -> tuple[str, list]:
    """(name, ids) of a DEV_SUBSETS name or a file of ids (whitespace separated or a JSON list). Dev split only."""
    man = man if man is not None else manifest()
    subsets = json.loads(SUBSETS.read_text())
    if spec in subsets and isinstance(subsets[spec], list):
        name, ids = spec, list(subsets[spec])
    else:
        p = Path(spec)
        txt = p.read_text()
        ids = json.loads(txt) if txt.lstrip().startswith("[") else txt.split()
        name = str(p)
    bad = [i for i in ids if i not in man or man[i].get("split") != "dev"]
    if bad:
        raise SystemExit(f"refused: pairs outside the dev split or unknown: {bad[:10]} (the gate runs on dev only)")
    if len(set(ids)) != len(ids):
        raise SystemExit("refused: duplicate pair ids")
    return name, sorted(ids)


# ============================================================================ measurement
def ink_size(dr) -> float:
    s = [max(b[2] - b[0], b[3] - b[1]) for b in (d.bbox for d in dr.devices.values()) if b]
    return statistics.median(s) if s else 60.0


def geo(dr) -> dict:
    """Area per device (ink box / s^2 / devices) and wire per device (Manhattan length / s / devices)."""
    x0, y0, x1, y1 = dr.bounds()
    s = ink_size(dr)
    n = max(1, len(dr.devices))
    wl = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for w in dr.wires for a, b in zip(w.pts, w.pts[1:]))
    return {"area_s2_dev": (x1 - x0) * (y1 - y0) / (s * s) / n, "wire_s_dev": wl / s / n, "s": s}


def measure(dr, ref) -> dict:
    from n2s import fidelity as F

    ident = {n: n for n in dr.devices if n in ref.devices}
    sc = F.score(dr, ref, ident) if ident else {}
    out = {"DF_X": sc.get("DF_X"), "terms": {k: sc.get(k) for k in TERMS},
           "n_common": sc.get("n_common"), "coverage": sc.get("coverage"),
           "bends": sc.get("bends_cand"), "crossings": sc.get("crossings_cand"),
           "bends_ref": sc.get("bends_ref"), "crossings_ref": sc.get("crossings_ref"),
           "labels": sum(lb.kind == "net" for lb in dr.labels),
           "labels_ref": sum(lb.kind == "net" for lb in ref.labels)}
    out.update(geo(dr))
    g = geo(ref)
    out["ref_area_s2_dev"], out["ref_wire_s_dev"] = g["area_s2_dev"], g["wire_s_dev"]
    return out


def df_all(r) -> float:
    """DF-X counted over every pair: a pair the engine ladder could not draw exactly (or a run error) counts 0."""
    v = (r or {}).get("DF_X")
    ok = bool((r or {}).get("exact")) and not (r or {}).get("error")
    return float(v) if ok and isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


_PRIOR: dict = {}
_MAKE_PLAN = None


def _make_plan():
    global _MAKE_PLAN
    if _MAKE_PLAN is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("_run7_for_gate", ROOT / "scripts/r7/run7.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MAKE_PLAN = mod.make_plan
    return _MAKE_PLAN


def _prior(path):
    if path not in _PRIOR:
        from n2s.prior import LayoutPrior
        _PRIOR[path] = LayoutPrior.load(path)
    return _PRIOR[path]


def run_one(job: dict) -> tuple[dict, str | None]:
    """(record, drawing json) of one (pair, arm)."""
    pid, arm = job["pair"], job["arm"]
    man = job["man"]
    rec = {"pair": pid, "arm": arm, "tier": man.get("complexity"), "type": man.get("type"),
           "n_dev": man.get("n_dev"), "hierarchical": man.get("hierarchical"), "harness": HARNESS,
           "code_version": job["code_version"]}
    t0 = time.time()
    dj = None
    try:
        import n2s.engine7 as E
        from n2s.bench7 import load_design
        from n2s.drawing import Drawing
        from n2s.recognize import recognize

        deck = (BENCH / pid / "input.sp").read_text()
        ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
        c = load_design(deck, pid, flatten=False)
        st = recognize(c)
        prior = _prior(job["prior"]) if arm == "prior" else None
        plan = _make_plan()(arm, c, ref, st, prior, job["tau"])
        rec["plan_size"] = {k: len(x) for k, x in plan.items() if hasattr(x, "__len__")}
        r = E.realize_plan(c, plan, time_limit=job["time_limit"], seed=job["seed"], st=st)
        pl = r.placement
        rec.update({"exact": bool(r.exact), "rung": r.rung,
                    "label_rollbacks": list(r.info.get("label_rollbacks") or []),
                    "port_labelled": list(r.info.get("port_labelled") or []),
                    "route_failed": list(r.info.get("route_failed") or []),
                    "pinned": r.info.get("pinned"),
                    # the engine's port record (readability step s4; absent before it): requested sides drawn at the
                    # pin (unmet), ports re-hung after a failed route, glyphs at a label stub, pins joined by name
                    "ports": {k: v for k, v in (r.info.get("ports") or {}).items()
                              if k in ("unmet", "rehung", "at_label", "side_tail_off", "by_name", "stubbed")} or None,
                    "pin_refused": "pin_refused" in r.info, "pin_relaxed": "pin_relaxed" in r.info,
                    # the rails beside those named as such (readability step s7; absent before it): the plan's
                    # `rails`, or the supply-like detector's for a plan without rows / cols
                    "rails": {k: v for k, v in (r.info.get("rails") or {}).items() if k in ("mode", "supply",
                                                                                             "ground")} or None})
        n_r, n_c = getattr(pl, "n_rows", 0) or 0, getattr(pl, "n_cols", 0) or 0
        rec.update({"n_rows": n_r or None, "n_cols": n_c or None,
                    "occupancy": (len(pl.row) / (n_r * n_c)) if (pl is not None and n_r and n_c) else None,
                    "n_islands": getattr(pl, "n_islands", 1) if pl is not None else None,
                    "place_status": getattr(pl, "status", None), "place_objective": getattr(pl, "objective", None),
                    "place_solve_time": round(getattr(pl, "solve_time", 0.0) or 0.0, 2)})
        # CP-SAT stops at its deterministic time budget; the wall-clock cap (12 x time_limit, place.py) is only a
        # safety net - a placement that reached it may not be reproducible (a loaded machine)
        rec["place_wall_capped"] = bool(rec["place_solve_time"] >= 0.9 * 12 * job["time_limit"])
        rec.update(measure(r.drawing, ref))
        dj = r.drawing.to_json()
        rec["drawing_sha"] = hashlib.sha256(dj.encode()).hexdigest()[:16]
    except Exception as e:  # noqa: BLE001
        rec["exact"] = False
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1500:]
    rec["DF_X_all"] = df_all(rec)
    rec["time"] = round(time.time() - t0, 2)
    return rec, dj


def _sorted_rewrite(path: Path) -> list:
    rows = {}
    for line in path.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["pair"]] = r
    out = [rows[p] for p in sorted(rows)]
    path.write_text("".join(json.dumps(r, sort_keys=True, default=str) + "\n" for r in out))
    return out


def cmd_run(a) -> int:
    cleared = _pin_environment()
    import n2s
    assert Path(n2s.__file__).resolve().is_relative_to((ROOT / "src").resolve()), n2s.__file__
    from n2s.provenance import code_version, file_sha

    man = manifest()
    pair_set, ids = resolve_pairs(a.pairs, man)
    arms = [x for x in a.arms.split(",") if x]
    bad = [x for x in arms if x not in ARMS]
    if bad:
        raise SystemExit(f"unknown arms {bad} (known: {', '.join(ARMS)})")
    prior = str(Path(a.prior).resolve()) if a.prior else str(HOLDOUT_PRIOR)
    out = Path(a.out).resolve()
    (out / "dr").mkdir(parents=True, exist_ok=True)
    cv = code_version()
    meta = {"harness": HARNESS, "code_version": cv["code_version"], "git_commit": cv["git_commit"],
            "dirty": cv["dirty"], "code_tree": code_tree(), "pair_set": pair_set, "pairs": ids,
            "time_limit": a.time_limit, "seed": a.seed, "tau": a.tau,
            "prior_file": os.path.relpath(prior, ROOT), "prior_sha": file_sha(prior),
            "env": {"N2S_CPSAT_WORKERS": "1", "N2S_CPSAT_DET": "1", "threads": 1, "cleared": sorted(cleared)},
            "python": sys.version.split()[0], "ortools": _ortools_version(), "jobs": a.jobs}
    mp_ = out / "meta.json"
    if mp_.exists():
        old = json.loads(mp_.read_text())
        same = ("harness", "code_version", "code_tree", "pairs", "time_limit", "seed", "tau", "prior_sha")
        diff = [k for k in same if old.get(k) != meta.get(k)]
        if diff:
            raise SystemExit(f"refused: {out} holds a run with other {diff}; use a new --out")
        meta["arms"] = sorted(set(old.get("arms") or []) | set(arms))
        meta["started"] = old.get("started")
    else:
        meta["arms"] = sorted(arms)
        meta["started"] = time.strftime("%Y-%m-%d %H:%M:%S")
    todo = []
    for arm in arms:
        log = out / f"{arm}.jsonl"
        done = set()
        if log.exists():
            if not (a.resume or a.overwrite):
                raise SystemExit(f"refused: {log} exists (pass --resume to continue or --overwrite to redo)")
            if a.overwrite:
                log.unlink()
                for p in ids:                    # not a glob: "oracle_*" would also match oracle_pin's drawings
                    (out / "dr" / f"{arm}_{p}.json").unlink(missing_ok=True)
            else:
                done = {json.loads(x)["pair"] for x in log.read_text().splitlines() if x.strip()}
        todo += [{"pair": p, "arm": arm, "man": man[p], "code_version": cv["code_version"], "prior": prior,
                  "tau": a.tau, "time_limit": a.time_limit, "seed": a.seed} for p in ids if p not in done]
    mp_.write_text(json.dumps(meta, indent=1))
    print(f"{len(todo)} runs ({', '.join(arms)} x {len(ids)} pairs of {pair_set}) -> {out}  [{cv['code_version']}]",
          flush=True)
    fhs = {arm: (out / f"{arm}.jsonl").open("a") for arm in arms}
    t0 = time.time()

    def take(k, rec, dj):
        if dj is not None:
            (out / "dr" / f"{rec['arm']}_{rec['pair']}.json").write_text(dj)
        fh = fhs[rec["arm"]]
        fh.write(json.dumps(rec, sort_keys=True, default=str) + "\n")
        fh.flush()
        if a.verbose or k % 10 == 0 or k == len(todo):
            print(f"  {k}/{len(todo)} {rec['arm']:10s} {rec['pair']:28s} exact={rec.get('exact')} "
                  f"rung={rec.get('rung')} DF={rec.get('DF_X_all'):.3f} b={rec.get('bends')} x={rec.get('crossings')}"
                  f" {rec['time']}s  [{time.time() - t0:.0f}s]" + (f" ERROR {rec['error']}" if rec.get("error") else ""),
                  flush=True)
    try:
        if a.jobs <= 1:
            for k, job in enumerate(todo, 1):
                take(k, *run_one(job))
        else:
            import multiprocessing as mp
            with mp.get_context("fork").Pool(min(a.jobs, 3), maxtasksperchild=20) as pool:
                for k, (rec, dj) in enumerate(pool.imap_unordered(run_one, todo), 1):
                    take(k, rec, dj)
    finally:
        for fh in fhs.values():
            fh.close()
    n_err = 0
    for arm in arms:
        rows = _sorted_rewrite(out / f"{arm}.jsonl")
        n_err += sum(1 for r in rows if r.get("error"))
    meta["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    meta["wall_s"] = round(time.time() - t0, 1)
    mp_.write_text(json.dumps(meta, indent=1))
    print(f"done in {time.time() - t0:.0f}s; errors: {n_err}")
    return 1 if n_err else 0


def _ortools_version():
    try:
        from importlib.metadata import version
        return version("ortools")
    except Exception:  # noqa: BLE001
        return None


# ============================================================================ compare
def load_run(d) -> tuple[dict, dict]:
    """(meta, {arm: {pair: record}}) of a run dir."""
    d = Path(d)
    meta = json.loads((d / "meta.json").read_text()) if (d / "meta.json").exists() else {}
    data = {}
    for f in sorted(d.glob("*.jsonl")):
        rows = {}
        for line in f.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["pair"]] = r
        data[f.stem] = rows
    return meta, data


def fmean(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not (isinstance(x, float) and math.isnan(x))]
    return statistics.mean(xs) if xs else None


def boot_ci(diffs, n=BOOT_N, seed=BOOT_SEED):
    """Paired bootstrap 95% CI of the mean difference (as scripts/r7/analyze7.py boot_ci)."""
    if len(diffs) < 3:
        return (None, None)
    rng = random.Random(seed)
    ms = sorted(statistics.mean(rng.choice(diffs) for _ in diffs) for _ in range(n))
    return (ms[int(0.025 * n)], ms[int(0.975 * n) - 1])


def _num(r, k):
    v = (r or {}).get(k)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def group_stats(a: dict, b: dict, ps: list) -> dict:
    """Paired statistics of NEW `b` against BASE `a` over the pairs `ps`."""
    d = [df_all(b[p]) - df_all(a[p]) for p in ps]
    lo, hi = boot_ci(d)
    out = {"n": len(ps), "exact_base": sum(bool(a[p].get("exact")) for p in ps),
           "exact_new": sum(bool(b[p].get("exact")) for p in ps),
           "df_base": fmean([df_all(a[p]) for p in ps]), "df_new": fmean([df_all(b[p]) for p in ps]),
           "d_mean": fmean(d), "ci_lo": lo, "ci_hi": hi,
           "wins": sum(x > TIE for x in d), "ties": sum(abs(x) <= TIE for x in d), "losses": sum(x < -TIE for x in d)}
    for k in ("bends", "crossings", "area_s2_dev", "wire_s_dev", "labels"):
        q = [p for p in ps if _num(a[p], k) is not None and _num(b[p], k) is not None]
        out[f"{k}_base"] = fmean([a[p][k] for p in q])
        out[f"{k}_new"] = fmean([b[p][k] for p in q])
    # label instances against the official drawing's count (review fix): official mean and mean |labels - official|
    q = [p for p in ps if None not in (_num(a[p], "labels"), _num(b[p], "labels"), _num(b[p], "labels_ref"))]
    out["labels_ref"] = fmean([b[p]["labels_ref"] for p in q])
    out["labels_dev_base"] = fmean([abs(a[p]["labels"] - b[p]["labels_ref"]) for p in q])
    out["labels_dev_new"] = fmean([abs(b[p]["labels"] - b[p]["labels_ref"]) for p in q])
    out["area_ref"] = fmean([_num(b[p], "ref_area_s2_dev") for p in ps])
    return out


def _rel_ok(base, new, kind: str, tol: float) -> bool:
    """kind 'fall': new < base; 'rise': new <= base * (1 + tol)."""
    if base is None or new is None:
        return True
    if kind == "fall":
        return new < base - TIE
    return new <= base * (1.0 + tol) + TIE


def compare_arm(a: dict, b: dict, targeted: bool, area_rule: str) -> dict:
    pa, pb = set(a), set(b)
    ps = sorted(pa & pb)
    res = {"n": len(ps), "pairs_only_base": sorted(pa - pb), "pairs_only_new": sorted(pb - pa), "targeted": targeted}
    if not ps:
        res["checks"] = {"pairs": {"pass": False, "why": "no common pairs"}}
        res["pass"] = False
        return res
    res["errors_new"] = sorted(p for p in ps if b[p].get("error"))
    res["exact"] = {"base": sum(bool(a[p].get("exact")) for p in ps), "new": sum(bool(b[p].get("exact")) for p in ps),
                    "n": len(ps), "lost": [p for p in ps if a[p].get("exact") and not b[p].get("exact")],
                    "gained": [p for p in ps if b[p].get("exact") and not a[p].get("exact")],
                    "not_exact_new": [p for p in ps if not b[p].get("exact")]}
    res["rung_changes"] = [{"pair": p, "base": a[p].get("rung"), "new": b[p].get("rung")} for p in ps
                           if a[p].get("rung") != b[p].get("rung")]
    res["rungs_new"] = dict(sorted(_count(b[p].get("rung") for p in ps).items(), key=lambda kv: str(kv[0])))
    for k in ("label_rollbacks", "port_labelled"):
        res[k] = {"base": sum(len(a[p].get(k) or []) for p in ps), "new": sum(len(b[p].get(k) or []) for p in ps),
                  "pairs_new": sum(1 for p in ps if b[p].get(k))}
    res["drawings_changed"] = sum(1 for p in ps if a[p].get("drawing_sha") != b[p].get("drawing_sha"))
    res["overall"] = group_stats(a, b, ps)
    res["tiers"] = {}
    for t in TIERS:
        q = [p for p in ps if b[p].get("tier") == t]
        if q:
            res["tiers"][t] = group_stats(a, b, q)
    by = defaultdict(list)
    for p in ps:
        by[b[p].get("type") or "?"].append(p)
    res["types"] = {t: {"n": len(q), "df_base": fmean([df_all(a[p]) for p in q]),
                        "df_new": fmean([df_all(b[p]) for p in q]),
                        "delta": fmean([df_all(b[p]) - df_all(a[p]) for p in q])}
                    for t, q in sorted(by.items())}
    res["terms"] = {}
    for k in TERMS:
        q = [p for p in ps if (a[p].get("terms") or {}).get(k) is not None and (b[p].get("terms") or {}).get(k)
             is not None]
        va, vb = [a[p]["terms"][k] for p in q], [b[p]["terms"][k] for p in q]
        res["terms"][k] = {"n": len(q), "base": fmean(va), "new": fmean(vb),
                           "delta": fmean([y - x for x, y in zip(va, vb)])}
    deltas = sorted(((df_all(b[p]) - df_all(a[p]), p) for p in ps), key=lambda t: (t[0], t[1]))
    res["worst_pairs"] = [{"pair": p, "delta": dv, "base": df_all(a[p]), "new": df_all(b[p]),
                           "tier": b[p].get("tier"), "type": b[p].get("type")} for dv, p in deltas[:5]]
    res["best_pairs"] = [{"pair": p, "delta": dv, "tier": b[p].get("tier"), "type": b[p].get("type")}
                         for dv, p in deltas[::-1][:3]]
    res["review_pairs"] = [p for dv, p in deltas if dv < REVIEW_TOL - TIE]
    res["hidden_rises"] = hidden_rises(a, b, ps)

    # ------------------------------------------------------------------ gate checks
    checks = {}
    checks["pairs"] = {"pass": not res["pairs_only_base"] and not res["pairs_only_new"]}
    checks["exact"] = {"pass": res["exact"]["new"] == len(ps) and not res["errors_new"],
                       "new": res["exact"]["new"], "n": len(ps)}
    bad_types = {t: v["delta"] for t, v in res["types"].items() if v["delta"] < -TYPE_TOL - TIE}
    checks["types"] = {"pass": not bad_types, "failing": bad_types, "tol": TYPE_TOL}
    groups = {"overall": res["overall"], **({"complex": res["tiers"]["complex"]} if "complex" in res["tiers"] else {})}
    for k in ("bends", "crossings"):
        kind = "fall" if targeted else "rise"
        det = {g: {"base": s[f"{k}_base"], "new": s[f"{k}_new"],
                   "ok": _rel_ok(s[f"{k}_base"], s[f"{k}_new"], kind, NOISE)} for g, s in groups.items()}
        checks[k] = {"pass": all(v["ok"] for v in det.values()),
                     "rule": "falls" if targeted else f"rises at most {NOISE:.0%}", "groups": det}
    agroups = {"overall": res["overall"], **res["tiers"]}
    kind, tol = {"rise10": ("rise", AREA_RISE), "fall": ("fall", 0.0), "noise": ("rise", NOISE)}[area_rule]
    det = {}
    for g, s in agroups.items():
        k_ = kind
        # review fix: once a group's base drawings are denser than the official ones, "fall" is capped at "no rise"
        if kind == "fall" and s.get("area_ref") is not None and s["area_s2_dev_base"] is not None and \
                s["area_s2_dev_base"] <= s["area_ref"]:
            k_ = "rise"
        det[g] = {"base": s["area_s2_dev_base"], "new": s["area_s2_dev_new"], "official": s.get("area_ref"),
                  "rule": "fall" if k_ == "fall" else ("no rise" if kind == "fall" else f"rise <= {tol:.0%}"),
                  "ok": _rel_ok(s["area_s2_dev_base"], s["area_s2_dev_new"], k_, tol)}
    checks["area"] = {"pass": all(v["ok"] for v in det.values()), "rule": area_rule, "groups": det}
    det = {g: {"base": s["labels_dev_base"], "new": s["labels_dev_new"], "official": s["labels_ref"],
               "labels_base": s["labels_base"], "labels_new": s["labels_new"],
               "ok": _rel_ok(s["labels_dev_base"], s["labels_dev_new"], "rise", NOISE)} for g, s in groups.items()}
    checks["labels"] = {"pass": all(v["ok"] for v in det.values()),
                        "rule": f"mean |labels - official| rises at most {NOISE:.0%}", "groups": det}
    res["checks"] = checks
    res["pass"] = all(c["pass"] for c in checks.values())
    return res


def hidden_rises(a: dict, b: dict, ps: list) -> list:
    """Pairs whose DF-X_all rose while their wiring got worse (review fix): crossings +HIDE_X or more, or bends +HIDE_B
    or more and +HIDE_BR of the base; listed for visual review next to the official drawing."""
    out = []
    for p in ps:
        dd = df_all(b[p]) - df_all(a[p])
        xa, xb, ba, bb = (_num(a[p], "crossings"), _num(b[p], "crossings"), _num(a[p], "bends"), _num(b[p], "bends"))
        if dd <= TIE or None in (xa, xb, ba, bb):
            continue
        if xb - xa >= HIDE_X or (bb - ba >= HIDE_B and bb >= ba * (1 + HIDE_BR)):
            out.append({"pair": p, "df": round(dd, 3), "crossings": [xa, xb], "bends": [ba, bb],
                        "labels": [a[p].get("labels"), b[p].get("labels")], "official_labels": b[p].get("labels_ref"),
                        "rollbacks": [a[p].get("label_rollbacks") or [], b[p].get("label_rollbacks") or []],
                        "tier": b[p].get("tier")})
    return out


def _count(xs):
    out = defaultdict(int)
    for x in xs:
        out[x] += 1
    return dict(out)


def harness_problems(ma: dict, mb: dict) -> list:
    """Reasons two runs must not be compared (same harness, same parameters, same prior, same pairs)."""
    out = []
    for k in ("harness", "time_limit", "seed", "tau", "prior_sha", "pairs"):
        if ma.get(k) != mb.get(k):
            out.append(f"{k} differs: {str(ma.get(k))[:80]} vs {str(mb.get(k))[:80]}")
    for tag, m in (("base", ma), ("new", mb)):
        if m.get("dirty"):
            out.append(f"{tag} run is from an uncommitted state ({m.get('code_version')})")
    return out


def compare(base, new, arms=None, targets=None, area_rule: str = "rise10", split: str | None = None) -> dict:
    """Paired comparison and gate verdict of run NEW against BASE (module doc). `split` (a DEV_SUBSETS name or a file of
    pair ids): the pairs in it and the others are compared on their own as well (res["split"]); the others' checks are
    binding."""
    ma, da = load_run(base)
    mb, db = load_run(new)
    arms = [x for x in (arms or ARMS) if x in da or x in db]
    targets = list(arms) if targets is None else [t for t in targets if t]
    out = {"base": str(base), "new": str(new),
           "base_meta": {k: ma.get(k) for k in ("code_version", "git_commit", "dirty", "code_tree", "pair_set",
                                                "prior_file", "prior_sha")},
           "new_meta": {k: mb.get(k) for k in ("code_version", "git_commit", "dirty", "code_tree", "pair_set",
                                               "prior_file", "prior_sha")},
           "params": {"targets": targets, "area_rule": area_rule, "type_tol": TYPE_TOL, "review_tol": REVIEW_TOL,
                      "noise": NOISE, "area_rise": AREA_RISE, "boot": [BOOT_N, BOOT_SEED]},
           "harness_problems": harness_problems(ma, mb), "arms": {}}
    for arm in arms:
        out["arms"][arm] = compare_arm(da.get(arm, {}), db.get(arm, {}), arm in targets, area_rule)
    if split:
        name, sub = resolve_pairs(split)
        sub = set(sub)
        out["split"] = {"subset": name, "parts": {}}
        for part, keep in ((name, lambda p_: p_ in sub), ("others", lambda p_: p_ not in sub)):
            out["split"]["parts"][part] = {
                arm: compare_arm({p_: r_ for p_, r_ in da.get(arm, {}).items() if keep(p_)},
                                 {p_: r_ for p_, r_ in db.get(arm, {}).items() if keep(p_)}, arm in targets, area_rule)
                for arm in arms}
        out["params"]["split"] = name
    hard = [p for p in out["harness_problems"] if "uncommitted" not in p]
    failed = [f"{arm}:{k}" for arm, r in out["arms"].items() for k, c in r["checks"].items() if not c["pass"]]
    if split:                              # the pairs outside the subset are binding (review fix)
        failed += [f"others:{arm}:{k}" for arm, r in out["split"]["parts"]["others"].items()
                   for k, c in r["checks"].items() if not c["pass"] and r.get("n")]
    failed += [f"harness:{p}" for p in hard]
    out["verdict"] = {"pass": not failed, "failed": failed,
                      "review_required": {arm: r.get("review_pairs", []) for arm, r in out["arms"].items()
                                          if r.get("review_pairs")},
                      "hidden_rises": {arm: [h["pair"] for h in r.get("hidden_rises", [])]
                                       for arm, r in out["arms"].items() if r.get("hidden_rises")},
                      "warnings": [p for p in out["harness_problems"] if "uncommitted" in p]}
    return out


def _f(v, k=3, sign=False):
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:+.{k}f}" if sign else f"{v:.{k}f}"
    return str(v)


def _pct(base, new):
    if base in (None, 0) or new is None:
        return ""
    return f" ({(new - base) / base:+.0%})"


def compare_markdown(res: dict) -> str:
    L = [f"# Engine gate: `{res['new']}` vs `{res['base']}`", "",
         f"- base: {res['base_meta'].get('code_version')} ({res['base_meta'].get('pair_set')}); "
         f"new: {res['new_meta'].get('code_version')}; prior {res['new_meta'].get('prior_file')}",
         f"- targets (bends/crossings must fall): {', '.join(res['params']['targets']) or 'none'}; "
         f"area rule: {res['params']['area_rule']}",
         f"- **verdict: {'PASS' if res['verdict']['pass'] else 'FAIL'}**"
         + (f" — failed: {', '.join(res['verdict']['failed'])}" if res["verdict"]["failed"] else "")]
    for w in res["verdict"]["warnings"] + [p for p in res["harness_problems"] if "uncommitted" not in p]:
        L.append(f"- warning: {w}")
    if res["verdict"].get("hidden_rises"):
        L.append(f"- DF-X rose but the wiring got worse (crossings +{HIDE_X}, or bends +{HIDE_B} and "
                 f"+{HIDE_BR:.0%}; review): " + "; ".join(f"{a}: {', '.join(ps)}" for a, ps in
                                                           res["verdict"]["hidden_rises"].items()))
    if res["verdict"]["review_required"]:
        L.append("- visual review required (pairs below "
                 f"{REVIEW_TOL:+.2f} DF-X): " + "; ".join(f"{a}: {', '.join(ps)}" for a, ps in
                                                           res["verdict"]["review_required"].items()))
    for arm, r in res["arms"].items():
        L += ["", f"## {arm}{' (targeted)' if r.get('targeted') else ''}: "
                  f"{'pass' if r['pass'] else 'FAIL ' + ', '.join(k for k, c in r['checks'].items() if not c['pass'])}"]
        if "overall" not in r:
            L.append("no common pairs")
            continue
        L += ["", "| group | n | exact | DF-X_all base → new | Δ [95% CI] | W/T/L | bends | crossings | area/dev |"
                  " wire/dev | labels (official) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for g, s in [("overall", r["overall"])] + list(r["tiers"].items()):
            L.append(f"| {g} | {s['n']} | {s['exact_new']}/{s['n']} | {_f(s['df_base'])} → {_f(s['df_new'])} | "
                     f"{_f(s['d_mean'], sign=True)} [{_f(s['ci_lo'], sign=True)}, {_f(s['ci_hi'], sign=True)}] | "
                     f"{s['wins']}/{s['ties']}/{s['losses']} | "
                     f"{_f(s['bends_base'], 1)} → {_f(s['bends_new'], 1)}{_pct(s['bends_base'], s['bends_new'])} | "
                     f"{_f(s['crossings_base'], 1)} → {_f(s['crossings_new'], 1)}"
                     f"{_pct(s['crossings_base'], s['crossings_new'])} | "
                     f"{_f(s['area_s2_dev_base'], 1)} → {_f(s['area_s2_dev_new'], 1)}"
                     f"{_pct(s['area_s2_dev_base'], s['area_s2_dev_new'])} | "
                     f"{_f(s['wire_s_dev_base'], 2)} → {_f(s['wire_s_dev_new'], 2)} | "
                     f"{_f(s['labels_base'], 1)} → {_f(s['labels_new'], 1)} ({_f(s.get('labels_ref'), 1)}) |")
        tt = r["terms"]
        L.append("")
        L.append("- terms: " + ", ".join(f"{k} {_f(tt[k]['base'])} → {_f(tt[k]['new'])} "
                                         f"({_f(tt[k]['delta'], sign=True)})" for k in KEY_TERMS)
                 + "; others: " + ", ".join(f"{k} {_f(tt[k]['delta'], sign=True)}" for k in TERMS
                                             if k not in KEY_TERMS))
        L.append("- types (mean Δ DF-X_all): " + ", ".join(
            f"{t} {_f(v['delta'], sign=True)} (n{v['n']})" for t, v in r["types"].items()))
        L.append("- worst pairs: " + ", ".join(f"{w['pair']} {_f(w['delta'], sign=True)}" for w in r["worst_pairs"]))
        ex = r["exact"]
        L.append(f"- exact {ex['base']} → {ex['new']} of {ex['n']}"
                 + (f"; lost {', '.join(ex['lost'])}" if ex["lost"] else "")
                 + (f"; errors {', '.join(r['errors_new'])}" if r["errors_new"] else "")
                 + f"; rungs (new) {r['rungs_new']}; rung changes: "
                 + (", ".join(f"{c['pair']} {c['base']}→{c['new']}" for c in r["rung_changes"]) or "none"))
        L.append(f"- label rollbacks {r['label_rollbacks']['base']} → {r['label_rollbacks']['new']} nets; "
                 f"ports joined by name {r['port_labelled']['base']} → {r['port_labelled']['new']}; "
                 f"drawings changed {r['drawings_changed']}/{r['n']}")
        for k in ("bends", "crossings", "area", "labels"):
            c = r["checks"][k]
            L.append(f"- check {k} ({c['rule']}): {'pass' if c['pass'] else 'FAIL'} — " + ", ".join(
                f"{g} {_f(v['base'], 1)}→{_f(v['new'], 1)}{'' if v['ok'] else ' ✗'}" for g, v in c["groups"].items()))
        ct = r["checks"]["types"]
        if not ct["pass"]:
            L.append("- check types: FAIL — " + ", ".join(f"{t} {d:+.3f}" for t, d in ct["failing"].items()))
        for h in r.get("hidden_rises", []):
            L.append(f"- hidden rise {h['pair']} ({h['tier']}): DF-X {h['df']:+.3f}, crossings {h['crossings'][0]} → "
                     f"{h['crossings'][1]}, bends {h['bends'][0]} → {h['bends'][1]}, labels {h['labels'][0]} → "
                     f"{h['labels'][1]} (official {h['official_labels']}), rollbacks {h['rollbacks'][1] or '-'}")
    if res.get("split"):
        L += ["", f"## split: `{res['split']['subset']}` and the other pairs (the others are binding)", "",
              "| part | arm | n | verdict | DF-X_all Δ [95% CI] | W/T/L | bends | crossings | area/dev | labels (official) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for part, arms_ in res["split"]["parts"].items():
            for arm, r in arms_.items():
                if "overall" not in r:
                    continue
                s = r["overall"]
                fails = [k for k, c in r["checks"].items() if not c["pass"]]
                L.append(f"| {part} | {arm} | {s['n']} | {'pass' if not fails else 'FAIL ' + ', '.join(fails)} | "
                         f"{_f(s['d_mean'], sign=True)} [{_f(s['ci_lo'], sign=True)}, {_f(s['ci_hi'], sign=True)}] | "
                         f"{s['wins']}/{s['ties']}/{s['losses']} | "
                         f"{_f(s['bends_base'], 1)} → {_f(s['bends_new'], 1)}{_pct(s['bends_base'], s['bends_new'])} | "
                         f"{_f(s['crossings_base'], 2)} → {_f(s['crossings_new'], 2)}"
                         f"{_pct(s['crossings_base'], s['crossings_new'])} | "
                         f"{_f(s['area_s2_dev_base'], 1)} → {_f(s['area_s2_dev_new'], 1)} | "
                         f"{_f(s['labels_base'], 1)} → {_f(s['labels_new'], 1)} ({_f(s.get('labels_ref'), 1)}) |")
    return "\n".join(L) + "\n"


def cmd_compare(a) -> int:
    arms = [x for x in a.arms.split(",") if x] if a.arms else None
    targets = None if a.targets == "all" else ([] if a.targets == "none" else a.targets.split(","))
    res = compare(a.base, a.new, arms, targets, a.area_rule, a.split or None)
    prefix = Path(a.out) if a.out else Path(a.new) / f"compare_vs_{Path(a.base).resolve().name}"
    prefix.parent.mkdir(parents=True, exist_ok=True)
    md = compare_markdown(res)
    Path(str(prefix) + ".md").write_text(md)
    Path(str(prefix) + ".json").write_text(json.dumps(res, indent=1, default=str))
    print(md)
    print(f"-> {prefix}.md / .json")
    return 0 if res["verdict"]["pass"] else 3


# ============================================================================ table (one run)
def summarise(rows: dict, ps: list) -> dict:
    out = {"n": len(ps), "exact": sum(bool(rows[p].get("exact")) for p in ps),
           "DF_X_all": fmean([df_all(rows[p]) for p in ps])}
    for k in ("bends", "crossings", "area_s2_dev", "wire_s_dev", "labels", "n_islands", "occupancy",
              "bends_ref", "crossings_ref", "ref_area_s2_dev", "ref_wire_s_dev", "labels_ref"):
        out[k] = fmean([_num(rows[p], k) for p in ps])
    for k in TERMS:
        out[k] = fmean([(rows[p].get("terms") or {}).get(k) for p in ps])
    out["rungs"] = dict(sorted(_count(rows[p].get("rung") for p in ps).items(), key=lambda kv: str(kv[0])))
    out["label_rollbacks"] = sum(len(rows[p].get("label_rollbacks") or []) for p in ps)
    out["port_labelled"] = sum(len(rows[p].get("port_labelled") or []) for p in ps)
    out["time"] = fmean([rows[p].get("time") for p in ps])
    return out


def table(d) -> dict:
    meta, data = load_run(d)
    res = {"dir": str(d), "meta": meta, "arms": {}}
    for arm in [x for x in ARMS if x in data] + sorted(x for x in data if x not in ARMS):
        rows = data[arm]
        ps = sorted(rows)
        res["arms"][arm] = {"overall": summarise(rows, ps),
                            "tiers": {t: summarise(rows, [p for p in ps if rows[p].get("tier") == t]) for t in TIERS
                                      if any(rows[p].get("tier") == t for p in ps)}}
    return res


def table_markdown(res: dict) -> str:
    m = res["meta"]
    L = [f"Run `{res['dir']}`: {m.get('code_version')} (tree {m.get('code_tree')}), {m.get('pair_set')} "
         f"({len(m.get('pairs') or [])} pairs), prior {m.get('prior_file')} ({m.get('prior_sha')}), "
         f"time_limit {m.get('time_limit')}, seed {m.get('seed')}", "",
         "| arm | group | n | exact | DF-X_all | bends | crossings | area/dev | wire/dev | labels | islands | "
         "label_f1 | port_side | orient_inv | rungs | rollbacks | ports by name |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    off = None
    for arm, r in res["arms"].items():
        for g, s in [("overall", r["overall"])] + list(r["tiers"].items()):
            L.append(f"| {arm} | {g} | {s['n']} | {s['exact']}/{s['n']} | {_f(s['DF_X_all'])} | {_f(s['bends'], 1)} | "
                     f"{_f(s['crossings'], 1)} | {_f(s['area_s2_dev'], 1)} | {_f(s['wire_s_dev'], 2)} | "
                     f"{_f(s['labels'], 1)} | {_f(s['n_islands'], 1)} | {_f(s['label_f1'])} | {_f(s['port_side'])} | "
                     f"{_f(s['orient_inv'])} | {s['rungs']} | {s['label_rollbacks']} | {s['port_labelled']} |")
        off = off or r
    if off:
        for g, s in [("overall", off["overall"])] + list(off["tiers"].items()):
            L.append(f"| official | {g} | {s['n']} | – | 1.000 | {_f(s['bends_ref'], 1)} | {_f(s['crossings_ref'], 1)} | "
                     f"{_f(s['ref_area_s2_dev'], 1)} | {_f(s['ref_wire_s_dev'], 2)} | {_f(s['labels_ref'], 1)} | – | "
                     "– | – | – | – | – | – |")
    return "\n".join(L) + "\n"


def cmd_table(a) -> int:
    res = table(a.dir)
    md = table_markdown(res)
    Path(a.dir, "table.md").write_text(md)
    Path(a.dir, "table.json").write_text(json.dumps(res, indent=1, default=str))
    print(md)
    return 0


# ============================================================================ ports (readability step s4)
def port_summary(d, arms=None) -> dict:
    """{arm: summary} of the port glyphs of one run's drawings (n2s.portcheck.port_report) and its records."""
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    from n2s.drawing import Drawing
    from n2s.portcheck import TAIL_CAP, port_report

    meta, data = load_run(d)
    out = {}
    for arm in [x for x in (arms or ARMS) if x in data]:
        rows = data[arm]
        acc = {"pairs": 0, "n_signal": 0, "n_rail": 0, "floating_signal": [], "floating_rail": 0,
               "floating_undrawn": 0, "tails_over_cap": [], "max_tail_pitch": 0.0, "max_tail_pair": None,
               "tail_bends": 0, "unmet": None, "cap": TAIL_CAP}
        for pid in sorted(rows):
            f = Path(d) / "dr" / f"{arm}_{pid}.json"
            if not f.exists():
                continue
            r = port_report(Drawing.from_json(f.read_text()))
            acc["pairs"] += 1
            acc["n_signal"] += r["n_signal"]
            acc["n_rail"] += r["n_rail"]
            acc["floating_signal"] += [f"{pid}:{n}" for n in r["floating_signal"]]
            acc["floating_rail"] += len(r["floating_rail"])
            acc["floating_undrawn"] += len(r["floating_undrawn"])
            acc["tails_over_cap"] += [f"{pid}:{n}" for n in r["tails_over_cap"]]
            acc["tail_bends"] += r["tail_bends"]
            if r["max_tail_pitch"] > acc["max_tail_pitch"]:
                acc["max_tail_pitch"], acc["max_tail_pair"] = r["max_tail_pitch"], pid
            pr = rows[pid].get("ports")
            if isinstance(pr, dict):
                acc["unmet"] = (acc["unmet"] or []) + [f"{pid}:{u.get('net')}({u.get('why')})"
                                                       for u in pr.get("unmet") or []]
        out[arm] = acc
    return out


def ports_markdown(base, new, sb: dict | None, sn: dict) -> str:
    L = [f"# Port glyphs: `{new}`" + (f" vs `{base}`" if base else ""), "",
         "| arm | signal ports | floating signal | floating rail | floating, net drawn nowhere | tails > cap | "
         "longest tail (pitch) | tail bends | requested sides unmet |", "|---|---|---|---|---|---|---|---|---|"]

    def cell(k, a):
        n = sn[a][k]
        nv = len(n) if isinstance(n, list) else n
        if sb is None or a not in sb:
            return str(nv)
        o = sb[a][k]
        ov = len(o) if isinstance(o, list) else o
        return f"{ov} → {nv}"
    for a in sn:
        mt = f"{sn[a]['max_tail_pitch']:.2f} ({sn[a]['max_tail_pair']})"
        if sb and a in sb:
            mt = f"{sb[a]['max_tail_pitch']:.2f} → " + mt
        um = sn[a]["unmet"]
        L.append(f"| {a} | {sn[a]['n_signal']} | {cell('floating_signal', a)} | {cell('floating_rail', a)} | "
                 f"{cell('floating_undrawn', a)} | {cell('tails_over_cap', a)} | {mt} | {cell('tail_bends', a)} | "
                 f"{'–' if um is None else len(um)} |")
    for a in sn:
        for k in ("floating_signal", "tails_over_cap", "unmet"):
            if sn[a][k]:
                L.append(f"- {a} {k}: {', '.join(sn[a][k][:40])}")
    fr = {a: sn[a]["floating_rail"] for a in sn if sn[a]["floating_rail"]}
    if fr:                                  # review fix: the rail glyphs are not counted as floating signal ports
        L.append("- open checklist failure (visual check 3, no corner column): rail port glyphs joined by name in a "
                 "column beside the drawing: " + ", ".join(f"{a} {n} in {sn[a]['pairs']} pairs" for a, n in fr.items())
                 + " (the official drawings draw no rail port glyph)")
    return "\n".join(L) + "\n"


def cmd_ports(a) -> int:
    base = a.dirs[0] if len(a.dirs) > 1 else None
    new = a.dirs[-1]
    sb = port_summary(base) if base else None
    sn = port_summary(new)
    md = ports_markdown(base, new, sb, sn)
    out = Path(a.out) if a.out else Path(new) / "ports"
    out.with_suffix(".md").write_text(md)
    out.with_suffix(".json").write_text(json.dumps({"base": sb, "new": sn}, indent=1, default=str))
    print(md)
    bad = any(s["floating_signal"] or s["tails_over_cap"] for s in sn.values())
    return 3 if bad else 0


# ============================================================================ xschem texts (review fix)
def text_summary(d, arms=None, pairs=None) -> tuple:
    """({arm: {pair: text_measures}}, records) of one run's drawings written with the Session's xschem writer
    (scripts/r7/text_overlap.py): wires through device / label texts, text-on-text overlaps between instances, label
    texts over another device's symbol, and the area per device with every text box (area_text) and without
    (area_ink)."""
    import importlib.util
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    spec = importlib.util.spec_from_file_location("_text_overlap_for_gate", ROOT / "scripts/r7/text_overlap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _meta, data = load_run(d)
    arms = [x for x in (arms or ARMS) if x in data]
    return mod.count_gate(d, arms, pairs, measures=True), data


TEXT_KEYS = ("device_hit", "label_hit", "text_text", "label_on_sym")


def text_markdown(base, new, tb, tn, rows) -> str:
    L = [f"# xschem texts: `{new}`" + (f" vs `{base}`" if base else ""), "",
         "Drawings written with the Session's xschem writer (no xschem run); boxes from n2s.textmetrics. Sums over the "
         "pairs; area per device in s^2 (s = median device symbol size), mean over the pairs.", "",
         "| arm | group | n | device texts hit | label texts hit | text on text | label text on a symbol | "
         "area with texts | area without | ratio |", "|---|---|---|---|---|---|---|---|---|---|"]

    def agg(t, ps):
        out = {k: sum(t[p][k] for p in ps) for k in TEXT_KEYS}
        out["area_text"] = fmean([t[p]["area_text"] for p in ps])
        out["area_ink"] = fmean([t[p]["area_ink"] for p in ps])
        return out
    for arm in tn:
        ps = sorted(set(tn[arm]) & (set(tb[arm]) if tb and arm in tb else set(tn[arm])))
        groups = [("overall", ps)] + [(t, [p for p in ps if (rows[arm].get(p) or {}).get("tier") == t]) for t in TIERS]
        for g, q in groups:
            if not q:
                continue
            n_, b_ = agg(tn[arm], q), (agg(tb[arm], q) if tb and arm in tb else None)

            def cell(k, nd=0):
                v = f"{n_[k]:.{nd}f}" if isinstance(n_[k], float) else str(n_[k])
                if b_ is None:
                    return v
                return (f"{b_[k]:.{nd}f}" if isinstance(b_[k], float) else str(b_[k])) + " → " + v
            ratio = (n_["area_text"] / n_["area_ink"]) if n_["area_ink"] else None
            L.append(f"| {arm} | {g} | {len(q)} | {cell('device_hit')} | {cell('label_hit')} | {cell('text_text')} | "
                     f"{cell('label_on_sym')} | {cell('area_text', 2)} | {cell('area_ink', 2)} | {_f(ratio, 2)} |")
    for arm in tn:
        ex = [f"{p}: " + "; ".join(r["text_text_examples"][:2]) for p, r in sorted(tn[arm].items())
              if r["text_text_examples"]]
        if ex:
            L.append(f"- {arm} text on text (examples): " + " | ".join(ex[:8]))
    return "\n".join(L) + "\n"


def cmd_text(a) -> int:
    base = a.dirs[0] if len(a.dirs) > 1 else None
    new = a.dirs[-1]
    tn, rows = text_summary(new)
    tb = text_summary(base)[0] if base else None
    md = text_markdown(base, new, tb, tn, rows)
    out = Path(a.out) if a.out else Path(new) / "texts"
    out.with_suffix(".md").write_text(md)
    out.with_suffix(".json").write_text(json.dumps({"base": tb, "new": tn}, indent=1, default=str))
    print(md)
    return 0


# ============================================================================ determinism
def same(a_dir, b_dir, common: bool = False, ignore=()) -> dict:
    """Two runs of the same pairs: records identical except VOLATILE fields (and `ignore`, e.g. code_version for two
    commits with the same code tree), drawings byte-identical. `common`: only the arms and pairs both runs have (e.g.
    the probe inside a dev_confirm90 run)."""
    skip = set(VOLATILE) | set(ignore)
    _ma, da = load_run(a_dir)
    _mb, db = load_run(b_dir)
    diffs, n = [], 0
    for arm in sorted(set(da) & set(db) if common else set(da) | set(db)):
        ra, rb = da.get(arm, {}), db.get(arm, {})
        for p in sorted(set(ra) & set(rb) if common else set(ra) | set(rb)):
            n += 1
            if p not in ra or p not in rb:
                diffs.append({"arm": arm, "pair": p, "keys": ["<missing>"]})
                continue
            x = {k: v for k, v in ra[p].items() if k not in skip}
            y = {k: v for k, v in rb[p].items() if k not in skip}
            keys = sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))
            fa, fb = Path(a_dir, "dr", f"{arm}_{p}.json"), Path(b_dir, "dr", f"{arm}_{p}.json")
            if (fa.read_bytes() if fa.exists() else None) != (fb.read_bytes() if fb.exists() else None):
                keys.append("<drawing>")
            if keys:
                diffs.append({"arm": arm, "pair": p, "keys": keys})
    return {"n": n, "differ": len(diffs), "diffs": diffs, "volatile": sorted(skip)}


def cmd_same(a) -> int:
    res = same(a.a, a.b, a.common, [k for k in a.ignore.split(",") if k])
    for d in res["diffs"]:
        print(f"DIFF {d['arm']} {d['pair']}: {', '.join(d['keys'])}")
    print(f"{res['n']} records, {res['differ']} differ (ignoring {', '.join(res['volatile'])})")
    return 0 if not res["differ"] else 4


# ============================================================================ render (visual review)
def render_pairs(new, pairs, arm: str, base=None, out=None, scale: float = 1.0) -> list:
    """[base |] new | official side by side per pair (xschem renderer when installed, else the IR renderer):
    OUT/<arm>_<pair>.png (default NEW/png). The drawings are the ones the run kept (DIR/dr)."""
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    from n2s.drawing import Drawing
    from n2s.io.render import render
    from PIL import Image, ImageDraw

    out = Path(out) if out else Path(new) / "png"
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for p in pairs:
        panels = [(f"base {arm}", Path(base) / "dr" / f"{arm}_{p}.json")] if base else []
        panels += [(f"new {arm}" if base else arm, Path(new) / "dr" / f"{arm}_{p}.json"),
                   ("official", BENCH / p / "reference.json")]
        ims = []
        for title, f in panels:
            if not f.exists():
                continue
            tmp = out / f"_{title.replace(' ', '_')}_{p}.png"
            render(Drawing.from_json(f.read_text()), tmp, scale=scale, title=f"{p} {title}")
            im = Image.open(tmp).convert("RGB")
            ImageDraw.Draw(im).text((8, 8), f"{p}  {title}", fill=(200, 0, 0))
            ims.append(im)
            tmp.unlink()
        if not ims:
            continue
        h = max(i.height for i in ims)            # one height: drawings in other units are shown at the same size
        ims = [i if i.height == h else i.resize((max(1, round(i.width * h / i.height)), h)) for i in ims]
        sheet = Image.new("RGB", (sum(i.width for i in ims) + 20 * (len(ims) - 1), h), "white")
        x = 0
        for i in ims:
            sheet.paste(i, (x, 0))
            x += i.width + 20
        dst = out / f"{arm}_{p}.png"
        sheet.save(dst)
        made.append(str(dst))
    return made


def cmd_render(a) -> int:
    pairs = [x for x in a.pairs.split(",") if x]
    if a.review:
        res = json.loads(Path(a.review).read_text())
        pairs += [p for p in (res["verdict"]["review_required"].get(a.arm) or []) if p not in pairs]
    for f in render_pairs(a.dir, pairs, a.arm, a.base or None, a.out or None, a.scale):
        print(f)
    return 0


# ============================================================================ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--arms", default=",".join(ARMS))
    r.add_argument("--pairs", default="dev_probe30", help="dev_probe30 | dev_confirm90 | a file of pair ids")
    r.add_argument("--out", required=True)
    r.add_argument("--jobs", type=int, default=3, help="worker processes (at most 3)")
    r.add_argument("--prior", default="", help="prior file (default: the dev hold-out prior)")
    r.add_argument("--tau", type=float, default=TAU)
    r.add_argument("--time-limit", type=float, default=TIME_LIMIT)
    r.add_argument("--seed", type=int, default=SEED)
    r.add_argument("--resume", action="store_true")
    r.add_argument("--overwrite", action="store_true")
    r.add_argument("-v", "--verbose", action="store_true")
    c = sub.add_parser("compare")
    c.add_argument("base")
    c.add_argument("new")
    c.add_argument("--arms", default="")
    c.add_argument("--targets", default="all", help="arms the change targets (bends / crossings must fall): "
                   "comma list, 'all' (default) or 'none'; the other arms may rise by at most 3%%")
    c.add_argument("--area-rule", choices=("rise10", "fall", "noise"), default="rise10")
    c.add_argument("--out", default="", help="output prefix (default NEW/compare_vs_<base dir name>)")
    c.add_argument("--split", default="", help="a DEV_SUBSETS name or file of pair ids: compare its pairs and the "
                   "others on their own too; the others' checks are binding (e.g. dev_probe30 on a dev_confirm90 run)")
    t = sub.add_parser("table")
    t.add_argument("dir")
    d = sub.add_parser("same", help="determinism: two runs give identical records (but wall time) and drawings")
    d.add_argument("a")
    d.add_argument("b")
    d.add_argument("--common", action="store_true", help="only the arms and pairs both runs have")
    d.add_argument("--ignore", default="", help="further record keys to ignore (e.g. code_version)")
    v = sub.add_parser("render", help="visual review: [base |] new | official side by side")
    v.add_argument("dir")
    v.add_argument("--arm", required=True)
    v.add_argument("--pairs", default="")
    v.add_argument("--review", default="", help="a compare JSON: also render its review pairs of --arm")
    v.add_argument("--base", default="")
    v.add_argument("--out", default="")
    v.add_argument("--scale", type=float, default=1.0)
    x = sub.add_parser("text", help="xschem texts: wires through text, text on text, labels on symbols, area with "
                       "texts ([BASE] NEW)")
    x.add_argument("dirs", nargs="+")
    x.add_argument("--out", default="", help="output prefix (default NEW/texts)")
    q = sub.add_parser("ports", help="port glyphs: floating glyphs, tail lengths, unmet sides ([BASE] NEW)")
    q.add_argument("dirs", nargs="+")
    q.add_argument("--out", default="", help="output prefix (default NEW/ports)")
    a = ap.parse_args(argv)
    return {"run": cmd_run, "compare": cmd_compare, "table": cmd_table, "same": cmd_same,
            "render": cmd_render, "ports": cmd_ports, "text": cmd_text}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
