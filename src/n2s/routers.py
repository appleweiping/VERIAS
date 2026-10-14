"""Router registry (WP-F; I5 §5.4.7; libavoid approved by decision U1).

Interface: ROUTERS[name](terms_by_net, blocked, bounds, reserved, cfg: config.RouterConfig) -> route.RouteResult

| name                         | definition                                                                  |
| anchor, anchor_rrr0, blind0  | route.route_all with RouterConfig (rrr0: no rip-up; blind0: no crossing cost) |
| elk_ia                       | elkjs INTERACTIVE, seeded with slots and flips; rails as ELK nodes next to their pin |
| libavoid                     | scripts/libavoid_route.js in a separate Node process (LGPL, not linked)      |
| native                       | the baseline's own drawing                                                  |
Every external drawing gets contacts.contact_audit and the certificate. Per-stage statistics: initial crossings,
crossings after each rip-up round, failed nets.

WP0 skeleton: the registry is EMPTY on purpose (see placers.py); WP-F registers working routers.
"""
from __future__ import annotations

PLANNED = ("anchor", "anchor_rrr0", "blind0", "elk_ia", "libavoid", "native")
EXTERNAL = ("elk_ia", "libavoid")

ROUTERS: dict = {}   # name -> callable(terms_by_net, blocked, bounds, reserved, cfg) -> RouteResult


def register(name: str):
    """Decorator: ROUTERS[name] = fn."""
    def deco(fn):
        ROUTERS[name] = fn
        return fn
    return deco


def libavoid(terms_by_net, blocked, bounds, reserved, cfg):
    """Orthogonal connectors with the libavoid hyperedge router (shapeBufferDistance=10, nudging on, 10 px grid)."""
    raise NotImplementedError("WP-F: routers.libavoid (I5 §5.4.7)")


def elk_ia(terms_by_net, blocked, bounds, reserved, cfg):
    """elkjs interactive layered routing seeded with the placement (adapter fix of I5 §2.4 B)."""
    raise NotImplementedError("WP-F: routers.elk_ia (I5 §5.4.7)")


__all__ = ["PLANNED", "EXTERNAL", "ROUTERS", "register", "libavoid", "elk_ia"]
