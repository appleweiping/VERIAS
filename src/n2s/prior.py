"""Learned drawing prior (round 7, contribution C1).

Conventions are learned from official (designer) drawings of the development split, not hand-written:

  * pairwise placement relations between devices: vertical (above / same row / below) and horizontal
    (left / same column / right), predicted from circuit-only features;
  * label decisions per net (drawn as a wire tree vs. joined by name with net labels / markers).

The placement relations enter the CP-SAT placer (`place.py`) as weighted soft relations `[a, op, b, w]`, with
weight proportional to the predicted log-odds; the label prior ranks nets for `realize(label_nets=...)`.

Features use only the netlist (device kinds, terminal roles, rail/port classes of nets, recognised structures,
signal-flow depth, rail level, and the order of device names). Labels come from the reference drawing's device
centres normalised by its device pitch (row/column tie 0.35 pitch, as in the DF metric).
"""
from __future__ import annotations

import math
import pickle
import re
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from .netlist import Circuit, is_ground, is_supply
from .recognize import classify_port, recognize

KINDS = ["nmos", "pmos", "npn", "pnp", "res", "cap", "ind", "diode", "vsrc", "isrc", "ctrl", "switch", "block"]
CTRL_ROLE = {"nmos": "g", "pmos": "g", "npn": "b", "pnp": "b"}
TOP_ROLE = {"nmos": "d", "pmos": "s", "npn": "c", "pnp": "e"}
PCLS = ["in", "out", "bias", "clk", "other", "internal", "rail"]
TIE = 0.35


def _kind(k: str) -> str:
    if k in KINDS:
        return k
    if k in ("vcvs", "vccs", "cccs", "ccvs"):
        return "ctrl"
    return "block"


def _pcls(net: str | None) -> str:
    if net is None:
        return "internal"
    c = classify_port(net)
    return "internal" if c is None else c


def _name_num(name: str) -> float:
    m = re.findall(r"\d+", name)
    return float(m[-1]) if m else -1.0


def _onehot(v, cats):
    return [1.0 if v == c else 0.0 for c in cats]


@dataclass
class CircuitFeatures:
    names: list
    U: np.ndarray                          # unary features, one row per device
    idx: dict
    nbr: dict                              # device -> set of devices sharing a non-rail net
    role_nets: dict                        # device -> {role: net}
    struct: dict = field(default_factory=dict)


