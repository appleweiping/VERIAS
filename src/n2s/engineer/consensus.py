"""Consensus choice among independent plan drawings (round 6b, v2): minimum-Bayes-risk selection.

The model's independent plans of one circuit differ a lot from sample to sample (development data: per-circuit
spread of the designer-fidelity DF up to 0.2), and the house score - a readability measure - does not pick the
sample whose ARRANGEMENT a designer would recognise. Without any reference, the arrangement most of the samples
agree on is the best guess of the arrangement the model believes in: each exact sample drawing is scored against
every other one with the same reference-free agreement terms the evaluation uses between a drawing and a designer
drawing (order in x - mirror-invariant - and y, rows and columns, mirrored pairs, port sides, nets drawn as labels),
and the sample with the highest mean agreement is chosen (ties: the better house score). No reference drawing is
read here.

    drawing_similarity(la, lb, net_devices) -> float      symmetric agreement of two drawings' layouts
    consensus_pick(layouts, net_devices) -> (key, {key: utility})
"""
from __future__ import annotations

from itertools import combinations


def net_devices_of(c) -> dict:
    """{net: {device}} of a circuit, lower-case (the vocabulary of n2s.designer_fidelity)."""
    from ..designer_fidelity import _k
    out: dict = {}
    for d in c.devices:
        for net in d.pins.values():
            out.setdefault(_k(net), set()).add(_k(d.name))
    return out


def as_reference(lay, net_devices: dict):
    """A drawing's layout in the role of the reference: its mirrored transistor pairs (pin geometry), port sides,
    label nets; no groups or abstract symbols (a generated drawing has none to declare)."""
    from ..designer_fidelity import Reference, _mirrored_pair, pitch, port_sides
    tol = max(0.15 * pitch(lay.centers), 5.0)
    elig = sorted(d for d in lay.centers if lay.kinds.get(d) in ("nmos", "pmos", "npn", "pnp"))
    pairs = []
    for a, b in combinations(elig, 2):
        if lay.kinds.get(a) != lay.kinds.get(b):
            continue
        for ax in ("vertical", "horizontal"):
            ok, co = _mirrored_pair(lay, a, b, ax, tol)
            if ok:
                pairs.append((a, b, ax, co))
                break
    subckts = {n for n, k in lay.kinds.items() if k in ("subckt", "blackbox")}
    ref = Reference(circuit="candidate", layout=lay, pairs=pairs, groups=[], merges={}, subckts=subckts,
                    rails=set(), port_sides={}, abstract_kinds={})
    ref.net_devices = net_devices
    ref.port_sides = port_sides(lay, net_devices)
    return ref


def drawing_similarity(la, lb, net_devices: dict, refs: dict | None = None) -> float:
    """Mean of DF(a vs b-as-reference) and DF(b vs a-as-reference); 0 when undefined."""
    from ..designer_fidelity import score
    ra = (refs or {}).get(id(la)) or as_reference(la, net_devices)
    rb = (refs or {}).get(id(lb)) or as_reference(lb, net_devices)
    s1 = score(la, rb).get("DF")
    s2 = score(lb, ra).get("DF")
    vals = [v for v in (s1, s2) if v is not None]
    return sum(vals) / len(vals) if vals else 0.0


def consensus_pick(layouts: dict, net_devices: dict, tiebreak: dict | None = None):
    """(key, utilities): the layout with the highest mean similarity to the others; ties -> lower tiebreak value
    (house score), then the smaller key. One layout -> it, utility 1."""
    keys = sorted(layouts)
    if len(keys) == 1:
        return keys[0], {keys[0]: 1.0}
    refs = {id(layouts[k]): as_reference(layouts[k], net_devices) for k in keys}
    sim = {}
    for a, b in combinations(keys, 2):
        sim[(a, b)] = sim[(b, a)] = drawing_similarity(layouts[a], layouts[b], net_devices, refs)
    util = {k: sum(sim[(k, o)] for o in keys if o != k) / (len(keys) - 1) for k in keys}
    tb = tiebreak or {}
    best = min(keys, key=lambda k: (-round(util[k], 6), tb.get(k, 0.0), k))
    return best, {k: round(v, 4) for k, v in util.items()}


__all__ = ["consensus_pick", "drawing_similarity", "as_reference", "net_devices_of"]
