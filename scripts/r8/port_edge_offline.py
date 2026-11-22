"""Offline (no model call): candidate A-ports = the draft A with its port glyphs moved to the drawing edge on their own
side (n2s.studio.portedge), against A and B, on the drafts that scripts/r7/mirror_offline.py re-staged.

For each pair of a mirror_offline output (<src>/<pair>/v<A>/design.sch, the imported draft), a fresh Session imports
A through the gate, applies the port ops (n2s.studio.ops.apply_ops: the edited drawing is saved, reopened, netlisted
by xschem and compared like every version), and scores A and A-ports against the official drawing as mirror_offline
scores its variants. Writes <out>/port_edge.jsonl.

Usage: python3 scripts/r8/port_edge_offline.py --src runs/r8_offline/noctx --out runs/r8_offline/portedge --jobs 3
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
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r7"))

from mirror_offline import score  # noqa: E402
from n2s.benches import BENCH  # noqa: E402


def one(pid, src: Path, rec: dict, out: Path) -> dict:
    from n2s.drawing import Drawing
    from n2s.studio.ops import apply_ops
    from n2s.studio.portedge import port_edge_ops
    from n2s.studio.session import Session
    from n2s.studio.tools import Budget, Workbench

    a_idx = rec["idx"]["A"]
    sch = src / pid / f"v{a_idx}" / "design.sch"
    d = out / pid
    if d.exists():
        shutil.rmtree(d)
    s = Session((BENCH / pid / "input.sp").read_text(), d, pid, render=False)
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    wb = Workbench(s, Budget(), prior=None, actor="framework")
    v0 = wb.import_sch(sch, tag="draft", source="llm")
    res = {"pair": pid, "A_deliverable": bool(v0.deliverable)}
    ops = port_edge_ops(s.drawing(v0.idx))
    res["n_ops"] = len(ops)
    res["A"] = score(s.drawing(v0.idx), ref)
    if not ops:
        res["Ap"] = res["A"]
        res["Ap_deliverable"] = res["A_deliverable"]
        return res
    v, results = apply_ops(s, v0.idx, ops, tag="draftAp")
    res["applied"] = sum(1 for r in results if r and r.get("status") == "applied")
    res["Ap_deliverable"] = bool(v.deliverable) and v.idx != v0.idx
    res["Ap"] = score(s.drawing(v.idx), ref) if v.idx != v0.idx else res["A"]
    res["refused"] = [r.get("reason") for r in results if r and r.get("status") != "applied"][:5]
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "runs/r8_offline/noctx"))
    ap.add_argument("--out", default=str(ROOT / "runs/r8_offline/portedge"))
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args(argv)
    src, out = Path(a.src), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs = {json.loads(x)["pair"]: json.loads(x) for x in (src / "mirror_offline.jsonl").read_text().splitlines()
            if x.strip()}
    log = out / "port_edge.jsonl"
    log.write_text("")
    with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex, log.open("a") as fh:
        futs = {ex.submit(one, pid, src, r, out): pid for pid, r in recs.items() if r.get("idx")}
        for f in cf.as_completed(futs):
            pid = futs[f]
            try:
                r = f.result()
            except Exception as e:  # noqa: BLE001
                r = {"pair": pid, "error": f"{type(e).__name__}: {str(e)[:300]}", "trace": traceback.format_exc()[-1200:]}
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            print(pid, r.get("n_ops"), r.get("Ap_deliverable"), (r.get("A") or {}).get("v2"), (r.get("Ap") or {}).get("v2"),
                  r.get("error", ""), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
