"""Connectivity graphs, exact equivalence, the round-3 verification engine and graph-edit-distance similarity.

Round 2 (kept bit-for-bit: regression gates R-1 / R-3, profile 'r2')
  A circuit is mapped to a bipartite multigraph collapsed into a simple graph:
    device node  (kind label)  --[sorted tuple of pin roles]--  net node (rail/sig label)
  so diode-connected devices or bulk=source ties keep their multiplicity in the edge label.
    strict : roles kept; MOS drain/source interchangeable ('ds'); passives orientation-free.
    nobulk : as strict but MOS bulk pins dropped (matches Masala-CHAI-style 3-terminal reading).
  `ged_similarity` and `connection_f1` stay topology metrics in every mode (I1 §3.4).

Round 3 (WP-B part 2, VER-G; ROUND3_PLAN.md §2.4 parts T/A/R, §2.5 #13; I1 §4.5; I2 §3.8, §4.8; I6 §4.12; I7 §4.4)
  Graph modes (`circuit_graph`):
    'topo' / 'topo_nobulk'  the round-2 graphs above, unchanged ('strict' / 'nobulk' are the same graphs).
    'full' / 'full_nobulk'  attributed graph: device node = name + `semantics.signature` (kind, model, canonical
                            parameters), net node = its anchor ('net:<visible name>') or 'net' (free), edge =
                            (sorted roles, pin-attached records); MOS d/s and R/C/L ends are interchangeable unless
                            `semantics.oriented` (K member, ic=, branch-current reference); typed relations are
                            PSEUDO-NET nodes so the graph stays bipartite: 'ctrl:<V>' joined to the F/H (role 'ctrl') /
                            B/E/G (role 'isense') and to the V source (role 'sense'); 'kref:<L>' joined to the K (role
                            'k') and to the inductor (role 'coupled'); B/E/G V(n) is an edge to the net (role 'vnode').
  Engine (`correspond`, name-pinned):
    1. device bijection by canonical instance name (or a WP-C `Binding`): DeviceUnknown/Missing/Duplicate/Unnamed/
       KindMismatch;
    2. cheap invariants (label and degree multisets, per-device incidence labels) -> a decided False;
    3. fast path: forced bindings (anchors, pseudo-nets, unique incidence labels) propagated to a fixpoint, an unforced
       symmetric pair takes the straight orientation; the witness is CHECKED in O(pins). A contradiction among forced
       bindings is a proof (False); one after an unforced choice hands over to VF2;
    4. name-pinned VF2 (device labels carry the instance name) decides the rest; solutions are enumerated up to
       `orbit_cap` (the orbit, I2 §3.8; canonical first element = `mapping`); a timeout gives `undecided`.
  `verify(ref, drawn, policy, binding) -> verdict.Verdict`: the bound level (T and B: attrs off) and, on top of it,
  the attribute level (A and R inside the labels, C1/C2 cards and expression provenance from `semantics`), plus the
  schema-3 attribute counters. `binding.verify_file` (WP-C) adds file typing, rails, completeness and hidden checks.
  `topo_match` / `topo_equivalent`: WL-pruned anonymous VF2 on the round-2 graphs (identical verdicts: every
  isomorphism preserves the jointly computed Weisfeiler-Lehman colours), one shared mapping per call, timeout -> None.
  `equivalent(a, b, mode, binding)` (I2 §4.8): 'topo' | 'topo_nobulk' round 2 (WL-pruned); 'bound' | 'bound_nobulk'
  T and B; 'strict' (= 'attr') | 'nobulk' (= 'attr_nobulk') every applicable check. With binding=None two netlists
  are anchored by `interface_names`: devices by canonical name, the union of both interfaces (declared ports, else
  ports inferred by recognize.classify_port; rails, node 0, .global, parser aliases) by name, internal nets free.
  Attributes, relations and cards are compared when BOTH circuits carry any (a circuit without values, e.g. a round-2
  extraction or an AnalogGenie netlist, is compared at the bound level; `verify` is stricter: a reference with
  attributes against a drawing without them gives exact_attr False).

Round-2 call sites (transitional, LEGACY_CALLERS): `equivalent(..., 'strict'|'nobulk')` and `iso_net_mapping` called
  from the round-2 modules that still use them (pipeline, agent, baselines.annotate, evals and the round-2 scripts)
  keep their round-2 anonymous semantics, so profile 'r2' stays bit-identical while those owners migrate to explicit
  modes (I2 §4.9 caller audit). Round-3 code names its mode explicitly ('attr', 'bound', 'topo', `verify`,
  `topo_match`), which is never routed to the round-2 path.
"""
from __future__ import annotations

import itertools  # noqa: F401  (round-2 import kept)
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field

import networkx as nx
import numpy as np
from networkx.algorithms import isomorphism as iso
from scipy.optimize import linear_sum_assignment

from .netlist import SYMMETRIC_2T, Circuit, is_ground_by_name as is_ground, is_supply_by_name as is_supply
from .spice.numbers import CASE_SENSITIVE as _CASE_SENSITIVE


# =============================================================================================== round 2 (unchanged)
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


def _topo_graph(c: Circuit, mode: str = "strict") -> nx.Graph:
    """The round-2 `circuit_graph` (strict / nobulk), unchanged."""
    from .railspec import implicit_pin
    g = nx.Graph()
    iface = getattr(c, "interface", None)
    for d in c.devices:
        dn = ("D", d.name)
        kind = d.kind if d.kind != "subckt" else f"sub:{d.model.lower()}"
        g.add_node(dn, label=kind, bip=0)
        for role, net in d.pins.items():
            if mode == "nobulk" and d.kind in ("nmos", "pmos") and role == "b":
                continue
            if implicit_pin(d, role, iface):      # round 6b: a BJT substrate on node 0 is the SPICE default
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


def circuit_graph(c: Circuit, mode: str = "strict", named: bool = True) -> nx.Graph:
    """'strict' | 'nobulk' | 'topo' | 'topo_nobulk': the round-2 graph (unchanged). 'full' | 'full_nobulk': the
    attributed round-3 graph (I1 §4.5) with pseudo-net nodes ('C', 'ctrl:<V>'), ('C', 'kref:<L>'); net nodes are
    anchored by this circuit's `interface_names`; `named=False` drops instance names from the device labels."""
    if mode in ("full", "full_nobulk"):
        dia = _dialect_of(c) or "spice"
        anchors = interface_names(c, dia)

        def lab(n):
            k = canon_name(n, dia)
            return "net:" + k if k in anchors else "net"
        side = _build_side(c, key_of=lambda d: d.name, net_label=lab, bulk=(mode == "full"), attrs=True, named=named,
                           dialect=dia)
        return _side_graph(side, roles_attr=True)
    return _topo_graph(c, "nobulk" if mode in ("nobulk", "topo_nobulk") else "strict")


