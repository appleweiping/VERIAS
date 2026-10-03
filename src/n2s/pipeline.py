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
from .recognize import recognize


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
