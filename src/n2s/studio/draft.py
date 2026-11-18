"""Draft -> plan: extract the layout intent of a drawing (Claude's draft, or any drawing) as an engine plan.

The engine plan is the common currency of every decision source (STUDIO_SPEC.md). A drawing's intent is:
  rows / cols   device centres clustered into rows and columns (tie 0.35 pitch, as the DF metric), as soft slots;
  orient        per transistor: gate side (L/R) and whether it is drawn upside down (drain/collector below);
  label_nets    nets the drawing joins by name (more than one wired piece and a label/marker on the net), minus rails;
  port_side     side of each port label relative to the device bounding box.
Realising this plan with the engine keeps the draft's arrangement while the engine guarantees exact connectivity
(candidate B of the draft -> realise design, LLM_DESIGN.md section 6). The same function gives the oracle plan
when applied to the official drawing (evaluation only).

`sanitize_plan(session, plan)` turns that intent into a plan the workbench accepts (n2s.studio.tools.PLAN_SCHEMA and
plan_problems): only the engine-plan keys ('source' dropped), no device or net the circuit lacks, port sides only
for declared ports (the engine places port terminals only for ports), and every dropped item recorded with why.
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


SIDES = ("L", "R", "T", "B")


def sanitize_plan(session, plan: dict) -> tuple[dict, dict]:
    """(plan, dropped): `plan` (e.g. plan_from_drawing's result) reduced to what tools.plan_problems accepts for this
    session's circuit. dropped = {key: [{"item", "why"}]} lists everything removed (an empty dict when nothing was).
    Rows / columns / orientation of unknown devices, unknown nets, port sides of nets that are not declared ports,
    malformed values, and non-plan keys (e.g. 'source') are dropped; a key that plan_problems still rejects as a
    whole is dropped last."""
    from .tools import PLAN_KEYS, engine_plan, plan_problems

    c = session.circuit
    devs = {d.name for d in c.devices}
    nets = set(c.nets())
    ports = {p for p in (c.ports or []) if p}
    dropped: dict = {}

    def drop(key, item, why):
        dropped.setdefault(key, []).append({"item": item, "why": why})

    for k in (plan or {}):
        if k not in PLAN_KEYS:
            drop(k, (plan or {})[k], "not an engine-plan key")
    p = engine_plan(plan or {})
    for key in ("rows", "cols"):
        if key not in p:
            continue
        keep = {}
        for d, v in (p[key] or {}).items():
            if d not in devs:
                drop(key, d, "unknown device")
            elif not isinstance(v, int) or isinstance(v, bool):
                drop(key, d, f"slot {v!r} is not an integer")
            else:
                keep[d] = v
        p[key] = keep
    if "orient" in p:
        keep = {}
        for d, o in (p["orient"] or {}).items():
            if d not in devs:
                drop("orient", d, "unknown device")
            elif not isinstance(o, dict) or o.get("gate") not in ("L", "R") or \
                    not isinstance(o.get("flip_v", False), bool) or set(o) - {"gate", "flip_v"}:
                drop("orient", d, f"malformed orientation {o!r}")
            else:
                keep[d] = dict(o)
        p["orient"] = keep
    if "label_nets" in p:
        keep = []
        for n in p["label_nets"] or []:
            if n not in nets:
                drop("label_nets", n, "unknown net")
            elif n not in keep:
                keep.append(n)
        p["label_nets"] = keep
    if "port_side" in p:
        keep = {}
        for n, s in (p["port_side"] or {}).items():
            if n not in nets:
                drop("port_side", n, "unknown net")
            elif n not in ports:
                drop("port_side", n, "not a declared port of the cell")
            elif s not in SIDES:
                drop("port_side", n, f"side {s!r} is not one of {list(SIDES)}")
            else:
                keep[n] = s
        p["port_side"] = keep
    errs = plan_problems(session, p)
    if errs:                                   # anything still rejected: drop the whole key it names
        for key in list(p):
            mine = [e for e in errs if e.startswith(f"plan.{key}")]
            if mine:
                drop(key, p.pop(key), "rejected by plan_problems: " + "; ".join(mine)[:300])
        errs = plan_problems(session, p)
        if errs:
            drop("plan", p, "rejected by plan_problems: " + "; ".join(errs)[:300])
            p = {}
    return p, dropped
