"""Offline name-anchored rescoring of cached VLM read-backs (WP-L; I4 §4.5 / §7 E1). No API call is ever made.

For every read-back record of runs/<run>/evals.jsonl (key ['vrt', circuit, method, reader]) the reader's cached reply is
looked up by the exact response-cache key of evals.visual_roundtrip (same prompt, same image bytes, same parameters),
re-scored with evals.score_reading (name-anchored: exact_named, error_class, name typos, per-net records with the
drawing styles of the method's .drawio) and written as one JSON line. Byte-identical PNGs (e.g. Rules-BoN and ANCHOR
drawing the same picture) are deduplicated: one record per (reader, PNG sha256, circuit) with a multiplicity and the
list of methods sharing it, so paired statistics count each picture once; the effective n is reported.
A missing cache entry is recorded as cache_miss (never fetched).

  python scripts/rescore_readback.py --run runs/A3_test --set ag_test --per-tier 30 --seed 1 --out rescored_A3_test.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import n2s.llm as LLM  # noqa: E402


def _offline(*a, **k):
    raise RuntimeError("offline: rescore_readback never calls an API")


@contextmanager
def _offline_calls():
    """Block API calls only during this operation, including exceptional exits."""
    previous = LLM._call
    LLM._call = _offline
    try:
        yield
    finally:
        LLM._call = previous

from n2s.drawio import read_drawio  # noqa: E402
from n2s.evals import READ_PROMPT, score_reading  # noqa: E402

READ_PARAMS = {"temperature": 0.0, "max_tokens": 8000}


def cached_reply(png: bytes, model: str, sample_id: int = 0, cache_dir: Path | None = None):
    """The cached reply of evals.visual_roundtrip for this image and reader, or None (no API call)."""
    messages = [{"role": "user", "content": [{"type": "text", "text": READ_PROMPT}, LLM.image_part(png)]}]
    k = LLM._key(model, messages, READ_PARAMS, sample_id)
    cp = (cache_dir or LLM.CACHE_DIR) / k[:2] / f"{k}.json"
    if not cp.exists():
        return None
    return json.loads(cp.read_text(encoding="utf-8"))


def artifact(art: Path, cid: str, method: str, model: str, ext: str):
    for tag in (method, model):
        p = art / f"{cid}__{method}__{tag}.{ext}"
        if p.exists():
            return p
    return None


def rescore(run: Path, circuits: dict, model_tag: str, cache_dir=None, readers=None, methods=None):
    """Yield one record per unique (reader, circuit, PNG) with multiplicity."""
    art = run / "artifacts"
    groups = defaultdict(list)
    with open(run / "evals.jsonl") as fh:
        for line in fh:
            r = json.loads(line)
            key = r.get("key") or []
            if not key or key[0] != "vrt":
                continue
            _, cid, method, reader = key
            if (readers and reader not in readers) or (methods and method not in methods) or cid not in circuits:
                continue
            png = artifact(art, cid, method, model_tag, "png")
            if png is None:
                continue
            data = png.read_bytes()
            groups[(reader, cid, hashlib.sha256(data).hexdigest())].append((method, r, png))
    for (reader, cid, sha), members in sorted(groups.items()):
        method, old, png = members[0]
        rec = {"reader": reader, "id": cid, "png_sha256": sha, "multiplicity": len(members),
               "methods": sorted(m for m, _, _ in members), "old_vrt_exact": old.get("vrt_exact"),
               "old_vrt_f1": old.get("vrt_f1")}
        with _offline_calls():
            reply = cached_reply(png.read_bytes(), reader, cache_dir=cache_dir)
            if reply is None:
                rec["cache_miss"] = True
            else:
                drawio = artifact(art, cid, method, model_tag, "drawio")
                sch = read_drawio(drawio.read_text(encoding="utf-8")) if drawio else None
                s = score_reading(reply["text"], circuits[cid], model=reader, usage=reply.get("usage"), drawing=sch)
                rec.update({k: v for k, v in s.items() if k != "vrt_rejected"})
                rec["vrt_rejected_n"] = len(s.get("vrt_rejected") or [])
        # Do not keep a global guard installed while a caller holds a paused
        # generator or stops consuming it after this record.
        yield rec


def summarize(recs):
    by = defaultdict(list)
    for r in recs:
        if not r.get("cache_miss"):
            by[r["reader"]].append(r)
    lines = []
    for reader, rs in sorted(by.items()):
        n_raw = sum(r["multiplicity"] for r in rs)
        ex_iso = sum(bool(r.get("vrt_exact_iso")) for r in rs)
        ex_named = sum(bool(r.get("vrt_exact")) for r in rs)
        cls = Counter(r.get("vrt_error_class") for r in rs)
        lines.append(f"{reader}: records {n_raw}, effective n (unique pictures) {len(rs)}; exact_iso {ex_iso}/{len(rs)}, "
                     f"exact_named {ex_named}/{len(rs)}; error classes {dict(cls)}")
        sty = defaultdict(lambda: [0, 0])
        for r in rs:
            for nrec in r.get("vrt_nets") or []:
                st = nrec.get("style", "?")
                sty[st][0] += bool(nrec["correct"])
                sty[st][1] += 1
        lines.append("   per-net accuracy by drawing style: " +
                     ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(sty.items())))
    return lines


@_offline_calls()
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--set", default="ag_test")
    ap.add_argument("--per-tier", type=int, default=30)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--model", default="claude-sonnet-5", help="model tag of the LLM-method artifacts")
    ap.add_argument("--readers", default="")
    ap.add_argument("--methods", default="")
    ap.add_argument("--cache", default="", help="response cache directory (default n2s.llm.CACHE_DIR), read-only")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from run_bench import load_set
    circuits = {it["id"]: it["circuit"] for it in load_set(a.set, a.per_tier, a.seed)}
    recs = list(rescore(Path(a.run), circuits, a.model, Path(a.cache) if a.cache else None,
                        set(filter(None, a.readers.split(","))), set(filter(None, a.methods.split(",")))))
    with open(a.out, "w") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")
    miss = sum(1 for r in recs if r.get("cache_miss"))
    print(f"{len(recs)} unique pictures rescored ({miss} cache misses, never fetched) -> {a.out}")
    for line in summarize(recs):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
