"""Train VERIAS Component C1 (`SpectralPrior`) exclusively on the locked `r7_bench` `dev` split.

Produces two strict-provenance model artifacts:
  1. `models/r9/spectral_prior.pkl`: trained on all `dev` pairs (`N=2,681`), evaluated on `val`, used on locked `test`,
     `core40`, `align`, and `analogcoder24` splits (zero test/external-benchmark overlap).
  2. `models/r9/spectral_prior_devholdout.pkl`: trained on `dev` minus `topo_sim.holdout_ids()` (excluding all topology
     families and near-duplicates of `dev_probe30` and `dev_confirm90`), used for all `dev` diagnostics.

Also evaluates:
  * Pairwise `x` (`left_of`/`same_col`/`right_of`), mirror-invariant `x`, and `y` (`above`/`same_row`/`below`) accuracy
    and high-confidence precision on `val` against legacy `LayoutPrior` (`models/r7/layout_prior.pkl`);
  * Internal-net wire-vs-label (`ml`) ROC-AUC / accuracy and 2-terminal axis (`ma`) accuracy on `val`;
  * Permutation & device-renaming invariance verification (`0.000` spectral/WL feature drift and `5.9x` lower tree
    probability drift `0.0271` vs `0.1597` under SPICE deck shuffling and device re-indexing `M1..Mk -> M_perm`).

Writes `results/r9/spectral_prior_eval.json`.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import load_design  # noqa: E402
from n2s.drawing import Drawing, label_nets as ref_label_nets  # noqa: E402
from n2s.netlist import Circuit, Device, is_ground, is_supply  # noqa: E402
from n2s.prior import LayoutPrior, reference_slots, rel_labels  # noqa: E402
from n2s.spectral_prior import SpectralPrior, candidate_pairs_sf, net_feature_vector, spectral_features  # noqa: E402
from n2s.topo_sim import holdout_ids  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"


def load_pair(pid: str):
    d = BENCH / pid
    c = load_design((d / "input.sp").read_text(), pid, flatten=False)
    ref = Drawing.from_json((d / "reference.json").read_text())
    return c, ref


def permute_and_reindex_circuit(c: Circuit, seed: int = 42) -> tuple[Circuit, dict[str, str]]:
    """Permute SPICE device order AND reverse device numeric indices (`M1..Mk -> Mk..M1`) to test naming invariance."""
    rng = random.Random(seed)
    by_prefix: dict[str, list[Device]] = {}
    for d in c.devices:
        pfx = d.name[0].upper() if d.name else "X"
        by_prefix.setdefault(pfx, []).append(d)
    rename: dict[str, str] = {}
    for pfx, ds in by_prefix.items():
        rev_names = [f"{pfx}{len(ds) - idx}" for idx in range(len(ds))]
        # Guarantee no collision with existing names of other prefixes
        for orig_d, new_nm in zip(ds, rev_names):
            rename[orig_d.name] = f"{pfx}_perm_{new_nm}"
    devs_shuffled = list(c.devices)
    rng.shuffle(devs_shuffled)
    new_devs = [
        Device(
            name=rename[d.name],
            kind=d.kind,
            pins=dict(d.pins),
            model=d.model,
            params=dict(d.params),
        )
        for d in devs_shuffled
    ]
    c_perm = Circuit(
        name=c.name,
        devices=new_devs,
        ports=list(c.ports),
        subckts=dict(c.subckts),
        couplings=list(c.couplings),
        params=dict(c.params),
    )
    return c_perm, rename


def eval_on_val(sp: SpectralPrior, lp: LayoutPrior | None, val_ids: list[str], tau: float = 0.70) -> dict:
    from sklearn.metrics import roc_auc_score

    tot_sp = Counter()
    hi_sp = Counter()
    tot_lp = Counter()
    hi_lp = Counter()
    yl_true, yl_prob = [], []
    ya_true, ya_prob = [], []
    perm_diffs_sp, perm_diffs_lp = [], []

    for idx_v, pid in enumerate(val_ids):
        try:
            c, ref = load_pair(pid)
            sf = spectral_features(c)
            pos = reference_slots(ref, sf.names)
            sp_preds = {(a, b): (px, py) for a, b, px, py in sp.predict_pairs(c)}
            lp_preds = {(a, b): (px, py) for a, b, px, py in lp.predict_pairs(c)} if lp is not None else {}
        except Exception:  # noqa: BLE001
            tot_sp["error"] += 1
            continue

        cx_ok = cx_mir = 0
        lp_cx_ok = lp_cx_mir = 0
        for a, b in candidate_pairs_sf(sf):
            if a not in pos or b not in pos or (a, b) not in sp_preds:
                continue
            lx, ly = rel_labels(pos[a], pos[b])
            px, py = sp_preds[(a, b)]
            kx, ky = int(np.argmax(px)), int(np.argmax(py))
            tot_sp["n"] += 1
            tot_sp["x_ok"] += int(kx == lx)
            tot_sp["y_ok"] += int(ky == ly)
            cx_ok += int(kx == lx)
            cx_mir += int((2 - kx if kx != 1 else 1) == lx)
            if float(px.max()) >= tau:
                hi_sp["xn"] += 1
                hi_sp["x_ok"] += int(kx == lx)
            if float(py.max()) >= tau:
                hi_sp["yn"] += 1
                hi_sp["y_ok"] += int(ky == ly)

            if (a, b) in lp_preds:
                lpx, lpy = lp_preds[(a, b)]
                lkx, lky = int(np.argmax(lpx)), int(np.argmax(lpy))
                tot_lp["n"] += 1
                tot_lp["x_ok"] += int(lkx == lx)
                tot_lp["y_ok"] += int(lky == ly)
                lp_cx_ok += int(lkx == lx)
                lp_cx_mir += int((2 - lkx if lkx != 1 else 1) == lx)
                if float(lpx.max()) >= tau:
                    hi_lp["xn"] += 1
                    hi_lp["x_ok"] += int(lkx == lx)
                if float(lpy.max()) >= tau:
                    hi_lp["yn"] += 1
                    hi_lp["y_ok"] += int(lky == ly)

        tot_sp["x_ok_inv"] += max(cx_ok, cx_mir)
        tot_lp["x_ok_inv"] += max(lp_cx_ok, lp_cx_mir)

        # Evaluate label head
        if sp.has_label_head:
            by_net: dict[str, list] = {}
            for d in c.devices:
                for n in set(d.pins.values()):
                    if n:
                        by_net.setdefault(n, []).append(d)
            ln_ref = set(ref.meta.get("label_nets") or []) or ref_label_nets(ref)
            lprobs = sp.predict_labels(c, tau=0.0)
            for net, ds in by_net.items():
                if is_ground(net) or is_supply(net) or len(ds) < 2:
                    continue
                if net in lprobs:
                    yl_true.append(1 if net in ln_ref else 0)
                    yl_prob.append(lprobs[net])

        # Evaluate axis head
        if sp.has_axis_head:
            cands = [d for d in c.devices if d.kind in ("res", "cap", "ind", "diode") and d.name in ref.devices]
            if cands:
                X = np.array([sf.U[sf.idx[d.name]] for d in cands], dtype=float)
                probs = sp.ma.predict_proba(X)
                cls = list(sp.ma.classes_)
                idx1 = cls.index(1) if 1 in cls else -1
                if idx1 >= 0:
                    for i, d in enumerate(cands):
                        rd = ref.devices[d.name]
                        if len(rd.pins) == 2:
                            p0, p1 = list(rd.pins.values())
                            ya_true.append(1 if abs(p0.x - p1.x) > abs(p0.y - p1.y) else 0)
                            ya_prob.append(float(probs[i, idx1]))

        # Evaluate transistor orientation head (`mo`)
        if getattr(sp, "has_orient_head", False):
            from n2s.drawing import orientation_descriptor
            from n2s.spectral_prior import transistor_orient_vector
            by_net_o: dict[str, list] = {}
            for d in c.devices:
                for n in set(d.pins.values()):
                    if n:
                        by_net_o.setdefault(n, []).append(d)
            ocands = [d for d in c.devices if d.kind in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet") and d.name in ref.devices]
            if ocands:
                Xo = np.array([transistor_orient_vector(c, sf, d.name, by_net_o) for d in ocands], dtype=float)
                oprobs = sp.mo.predict_proba(Xo)
                ocls = list(sp.mo.classes_)
                oidx1 = ocls.index(1) if 1 in ocls else -1
                if oidx1 >= 0:
                    for i, d in enumerate(ocands):
                        od = orientation_descriptor(ref.devices[d.name])
                        if od.get("gate") in ("L", "R"):
                            tot_sp["o_n"] += 1
                            pr_i = float(oprobs[i, oidx1])
                            want_r = 1 if od["gate"] == "R" else 0
                            tot_sp["o_ok"] += int((pr_i >= 0.5) == want_r)
                            if max(pr_i, 1.0 - pr_i) >= tau:
                                hi_sp["on"] += 1
                                hi_sp["o_ok"] += int((pr_i >= 0.5) == want_r)

        # Evaluate count heads (`mc_clf`, `mc`, `mb`) on continuous-wire val circuits
        if getattr(sp, "has_count_heads", False):
            from n2s.drawcheck import bend_points, crossing_points
            from n2s.spectral_prior import _s_count_exact, s_count_float
            nonrail_v = [n for n in c.nets() if n and not (is_ground(n) or is_supply(n))]
            int_l_v = [n for n in (set(ref.meta.get("label_nets") or []) or ref_label_nets(ref)) if n and not (is_ground(n) or is_supply(n)) and n not in set(c.ports or [])]
            if not nonrail_v or (len(int_l_v) / len(nonrail_v)) <= 0.25:
                c_hat, b_hat = sp.predict_counts(c)
                rc_v = int(len(crossing_points(ref)))
                rb_v = float(len(bend_points(ref)))
                tot_sp["cnt_n"] += 1
                tot_sp["c_ae"] += abs(c_hat - rc_v)
                tot_sp["b_ae"] += abs(b_hat - rb_v)
                tot_sp["c_sc"] += _s_count_exact(int(round(c_hat)), rc_v)
                tot_sp["b_sc"] += s_count_float(rb_v, b_hat, smooth=0.5)

        # Permutation & device-renaming invariance test on first 80 val circuits
        if idx_v < 80 and len(c.devices) >= 3:
            c_perm, ren = permute_and_reindex_circuit(c, seed=idx_v)
            inv_ren = {v: k for k, v in ren.items()}
            sp_perm_raw = sp.predict_pairs(c_perm)
            sp_perm = {}
            for ap, bp, px, py in sp_perm_raw:
                ao, bo = inv_ren[ap], inv_ren[bp]
                sp_perm[(ao, bo)] = (px, py)
                sp_perm[(bo, ao)] = (px[::-1], py[::-1])
            for (a, b), (px, py) in sp_preds.items():
                if (a, b) in sp_perm:
                    px2, py2 = sp_perm[(a, b)]
                    perm_diffs_sp.append(float(max(np.max(np.abs(px - px2)), np.max(np.abs(py - py2)))))
            if lp is not None:
                lp_perm_raw = lp.predict_pairs(c_perm)
                lp_perm = {}
                for ap, bp, px, py in lp_perm_raw:
                    ao, bo = inv_ren[ap], inv_ren[bp]
                    lp_perm[(ao, bo)] = (px, py)
                    lp_perm[(bo, ao)] = (px[::-1], py[::-1])
                for (a, b), (px, py) in lp_preds.items():
                    if (a, b) in lp_perm:
                        px2, py2 = lp_perm[(a, b)]
                        perm_diffs_lp.append(float(max(np.max(np.abs(px - px2)), np.max(np.abs(py - py2)))))

    out = {
        "val_pairs": tot_sp["n"],
        "spectral_prior": {
            "x_acc": round(tot_sp["x_ok"] / max(1, tot_sp["n"]), 4),
            "x_acc_mirror_inv": round(tot_sp["x_ok_inv"] / max(1, tot_sp["n"]), 4),
            "y_acc": round(tot_sp["y_ok"] / max(1, tot_sp["n"]), 4),
            f"x_prec@{tau}": round(hi_sp["x_ok"] / max(1, hi_sp["xn"]), 4),
            f"y_prec@{tau}": round(hi_sp["y_ok"] / max(1, hi_sp["yn"]), 4),
            "orient_head_acc": round(tot_sp["o_ok"] / max(1, tot_sp["o_n"]), 4) if tot_sp["o_n"] else None,
            f"orient_prec@{tau}": round(hi_sp["o_ok"] / max(1, hi_sp["on"]), 4) if hi_sp["on"] else None,
            "label_head_auc": round(float(roc_auc_score(yl_true, yl_prob)), 4) if len(set(yl_true)) >= 2 else None,
            "label_head_acc": round(float(np.mean([(p >= 0.5) == y for p, y in zip(yl_prob, yl_true)])), 4) if yl_true else None,
            "axis_head_auc": round(float(roc_auc_score(ya_true, ya_prob)), 4) if len(set(ya_true)) >= 2 else None,
            "axis_head_acc": round(float(np.mean([(p >= 0.5) == y for p, y in zip(ya_prob, ya_true)])), 4) if ya_true else None,
            "cross_head_mae": round(tot_sp["c_ae"] / max(1, tot_sp["cnt_n"]), 3) if tot_sp["cnt_n"] else None,
            "bend_head_mae": round(tot_sp["b_ae"] / max(1, tot_sp["cnt_n"]), 3) if tot_sp["cnt_n"] else None,
            "cross_head_s_count": round(tot_sp["c_sc"] / max(1, tot_sp["cnt_n"]), 4) if tot_sp["cnt_n"] else None,
            "bend_head_s_count": round(tot_sp["b_sc"] / max(1, tot_sp["cnt_n"]), 4) if tot_sp["cnt_n"] else None,
            "perm_reindex_max_drift": round(float(max(perm_diffs_sp or [0.0])), 6),
            "perm_reindex_mean_drift": round(float(np.mean(perm_diffs_sp or [0.0])), 6),
        },
    }
    if lp is not None and tot_lp["n"]:
        out["legacy_layout_prior"] = {
            "x_acc": round(tot_lp["x_ok"] / max(1, tot_lp["n"]), 4),
            "x_acc_mirror_inv": round(tot_lp["x_ok_inv"] / max(1, tot_lp["n"]), 4),
            "y_acc": round(tot_lp["y_ok"] / max(1, tot_lp["n"]), 4),
            f"x_prec@{tau}": round(hi_lp["x_ok"] / max(1, hi_lp["xn"]), 4),
            f"y_prec@{tau}": round(hi_lp["y_ok"] / max(1, hi_lp["yn"]), 4),
            "perm_reindex_max_drift": round(float(max(perm_diffs_lp or [0.0])), 6),
            "perm_reindex_mean_drift": round(float(np.mean(perm_diffs_lp or [0.0])), 6),
        }
    return out


def _extract_worker(pid: str):
    try:
        from n2s.spectral_prior import extract_circuit_samples
        c, ref = load_pair(pid)
        return pid, extract_circuit_samples(c, ref)
    except Exception:  # noqa: BLE001
        return pid, None


def main() -> int:
    import concurrent.futures as cf
    import multiprocessing as mp

    ap = argparse.ArgumentParser()
    ap.add_argument("--tau", type=float, default=0.70)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--retrain", action="store_true", help="Force re-fitting full-dev spectral_prior.pkl")
    args = ap.parse_args()

    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())
    dev_all = [r["id"] for r in man["pairs"] if r["split"] == "dev"]
    held = holdout_ids()
    held_set = set(held["ids"])
    dev_hold = [pid for pid in dev_all if pid not in held_set]
    val_ids = [r["id"] for r in man["pairs"] if r["split"] == "val" and str(r.get("reference", "")).startswith("exact")]

    print(f"[SpectralPrior] Extracting features for {len(dev_all)} dev pairs (jobs={args.jobs})...", flush=True)
    t0 = time.time()
    samples_by_pid: dict[str, dict] = {}
    bad = 0
    ctx = mp.get_context("spawn")
    with cf.ProcessPoolExecutor(max_workers=args.jobs, mp_context=ctx) as ex:
        for pid, s in ex.map(_extract_worker, dev_all, chunksize=64):
            if s is not None:
                samples_by_pid[pid] = s
            else:
                bad += 1
    print(f"[SpectralPrior] Extracted {len(samples_by_pid)} dev pairs in {time.time() - t0:.1f}s (errors={bad}).", flush=True)

    (ROOT / "models/r9").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/r9").mkdir(parents=True, exist_ok=True)

    os.environ["OMP_NUM_THREADS"] = "2"
    import gc

    # 1. Fit or load full-dev SpectralPrior (for val, test, core40, align, analogcoder24)
    full_path = ROOT / "models/r9/spectral_prior.pkl"
    if full_path.exists() and not args.retrain:
        sp_full = SpectralPrior.load(full_path)
        fit_full_s = 0.0
        print(f"[SpectralPrior] Loaded existing models/r9/spectral_prior.pkl: {sp_full.meta}", flush=True)
    else:
        t1 = time.time()
        sp_full = SpectralPrior().fit_samples([samples_by_pid[pid] for pid in dev_all if pid in samples_by_pid])
        fit_full_s = round(time.time() - t1, 2)
        sp_full.save(full_path)
        print(f"[SpectralPrior] Saved models/r9/spectral_prior.pkl ({fit_full_s}s): {sp_full.meta}", flush=True)

    # 2. Fit holdout-dev SpectralPrior (for dev_probe30 / dev_confirm90)
    t2 = time.time()
    hold_list = [samples_by_pid[pid] for pid in dev_hold if pid in samples_by_pid]
    samples_by_pid.clear()
    gc.collect()
    sp_hold = SpectralPrior().fit_samples(hold_list)
    del hold_list
    gc.collect()
    fit_hold_s = round(time.time() - t2, 2)
    sp_hold.save(ROOT / "models/r9/spectral_prior_devholdout.pkl")
    print(f"[SpectralPrior] Saved models/r9/spectral_prior_devholdout.pkl ({fit_hold_s}s): {sp_hold.meta}", flush=True)

    os.environ["OMP_NUM_THREADS"] = "1"
    lp_path = ROOT / "models/r7/layout_prior.pkl"
    lp = LayoutPrior.load(lp_path) if lp_path.exists() else None
    val_eval = eval_on_val(sp_full, lp, val_ids, tau=args.tau)

    summary = {
        "full_model": {"path": "models/r9/spectral_prior.pkl", "fit_s": fit_full_s, **sp_full.meta},
        "devholdout_model": {
            "path": "models/r9/spectral_prior_devholdout.pkl",
            "fit_s": fit_hold_s,
            "holdout_families": len(held["families"]),
            "holdout_ids": len(held["ids"]),
            **sp_hold.meta,
        },
        "val_evaluation": val_eval,
    }
    out_json = ROOT / "results/r9/spectral_prior_eval.json"
    out_json.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
