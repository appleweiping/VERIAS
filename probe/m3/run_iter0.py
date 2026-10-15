"""Iteration 0 of the METHOD_V3 development protocol (§6.2, 10-16 row): zero-LLM, T, seed block 0.
  - the Z-twin per twin-mix candidate (8 candidates; latency bonus dE; the no-bonus Z-twin-E from the 12-move
    snapshot of the same run);
  - C_level, C_proxy (and C_struct8, the M8 ablation row, as an extra pre-read);
  - backbone rows at single-candidate level (decorated ZS, seed b, no moves, no labels);
  - tie frequency in the v3 pool shape (S1) and bonus utilization (S8).
T is tuning data: no decision is taken here (§6.2 "none (T is tuning)").

usage:
  python -m probe.m3.run_iter0 run <out.jsonl> [workers] [ids_csv]
  python -m probe.m3.run_iter0 report <out.jsonl>  > m3_iter0.out
"""
from __future__ import annotations

import json
import math
import multiprocessing as mp
import os
import statistics
import sys
import time
import traceback
from dataclasses import replace

SINGLE_ROWS = {   # row -> (flag(s) or special, primary outcome, scope)
    "M2_flat": ("flat", "J", "stages>=2"),
    "M3_localrows": ("m3_localrows", "tau_y", "blocks>=2"),
    "M4a_noorder": ("noorder", "B", "all"),
    "M4b_norailrow": ("norailrow", "B", "all"),
    "M5_gateside_none": ("gate_side=none", "X", "all"),
    "M6_bulk4": ("bulk4", "B", "mos"),
    "M7_nosym": ("nosym", "J", "pairs"),
    "M7_softsym": ("softsym", "J", "pairs"),
    "M11_rrr0": ("rrr0", "X", "all"),
    "M14_rung0": ("rung0", "V", "all"),
    "M16_nodir": ("nodir", "tau_x", "blocks>=2"),
    "M17_nodecorate": ("nodecorate", "B", "decorate"),
}


def t_items():
    from . import data as DA
    items = [("ag_dev_sl", it) for it in DA.ag_dev_sl()]
    items += [("align", it) for it in DA.align_main() if len(it["circuit"].devices) <= 45]
    items += [("align_gt45", it) for it in DA.align_main() if 45 < len(it["circuit"].devices) <= 100]
    items += [("ltspice", it) for it in DA.ltspice()]
    return items


def single_candidate_rows(ctx, ev):
    """Backbone rows at single-candidate level: decorated ZS at seed b, default pairs, unlabelled, no moves."""
    from . import hierarchy as H
    from .config import ProbeConfig, with_flags
    from .drawing import normalize, tau_designer
    from .place import make_flat_state, make_state, placement_hash
    from .roles import default_pairset
    base_cfg = ProbeConfig()
    out = {}

    def one(tag, cfg, arr=None, flat=False, pairs=None, direction=True):
        pairs = pairs or ctx.pairs0
        if flat:
            st = make_flat_state(ctx, pairs, ctx.seed_block, ctx.cache, cfg)
        else:
            a = arr if arr is not None else H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
            st = make_state(ctx, a, pairs, ctx.seed_block, ctx.cache, cfg)
        e = ev(ctx, st, (), cfg)
        m = e.m
        r = {k: m[k] for k in ("J", "Jp", "X", "Lw", "B", "verified", "rung", "draw_hash", "hard")}
        r["pl_hash"] = e.ph
        r["det"] = round(sum(lf.det for lf in st.leaves.values()), 3)
        r["n_blocks"] = len(st.leaves)
        if ctx.ref is not None:
            sch = e.sch
            if direction:
                sch, _, mir, _ = normalize(ctx, e.sch, ctx.z.direction, cfg)
                r["dir_mirrored"] = mir
            r["tau_x"], r["tau_y"], r["tau"] = tau_designer(sch, ctx.ref)
        out[tag] = r

    one("base", base_cfg)
    for tag, (flag, _, _) in SINGLE_ROWS.items():
        try:
            if flag == "flat":
                one(tag, base_cfg, flat=True)
            elif flag == "nodecorate":
                one(tag, base_cfg, arr=H.undecorated(ctx.z.ZS))
            elif flag == "nodir":
                one(tag, base_cfg, direction=False)
            elif flag in ("nosym", "softsym"):
                cfg = with_flags(base_cfg, [flag])
                one(tag, cfg, pairs=default_pairset(ctx.pc, cfg.sym))
            else:
                one(tag, with_flags(base_cfg, [flag]))
        except Exception as e:  # noqa: BLE001
            out[tag] = {"error": repr(e)[:200]}
    return out


