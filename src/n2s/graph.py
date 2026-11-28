"""Connectivity graphs, exact equivalence and graph-edit-distance similarity.

A circuit is mapped to a bipartite multigraph collapsed into a simple graph:
  device node  (kind label)  --[sorted tuple of pin roles]--  net node (rail/sig label)
so diode-connected devices or bulk=source ties keep their multiplicity in the edge label.

Equivalence modes
  strict  : roles kept; MOS drain/source interchangeable ('ds'); passives orientation-free.
  nobulk  : as strict but MOS bulk pins dropped (matches Masala-CHAI-style 3-terminal reading).
"""
from __future__ import annotations

import itertools

import networkx as nx
import numpy as np
from networkx.algorithms import isomorphism as iso
from scipy.optimize import linear_sum_assignment

from .netlist import SYMMETRIC_2T, Circuit, is_ground_by_name as is_ground, is_supply_by_name as is_supply


def _role_label(kind: str, role: str) -> str:
    if kind in ("nmos", "pmos") and role in ("d", "s"):
        return "ds"
    if kind in SYMMETRIC_2T:
        return "t"
    return role


def net_class(net: str) -> str:
    if is_ground(net):
        return "gnd"
    if is_supply(net):
        return "vdd"
    return "sig"


def circuit_graph(c: Circuit, mode: str = "strict") -> nx.Graph:
    g = nx.Graph()
    for d in c.devices:
        dn = ("D", d.name)
        kind = d.kind if d.kind != "subckt" else f"sub:{d.model.lower()}"
        g.add_node(dn, label=kind, bip=0)
        for role, net in d.pins.items():
            if mode == "nobulk" and d.kind in ("nmos", "pmos") and role == "b":
                continue
            nn = ("N", net)
            if nn not in g:
                g.add_node(nn, label=net_class(net), bip=1)
            lab = _role_label(d.kind, role)
            if g.has_edge(dn, nn):
                g[dn][nn]["roles"] = tuple(sorted(g[dn][nn]["roles"] + (lab,)))
            else:
                g.add_edge(dn, nn, roles=(lab,))
    # drop isolated net nodes (e.g. bulk-only nets in nobulk mode)
    g.remove_nodes_from([n for n in list(g.nodes) if n[0] == "N" and g.degree(n) == 0])
    return g


def _prep_iso_graph(g: nx.Graph) -> nx.Graph:
    h = nx.Graph()
    for n, d in g.nodes(data=True):
        h.add_node(n, col=d["label"], name=n[1])
    for u, v, d in g.edges(data=True):
        h.add_edge(u, v, lab=d["roles"])
    return h


def equivalent(a: Circuit, b: Circuit, mode: str = "strict") -> bool:
    if mode == "strict" and len(a.devices) == len(b.devices):
        from . import verify as V
        a_sh = a if not a.subckts else Circuit(name=a.name, devices=a.devices, ports=a.ports)
        b_sh = b if not b.subckts else Circuit(name=b.name, devices=b.devices, ports=b.ports)
        if V.compare_named(a_sh, b_sh, params=False).ok:
            return True
    ga, gb = circuit_graph(a, mode), circuit_graph(b, mode)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return False
    from .verify import _iso_graphs
    ok, _mp, _vis, _why, _over = _iso_graphs(_prep_iso_graph(ga), _prep_iso_graph(gb), budget=250_000)
    return bool(ok)


# ----------------------------------------------------------------------------- GED
def _node_cost_matrix(ga: nx.Graph, gb: nx.Graph):
    """Riesen & Bunke (2009) bipartite GED approximation: node substitution cost includes
    an optimal assignment of the incident edge labels (local structure)."""
    na, nb = list(ga.nodes), list(gb.nodes)
    n, m = len(na), len(nb)
    BIG = 1e6
    cost = np.full((n + m, n + m), BIG)

    def edge_labels(g, v):
        return [g[v][u]["roles"] for u in g[v]]

    ea = [edge_labels(ga, v) for v in na]
    eb = [edge_labels(gb, v) for v in nb]
    for i, v in enumerate(na):
        for j, u in enumerate(nb):
            c = 0.0 if ga.nodes[v]["label"] == gb.nodes[u]["label"] else 1.0
            if ga.nodes[v]["bip"] != gb.nodes[u]["bip"]:
                c = BIG
            else:
                la, lb = ea[i], eb[j]
                # edge assignment: substitution 1 if labels differ, ins/del 1 (each edge counted half: shared by 2 nodes)
                k = max(len(la), len(lb))
                if k:
                    sub = np.ones((len(la) + len(lb), len(la) + len(lb)))
                    for p, x in enumerate(la):
                        for q, y in enumerate(lb):
                            sub[p, q] = 0.0 if x == y else 1.0
                    for p in range(len(la)):
                        for q in range(len(lb), len(la) + len(lb)):
                            sub[p, q] = 1.0 if q - len(lb) == p else BIG
                    for q in range(len(lb)):
                        for p in range(len(la), len(la) + len(lb)):
                            sub[p, q] = 1.0 if p - len(la) == q else BIG
                    sub[len(la):, len(lb):] = 0.0
                    r, s = linear_sum_assignment(sub)
                    c += 0.5 * sub[r, s].sum()
            cost[i, j] = c
    for i in range(n):
        cost[i, m + i] = 1.0 + 0.5 * len(ea[i])     # delete node + its edges
    for j in range(m):
        cost[n + j, j] = 1.0 + 0.5 * len(eb[j])     # insert node + its edges
    cost[n:, m:] = 0.0
    return cost, na, nb


