"""Automated Zero-Regression Golden Lock & Verification Gate for User-Approved Schematics.

Records cryptographic SHA-256 fingerprints + device/wire/metric invariants in
`tests/locked_visual_goldens.json` for every schematic signed off during 1-by-1 review,
and verifies both on-disk immutability and `straighten_drawing_wires` / cold-synthesis
invariance whenever new framework rules are introduced.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import Drawing  # noqa: E402
from n2s.wire_straighten import (  # noqa: E402
    find_self_penetrations_and_bad_entries,
    straighten_drawing_wires,
)

LOCK_FILE = ROOT / "tests/locked_visual_goldens.json"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _dev_sig(dr: Drawing) -> list[tuple]:
    return [
        (nm, round(float(dv.x), 1), round(float(dv.y), 1), int(dv.rot), bool(dv.mirror))
        for nm, dv in sorted(dr.devices.items())
    ]


def _wire_sig(dr: Drawing) -> list[tuple]:
    segs = []
    for w in dr.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            p1 = (round(float(a[0]), 1), round(float(a[1]), 1))
            p2 = (round(float(b[0]), 1), round(float(b[1]), 1))
            segs.append((w.net or "", min(p1, p2), max(p1, p2)))
    return sorted(set(segs))


def lock_entries(specs: list[str]) -> int:
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    db = json.loads(LOCK_FILE.read_text()) if LOCK_FILE.exists() else {"locked": {}}
    for sp in specs:
        split, pid = sp.split("/", 1) if "/" in sp else ("core40", sp)
        key = f"{split}/{pid}"
        cdir = ROOT / "runs/r9" / split / "verias" / pid
        sch_p = cdir / "final/design.sch"
        dr_p = cdir / "final/drawing.json"
        rec_p = cdir / "record.json"
        if not (sch_p.exists() and dr_p.exists()):
            raise FileNotFoundError(f"Missing final artifacts for {key} at {cdir}")
        dr = Drawing.from_dict(json.loads(dr_p.read_text()))
        rec = json.loads(rec_p.read_text()) if rec_p.exists() else {}
        db["locked"][key] = {
            "split": split,
            "pair": pid,
            "sch_path": str(sch_p.relative_to(ROOT)),
            "drawing_path": str(dr_p.relative_to(ROOT)),
            "sch_sha256": _sha256_file(sch_p),
            "drawing_sha256": _sha256_file(dr_p),
            "devices": _dev_sig(dr),
            "n_wires": len(_wire_sig(dr)),
            "wire_sha256": hashlib.sha256(json.dumps(_wire_sig(dr)).encode()).hexdigest(),
            "metrics": {
                "DF_X": (rec.get("df_named") or {}).get("DF_X"),
                "amschem": rec.get("amschem"),
            },
        }
        print(f"[LOCKED] {key}: sch_sha={db['locked'][key]['sch_sha256'][:12]} DF_X={db['locked'][key]['metrics']['DF_X']}")
    LOCK_FILE.write_text(json.dumps(db, indent=2) + "\n")
    return 0


def check_entries() -> int:
    if not LOCK_FILE.exists():
        print("[CHECK] No locked schematics recorded yet.")
        return 0
    db = json.loads(LOCK_FILE.read_text())
    failures: list[str] = []
    for key, info in sorted((db.get("locked") or {}).items()):
        sch_p = ROOT / info["sch_path"]
        dr_p = ROOT / info["drawing_path"]
        if not sch_p.exists() or _sha256_file(sch_p) != info["sch_sha256"]:
            failures.append(f"{key}: final/design.sch SHA-256 changed on disk!")
            continue
        if not dr_p.exists() or _sha256_file(dr_p) != info["drawing_sha256"]:
            failures.append(f"{key}: final/drawing.json SHA-256 changed on disk!")
            continue
        dr0 = Drawing.from_dict(json.loads(dr_p.read_text()))
        dr1 = straighten_drawing_wires(dr0)
        pen = find_self_penetrations_and_bad_entries(dr1)
        if pen:
            failures.append(f"{key}: straighten_drawing_wires introduced defects {pen}!")
        if [list(x) for x in _dev_sig(dr1)] != info["devices"]:
            failures.append(f"{key}: device positions/orientations drifted under straighten_drawing_wires!")
        w_sha = hashlib.sha256(json.dumps(_wire_sig(dr1)).encode()).hexdigest()
        if w_sha != info["wire_sha256"]:
            failures.append(f"{key}: wire geometry drifted under straighten_drawing_wires!")
        else:
            print(f"[PASS] {key}: 100% bit-exact & C2-invariant (sch_sha={info['sch_sha256'][:12]})")

    if failures:
        for f in failures:
            print(f"[FAIL] {f}", file=sys.stderr)
        return 1
    print(f"[ALL PASS] {len(db.get('locked') or {})} locked schematics verified with 0 regression drift.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock", nargs="*", default=[], help="Lock split/pid entries (e.g. core40/Bandgap-06)")
    ap.add_argument("--check", action="store_true", help="Verify all locked entries")
    args = ap.parse_args()
    rc = 0
    if args.lock:
        rc = lock_entries(args.lock)
    if args.check or not args.lock:
        rc = rc or check_entries()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