def _r2_equivalent(a: Circuit, b: Circuit, mode: str = "strict") -> bool:
    """The round-2 `equivalent` (anonymous kind+role VF2), unchanged."""
    ga, gb = circuit_graph(a, mode), circuit_graph(b, mode)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return False
    gm = iso.GraphMatcher(ga, gb,
                          node_match=lambda x, y: x["label"] == y["label"],
                          edge_match=lambda x, y: x["roles"] == y["roles"])
    return gm.is_isomorphic()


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
    (so the reported similarity is a lower bound on the true similarity). Topology-only in every mode (I1 §3.4)."""
    ga, gb = circuit_graph(a, mode), circuit_graph(b, mode)
    gmax = ga.number_of_nodes() + ga.number_of_edges() + gb.number_of_nodes() + gb.number_of_edges()
    if gmax == 0:
        return 100.0
    if _r2_equivalent(a, b, mode):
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


def _r2_iso_net_mapping(orig: Circuit, ext: Circuit, mode: str = "strict"):
    """The round-2 `iso_net_mapping` (anonymous VF2 mapping {ext_net: orig_net}), unchanged."""
    ga, gb = circuit_graph(orig, mode), circuit_graph(ext, mode)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return None
    gm = iso.GraphMatcher(gb, ga, node_match=lambda x, y: x["label"] == y["label"],
                          edge_match=lambda x, y: x["roles"] == y["roles"])
    if not gm.is_isomorphic():
        return None
    return {k[1]: v[1] for k, v in gm.mapping.items() if k[0] == "N"}


# =============================================================================================== round-2 call sites
# Modules whose `equivalent(..., 'strict'|'nobulk')` / `iso_net_mapping` calls are round-2 code paths (I2 §4.9 caller
# audit). They keep the anonymous semantics until their owners switch to explicit modes; then they leave this set
# (request to VER-G). '__main__' covers the round-2 scripts run directly (run_bench, rescore, analyze_v2, tests/debug_*).
LEGACY_CALLERS = frozenset({
    "n2s.pipeline", "n2s.agent", "n2s.baselines.annotate", "n2s.evals",
    "__main__", "run_bench", "rescore", "analyze_v2", "scripts.run_bench", "scripts.rescore", "scripts.analyze_v2",
})


def _legacy_caller(depth: int = 2) -> bool:
    """True iff the function `depth - 1` frames up was called from a LEGACY_CALLERS module."""
    try:
        return sys._getframe(depth).f_globals.get("__name__") in LEGACY_CALLERS
    except ValueError:
        return False


# =============================================================================================== round 3: names
_MOS = frozenset({"nmos", "pmos"})
_PORT_CLASSES = ("in", "out", "bias", "clk")
TOPO_MODES = {"strict": "strict", "nobulk": "nobulk", "topo": "strict", "topo_nobulk": "nobulk"}
# equivalent() modes -> (bulk, attrs)
_EQ_MODES = {"bound": (True, False), "bound_nobulk": (False, False), "strict": (True, True), "attr": (True, True),
             "nobulk": (False, True), "attr_nobulk": (False, True)}
# round-2 parser output: a primitive whose model token is a Spectre master came from Spectre instance syntax
# (`R1 (a 0) resistor r=1M`); WP-A records Device.dialect per statement, this only covers dialect=None devices
_SPECTRE_MASTERS = {"res": ("resistor",), "cap": ("capacitor",), "ind": ("inductor",), "vsrc": ("vsource",),
                    "isrc": ("isource",), "vcvs": ("vcvs",), "vccs": ("vccs",), "cccs": ("cccs",), "ccvs": ("ccvs",)}


def _sem():
    from . import semantics
    return semantics


def canon_name(name, dialect: str | None = "spice") -> str:
    """Comparison key of an instance or net name: case-folded unless the dialect is case-sensitive (I2 §3.3)."""
    s = str(name).strip()
    return s if dialect in _CASE_SENSITIVE else s.lower()


def _dialect_of(c) -> str | None:
    """The circuit's dialect, or None when unknown (round-2 parser / extraction)."""
    return getattr(c, "dialect", None) or None


def _cmp_dialect(ref, drawn) -> str:
    """Dialect of a name comparison: the reference's (I2 §3.3); case-sensitive only if every known side is."""
    da, db = _dialect_of(ref), _dialect_of(drawn)
    known = [d for d in (da, db) if d]
    if not known:
        return "spice"
    if all(d in _CASE_SENSITIVE for d in known):
        return known[0]
    return "spice"


def value_dialect(dev) -> str | None:
    """Dialect for reading a device's values: Device.dialect; for round-2-parsed devices (dialect None) 'spectre' when
    the model token is a Spectre primitive master (only Spectre instance syntax produces it), else None (= SPICE)."""
    d = getattr(dev, "dialect", None)
    if d:
        return d
    m = str(getattr(dev, "model", "") or "").strip().lower()
    if m and m in _SPECTRE_MASTERS.get(getattr(dev, "kind", ""), ()):
        return "spectre"
    return None


def _kind_key(dev, dialect) -> str:
    """Kind at the bound level (I2 DeviceKindMismatch): semantics.kind_label, plus the cell for subcircuit instances."""
    k = _sem().kind_label(dev)
    if dev.kind in ("subckt", "blackbox"):
        return f"{k}:{canon_name(str(getattr(dev, 'model', '') or ''), dialect)}"
    return k


def interface_names(c, dialect: str | None = "spice") -> frozenset:
    """Canonical net names one netlist binds by name (one side of I2 §4.8 `Binding.interface`): the declared ports
    (Interface.ports, else the round-2 Circuit.ports of a .subckt top), else the ports inferred by
    recognize.classify_port (in/out/bias/clk; hier and generated nets excluded); every rail (Interface.rails, node 0,
    .global nets, the ground/supply name classes); parser aliases and alias declarations."""
    dia = dialect or "spice"
    nets = list(c.nets())
    iface = getattr(c, "interface", None)
    origin = getattr(c, "net_origin", None) or {}
    out = set()
    declared = [p.name if hasattr(p, "name") else str(p) for p in (getattr(iface, "ports", None) or [])]
    declared = declared or [str(p) for p in (getattr(c, "ports", None) or [])]
    if declared:
        out.update(canon_name(p, dia) for p in declared)
    else:
        from .recognize import classify_port
        out.update(canon_name(n, dia) for n in nets
                   if origin.get(n) not in ("hier", "generated") and classify_port(n) in _PORT_CLASSES)
    for n in nets:
        if n == "0" or is_ground(n) or is_supply(n):
            out.add(canon_name(n, dia))
    if iface is not None:
        out.update(canon_name(n, dia) for n in (getattr(iface, "rails", None) or {}))
        for k, v in (getattr(iface, "aliases", None) or {}).items():
            out.update((canon_name(k, dia), canon_name(v, dia)))
        for a in (getattr(iface, "ground_alias", None), getattr(iface, "supply_alias", None)):
            if a:
                out.add(canon_name(a, dia))
    out.update(canon_name(g, dia) for g in (getattr(c, "globals", None) or ()))
    return frozenset(out)


