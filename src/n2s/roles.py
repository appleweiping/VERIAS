"""Net roles and rail inference (WP-H; I6 §4.2-4.3, §4.8; ROUND3_PLAN.md §2.1 item 6 "Roles are explicit").

A RoleMap (mode 'declared' | 'name_free' | 'gold') is passed as an argument everywhere that today calls
netlist.is_supply / is_ground (recognize, place.analyze_devices / symmetry_groups / _place_single / place,
realize.choose_symbol / _place_rail, route, metrics / pipeline.evaluate, hierarchy.build_hierarchy); there is no
ambient context variable (netlist.rail_context becomes a shim that builds a RoleMap).

Fixed inference order (I6 §4.2): S1 declare -> S2 rails R0 (body), R1, R2 (only with parsed pure-DC values), R3 ->
... -> S8 control-net roles. Declared rails are never removed by topology; inferred supplies keep their name and become
separate supply domains; body nets are drawn as named nets (railspec 'body').

Naming note: I6 §4.2 calls the declaration record `RailDecl`; it is `DeclaredRails` here because netlist.RailDecl
(ROUND3_PLAN.md §2.2) is the per-net interface record.

WP0 skeleton: records and signatures.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

NET_ROLES = ("supply", "ground", "body", "bias", "signal_in", "control_in", "signal_out", "internal")
RULES = ("declared", "R0", "R1", "R2", "R3", "S8", "S10", "gold")
MODES = ("declared", "name_free", "gold")


@dataclass(frozen=True)
class NetRole:
    net: str
    role: str                     # one of NET_ROLES
    rule: str                     # one of RULES
    margin: float = float("inf")  # evidence margin (uncalibrated); inf for declared
    confidence: float = 1.0       # logistic(margin) until calibrated (RoleMap.calibrated says which)
    alternatives: tuple = ()      # (role, reason) pairs
    domain: str | None = None     # supply domain (I2), e.g. 'VIN1'


@dataclass(frozen=True)
class RoleMap:
    mode: str                                         # one of MODES
    roles: Mapping = field(default_factory=dict)      # net -> NetRole
    calibrated: bool = False

    def role(self, n: str) -> str | None:
        raise NotImplementedError("WP-H: roles.RoleMap.role (I6 §4.2)")

    def is_supply(self, n: str) -> bool:
        raise NotImplementedError("WP-H: roles.RoleMap.is_supply (I6 §4.2)")

    def is_ground(self, n: str) -> bool:
        raise NotImplementedError("WP-H: roles.RoleMap.is_ground (I6 §4.2)")

    def is_rail(self, n: str) -> bool:
        raise NotImplementedError("WP-H: roles.RoleMap.is_rail (I6 §4.2)")

    def is_body(self, n: str) -> bool:
        raise NotImplementedError("WP-H: roles.RoleMap.is_body (I6 §4.2)")

    def key(self) -> str:
        """Stable hash for caches and result rows."""
        raise NotImplementedError("WP-H: roles.RoleMap.key (I6 §4.2)")


@dataclass(frozen=True)
class DeclaredRails:
    """S1 output (I6 §4.2 'RailDecl'): declared ground / supply nets with their logged source."""
    ground: frozenset = frozenset()
    supply: frozenset = frozenset()
    source: Mapping = field(default_factory=dict)     # net -> 'node0' | 'global' | 'i2_spec' | 'name_list'


def declare(c, mode: str = "declared", i2_spec=None) -> DeclaredRails:
    """S1: node 0, .global nets, the I2 port-binding spec's domains and (declared mode) the rail name lists."""
    raise NotImplementedError("WP-H: roles.declare (I6 §4.2 S1)")


def infer_roles(c, decl: DeclaredRails | None = None, mode: str = "declared") -> RoleMap:
    """S1-S2: rail part of the RoleMap (R0 body, R1, R2 gated on parsed DC values, R3) plus ambiguity records."""
    raise NotImplementedError("WP-H: roles.infer_roles (I6 §4.3)")


def control_roles(c, st, rm: RoleMap) -> RoleMap:
    """S8: signal_in / bias / control_in roles of undriven nets from the accepted structures."""
    raise NotImplementedError("WP-H: roles.control_roles (I6 §4.8)")


def from_rail_context(supply=(), ground=(), c=None) -> RoleMap:
    """Shim for the deprecated netlist.rail_context: a RoleMap with the given rails declared."""
    raise NotImplementedError("WP-H: roles.from_rail_context (I6 §4.2 explicit passing)")


__all__ = ["NET_ROLES", "RULES", "MODES", "NetRole", "RoleMap", "DeclaredRails", "declare", "infer_roles",
           "control_roles", "from_rail_context"]
