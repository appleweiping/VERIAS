"""Official-drawing fidelity suite DF-X (round 7), on the editor-neutral drawing IR.

Compares a candidate drawing with an official (reference) drawing of the same circuit.

0. Both drawings first get their unknown wire / junction / label nets resolved from what they touch
   (`drawcheck.resolve_nets`, e.g. draw.io files whose wires carry no net), so label decisions, bends, crossings and
   marker sides are measured on the drawn connectivity. A wire group joining several nets makes label_f1 undefined.
1. `correspond(cand, ref)`: device maps cand -> ref from an anonymous device-net isomorphism of the two drawings' own
   connectivity. Device kinds are node colours; nets carry a rail class (ground / supply / signal, from the net name
   and from ground / power markers); edge labels are pin-role multisets with MOS drain/source merged and the two ends
   of two-terminal parts interchangeable; MOS bodies are dropped when either drawing lacks them. Tier 'exact' colours
   nets by class; tier 'compatible' (only when 'exact' finds nothing) lets a rail that only one drawing names or
   marks match an unmarked net, never a ground net a supply net. Symmetric circuits have several maps
   (automorphisms); up to `max_maps` distinct device maps are enumerated, the identity map first when the names
   already match, then the maps nearest to the candidate's geometry and to its mirror image (individualization tries
   the geometrically nearest devices first). Nets left interchangeable once every device is fixed (twin nets: the two
   ends of a transmission gate or of an isolated two-terminal part) are completed by the bijection scoring best. If
   the drawings are not isomorphic the result is [] (an unmatched pair).
2. `score(cand, ref, dmap)`: the DF-X terms under one map. Each drawing is normalised by its own device pitch (median
   nearest-neighbour distance of device centres); rows / columns are single-linkage clusters with gap 0.35 pitch.
     tau_x, tau_x_abs   Kendall tau-b of x cluster ranks; |tau_x| is the mirror-invariant term
     tau_y              Kendall tau-b of y cluster ranks (clipped at 0 inside DF-X)
     row_ari, col_ari   adjusted Rand index of the row / column clusters
     orient, orient_mirror, orient_inv
                        share of devices whose `orientation_descriptor` agrees (pin roles matched through the net
                        map, so a drain/source swap of the isomorphism is not an orientation error); the same after a
                        global left/right flip of the candidate; the better of the two
     pair_recall        mirror pairs of the reference (same kind, same row within 0.35 pitch, opposite gate sides,
                        same drain direction) that are mirror pairs in the candidate too. Facing-free (a pair the
                        reference draws gates-inward counts when the candidate draws it gates-outward), and every
                        same-row combination counts, neighbours or not; a mirror decision therefore weighs on DF-X
                        twice (orient_inv and pair_recall). Secondary columns beside it, not DF-X terms (review
                        r7-llm): pair_mirror_nbr / pair_facing, over the reference's neighbour mirror pairs (no
                        transistor of the kind between them in the row), the share the candidate mirrors (any
                        facing) / mirrors with the reference's facing (inward or outward; n_pairs_nbr_ref)
     procrustes, pck50  similarity fit (scale, rotation, reflection, translation) of the pitch-normalised centres:
                        mean residual in reference pitches, share of devices within 0.5 pitch
     port_side          share of reference port / power / ground nets drawn on a common side (L R T B, within the
                        drawing's device extent, thresholds 0.22 / 0.78) in the candidate
     label_f1           F1 of the label nets (`drawing.label_nets`) through the net correspondence
     crossings / bends / labels / markers: counts of each drawing and add-one smoothed ratios cand/ref
   DF_X = mean of the defined terms among [tau_x_abs, max(tau_y, 0), row_ari, col_ari, orient_inv, pair_recall,
   port_side, label_f1] (pair_recall undefined when the reference has no pairs, label_f1 when the reference has no
   label nets, port_side when the reference shows no port / marker on a side); an undefined term leaves the mean,
   which is taken over the remaining terms.
   Versions (`DFX_VERSION`, the endpoint; every score carries `dfx_version`, a version-2 score also
   `dfx_control_kinds`): version 2 removes two measured artefacts of version 1 (refine-logs/round7/
   EXPERIMENT_PROTOCOL.md, LLM_SPEC.md R0; the controlled sources were added to the switch before any val or test
   read, and a version-2 score without `dfx_control_kinds` predates that):
     - orientation ignores the control pins (cp, cn) of a switch and of a voltage-controlled source (vccs, vcvs;
       `CONTROL_PINS`): the device is oriented by its output branch p-n, as a two-terminal part, so our 4-pin
       symbol and a 2-pin reference symbol compare (v1: never agreed; on dev, 230 of 232 official switches and 176
       of 177 official vccs / vcvs are drawn with 2 pins). cccs / ccvs have no control pins (2-pin kinds);
     - label_f1 is undefined when the reference has no label nets (v1: 0.0 when only the candidate has labels).
   A version-2 score also carries the version-1 score of the same pair (`DF_X_v1`, and its net-dependent terms
   under 'v1'), computed in full (its own twin-net completion and, in `best_score`, its own best map), so records
   of either version can be compared.
3. `best_score(cand, ref)`: the map with the highest DF-X (ties keep the earlier map, i.e. the identity), each map's
   twin nets completed by the bijection with the best net-dependent terms.
4. `compactness(d)`: utilisation U, median nearest-neighbour distance in grid units, strip ratio (practitioner
   targets documented by analog-canvas: U >= 0.36, about 0.45; NN <= 5.5 grid; strip <= 3.5; to be recalibrated on our
   official dev drawings).
5. `content_free_baseline(ref)`, `random_baseline(ref, seed)`: candidates with the same devices on a fixed grid in name
   order / randomly permuted over the reference's own slots, for metric sanity.

Ported in part from round 6 (`designer_fidelity.py`, `wpi/designer_metrics.py`: pitch, cluster ranks, Kendall tau-b,
ARI, port-side thresholds), adapted to the drawing IR.
"""
from __future__ import annotations

import math
import random
from itertools import combinations, permutations

import networkx as nx
import numpy as np

from .drawcheck import bend_points, crossing_points, resolve_nets
from .drawing import DDevice, DLabel, DPin, Drawing, DWire, label_nets, orientation_descriptor
from .netlist import TWO_TERMINAL, is_ground_by_name, is_supply_by_name

TIE = 0.35                          # row / column gap tolerance in device pitches
SIDE_LO, SIDE_HI = 0.22, 0.78       # side thresholds on the normalised device extent
PCK = 0.5                           # PCK radius in reference pitches
MOS = ("nmos", "pmos")
TRANSISTORS = ("nmos", "pmos", "npn", "pnp")
DF_TERMS = ("tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1")
MARKER_KINDS = ("port", "power", "ground")
# correspondence tiers, tried in order: rail classes as node colours; rail classes as compatibility (a net one drawing
# names or marks as a rail may match an unmarked net of the other; a ground net never matches a supply net)
TIERS = ("exact", "compatible")
DFX_VERSION = 2                     # the endpoint (EXPERIMENT_PROTOCOL.md); 1 = DF-X as first frozen
DFX_VERSIONS = (1, 2)
# version 2: pins that do not orient a device (the control of a switch or of a voltage-controlled source)
CONTROL_PINS = {"switch": ("cp", "cn"), "vccs": ("cp", "cn"), "vcvs": ("cp", "cn")}
V1_KEYS = ("DF_X", "df_terms", "n_orient", "orient", "orient_mirror", "orient_inv", "n_pairs_ref", "pair_recall",
           "n_port_nets", "port_side", "port_side_mirror", "label_f1", "label_f1_undefined", "label_tp", "label_fp",
           "label_fn")                      # the fields a version-2 score repeats for version 1 under 'v1'


