"""Transfer an exemplar's official arrangement to the query circuit as a pinned engine plan."""
from __future__ import annotations

from n2s.netlist import is_ground, is_supply
from n2s.studio.draft import plan_from_drawing

from matcher import match, net_map


def transfer_plan(cq, ce, eref, use_names=True):
    """(plan, info). plan is a pinned plan for cq read from the exemplar's official drawing eref through the device
    correspondence cq <-> ce."""
    dmap, sc = match(cq, ce, use_names=use_names)          # q -> e
    inv = {e: q for q, e in dmap.items()}
    nm = net_map(cq, ce, dmap)                             # e-net -> q-net
    ep = plan_from_drawing(eref, ce, pin=True)
    qnames = {d.name for d in cq.devices}
    bq = {d.name: d for d in cq.devices}
    plan = {"pin": True}
    for key in ("rows", "cols", "orient", "axis", "flip_h", "xy"):
        if key not in ep:
            continue
        out = {}
        for e, v in ep[key].items():
            q = inv.get(e)
            if q is None or q not in qnames:
                continue
            if key == "orient":
                # transistor kinds must agree on the polarity for flip_v to keep its meaning
                de_kind = next((d.kind for d in ce.devices if d.name == e), None)
                v = dict(v)
                if de_kind and bq[q].kind != de_kind and "flip_v" in v:
                    v.pop("flip_v")
            if key == "axis" and bq[q].kind not in ("res", "cap", "ind", "diode", "vsrc", "isrc", "cccs", "ccvs"):
                continue
            out[q] = v
        plan[key] = out
    # first: role drawn on top / left, re-bound through the net map
    first = {}
    be = {d.name: d for d in ce.devices}
    for e, r in (ep.get("first") or {}).items():
        q = inv.get(e)
        if q is None:
            continue
        dq, de = bq[q], be[e]
        roles = [x for x in dq.pins]
        if r not in dq.pins:
            continue
        net_e = de.pins.get(r)
        mapped = nm.get(net_e)
        other = [x for x in roles if x != r]
        if mapped is not None and other and dq.pins.get(other[0]) == mapped and dq.pins.get(r) != mapped:
            first[q] = other[0]
        else:
            first[q] = r
    plan["first"] = first
    qnets = set(cq.nets())
    plan["label_nets"] = sorted({nm[n] for n in ep.get("label_nets", []) if n in nm and nm[n] in qnets and
                                 not (is_ground(nm[n]) or is_supply(nm[n]))})
    ports = {p for p in (cq.ports or []) if p}
    ps = {}
    for n, s in (ep.get("port_side") or {}).items():
        qn = nm.get(n)
        if qn in ports and qn not in ps:
            ps[qn] = s
    plan["port_side"] = ps
    nc = []
    for x in ep.get("not_carried", []) or []:
        q = inv.get(x.get("dev"))
        if q:
            nc.append({**x, "dev": q})
    if nc:
        plan["not_carried"] = nc
    n_q = len(cq.devices)
    slotted = sum(1 for q in qnames if q in plan.get("rows", {}) and q in plan.get("cols", {}))
    info = {"n_q": n_q, "n_e": len(ce.devices), "matched": len(dmap), "coverage": len(dmap) / max(1, n_q),
            "slotted": slotted, "slot_cov": slotted / max(1, n_q),
            "mean_match_score": (sum(sc.values()) / len(sc)) if sc else 0.0,
            "kind_exact": sum(1 for q, e in dmap.items() if bq[q].kind == be[e].kind) / max(1, len(dmap)),
            "name_equal": sum(1 for q, e in dmap.items() if q.lower() == e.lower()) / max(1, len(dmap)),
            "dmap": dmap}
    return plan, info
