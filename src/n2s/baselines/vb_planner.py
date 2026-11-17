"""External baseline: virtuoso-bridge-lite's deterministic schematic planner rules (MIT; re-stated, not executed).

Source: virtuoso-bridge-lite src/virtuoso_bridge/virtuoso/schematic/planner.py (SchematicPlanner, config defaults at
lines ~193-220) and skills/virtuoso/references/schematic-recreation.md ("Key rules"), commit c07f3e4.
Rules reproduced:
  * vertical layering by polarity: NMOS row 0 (bottom), other devices row 1, PMOS row 2 (top);
  * columns in deterministic sorted-name order within each row; soft-collision resolution moves a device one column;
  * differential pairs: same row, symmetric columns around center_col=1.5 with separation 1.0, left R0 / right MY.
    The planner does not infer pairs from names (ADR 0002); it receives them as explicit DifferentialPairConstraint
    metadata - here we pass the pairs our recogniser finds (generous to the baseline);
  * pins in a dedicated column left of all devices (col -1);
  * no wires: every terminal gets a stub with a net label ("Same net name = same net").
The grid spacing 1.5 (Virtuoso user units) is mapped to our pitch.
"""
from __future__ import annotations

from ..netlist import Circuit
from ..recognize import recognize
from .label_grid import build

ROW = {"nmos": 0, "pmos": 2}


def plan(c: Circuit, use_pairs: bool = True):
    st = recognize(c) if use_pairs else None
    pairs = [(a, b) for a, b, *_ in (st.diff_pairs if st else [])]
    rows = {d.name: ROW.get(d.kind, 1) for d in c.devices}
    cols: dict = {}
    orient = {d.name: (0, False) for d in c.devices}
    in_pair = set()
    for a, b in pairs:
        a, b = sorted((a, b))
        r = rows[a]
        rows[b] = r
        cols[a], cols[b] = 1.0, 2.0                      # center 1.5, separation 1.0
        orient[a], orient[b] = (0, False), (0, True)     # R0 / MY
        in_pair |= {a, b}
    taken = {(cols[n], rows[n]) for n in cols}
    for r in sorted(set(rows.values())):
        nxt = 0.0
        for n in sorted(d.name for d in c.devices if rows[d.name] == r and d.name not in in_pair):
            while (nxt, r) in taken:
                nxt += 1.0                               # deterministic +1 column (soft collision resolution)
            cols[n] = nxt
            taken.add((nxt, r))
            nxt += 1.0
    # screen coordinates: row 2 (PMOS) at the top
    slots = {n: (cols[n] + 1.0, 2 - rows[n]) for n in rows}   # +1: column -1 is the pin column
    return slots, orient


def draw(c: Circuit, use_pairs: bool = True):
    slots, orient = plan(c, use_pairs)
    return build(c, slots, orient, pitch=(160.0, 160.0), meta={"source": "baseline-vb-planner"})
