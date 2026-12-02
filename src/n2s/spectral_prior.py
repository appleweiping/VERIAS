"""Equivariant Spectral-Convention Prior (VERIAS Component C1).

Replaces raw device-index naming features with permutation-invariant physical and topological invariants:
  1. Grounded Conductance Laplacian Potential `v in [0, 1]` solving `L_II v_I = -L_IB v_B` with Dirichlet boundaries
     `v(VDD) = 0`, `v(VSS/GND) = 1`, capturing analog supply-to-ground potential tiers without heuristic BFS breaks;
  2. Signal-Flow Harmonic Potential `h in [0, 1]` from input/bias boundary ports (`h = 0`) to output ports (`h = 1`);
  3. Automorphism-equivariant Weisfeiler-Lehman (WL) neighborhood degree/role histograms and structural motif roles
     (`diff_pair` broken strictly by port polarity rather than SPICE device numbering, `current_mirror` diode vs.
     follower, `cascode`, `cross_coupled` latch);
  4. Multi-head gradient-boosted predictors trained exclusively on the locked `dev` split:
     - `mx`, `my`: Z2-symmetry-calibrated horizontal and vertical pairwise placement relations,
     - `mo`: canonical 2-terminal axis (`V` vs. `H`) and transistor gate-facing orientation,
     - `ml`: calibrated internal-net wire-vs-label probability `p_label(n)`.
"""
from __future__ import annotations

import math
import pickle
import re
from collections import Counter
from dataclasses import dataclass, field

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

from .netlist import Circuit, is_ground, is_supply
from .prior import CTRL_ROLE, KINDS, PCLS, RP, TIE, TOP_ROLE, _kind, _onehot, _pcls, _role_class, reference_slots, rel_labels
from .recognize import classify_port, recognize

POS_POL_RE = re.compile(
    r"(?i)(?:[a-z0-9_]*\+)|(?:^|[_\W])(?:vip|inp|vinp|v_?in_?p|in_p|vrefp|voutp|outp|p_in|pos)(?:$|[_\W\d])"
)
NEG_POL_RE = re.compile(
    r"(?i)(?:[a-z0-9_]*-)|(?:^|[_\W])(?:vim|inn|vinn|v_?in_?n|in_n|vrefn|voutn|outn|n_in|neg)(?:$|[_\W\d])"
)
_NUM_PAIR_RE = re.compile(r"(?i)^([a-z_]*?(?:in|vi|out|vo|ref)[a-z_]*)([12])$")


def _port_polarity(net: str | None, paired_map: dict[str, float] | None = None) -> float:
    """Semantic differential port polarity: -1.0 for positive/left input, +1.0 for negative/right input, 0.0 neutral."""
    if not net:
        return 0.0
    s = str(net).strip()
    if paired_map and s in paired_map:
        return paired_map[s]
    if POS_POL_RE.search(s):
        return -1.0
    if NEG_POL_RE.search(s):
        return 1.0
    return 0.0


def _circuit_port_polarities(c: Circuit) -> dict[str, float]:
    """Detect paired 1/2 differential nets (e.g. `Vin1`/`Vin2`, `Vout1`/`Vout2`) strictly from net names."""
    nets = sorted({n for d in c.devices for n in d.pins.values() if n} | set(c.ports or []))
    stems: dict[str, dict[str, str]] = {}
    for n in nets:
        s = str(n).strip()
        if POS_POL_RE.search(s) or NEG_POL_RE.search(s):
            continue
        m = _NUM_PAIR_RE.match(s)
        if m:
            stems.setdefault(m.group(1).lower(), {})[m.group(2)] = s
    out: dict[str, float] = {}
    for pair in stems.values():
        if "1" in pair and "2" in pair:
            out[pair["1"]] = -0.5
            out[pair["2"]] = 0.5
    return out



