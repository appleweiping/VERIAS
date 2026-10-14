"""LTspice .asc reader and writer (WP-E; I7 §4.8, §4.12; I1 §4.12 datasets).

read_asc keeps a ledger at the .asc line level, reads SYMATTR Value/Value2/SpiceLine/SpiceModel, K and other TEXT '!'
directives (parsed by the SPICE front end with dialect='ltspice', title=False), IOPIN port directions, and rejects
unsupported symbols by name (instead of meta['unsupported'], baselines/weave.py:112). GUARD to keep:
tests/round3/test_I7_identity_and_names.py::test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader.
write_asc uses our own pin table (Weave's symbols.json has no licence).

WP0 skeleton: signatures only.
"""
from __future__ import annotations


def read_asc(text: str, name: str = "asc") -> tuple:
    """(Circuit, Schematic) of an LTspice .asc text (the Schematic is the human reference drawing)."""
    raise NotImplementedError("WP-E: eda.ltspice.read_asc (I7 §4.8)")


def write_asc(sch, c) -> str:
    """.asc text of a realized schematic (full fix, I7 §4.12)."""
    raise NotImplementedError("WP-E: eda.ltspice.write_asc (I7 §4.12)")


__all__ = ["read_asc", "write_asc"]