def interface_binding(a, b, dialect: str | None = None) -> dict:
    """The default binding of two netlists (I2 §4.8): {'devices': {} (= by canonical name), 'nets': {b net: canonical
    anchored name}, 'ref_names': anchored canonical names on the `a` side}. Symmetric: a name of either interface is
    anchored on both sides."""
    dia = dialect or _cmp_dialect(a, b)
    names = interface_names(a, dia) | interface_names(b, dia)
    return {"devices": {}, "nets": {n: canon_name(n, dia) for n in b.nets() if canon_name(n, dia) in names},
            "ref_names": names}


def carries_attributes(c) -> bool:
    """True iff the circuit carries anything beyond topology: a model or parameter item, a typed reference, a C1
    card or a C2 line (the I1 N/A rule, plus testbench text)."""
    return _carries(_summary(c))


# =============================================================================================== round 3: graphs
@dataclass
class _Side:
    """One side of a comparison: labelled device nodes, net / pseudo-net nodes and device adjacency."""
    dlab: dict = field(default_factory=dict)      # ('D', key) -> label
    nlab: dict = field(default_factory=dict)      # ('N', net) | ('C', key) -> label
    adj: dict = field(default_factory=dict)       # ('D', key) -> {node: edge label}
    raw: dict = field(default_factory=dict)       # ('D', key) -> {node: sorted raw roles}  (straight orientation)
    dev: dict = field(default_factory=dict)       # ('D', key) -> Device
    net_name: dict = field(default_factory=dict)  # ('N', net) -> net


def _full_role(kind: str, role: str, oriented: bool) -> str:
    if kind in _MOS and role in ("d", "s"):
        return role if oriented else "ds"
    if kind in SYMMETRIC_2T:
        return role if oriented else "t"
    return role


_REL_ROLE = {"ctrl": "ctrl", "i_branches": "isense", "l": "k"}
_REL_FAMILY = {"ctrl": "ctrl", "i_branches": "ctrl", "l": "kref"}


def _build_side(c, *, key_of, net_label, bulk: bool, attrs: bool, named: bool, dialect: str) -> _Side:
    """Labelled bipartite structure of `c`. key_of(device) -> device key (canonical reference name when name-pinned);
    net_label(net) -> 'net:<anchor>' | 'net'. attrs=False is the bound level (kind labels, round-2 roles, no
    relations); attrs=True the full level (signatures, oriented roles, pin records, pseudo-nets)."""
    from .railspec import implicit_pin
    S = _sem() if attrs else None
    side = _Side()
    lookup = {}
    iface = getattr(c, "interface", None)
    for d in c.devices:
        lookup.setdefault(canon_name(d.name, dialect), key_of(d))
    for d in c.devices:                  # a drawn reference may name its target by the reference name (bound key)
        lookup.setdefault(key_of(d), key_of(d))
    rels = {}
    referenced = set()
    netc = {}                            # canonical net name -> pin net (B/E/G V(n) references name nets by text)
    for d in c.devices:
        for n in d.pins.values():
            netc.setdefault(canon_name(n, dialect), n)
    if attrs:
        for d in c.devices:
            r = S.raw_refs(d)
            if r:
                rels[id(d)] = r
                for rel, val in r.items():
                    if rel == "v_nodes":
                        continue
                    for t in ([val] if rel == "ctrl" else list(val)):
                        k = lookup.get(canon_name(t, dialect))
                        if k is not None:
                            referenced.add(k)
    roles, rawr, sense = {}, {}, []
    for d in c.devices:
        dk = ("D", key_of(d))
        if attrs:
            vd = value_dialect(d)
            sig = S.signature_label(S.signature(d, vd, c=c))
            ori = S.oriented(d, None, vd) or dk[1] in referenced
            recs = S.incidence_records(d, vd)
        else:
            sig, ori, recs = _kind_key(d, dialect), False, {}
        side.dlab[dk] = "dev" + repr((dk[1], sig) if named else (sig,))
        side.dev[dk] = d
        e, r = roles.setdefault(dk, {}), rawr.setdefault(dk, {})
        for role, net in d.pins.items():
            if not bulk and d.kind in _MOS and role == "b":
                continue
            if implicit_pin(d, role, iface):      # round 6b: a BJT substrate on node 0 is the SPICE default
                continue
            nk = ("N", net)
            if nk not in side.nlab:
                side.nlab[nk] = net_label(net)
                side.net_name[nk] = net
            e.setdefault(nk, []).append(_full_role(d.kind, role, ori) if attrs else _role_label(d.kind, role))
            r.setdefault(nk, []).append(role)
        for rel, val in rels.get(id(d), {}).items():
            for t in ([val] if rel == "ctrl" else list(val)):
                if rel == "v_nodes":
                    t = netc.get(canon_name(t, dialect), t)
                    nk = ("N", t)
                    if nk not in side.nlab:
                        side.nlab[nk] = net_label(t)
                        side.net_name[nk] = t
                    e.setdefault(nk, []).append("vnode")
                    r.setdefault(nk, []).append("vnode")
                    continue
                k = lookup.get(canon_name(t, dialect))
                fam = _REL_FAMILY.get(rel, rel)
                key = f"{fam}:{k}" if k is not None else f"{fam}?:{canon_name(t, dialect)}"
                pk = ("C", key)
                if pk not in side.nlab:
                    side.nlab[pk] = key if named else (fam if k is not None else fam + "?")
                role = _REL_ROLE.get(rel, rel)
                e.setdefault(pk, []).append(role)
                r.setdefault(pk, []).append(role)
                if k is not None:
                    sense.append((("D", k), pk, "coupled" if rel == "l" else "sense"))
        if attrs:
            side.adj[dk] = recs              # temporarily: records per net name (finalized below)
    for tk, pk, role in sense:
        if tk in roles:
            lst = roles[tk].setdefault(pk, [])
            if role not in lst:
                lst.append(role)
                rawr[tk].setdefault(pk, []).append(role)
    for dk, e in roles.items():
        recs = side.adj.get(dk, {}) if attrs else {}
        side.adj[dk] = {nk: (tuple(sorted(v)), recs.get(side.net_name[nk], ()) if nk[0] == "N" else ())
                        for nk, v in e.items()}
        side.raw[dk] = {nk: tuple(sorted(v)) for nk, v in rawr[dk].items()}
    return side


def _side_graph(side: _Side, roles_attr: bool = False) -> nx.Graph:
    g = nx.Graph()
    for dk, lab in side.dlab.items():
        g.add_node(dk, label=lab, bip=0)
    for nk, lab in side.nlab.items():
        g.add_node(nk, label=lab, bip=1)
    for dk, adj in side.adj.items():
        for nk, lab in adj.items():
            if roles_attr:
                g.add_edge(dk, nk, label=lab, roles=lab[0])
            else:
                g.add_edge(dk, nk, label=lab)
    return g


# =============================================================================================== round 3: VF2
class _Timeout(Exception):
    pass


