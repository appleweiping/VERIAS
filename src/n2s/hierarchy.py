"""Functional hierarchy (WP-H; I6 §4.9-4.9.1; ROUND3_DECISIONS.md amendment 7: hierarchy must earn its place through
block-wise placement and per-block routing).

Ownership invariant: each device is owned by exactly one node (a stage leaf, the design/instance level for relation
devices such as a Miller capacitor bridging two stages, or an 'other' stage). Relations (compensation,
bias_distribution, feedback) never own devices; they are an overlay. Construction: instance level from .subckt
(Device.path, Circuit.hierarchy); stages = channel-connected components over non-rail, non-body nets; bias generator
merge; atomic structures; capacitors; block-size control (merge T_min = 2, canonical balanced min-cut split K_max = 16);
signal flow by multi-source BFS (feedback iff dist[dst] <= dist[src]); boundary nets.
Renaming invariance (I6 §4.9.1): node ids are canonical (role + WL signature + part index), never names.

WP0 skeleton: records and signatures.
"""
from __future__ import annotations

from dataclasses import dataclass, field

NODE_KINDS = ("design", "instance", "stage", "structure", "device")
STAGE_ROLES = ("bias", "input", "gain", "output", "other", "testbench")
RELATION_KINDS = ("compensation", "bias_distribution", "feedback")
K_MAX = 16
T_MIN = 2


@dataclass
class HNode:
    id: str                       # canonical: role + WL signature + part index (name-free)
    kind: str                     # one of NODE_KINDS
    role: str = "other"           # STAGE_ROLES, or the structure kind for kind='structure'
    devices: list = field(default_factory=list)      # devices OWNED by this node (leaf membership)
    children: list = field(default_factory=list)     # list[HNode]
    ports: dict = field(default_factory=dict)        # boundary net -> direction (in / out / bias / supply)
    margin: float = 0.0
    evidence: dict = field(default_factory=dict)
    path: tuple = ()              # instance path for kind='instance'
    part: str = ""                # '' or '1', '2', ... for split parts

    def walk(self):
        """Pre-order iterator over this node and its descendants."""
        raise NotImplementedError("WP-H: hierarchy.HNode.walk (I6 §4.9)")


@dataclass
class HRelation:
    kind: str                     # one of RELATION_KINDS; overlay, never owns devices
    devices: tuple = ()
    blocks: tuple = ()            # HNode ids
    nets: tuple = ()
    device: str | None = None     # the single device of a compensation relation (e.g. the Miller capacitor)


@dataclass
class SignalFlow:
    edges: list = field(default_factory=list)        # (src_block, dst_block, net)
    feedback: list = field(default_factory=list)     # back edges with .src_role / .dst_role


@dataclass
class Hierarchy:
    root: HNode
    relations: list = field(default_factory=list)    # list[HRelation]
    signal_flow: SignalFlow = field(default_factory=SignalFlow)

    def owner(self, dev: str) -> HNode:
        raise NotImplementedError("WP-H: hierarchy.Hierarchy.owner (I6 §4.9)")

    def leaves(self) -> list:
        raise NotImplementedError("WP-H: hierarchy.Hierarchy.leaves (I6 §4.9)")

    def boundary_nets(self, node) -> set:
        raise NotImplementedError("WP-H: hierarchy.Hierarchy.boundary_nets (I6 §4.9 step 8)")

    def walk(self):
        """Pre-order iterator over every node (tests call h.walk())."""
        raise NotImplementedError("WP-H: hierarchy.Hierarchy.walk (I6 §4.9)")


def build_hierarchy(c, st, roles=None, kmax: int = K_MAX, tmin: int = T_MIN) -> Hierarchy:
    """S9-S10 of the inference order: stages, bias merge, ownership, overlay, signal flow, block-size control."""
    raise NotImplementedError("WP-H: hierarchy.build_hierarchy (I6 §4.9)")


__all__ = ["NODE_KINDS", "STAGE_ROLES", "RELATION_KINDS", "K_MAX", "T_MIN", "HNode", "HRelation", "SignalFlow",
           "Hierarchy", "build_hierarchy"]
