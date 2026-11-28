"""Parallel batch staging helper (`scripts/r9/batch_stage_drafts.py`) for Turn-1/Turn-2 `.sch` drafts."""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "N2S_CPSAT_WORKERS"):
    os.environ.setdefault(_v, "1")

import argparse
import concurrent.futures as cf
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r9"))

from draft_helper import stage_sch  # noqa: E402


def _stage_one(args_tup: tuple[str, str, str, int, str]) -> dict:
    pid, job_dir_s, sch_name, turn, backbone = args_tup
    jdir = Path(job_dir_s)
    arm = "direct_draft" if "direct" in sch_name else "verias_draft"
    meta_f = jdir / f"{arm}_meta.json"
    final_f = jdir / f"{arm}_final.sch"
    t1_f = jdir / f"{arm}_turn1.sch"
    if turn == 1 and meta_f.exists() and t1_f.exists():
        try:
            prev = json.loads(meta_f.read_text())
            if prev.get("turn") in (1, 2):
                return prev
        except Exception:  # noqa: BLE001
            pass
    sch_p = jdir / sch_name
    if not sch_p.exists():
        return {"pair": pid, "arm": arm, "deliverable": False, "missing": True}
    return stage_sch(pid, jdir, sch_p, arm, turn, backbone)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids-file", required=True)
    ap.add_argument("--draft-dir", default=str(ROOT / "runs/r9_drafts/pro"))
    ap.add_argument("--backbone", default="pro")
    ap.add_argument("--jobs", type=int, default=2)
    args = ap.parse_args()

    pids = [x.strip() for x in Path(args.ids_file).read_text().splitlines() if x.strip()]
    droot = Path(args.draft_dir)
    tasks = []
    for pid in pids:
        jdir = str(droot / pid)
        tasks.append((pid, jdir, "raw_direct_t1.sch", 1, args.backbone))
        tasks.append((pid, jdir, "raw_verias_t1.sch", 1, args.backbone))

    recs = []
    with cf.ProcessPoolExecutor(max_workers=args.jobs) as ex:
        for r in ex.map(_stage_one, tasks):
            recs.append(r)

    for arm in ("direct_draft", "verias_draft"):
        sub = [r for r in recs if r.get("arm") == arm]
        deliv = sum(bool(r.get("deliverable")) for r in sub)
        rep = sum(bool(r.get("needs_repair")) for r in sub)
        print(f"[batch_stage] {arm}: deliv={deliv}/{len(sub)} ({100.0*deliv/max(1,len(sub)):.1f}%), needs_repair={rep}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
