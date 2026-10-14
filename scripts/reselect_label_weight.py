"""Offline label/crossing trade-off report (WP-L; I4 §7 E0, review B must-fix 2; METHOD_V3 §7 WP-L sweep).

No LLM/VLM calls; reads the saved runs (runs/<run>/results.jsonl, artifacts/*.intent.json, *.cands.json) and, for the
equal-pool sections, the regenerated same-placement pools of r3/I4 (I4_fin_regen.jsonl). Writes nothing under runs/.

Report (every exchange rate with a circuit-bootstrap 95% CI):
  A  break-even lambda* = sum dX / sum dLw (ANCHOR vs Rules-BoN, circuits exact in all three methods), per tier
  B  same-seed and same-placement exchange rates (cluster bootstrap over circuits):
       B1 logged same-seed pairs (LLM-label plan candidate vs Rules-BoN candidate, same seed)
       B2 same-seed regenerated pairs E@s -> L@s;  B3 same-placement pairs W@s -> L@s (only the drawing differs)
  C  selection-weight sweep (lambda in --lambdas) on EQUAL pools only (L4 vs E4, U8 vs EW8): label budgets are never
     compared across pools of unequal size (the withdrawn b=0 +1.60 / b=4 +1.02 table measured pool size)
  D  matched label budget on equal pools (pool 4/4) and the oracle Pareto frontier
  E  decomposition E -> W -> L at fixed seed (placement effect vs drawing effect)
--regen <cid> re-realizes the selected candidate of a circuit and checks it against the log; it refuses to run outside
the final runs' solver environment (N2S_CPSAT_WORKERS=2, N2S_CPSAT_DET=1, PYTHONHASHSEED=0), because placements depend
on the CP-SAT worker count.

  python scripts/reselect_label_weight.py --run A3_test --boot 2000
  N2S_CPSAT_WORKERS=2 N2S_CPSAT_DET=1 PYTHONHASHSEED=0 python scripts/reselect_label_weight.py --run A3_test --regen ag0053
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(os.environ.get("N2S_ROOT", "/media/lenovo/data2/netlist2schematic"))
RUNS = Path(os.environ.get("N2S_RUNS", str(ROOT / "runs")))
REGEN_LOG = ROOT / "r3" / "I4" / "I4_fin_regen.jsonl"
MODEL = "claude-sonnet-5"
PINNED = {"N2S_CPSAT_WORKERS": "2", "N2S_CPSAT_DET": "1", "PYTHONHASHSEED": "0"}
SETS = {"A3_test": ("ag_test", 30, 1), "A3_dev": ("ag_main_sl", 30, 0), "A3_align": ("align_main", 30, 0)}
PUBLISHED_W = 0.3


def P(*a):
    print(*a, flush=True)


def solver_env_diff() -> dict:
    """{var: (found, required)} for every pinned solver variable that differs from the final runs' environment."""
    out = {k: (os.environ.get(k), v) for k, v in PINNED.items() if os.environ.get(k) != v}
    if sys.flags.hash_randomization and "PYTHONHASHSEED" not in out:
        out["PYTHONHASHSEED"] = ("randomized (python -I/-E?)", "0")
    return out


# ----------------------------------------------------------------------------------------------- data
def rows_of(run: str) -> dict:
    by = defaultdict(dict)
    with open(RUNS / run / "results.jsonl") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("error") or r.get("seed_offset") or r.get("abl"):
                continue
            by[r["method"]][r["id"]] = r
    return by


def intent_of(run: str, cid: str, model: str = MODEL):
    p = RUNS / run / "artifacts" / f"{cid}__agent_labels__{model}.intent.json"
    return json.loads(p.read_text()) if p.exists() else None


def rbon_cands(run: str, cid: str):
    p = RUNS / run / "artifacts" / f"{cid}__rules_bon__rules_bon.cands.json"
    return json.loads(p.read_text()) if p.exists() else None