def ged_upper_bound(ga: nx.Graph, gb: nx.Graph) -> float:
    """Upper bound on GED: take the node mapping from the bipartite assignment and count
    the exact edit cost induced by that mapping."""
    cost, na, nb = _node_cost_matrix(ga, gb)
    r, s = linear_sum_assignment(cost)
    n, m = len(na), len(nb)
    mapping = {}
    total = 0.0
    for i, j in zip(r, s):
        if i < n and j < m:
            mapping[na[i]] = nb[j]
            if ga.nodes[na[i]]["label"] != gb.nodes[nb[j]]["label"]:
                total += 1
        elif i < n:
            total += 1                                  # node deletion
        elif j < m:
            total += 1                                  # node insertion
    # induced edge costs
    for u, v, dat in ga.edges(data=True):
        mu, mv = mapping.get(u), mapping.get(v)
        if mu is not None and mv is not None and gb.has_edge(mu, mv):
            if gb[mu][mv]["roles"] != dat["roles"]:
                total += 1
        else:
            total += 1
    inv = {b: a for a, b in mapping.items()}
    for u, v in gb.edges():
        mu, mv = inv.get(u), inv.get(v)
        if mu is None or mv is None or not ga.has_edge(mu, mv):
            total += 1
    return total


def ged_similarity(a: Circuit, b: Circuit, mode: str = "strict") -> float:
    """Masala-CHAI Eq. (1): S = (1 - GED/GED_max) * 100, GED_max = |V1|+|E1|+|V2|+|E2|.
    Returns 100 for isomorphic circuits; otherwise uses the bipartite upper bound
    (so the reported similarity is a lower bound on the true similarity)."""
    ga, gb = circuit_graph(a, mode), circuit_graph(b, mode)
    gmax = ga.number_of_nodes() + ga.number_of_edges() + gb.number_of_nodes() + gb.number_of_edges()
    if gmax == 0:
        return 100.0
    if equivalent(a, b, mode):
        return 100.0
    return max(0.0, (1.0 - ged_upper_bound(ga, gb) / gmax) * 100.0)


def connection_f1(a: Circuit, b: Circuit, mode: str = "strict") -> float:
    """Pin-level F1 after the bipartite node mapping: fraction of (device,role-label,net) incidences preserved."""
    ga, gb = circuit_graph(a, mode), circuit_graph(b, mode)
    cost, na, nb = _node_cost_matrix(ga, gb)
    r, s = linear_sum_assignment(cost)
    n, m = len(na), len(nb)
    mapping = {na[i]: nb[j] for i, j in zip(r, s) if i < n and j < m}
    hit = 0
    for u, v, dat in ga.edges(data=True):
        mu, mv = mapping.get(u), mapping.get(v)
        if mu is not None and mv is not None and gb.has_edge(mu, mv) and gb[mu][mv]["roles"] == dat["roles"]:
            hit += 1
    p = hit / max(1, gb.number_of_edges())
    rcl = hit / max(1, ga.number_of_edges())
    return 0.0 if hit == 0 else 2 * p * rcl / (p + rcl)


def iso_net_mapping(orig: Circuit, ext: Circuit, mode: str = "strict"):
    """If ext is isomorphic to orig, return {ext_net: orig_net}; else None."""
    ga, gb = circuit_graph(orig, mode), circuit_graph(ext, mode)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return None
    from .verify import _iso_graphs
    ok, mp, _vis, _why, _over = _iso_graphs(_prep_iso_graph(gb), _prep_iso_graph(ga), budget=2_000_000)
    if ok is True and mp is not None:
        return dict(mp.get("nets", {}))
    if ok is False:
        return None
    gm = iso.GraphMatcher(gb, ga, node_match=lambda x, y: x["label"] == y["label"],
                          edge_match=lambda x, y: x["roles"] == y["roles"])
    if not gm.is_isomorphic():
        return None
    return {k[1]: v[1] for k, v in gm.mapping.items() if k[0] == "N"}
