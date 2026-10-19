"""Round 4: does a re-run reproduce frozen designer-search jobs byte for byte?

Matches jobs by (circuit, seed) between a new run (e.g. arm 'rules+noportbar') and the frozen run (arm 'rules') and
compares every candidate's drawio sha256 and the selected index. Prints one line per job and exits 1 on any difference.

usage: python scripts/r4_compare_repro.py --new RUN_DIR --frozen RUN_DIR --arm rules
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def jobs(root: Path, arm_base: str) -> dict:
    out = {}
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        row, cands = d / "row.json", d / "candidates.json"
        if not (row.exists() and cands.exists()):
            continue
        r = json.loads(row.read_text(encoding="utf-8"))
        if r["arm"].split("+")[0].split("/")[-1] != arm_base:
            continue
        out[(r["cid"], int(r["seed"]))] = (r.get("selected_idx"),
                                           [c["sha256"] for c in json.loads(cands.read_text(encoding="utf-8"))])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True)
    ap.add_argument("--frozen", required=True)
    ap.add_argument("--arm", default="rules")
    a = ap.parse_args()
    new, old = jobs(Path(a.new), a.arm), jobs(Path(a.frozen), a.arm)
    bad = 0
    for key, (sel, hs) in sorted(new.items()):
        if key not in old:
            print(f"{key}: not in the frozen run")
            bad += 1
            continue
        osel, ohs = old[key]
        same = hs == ohs and sel == osel
        bad += not same
        print(f"{key}: {'IDENTICAL' if same else 'DIFFERENT'} ({len(hs)} vs {len(ohs)} candidates, "
              f"selected {sel} vs {osel}, {sum(x == y for x, y in zip(hs, ohs))} equal hashes)")
    print("REPRO_OK" if new and not bad else "REPRO_FAILED")
    sys.exit(0 if new and not bad else 1)


if __name__ == "__main__":
    main()