def circuit_features(c: Circuit, st=None) -> CircuitFeatures:
    from .place import analyze_devices

    st = st or recognize(c)
    infos, lvl = analyze_devices(c)
    maxl = max([v for v in lvl.values() if v < 10 ** 5] + [1])

    def L(net):
        if net is None:
            return 0.5
        if is_supply(net):
            return 0.0
        if is_ground(net):
            return 1.0
        v = lvl.get(net)
        return 0.5 if v is None else min(1.0, v / maxl)

    # signal-flow depth from input-port nets through control pin -> channel/other pins
    depth = {}
    q = deque()
    for d in c.devices:
        for n in d.pins.values():
            if _pcls(n) == "in" and n not in depth:
                depth[n] = 0
                q.append(n)
    ctrl_of = {d.name: d.pins.get(CTRL_ROLE.get(d.kind, ""), None) for d in c.devices}
    by_net: dict = {}
    for d in c.devices:
        for n in set(d.pins.values()):
            by_net.setdefault(n, []).append(d)
    while q:
        n = q.popleft()
        if is_ground(n) or is_supply(n):
            continue
        for d in by_net.get(n, []):
            cn = ctrl_of.get(d.name)
            if cn is not None and cn != n:
                continue  # only propagate through a device's control input (or any pin of a passive)
            for m in set(d.pins.values()):
                if m not in depth and not (is_ground(m) or is_supply(m)):
                    depth[m] = depth[n] + 1
                    q.append(m)
    maxd = max(list(depth.values()) + [1])

    diff = {}
    for i, t in enumerate(st.diff_pairs):
        a, b = t[0], t[1]
        lo, hi = sorted([a, b], key=lambda s: (_name_num(s), s))
        diff[lo], diff[hi] = (i, 0), (i, 1)
    mir = {}
    for i, m in enumerate(st.mirrors):
        devs = m[0] if isinstance(m, (list, tuple)) and m and isinstance(m[0], (list, tuple, set)) else m
        diode = m[2] if isinstance(m, (list, tuple)) and len(m) > 2 else None
        for d in (devs if isinstance(devs, (list, tuple, set)) else []):
            mir[d] = (i, 1 if d == diode else 0)
    casc_lo = {a for a, b in st.cascodes}
    casc_hi = {b for a, b in st.cascodes}
    cross = {x for t in st.cross_coupled for x in t}
    inv = {x for t in st.inverters for x in t}
    tails = set(st.tails)
    symp = {}
    for i, (a, b) in enumerate(st.sym_pairs):
        symp[a], symp[b] = i, i
    selfs = set(st.self_sym)

    nums = sorted({_name_num(d.name) for d in c.devices})
    rank = {v: (k / max(1, len(nums) - 1)) for k, v in enumerate(nums)}

    names = [d.name for d in c.devices]
    rows = []
    role_nets = {}
    for d in c.devices:
        k = _kind(d.kind)
        inf = infos.get(d.name)
        up, lo = (inf.upper, inf.lower) if inf else (None, None)
        cn = d.pins.get(CTRL_ROLE.get(d.kind, ""), None)
        tn = d.pins.get(TOP_ROLE.get(d.kind, ""), None)
        nets = set(d.pins.values())
        dep = min([depth[n] for n in nets if n in depth] + [maxd + 1]) / (maxd + 1)
        row = []
        row += _onehot(k, KINDS)
        row += [1.0 if d.kind in ("nmos", "npn") else (-1.0 if d.kind in ("pmos", "pnp") else 0.0)]
        row += [L(up), L(lo), 1.0 if inf is not None and inf.vertical else 0.0]
        row += [1.0 if up is not None and is_supply(up) else 0.0, 1.0 if lo is not None and is_ground(lo) else 0.0]
        row += _onehot(_pcls(cn) if cn is not None else "none", PCLS)
        row += _onehot(_pcls(tn) if tn is not None else "none", PCLS)
        row += [1.0 if any(_pcls(n) == "in" for n in nets) else 0.0, 1.0 if any(_pcls(n) == "out" for n in nets) else 0.0]
        row += [1.0 if cn is not None and cn == d.pins.get("d", d.pins.get("c")) else 0.0]   # diode-connected
        row += [1.0 if d.name in diff else 0.0, float(diff[d.name][1]) if d.name in diff else -1.0]
        row += [1.0 if d.name in mir else 0.0, float(mir[d.name][1]) if d.name in mir else -1.0]
        row += [1.0 if d.name in casc_lo else 0.0, 1.0 if d.name in casc_hi else 0.0, 1.0 if d.name in cross else 0.0,
                1.0 if d.name in inv else 0.0, 1.0 if d.name in tails else 0.0, 1.0 if d.name in symp else 0.0,
                1.0 if d.name in selfs else 0.0]
        row += [dep, rank.get(_name_num(d.name), 0.0), float(len(nets)), float(len(c.devices))]
        rows.append(row)
        role_nets[d.name] = dict(d.pins)
    U = np.array(rows, dtype=float)
    nbr = {n: set() for n in names}
    for n, ds in by_net.items():
        if is_ground(n) or is_supply(n):
            continue
        for a in ds:
            for b in ds:
                if a.name != b.name:
                    nbr[a.name].add(b.name)
    struct = {"diff": diff, "mir": mir, "casc": set(st.cascodes), "symp": symp}
    return CircuitFeatures(names, U, {n: i for i, n in enumerate(names)}, nbr, role_nets, struct)