def job(arg):
    setname, cid = arg
    from . import data as DA
    from .config import TWIN_MIXES, ProbeConfig
    from .context import build_ctx
    from .search import Evaluator, run_method
    t0 = time.perf_counter()
    rec = {"id": cid, "set": setname}
    try:
        it = DA.by_id([cid])[0]
        cfg = ProbeConfig()
        ctx = build_ctx(it, cfg)
        h = ctx.h
        rec.update(n=len(ctx.c.devices), tier=ctx.tier, n_stages=len(h.stage_ids), n_relations=len(h.relations),
                   seed_rule=ctx.z.seed_rule, has_ref=ctx.ref is not None, n_hard=len(ctx.pc.hard),
                   n_soft=len(ctx.pc.soft), n_unenf=len(ctx.pc.unenforced), n_eligible=len(ctx.eligible),
                   n_mainpath=len(ctx.z.main_path), part_target=ctx.part_target(), t_build=ctx.t_build,
                   small_blocks=sum(1 for s in h.stage_ids if h.units[s].n_core <= 2),
                   bias_blocks=sum(1 for s in h.stage_ids if h.units[s].role == "bias"))
        ev = Evaluator()
        rows = {}
        for mix in TWIN_MIXES:
            t1 = time.perf_counter()
            r = run_method(ctx, "mix:" + mix, replace(cfg, bonus="dE"), ev)
            r["wall_run"] = round(time.perf_counter() - t1, 2)
            rows["zt:" + mix] = r
        for meth in ("c_level", "c_proxy", "c_struct8"):
            t1 = time.perf_counter()
            r = run_method(ctx, meth, cfg, ev)
            r["wall_run"] = round(time.perf_counter() - t1, 2)
            rows[meth] = r
        rec["rows"] = rows
        t1 = time.perf_counter()
        rec["single"] = single_candidate_rows(ctx, ev)
        rec["t_single"] = round(time.perf_counter() - t1, 2)
        rec["n_computed"] = ev.n_computed
        rec["t_eval_med"] = round(statistics.median([e.t for e in ev.store.values()]), 3) if ev.store else None
        rec["leaf_solves"] = ctx.cache.n_solves
        rec["leaf_det_total"] = round(ctx.cache.det_sum, 3)
    except Exception as e:  # noqa: BLE001
        rec["error"] = repr(e)[:300]
        rec["trace"] = traceback.format_exc()[-2500:]
    rec["wall"] = round(time.perf_counter() - t0, 2)
    return rec


def run(out, workers=6, ids=None):
    items = t_items()
    if ids:
        want = set(ids)
        items = [x for x in items if x[1]["id"] in want]
    done = set()
    if os.path.exists(out):
        for ln in open(out):
            try:
                r = json.loads(ln)
                if "error" not in r:
                    done.add(r["id"])
            except Exception:  # noqa: BLE001
                pass
    jobs = [(s, it["id"]) for s, it in items if it["id"] not in done]
    jobs.sort(key=lambda x: -len(next(it for s, it in items if it["id"] == x[1])["circuit"].devices))
    print(f"iteration 0: {len(items)} circuits, {len(jobs)} pending, workers {workers}", flush=True)
    t0 = time.time()
    with mp.get_context("fork").Pool(workers, maxtasksperchild=1) as pool:
        for k, r in enumerate(pool.imap_unordered(job, jobs)):
            with open(out, "a") as f:
                f.write(json.dumps(r, sort_keys=True, default=str) + "\n")
            print(f"[{k + 1}/{len(jobs)}] {time.time() - t0:.0f}s {r['set']} {r['id']} n={r.get('n')} "
                  f"wall={r.get('wall')} err={r.get('error', '')[:100]}", flush=True)


