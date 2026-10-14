"""Simulation checks with ngspice (WP-E; I7 §4.10; harness shared with I1's oracle scripts/i1_oracle.py, WP-V).

  * conformance (E2): ngspice 'listing e' and the device dump as the oracle for our flattening and parameter
    resolution (ngbehavior=hs for HSPICE decks, lt for LTspice).
  * sim_agree (E3b): source deck vs xschem-netlisted deck with identical model cards and the same testbench; by-name
    comparison of .op node voltages and device currents, .ac at 20 log points, a short .tran; rel 1e-6, abs 1e-9.
Simulating our own write_spice decks is a regression test only, never evidence.

WP0 skeleton: signatures only.
"""
from __future__ import annotations

REL_TOL = 1e-6
ABS_TOL = 1e-9


def conformance(deck: str, dialect: str = "spice", exe: str | None = None) -> dict:
    """Compare our parse/flatten of `deck` with ngspice's expanded listing and device dump."""
    raise NotImplementedError("WP-E: simcheck.conformance (I7 §4.10 E2)")


def sim_agree(src_deck: str, other_deck: str, models: str | None = None, exe: str | None = None) -> dict:
    """Simulation agreement of two decks under the same models and testbench (E3b)."""
    raise NotImplementedError("WP-E: simcheck.sim_agree (I7 §4.10 E3b)")


__all__ = ["REL_TOL", "ABS_TOL", "conformance", "sim_agree"]
