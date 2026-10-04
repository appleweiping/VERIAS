"""Re-score saved artifacts with the current extractor/metrics (generation and evaluation are decoupled).

  python scripts/rescore.py --run ../runs/A3_ag_main --set ag_main [--workers 16]

Reads results.jsonl, re-reads each row's saved .drawio, recomputes every metric with pipeline.evaluate (exactness,
readability, names, labels, conventions) plus reference agreement, keeps generation-side fields (LLM usage, wall
time, selection details, ...), recomputes the selection score, writes results_rescored.jsonl.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_bench import NO_LLM, load_set  # noqa: E402

GEN_KEYS = {"id", "source", "method", "model", "n_dev", "tier", "abl", "seed_offset", "wall", "llm_in", "llm_out",
            "llm_calls", "llm_latency", "llm_latency_live", "llm_cached", "agent_time", "gen_time", "ladder",
            "weave_self_match", "parse_ok", "eesch_check", "selected", "n_cands", "n_distinct"}
_items = {}


def _init(set_name, per_tier):
    global _items
    _items = {it["id"]: it for it in load_set(set_name, per_tier, 0)}


def stem(r):
    m = r["method"]
    off = r.get("seed_offset", 0)
    return f"{r['id']}__{m}__{m if m in NO_LLM else r['model']}" + (f"__s{off}" if off else "")


def work(args):
    row, art = args
    from n2s.agent import score
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    from n2s.graph import iso_net_mapping
    from n2s.metrics import convention_score, conventions, reference_agreement
    from n2s.pipeline import evaluate
    from n2s.recognize import recognize
    it = _items.get(row["id"])
    f = Path(art) / f"{stem(row)}.drawio"
    if it is None or not f.exists() or "error" in row:
        return row
    c = it["circuit"]
    sch = read_drawio(f.read_text(encoding="utf-8"), name=c.name)
    out = {k: v for k, v in row.items() if k in GEN_KEYS}
    ev = evaluate(c, sch, via_drawio=False)          # sch is already the re-read deliverable
    out.update({k: v for k, v in ev.items() if not isinstance(v, (dict, list))})
    if it.get("orig_circuit") is not None:           # anonymized input: conventions with the true names
        orig = it["orig_circuit"]
        ext, _ = extract(sch)
        m1 = iso_net_mapping(c, ext, "strict")
        inv = {v: k for k, v in it["rename"].items() if v != "0"}
        gnd = next((n for n in orig.nets() if it["rename"].get(n) == "0"), "0")
        netmap = {e: (inv.get(n) or gnd) for e, n in m1.items()} if m1 else None
        conv = conventions(sch, orig, recognize(orig), ext=ext if netmap else None, netmap=netmap)
        out.update({f"conv_{k}": v for k, v in conv.items()})
        out["convention_score"] = convention_score(conv)
    if it.get("ref_schematic") is not None:
        out.update(reference_agreement(sch, it["ref_schematic"]))
    out["sel_score"] = score(out) if out.get("exact_strict") else None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--set", required=True)
    ap.add_argument("--per-tier", type=int, default=8)
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    run = Path(a.run)
    rows = [json.loads(l) for l in open(run / "results.jsonl")]
    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(a.set, a.per_tier)) as ex:
        res = list(ex.map(work, [(r, str(run / "artifacts")) for r in rows], chunksize=4))
    with open(run / "results_rescored.jsonl", "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    print(f"rescored {len(res)} rows -> {run / 'results_rescored.jsonl'}")


if __name__ == "__main__":
    main()
