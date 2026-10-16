"""Frozen, description-free ALIGN pilot for the integrated arrangement framework.

prepare records input hashes before any API call; plans makes real DeepSeek calls;
run compares identical search budgets; report prints paired raw metrics.  This is a
development pilot, not an unseen-source generalization or human-readability study.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import os
import statistics
import subprocess
import sys
import tarfile
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

# Selected for circuit-family/size coverage, before looking at any pilot outcomes.
# Near-duplicate bulk/guard-ring/charge-flow variants are deliberately not repeated.
SAMPLE = {
    "five_transistor_ota": "small differential amplifier",
    "telescopic_ota": "stacked/cascode amplifier",
    "current_mirror_ota": "current-mirror amplifier",
    "cascode_current_mirror_ota": "larger cascoded mirror amplifier",
    "double_tail_sense_amplifier": "clocked regenerative comparator",
    "high_speed_comparator": "high-speed comparator",
    "linear_equalizer": "equalizer signal path",
    "variable_gain_amplifier": "variable-gain signal path",
    "switched_capacitor_filter": "switched-capacitor/filter network",
    "telescopic_ota_with_bias": "amplifier with explicit bias generation",
    "ring_oscillator": "oscillator feedback loop",
    "sc_dc_dc_converter": "switched-capacitor converter",
}
METHODS = ("anchor_v3", "anchor_v3_twinE", "c_proxy", "c_beam", "c_level")
DEV4 = ("five_transistor_ota", "linear_equalizer", "ring_oscillator", "telescopic_ota_with_bias")
LATENCY3 = ("five_transistor_ota", "linear_equalizer", "ring_oscillator")


def selected_entries(manifest, ids):
    wanted = {"al_" + s.removeprefix("al_") for s in ids.split(",")} if ids else None
    return [e for e in manifest["items"] if wanted is None or e["id"] in wanted]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def engine_sources():
    # Independent editor/export prototypes are not imported by this runtime. They
    # are developed in a sibling staging tree and are outside this frozen run.
    excluded = {"design_hierarchy.py", "hierarchy_render.py", "virtuoso.py"}
    paths = sorted(set((ROOT / "src" / "n2s").rglob("*.py")) |
                   set((ROOT / "probe" / "m3").rglob("*.py")) |
                   {Path(__file__).resolve(), ROOT / "scripts/server/launch_align_deepseek.sh"})
    return {str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths if p.name not in excluded}


def require_preflight(out, manifest):
    p = Path(out) / "preflight.json"
    if not p.exists():
        raise ValueError("Run the preflight command before API calls or candidate search")
    rec = json.loads(p.read_text(encoding="utf-8"))
    if (rec.get("manifest_sha256") != manifest["manifest_sha256"] or rec.get("passed") != len(manifest["items"])
            or rec.get("engine_sha256") != digest(engine_sources())):
        raise ValueError("Preflight failed or input/engine changed; repeat preflight before proceeding")


def load_item(path):
    """Use the strict front end directly: no lossy reconstruction of the top cell."""
    from n2s.netlist import parse_top
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    c = parse_top(text, path.stem, profile="r3", title=False, file=str(path), base_dir=path.parent)
    # Cell title is not a semantic hint. Device/model/net names remain C-raw inputs.
    c.name = "cell_" + hashlib.sha256(path.stem.encode()).hexdigest()[:8]
    return {"id": "al_" + path.stem, "source": "ALIGN", "caption": None, "circuit": c,
            "path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def prepare(a):
    from n2s.agent import plan_request_params
    root = Path(a.out)
    root.mkdir(parents=True, exist_ok=True)
    entries, rejects = [], []
    paths = {p.stem: p for p in sorted(Path(a.data).glob("*.sp"))}
    wanted = list(SAMPLE) if not a.ids else [s.removeprefix("al_") for s in a.ids.split(",")]
    missing = sorted(set(wanted) - set(paths))
    if missing:
        raise ValueError(f"ALIGN inputs missing: {missing}")
    # Audit all available examples; only the preselected sample enters the experiment.
    audit = []
    for name, path in paths.items():
        try:
            item = load_item(path)
            entry = {"id": item["id"], "file": path.name, "sha256": item["sha256"],
                     "n_dev": len(item["circuit"].devices),
                     "ports": [p.name for p in item["circuit"].interface.ports]}
            audit.append(entry)
            if name in wanted:
                entries.append(dict(entry, reason=SAMPLE.get(name, "explicit requested subset"),
                                    upstream_path=f"examples/{name}/{name}.sp"))
        except Exception as exc:  # keep rejected examples in the denominator
            rejects.append({"file": path.name, "error": str(exc)})
    selected = {e["file"].removesuffix(".sp"): e for e in entries}
    failed = sorted(set(wanted) - set(selected))
    if failed:
        raise ValueError(f"Selected examples rejected by strict parser: {failed}; rejects={rejects}")
    manifest = {"schema": 1, "purpose": "ALIGN development pilot; no held-out/generalization claim",
                "source": "https://github.com/ALIGN-analoglayout/ALIGN-public/tree/master/examples",
                "source_commit": "8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18",
                "source_bytes": "12 default sample files byte-match the pinned upstream example decks",
                "selection": "family and size coverage fixed before API calls; excludes near duplicates",
                "items": [selected[n] for n in wanted], "model": a.model,
                "request_params": plan_request_params(getattr(a, "thinking", None), getattr(a, "reasoning_effort", None)),
                "methods": a.methods.split(","), "seed_blocks": [int(x) for x in (a.seeds or "0").split(",")],
                "dev_ids": ["al_" + s for s in DEV4], "dev_repeat_seed_blocks": [100],
                "latency_ids": ["al_" + s for s in LATENCY3],
                "latency_budget": "extra moves = floor(plan original live latency / median baseline routed evaluation seconds), capped 64; frozen before extra jobs",
                "stages": "4 fixed dev cases first; remaining 8 acceptance; dev repeated at seed block 100",
                "budget": {"arrangements": 8, "moves": 12, "labels": 8,
                           "label_space": "g_free minus source-derived main path, common to all arms",
                           "seeds_per_arrangement": 2, "latency_bonus": False,
                           "llm_soft_pairs": "common hard pairs; control soft add/drop counts match validated plan"},
                "primary": ["verified", "visible_full", "X", "Lw", "J", "B", "WL", "area", "wall_total"],
                "input_condition": "C-raw: no circuit title/description, canonical device order",
                "audit": {"total": len(paths), "accepted": len(audit), "rejects": rejects}}
    manifest["manifest_sha256"] = digest(manifest)
    p = root / "manifest.json"
    if p.exists() and json.loads(p.read_text()) != manifest:
        raise ValueError("Existing manifest differs; use a new output directory")
    p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Frozen {len(entries)} circuits, {len(manifest['methods'])} arms, "
          f"{len(manifest['seed_blocks'])} seed blocks; strict input audit {len(audit)}/{len(paths)} accepted")
    print(manifest["manifest_sha256"])


def manifest_at(out):
    if (Path(out) / "INVALIDATED.md").exists():
        raise ValueError("This run was invalidated; preserve its evidence and use a fresh output directory")
    m = json.loads((Path(out) / "manifest.json").read_text(encoding="utf-8"))
    expected = m.pop("manifest_sha256")
    if digest(m) != expected:
        raise ValueError("Manifest checksum mismatch")
    m["manifest_sha256"] = expected
    return m


def checked_item(entry, data):
    item = load_item(Path(data) / entry["file"])
    if item["sha256"] != entry["sha256"]:
        raise ValueError(f"Input changed since freeze: {entry['file']}")
    return item


def preflight(a):
    """Exercise the effective flat SPICE contract before spending APIs/search effort.

    Anchor every emitted net by its actual name and compare attributes/cards.
    The flat writer uses an xschem-compatible comment for the ordered interface;
    verify that a fresh parse restores its order and direction without injecting
    any source metadata into the restored circuit.
    """
    from n2s.eda.spice_out import write_spice
    from n2s.graph import verify
    from n2s.netlist import parse_netlist, parse_top
    m = manifest_at(a.out)
    rows = []
    folder = Path(a.out) / "preflight"
    folder.mkdir(exist_ok=True)
    for entry in m["items"]:
        row = {"id": entry["id"]}
        try:
            item = checked_item(entry, a.data)
            c = item["circuit"]
            source = Path(item["path"])
            deck = parse_netlist(source.read_text(encoding="utf-8"), source.stem,
                                 title=False, file=str(source), base_dir=source.parent)
            locals_by_cell = {name: len(getattr(cell, "local_params", {}) or {})
                              for name, cell in deck.subckts.items()}
            text = write_spice(c, hierarchical=False)
            (folder / f"{entry['id']}.sp").write_text(text, encoding="utf-8")
            restored = parse_top(text, c.name, profile="r3", title=False)
            v = verify(c, restored, binding={"nets": {n: n for n in c.nets()}})
            interface_source = [(p.name, p.index, p.direction) for p in c.interface.ports]
            interface_restored = [(p.name, p.index, p.direction) for p in restored.interface.ports]
            interface_preserved = interface_source == interface_restored
            issues = sorted(v.codes())
            if not interface_preserved:
                issues.append("InterfaceMetadataMismatch")
            row.update(n_dev=len(c.devices), n_dev_roundtrip=len(restored.devices),
                       source_local_parameter_count=sum(locals_by_cell.values()),
                       source_local_parameters_by_cell=locals_by_cell,
                       effective_parameter_count=len(c.params),
                       effective_parameter_count_roundtrip=len(restored.params),
                       interface_source=interface_source, interface_roundtrip=interface_restored,
                       interface_metadata_preserved=interface_preserved,
                       native_active_top_subckt=False,
                       scope="all net names, attributes, references, effective cards and parsed ordered interface metadata",
                       specialized_parameter_count=sum(len(d.specialized_params) for d in c.devices),
                       verified=v.verified and interface_preserved, exact_attr=v.exact_attr,
                       issues=issues, stats=v.stats)
        except Exception as exc:
            row.update(verified=False, error=str(exc), trace=traceback.format_exc()[-2000:])
        rows.append(row)
        print(f"{row['id']}: n={row.get('n_dev')} params={row.get('source_local_parameter_count')} "
              f"V={row.get('verified')} issues={row.get('issues', row.get('error'))}", flush=True)
    result = {"manifest_sha256": m["manifest_sha256"], "rows": rows,
              "engine_sha256": digest(engine_sources()),
              "passed": sum(r.get("verified") is True for r in rows), "planned": len(m["items"])}
    (Path(a.out) / "preflight.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    if result["passed"] != result["planned"]:
        raise RuntimeError("SPICE semantic preflight failed; no API/search run is permitted")


def plans(a):
    from n2s.agent import semantic_plan
    from n2s.search import arrangement_context
    m = manifest_at(a.out)
    require_preflight(a.out, m)
    folder = Path(a.out) / "plans"
    folder.mkdir(exist_ok=True)
    from probe.m3.agent import PARAMS, render_plan_v3
    params = m.get("request_params", PARAMS)
    requests = []
    contexts = {}
    for entry in m["items"]:
        ctx = arrangement_context(checked_item(entry, a.data), seed_block=0)
        contexts[entry["id"]] = ctx
        messages = render_plan_v3(ctx)
        requests.append({"id": entry["id"], "model": m["model"], "messages": messages,
                         "params": params, "prompt_sha256": digest([m["model"], messages, params, 0])})
    prompt_file = Path(a.out) / "requests.json"
    if prompt_file.exists() and json.loads(prompt_file.read_text(encoding="utf-8")) != requests:
        raise ValueError("Prompt changed after freeze; use a new output directory")
    prompt_file.write_text(json.dumps(requests, indent=2, ensure_ascii=False), encoding="utf-8")
    for entry in selected_entries(m, a.ids):
        p = folder / f"{entry['id']}.json"
        ctx = contexts[entry["id"]]
        if p.exists():
            old = json.loads(p.read_text(encoding="utf-8"))
            req = next(r for r in requests if r["id"] == entry["id"])
            if (old.get("input_sha256") == entry["sha256"] and old.get("model") == m["model"]
                    and old.get("prompt_sha256") == req["prompt_sha256"]):
                print(f"{entry['id']}: existing {old.get('status')}", flush=True)
                continue
            raise ValueError(f"Existing plan provenance differs: {p}")
        response = semantic_plan(ctx, model=m["model"], tag="align-r3:" + entry["id"], request_params=params)
        response["input_sha256"] = entry["sha256"]
        p.write_text(json.dumps(response, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{entry['id']}: {response['status']} cached={response.get('cached')} "
              f"tokens={response.get('usage')}", flush=True)


def run_job(job):
    from n2s.search import run_arrangement
    entry, data, out, method, seed, manifest_hash = job
    t0 = time.perf_counter()
    key = {"id": entry["id"], "method": method, "seed_block": seed,
           "manifest_sha256": manifest_hash}
    try:
        item = checked_item(entry, data)
        plan = json.loads((Path(out) / "plans" / f"{entry['id']}.json").read_text(encoding="utf-8"))
        artifact = Path(out) / "artifacts" / f"{entry['id']}__{method}__s{seed}"
        row = run_arrangement(item, method=method, seed_block=seed, plan_record=plan,
                              artifact_stem=artifact)
        row.update(key)
        row["wall_total"] = round(time.perf_counter() - t0, 3)
        return row
    except Exception as exc:
        return dict(key, error=str(exc), trace=traceback.format_exc()[-3500:],
                    wall_total=round(time.perf_counter() - t0, 3))


def run(a):
    m = manifest_at(a.out)
    require_preflight(a.out, m)
    engine = engine_sources()
    frozen_engine = Path(a.out) / "engine_sources.json"
    if frozen_engine.exists() and json.loads(frozen_engine.read_text(encoding="utf-8")) != engine:
        raise ValueError("Engine changed during/resuming this run; use a new output directory")
    frozen_engine.write_text(json.dumps(engine, indent=2), encoding="utf-8")
    archive = Path(a.out) / "frozen_runtime.tar.gz"
    if not archive.exists():
        with tarfile.open(archive, "w:gz") as tf:
            for rel in sorted(engine):
                tf.add(ROOT / rel, arcname=rel)
    unknown = set(m["methods"]) - set(METHODS)
    if unknown:
        raise ValueError(f"Unsupported methods: {sorted(unknown)}")
    p = Path(a.out) / "results.jsonl"
    done = set()
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("manifest_sha256") != m["manifest_sha256"]:
                raise ValueError("Results from another manifest")
            if "error" not in r:
                done.add((r["id"], r["method"], r["seed_block"]))
    seeds = [int(s) for s in a.seeds.split(",")] if a.seeds else m["seed_blocks"]
    jobs = [(it, a.data, a.out, method, seed, m["manifest_sha256"])
            for it in selected_entries(m, a.ids) for seed in seeds for method in m["methods"]
            if (it["id"], method, seed) not in done]
    # Larger circuits first; independent processes prevent mutable probe hooks from crossing arms.
    jobs.sort(key=lambda j: -j[0]["n_dev"])
    print(f"{len(jobs)} jobs pending; {a.workers} workers", flush=True)
    context = mp.get_context("spawn" if os.name == "nt" else "fork")
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=context) as executor:
        futures = [executor.submit(run_job, j) for j in jobs]
        for k, future in enumerate(as_completed(futures), 1):
            row = future.result()
            row["engine_sha256"] = digest(engine)
            with p.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, sort_keys=True, default=str) + "\n")
            print(f"[{k}/{len(jobs)}] {row['id']} {row['method']} s={row['seed_block']} "
                  f"V={row.get('verified')} J={row.get('J')} wall={row['wall_total']} "
                  f"error={row.get('error', '')[:120]}", flush=True)


def diagnostics(a):
    """Independent one-shot default rules; deliberately outside matched search arms."""
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.pipeline import generate, evaluate
    from n2s.metrics import readability
    m = manifest_at(a.out)
    require_preflight(a.out, m)
    p = Path(a.out) / "rule_default.jsonl"
    done = {json.loads(x)["id"] for x in p.read_text().splitlines()} if p.exists() else set()
    for entry in selected_entries(m, a.ids):
        if entry["id"] in done:
            continue
        t0 = time.perf_counter()
        row = {"id": entry["id"], "method": "rule_default", "manifest_sha256": m["manifest_sha256"]}
        try:
            c = checked_item(entry, a.data)["circuit"]
            sch, st, _ = generate(c, cfg=profile("r3"))
            row.update(evaluate(c, sch, st, cfg=profile("r3")))
            rd = readability(sch)
            row.update(X=rd["crossings"], B=rd["bends"], WL=rd["wirelength"])
            (Path(a.out) / "artifacts" / f"{entry['id']}__rule_default.drawio").write_text(to_drawio(sch))
        except Exception as exc:
            row["error"] = str(exc)
        row["wall_total"] = round(time.perf_counter() - t0, 3)
        with p.open("a") as f:
            f.write(json.dumps(row, default=str) + "\n")
        print(f"default {entry['id']}: V={row.get('verified')} wall={row['wall_total']}", flush=True)


def latency(a):
    """Small fixed latency-derived allowance, reported separately from equal-budget arms."""
    from dataclasses import replace
    from n2s.search import arrangement_context, run_arrangement
    m = manifest_at(a.out)
    require_preflight(a.out, m)
    base_rows = [json.loads(x) for x in (Path(a.out) / "results.jsonl").read_text().splitlines()]
    entries = [e for e in m["items"] if e["id"] in m["latency_ids"]]
    protocol = []
    for entry in entries:
        plan = json.loads((Path(a.out) / "plans" / f"{entry['id']}.json").read_text())
        base = [r for r in base_rows if r["id"] == entry["id"] and r["method"] == "anchor_v3_twinE"]
        seconds = statistics.median(r["t_eval_sum"] / max(1, r["n_computed_engine"]) for r in base)
        extra = min(64, max(0, math.floor(plan.get("latency", 0) / max(0.001, seconds))))
        protocol.append({"id": entry["id"], "plan_latency": plan.get("latency", 0),
                         "baseline_eval_seconds": seconds, "extra_moves": extra,
                         "baseline_row_hashes": [digest(r) for r in base], "seed_blocks": [0, 100]})
    pp = Path(a.out) / "latency_protocol.json"
    if pp.exists() and json.loads(pp.read_text()) != protocol:
        raise ValueError("Latency allowance changed after freeze")
    pp.write_text(json.dumps(protocol, indent=2))
    p = Path(a.out) / "latency_results.jsonl"
    done = {(r["id"], r["seed_block"]) for r in map(json.loads, p.read_text().splitlines())} if p.exists() else set()
    for spec in protocol:
        entry = next(e for e in entries if e["id"] == spec["id"])
        plan = json.loads((Path(a.out) / "plans" / f"{entry['id']}.json").read_text())
        for seed in spec["seed_blocks"]:
            if (entry["id"], seed) in done:
                continue
            item = checked_item(entry, a.data)
            ctx = arrangement_context(item, seed_block=seed)
            ctx.cfg = replace(ctx.cfg, E_move=12 + spec["extra_moves"])
            stem = Path(a.out) / "artifacts" / f"{entry['id']}__twin_latency__s{seed}"
            t0 = time.perf_counter()
            try:
                row = run_arrangement(item, method="anchor_v3_twinE", context=ctx, seed_block=seed,
                                      plan_record=plan, artifact_stem=stem)
            except Exception as exc:
                row = {"id": entry["id"], "seed_block": seed, "error": str(exc)}
            row.update(method="twin_latency", extra_moves=spec["extra_moves"],
                       wall_total=round(time.perf_counter() - t0, 3), manifest_sha256=m["manifest_sha256"])
            with p.open("a") as f:
                f.write(json.dumps(row, default=str) + "\n")
            print(f"latency {entry['id']} s{seed}: E+={spec['extra_moves']} V={row.get('verified')} J={row.get('J')}", flush=True)


def report(a):
    m = manifest_at(a.out)
    rows = {}
    for line in (Path(a.out) / "results.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        rows[r["id"], r["method"], r["seed_block"]] = r
    lines = ["# ALIGN / DeepSeek integrated framework pilot", "",
             "Development data; paired geometry outcomes. No human comprehension or unseen-source claim.", "",
             f"Manifest: `{m['manifest_sha256']}`. Model: `{m['model']}`.", "",
             "| Method | Rows/planned | Verified/planned | Fully visible/planned | Mean X | Mean Lw | Mean J | Mean B | Mean W (wirelength) | Mean area | Mean wall (s) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    planned = len(m["items"]) * len(m["seed_blocks"]) + len(m["dev_ids"]) * len(m["dev_repeat_seed_blocks"])
    for method in m["methods"]:
        rs = [r for r in rows.values() if r["method"] == method]
        good = [r for r in rs if r.get("verified") and not r.get("error")]
        def mean(key):
            values = [r[key] for r in good if isinstance(r.get(key), (int, float))]
            return f"{statistics.mean(values):.2f}" if values else "—"
        visible = sum(r.get("visible_full") is True for r in rs)
        lines.append(f"| {method} | {len(rs)}/{planned} | {len(good)}/{planned} | {visible}/{planned} | " +
                     " | ".join(mean(k) for k in ("X", "Lw", "J", "B", "WL", "area", "wall_total")) + " |")
    lines += ["", "Paired ΔJ = DeepSeek − control (negative favors DeepSeek); only jointly verified pairs:", ""]
    for method in m["methods"]:
        if method == "anchor_v3":
            continue
        pairs = []
        for it in m["items"]:
            # Average seed blocks within each circuit before counting independent cases.
            deltas = []
            case_seeds = m["seed_blocks"] + (m["dev_repeat_seed_blocks"] if it["id"] in m["dev_ids"] else [])
            for seed in case_seeds:
                x = rows.get((it["id"], "anchor_v3", seed), {})
                y = rows.get((it["id"], method, seed), {})
                if x.get("verified") and y.get("verified"):
                    deltas.append(x["J"] - y["J"])
            if len(deltas) == len(case_seeds):
                pairs.append(statistics.mean(deltas))
        if pairs:
            lines.append(f"- {method}: n={len(pairs)}, mean ΔJ={statistics.mean(pairs):+.3f}; "
                         f"win/tie/loss={sum(x < 0 for x in pairs)}/{sum(x == 0 for x in pairs)}/{sum(x > 0 for x in pairs)}.")
    errors = [r for r in rows.values() if r.get("error") or not r.get("verified")]
    missing = planned * len(m["methods"]) - len(rows)
    plan_records = [json.loads(p.read_text(encoding="utf-8")) for p in (Path(a.out) / "plans").glob("*.json")]
    status = {}
    for rec in plan_records:
        status[rec.get("status", "unknown")] = status.get(rec.get("status", "unknown"), 0) + 1
    input_tokens = sum((r.get("usage") or {}).get("in", 0) for r in plan_records)
    output_tokens = sum((r.get("usage") or {}).get("out", 0) for r in plan_records)
    live_records = [r for r in plan_records if r.get("live_calls", 0)]
    live_input = sum((r.get("usage") or {}).get("in", 0) for r in live_records)
    live_output = sum((r.get("usage") or {}).get("out", 0) for r in live_records)
    cached_plans = sum(r.get("cached") is True for r in plan_records)
    from n2s.llm import PRICES
    rate = PRICES.get(m["model"])
    cost_note = (f"USD {(live_input * rate[0] + live_output * rate[1]) / 1e6:.6f} using repository-configured rates "
                 f"USD {rate[0]}/{rate[1]} per million input/output tokens.") if rate else \
                "unavailable: this model has no configured price; missing pricing is not zero cost."
    lines += ["", f"Failed/unverified rows: {len(errors)}; missing rows: {missing} (all failures retained).",
              f"Plans: {len(plan_records)}/{len(m['items'])}; validation statuses: {status}; "
              f"live calls: {sum(r.get('live_calls', 0) for r in plan_records)}; "
              f"cached responses: {cached_plans}; new live tokens in/out: {live_input}/{live_output}. "
              f"Response token totals including reused cache records: {input_tokens}/{output_tokens} "
              "(cached response usage is historical, not new API usage).", "",
              f"New API cost estimate: {cost_note} This is not an invoice; "
              "provider prompt-cache discounts and current account pricing are not reconstructed.", "",
              "API usage, requested model and provider response model (when available) are recorded in plans/*.json. "
              "Older reused cache records may lack the provider response model. The five arms share 8 arrangement, "
              "12 move and 8 label evaluation caps, two seeds per arrangement, eligibility and selection. "
              "Early exhaustion/deduplication can reduce actual evaluations, reported per row. "
              "LLM planning time is extra and reported; no latency-credit claim is made. "
              "Hard pairs are fixed; non-LLM controls match the plan's soft-pair add/drop counts using topology scores. "
              "These are count-conditioned matched controls. "
              "Verified and fully visible are separate contract levels; neither is a human-readability score."]
    lines += ["", "PLAN_V3 field audit: blocks/stages, primary/alternative order, bands, mirrors and validated "
              "satellites reach placement; signal_in/out reach direction normalization; primary order reaches "
              "tie-breaking; allowed pair verdicts reach soft constraints. function, block function and port_roles "
              "are diagnostic text only. Per-candidate sources, slots, parents, hashes, edits and gate outcomes "
              "are saved in artifacts/*.candidates.json; per-row counters show deduplication/refill and actual evaluations.",
              "", "Default rule-only diagnostics (one generation, no search; not an equal-budget comparison):", ""]
    rp = Path(a.out) / "rule_default.jsonl"
    rules = [json.loads(x) for x in rp.read_text().splitlines()] if rp.exists() else []
    lines.append(f"Rows {len(rules)}/12; verified {sum(r.get('verified') is True for r in rules)}/12.")
    lp = Path(a.out) / "latency_results.jsonl"
    extras = [json.loads(x) for x in lp.read_text().splitlines()] if lp.exists() else []
    lines += ["", "Latency-derived extra-budget control (3 fixed dev circuits, two paired seed blocks; separate from primary):", ""]
    for r in extras:
        llm = rows.get((r["id"], "anchor_v3", r["seed_block"]), {})
        delta = llm.get("J", 0) - r.get("J", 0) if llm.get("verified") and r.get("verified") else None
        lines.append(f"- {r['id']} s{r['seed_block']}: extra moves={r.get('extra_moves')}, "
                     f"verified={r.get('verified')}, ΔJ DeepSeek−extra-control={delta}, wall={r.get('wall_total')}s.")
    lines += ["", "This converts observed planner latency to an evaluation allowance; it does not guarantee equal wall time. "
              "Actual wall time and evaluation count remain separately reported. Four dev cases are repeated at "
              "seed blocks 0 and 100; the other eight acceptance cases remain development-exposed ALIGN data."]
    text = "\n".join(lines) + "\n"
    (Path(a.out) / "REPORT.md").write_text(text, encoding="utf-8")
    print(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("prepare", "preflight", "plans", "run", "diagnostics", "latency", "report"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--data", default=str(ROOT / "data" / "raw" / "align_examples"))
    ap.add_argument("--model", default="deepseek-chat")
    ap.add_argument("--thinking", choices=("enabled", "disabled"), default=None,
                    help="prepare only: freeze explicit DeepSeek thinking mode")
    ap.add_argument("--reasoning-effort", choices=("none", "low", "high", "max"), default=None,
                    help="prepare only: freeze explicit DeepSeek reasoning effort")
    ap.add_argument("--methods", default=",".join(METHODS))
    ap.add_argument("--seeds", default=None)
    ap.add_argument("--ids", default="")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    if args.command != "prepare" and (args.thinking is not None or args.reasoning_effort is not None):
        ap.error("Set thinking/effort during prepare; later commands use the frozen manifest")
    globals()[args.command](args)


if __name__ == "__main__":
    main()
