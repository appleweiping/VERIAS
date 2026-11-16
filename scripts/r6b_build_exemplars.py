"""Round 6b: the designers' arrangements of the DEVELOPMENT circuits as floor plans in our plan language
(src/n2s/engineer/knowledge/exemplars.json), so the model can see how designers draw circuits of a kind.

  python scripts/r6b_build_exemplars.py

Only development pairs (SPLITS: 'dev' and, from v2 on, the original 'test' split; from v3 on also 'test2', which
became validation data when its audit drove the v3 revision; from v5 on also 'test3', whose audit drove the
compaction revision) are used; the fresh split 'test4' is never read here. Per pair: the
annotation of the official drawing (data/r6_bench/<pair>/reference_annotation.json) -> slots (columns / rows by
clustering device centres), gate sides, which net is on top (MOS source/drain toward up/down), switches drawn
horizontally (source toward left/right), passive orientation (box aspect), port sides, nets drawn as labels only,
symmetric pairs, groups, the signal-flow note; validated against the circuit (n2s.engineer.plan.validate).
"""
from __future__ import annotations

import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))
OUT = ROOT / "src/n2s/engineer/knowledge/exemplars.json"


def _clusters(vals, tol):
    """value -> cluster index (sorted), clustering 1-D values within tol."""
    order = sorted(set(vals))
    idx, cur, last = {}, -1, None
    for v in order:
        if last is None or v - last > tol:
            cur += 1
        idx[v] = cur
        last = v
    return idx


def build(pair: str, meta: dict) -> dict | None:
    from n2s.engineer.engine import Engine
    from n2s.engineer.exemplars import signature
    from n2s.engineer.plan import grid_text, validate
    deck = ROOT / "data/r6_bench" / pair / "input.sp"
    ann_p = ROOT / "data/r6_bench" / pair / "reference_annotation.json"
    if not ann_p.exists():
        return None
    a = json.loads(ann_p.read_text(encoding="utf-8"))
    from n2s.engineer.design import cell_views
    views = cell_views(deck)
    if views:                                    # hierarchical: the designer's drawing is the top cell's view
        top, _is_top, view = views[-1]
        from n2s.engineer.design import register_cell
        for cell, _t, v in views[:-1]:
            register_cell(cell, v)
        eng = Engine(deck, pair, item={"id": pair, "circuit": view, "path": str(deck)})
    else:
        eng = Engine(deck, pair)
    c = eng.c
    by = {d.name.lower(): d for d in c.devices}
    devs = [d for d in a.get("devices", []) if str(d.get("netlist_name", "")).lower() in by and d.get("center")]
    if len(devs) < 2:
        return None
    ws = [max(1.0, d["bbox"][2] - d["bbox"][0]) for d in devs if d.get("bbox")]
    hs = [max(1.0, d["bbox"][3] - d["bbox"][1]) for d in devs if d.get("bbox")]
    tx, ty = 0.5 * st.median(ws), 0.5 * st.median(hs)
    cx = _clusters([d["center"][0] for d in devs], tx)
    cy = _clusters([d["center"][1] for d in devs], ty)
    plan = {"devices": {}, "labels": [], "ports": {}, "pairs": [], "groups": []}
    for d in devs:
        dv = by[str(d["netlist_name"]).lower()]
        e = {"col": cx[d["center"][0]], "row": cy[d["center"][1]]}
        g, src = d.get("glyph"), d.get("source_toward")
        if dv.kind in ("nmos", "pmos", "npn", "pnp") and d.get("gate_side") in ("left", "right"):
            e["gate"] = d["gate_side"]
        if dv.kind in ("nmos", "pmos"):
            s_net, d_net = dv.pins.get("s"), dv.pins.get("d")
            if g == "switch":
                e["symbol"] = "switch"
            if src in ("left", "right") and g == "switch":
                e["orient"] = "h"
                e["left"] = s_net if src == "left" else d_net
            elif src in ("up", "down") and s_net != d_net:
                e["up"] = s_net if src == "up" else d_net
        if dv.kind in ("res", "cap", "ind", "diode") and d.get("bbox"):
            bw, bh = d["bbox"][2] - d["bbox"][0], d["bbox"][3] - d["bbox"][1]
            e["orient"] = "h" if bw > 1.3 * bh else "v"
        plan["devices"][dv.name] = e
    for n in a.get("net_presentation", []):
        if isinstance(n, dict) and n.get("style") == "label_only":
            plan["labels"].append(n["net"])
    for p in a.get("ports", []):
        if isinstance(p, dict) and p.get("side") in ("left", "right"):
            plan["ports"][p["net"]] = p["side"]
    for s_ in a.get("symmetry", []):
        for pr in (s_.get("pairs", []) if isinstance(s_, dict) else []):
            if len(pr) == 2:
                plan["pairs"].append(pr)
    for g in a.get("groups", []):
        if isinstance(g, dict):
            plan["groups"].append({"name": str(g.get("name", ""))[:60], "devices": g.get("devices", [])})
    sf = a.get("signal_flow") or {}
    if isinstance(sf, str):                      # annotation variant: a sentence
        plan["notes"] = "designer's drawing: " + sf[:400]
    else:
        plan["notes"] = (f"designer's drawing: inputs {sf.get('inputs_side', '?')}, outputs "
                         f"{sf.get('outputs_side', '?')}, flow {sf.get('direction', '?')}. " + str(sf.get("notes", ""))[:300])
    p = validate(plan, c, rails=eng.rails, source="exemplar")
    netlist = "\n".join(ln for ln in deck.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("*"))
    return {"pair": pair, "family_id": meta.get("family_id"), "category": meta.get("category"),
            "complexity": meta.get("complexity"), "n_devices": len(c.devices), "circuit": a.get("circuit"),
            "netlist": netlist, "plan": p.to_dict(), "grid": grid_text(p, c), "repairs": p.repairs[:12],
            "signature": signature(c, eng.ctx.st)}


# round 6b (v2): the development data are the dev split AND the original test split - the frozen round-6b test run
# on it diagnosed the framework, so it is development data from then on; the fresh locked split 'test2' is never
# read here (and select() still shows a circuit only exemplars of OTHER families)
SPLITS = ("dev", "test", "test2", "test3")


def main():
    man = json.loads((ROOT / "data/r6_bench/manifest.json").read_text(encoding="utf-8"))
    pairs = man["pairs"] if isinstance(man, dict) else man
    out = []
    for m in pairs:
        if m.get("split") not in SPLITS:
            continue
        try:
            ex = build(m["pair_id"], m)
        except Exception as e:  # noqa: BLE001 - a pair that cannot be converted is skipped and reported
            print(f"{m['pair_id']}: skipped ({type(e).__name__}: {e})")
            continue
        if ex:
            out.append(ex)
            print(f"{m['pair_id']}: {ex['category']} {ex['n_devices']} devices, repairs {len(ex['repairs'])}")
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{len(out)} exemplars -> {OUT}")


if __name__ == "__main__":
    main()