def compute_potentials(c: Circuit) -> tuple[dict, dict, dict, dict, dict]:
    """Solve grounded conductance Laplacian systems for vertical rail potential `v` and horizontal signal flow `h`.

    Returns `(v_net, h_net, v_dev, dv_dev, h_dev)` with values in `[0, 1]`.
    """
    nets = sorted({n for d in c.devices for n in d.pins.values() if n})
    if not nets:
        return {}, {}, {}, {}, {}
    n_idx = {n: i for i, n in enumerate(nets)}
    m = len(nets)

    # Conductance graph for vertical supply-to-ground potential v in [0, 1]
    adj_v: dict[tuple[int, int], float] = {}
    adj_h: dict[tuple[int, int], float] = {}

    def add_g(adj, u: str | None, v: str | None, g: float):
        if not u or not v or u == v or u not in n_idx or v not in n_idx:
            return
        iu, iv = n_idx[u], n_idx[v]
        if iu > iv:
            iu, iv = iv, iu
        adj[(iu, iv)] = adj.get((iu, iv), 0.0) + g

    for d in c.devices:
        P = d.pins
        k = d.kind
        if k in ("nmos", "pmos", "njfet", "pjfet"):
            dn, sn, gn = P.get("d"), P.get("s"), P.get("g")
            diode = gn is not None and (gn == dn or gn == sn)
            add_g(adj_v, dn, sn, 5.0 if diode else 4.0)
            add_g(adj_v, gn, dn, 0.20)
            add_g(adj_v, gn, sn, 0.20)
            add_g(adj_h, gn, dn, 2.5)
            add_g(adj_h, gn, sn, 1.5)
            add_g(adj_h, dn, sn, 1.0)
        elif k in ("npn", "pnp"):
            cn, en, bn = P.get("c"), P.get("e"), P.get("b")
            diode = bn is not None and (bn == cn or bn == en)
            add_g(adj_v, cn, en, 5.0 if diode else 4.0)
            add_g(adj_v, bn, cn, 0.20)
            add_g(adj_v, bn, en, 0.20)
            add_g(adj_h, bn, cn, 2.5)
            add_g(adj_h, bn, en, 1.5)
            add_g(adj_h, cn, en, 1.0)
        elif k in ("res", "ind", "diode", "vsrc", "isrc", "cap", "switch"):
            vals = [x for x in P.values() if x]
            if len(vals) >= 2:
                gv = 2.2 if k in ("vsrc", "isrc", "diode") else (1.5 if k in ("res", "ind") else 0.6)
                gh = 2.0 if k in ("res", "cap", "switch", "ind") else 0.8
                add_g(adj_v, vals[0], vals[1], gv)
                add_g(adj_h, vals[0], vals[1], gh)
        else:
            vals = [x for x in P.values() if x and not (is_ground(x) or is_supply(x))]
            for i in range(len(vals)):
                for j in range(i + 1, min(len(vals), i + 5)):
                    add_g(adj_v, vals[i], vals[j], 0.8)
                    add_g(adj_h, vals[i], vals[j], 1.2)

    def solve_dirichlet(adj: dict[tuple[int, int], float], fixed: dict[int, float], default: float = 0.5) -> np.ndarray:
        val = np.full(m, default, dtype=float)
        for idx_f, vf in fixed.items():
            val[idx_f] = vf
        free = [i for i in range(m) if i not in fixed]
        if not free or not adj:
            return val
        f_map = {orig: k for k, orig in enumerate(free)}
        nf = len(free)
        rows, cols, data = [], [], []
        diag = np.full(nf, 1e-4, dtype=float)  # tiny Tikhonov anchor for disconnected floating islands
        rhs = np.full(nf, 1e-4 * default, dtype=float)
        for (iu, iv), g_raw in sorted(adj.items()):
            g = round(g_raw, 10)
            u_in, v_in = iu in f_map, iv in f_map
            if u_in and v_in:
                fu, fv = f_map[iu], f_map[iv]
                diag[fu] += g
                diag[fv] += g
                rows.extend((fu, fv))
                cols.extend((fv, fu))
                data.extend((-g, -g))
            elif u_in:
                fu = f_map[iu]
                diag[fu] += g
                rhs[fu] += g * fixed[iv]
            elif v_in:
                fv = f_map[iv]
                diag[fv] += g
                rhs[fv] += g * fixed[iu]
        rows.extend(range(nf))
        cols.extend(range(nf))
        data.extend(diag)
        L = sparse.csr_matrix((data, (rows, cols)), shape=(nf, nf))
        try:
            sol = spsolve(L, rhs)
            sol = np.clip(np.nan_to_num(sol, nan=default), 0.0, 1.0)
        except Exception:  # noqa: BLE001
            sol = np.full(nf, default, dtype=float)
        for orig, k in f_map.items():
            val[orig] = round(float(sol[k]), 9)
        return val

    fixed_v = {}
    for n, i in n_idx.items():
        if is_supply(n):
            fixed_v[i] = 0.0
        elif is_ground(n):
            fixed_v[i] = 1.0
    # If deck has no named supply rail, anchor positive terminals of vsrc/PMOS sources at 0.0
    if not any(v == 0.0 for v in fixed_v.values()):
        for s_net in sorted({d.pins.get("s") for d in c.devices if d.kind == "pmos" and d.pins.get("s") in n_idx and not is_ground(d.pins["s"])}):
            fixed_v.setdefault(n_idx[s_net], 0.0)
    v_arr = solve_dirichlet(adj_v, fixed_v, default=0.5)
    v_net = {n: float(v_arr[i]) for n, i in n_idx.items()}

    fixed_h = {}
    declared = set(c.ports or [])
    for n, i in n_idx.items():
        if is_supply(n) or is_ground(n):
            continue
        cls = classify_port(n)
        if cls == "in":
            fixed_h[i] = 0.0
        elif cls == "out":
            fixed_h[i] = 1.0
        elif cls in ("bias", "clk") and n in declared:
            fixed_h.setdefault(i, 0.15)
    h_arr = solve_dirichlet(adj_h, fixed_h, default=0.5)
    h_net = {n: float(h_arr[i]) for n, i in n_idx.items()}

    v_dev, dv_dev, h_dev = {}, {}, {}
    for d in c.devices:
        P = d.pins
        if d.kind in ("nmos", "pmos", "njfet", "pjfet"):
            ch = [v_net[P[r]] for r in ("d", "s") if P.get(r) in v_net]
        elif d.kind in ("npn", "pnp"):
            ch = [v_net[P[r]] for r in ("c", "e") if P.get(r) in v_net]
        else:
            ch = sorted(v_net[x] for x in P.values() if x in v_net)
        v_dev[d.name] = round(float(np.mean(ch)), 9) if ch else 0.5
        dv_dev[d.name] = round(float(max(ch) - min(ch)), 9) if len(ch) >= 2 else 0.0
        sig_h = sorted(h_net[x] for x in P.values() if x in h_net and not (is_ground(x) or is_supply(x)))
        h_dev[d.name] = round(float(np.mean(sig_h)), 9) if sig_h else 0.5
    return v_net, h_net, v_dev, dv_dev, h_dev


@dataclass
class SpectralFeatures:
    names: list[str]
    U: np.ndarray
    idx: dict[str, int]
    nbr: dict[str, set[str]]
    role_nets: dict[str, dict[str, str]]
    v_net: dict[str, float]
    h_net: dict[str, float]
    v_dev: dict[str, float]
    h_dev: dict[str, float]
    struct: dict = field(default_factory=dict)


