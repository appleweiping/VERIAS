"""Re-score saved artifacts with the current extractor/metrics (generation and evaluation are decoupled).

  python scripts/rescore.py --run ../runs/A_ag_main --set ag_main [--workers 16]

Reads results.jsonl, re-reads each row's saved .drawio, recomputes exactness / readability / conventions /
reference agreement, keeps generation-side fields (LLM usage, wall time, ...), writes results_rescored.jsonl.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_bench import load_set  # noqa: E402

GEN_KEYS = {"id", "source", "method", "model", "n_dev", "tier", "abl", "wall", "llm_in", "llm_out", "llm_calls",
            "llm_latency", "agent_time", "gen_time", "ladder", "weave_self_match", "parse_ok", "eesch_check", "sel_score"}
_items = {}


def _init(set_name, per_tier):
    global _items
    _items = {it["id"]: it for it in load_set(set_name, per_tier, 0)}


def stem(r):
    m = r["method"]
    return f"{r['id']}__{m}__{m if m in ('rules', 'rules_bon', 'weave', 'human', 'elk') else r['model']}"


def work(args):
    row, art = args
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    from n2s.graph import connection_f1, equivalent, ged_similarity, iso_net_mapping
    from n2s.metrics import convention_score, conventions, readability, reference_agreement
    from n2s.recognize import recognize
    it = _items.get(row["id"])
    f = Path(art) / f"{stem(row)}.drawio"
    if it is None or not f.exists() or "error" in row:
        return row
    c = it["circuit"]
    sch = read_drawio(f.read_text(encoding="utf-8"), name=c.name)
    ext, xstats = extract(sch)
    out = {k: v for k, v in row.items() if k in GEN_KEYS}
    out["n_net"] = len(c.nets())
    out["exact_strict"] = equivalent(c, ext, "strict")
    out["exact_nobulk"] = equivalent(c, ext, "nobulk")
    out["ged_sim"] = 100.0 if out["exact_strict"] else ged_similarity(c, ext, "strict")
    out["conn_f1"] = 1.0 if out["exact_strict"] else connection_f1(c, ext, "strict")
    out.update(xstats)
    out.update(readability(sch))
    orig = it.get("orig_circuit") or c
    if it.get("orig_circuit") is not None:
        m1 = iso_net_mapping(c, ext, "strict")
        inv = {v: k for k, v in it["rename"].items() if v != "0"}
        gnd = next((n for n in orig.nets() if it["rename"].get(n) == "0"), "0")
        netmap = {e: (inv.get(n) or gnd) for e, n in m1.items()} if m1 else None
    else:
        netmap = iso_net_mapping(c, ext, "strict") if out["exact_strict"] else (
            iso_net_mapping(c, ext, "nobulk") if out["exact_nobulk"] else None)
    conv = conventions(sch, orig, recognize(orig), ext=ext if netmap else None, netmap=netmap)
    out.update({f"conv_{k}": v for k, v in conv.items()})
    out["convention_score"] = convention_score(conv)
    if it.get("ref_schematic") is not None:
        out.update(reference_agreement(sch, it["ref_schematic"]))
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