# ============================================================================ statistics (ported from round 6)
def _sign(v) -> int:
    return (v > 0) - (v < 0)


def kendall_tau_b(g: list, r: list):
    """Kendall tau-b of two equally long value lists. None when the reference list has no untied pair; 0.0 when only
    the candidate list is all tied."""
    n = len(g)
    if n < 2:
        return None
    P = n * (n - 1) // 2
    if n >= 32:                                     # vectorised; the same integer counts
        ga, ra = np.asarray(g, dtype=float), np.asarray(r, dtype=float)
        iu = np.triu_indices(n, 1)
        dg = np.sign(ga[:, None] - ga[None, :])[iu]
        dr = np.sign(ra[:, None] - ra[None, :])[iu]
        Tg, Tr = int((dg == 0).sum()), int((dr == 0).sum())
        prod = dg * dr
        C, D = int((prod > 0).sum()), int((prod < 0).sum())
        if P - Tr == 0:
            return None
        if P - Tg == 0:
            return 0.0
        return (C - D) / math.sqrt((P - Tg) * (P - Tr))
    C = D = Tg = Tr = 0
    for i in range(n):
        for j in range(i + 1, n):
            dg, dr = _sign(g[i] - g[j]), _sign(r[i] - r[j])
            Tg += dg == 0
            Tr += dr == 0
            if dg and dr:
                if dg == dr:
                    C += 1
                else:
                    D += 1
    if P - Tr == 0:
        return None
    if P - Tg == 0:
        return 0.0
    return (C - D) / math.sqrt((P - Tg) * (P - Tr))


def _comb2(v: int) -> int:
    return v * (v - 1) // 2


def adjusted_rand_index(a: list, b: list):
    """ARI of two labelings (Hubert & Arabie). None for < 2 items; degenerate case: 1.0 if equal, else 0.0."""
    n = len(a)
    if n < 2:
        return None
    cont: dict = {}
    for x, y in zip(a, b):
        cont[(x, y)] = cont.get((x, y), 0) + 1
    ra: dict = {}
    rb: dict = {}
    for (x, y), v in cont.items():
        ra[x] = ra.get(x, 0) + v
        rb[y] = rb.get(y, 0) + v
    s_ij = sum(_comb2(v) for v in cont.values())
    s_a = sum(_comb2(v) for v in ra.values())
    s_b = sum(_comb2(v) for v in rb.values())
    exp = s_a * s_b / _comb2(n)
    mx = (s_a + s_b) / 2
    if mx == exp:
        return 1.0 if s_ij == mx else 0.0
    return (s_ij - exp) / (mx - exp)


def cluster_ranks(vals: dict, tol: float) -> dict:
    """Single-linkage 1-D clusters (a gap > tol starts a new cluster) -> cluster rank per key."""
    out, g, prev = {}, -1, None
    for k, v in sorted(vals.items(), key=lambda kv: (kv[1], str(kv[0]))):
        if prev is None or v - prev > tol:
            g += 1
        out[k] = g
        prev = v
    return out