def spectral_features(c: Circuit, st=None) -> SpectralFeatures:
    """Compute equivariant (device-name-index-free) unary and structural features."""
    from .place import analyze_devices

    st = st or recognize(c)
    infos, _lvl = analyze_devices(c)
    v_net, h_net, v_dev, dv_dev, h_dev = compute_potentials(c)

    by_net: dict[str, list] = {}
    for d in c.devices:
        for n in set(d.pins.values()):
            if n:
                by_net.setdefault(n, []).append(d)

    # 1-WL neighborhood hash counts (equivariant degree & structural orbit statistics)
    wl0 = {d.name: (_kind(d.kind), round(v_dev.get(d.name, 0.5), 1), len(set(d.pins.values()))) for d in c.devices}
    nbr = {d.name: set() for d in c.devices}
    for n, ds in by_net.items():
        if is_ground(n) or is_supply(n) or (len(c.devices) > 80 and len(ds) > 40):
            continue
        for a in ds:
            for b in ds:
                if a.name != b.name:
                    nbr[a.name].add(b.name)
    wl1 = {nm: (wl0[nm], tuple(sorted(wl0[o] for o in nbr[nm]))) for nm in wl0}
    orbit_cnt = Counter(wl1.values())

    # Differential pairs: break symmetry ONLY via semantic port polarity or flow potential, NEVER raw device number!
    paired_pol = _circuit_port_polarities(c)
    diff = {}
    for i, t in enumerate(st.diff_pairs):
        a, b = t[0], t[1]
        da = next((d for d in c.devices if d.name == a), None)
        db = next((d for d in c.devices if d.name == b), None)
        ga = da.pins.get(CTRL_ROLE.get(da.kind, ""), "") if da else ""
        gb = db.pins.get(CTRL_ROLE.get(db.kind, ""), "") if db else ""
        pa, pb = _port_polarity(ga, paired_pol), _port_polarity(gb, paired_pol)
        if pa != pb:
            diff[a] = (i, -0.5 if pa < pb else 0.5)
            diff[b] = (i, 0.5 if pa < pb else -0.5)
        else:
            diff[a], diff[b] = (i, 0.0), (i, 0.0)

    mir = {}
    for i, m in enumerate(st.mirrors):
        devs = m[0] if isinstance(m, (list, tuple)) and m and isinstance(m[0], (list, tuple, set)) else m
        diode = m[2] if isinstance(m, (list, tuple)) and len(m) > 2 else None
        for dn in (devs if isinstance(devs, (list, tuple, set)) else []):
            mir[dn] = (i, 1.0 if dn == diode else 0.0)

    casc_lo = {a for a, b in st.cascodes}
    casc_hi = {b for a, b in st.cascodes}
    cross = {x for t in st.cross_coupled for x in t}
    inv = {x for t in st.inverters for x in t}
    tails = set(st.tails)
    symp = {}
    for i, (a, b) in enumerate(st.sym_pairs):
        symp[a], symp[b] = i, i
    selfs = set(st.self_sym)

    names = [d.name for d in c.devices]
    rows = []
    role_nets = {}
    n_total = max(1, len(c.devices))
    for d in c.devices:
        k = _kind(d.kind)
        inf = infos.get(d.name)
        up, lo = (inf.upper, inf.lower) if inf else (None, None)
        cn = d.pins.get(CTRL_ROLE.get(d.kind, ""), None)
        tn = d.pins.get(TOP_ROLE.get(d.kind, ""), None)
        nets = [n for n in d.pins.values() if n]
        nonrail = [n for n in nets if not (is_ground(n) or is_supply(n))]
        fanouts = [len(by_net.get(n, ())) for n in nonrail] or [1]
        pol = sum(_port_polarity(n, paired_pol) for n in nonrail)
        row = []
        row += _onehot(k, KINDS)
        row += [1.0 if d.kind in ("nmos", "npn") else (-1.0 if d.kind in ("pmos", "pnp") else 0.0)]
        row += [
            v_dev.get(d.name, 0.5),
            dv_dev.get(d.name, 0.0),
            h_dev.get(d.name, 0.5),
            v_net.get(up, 0.5) if up else 0.5,
            v_net.get(lo, 0.5) if lo else 0.5,
            1.0 if inf is not None and inf.vertical else 0.0,
            1.0 if up is not None and is_supply(up) else 0.0,
            1.0 if lo is not None and is_ground(lo) else 0.0,
        ]
        row += _onehot(_pcls(cn) if cn is not None else "none", PCLS)
        row += _onehot(_pcls(tn) if tn is not None else "none", PCLS)
        row += [
            1.0 if any(_pcls(n) == "in" for n in nets) else 0.0,
            1.0 if any(_pcls(n) == "out" for n in nets) else 0.0,
            1.0 if cn is not None and cn == d.pins.get("d", d.pins.get("c")) else 0.0,
            1.0 if d.name in diff else 0.0,
            float(diff[d.name][1]) if d.name in diff else 0.0,
            1.0 if d.name in mir else 0.0,
            float(mir[d.name][1]) if d.name in mir else -1.0,
            1.0 if d.name in casc_lo else 0.0,
            1.0 if d.name in casc_hi else 0.0,
            1.0 if d.name in cross else 0.0,
            1.0 if d.name in inv else 0.0,
            1.0 if d.name in tails else 0.0,
            1.0 if d.name in symp else 0.0,
            1.0 if d.name in selfs else 0.0,
            float(pol),
            float(len(nbr[d.name])) / n_total,
            float(max(fanouts)) / n_total,
            float(orbit_cnt[wl1[d.name]]),
            math.log1p(n_total),
        ]
        rows.append(row)
        role_nets[d.name] = dict(d.pins)
    U = np.array(rows, dtype=float)
    struct = {"diff": diff, "mir": mir, "casc": set(st.cascodes), "symp": symp, "wl1": wl1, "paired_pol": paired_pol}
    return SpectralFeatures(names, U, {n: i for i, n in enumerate(names)}, nbr, role_nets, v_net, h_net, v_dev, h_dev, struct)


def spectral_pair_vector(sf: SpectralFeatures, a: str, b: str, kinds: dict[str, str]) -> np.ndarray:
    ia, ib = sf.idx[a], sf.idx[b]
    ua, ub = sf.U[ia], sf.U[ib]
    ra, rb = sf.role_nets[a], sf.role_nets[b]
    rp = dict.fromkeys(RP, 0.0)
    rail_shared = 0.0
    shared_nonrail = 0.0
    for r1, n1 in ra.items():
        for r2, n2 in rb.items():
            if not n1 or n1 != n2:
                continue
            if is_ground(n1) or is_supply(n1):
                rail_shared = 1.0
                continue
            shared_nonrail += 1.0
            c1, c2 = _role_class(kinds[a], r1), _role_class(kinds[b], r2)
            key = "body" if "body" in (c1, c2) else f"{c1}-{c2}"
            rp[key] += 1.0
    hop = 1.0 if b in sf.nbr[a] else (2.0 if (sf.nbr[a] & sf.nbr[b]) else 3.0)
    s = sf.struct
    same_diff = 1.0 if a in s["diff"] and b in s["diff"] and s["diff"][a][0] == s["diff"][b][0] else 0.0
    same_mir = 1.0 if a in s["mir"] and b in s["mir"] and s["mir"][a][0] == s["mir"][b][0] else 0.0
    casc_ab = 1.0 if (a, b) in s["casc"] else (-1.0 if (b, a) in s["casc"] else 0.0)
    same_sym = 1.0 if a in s["symp"] and b in s["symp"] and s["symp"][a] == s["symp"][b] else 0.0
    same_orbit = 1.0 if s["wl1"].get(a) == s["wl1"].get(b) else 0.0
    dv_ab = sf.v_dev.get(a, 0.5) - sf.v_dev.get(b, 0.5)
    dh_ab = sf.h_dev.get(a, 0.5) - sf.h_dev.get(b, 0.5)
    extra = [rp[k] for k in RP] + [
        rail_shared, shared_nonrail, hop, same_diff, same_mir, casc_ab, same_sym, same_orbit, dv_ab, dh_ab,
        1.0 if kinds[a] == kinds[b] else 0.0,
    ]
    return np.concatenate([ua, ub, ua - ub, np.array(extra, dtype=float)])


def net_feature_vector(c: Circuit, sf: SpectralFeatures, net: str, by_net: dict[str, list]) -> np.ndarray:
    """Features for predicting whether internal/port net `net` is drawn with net labels vs. a continuous wire tree."""
    devs = by_net.get(net, [])
    n_total = max(1, len(c.devices))
    deg = len(devs)
    cls = _pcls(net)
    vs = [sf.v_dev.get(d.name, 0.5) for d in devs] or [0.5]
    hs = [sf.h_dev.get(d.name, 0.5) for d in devs] or [0.5]
    roles = [r for d in devs for r, n in d.pins.items() if n == net]
    n_gate = sum(1 for r in roles if r in ("g", "b"))
    n_body = sum(1 for r in roles if r == "b")
    is_auto = 1.0 if re.match(r"(?i)^(?:#?net\d+|_net\d+|n\d+|_u\d+)$", net) else 0.0
    declared = 1.0 if net in set(c.ports or []) else 0.0
    return np.array(
        _onehot(cls, PCLS)
        + [
            float(deg),
            float(deg) / n_total,
            float(n_gate) / max(1, len(roles)),
            float(n_body) / max(1, len(roles)),
            float(max(vs) - min(vs)),
            float(max(hs) - min(hs)),
            sf.v_net.get(net, 0.5),
            sf.h_net.get(net, 0.5),
            is_auto,
            declared,
            math.log1p(n_total),
        ],
        dtype=float,
    )


