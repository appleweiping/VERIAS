"""Canonical (name-free) colours and orders (WP-H, shared with WP-P / I8; I6 §4.5 "Canonical tie-breaks", I8 §4.9).

wl_colours(c, roles, iters=4): Weisfeiler-Lehman colours on the bipartite device-net graph (node labels: kind, diode
flag, rail side or role; edge labels: pin role). Instance names never break a tie in recognition.
canonical_order(c, roles): devices by WL colour after 3 iterations (typed rails, port directions), then kind, then hop
distance to the nearest typed port; the instance name breaks only the remaining ties. place.canonical_order (I8 §4.12)
delegates here; it replaces the name sorts at place.py:133, 150, 229 (acceptance:
test_I8_revised_acceptance.py::test_layout_does_not_depend_on_device_line_order).

WP0 skeleton: signatures only.
"""
from __future__ import annotations


def wl_colours(c, roles=None, iters: int = 4) -> dict:
    """{('D', device) | ('N', net): colour} after `iters` WL refinements."""
    raise NotImplementedError("WP-H: canon.wl_colours (I6 §4.5)")


def canonical_order(c, roles=None) -> list:
    """Device names in canonical order (name only as the final tie-break)."""
    raise NotImplementedError("WP-H/WP-P: canon.canonical_order (I8 §4.9)")


def signature_hash(c, roles=None, iters: int = 4) -> str:
    """Name-free hash of a circuit (WL colour histogram); stable under renaming and line order."""
    raise NotImplementedError("WP-H: canon.signature_hash (I6 §4.9.1)")


__all__ = ["wl_colours", "canonical_order", "signature_hash"]
