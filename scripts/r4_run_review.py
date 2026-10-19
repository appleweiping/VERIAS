"""Round 4 / E4 (v)-(vi): Designer-Reviewer loop vs matched controls, on top of the designer search.

Per job (circuit, intent record, seed): run the designer search; snapshot the pool; then three continuations from the
same snapshot, each adding the same number of unique routed candidates:
  review   LLM Reviewer (rendered drawing + structure + deterministic critic), verifier-gated edits, <= 3 rounds
  random   random legal edits of the current best (same vocabulary minus intent revision)
  more     more of the shared search (refill rounds)
The selected drawing of the search ('base') and of each continuation is direction-normalized, re-verified and saved.
Writes <out>/<cid>__<tag>__s<seed>/{row.json, base.drawio, review.drawio, random.drawio, more.drawio}.

usage: python scripts/r4_run_review.py --out RUN --intents DIR [--knowledge] [--ids ...] [--seeds 0,100] [--workers 4]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"
KNOWLEDGE = ROOT / "src/n2s/knowledge/analog_schematic_style.md"


def _final(ctx, cfg, pool, c):
    from n2s.drawio import to_drawio
    from probe.m3.drawing import normalize
    sch, text, mirrored, ok = normalize(ctx, c.ev.sch, pool.direction, cfg)
    return (text or to_drawio(sch)), {"idx": c.idx, "source": c.source, "key": list(pool.key(c)[:5]),
                                      "J": c.m.get("J"), "DCO": pool.dco(c)["DCO"], "mirrored": mirrored,
                                      "normalize_ok": ok, "verified": c.m.get("verified"),
                                      "visible_full": c.m.get("visible_full")}


def job(cid, intents, seed, out, knowledge, tag, max_evals, skills=False, port_bar=True):
    from n2s.intent import apply_skills, validate
    from n2s.search import arrangement_context
    from probe.m3.designer_search import run_designer_method
    from probe.m3.reviewer import restore, run_more_search, run_random, run_review, snapshot
    from probe.m3.unique_search import UniqueBudget
    from run_align_deepseek import load_item
    t0 = time.perf_counter()
    d = Path(out) / f"{cid}__{tag}__s{seed}"
    d.mkdir(parents=True, exist_ok=True)
    try:
        item = load_item(FV4 / "inputs" / (cid.removeprefix("al_") + ".sp"))
        ctx = arrangement_context(item, seed_block=seed)
        rec = json.loads((Path(intents) / f"{cid}.json").read_text(encoding="utf-8"))
        raw = rec["raw"]
        it = validate(raw, ctx.c, source=rec.get("source", "llm"))
        if skills:
            it = apply_skills(it, ctx.c)
        # port_bar (2026-10-19, mentor): port terminals stay off gate bars; --legacy-ports = the frozen r4_final run
        cfg = replace(ctx.cfg, coaxial=False, label_port="keep", port_bar=port_bar)
        man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
        row = run_designer_method(ctx, cfg, it, budget=UniqueBudget(**man["budget"]), tag=tag)
        pool = row.pop("_pool")
        snap = snapshot(pool)
        res = {}
        text, res["base"] = _final(ctx, cfg, pool, pool.select_designer())
        (d / "base.drawio").write_text(text, encoding="utf-8")
        kn = KNOWLEDGE.read_text(encoding="utf-8") if knowledge else None
        rlog = run_review(pool, ctx, cfg, it, raw, knowledge=kn, max_evals=max_evals, tag=f"r4_review_{tag}")
        text, res["review"] = _final(ctx, cfg, pool, pool.select_designer())
        (d / "review.drawio").write_text(text, encoding="utf-8")
        n = rlog["n_evals"]
        restore(pool, snap)
        alog = run_random(pool, ctx, cfg, n)
        text, res["random"] = _final(ctx, cfg, pool, pool.select_designer())
        (d / "random.drawio").write_text(text, encoding="utf-8")
        restore(pool, snap)
        mlog = run_more_search(pool, ctx, cfg, n) if n else {"n_evals": 0}
        text, res["more"] = _final(ctx, cfg, pool, pool.select_designer())
        (d / "more.drawio").write_text(text, encoding="utf-8")
        keep = {"cid": cid, "seed": seed, "tag": tag, "intents": str(intents), "knowledge": bool(knowledge),
                "results": res, "review_log": rlog, "random_log": alog, "more_log": mlog,
                "search_row": {k: v for k, v in row.items() if isinstance(v, (int, float, str, bool, type(None)))},
                "wall_job": round(time.perf_counter() - t0, 2)}
        (d / "row.json").write_text(json.dumps(keep, indent=1, default=repr), encoding="utf-8")
        return {"cid": cid, "seed": seed, "ok": True, "n_review": n, "calls": rlog["calls"],
                **{k: v["DCO"] for k, v in res.items()}, "wall": keep["wall_job"]}
    except Exception as e:  # noqa: BLE001
        (d / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        return {"cid": cid, "seed": seed, "ok": False, "error": f"{type(e).__name__}: {e}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--intents", required=True)
    ap.add_argument("--knowledge", action="store_true")
    ap.add_argument("--skills", action="store_true")
    ap.add_argument("--tag", default="review")
    ap.add_argument("--ids", default="")
    ap.add_argument("--seeds", default="0,100")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max_evals", type=int, default=12)
    ap.add_argument("--legacy-ports", action="store_true", help="ports may sit on gate bars (frozen r4_final run)")
    a = ap.parse_args()
    man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
    ids = [e["id"] for e in man["items"]]
    if a.ids:
        want = {"al_" + s.removeprefix("al_") for s in a.ids.split(",")}
        ids = [i for i in ids if i in want]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    jobs = [(cid, int(s)) for cid in ids for s in a.seeds.split(",")]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(job, cid, a.intents, s, a.out, a.knowledge, a.tag, a.max_evals, a.skills,
                          not a.legacy_ports) for cid, s in jobs]
        for f in as_completed(futs):
            r = f.result()
            with open(Path(a.out) / "jobs.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(r) + "\n")
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