def candidate_pairs_sf(sf: SpectralFeatures, max_pairs: int = 4000, rng=None) -> list[tuple[str, str]]:
    names = sf.names
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if b in sf.nbr[a] or (sf.nbr[a] & sf.nbr[b]) or (
                a in sf.struct["symp"] and b in sf.struct["symp"] and sf.struct["symp"][a] == sf.struct["symp"][b]
            ):
                out.append((a, b))
    if len(out) > max_pairs:
        rng = rng or np.random.default_rng(0)
        sel = rng.choice(len(out), max_pairs, replace=False)
        out = [out[k] for k in sorted(sel)]
    return out


def transistor_orient_vector(c: Circuit, sf: SpectralFeatures, dname: str, by_net: dict[str, list]) -> np.ndarray:
    """Equivariant feature vector for predicting transistor gate-facing side (`0 -> 'L'`, `1 -> 'R'`)."""
    d = next(x for x in c.devices if x.name == dname)
    u_vec = sf.U[sf.idx[dname]]
    g_role = CTRL_ROLE.get(d.kind, "g")
    gnet = d.pins.get(g_role)
    # House Rule H2.2: gate faces connected devices on its net (compute equivariant h-potential & port-polarity offset)
    dh_peers = []
    pol_g = _port_polarity(gnet, sf.struct.get("paired_pol"))
    is_port_g = 1.0 if (gnet and gnet in set(c.ports or [])) else 0.0
    pcls_g = _pcls(gnet) if gnet else "none"
    in_side_bias = -1.0 if pcls_g in ("in", "bias", "clk") else (1.0 if pcls_g == "out" else 0.0)
    if gnet and not (is_ground(gnet) or is_supply(gnet)):
        for peer in by_net.get(gnet, ()):
            if peer.name != dname:
                dh_peers.append(sf.h_dev.get(peer.name, 0.5) - sf.h_dev.get(dname, 0.5))
    mean_dh = float(np.mean(dh_peers)) if dh_peers else 0.0
    max_dh = float(np.max(dh_peers)) if dh_peers else 0.0
    min_dh = float(np.min(dh_peers)) if dh_peers else 0.0
    n_peers = float(len(dh_peers))
    diode = 1.0 if (gnet and gnet in (d.pins.get("d"), d.pins.get("c"))) else 0.0
    extra = np.array([mean_dh, max_dh, min_dh, n_peers, pol_g, is_port_g, in_side_bias, diode], dtype=float)
    return np.concatenate([u_vec, extra])


def is_internal_auto_net(net: str | None) -> bool:
    """True for anonymous auto-generated internal SPICE node names (House Rule H6.1/H6.2: 99%+ wired, never labeled)."""
    if not net:
        return False
    return bool(re.match(r"(?i)^(?:#?net\d+|_net\d+|n\d+|_u\d+|int\d+|node\d+)$", str(net).strip()))


def circuit_feature_vector(c: Circuit, sf: SpectralFeatures | None = None, st=None) -> np.ndarray:
    """100% permutation- and device-name-invariant topological summary for predicting expected human crossings & bends."""
    st = st or recognize(c)
    sf = sf or spectral_features(c, st)
    n_dev = len(c.devices)
    kind_cnt = Counter(_kind(d.kind) for d in c.devices)
    by_net: dict[str, set[str]] = {}
    rail_pins = 0
    for d in c.devices:
        for n in d.pins.values():
            if not n:
                continue
            if is_ground(n) or is_supply(n):
                rail_pins += 1
            else:
                by_net.setdefault(n, set()).add(d.name)
    degs = [len(ds) for ds in by_net.values() if len(ds) >= 2]
    n_nr = len(degs)
    tot_pins = sum(degs)
    excess_pins = sum(k - 1 for k in degs)
    hi_fan_pins = sum(max(0, k - 2) for k in degs)
    max_deg = max(degs, default=0)
    # Cyclomatic number of the non-rail device-net bipartite graph
    cyclo = max(0, tot_pins - n_dev - n_nr + 1)
    n_ports = sum(1 for p in (c.ports or []) if p and not (is_ground(p) or is_supply(p)))
    vs = list(sf.v_dev.values()) or [0.5]
    hs = list(sf.h_dev.values()) or [0.5]
    return np.array(
        [
            float(n_dev),
            math.log1p(n_dev),
            float(n_nr),
            float(tot_pins),
            float(excess_pins),
            float(hi_fan_pins),
            float(max_deg),
            float(cyclo),
            float(rail_pins),
            float(n_ports),
            float(len(st.diff_pairs)),
            float(len(st.mirrors)),
            float(len(st.cascodes)),
            float(len(st.cross_coupled)),
            float(len(st.sym_pairs)),
            float(np.std(vs)),
            float(np.std(hs)),
        ]
        + [float(kind_cnt[k]) for k in KINDS],
        dtype=float,
    )


def s_count_float(x: float, x_hat: float, smooth: float = 2.0) -> float:
    """Laplace-smoothed continuous counterpart of AMSchem Eq. 14 `s_count(x, x*)` avoiding the 0-vs-1 crossing cliff."""
    x_f, xh_f = max(0.0, float(x)), max(0.0, float(x_hat))
    return max(0.0, 1.0 - abs(x_f - xh_f) / max(float(smooth), x_f, xh_f))


