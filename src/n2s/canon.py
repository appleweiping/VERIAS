"""Canonical (name-free) colours and orders (WP-H, shared with WP-P / I8; I6 §4.5 "Canonical tie-breaks", I8 §4.9).

wl_colours(c, roles, iters=4): Weisfeiler-Lehman colours on the bipartite device-net graph. Node labels: device kind
plus a diode flag; net type (S supply, G ground, B body, N other; with port_dirs=True also the declared port direction).
Edge labels: pin role ('t' for the interchangeable ends of R/C/L; MOS d/s keep their roles as in the I6 prototype).
Instance names and net names never enter a colour (declared mode uses names only through the declared rail set).

canonical_order(c, roles): devices by WL colour after 3 iterations (typed rails, port directions), then kind, then hop
distance to the nearest typed port (declared interface port or rail); the instance name breaks only the remaining
ties (WL-equivalent devices, i.e. automorphic up to the colour refinement). place.canonical_order (I8 §4.12)
delegates here; it replaces the name sorts of round 2 (acceptance:
test_I8_revised_acceptance.py::test_layout_does_not_depend_on_device_line_order).

signature_hash(c, roles): name-free hash of a circuit (WL colour histogram of devices and nets), stable under renaming
and line order (I6 §4.9.1).

Contract note (WP0 skeleton test): every function raises NotImplementedError on an unsupported argument.
"""
from __future__ import annotations

import hashlib
from collections import Counter, deque


def wl_colours(c, roles=None, iters: int = 4, port_dirs: bool = False) -> dict:
    """{('D', device) | ('N', net): colour} after `iters` WL refinements."""
    if iters < 1:
        raise NotImplementedError("canon.wl_colours needs iters >= 1")
    import networkx as nx
    if roles is None:
        from .roles import infer_roles
        roles = infer_roles(c)
    G = _graph(c, roles, port_dirs)
    if G.number_of_nodes() == 0:
        return {}
    h = nx.weisfeiler_lehman_subgraph_hashes(G, edge_attr="r", node_attr="l", iterations=iters, digest_size=8)
    return {k: v[-1] for k, v in h.items()}


def stable_colours(c, roles=None, port_dirs: bool = False, max_iters: int = 64) -> dict:
    """WL colours at the first iteration where the colour partition stops refining (stable colour refinement), for
    name-free tie-breaks that 4 iterations cannot separate (devices far from an asymmetry)."""
    if max_iters < 1:
        raise NotImplementedError("canon.stable_colours needs max_iters >= 1")
    import networkx as nx
    if roles is None:
        from .roles import infer_roles
        roles = infer_roles(c)
    n_nodes = len(c.devices) + len(c.nets())
    k = max(1, min(max_iters, n_nodes))
    G = _graph(c, roles, port_dirs)
    if G.number_of_nodes() == 0:
        return {}
    h = nx.weisfeiler_lehman_subgraph_hashes(G, edge_attr="r", node_attr="l", iterations=k, digest_size=8)
    counts = [len({v[t] for v in h.values()}) for t in range(k)]
    t = next((i for i in range(k - 1) if counts[i] == counts[i + 1]), k - 1)
    return {node: v[t] for node, v in h.items()}


def _graph(c, roles, port_dirs):
    """The typed bipartite device-net graph of wl_colours."""
    import networkx as nx

    from .recognize import SYM2T, TR, _ctrl, _drn
    if roles is None:
        raise NotImplementedError("canon._graph needs a RoleMap")
    dirs = {}
    if port_dirs:
        for p in getattr(getattr(c, "interface", None), "ports", None) or []:
            dirs[p.name] = (getattr(p, "direction", None) or "x")[:3]
    G = nx.Graph()
    for d in c.devices:
        diode = d.kind in TR and _ctrl(d) == _drn(d)
        G.add_node(("D", d.name), l=d.kind + ("D" if diode else ""))
        for r, n in d.pins.items():
            if ("N", n) not in G:
                rl = roles.role(n)
                lab = "S" if rl == "supply" else "G" if rl == "ground" else "B" if rl == "body" else "N"
                if n in dirs:
                    lab += ":" + dirs[n]
                G.add_node(("N", n), l=lab)
            rr = "t" if d.kind in SYM2T else r
            e = (("D", d.name), ("N", n))
            if G.has_edge(*e):
                G.edges[e]["r"] = "".join(sorted(G.edges[e]["r"] + rr))
            else:
                G.add_edge(*e, r=rr)
    return G


