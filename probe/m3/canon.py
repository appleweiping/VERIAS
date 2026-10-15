"""Canonical (name-free) colours and orders.  Port target: `n2s/canon.py` (WP-H) and I8 §4.9 `canonical_order`.

PORT 1 of METHOD_V3 §6.1 (`canonical_order`):
  devices are ordered by WL colour after 3 iterations on the bipartite device-net graph (typed rails, port
  directions), then by kind, then by hop distance to the nearest typed port; the instance name breaks only the
  remaining ties (I8 §4.9). Everything in the probe engine that iterates devices for a model or a tie-break iterates
  in this order, so a drawing does not depend on the device line order of the netlist (C-raw shuffles it).
"""
from __future__ import annotations

import hashlib
from collections import deque

import networkx as nx

TWO_TERMINAL_SYMMETRIC = ("res", "cap", "ind")


def _ctrl(d):
    return d.pins.get("g") if d.kind in ("nmos", "pmos") else d.pins.get("b") if d.kind in ("npn", "pnp") else None


def _drn(d):
    return d.pins.get("d") if d.kind in ("nmos", "pmos") else d.pins.get("c") if d.kind in ("npn", "pnp") else None


def wl_graph(c, supply=(), ground=(), port_dirs=None):
    """Typed bipartite graph: device nodes labelled kind (+'D' for diode-connected transistors), net nodes labelled
    S / G (rails) or N, plus the declared port direction when given; edges labelled by pin role ('t' for the two
    pins of symmetric two-terminal elements)."""
    supply, ground = set(supply), set(ground)
    port_dirs = port_dirs or {}
    G = nx.Graph()
    for d in c.devices:
        diode = _ctrl(d) is not None and _ctrl(d) == _drn(d)
        G.add_node(("d", d.name), l=d.kind + ("D" if diode else ""))
        for r, n in d.pins.items():
            if ("n", n) not in G:
                lab = "S" if n in supply else "G" if n in ground else "N"
                if n in port_dirs:
                    lab += ":" + str(port_dirs[n])
                G.add_node(("n", n), l=lab)
            rr = "t" if d.kind in TWO_TERMINAL_SYMMETRIC else r
            e = (("d", d.name), ("n", n))
            if G.has_edge(*e):
                G.edges[e]["r"] = "".join(sorted(G.edges[e]["r"] + rr))
            else:
                G.add_edge(*e, r=rr)
    return G


def wl_colours(c, supply=(), ground=(), port_dirs=None, iters: int = 3) -> dict:
    """{('d', device) | ('n', net): colour} after `iters` WL refinements (networkx subgraph hashes, digest 8)."""
    G = wl_graph(c, supply, ground, port_dirs)
    if G.number_of_nodes() == 0:
        return {}
    h = nx.weisfeiler_lehman_subgraph_hashes(G, edge_attr="r", node_attr="l", iterations=iters, digest_size=8)
    return {k: v[-1] for k, v in h.items()}


def _port_hops(c, port_dirs, supply, ground):
    """Hop distance (device-net-device) from every device to the nearest typed port net; inf when there is none."""
    rails = set(supply) | set(ground)
    starts = [n for n in (port_dirs or {}) if n not in rails]
    if not starts:
        return {d.name: float("inf") for d in c.devices}
    net_devs = {}
    for d in c.devices:
        for n in d.pins.values():
            if n not in rails:
                net_devs.setdefault(n, []).append(d.name)
    by = {d.name: d for d in c.devices}
    dist = {}
    q = deque()
    for n in sorted(starts):
        for dn in net_devs.get(n, []):
            if dn not in dist:
                dist[dn] = 0
                q.append(dn)
    while q:
        u = q.popleft()
        for n in by[u].pins.values():
            if n in rails:
                continue
            for v in net_devs.get(n, []):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
    return {d.name: dist.get(d.name, float("inf")) for d in c.devices}


def canonical_order(c, supply=(), ground=(), port_dirs=None) -> list:
    """Device names in canonical order: (WL colour after 3 iterations, kind, hop distance to the nearest typed port,
    name). The name is only the final tie-break between WL-equivalent devices."""
    col = wl_colours(c, supply, ground, port_dirs, iters=3)
    hops = _port_hops(c, port_dirs, supply, ground)
    return [d.name for d in sorted(c.devices, key=lambda d: (col.get(("d", d.name), ""), d.kind, hops[d.name], d.name))]


def canonical_rank(c, supply=(), ground=(), port_dirs=None) -> dict:
    return {n: i for i, n in enumerate(canonical_order(c, supply, ground, port_dirs))}


def signature_hash(c, supply=(), ground=(), iters: int = 4) -> str:
    """Name-free hash of a circuit (sorted WL colour multiset); stable under renaming and line order."""
    col = wl_colours(c, supply, ground, None, iters=iters)
    return hashlib.sha256(",".join(sorted(col.values())).encode()).hexdigest()[:16]


__all__ = ["wl_graph", "wl_colours", "canonical_order", "canonical_rank", "signature_hash"]
