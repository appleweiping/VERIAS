"""Evaluation of saved drawings (round 6): every method's drawing is a saved xschem file, scored by the same code.

  layout_from_xsch(sch, c)        designer-fidelity Layout (n2s.designer_fidelity) of a saved .sch: device centres,
                                  gate sides, pins, port anchors, nets connected by labels; subcircuit instances are
                                  one device (the reference's abstract symbols are matched by n2s.designer_fidelity)
  reference_score(sch, c, ann)    DF terms vs a reference annotation (order agreement in x/y, rows/columns, mirror
                                  pairs, port sides, label nets), reflection-invariant in x
  readability(sch, c, facts)      house-rule metrics (errors, warnings, crossings, bends, labels, size)
The reference drawing is never seen by any generator: annotations are read only here.
"""
from __future__ import annotations

from pathlib import Path


def drawn_names(c) -> dict:
    """{name as written in the xschem file (lower case): IR device name (lower case)}. The writer spells a flattened
    path 'xi11/Mxm0' as 'M.xi11.Mxm0' and a bus name 'Mxm44<1>' as 'Mxm44_1_' (n2s.eda.names); matching drawn
    instances by the IR name alone loses those devices (integrity review: DF on a subset for flat RF decks)."""
    from ..eda import names as N
    out = {d.name.lower(): d.name.lower() for d in c.devices}
    try:
        nm = N.build_map(c, "xschem")
        out.update({str(e).lower(): ir.lower() for ir, e in nm.inst.items()})
    except ValueError:                                  # a name collision in xschem spelling: IR names only
        pass
    return out


def layout_from_xsch(sch_path, c, rails=(), flat=None):
    from ..designer_fidelity import Layout, _is_rail_name, _k
    from ..xs.read import read_sch
    from .checks import DEVICE_TYPES, _wire_components
    doc = read_sch(sch_path)
    names = {d.name.lower(): d for d in c.devices}
    spelled = drawn_names(c)
    rails = {_k(r) for r in rails}
    centers, kinds, pins, gs = {}, {}, {}, {}
    for i in doc.insts:
        n = spelled.get(i.name.lower(), i.name.lower())
        if n not in names or i.type not in DEVICE_TYPES:
            continue
        x0, y0, x1, y1 = i.bbox()
        centers[n] = ((x0 + x1) / 2, (y0 + y1) / 2)
        kinds[n] = names[n].kind
        p = {k: tuple(v) for k, v in i.pins().items()}
        pins[n] = p
        if "g" in p:
            gs[n] = "left" if p["g"][0] < centers[n][0] else "right"
        elif "b" in p and names[n].kind in ("npn", "pnp"):
            gs[n] = "left" if p["b"][0] < centers[n][0] else "right"
    if flat is not None:          # hierarchical drawing: an instance symbol also stands for its flattened children
        for d in c.devices:
            n = d.name.lower()
            if d.kind in ("subckt", "blackbox") and n in centers:
                for fd in flat.devices:
                    fn = fd.name.lower()
                    if fn.startswith(n + "/") or fn.startswith(n + "."):
                        centers[fn] = centers[n]
                        kinds[fn] = fd.kind
    ports = {}
    for i in doc.insts:
        if i.type in ("ipin", "opin", "iopin") and i.props.get("lab"):
            x0, y0, x1, y1 = i.bbox()
            ports.setdefault(_k(i.props["lab"]), []).append(((x0 + x1) / 2, (y0 + y1) / 2))
    comp = _wire_components(doc)
    lab = {}
    for i in doc.insts:
        if i.type == "label" and i.props.get("lab") and i.sym.startswith("n2s_lab"):
            pt = next(iter(i.pins().values()), (i.x, i.y))
            lab.setdefault(_k(i.props["lab"]), set()).add(comp(pt))
    label_nets = {n for n, cs in lab.items() if len(cs) >= 2 and n not in rails and not _is_rail_name(n)}
    return Layout(centers=centers, kinds=kinds, gate_side=gs, pins=pins, ports=ports, label_nets=label_nets,
                  source=str(sch_path))


def reference_score(sch_path, c, annotation, netlist=None, rails=(), flat=None) -> dict:
    from ..designer_fidelity import load_reference, score
    ref = load_reference(annotation, netlist=netlist)
    gen = layout_from_xsch(sch_path, c, rails, flat=flat)
    return score(gen, ref)


def readability(sch_path, c, facts, plan=None) -> dict:
    from .checks import review
    return review(sch_path, c, facts, plan)["metrics"]


__all__ = ["layout_from_xsch", "reference_score", "readability"]
