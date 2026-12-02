"""Visual Round-Trip (`VRT`) Perceptual Legibility Evaluator (`scripts/r9/run_vrt_eval.py`).

Evaluates whether an independent blind multimodal reader (who sees ONLY the rendered schematic PNG image and NEVER sees
the input SPICE deck or file names) can accurately reconstruct the electrical SPICE netlist!

Metrics computed per circuit & arm (`verias`, `amschem_official`, `weave`, `elk`):
  * `VRT_Device_F1`: F1 over device multiset by `(kind_class)` (`nmos/pmos/npn/pnp/res/cap/ind/diode/src/subckt`);
  * `VRT_Edge_F1`: WL-matched bipartite `(device_terminal, net)` incidence F1 under optimal Hungarian device-and-net
    alignment (`0.0` when reconstruction fails to parse);
  * `VRT_Iso_Exact`: `100.0` iff `verify.iso(c_true, c_reconstructed).exact` is `True` (exact anonymous circuit graph
    isomorphism recovered purely from the rendered image!).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import verify as V  # noqa: E402
from n2s.benches import BENCH  # noqa: E402
from n2s.bench7 import load_design  # noqa: E402
from n2s.io.render import render_sch  # noqa: E402
from n2s.netlist import Circuit, is_ground, is_supply  # noqa: E402


def kind_group(k: str) -> str:
    if k in ("nmos", "njfet"):
        return "nmos"
    if k in ("pmos", "pjfet"):
        return "pmos"
    return k


def vrt_scores(c_true: Circuit, sp_pred_text: str) -> dict:
    try:
        c_pred = load_design(sp_pred_text, "vrt_pred", flatten=False)
        if not c_pred.devices:
            from n2s.netlist import parse_netlist
            cp2 = parse_netlist(sp_pred_text, "vrt_pred")
            if cp2.devices:
                c_pred = cp2
            elif cp2.subckts:
                c_pred = list(cp2.subckts.values())[-1]
    except Exception as e:  # noqa: BLE001
        return {"parse_ok": False, "VRT_Device_F1": 0.0, "VRT_Edge_F1": 0.0, "VRT_Iso_Exact": 0.0, "error": str(e)[:120]}

    if not c_pred.devices:
        return {"parse_ok": False, "VRT_Device_F1": 0.0, "VRT_Edge_F1": 0.0, "VRT_Iso_Exact": 0.0}

    # 1. Device multiset F1
    ct = Counter(kind_group(d.kind) for d in c_true.devices)
    cp = Counter(kind_group(d.kind) for d in c_pred.devices)
    inter_d = sum((ct & cp).values())
    dev_f1 = (2.0 * inter_d / max(1, len(c_true.devices) + len(c_pred.devices)))

    # 2. Optimal Hungarian device alignment on `(kind_group, pin_role -> rail_or_degree signature)`
    def net_deg(c: Circuit) -> dict[str, int]:
        cnt: Counter = Counter()
        for d in c.devices:
            for r, n in d.pins.items():
                if r != "b" and n:
                    cnt[n] += 1
        return dict(cnt)

    dt_deg = net_deg(c_true)
    dp_deg = net_deg(c_pred)

    def dev_sig(d, deg_map):
        out = {}
        for r, n in d.pins.items():
            if r == "b" or not n:
                continue
            rc = "ch" if r in ("d", "s", "c", "e", "p", "n", "a", "k") else r
            tag = "GND" if is_ground(n) else ("VDD" if is_supply(n) else f"D{min(8, deg_map.get(n, 1))}")
            out.setdefault(rc, []).append(tag)
        return {k: Counter(v) for k, v in out.items()}

    sigs_t = [dev_sig(d, dt_deg) for d in c_true.devices]
    sigs_p = [dev_sig(d, dp_deg) for d in c_pred.devices]
    nt, np_ = len(c_true.devices), len(c_pred.devices)
    sim_mat = np.zeros((nt, np_), dtype=float)
    for i, dt in enumerate(c_true.devices):
        for j, dp in enumerate(c_pred.devices):
            if kind_group(dt.kind) != kind_group(dp.kind):
                sim_mat[i, j] = -10.0
                continue
            s_i, s_j = sigs_t[i], sigs_p[j]
            keys = set(s_i) | set(s_j)
            ov = sum(sum((s_i.get(k, Counter()) & s_j.get(k, Counter())).values()) for k in keys)
            tot = sum(sum(s_i.get(k, Counter()).values()) + sum(s_j.get(k, Counter()).values()) for k in keys)
            name_bonus = 0.25 if dt.name.lower() == dp.name.lower() else 0.0
            sim_mat[i, j] = (2.0 * ov / max(1, tot)) + name_bonus

    ri, ci = linear_sum_assignment(-sim_mat)
    d_match = [(i, j) for i, j in zip(ri, ci) if sim_mat[i, j] >= 0.0]

    # Build net co-occurrence matrix from matched device pins to align internal net names
    nets_t = sorted({n for d in c_true.devices for r, n in d.pins.items() if r != "b" and n})
    nets_p = sorted({n for d in c_pred.devices for r, n in d.pins.items() if r != "b" and n})
    nt_idx = {n: k for k, n in enumerate(nets_t)}
    np_idx = {n: k for k, n in enumerate(nets_p)}
    net_votes = np.zeros((len(nets_t), len(nets_p)), dtype=float)
    for i, j in d_match:
        dt, dp = c_true.devices[i], c_pred.devices[j]
        for r, n_t in dt.pins.items():
            if r == "b" or not n_t or n_t not in nt_idx:
                continue
            # Match exact role or channel counterpart
            cand_rs = (r,) if r not in ("d", "s", "p", "n") else (("d", "s") if r in ("d", "s") else ("p", "n"))
            for rp in cand_rs:
                n_p = dp.pins.get(rp)
                if n_p and n_p in np_idx:
                    w = 1.0 if rp == r else 0.6
                    net_votes[nt_idx[n_t], np_idx[n_p]] += w

    nri, nci = linear_sum_assignment(-net_votes)
    net_map_p2t = {nets_p[j]: nets_t[i] for i, j in zip(nri, nci) if net_votes[i, j] > 0}
    dev_map_p2t = {c_pred.devices[j].name: c_true.devices[i].name for i, j in d_match}

    def edge_multiset(c: Circuit, dmap=None, nmap=None) -> Counter:
        bag: Counter = Counter()
        for d in c.devices:
            dn = dmap.get(d.name, f"__unm_{d.name}") if dmap is not None else d.name
            for r, n in d.pins.items():
                if r == "b" or not n:
                    continue
                nn = nmap.get(n, f"__unn_{n}") if nmap is not None else n
                rc = "pn" if d.kind in ("res", "cap", "ind") else r
                bag[(dn, rc, nn)] += 1
        return bag

    et = edge_multiset(c_true)
    ep = edge_multiset(c_pred, dev_map_p2t, net_map_p2t)
    inter_e = sum((et & ep).values())
    edge_f1 = 2.0 * inter_e / max(1, sum(et.values()) + sum(ep.values()))

    try:
        iso_ok = bool(V.iso(c_true, c_pred).exact)
    except Exception:  # noqa: BLE001
        iso_ok = False

    return {
        "parse_ok": True,
        "VRT_Device_F1": round(float(dev_f1), 4),
        "VRT_Edge_F1": round(float(edge_f1), 4),
        "VRT_Iso_Exact": 100.0 if iso_ok else 0.0,
    }


def export_core40_blind_vrt_panel(runs_root: Path, out_dir: Path, sample_ids: list[str]) -> list[dict]:
    """Export shuffled anonymised PNGs (`blind_001.png` .. `blind_K.png`) for blind VLM schematic-to-SPICE transcription across
    `verias`, `verias_zero`, `amschem_official`, and `elk` on a stratified 15-circuit Core40 subset (5 Easy, 5 Medium, 5 Hard)."""
    import random

    out_dir.mkdir(parents=True, exist_ok=True)
    img_dir = out_dir / "blind_images"
    if img_dir.exists():
        shutil.rmtree(img_dir)
    img_dir.mkdir(parents=True, exist_ok=True)

    staged_items = []
    for pid in sample_ids:
        raw_id = pid[3:] if pid.startswith("am_") else pid
        am_png = Path("/home/antigravity/data_external/amschem_official_preds") / raw_id / "prediction.png"
        if am_png.exists():
            staged_items.append(("png", am_png, pid, "amschem_official"))
        for arm in ("verias", "verias_zero", "elk"):
            p_job = runs_root / "core40" / arm / pid
            fin_sch = p_job / "final" / "design.sch"
            if not fin_sch.exists():
                vdirs = sorted(p_job.glob("v*"), key=lambda p: int(p.name[1:]))
                if vdirs and (vdirs[-1] / "design.sch").exists():
                    fin_sch = vdirs[-1] / "design.sch"
            if fin_sch.exists():
                staged_items.append(("sch", fin_sch, pid, arm))

    random.Random(2027).shuffle(staged_items)
    from hd_schematic_renderer import render_hd_sch_png  # type: ignore

    key_list = []
    for idx, (kind, src_p, pid, arm) in enumerate(staged_items, start=1):
        fn = f"blind_{idx:03d}.png"
        if kind == "png":
            shutil.copyfile(src_p, img_dir / fn)
        else:
            try:
                render_hd_sch_png(src_p, img_dir / fn, zoom=3.8)
            except Exception:  # noqa: BLE001
                render_sch(src_p, img_dir / fn, extra_dirs=[src_p.parent])
        key_list.append({"blind_id": f"blind_{idx:03d}", "image": str(img_dir / fn), "pair": pid, "arm": arm})

    key_dir = ROOT / "results/r9"
    key_dir.mkdir(parents=True, exist_ok=True)
    (key_dir / ".vrt_key_secret.json").write_text(json.dumps(key_list, indent=2))
    if (out_dir / "key_secret.json").exists():
        (out_dir / "key_secret.json").unlink()
    blind_man = [{"blind_id": r["blind_id"], "image": r["image"]} for r in key_list]
    (out_dir / "blind_manifest.json").write_text(json.dumps(blind_man, indent=2))
    return key_list


def score_blind_transcriptions(vrt_dir: Path) -> dict:
    key_list = json.loads((ROOT / "results/r9/.vrt_key_secret.json").read_text())
    pred_dir = vrt_dir / "transcriptions"
    by_arm: dict[str, list[dict]] = {}
    for item in key_list:
        bid = item["blind_id"]
        pid = item["pair"]
        arm = item["arm"]
        c_true = load_design((BENCH / pid / "input.sp").read_text(), pid, flatten=False)
        sp_f = pred_dir / f"{bid}.sp"
        if sp_f.exists():
            sc = vrt_scores(c_true, sp_f.read_text())
        else:
            sc = {"parse_ok": False, "VRT_Device_F1": 0.0, "VRT_Edge_F1": 0.0, "VRT_Iso_Exact": 0.0, "missing": True}
        sc["pair"] = pid
        sc["blind_id"] = bid
        by_arm.setdefault(arm, []).append(sc)

    summary = {}
    for arm, rows in by_arm.items():
        summary[arm] = {
            "n": len(rows),
            "parse_ok_pct": round(100.0 * sum(bool(r.get("parse_ok")) for r in rows) / len(rows), 2),
            "VRT_Device_F1": round(float(np.mean([r["VRT_Device_F1"] for r in rows])), 4),
            "VRT_Edge_F1": round(float(np.mean([r["VRT_Edge_F1"] for r in rows])), 4),
            "VRT_Iso_Exact_pct": round(float(np.mean([r["VRT_Iso_Exact"] for r in rows])), 2),
        }
    out = {"summary": summary, "per_arm": by_arm}
    (ROOT / "results/r9/vrt_eval.json").write_text(json.dumps(out, indent=2))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cmd", choices=["export", "score"], required=True)
    ap.add_argument("--runs-root", default=str(ROOT / "runs/r9"))
    ap.add_argument("--vrt-dir", default=str(ROOT / "runs/r9_vrt"))
    args = ap.parse_args()

    if args.cmd == "export":
        man = json.loads((ROOT / "data/r8_core40/manifest.json").read_text())["pairs"]
        easy = [r["id"] for r in man if r["n_dev"] <= 9][:5]
        med = [r["id"] for r in man if 10 <= r["n_dev"] <= 19][:5]
        hard = [r["id"] for r in man if r["n_dev"] >= 20][:5]
        sample = easy + med + hard
        kl = export_core40_blind_vrt_panel(Path(args.runs_root), Path(args.vrt_dir), sample)
        print(f"[VRT] Exported {len(kl)} anonymised schematic PNGs across {len(sample)} Core40 circuits.", flush=True)
    else:
        res = score_blind_transcriptions(Path(args.vrt_dir))
        print(json.dumps(res["summary"], indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
