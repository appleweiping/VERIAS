"""Draft -> plan: extract the layout intent of a drawing (Claude's draft, or any drawing) as an engine plan.

The engine plan is the common currency of every decision source (STUDIO_SPEC.md). A drawing's intent is:
  rows / cols   device centres clustered into rows and columns (tie 0.35 pitch, as the DF metric), as soft slots;
  orient        per transistor: gate side (L/R) and whether it is drawn upside down (drain/collector below);
  label_nets    nets the drawing joins by name (more than one wired piece and a label/marker on the net), minus rails;
  port_side     side of each port label relative to the device bounding box.
Realising this plan with the engine keeps the draft's arrangement while the engine guarantees exact connectivity
(candidate B of the draft -> realise design, LLM_DESIGN.md section 6). The same function gives the oracle plan
when applied to the official drawing (evaluation only).
"""
from __future__ import annotations

from ..drawing import Drawing, label_nets, orientation_descriptor
from ..netlist import Circuit, is_ground, is_supply

TIE = 0.35


def plan_from_drawing(dr: Drawing, circuit: Circuit | None = None, *, tie: float = TIE) -> dict:
    from ..fidelity import cluster_ranks, pitch

    names = set(dr.devices)
    if circuit is not None:
        names &= {d.name for d in circuit.devices}
    cen = {n: dr.devices[n].center() for n in names}
    if not cen:
        return {}
    p = pitch(cen)
    rows = cluster_ranks({n: y for n, (x, y) in cen.items()}, tie * p)
    cols = cluster_ranks({n: x for n, (x, y) in cen.items()}, tie * p)
    orient = {}
    for n in names:
        d = dr.devices[n]
        if d.kind in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet"):
            od = orientation_descriptor(d)
            if od.get("gate") in ("L", "R"):
                # 'normal' drain direction: NMOS/NPN/JFET drain up; PMOS/PNP source up (drain down)
                normal = "D" if d.kind in ("pmos", "pnp") else "U"
                orient[n] = {"gate": od["gate"], "flip_v": od.get("drain") not in (None, normal)}
    ln = sorted(n for n in label_nets(dr) if not (is_ground(n) or is_supply(n)))
    x0, y0, x1, y1 = _device_box(dr, names)
    port_side = {}
    for lab in dr.labels:
        if lab.kind != "port" or not lab.net or is_ground(lab.net) or is_supply(lab.net):
            continue
        dl, dr_, du, dd = lab.x - x0, x1 - lab.x, lab.y - y0, y1 - lab.y
        side = min((("L", dl), ("R", dr_), ("T", du), ("B", dd)), key=lambda t: t[1])[0]
        port_side.setdefault(lab.net, side)
    return {"rows": {n: int(r) for n, r in rows.items()}, "cols": {n: int(c) for n, c in cols.items()},
            "orient": orient, "label_nets": ln, "port_side": port_side,
            "source": dr.meta.get("source", "drawing")}


def _device_box(dr: Drawing, names) -> tuple:
    xs, ys = [], []
    for n in names:
        cx, cy = dr.devices[n].center()
        xs.append(cx)
        ys.append(cy)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 0, 0)
