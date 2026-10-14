"""Drawing-level editor for orthogonal calibration stimuli (WP-L; I4 §4.4).

  label_net(sch, c, net)            delete the net's wires/dots; one label per pin at the C1 label position (10-px stub,
                                    as realize.py L236-237); nothing else moves
  bridge_crossings(sch, c, net, gap=12)  every wire crossing `net` is cut +-gap px around the crossing; the two cut ends
                                    get a same-name label pair; `net` keeps its geometry
  net_crossings(sch, net)           proper crossings of one net
Every output is re-read and must stay exact (graph.equivalent(c, extract(read_drawio(...)), 'strict'), later the
schema-3 'verified'), with 0 symbol overlaps, 0 wire-through-symbol and no label box intersecting a wire; otherwise the
item is rejected.

WP0 skeleton: signatures only.
"""
from __future__ import annotations


def label_net(sch, c, net: str):
    raise NotImplementedError("WP-L: stimuli.label_net (I4 §4.4)")


def bridge_crossings(sch, c, net: str, gap: int = 12):
    raise NotImplementedError("WP-L: stimuli.bridge_crossings (I4 §4.4)")


def net_crossings(sch, net: str) -> int:
    raise NotImplementedError("WP-L: stimuli.net_crossings (I4 §4.4)")


__all__ = ["label_net", "bridge_crossings", "net_crossings"]
