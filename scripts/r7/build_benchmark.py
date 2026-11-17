"""Build the round-7 benchmark: netlist -> official drawing pairs with family-disjoint dev/val/test splits.

Inputs
  data/external/gallery_ir/<source>/<id>.json   official-figure redraws as Drawing IR (scripts/r7/build_gallery_ir.py)
  data/external/gallery/<source>/comparisons.json  titles and dataset verdicts
  (optional) LTspice human drawings via n2s.io.ltspice.read_ltspice (data/raw/circuits_ltspice)

Outputs
  data/external/r7_bench/<pair_id>/{input.sp, reference.json}   (gitignored; regenerated deterministically)
  data/r7_bench/manifest.json                                    (committed: one record per pair + summary)
  data/r7_bench/TEST_LOCK.json                                   (sha256 of every test input + reference)

Rules
  * The input netlist is generated from the official drawing's own connectivity (exact name correspondence), then
    canonicalised (n2s.bench7.canonical_input): card order shuffled per pair, auto-generated net names renamed.
  * Pairs need >= MIN_DEV devices and a drawing whose geometry reproduces its own netlist
    (Drawing.meta['check'] from the reader; failures are listed with reasons, never silently dropped).
  * Family = skeleton topology hash (active devices only), so variants that differ only in passives or bias
    sources never straddle splits; exact duplicates across datasets share a family by construction.
  * Split 40/20/40 dev/val/test, stratified by dataset x complexity, family-disjoint (n2s.bench7.assign_splits).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import assign_splits, canonical_input, classify_type, complexity, topo_hash  # noqa: E402
from n2s.drawing import Drawing  # noqa: E402

MIN_DEV = 3
MARKER_KINDS = {"ground", "power", "port", "label"}
LICENSES = {"analoggenie": "MIT", "circuitthink": "Apache-2.0", "amsnet": "GPL-3.0", "analogretriever": "MIT",
            "image2net": "Apache-2.0", "ltspice": "see THIRD_PARTY.md (Circuits-LTSpice)"}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_titles() -> dict[str, dict]:
    out = {}
    for f in (ROOT / "data/external/gallery").glob("*/comparisons.json"):
        for r in json.loads(f.read_text())["comparisons"]:
            out[r["id"]] = {"title": r["name"].split("·", 1)[-1].strip(), "verdict": r.get("verdict"),
                            "families": r.get("families", [])}
    return out


def gallery_items(titles: dict) -> list[tuple[str, str, Drawing, str]]:
    items = []
    for f in sorted((ROOT / "data/external/gallery_ir").glob("*/*.json")):
        source = f.parent.name
        try:
            dr = Drawing.from_json(f.read_text())
        except Exception as e:  # noqa: BLE001
            items.append((source, f.stem, None, f"unreadable: {e}"))
            continue
        items.append((source, f.stem, dr, ""))
    return items


def check_ok(dr: Drawing) -> tuple[bool, str]:
    chk = (dr.meta or {}).get("check") or {}
    bad = chk.get("unreached_nets") or chk.get("unreachable_nets") or []
    if bad:
        return False, f"geometry does not reproduce nets: {bad[:5]}"
    if chk.get("pins_without_net"):
        return False, f"pins without net: {chk.get('pins_without_net')}"
    if chk.get("devices_parsed") is not None and chk.get("netlist_cards") is not None \
            and chk["devices_parsed"] != chk["netlist_cards"]:
        return False, f"devices {chk['devices_parsed']} != cards {chk['netlist_cards']}"
    return True, ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data/external/r7_bench"))
    ap.add_argument("--min-dev", type=int, default=MIN_DEV)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    titles = load_titles()
    recs, rejected = [], []
    for source, gid, dr, err in gallery_items(titles):
        pid = gid
        if dr is None:
            rejected.append({"id": pid, "source": source, "reason": err})
            continue
        devs = [d for d in dr.devices.values() if d.kind not in MARKER_KINDS]
        ok, why = check_ok(dr)
        if not ok:
            rejected.append({"id": pid, "source": source, "reason": why})
            continue
        if len(devs) < a.min_dev:
            rejected.append({"id": pid, "source": source, "reason": f"fewer than {a.min_dev} devices"})
            continue
        circ = dr.to_circuit()
        circ.name = pid.replace("-", "_")
        text, ren = canonical_input(circ, pid)
        ref = dr.to_json()
        d = out / pid
        d.mkdir(parents=True, exist_ok=True)
        (d / "input.sp").write_text(text)
        (d / "reference.json").write_text(ref)
        t = titles.get(gid, {})
        title = t.get("title") or (dr.meta or {}).get("title", "")
        kinds = Counter(x.kind for x in devs)
        recs.append({
            "id": pid, "source": source, "license": LICENSES.get(source, "?"), "title": title,
            "dataset_verdict": t.get("verdict"), "type": classify_type(title),
            "n_dev": len(devs), "complexity": complexity(len(devs)), "kinds": dict(kinds),
            "has_blocks": any(k not in {"nmos", "pmos", "npn", "pnp", "res", "cap", "ind", "diode", "vsrc", "isrc",
                                        "vcvs", "vccs", "cccs", "ccvs", "switch"} for k in kinds),
            "topo_hash": topo_hash(circ), "skeleton_hash": topo_hash(circ, skeleton=True),
            "renamed_nets": len(ren),
            "input_sha256": sha(text.encode()), "reference_sha256": sha(ref.encode()),
        })
    # families: union of skeleton-hash groups (exact topology duplicates are a subset)
    for r in recs:
        r["family"] = r["skeleton_hash"]
        r["stratum"] = f"{r['source']}|{r['complexity']}"
    seen_path = ROOT / "data/r7_bench/seen_hashes.json"
    seen = json.loads(seen_path.read_text()) if seen_path.exists() else {}
    seen_hashes = {v.get("skeleton") for v in seen.values()} | {v.get("topo") for v in seen.values()}
    seen_hashes.discard(None)
    for r in recs:
        r["seen_before"] = bool({r["topo_hash"], r["skeleton_hash"]} & seen_hashes)
    split = assign_splits([{"id": r["id"], "family": r["family"], "stratum": r["stratum"],
                            "allowed": ("dev", "val") if r["seen_before"] else None} for r in recs])
    for r in recs:
        r["split"] = split[r["id"]]
    summary = {
        "pairs": len(recs), "rejected": len(rejected),
        "by_split": Counter(r["split"] for r in recs),
        "by_source_split": Counter(f"{r['source']}|{r['split']}" for r in recs),
        "by_type": Counter(r["type"] for r in recs),
        "by_complexity_split": Counter(f"{r['complexity']}|{r['split']}" for r in recs),
        "families": len({r["family"] for r in recs}),
        "seen_before": sum(1 for r in recs if r["seen_before"]),
        "seen_in_test": sum(1 for r in recs if r["seen_before"] and r["split"] == "test"),
        "reject_reasons": Counter(x["reason"].split(":")[0] for x in rejected),
    }
    # leakage audit: no family and no exact topology in two splits
    fam_split: dict[str, set] = {}
    topo_split: dict[str, set] = {}
    for r in recs:
        fam_split.setdefault(r["family"], set()).add(r["split"])
        topo_split.setdefault(r["topo_hash"], set()).add(r["split"])
    summary["leak_families"] = sum(1 for s in fam_split.values() if len(s) > 1)
    summary["leak_topologies"] = sum(1 for s in topo_split.values() if len(s) > 1)
    man_dir = ROOT / "data/r7_bench"
    man_dir.mkdir(parents=True, exist_ok=True)
    (man_dir / "manifest.json").write_text(json.dumps({"summary": summary, "pairs": recs, "rejected": rejected},
                                                      indent=1, default=list))
    lock = {r["id"]: [r["input_sha256"], r["reference_sha256"]] for r in recs if r["split"] == "test"}
    (man_dir / "TEST_LOCK.json").write_text(json.dumps({"n": len(lock), "sha256": lock,
                                                        "digest": sha(json.dumps(lock, sort_keys=True).encode())},
                                                       indent=1))
    print(json.dumps(summary, indent=1, default=dict))
    return 0


if __name__ == "__main__":
    sys.exit(main())