def pitch(centers: dict, fallback: float = 1.0) -> float:
    """Median nearest-neighbour distance between device centres (the drawing's own device pitch)."""
    pts = list(centers.values())
    if len(pts) < 2:
        return fallback
    nn = []
    for i, p in enumerate(pts):
        nn.append(min(math.hypot(p[0] - q[0], p[1] - q[1]) for j, q in enumerate(pts) if j != i))
    nn.sort()
    m = nn[len(nn) // 2]
    if m <= 1e-9:                                   # coincident centres: take the median of the positive distances
        pos = [v for v in nn if v > 1e-9]
        m = pos[len(pos) // 2] if pos else fallback
    return m


# ============================================================================ correspondence
def _role_label(kind: str, role: str, two_pin: bool) -> str:
    if kind in MOS and role in ("d", "s"):
        return "ds"
    if kind in TWO_TERMINAL or two_pin:
        return "t"
    return role


def _drop_bodies(*drawings: Drawing) -> bool:
    """MOS bodies are ignored when any MOS device of either drawing has no connected body pin."""
    for d in drawings:
        for dev in d.devices.values():
            if dev.kind in MOS and not (dev.pins.get("b") and dev.pins["b"].net):
                return True
    return False


def _net_classes(d: Drawing) -> dict:
    """Rail class of the nets a drawing names or marks as rails: 'gnd' / 'vdd' from the net name, overridden by a
    ground marker ('gnd') or a power marker ('vdd', except on a net named as ground: negative rails drawn with supply
    arrows). Nets without such evidence are absent (class 'sig')."""
    cls: dict[str, str] = {}
    for n in d.nets():
        if is_ground_by_name(n):
            cls[n] = "gnd"
        elif is_supply_by_name(n):
            cls[n] = "vdd"
    for lab in d.labels:
        if lab.net and lab.kind == "ground":
            cls[lab.net] = "gnd"
        elif lab.net and lab.kind == "power" and cls.get(lab.net) != "gnd":
            cls[lab.net] = "vdd"
    return cls


def connectivity_graph(d: Drawing, tier: str = "exact", drop_bodies: bool = False) -> nx.Graph:
    """Device-net graph of a drawing's own connectivity (nodes inserted in sorted order for determinism).

    Every net node carries its rail class `cls` ('gnd' / 'vdd' / 'sig'). Tier 'exact': the class is the node colour
    and subcircuits are coloured by model. Tier 'compatible': nets share one colour and subcircuits ignore the model;
    the classes are then enforced as compatibility (equal, or one side 'sig') by the isomorphism search."""
    g = nx.Graph()
    cls = _net_classes(d)
    for dev in sorted(d.devices.values(), key=lambda x: x.name):
        kind = dev.kind
        if kind == "subckt":
            kind = "subckt" if tier == "compatible" else f"subckt:{(dev.model or '').lower()}"
        g.add_node(("D", dev.name), label=kind, bip=0, name=dev.name)
    for dev in sorted(d.devices.values(), key=lambda x: x.name):
        roles = [r for r, p in dev.pins.items() if p.net and not (drop_bodies and dev.kind in MOS and r == "b")]
        two_pin = len(dev.pins) == 2 and set(dev.pins) in ({"p", "n"}, {"a", "k"})
        for r in sorted(roles):
            net = dev.pins[r].net
            nn = ("N", net)
            if nn not in g:
                c = cls.get(net, "sig")
                g.add_node(nn, label=c if tier == "exact" else "net", cls=c, bip=1, name=net)
            lab = _role_label(dev.kind, r, two_pin)
            dn = ("D", dev.name)
            if g.has_edge(dn, nn):
                g[dn][nn]["roles"] = tuple(sorted(g[dn][nn]["roles"] + (lab,)))
            else:
                g.add_edge(dn, nn, roles=(lab,))
    for _u, _v, dat in g.edges(data=True):
        dat["rl"] = "|".join(dat["roles"])
    return g


def _nkey(n) -> tuple:
    return (n[0], str(n[1]))


def _adjacency(g: nx.Graph) -> dict:
    return {n: [(g[n][u]["rl"], u) for u in g[n]] for n in sorted(g.nodes, key=_nkey)}


def _refine(adjA: dict, adjB: dict, colA: dict, colB: dict) -> tuple[dict, dict]:
    """Joint colour refinement (1-WL with edge labels) of two graphs until the partition is stable; colours stay
    comparable across the two graphs because both use one signature table."""
    n_cls = len(set(colA.values()) | set(colB.values()))
    while True:
        sa = {v: (colA[v], tuple(sorted((el, colA[u]) for el, u in adjA[v]))) for v in adjA}
        sb = {v: (colB[v], tuple(sorted((el, colB[u]) for el, u in adjB[v]))) for v in adjB}
        uniq = sorted(set(sa.values()) | set(sb.values()))
        idx = {sig: i for i, sig in enumerate(uniq)}
        colA = {v: idx[sig] for v, sig in sa.items()}
        colB = {v: idx[sig] for v, sig in sb.items()}
        if len(uniq) == n_cls:
            return colA, colB
        n_cls = len(uniq)


def _histogram(col: dict) -> dict:
    h: dict = {}
    for c in col.values():
        h[c] = h.get(c, 0) + 1
    return h


def _compatible(a: str, b: str) -> bool:
    """Rail classes agree, or one side gives no evidence ('sig'). A ground net never maps to a supply net."""
    return a == b or a == "sig" or b == "sig"


def _cls(g: nx.Graph, n) -> str:
    return g.nodes[n].get("cls", "sig")


def _cell_feasible(vsA: list, vsB: list, ga: nx.Graph, gb: nx.Graph) -> bool:
    """A class-compatible bijection between two equally large net cells exists (Hall's condition for the three
    classes: each side's 'gnd' and 'vdd' nets fit into the other side's same class plus its 'sig' nets)."""
    ca: dict = {}
    cb: dict = {}
    for v in vsA:
        c = _cls(ga, v)
        ca[c] = ca.get(c, 0) + 1
    for v in vsB:
        c = _cls(gb, v)
        cb[c] = cb.get(c, 0) + 1
    ua, ub = ca.get("sig", 0), cb.get("sig", 0)
    return all(ca.get(k, 0) <= cb.get(k, 0) + ub and cb.get(k, 0) <= ca.get(k, 0) + ua for k in ("gnd", "vdd"))


def _bijections(A: list, B: list, ga: nx.Graph, gb: nx.Graph) -> list[dict]:
    """Class-compatible bijections of a cell of twin nets A -> B (nets with identical neighbourhoods once every
    device is fixed), the one keeping the most net names first. Cells of more than 4 nets (rare: twins need parts
    with interchangeable ends) get one greedy bijection."""
    if len(A) <= 4:
        out = [dict(zip(A, perm)) for perm in permutations(B)
               if all(_compatible(_cls(ga, a), _cls(gb, b)) for a, b in zip(A, perm))]
        out.sort(key=lambda m: -sum(a[1] == b[1] for a, b in m.items()))      # stable among ties
        return out
    for use_names in (True, False):
        m: dict = {}
        used: set = set()

        def take(pred):
            for a in A:
                if a in m:
                    continue
                for b in B:
                    if b not in used and pred(a, b):
                        m[a] = b
                        used.add(b)
                        break
        if use_names:
            take(lambda a, b: a[1] == b[1] and _compatible(_cls(ga, a), _cls(gb, b)))
        take(lambda a, b: _cls(ga, a) == _cls(gb, b))
        take(lambda a, b: _cls(ga, a) != "sig" and _cls(gb, b) == "sig")
        take(lambda a, b: _compatible(_cls(ga, a), _cls(gb, b)))
        if len(m) == len(A):
            return [m]
    return []


def _verify(ga: nx.Graph, gb: nx.Graph, m: dict) -> bool:
    for n in ga.nodes:
        if ga.nodes[n]["label"] != gb.nodes[m[n]]["label"]:
            return False
        if n[0] == "N" and not _compatible(_cls(ga, n), _cls(gb, m[n])):
            return False
    for u, v, dat in ga.edges(data=True):
        if not gb.has_edge(m[u], m[v]) or gb[m[u]][m[v]]["rl"] != dat["rl"]:
            return False
    return True


def _isomorphisms(ga: nx.Graph, gb: nx.Graph, max_maps: int, pin: dict | None = None, budget: int = 0,
                  order=None, info: dict | None = None) -> list[tuple[dict, list]]:
    """Up to `max_maps` isomorphisms ga -> gb with distinct device maps, by individualization-refinement (as in
    nauty): refine jointly, individualize one node of the smallest non-singleton device cell against every candidate
    of the same colour, recurse. Net rail classes are enforced as compatibility (`_compatible`), pruned per cell.

    Once every device is fixed the remaining net cells are twin classes (same neighbours, same roles), so any
    class-compatible bijection inside each is an isomorphism: each result is (mapping, free) where mapping uses the
    default completion and free lists, per twin cell, its alternative bijections (default first).

    `pin` (cand device -> ref device) restricts the search to the isomorphisms extending it. `order(cand_name,
    ref_name)` ranks the candidates of an individualization (lowest first; ties in name order), so the first maps
    found follow it (used to try geometrically corresponding devices first). `budget` caps the refinement calls.
    `info`, when given, receives 'complete': whether the enumeration was exhaustive (not cut by `max_maps` or the
    budget)."""
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return []
    adjA, adjB = _adjacency(ga), _adjacency(gb)

    def key(g, n, side):
        k = (n[0], g.nodes[n]["label"])
        if pin is not None and n[0] == "D":
            k += (pin.get(n[1], "\x00?") if side == 0 else n[1],)
        return k
    keys = sorted({key(ga, n, 0) for n in ga} | {key(gb, n, 1) for n in gb})
    ki = {k: i for i, k in enumerate(keys)}
    colA = {n: ki[key(ga, n, 0)] for n in adjA}
    colB = {n: ki[key(gb, n, 1)] for n in adjB}
    out: list = []
    left = [budget or (2000 + 100 * max(1, max_maps))]
    # classes need checking only where they are not already the node colour (tier 'compatible')
    classed = [n for g_ in (ga, gb) for n in g_ if n[0] == "N" and _cls(g_, n) != "sig"
               and g_.nodes[n]["label"] != _cls(g_, n)]
    check_cls = bool(classed)
    cut = [False]

    def search(colA, colB) -> bool:
        """True when a leaf was found below this node."""
        left[0] -= 1
        if left[0] < 0:
            return False
        colA, colB = _refine(adjA, adjB, colA, colB)
        if _histogram(colA) != _histogram(colB):
            return False
        cellsA: dict = {}
        cellsB: dict = {}
        for v in adjA:
            cellsA.setdefault(colA[v], []).append(v)
        for v in adjB:
            cellsB.setdefault(colB[v], []).append(v)
        if check_cls:
            for c in {colA[v] for v in classed if v in colA} | {colB[v] for v in classed if v in colB}:
                if c in cellsA and cellsA[c][0][0] == "N" and not _cell_feasible(cellsA[c], cellsB[c], ga, gb):
                    return False
        multi = [c for c, vs in cellsA.items() if len(vs) > 1]
        dev_cells = [c for c in multi if cellsA[c][0][0] == "D"]
        if not dev_cells:
            m = {cellsA[c][0]: cellsB[c][0] for c in cellsA if len(cellsA[c]) == 1}
            free = []
            for c in sorted(multi):
                opts = _bijections(sorted(cellsA[c], key=_nkey), sorted(cellsB[c], key=_nkey), ga, gb)
                if not opts:
                    return False
                m.update(opts[0])
                free.append(opts)
            if _verify(ga, gb, m):
                out.append((m, free))
                return True
            return False
        target = min(dev_cells, key=lambda c: (len(cellsA[c]), c))
        a = min(cellsA[target], key=_nkey)
        cands = sorted(cellsB[target], key=_nkey)
        if order is not None:
            cands.sort(key=lambda b: order(a[1], b[1]))
        fresh = max(max(colA.values()), max(colB.values())) + 1
        found = False
        for k, b in enumerate(cands):
            ok = search({**colA, a: fresh}, {**colB, b: fresh})
            found = found or ok
            if len(out) >= max_maps or left[0] < 0:
                cut[0] = cut[0] or k < len(cands) - 1 or left[0] < 0
                break
        return found

    if not adjA:
        out = [({}, [])]
    else:
        search(colA, colB)
    if info is not None:
        info["complete"] = not cut[0] and left[0] >= 0
    return out


def _split(mapping: dict) -> tuple[dict, dict]:
    dmap = {a[1]: b[1] for a, b in mapping.items() if a[0] == "D"}
    nmap = {a[1]: b[1] for a, b in mapping.items() if a[0] == "N"}
    return dmap, nmap


def _free_names(free: list) -> list[list[dict]]:
    return [[{a[1]: b[1] for a, b in opt.items()} for opt in opts] for opts in free]


def _pinned(ga: nx.Graph, gb: nx.Graph, dmap: dict):
    """The isomorphism (mapping, free) that maps devices exactly as `dmap` does (None if there is none)."""
    if set(dmap) != {n[1] for n in ga if n[0] == "D"}:
        return None
    ms = _isomorphisms(ga, gb, 1, pin=dmap)
    return ms[0] if ms else None


def _norm_centers(d: Drawing) -> dict:
    """Device centres relative to their centroid, in the drawing's own device pitch."""
    cs = {n: dev.center() for n, dev in d.devices.items()}
    if not cs:
        return {}
    p = pitch(cs, fallback=6.0 * (d.unit or 10.0)) or 1.0
    mx = sum(c[0] for c in cs.values()) / len(cs)
    my = sum(c[1] for c in cs.values()) / len(cs)
    return {n: ((c[0] - mx) / p, (c[1] - my) / p) for n, c in cs.items()}


def _geo_order(nc: dict, nr: dict, mirror: bool):
    """Individualization order: reference devices nearest to the candidate device (pitch-normalised, centred; the
    candidate optionally mirrored left/right) first."""
    def cost(a, b):
        p, q = nc.get(a), nr.get(b)
        if p is None or q is None:
            return 0.0
        x = -p[0] if mirror else p[0]
        return round((x - q[0]) ** 2 + (p[1] - q[1]) ** 2, 9)
    return cost


def _resolved(d: Drawing) -> tuple[Drawing, dict]:
    """Wire / junction / label nets resolved from what they touch (`drawcheck.resolve_nets`; conflicting groups get
    pseudo nets so that their geometry is still counted)."""
    return resolve_nets(d, pseudo_conflicts=True)


def correspond_info(cand: Drawing, ref: Drawing, max_maps: int = 64, resolve: bool = True) -> dict:
    """{'maps': [dmap], 'net_maps': [nmap], 'free_nets': [[[{cand net: ref net}]]], 'mode': 'exact' | 'compatible' |
    None, 'identity': bool, 'drop_bodies': bool}.

    Tier 'exact' colours nets by rail class; tier 'compatible' (tried only when 'exact' finds nothing) lets a net
    that one drawing names or marks as a rail match an unmarked net of the other, and ignores subcircuit model names.
    Rail classes that both drawings define are kept in every tier: a ground net never maps to a supply net.

    Maps: the identity first when the names match, then the isomorphism closest to the candidate's geometry, the one
    closest to its mirror image, then the rest of both enumerations. `free_nets[i]` lists, per cell of twin nets left
    interchangeable by map i, the alternative net bijections (scored by `best_score`, which keeps the best)."""
    if resolve:
        cand, ref = _resolved(cand)[0], _resolved(ref)[0]
    drop = _drop_bodies(cand, ref)
    names_match = (set(cand.devices) == set(ref.devices) and
                   all(cand.devices[n].kind == ref.devices[n].kind for n in cand.devices))
    nc, nr = _norm_centers(cand), _norm_centers(ref)
    for tier in TIERS:
        ga = connectivity_graph(cand, tier, drop)
        gb = connectivity_graph(ref, tier, drop)
        dinfo: dict = {}
        direct = _isomorphisms(ga, gb, max_maps, order=_geo_order(nc, nr, False), info=dinfo)
        if not direct:
            continue
        # an exhaustive enumeration already holds the map nearest to the mirror image
        mirror = [] if dinfo["complete"] else _isomorphisms(ga, gb, max(1, max_maps // 4),
                                                            order=_geo_order(nc, nr, True))
        found = []
        identity = False
        if names_match:
            m = _pinned(ga, gb, {n: n for n in cand.devices})
            if m is not None:
                found.append(m)
                identity = True
        found += direct[:1] + mirror[:1] + direct[1:] + mirror[1:]
        maps, nmaps, frees, seen = [], [], [], set()
        for m, free in found:
            dm, nm_ = _split(m)
            k = tuple(sorted(dm.items()))
            if k in seen or len(maps) >= max_maps:
                continue
            seen.add(k)
            maps.append(dm)
            nmaps.append(nm_)
            frees.append(_free_names(free))
        return {"maps": maps, "net_maps": nmaps, "free_nets": frees, "mode": tier, "identity": identity,
                "drop_bodies": drop}
    return {"maps": [], "net_maps": [], "free_nets": [], "mode": None, "identity": False, "drop_bodies": drop}


def correspond(cand: Drawing, ref: Drawing, max_maps: int = 64) -> list[dict]:
    """Device maps cand -> ref (identity first when names already match); [] if the drawings are not isomorphic
    (rail classes included: swapping ground and supply is a different circuit)."""
    return correspond_info(cand, ref, max_maps)["maps"]


def _pinned_net_map(cand: Drawing, ref: Drawing, dmap: dict):
    """(nmap, free) of the isomorphism extending `dmap` in the first tier that has one, else None."""
    drop = _drop_bodies(cand, ref)
    for tier in TIERS:
        ga = connectivity_graph(cand, tier, drop)
        gb = connectivity_graph(ref, tier, drop)
        m = _pinned(ga, gb, dmap)
        if m is not None:
            return _split(m[0])[1], _free_names(m[1])
    return None


def _vote_net_map(cand: Drawing, ref: Drawing, dmap: dict) -> dict:
    votes: dict = {}
    for c, r in dmap.items():
        dc, dr = cand.devices.get(c), ref.devices.get(r)
        if dc is None or dr is None:
            continue
        for role, p in dc.pins.items():
            q = dr.pins.get(role)
            if p.net and q is not None and q.net:
                votes[(p.net, q.net)] = votes.get((p.net, q.net), 0) + 1
    out, used = {}, set()
    for (a, b), _v in sorted(votes.items(), key=lambda kv: (-kv[1], kv[0])):
        if a not in out and b not in used:
            out[a] = b
            used.add(b)
    return out


def net_map(cand: Drawing, ref: Drawing, dmap: dict) -> dict:
    """Net correspondence cand -> ref implied by a device map: the isomorphism pinned to `dmap` when there is one
    (twin nets left interchangeable by it assigned as `best_score` does: the completion scoring best), else a vote
    over corresponding pins (same role). Label-only nets are not included (see `complete_net_map`)."""
    rc, rr = _resolved(cand), _resolved(ref)
    pinned = _pinned_net_map(rc[0], rr[0], dmap)
    if pinned is None:
        return _vote_net_map(cand, ref, dmap)
    nmap, free = pinned
    if not free:
        return nmap
    s = _score(_Prep(*rc), _Prep(*rr), dmap, nmap, free)
    return {c: r for c, r in s["net_map"].items() if c in nmap}


def _all_nets(d: Drawing) -> set:
    out = set(d.nets())
    out.update(w.net for w in d.wires if w.net)
    out.update(lab.net for lab in d.labels if lab.net)
    out.update(j[2] for j in d.junctions if j[2])
    return out


def complete_net_map(nmap: dict, cand: Drawing, ref: Drawing, dmap: dict | None = None) -> dict:
    """Extend a net map to the nets outside the isomorphism, keeping it injective: first pin nets through the pins of
    corresponding devices (`dmap`; body-only nets of dropped bodies, e.g. body-driven inputs), then same-name nets
    (label-only nets, drawings without pin nets)."""
    out = dict(nmap)
    used = set(out.values())
    if dmap:
        votes: dict = {}
        for c, r in dmap.items():
            dc, dr = cand.devices.get(c), ref.devices.get(r)
            if dc is None or dr is None:
                continue
            for role, p in dc.pins.items():
                q = dr.pins.get(role)
                if p.net and p.net not in out and q is not None and q.net and q.net not in used:
                    votes[(p.net, q.net)] = votes.get((p.net, q.net), 0) + 1
        for (a, b), _v in sorted(votes.items(), key=lambda kv: (-kv[1], kv[0])):
            if a not in out and b not in used:
                out[a] = b
                used.add(b)
    rn = _all_nets(ref)
    for n in sorted(_all_nets(cand)):
        if n not in out and n in rn and n not in used:
            out[n] = n
            used.add(n)
    return out


# ============================================================================ per-drawing preparation
def _flip_device(dev: DDevice) -> DDevice:
    pins = {r: DPin(p.role, -p.x, p.y, p.net) for r, p in dev.pins.items()}
    bbox = (-dev.bbox[2], dev.bbox[1], -dev.bbox[0], dev.bbox[3]) if dev.bbox else None
    return DDevice(dev.name, dev.kind, -dev.x, dev.y, dev.rot, not dev.mirror, pins, bbox, dev.model, dev.params,
                   dev.symbol)


def orient_view(dev: DDevice, version: int = DFX_VERSION) -> DDevice:
    """The device as the orientation terms see it. Version 2 drops the pins in CONTROL_PINS (the cp, cn of a switch,
    a vccs or a vcvs), so the device is oriented by its output branch p-n like a two-terminal part (axis and which
    end is up / left, the ends matched through the net map); version 1, and every other device, is unchanged."""
    ctl = CONTROL_PINS.get(dev.kind) if version >= 2 else None
    if not ctl or not any(r in dev.pins for r in ctl):
        return dev
    pins = {r: p for r, p in dev.pins.items() if r not in ctl}
    return DDevice(dev.name, dev.kind, dev.x, dev.y, dev.rot, dev.mirror, pins, dev.bbox, dev.model, dev.params,
                   dev.symbol)


def _renamed(dev: DDevice, rmap: dict) -> DDevice:
    pins = {rmap.get(r, r): DPin(rmap.get(r, r), p.x, p.y, p.net) for r, p in dev.pins.items()}
    return DDevice(dev.name, dev.kind, dev.x, dev.y, dev.rot, dev.mirror, pins, dev.bbox, dev.model, dev.params,
                   dev.symbol)


def _role_map(cdev: DDevice, rdev: DDevice, nmap: dict) -> dict:
    """cand pin role -> ref pin role on corresponding devices: the ref pin of the same role class on the corresponding
    net (resolves the drain/source and two-terminal end swaps of the isomorphism); identity when undecidable."""
    two_c = len(cdev.pins) == 2 and set(cdev.pins) in ({"p", "n"}, {"a", "k"})
    two_r = len(rdev.pins) == 2 and set(rdev.pins) in ({"p", "n"}, {"a", "k"})
    out, used = {}, set()
    for r in sorted(cdev.pins):
        p = cdev.pins[r]
        cl = _role_label(cdev.kind, r, two_c)
        target = nmap.get(p.net)
        opts = [q for q, qp in sorted(rdev.pins.items())
                if q not in used and _role_label(rdev.kind, q, two_r) == cl and target is not None and qp.net == target]
        if r in opts:
            pick = r
        elif len(opts) >= 1:
            pick = opts[0]
        else:
            continue
        out[r] = pick
        used.add(pick)
    # complete a partial map with the identity where it stays injective
    for r in sorted(cdev.pins):
        if r not in out and r not in used and r in rdev.pins:
            out[r] = r
            used.add(r)
    return out


def _side(x: float, y: float, ext) -> str:
    X0, Y0, w, h = ext
    u, v = (x - X0) / w, (y - Y0) / h
    cand = []
    if u <= SIDE_LO:
        cand.append((SIDE_LO - u, "L"))
    if u >= SIDE_HI:
        cand.append((u - SIDE_HI, "R"))
    if v <= SIDE_LO:
        cand.append((SIDE_LO - v, "T"))
    if v >= SIDE_HI:
        cand.append((v - SIDE_HI, "B"))
    return max(cand)[1] if cand else "I"


def _extent(centers: dict, p: float):
    xs = [c[0] for c in centers.values()] or [0.0]
    ys = [c[1] for c in centers.values()] or [0.0]
    X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = X1 - X0, Y1 - Y0
    if w < p:
        X0, w = (X0 + X1) / 2 - p / 2, p
    if h < p:
        Y0, h = (Y0 + Y1) / 2 - p / 2, p
    return (X0, Y0, w, h)


class _Prep:
    """Map-independent quantities of one drawing, computed on the drawing with wire / junction / label nets resolved
    from what they touch (`drawcheck.resolve_nets`). `report` is that resolution's report (computed when omitted)."""

    def __init__(self, d: Drawing, report: dict | None = None):
        if report is None:
            d, report = _resolved(d)
        self.d = d
        self.report = report
        self.centers = {n: dev.center() for n, dev in d.devices.items()}
        self.pitch = pitch(self.centers, fallback=6.0 * (d.unit or 10.0))
        self.ext = _extent(self.centers, self.pitch)
        # label decisions are undefined when a wire group of unknown net joins several nets (visual short)
        self.label_nets = label_nets(d) if report["complete"] else None
        self.sides: dict[str, set] = {}
        self.sides_any: dict[str, set] = {}
        for lab in d.labels:
            if not lab.net:
                continue
            s = _side(lab.x, lab.y, self.ext)
            self.sides_any.setdefault(lab.net, set()).add(s)
            if lab.kind in MARKER_KINDS:
                self.sides.setdefault(lab.net, set()).add(s)
        self._desc: dict[int, dict] = {}
        self.desc = self.descriptors(DFX_VERSION)
        self.pairs = [(a, b) for a, b in combinations(sorted(d.devices), 2)    # transistors only: version-free
                      if _mirror_pair(d.devices[a].kind, d.devices[b].kind, self.desc[a], self.desc[b],
                                      self.centers[a], self.centers[b], self.pitch)]
        # the mirror pairs that are neighbours (no transistor of their kind between them in their row), with their
        # facing: the secondary, facing-aware column pair_facing (review r7-llm; not a DF-X term)
        self.nbr_pairs = {}
        for a, b in self.pairs:
            lo, hi = sorted((a, b), key=lambda n: self.centers[n][0])
            k, y = d.devices[a].kind, self.centers[a][1]
            x0, x1 = self.centers[lo][0], self.centers[hi][0]
            if any(n not in (a, b) and dev.kind == k and abs(self.centers[n][1] - y) <= TIE * self.pitch
                   and x0 < self.centers[n][0] < x1 for n, dev in d.devices.items()):
                continue
            self.nbr_pairs[(a, b)] = _facing(self.desc[lo], self.desc[hi])
        self.crossings = len(crossing_points(d))
        self.bends = len(bend_points(d))
        self.labels = sum(lab.kind == "net" for lab in d.labels)
        self.markers = sum(lab.kind in ("power", "ground") for lab in d.labels)

    def descriptors(self, version: int) -> dict:
        """`orientation_descriptor` of every device under DF-X `version` (`orient_view`)."""
        if version not in self._desc:
            self._desc[version] = {n: orientation_descriptor(orient_view(dev, version))
                                   for n, dev in self.d.devices.items()}
        return self._desc[version]


def _flip_sides(s: set) -> set:
    sw = {"L": "R", "R": "L"}
    return {sw.get(v, v) for v in s}


# ============================================================================ scoring
def _procrustes(X: np.ndarray, Y: np.ndarray):
    """Similarity fit X -> Y (reflection allowed); per-point residuals in Y units."""
    Xc = X - X.mean(axis=0)
    Yc = Y - Y.mean(axis=0)
    nx2 = float((Xc ** 2).sum())
    if nx2 <= 1e-12:
        return np.linalg.norm(Yc, axis=1)
    U, S, Vt = np.linalg.svd(Xc.T @ Yc)
    R = U @ Vt
    s = float(S.sum()) / nx2
    return np.linalg.norm(s * Xc @ R - Yc, axis=1)


def _mirror_pair(ka: str, kb: str, oa: dict, ob: dict, ca, cb, p: float) -> bool:
    """Horizontal mirror images: same transistor kind, same row (0.35 pitch), apart in x, opposite gate sides, same
    drain direction."""
    if ka != kb or ka not in TRANSISTORS:
        return False
    if abs(ca[1] - cb[1]) > TIE * p or abs(ca[0] - cb[0]) <= TIE * p:
        return False
    if not oa.get("gate") or not ob.get("gate") or oa["gate"] == ob["gate"]:
        return False
    if oa.get("drain") and ob.get("drain") and oa["drain"] != ob["drain"]:
        return False
    return True


def _facing(left: dict, right: dict) -> str | None:
    """'inward' (the two gates face each other) or 'outward' of a mirror pair, from the descriptors of its left and
    right device; None when either has no gate side. A global left / right flip keeps the facing."""
    gl, gr = left.get("gate"), right.get("gate")
    if not gl or not gr or gl == gr:
        return None
    return "inward" if (gl, gr) == ("R", "L") else "outward" if (gl, gr) == ("L", "R") else None


NET_TERMS = ("orient_inv", "pair_recall", "port_side", "label_f1")    # the DF-X terms that depend on the net map


def _net_terms(pc: _Prep, pr: _Prep, common: list, nmap: dict, version: int = DFX_VERSION) -> dict:
    """The terms that depend on the net correspondence: orientation (pin roles matched through the net map), mirror
    pairs, port / marker sides, label decisions (under DF-X `version`)."""
    cand, ref = pc.d, pr.d
    out: dict = {}
    remap = {}
    for c, r in common:
        cv, rv = orient_view(cand.devices[c], version), orient_view(ref.devices[r], version)
        remap[c] = _renamed(cv, _role_map(cv, rv, nmap))
    cdesc = {r: orientation_descriptor(remap[c]) for c, r in common}
    rdesc = pr.descriptors(version)
    agree = agree_m = tot = 0
    for c, r in common:
        o_ref = rdesc[r]
        if not o_ref:
            continue
        tot += 1
        agree += cdesc[r] == o_ref
        agree_m += orientation_descriptor(_flip_device(remap[c])) == o_ref
    out["n_orient"] = tot
    out["orient"] = agree / tot if tot else None
    out["orient_mirror"] = agree_m / tot if tot else None
    out["orient_inv"] = max(out["orient"], out["orient_mirror"]) if tot else None

    inv = {r: c for c, r in common}
    ref_pairs = [(a, b) for a, b in pr.pairs if a in inv and b in inv]
    hit = sum(_mirror_pair(cand.devices[inv[a]].kind, cand.devices[inv[b]].kind, cdesc[a], cdesc[b],
                           pc.centers[inv[a]], pc.centers[inv[b]], pc.pitch) for a, b in ref_pairs)
    out["n_pairs_ref"] = len(ref_pairs)
    out["pair_recall"] = hit / len(ref_pairs) if ref_pairs else None
    # secondary columns, not DF-X terms (review r7-llm): over the reference's NEIGHBOUR mirror pairs, the share the
    # candidate draws as mirror images (pair_mirror_nbr, any facing) and with the reference's facing (pair_facing).
    # pair_recall counts every same-row combination and any facing, so it cannot tell a facing convention from mirroring
    nbr = [(a, b, f) for (a, b), f in pr.nbr_pairs.items() if a in inv and b in inv and f]
    mir = fac = 0
    for a, b, f in nbr:
        ca, cb = inv[a], inv[b]
        if not _mirror_pair(cand.devices[ca].kind, cand.devices[cb].kind, cdesc[a], cdesc[b], pc.centers[ca],
                            pc.centers[cb], pc.pitch):
            continue
        mir += 1
        lo, hi = (a, b) if pc.centers[ca][0] < pc.centers[cb][0] else (b, a)
        fac += _facing(cdesc[lo], cdesc[hi]) == f
    out["n_pairs_nbr_ref"] = len(nbr)
    out["pair_mirror_nbr"] = mir / len(nbr) if nbr else None
    out["pair_facing"] = fac / len(nbr) if nbr else None

    ref_sides = {n: s - {"I"} for n, s in pr.sides.items() if s - {"I"}}
    hit = hit_m = 0
    inv_net = {r: c for c, r in nmap.items()}
    for n, rs in ref_sides.items():
        cn = inv_net.get(n)
        cs = (pc.sides.get(cn) or pc.sides_any.get(cn) or set()) - {"I"} if cn is not None else set()
        hit += bool(cs & rs)
        hit_m += bool(_flip_sides(cs) & rs)
    out["n_port_nets"] = len(ref_sides)
    out["port_side"] = hit / len(ref_sides) if ref_sides else None
    out["port_side_mirror"] = hit_m / len(ref_sides) if ref_sides else None

    out["label_f1_undefined"] = None
    if pc.label_nets is None or pr.label_nets is None:
        out["label_f1"] = None
        out["label_tp"] = out["label_fp"] = out["label_fn"] = None
        out["label_f1_undefined"] = "ambiguous wire nets in " + " and ".join(
            w for w, p in (("cand", pc), ("ref", pr)) if p.label_nets is None)
        return out
    gl = {nmap.get(n, f"?{n}") for n in pc.label_nets}
    rl = pr.label_nets
    if version >= 2 and not rl:                 # nothing to recall: undefined, not 0 (v1 scored 0 with drawn labels)
        out["label_f1"] = None
        out["label_tp"], out["label_fp"], out["label_fn"] = 0, len(gl), 0
        out["label_f1_undefined"] = "no label nets in ref"
    elif gl or rl:
        tp = len(gl & rl)
        p = tp / len(gl) if gl else 1.0
        rcl = tp / len(rl) if rl else 1.0
        out["label_f1"] = 2 * p * rcl / (p + rcl) if (p + rcl) else 0.0
        out["label_tp"], out["label_fp"], out["label_fn"] = tp, len(gl - rl), len(rl - gl)
    else:
        out["label_f1"] = None
        out["label_tp"] = out["label_fp"] = out["label_fn"] = 0
    return out


def _objective(t: dict) -> float:
    return sum(t[k] for k in NET_TERMS if t.get(k) is not None)


def _complete(pc: _Prep, pr: _Prep, common: list, nmap: dict, free: list, terms: dict,
              version: int = DFX_VERSION) -> tuple[dict, dict, int]:
    """Coordinate ascent over the twin-net cells: per cell, keep the bijection with the best net-dependent terms (the
    other DF-X terms do not depend on it). Returns (net map, terms, completions tried)."""
    best_v = _objective(terms)
    cur, tried = nmap, 0
    for opts in free:
        for opt in opts:
            if all(cur.get(a) == b for a, b in opt.items()):
                continue
            trial = {**cur, **opt}
            t = _net_terms(pc, pr, common, trial, version)
            tried += 1
            v = _objective(t)
            if v > best_v + 1e-12:
                cur, best_v, terms = trial, v, t
    return cur, terms, tried


def _score(pc: _Prep, pr: _Prep, dmap: dict, nmap: dict, free: list | None = None,
           version: int = DFX_VERSION) -> dict:
    if version not in DFX_VERSIONS:
        raise ValueError(f"unknown DF-X version {version!r} (known: {DFX_VERSIONS})")
    cand, ref = pc.d, pr.d
    nmap = complete_net_map(nmap, cand, ref, dmap)
    common = sorted((c, r) for c, r in dmap.items() if c in cand.devices and r in ref.devices)
    out: dict = {"n_cand": len(cand.devices), "n_ref": len(ref.devices), "n_common": len(common),
                 "coverage": len(common) / max(1, len(ref.devices)), "pitch_cand": pc.pitch, "pitch_ref": pr.pitch}
    keys = [r for _c, r in common]
    gc = {r: pc.centers[c] for c, r in common}
    rc = {r: pr.centers[r] for _c, r in common}

    # ------------------------------------------------ order and grouping
    if len(common) >= 2:
        for axis, key, ari in ((0, "x", "col_ari"), (1, "y", "row_ari")):
            g = cluster_ranks({k: v[axis] / pc.pitch for k, v in gc.items()}, TIE)
            r = cluster_ranks({k: v[axis] / pr.pitch for k, v in rc.items()}, TIE)
            out[f"tau_{key}"] = kendall_tau_b([g[k] for k in keys], [r[k] for k in keys])
            out[ari] = adjusted_rand_index([g[k] for k in keys], [r[k] for k in keys])
    else:
        out.update(tau_x=None, tau_y=None, row_ari=None, col_ari=None)
    out["tau_x_abs"] = abs(out["tau_x"]) if out["tau_x"] is not None else None
    out["tau_y_pos"] = max(out["tau_y"], 0.0) if out["tau_y"] is not None else None

    # ------------------------------------------------ position error
    if len(common) >= 2:
        X = np.array([[gc[k][0] / pc.pitch, gc[k][1] / pc.pitch] for k in keys])
        Y = np.array([[rc[k][0] / pr.pitch, rc[k][1] / pr.pitch] for k in keys])
        res = _procrustes(X, Y)
        out["procrustes"] = float(res.mean())
        out["pck50"] = float((res <= PCK + 1e-9).mean())
    else:
        out["procrustes"] = out["pck50"] = None

    # ------------------------------------------------ net-dependent terms (best twin-net completion)
    terms = _net_terms(pc, pr, common, nmap, version)
    tried = 0
    if free:
        nmap, terms, tried = _complete(pc, pr, common, nmap, free, terms, version)
    out.update(terms)
    out["net_map"] = nmap
    out["n_twin_cells"] = len(free or ())
    out["n_completions"] = 1 + tried

    # ------------------------------------------------ wire-level ratios
    for k in ("crossings", "bends", "labels", "markers"):
        a, b = getattr(pc, k), getattr(pr, k)
        out[f"{k}_cand"], out[f"{k}_ref"] = a, b
        out[f"{k}_ratio"] = (a + 1) / (b + 1)
    for side, p in (("cand", pc), ("ref", pr)):
        out[f"wires_unknown_{side}"] = p.report["wires_unknown"]
        out[f"wires_unresolved_{side}"] = p.report["wires_unresolved"]
        out[f"wire_conflicts_{side}"] = len(p.report["wire_conflicts"])

    terms_ = [k for k in DF_TERMS if out.get(k) is not None]
    out["df_terms"] = terms_
    out["DF_X"] = sum(out[k] for k in terms_) / len(terms_) if terms_ else None
    out.update(version_fields(version))
    return out


def version_fields(version: int) -> dict:
    """The fields that name the DF-X definition a score was made under: 'dfx_version', and for version 2 the kinds
    whose control pins the orientation terms drop ('dfx_control_kinds'; a version-2 score without it was made
    before vccs / vcvs joined the switch, and scripts/r7/analyze7.py refuses it under --dfx 2)."""
    return {"dfx_version": version} | ({"dfx_control_kinds": sorted(CONTROL_PINS)} if version >= 2 else {})


def _with_v1(out: dict, s1: dict, **extra) -> dict:
    """Attach the version-1 score `s1` of the same pair to a version-2 score: DF_X_v1, and the V1_KEYS under 'v1'."""
    out["DF_X_v1"] = s1["DF_X"]
    out["v1"] = {k: s1.get(k) for k in V1_KEYS} | {"net_map_same": s1.get("net_map") == out.get("net_map")} | extra
    return out


def score(cand: Drawing, ref: Drawing, dmap: dict, version: int = DFX_VERSION) -> dict:
    """DF-X terms of `cand` against `ref` under the device map `dmap` (cand name -> ref name). Twin nets the map leaves
    interchangeable are assigned by the best completion (as in `best_score`). `version` 2 (the default) also carries
    the version-1 score (DF_X_v1, 'v1')."""
    rc, rr = _resolved(cand), _resolved(ref)
    pinned = _pinned_net_map(rc[0], rr[0], dmap)
    nmap, free = pinned if pinned is not None else (_vote_net_map(rc[0], rr[0], dmap), [])
    pc, pr = _Prep(*rc), _Prep(*rr)
    out = _score(pc, pr, dmap, nmap, free, version)
    if version >= 2:
        _with_v1(out, _score(pc, pr, dmap, nmap, free, 1))
    return out


COMPLETE_ALL = 256      # complete the twin nets of every map when the maps offer at most this many alternatives in all
COMPLETE_TOP = 8        # else only of the best maps under the default completion


def _best_map(pc: _Prep, pr: _Prep, triples: list, version: int) -> tuple[dict, int]:
    """(score, index) of the map with the highest DF-X under `version`; ties keep the earlier map."""
    n_alt = sum(len(o) - 1 for _dm, _nm, f in triples for o in f)
    if n_alt <= COMPLETE_ALL:
        scored = [_score(pc, pr, dm, nm_, f, version) for dm, nm_, f in triples]
    else:
        scored = [_score(pc, pr, dm, nm_, None, version) for dm, nm_, _f in triples]

        def val(s):
            return s["DF_X"] if s["DF_X"] is not None else -math.inf
        top = sorted(range(len(scored)), key=lambda i: (-val(scored[i]), i))[:COMPLETE_TOP]
        for i in top:
            dm, nm_, f = triples[i]
            if f:
                scored[i] = _score(pc, pr, dm, nm_, f, version)
    best, bi = None, 0
    for i, s in enumerate(scored):
        v = s["DF_X"] if s["DF_X"] is not None else -math.inf
        if best is None or v > (best["DF_X"] if best["DF_X"] is not None else -math.inf) + 1e-12:
            best, bi = s, i
    return best, bi


def best_score(cand: Drawing, ref: Drawing, max_maps: int = 64, version: int = DFX_VERSION) -> dict:
    """Score under the correspondence with the highest DF-X (ties keep the earlier map, i.e. the identity), with the
    twin nets of each map assigned by their best completion. Adds 'matched', 'map_index', 'n_maps', 'dmap',
    'corr_mode' and 'identity'. Unmatched pairs (not isomorphic) return matched=False and DF_X=None. `version` 2
    (the default) also carries the version-1 best score (DF_X_v1, 'v1' with its own map_index)."""
    rc, rr = _resolved(cand), _resolved(ref)
    info = correspond_info(rc[0], rr[0], max_maps, resolve=False)
    if not info["maps"]:
        out = {"matched": False, "DF_X": None, "n_maps": 0, "map_index": None, "dmap": None, "corr_mode": None,
               "identity": False} | version_fields(version)
        return out | ({"DF_X_v1": None} if version >= 2 else {})
    pc, pr = _Prep(*rc), _Prep(*rr)
    triples = list(zip(info["maps"], info["net_maps"], info["free_nets"]))
    best, bi = _best_map(pc, pr, triples, version)
    best.update(matched=True, map_index=bi, n_maps=len(info["maps"]), dmap=info["maps"][bi],
                corr_mode=info["mode"], identity=info["identity"])
    if version >= 2:
        b1, bi1 = _best_map(pc, pr, triples, 1)
        _with_v1(best, b1, map_index=bi1)
    return best


# ============================================================================ compactness
def compactness(d: Drawing, part_pitch_grid: float = 6.0) -> dict:
    """Compactness triple over device centres.

    pitch   reference part pitch in drawing units (`part_pitch_grid` grid steps; analog-canvas: 60 at grid 10)
    util    U = n * pitch^2 / ((dx + 4/3 pitch) * (dy + 4/3 pitch)), dx, dy = extent of the device centres
    nn_med  median nearest-neighbour distance between device centres, in grid units (d.unit)
    strip   long / short side of the device-centre box padded by 4/3 pitch (the same box as U, so a single row is
            finite)
    """
    u = d.unit if d.unit and d.unit > 0 else 10.0
    p = part_pitch_grid * u
    cs = [dev.center() for dev in d.devices.values()]
    n = len(cs)
    if n == 0:
        return {"n": 0, "pitch": p, "util": None, "nn_med": None, "strip": None, "dx": 0.0, "dy": 0.0}
    xs, ys = [c[0] for c in cs], [c[1] for c in cs]
    dx, dy = max(xs) - min(xs), max(ys) - min(ys)
    W, H = dx + 4.0 / 3.0 * p, dy + 4.0 / 3.0 * p
    nn = None
    if n >= 2:
        dists = sorted(min(math.hypot(a[0] - b[0], a[1] - b[1]) for j, b in enumerate(cs) if j != i)
                       for i, a in enumerate(cs))
        nn = dists[n // 2] / u if n % 2 else (dists[n // 2 - 1] + dists[n // 2]) / 2 / u
    return {"n": n, "pitch": p, "util": n * p * p / (W * H), "nn_med": nn, "strip": max(W, H) / min(W, H),
            "dx": dx, "dy": dy}


# ============================================================================ content-free baselines
def _local_pins(dev: DDevice) -> dict[str, tuple[float, float]]:
    """Default-orientation pin offsets in grid units (gate / base left; NMOS drain up, PMOS source up; two-terminal
    parts vertical with the first pin up)."""
    roles = list(dev.pins)
    k = dev.kind
    table = {
        "nmos": {"d": (1, -3), "g": (-2, 0), "s": (1, 3), "b": (2, 0)},
        "pmos": {"s": (1, -3), "g": (-2, 0), "d": (1, 3), "b": (2, 0)},
        "npn": {"c": (1, -3), "b": (-2, 0), "e": (1, 3)},
        "pnp": {"e": (1, -3), "b": (-2, 0), "c": (1, 3)},
    }
    if k in table and set(roles) <= set(table[k]):
        return {r: table[k][r] for r in roles}
    if len(roles) == 2:
        first = next((r for r in ("p", "a") if r in roles), sorted(roles)[0])
        second = next(r for r in roles if r != first)
        return {first: (0, -3), second: (0, 3)}
    out = {}
    half = (len(roles) + 1) // 2
    for i, r in enumerate(roles):
        side, j = (-2, i) if i < half else (2, i - half)
        out[r] = (side, -3 + 6 * (j + 1) / (max(half, len(roles) - half) + 1))
    return out


def _baseline(ref: Drawing, slots: dict, name: str, flips: dict | None = None) -> Drawing:
    u = ref.unit or 10.0
    out = Drawing(name=name, unit=u, meta={"source": "baseline", "reference": ref.name})
    for n in sorted(ref.devices):
        rd = ref.devices[n]
        cx, cy = slots[n]
        fh, fv = (flips or {}).get(n, (False, False))
        pins = {}
        for r, (lx, ly) in _local_pins(rd).items():
            lx, ly = (-lx if fh else lx), (-ly if fv else ly)
            pins[r] = DPin(r, cx + lx * u, cy + ly * u, rd.pins[r].net)
        w = 2 if rd.kind in TRANSISTORS else 1
        out.devices[n] = DDevice(n, rd.kind, cx, cy, 180 if fv else 0, fh, pins,
                                 (cx - w * u, cy - 3 * u, cx + w * u, cy + 3 * u), rd.model, dict(rd.params), "default")
    marked = sorted({(lab.net, lab.kind) for lab in ref.labels if lab.net and lab.kind in MARKER_KINDS})
    for net, kind in marked:
        at = sorted((dn, r, p) for dn, dev in out.devices.items() for r, p in dev.pins.items() if p.net == net)
        if at:
            p = at[0][2]
            out.labels.append(DLabel(net, p.x, p.y, kind, net))
    return out


def content_free_baseline(ref: Drawing, spacing_grid: float = 8.0) -> Drawing:
    """The reference's devices on a near-square grid in name order, default orientation, no wires; one marker per
    marked reference net at its first pin."""
    names = sorted(ref.devices)
    u = ref.unit or 10.0
    w = max(1, math.ceil(math.sqrt(len(names))))
    slots = {n: ((i % w) * spacing_grid * u, (i // w) * spacing_grid * u) for i, n in enumerate(names)}
    return _baseline(ref, slots, f"{ref.name}#grid")


def random_baseline(ref: Drawing, seed: int = 0) -> Drawing:
    """The reference's devices randomly permuted over the reference's own device slots, each randomly flipped
    left/right and up/down; no wires; one marker per marked reference net at its first pin."""
    rng = random.Random(seed)
    names = sorted(ref.devices)
    slots_list = [ref.devices[n].center() for n in names]
    perm = names[:]
    rng.shuffle(perm)
    slots = dict(zip(perm, slots_list))
    flips = {n: (rng.random() < 0.5, rng.random() < 0.5) for n in names}
    return _baseline(ref, slots, f"{ref.name}#random{seed}", flips)


def mirror_drawing(d: Drawing) -> Drawing:
    """Global left/right mirror image of a drawing (x negated everywhere)."""
    out = Drawing(name=f"{d.name}#mirror", unit=d.unit, meta=dict(d.meta))
    for n, dev in d.devices.items():
        out.devices[n] = _flip_device(dev)
    out.wires = [DWire(w.net, [(-x, y) for x, y in w.pts]) for w in d.wires]
    out.junctions = [(-x, y, n) for x, y, n in d.junctions]
    out.labels = [DLabel(lab.net, -lab.x, lab.y, lab.kind, lab.text, lab.direction) for lab in d.labels]
    return out


__all__ = ["correspond", "correspond_info", "net_map", "complete_net_map", "score", "best_score", "compactness",
           "content_free_baseline", "random_baseline", "mirror_drawing", "connectivity_graph", "kendall_tau_b",
           "adjusted_rand_index", "cluster_ranks", "pitch", "orient_view", "DF_TERMS", "NET_TERMS", "TIE", "TIERS",
           "DFX_VERSION", "DFX_VERSIONS", "CONTROL_PINS", "version_fields"]
