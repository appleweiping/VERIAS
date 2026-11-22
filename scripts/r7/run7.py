"""Round-7 run harness: one (pair, arm) -> drawing -> xschem -> verify -> fidelity vs the official drawing.

Per pair and arm:
  1. plan from the arm (rules: none; prior: learned relations; oracle: read from the official drawing; LLM arms
     come from n2s.studio drivers), realised by n2s.engine7.realize_plan (exactness ladder; rung recorded);
  2. the drawing is written as an xschem .sch, netlisted by xschem itself, and the netlist is checked against the
     input deck: name-bound comparison (devices, models, parameters, ports; split/merged nets blamed) and anonymous
     isomorphism (auto body rule); the .sch is re-saved by xschem and re-read (round trip);
  3. fidelity to the official drawing (DF-X): name-bound (identity device map) and best over automorphisms;
     compactness; drawcheck findings.
Writes runs/r7/<split>/<arm>/<pair>/{drawing.json, design.sch, record.json} and appends to <arm>.jsonl.

Usage: python scripts/r7/run7.py --split dev --arm rules --limit 200 --jobs 3
Test-split runs are refused unless --i-am-frozen is given (the test set is locked until the freeze).

Provenance and resume (as run_studio.py / run_direct.py / run_eesch.py; merge review finding 10): every record carries
code_version and harness "run7"; a dirty tree is refused unless --allow-dirty (recorded in code_version);
--resume skips a pair only when its last record has this code_version and no error or infra_error, so --resume
brings an arm to the current commit. Prior (merge review finding 5): on dev the prior arm refuses a prior other
than the hold-out prior unless --i-know-prior-leaks (recorded as prior_leak); prior_file is relative to the
repository root.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
# one BLAS/OpenMP thread per worker: the prior's predict_proba took 6-50 s per call on a loaded machine with the
# default thread pool, ~10 ms with one thread (set before numpy / sklearn load)
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

from n2s.benches import BENCH, LOCKED, REFERENCE_FREE, manifest as _manifest, reference  # noqa: E402 - r7, Core40, ALIGN
RUNS = ROOT / "runs/r7"
HARNESS = "run7"
PRIOR_DEV = ROOT / "models/r7/layout_prior_devholdout.pkl"
PRIOR_ARMS = ("prior",)                   # the arms that read the learned prior


def oracle_plan(c, ref) -> dict:
    """Plan read from the official drawing: rows (clustered y) and column order (x rank) as soft targets, plus the
    official label nets. Tests whether the engine can draw the right plan (upper bound for any planner)."""
    from n2s.fidelity import cluster_ranks, pitch

    cen = {n: d.center() for n, d in ref.devices.items() if n in {x.name for x in c.devices}}
    if len(cen) < 2:
        return {}
    p = pitch(cen)
    rows = cluster_ranks({n: y for n, (x, y) in cen.items()}, 0.35 * p)
    cols = cluster_ranks({n: x for n, (x, y) in cen.items()}, 0.35 * p)
    from n2s.drawing import label_nets
    ln = set(ref.meta.get("label_nets") or []) or label_nets(ref)
    return {"rows": {n: int(r) for n, r in rows.items()}, "cols": {n: int(v) for n, v in cols.items()},
            "label_nets": sorted(n for n in ln if not n.lower() in ("0", "gnd", "vss", "vdd"))}


def make_plan(arm: str, c, ref, st, prior=None, tau: float = 0.7) -> dict:
    if arm == "rules":
        return {}
    if arm == "prior":
        return {"relations": prior.relations(c, st, tau=tau)}
    if arm == "oracle":                    # the official drawing's own layout intent (evaluation-only upper bound)
        from n2s.studio.draft import plan_from_drawing
        return plan_from_drawing(ref, c)
    if arm == "oracle_pin":                # the same intent as hard slots (pinned placement): the engine's ceiling
        from n2s.studio.draft import plan_from_drawing
        return plan_from_drawing(ref, c, pin=True)
    raise ValueError(arm)


def resume_done(log: Path, code_version: str) -> set:
    """The pairs --resume skips: the last record of the pair has this code_version and no error or infra_error."""
    last = {}
    if Path(log).exists():
        for line in Path(log).read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                last[r["pair"]] = r
    return {p for p, r in last.items() if r.get("code_version") == code_version and not r.get("error")
            and not r.get("infra_error")}


def prior_leak(split: str, prior_path) -> str | None:
    """Why the prior must not be used on `split` (run_studio.prior_leak): on dev only the hold-out prior."""
    if split == "dev" and Path(prior_path).resolve() != PRIOR_DEV.resolve():
        return (f"on dev the prior must be the hold-out prior {os.path.relpath(PRIOR_DEV, ROOT)}, not "
                f"{os.path.relpath(Path(prior_path).resolve(), ROOT)}: another prior may be fitted on the dev "
                "evaluation pairs (pass --i-know-prior-leaks to run anyway; recorded)")
    return None


class _Native(Exception):
    """An arm whose output is not an xschem file (Weave: LTspice): its record is complete without our xschem gate."""


def weave_record(deck: str, ref, pid: str) -> dict:
    """Weave (arXiv 2607.03835) through its official CLI (round 8; n2s.baselines.weave). Its output is an LTspice .asc
    verified by Weave's own round-trip (MATCH). It is judged as AMSchem and round 2 judge it, on its own geometry:
    deliverable = Weave's MATCH and the geometric check of its drawing (every netlist net joined, no short; wire nets
    taken from the pins they touch, n2s.io.gallery.geometric_connectivity). Fidelity and readability are scored on that
    drawing like every arm's. An LTspice file cannot pass our xschem gate; the exact-geometry transfer onto our
    symbols creates collisions that are not Weave's."""
    from n2s import amschem_metrics as AM
    from n2s import drawcheck as DC
    from n2s import fidelity as F
    from n2s.baselines import weave as W
    from n2s.bench7 import load_design
    from n2s.drawing import from_schematic
    from n2s.io.gallery import geometric_connectivity

    c = load_design(deck, pid, flatten=True)
    sch, info = W.run(c)
    dr = from_schematic(sch, c)
    for w in dr.wires:                              # the .asc's own net names: re-derived from the pins they touch
        w.net = ""
    for lab in dr.labels:
        if lab.kind == "net":
            lab.net = lab.net or ""
    dr, _rep = DC.resolve_nets(dr)
    geo = geometric_connectivity(dr)
    ok = bool(info.get("match")) and not geo["unreachable"] and not geo["shorts"]
    ident = {n: n for n in dr.devices if n in ref.devices} if ref is not None else {}
    out = {"deliverable": ok, "validity_basis": "Weave round-trip MATCH + geometric check (LTspice output)",
           "weave": {"match": info.get("match"), "t_gen": info.get("t_gen"), "stdout": info.get("stdout"),
                     "unreachable": geo["unreachable"], "shorts": geo["shorts"]},
           "df_named": F.score(dr, ref, ident) if ident else None,
           "amschem": AM.scores(dr, ref, deliverable=ok), "compact": F.compactness(dr),
           "compact_ref": F.compactness(ref) if ref is not None else None, "gen_time": info.get("t_gen")}
    return out


