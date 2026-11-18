"""Re-score saved round-7 records under DF-X version 2 (n2s.fidelity.DFX_VERSION) offline, no model calls.

For each arm (<src>/<split>/<arm>.jsonl; the last record per pair, as analyze7) the scored drawing is read back from
the arm's own files: the version directory (final/, v<scored_version>/, or the source arm's v<k>/ for a derived arm)
whose design.sch has the record's sha, else v<scored_version>/ (LLM-direct records carry no sha), else the only
version. It is scored against the reference exactly as the runs score it (n2s.fidelity.score, identity device map);
the version-2 score carries the version-1 score of the same drawing (DF_X_v1), which must reproduce the record's
version-1 score - DF_X of a version-1 record, DF_X_v1 of a version-2 one (checked per pair: 'v1_match'; the input
version is recorded as rescore.input_version). Multi-candidate records also get their o2 (oracle selection)
re-scored, with o2.v1 recomputed under version 1 from the same drawings.

Writes <out>/<split>/<arm>.jsonl - each record with df_named replaced by the version-2 score and 'rescore' (drawing
path, the record's DF_X, the recomputed v1, match) - so that `analyze7.py --root <out> --dfx 2` tabulates them, and
a JSON summary (--summary) of the shifts v2 - v1 per arm, overall and by type / complexity / source, with paired
bootstrap CIs and the pairs each artefact touches (orientation of a switch or of a vccs / vcvs, whose control pins
version 2 ignores: n2s.fidelity.CONTROL_PINS; empty reference label set).

Usage: python scripts/r7/rescore_dfx.py --split dev --arms llm_direct,rules,... [--src DIR] [--out DIR]
       [--summary results/r7/dfx_v2_rescore.json] [--jobs 2]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import random
import statistics as S
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

BENCH = ROOT / "data/external/r7_bench"
EPS = 1e-9


def _sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def load(path: Path) -> dict:
    rows = {}
    for line in path.read_text().splitlines():
        if line.strip():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:            # a record being written by a live run
                continue
            rows[r["pair"]] = r                    # last record of a pair wins (as analyze7)
    return rows


def find_drawing(rec: dict, arm_dir: Path, src_root: Path) -> tuple[Path | None, str]:
    """(drawing.json of the scored version, how it was found)."""
    pid = rec["pair"]
    k = rec.get("scored_version")
    own = [arm_dir / pid / "final"]
    at_k = []
    if k is not None:
        at_k.append(arm_dir / pid / f"v{k}")
        src = rec.get("derived_from") or (rec.get("config") or {}).get("derived_from")
        if src:
            at_k.append(src_root / src / pid / f"v{k}")
    every = sorted((arm_dir / pid).glob("v[0-9]*"), key=lambda p: int(p.name[1:]))
    if rec.get("sha"):
        for d in own + at_k + every:
            if (d / "drawing.json").exists() and _sha(d / "design.sch") == rec["sha"]:
                return d / "drawing.json", "sha"
    for d in at_k:
        if (d / "drawing.json").exists():
            return d / "drawing.json", f"v{k}"
    drawn = [d for d in every if (d / "drawing.json").exists()]
    if k is None and not rec.get("sha") and len(drawn) == 1:
        return drawn[0] / "drawing.json", "only version"
    return None, "not found"


def rescore_one(job):
    arm, rec, arm_dir, src_root = job
    from n2s import fidelity as F
    from n2s.drawing import Drawing

    pid = rec["pair"]
    out = dict(rec)
    old = rec.get("df_named") or None
    # the record's own version-1 score: DF_X of a version-1 record, DF_X_v1 of a version-2 one (merge review finding
    # 8: a version-2 record's DF_X is the v2 value, so comparing it gave false v1 mismatches)
    in_v = int((old or {}).get("dfx_version") or 1)
    v1_old = (old or {}).get("DF_X_v1") if in_v >= 2 else (old or {}).get("DF_X")
    info = {"input_version": in_v, "v1_record": v1_old}
    try:
        ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
        if old is not None:
            path, how = find_drawing(rec, arm_dir, src_root)
            info.update(drawing=str(path) if path else None, found_by=how)
            if path is None:
                raise FileNotFoundError(f"{arm}/{pid}: scored drawing not found")
            d = Drawing.from_json(path.read_text())
            ident = {n: n for n in d.devices if n in ref.devices}
            s = F.score(d, ref, ident)
            out["df_named"] = s
            info["v1_recomputed"] = s["DF_X_v1"]
            info["v1_match"] = (s["DF_X_v1"] is None and v1_old is None) or (
                s["DF_X_v1"] is not None and v1_old is not None and abs(s["DF_X_v1"] - v1_old) < 1e-9)
            ctl = {n: dv.kind for n, dv in ref.devices.items() if dv.kind in F.CONTROL_PINS}
            info["switch_devices"] = sorted(n for n, k in ctl.items() if k == "switch")
            info["controlled_source_devices"] = sorted(n for n, k in ctl.items() if k != "switch")
            info["dfx_control_kinds"] = s.get("dfx_control_kinds")
        o2 = rec.get("o2")
        if o2 and o2.get("df"):
            src = rec.get("derived_from") or (rec.get("config") or {}).get("derived_from") or arm
            ds, ds1 = {}, {}
            for key in o2["df"]:
                p = src_root / src / pid / key / "drawing.json"
                if not p.exists():
                    ds[key] = ds1[key] = None
                    continue
                d = Drawing.from_json(p.read_text())
                ident = {n: n for n in d.devices if n in ref.devices}
                sc = F.score(d, ref, ident) if ident else {}
                ds[key], ds1[key] = sc.get("DF_X"), sc.get("DF_X_v1")
            new = _o2(ds, o2.get("selected"))
            if new is not None:
                # "v1": the oracle selection under version 1, recomputed from the same drawings (merge review finding
                # 8: the old o2 was stored there whatever its version); the excluded versions are kept (finding 7)
                out["o2"] = {**new, "v1": _o2(ds1, o2.get("selected")), "excluded": o2.get("excluded", [])}
    except Exception as e:  # noqa: BLE001
        info["error"] = f"{type(e).__name__}: {str(e)[:200]}"
    out["rescore"] = info
    return arm, out


def _o2(ds: dict, sel) -> dict | None:
    """run_studio.o2's figures from {'v<k>': DF-X or None}."""
    ok = {k_: v for k_, v in ds.items() if isinstance(v, (int, float))}
    if not ok:
        return None
    best = max(ok, key=lambda k_: (ok[k_], -int(k_[1:])))
    sel_df = ok.get(f"v{sel}") if sel is not None else None
    return {"df": {k_: (round(v, 4) if v is not None else None) for k_, v in ds.items()},
            "best": int(best[1:]), "best_df": round(ok[best], 4), "selected": sel,
            "selected_df": round(sel_df, 4) if sel_df is not None else None,
            "regret": round(ok[best] - (sel_df if sel_df is not None else 0.0), 4), "n": len(ok)}


