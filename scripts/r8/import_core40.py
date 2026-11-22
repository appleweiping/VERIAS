"""Import the AMSchem Core40 benchmark (round 8, B1) into our pair format, with correspondence and leakage checks.

Input:  data/external/amschem_core40/cases/<family>/<case>/{netlist.scs, ground_truth.geometry.ir.json, reference.png}
        (AMSchem-core40-dataset.zip, sha256 0e16518d...0cc17; THIRD_PARTY.md; local only, no license stated)
Output: data/external/r8_core40/<case>/{input.sp, reference.json, reference.png}  (gitignored)
        data/r8_core40/manifest.json  (committed: metadata, checks and hashes only, no benchmark content)

Per case:
  * input.sp: the Spectre netlist as a SPICE deck (n2s.io.amschem.to_spice; names, device order and nets as given),
  * reference.json: the ground-truth geometry as our Drawing IR (n2s.io.amschem.read_reference),
  * checks:
    - correspondence: the same devices, and every drawn pin on its netlist net (40 of 40 required);
    - the geometric check of the drawing (n2s.io.gallery.check_drawing), reported, not required. AMSchem's references
      have wire ends on other nets' wires and same-net pieces that do not touch; their IR carries nets per segment;
  * tier: AMSchem's own (Easy <= 9 devices, Medium 10-19, Hard >= 20) and ours (n2s.bench7.complexity);
  * leakage: the topology family (n2s.bench7.family_key) and whether any dev pair of data/r7_bench shares it (our
    exemplar pool and learned conventions are built from dev) - such cases are listed so the Core40 runs can exclude
    those families from retrieval and report with and without them.

Usage: python3 scripts/r8/import_core40.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import complexity, family_key, load_design  # noqa: E402
from n2s.io import amschem as A  # noqa: E402

SRC = ROOT / "data/external/amschem_core40/cases"
OUT = ROOT / "data/external/r8_core40"
MAN = ROOT / "data/r8_core40/manifest.json"
ZIP_SHA = "0e16518dbdf9ea88907c149290b5f534a7e6ed67a51cc473a14c00195c50cc17"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def amschem_tier(n: int) -> str:
    return "easy" if n <= 9 else ("medium" if n <= 19 else "hard")


def dev_families() -> dict:
    """family -> [dev pair ids] over data/r7_bench (computed from the dev inputs; cached in the manifest)."""
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]
    fam = {}
    for r in man:
        if r["split"] == "dev" and r.get("family"):
            fam.setdefault(r["family"], []).append(r["id"])
    return fam


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    MAN.parent.mkdir(parents=True, exist_ok=True)
    devfam = dev_families()
    rows = []
    for case in sorted(SRC.glob("*/*")):
        r = A.import_case(case)
        cid = case.name
        d = OUT / cid
        d.mkdir(parents=True, exist_ok=True)
        (d / "input.sp").write_text(r["deck"])
        (d / "reference.json").write_text(r["reference"].to_json())
        shutil.copyfile(case / "reference.png", d / "reference.png")
        circ = load_design(r["deck"], cid, flatten=True)
        fk = family_key(circ)
        fam = fk[0] if isinstance(fk, tuple) else fk
        rows.append({
            "id": cid, "source": "amschem_core40", "split": "core40", "family_amschem": case.parent.name,
            "type": case.parent.name.lower(), "n_dev": r["n_dev"], "tier_amschem": amschem_tier(r["n_dev"]),
            "complexity": complexity(r["n_dev"]), "reference": "exact-human", "hierarchical": False,
            "blackboxes": r["blackboxes"], "renamed": {k: v for k, v in r["rename"].items() if k != v},
            "correspondence_ok": not r["check"]["problems"], "correspondence_problems": r["check"]["problems"],
            "geometric_ok": r["check"]["geometric"]["ok"], "geometric_failed": r["check"]["geometric"]["failed"],
            "family": fam, "dev_family_pairs": devfam.get(fam, [])[:20],
            "netlist_sha256": sha(case / "netlist.scs"), "ir_sha256": sha(case / "ground_truth.geometry.ir.json"),
            "reference_png_sha256": sha(case / "reference.png"), "input_sha256": sha(d / "input.sp"),
            "reference_sha256": sha(d / "reference.json")})
    summary = {
        "archive_sha256": ZIP_SHA, "cases": len(rows),
        "tier_amschem": dict(Counter(r["tier_amschem"] for r in rows)),
        "complexity": dict(Counter(r["complexity"] for r in rows)),
        "families": dict(Counter(r["family_amschem"] for r in rows)),
        "correspondence_ok": sum(r["correspondence_ok"] for r in rows),
        "geometric_ok": sum(r["geometric_ok"] for r in rows),
        "with_dev_family": sum(bool(r["dev_family_pairs"]) for r in rows)}
    MAN.write_text(json.dumps({"summary": summary, "pairs": rows}, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    bad = [r["id"] for r in rows if not r["correspondence_ok"]]
    if bad:
        print("correspondence failed:", bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
