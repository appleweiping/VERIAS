"""Final-code compatibility gate on already saved outputs; never generates candidates."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
import traceback
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
EXPECTED = {"main": 80, "rule_default": 12, "latency": 6,
            "equal_candidates": 16, "soft_comparator": 2, "option_reproduction": 5,
            "explicit_model_mode": 1}
CERT_KEYS = ("verified", "exact_bound", "interface_complete", "exact_attr", "input_complete",
             "visible_full", "visible_consistent", "lint_clean", "issues")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False,
                                    default=str) + "\n", encoding="utf-8")


def source_hashes():
    paths = sorted(set((ROOT / "src" / "n2s").rglob("*.py"))
                   | set((ROOT / "probe" / "m3").rglob("*.py"))
                   | set((ROOT / "src" / "n2s").rglob("*.il"))
                   | {Path(__file__).resolve(), ROOT / "scripts" / "run_align_deepseek.py"})
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}


def json_lines(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def collect(base):
    main = base / "align_deepseek_v2"
    entries = {r["id"]: r for r in json.loads((main / "manifest.json").read_text())["items"]}
    jobs = []
    for group, filename in (("main", "results.jsonl"), ("rule_default", "rule_default.jsonl"),
                            ("latency", "latency_results.jsonl")):
        seen = set()
        for row in json_lines(main / filename):
            key = row["id"], row["method"], row.get("seed_block")
            if key in seen:
                raise ValueError(f"Duplicate source result: {group} {key}")
            seen.add(key)
            stem = f"{row['id']}__{row['method']}"
            if group != "rule_default":
                stem += f"__s{row['seed_block']}"
            jobs.append((group, main / "artifacts" / (stem + ".drawio"), row))
    equal = base / "equal_candidates_dev4_v2"
    for pair in json.loads((equal / "results.json").read_text())["pairs"]:
        for row in pair["arms"]:
            drawing = equal / "pairs" / f"{row['id']}__s{row['seed_block']}" / (row["method"] + ".drawio")
            jobs.append(("equal_candidates", drawing, row))
    for group, directory in (("soft_comparator", "soft_dedup_replay"),
                             ("option_reproduction", "options_contract_replay")):
        for drawing in sorted((base / directory / "artifacts").glob("*.drawio")):
            jobs.append((group, drawing, json.loads(drawing.with_suffix(".json").read_text())))
    model = base / "model_mode_smoke" / "run"
    for row in json_lines(model / "results.jsonl"):
        stem = f"{row['id']}__{row['method']}__s{row['seed_block']}"
        jobs.append(("explicit_model_mode", model / "artifacts" / (stem + ".drawio"), row))
    counts = dict(Counter(group for group, _, _ in jobs))
    if counts != EXPECTED:
        raise ValueError(f"Artifacts are not complete: expected {EXPECTED}, found {counts}")
    for group, drawing, row in jobs:
        if not drawing.is_file():
            raise ValueError(f"Missing saved drawing: {group} {drawing}")
        entry = entries[row["id"]]
        if sha(main / "inputs" / entry["file"]) != entry["sha256"]:
            raise ValueError(f"Changed original input: {entry['id']}")
    return jobs, entries


def geometry(schematic, verdict):
    x0, y0, x1, y1 = schematic.bounds()
    x, lw = verdict["crossings"], verdict["label_wire_syms"]
    return {"X": x, "Lw": lw, "J": x + lw, "B": verdict["bends"],
            "WL": round(verdict["wirelength"], 1), "area": round(max(1.0, (x1 - x0) * (y1 - y0)))}


def previous_geometry(row):
    aliases = {"X": "crossings", "Lw": "label_wire_syms", "B": "bends", "WL": "wirelength"}
    out = dict(row.get("all_metrics") or {})
    for key in ("X", "Lw", "J", "B", "WL", "area"):
        value = row.get(key, row.get(aliases.get(key, key)))
        if isinstance(value, (int, float)) and math.isfinite(value):
            out[key] = value
    return {k: out[k] for k in ("X", "Lw", "J", "B", "WL", "area") if k in out}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-sources", type=Path, required=True,
                        help="Hash manifest produced from the final local checkout before staging")
    args = parser.parse_args()
    base, out = args.base.resolve(), args.out.resolve()
    sources = source_hashes()
    expected = json.loads(args.expected_sources.read_text())
    if sources != expected:
        changes = {k for k in set(sources) | set(expected) if sources.get(k) != expected.get(k)}
        raise ValueError(f"Staged code does not match final local checkout: {sorted(changes)}")
    engine_hash = hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()
    jobs, entries = collect(base)
    if out.exists():
        raise ValueError("Use a new output directory; retain previous replay evidence")
    out.mkdir(parents=True)
    (out / "certificates").mkdir()
    dump(out / "final_sources.json", sources)
    manifest = [{"group": g, "drawing": str(p.relative_to(base)), "drawing_sha256": sha(p),
                 "id": r["id"], "method": r["method"], "seed_block": r.get("seed_block"),
                 "input_sha256": entries[r["id"]]["sha256"]} for g, p, r in jobs]
    dump(out / "artifact_manifest.json", manifest)
    from n2s.config import profile
    from n2s.drawio import read_drawio
    from n2s.pipeline import evaluate
    from scripts.run_align_deepseek import checked_item

    rows = []
    t0 = time.perf_counter()
    for number, ((group, drawing, original), evidence) in enumerate(zip(jobs, manifest), 1):
        started = time.perf_counter()
        row = dict(evidence, final_source_sha256=engine_hash)
        old = original.get("certificate", original)
        row["previous_certificate"] = {k: old[k] for k in CERT_KEYS if k in old}
        row["previous_metrics"] = previous_geometry(original)
        try:
            item = checked_item(entries[original["id"]], base / "align_deepseek_v2" / "inputs")
            text = drawing.read_text(encoding="utf-8")
            schematic = read_drawio(text, name=item["circuit"].name, scene=True)
            verdict = evaluate(item["circuit"], schematic, via_drawio=False, cfg=profile("r3"))
            row["certificate"] = verdict
            row["metrics"] = geometry(schematic, verdict)
            row["certificate_changes"] = {k: [v, verdict.get(k)]
                                          for k, v in row["previous_certificate"].items()
                                          if v != verdict.get(k)}
            row["metric_changes"] = {k: [v, row["metrics"][k]]
                                     for k, v in row["previous_metrics"].items()
                                     if not math.isclose(v, row["metrics"][k], rel_tol=0, abs_tol=1e-7)}
            row["verified_regression"] = old.get("verified") is True and verdict.get("verified") is not True
            row["visibility_regression"] = old.get("visible_full") is True and verdict.get("visible_full") is not True
            row["expected_option_improvement"] = (
                original["id"] == "al_switched_capacitor_filter"
                and old.get("verified") is False and verdict.get("verified") is True
                and "CardMismatch" in str(old.get("issues")))
        except Exception:
            row["error"] = traceback.format_exc()
            row["verified_regression"] = old.get("verified") is True
            row["visibility_regression"] = old.get("visible_full") is True
        row["wall_seconds"] = time.perf_counter() - started
        if sha(drawing) != row["drawing_sha256"]:
            raise AssertionError(f"Saved input changed during replay: {drawing}")
        stem = f"{number:03d}__{group}__{original['id']}__{original['method']}__s{original.get('seed_block', 'none')}"
        dump(out / "certificates" / (stem + ".json"), row)
        rows.append(row)
        print(f"[{number}/{len(jobs)}] {group} {drawing.stem}: "
              f"V={row.get('certificate', {}).get('verified')} "
              f"changes={list(row.get('certificate_changes', {}))} error={'error' in row}", flush=True)
    if source_hashes() != sources:
        raise AssertionError("Final code changed during certificate replay")
    groups = {}
    for group, n in EXPECTED.items():
        subset = [r for r in rows if r["group"] == group]
        groups[group] = {"expected": n, "replayed": len(subset),
                         "verified_before": sum(r["previous_certificate"].get("verified") is True for r in subset),
                         "verified_after": sum(r.get("certificate", {}).get("verified") is True for r in subset),
                         "visible_full_after": sum(r.get("certificate", {}).get("visible_full") is True for r in subset),
                         "errors": sum("error" in r for r in subset),
                         "verified_regressions": sum(r["verified_regression"] for r in subset),
                         "visibility_regressions": sum(r["visibility_regression"] for r in subset),
                         "metric_changes": sum(bool(r.get("metric_changes")) for r in subset)}
    sc_original = [r for r in rows if r["group"] == "main" and r["id"] == "al_switched_capacitor_filter"]
    option_fix_passed = len(sc_original) == 5 and all(r.get("expected_option_improvement") for r in sc_original)
    summary = {"purpose": "final-source compatibility replay of saved files; no generation/search/API calls",
               "final_source_sha256": engine_hash, "source_files": len(sources),
               "expected_outputs": sum(EXPECTED.values()), "replayed_outputs": len(rows),
               "groups": groups, "frozen_filter_five_expected_improvements": option_fix_passed,
               "verified_regressions": sum(r["verified_regression"] for r in rows),
               "visibility_regressions": sum(r["visibility_regression"] for r in rows),
               "metric_changes": sum(bool(r.get("metric_changes")) for r in rows),
               "errors": sum("error" in r for r in rows), "wall_seconds": time.perf_counter() - t0,
               "retained_failures": [{k: r.get(k) for k in ("group", "id", "method", "seed_block", "drawing")}
                                     | {"issues": r.get("certificate", {}).get("issues"), "error": r.get("error")}
                                     for r in rows if r.get("certificate", {}).get("verified") is not True]}
    summary["combined_compatibility_gate"] = (summary["errors"] == 0 and summary["verified_regressions"] == 0
                                               and summary["visibility_regressions"] == 0
                                               and summary["metric_changes"] == 0 and option_fix_passed)
    summary["gate_definition"] = ("all 122 saved files replayed; zero errors, previously-verified regressions, "
                                   "visibility regressions, or recorded-geometry changes; the five frozen filter files gain their "
                                   "expected OPTION certificate repair. Does not require known default-rule failures to pass.")
    dump(out / "results.json", rows)
    dump(out / "SUMMARY.json", summary)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
