"""Reference reader for designer xschem drawings (WP-I; I8 §4.7 "Reference reader"; plan §2.5 #19; evaluation freeze).

read_sch reads a .sch plus the pinned .sym files (C, N, lab_pin, lab_wire, ipin/opin/iopin, rotation and flip) into the
Schematic IR. A reference is accepted only if (1) its extracted netlist equals xschem's on topology, device class and
instance attributes W, L, nf, m/mult, and (2) its pin coordinates match xschem's own. wired_pin_share >= 0.5 is part of
the pre-registered reference quality screen (METHOD_V3 §4.4: automatic acceptance, `accept_reference`).

The implementation is in n2s/wpi/xschem_read.py (see n2s/wpi/__init__.py for why); this module is the API.
"""
from __future__ import annotations

from ..wpi.xschem_read import (accept_reference, default_sym_dirs, eval_value, parse_attrs,  # noqa: F401
                               parse_netlist_top, parse_xschem, read_sch, resolve_sym, roles_for, transform,
                               validate_reference, wired_pin_share)

__all__ = ["read_sch", "validate_reference", "wired_pin_share", "accept_reference", "parse_xschem", "parse_attrs",
           "parse_netlist_top", "transform", "resolve_sym", "default_sym_dirs", "eval_value", "roles_for"]
