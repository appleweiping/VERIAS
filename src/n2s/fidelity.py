"""Official-drawing fidelity suite DF-X (round 7), on the editor-neutral drawing IR.

Compares a candidate drawing with an official (reference) drawing of the same circuit.

1. `correspond(cand, ref)`: device maps cand -> ref from an anonymous device-net isomorphism of the two drawings' own
   connectivity. Device kinds are node colours; nets are coloured by class (ground / supply / signal, from the net
   name and from ground / power markers); edge labels are pin-role multisets with MOS drain/source merged and the two
   ends of two-terminal parts interchangeable; MOS bodies are dropped when either drawing lacks them. Symmetric
   circuits have several maps (automorphisms); up to `max_maps` distinct device maps are enumerated, the identity map
   first when the names already match. If the drawings are not isomorphic the result is [] (an unmatched pair).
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
                        same drain direction) that are mirror pairs in the candidate too
     procrustes, pck50  similarity fit (scale, rotation, reflection, translation) of the pitch-normalised centres:
                        mean residual in reference pitches, share of devices within 0.5 pitch
     port_side          share of reference port / power / ground nets drawn on a common side (L R T B, within the
                        drawing's device extent, thresholds 0.22 / 0.78) in the candidate
     label_f1           F1 of the label nets (`drawing.label_nets`) through the net correspondence
     crossings / bends / labels / markers: counts of each drawing and add-one smoothed ratios cand/ref
   DF_X = mean of the defined terms among [tau_x_abs, max(tau_y, 0), row_ari, col_ari, orient_inv, pair_recall,
   port_side, label_f1] (pair_recall undefined when the reference has no pairs, label_f1 when neither drawing has
   label nets, port_side when the reference shows no port / marker on a side).
3. `best_score(cand, ref)`: the map with the highest DF-X (ties keep the earlier map, i.e. the identity).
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
from itertools import combinations

import networkx as nx
import numpy as np

from .drawcheck import bend_points, crossing_points
from .drawing import DDevice, DLabel, DPin, Drawing, DWire, label_nets, orientation_descriptor
from .netlist import TWO_TERMINAL, is_ground_by_name, is_supply_by_name

TIE = 0.35                          # row / column gap tolerance in device pitches
SIDE_LO, SIDE_HI = 0.22, 0.78       # side thresholds on the normalised device extent
PCK = 0.5                           # PCK radius in reference pitches
MOS = ("nmos", "pmos")
TRANSISTORS = ("nmos", "pmos", "npn", "pnp")
DF_TERMS = ("tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1")
MARKER_KINDS = ("port", "power", "ground")
# correspondence modes, tried in order: net classes from names + markers, from names only, none
MODES = ("names+markers", "names", "none")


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


def _net_classes(d: Drawing, mode: str) -> dict:
    cls: dict[str, str] = {}
    if mode == "none":
        return cls
    for n in d.nets():
        if is_ground_by_name(n):
            cls[n] = "gnd"
        elif is_supply_by_name(n):
            cls[n] = "vdd"
    if mode == "names+markers":
        for lab in d.labels:
            if lab.net and lab.kind == "ground":
                cls[lab.net] = "gnd"
            elif lab.net and lab.kind == "power" and cls.get(lab.net) != "gnd":
                cls[lab.net] = "vdd"
    return cls


def connectivity_graph(d: Drawing, mode: str = "names+markers", drop_bodies: bool = False) -> nx.Graph:
    """Device-net graph of a drawing's own connectivity (nodes inserted in sorted order for determinism)."""
    g = nx.Graph()
    cls = _net_classes(d, mode)
    for dev in sorted(d.devices.values(), key=lambda x: x.name):
        kind = dev.kind
        if kind == "subckt":
            kind = "subckt" if mode == "none" else f"subckt:{(dev.model or '').lower()}"
        g.add_node(("D", dev.name), label=kind, bip=0, name=dev.name)
    for dev in sorted(d.devices.values(), key=lambda x: x.name):
        roles = [r for r, p in dev.pins.items() if p.net and not (drop_bodies and dev.kind in MOS and r == "b")]
        two_pin = len(dev.pins) == 2 and set(dev.pins) in ({"p", "n"}, {"a", "k"})
        for r in sorted(roles):
            net = dev.pins[r].net
            nn = ("N", net)
            if nn not in g:
                g.add_node(nn, label=cls.get(net, "sig"), bip=1, name=net)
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


