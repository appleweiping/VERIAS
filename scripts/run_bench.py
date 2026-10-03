"""Benchmark runner: methods x circuits -> JSONL of metrics (+ draw.io / PNG artifacts).

Example:
  python scripts/run_bench.py --set ag_strat --per-tier 8 --methods rules,agent_plan,agent_vis,direct \
      --model claude-sonnet-5 --out /media/lenovo/data2/netlist2schematic/runs/pilot --workers 6
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s import datasets as D  # noqa: E402
from n2s.agent import realize_intent, run_agent, score  # noqa: E402
from n2s.baselines import llm_direct  # noqa: E402
from n2s.baselines import weave as weave_bl  # noqa: E402
from n2s.baselines import elk as elk_bl  # noqa: E402
from n2s.baselines import eeschematic as eesch_bl  # noqa: E402
from n2s.drawio import to_drawio  # noqa: E402
from n2s.pipeline import evaluate  # noqa: E402
from n2s.recognize import recognize  # noqa: E402
from n2s.render import to_png  # noqa: E402

lock = threading.Lock()


def load_set(name, per_tier, seed):
    if name == "ag_strat":
        return D.stratified(D.analoggenie(), per_tier, seed)
    if name == "ag_main":            # frozen main transistor-level benchmark: 30/tier (S, M, L) + all XL
        return D.stratified(D.analoggenie(), 30, 0)
    if name == "ag_abl":             # ablation subset: first 15 of each S/M/L tier of ag_main
        main = D.stratified(D.analoggenie(), 30, 0)
        out, cnt = [], {}
        for it in main:
            t = D.size_tier(len(it["circuit"].devices))
            if t != "XL(>45)" and cnt.get(t, 0) < 15:
                cnt[t] = cnt.get(t, 0) + 1
                out.append(it)
        return out
    if name == "ag_abl_sm":          # S and M tiers of the ablation subset (expensive baselines)
        return [it for it in load_set("ag_abl", per_tier, seed) if D.size_tier(len(it["circuit"].devices)) in ("S(<=10)", "M(11-25)")]
    if name == "ag_all":
        return D.analoggenie(exclude_subckt=False)
    if name == "align":
        return D.align()
    if name == "align_main":         # real designs, excluding the 978-device stress case (scalability only)
        return [it for it in D.align() if len(it["circuit"].devices) <= 500]
    if name == "align_xxl":
        return [it for it in D.align() if len(it["circuit"].devices) > 500]
    if name == "handmade":
        return D.handmade()
    if name == "ltspice":
        return D.circuits_ltspice()
    if name == "anon":
        return D.anon_set(per_tier, seed)
    raise ValueError(name)


def run_one(item, method, model, art_dir: Path, save_png: bool, rounds: int, n_samples: int):
    c, cap = item["circuit"], item.get("caption")
    t0 = time.time()
    row = {"id": item["id"], "source": item["source"], "method": method, "model": model if method not in ("rules", "rules_bon", "weave", "human", "elk") else "-",
           "n_dev": len(c.devices), "tier": D.size_tier(len(c.devices)),
           "abl": __import__("os").environ.get("N2S_ABL", "")}
    try:
        if method == "human":
            sch = item["ref_schematic"]
            ev = evaluate(c, sch)
        elif method == "rules":
            st = recognize(c)
            sch, ev = realize_intent(c, st, {})
        elif method == "rules_bon":     # matched budget: 1 + rounds candidates, same selection score as the agent
            st = recognize(c)
            best = None
            for sd in range(2 + rounds):    # agent pool = default + plan + `rounds` critic revisions
                s_, e_ = realize_intent(c, st, {}, seed=sd)
                if best is None or score(e_) < score(best[1]):
                    best = (s_, e_)
            sch, ev = best
        elif method in ("agent_plan", "agent_vis", "agent_novis", "agent_bon", "agent_nohint"):
            visual = method in ("agent_vis", "agent_nohint")
            rds = 0 if method in ("agent_plan", "agent_bon") else rounds
            ns = n_samples if method == "agent_bon" else 1
            sch, ev, intent, log = run_agent(c, model, caption=cap, n_samples=ns, rounds=rds, visual=visual,
                                             render_fn=to_png, tag=f"{method}:{item['id']}",
                                             hints=method != "agent_nohint")
            (art_dir / f"{item['id']}__{method}__{model}.intent.json").write_text(json.dumps({"intent": intent, "log": log}))
        elif method == "eeschematic":
            sch, info = eesch_bl.run(c, model, tag=f"eesch:{item['id']}", max_llm_calls=150)
            ev = evaluate(c, sch)
            u = info.get("usage") or {}
            ev.update(llm_in=u.get("in", 0), llm_out=u.get("out", 0), llm_calls=info.get("llm_calls"),
                      eesch_check=info.get("check_passed"))
        elif method == "elk":
            sch = elk_bl.run(c)
            ev = evaluate(c, sch)
        elif method == "weave":
            sch, info = weave_bl.run(c, timeout=1800)
            ev = evaluate(c, sch)
            ev["weave_self_match"] = info.get("match")
            (art_dir / f"{item['id']}__weave.asc").write_text(info.get("asc", ""))
        elif method == "direct":
            sch, info = llm_direct.run(c, model, tag=f"direct:{item['id']}")
            ev = evaluate(c, sch)
            ev.update(llm_in=info["usage"]["in"], llm_out=info["usage"]["out"], llm_calls=1,
                      llm_latency=0 if info["cached"] else info["latency"], parse_ok=info.get("parse_ok"))
        else:
            raise ValueError(method)
        if item.get("orig_circuit") is not None:      # anonymized input: score conventions with the true names
            from n2s.drawio import read_drawio
            from n2s.extract import extract
            from n2s.graph import iso_net_mapping
            from n2s.metrics import convention_score, conventions
            sch_r = read_drawio(to_drawio(sch))
            ext, _ = extract(sch_r)
            m1 = iso_net_mapping(c, ext, "strict")
            inv = {v: k for k, v in item["rename"].items() if v != "0"}
            netmap = None
            if m1 is not None:
                orig_gnd = next((n for n in item["orig_circuit"].nets() if item["rename"].get(n) == "0"), "0")
                netmap = {e: (inv.get(n) or orig_gnd) for e, n in m1.items()}
            conv = conventions(sch_r, item["orig_circuit"], recognize(item["orig_circuit"]),
                               ext=ext if netmap else None, netmap=netmap)
            ev.update({f"conv_{k}": v for k, v in conv.items()})
            ev["convention_score"] = convention_score(conv)
        if item.get("ref_schematic") is not None:
            from n2s.metrics import reference_agreement
            ev.update(reference_agreement(sch, item["ref_schematic"]))
        row.update({k: v for k, v in ev.items() if not isinstance(v, (dict, list))})
        row["sel_score"] = score(ev) if ev.get("exact_strict") else None
        stem = f"{item['id']}__{method}__{model if method not in ('rules', 'rules_bon', 'weave', 'human', 'elk') else method}"
        (art_dir / f"{stem}.drawio").write_text(to_drawio(sch), encoding="utf-8")
        if save_png:
            try:
                png = to_png(sch, scale=1.5 if len(c.devices) <= 80 else 0.6)
            except Exception:  # noqa: BLE001  (huge drawings: skip the preview, keep the metrics)
                png = None
            if png:
                (art_dir / f"{stem}.png").write_bytes(png)
    except Exception as e:  # noqa: BLE001
        row["error"] = repr(e)[:300]
        row["trace"] = traceback.format_exc()[-800:]
    row["wall"] = round(time.time() - t0, 2)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="ag_strat")
    ap.add_argument("--per-tier", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--methods", default="rules")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--n-samples", type=int, default=4)
    ap.add_argument("--png", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    out = Path(a.out)
    art = out / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    res_path = out / "results.jsonl"
    done = set()
    if res_path.exists():
        for line in res_path.read_text().splitlines():
            r = json.loads(line)
            if "error" not in r:
                done.add((r["id"], r["method"], r["model"]))
    items = load_set(a.set, a.per_tier, a.seed)
    if a.limit:
        items = items[: a.limit]
    jobs = []
    for it in items:
        for m in a.methods.split(","):
            key = (it["id"], m, a.model if m not in ("rules", "rules_bon", "weave", "human", "elk") else "-")
            if key not in done:
                jobs.append((it, m))
    print(f"{len(items)} circuits, {len(jobs)} jobs pending", flush=True)
    with ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(run_one, it, m, a.model, art, a.png, a.rounds, a.n_samples) for it, m in jobs]
        for k, f in enumerate(as_completed(futs)):
            row = f.result()
            with lock:
                with open(res_path, "a") as fh:
                    fh.write(json.dumps(row) + "\n")
            print(f"[{k + 1}/{len(jobs)}] {row['id']} {row['method']} exact={row.get('exact_strict')} "
                  f"x={row.get('crossings')} err={row.get('error', '')[:80]}", flush=True)


if __name__ == "__main__":
    main()