def extract_circuit_samples(c: Circuit, ref) -> dict | None:
    """Extract training arrays `(Xp, yx, yy, Xl, yl, Xa, ya, Xo, yo, Xc, yc, yb)` for a `(Circuit, ref Drawing)` pair."""
    from .drawcheck import bend_points, crossing_points
    from .drawing import label_nets as ref_label_nets, orientation_descriptor

    st = recognize(c)
    sf = spectral_features(c, st)
    pos = reference_slots(ref, sf.names)
    kinds = {d.name: d.kind for d in c.devices}
    by_net: dict[str, list] = {}
    for d in c.devices:
        for net in set(d.pins.values()):
            if net:
                by_net.setdefault(net, []).append(d)
    Xp, yx, yy = [], [], []
    for a, b in candidate_pairs_sf(sf, max_pairs=800):
        if a not in pos or b not in pos:
            continue
        xc, yc_l = rel_labels(pos[a], pos[b])
        Xp.append(spectral_pair_vector(sf, a, b, kinds))
        yx.append(xc)
        yy.append(yc_l)
        Xp.append(spectral_pair_vector(sf, b, a, kinds))
        yx.append(2 - xc)
        yy.append(2 - yc_l)
    Xl, yl = [], []
    ln_ref = set(ref.meta.get("label_nets") or []) or ref_label_nets(ref)
    for net, ds in by_net.items():
        if is_ground(net) or is_supply(net) or len(ds) < 2:
            continue
        Xl.append(net_feature_vector(c, sf, net, by_net))
        yl.append(1 if net in ln_ref else 0)
    Xa, ya = [], []
    for d in c.devices:
        if d.kind in ("res", "cap", "ind", "diode") and d.name in ref.devices:
            rd = ref.devices[d.name]
            if len(rd.pins) == 2:
                p0, p1 = list(rd.pins.values())
                is_horiz = 1 if abs(p0.x - p1.x) > abs(p0.y - p1.y) else 0
                Xa.append(sf.U[sf.idx[d.name]])
                ya.append(is_horiz)
    Xo, yo = [], []
    for d in c.devices:
        if d.kind in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet") and d.name in ref.devices:
            od = orientation_descriptor(ref.devices[d.name])
            if od.get("gate") in ("L", "R"):
                Xo.append(transistor_orient_vector(c, sf, d.name, by_net))
                yo.append(1 if od["gate"] == "R" else 0)
    xc_vec = circuit_feature_vector(c, sf, st)
    ref_cx = float(len(crossing_points(ref)))
    ref_bd = float(len(bend_points(ref)))
    nonrail_all = [n for n in by_net if n and not (is_ground(n) or is_supply(n))]
    declared_ports = set(c.ports or [])
    int_ref_lbls = [n for n in ln_ref if n and not (is_ground(n) or is_supply(n)) and n not in declared_ports]
    lbl_share = len(int_ref_lbls) / max(1, len(nonrail_all))
    return {
        "Xp": np.array(Xp, dtype=np.float32) if Xp else np.empty((0, 0), dtype=np.float32),
        "yx": np.array(yx, dtype=np.int32),
        "yy": np.array(yy, dtype=np.int32),
        "Xl": np.array(Xl, dtype=np.float32) if Xl else np.empty((0, 0), dtype=np.float32),
        "yl": np.array(yl, dtype=np.int32),
        "Xa": np.array(Xa, dtype=np.float32) if Xa else np.empty((0, 0), dtype=np.float32),
        "ya": np.array(ya, dtype=np.int32),
        "Xo": np.array(Xo, dtype=np.float32) if Xo else np.empty((0, 0), dtype=np.float32),
        "yo": np.array(yo, dtype=np.int32),
        "Xc": xc_vec.astype(np.float32),
        "yc": ref_cx,
        "yb": ref_bd,
        "n_ref_labels": len(int_ref_lbls),
        "lbl_share": round(lbl_share, 4),
    }


CROSS_BINS = (0, 1, 2, 3, 4, 6, 10, 16)


def _s_count_exact(a: int, b: int) -> float:
    if a <= 0 and b <= 0:
        return 1.0
    if a <= 0 or b <= 0:
        return 0.0
    return max(0.0, 1.0 - abs(a - b) / float(max(a, b)))


def _cross_bin_idx(c_val: float) -> int:
    ci = max(0, int(round(c_val)))
    return int(np.argmin([abs(ci - b) for b in CROSS_BINS]))


