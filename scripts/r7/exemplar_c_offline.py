"""Candidate C at every similarity, offline (LLM_SPEC R1; no model call): the threshold sensitivity of the gate.

For each pair: a fresh Session (no picture), candidate C drawn exactly as the draft arms draw it
(n2s.studio.drivers.exemplar_candidate) but with the gate's similarity threshold given here (default 0: C whenever
the match covers >= 0.5 of the circuit), scored against the official drawing on the drawing read back from the saved
file (identity device map; DF-X version 2 with version 1 alongside), with C's readability (crossings and bends from
DF-X, util from compactness) and its reference-free selection score (the learned prior given by --prior, else none).
--prototype also draws the lens prototype's transfer (the matcher without its coherence step) where its device map
differs. Dev pairs only: the official drawings read for scoring are the queries' own (evaluation), the exemplars are
other families' (n2s.topo_sim.exemplars).

Usage:
  python scripts/r7/exemplar_c_offline.py --subset dev_confirm90 --out runs/r1/c_offline --jobs 2
Writes <out>/c_offline.jsonl (one line per pair) and the sessions under <out>/<pair>/.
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
SUBSETS = ROOT / "data/r7_bench/DEV_SUBSETS.json"


def score_drawing(dr, ref) -> dict:
    from n2s import fidelity as F

    ident = {n: n for n in dr.devices if n in ref.devices}
    df = F.score(dr, ref, ident) if ident else None
    if df:
        df = {k: v for k, v in df.items() if k != "net_map"}
    return {"df": df, "compact": F.compactness(dr)}


def one(pid: str, out: Path, min_sim: float, prototype: bool, prior=None) -> dict:
    from n2s.drawing import Drawing
    from n2s.io import xschem as XS
    from n2s.studio import drivers as D
    from n2s.studio.session import Session, sha256
    from n2s.studio.tools import Budget, Workbench

    t0 = time.time()
    d = out / pid
    if d.exists():
        shutil.rmtree(d)
    deck = (BENCH / pid / "input.sp").read_text()
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    s = Session(deck, d, pid, render=False)
    wb = Workbench(s, Budget(), prior=prior, actor="framework")
    rec = {"pair": pid, "notes": []}
    for tag, tb in (("C", True), ("C_proto", False)):
        if tag == "C_proto":
            swaps = ((rec["C"].get("match") or {}).get("coherence_swaps") or 0)
            if not prototype or not rec["C"].get("gated") or not swaps:
                rec["C_proto"] = {"same_as_C": True}      # the coherence step changed no match: the same drawing
                break
        r: dict = {"notes": []}
        idx = D.exemplar_candidate(wb, r, tag=f"exemplar{tag}", min_sim=min_sim, tiebreak=tb)
        ent = r["exemplar_c"]
        if idx is not None:
            v = s.versions[idx]
            ent["sha"] = v.sha
            if v.deliverable:
                if sha256(v.sch) != v.sha:
                    raise RuntimeError(f"{pid} v{idx}: saved file changed")
                ent.update(score_drawing(XS.read_xschem(v.sch, extra_dirs=[Path(v.dir)]), ref))
                ent["selection"] = D.score_version(s, v, prior=prior)
        rec[tag] = ent
        rec["notes"] += r["notes"]
    rec["time"] = round(time.time() - t0, 2)
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--subset", default="dev_confirm90", help="a list of DEV_SUBSETS.json")
    ap.add_argument("--ids", default="", help="comma-separated pair ids instead of --subset")
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-sim", type=float, default=0.0)
    ap.add_argument("--prototype", action="store_true")
    ap.add_argument("--prior", default=str(ROOT / "models/r7/layout_prior_devholdout.pkl"),
                    help="prior of the selection score ('' for none)")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    man = {r["id"]: r for r in json.loads(MANIFEST.read_text())["pairs"]}
    ids = [x for x in a.ids.split(",") if x] if a.ids else json.loads(SUBSETS.read_text())[a.subset]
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
    from n2s import topo_sim
    topo_sim.load_index()
    log = out / "c_offline.jsonl"
    with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex, log.open("a") as fh:
        futs = {ex.submit(one, pid, out, a.min_sim, a.prototype, prior): pid for pid in ids}
        for f in cf.as_completed(futs):
            pid = futs[f]
            try:
                r = f.result()
            except Exception as e:  # noqa: BLE001
                r = {"pair": pid, "error": f"{type(e).__name__}: {str(e)[:300]}", "trace": traceback.format_exc()[-1200:]}
            r.update({k: man[pid].get(k) for k in ("type", "complexity", "source", "family")})
            fh.write(json.dumps(r, default=str) + "\n")
            fh.flush()
            c = r.get("C") or {}
            print(pid, "sim", c.get("sim"), "cov", c.get("coverage"), "DF_X",
                  ((c.get("df") or {}).get("DF_X")), r.get("error", ""), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
