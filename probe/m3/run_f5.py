"""F5 probe-engine go/no-go (METHOD_V3 §6.6):
  `anchor_v3_twin` runs end to end on the 12 smoke circuits + 20 T circuits with >= 95% verified; byte-identical
  across two runs; ZS/ZL equal judge 2's J1_lvl.py on the 3 fixtures (pytest); the five ports present with tests
  (pytest); M-tier effort <= 400 s per row-block.
The 20 T circuits are fixed by rule: the lowest sha256("m3-f5|" + id) among T's G-panel circuits (AG-dev S-L, ALIGN
<= 45 devices, LTspice) that are not smoke circuits.

usage:
  python -m probe.m3.run_f5 run <out.jsonl> [workers]       one complete run (separate process per circuit)
  python -m probe.m3.run_f5 compare <a.jsonl> <b.jsonl>      gate report (stdout)
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import os
import statistics
import sys
import time
import traceback

TIME_KEYS = ("wall", "t_stage", "t_prox", "t_first_verified", "t_eval_sum")


def f5_ids():
    from . import data as DA
    smoke = list(DA.SMOKE12)
    t = [it["id"] for it in DA.ag_dev_sl()] + [it["id"] for it in DA.align_main() if len(it["circuit"].devices) <= 45] + \
        [it["id"] for it in DA.ltspice()]
    t = [i for i in t if i not in smoke]
    t20 = sorted(t, key=lambda i: hashlib.sha256(("m3-f5|" + i).encode()).hexdigest())[:20]
    return smoke, t20


def job(cid):
    from . import data as DA
    from .config import ProbeConfig
    from .context import build_ctx
    from .search import Evaluator, run_method
    t0 = time.perf_counter()
    try:
        it = DA.by_id([cid])[0]
        cfg = ProbeConfig()
        ctx = build_ctx(it, cfg)
        row = run_method(ctx, "anchor_v3_twin", cfg, Evaluator())
        row["leaf_solves_engine"] = ctx.cache.n_solves
        row["t_build"] = ctx.t_build
        row["wall_total"] = round(time.perf_counter() - t0, 2)
        return row
    except Exception as e:  # noqa: BLE001
        return {"id": cid, "error": repr(e)[:300], "trace": traceback.format_exc()[-2000:],
                "wall_total": round(time.perf_counter() - t0, 2)}


def run(out, workers=6):
    """Runs every F5 circuit not yet in `out` (rows of an earlier run are kept), then rewrites `out` in F5 order."""
    smoke, t20 = f5_ids()
    ids = smoke + t20
    rows = {}
    if os.path.exists(out):
        for ln in open(out):
            r = json.loads(ln)
            if "error" not in r and r["id"] in ids:
                rows[r["id"]] = r
    todo = [i for i in ids if i not in rows]
    with mp.get_context("fork").Pool(workers, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(job, todo):
            rows[r["id"]] = r
            print(f"[{len(rows)}/{len(ids)}] {r['id']} J={r.get('J')} V={r.get('verified')} "
                  f"wall={r.get('wall_total')} err={r.get('error', '')[:80]}", flush=True)
    with open(out, "w") as f:
        for i in ids:
            f.write(json.dumps(rows[i], sort_keys=True, default=str) + "\n")


def canon_row(r):
    return json.dumps({k: v for k, v in r.items() if k not in TIME_KEYS and not k.startswith("wall")
                       and k not in ("t_build",)}, sort_keys=True, default=str)


def compare(a, b):
    from .search import T_EVAL_R2
    A = [json.loads(x) for x in open(a)]
    Bm = {r["id"]: r for r in (json.loads(x) for x in open(b))}
    smoke, t20 = f5_ids()
    print(f"F5 go/no-go -- probe engine {__package__}; circuits {len(A)} (12 smoke + 20 T by sha256('m3-f5|'+id))")
    print("T circuits:", ", ".join(t20))
    err = [r for r in A if "error" in r]
    ver = [r for r in A if r.get("verified")]
    n = len(A)
    print(f"(1) end to end: errors {len(err)}/{n}; verified {len(ver)}/{n} = {100.0 * len(ver) / n:.1f}% "
          f"(gate >= 95%) -> {'PASS' if not err and len(ver) >= 0.95 * n else 'FAIL'}")
    for r in err:
        print("    error", r["id"], r["error"][:200])
    for r in A:
        if "error" not in r and not r.get("verified"):
            print("    unverified", r["id"], "rung", r.get("rung"))
    same = [r["id"] for r in A if r["id"] in Bm and canon_row(r) == canon_row(Bm[r["id"]])]
    diff = [r["id"] for r in A if r["id"] not in same]
    print(f"(2) byte-identical across two runs (every row field except wall-clock timings; drawio sha256 in "
          f"draw_hash): {len(same)}/{n} -> {'PASS' if not diff else 'FAIL'}")
    for i in diff:
        ra, rb = next(r for r in A if r["id"] == i), Bm.get(i, {})
        keys = sorted(k for k in set(ra) | set(rb) if k not in TIME_KEYS and ra.get(k) != rb.get(k))
        print("    differs", i, keys[:12])
    print("(3) ZS/ZL vs judge 2 J1_lvl.py on 3 fixtures: pytest tests/round3/test_M3_arrangement.py::"
          "test_zsrc_matches_judge_probe_on_fixtures (see the pytest log)")
    print("(4) five ports with tests: pytest tests/round3/test_M3_ports.py (see the pytest log)")
    by_tier = {}
    for r in A:
        if "error" in r:
            continue
        by_tier.setdefault(r["tier"], []).append(r)
    print("(5) effort per row-block (one circuit, one method, seed block 0):")
    ok5 = True
    for t in ("S", "M", "L", "XL"):
        rs = by_tier.get(t, [])
        if not rs:
            continue
        reff = [r["det_sum"] + r["n_eval"] * T_EVAL_R2[t] + (r.get("t_prox") or 0) for r in rs]
        meas = [r["det_sum"] + r.get("t_eval_sum", 0) + (r.get("t_prox") or 0) for r in rs]
        walls = [r["wall_total"] for r in rs]
        print(f"    {t}: n {len(rs)}  R_eff (E23 t_eval) mean {statistics.mean(reff):.0f} max {max(reff):.0f} s; "
              f"measured effort mean {statistics.mean(meas):.0f} max {max(meas):.0f} s; wall mean "
              f"{statistics.mean(walls):.0f} max {max(walls):.0f} s; n_eval mean {statistics.mean(r['n_eval'] for r in rs):.1f}")
        if t == "M":
            ok5 = max(reff) <= 400 and max(meas) <= 400
    print(f"    M-tier effort <= 400 s -> {'PASS' if ok5 else 'FAIL'}")
    print("per-circuit:")
    for r in A:
        if "error" in r:
            continue
        print(f"  {r['id']:42s} {r['tier']:2s} n={r['n']:3d} st={r['n_stages']:2d} J={r['J']:3d} X={r['X']:3d} "
              f"Lw={r['Lw']:2d} B={r['B']:3d} V={int(r['verified'])} rung={r['rung']} src={r['arr_source']:10s} "
              f"n_eval={r['n_eval']:3d} det={r['det_sum']:.2f} wall={r['wall_total']:.0f}")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 6)
    else:
        compare(sys.argv[2], sys.argv[3])
