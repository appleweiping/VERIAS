"""Exemplars (round 6b): how designers drew development circuits of the same kind, as floor plans in our plan
language (knowledge/exemplars.json, built from the DEV split's official drawings by scripts/r6b_build_exemplars.py).

    select(pair_id, k=2) -> [exemplar]      same category, one per family, never the target's own family
    exemplars_text(pair_id) -> str          the section for the plan request ('' if none)

The test split's references are never in the knowledge file; a dev circuit is shown only exemplars of OTHER
families (leave-family-out), so dev evaluation is not circular.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
KNOW = Path(__file__).resolve().parent / "knowledge" / "exemplars.json"


@lru_cache(maxsize=1)
def _all() -> list:
    return json.loads(KNOW.read_text(encoding="utf-8")) if KNOW.exists() else []


@lru_cache(maxsize=1)
def _manifest() -> dict:
    p = ROOT / "data" / "r6_bench" / "manifest.json"
    if not p.exists():
        return {}
    m = json.loads(p.read_text(encoding="utf-8"))
    return {x["pair_id"]: x for x in (m["pairs"] if isinstance(m, dict) else m)}


def select(pair_id: str, k: int = 2) -> list:
    meta = _manifest().get(pair_id)
    if meta is None:
        return []
    fam, cat, n = meta.get("family_id"), meta.get("category"), meta.get("n_devices_flat") or 0
    cands = [e for e in _all() if e["category"] == cat and e["family_id"] != fam]
    cands.sort(key=lambda e: (abs((e.get("n_devices") or 0) - n), e["pair"]))
    out, fams = [], set()
    for e in cands:
        if e["family_id"] in fams:
            continue
        fams.add(e["family_id"])
        out.append(e)
        if len(out) == k:
            break
    return out


def exemplars_text(pair_id: str, k: int = 2) -> str:
    ex = select(pair_id, k)
    if not ex:
        return ""
    L = ["## How designers drew circuits of this kind (development examples - NOT this circuit)",
         "Each example is a different circuit of the same kind, with the arrangement of its designer's published "
         "drawing written as a floor plan in our plan language. Take the conventions (which block goes where, axis, "
         "rows, gate sides, which nets are labels, port sides), not the coordinates: your circuit differs."]
    for e in ex:
        compact = {"devices": e["plan"]["devices"], "labels": e["plan"].get("labels", []),
                   "ports": e["plan"].get("ports", {}), "pairs": e["plan"].get("pairs", [])}
        L += ["", f"### Example: {e.get('circuit') or e['pair']} ({e['category']}, {e['n_devices']} devices)",
              "Netlist:", "```", e["netlist"][:4000], "```",
              "The designer's arrangement (grid: '<'/'>' gate side, '~' horizontal):", "```", e["grid"], "```",
              "As a plan: " + json.dumps(compact, separators=(",", ":"))[:4000],
              str(e["plan"].get("notes", ""))[:500]]
    return "\n".join(L)


__all__ = ["select", "exemplars_text"]