def _role_class(kind: str, role: str) -> str:
    if role == CTRL_ROLE.get(kind):
        return "ctl"
    if role == "b" and kind in ("nmos", "pmos"):
        return "body"
    return "chan"


RP = ["ctl-ctl", "ctl-chan", "chan-ctl", "chan-chan", "body"]


def pair_vector(cf: CircuitFeatures, c: Circuit, a: str, b: str, kinds: dict) -> np.ndarray:
    ia, ib = cf.idx[a], cf.idx[b]
    ua, ub = cf.U[ia], cf.U[ib]
    shared = []
    ra, rb = cf.role_nets[a], cf.role_nets[b]
    rp = dict.fromkeys(RP, 0.0)
    rail_shared = 0.0
    for r1, n1 in ra.items():
        for r2, n2 in rb.items():
            if n1 != n2:
                continue
            if is_ground(n1) or is_supply(n1):
                rail_shared = 1.0
                continue
            c1, c2 = _role_class(kinds[a], r1), _role_class(kinds[b], r2)
            key = "body" if "body" in (c1, c2) else f"{c1}-{c2}"
            rp[key] += 1.0
            shared.append(n1)
    hop = 1.0 if b in cf.nbr[a] else (2.0 if cf.nbr[a] & cf.nbr[b] else 3.0)
    s = cf.struct
    same_diff = 1.0 if a in s["diff"] and b in s["diff"] and s["diff"][a][0] == s["diff"][b][0] else 0.0
    same_mir = 1.0 if a in s["mir"] and b in s["mir"] and s["mir"][a][0] == s["mir"][b][0] else 0.0
    casc_ab = 1.0 if (a, b) in s["casc"] else (-1.0 if (b, a) in s["casc"] else 0.0)
    same_sym = 1.0 if a in s["symp"] and b in s["symp"] and s["symp"][a] == s["symp"][b] else 0.0
    na, nb = _name_num(a), _name_num(b)
    extra = [rp[k] for k in RP] + [rail_shared, hop, same_diff, same_mir, casc_ab, same_sym,
                                   1.0 if na < nb else (-1.0 if na > nb else 0.0),
                                   1.0 if re.sub(r"\d+", "", a).lower() == re.sub(r"\d+", "", b).lower() else 0.0]
    return np.concatenate([ua, ub, ua - ub, np.array(extra)])


# ----------------------------------------------------------------------------- labels from a reference drawing
def reference_slots(ref, names) -> dict:
    """Device centres of the official drawing normalised by its pitch (median nearest-neighbour distance)."""
    cen = {}
    for n in names:
        d = ref.devices.get(n)
        if d is not None:
            cen[n] = d.center()
    if len(cen) < 2:
        return {}
    pts = np.array(list(cen.values()))
    dmat = np.sqrt(((pts[:, None, :] - pts[None, :, :]) ** 2).sum(-1))
    np.fill_diagonal(dmat, np.inf)
    pitch = float(np.median(dmat.min(1)))
    pitch = pitch if pitch > 1e-9 else 1.0
    return {n: (x / pitch, y / pitch) for n, (x, y) in cen.items()}


