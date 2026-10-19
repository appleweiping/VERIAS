"""Round 4: apply the human audit of ALIGN-Ref (2026-10-18) and re-freeze the annotations.

The annotations were produced by LLM agents; the user audited the overlays (scripts/r4_annotation_overlays.py) against
the original drawings and found four errors, each re-checked against the image before applying:
  1. cascode_current_mirror_ota: port `id` anchored on the handwritten circle above the letter i, not on the wire;
     the free end of the pin wire is at (404, 1143) (re-measured on the 1888x2864 scan).
  2. cascode_current_mirror_ota: m14 (diode) and m16 are drawn as a local left/right mirror (gates facing, sources
     down, same height, identical sizes) about x = 650; m16 also stays self-symmetric on the main axis.
  3. ceiling_switched_capacitor_filter_cdb: the local vertical-axis pairs m4/m5 and m8/m9 recorded in the examples
     copy of the same drawing were missing (axis x = 164.5 in this copy's pixels).
  4. five_transistor_ota: `von` is a wire corner leading to the load capacitor, not an open pin end:
     drawn_as pin_stub -> none (as other output nodes without a pin end).
Each changed file gets a `human_audit` list; FREEZE.json gets the new hashes, the time of the re-freeze and the old
hashes under `history`. Idempotent: a correction already present is not applied twice.

usage: python scripts/r4_apply_audit.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/raw/align_reference_schematics"
WHEN = "2026-10-18"


def load(name):
    p = BASE / "annotations" / f"{name}.json"
    return p, json.loads(p.read_text(encoding="utf-8"))


def save(p, rec):
    p.write_text(json.dumps(rec, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def note(rec, change, reason):
    log = rec.setdefault("human_audit", [])
    if not any(e["change"] == change for e in log):
        log.append({"date": WHEN, "by": "user (human audit of the overlays)", "change": change, "reason": reason})
        return True
    return False


def has_pair(rec, a, b):
    return any({a, b} == {str(x).lower() for x in pr} for ax in rec.get("symmetry", []) for pr in ax.get("pairs", []))


def main():
    changed = {}
    p, r = load("cascode_current_mirror_ota")
    for port in r["ports"]:
        if port["net"] == "id" and port["anchor"] == [420, 1088]:
            port["anchor"] = [404, 1143]
            note(r, "ports[id].anchor [420,1088] -> [404,1143]",
                 "the old anchor is the handwritten circle above the letter i; the pin wire's free end is at (404,1143)")
    if not has_pair(r, "m14", "m16"):
        r["symmetry"].append({"axis": "vertical", "coord": 650, "pairs": [["m14", "m16"]], "self_symmetric": []})
        note(r, "symmetry += vertical axis x=650: [m14, m16]",
             "m14/m16 drawn as a local mirror: gates facing, sources down, same height, identical sizes")
    save(p, r)
    changed[p] = r
    p, r = load("ceiling_switched_capacitor_filter_cdb")
    if not has_pair(r, "m4", "m5"):
        r["symmetry"].append({"axis": "vertical", "coord": 164.5, "pairs": [["m4", "m5"], ["m8", "m9"]],
                              "self_symmetric": []})
        note(r, "symmetry += vertical axis x=164.5: [m4, m5], [m8, m9]",
             "local left/right mirrors of the reset switches, recorded in the examples copy of the same drawing")
    save(p, r)
    changed[p] = r
    p, r = load("five_transistor_ota")
    for port in r["ports"]:
        if port["net"] == "von" and port["drawn_as"] == "pin_stub":
            port["drawn_as"] = "none"
            note(r, "ports[von].drawn_as pin_stub -> none",
                 "(686,271) is a wire corner leading to the load capacitor; no open pin end is drawn")
    save(p, r)
    changed[p] = r

    fz_path = BASE / "FREEZE.json"
    fz = json.loads(fz_path.read_text(encoding="utf-8"))
    old = {}
    for p in changed:
        rel = p.relative_to(BASE).as_posix()
        new = hashlib.sha256(p.read_bytes()).hexdigest()
        if fz["files"].get(rel) != new:
            old[rel] = fz["files"].get(rel)
            fz["files"][rel] = new
    if old:
        fz.setdefault("history", []).append({"frozen_at": fz.get("refrozen_at", fz["frozen_at"]), "files": old})
        fz["refrozen_at"] = WHEN + "T22:45+08:00"
        fz["refreeze_reason"] = ("human audit of the LLM-agent annotations (scripts/r4_apply_audit.py): 4 corrections in "
                                 "3 files; all scores recomputed from the frozen search outputs, no search re-run")
        fz_path.write_text(json.dumps(fz, indent=1) + "\n", encoding="utf-8")
    print({p.name: len(r.get("human_audit", [])) for p, r in changed.items()}, "re-frozen:", sorted(old))


if __name__ == "__main__":
    main()