class _Matcher(iso.GraphMatcher):
    """VF2 on node attribute 'label' and edge attribute 'label' with a wall-clock deadline; candidate pairs are drawn
    from the label class of the chosen G2 node only (the pairs VF2 would reject on labels are never tried)."""

    def __init__(self, G1, G2, deadline: float | None = None):
        super().__init__(G1, G2)
        self._deadline = deadline
        self._lab1 = {n: d["label"] for n, d in G1.nodes(data=True)}
        self._lab2 = {n: d["label"] for n, d in G2.nodes(data=True)}
        buckets = defaultdict(list)
        for n in G1:
            buckets[self._lab1[n]].append(n)
        self._b1 = buckets

    def candidate_pairs_iter(self):
        if self._deadline is not None and time.perf_counter() > self._deadline:
            raise _Timeout()
        core_1, core_2 = self.core_1, self.core_2
        order = self.G2_node_order.__getitem__
        t2 = [n for n in self.inout_2 if n not in core_2]
        if t2 and any(n not in core_1 for n in self.inout_1):
            node_2 = min(t2, key=order)
            inout_1 = self.inout_1
            for n1 in self._b1.get(self._lab2[node_2], ()):
                if n1 in inout_1 and n1 not in core_1:
                    yield n1, node_2
        else:
            rest = [n for n in self.G2_nodes if n not in core_2]
            if not rest:
                return
            node_2 = min(rest, key=order)
            for n1 in self._b1.get(self._lab2[node_2], ()):
                if n1 not in core_1:
                    yield n1, node_2

    def semantic_feasibility(self, G1_node, G2_node):
        if self._deadline is not None and time.perf_counter() > self._deadline:
            raise _Timeout()
        if self._lab1[G1_node] != self._lab2[G2_node]:
            return False
        g1, g2, core_1 = self.G1, self.G2, self.core_1
        for nb in g1[G1_node]:
            if nb in core_1 and g1[G1_node][nb]["label"] != g2[G2_node][core_1[nb]]["label"]:
                return False
        return True


def _with_recursion(n_nodes: int, fn):
    old = sys.getrecursionlimit()
    need = 3 * n_nodes + 1000
    if old < need:
        sys.setrecursionlimit(need)
    try:
        return fn()
    finally:
        if sys.getrecursionlimit() != old:
            sys.setrecursionlimit(old)


# =============================================================================================== round 3: topo (WL)
@dataclass
class TopoMatch:
    """Result of the WL-pruned anonymous check: `equivalent` True/False, None on timeout; `mapping` {b net: a net}
    (the one shared mapping, I6 §4.12)."""
    equivalent: bool | None
    mapping: dict | None = None
    path: str = ""                 # 'pre' (counts) | 'wl' (colour multisets differ) | 'vf2'
    wl_rounds: int = 0
    t_ms: float = 0.0


def _wl_colours(ga: nx.Graph, gb: nx.Graph, label: str = "label", edge: str = "roles", max_rounds: int | None = None):
    """Weisfeiler-Lehman colour refinement computed JOINTLY on both graphs (one compression table per round), until
    the partition is stable. Returns (colours_a, colours_b, rounds), or None as soon as the colour multisets differ
    (then no isomorphism exists)."""
    table: dict = {}
    ca = {n: table.setdefault((d.get("bip"), d[label]), len(table)) for n, d in ga.nodes(data=True)}
    cb = {n: table.setdefault((d.get("bip"), d[label]), len(table)) for n, d in gb.nodes(data=True)}
    if Counter(ca.values()) != Counter(cb.values()):
        return None
    ncls, rounds = len(table), 0
    limit = max_rounds if max_rounds is not None else ga.number_of_nodes() + 1
    while rounds < limit:
        rounds += 1
        table = {}
        na = {n: table.setdefault((ca[n], tuple(sorted((ga[n][m][edge], ca[m]) for m in ga[n]))), len(table))
              for n in ga}
        nb = {n: table.setdefault((cb[n], tuple(sorted((gb[n][m][edge], cb[m]) for m in gb[n]))), len(table))
              for n in gb}
        if Counter(na.values()) != Counter(nb.values()):
            return None
        ca, cb = na, nb
        if len(table) == ncls:
            break
        ncls = len(table)
    return ca, cb, rounds


def _coloured(g: nx.Graph, col: dict, edge: str = "roles") -> nx.Graph:
    h = nx.Graph()
    for n in g.nodes:
        h.add_node(n, label=col[n])
    for u, v, dat in g.edges(data=True):
        h.add_edge(u, v, label=dat[edge])
    return h


def topo_match(a: Circuit, b: Circuit, mode: str = "strict", timeout_s: float | None = None) -> TopoMatch:
    """Round-2 anonymous kind+role isomorphism of a and b ('strict'|'nobulk'|'topo'|'topo_nobulk'), WL-pruned:
    identical verdicts to round 2 (every isomorphism preserves the joint WL colours), one mapping {b net: a net}
    shared by the verdict and the net map; a timeout gives equivalent=None."""
    if mode not in TOPO_MODES:
        raise ValueError(f"topo mode must be one of {sorted(TOPO_MODES)}, got {mode!r}")
    t0 = time.perf_counter()
    deadline = None if timeout_s is None else t0 + max(0.0, float(timeout_s))
    m = TOPO_MODES[mode]
    ga, gb = _topo_graph(a, m), _topo_graph(b, m)

    def done(eq, mp=None, path="vf2", rounds=0):
        return TopoMatch(eq, mp, path, rounds, (time.perf_counter() - t0) * 1000.0)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return done(False, path="pre")
    cols = _wl_colours(ga, gb)
    if cols is None:
        return done(False, path="wl")
    ca, cb, rounds = cols
    ha, hb = _coloured(ga, ca), _coloured(gb, cb)
    gm = _Matcher(hb, ha, deadline)
    try:
        ok = _with_recursion(ha.number_of_nodes(), gm.is_isomorphic)
    except _Timeout:
        return done(None, rounds=rounds)
    if not ok:
        return done(False, rounds=rounds)
    return done(True, {k[1]: v[1] for k, v in gm.mapping.items() if k[0] == "N"}, rounds=rounds)


def topo_equivalent(a: Circuit, b: Circuit, mode: str = "strict", timeout_s: float | None = None) -> bool | None:
    """Round-2 semantics (exact_topo / exact_topo_nobulk; I1 §3.4, I2 §4.8): anonymous kind+role isomorphism,
    WL-pruned. 'strict'|'topo' keep MOS bulks, 'nobulk'|'topo_nobulk' drop them. None only on timeout."""
    return topo_match(a, b, mode, timeout_s).equivalent


# =============================================================================================== round 3: engine
@dataclass
class Correspondence:
    """Result of the name-pinned correspondence search (I1 §4.5 steps 1-3; I2 §3.8)."""
    sound: bool = False                  # a correspondence exists under the anchors (attrs: also A and R)
    undecided: bool = False              # the search hit its limit; never sound
    path: str = ""                       # 'device' | 'pre' | 'fast' | 'vf2'
    mapping: dict | None = None          # drawn net -> reference net (canonical first element of the orbit)
    device_map: dict = field(default_factory=dict)   # drawn device -> reference device
    orbit: list = field(default_factory=list)        # every correspondence (drawn net -> reference net) up to the cap
    orbit_size: int | None = None
    orbit_capped: bool = False
    guessed: bool = False                # the fast path made an unforced symmetric choice
    issues: list = field(default_factory=list)       # verdict.Issue records
    diagnostics: list = field(default_factory=list)  # human-readable per-anchor / per-device incidence differences
    t_ms: float = 0.0


