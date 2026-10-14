"""Railspec: the single source for rail drawing and rail reading (WP-C; ROUND3_PLAN.md §2.1 item 5, §2.3 railspec
table; I2 §3.5; I6 R0 body row). The verifier's resolver is the inverse of the writer function `rail_text`.

| class           | net                                              | draw.io                                         | xschem            | LTspice   |
| node0           | node 0 and parser-resolved dialect aliases       | text-less gnd glyph                             | gnd.sym           | FLAG 0    |
| global_ground   | declared global ground G != 0                    | text-less gnd + visible alias cell 'ground = G', else named glyph | ground symbol named G | FLAG G |
| ground          | other ground-class net                           | gnd glyph with name                             | lab_pin/gnd named | FLAG name |
| negsupply       | negative supply                                  | vneg glyph with name (never the ground glyph)   | lab_pin named     | FLAG name |
| global_supply   | declared global supply S                         | text-less vdd only with alias cell 'supply = S', else named | vdd.sym lab=S | FLAG S |
| supply          | other supply / inferred supply domain            | vdd glyph with name                             | vdd.sym named     | FLAG name |
| body            | bulk-only net (I6 R0)                            | body glyph with visible name; MOS 4-terminal; not a supply domain | lab_pin named | FLAG name |

A text-less ground glyph denotes node 0 (UnknownName('0') if the reference has none); a text-less supply glyph
without a declared global supply is TextlessSupplyGlyph. Aliases are parser semantics, never guessed.

WP0 skeleton: the table is data; functions raise NotImplementedError.
"""
from __future__ import annotations

from dataclasses import dataclass

RAIL_CLASSES = ("node0", "global_ground", "ground", "negsupply", "global_supply", "supply", "body")
GLYPHS = ("gnd", "vneg", "vdd", "body")


@dataclass(frozen=True)
class RailRow:
    rail_class: str
    glyph: str            # draw.io glyph role
    textless: str         # 'always' | 'with_alias_cell' | 'never'
    xschem: str
    ltspice: str


RAILSPEC = (
    RailRow("node0", "gnd", "always", "gnd.sym", "FLAG 0"),
    RailRow("global_ground", "gnd", "with_alias_cell", "ground symbol named G", "FLAG G"),
    RailRow("ground", "gnd", "never", "lab_pin/gnd.sym named", "FLAG name"),
    RailRow("negsupply", "vneg", "never", "lab_pin named", "FLAG name"),
    RailRow("global_supply", "vdd", "with_alias_cell", "vdd.sym lab=S", "FLAG S"),
    RailRow("supply", "vdd", "never", "vdd.sym named", "FLAG name"),
    RailRow("body", "body", "never", "lab_pin named", "FLAG name"),
)


def rail_class(net: str, iface) -> str | None:
    """Railspec class of `net` under a netlist.Interface (None = not a rail)."""
    raise NotImplementedError("WP-C: railspec.rail_class (I2 §3.5)")


def rail_text(net: str, iface) -> tuple:
    """Writer function: (glyph, visible_text, legend_entry | None) for a rail net (shared by realize, elk, annotate
    and the I7 writers)."""
    raise NotImplementedError("WP-C: railspec.rail_text (I2 §3.5)")


def resolve(glyph: str, text: str, iface, alias_cells: dict | None = None):
    """Reader function, inverse of rail_text: the reference net a drawn rail glyph denotes, or a verdict.Issue
    (UnknownName / TextlessSupplyGlyph / AliasConflict)."""
    raise NotImplementedError("WP-C: railspec.resolve (I2 §3.5)")


def xschem_rail(net: str, iface) -> tuple:
    """(symbol, lab) of a rail in the xschem writer (WP-E consumes)."""
    raise NotImplementedError("WP-C: railspec.xschem_rail (I2 §3.5, I7 §4.7)")


def ltspice_flag(net: str, iface) -> str:
    """LTspice FLAG text of a rail (WP-E consumes)."""
    raise NotImplementedError("WP-C: railspec.ltspice_flag (I2 §3.5)")


__all__ = ["RAIL_CLASSES", "GLYPHS", "RailRow", "RAILSPEC", "rail_class", "rail_text", "resolve", "xschem_rail",
           "ltspice_flag"]
