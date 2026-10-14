"""Reference reader for designer xschem drawings (WP-I; I8 §4.7 "Reference reader"; plan §2.5 #19; evaluation freeze).

read_sch reads a .sch plus the pinned .sym files (C, N, lab_pin, lab_wire, ipin/opin/iopin, rotation and flip) into the
Schematic IR. A reference is accepted only if (1) its extracted netlist equals xschem's on topology, device class and
instance attributes W, L, nf, m/mult, and (2) its pin coordinates match xschem's own. wired_pin_share >= 0.5 is part of
the pre-registered reference quality screen.

WP0 skeleton: signatures only.
"""
from __future__ import annotations


def read_sch(path: str, sym_dirs: list) -> object:
    """Schematic IR of a designer .sch file."""
    raise NotImplementedError("WP-I: eda.xschem_read.read_sch (I8 §4.7)")


def validate_reference(sch, spice_text: str, pdk: str) -> dict:
    """Two-way validation against xschem's netlist: topology/class/W,L,nf,m + pin coordinates."""
    raise NotImplementedError("WP-I: eda.xschem_read.validate_reference (I8 §4.7)")


def wired_pin_share(sch) -> float:
    """Share of device pins attached to at least one wire segment."""
    raise NotImplementedError("WP-I: eda.xschem_read.wired_pin_share (I8 §4.7)")


__all__ = ["read_sch", "validate_reference", "wired_pin_share"]