def device_colours(c, roles=None, iters: int = 4, port_dirs: bool = False) -> dict:
    """{device name: WL colour} (convenience view of wl_colours)."""
    if iters < 1:
        raise NotImplementedError("canon.device_colours needs iters >= 1")
    col = wl_colours(c, roles, iters, port_dirs)
    return {k[1]: v for k, v in col.items() if k[0] == "D"}


def net_colours(c, roles=None, iters: int = 4, port_dirs: bool = False) -> dict:
    """{net: WL colour} (convenience view of wl_colours)."""
    if iters < 1:
        raise NotImplementedError("canon.net_colours needs iters >= 1")
    col = wl_colours(c, roles, iters, port_dirs)
    return {k[1]: v for k, v in col.items() if k[0] == "N"}


def canonical_order(c, roles=None) -> list:
    """Device names in canonical order (name only as the final tie-break)."""
    if not hasattr(c, "devices"):
        raise NotImplementedError("canon.canonical_order needs a Circuit")
    if not c.devices:
        return []
    if roles is None:
        from .roles import infer_roles
        roles = infer_roles(c)
    col = wl_colours(c, roles, iters=3, port_dirs=True)
    typed = {p.name for p in (getattr(getattr(c, "interface", None), "ports", None) or [])}
    typed |= {n for n, r in roles.roles.items() if r.role in ("supply", "ground")}
    dist = hop_distance(c, typed, roles)
    big = len(c.devices) + 1
    return [d.name for d in sorted(c.devices, key=lambda d: (col[("D", d.name)], d.kind, dist.get(d.name, big), d.name))]


def hop_distance(c, nets, roles=None) -> dict:
    """{device: hops to the nearest device touching one of `nets`} over non-rail, non-body nets (BFS)."""
    if nets is None:
        raise NotImplementedError("canon.hop_distance needs a net set")
    nets = set(nets)

    def blocked(n):
        return roles is not None and (roles.is_rail(n) or roles.is_body(n))
    on = {}
    for d in c.devices:
        for n in d.pins.values():
            if not blocked(n):
                on.setdefault(n, []).append(d.name)
    by = {d.name: d for d in c.devices}
    dist, q = {}, deque()
    for d in c.devices:
        if any(n in nets for n in d.pins.values()):
            dist[d.name] = 0
            q.append(d.name)
    while q:
        u = q.popleft()
        for n in by[u].pins.values():
            for v in on.get(n, ()):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
    return dist


def rank(order) -> dict:
    """{name: position} of a canonical order."""
    if isinstance(order, (str, bytes)):
        raise NotImplementedError("canon.rank needs a sequence of names")
    return {n: i for i, n in enumerate(order)}


def signature_hash(c, roles=None, iters: int = 4) -> str:
    """Name-free hash of a circuit (WL colour histogram); stable under renaming and line order."""
    if iters < 1:
        raise NotImplementedError("canon.signature_hash needs iters >= 1")
    col = wl_colours(c, roles, iters)
    hist = sorted(Counter(f"{k[0]}:{v}" for k, v in col.items()).items())
    return hashlib.sha256(repr(hist).encode()).hexdigest()[:16]


def set_signature(names, colours) -> str:
    """Name-free signature of a device set: hash of the sorted colour multiset."""
    if isinstance(names, (str, bytes)):
        raise NotImplementedError("canon.set_signature needs a collection of names")
    blob = repr(sorted(str(colours.get(n, "")) for n in names)).encode()
    return hashlib.sha256(blob).hexdigest()[:8]


__all__ = ["wl_colours", "stable_colours", "device_colours", "net_colours", "canonical_order", "hop_distance", "rank",
           "signature_hash", "set_signature"]
