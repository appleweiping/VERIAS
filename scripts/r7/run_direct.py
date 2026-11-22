"""Run the LLM-direct baseline (model writes the xschem file; same gate and fix rounds) on a benchmark sample.

Usage: python scripts/r7/run_direct.py --split dev --per-tier 10 --jobs 2 [--rules FILE | --no-rules] [--resume]
       [--out-root DIR] [--cache-dir DIR] [--cache-mode read]
Writes <out-root>/<split>/<arm>/<pair>/... and <out-root>/<split>/<arm>.jsonl (one record per pair, with the
fidelity of the delivered drawing - or of the last version when nothing was deliverable - against the reference);
model calls go to <out-root>/<split>/<arm>_ledger.jsonl. <out-root> defaults to runs/r7 (an offline smoke run uses a
scratch root). The replay cache is --cache-dir, else $N2S_CACHE_DIR, else runs/r7/llm_cache (as run_studio.py /
run_eesch.py); --cache-mode read replays without a model call (a miss is an infrastructure failure).

House rules: by default n2s.studio.brief.house_rules(), the round-7 rules the draft arms get (the protocol's "same
house rules"); --rules FILE for another text, --no-rules for none. The arm is labelled by its rules (arm_label;
merge review finding 9): llm_direct (the default rules), llm_direct-norules, llm_direct+rules<sha8> (another text),
so a variant never shares a record file, ledger or job directory with the default run. Each record carries the rules'
sha256 (None without rules, which analyze7 reads as 'none'), the code
version (n2s.provenance: git commit, dirty hash, claude --version; a dirty tree is refused without --allow-dirty) and
harness "run_direct". Without --resume every selected pair is re-run (appended; analyze7 keeps the last record per
pair and refuses an arm whose records mix code versions); --resume skips pairs whose last record has this code
version and no infra_error. A model call that failed for infrastructure reasons (timeout, usage limit, ...: any error
other than a reply without the JSON object) marks the record 'infra_error' (analyze7 lists it apart, never as a
method failure). 'time' includes session set-up and evaluation; compare harnesses on model_latency_s.

Locked splits (test, AMSchem Core40) are refused unless --i-am-frozen (at the frozen tag). They, and any --subset,
select pairs as run_eesch.select_ids does: --ids and/or --subset (TEST_SUBSETS.json on test), test pairs only from
test_llm, never a whole split by default.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.benches import BENCH, LOCKED, manifest as _manifest, reference  # noqa: E402 - r7, Core40, ALIGN (round 8)
RUNS = ROOT / "runs/r7"
CACHE = RUNS / "llm_cache"
ARM = "llm_direct"


MODEL_ERRORS = ("no JSON object in the reply",)          # as n2s.studio.drivers: the model's own failure


def rules_sha(rules_text: str) -> str | None:
    """sha256 (16 hex digits) of the house-rule text the requests carry; None without rules (analyze7: 'none')."""
    return hashlib.sha256(rules_text.encode()).hexdigest()[:16] if rules_text else None


def arm_label(rules_text: str, default_rules: str) -> str:
    """llm_direct with the default house rules, llm_direct-norules without, llm_direct+rules<sha8> with another text."""
    if not rules_text:
        return f"{ARM}-norules"
    if rules_text == default_rules:
        return ARM
    return f"{ARM}+rules{rules_sha(rules_text)[:8]}"


def one(pid, split, rules_text, rounds, profile, ledger, code=None, *, arm=ARM, out_root=None, cache_dir=None,
        cache_mode=None, client_factory=None):
    from n2s import fidelity as F
    from n2s import amschem_metrics as AM
    from n2s.baselines.llm_direct7 import run
    from n2s.drawing import Drawing
    from n2s.model import get_client

    out = Path(out_root or RUNS) / split / arm / pid
    rec = {"pair": pid, "arm": arm, "split": split, "harness": "run_direct", **(code or {}),
           "rules_sha": rules_sha(rules_text), "rules_chars": len(rules_text)}
    t0 = time.time()
    try:
        from n2s.baselines.llm_direct7 import mechanics_sha
        from n2s.bench7 import load_design

        deck = (BENCH / pid / "input.sp").read_text()
        rec["mechanics_sha"] = mechanics_sha(load_design(deck, pid, flatten=False))   # llm_direct7.mechanics_text
        cl = client_factory() if client_factory is not None else \
            get_client(profile, cache_dir=cache_dir, cache_mode=cache_mode, ledger=ledger)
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
            ref = reference(pid)                     # None on a reference-free benchmark (B3: ALIGN)
            ident = {n: n for n in d.devices if n in ref.devices} if ref is not None else {}
            rec["df_named"] = F.score(d, ref, ident) if ident else None
            rec["amschem"] = AM.scores(d, ref, deliverable=bool(rec.get("deliverable")))   # AMSchem Eq. 14-16
            if ref is None:
                rec["reference_free"] = True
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


def main(argv=None, client_factory=None) -> int:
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
    ap.add_argument("--out-root", default=str(RUNS), help="runs root (default runs/r7); smoke runs use a scratch root")
    ap.add_argument("--cache-dir", default="", help="replay cache (default $N2S_CACHE_DIR, else runs/r7/llm_cache)")
    ap.add_argument("--cache-mode", default="", help="readwrite | read | write | off (default $N2S_CACHE_MODE)")
    ap.add_argument("--subset", default="", help="a pre-registered subset (TEST_SUBSETS.json on test, e.g. test_llm)")
    ap.add_argument("--i-am-frozen", action="store_true", help="run a locked split (test, core40) at the frozen tag")
    a = ap.parse_args(argv)
    if a.split in LOCKED and not a.i_am_frozen:
        print(f"refused: the {a.split} split is locked until the freeze (pass --i-am-frozen at the frozen tag)")
        return 2
    from n2s.provenance import code_version

    code = code_version(model=True)
    if code.get("dirty") and not a.allow_dirty:
        print(f"refused: the tree differs from HEAD ({code['code_version']}); commit, or pass --allow-dirty")
        return 2
    from n2s.studio.brief import house_rules
    default_rules = str(house_rules())
    if a.no_rules:
        rules = ""
    elif a.rules:
        rules = Path(a.rules).read_text()
    else:
        rules = default_rules
    arm = arm_label(rules, default_rules)
    out_root = Path(a.out_root)
    cache = a.cache_dir or os.environ.get("N2S_CACHE_DIR") or str(CACHE)
    mode = a.cache_mode or os.environ.get("N2S_CACHE_MODE") or None
    man = _manifest()
    pool = [r for r in man["pairs"] if r["split"] == a.split and r["reference"].startswith("exact")]
    if a.split in LOCKED or a.subset:
        # locked splits and pre-registered subsets: the EEschematic / AMSchem harness's selection (test: only the
        # test_llm pairs; an unknown pair or subset is an error; a whole split is never run by default)
        import run_eesch as RE
        ids = RE.select_ids(a.split, ids=a.ids, subset=a.subset, frozen=a.i_am_frozen)
    elif a.ids:
        ids = a.ids.split(",")
    else:
        ids = []
        for tier in ("simple", "medium", "complex"):
            t = sorted([r for r in pool if r["complexity"] == tier], key=lambda r: hashlib.sha256(r["id"].encode()).hexdigest())
            ids += [r["id"] for r in t[: a.per_tier]]
    log = out_root / a.split / f"{arm}.jsonl"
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
    ledger = str(out_root / a.split / f"{arm}_ledger.jsonl")
    print(f"{arm} {a.split}: {len(ids)} pairs (cache {cache}; {code['code_version']}; rules {rules_sha(rules)})",
          flush=True)
    with cf.ThreadPoolExecutor(a.jobs) as ex, log.open("a") as fh:
        futs = [ex.submit(one, pid, a.split, rules, a.rounds, a.profile, ledger, code, arm=arm, out_root=out_root,
                          cache_dir=cache, cache_mode=mode, client_factory=client_factory) for pid in ids]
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
