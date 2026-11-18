"""Validate the DF-X fidelity suite on DEV pairs (plan P2.3).

1. Range and invariances on official drawings: DF-X(ref, ref) = 1; a global mirror keeps the mirror-invariant terms;
   content-free (fixed grid order) and random layouts score low; the two external grid baselines (virtuoso-bridge
   planner rules, analog-canvas import shelf) are placed on the same scale.
2. Reference noise: the same official figure transcribed twice - by the round-6 agent annotation
   (data/r6_bench, approximate) and by the analog-canvas Gallery redraw (exact) - scored against each other.
   Their agreement bounds what any method can be expected to reach.
Every number is reported under DF-X version 2 (n2s.fidelity.DFX_VERSION, the endpoint) and, for comparison with
records scored before it, version 1 ('arms_v1', 'reference_noise_v1'; per-row '<term>_v1').
Writes results/r7/metric_validation.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics as S
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import fidelity as F  # noqa: E402
from n2s.bench7 import load_design  # noqa: E402
from n2s.drawing import Drawing  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"
TERMS = ["DF_X", "tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1"]


def v1(s: dict, t: str):
    """Term `t` of a version-2 score under DF-X version 1 (the score carries both)."""
    if t == "DF_X":
        return s.get("DF_X_v1")
    return (s.get("v1") or {}).get(t, s.get(t))


def summ(rows, key):
    v = [r[key] for r in rows if isinstance(r.get(key), (int, float))]
    return {"n": len(v), "mean": round(S.mean(v), 3) if v else None, "median": round(S.median(v), 3) if v else None}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    a = ap.parse_args()
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())
    dev = [r for r in man["pairs"] if r["split"] == "dev" and r["reference"].startswith("exact")]
    dev.sort(key=lambda r: hashlib.sha256(r["id"].encode()).hexdigest())
    dev = dev[: a.n]
    from n2s.baselines import ac_shelf, vb_planner

    arms = {"self": [], "mirror": [], "content_free": [], "random": [], "vb_planner": [], "ac_shelf": []}
    for r in dev:
        pid = r["id"]
        try:
            ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
            c = load_design((BENCH / pid / "input.sp").read_text(), pid, flatten=False)
        except Exception:  # noqa: BLE001
            continue
        cands = {"self": ref, "mirror": F.mirror_drawing(ref), "content_free": F.content_free_baseline(ref),
                 "random": F.random_baseline(ref, seed=int(hashlib.sha256(pid.encode()).hexdigest()[:6], 16))}
        try:
            cands["vb_planner"] = vb_planner.draw(c)
            cands["ac_shelf"] = ac_shelf.draw(c)
        except Exception:  # noqa: BLE001
            pass
        for k, d in cands.items():
            try:
                ident = {n: n for n in d.devices if n in ref.devices}
                s = F.score(d, ref, ident)
                arms[k].append({t: s.get(t) for t in TERMS} | {f"{t}_v1": v1(s, t) for t in TERMS} |
                               {"pair": pid, "type": r["type"], "complexity": r["complexity"]})
            except Exception as e:  # noqa: BLE001
                arms[k].append({"pair": pid, "error": f"{type(e).__name__}: {str(e)[:120]}"})
    out = {"dfx_version": F.DFX_VERSION, "n_pairs": len(dev),
           "arms": {k: {t: summ(v, t) for t in TERMS} | {"errors": sum(1 for x in v if "error" in x)}
                    for k, v in arms.items()},
           "arms_v1": {k: {t: summ(v, f"{t}_v1") for t in TERMS} for k, v in arms.items()}}
    # ---- reference noise: r6 annotation vs Gallery redraw of the same figure
    noise = []
    for r in man["pairs"]:
        if r["source"] not in ("r6_analoggenie", "r6_image2net") or r["split"] != "dev":
            continue
        num = r["id"].split("_")[-1]
        gid = ("ag-" if "analoggenie" in r["source"] else "i2n-") + num
        gpath = BENCH / gid / "reference.json"
        if not gpath.exists():
            continue
        try:
            ann = Drawing.from_json((BENCH / r["id"] / "reference.json").read_text())
            gal = Drawing.from_json(gpath.read_text())
            s = F.best_score(ann, gal)
            noise.append({"pair": r["id"], "gallery": gid} | {t: s.get(t) for t in TERMS} |
                         {f"{t}_v1": v1(s, t) for t in TERMS} | {"matched": s.get("matched", s.get("n_maps"))})
        except Exception as e:  # noqa: BLE001
            noise.append({"pair": r["id"], "gallery": gid, "error": f"{type(e).__name__}: {str(e)[:120]}"})
    out["reference_noise"] = {"pairs": len(noise), "scored": sum(1 for x in noise if "error" not in x and x.get("DF_X") is not None),
                              **{t: summ([x for x in noise if "error" not in x], t) for t in TERMS}, "rows": noise}
    out["reference_noise_v1"] = {"pairs": len(noise),
                                 "scored": sum(1 for x in noise if "error" not in x and x.get("DF_X_v1") is not None),
                                 **{t: summ([x for x in noise if "error" not in x], f"{t}_v1") for t in TERMS}}
    (ROOT / "results/r7").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/r7/metric_validation.json").write_text(json.dumps(out, indent=1, default=str))
    for k, v in out["arms"].items():
        print(k, {t: v[t]["mean"] for t in TERMS}, "errors", v["errors"])
    for k, v in out["arms_v1"].items():
        print(k, "v1", {t: v[t]["mean"] for t in TERMS})
    for key in ("reference_noise", "reference_noise_v1"):
        rn = out[key]
        print(key, rn["pairs"], rn["scored"], {t: rn[t]["mean"] for t in TERMS})
    return 0


if __name__ == "__main__":
    sys.exit(main())
