"""Round 4 / E5: independent native LVS (scripts/r4_native_lvs.py) of the selected drawing of every job in a run.

usage: python scripts/r4_lvs_selected.py --run RUN --out DIR [--workers 4]
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))


def one(args):
    from r4_native_lvs import check
    jd, out = args
    row = json.loads((Path(jd) / "row.json").read_text(encoding="utf-8"))
    f = Path(jd) / f"cand_{row['selected_idx']:03d}.drawio"
    try:
        r = check(str(f), row["cid"], Path(out))
    except Exception as e:  # noqa: BLE001
        r = {"drawing": str(f), "cid": row["cid"], "xschem": "EXCEPTION", "error": f"{type(e).__name__}: {e}"}
    r.update(arm=row.get("arm"), seed=row.get("seed"), job=Path(jd).name)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(str(p), str(out)) for p in sorted(Path(a.run).iterdir()) if (p / "row.json").exists()]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(one, jobs):
            with open(out / "lvs.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(r) + "\n")
    rows = [json.loads(l) for l in open(out / "lvs.jsonl", encoding="utf-8")]
    match = sum(r.get("verdict_original_deck") == "MATCH" for r in rows)
    print(json.dumps({"n": len(rows), "match_original_deck": match,
                      "not_match": [(r["job"], r.get("verdict_original_deck"), r.get("error")) for r in rows
                                    if r.get("verdict_original_deck") != "MATCH"]}, indent=1))


if __name__ == "__main__":
    main()
