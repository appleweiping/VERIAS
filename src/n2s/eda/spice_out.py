"""SPICE writer (WP-E; I7 §4.5 "Emission"). Property: parse(write_spice(c)) == c, attribute-exact and with
identical names (randomized round trip over the grammar table). Circuit.to_spice() becomes an alias of write_spice;
the round-2 prompt text stays available, byte-identical, as netlist.topology_view (WP-A).

Order of emission: title, *n2s: pragmas (name map, source sha256), .global, .option (applied), .temp, .param (raw),
.model (raw); .subckt definitions (black boxes; kept hierarchy when hierarchical); devices with original
letter/prefix, nodes, model, raw parameters, area, references, K, B expressions; kept-verbatim testbench lines in
their original order; .end.

WP0 skeleton: signature only.
"""
from __future__ import annotations


def write_spice(c, dialect: str | None = None, hierarchical: bool = True) -> str:
    """Deck text of a circuit in `dialect` (default c.dialect)."""
    raise NotImplementedError("WP-E: eda.spice_out.write_spice (I7 §4.5)")


__all__ = ["write_spice"]
