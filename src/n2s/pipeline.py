"""End-to-end generation: netlist -> structures -> placement -> realization -> verification."""
from __future__ import annotations

import time

from .drawio import read_drawio, to_drawio
from .extract import extract
from .graph import connection_f1, equivalent, ged_similarity, iso_net_mapping
from .metrics import convention_score, conventions, readability
from .netlist import Circuit
from .place import place
from .realize import realize
from .recognize import classify_port, recognize


def generate(c: Circuit, plan: dict | None = None, time_limit: float = 10.0, seed: int = 0,
             use_symmetry=True, use_rows=True, label_nets=(), route_kw=None):
    t0 = time.time()
    st = recognize(c)
    pl = place(c, st, plan=plan, time_limit=time_limit, seed=seed, use_symmetry=use_symmetry, use_rows=use_rows)
    lnets = set(label_nets) | set((plan or {}).get("label_nets") or []) | set(getattr(pl, "auto_labels", set()))
    sch = realize(c, pl, st, label_nets=lnets, route_kw=route_kw)
    sch.meta["gen_time"] = time.time() - t0
    return sch, st, pl


def evaluate(c: Circuit, sch, st=None, via_drawio: bool = True) -> dict:
    """Verify + score. When via_drawio, the schematic is serialized and re-read from the draw.io
    text so the check covers the actual deliverable, not just the in-memory IR."""
    st = st or recognize(c)
    if via_drawio:
        sch_eval = read_drawio(to_drawio(sch), name=c.name)
    else:
        sch_eval = sch
    ext, xstats = extract(sch_eval)
    out = {
        "n_dev": len(c.devices),
        "n_net": len(c.nets()),
        "exact_strict": equivalent(c, ext, "strict"),
        "exact_nobulk": equivalent(c, ext, "nobulk"),
    }
    # names: the isomorphism check ignores names, so separately check that every named port is visible by name
    drawn = {(i.label or "").strip().lower() for i in sch_eval.insts.values() if i.role in ("port", "netlabel", "vdd", "gnd")}
    ports = sorted({n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")})
    out["ports_total"] = len(ports)
    out["ports_named"] = sum(1 for n in ports if n.strip().lower() in drawn)
    out["ports_missing"] = ",".join(n for n in ports if n.strip().lower() not in drawn)[:200]
    # labels that replace wires: non-rail nets drawn with >= 2 label symbols (single name tags and rail flags excluded)
    from collections import Counter

    from .netlist import is_ground_by_name, is_supply_by_name
    labs = Counter((i.label or "").strip().lower() for i in sch_eval.insts.values() if i.role == "netlabel")
    wire_labs = {n: k for n, k in labs.items() if k >= 2 and n and n != "0" and not (is_ground_by_name(n) or is_supply_by_name(n))}
    out["label_wire_nets"] = len(wire_labs)
    out["label_wire_syms"] = sum(wire_labs.values())
    out["ged_sim"] = 100.0 if out["exact_strict"] else ged_similarity(c, ext, "strict")
    out["conn_f1"] = 1.0 if out["exact_strict"] else connection_f1(c, ext, "strict")
    out.update(xstats)
    out.update(readability(sch_eval))
    netmap = iso_net_mapping(c, ext, "strict") if out["exact_strict"] else (
        iso_net_mapping(c, ext, "nobulk") if out["exact_nobulk"] else None)
    conv = conventions(sch_eval, c, st, ext=ext if netmap else None, netmap=netmap)
    out.update({f"conv_{k}": v for k, v in conv.items()})
    out["convention_score"] = convention_score(conv)
    return out
