"""Label-everything grid drawings: the common realiser of two external placement baselines.

Both reference tools place devices on a grid and connect every terminal by name instead of drawing wires:
  * virtuoso-bridge-lite's SchematicPlanner ("No wires -- only add_net_label_to_transistor. Same net name = same
    net", skills/virtuoso/references/schematic-recreation.md) -> n2s.baselines.vb_planner;
  * analog-canvas's SPICE import shelf ("deliberately a legible starting grid, not an analog auto-layout"; it leaves
    connections unrouted, which we complete with labels) -> n2s.baselines.ac_shelf.
Here each device gets our symbol (round-2 LIB, same pin offsets as the xschem house symbols); every pin gets a short
stub along its exit direction ending in a label of its net (ground marker for ground nets, supply marker for supply
nets, port symbol for declared ports, net label otherwise). Connectivity is exact by construction (by name).
"""
from __future__ import annotations

from ..drawing import DDevice, DLabel, DPin, Drawing, DWire, transform
from ..netlist import Circuit, is_ground, is_supply
from ..symbols import LIB, subckt_symbol

STUB = 20.0


def device_symbol(dev):
    k = dev.kind
    if k in ("nmos", "pmos"):
        return LIB[f"{k}4"] if "b" in dev.pins else LIB[f"{k}3"]
    if k in ("res", "cap", "ind", "diode"):
        return LIB[f"{k}_v"]
    if k in LIB:
        return LIB[k]
    return subckt_symbol(dev.model or "X", len(dev.pins), list(dev.pins), label=f"{dev.name}:{dev.model}")


def _exit(px, py, w, h):
    """Exit direction of a pin on the symbol box edge (local coordinates)."""
    if py <= 0:
        return (0.0, -1.0)
    if py >= h:
        return (0.0, 1.0)
    if px <= 0:
        return (-1.0, 0.0)
    if px >= w:
        return (1.0, 0.0)
    return (0.0, -1.0)


def build(c: Circuit, slots: dict, orient: dict | None = None, pitch=(160.0, 140.0), meta: dict | None = None
          ) -> Drawing:
    """slots: device -> (col, row) on the grid (row 0 at the top); orient: device -> (rot, mirror)."""
    orient = orient or {}
    ports = set(c.ports or [])
    dr = Drawing(name=c.name, unit=10.0, meta=dict(meta or {}))
    for d in c.devices:
        col, row = slots[d.name]
        sym = device_symbol(d)
        rot, mirror = orient.get(d.name, (0, False))
        ox, oy = col * pitch[0], row * pitch[1]
        cx, cy = sym.w / 2.0, sym.h / 2.0
        pins = {}
        roles = list(d.pins)
        sym_roles = list(sym.pins)
        role_map = {r: r for r in roles if r in sym.pins}
        if len(role_map) < len(roles):          # generic box: pins by position
            role_map = dict(zip(roles, sym_roles))
        xs, ys = [], []
        for r, sr in role_map.items():
            lx, ly = sym.pins[sr]
            tx, ty = transform(lx - cx, ly - cy, rot, mirror)
            px, py = ox + cx + tx, oy + cy + ty
            pins[r] = DPin(r, px, py, d.pins[r])
            ex, ey = _exit(lx, ly, sym.w, sym.h)
            ex, ey = transform(ex, ey, rot, mirror)
            sx, sy = px + ex * STUB, py + ey * STUB
            dr.wires.append(DWire(d.pins[r], [(px, py), (sx, sy)]))
            net = d.pins[r]
            kind = "ground" if is_ground(net) else "power" if is_supply(net) else "port" if net in ports else "net"
            dr.labels.append(DLabel(net, sx, sy, kind, net, "inout" if kind == "port" else ""))
            xs += [px, sx]
            ys += [py, sy]
        bx0, by0 = ox + cx + min(transform(-cx, -cy, rot, mirror)[0], transform(cx, cy, rot, mirror)[0]), \
            oy + cy + min(transform(-cx, -cy, rot, mirror)[1], transform(cx, cy, rot, mirror)[1])
        bx1, by1 = ox + cx + max(transform(-cx, -cy, rot, mirror)[0], transform(cx, cy, rot, mirror)[0]), \
            oy + cy + max(transform(-cx, -cy, rot, mirror)[1], transform(cx, cy, rot, mirror)[1])
        dr.devices[d.name] = DDevice(d.name, d.kind, ox, oy, rot, mirror, pins, (bx0, by0, bx1, by1), d.model,
                                     dict(d.params), sym.name)
    from ..engine7 import ensure_ports
    # the round-2 interface completion (legacy): the baseline drawings do not move with our engine's port steps
    ensure_ports(dr, [p for p in (c.ports or []) if p], legacy=True)
    return dr
