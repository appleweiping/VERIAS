"""Round 6: offline audit of plan fidelity (does the drawing honour the model's floor plan?), stricter than the
engine's own fidelity report (which the frozen loop shows to the model and which is therefore left unchanged).

  python scripts/r6_fidelity_audit.py --run runs/r6_final [--arms plan_loop] [--out results/r6/fidelity_audit.json]

Per saved version that has a plan: the engine's report (slots, gate sides, label rollbacks, port terminals, label
fallback) plus two checks the report does not make (integrity review):
  * 'up' requests the engine cannot honour: on BJTs, cells / black boxes, horizontal passives, or a MOS 'up' net that
    is not its drain or source;
  * ports planned 'left' / 'right' whose pin glyph is not on that outer edge of the saved drawing (the engine falls
    back to a terminal beside the net when the edge is blocked).
Reported for the first plan (v0) and for the delivered version.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _unhonourable_up(plan: dict, c) -> list:
    by = {d.name: d for d in c.devices}
    bad = []
    for name, e in (plan.get("devices") or {}).items():
        up = e.get("up")
        d = by.get(name)
        if not up or d is None:
            continue
        if d.kind in ("npn", "pnp", "subckt", "blackbox"):
            bad.append(f"{name}: up on {d.kind}")
        elif d.kind in ("res", "cap", "ind", "diode") and e.get("orient") == "h":
            bad.append(f"{name}: up on a horizontal {d.kind}")
        elif d.kind in ("nmos", "pmos") and up not in (d.pins.get("d"), d.pins.get("s")):
            bad.append(f"{name}: up {up} is not drain/source")
    return bad


def _port_edge_misses(plan: dict, sch_path: Path) -> list:
    from n2s.xs.read import read_sch
    want = {k: v for k, v in (plan.get("ports") or {}).items() if v in ("left", "right")}
    if not want:
        return []
    from n2s.engineer.checks import DEVICE_TYPES
    from n2s.xs.read import text_box, text_items
    doc = read_sch(sch_path)
    devs = [i for i in doc.insts if i.type in DEVICE_TYPES]
    boxes = [i.bbox() for i in devs] + [text_box(ln, x, y, al, sz) for i in devs for ln, x, y, al, sz, _ in text_items(i)]
    if not boxes:
        return []
    miss = []
    for net, side in want.items():
        glyphs = [i for i in doc.insts if i.type in ("ipin", "opin", "iopin") and
                  str(i.props.get("lab", "")).lower() == net.lower() and not Path(i.sym).stem.startswith(
                      ("n2s_vdd", "n2s_gnd", "n2s_vneg"))]
        if not glyphs:
            miss.append(f"{net}: no pin glyph")
            continue
        px, py = next(iter(glyphs[0].pins().values()), (glyphs[0].x, glyphs[0].y))
        # round 6b: the planned side of the OUTER CONTOUR at the port's height (as the engine and the checker)
        near = [b for b in boxes if b[1] < py + 60 and b[3] > py - 60]
        if (side == "left" and any(b[0] < px - 1 for b in near)) or (side == "right" and any(b[2] > px + 1 for b in near)):
            miss.append(f"{net}: planned {side}, not on that edge")
    return miss


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--arms", default="plan_loop")
    ap.add_argument("--bench", default="data/r6_bench")
    ap.add_argument("--out", default="results/r6/fidelity_audit.json")
    a = ap.parse_args()
    from n2s.engineer.loader import load_deck
    run = Path(a.run)
    rows = []
    for arm in a.arms.split(","):
        for sj in sorted(run.glob(f"*/{arm}/session.json")) + sorted(run.glob(f"*/{arm}/cells/*/session.json")):
            sd = sj.parent
            pair = sj.parts[len(run.parts)]
            s = json.loads(sj.read_text())
            try:
                c = load_deck(Path(a.bench) / pair / "input.sp")["circuit"] if "cells" not in sj.parts else None
            except Exception:  # noqa: BLE001
                c = None
            sel = s.get("selected")
            for v in s.get("versions", []):
                vd = sd / "steps" / Path(v["sch"]).parent.name
                pj, sch = vd / "plan.json", vd / Path(v["sch"]).name
                if not pj.exists() or not sch.exists() or v.get("tag") not in ("plan",) and v["idx"] != sel:
                    continue
                plan = json.loads(pj.read_text())
                fid = v.get("fidelity") or {}
                ups = _unhonourable_up(plan, c) if c is not None else []
                edges = _port_edge_misses(plan, sch)
                rows.append({"pair": pair, "arm": arm, "cell": sd.name if "cells" in sj.parts else None,
                             "idx": v["idx"], "tag": v.get("tag"), "delivered": v["idx"] == sel,
                             "engine_honoured": fid.get("honoured"), "unhonourable_up": ups, "port_edge_misses": edges,
                             "strict_honoured": bool(fid.get("honoured")) and not ups and not edges})
    def share(rs, k):
        rs = [r for r in rs if r[k] is not None]
        return round(sum(bool(r[k]) for r in rs) / len(rs), 3) if rs else None
    first = [r for r in rows if r["tag"] == "plan"]
    dlv = [r for r in rows if r["delivered"]]
    summ = {"first_plan": {"n": len(first), "engine_honoured": share(first, "engine_honoured"),
                           "strict_honoured": share(first, "strict_honoured"),
                           "with_unhonourable_up": sum(bool(r["unhonourable_up"]) for r in first),
                           "with_port_edge_miss": sum(bool(r["port_edge_misses"]) for r in first)},
            "delivered": {"n": len(dlv), "engine_honoured": share(dlv, "engine_honoured"),
                          "strict_honoured": share(dlv, "strict_honoured")}}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"summary": summ, "rows": rows}, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