def _verify(ga: nx.Graph, gb: nx.Graph, m: dict) -> bool:
    for n in ga.nodes:
        if ga.nodes[n]["label"] != gb.nodes[m[n]]["label"]:
            return False
    for u, v, dat in ga.edges(data=True):
        if not gb.has_edge(m[u], m[v]) or gb[m[u]][m[v]]["rl"] != dat["rl"]:
            return False
    return True


def _isomorphisms(ga: nx.Graph, gb: nx.Graph, max_maps: int, pin: dict | None = None, budget: int = 0) -> list:
    """Up to `max_maps` isomorphisms ga -> gb with distinct device maps, by individualization-refinement (as in
    nauty): refine jointly, individualize one node of the smallest non-singleton device cell against every candidate
    of the same colour, recurse. Once every device is fixed, one net completion suffices. `pin` (cand device ->
    ref device) restricts the search to the isomorphisms extending it. `budget` caps the refinement calls."""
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
        multi = [c for c, vs in cellsA.items() if len(vs) > 1]
        if not multi:
            m = {cellsA[c][0]: cellsB[c][0] for c in cellsA}
            if _verify(ga, gb, m):
                out.append(m)
                return True
            return False
        dev_cells = [c for c in multi if cellsA[c][0][0] == "D"]
        branch = bool(dev_cells)
        target = min(dev_cells or multi, key=lambda c: (len(cellsA[c]), c))
        a = min(cellsA[target], key=_nkey)
        fresh = max(max(colA.values()), max(colB.values())) + 1
        found = False
        for b in sorted(cellsB[target], key=_nkey):
            ok = search({**colA, a: fresh}, {**colB, b: fresh})
            found = found or ok
            if len(out) >= max_maps or left[0] < 0 or (ok and not branch):
                break
        return found

    if not adjA:
        return [{}]
    search(colA, colB)
    return out


def _split(mapping: dict) -> tuple[dict, dict]:
    dmap = {a[1]: b[1] for a, b in mapping.items() if a[0] == "D"}
    nmap = {a[1]: b[1] for a, b in mapping.items() if a[0] == "N"}
    return dmap, nmap


def _pinned(ga: nx.Graph, gb: nx.Graph, dmap: dict):
    """The isomorphism that maps devices exactly as `dmap` does (None if there is none)."""
    if set(dmap) != {n[1] for n in ga if n[0] == "D"}:
        return None
    ms = _isomorphisms(ga, gb, 1, pin=dmap)
    return ms[0] if ms else None


def correspond_info(cand: Drawing, ref: Drawing, max_maps: int = 64) -> dict:
    """{'maps': [dmap], 'net_maps': [nmap], 'mode': str | None, 'identity': bool, 'drop_bodies': bool}."""
    drop = _drop_bodies(cand, ref)
    names_match = (set(cand.devices) == set(ref.devices) and
                   all(cand.devices[n].kind == ref.devices[n].kind for n in cand.devices))
    for mode in MODES:
        ga = connectivity_graph(cand, mode, drop)
        gb = connectivity_graph(ref, mode, drop)
        found = _isomorphisms(ga, gb, max_maps)
        if not found:
            continue
        maps, nmaps, seen = [], [], set()
        identity = False
        if names_match:
            m = _pinned(ga, gb, {n: n for n in cand.devices})
            if m is not None:
                dm, nm_ = _split(m)
                maps.append(dm)
                nmaps.append(nm_)
                seen.add(tuple(sorted(dm.items())))
                identity = True
        for m in found:
            dm, nm_ = _split(m)
            k = tuple(sorted(dm.items()))
            if k not in seen and len(maps) < max_maps:
                seen.add(k)
                maps.append(dm)
                nmaps.append(nm_)
        return {"maps": maps, "net_maps": nmaps, "mode": mode, "identity": identity, "drop_bodies": drop}
    return {"maps": [], "net_maps": [], "mode": None, "identity": False, "drop_bodies": drop}