def rel_labels(pa, pb) -> tuple[int, int]:
    """(x_class, y_class): x 0 = a left of b, 1 = same column, 2 = a right of b; y 0 = a above b, 1 = same row,
    2 = a below b (screen coordinates, y down)."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    xc = 1 if abs(dx) < TIE else (0 if dx > 0 else 2)
    yc = 1 if abs(dy) < TIE else (0 if dy > 0 else 2)
    return xc, yc


def candidate_pairs(cf: CircuitFeatures, max_pairs: int = 4000, rng=None):
    names = cf.names
    out = []
    if len(names) > 120:
        idx_m = cf.idx
        for a in names:
            ia = idx_m[a]
            for b in sorted(cf.nbr[a]):
                if idx_m[b] > ia:
                    out.append((a, b))
    else:
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if b in cf.nbr[a] or (cf.nbr[a] & cf.nbr[b]):
                    out.append((a, b))
    if len(out) > max_pairs:
        rng = rng or np.random.default_rng(0)
        sel = rng.choice(len(out), max_pairs, replace=False)
        out = [out[k] for k in sorted(sel)]
    return out


def pair_dataset(c: Circuit, ref, st=None):
    cf = circuit_features(c, st)
    pos = reference_slots(ref, cf.names)
    kinds = {d.name: d.kind for d in c.devices}
    X, yx, yy = [], [], []
    for a, b in candidate_pairs(cf):
        if a not in pos or b not in pos:
            continue
        xc, yc = rel_labels(pos[a], pos[b])
        X.append(pair_vector(cf, c, a, b, kinds))
        yx.append(xc)
        yy.append(yc)
        # symmetric augmentation
        X.append(pair_vector(cf, c, b, a, kinds))
        yx.append(2 - xc)
        yy.append(2 - yc)
    return X, yx, yy


# ----------------------------------------------------------------------------- the model
class LayoutPrior:
    """Two 3-class gradient-boosted classifiers (x relation, y relation) over device pairs."""

    def __init__(self, max_iter: int = 300, learning_rate: float = 0.08, seed: int = 0):
        from sklearn.ensemble import HistGradientBoostingClassifier

        self.mx = HistGradientBoostingClassifier(max_iter=max_iter, learning_rate=learning_rate, random_state=seed)
        self.my = HistGradientBoostingClassifier(max_iter=max_iter, learning_rate=learning_rate, random_state=seed)
        self.meta: dict = {}

    def fit(self, pairs):
        """pairs: iterable of (Circuit, reference Drawing)."""
        X, yx, yy = [], [], []
        n = 0
        for c, ref in pairs:
            try:
                a, bx, by = pair_dataset(c, ref)
            except Exception:  # noqa: BLE001 - a malformed circuit should not stop training; counted below
                continue
            X += a
            yx += bx
            yy += by
            n += 1
        X = np.array(X)
        self.mx.fit(X, np.array(yx))
        self.my.fit(X, np.array(yy))
        self.meta = {"circuits": n, "pairs": len(X)}
        return self

    def predict_pairs(self, c: Circuit, st=None):
        cf = circuit_features(c, st)
        kinds = {d.name: d.kind for d in c.devices}
        prs = candidate_pairs(cf)
        if not prs:
            return []
        X = np.array([pair_vector(cf, c, a, b, kinds) for a, b in prs])
        px = self.mx.predict_proba(X)
        py = self.my.predict_proba(X)
        cx, cy = list(self.mx.classes_), list(self.my.classes_)

        def full(p, cls):
            out = np.zeros((len(p), 3))
            for j, k in enumerate(cls):
                out[:, int(k)] = p[:, j]
            return out

        fx, fy = full(px, cx), full(py, cy)
        return [(a, b, fx[i], fy[i]) for i, (a, b) in enumerate(prs)]

    def relations(self, c: Circuit, st=None, tau: float = 0.7, scale: float = 6.0, wmax: int = 40):
        """Soft relations for the placer: [a, op, b, w] with w = scale * log-odds, for predictions above tau."""
        out = []
        for a, b, px, py in self.predict_pairs(c, st):
            for probs, ops in ((px, ("left_of", "same_col", "right_of")), (py, ("above", "same_row", "below"))):
                k = int(np.argmax(probs))
                p = float(probs[k])
                if p < tau:
                    continue
                w = int(min(wmax, max(1, round(scale * math.log(p / max(1e-6, 1 - p))))))
                out.append([a, ops[k], b, w])
        return out

    def save(self, path):
        with open(path, "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load(path) -> "LayoutPrior":
        with open(path, "rb") as f:
            return pickle.load(f)