def _binding_parts(binding):
    """(device map {drawn: ref} or {}, net map {drawn net: anchored ref name or None} or None, ref names or None) of a
    WP-C Binding, a dict, or None."""
    if binding is None:
        return {}, None, None
    if isinstance(binding, dict):
        return (binding.get("devices") or {}), binding.get("nets"), binding.get("ref_names")
    return (getattr(binding, "devices", None) or {}), getattr(binding, "nets", None), getattr(binding, "ref_names", None)


def device_bijection(ref, drawn, binding=None, dialect: str = "spice"):
    """({drawn device: reference device}, issues): total bijection by canonical instance name, or through the
    binding's device map (I2 §3.4)."""
    from .verdict import make_issue
    issues = []
    rmap = {}
    for d in ref.devices:
        k = canon_name(d.name, dialect)
        if k in rmap:
            issues.append(make_issue("CaseCollision", ref=d.name, detail=f"{rmap[k].name} / {d.name}"))
        else:
            rmap[k] = d
    bdev, _, _ = _binding_parts(binding)
    dmap, used = {}, Counter()
    for e in drawn.devices:
        nm = str(e.name or "").strip()
        target = bdev.get(e.name) if bdev else nm
        if not nm or not target:
            issues.append(make_issue("DeviceUnnamed", cell=e.name or None))
            continue
        r = rmap.get(canon_name(target, dialect))
        if r is None:
            issues.append(make_issue("DeviceUnknown", cell=e.name, detail=str(target)))
            continue
        if e.name in dmap and dmap[e.name] != r.name:
            issues.append(make_issue("DeviceDuplicate", ref=r.name, cell=e.name))
        dmap[e.name] = r.name
        used[r.name] += 1
        if _kind_key(e, dialect) != _kind_key(r, dialect):
            issues.append(make_issue("DeviceKindMismatch", ref=r.name, cell=e.name,
                                     detail=f"{_kind_key(r, dialect)} drawn as {_kind_key(e, dialect)}"))
    for n, k in used.items():
        if k > 1:
            issues.append(make_issue("DeviceDuplicate", ref=n, detail=f"drawn {k} times"))
    for d in ref.devices:
        if d.name not in used:
            issues.append(make_issue("DeviceMissing", ref=d.name))
    return dmap, issues


def _labelers(ref, drawn, binding, dialect):
    """(ref net label fn, drawn net label fn). binding=None: symmetric `interface_binding`; a WP-C binding: drawn nets
    anchored by binding.nets, reference nets anchored iff a drawn net claims their name (or binding ref_names)."""
    _, bnets, ref_names = _binding_parts(binding)
    if bnets is None:
        ib = interface_binding(ref, drawn, dialect)
        bnets, ref_names = ib["nets"], ib["ref_names"]
    named = {n: canon_name(v, dialect) for n, v in bnets.items() if v}
    rn = frozenset(ref_names) if ref_names is not None else frozenset(named.values())

    def ref_label(n):
        k = canon_name(n, dialect)
        return "net:" + k if k in rn else "net"

    def drawn_label(n):
        k = named.get(n)
        return "net:" + k if k else "net"
    return ref_label, drawn_label


def _prechecks(R: _Side, D: _Side, by_name: bool):
    """Cheap invariants; returns a list of diagnostics (empty = consistent)."""
    diag = []
    if by_name:
        if set(R.dlab) != set(D.dlab):
            diag.append(f"device sets differ: {sorted(k[1] for k in set(R.dlab) ^ set(D.dlab))[:8]}")
            return diag
        for dk, lab in R.dlab.items():
            if D.dlab[dk] != lab:
                diag.append(f"{dk[1]}: expected {lab[3:]}, drawn {D.dlab[dk][3:]}")
        if diag:
            return diag
        for dk, adj in R.adj.items():
            if Counter(adj.values()) != Counter(D.adj[dk].values()):
                diag.append(f"{dk[1]}: incidences {sorted(Counter(adj.values()).items())} drawn as "
                            f"{sorted(Counter(D.adj[dk].values()).items())}")
        if diag:
            return diag
    elif Counter(R.dlab.values()) != Counter(D.dlab.values()):
        return ["device label multisets differ"]
    if Counter(R.nlab.values()) != Counter(D.nlab.values()):
        cr, cd = Counter(R.nlab.values()), Counter(D.nlab.values())
        diff = sorted(set((cr - cd).elements())) + sorted(set((cd - cr).elements()))
        return [f"net labels differ: {diff[:8]}"]
    er = Counter(lab for adj in R.adj.values() for lab in adj.values())
    ed = Counter(lab for adj in D.adj.values() for lab in adj.values())
    if er != ed:
        return ["incidence label multisets differ"]
    return []


def _anchor_diagnostics(R: _Side, D: _Side, limit: int = 10) -> list:
    """Per anchored node: the incidences expected and drawn ('vinp expected at [M1.g], drawn at [M2.g]')."""
    def inc(S):
        out = defaultdict(list)
        for dk, adj in S.adj.items():
            for nk, lab in adj.items():
                if S.nlab[nk] not in ("net",):
                    out[S.nlab[nk]].append(f"{dk[1]}.{'+'.join(lab[0])}")
        return {k: sorted(v) for k, v in out.items()}
    ir, idr = inc(R), inc(D)
    diag = []
    for lab in sorted(set(ir) | set(idr)):
        if ir.get(lab) != idr.get(lab):
            diag.append(f"{lab.replace('net:', '')} expected at {ir.get(lab, [])}, drawn at {idr.get(lab, [])}")
            if len(diag) >= limit:
                break
    return diag


