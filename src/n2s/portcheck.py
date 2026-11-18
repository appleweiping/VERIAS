"""Port glyphs of a drawing: how each one is attached and how long its tail is (readability step s4, spec C4).

`port_report(d)` looks at every port label (`DLabel.kind == "port"`) of a drawing IR:
  attached   "pin"   its connection point is on a pin of its net
             "wire"  on a wire of its net (an end or an interior point) whose wire piece reaches a pin of the net
             "name"  a floating glyph, joined to the net by name only: on nothing of its net, or on a wire piece that
                     reaches no pin (e.g. a port wired only to a net label, as realize's unroutable leftovers are)
  tail       for a glyph at a wire end: the length of its wire chain from the glyph to the first pin, junction or
             branch point of the net (drawcheck.chains: pieces joined through plain corners), in pixels and in the
             drawing's device pitch (fidelity.pitch: the median nearest-neighbour distance of device centres);
             0 for a glyph on a pin or on a wire's interior; None for a floating glyph
  bends      the bends of that chain
  drawn      whether the net has a pin in the drawing at all (a port of a net that reaches only implied bulks can only
             be joined by name)
  rail       a ground / supply net: by name, or drawn with ground / supply markers (a rail the plan or the engine's
             supply-like detector names, n2s.railpolicy; readability step s7: its port is joined by name like VDD's)

The summary counts floating glyphs of drawn signal nets (`floating_signal`), of rails (`floating_rail`) and of nets
with no pin (`floating_undrawn`), the longest tail in pitches and the tails longer than `cap` pitches (default 3, the
longest port tail of the official dev drawings). The official drawings wire every port (145 of 145 on the dev probe).
"""
from __future__ import annotations

from .drawcheck import TOL, _key, chains, net_pieces, on_interior
from .drawing import Drawing
from .netlist import is_ground, is_supply

TAIL_CAP = 3.0          # pitches


def _pitch(d: Drawing) -> float:
    from .fidelity import pitch
    cen = {n: dv.center() for n, dv in d.devices.items()}
    return pitch(cen, fallback=6 * (d.unit or 10.0))


def port_report(d: Drawing, cap: float = TAIL_CAP) -> dict:
    g = d.unit or 10.0
    tol = g * TOL
    q = max(tol, 1e-9)
    p = _pitch(d) or 6 * g
    pins: dict = {}
    for dev in d.devices.values():
        for pn in dev.pins.values():
            if pn.net:
                pins.setdefault(pn.net, []).append((pn.x, pn.y))
    # wire pieces of each net joined into groups (union-find over piece end points; pins split the pieces)
    parent: dict = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    net_pieces_of = net_pieces(d, tol)
    for net, pcs in net_pieces_of.items():
        for _i, a, b in pcs:
            ra, rb = find((net, _key(a, q))), find((net, _key(b, q)))
            if ra != rb:
                parent[ra] = rb
    pin_groups = {find((net, _key(pt, q))) for net, pts in pins.items() for pt in pts}
    ch = chains(d)
    ends: dict = {}                     # (net, point key) -> [(length, bends)] of chains ending there
    for net, _w, pts in ch:
        if len(pts) < 2:
            continue
        ln = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(pts, pts[1:]))
        nb = max(0, len(pts) - 2)
        for e in (pts[0], pts[-1]):
            ends.setdefault((net, _key(e, q)), []).append((ln, nb))
    rows = []
    marked = {lab.net for lab in d.labels if lab.kind in ("power", "ground") and lab.net}
    for lab in d.labels:
        if lab.kind != "port" or not lab.net:
            continue
        net, pt = lab.net, (lab.x, lab.y)
        rail = bool(is_ground(net) or is_supply(net) or net in marked)
        drawn = bool(pins.get(net))
        how, tail, bends = "name", None, None
        if any(abs(x - pt[0]) <= tol and abs(y - pt[1]) <= tol for x, y in pins.get(net, ())):
            how, tail, bends = "pin", 0.0, 0
        else:
            k = (net, _key(pt, q))
            at_end = ends.get(k)
            if at_end and find(k) in pin_groups:
                ln, nb = min(at_end)
                how, tail, bends = "wire", float(ln), nb
            elif not at_end:
                for _i, a, b in net_pieces_of.get(net, ()):
                    if on_interior(pt, a, b, tol) and find((net, _key(a, q))) in pin_groups:
                        how, tail, bends = "wire", 0.0, 0
                        break
        rows.append({"net": net, "x": lab.x, "y": lab.y, "attached": how, "rail": rail, "drawn": drawn,
                     "tail": tail, "tail_pitch": (tail / p) if tail is not None else None, "bends": bends})
    sig = [r for r in rows if not r["rail"]]
    tails = [r["tail_pitch"] for r in rows if r["tail_pitch"] is not None]
    return {
        "pitch": p, "cap": cap, "ports": rows,
        "n_signal": len(sig), "n_rail": len(rows) - len(sig),
        "floating_signal": sorted(r["net"] for r in sig if r["attached"] == "name" and r["drawn"]),
        "floating_rail": sorted(r["net"] for r in rows if r["rail"] and r["attached"] == "name" and r["drawn"]),
        "floating_undrawn": sorted(r["net"] for r in rows if r["attached"] == "name" and not r["drawn"]),
        "max_tail_pitch": max(tails) if tails else 0.0,
        "tails_over_cap": sorted(r["net"] for r in rows if (r["tail_pitch"] or 0.0) > cap + 1e-9),
        "tail_bends": sum(r["bends"] or 0 for r in rows),
    }
