"""Exemplars (round 6b): how designers drew development circuits of the same kind, as floor plans in our plan
language (knowledge/exemplars.json, built from the DEV split's official drawings by scripts/r6b_build_exemplars.py).

    select(pair_id, k=2, c=None, st=None)   one per family, never the target's own family; with the circuit `c`
                                            (and its recognised structures `st`) the nearest by structure
                                            (signature / similarity x size), the pair's own category first;
                                            without, the same category nearest in size (round-6b M4 rule)
    exemplars_text(pair_id, c=None, st=None) -> str   the section for the plan request ('' if none)

Round 6b (structure-aware retrieval): exemplars by category alone leave every circuit of a kind the development
split lacks (differential pairs, filters, RF, logic-like, hierarchical: 29 of 96 test pairs) and the dev current
mirror and oscillator (single-family kinds) without any example; a cell of a hierarchical design (the OTA inside an
SC filter) was shown filters. The structural signature counts device kinds, recognised structures, clocked switches,
clock and differential ports; similarity is the cosine of their log counts.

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


def signature(c, st=None) -> dict:
    """Structural signature of a circuit (counts): device kinds, recognised structures (st: n2s.recognize.Structures),
    clocked switches, clock ports and differential port pairs."""
    from collections import Counter

    from n2s.recognize import classify_port

    from .analysis import port_pairs, switch_devices
    k = Counter(d.kind for d in c.devices)
    ports = [getattr(p, "name", p) for p in (getattr(getattr(c, "interface", None), "ports", None) or [])] or \
        list(getattr(c, "ports", None) or [])
    f = {"nmos": k["nmos"], "pmos": k["pmos"], "bjt": k["npn"] + k["pnp"], "res": k["res"], "cap": k["cap"],
         "ind": k["ind"], "diode": k["diode"], "cell": k["subckt"] + k["blackbox"],
         "switch": len(switch_devices(c)), "clk": sum(classify_port(p) == "clk" for p in ports),
         "dports": len(port_pairs(ports))}
    if st is not None:
        f.update(diff=len(st.diff_pairs), mirror=len(st.mirrors), xc=len(st.cross_coupled),
                 cascode=len(st.cascodes), inv=len(st.inverters))
    return f


def similarity(a: dict, b: dict) -> float:
    """Cosine of the log counts of two signatures."""
    import math
    keys = sorted(set(a) | set(b))
    va = [math.log1p(a.get(x, 0)) for x in keys]
    vb = [math.log1p(b.get(x, 0)) for x in keys]
    na, nb = math.sqrt(sum(x * x for x in va)), math.sqrt(sum(x * x for x in vb))
    return sum(x * y for x, y in zip(va, vb)) / (na * nb) if na and nb else 0.0


def _closeness(sig: dict, n: int, e: dict) -> float:
    """Structural closeness of an exemplar: signature cosine times the size ratio (a two-device circuit is no model
    for a twenty-device one, whatever its kinds)."""
    m = max(1, e.get("n_devices") or 1)
    return similarity(sig, e["signature"]) * (min(n, m) / max(n, m)) ** 0.5


def pair_of(deck) -> tuple:
    """(pair id, is the pair's own deck) of a deck path: the nearest ancestor directory that is a benchmark pair (a
    cell of a hierarchical design is drawn from <run>/<pair>/<arm>/cells/<cell>/<cell>.sp)."""
    man = _manifest()
    p = Path(deck).resolve()
    for a in p.parents:
        if a.name in man:
            return a.name, a == p.parent
    return p.parent.name, True


def select(pair_id: str, k: int = 2, c=None, st=None, top: bool = True) -> list:
    meta = _manifest().get(pair_id)
    if meta is None:
        return []
    if c is not None:
        # same category first (for the pair's top cell: the designers' conventions of the kind), nearest by
        # structure; the remaining places (a kind with fewer families) by structure alone; a cell of a hierarchical
        # design is not of its design's kind - structure alone
        fam, cat = meta.get("family_id"), meta.get("category")
        sig, n = signature(c, st), len(c.devices)
        cands = [e for e in _all() if e["family_id"] != fam and e.get("signature")]
        cands.sort(key=lambda e: (-(top and e["category"] == cat), -_closeness(sig, n, e), e["pair"]))
        out, fams = [], set()
        for e in cands:
            if e["family_id"] in fams:
                continue
            fams.add(e["family_id"])
            out.append(e)
            if len(out) == k:
                break
        return out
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


def exemplars_text(pair_id: str, k: int = 2, c=None, st=None, top: bool = True) -> str:
    ex = select(pair_id, k, c=c, st=st, top=top)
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


__all__ = ["select", "exemplars_text", "signature", "similarity", "pair_of"]
