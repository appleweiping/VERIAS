"""Round 4 / E1: score every existing ALIGN drawing against ALIGN-Ref (designer fidelity), without re-generation.

Sources: R3b formal_v4 (both arms, seeds 0/100, rule default) from the delivery archive, and the round-2 ALIGN runs
(A3_align, R3_align_s1/s2: rules, rules_bon, rules_bonl, agent_* LLM variants, direct, weave, elk).
Writes results/round4_eval/existing/{scores.csv, scores.json, baselines.json}.

usage: python scripts/r4_score_existing.py [--refs data/raw/align_reference_schematics/annotations]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from n2s.designer_fidelity import (DF_TERMS, content_free, layout_from_annotation, layout_from_drawio,  # noqa: E402
                                   load_reference, reference_paths, rename_layout, score)

R3B = ROOT / "results/round3b_final/formal_v4_delivery.tar.gz"
R2 = ROOT / "examples/all_outputs_round2"
# Port names of the second designer drawing (Generalized_Testbenches cm_ota) -> the ALIGN deck's port names, derived
# from connectivity after the device map (vn drives the gate of the device mapped to m17, which alone carries vinn;
# likewise vp/vinp, the single output vout/voutp, the bias input ibias/id). Without it every port is "missing" and
# the ceiling's port term is 0 (internal review, 2026-10-18).
CEILING_PORTS = {"ceiling_cm_ota_testbench": {"vn": "vinn", "vp": "vinp", "vout": "voutp", "ibias": "id"}}
KEEP = ("n_common", "coverage", "tau_x", "tau_x_inv", "tau_y", "ari_row", "ari_col", "pair_recall", "pair_precision",
        "pair_f1", "coaxial", "port_side", "label_f1", "group_tau", "group_contiguity", "abstraction", "DF_pos", "DF")


def r3b_files(circuits, tmp: Path):
    pat = re.compile(r"formal_v4/(primary|default)/artifacts/al_(.+?)__(anchor_v3_twinE|anchor_v3|rule_default)__s(\d+)\.drawio$")
    with tarfile.open(R3B) as tf:
        for m in tf.getmembers():
            g = pat.search(m.name)
            if not g or g.group(2) not in circuits:
                continue
            tf.extract(m, tmp)  # the project's own frozen delivery archive
            arm = {"anchor_v3": "r3b_deepseek", "anchor_v3_twinE": "r3b_control", "rule_default": "r3b_rule_default"}[g.group(3)]
            yield g.group(2), arm, int(g.group(4)), tmp / m.name


def r2_files(circuits):
    pat = re.compile(r"al_(.+?)__([a-z_]+?)__(.+?)\.drawio$")
    for run, seed in (("A3_align", 0), ("R3_align_s1", 1), ("R3_align_s2", 2)):
        d = R2 / run / "artifacts"
        if not d.exists():
            continue
        for f in sorted(d.glob("al_*.drawio")):
            g = pat.match(f.name)
            if g and g.group(1) in circuits:
                yield g.group(1), "r2_" + g.group(2), seed, f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refs", default=str(ROOT / "data/raw/align_reference_schematics/annotations"))
    ap.add_argument("--out", default=str(ROOT / "results/round4_eval/existing"))
    ap.add_argument("--split", default="dev", choices=("dev", "test", "all"))
    a = ap.parse_args()
    refs = {c: load_reference(p) for c, p in reference_paths(a.refs, a.split).items()}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as td:
        for circ, method, seed, f in list(r3b_files(set(refs), Path(td))) + list(r2_files(set(refs))):
            try:
                s = score(layout_from_drawio(f), refs[circ])
                err = ""
            except Exception as e:  # noqa: BLE001 - recorded per file, never silently dropped
                s, err = {}, f"{type(e).__name__}: {e}"
            rows.append({"circuit": circ, "method": method, "seed": seed, "file": f.name, "error": err,
                         **{k: s.get(k) for k in KEEP}})
    base = {c: content_free(r) for c, r in refs.items()}
    ceil = {}
    for p in sorted(Path(a.refs).glob("ceiling_*.json")):
        target = "current_mirror_ota" if "cm_ota" in p.stem else "switched_capacitor_filter"
        if target in refs:
            lay = layout_from_annotation(p)
            s = score(lay, refs[target], aligned=True)
            ceil[p.stem] = {"target": target, **{k: s.get(k) for k in KEEP}}
            if p.stem in CEILING_PORTS:      # the annotation maps devices only; its port names are the testbench's
                s = score(rename_layout(lay, {}, CEILING_PORTS[p.stem]), refs[target], aligned=True)
                ceil[p.stem + "__ports_mapped"] = {"target": target, "port_map": CEILING_PORTS[p.stem],
                                                   **{k: s.get(k) for k in KEEP}}
    with open(out / "scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out / "scores.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    (out / "baselines.json").write_text(json.dumps({"content_free": base, "ceiling": ceil}, indent=1), encoding="utf-8")
    # compact console summary: mean DF / DF_pos per method over circuits (seed 0 rows)
    by = {}
    for r in rows:
        if r["seed"] == 0 and r["DF"] is not None:
            by.setdefault(r["method"], []).append(r)
    print(f"{'method':28s} n   DF     DF_pos  tau_x_inv tau_y  pair_rec port  label")
    for m, rs in sorted(by.items(), key=lambda kv: -sum(x["DF"] for x in kv[1]) / len(kv[1])):
        def mean(k):
            v = [x[k] for x in rs if x[k] is not None]
            return sum(v) / len(v) if v else float("nan")
        print(f"{m:28s} {len(rs):2d}  {mean('DF'):.3f}  {mean('DF_pos'):.3f}   {mean('tau_x_inv'):.3f}    "
              f"{mean('tau_y'):.3f}  {mean('pair_recall'):.3f}  {mean('port_side'):.3f} {mean('label_f1'):.3f}")
    print("errors:", sum(1 for r in rows if r["error"]))


if __name__ == "__main__":
    main()
