"""Post-hoc DEV4 count-only sensitivity check, using actual frozen-engine Cand objects.

This does not replace the main matched-cap experiment. Full adaptive searches run
first; selection then sees each arm's first N distinct (placement_hash, labels)
candidates, where N is the smaller observed count. No API is used. Search time,
intermediate parent candidates, and adaptive search histories are NOT equalized.
"""
from __future__ import annotations

import argparse
import dataclasses
import gzip
import hashlib
import json
import math
import multiprocessing as mp
import os
import pickle
import shutil
import sys
import tarfile
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

DEV4 = ("al_five_transistor_ota", "al_linear_equalizer", "al_ring_oscillator",
        "al_telescopic_ota_with_bias")
SEEDS = (0, 100)
METHODS = ("anchor_v3", "anchor_v3_twinE")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clean(value):
    """Keep machine-readable JSON strict, including rejected candidates' infinity."""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if dataclasses.is_dataclass(value):
        return clean(dataclasses.asdict(value))
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [clean(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return [clean(v) for v in sorted(value, key=repr)]
    return value


def write_json(path, value):
    Path(path).write_text(json.dumps(clean(value), indent=2, sort_keys=True, allow_nan=False) + "\n",
                          encoding="utf-8")


def install_runtime(path):
    """Import solely from the extracted frozen engine, not the surrounding checkout."""
    root = str(Path(path).resolve())
    sys.path[:0] = [str(Path(root) / "src"), root]
    os.environ.update(N2S_REPO=root, N2S_DEV=root, N2S_PROFILE="r3", N2S_CPSAT_DET="1",
                      N2S_CPSAT_WORKERS="2")


def prepare(source, out):
    source, out = Path(source).resolve(), Path(out).resolve()
    if source == out or source in out.parents:
        raise ValueError("Use a separate sibling output directory; never write inside the main run")
    out.mkdir(parents=True, exist_ok=True)
    runtime = out / "runtime"
    sources = json.loads((source / "engine_sources.json").read_text())
    manifest = json.loads((source / "manifest.json").read_text())
    if tuple(manifest["dev_ids"]) != DEV4:
        raise ValueError("The main manifest's DEV4 scope differs")
    if not runtime.exists():
        runtime.mkdir()
        with tarfile.open(source / "frozen_runtime.tar.gz", "r:gz") as archive:
            members = archive.getmembers()
            for member in members:
                target = (runtime / member.name).resolve()
                if runtime not in target.parents or not member.isfile() or member.name not in sources:
                    raise ValueError(f"Unexpected frozen archive member: {member.name}")
            archive.extractall(runtime, members=members)
    for rel, expected in sources.items():
        if sha(runtime / rel) != expected:
            raise ValueError(f"Frozen engine checksum mismatch: {rel}")
    provenance = out / "provenance"
    provenance.mkdir(exist_ok=True)
    copied = {}
    for rel in ("manifest.json", "engine_sources.json", "results.jsonl"):
        path = provenance / rel
        if not path.exists():
            shutil.copyfile(source / rel, path)
        # Results may still grow in the main run. The first snapshot is kept.
        if rel != "results.jsonl" and sha(path) != sha(source / rel):
            raise ValueError(f"Original provenance changed: {rel}")
        copied[rel] = sha(path)
    for cid in DEV4:
        for rel in (f"plans/{cid}.json", f"inputs/{cid.removeprefix('al_')}.sp"):
            target = provenance / rel
            target.parent.mkdir(exist_ok=True)
            if not target.exists():
                shutil.copyfile(source / rel, target)
            if sha(target) != sha(source / rel):
                raise ValueError(f"Original input or plan changed: {rel}")
            copied[rel] = sha(target)
    script = Path(__file__).resolve()
    protocol = {
        "schema": 1, "purpose": "post-hoc count-only sensitivity; never replaces primary results",
        "scope": [{"id": cid, "seed_block": seed} for cid in DEV4 for seed in SEEDS],
        "methods": METHODS, "workers": 2, "cpsat_workers": 2, "api_calls": 0,
        "deduplication": "first occurrence of (placement_hash, sorted labels), including failed candidates",
        "count_rule": "N = min(unique count in anchor_v3, unique count in anchor_v3_twinE)",
        "subset": "first N distinct candidates in original evaluation order; no outcome-dependent sampling",
        "selection": "original Pool.select on actual Cand objects with each arm's original order/direction",
        "normalization": "original drawing.normalize, followed by full evaluation of saved actual drawio",
        "limits": ["Post-hoc: the DEV outcomes were already observed before this protocol was created",
                   "Full adaptive searches run first; only final selection candidate counts are equalized",
                   "Search histories, stage mix, and wall time are not equalized",
                   "Parent candidates may be duplicates or outside the truncated subset; all are retained"],
        "engine_sha256": hashlib.sha256(json.dumps(sources, sort_keys=True,
                                                    ensure_ascii=False).encode()).hexdigest(),
        "frozen_archive_sha256": sha(source / "frozen_runtime.tar.gz"),
        "supplement_script_sha256": sha(script), "provenance_sha256": copied,
        "source_run": str(source), "runtime": str(runtime),
    }
    path = out / "protocol.json"
    if path.exists() and json.loads(path.read_text()) != clean(protocol):
        raise ValueError("Protocol differs from existing run; preserve it and use a new output directory")
    write_json(path, protocol)
    shutil.copyfile(script, out / "compare_equal_candidates.py") if script != out / script.name else None
    return protocol, manifest


def unique_candidates(pool):
    first, distinct, duplicates = {}, [], {}
    for candidate in pool.cands:
        key = (candidate.ev.ph, tuple(sorted(candidate.labels)))
        if key not in first:
            first[key] = candidate.idx
            distinct.append(candidate)
        else:
            duplicates[candidate.idx] = first[key]
    return distinct, duplicates


def run_pair(job):
    out, runtime, entry, seed, engine_sha = job
    install_runtime(runtime)
    from scripts.run_align_deepseek import checked_item
    from n2s.config import profile
    from n2s.display import scene_from_drawio
    from n2s.drawio import read_drawio, to_drawio
    from n2s.pipeline import evaluate
    from n2s.search import arrangement_context
    from probe.m3.agent import anchor_slots
    from probe.m3.drawing import measure, normalize
    from probe.m3.roles import matched_edit
    from probe.m3.search import Evaluator, Pool, run_method

    out = Path(out)
    pair_id = f"{entry['id']}__s{seed}"
    folder = out / "pairs" / pair_id
    folder.mkdir(parents=True, exist_ok=True)
    t_pair = time.perf_counter()
    plan_path = out / "provenance" / "plans" / f"{entry['id']}.json"
    record = json.loads(plan_path.read_text())
    if record.get("input_sha256") != entry["sha256"]:
        raise ValueError("Plan/input checksum mismatch")
    arms = {}
    for method in METHODS:
        t0 = time.perf_counter()
        item = checked_item(entry, out / "provenance" / "inputs")
        ctx = arrangement_context(item, seed_block=seed)
        raw = record.get("plan", {})
        slots = anchor_slots(ctx, ctx.cfg, raw=raw)
        edits = slots["pairs"].edits
        drops = sum(e[1] == "drop" for e in edits)
        adds = sum(e[1] == "add" for e in edits)
        control = matched_edit(ctx.pairs0, ctx.pc, drops, adds)
        t_ready = time.perf_counter()
        original = run_method(ctx, method, ctx.cfg, Evaluator(), keep_pool=True,
                              **({"plan": raw} if method == "anchor_v3" else {"pairs": control}))
        pool = original.pop("_pool")
        distinct, duplicate_of = unique_candidates(pool)
        direction = (slots["direction"] if method == "anchor_v3" else ctx.z.direction) or ctx.z.direction
        order = (slots["order"] if method == "anchor_v3" else ctx.z.order) or ctx.z.order
        arms[method] = {"ctx": ctx, "item": item, "pool": pool, "original": original,
                        "distinct": distinct, "duplicate_of": duplicate_of,
                        "direction": direction, "order": order, "plan_status": slots["status"],
                        "pair_edits": edits, "control_pair_edits": control.edits,
                        "wall_prepare": t_ready - t0,
                        "wall_search": time.perf_counter() - t_ready,
                        "wall_full": time.perf_counter() - t0}
        print(f"generated {pair_id} {method}: actual={len(pool.cands)} unique={len(distinct)}", flush=True)
    n = min(len(a["distinct"]) for a in arms.values())
    if n == 0:
        raise ValueError("Empty candidate pool; no count-matched comparison exists")
    rows = []
    for method, arm in arms.items():
        ctx, pool = arm["ctx"], arm["pool"]
        subset = arm["distinct"][:n]
        assert len({(c.ev.ph, tuple(sorted(c.labels))) for c in subset}) == n
        t_select = time.perf_counter()
        chosen, tie = pool.select(arm["order"], arm["direction"], cands=subset)
        sch = chosen.ev.sch
        mirrored, norm_ok = False, True
        if pool.cfg.direction:
            sch, _, mirrored, norm_ok = normalize(ctx, sch, arm["direction"], pool.cfg)
        wall_select = time.perf_counter() - t_select
        drawing = folder / f"{method}.drawio"
        drawing.write_text(to_drawio(sch), encoding="utf-8")
        saved_text = drawing.read_text(encoding="utf-8")
        # Parse the actual saved bytes. Explicit scene parsing avoids the frozen
        # reader's local text-variable shadow when reconstructing visibility;
        # it does not alter search, scoring, selection or any engine file.
        actual = read_drawio(saved_text, name=ctx.c.name, scene=False)
        actual.meta["scene"] = scene_from_drawio(saved_text)
        t_verify = time.perf_counter()
        verdict = evaluate(arm["item"]["circuit"], actual, via_drawio=False, cfg=profile("r3"))
        wall_verify = time.perf_counter() - t_verify
        metrics = measure(ctx, sch, saved_text, verdict["verified"], chosen.m["rung"], chosen.labels, pool.cfg)
        selected_indices = [c.idx for c in subset]
        trace = []
        for candidate in pool.cands:
            trace.append({"index": candidate.idx, "parent": candidate.parent,
                          "slot": candidate.slot, "stage": candidate.stage, "source": candidate.source,
                          "seed": candidate.state.seed, "placement_hash": candidate.ev.ph,
                          "labels": sorted(candidate.labels), "duplicate_of": arm["duplicate_of"].get(candidate.idx),
                          "included": candidate.idx in selected_indices, "selected": candidate.idx == chosen.idx,
                          "arrangement_key": candidate.state.arr.key() if candidate.state.arr else None,
                          "pairs_hard_hash": candidate.state.pairs.hard_hash(),
                          "pairs_soft_hash": candidate.state.pairs.soft_hash(),
                          "pair_edits": candidate.state.pairs.edits,
                          "metrics": candidate.m, "evaluation_seconds": candidate.ev.t,
                          "draw_sha256": hashlib.sha256(candidate.ev.text.encode()).hexdigest(),
                          "production_verdict": candidate.ev.sch.meta.get("production_verdict")})
        write_json(folder / f"{method}.candidates.json", trace)
        # Persist the actual objects, including semantic order/direction, states,
        # drawings, topology, and full parent chain. Never reselect from JSON traces.
        objects = folder / f"{method}.candidates.pkl.gz"
        with gzip.open(objects, "wb") as fh:
            # The search context contains unpickleable solver-proto caches.
            # Every actual Cand is kept intact; select only needs its cfg and
            # these candidates, plus the explicitly saved semantic arguments.
            pickle.dump({"candidates": pool.cands, "cfg": pool.cfg,
                         "direction": arm["direction"], "order": arm["order"],
                         "original_row": arm["original"]}, fh, protocol=pickle.HIGHEST_PROTOCOL)
        # Prove that saved objects reproduce the same selection without a reroute.
        with gzip.open(objects, "rb") as fh:
            restored = pickle.load(fh)
        replay_pool = Pool.__new__(Pool)
        replay_pool.cfg, replay_pool.cands = restored["cfg"], restored["candidates"]
        replay_subset = unique_candidates(replay_pool)[0][:n]
        replay, replay_tie = replay_pool.select(restored["order"], restored["direction"], cands=replay_subset)
        if replay.idx != chosen.idx or replay_tie != tie:
            raise AssertionError("Actual-object selection replay differs")
        row = {"id": entry["id"], "seed_block": seed, "method": method, "N": n,
               "n_evaluated": len(pool.cands), "n_unique": len(arm["distinct"]),
               "candidate_indices": selected_indices, "selected_index": chosen.idx,
               "selected_parent": chosen.parent, "pl_hash": chosen.ev.ph, "labels": sorted(chosen.labels),
               "direction": arm["direction"], "order": arm["order"],
               "tie": tie, "dir_mirrored": mirrored, "normalization_ok": norm_ok,
               "all_metrics": metrics, "certificate": verdict,
               "original_search_row": arm["original"], "config": pool.cfg,
               "wall_prepare": arm["wall_prepare"], "wall_search": arm["wall_search"],
               "wall_full_search": arm["wall_full"], "wall_select_normalize": wall_select,
               "wall_saved_file_verify": wall_verify,
               "input_sha256": entry["sha256"], "plan_sha256": sha(plan_path),
               "engine_sha256": engine_sha, "drawing_sha256": sha(drawing),
               "objects_sha256": sha(objects), "object_selection_replay": True,
               "plan_status": arm["plan_status"], "requested_pair_edits": arm["pair_edits"],
               "control_pair_edits": arm["control_pair_edits"], "api_calls": 0}
        row.update({k: metrics[k] for k in ("X", "Lw", "J", "B", "WL", "area", "K", "S")})
        row.update({k: verdict.get(k) for k in ("verified", "visible_full", "exact_bound", "exact_attr", "issues")})
        write_json(folder / f"{method}.json", row)
        rows.append(row)
    result = {"id": entry["id"], "seed_block": seed, "N": n, "arms": rows,
              "wall_pair": time.perf_counter() - t_pair, "engine_sha256": engine_sha}
    write_json(folder / "pair.json", result)
    return clean(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-run", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--first-pair", action="store_true", help="fixed first DEV4 case at seed 0 only")
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("Set PYTHONHASHSEED=0 before starting the process")
    out = Path(args.out).resolve()
    protocol, manifest = prepare(args.source_run, out)
    entries = {e["id"]: e for e in manifest["items"]}
    scope = protocol["scope"][:1] if args.first_pair else protocol["scope"]
    jobs = [(str(out), protocol["runtime"], entries[s["id"]], s["seed_block"], protocol["engine_sha256"])
            for s in scope if not (out / "pairs" / f"{s['id']}__s{s['seed_block']}" / "pair.json").exists()]
    print(f"{len(jobs)} fixed pairs pending; 2 workers; no API calls", flush=True)
    with ProcessPoolExecutor(max_workers=2, mp_context=mp.get_context("spawn")) as executor:
        futures = {executor.submit(run_pair, job): job for job in jobs}
        for future in as_completed(futures):
            job = futures[future]
            try:
                pair = future.result()
                print(f"DONE {pair['id']} s={pair['seed_block']} N={pair['N']} "
                      + " ".join(f"{r['method']}:V={r['verified']},J={r['J']}" for r in pair["arms"]), flush=True)
            except Exception:
                path = out / "pairs" / f"{job[2]['id']}__s{job[3]}" / "error.txt"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(traceback.format_exc(), encoding="utf-8")
                raise
    pairs = []
    for s in protocol["scope"]:
        path = out / "pairs" / f"{s['id']}__s{s['seed_block']}" / "pair.json"
        if path.exists():
            pairs.append(json.loads(path.read_text()))
    write_json(out / "results.json", {"completed_pairs": len(pairs), "expected_pairs": 8, "pairs": pairs})


if __name__ == "__main__":
    main()
