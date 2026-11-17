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

BENCH = ROOT / "data/external/r7_bench"
RUNS = ROOT / "runs/r7"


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
    if arm == "oracle":
        return oracle_plan(c, ref)
    raise ValueError(arm)


def run_one(args):
    pid, arm, split, tl, render, prior_path, tau = args
    out = RUNS / split / arm / pid
    out.mkdir(parents=True, exist_ok=True)
    rec = {"pair": pid, "arm": arm, "split": split}
    t0 = time.time()
    try:
        from n2s.bench7 import load_design
        from n2s.drawing import Drawing
        from n2s.engine7 import realize_plan
        from n2s.recognize import recognize

        deck = (BENCH / pid / "input.sp").read_text()
        ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
        c = load_design(deck, pid, flatten=False)
        st = recognize(c)
        prior = None
        if arm == "prior":
            from n2s.prior import LayoutPrior
            prior = LayoutPrior.load(prior_path)
        plan = make_plan(arm, c, ref, st, prior, tau)
        rec["plan_size"] = {k: len(v) for k, v in plan.items()}
        r = realize_plan(c, plan, time_limit=tl, st=st)
        rec.update({"rung": r.rung, "exact_engine": r.exact, "gen_time": round(r.gen_time, 2),
                    "route_failed": r.info.get("route_failed"), "ports_overlaid": r.drawing.meta.get("ports_overlaid")})
        dr = r.drawing
        (out / "drawing.json").write_text(dr.to_json())
        # ---- xschem: write, netlist with xschem, verify against the input deck, round trip
        try:
            from n2s.io import xschem as XS
            from n2s import verify as V
            sch = XS.write_xschem(dr, out / "design.sch", circuit=c)
            drawn = XS.xschem_circuit(sch, ports={m: s_.ports for m, s_ in (c.subckts or {}).items()})
            nr = V.compare_named(c, drawn, labels=dr)
            ir = V.iso(c, drawn)
            rec["xs_named_ok"] = bool(nr.ok)
            rec["xs_named_diffs"] = [str(d)[:200] for d in list(getattr(nr, "diffs", []))[:10]]
            rec["xs_iso"] = ir.exact
            rec["xs_iso_mode"] = getattr(ir, "mode", None)
            try:
                rt = XS.roundtrip_xschem(sch)
                rec["xs_roundtrip"] = {k: rt.get(k) for k in ("identical", "same_signature", "ok") if k in rt}
            except Exception as e:  # noqa: BLE001
                rec["xs_roundtrip_error"] = f"{type(e).__name__}: {str(e)[:160]}"
        except Exception as e:  # noqa: BLE001
            rec["xs_error"] = f"{type(e).__name__}: {str(e)[:300]}"
        # ---- fidelity to the official drawing
        try:
            from n2s import fidelity as F
            ident = {n: n for n in dr.devices if n in ref.devices}
            rec["df_named"] = F.score(dr, ref, ident) if ident else None
            rec["df_best"] = F.best_score(dr, ref)
            rec["compact"] = F.compactness(dr)
            rec["compact_ref"] = F.compactness(ref)
        except Exception as e:  # noqa: BLE001
            rec["fidelity_error"] = f"{type(e).__name__}: {str(e)[:300]}"
        try:
            from n2s import drawcheck as DC
            f = DC.check(dr)
            rec["findings"] = DC.summary(f)
            rec["gate_failed"] = DC.gate_failed(f)
        except Exception as e:  # noqa: BLE001
            rec["drawcheck_error"] = f"{type(e).__name__}: {str(e)[:300]}"
        if render:
            try:
                from n2s.io.render import render_sch
                render_sch(out / "design.sch", out / "design.png")
            except Exception as e:  # noqa: BLE001
                rec["render_error"] = f"{type(e).__name__}: {str(e)[:160]}"
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1500:]
    rec["time"] = round(time.time() - t0, 2)
    (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--arm", default="rules")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default="")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--time-limit", type=float, default=5.0)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--prior", default=str(ROOT / "models/r7/layout_prior.pkl"))
    ap.add_argument("--tau", type=float, default=0.7)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--i-am-frozen", action="store_true")
    a = ap.parse_args()
    if a.split == "test" and not a.i_am_frozen:
        print("refused: the test split is locked until the freeze (pass --i-am-frozen at the frozen tag)")
        return 2
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())
    ids = [r["id"] for r in man["pairs"] if r["split"] == a.split]
    if a.ids:
        want = set(a.ids.split(","))
        ids = [i for i in ids if i in want]
    if a.limit:
        import hashlib
        ids = sorted(ids, key=lambda i: hashlib.sha256(i.encode()).hexdigest())[: a.limit]
    log = RUNS / a.split / f"{a.arm}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if a.resume and log.exists():
        done = {json.loads(line)["pair"] for line in log.read_text().splitlines() if line.strip()}
    todo = [i for i in ids if i not in done]
    os.environ.setdefault("N2S_CPSAT_WORKERS", "1")
    jobs = [(i, a.arm, a.split, a.time_limit, a.render, a.prior, a.tau) for i in todo]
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
