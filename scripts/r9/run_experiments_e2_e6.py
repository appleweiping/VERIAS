"""Analytical Studies E2 (Mechanism Attribution), E4 (Scaling 3..978 Devices), and E6 (Permutation/Re-Indexing Invariance & Multi-Seed Stability).

Writes:
  * `results/r9/e6_invariance_and_stability.json`
  * `results/r9/e4_scaling_curve.json`
  * `results/r9/e2_mechanism_diagnostics.json`
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "N2S_CPSAT_WORKERS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import random
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import amschem_metrics as AM  # noqa: E402
from n2s import fidelity as F  # noqa: E402
from n2s.benches import BENCH, reference  # noqa: E402
from n2s.netlist import is_ground, is_supply  # noqa: E402
from n2s.prior import LayoutPrior  # noqa: E402
from n2s.spectral_prior import SpectralPrior  # noqa: E402
from n2s.studio.session import Session  # noqa: E402
from n2s.verias import run_verias_zero  # noqa: E402


def shuffle_and_reindex_spice_deck(deck_text: str, seed: int = 42) -> tuple[str, dict[str, str]]:
    """Permute card order inside the top `.subckt` and reverse device numeric indices (`M1..Mk -> M_k..M_1`)."""
    from n2s.netlist import _join_continuations

    rng = random.Random(seed)
    lines = _join_continuations(deck_text)
    # Find last .subckt block (or top-level cards if flat)
    sub_starts = [i for i, ln in enumerate(lines) if ln.strip().lower().startswith(".subckt")]
    if sub_starts:
        s_idx = sub_starts[-1]
        e_idx = next((i for i in range(s_idx + 1, len(lines)) if lines[i].strip().lower().startswith(".ends")), len(lines))
        prefix_lines = lines[: s_idx + 1]
        body_lines = lines[s_idx + 1 : e_idx]
        suffix_lines = lines[e_idx:]
    else:
        prefix_lines, body_lines, suffix_lines = [], [], []
        for ln in lines:
            st = ln.strip()
            if not st or st.startswith(("*", ".")):
                if st.lower().startswith(".end"):
                    suffix_lines.append(ln)
                else:
                    prefix_lines.append(ln)
            else:
                body_lines.append(ln)

    dev_cards = []
    other_body = []
    by_letter: dict[str, list[tuple[int, str, list[str]]]] = {}
    for ln in body_lines:
        toks = ln.strip().split()
        if not toks or toks[0].startswith(("*", ".")):
            other_body.append(ln)
            continue
        orig_name = toks[0]
        letter = orig_name[0].upper()
        idx_c = len(dev_cards)
        dev_cards.append((orig_name, toks))
        by_letter.setdefault(letter, []).append((idx_c, orig_name, toks))

    rename: dict[str, str] = {}
    for letter, items in by_letter.items():
        m = len(items)
        for pos, (_ic, orig_name, _toks) in enumerate(items):
            # Reverse numbering to break any M1 < M2 index heuristic
            rename[orig_name] = f"{letter}perm{m - pos}"

    permuted_cards = []
    for orig_name, toks in dev_cards:
        new_toks = list(toks)
        new_toks[0] = rename[orig_name]
        # Also update coupled inductor references on K cards if any
        if orig_name[0].upper() == "K" and len(new_toks) >= 3:
            new_toks[1] = rename.get(new_toks[1], new_toks[1])
            new_toks[2] = rename.get(new_toks[2], new_toks[2])
        permuted_cards.append(" ".join(new_toks))
    rng.shuffle(permuted_cards)
    out_deck = "\n".join(prefix_lines + other_body + permuted_cards + suffix_lines) + "\n"
    return out_deck, rename


_SP_CACHE = None
_LP_CACHE = None
_ORIG_VZ0: dict[str, float] | None = None
_ORIG_LP0: dict[str, float] | None = None


def _get_models_and_orig():
    global _SP_CACHE, _LP_CACHE, _ORIG_VZ0, _ORIG_LP0
    if _SP_CACHE is None:
        _SP_CACHE = SpectralPrior.load(ROOT / "models/r9/spectral_prior.pkl")
    if _LP_CACHE is None:
        _LP_CACHE = LayoutPrior.load(ROOT / "models/r7/layout_prior.pkl")
    if _ORIG_VZ0 is None:
        _ORIG_VZ0 = {}
        f_vz = ROOT / "runs/r9/core40/verias_zero.jsonl"
        if f_vz.exists():
            for ln in f_vz.read_text().splitlines():
                if ln.strip():
                    r = json.loads(ln)
                    _ORIG_VZ0[r["pair"]] = float((r.get("df_named") or {}).get("DF_X") or 0.0) if r.get("deliverable") else 0.0
    if _ORIG_LP0 is None:
        _ORIG_LP0 = {}
        f_lp = ROOT / "runs/r9/core40/prior.jsonl"
        if f_lp.exists():
            for ln in f_lp.read_text().splitlines():
                if ln.strip():
                    r = json.loads(ln)
                    _ORIG_LP0[r["pair"]] = float((r.get("df_named") or {}).get("DF_X") or 0.0) if r.get("deliverable") else 0.0
    return _SP_CACHE, _LP_CACHE, _ORIG_VZ0, _ORIG_LP0


def _eval_perm_single(idx_pid: tuple[int, str]) -> dict:
    idx, pid = idx_pid
    sp, lp, orig_vz, orig_lp = _get_models_and_orig()
    deck = (BENCH / pid / "input.sp").read_text()
    ref = reference(pid)
    perm_deck, rename = shuffle_and_reindex_spice_deck(deck, seed=100 + idx)
    inv_map = {new_nm: orig_nm for orig_nm, new_nm in rename.items()}
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        if pid in orig_vz and pid in orig_lp:
            vz0 = orig_vz[pid]
            lp0 = orig_lp[pid]
        else:
            s0 = Session(deck, td_p / "s0", pid, render=False, time_limit=2.5)
            rz0 = run_verias_zero(s0, prior=sp)
            dr_vz0 = s0.drawing(rz0["winner_version"])
            ident0 = {n: n for n in dr_vz0.devices if n in ref.devices}
            vz0 = float(F.score(dr_vz0, ref, ident0)["DF_X"])
            vp0 = s0.from_plan({"relations": lp.relations(s0.circuit, s0.st, tau=0.70)}, tag="lp0")
            dr_lp0 = s0.drawing(vp0.idx)
            lp0 = float(F.score(dr_lp0, ref, ident0)["DF_X"]) if vp0.deliverable else 0.0

        s1 = Session(perm_deck, td_p / "s1", pid, render=False, time_limit=2.5)
        rz1 = run_verias_zero(s1, prior=sp)
        dr_vz1 = s1.drawing(rz1["winner_version"])
        map1 = {n_perm: inv_map[n_perm] for n_perm in dr_vz1.devices if inv_map.get(n_perm) in ref.devices}
        vz1 = float(F.score(dr_vz1, ref, map1)["DF_X"]) if rz1["deliverable"] else 0.0

        vp1 = s1.from_plan({"relations": lp.relations(s1.circuit, s1.st, tau=0.70)}, tag="lp1")
        dr_lp1 = s1.drawing(vp1.idx)
        lp1 = float(F.score(dr_lp1, ref, map1)["DF_X"]) if vp1.deliverable else 0.0
    return {"pid": pid, "vz0": vz0, "vz1": vz1, "lp0": lp0, "lp1": lp1}


def _eval_seed_single(sd_pid: tuple[int, str]) -> dict:
    sd, pid = sd_pid
    sp, _, _, _ = _get_models_and_orig()
    deck = (BENCH / pid / "input.sp").read_text()
    ref = reference(pid)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        ss = Session(deck, td_p / "sd", pid, render=False, time_limit=2.0)
        plan = sp.propose_plan(ss.circuit, ss.st)
        plan["pin_align"] = True
        plan["text_clear"] = True
        v = ss.from_plan(plan, tag=f"s{sd}", seed=sd)
        dr = ss.drawing(v.idx)
        am = AM.scores(dr, ref, deliverable=bool(v.deliverable))
        ident = {n: n for n in dr.devices if n in ref.devices}
        dfx = float(F.score(dr, ref, ident)["DF_X"]) if v.deliverable else 0.0
        val = 100.0 if am.get("valid_amschem") else 0.0
        scx = float(am.get("S_cross") or 0.0) if am.get("valid_amschem") else 0.0
        sbd = float(am.get("S_bend") or 0.0) if am.get("valid_amschem") else 0.0
        pln = 1.0 / (1.0 + float(am.get("crossings") or 0.0)) if am.get("valid_amschem") else 0.0
    return {"seed": sd, "pid": pid, "DF_X": dfx, "Valid_AM": val, "S_cross": scx, "S_bend": sbd, "Planarity": pln}


def run_e6_invariance_and_stability(mode: str = "e6", jobs: int = 2) -> dict:
    import concurrent.futures as cf
    import multiprocessing as mp
    spawn_ctx = mp.get_context("spawn")

    man = json.loads((ROOT / "data/r8_core40/manifest.json").read_text())["pairs"]
    pids = [r["id"] for r in man]
    out_p = ROOT / "results/r9/e6_invariance_and_stability.json"
    out: dict = json.loads(out_p.read_text()) if out_p.exists() else {}
    cache_dir = ROOT / "runs/r9"
    cache_dir.mkdir(parents=True, exist_ok=True)

    if mode in ("e6", "e6_perm"):
        perm_cache = cache_dir / "e6_perm_cache.jsonl"
        done_perm: dict[str, dict] = {}
        if perm_cache.exists():
            for ln in perm_cache.read_text().splitlines():
                if ln.strip():
                    r = json.loads(ln)
                    done_perm[r["pid"]] = r
        todo = [(idx, pid) for idx, pid in enumerate(pids) if pid not in done_perm]
        if todo:
            with perm_cache.open("a") as fh, cf.ProcessPoolExecutor(max_workers=jobs, mp_context=spawn_ctx) as ex:
                futs = [ex.submit(_eval_perm_single, item) for item in todo]
                for fut in cf.as_completed(futs):
                    r = fut.result()
                    done_perm[r["pid"]] = r
                    fh.write(json.dumps(r) + "\n")
                    fh.flush()
        rows = [done_perm[pid] for pid in pids]
        vzero_orig = [r["vz0"] for r in rows]
        vzero_perm = [r["vz1"] for r in rows]
        lprior_orig = [r["lp0"] for r in rows]
        lprior_perm = [r["lp1"] for r in rows]
        vz_diff = np.array(vzero_perm) - np.array(vzero_orig)
        lp_diff = np.array(lprior_perm) - np.array(lprior_orig)
        out["permutation_reindexing_core40"] = {
            "n_circuits": len(pids),
            "verias_zero": {
                "orig_dfx": round(float(np.mean(vzero_orig)), 4),
                "permuted_reindexed_dfx": round(float(np.mean(vzero_perm)), 4),
                "mean_delta": round(float(np.mean(vz_diff)), 4),
                "mean_abs_drift": round(float(np.mean(np.abs(vz_diff))), 4),
            },
            "legacy_prior": {
                "orig_dfx": round(float(np.mean(lprior_orig)), 4),
                "permuted_reindexed_dfx": round(float(np.mean(lprior_perm)), 4),
                "mean_delta": round(float(np.mean(lp_diff)), 4),
                "mean_abs_drift": round(float(np.mean(np.abs(lp_diff))), 4),
            },
        }
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(out, indent=2))

    if mode in ("e6", "e6_seeds"):
        seed_cache = cache_dir / "e6_seeds_cache.jsonl"
        done_seeds: dict[tuple[int, str], dict] = {}
        if seed_cache.exists():
            for ln in seed_cache.read_text().splitlines():
                if ln.strip():
                    r = json.loads(ln)
                    done_seeds[(int(r["seed"]), r["pid"])] = r
        todo_s = [(sd, pid) for sd in range(5) for pid in pids if (sd, pid) not in done_seeds]
        if todo_s:
            with seed_cache.open("a") as fh, cf.ProcessPoolExecutor(max_workers=jobs, mp_context=spawn_ctx) as ex:
                futs = [ex.submit(_eval_seed_single, item) for item in todo_s]
                for fut in cf.as_completed(futs):
                    r = fut.result()
                    done_seeds[(int(r["seed"]), r["pid"])] = r
                    fh.write(json.dumps(r) + "\n")
                    fh.flush()
        srows = [done_seeds[(sd, pid)] for sd in range(5) for pid in pids]
        seed_metrics = []
        for sd in range(5):
            sub = [r for r in srows if r["seed"] == sd]
            seed_metrics.append({
                "seed": sd,
                "Valid_AM": round(float(np.mean([r["Valid_AM"] for r in sub])), 3),
                "DF_X": round(float(np.mean([r["DF_X"] for r in sub])), 4),
                "Planarity": round(float(np.mean([r["Planarity"] for r in sub])), 4),
                "S_cross": round(float(np.mean([r["S_cross"] for r in sub])), 4),
                "S_bend": round(float(np.mean([r["S_bend"] for r in sub])), 4),
            })
        out["multi_seed_stability_core40"] = {
            "seeds": seed_metrics,
            "DF_X_mean": round(float(np.mean([m["DF_X"] for m in seed_metrics])), 4),
            "DF_X_std": round(float(np.std([m["DF_X"] for m in seed_metrics])), 5),
            "Planarity_mean": round(float(np.mean([m["Planarity"] for m in seed_metrics])), 4),
            "Planarity_std": round(float(np.std([m["Planarity"] for m in seed_metrics])), 5),
            "S_cross_mean": round(float(np.mean([m["S_cross"] for m in seed_metrics])), 4),
            "S_cross_std": round(float(np.std([m["S_cross"] for m in seed_metrics])), 5),
            "Valid_AM_mean": round(float(np.mean([m["Valid_AM"] for m in seed_metrics])), 2),
            "Valid_AM_std": round(float(np.std([m["Valid_AM"] for m in seed_metrics])), 3),
        }
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(out, indent=2))
    return out


def build_e2_and_e4_from_logs(runs_root: Path) -> tuple[dict, dict]:
    """Extract E2 mechanism diagnostics and E4 scaling curves across Core40, test_ablation, and ALIGN-50 logs."""
    e2: dict = {}
    for split_name in ("core40", "test"):
        vf = runs_root / split_name / "verias.jsonl"
        if not vf.exists():
            vf = runs_root / split_name / "verias_zero.jsonl"
        if not vf.exists():
            continue
        recs = [json.loads(ln) for ln in vf.read_text().splitlines() if ln.strip()]
        nc4_f = runs_root / split_name / "verias_no_c4.jsonl"
        nc4_by_pair = {}
        if nc4_f.exists():
            for ln in nc4_f.read_text().splitlines():
                if ln.strip():
                    rr = json.loads(ln)
                    nc4_by_pair[rr["pair"]] = ((rr.get("verias_diag") or {}).get("candidates") or {}).get("pin_surg_B")
        win_tags = Counter()
        ops_totals = Counter()
        init_cx, fin_cx = [], []
        init_bd, fin_bd = [], []
        for r in recs:
            diag = r.get("verias_diag") or {}
            arb = diag.get("arbitration") or {}
            if arb.get("winner_tag"):
                win_tags[arb["winner_tag"]] += 1
            cand_dict = dict(diag.get("candidates") or {})
            if "pin_surg_B" not in cand_dict and nc4_by_pair.get(r["pair"]):
                cand_dict["pin_surg_B"] = nc4_by_pair[r["pair"]]
            for cname, cres in cand_dict.items():
                if cname in ("pin_surg_B", "spectral_surg") and isinstance(cres, dict):
                    ops = cres.get("ops_summary") or {}
                    for ok, ov in ops.items():
                        if isinstance(ov, list):
                            ops_totals[ok] += len(ov)
                        elif ok == "route_tree_selected" and ov and ov != "centroid":
                            ops_totals["route_tree_nondefault"] += 1
                    im = cres.get("initial_metrics") or {}
                    bm = cres.get("best_metrics") or {}
                    if "crossings" in im and "crossings" in bm:
                        init_cx.append(im["crossings"])
                        fin_cx.append(bm["crossings"])
                        init_bd.append(im["bends"])
                        fin_bd.append(bm["bends"])
        e2[split_name] = {
            "n_records": len(recs),
            "winner_tag_distribution": dict(win_tags),
            "surgical_ops_triggered": dict(ops_totals),
            "surgical_crossings_before": round(float(np.mean(init_cx)), 3) if init_cx else None,
            "surgical_crossings_after": round(float(np.mean(fin_cx)), 3) if fin_cx else None,
            "surgical_bends_before": round(float(np.mean(init_bd)), 3) if init_bd else None,
            "surgical_bends_after": round(float(np.mean(fin_bd)), 3) if fin_bd else None,
        }

    # E4: Scaling curve across device count bins from Core40 + Test + ALIGN
    man_map = {}
    for mpath in ("data/r7_bench/manifest.json", "data/r8_core40/manifest.json", "data/r8_align/manifest.json"):
        mp = ROOT / mpath
        if mp.exists():
            for row in json.loads(mp.read_text())["pairs"]:
                man_map[row["id"]] = row.get("n_dev") or row.get("devices") or 0

    bins = [("1-9", 1, 9), ("10-24", 10, 24), ("25-63", 25, 63), ("64-200", 64, 200), ("201-978", 201, 2000)]
    e4: dict = {}
    for arm in ("verias", "verias_zero", "rules", "elk", "weave"):
        all_recs = []
        for sp_nm in ("core40", "test", "align"):
            lf = runs_root / sp_nm / f"{arm}.jsonl"
            if lf.exists():
                all_recs.extend(json.loads(ln) for ln in lf.read_text().splitlines() if ln.strip())
        if not all_recs:
            continue
        e4[arm] = {}
        for bname, lo, hi in bins:
            sub = [r for r in all_recs if lo <= int(man_map.get(r["pair"], 0)) <= hi]
            if not sub:
                continue
            ok_sub = [r for r in sub if r.get("deliverable")]
            e4[arm][bname] = {
                "n": len(sub),
                "Valid_X_pct": round(100.0 * len(ok_sub) / len(sub), 2),
                "Valid_AM_pct": round(100.0 * sum(bool(r.get("valid_amschem")) for r in sub) / len(sub), 2),
                "mean_time_s": round(float(np.mean([r.get("time", 0.0) for r in sub])), 2),
                "mean_crossings": round(float(np.mean([(r.get("amschem") or {}).get("crossings", 0) for r in ok_sub])), 2) if ok_sub else None,
                "mean_bends": round(float(np.mean([(r.get("amschem") or {}).get("bends", 0) for r in ok_sub])), 2) if ok_sub else None,
            }

    (ROOT / "results/r9/e2_mechanism_diagnostics.json").write_text(json.dumps(e2, indent=2))
    (ROOT / "results/r9/e4_scaling_curve.json").write_text(json.dumps(e4, indent=2))
    return e2, e4


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["e6", "e6_perm", "e6_seeds", "e2_e4", "all"], default="all")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--runs-root", default=str(ROOT / "runs/r9"))
    args = ap.parse_args()

    if args.mode in ("e6", "e6_perm", "e6_seeds", "all"):
        m_arg = "e6" if args.mode == "all" else args.mode
        res_e6 = run_e6_invariance_and_stability(mode=m_arg, jobs=args.jobs)
        print("[E6 DONE]", json.dumps(res_e6, indent=2), flush=True)
    if args.mode in ("e2_e4", "all"):
        e2, e4 = build_e2_and_e4_from_logs(Path(args.runs_root))
        print("[E2 DONE]", json.dumps(e2, indent=2), flush=True)
        print("[E4 DONE]", json.dumps(e4, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
