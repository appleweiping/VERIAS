"""R2 / R4 offline (LLM_SPEC; no model call): candidate B, the mirror post-pass B' and the internal-label filter, re-staged
from saved drafts.

For each pair of a saved draft-arm run (a replay of LLM-direct's drafts or of the pilot's drafts; run_studio.py
--cache-mode read, e.g. runs/r1/dev/llm_draft-noprior-nobrief-noex): a fresh Session (no picture) imports the
draft file the run's candidate B was read from (drafts/draft<k>.sch of plan_source; its sha is checked against the
run's), then the engine draws, all pinned from that draft's plan exactly as n2s.studio.drivers.run_draft does:
  B      the plan as before R4 (label_nets keep auto-named internal nets; sha checked against the run's B)
  Bm     B' = B's plan with the gate side set per finding of n2s.studio.arrangecheck.sym_report on B's drawing
  B4     the plan with R4 (n2s.studio.draft.plan_from_drawing as now: internal nets wired)
  Bm4    B' + R4: B4's plan with the gate sides of sym_report on B4's drawing
  C4     (--with-c) candidate C as drawn now (R4 reaches C through plan_from_drawing), against the run's C
A variant whose plan equals its base's is the base's version (no new drawing). Every version is scored here on its
read-back drawing against the official drawing (identity device map; DF-X version 2 with version 1 alongside;
crossings and bends from the score, util from n2s.fidelity.compactness), with its reference-free selection score
(drivers.score_version; --prior as the run used it). Every finding is also compared with the official drawing
(evaluation only): the facing the official gives that pair (inward / outward / same side), or that the official does
not draw it as a row pair. Dev pairs only.

Usage:
  python scripts/r7/mirror_offline.py --run runs/r1/dev/llm_draft-noprior-nobrief-noex --out runs/r2/noctx --prior ''
  python scripts/r7/mirror_offline.py --run runs/r1/dev/llm_draft --out runs/r2/pilot --with-c
Writes <out>/mirror_offline.jsonl (one line per pair) and the sessions under <out>/<pair>/.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("N2S_CPSAT_WORKERS", "1")

import argparse
import concurrent.futures as cf
import json
import shutil
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
BENCH = ROOT / "data/external/r7_bench"
MANIFEST = ROOT / "data/r7_bench/manifest.json"
TERMS = ("tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1")


def score(dr, ref) -> dict:
    from n2s import fidelity as F

    ident = {n: n for n in dr.devices if n in ref.devices}
    if not ident:
        return {}
    s = F.score(dr, ref, ident)
    out = {"v2": s["DF_X"], "v1": s.get("DF_X_v1"), "crossings": s.get("crossings_cand"),
           "bends": s.get("bends_cand"), "util": F.compactness(dr).get("util")}
    out.update({t: s.get(t) for t in TERMS})
    return out


def official_facing(ref, a: str, b: str) -> str:
    """How the official drawing draws the pair a, b: 'inward' / 'outward' / 'same' (one row, apart in x), 'not_row'
    (not side by side in one row), 'no_gate' (a gate side undefined: sideways or missing)."""
    from n2s import fidelity as F
    from n2s.studio.arrangecheck import TIE, gate_side, style

    if a not in ref.devices or b not in ref.devices:
        return "missing"
    cen = {n: d.center() for n, d in ref.devices.items()}
    p = F.pitch(cen)
    (xa, ya), (xb, yb) = cen[a], cen[b]
    if abs(ya - yb) > TIE * p or abs(xa - xb) <= TIE * p:
        return "not_row"
    left, right = (a, b) if xa < xb else (b, a)
    s = style(gate_side(ref.devices[left]), gate_side(ref.devices[right]))
    return s or "no_gate"


def one(pid: str, run_dir: Path, rec: dict, out: Path, prior, with_c: bool) -> dict:
    from n2s.drawing import Drawing, label_nets
    from n2s.netlist import is_ground, is_supply
    from n2s.studio import drivers as D
    from n2s.studio.arrangecheck import mirror_plan, sym_report
    from n2s.studio.draft import plan_from_drawing, sanitize_plan
    from n2s.studio.session import Session
    from n2s.studio.tools import Budget, Workbench

    t0 = time.time()
    job = run_dir / pid
    d = out / pid
    if d.exists():
        shutil.rmtree(d)
    deck = (BENCH / pid / "input.sp").read_text()
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    rvers = {}
    for line in (job / "versions.jsonl").read_text().splitlines():
        if line.strip():
            v = json.loads(line)
            rvers[v["idx"]] = v
    dr_ = rec.get("draft") or {}
    src, rB, rC = dr_.get("plan_source"), dr_.get("B"), dr_.get("C")
    res: dict = {"pair": pid, "run_A": dr_.get("A"), "run_B": rB, "notes": []}
    if src is None:
        res["notes"].append("the run has no plan source (no readable draft)")
        return res
    k = next(r["round"] for r in dr_["rounds"] if r.get("version") == src)
    s = Session(deck, d, pid, render=False)
    wb = Workbench(s, Budget(), prior=prior, actor="llm")
    v0 = wb.import_sch(job / "drafts" / f"draft{k}.sch", tag=f"draft{k}", source="llm")
    res["A_sha_ok"] = v0.sha == rvers[src]["sha"]
    dr = s.drawing(v0.idx)
    raw = plan_from_drawing(dr, s.circuit, pin=True, wire_internal=True)           # B4: R4 on (round 8: opt-in)
    old = dict(raw, label_nets=sorted(n for n in label_nets(dr) if not (is_ground(n) or is_supply(n))))
    plans = {}
    for tag, r in (("B", old), ("B4", raw)):
        p, _dropped = sanitize_plan(s, r)
        devs = {x.name for x in s.circuit.devices}
        placed = (set(p.get("rows") or {}) | set(p.get("cols") or {})) & devs
        if devs and len(placed) / len(devs) < D.B_MIN_COVERAGE:
            res["notes"].append(f"{tag}: coverage {len(placed)}/{len(devs)} below {D.B_MIN_COVERAGE}: no B")
            p = None
        plans[tag] = p
    res["internal_labels"] = sorted(set(plans["B"]["label_nets"]) - set(plans["B4"]["label_nets"])) \
        if plans["B"] and plans["B4"] else []
    idx: dict = {"A": v0.idx}
    finds: dict = {}

    def draw(tag, plan, parent):
        try:
            v = wb.draw_plan(plan, tag=tag, parent=parent, src=f"offline {tag}")
            return v.idx
        except Exception as e:  # noqa: BLE001 - recorded, the variant is missing
            res["notes"].append(f"{tag} not drawn: {type(e).__name__}: {str(e)[:200]}")
            return None

    for base, mtag in (("B", "Bm"), ("B4", "Bm4")):
        p = plans[base]
        if p is None:
            idx[base] = idx[mtag] = None
            continue
        if base == "B4" and p == plans["B"] and idx.get("B") is not None:
            idx[base] = idx["B"]                                  # R4 changed nothing: B's version
        else:
            idx[base] = draw(base, p, v0.idx)
        if idx[base] is None:
            idx[mtag] = None
            continue
        rep = sym_report(s.drawing(idx[base]), s.circuit)
        p2, applied = mirror_plan(p, rep["findings"])
        finds[base] = {"findings": [{k_: f[k_] for k_ in ("a", "b", "kind", "row", "relation", "gates", "drawn",
                                                            "want", "flip", "dx")} for f in rep["findings"]],
                       "conflicts": [{k_: f[k_] for k_ in ("a", "b", "relation", "drawn", "want", "clash")}
                                     for f in rep["conflicts"]],
                       "n_pairs": len(rep["pairs"]),
                       "n_ruled": sum(1 for e in rep["pairs"] if e["want"] and e["drawn"]),
                       "n_ruled_ok": sum(1 for e in rep["pairs"] if e["want"] and e["drawn"] == e["want"]),
                       "applied": applied}
        for f in finds[base]["findings"]:
            f["official"] = official_facing(ref, f["a"], f["b"])
        # every ruled pair against the official (the rule's accuracy where Claude already follows it, too)
        finds[base]["ruled_vs_official"] = [
            {"relation": e["relation"], "drawn": e["drawn"], "want": e["want"],
             "official": official_facing(ref, e["a"], e["b"])}
            for e in rep["pairs"] if e["want"] and e["drawn"]]
        idx[mtag] = draw(mtag, p2, idx[base]) if applied else idx[base]
    res["B_sha_ok"] = (idx.get("B") is not None and rB is not None and
                       s.versions[idx["B"]].sha == rvers[rB]["sha"]) if rB is not None else None
    if with_c:
        r: dict = {"notes": []}
        actor, wb.actor = wb.actor, "framework"
        c = D.exemplar_candidate(wb, r)
        wb.actor = actor
        idx["C4"] = c
        res["C"] = {k_: r["exemplar_c"].get(k_) for k_ in ("gated", "sim", "coverage", "exemplar_id")}
        if rC is not None and c is not None:
            res["C"]["sha_same_as_run"] = s.versions[c].sha == rvers[rC]["sha"]
            vd = job / f"v{rC}" / "drawing.json"
            if vd.exists() and rvers[rC].get("deliverable"):
                res["C_run"] = score(Drawing.from_json(vd.read_text()), ref)
    res["idx"] = idx
    res["findings"] = finds
    var: dict = {}
    for tag, i in idx.items():
        if i is None:
            var[tag] = None
            continue
        v = s.versions[i]
        ent = {"idx": i, "sha": v.sha, "deliverable": bool(v.deliverable)}
        if v.deliverable:
            ent.update(score(s.drawing(i), ref))
            sv = D.score_version(s, v, prior=prior)
            ent["sel"] = sv.get("score")
        var[tag] = ent
    res["variants"] = var
    res["time"] = round(time.time() - t0, 2)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", required=True, help="a saved draft-arm run directory (<root>/dev/<arm label>)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default="", help="comma-separated pair ids (default: every pair of the run)")
    ap.add_argument("--prior", default=str(ROOT / "models/r7/layout_prior_devholdout.pkl"),
                    help="prior of the selection score, as the run used it ('' for none)")
    ap.add_argument("--with-c", action="store_true", help="also draw candidate C as drawn now")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    run = Path(a.run)
    recs = {}
    for line in Path(str(run) + ".jsonl").read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            recs[r["pair"]] = r
    man = {r["id"]: r for r in json.loads(MANIFEST.read_text())["pairs"]}
    ids = [x for x in a.ids.split(",") if x] if a.ids else sorted(recs)
    bad = [i for i in ids if man.get(i, {}).get("split") != "dev"]
    if bad:
        print(f"refused: not dev pairs: {bad[:5]}")
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    prior = None
    if a.prior:
        from n2s.studio.tools import load_prior
        prior = load_prior(a.prior)
    if a.with_c:
        from n2s import topo_sim
        topo_sim.load_index()
    log = out / "mirror_offline.jsonl"
    with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex, log.open("a") as fh:
        futs = {ex.submit(one, pid, run, recs[pid], out, prior, a.with_c): pid for pid in ids}
        for f in cf.as_completed(futs):
            pid = futs[f]
            try:
                r = f.result()
            except Exception as e:  # noqa: BLE001
                r = {"pair": pid, "error": f"{type(e).__name__}: {str(e)[:300]}", "trace": traceback.format_exc()[-1500:]}
            r.update({k: man[pid].get(k) for k in ("type", "complexity", "source", "family")})
            fh.write(json.dumps(r, default=str) + "\n")
            fh.flush()
            v = r.get("variants") or {}
            g = lambda t: (v.get(t) or {}).get("v2")     # noqa: E731
            print(pid, "B", g("B"), "Bm", g("Bm"), "B4", g("B4"), "Bm4", g("Bm4"), "shaA", r.get("A_sha_ok"),
                  "shaB", r.get("B_sha_ok"), r.get("error", ""), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
