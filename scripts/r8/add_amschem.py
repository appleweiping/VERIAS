"""Add AMSchem's metrics (n2s.amschem_metrics) to saved run records offline (no model calls).

For each arm's records (<src>/<split>/<arm>.jsonl, every line), the scored drawing is located as
scripts/r7/rescore_dfx.py locates it (sha of the saved file, else the scored version), scored against the pair's
reference, and written with the record to <out>/<split>/<arm>.jsonl under the key "amschem". A record whose drawing
is not found keeps no "amschem" key (analyze7 counts it). Records already carrying the field are re-scored.

Usage: python3 scripts/r8/add_amschem.py --split dev --arms rules,llm_direct --src runs/r7 --out runs/r8_amschem
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r7"))

from n2s import amschem_metrics as AM  # noqa: E402
from n2s.benches import BENCH  # noqa: E402
from n2s.drawing import Drawing  # noqa: E402
from rescore_dfx import find_drawing  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--arms", required=True)
    ap.add_argument("--src", default=str(ROOT / "runs/r7"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    src, out = Path(a.src), Path(a.out)
    for arm in a.arms.split(","):
        log = src / a.split / f"{arm}.jsonl"
        if not log.exists():
            print(f"{arm}: no records at {log}")
            continue
        arm_dir = src / a.split / arm
        rows, found, missing = [], 0, 0
        for line in log.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            rec.pop("amschem", None)
            path, _how = find_drawing(rec, arm_dir, src / a.split)
            if path is not None:
                d = Drawing.from_json(path.read_text())
                ref = Drawing.from_json((BENCH / rec["pair"] / "reference.json").read_text())
                rec["amschem"] = AM.scores(d, ref, deliverable=bool(rec.get("deliverable")))
                found += 1
            else:
                missing += 1
            rows.append(rec)
        (out / a.split).mkdir(parents=True, exist_ok=True)
        (out / a.split / f"{arm}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        print(f"{arm}: {found} scored, {missing} without a drawing -> {out / a.split / (arm + '.jsonl')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
