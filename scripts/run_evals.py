"""Visual round-trip + blind pairwise preference over the PNG artifacts of a run_bench output dir.

  python scripts/run_evals.py --run runs/pilot2 --set ag_strat --per-tier 8 \
      --vrt-methods rules,weave,agent_vis,direct --reader gpt-6-astra \
      --pairs agent_vis:weave,agent_vis:rules,agent_vis:direct --judges gpt-6-astra,grok-4.6 --workers 6
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n2s.evals import preference, visual_roundtrip  # noqa: E402
from run_bench import NO_LLM, load_set  # noqa: E402

lock = threading.Lock()


def png_path(art: Path, cid: str, method: str, model: str):
    tag = method if method in NO_LLM else model
    p = art / f"{cid}__{method}__{tag}.png"
    return p if p.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--set", default="ag_strat")
    ap.add_argument("--per-tier", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default="claude-sonnet-5", help="model whose LLM-method artifacts to use")
    ap.add_argument("--vrt-methods", default="")
    ap.add_argument("--reader", default="gpt-6-astra")
    ap.add_argument("--pairs", default="")
    ap.add_argument("--judges", default="gpt-6-astra")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--tiers", default="", help="comma list of size tiers to include (default: all)")
    ap.add_argument("--ids", default="", help="comma list of circuit ids to include (default: all)")
    ap.add_argument("--max-dev", type=int, default=0, help="only circuits with at most this many devices")
    a = ap.parse_args()
    run = Path(a.run)
    art = run / "artifacts"
    out = run / "evals.jsonl"
    done = set()
    if out.exists():
        for l in out.read_text().splitlines():
            r = json.loads(l)
            done.add(tuple(r["key"]))
    items = load_set(a.set, a.per_tier, a.seed)
    if a.tiers:
        from n2s.datasets import size_tier
        keep = set(a.tiers.split(","))
        items = [it for it in items if size_tier(len(it["circuit"].devices)) in keep]
    if a.ids:
        keep_ids = set(a.ids.split(","))
        items = [it for it in items if it["id"] in keep_ids]
    if a.max_dev:
        items = [it for it in items if len(it["circuit"].devices) <= a.max_dev]
    jobs = []
    for it in items:
        cid = it["id"]
        for m in [x for x in a.vrt_methods.split(",") if x]:
            for reader in a.reader.split(","):
                key = ("vrt", cid, m, reader)
                p = png_path(art, cid, m, a.model)
                if p and key not in done:
                    jobs.append((key, it, p, None))
        for pr in [x for x in a.pairs.split(",") if x]:
            mx, my = pr.split(":")
            px, py = png_path(art, cid, mx, a.model), png_path(art, cid, my, a.model)
            if not (px and py):
                continue
            for j in a.judges.split(","):
                key = ("pref", cid, f"{mx}>{my}", j)
                if key not in done:
                    jobs.append((key, it, px, py))
    print(f"{len(jobs)} eval jobs", flush=True)

    def work(job):
        key, it, p1, p2 = job
        rec = {"key": list(key), "id": it["id"], "n_dev": len(it["circuit"].devices)}
        try:
            if key[0] == "vrt":
                rec.update(visual_roundtrip(p1.read_bytes(), it["circuit"], model=key[3], tag=f"vrt:{it['id']}"))
                rec["method"] = key[2]
            else:
                s, votes = preference(p1.read_bytes(), p2.read_bytes(), key[3], tag=f"judge:{it['id']}")
                rec.update(pair=key[2], judge=key[3], score=s, votes=votes)
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)[:300]
        return rec

    with ThreadPoolExecutor(a.workers) as ex:
        for k, f in enumerate(as_completed([ex.submit(work, j) for j in jobs])):
            rec = f.result()
            if "error" not in rec:
                with lock, open(out, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
            print(f"[{k + 1}/{len(jobs)}] {rec['key']} {rec.get('vrt_exact', rec.get('score'))} {rec.get('error', '')[:80]}", flush=True)


if __name__ == "__main__":
    main()