# ------------------------------------------------------------------------------------------------ summary
def success(r) -> bool:
    if r is None or r.get("error"):
        return False
    return bool(r.get("deliverable"))


def val(r, version):
    """DF-X of a record under `version`, failures 0 (as analyze7's DF_X_all)."""
    d = (r or {}).get("df_named") or {}
    v = d.get("DF_X") if version == 2 else d.get("DF_X_v1", d.get("DF_X"))
    return v if (success(r) and isinstance(v, (int, float))) else 0.0


def boot_ci(diffs, n=2000, seed=0):
    if len(diffs) < 3:
        return (None, None)
    rng = random.Random(seed)
    ms = sorted(S.mean(rng.choice(diffs) for _ in diffs) for _ in range(n))
    return (round(ms[int(0.025 * n)], 4), round(ms[int(0.975 * n) - 1], 4))


def shift(rows: list) -> dict:
    v1 = [val(r, 1) for r in rows]
    v2 = [val(r, 2) for r in rows]
    ds = [b - a for a, b in zip(v1, v2)]
    if not rows:
        return {"n": 0}
    return {"n": len(rows), "v1": round(S.mean(v1), 4), "v2": round(S.mean(v2), 4), "shift": round(S.mean(ds), 4),
            "ci": boot_ci(ds), "up": sum(d > EPS for d in ds), "down": sum(d < -EPS for d in ds)}