class SpectralPrior:
    """Equivariant multi-head convention prior trained exclusively on `dev` official schematics."""

    def __init__(self, max_iter: int = 240, learning_rate: float = 0.08, seed: int = 0):
        from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

        self.mx = HistGradientBoostingClassifier(max_iter=max_iter, learning_rate=learning_rate, random_state=seed)
        self.my = HistGradientBoostingClassifier(max_iter=max_iter, learning_rate=learning_rate, random_state=seed)
        self.ml = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, random_state=seed)
        self.ma = HistGradientBoostingClassifier(max_iter=180, learning_rate=0.08, random_state=seed)
        self.mo = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, random_state=seed)
        self.mc = HistGradientBoostingRegressor(loss="absolute_error", max_iter=180, max_depth=5, learning_rate=0.05, min_samples_leaf=12, random_state=seed)
        self.mc_clf = HistGradientBoostingClassifier(max_iter=150, max_depth=4, learning_rate=0.05, min_samples_leaf=12, random_state=seed)
        self.mb = HistGradientBoostingRegressor(loss="absolute_error", max_iter=180, max_depth=5, learning_rate=0.05, min_samples_leaf=12, random_state=seed)
        self.has_label_head = False
        self.has_axis_head = False
        self.has_orient_head = False
        self.has_count_heads = False
        self.has_cross_clf = False
        self.meta: dict = {}

    def fit_count_heads(self, sample_list: list[dict]):
        """Fit discrete Bayes crossing posterior `mc_clf` and L1 count heads `mc, mb` on continuous-wire `dev` circuits."""
        wired_samples = [
            s for s in sample_list
            if "Xc" in s and len(s["Xc"]) > 0 and float(s.get("lbl_share", 0.0)) <= 0.25
        ]
        if len(wired_samples) < 100:
            wired_samples = [s for s in sample_list if "Xc" in s and len(s["Xc"]) > 0]
        if len(wired_samples) >= 50:
            Xc_arr = np.vstack([s["Xc"] for s in wired_samples])
            yc_arr = np.array([float(s["yc"]) for s in wired_samples], dtype=float)
            yb_arr = np.array([float(s["yb"]) for s in wired_samples], dtype=float)
            ycls_arr = np.array([_cross_bin_idx(v) for v in yc_arr], dtype=np.int32)
            self.mc.fit(Xc_arr, yc_arr)
            self.mb.fit(Xc_arr, yb_arr)
            self.has_count_heads = True
            if len(set(ycls_arr.tolist())) >= 2:
                self.mc_clf.fit(Xc_arr, ycls_arr)
                self.has_cross_clf = True
            self.meta["count_circuits"] = len(wired_samples)
        return self

    def fit_samples(self, sample_list: list[dict]):
        xp_parts = [s["Xp"] for s in sample_list if len(s["Xp"]) > 0]
        yx_parts = [s["yx"] for s in sample_list if len(s["Xp"]) > 0]
        yy_parts = [s["yy"] for s in sample_list if len(s["Xp"]) > 0]
        xl_parts = [s["Xl"] for s in sample_list if len(s["Xl"]) > 0]
        yl_parts = [s["yl"] for s in sample_list if len(s["Xl"]) > 0]
        xa_parts = [s["Xa"] for s in sample_list if len(s["Xa"]) > 0]
        ya_parts = [s["ya"] for s in sample_list if len(s["Xa"]) > 0]
        xo_parts = [s["Xo"] for s in sample_list if "Xo" in s and len(s["Xo"]) > 0]
        yo_parts = [s["yo"] for s in sample_list if "Xo" in s and len(s["Xo"]) > 0]

        Xp_arr = np.vstack(xp_parts)
        yx_arr = np.concatenate(yx_parts)
        yy_arr = np.concatenate(yy_parts)
        self.mx.fit(Xp_arr, yx_arr)
        self.my.fit(Xp_arr, yy_arr)
        n_xl, n_xa, n_xo = 0, 0, 0
        if xl_parts:
            Xl_arr = np.vstack(xl_parts)
            yl_arr = np.concatenate(yl_parts)
            n_xl = len(yl_arr)
            if n_xl >= 50 and len(set(yl_arr.tolist())) >= 2:
                self.ml.fit(Xl_arr, yl_arr)
                self.has_label_head = True
        if xa_parts:
            Xa_arr = np.vstack(xa_parts)
            ya_arr = np.concatenate(ya_parts)
            n_xa = len(ya_arr)
            if n_xa >= 50 and len(set(ya_arr.tolist())) >= 2:
                self.ma.fit(Xa_arr, ya_arr)
                self.has_axis_head = True
        if xo_parts:
            Xo_arr = np.vstack(xo_parts)
            yo_arr = np.concatenate(yo_parts)
            n_xo = len(yo_arr)
            if n_xo >= 50 and len(set(yo_arr.tolist())) >= 2:
                self.mo.fit(Xo_arr, yo_arr)
                self.has_orient_head = True
        self.meta = {
            "circuits": len(sample_list),
            "pairs": int(len(yx_arr)),
            "nets": int(n_xl),
            "two_term": int(n_xa),
            "transistors": int(n_xo),
        }
        self.fit_count_heads(sample_list)
        return self

    def fit(self, pairs):
        """Fit on iterable of `(Circuit, reference Drawing)` from the locked `dev` split."""
        samples = []
        for c, ref in pairs:
            try:
                s = extract_circuit_samples(c, ref)
                if s is not None:
                    samples.append(s)
            except Exception:  # noqa: BLE001
                continue
        return self.fit_samples(samples)

    def predict_pairs(self, c: Circuit, st=None):
        """Predict exact permutation-equivariant pairwise slot probabilities via symmetric pair averaging."""
        sf = spectral_features(c, st)
        kinds = {d.name: d.kind for d in c.devices}
        prs = candidate_pairs_sf(sf)
        if not prs:
            return []
        X_ab = np.array([spectral_pair_vector(sf, a, b, kinds) for a, b in prs], dtype=float)
        X_ba = np.array([spectral_pair_vector(sf, b, a, kinds) for a, b in prs], dtype=float)
        px_ab, py_ab = self.mx.predict_proba(X_ab), self.my.predict_proba(X_ab)
        px_ba, py_ba = self.mx.predict_proba(X_ba), self.my.predict_proba(X_ba)
        cx, cy = list(self.mx.classes_), list(self.my.classes_)

        def full(p, cls):
            out = np.zeros((len(p), 3))
            for j, k in enumerate(cls):
                out[:, int(k)] = p[:, j]
            return out

        fx_ab, fy_ab = full(px_ab, cx), full(py_ab, cy)
        fx_ba, fy_ba = full(px_ba, cx), full(py_ba, cy)
        # Exact antisymmetrization: P_sym(a < b) = 0.5 * (P(a < b) + P(b > a)) -> 0.000000 permutation drift!
        fx = 0.5 * (fx_ab + fx_ba[:, ::-1])
        fy = 0.5 * (fy_ab + fy_ba[:, ::-1])
        out = []
        for i, (a, b) in enumerate(prs):
            px_i, py_i = fx[i].copy(), fy[i].copy()
            if sf.struct["wl1"].get(a) == sf.struct["wl1"].get(b) and abs(px_i[0] - px_i[2]) < 0.12:
                m_lr = 0.5 * (px_i[0] + px_i[2])
                px_i[0] = px_i[2] = min(m_lr, 0.49)
                px_i /= max(1e-9, float(px_i.sum()))
            out.append((a, b, px_i, py_i))
        return out

    def relations(self, c: Circuit, st=None, tau: float = 0.68, scale: float = 6.0, wmax: int = 40) -> list:
        """Soft relations `[a, op, b, w]` compatible with `place.py`, free of naming-convention bias."""
        out = []
        for a, b, px, py in self.predict_pairs(c, st):
            for probs, ops in ((px, ("left_of", "same_col", "right_of")), (py, ("above", "same_row", "below"))):
                k = int(np.argmax(probs))
                p = float(probs[k])
                if p < tau:
                    continue
                if ops[k] in ("left_of", "right_of") and abs(float(probs[0]) - float(probs[2])) < 0.16:
                    continue
                w = int(min(wmax, max(1, round(scale * math.log(p / max(1e-6, 1.0 - p))))))
                out.append([a, ops[k], b, w])
        return out

    def predict_labels(self, c: Circuit, st=None, tau: float = 0.76) -> dict[str, float]:
        """Return `{net: p_label}` for non-rail multi-pin nets (respecting H6.1/H6.2 internal wire convention)."""
        if not self.has_label_head:
            return {}
        sf = spectral_features(c, st)
        by_net: dict[str, list] = {}
        for d in c.devices:
            for n in set(d.pins.values()):
                if n:
                    by_net.setdefault(n, []).append(d)
        cands = [n for n, ds in sorted(by_net.items()) if not (is_ground(n) or is_supply(n)) and len(ds) >= 2]
        if not cands:
            return {}
        X = np.array([net_feature_vector(c, sf, n, by_net) for n in cands], dtype=float)
        probs = self.ml.predict_proba(X)
        cls = list(self.ml.classes_)
        idx1 = cls.index(1) if 1 in cls else -1
        if idx1 < 0:
            return {}
        out = {}
        for i, n in enumerate(cands):
            p_val = float(probs[i, idx1])
            # House Rule H6.1/H6.2: anonymous internal nodes (`netXX`) are wired >99% of the time in human schematics
            if is_internal_auto_net(n) and len(by_net[n]) <= 6:
                p_val *= 0.15
            if p_val >= tau:
                out[n] = p_val
        return out

    def predict_axes(self, c: Circuit, st=None, tau: float = 0.66) -> dict[str, str]:
        """Predict canonical 2-terminal passive axes (`'H'` vs `'V'`)."""
        if not self.has_axis_head:
            return {}
        sf = spectral_features(c, st)
        cands = [d for d in c.devices if d.kind in ("res", "cap", "ind", "diode")]
        if not cands:
            return {}
        X = np.array([sf.U[sf.idx[d.name]] for d in cands], dtype=float)
        probs = self.ma.predict_proba(X)
        cls = list(self.ma.classes_)
        idx1 = cls.index(1) if 1 in cls else -1
        if idx1 < 0:
            return {}
        out = {}
        for i, d in enumerate(cands):
            ph = float(probs[i, idx1])
            if ph >= tau:
                out[d.name] = "H"
            elif (1.0 - ph) >= tau:
                out[d.name] = "V"
        return out

    def predict_orientations(self, c: Circuit, st=None, tau: float = 0.70) -> dict[str, tuple[str, float]]:
        """Predict canonical transistor gate side `{dev: ('L'|'R', confidence)}` via `self.mo`."""
        if not getattr(self, "has_orient_head", False):
            return {}
        st = st or recognize(c)
        sf = spectral_features(c, st)
        by_net: dict[str, list] = {}
        for d in c.devices:
            for n in set(d.pins.values()):
                if n:
                    by_net.setdefault(n, []).append(d)
        cands = [d for d in c.devices if d.kind in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet")]
        if not cands:
            return {}
        X = np.array([transistor_orient_vector(c, sf, d.name, by_net) for d in cands], dtype=float)
        probs = self.mo.predict_proba(X)
        cls = list(self.mo.classes_)
        idx1 = cls.index(1) if 1 in cls else -1
        if idx1 < 0:
            return {}
        out = {}
        for i, d in enumerate(cands):
            pr = float(probs[i, idx1])
            if pr >= tau:
                out[d.name] = ("R", pr)
            elif (1.0 - pr) >= tau:
                out[d.name] = ("L", 1.0 - pr)
        return out

    def _cross_posterior(self, c: Circuit, st=None) -> list[tuple[int, float]]:
        st = st or recognize(c)
        x_vec = circuit_feature_vector(c, None, st)
        n_dev = max(1.0, float(x_vec[0]))
        cyclo = float(x_vec[7])
        c_floor = 0.36 * max(0.0, cyclo - 2.0) if n_dev >= 18 else 0.0
        if getattr(self, "has_cross_clf", False):
            probs = self.mc_clf.predict_proba(x_vec.reshape(1, -1))[0]
            dist = [(CROSS_BINS[int(k)], float(probs[j])) for j, k in enumerate(self.mc_clf.classes_)]
            if c_floor >= 1.5:
                fl_bin = CROSS_BINS[_cross_bin_idx(c_floor)]
                shifted: dict[int, float] = {}
                for b_v, p_v in dist:
                    if b_v == 0:
                        shifted[0] = shifted.get(0, 0.0) + 0.25 * p_v
                        shifted[fl_bin] = shifted.get(fl_bin, 0.0) + 0.75 * p_v
                    else:
                        shifted[b_v] = shifted.get(b_v, 0.0) + p_v
                dist = sorted(shifted.items())
            return dist
        c_est = max(c_floor, float(self.mc.predict(x_vec.reshape(1, -1))[0]) if getattr(self, "has_count_heads", False) else 0.16 * n_dev)
        b0 = CROSS_BINS[_cross_bin_idx(c_est)]
        return [(b0, 1.0)]

    def expected_s_cross(self, c: Circuit, cx: int, st=None) -> float:
        """Exact Bayes-expected AMSchem `S_cross(cx, C_ref)` under learned discrete crossing posterior `p(C_ref | N)`."""
        dist = self._cross_posterior(c, st)
        return float(sum(p_v * _s_count_exact(int(cx), int(b_v)) for b_v, p_v in dist))

    def predict_counts(self, c: Circuit, st=None) -> tuple[float, float]:
        """Predict Bayes-optimal integer `crossings_star` and L1 median `bends_hat` from graph features."""
        st = st or recognize(c)
        x_vec = circuit_feature_vector(c, None, st)
        n_dev = max(1.0, float(x_vec[0]))
        cyclo = float(x_vec[7])
        c_floor = 0.36 * max(0.0, cyclo - 2.0) if n_dev >= 18 else 0.0
        b_floor = 0.72 * n_dev if n_dev >= 18 else 1.0
        dist = self._cross_posterior(c, st)
        c_star = float(max(range(17), key=lambda cand_c: sum(p_v * _s_count_exact(cand_c, b_v) for b_v, p_v in dist)))
        if getattr(self, "has_count_heads", False):
            b_hat = max(b_floor, float(self.mb.predict(x_vec.reshape(1, -1))[0]))
            return max(c_floor, c_star), b_hat
        return max(c_floor, c_star), max(b_floor, 0.85 * n_dev)

    def propose_plan(self, c: Circuit, st=None, tau: float = 0.68, label_tau: float | None = None) -> dict:
        """Full zero-LLM-call convention plan (`VERIAS-Zero`), preserving unified 2D sheets & continuous stage wires."""
        st = st or recognize(c)
        rels = self.relations(c, st, tau=tau)
        if len(c.devices) > 45 and len(rels) > 260:
            rels = sorted(rels, key=lambda r: -r[3])[:260]
        eff_label_tau = label_tau if label_tau is not None else (0.92 if len(c.devices) <= 45 else 0.55)
        lprobs = self.predict_labels(c, st, tau=eff_label_tau)
        # Only lock high-confidence passive axes (`tau=0.76`) so `axis_policy` (`bridge=True`) can orient bridge passives!
        axes = self.predict_axes(c, st, tau=0.76)
        orients = self.predict_orientations(c, st, tau=0.72)

        fanout: Counter = Counter()
        for d in c.devices:
            for r, n in d.pins.items():
                if r != "b" and n and not (is_ground(n) or is_supply(n)):
                    fanout[n] += 1

        nonrail = [n for n in c.nets() if not (is_ground(n) or is_supply(n))]
        if len(c.devices) <= 45:
            f_cut = 6 if len(c.devices) <= 22 else 5
            max_ub = 2 if len(c.devices) <= 32 else 3
            lnets = [n for n, _p in sorted(lprobs.items(), key=lambda kv: -kv[1]) if fanout[n] >= f_cut][:max_ub]
        else:
            max_labels = max(0, int(0.36 * len(nonrail)))
            lnets = [n for n, _p in sorted(lprobs.items(), key=lambda kv: -kv[1])[:max_labels]]

        # Only set explicit `orient` on transistors NOT in a recognized symmetric pair (so place.py's Z2 mirror pair
        # solver remains unconstrained on paired devices!)
        paired_devs = {x for ab in st.sym_pairs for x in ab}
        orient_plan = {
            dn: {"gate": side, "flip_v": False}
            for dn, (side, _conf) in orients.items()
            if dn not in paired_devs
        }

        port_side = {}
        declared = [p for p in (c.ports or []) if p and not (is_ground(p) or is_supply(p))]
        for p in declared:
            cls = classify_port(p)
            if cls in ("in", "bias", "clk"):
                port_side[p] = "L"
            elif cls == "out":
                port_side[p] = "R"

        # Convention rule: circuits <= 45 devices are drawn as ONE unified 2D schematic (`islands=False`) with continuous
        # copper wires (`label_policy="none"`), while >45 devices use Louvain modularity islands.
        plan: dict = {
            "relations": rels,
            "text_clear": True,
            "islands": len(c.devices) > 45,
            "label_nets": sorted(lnets),
            "axis_policy": {"min_devices": 5, "levels": True, "bridge": len(c.devices) <= 24},
        }
        if len(c.devices) <= 45:
            plan["label_policy"] = "none"
        if axes:
            plan["axis"] = axes
        if orient_plan:
            plan["orient"] = orient_plan
        if port_side:
            plan["port_side"] = port_side
        return plan

    def expected_amschem_score(self, c: Circuit, dr, st=None) -> dict:
        """Bayes-expected AMSchem readability `(S_AM_hat, S_rel_hat, S_orient_hat, S_bend_hat, S_cross_hat)` on `dr`."""
        from .amschem_metrics import _relation
        from .drawcheck import bend_points, crossing_points
        from .drawing import label_nets as dr_label_nets, orientation_descriptor

        st = st or recognize(c)
        pos = reference_slots(dr, [d.name for d in c.devices])
        cc = {nm: dev.center() for nm, dev in dr.devices.items()}
        preds = self.predict_pairs(c, st)
        rel_acc = []
        for a, b, px, py in preds:
            if a not in pos or b not in pos or a not in cc or b not in cc:
                continue
            xc, yc = rel_labels(pos[a], pos[b])
            slot_p = 0.5 * (float(px[xc]) + float(py[yc]))
            dom = _relation(cc[a], cc[b])
            if dom == "right":
                dom_p = float(px[0]) + 0.5 * float(px[1])
            elif dom == "left":
                dom_p = float(px[2]) + 0.5 * float(px[1])
            elif dom == "below":
                dom_p = float(py[0]) + 0.5 * float(py[1])
            elif dom == "above":
                dom_p = float(py[2]) + 0.5 * float(py[1])
            else:
                dom_p = slot_p
            rel_acc.append(0.55 * dom_p + 0.45 * slot_p)
        s_rel_hat = float(np.mean(rel_acc)) if rel_acc else 0.5

        or_preds = self.predict_orientations(c, st, tau=0.52)
        ax_preds = self.predict_axes(c, st, tau=0.55)
        v_net, *_ = compute_potentials(c)
        by = {d.name: d for d in c.devices}
        or_acc = []
        for dn, dev in dr.devices.items():
            cd = by.get(dn)
            if cd is None:
                continue
            if cd.kind in ("nmos", "pmos", "npn", "pnp") and len(dev.pins) >= 2:
                hi_r, lo_r = ("s", "d") if cd.kind == "pmos" else ("e", "c") if cd.kind == "pnp" else (
                    ("c", "e") if cd.kind == "npn" else ("d", "s")
                )
                p_hi, p_lo = dev.pins.get(hi_r), dev.pins.get(lo_r)
                v_ok = 1.0
                if p_hi is not None and p_lo is not None:
                    v_hi = v_net.get(cd.pins.get(hi_r), 0.3)
                    v_lo = v_net.get(cd.pins.get(lo_r), 0.7)
                    v_ok = 1.0 if ((v_hi <= v_lo + 0.12) == (p_hi.y < p_lo.y)) else 0.1
                od = orientation_descriptor(dev)
                if dn in or_preds and od.get("gate") in ("L", "R"):
                    side, conf = or_preds[dn]
                    g_ok = conf if od["gate"] == side else (1.0 - conf)
                else:
                    g_ok = 0.75
                or_acc.append(v_ok * g_ok)
            elif dn in ax_preds and len(dev.pins) == 2:
                p0, p1 = list(dev.pins.values())
                drawn_ax = "H" if abs(p0.x - p1.x) > abs(p0.y - p1.y) else "V"
                or_acc.append(0.90 if drawn_ax == ax_preds[dn] else 0.25)
        s_or_hat = float(np.mean(or_acc)) if or_acc else s_rel_hat

        c_hat, b_hat = self.predict_counts(c, st)
        cx = len(crossing_points(dr))
        cb = len(bend_points(dr))

        # Count inter-device or declared-port non-rail nets (excluding 1-device self-loops)
        by_net_d: dict[str, set[str]] = {}
        for d_ in c.devices:
            for r_, n_ in d_.pins.items():
                if r_ != "b" and n_ and not (is_ground(n_) or is_supply(n_)):
                    by_net_d.setdefault(n_, set()).add(d_.name)
        decl_ports = set(c.ports or [])
        nonrail = [n_ for n_, ds_ in by_net_d.items() if len(ds_) >= 2 or n_ in decl_ports]
        drawn_lbls = {n for n in dr_label_nets(dr) if n in by_net_d}
        wired_nets = {w.net for w in dr.wires if w.net in nonrail} - drawn_lbls
        wire_share = len(wired_nets) / max(1, len(nonrail))
        n_port_lbls = sum(
            1 for lb in dr.labels if lb.kind == "port" and lb.net and not (is_ground(lb.net) or is_supply(lb.net))
        )
        if wire_share >= 0.60:
            b_phys = max(4.0, 0.78 * max(1, len(c.devices)) + 0.72 * n_port_lbls)
            b_eff = min(max(b_hat, 0.95 * b_phys), 1.25 * b_phys)
        else:
            b_eff = b_hat
        s_bend_hat = s_count_float(cb, b_eff, smooth=1.0)
        s_cross_hat = self.expected_s_cross(c, cx, st)

        # Penalize vacuous wire-chopping when topology expects continuous copper wires!
        int_lbls = sum(1 for n in drawn_lbls if is_internal_auto_net(n))
        if len(c.devices) <= 45 and len(nonrail) >= 2:
            if wire_share < 0.75 or int_lbls > 0:
                wire_mult = max(0.25, wire_share - 0.18 * int_lbls)
                s_cross_hat *= wire_mult
                s_bend_hat *= max(0.50, wire_mult)

        s_am_hat = 0.25 * (s_rel_hat + s_or_hat + s_bend_hat + s_cross_hat)
        return {
            "S_AM_hat": round(s_am_hat, 5),
            "S_rel_hat": round(s_rel_hat, 5),
            "S_orient_hat": round(s_or_hat, 5),
            "S_bend_hat": round(s_bend_hat, 5),
            "S_cross_hat": round(s_cross_hat, 5),
            "c_hat": round(c_hat, 2),
            "b_hat": round(b_hat, 2),
        }

    def agreement_score(self, c: Circuit, dr, st=None) -> float:
        """Reference-free multi-head convention agreement & expected `S_AM` of `dr` with `SpectralPrior` in `[0, 1]`."""
        from .drawing import label_nets as dr_label_nets

        st = st or recognize(c)
        exp_am = self.expected_amschem_score(c, dr, st)
        lprobs = self.predict_labels(c, st, tau=0.0)
        drawn_lbls = {n for n in dr_label_nets(dr) if n and not (is_ground(n) or is_supply(n))}
        lbl_acc = [p_l if n in drawn_lbls else (1.0 - p_l) for n, p_l in lprobs.items()]
        for n in drawn_lbls:
            if is_internal_auto_net(n):
                lbl_acc.append(0.05)
        s_lbl = float(np.mean(lbl_acc)) if lbl_acc else 0.85
        return float(0.82 * exp_am["S_AM_hat"] + 0.18 * s_lbl)

    def save(self, path):
        with open(path, "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load(path) -> "SpectralPrior":
        with open(path, "rb") as f:
            return pickle.load(f)