# ------------------------------------------------------------------------------------------------- report
def _ci(x):
    from .stats import ci95
    if not x:
        return "n 0"
    m, lo, hi = ci95(x, B=4000)
    return f"{m:+.3f} [{lo:+.3f}, {hi:+.3f}] n {len(x)} (+{sum(1 for v in x if v > 0)}/-{sum(1 for v in x if v < 0)}/0 {sum(1 for v in x if v == 0)})"


def _m(x, d=2):
    x = [v for v in x if v is not None and not (isinstance(v, float) and math.isnan(v))]
    return f"{statistics.mean(x):.{d}f}" if x else "-"


def report(path):
    from .config import TWIN_MIXES
    R = [json.loads(x) for x in open(path)]
    err = [r for r in R if "error" in r]
    ok = [r for r in R if "error" not in r]
    G = [r for r in ok if r["set"] in ("ag_dev_sl", "align", "ltspice")]
    G3 = [r for r in G if r["n_stages"] >= 3]
    D = [r for r in ok if r["set"] == "ltspice" and r["has_ref"]]
    print("METHOD_V3 iteration 0 (zero-LLM, T, seed block 0) -- probe engine; T is tuning data, no decision is taken.")
    print(f"circuits: {len(R)} run, {len(err)} errors; G panel (T part: AG-dev S-L, ALIGN <= 45, LTspice) {len(G)}, "
          f">= 3 stages {len(G3)}; D panel (T part: LTspice with a designer drawing) {len(D)}; "
          f"ALIGN 46-100 descriptive {sum(1 for r in ok if r['set'] == 'align_gt45')}")
    for r in err:
        print("  ERROR", r["id"], r["error"][:160])
    tiers = {}
    for r in G:
        tiers.setdefault(r["tier"], 0)
        tiers[r["tier"]] += 1
    print("G panel by tier:", tiers, "| P0-T: not run (NSX-dev cells need WP-I's PDK-to-primitive converter)")
    rows = ["zt:" + m for m in TWIN_MIXES] + ["c_level", "c_proxy", "c_struct8"]

    def val(r, row, k, E=False):
        x = r["rows"].get(row)
        if x is None:
            return None
        if E:
            x = x.get("E_variant") or {}
        return x.get(k)

    print("\n== A. Z-twin per twin-mix candidate and family (block 0). J = X + Lw; scope J-route = G panel >= 3 stages")
    print(f"{'row':22s} {'J(>=3st)':>9s} {'J(all G)':>9s} {'X':>6s} {'Lw':>5s} {'B':>6s} {'V%':>6s} {'n_eval':>7s} "
          f"{'J E-var':>8s} {'B E-var':>8s} {'wall s':>7s}")
    means = {}
    for row in rows:
        j3 = [val(r, row, "J") for r in G3 if val(r, row, "verified")]
        jall = [val(r, row, "J") for r in G if val(r, row, "verified")]
        means[row] = statistics.mean(j3) if j3 else float("nan")
        vr = 100.0 * sum(1 for r in G if val(r, row, "verified")) / max(1, len(G))
        print(f"{row:22s} {_m(j3):>9s} {_m(jall):>9s} {_m([val(r, row, 'X') for r in G3]):>6s} "
              f"{_m([val(r, row, 'Lw') for r in G3]):>5s} {_m([val(r, row, 'B') for r in G3], 1):>6s} {vr:6.1f} "
              f"{_m([val(r, row, 'n_eval') for r in G3], 1):>7s} "
              f"{_m([val(r, row, 'J', True) for r in G3 if val(r, row, 'E_variant')]):>8s} "
              f"{_m([val(r, row, 'B', True) for r in G3 if val(r, row, 'E_variant')], 1):>8s} "
              f"{_m([val(r, row, 'wall_run') for r in G3], 1):>7s}")
    best = min((m for m in rows if m.startswith("zt:")), key=lambda m: (means[m], m))
    print(f"lowest mean J among twin mixes on T (>= 3 stages): {best} (the twin mix is fixed on 10-23 on T; "
          f"this is the iteration-0 reading only)")
    print("\npaired J differences (>= 3 stages), row - best twin mix:")
    for row in rows:
        if row == best:
            continue
        d = [val(r, row, "J") - val(r, best, "J") for r in G3 if val(r, row, "verified") and val(r, best, "verified")]
        print(f"  {row:22s} {_ci(d)}")
    print("\nZ-twin (bonus) vs Z-twin-E (no bonus), J, >= 3 stages: per mix, twin - twinE")
    for m in TWIN_MIXES:
        row = "zt:" + m
        d = [val(r, row, "J") - val(r, row, "J", True) for r in G3 if val(r, row, "E_variant")]
        print(f"  {m:18s} {_ci(d)}")
    # screen promotion preview (family members vs the best twin, block 0)
    from .stats import promote
    sc = {k: means[k] for k in ("c_level", "c_proxy", "c_struct8") if not math.isnan(means[k])}
    print(f"\npromotion preview (§5.2 rule; T only, not a decision): twin {best} {means[best]:.2f}; screens "
          f"{ {k: round(v, 2) for k, v in sc.items()} } -> {promote(sc, means[best])}")

    print("\n== B. designer agreement on T's D panel (LTspice, scope >= 2 blocks in the selected arrangement)")
    for row in rows:
        Dr = [r for r in D if (val(r, row, "n_blocks") or 0) >= 2]
        tx = [val(r, row, "tau_x") for r in Dr]
        ty = [val(r, row, "tau_y") for r in Dr]
        tm = [val(r, row, "tau") for r in Dr]
        print(f"  {row:22s} n {len(Dr):3d}  tau {_m(tm, 3)}  tau_x {_m(tx, 3)}  tau_y {_m(ty, 3)}")
    Dall = [r for r in D]
    print(f"  (all LTspice with a reference, any block count: n {len(Dall)}; zt:{best[3:]} tau "
          f"{_m([val(r, best, 'tau') for r in Dall], 3)})")

    print("\n== C. backbone rows at single-candidate level (decorated ZS, seed 0, no moves, no labels).")
    print("   Delta = O(drop) - O(full), oriented so positive = removing the component is worse; T pre-read only.")
    base = "base"
    for tag, (flag, outc, scope) in SINGLE_ROWS.items():
        xs, chg, guards = [], [], {}
        pool = D if outc.startswith("tau") else G
        for r in pool:
            s = r.get("single", {})
            if tag not in s or "error" in s[tag] or base not in s:
                continue
            b, a = s[base], s[tag]
            if scope == "stages>=2" and r["n_stages"] < 2:
                continue
            if scope == "blocks>=2" and b.get("n_blocks", 0) < 2:
                continue
            if scope == "pairs" and r["n_hard"] + r["n_soft"] == 0:
                continue
            if scope == "decorate" and r["small_blocks"] + r["bias_blocks"] == 0:
                continue
            if scope == "mos" and r["n"] == 0:
                continue
            chg.append(a.get("draw_hash") != b.get("draw_hash"))
            if outc == "V":
                xs.append(int(b["verified"]) - int(a["verified"]))
            elif outc.startswith("tau"):
                if a.get(outc) is None or b.get(outc) is None:
                    continue
                xs.append(b[outc] - a[outc])
            else:
                if not (a["verified"] and b["verified"]):
                    continue
                xs.append(a[outc] - b[outc])
                for gk in ("J", "B", "X"):
                    if gk != outc:
                        guards.setdefault(gk, []).append(b[gk] - a[gk])
        act = 100.0 * sum(chg) / max(1, len(chg))
        gtxt = "; ".join(f"guard {k} improvement {_m(v)}" for k, v in guards.items())
        print(f"  {tag:18s} outcome {outc:6s} scope {scope:10s} activity {act:5.1f}%  Delta {_ci(xs)}  {gtxt}")
    vb = [r["single"]["base"]["verified"] for r in G if "base" in r.get("single", {})]
    print(f"  base single candidate verified {sum(vb)}/{len(vb)}")
    m2 = [(r["single"]["M2_flat"].get("det"), r["single"]["base"].get("det")) for r in G
          if "M2_flat" in r.get("single", {}) and "error" not in r["single"]["M2_flat"] and r["n_stages"] >= 2]
    if m2:
        print(f"  M2 det-s: flat mean {_m([a for a, b in m2])} vs block-wise leaves mean {_m([b for a, b in m2])} "
              f"(n {len(m2)})")

    print("\n== D. ties in the v3 pool shape (S1): integer-K ties at the pool optimum")
    for row in rows:
        rs = [r for r in G if r["rows"].get(row)]
        pre = sum(1 for r in rs if (val(r, row, "ties_prelabel") or 0) >= 2)
        post = sum(1 for r in rs if (val(r, row, "n_tied") or 0) >= 2)
        fired = sum(1 for r in rs if val(r, row, "tie_fired"))
        rs2 = [r for r in rs if (val(r, row, "n_blocks") or 0) >= 2]
        fired2 = sum(1 for r in rs2 if val(r, row, "tie_fired"))
        print(f"  {row:22s} n {len(rs):3d}  tied before labels {pre:3d} ({100.0 * pre / max(1, len(rs)):.0f}%)  "
              f"tied at final selection {post:3d} ({100.0 * post / max(1, len(rs)):.0f}%)  tie-break fired {fired} "
              f"(>= 2 blocks: {fired2}/{len(rs2)})")

    print("\n== E. bonus utilization (S8): move evaluations actually spent beyond 12 / dE, per tier")
    for m in TWIN_MIXES:
        row = "zt:" + m
        parts = []
        for t in ("S", "M", "L"):
            u = [val(r, row, "bonus_used") / val(r, row, "bonus_dE") for r in G if r["tier"] == t
                 and val(r, row, "bonus_dE")]
            if u:
                parts.append(f"{t}: median {statistics.median(u):.2f} (n {len(u)}, full {sum(1 for x in u if x >= 1)})")
        print(f"  {m:18s} " + "; ".join(parts))
    print("  (utilization < 50% on T makes dK the headline conversion, §2.7)")

    print("\n== F. effort per row-block (one circuit, one row, seed block 0) and engine timings, G panel")
    for t in ("S", "M", "L"):
        rs = [r for r in G if r["tier"] == t]
        if not rs:
            continue
        row = best
        ne = [val(r, row, "n_eval") for r in rs]
        det = [val(r, row, "det_sum") for r in rs]
        tp = [val(r, row, "t_prox") or 0 for r in rs]
        te = [r["t_eval_med"] for r in rs if r.get("t_eval_med")]
        wl = [val(r, row, "wall_run") for r in rs]
        print(f"  {t}: n {len(rs)} | {row}: n_eval {_m(ne, 1)}, det-s {_m(det)}, t_prox {_m(tp)}, wall/row {_m(wl, 1)} s"
              f" | t_eval median {_m(te)} s | whole iteration-0 job per circuit {_m([r['wall'] for r in rs], 0)} s")
    print("\n== G. refills, moves and labels (mean per circuit, G panel)")
    for row in rows:
        rs = [r for r in G if r["rows"].get(row)]
        print(f"  {row:22s} refill dup {_m([val(r, row, 'n_refill_dup') for r in rs])} short "
              f"{_m([val(r, row, 'n_refill_short') for r in rs])} dup-evals {_m([val(r, row, 'n_dup_eval') for r in rs])}"
              f" | moves accepted {_m([val(r, row, 'move_acc') for r in rs])} | label moves "
              f"{_m([val(r, row, 'label_moves') for r in rs])}, Lw {_m([val(r, row, 'Lw') for r in rs])} | "
              f"constructive leaves {sum(val(r, row, 'constructive_leaves') or 0 for r in rs)}")
    print("\n== H. Z-src seed rules on T:", {k: sum(1 for r in ok if r.get("seed_rule") == k)
                                             for k in sorted({r.get('seed_rule') for r in ok}, key=str)})


if __name__ == "__main__":
    if sys.argv[1] == "run":
        ids = sys.argv[4].split(",") if len(sys.argv) > 4 and sys.argv[4] else None
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 6, ids)
    else:
        report(sys.argv[2])