def causes(r) -> list:
    """The artefacts that change this record: 'switch' / 'controlled_source' (orientation terms; the reference has a
    switch / a vccs or vcvs, both when it has both), 'empty_ref_labels' (label_f1 now undefined), 'completion' (a
    different twin-net completion moved another net term)."""
    d = r.get("df_named") or {}
    v1 = d.get("v1") or {}
    out = []
    if not d or not v1:
        return out
    if v1.get("label_f1") is not None and d.get("label_f1") is None:
        out.append("empty_ref_labels")
    if (v1.get("orient_inv") != d.get("orient_inv")) or (v1.get("n_orient") != d.get("n_orient")):
        info = r.get("rescore") or {}
        kinds = [c for c, k in (("switch", "switch_devices"), ("controlled_source", "controlled_source_devices"))
                 if info.get(k)]
        out += kinds or ["orient_other"]
    if any(v1.get(k) != d.get(k) for k in ("pair_recall", "port_side")):
        out.append("completion")
    return out


def summarise(data: dict, man: dict) -> dict:
    out = {}
    for arm, rows in data.items():
        pairs = sorted(rows)
        rs = [rows[p] for p in pairs]
        arm_out = {"overall": shift(rs)}
        for key in ("type", "complexity", "source"):
            g = defaultdict(list)
            for p in pairs:
                g[man[p][key]].append(rows[p])
            arm_out[key] = {k: shift(v) for k, v in sorted(g.items())}
        by_cause = defaultdict(list)
        for p in pairs:
            for c in causes(rows[p]):
                by_cause[c].append(p)
        arm_out["causes"] = {c: {"pairs": ps, "n": len(ps), "shift_over_arm": round(
            sum(val(rows[p], 2) - val(rows[p], 1) for p in ps) / max(1, len(pairs)), 4)} for c, ps in by_cause.items()}
        rsc = [rows[p].get("rescore") or {} for p in pairs]
        arm_out["check"] = {"records": len(pairs), "scored": sum(1 for x in rsc if "v1_recomputed" in x),
                            "v1_match": sum(1 for x in rsc if x.get("v1_match")),
                            "v1_mismatch": [p for p, x in zip(pairs, rsc) if "v1_recomputed" in x
                                            and not x.get("v1_match")],
                            "errors": {p: x["error"] for p, x in zip(pairs, rsc) if x.get("error")}}
        o2 = [(rows[p].get("o2") or {}) for p in pairs]
        o2 = [x for x in o2 if x.get("v1")]
        if o2:
            arm_out["o2"] = {"n": len(o2), "regret_v1": round(S.mean(x["v1"]["regret"] for x in o2), 4),
                             "regret_v2": round(S.mean(x["regret"] for x in o2), 4),
                             "best_changed": sum(x["best"] != x["v1"]["best"] for x in o2)}
        out[arm] = arm_out
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--arms", required=True)
    ap.add_argument("--src", default=str(ROOT / "runs/r7"), help="runs root of the records (read only)")
    ap.add_argument("--out", default=str(ROOT / "runs/r7_dfx2"), help="root for the re-scored records")
    ap.add_argument("--summary", default="")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    src_root = Path(a.src) / a.split
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    jobs = []
    for arm in a.arms.split(","):
        p = src_root / f"{arm}.jsonl"
        if not p.exists():
            print(f"skip {arm}: no records")
            continue
        jobs += [(arm, r, src_root / arm, src_root) for r in load(p).values()]
    res = defaultdict(dict)
    with cf.ProcessPoolExecutor(max_workers=max(1, min(2, a.jobs))) as ex:
        for arm, r in ex.map(rescore_one, jobs, chunksize=4):
            res[arm][r["pair"]] = r
    od = Path(a.out) / a.split
    od.mkdir(parents=True, exist_ok=True)
    for arm, rows in res.items():
        (od / f"{arm}.jsonl").write_text("".join(json.dumps(rows[p], default=str) + "\n" for p in sorted(rows)))
    summ = summarise(res, man)
    if a.summary:
        Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
        Path(a.summary).write_text(json.dumps({"split": a.split, "src": a.src, "arms": summ}, indent=1))
    for arm, s in summ.items():
        o, c = s["overall"], s["check"]
        print(f"{arm}: n={o['n']} v1 {o['v1']} -> v2 {o['v2']} shift {o['shift']:+.4f} {o['ci']} up/down "
              f"{o['up']}/{o['down']}; v1 reproduced {c['v1_match']}/{c['scored']}; errors {len(c['errors'])}; "
              + ", ".join(f"{k} {v['n']} pairs {v['shift_over_arm']:+.4f}" for k, v in s["causes"].items())
              + (f"; o2 regret {s['o2']['regret_v1']} -> {s['o2']['regret_v2']}" if "o2" in s else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