def _fast_path(R: _Side, D: _Side):
    """Unit propagation over the name-pinned structure. ('sound', fwd, guessed) with a checked witness;
    ('false', None, False) when forced bindings contradict (a proof: no correspondence exists); ('undecided', None,
    True) when a contradiction follows an unforced choice."""
    fwd, bwd = {}, {}
    guessed = False

    def bind(r, d):
        if fwd.get(r, d) != d or bwd.get(d, r) != r:
            return False
        fwd[r] = d
        bwd[d] = r
        return True

    def fail():
        return ("undecided" if guessed else "false"), None, guessed

    def unique_named(S):
        cnt = Counter(lab for lab in S.nlab.values() if lab != "net")
        return {lab: nk for nk, lab in S.nlab.items() if lab != "net" and cnt[lab] == 1}
    dn = unique_named(D)
    for lab, r in unique_named(R).items():
        d = dn.get(lab)
        if d is None or not bind(r, d):
            return fail()
    pending = []
    for dk, ra in R.adj.items():
        da = D.adj.get(dk)
        if da is None or len(da) != len(ra):
            return fail()
        gr, gd = defaultdict(list), defaultdict(list)
        for nk, lab in ra.items():
            gr[lab].append(nk)
        for nk, lab in da.items():
            gd[lab].append(nk)
        for lab, rs in gr.items():
            ds = gd.get(lab)
            if ds is None or len(ds) != len(rs):
                return fail()
            if len(rs) == 1:
                if not bind(rs[0], ds[0]):
                    return fail()
            else:
                pending.append((dk, rs, ds))
    while pending:
        before, rest = len(fwd), []
        for dk, rs, ds in pending:
            if any(r in fwd and fwd[r] not in ds for r in rs) or any(d in bwd and bwd[d] not in rs for d in ds):
                return fail()
            rr = [r for r in rs if r not in fwd]
            dd = [d for d in ds if d not in bwd]
            if len(rr) != len(dd):
                return fail()
            if not rr:
                continue
            if len(rr) == 1:
                if not bind(rr[0], dd[0]):
                    return fail()
                continue
            rest.append((dk, rr, dd))
        if len(fwd) == before and rest:
            dk, rr, dd = rest.pop(0)
            rr = sorted(rr, key=lambda n: (R.raw[dk].get(n, ()), str(n)))
            dd = sorted(dd, key=lambda n: (D.raw[dk].get(n, ()), str(n)))
            for r, d in zip(rr, dd):                    # straight orientation (d with d, p with p)
                if not bind(r, d):
                    return fail()
            guessed = True
        pending = rest
    if len(fwd) != len(R.nlab) or len(bwd) != len(D.nlab):
        return fail()
    for nk, lab in R.nlab.items():                      # check the witness
        if D.nlab.get(fwd[nk]) != lab:
            return fail()
    for dk, ra in R.adj.items():
        da = D.adj[dk]
        if len(da) != len(ra):
            return fail()
        for nk, lab in ra.items():
            if da.get(fwd[nk]) != lab:
                return fail()
    return "sound", fwd, guessed


def _vf2_solutions(R: _Side, D: _Side, deadline, cap: int, probe: bool = True):
    """(list of net maps {drawn net: ref net}, device map {drawn key: ref key} of the first solution, capped). Raises
    _Timeout before the first solution. probe=False stops at `cap` solutions without looking for one more (capped is
    then not determined and reported False)."""
    GR, GD = _side_graph(R), _side_graph(D)
    gm = _Matcher(GD, GR, deadline)
    out, keys, capped, dmap = [], set(), False, None

    def run():
        nonlocal capped, dmap
        it = gm.isomorphisms_iter()
        for m in it:
            nm = {D.net_name[k]: R.net_name[v] for k, v in m.items() if k[0] == "N"}
            key = tuple(sorted(nm.items()))
            if key in keys:
                continue
            if len(out) >= cap:
                capped = True
                return
            keys.add(key)
            out.append(nm)
            if dmap is None:
                dmap = {k[1]: v[1] for k, v in m.items() if k[0] == "D"}
            if not probe and len(out) >= cap:
                return
    try:
        _with_recursion(GR.number_of_nodes(), run)
    except _Timeout:
        if not out:
            raise
        capped = True
    return out, dmap, capped


def correspond(ref, drawn, binding=None, *, mode: str = "strict", attrs: bool = False, timeout_s: float | None = 30.0,
               orbit_cap: int = 64, force_path: str | None = None, by_name: bool = True, want_orbit: bool = True,
               dialect: str | None = None) -> Correspondence:
    """The name-pinned correspondence between a reference circuit and a drawn (extracted) or second circuit.
    mode 'strict' | 'nobulk' (MOS bulk pins dropped); attrs=False: bound level (T and B), attrs=True: full level
    (A and R inside the labels). binding: None (two netlists, `interface_binding`), a WP-C Binding or a dict
    {'devices': {drawn: ref}, 'nets': {drawn net: ref name | None}, 'ref_names': optional}. force_path 'fast' | 'vf2'
    (tests). by_name=False: anonymous device labels (the unbound diagnostic; VF2 only). timeout_s None = no limit."""
    from .verdict import make_issue
    t0 = time.perf_counter()
    deadline = None if timeout_s is None else t0 + max(0.0, float(timeout_s))
    bulk = mode not in ("nobulk", "bound_nobulk", "attr_nobulk", "topo_nobulk")
    dia = dialect or _cmp_dialect(ref, drawn)
    res = Correspondence()

    def done():
        res.t_ms = (time.perf_counter() - t0) * 1000.0
        return res
    if by_name:
        dmap, issues = device_bijection(ref, drawn, binding, dia)
        res.device_map, res.issues = dmap, issues
        if issues:
            res.path = "device"
            return done()
        drawn_key = {e.name: canon_name(dmap[e.name], dia) for e in drawn.devices}
        rl, dl = _labelers(ref, drawn, binding, dia)
        R = _build_side(ref, key_of=lambda d: canon_name(d.name, dia), net_label=rl, bulk=bulk, attrs=attrs,
                        named=True, dialect=dia)
        D = _build_side(drawn, key_of=lambda d: drawn_key[d.name], net_label=dl, bulk=bulk, attrs=attrs, named=True,
                        dialect=dia)
    else:
        rl, dl = _labelers(ref, drawn, binding, dia)
        R = _build_side(ref, key_of=lambda d: d.name, net_label=rl, bulk=bulk, attrs=attrs, named=False, dialect=dia)
        D = _build_side(drawn, key_of=lambda d: d.name, net_label=dl, bulk=bulk, attrs=attrs, named=False, dialect=dia)
    diag = _prechecks(R, D, by_name)
    if diag:
        res.path = "pre"
        res.diagnostics = diag + _anchor_diagnostics(R, D)
        res.issues.append(make_issue("NoCorrespondence", detail="; ".join(res.diagnostics[:3])[:400]))
        return done()
    cap = max(1, int(orbit_cap)) if want_orbit else 1
    if by_name and force_path != "vf2":
        st, fwd, guessed = _fast_path(R, D)
        if st == "sound":
            m0 = {D.net_name[d]: R.net_name[r] for r, d in fwd.items() if r[0] == "N"}
            orbit, capped = [m0], False
            if guessed and want_orbit and cap > 1:
                try:
                    sols, _, capped = _vf2_solutions(R, D, deadline, cap)
                except _Timeout:
                    sols, capped = [], True
                keys = {tuple(sorted(m0.items()))}
                for m in sols:
                    k = tuple(sorted(m.items()))
                    if k not in keys:
                        keys.add(k)
                        orbit.append(m)
                orbit = orbit[:cap]
            elif guessed:
                capped = want_orbit and cap <= 1
            res.sound, res.path, res.guessed = True, "fast", guessed
            res.orbit = sorted(orbit, key=lambda m: sorted(m.items()))
            res.mapping = res.orbit[0]
            res.orbit_size, res.orbit_capped = len(res.orbit), capped
            return done()
        if st == "false":
            res.path = "fast"
            res.diagnostics = _anchor_diagnostics(R, D) or ["no correspondence under the anchors (forced bindings)"]
            res.issues.append(make_issue("NoCorrespondence", detail="; ".join(res.diagnostics[:3])[:400]))
            return done()
        if force_path == "fast":
            res.path, res.undecided, res.guessed = "fast", True, True
            res.issues.append(make_issue("VerifyUndecided", detail="fast path only (force_path='fast')"))
            return done()
    res.path = "vf2"
    try:
        sols, dm, capped = _vf2_solutions(R, D, deadline, cap, probe=want_orbit)
    except _Timeout:
        res.undecided = True
        res.issues.append(make_issue("VerifyUndecided", detail=f"VF2 hit the {timeout_s} s limit"))
        return done()
    if not sols:
        res.diagnostics = _anchor_diagnostics(R, D) or ["no correspondence under the anchors (VF2)"]
        res.issues.append(make_issue("NoCorrespondence", detail="; ".join(res.diagnostics[:3])[:400]))
        return done()
    if not by_name and dm is not None:
        res.device_map = dm
    res.sound = True
    res.orbit = sorted(sols, key=lambda m: sorted(m.items()))
    res.mapping = res.orbit[0]
    res.orbit_size, res.orbit_capped = len(res.orbit), capped
    return done()


