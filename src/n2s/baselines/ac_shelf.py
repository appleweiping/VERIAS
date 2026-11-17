"""External baseline: analog-canvas's SPICE-import layout ("shelf"), re-stated from its documentation, not executed.

Source: analog-canvas packages/spice/src/importer.ts (~lines 733-866; documented in the round-7 reference study),
commit ab2b0ea: "deliberately a legible starting grid, not an analog auto-layout". Rules reproduced:
  * devices in netlist (source) order, row-major, rotation 0, no mirror;
  * columns = min(8, max(1, ceil(sqrt(n)))), rows = ceil(n / columns); pitch 180 x 140 canvas units;
  * the importer draws no wires (connections stay unrouted guides); to obtain a complete schematic we connect every
    terminal by a net label on a short stub (same convention as the label-everything planner).
"""
from __future__ import annotations

import math

from ..netlist import Circuit
from .label_grid import build


def draw(c: Circuit):
    n = len(c.devices)
    cols = min(8, max(1, math.ceil(math.sqrt(n))))
    slots = {d.name: (i % cols, i // cols) for i, d in enumerate(c.devices)}
    return build(c, slots, {}, pitch=(180.0, 140.0), meta={"source": "baseline-ac-shelf"})
