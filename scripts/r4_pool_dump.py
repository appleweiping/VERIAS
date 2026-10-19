"""Round 4 / E1-E2: replay the frozen R3b protocol (formal_v4 inputs, plans, budget, quality filter) and keep EVERY
routed candidate of each search pool, so designer fidelity can be measured per candidate (selection headroom) and the
selected drawing can be compared byte-for-byte with formal_v4 (reproducibility on the round-4 server).

Arms: anchor_v3_twinE (strong no-model control), anchor_v3 (frozen DeepSeek plans, no API call), rule_default, and
`random_plan:<k>` (a random valid PLAN_V3 record under the same slot rules; H1 test, see random_plan()).
Each job writes <out>/<cid>__<arm>__s<seed>/{row.json, candidates.json, cand_<idx>.drawio}.

usage: python scripts/r4_pool_dump.py --out RUN [--ids a,b] [--arms anchor_v3_twinE,anchor_v3] [--seeds 0,100]
                                      [--workers 6]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"


def random_plan(ctx, k: int) -> dict:
    """A random PLAN_V3 record that validates under the production rules: random whole-stage blocks, random main
    order / top / bottom bands / mirrors, random signal nets among the declared non-rail ports. Seeded by (cell, k)."""
    rng = random.Random(f"{ctx.cid}|random_plan|{k}")
    stages = list(ctx.h.stage_ids)
    rng.shuffle(stages)
    blocks, cur = [], []
    for s in stages:
        cur.append(s)
        if rng.random() < 0.5:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    ids = [f"B{i + 1}" for i in range(len(blocks))]

    def arr():
        o = ids[:]
        rng.shuffle(o)
        order, top, bottom = [o[0]], [], []
        for b in o[1:]:
            (order if rng.random() < 0.5 else top if rng.random() < 0.5 else bottom).append(b)
        return {"order": order, "top": top, "bottom": bottom, "mirror": [b for b in ids if rng.random() < 0.5]}
    ports = sorted(p.name for p in getattr(ctx.c.interface, "ports", []) or [] if p.name not in ctx.rm.rails)
    rng.shuffle(ports)
    half = max(1, len(ports) // 2)
    return {"function": "random", "signal_in": ports[:half], "signal_out": ports[half:half + 1] or ports[:1],
            "port_roles": {}, "blocks": [{"id": i, "stages": b, "function": "other", "attach_to": None, "side": None}
                                         for i, b in zip(ids, blocks)],
            "primary": arr(), "alternatives": [arr(), arr()], "pair_verdicts": []}


def job(cid: str, arm: str, seed: int, out: str) -> dict:
    from n2s.drawio import to_drawio
    from n2s.search import arrangement_context
    from n2s.selection_quality import filter_candidates
    from probe.m3.drawing import centres, mirror_schematic, needs_mirror
    from probe.m3.unique_search import UniqueBudget, run_unique_method
    from run_align_deepseek import load_item
    t0 = time.perf_counter()
    d = Path(out) / f"{cid}__{arm.replace(':', '')}__s{seed}"
    d.mkdir(parents=True, exist_ok=True)
    try:
        item = load_item(FV4 / "inputs" / (cid.removeprefix("al_") + ".sp"))
        ctx = arrangement_context(item, seed_block=seed)
        man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
        budget = UniqueBudget(**man["budget"])
        method, plan = arm, None
        if arm == "anchor_v3":
            rec = json.loads((FV4 / "plans" / f"{cid}.json").read_text(encoding="utf-8"))
            plan = rec.get("plan") or {}
        elif arm.startswith("random_plan:"):
            method, plan = "anchor_v3", random_plan(ctx, int(arm.split(":")[1]))
        row = run_unique_method(ctx, method, ctx.cfg, budget=budget, plan=plan, keep_pool=True,
                                selection_filter=filter_candidates)
        pool = row.pop("_pool")
        direction = pool.ctx.z.direction if method != "anchor_v3" else None
        cands = []
        for c in pool.cands:
            sch = c.ev.sch
            text = to_drawio(sch)
            (d / f"cand_{c.idx:03d}.drawio").write_text(text, encoding="utf-8")
            m = {k: v for k, v in c.ev.m.items() if isinstance(v, (int, float, str, bool, type(None), list))}
            cands.append({"idx": c.idx, "source": c.source, "stage": c.stage, "parent": c.parent,
                          "labels": sorted(c.labels), "sha256": hashlib.sha256(text.encode()).hexdigest(), **m})
        sel = row.get("selected_idx")
        keep = {k: v for k, v in row.items() if isinstance(v, (int, float, str, bool, type(None), list, dict))}
        keep.update(arm=arm, cid=cid, seed=seed, wall_job=round(time.perf_counter() - t0, 2),
                    plan_used=plan if arm.startswith("random_plan") else None)
        (d / "candidates.json").write_text(json.dumps(cands, indent=1, default=repr), encoding="utf-8")
        (d / "row.json").write_text(json.dumps(keep, indent=1, default=repr), encoding="utf-8")
        return {"cid": cid, "arm": arm, "seed": seed, "ok": True, "n": len(cands), "selected": sel,
                "J": row.get("J"), "wall": keep["wall_job"]}
    except Exception as e:  # noqa: BLE001 - job failures are recorded, not hidden
        (d / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        return {"cid": cid, "arm": arm, "seed": seed, "ok": False, "error": f"{type(e).__name__}: {e}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default="")
    ap.add_argument("--arms", default="anchor_v3_twinE,anchor_v3,rule_default")
    ap.add_argument("--seeds", default="0,100")
    ap.add_argument("--workers", type=int, default=6)   # 16-CPU quota: 48 CP-SAT threads changed R3b results
    a = ap.parse_args()
    man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
    ids = [e["id"] for e in man["items"]]
    if a.ids:
        want = {"al_" + s.removeprefix("al_") for s in a.ids.split(",")}
        ids = [i for i in ids if i in want]
    jobs = [(cid, arm, int(s)) for cid in ids for arm in a.arms.split(",") for s in a.seeds.split(",")
            if not (arm == "rule_default" and int(s) != 0)]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    log = Path(a.out) / "jobs.jsonl"
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(job, cid, arm, s, a.out): (cid, arm, s) for cid, arm, s in jobs}
        for f in as_completed(futs):
            r = f.result()
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(r) + "\n")
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
