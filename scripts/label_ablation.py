"""Separate the LLM's label choices from the rest of its intent (no new LLM calls; re-realizes saved intents).

For every circuit whose final ANCHOR drawing used an LLM intent:
  full_s0   : the saved final intent, realized with seed 0             (same-seed control)
  nolab_s0  : the same intent without label_nets, seed 0               (effect of the LLM's labels inside its intent)
  rbon_lab  : default (rules-only) intent + the LLM's label_nets, best of 4 seeds under the fixed score
              (Rules-BoN given the LLM's labels; compare with Rules-BoN)
Run on the server from the dev dir:
  python scripts/label_ablation.py --run ../runs/A2_ag_main --set ag_main --out ../runs/G_labels/ag_main.jsonl
"""
import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n2s.agent import realize_intent, score  # noqa: E402
from n2s.recognize import recognize  # noqa: E402
from run_bench import load_set  # noqa: E402

KEYS = ("exact_strict", "exact_nobulk", "crossings", "bends", "n_labels", "wirelength_per_dev", "area_per_dev", "convention_score")


def job(args):
    item, intent = args
    c = item["circuit"]
    st = recognize(c)
    out = {"id": item["id"], "n_dev": len(c.devices), "llm_labels": len(intent.get("label_nets") or [])}
    try:
        _, ev = realize_intent(c, st, intent, seed=0)
        out["full_s0"] = {k: ev.get(k) for k in KEYS}
        nolab = dict(intent, label_nets=[])
        _, ev = realize_intent(c, st, nolab, seed=0)
        out["nolab_s0"] = {k: ev.get(k) for k in KEYS}
        best = None
        for sd in range(4):
            _, ev = realize_intent(c, st, {"label_nets": list(intent.get("label_nets") or [])}, seed=sd)
            if best is None or score(ev) < score(best):
                best = ev
        out["rbon_lab"] = {k: best.get(k) for k in KEYS}
    except Exception as e:  # noqa: BLE001
        out["error"] = repr(e)[:300]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    items = {it["id"]: it for it in load_set(a.set, 15, 0)}
    jobs = []
    for f in sorted(Path(a.run, "artifacts").glob("*__agent_vis__claude-sonnet-5.intent.json")):
        cid = f.name.split("__")[0]
        intent = json.loads(f.read_text()).get("intent") or {}
        if intent and cid in items:
            jobs.append((items[cid], intent))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["id"] for l in out.read_text().splitlines() if l.strip()} if out.exists() else set()
    jobs = [j for j in jobs if j[0]["id"] not in done]
    print(f"{len(jobs)} circuits to realize", flush=True)
    with Pool(a.workers) as p, out.open("a") as fh:
        for r in p.imap_unordered(job, jobs):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            print(r["id"], r.get("error", "ok"), flush=True)


if __name__ == "__main__":
    main()
