"""Round 6: re-verify every DELIVERED drawing with the final code (one uniform verdict, whenever the job ran).

  python scripts/r6_reverify.py --run runs/r6_final [--arms a,b] [--workers 3] [--out RUN/reverify.jsonl]

For each job: a copy of the delivered files (flat: final/; hierarchical: the design copy final/ with every cell) is
re-opened and saved by xschem (identical bytes required), netlisted by xschem, compared name-bound with the source
(flattened from the top for hierarchical designs) and checked by Netgen against the original deck (n2s.xs.verify).
The verdict is written per job; r6_evaluate reads it when present (electrical_ok = the job's own verdict AND this one).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))


def reverify(job: str) -> dict:
    from n2s.engineer.loader import load_deck
    from n2s.xs.editor import Editor
    from n2s.xs.verify import check
    ad = Path(job)
    pair = ad.parent.name
    deck = ROOT / "data" / "r6_bench" / pair / "input.sp"
    rec = {"pair": pair, "arm": ad.name}
    if (ad / "design.json").exists():
        d = json.loads((ad / "design.json").read_text(encoding="utf-8"))
        cell, src = d["top"], ad / "final"
        if not (src / f"{cell}.sch").exists():
            return {**rec, "ok": False, "error": "no delivered design copy"}
    else:
        s = json.loads((ad / "session.json").read_text(encoding="utf-8"))
        if s.get("selected") is None:
            return {**rec, "ok": False, "error": "nothing delivered"}
        src = ad / "final"
        sch = next(src.glob("*.sch"), None)
        if sch is None:
            return {**rec, "ok": False, "error": "no delivered schematic"}
        cell = sch.stem
    from n2s.xs.editor import sha256_file
    rec["sch_sha256"] = sha256_file(src / f"{cell}.sch")      # the delivered file this verdict belongs to
    with tempfile.TemporaryDirectory(prefix="n2s_rev_") as td:
        wd = Path(td) / "w"
        shutil.copytree(src, wd, ignore=shutil.ignore_patterns("*.png", "*.svg", "runs", "lvs"))
        ed = Editor(wd, cell)
        try:
            ro = ed.reopen_check()
            c = load_deck(deck)["circuit"]
            r = check(ed, c, deck)
        except Exception as e:  # noqa: BLE001 - recorded
            return {**rec, "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}
    nb = r.get("name_bound") or {}
    ng = r.get("netgen") or {}
    return {**rec, "ok": bool(r.get("ok")) and bool(ro.get("identical")), "reopen_identical": ro.get("identical"),
            "name_bound_ok": nb.get("ok"), "issues": (nb.get("issues") or [])[:5], "netgen": ng.get("verdict"),
            "netgen_reference": ng.get("reference"), "summary": r.get("summary") or r.get("error")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--arms", default="")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    run = Path(a.run)
    arms = set(filter(None, a.arms.split(",")))
    jobs = [str(ad) for pd in sorted(p for p in run.iterdir() if p.is_dir()) for ad in sorted(pd.iterdir())
            if ad.is_dir() and (not arms or ad.name in arms) and not (ad / "job.lock").exists()
            and ((ad / "session.json").exists() or (ad / "design.json").exists())]
    out = Path(a.out) if a.out else run / "reverify.jsonl"
    recs = []
    with ProcessPoolExecutor(a.workers) as ex:
        for r in ex.map(reverify, jobs):
            recs.append(r)
            print(json.dumps({k: r.get(k) for k in ("pair", "arm", "ok", "netgen", "error")}), flush=True)
    out.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    bad = [r for r in recs if not r.get("ok")]
    print(f"{len(recs)} delivered drawings re-verified, {len(bad)} not exact -> {out}")


if __name__ == "__main__":
    main()