def correspond(cand: Drawing, ref: Drawing, max_maps: int = 64) -> list[dict]:
    """Device maps cand -> ref (identity first when names already match); [] if the drawings are not isomorphic."""
    return correspond_info(cand, ref, max_maps)["maps"]


def net_map(cand: Drawing, ref: Drawing, dmap: dict) -> dict:
    """Net correspondence cand -> ref implied by a device map: the isomorphism pinned to `dmap` when there is one,
    else a vote over corresponding pins (same role)."""
    drop = _drop_bodies(cand, ref)
    for mode in MODES:
        ga = connectivity_graph(cand, mode, drop)
        gb = connectivity_graph(ref, mode, drop)
        if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
            continue
        m = _pinned(ga, gb, dmap)
        if m is not None:
            return _split(m)[1]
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


def _all_nets(d: Drawing) -> set:
    out = set(d.nets())
    out.update(w.net for w in d.wires if w.net)
    out.update(lab.net for lab in d.labels if lab.net)
    out.update(j[2] for j in d.junctions if j[2])
    return out


def complete_net_map(nmap: dict, cand: Drawing, ref: Drawing) -> dict:
    """Extend a net map with same-name nets for the nets outside the isomorphism (label-only nets, body-only nets of
    dropped bodies, drawings without pin nets), keeping it injective."""
    out = dict(nmap)
    used = set(out.values())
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
    """Map-independent quantities of one drawing."""

    def __init__(self, d: Drawing):
        self.d = d
        self.centers = {n: dev.center() for n, dev in d.devices.items()}
        self.pitch = pitch(self.centers, fallback=6.0 * (d.unit or 10.0))
        self.ext = _extent(self.centers, self.pitch)
        self.label_nets = label_nets(d)
        self.sides: dict[str, set] = {}
        self.sides_any: dict[str, set] = {}
        for lab in d.labels:
            if not lab.net:
                continue
            s = _side(lab.x, lab.y, self.ext)
            self.sides_any.setdefault(lab.net, set()).add(s)
            if lab.kind in MARKER_KINDS:
                self.sides.setdefault(lab.net, set()).add(s)
        self.desc = {n: orientation_descriptor(dev) for n, dev in d.devices.items()}
        self.pairs = [(a, b) for a, b in combinations(sorted(d.devices), 2)
                      if _mirror_pair(d.devices[a].kind, d.devices[b].kind, self.desc[a], self.desc[b],
                                      self.centers[a], self.centers[b], self.pitch)]
        self.crossings = len(crossing_points(d))
        self.bends = len(bend_points(d))
        self.labels = sum(lab.kind == "net" for lab in d.labels)
        self.markers = sum(lab.kind in ("power", "ground") for lab in d.labels)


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


