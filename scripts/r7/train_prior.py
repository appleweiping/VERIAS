"""Train the learned layout prior (n2s.prior.LayoutPrior) on dev official drawings; evaluate on val.

Evaluation = agreement of predicted pairwise relations with the official drawing's relations on val pairs:
  * accuracy of the x relation (left / same column / right) and y relation (above / same row / below),
    over device pairs that share a net or a neighbour (the pairs the placer receives);
  * baselines: majority class per axis; the round-2 engine's own placement (rules, no prior) on a val subset;
  * high-confidence precision: accuracy among predictions with p >= tau (these become placer relations).
Writes results/r7/prior_eval.json and the model to models/r7/layout_prior.pkl.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import load_design  # noqa: E402
from n2s.drawing import Drawing  # noqa: E402
from n2s.prior import LayoutPrior, candidate_pairs, circuit_features, reference_slots, rel_labels  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"


def load_pair(pid):
    d = BENCH / pid
    c = load_design((d / "input.sp").read_text(), pid, flatten=False)
    ref = Drawing.from_json((d / "reference.json").read_text())
    return c, ref


def labels_for(c, ref):
    cf = circuit_features(c)
    pos = reference_slots(ref, cf.names)
    out = {}
    for a, b in candidate_pairs(cf):
        if a in pos and b in pos:
            out[(a, b)] = rel_labels(pos[a], pos[b])
    return out


def engine_relations(c):
    from n2s.pipeline import generate
    sch, st, pl = generate(c, time_limit=3)
    from n2s.drawing import from_schematic
    return from_schematic(sch, c)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-train", type=int, default=0)
    ap.add_argument("--engine-sub", type=int, default=150)
    ap.add_argument("--tau", type=float, default=0.7)
    ap.add_argument("--holdout", action="store_true",
                    help="leave out the families of DEV_SUBSETS.json:dev_confirm90 and every dev pair that is a near "
                         "duplicate of a dev_confirm90 pair (n2s.topo_sim.holdout_ids; the prior used in dev "
                         "evaluations); writes models/r7/layout_prior_devholdout.pkl and "
                         "results/r7/prior_eval_devholdout.json")
    a = ap.parse_args()
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())
    dev = [r["id"] for r in man["pairs"] if r["split"] == "dev"]
    suffix = ""
    held = None
    if a.holdout:
        from n2s.topo_sim import holdout_ids
        held = holdout_ids()
        ids = set(held["ids"])
        dev = [r["id"] for r in man["pairs"] if r["split"] == "dev" and r["id"] not in ids]
        suffix = "_devholdout"
    val = [r["id"] for r in man["pairs"] if r["split"] == "val" and r["reference"] == "exact"]
    if a.max_train:
        dev = dev[: a.max_train]
    t0 = time.time()
    pairs, bad = [], 0
    for pid in dev:
        try:
            pairs.append(load_pair(pid))
        except Exception:  # noqa: BLE001
            bad += 1
    prior = LayoutPrior().fit(pairs)
    t_fit = time.time() - t0
    (ROOT / "models/r7").mkdir(parents=True, exist_ok=True)
    prior.save(ROOT / f"models/r7/layout_prior{suffix}.pkl")

    # ---- val evaluation
    tot = Counter()
    hi = Counter()
    yx_all, yy_all = [], []
    eng = Counter()
    n_eng = 0
    for k, pid in enumerate(val):
        try:
            c, ref = load_pair(pid)
            lab = labels_for(c, ref)
            preds = {(x, y): (px, py) for x, y, px, py in prior.predict_pairs(c)}
        except Exception:  # noqa: BLE001
            tot["error"] += 1
            continue
        cx_ok = cx_mirror = cn = 0
        for (x, y), (lx, ly) in lab.items():
            if (x, y) not in preds:
                continue
            px, py = preds[(x, y)]
            cn += 1
            cx_ok += int(np.argmax(px) == lx)
            cx_mirror += int((2 - int(np.argmax(px)) if int(np.argmax(px)) != 1 else 1) == lx)
            tot["n"] += 1
            tot["x_ok"] += int(np.argmax(px) == lx)
            tot["y_ok"] += int(np.argmax(py) == ly)
            yx_all.append(lx)
            yy_all.append(ly)
            if px.max() >= a.tau:
                hi["xn"] += 1
                hi["x_ok"] += int(np.argmax(px) == lx)
            if py.max() >= a.tau:
                hi["yn"] += 1
                hi["y_ok"] += int(np.argmax(py) == ly)
        tot["x_ok_inv"] += max(cx_ok, cx_mirror)
        if n_eng < a.engine_sub:
            try:
                dr = engine_relations(c)
                pos_e = reference_slots(dr, list(lab and {p for q in lab for p in q}))
                e_ok = e_mir = 0
                for (x, y), (lx, ly) in lab.items():
                    if x in pos_e and y in pos_e:
                        ex, ey = rel_labels(pos_e[x], pos_e[y])
                        eng["n"] += 1
                        eng["x_ok"] += int(ex == lx)
                        eng["y_ok"] += int(ey == ly)
                        ex2 = 2 - ex if ex != 1 else 1  # mirror-invariant x (the engine may draw the mirror image)
                        e_ok += int(ex == lx)
                        e_mir += int(ex2 == lx)
                eng["x_ok_inv"] += max(e_ok, e_mir)
                n_eng += 1
            except Exception:  # noqa: BLE001
                eng["error"] += 1
    maj_x = Counter(yx_all).most_common(1)[0][1] / max(1, len(yx_all))
    maj_y = Counter(yy_all).most_common(1)[0][1] / max(1, len(yy_all))
    res = {
        "train": {"circuits": prior.meta.get("circuits"), "pairs": prior.meta.get("pairs"), "load_errors": bad,
                  "fit_s": round(t_fit, 1),
                  **({"holdout_families": len(held["families"]), "holdout_pairs": len(held["ids"]),
                      "holdout_near_duplicates": held["near_duplicates"]} if held else {})},
        "val_pairs": tot["n"], "val_errors": tot["error"],
        "prior_x_acc": tot["x_ok"] / max(1, tot["n"]), "prior_y_acc": tot["y_ok"] / max(1, tot["n"]),
        "prior_x_acc_mirror_inv": tot["x_ok_inv"] / max(1, tot["n"]),
        "majority_x": maj_x, "majority_y": maj_y,
        f"prior_x_prec@{a.tau}": hi["x_ok"] / max(1, hi["xn"]), f"prior_x_cov@{a.tau}": hi["xn"] / max(1, tot["n"]),
        f"prior_y_prec@{a.tau}": hi["y_ok"] / max(1, hi["yn"]), f"prior_y_cov@{a.tau}": hi["yn"] / max(1, tot["n"]),
        "engine_subset_circuits": n_eng, "engine_pairs": eng["n"], "engine_errors": eng["error"],
        "engine_x_acc": eng["x_ok"] / max(1, eng["n"]), "engine_x_acc_mirror_inv":
            eng["x_ok_inv"] / max(1, eng["n"]), "engine_y_acc": eng["y_ok"] / max(1, eng["n"]),
    }
    (ROOT / "results/r7").mkdir(parents=True, exist_ok=True)
    (ROOT / f"results/r7/prior_eval{suffix}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
