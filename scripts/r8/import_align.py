"""Import benchmark B3 (round 8): the ALIGN-public example designs, reference-free (TARGET.md: B3, E4, E8).

    data/raw/align_examples/*.sp   39 SPICE netlists from ALIGN-public examples/ (commit 8d3cc2e; BSD-3; THIRD_PARTY.md)
 -> data/external/r8_align/<id>/input.sp     (no reference.json: the harnesses score these reference-free)
    data/r8_align/manifest.json            (committed: metadata and hashes)

Two views of every design, split "align" (locked like test: no method or constant is chosen on it):
  - al_<stem>       the netlist as ALIGN ships it, hierarchy kept (B3 and the hierarchy experiment E8);
  - alf_<stem>      its flattened top cell (n2s.datasets.load_spice_top, as round 2 drew ALIGN), for the scaling
                    experiment E4; mimo_bulk flattens to the 978-device stress case. Designs whose top cell is
                    already flat give the same circuit twice; only al_ is kept for them (`flat_of` is null).
Every record carries the flattened device count `n_dev`, the top-level count `n_dev_top`, the sub-circuit count,
the r7 complexity tier of n_dev, the topology family and the dev pairs of that family (hygiene: reported, not
excluded, since no reference is read).

Usage: python3 scripts/r8/import_align.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import complexity, family_key, load_design  # noqa: E402
from n2s.datasets import load_spice_top  # noqa: E402

SRC = ROOT / "data/raw/align_examples"
OUT = ROOT / "data/external/r8_align"
MAN = ROOT / "data/r8_align/manifest.json"
ALIGN_COMMIT = "8d3cc2e"


def sha_text(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def dev_families() -> dict:
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]
    fam = {}
    for r in man:
        if r["split"] == "dev" and r.get("family"):
            fam.setdefault(r["family"], []).append(r["id"])
    return fam


def family(circ) -> str:
    fk = family_key(circ)
    return fk[0] if isinstance(fk, tuple) else fk


def row(pid, deck, view, stem, devfam, **extra) -> dict:
    top = load_design(deck, pid, flatten=False)
    flat = load_design(deck, pid, flatten=True)
    fam = family(flat)
    return {"id": pid, "source": "align", "split": "align", "view": view, "design": stem, "type": "real_design",
            "n_dev": len(flat.devices), "n_dev_top": len(top.devices), "n_subckts": len(top.subckts or {}),
            "complexity": complexity(len(flat.devices)), "reference": "none",
            "hierarchical": bool(top.subckts), "family": fam, "dev_family_pairs": devfam.get(fam, [])[:20],
            "input_sha256": sha_text(deck), **extra}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    MAN.parent.mkdir(parents=True, exist_ok=True)
    devfam = dev_families()
    rows = []
    for p in sorted(SRC.glob("*.sp")):
        text = p.read_text(errors="ignore")
        src_sha = hashlib.sha256(p.read_bytes()).hexdigest()
        stem = p.stem
        hier = f"al_{stem}"
        (OUT / hier).mkdir(parents=True, exist_ok=True)
        (OUT / hier / "input.sp").write_text(text)
        top = load_design(text, hier, flatten=False)
        flat_id = None
        if top.subckts:
            fc = load_spice_top(text, stem)
            if fc.devices and not any(d.kind == "subckt" for d in fc.devices):
                flat_id = f"alf_{stem}"
                deck = fc.to_spice() + "\n.end\n"
                (OUT / flat_id).mkdir(parents=True, exist_ok=True)
                (OUT / flat_id / "input.sp").write_text(deck)
        rows.append(row(hier, text, "hierarchical", stem, devfam, source_sha256=src_sha, flat_of=None,
                        flat_view=flat_id))
        if flat_id:
            rows.append(row(flat_id, (OUT / flat_id / "input.sp").read_text(), "flattened", stem, devfam,
                            source_sha256=src_sha, flat_of=hier, flat_view=None))
    summary = {"align_commit": ALIGN_COMMIT, "designs": len(list(SRC.glob("*.sp"))), "pairs": len(rows),
               "views": dict(Counter(r["view"] for r in rows)),
               "complexity": dict(Counter(r["complexity"] for r in rows)),
               "hierarchical": sum(r["hierarchical"] for r in rows),
               "n_dev_max": max(r["n_dev"] for r in rows),
               "with_dev_family": sum(bool(r["dev_family_pairs"]) for r in rows)}
    MAN.write_text(json.dumps({"summary": summary, "pairs": rows}, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