def ratio_boot(num, den, clusters=None, b=10000, rng=None):
    """Ratio of sums with a cluster bootstrap (default cluster = unit): (estimate, lo, hi)."""
    import numpy as np
    rng = rng if rng is not None else np.random.default_rng(20261014)
    num, den = np.asarray(num, float), np.asarray(den, float)
    clusters = np.arange(len(num)) if clusters is None else np.asarray(clusters)
    keys = np.unique(clusters)
    cn = np.array([num[clusters == k].sum() for k in keys])
    cd = np.array([den[clusters == k].sum() for k in keys])
    if cd.sum() == 0:
        return float("nan"), float("nan"), float("nan")
    est = cn.sum() / cd.sum()
    draws = rng.integers(0, len(keys), size=(b, len(keys)))
    sn, sd = cn[draws].sum(1), cd[draws].sum(1)
    ok = sd > 0
    if not ok.any():
        return est, float("nan"), float("nan")
    lo, hi = np.percentile(sn[ok] / sd[ok], [2.5, 97.5])
    return float(est), float(lo), float(hi)


def mean_ci(d, b=10000, rng=None):
    import numpy as np
    rng = rng if rng is not None else np.random.default_rng(20261015)
    d = np.asarray(d, float)
    if not len(d):
        return float("nan"), float("nan"), float("nan")
    m = d[rng.integers(0, len(d), size=(b, len(d)))].mean(1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return float(d.mean()), float(lo), float(hi)


def wilcoxon_p(d):
    from scipy import stats
    nz = [x for x in d if x != 0]
    return float(stats.wilcoxon(nz).pvalue) if len(nz) >= 5 else float("nan")


# ----------------------------------------------------------------------------------------------- A
def part_a(run, boot):
    P(f"\n## A  break-even lambda* = sum dX / sum dLw, ANCHOR (agent_labels) vs Rules-BoN [{run}]; circuit bootstrap "
      f"B={boot}, 95% CI")
    by = rows_of(run)
    A, R, RL = by.get("agent_labels", {}), by.get("rules_bon", {}), by.get("rules_bonl", {})
    ids = sorted(i for i in set(A) & set(R) & set(RL) if A[i]["exact_strict"] and R[i]["exact_strict"]
                 and RL[i]["exact_strict"])
    dx = [R[i]["crossings"] - A[i]["crossings"] for i in ids]
    dl = [A[i]["label_wire_syms"] - R[i]["label_wire_syms"] for i in ids]
    est, lo, hi = ratio_boot(dx, dl, b=boot)
    P(f"  lambda* = {est:.3f}  95% CI [{lo:.3f}, {hi:.3f}]  (n={len(ids)} circuits; sum dX {sum(dx)}, sum dLw {sum(dl)})")
    for t in sorted({A[i].get("tier") for i in ids}, key=str):
        kk = [k for k, i in enumerate(ids) if A[i].get("tier") == t]
        if len(kk) >= 8 and sum(dl[k] for k in kk) > 0:
            e, l_, h = ratio_boot([dx[k] for k in kk], [dl[k] for k in kk], b=boot)
            P(f"    tier {t}: n={len(kk)} lambda* = {e:.3f}  95% CI [{l_:.3f}, {h:.3f}]")


# ----------------------------------------------------------------------------------------------- regenerated pools
def load_regen(path: Path):
    regen = defaultdict(dict)
    if not path.exists():
        return regen
    with open(path) as fh:
        for line in fh:
            r = json.loads(line)
            if "error" not in r:
                regen[r["id"]][r["tag"]] = r
    return regen


def part_b(run, boot, regen):
    P(f"\n## B  same-seed and same-placement exchange rates (crossings saved per added wire-replacing label symbol); "
      f"circuit-cluster bootstrap B={boot}, 95% CI")
    by = rows_of(run)
    dx, dl, cl = [], [], []
    for cid in sorted(by.get("agent_labels", {})):
        d = intent_of(run, cid)
        rc = rbon_cands(run, cid)
        if not d or not rc or not (d.get("intent") or {}).get("label_nets"):
            continue
        for c in d["log"]["cands"]:
            if c["src"] == "plan0" and c.get("exact_strict"):
                rr = [x for x in rc if x["seed"] == c["seed"] and x["score"] < 1e8]
                if rr:
                    dx.append(rr[0]["crossings"] - c["crossings"])
                    dl.append(c["label_wire_syms"] - rr[0]["label_wire_syms"])
                    cl.append(cid)
    if dx:
        e, lo, hi = ratio_boot(dx, dl, cl, b=boot)
        P(f"  B1 same-seed (logged: selected-intent LLM-label plan vs Rules-BoN, same seed): pairs {len(dx)} over "
          f"{len(set(cl))} circuits; rate {e:.3f}  95% CI [{lo:.3f}, {hi:.3f}]")
    else:
        P("  B1 same-seed (logged): no pairs")
    if not regen:
        P(f"  B2/B3 same-seed / same-placement regenerated pairs: not available ({REGEN_LOG} missing)")
        return
    elog = {}
    for cid in by.get("rules_bon", {}):
        for x in rbon_cands(run, cid) or []:
            if x["score"] < 1e8:
                elog[(cid, x["seed"])] = (x["crossings"], x.get("label_wire_syms") or 0)
    for name, src in (("B2 same-seed E@s -> L@s (placement and drawing differ)", "E"),
                      ("B3 same-placement W@s -> L@s (only the drawing differs)", "W")):
        dx, dl, cl = [], [], []
        for cid, tags in regen.items():
            for tag, r in tags.items():
                if not tag.startswith("L") or not r.get("exact_strict"):
                    continue
                s = int(tag[1:])
                if src == "E":
                    if (cid, s) not in elog:
                        continue
                    ex, el = elog[(cid, s)]
                else:
                    w = tags.get(f"W{s}")
                    if not w or not w.get("exact_strict"):
                        continue
                    ex, el = w["X"], w["Lw"]
                dx.append(ex - r["X"])
                dl.append(r["Lw"] - el)
                cl.append(cid)
        e, lo, hi = ratio_boot(dx, dl, cl, b=boot)
        P(f"  {name}: pairs {len(dx)} over {len(set(cl))} circuits; rate {e:.3f}  95% CI [{lo:.3f}, {hi:.3f}]")


def equal_pools(run, regen):
    """Equal 4-seed pools per circuit: E4 = logged Rules-BoN pool, L4 = LLM labels @0..3, W4 = the same placements with
    the LLM label nets wired; U8 = L4 + E4, EW8 = E4 + W4."""
    pools = {}
    for cid, g in regen.items():
        rc = rbon_cands(run, cid)
        if not rc or len(rc) != 4:
            continue
        E4 = [dict(src="E", seed=c["seed"], exact=c["score"] < 1e8, X=c["crossings"], bends=c["bends"],
                   n_labels=c["n_labels"], Lw=c["label_wire_syms"], score=c["score"], order=10 + c["seed"]) for c in rc]
        if "L0" not in g:
            L4, W4 = [dict(c, src="L") for c in E4], [dict(c, src="W") for c in E4]
        else:
            if not all(f"{t}{s}" in g for t in "LW" for s in range(4)):
                continue
            L4 = [dict(src="L", seed=s, exact=g[f"L{s}"]["exact_strict"], X=g[f"L{s}"]["X"], bends=g[f"L{s}"]["bends"],
                       n_labels=g[f"L{s}"]["n_labels"], Lw=g[f"L{s}"]["Lw"], score=g[f"L{s}"]["score"], order=s)
                  for s in range(4)]
            W4 = [dict(src="W", seed=s, exact=g[f"W{s}"]["exact_strict"], X=g[f"W{s}"]["X"], bends=g[f"W{s}"]["bends"],
                       n_labels=g[f"W{s}"]["n_labels"], Lw=g[f"W{s}"]["Lw"], score=g[f"W{s}"]["score"], order=20 + s)
                  for s in range(4)]
        pools[cid] = dict(L4=L4, E4=E4, W4=W4, U8=L4 + E4, EW8=E4 + W4, llm=("L0" in g))
    return pools


def pick(pool, w, budget=None):
    cand = [c for c in pool if c["exact"] and (budget is None or c["Lw"] <= budget)]
    if not cand:
        return None
    return min(cand, key=lambda c: (c["score"] - PUBLISHED_W * c["n_labels"] + w * c["n_labels"], c["order"]))


def part_c(pools, lambdas, boot):
    cids = sorted(pools)
    P(f"\n## C  selection-weight sweep on equal pools only ({len(cids)} circuits with complete pools; "
      f"{sum(1 for c in cids if pools[c]['llm'])} with LLM label nets); label term w x n_labels replaces the published "
      f"{PUBLISHED_W}; mean paired difference with 95% CI")
    for a_name, e_name, what in (("L4", "E4", "equal pools L4 vs E4 (4 seeds each)"),
                                 ("U8", "EW8", "equal pools U8 vs EW8 (same 8 placements)")):
        for w in lambdas:
            sa = [pick(pools[c][a_name], w) for c in cids]
            se = [pick(pools[c][e_name], w) for c in cids]
            k = [i for i in range(len(cids)) if sa[i] and se[i]]
            d = [sa[i]["X"] - se[i]["X"] for i in k]
            dl = [sa[i]["Lw"] - se[i]["Lw"] for i in k]
            m, lo, hi = mean_ci(d, b=boot)
            ml, _, _ = mean_ci(dl, b=min(boot, 2000))
            P(f"  {what}, lambda={w:g}: n={len(k)} dX {m:+.2f} 95% CI [{lo:+.2f}, {hi:+.2f}] (p={wilcoxon_p(d):.2g}); "
              f"dLw {ml:+.2f}")


def part_d(pools, boot):
    cids = sorted(pools)
    P("\n## D  matched label budgets at equal search opportunity (published score, label-free candidates available in "
      "both pools)")
    for b in (0, 2, 4, 8, 12, None):
        bs = "inf" if b is None else str(b)
        sa = [pick(pools[c]["L4"], PUBLISHED_W, budget=b) for c in cids]
        se = [pick(pools[c]["E4"], PUBLISHED_W, budget=b) for c in cids]
        k = [i for i in range(len(cids)) if sa[i] and se[i]]
        d = [sa[i]["X"] - se[i]["X"] for i in k]
        m, lo, hi = mean_ci(d, b=boot)
        P(f"  budget b={bs} (equal pools, pool 4/4: L4 vs E4): n={len(k)} dX {m:+.2f} 95% CI [{lo:+.2f}, {hi:+.2f}] "
          f"(p={wilcoxon_p(d):.2g})")
    P("  oracle Pareto frontier (mean over circuits of min X subject to Lw <= the bound, equal pools):")
    for b in (0, 2, 4, 8, 12, None):
        bs = "inf" if b is None else str(b)
        row = []
        for name in ("L4", "W4", "E4", "U8"):
            v = [min([c["X"] for c in pools[c_][name] if c["exact"] and (b is None or c["Lw"] <= b)] or [None])
                 for c_ in cids]
            v = [x for x in v if x is not None]
            row.append(f"{name} {sum(v) / max(1, len(v)):5.2f} (n={len(v)})")
        P(f"    bound {bs:>3}: " + " | ".join(row))


def part_e(pools, regen, boot):
    P("\n## E  decomposition at fixed seed: E@s -> W@s (placement / island-cut effect) -> L@s (drawing effect)")
    rows = []
    for cid, pool in pools.items():
        g = regen[cid]
        if "L0" not in g:
            continue
        rb = {c["seed"]: c for c in pool["E4"]}
        for s in range(4):
            Ls, Ws, Es = g[f"L{s}"], g[f"W{s}"], rb.get(s)
            if Es and Ls["exact_strict"] and Ws["exact_strict"] and Es["exact"]:
                rows.append((cid, Es["X"], Ws["X"], Ls["X"], Es["Lw"], Ws["Lw"], Ls["Lw"]))
    if not rows:
        P("  no complete triples")
        return
    pe = mean_ci([r[2] - r[1] for r in rows], b=boot)
    dr = mean_ci([r[3] - r[2] for r in rows], b=boot)
    P(f"  n = {len(rows)} (circuit, seed) triples over {len({r[0] for r in rows})} circuits; crossings: placement "
      f"{pe[0]:+.2f} 95% CI [{pe[1]:+.2f}, {pe[2]:+.2f}], drawing {dr[0]:+.2f} 95% CI [{dr[1]:+.2f}, {dr[2]:+.2f}]")


# ----------------------------------------------------------------------------------------------- regeneration
def regenerate(run, cids, out_dir, time_limit, weight):
    diff = solver_env_diff()
    if diff:
        msg = ", ".join(f"{k}={v[0]!r} (required {v[1]})" for k, v in sorted(diff.items()))
        print(f"refusing to regenerate: the solver environment differs from the final runs' ({msg}); placements "
              f"depend on the CP-SAT worker count", file=sys.stderr)
        return 3
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import n2s.llm as LLM

    def _offline(*a, **k):
        raise RuntimeError("offline: reselect_label_weight never calls an LLM")
    LLM._call = _offline
    from n2s.agent import realize_intent
    from n2s.drawio import to_drawio
    from n2s.recognize import recognize
    from run_bench import load_set
    set_name, per, seed = SETS.get(run, (None, None, None))
    if set_name is None:
        print(f"unknown run {run!r} (known: {sorted(SETS)})", file=sys.stderr)
        return 2
    items = {it["id"]: it for it in load_set(set_name, per, seed)}
    out_dir.mkdir(parents=True, exist_ok=True)
    rc = 0
    for cid in cids:
        d = intent_of(run, cid)
        if cid not in items or d is None:
            P(f"{cid}: no circuit / intent log")
            rc = 1
            continue
        cands = [c for c in d["log"]["cands"] if c.get("exact_strict")]
        best = min(cands, key=lambda c: c["score"] - PUBLISHED_W * c["n_labels"] + weight * c["n_labels"])
        c = items[cid]["circuit"]
        sch, ev = realize_intent(c, recognize(c), best.get("intent") or {}, time_limit=time_limit, seed=best["seed"])
        got = (ev["crossings"], ev["bends"], ev["n_labels"], ev.get("label_wire_syms"))
        want = (best["crossings"], best["bends"], best["n_labels"], best.get("label_wire_syms"))
        (out_dir / f"{cid}__{best['src']}_s{best['seed']}.drawio").write_text(to_drawio(sch), encoding="utf-8")
        P(f"{cid}: candidate {best['src']}@{best['seed']} regenerated, log_match={got == want} (got {got}, logged {want})")
        rc = rc or (0 if got == want else 1)
    return rc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", default="A3_test")
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--lambdas", default="0,0.25,0.5,1,2")
    ap.add_argument("--regen", action="append", default=[], help="circuit id to re-realize (repeatable)")
    ap.add_argument("--regen-log", default=str(REGEN_LOG))
    ap.add_argument("--weight", type=float, default=PUBLISHED_W, help="label weight for --regen re-selection")
    ap.add_argument("--out", default="reselect_regen")
    ap.add_argument("--time-limit", type=float, default=10.0)
    a = ap.parse_args(argv)
    if a.regen:
        return regenerate(a.run, a.regen, Path(a.out), a.time_limit, a.weight)
    if not (RUNS / a.run / "results.jsonl").exists():
        print(f"no saved run {RUNS / a.run}", file=sys.stderr)
        return 2
    lambdas = [float(x) for x in a.lambdas.split(",") if x.strip()]
    P(f"# reselect_label_weight: run {a.run}; offline (no LLM/VLM calls); bootstrap B={a.boot}")
    part_a(a.run, a.boot)
    regen = load_regen(Path(a.regen_log)) if a.run == "A3_test" or a.regen_log != str(REGEN_LOG) else {}
    part_b(a.run, a.boot, regen)
    if regen:
        pools = equal_pools(a.run, regen)
        part_c(pools, lambdas, a.boot)
        part_d(pools, a.boot)
        part_e(pools, regen, a.boot)
    else:
        P("\n## C-E  equal-pool sections skipped: no regenerated equal pools for this run (pass --regen-log)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