def _score(pc: _Prep, pr: _Prep, dmap: dict, nmap: dict) -> dict:
    cand, ref = pc.d, pr.d
    nmap = complete_net_map(nmap, cand, ref)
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

    # ------------------------------------------------ orientation (roles matched through the net map)
    remap = {c: _renamed(cand.devices[c], _role_map(cand.devices[c], ref.devices[r], nmap)) for c, r in common}
    cdesc = {r: orientation_descriptor(remap[c]) for c, r in common}
    agree = agree_m = tot = 0
    for c, r in common:
        o_ref = pr.desc[r]
        if not o_ref:
            continue
        tot += 1
        agree += cdesc[r] == o_ref
        agree_m += orientation_descriptor(_flip_device(remap[c])) == o_ref
    out["n_orient"] = tot
    out["orient"] = agree / tot if tot else None
    out["orient_mirror"] = agree_m / tot if tot else None
    out["orient_inv"] = max(out["orient"], out["orient_mirror"]) if tot else None

    # ------------------------------------------------ mirror pairs
    inv = {r: c for c, r in common}
    ref_pairs = [(a, b) for a, b in pr.pairs if a in inv and b in inv]
    hit = sum(_mirror_pair(cand.devices[inv[a]].kind, cand.devices[inv[b]].kind, cdesc[a], cdesc[b], gc[a], gc[b],
                           pc.pitch) for a, b in ref_pairs)
    out["n_pairs_ref"] = len(ref_pairs)
    out["pair_recall"] = hit / len(ref_pairs) if ref_pairs else None

    # ------------------------------------------------ position error
    if len(common) >= 2:
        X = np.array([[gc[k][0] / pc.pitch, gc[k][1] / pc.pitch] for k in keys])
        Y = np.array([[rc[k][0] / pr.pitch, rc[k][1] / pr.pitch] for k in keys])
        res = _procrustes(X, Y)
        out["procrustes"] = float(res.mean())
        out["pck50"] = float((res <= PCK + 1e-9).mean())
    else:
        out["procrustes"] = out["pck50"] = None

    # ------------------------------------------------ port / marker sides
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

    # ------------------------------------------------ label decisions
    gl = {nmap.get(n, f"?{n}") for n in pc.label_nets}
    rl = pr.label_nets
    if gl or rl:
        tp = len(gl & rl)
        p = tp / len(gl) if gl else 1.0
        rcl = tp / len(rl) if rl else 1.0
        out["label_f1"] = 2 * p * rcl / (p + rcl) if (p + rcl) else 0.0
        out["label_tp"], out["label_fp"], out["label_fn"] = tp, len(gl - rl), len(rl - gl)
    else:
        out["label_f1"] = None
        out["label_tp"] = out["label_fp"] = out["label_fn"] = 0

    # ------------------------------------------------ wire-level ratios
    for k in ("crossings", "bends", "labels", "markers"):
        a, b = getattr(pc, k), getattr(pr, k)
        out[f"{k}_cand"], out[f"{k}_ref"] = a, b
        out[f"{k}_ratio"] = (a + 1) / (b + 1)

    terms = [k for k in DF_TERMS if out.get(k) is not None]
    out["df_terms"] = terms
    out["DF_X"] = sum(out[k] for k in terms) / len(terms) if terms else None
    return out


def score(cand: Drawing, ref: Drawing, dmap: dict) -> dict:
    """DF-X terms of `cand` against `ref` under the device map `dmap` (cand name -> ref name)."""
    return _score(_Prep(cand), _Prep(ref), dmap, net_map(cand, ref, dmap))


def best_score(cand: Drawing, ref: Drawing, max_maps: int = 64) -> dict:
    """Score under the correspondence with the highest DF-X. Adds 'matched', 'map_index', 'n_maps', 'dmap',
    'corr_mode' and 'identity'. Unmatched pairs (not isomorphic) return matched=False and DF_X=None."""
    info = correspond_info(cand, ref, max_maps)
    if not info["maps"]:
        return {"matched": False, "DF_X": None, "n_maps": 0, "map_index": None, "dmap": None, "corr_mode": None,
                "identity": False}
    pc, pr = _Prep(cand), _Prep(ref)
    best, bi = None, 0
    for i, (dm, nm_) in enumerate(zip(info["maps"], info["net_maps"])):
        s = _score(pc, pr, dm, nm_)
        v = s["DF_X"] if s["DF_X"] is not None else -math.inf
        if best is None or v > (best["DF_X"] if best["DF_X"] is not None else -math.inf) + 1e-12:
            best, bi = s, i
    best.update(matched=True, map_index=bi, n_maps=len(info["maps"]), dmap=info["maps"][bi],
                corr_mode=info["mode"], identity=info["identity"])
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
           "adjusted_rand_index", "cluster_ranks", "pitch", "DF_TERMS", "TIE"]
