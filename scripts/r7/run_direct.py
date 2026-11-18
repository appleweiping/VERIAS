"""Run the LLM-direct baseline (model writes the xschem file; same gate and fix rounds) on a benchmark sample.

Usage: python scripts/r7/run_direct.py --split dev --per-tier 10 --jobs 2 [--rules FILE | --no-rules] [--resume]
Writes runs/r7/<split>/llm_direct/<pair>/... and runs/r7/<split>/llm_direct.jsonl (one record per pair, with the
fidelity of the delivered drawing - or of the last version when nothing was deliverable - against the reference).

House rules: by default n2s.studio.brief.house_rules(), the round-7 rules the draft arms get (the protocol's "same
house rules"); --rules FILE for another text, --no-rules for none. Each record carries the rules' sha256, the code
version (n2s.provenance: git commit, dirty hash, claude --version; a dirty tree is refused without --allow-dirty) and
harness "run_direct". Without --resume every selected pair is re-run (appended; analyze7 keeps the last record per
pair and refuses an arm whose records mix code versions); --resume skips pairs whose last record has this code
version and no infra_error. A model call that failed for infrastructure reasons (timeout, usage limit, ...: any error
other than a reply without the JSON object) marks the record 'infra_error' (analyze7 lists it apart, never as a
method failure). 'time' includes session set-up and evaluation; compare harnesses on model_latency_s.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

BENCH = ROOT / "data/external/r7_bench"


MODEL_ERRORS = ("no JSON object in the reply",)          # as n2s.studio.drivers: the model's own failure


def one(pid, split, rules_text, rounds, profile, ledger, code=None):
    from n2s import fidelity as F
    from n2s.baselines.llm_direct7 import run
    from n2s.drawing import Drawing
    from n2s.model import get_client

    out = ROOT / "runs/r7" / split / "llm_direct" / pid
    rec = {"pair": pid, "arm": "llm_direct", "split": split, "harness": "run_direct", **(code or {}),
           "rules_sha": hashlib.sha256(rules_text.encode()).hexdigest()[:16], "rules_chars": len(rules_text)}
    t0 = time.time()
    try:
        from n2s.baselines.llm_direct7 import mechanics_sha
        from n2s.bench7 import load_design

        deck = (BENCH / pid / "input.sp").read_text()
        rec["mechanics_sha"] = mechanics_sha(load_design(deck, pid, flatten=False))   # llm_direct7.mechanics_text
        cl = get_client(profile, ledger=ledger)
        r = run(deck, out, cl, rules_text, rounds=rounds, name=pid)
        rec.update({k: v for k, v in r.items() if k != "rounds"})
        rec["calls"] = len(r["rounds"])
        rec["out_tokens"] = sum((x.get("usage") or {}).get("output_tokens") or 0 for x in r["rounds"])
        rec["model_latency_s"] = round(sum(x.get("latency_s") or 0.0 for x in r["rounds"]), 3)
        infra = [str(x["error"]) for x in r["rounds"] if x.get("error") and
                 not any(str(x["error"]).startswith(m) for m in MODEL_ERRORS)]
        if infra:
            rec["infra_error"] = infra[-1][:300]
        rec["cost_usd_notional"] = round(sum(x.get("cost_usd") or 0 for x in r["rounds"]), 4)
        vs = [json.loads(l) for l in (out / "versions.jsonl").read_text().splitlines()] if (out / "versions.jsonl").exists() else []
        rec["named_ok_any"] = any(v["checks"].get("named_ok") for v in vs)
        rec["iso_any"] = any(v["checks"].get("iso") for v in vs)
        idx = r["final"] if r["final"] is not None else (len(vs) - 1 if vs else None)
        if idx is not None and (out / f"v{idx}" / "drawing.json").exists():
            d = Drawing.from_json((out / f"v{idx}" / "drawing.json").read_text())
            ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
            ident = {n: n for n in d.devices if n in ref.devices}
            rec["df_named"] = F.score(d, ref, ident) if ident else None
            rec["compact"] = F.compactness(d)
            rec["scored_version"] = idx
        if idx is not None and idx < len(vs):           # as run7 / run_studio: what the framework completed
            rec["couplings_added"] = (vs[idx].get("checks") or {}).get("couplings_added")
            rec["cells"] = (vs[idx].get("metrics") or {}).get("cells")
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1200:]
    rec["time"] = round(time.time() - t0, 1)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--per-tier", type=int, default=10)
    ap.add_argument("--ids", default="")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--rules", default="", help="house rules file (default: n2s.studio.brief.house_rules())")
    ap.add_argument("--no-rules", action="store_true", help="no house rules at all")
    ap.add_argument("--profile", default="claude-code-opus")
    ap.add_argument("--resume", action="store_true",
                    help="skip pairs whose last record has this code version and no infra_error")
    ap.add_argument("--allow-dirty", action="store_true", help="run from a tree that differs from HEAD (recorded)")
    a = ap.parse_args()
    if a.split == "test":
        print("refused: test is locked")
        return 2
    from n2s.provenance import code_version

    code = code_version(model=True)
    if code.get("dirty") and not a.allow_dirty:
        print(f"refused: the tree differs from HEAD ({code['code_version']}); commit, or pass --allow-dirty")
        return 2
    if a.no_rules:
        rules = ""
    elif a.rules:
        rules = Path(a.rules).read_text()
    else:
        from n2s.studio.brief import house_rules
        rules = str(house_rules())
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())
    pool = [r for r in man["pairs"] if r["split"] == a.split and r["reference"].startswith("exact")]
    if a.ids:
        ids = a.ids.split(",")
    else:
        ids = []
        for tier in ("simple", "medium", "complex"):
            t = sorted([r for r in pool if r["complexity"] == tier], key=lambda r: hashlib.sha256(r["id"].encode()).hexdigest())
            ids += [r["id"] for r in t[: a.per_tier]]
    log = ROOT / "runs/r7" / a.split / "llm_direct.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    if a.resume and log.exists():         # skip pairs recorded at this code version (a pair's directory is rebuilt)
        last = {}
        for line in log.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                last[r["pair"]] = r
        done = {p for p, r in last.items() if r.get("code_version") == code["code_version"]
                and not r.get("infra_error")}
        ids = [i for i in ids if i not in done]
    ledger = str(ROOT / "runs/r7" / a.split / "llm_direct_ledger.jsonl")
    with cf.ThreadPoolExecutor(a.jobs) as ex, log.open("a") as fh:
        futs = [ex.submit(one, pid, a.split, rules, a.rounds, a.profile, ledger, code) for pid in ids]
        for f in cf.as_completed(futs):
            rec = f.result()
            fh.write(json.dumps(rec, default=str) + "\n")
            fh.flush()
            df = (rec.get("df_named") or {}).get("DF_X")
            print(rec["pair"], "deliverable", rec.get("deliverable"), "DF_X", None if df is None else round(df, 3),
                  "calls", rec.get("calls"), rec.get("error", ""), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