def run_one(args):
    pid, arm, split, tl, render, prior_path, tau, *extra = args
    leak = extra[0] if extra else None
    runs = Path(os.environ.get("N2S_RUN7_ROOT") or RUNS)
    out = runs / split / arm / pid
    rec = {"pair": pid, "arm": arm, "split": split, "harness": HARNESS}
    try:
        from n2s.provenance import code_version
        rec.update(code_version())
    except Exception as e:  # noqa: BLE001
        rec["code_version_error"] = f"{type(e).__name__}: {str(e)[:120]}"
    t0 = time.time()
    try:
        import shutil

        from n2s import drawcheck as DC
        from n2s import fidelity as F
        from n2s import amschem_metrics as AM
        from n2s.drawing import Drawing
        from n2s.studio.session import Session

        if out.exists():
            shutil.rmtree(out)
        deck = (BENCH / pid / "input.sp").read_text()
        ref = reference(pid)                        # None on a reference-free benchmark (B3: ALIGN)
        if arm == "weave":
            rec.update(weave_record(deck, ref, pid))
            raise _Native()
        s = Session(deck, out, pid, render=render, time_limit=tl)
        c = s.circuit
        if arm in ("vb_planner", "ac_shelf"):
            from n2s.baselines import ac_shelf, vb_planner
            dr = (vb_planner if arm == "vb_planner" else ac_shelf).draw(c)
            v = s.from_drawing(dr, tag=arm, parent=None, source="baseline")
        elif arm == "elk":                          # generic layered graph drawing (elkjs 0.9.3), our symbols
            from n2s.baselines import elk
            from n2s.drawing import from_schematic
            from n2s.engine7 import ensure_ports
            dr = from_schematic(elk.run(c), c)
            ensure_ports(dr, [p for p in (c.ports or []) if p], legacy=True)   # round-2 completion: fixed baseline
            v = s.from_drawing(dr, tag=arm, parent=None, source="baseline")
        else:
            prior = None
            if arm in ("prior",):
                from n2s.prior import LayoutPrior
                prior = LayoutPrior.load(prior_path)
                from n2s.provenance import file_sha
                rec["prior_file"] = os.path.relpath(Path(prior_path).resolve(), ROOT)
                rec["prior_sha"] = file_sha(prior_path)
                if leak:
                    rec["prior_leak"] = leak
            plan = make_plan(arm, c, ref, s.st, prior, tau)
            rec["plan_size"] = {k: len(x) for k, x in plan.items() if hasattr(x, "__len__")}
            v = s.from_plan(plan, tag=arm)
        rec.update({"rung": v.rung, "deliverable": v.deliverable, "xs_named_ok": v.checks.get("named_ok"),
                    "xs_iso": v.checks.get("iso"), "stable": v.checks.get("stable"),
                    "xs_named_diffs": (v.checks.get("diffs") or [])[:10], "gate_error": v.checks.get("error"),
                    "findings": v.checks.get("findings"), "gate_failed": v.checks.get("gate_failed"),
                    "cells": v.metrics.get("cells"), "couplings_added": v.checks.get("couplings_added"),
                    "sha": v.sha, "t_stage": v.t_stage,
                    "gen_time": v.metrics.get("gen_time"),
                    "pin": {k: x for k, x in (v.metrics.get("pin") or {}).items() if k != "slots"} or None})
        if v.deliverable:
            s.finalize(v.idx)
        if (Path(v.dir) / "drawing.json").exists():
            dr = s.drawing(v.idx)                   # read back from the saved file
            rec["amschem"] = AM.scores(dr, ref, deliverable=bool(v.deliverable))   # AMSchem Eq. 14-16 (round 8)
            rec["compact"] = F.compactness(dr)
            if ref is not None:
                ident = {n: n for n in dr.devices if n in ref.devices}
                rec["df_named"] = F.score(dr, ref, ident) if ident else None
                try:
                    rec["df_best"] = F.best_score(dr, ref)
                except Exception as e:  # noqa: BLE001
                    rec["df_best_error"] = f"{type(e).__name__}: {str(e)[:120]}"
                rec["compact_ref"] = F.compactness(ref)
    except _Native:
        pass
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1500:]
    rec["time"] = round(time.time() - t0, 2)
    out.mkdir(parents=True, exist_ok=True)
    (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--arm", default="rules")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default="")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--time-limit", type=float, default=5.0)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--prior", default="", help="default: the dev-holdout prior on dev, the full-dev prior otherwise "
                    "(EXPERIMENT_PROTOCOL.md, hold-out)")
    ap.add_argument("--tau", type=float, default=0.7)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--i-am-frozen", action="store_true")
    ap.add_argument("--root", default="", help="run root (default runs/r7); gate runs write elsewhere")
    ap.add_argument("--allow-dirty", action="store_true", help="run from a tree that differs from HEAD (recorded)")
    ap.add_argument("--i-know-prior-leaks", action="store_true",
                    help="dev: run the prior arm with a prior other than the hold-out prior (recorded as prior_leak)")
    a = ap.parse_args(argv)
    global RUNS
    if a.root:
        RUNS = Path(a.root).resolve()
        os.environ["N2S_RUN7_ROOT"] = str(RUNS)
    if not a.prior:
        a.prior = str(ROOT / ("models/r7/layout_prior_devholdout.pkl" if a.split == "dev" else
                              "models/r7/layout_prior.pkl"))
    if a.split in LOCKED and not a.i_am_frozen:
        print(f"refused: the {a.split} split is locked until the freeze (pass --i-am-frozen at the frozen tag)")
        return 2
    if a.split in REFERENCE_FREE and a.arm in ("oracle", "oracle_pin"):
        print(f"refused: the {a.arm} arm reads the official drawing, and the {a.split} split has none")
        return 2
    from n2s.provenance import code_version
    code = code_version()
    if code.get("dirty") and not a.allow_dirty:
        print(f"refused: the tree differs from HEAD ({code['code_version']}); commit, or pass --allow-dirty")
        return 2
    leak = prior_leak(a.split, a.prior) if a.arm in PRIOR_ARMS else None
    if leak and not a.i_know_prior_leaks:
        print(f"refused: {leak}")
        return 2
    man = _manifest()
    ids = [r["id"] for r in man["pairs"] if r["split"] == a.split]
    if a.ids:
        want = set(a.ids.split(","))
        ids = [i for i in ids if i in want]
    if a.limit:
        import hashlib
        ids = sorted(ids, key=lambda i: hashlib.sha256(i.encode()).hexdigest())[: a.limit]
    log = RUNS / a.split / f"{a.arm}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    done = resume_done(log, code["code_version"]) if a.resume else set()
    todo = [i for i in ids if i not in done]
    os.environ.setdefault("N2S_CPSAT_WORKERS", "1")
    jobs = [(i, a.arm, a.split, a.time_limit, a.render, a.prior, a.tau, leak) for i in todo]
    with mp.Pool(a.jobs, maxtasksperchild=20) as pool, log.open("a") as fh:
        for k, rec in enumerate(pool.imap_unordered(run_one, jobs), 1):
            fh.write(json.dumps(rec, default=str) + "\n")
            fh.flush()
            if k % 20 == 0:
                print(f"{a.arm} {a.split}: {k}/{len(jobs)}", flush=True)
    print(f"done {len(jobs)} -> {log}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