# =============================================================================================== round 3: attributes
def _expr_mapped(c, rename: dict | None, dialect: str) -> Counter:
    """semantics.expr_items with device names renamed through `rename` (drawn -> reference) and case folded."""
    S = _sem()
    out = Counter()
    ren = {canon_name(a, dialect): b for a, b in (rename or {}).items()}
    for it, k in S.expr_items(c).items():
        if it[0] == "dev":
            name = canon_name(it[1], dialect)
            it = (it[0], canon_name(ren.get(name, name), dialect)) + tuple(it[2:])
        out[it] += k
    return out


def _summary(c) -> dict:
    """Attribute totals of one circuit: device attribute items (model, keys, pin records; values read in
    `value_dialect`), typed references, C1 and C2 card Counters."""
    S = _sem()
    c1, c2 = S.ctx_items(c)
    return {"attr": sum(S.device_attr_count(d, value_dialect(d)) for d in c.devices), "ref": S.ref_total(c),
            "c1": c1, "c2": c2}


def _carries(sm: dict) -> bool:
    return bool(sm["attr"] or sm["ref"] or sm["c1"] or sm["c2"])


def attr_report(ref, drawn, device_map: dict | None = None, net_map: dict | None = None, exact: bool | None = None,
                summaries: tuple | None = None) -> dict:
    """Schema-3 attribute counters of a bound pair (I1 §3.2): attr/ref/ctx/tb/expr totals and preserved counts,
    the first 5 `semantics.attr_diff` tuples and attribute precision/recall. device_map / net_map: drawn -> ref.
    exact=True (the attribute level holds) short-cuts the per-item comparison: everything is preserved."""
    S = _sem()
    sr, sd = summaries if summaries is not None else (_summary(ref), _summary(drawn))
    dia = _cmp_dialect(ref, drawn)
    dmap = dict(device_map or {})
    er = _expr_mapped(ref, None, dia)
    out = {"attr_total": sr["attr"], "ref_total": sr["ref"], "ctx_total": sum(sr["c1"].values()),
           "tb_total": sum(sr["c2"].values()), "expr_total": sum(er.values())}
    if exact is True:
        out.update(attr_preserved=out["attr_total"], ref_preserved=out["ref_total"], ctx_preserved=out["ctx_total"],
                   tb_preserved=out["tb_total"], expr_preserved=out["expr_total"], attr_mismatches=[],
                   attr_precision=1.0, attr_recall=1.0)
        return out
    inv_dev = {v: k for k, v in dmap.items()}
    inv_net = {v: k for k, v in (net_map or {}).items()}
    dby = {e.name: e for e in drawn.devices}
    out.update(attr_preserved=0, ref_preserved=0)
    mapping = {"devices": inv_dev, "nets": inv_net}
    for rd in ref.devices:
        dd = dby.get(inv_dev.get(rd.name, rd.name))
        if dd is None:
            continue
        vr, vd = value_dialect(rd), value_dialect(dd)
        if S.model_counts(rd, vr) and S.canon_model(rd.model, rd.kind, vr) == S.canon_model(dd.model, dd.kind, vd):
            out["attr_preserved"] += 1
        pr, pd = S.canon_params(rd, vr, c=ref), S.canon_params(dd, vd, c=drawn)
        out["attr_preserved"] += sum(1 for k, v in pr.items() if pd.get(k) == v)
        rr, rdr = S.pin_records(rd, vr), S.pin_records(dd, vd)
        for role, rec in rr.items():
            net = inv_net.get(rd.pins.get(role))
            other = "s" if role == "d" else "d"
            drole = role if dd.pins.get(role) == net or net is None else (other if dd.pins.get(other) == net else role)
            got = dict(rdr.get(drole, frozenset()))
            out["attr_preserved"] += sum(1 for k, v in rec if got.get(k) == v)
        fr, fd = S.refs_canon(rd, mapping, vr), S.refs_canon(dd, None, vd)
        for rel, val in fr.items():
            if fd.get(rel) == val:
                out["ref_preserved"] += 1 if rel == "ctrl" else len(val)
    out.update(ctx_preserved=sum((sr["c1"] & sd["c1"]).values()), tb_preserved=sum((sr["c2"] & sd["c2"]).values()))
    out["expr_preserved"] = sum((er & _expr_mapped(drawn, dmap, dia)).values())
    diffs = S.attr_diff(ref, drawn, mapping)
    out["attr_mismatches"] = [list(x) for x in diffs[:5]]
    out["attr_precision"], out["attr_recall"] = S.attr_prf(ref, drawn, {"devices": inv_dev})
    return out


def _cards_equal(a, b, dmap: dict | None, dialect: str, summaries: tuple | None = None) -> tuple:
    """(C1 and C2 equal, expression provenance equal) of two bound circuits; dmap: b device -> a device."""
    sa, sb = summaries if summaries is not None else (_summary(a), _summary(b))
    return (sa["c1"] == sb["c1"] and sa["c2"] == sb["c2"]), \
        (_expr_mapped(a, None, dialect) == _expr_mapped(b, dmap, dialect))


