"""Round-9 Statistical Analysis, Paired Hypothesis Tests, and Publication Table Generator (`scripts/r9/analyze_r9.py`).

Computes across all evaluated Round-9 benchmark JSONL logs (`runs/r9/<split>/<arm>.jsonl`):
  * Family 1 (Certification): `Valid_X %` (`deliverable`), `Valid_AM %` (`valid_amschem`: `deliverable and R_overlap==0`);
  * Family 2 (Topology & Convention Fidelity): `DF_X` (all pairs, failures=0), `DF_X_ok`, `S_rel`, `S_orient`,
    `port_side`, `LabelF1`, `SymComp` (`phi_sym`);
  * Family 3 (Geometric Readability): `crossings`, `S_cross`, `bends`, `S_bend`, `R_overlap`, `util`;
  * Family 5 (Efficiency): `calls`, `out_tokens`, `time_s`;
  * Exact paired differences (`VERIAS - baseline` and `VERIAS - ablation`), 10,000-resample bootstrap 95% confidence
    intervals, two-sided Wilcoxon signed-rank `p`-values, Wins/Ties/Losses (`W/T/L`), and Holm-Bonferroni adjusted
    `p_holm` across all baselines/ablations;
  * AMSchem Table II exact format (`Easy <=9`, `Medium 10-19`, `Hard >=20` devices on `Core40`);
  * B3 (`ALIGN-50`) breakdown by view (`hierarchical` 39 vs `flattened` 11) and size bin (`<=10`, `11-25`, `26-63`,
    `64-978` devices).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[2]


def load_jsonl(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["pair"]] = r
    return out


def pair_metric(r: dict | None, key: str) -> float | None:
    if r is None:
        return 0.0 if key in (
            "Valid_X", "Valid_AM", "DF_X", "S_AM", "S_cross", "S_bend", "S_rel", "S_orient",
            "LabelF1", "Planarity", "ZeroCross",
        ) else None
    deliv = bool(r.get("deliverable") and not r.get("error"))
    valid_am = bool(deliv and (r.get("amschem") or {}).get("valid_amschem", r.get("valid_amschem", False)))
    if key == "Valid_X":
        return 100.0 if deliv else 0.0
    if key == "Valid_AM":
        return 100.0 if valid_am else 0.0
    if key == "DF_X":
        return float((r.get("df_named") or {}).get("DF_X") or 0.0) if deliv else 0.0
    if key in ("S_cross", "S_bend", "S_rel", "S_orient"):
        return float((r.get("amschem") or {}).get(key) or 0.0) if valid_am else 0.0
    if key == "S_AM":
        if not valid_am:
            return 0.0
        am = r.get("amschem") or {}
        return 0.25 * (
            float(am.get("S_cross") or 0.0)
            + float(am.get("S_bend") or 0.0)
            + float(am.get("S_rel") or 0.0)
            + float(am.get("S_orient") or 0.0)
        )
    if key == "Planarity":
        if not valid_am:
            return 0.0
        c = (r.get("amschem") or {}).get("crossings")
        return 1.0 / (1.0 + float(c)) if c is not None else 0.0
    if key == "ZeroCross":
        if not valid_am:
            return 0.0
        c = (r.get("amschem") or {}).get("crossings")
        return 100.0 if (c is not None and float(c) <= 1e-9) else 0.0
    if key == "LabelF1":
        v = r.get("label_f1")
        return float(v) if (deliv and v is not None) else (0.0 if not deliv else None)
    if key == "port_side":
        ps = (r.get("df_named") or {}).get("terms", {}).get("port_side")
        if isinstance(ps, dict):
            ps = ps.get("score")
        return float(ps) if (deliv and ps is not None) else None
    if key == "SymComp":
        sc = (r.get("readability") or {}).get("phi_sym")
        return float(sc) if (deliv and sc is not None) else None
    if key in ("crossings", "bends", "R_overlap"):
        v = (r.get("amschem") or {}).get(key)
        return float(v) if (deliv and v is not None) else None
    if key == "util":
        v = (r.get("compact") or {}).get("util")
        return float(v) if (deliv and v is not None) else None
    if key == "time_s":
        return float(r.get("time") or 0.0)
    if key == "calls":
        return float(r.get("calls") or 0.0)
    if key == "out_tokens":
        return float(r.get("out_tokens") or 0.0)
    return None


def summarize_arm(recs: dict[str, dict], pids: list[str]) -> dict:
    keys = (
        "Valid_X", "Valid_AM", "DF_X", "S_AM", "S_cross", "S_bend", "S_rel", "S_orient",
        "Planarity", "ZeroCross", "LabelF1", "port_side", "SymComp", "crossings", "bends", "R_overlap", "util",
        "calls", "out_tokens", "time_s",
    )
    out: dict = {"n": len(pids), "ran": sum(p in recs for p in pids)}
    for k in keys:
        vals = [pair_metric(recs.get(p), k) for p in pids]
        clean = [v for v in vals if v is not None and not math.isnan(v)]
        out[k] = round(float(np.mean(clean)), 4) if clean else None
    return out


def paired_test(recs_a: dict[str, dict], recs_b: dict[str, dict], pids: list[str], key: str = "DF_X",
                n_boot: int = 10000, seed: int = 0) -> dict:
    diffs = []
    for p in pids:
        va = pair_metric(recs_a.get(p), key)
        vb = pair_metric(recs_b.get(p), key)
        if va is not None and vb is not None:
            diffs.append(va - vb)
    arr = np.array(diffs, dtype=float)
    n = len(arr)
    if n == 0:
        return {"n": 0}
    mean_d = float(np.mean(arr))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = np.mean(arr[idx], axis=1)
    ci_lo, ci_hi = float(np.percentile(boot_means, 2.5)), float(np.percentile(boot_means, 97.5))
    nz = arr[np.abs(arr) > 1e-9]
    if len(nz) >= 1:
        try:
            _, p_val = wilcoxon(nz, zero_method="wilcox", alternative="two-sided")
            p_val = float(p_val)
        except Exception:  # noqa: BLE001
            p_val = 1.0
    else:
        p_val = 1.0
    wins = int(np.sum(arr > 1e-9))
    losses = int(np.sum(arr < -1e-9))
    ties = n - wins - losses
    return {
        "n": n,
        "mean_diff": round(mean_d, 5),
        "ci95": [round(ci_lo, 5), round(ci_hi, 5)],
        "w_t_l": f"{wins}/{ties}/{losses}",
        "p_wilcoxon": p_val,
    }


def holm_bonferroni(p_values: list[float]) -> list[float]:
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adj = [1.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, p_values[idx] * (m - rank))
        running_max = max(running_max, val)
        adj[idx] = running_max
    return adj


def core40_tier_breakdown(recs_by_arm: dict[str, dict[str, dict]]) -> dict:
    man = json.loads((ROOT / "data/r8_core40/manifest.json").read_text())["pairs"]
    tiers = {
        "Easy": [r["id"] for r in man if r["n_dev"] <= 9],
        "Medium": [r["id"] for r in man if 10 <= r["n_dev"] <= 19],
        "Hard": [r["id"] for r in man if r["n_dev"] >= 20],
        "All": [r["id"] for r in man],
    }
    out = {}
    for arm, recs in recs_by_arm.items():
        out[arm] = {tname: summarize_arm(recs, tids) for tname, tids in tiers.items()}
    return out


def align50_breakdown(recs_by_arm: dict[str, dict[str, dict]]) -> dict:
    man = json.loads((ROOT / "data/r8_align/manifest.json").read_text())["pairs"]
    groups = {
        "All": [r["id"] for r in man],
        "Hierarchical": [r["id"] for r in man if r["view"] == "hierarchical"],
        "Flattened": [r["id"] for r in man if r["view"] == "flattened"],
        "<=10": [r["id"] for r in man if r["n_dev"] <= 10],
        "11-25": [r["id"] for r in man if 11 <= r["n_dev"] <= 25],
        "26-63": [r["id"] for r in man if 26 <= r["n_dev"] <= 63],
        ">63": [r["id"] for r in man if r["n_dev"] >= 64],
    }
    out = {}
    for arm, recs in recs_by_arm.items():
        out[arm] = {gname: summarize_arm(recs, gids) for gname, gids in groups.items()}
    return out


def format_markdown_table(split: str, summary_by_arm: dict[str, dict], paired_vs_ref: dict[str, dict], ref_arm: str) -> str:
    lines = [
        f"# Round-9 Summary: `{split}` (reference arm: `{ref_arm}`)",
        "",
        "| Arm | N | Valid_X % | Valid_AM % | DF-X | S_AM | S_rel | S_orient | S_bend | S_cross | R_overlap | LabelF1 | Crossings | Bends | Calls | Time(s) | ΔDF-X vs Ref | 95% CI | W/T/L | p_Holm |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    fmt = lambda v, d=3: "–" if v is None else f"{v:.{d}f}"
    for arm, s in summary_by_arm.items():
        pt = paired_vs_ref.get(arm)
        if pt and pt.get("n"):
            d_str = f"{pt['mean_diff']:+.4f}"
            ci_str = f"[{pt['ci95'][0]:+.4f}, {pt['ci95'][1]:+.4f}]"
            wtl = pt["w_t_l"]
            ph = f"{pt['p_holm']:.2e}" if pt.get("p_holm") is not None else "–"
        else:
            d_str = ci_str = wtl = ph = "–"
        lines.append(
            f"| {arm} | {s['n']} | {fmt(s['Valid_X'],1)} | {fmt(s['Valid_AM'],1)} | {fmt(s['DF_X'],4)} | "
            f"{fmt(s.get('S_AM'),4)} | {fmt(s['S_rel'],4)} | {fmt(s['S_orient'],4)} | "
            f"{fmt(s['S_bend'],4)} | {fmt(s['S_cross'],4)} | {fmt(s.get('R_overlap'),3)} | "
            f"{fmt(s['LabelF1'],3)} | {fmt(s['crossings'],2)} | {fmt(s['bends'],2)} | {fmt(s['calls'],2)} | "
            f"{fmt(s['time_s'],2)} | {d_str} | {ci_str} | {wtl} | {ph} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-root", default=str(ROOT / "runs/r9"))
    ap.add_argument("--split", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--ref-arm", default="verias")
    ap.add_argument("--ids-subset", default="")
    ap.add_argument("--out-prefix", required=True, help="Writes <out_prefix>.json and <out_prefix>.md")
    args = ap.parse_args()

    from run_verias_bench import select_pair_ids  # type: ignore

    pids = select_pair_ids(args.split, subset=args.ids_subset)
    arms = [x.strip() for x in args.arms.split(",") if x.strip()]
    rroot = Path(args.runs_root) / args.split
    recs_by_arm = {arm: load_jsonl(rroot / f"{arm}.jsonl") for arm in arms}
    summary_by_arm = {arm: summarize_arm(recs_by_arm[arm], pids) for arm in arms}

    ref_arm = args.ref_arm
    paired_metric = "Valid_AM" if args.split == "align" else "DF_X"
    paired_vs_ref: dict[str, dict] = {}
    paired_vs_ref_sam: dict[str, dict] = {}
    other_arms = [a for a in arms if a != ref_arm and recs_by_arm.get(a)]
    raw_ps = []
    raw_ps_sam = []
    for a in other_arms:
        pt = paired_test(recs_by_arm[ref_arm], recs_by_arm[a], pids, key=paired_metric)
        paired_vs_ref[a] = pt
        raw_ps.append(pt.get("p_wilcoxon", 1.0))
        if args.split != "align":
            pt_s = paired_test(recs_by_arm[ref_arm], recs_by_arm[a], pids, key="S_AM")
            paired_vs_ref_sam[a] = pt_s
            raw_ps_sam.append(pt_s.get("p_wilcoxon", 1.0))
    if raw_ps:
        adj_ps = holm_bonferroni(raw_ps)
        for a, ph in zip(other_arms, adj_ps):
            paired_vs_ref[a]["p_holm"] = ph
    if raw_ps_sam:
        adj_ps_sam = holm_bonferroni(raw_ps_sam)
        for a, ph in zip(other_arms, adj_ps_sam):
            paired_vs_ref_sam[a]["p_holm"] = ph

    payload: dict = {
        "split": args.split,
        "subset": args.ids_subset or "all",
        "n_pairs": len(pids),
        "reference_arm": ref_arm,
        "paired_metric": paired_metric,
        "summary": summary_by_arm,
        "paired_vs_reference": paired_vs_ref,
        "paired_vs_reference_sam": paired_vs_ref_sam,
    }
    if args.split == "core40":
        payload["core40_tiers"] = core40_tier_breakdown(recs_by_arm)
    if args.split == "align":
        payload["align_groups"] = align50_breakdown(recs_by_arm)

    out_p = Path(args.out_prefix)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.with_suffix(".json").write_text(json.dumps(payload, indent=2))
    md = format_markdown_table(f"{args.split}:{args.ids_subset or 'all'}", summary_by_arm, paired_vs_ref, ref_arm)
    out_p.with_suffix(".md").write_text(md)
    print(md, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
