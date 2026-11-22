"""AMSchem baseline arms on the round-8 harness (n2s.baselines.amschem7): amschem (the full three-stage pipeline),
amschem_direct (Direct-IR) and amschem_direct_fewshot (Direct-IR + Few-shot, k = 2 dev exemplars).

Same records, gate, evaluation, replay cache and ledger as scripts/r7/run_eesch.py, whose helpers it reuses (pair
selection, resume, directory guard, evaluation, cost fields). Locked splits (test, core40) need --i-am-frozen.

Usage: python3 scripts/r8/run_amschem.py --split dev --subset dev_probe30 --arm amschem --jobs 2 --out-root runs/r8
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import shutil
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r7"))

import run_eesch as RE  # noqa: E402
from n2s.benches import BENCH, LOCKED, reference  # noqa: E402

HARNESS = "run_amschem"
MODES = {"amschem": "full", "amschem_direct": "direct", "amschem_direct_fewshot": "direct_fewshot"}


def run_pair(pid: str, split: str, out_root, client_factory, arm: str, *, code=None, profile: str = "",
             render: bool = True) -> dict:
    from n2s.baselines import amschem7 as AM
    from n2s.drawing import Drawing

    mode = MODES[arm]
    out = Path(out_root) / split / arm / pid
    rec = {"pair": pid, "arm": arm, "split": split, "harness": HARNESS, **(code or {}), "profile": profile,
           "config": AM.config(mode)}
    why = RE.guard_dir(out, harness=HARNESS)
    if why:
        return {**rec, "refused": why, "error": f"refused: {why}"}
    t0 = time.time()
    try:
        if out.exists():
            shutil.rmtree(out)
        deck = (BENCH / pid / "input.sp").read_text()
        ref = reference(pid)                           # None on a reference-free benchmark (B3: ALIGN)
        res = AM.run(deck, out, client_factory(), pid, mode=mode, render=render)
        s, v = res["session"], res["version"]
        c = (v.checks or {}) if v is not None else {}
        rec.update({"deliverable": bool(res["deliverable"]), "xs_named_ok": c.get("named_ok"), "xs_iso": c.get("iso"),
                    "stable": c.get("stable"), "xs_named_diffs": (c.get("diffs") or [])[:10],
                    "gate_error": c.get("error"), "findings": c.get("findings"), "sha": v.sha if v else None,
                    "stages": res["stages"], "blocks": res["blocks"], "ports_added": res.get("ports_added"),
                    "fewshot_k": res.get("fewshot_ids")})
        rec.update(RE.cost_fields(res["calls"]))
        rec["infra_error"] = str(res["infra_error"])[:300] if res["infra_error"] else None
        rec.update(RE.evaluate(s, v, bool(res["deliverable"]), ref))
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1500:]
    rec["time"] = round(time.time() - t0, 2)
    out.mkdir(parents=True, exist_ok=True)
    (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
    return rec


def main(argv=None, client_factory=None, code=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--split", default="dev")
    ap.add_argument("--arm", default="amschem", choices=sorted(MODES))
    ap.add_argument("--ids", default="")
    ap.add_argument("--subset", default="")
    ap.add_argument("--per-tier", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--profile", default="claude-code-opus")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--out-root", default=str(ROOT / "runs/r8"))
    ap.add_argument("--cache-dir", default="")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--allow-dirty", action="store_true")
    ap.add_argument("--i-am-frozen", action="store_true")
    a = ap.parse_args(argv)
    if a.split in LOCKED and not a.i_am_frozen:
        print(f"refused: the {a.split} split is locked until the freeze (pass --i-am-frozen at the frozen tag)")
        return 2
    from n2s.provenance import code_version
    code = code or code_version()
    if code.get("dirty") and not a.allow_dirty:
        print(f"refused: the tree differs from HEAD ({code.get('code_version')}); commit, or pass --allow-dirty")
        return 2
    ids = RE.select_ids(a.split, ids=a.ids, subset=a.subset, per_tier=a.per_tier, limit=a.limit,
                        frozen=a.i_am_frozen)
    root = Path(a.out_root)
    log = root / a.split / f"{a.arm}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    if a.resume:
        done = RE.resume_done(log, code.get("code_version"))
        ids = [i for i in ids if i not in done]
    if client_factory is None:
        from n2s.model import get_client
        cache = a.cache_dir or str(ROOT / "runs/r7/llm_cache")
        ledger = root / a.split / f"{a.arm}_ledger.jsonl"
        client_factory = lambda: get_client(a.profile, cache_dir=cache, ledger=ledger)  # noqa: E731
    print(f"{a.arm} {a.split}: {len(ids)} pairs ({code.get('code_version')}; jobs {a.jobs})", flush=True)
    with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex, log.open("a") as fh:
        futs = {ex.submit(run_pair, pid, a.split, root, client_factory, a.arm, code=code, profile=a.profile,
                          render=not a.no_render): pid for pid in ids}
        for f in cf.as_completed(futs):
            r = f.result()
            if r.get("refused"):
                print(f"{r['pair']}: refused ({r['refused']})", flush=True)
                continue
            fh.write(json.dumps(r, default=str) + "\n")
            fh.flush()
            print(f"{r['pair']} {a.arm}: deliverable {r.get('deliverable')} calls {r.get('calls')} "
                  f"time {r.get('time')} {r.get('error', '')}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