def verify(ref, drawn, policy=None, binding=None):
    """verdict.Verdict of a drawn (extracted) circuit against the reference (I1 §4.5): `sound` = T and B under the
    binding (bound level, attrs off); `exact_attr` = A and R (name-pinned attributed correspondence) and C1/C2 cards
    and expression provenance, None iff neither circuit carries anything beyond topology (or policy.attrs is off);
    `verified` = sound and exact_attr is not False and not undecided (S==D, V, completeness and lint are added by
    binding.verify_file / the reader). `complete` mirrors `sound` here (two netlists: the interface is anchored)."""
    from .verdict import Verdict, VerifyPolicy, make_issue
    pol = policy or VerifyPolicy()
    t0 = time.perf_counter()
    mode = "nobulk" if pol.mode == "nobulk" else "strict"
    dia = _cmp_dialect(ref, drawn)
    base = correspond(ref, drawn, binding, mode=mode, attrs=False, timeout_s=pol.timeout_s, orbit_cap=pol.orbit_cap,
                      force_path=pol.force_path, dialect=dia)
    v = Verdict()
    issues = list(base.issues)
    final = base
    stats = {"path": base.path, "mode": mode, "guessed": base.guessed}
    sums = (_summary(ref), _summary(drawn))
    has = _carries(sums[0]) or _carries(sums[1])
    exact_attr = None
    undecided = base.undecided
    if base.sound and pol.attrs and has:
        left = None if pol.timeout_s is None else max(0.0, pol.timeout_s - (time.perf_counter() - t0))
        full = correspond(ref, drawn, binding, mode=mode, attrs=True, timeout_s=left, orbit_cap=pol.orbit_cap,
                          force_path=pol.force_path, dialect=dia)
        stats["attr_path"] = full.path
        if full.undecided:
            undecided = True
            issues.extend(i for i in full.issues if i.code == "VerifyUndecided")
        else:
            cards_ok, expr_ok = _cards_equal(ref, drawn, base.device_map, dia, sums)
            graph_ok = full.sound
            if not pol.cards:
                cards_ok = True
            exact_attr = graph_ok and cards_ok and expr_ok
            stats["attr_parts"] = {"graph": graph_ok, "cards": cards_ok, "expr": expr_ok}
            if graph_ok:
                final = full
            if not graph_ok:
                stats["attr_diagnostics"] = full.diagnostics[:10]
    stats.update(attr_report(ref, drawn, base.device_map, base.mapping if base.sound else None,
                             exact=True if (exact_attr is True or not has) else None, summaries=sums))
    if base.sound:
        if exact_attr is False:
            S = _sem()
            inv = {"devices": {b: a for a, b in base.device_map.items()},
                   "nets": {b: a for a, b in (base.mapping or {}).items()}}
            code = {"A": "AttrMismatch", "R": "AttrMismatch", "expr": "ExprNotPreserved", "C": "CardMismatch",
                    "tb": "CardMismatch"}
            for part, where, exp, got in S.attr_diff(ref, drawn, inv)[:20]:
                issues.append(make_issue(code.get(part, "AttrMismatch"), ref=str(where),
                                         detail=f"{part}: expected {exp}, got {got}"))
            if not any(i.code in ("AttrMismatch", "ExprNotPreserved", "CardMismatch") for i in issues):
                issues.append(make_issue("AttrMismatch", detail="; ".join(stats.get("attr_diagnostics", [])[:3])[:400]))
        for dev, rel, tgt, why in _sem().ref_problems(drawn):
            issues.append(make_issue("RefUnresolved" if why == "unresolved" else "RefWrongKind", cell=dev,
                                     detail=f"{rel} -> {tgt}"))
    v.sound = bool(base.sound)
    v.undecided = bool(undecided)
    v.exact_attr = exact_attr
    v.mapping = final.mapping if final.sound else None
    v.device_map = dict(base.device_map) if base.device_map else None
    v.orbit = list(final.orbit) if final.sound else []
    v.orbit_size = final.orbit_size if final.sound else None
    v.orbit_capped = bool(final.orbit_capped) if final.sound else False
    v.complete = v.complete_native = v.sound
    v.verified = v.sound and not v.undecided and exact_attr is not False
    v.issues = issues
    stats["t_ms"] = (time.perf_counter() - t0) * 1000.0
    stats["diagnostics"] = base.diagnostics[:10]
    v.stats = stats
    return v


def unbound_equivalent(ref, drawn, mode: str = "strict", timeout_s: float | None = 30.0, attrs: bool = True,
                       binding=None) -> bool | None:
    """Diagnostic for drawings without instance names (I1 §4.5 step 5 `exact_attr_unbound`; attrs=False gives I2's
    `exact_bound_nets_only`): anonymous device labels, nets anchored as usual, VF2 only. None on timeout. Never a
    contribution to `verified`."""
    m = correspond(ref, drawn, binding, mode=mode, attrs=attrs, timeout_s=timeout_s, by_name=False, want_orbit=False)
    return None if m.undecided else m.sound


# =============================================================================================== public API
def equivalent(a: Circuit, b: Circuit, mode: str = "strict", binding=None, *, timeout_s: float | None = None) -> bool:
    """Equivalence of two circuits with an explicit mode (I2 §4.8):
      'topo' | 'topo_nobulk'    round-2 anonymous kind+role isomorphism (WL-pruned VF2, identical verdicts);
      'bound' | 'bound_nobulk'  T and B: devices bound by canonical instance name, interface names anchored;
      'strict' (= 'attr')       every applicable check: bound, plus attributes, relations (pseudo-nets), oriented
                                passives, C1/C2 cards and expression provenance when both circuits carry them;
      'nobulk' (= 'attr_nobulk') 'strict' without MOS bulk pins.
    binding=None for two netlists = `interface_binding(a, b)`. 'strict' / 'nobulk' called from a LEGACY_CALLERS
    module keep the round-2 anonymous semantics (profile 'r2'). A timeout (timeout_s) counts as not equivalent."""
    if mode in ("topo", "topo_nobulk"):
        return topo_equivalent(a, b, mode, timeout_s) is True
    if mode in ("strict", "nobulk") and binding is None and _legacy_caller():
        return _r2_equivalent(a, b, mode)
    if mode not in _EQ_MODES:
        raise ValueError(f"equivalence mode must be one of {sorted(set(_EQ_MODES) | {'topo', 'topo_nobulk'})}, "
                         f"got {mode!r}")
    bulk, want = _EQ_MODES[mode]
    sums = (_summary(a), _summary(b)) if want else None
    attrs = want and _carries(sums[0]) and _carries(sums[1])
    dia = _cmp_dialect(a, b)
    m = correspond(a, b, binding, mode="strict" if bulk else "nobulk", attrs=attrs, timeout_s=timeout_s,
                   want_orbit=False, dialect=dia)
    if not m.sound:
        return False
    if attrs:
        cards_ok, expr_ok = _cards_equal(a, b, m.device_map, dia, sums)
        return cards_ok and expr_ok
    return True


def iso_net_mapping(orig: Circuit, ext: Circuit, mode: str = "strict"):
    """{ext_net: orig_net} if ext corresponds to orig, else None. 'strict' / 'nobulk': the name-bound mapping (I1 §4.5:
    the bound Verdict.mapping, canonical first orbit element); 'topo' / 'topo_nobulk': the WL-pruned anonymous
    mapping. Called from a LEGACY_CALLERS module with 'strict' / 'nobulk': the round-2 anonymous mapping."""
    if mode in ("strict", "nobulk") and _legacy_caller():
        return _r2_iso_net_mapping(orig, ext, mode)
    if mode in ("topo", "topo_nobulk"):
        return topo_match(orig, ext, mode).mapping
    m = correspond(orig, ext, None, mode="nobulk" if mode in ("nobulk", "bound_nobulk", "attr_nobulk") else "strict",
                   attrs=False, timeout_s=None, want_orbit=True)
    return m.mapping if m.sound else None


__all__ = ["net_class", "circuit_graph", "equivalent", "topo_equivalent", "topo_match", "TopoMatch", "correspond",
           "Correspondence", "verify", "unbound_equivalent", "device_bijection", "interface_names",
           "interface_binding", "carries_attributes", "attr_report", "canon_name", "value_dialect", "iso_net_mapping",
           "ged_upper_bound", "ged_similarity", "connection_f1", "LEGACY_CALLERS", "TOPO_MODES"]
