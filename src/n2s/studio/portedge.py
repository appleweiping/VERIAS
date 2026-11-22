"""Ports to the drawing edge (round 8): an editor-level repair of a draft's port glyphs, no model call.

EXPLORATION, NOT PART OF THE METHOD (negative result, DEV_LOG 2026-11-22 "A-ports"): on the 90 dev_confirm90 drafts
A -> A-ports gives DF-X +0.0012 [-0.0000, +0.0027] n.s., port_side +0.010 (candidate B: +0.063), bends +1.24 and
crossings +0.36, and leaves 5 of 89 deliverable drafts undeliverable. B's port gain needs the re-placement around the
ports, not the glyph move alone.

Why it was tried: realising a draft through the engine (candidate B) gains DF-X on dev almost only through port_side (+0.063 of the
+0.011 DF-X; results/r8/components_offline.md). The engine draws each port at the edge of the drawing on the side the
draft gave it. But B re-routes every net, so it adds about 6 bends per drawing, and B is not readability non-inferior
to the draft A. This repair moves only the draft's port glyphs. Each port goes out to the edge of the device extent on
its own side (the side nearest to it, n2s.studio.ops.port_side_of, the side plan_from_drawing gives the engine). Its
stub wire stretches (ops 'move_label'), and the rest of Claude's wiring is kept.

    port_edge_ops(drawing, gap=20) -> [op]   'move_label' ops; empty when every port already sits beyond the extent
"""
from __future__ import annotations

from ..netlist import is_ground, is_supply

GAP = 20            # how far beyond the device extent a port goes (two grid steps)
GRID = 10


def _snap(v: float) -> int:
    return int(round(v / GRID)) * GRID


def port_edge_ops(dr, gap: int = GAP) -> list:
    from .ops import _device_extent, port_side_of

    ext = _device_extent(dr)
    if ext is None:
        return []
    x0, y0, x1, y1 = ext
    out = []
    by_net: dict = {}
    for lab in dr.labels:
        if lab.kind == "port" and lab.net:
            by_net.setdefault(lab.net, []).append(lab)
    pins: dict = {}
    for d in dr.devices.values():
        for p in d.pins.values():
            if p.net:
                pins.setdefault(p.net, []).append((p.x, p.y))
    for net, labs in sorted(by_net.items()):
        if is_ground(net) or is_supply(net):
            continue
        for lab in labs:
            side = port_side_of(dr, lab.x, lab.y)
            # the engine hangs a side port level with the pin it connects (n2s.portpolicy): the nearest pin of the net
            # fixes the other coordinate, so a corner port becomes a side port, not a corner one further out
            near = min(pins.get(net) or [(lab.x, lab.y)], key=lambda q: abs(q[0] - lab.x) + abs(q[1] - lab.y))
            if side == "L":
                tx, ty = min(lab.x, x0 - gap), near[1]
            elif side == "R":
                tx, ty = max(lab.x, x1 + gap), near[1]
            elif side == "T":
                tx, ty = near[0], min(lab.y, y0 - gap)
            else:
                tx, ty = near[0], max(lab.y, y1 + gap)
            dx, dy = _snap(tx - lab.x), _snap(ty - lab.y)
            if dx or dy:
                out.append({"op": "move_label", "net": net, "dx": dx, "dy": dy, "at": [lab.x, lab.y],
                            "reason": f"port {net} to the {side} edge of the drawing, level with its pin"})
    return out
