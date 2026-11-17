"""Build the round-7 benchmark: netlist -> official drawing pairs with family-disjoint dev/val/test splits.

Sources
  * analog-canvas Gallery redraws of five datasets' official figures ("number for number"):
    data/external/gallery/<source>/entries/<id>.json.gz  (project + its exported SPICE netlist)
    data/external/gallery_ir/<source>/<id>.json         (the drawing as Drawing IR, scripts/r7/build_gallery_ir.py)
  * round-6 annotated pairs (data/r6_bench: ALIGN, AnalogGenie, AMSbench, Image2Net; approximate references)

Generation input (input.sp) = the ORIGINAL netlist (models, parameters, sub-circuit definitions and hierarchy kept)
with layout hints removed from the top cell only: device cards shuffled per pair and auto-generated nets renamed
(n2s.bench7.canonical_deck). The reference drawing is renamed to the same device/net names
(n2s.bench7.align_reference). Generators see input.sp only; reference.json is read by the evaluation only.

Outputs
  data/external/r7_bench/<pair_id>/{input.sp, reference.json}   (gitignored; regenerated deterministically)
  data/r7_bench/manifest.json   one record per pair + summary   (committed)
  data/r7_bench/TEST_LOCK.json  sha256 of every test input + reference (committed; test is not read before freeze)

Rules
  * A Gallery pair needs a drawing whose geometry reproduces its own netlist (reader check ok), every drawn device
    matched to a netlist card, and >= MIN_DEV drawn devices. Rejections are listed with reasons.
  * Family = skeleton topology hash of the flattened circuit (active devices only): variants that differ only in
    passives or bias sources never straddle splits. Families containing any circuit seen in rounds 2-6
    (data/r7_bench/seen_hashes.json) may go to dev/val only.
  * Split 40/20/40 dev/val/test by a stable hash of the family (n2s.bench7.assign_splits_stable): adding data never
    moves an existing family; family-disjoint; per-stratum balance is reported (by_source_split, by_complexity_split).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import (align_reference, assign_splits_stable, canonical_deck, classify_type, complexity,  # noqa: E402
                        family_key, load_design, n_active, topo_hash)
from n2s.drawing import Drawing  # noqa: E402

MIN_DEV = 3
LICENSES = {"analoggenie": "MIT", "circuitthink": "Apache-2.0", "amsnet": "GPL-3.0", "analogretriever": "MIT",
            "image2net": "Apache-2.0"}
AUX = ("v__icm_sense",)            # zero-volt current-sense sources the analog-canvas netlister inserts


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def gallery_pairs(out: Path, min_dev: int, limit: int = 0):
    recs, rejected = [], []
    titles = {}
    for f in (ROOT / "data/external/gallery").glob("*/comparisons.json"):
        for r in json.loads(f.read_text())["comparisons"]:
            titles[r["id"]] = r
    files = sorted((ROOT / "data/external/gallery_ir").glob("*/*.json"))
    if limit:
        files = files[:limit]
    for f in files:
        source, gid = f.parent.name, f.stem
        try:
            ref = Drawing.from_json(f.read_text())
            chk = (ref.meta or {}).get("check") or {}
            if not chk.get("ok", False):
                rejected.append({"id": gid, "source": source, "reason": "reader check failed",
                                 "detail": {k: chk.get(k) for k in ("unreachable_nets", "shorts", "pins_without_net")}})
                continue
            entry = json.loads(gzip.open(ROOT / f"data/external/gallery/{source}/entries/{gid}.json.gz", "rt").read())
            text = (entry.get("netlist") or {}).get("text") or ""
            deck, ren, top = canonical_deck(text, gid)
            circ = load_design(deck, gid, flatten=False)
            aligned, nmap, unmatched = align_reference(ref, circ, ren)
            if unmatched:
                rejected.append({"id": gid, "source": source, "reason": "drawn devices without a netlist card",
                                 "detail": unmatched[:10]})
                continue
            drawn = [d for d in circ.devices if not d.name.lower().startswith(AUX)]
            if len(drawn) < min_dev:
                rejected.append({"id": gid, "source": source, "reason": f"fewer than {min_dev} devices"})
                continue
            flat = load_design(deck, gid, flatten=True)
            d = out / gid
            d.mkdir(parents=True, exist_ok=True)
            refj = aligned.to_json()
            (d / "input.sp").write_text(deck)
            (d / "reference.json").write_text(refj)
            t = titles.get(gid, {})
            title = (t.get("name") or ref.meta.get("title") or "").split("·", 1)[-1].strip()
            kinds = Counter(x.kind for x in drawn)
            hier = bool(circ.subckts) and any(x.kind == "subckt" for x in drawn)
            typ = classify_type(title)
            recs.append({
                "id": gid, "source": source, "license": LICENSES.get(source, "?"), "title": title,
                "reference": "exact", "dataset_verdict": t.get("verdict", "none"), "type": typ,
                "hierarchical": hier, "n_dev": len(drawn), "n_dev_flat": len(flat.devices),
                "complexity": complexity(len(drawn)), "kinds": dict(kinds),
                "has_blocks": any(k == "subckt" for k in kinds),
                "topo_hash": topo_hash(flat), "skeleton_hash": topo_hash(flat, skeleton=True),
                "n_active": n_active(flat), "family": family_key(flat)[0], "family_kind": family_key(flat)[1],
                "renamed_nets": len(ren), "top": top,
                "input_sha256": sha(deck.encode()), "reference_sha256": sha(refj.encode()),
            })
        except Exception as e:  # noqa: BLE001
            rejected.append({"id": gid, "source": source, "reason": f"error: {type(e).__name__}", "detail": str(e)[:200]})
    return recs, rejected


def r6_pairs(out: Path):
    """Round-6 annotated pairs: approximate references (agent transcriptions of the official figures)."""
    from n2s.io.annotation import read_annotation

    recs, rejected = [], []
    man = json.loads((ROOT / "data/r6_bench/manifest.json").read_text())
    for m in man["pairs"]:
        pid = m["pair_id"]
        p = ROOT / "data/r6_bench" / pid
        try:
            text = (p / "input.sp").read_text(errors="ignore")
            circ = load_design(text, pid, flatten=True)
            ref = read_annotation(p / "reference_annotation.json", circ)
            d = out / f"r6_{pid}"
            d.mkdir(parents=True, exist_ok=True)
            refj = ref.to_json()
            (d / "input.sp").write_text(text)
            (d / "reference.json").write_text(refj)
            ds = m.get("dataset")
            recs.append({
                "id": f"r6_{pid}", "source": f"r6_{ds}", "license": m.get("license", "?"),
                "title": pid, "reference": "approximate", "dataset_verdict": "annotated",
                "type": m.get("category", "other"), "hierarchical": bool(m.get("hierarchical")),
                "n_dev": len(circ.devices), "n_dev_flat": len(circ.devices), "complexity": m.get("complexity"),
                "kinds": dict(Counter(x.kind for x in circ.devices)), "has_blocks": bool(m.get("needs_blackbox")),
                "topo_hash": topo_hash(circ), "skeleton_hash": topo_hash(circ, skeleton=True),
                "n_active": n_active(circ), "family": family_key(circ)[0], "family_kind": family_key(circ)[1],
                "annotation_coverage": ref.meta.get("coverage"), "r6_split": m.get("split"),
                "input_sha256": sha(text.encode()), "reference_sha256": sha(refj.encode()),
            })
        except Exception as e:  # noqa: BLE001
            rejected.append({"id": f"r6_{pid}", "source": "r6", "reason": f"error: {type(e).__name__}",
                             "detail": str(e)[:200]})
    return recs, rejected


def ltspice_pairs(out: Path):
    """Circuits-LTSpice human drawings (exact geometry, human-drawn): the 63 circuits that use basic symbols.
    Input = the drawing's own connectivity as SPICE, canonicalised (shuffled cards, auto nets renamed); these were
    the round-2 human set, so they are 'seen' and stay in dev/val."""
    from n2s.bench7 import canonical_input
    from n2s.io.ltspice import bench_id, benchmark_paths, read_ltspice

    recs, rejected = [], []
    for path in benchmark_paths(which="eligible"):
        pid = bench_id(path)
        try:
            dr = read_ltspice(path)
            circ = dr.to_circuit()
            circ.name = pid
            if len(circ.devices) < MIN_DEV:
                rejected.append({"id": pid, "source": "ltspice", "reason": f"fewer than {MIN_DEV} devices"})
                continue
            deck, ren = canonical_input(circ, pid)
            ref, nmap, unmatched = align_reference(dr, load_design(deck, pid, flatten=False), ren)
            if unmatched:
                rejected.append({"id": pid, "source": "ltspice", "reason": "drawn devices without a netlist card",
                                 "detail": unmatched[:10]})
                continue
            d = out / pid
            d.mkdir(parents=True, exist_ok=True)
            refj = ref.to_json()
            (d / "input.sp").write_text(deck)
            (d / "reference.json").write_text(refj)
            c2 = load_design(deck, pid, flatten=False)
            recs.append({
                "id": pid, "source": "ltspice", "license": "no license file (Circuits-LTSpice)",
                "title": Path(path).stem.replace("-", " "), "reference": "exact-human",
                "dataset_verdict": "human", "type": classify_type(str(Path(path).parent.name) + " " + Path(path).stem.replace("-", " ")),
                "hierarchical": False, "n_dev": len(c2.devices), "n_dev_flat": len(c2.devices),
                "complexity": complexity(len(c2.devices)), "kinds": dict(Counter(x.kind for x in c2.devices)),
                "has_blocks": False, "topo_hash": topo_hash(c2), "skeleton_hash": topo_hash(c2, skeleton=True),
                "n_active": n_active(c2), "family": family_key(c2)[0], "family_kind": family_key(c2)[1],
                "input_sha256": sha(deck.encode()), "reference_sha256": sha(refj.encode()),
            })
        except Exception as e:  # noqa: BLE001
            rejected.append({"id": pid, "source": "ltspice", "reason": f"error: {type(e).__name__}", "detail": str(e)[:200]})
    return recs, rejected


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data/external/r7_bench"))
    ap.add_argument("--min-dev", type=int, default=MIN_DEV)
    ap.add_argument("--limit", type=int, default=0, help="debug: only the first N Gallery files")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs, rejected = gallery_pairs(out, a.min_dev, a.limit)
    r6, r6_rej = r6_pairs(out)
    recs += r6
    rejected += r6_rej
    lt, lt_rej = ltspice_pairs(out)
    recs += lt
    rejected += lt_rej

    seen = json.loads((ROOT / "data/r7_bench/seen_hashes.json").read_text())
    seen_topo = {v.get("topo") for v in seen.values()} - {None}
    seen_skel = {v.get("skeleton") for v in seen.values()} - {None}
    for r in recs:
        hit_skel = r["family_kind"] == "skeleton" and r["skeleton_hash"] in seen_skel
        r["seen_before"] = r["source"].startswith("r6_") or r["source"] == "ltspice" or \
            r["topo_hash"] in seen_topo or hit_skel
        r["stratum"] = f"{r['source']}|{r['complexity']}"
    split = assign_splits_stable([{"id": r["id"], "family": r["family"], "stratum": r["stratum"],
                            "allowed": ("dev", "val") if r["seen_before"] else None} for r in recs])
    for r in recs:
        r["split"] = split[r["id"]]

    fam_split: dict[str, set] = {}
    topo_split: dict[str, set] = {}
    for r in recs:
        fam_split.setdefault(r["family"], set()).add(r["split"])
        topo_split.setdefault(r["topo_hash"], set()).add(r["split"])
    summary = {
        "pairs": len(recs), "rejected": len(rejected),
        "by_split": Counter(r["split"] for r in recs),
        "by_source_split": Counter(f"{r['source']}|{r['split']}" for r in recs),
        "by_type_split": Counter(f"{r['type']}|{r['split']}" for r in recs),
        "by_complexity_split": Counter(f"{r['complexity']}|{r['split']}" for r in recs),
        "hierarchical_by_split": Counter(r["split"] for r in recs if r["hierarchical"]),
        "families": len(fam_split),
        "seen_before": sum(1 for r in recs if r["seen_before"]),
        "seen_in_test": sum(1 for r in recs if r["seen_before"] and r["split"] == "test"),
        "leak_families": sum(1 for s in fam_split.values() if len(s) > 1),
        "leak_topologies": sum(1 for s in topo_split.values() if len(s) > 1),
        "reject_reasons": Counter(x["reason"] for x in rejected),
    }
    man_dir = ROOT / "data/r7_bench"
    man_dir.mkdir(parents=True, exist_ok=True)
    (man_dir / "manifest.json").write_text(json.dumps({"summary": summary, "pairs": recs, "rejected": rejected},
                                                      indent=1, default=list))
    lock = {r["id"]: [r["input_sha256"], r["reference_sha256"]] for r in recs if r["split"] == "test"}
    (man_dir / "TEST_LOCK.json").write_text(json.dumps(
        {"n": len(lock), "digest": sha(json.dumps(lock, sort_keys=True).encode()), "sha256": lock}, indent=1))
    print(json.dumps(summary, indent=1, default=dict))
    return 0


if __name__ == "__main__":
    sys.exit(main())
