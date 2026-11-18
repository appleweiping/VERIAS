"""Device correspondence query <-> exemplar by structural role (own matcher, LLM-free).

score(q, e) = base(q, e) + LAMBDA * neighbourhood term (similarity flooding over shared non-rail nets), then a
Hungarian assignment; pairs of incompatible kind classes are never matched.

base(q, e) =  kind term (same kind 1.0, same class 0.5)
            + WL agreement over rounds 1..3 (same colour at round k: weights 0.6, 0.9, 1.2; colours as topo_sim:
              anonymous device-net graph, MOS d/s merged, two-terminal ends interchangeable, bulk dropped)
            + role-net-class agreement (for each pin role: net class rail-gnd / rail-vdd / port-in / out / bias / clk /
              internal; Jaccard of the (role-class, net-class) multisets) * 1.0
            + structural-role agreement (diff half, mirror diode / output, cascode lo / hi, tail, cross-coupled,
              inverter n / p, sym pair, self-sym) Jaccard * 1.0
            + names (optional): exact name equal 0.4, same name-number rank within kind 0.2 (tie-breakers only)
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict

import numpy as np
from scipy.optimize import linear_sum_assignment

from n2s.netlist import is_ground, is_supply
from n2s.recognize import classify_port, recognize

LAMBDA = 0.6
ITERS = 4
ROUND_W = (0.0, 0.6, 0.9, 1.2)


def kclass(k: str) -> str:
    if k in ("nmos", "npn", "njfet"):
        return "ntr"
    if k in ("pmos", "pnp", "pjfet"):
        return "ptr"
    if k in ("vsrc", "isrc"):
        return "src"
    if k in ("vcvs", "vccs", "cccs", "ccvs"):
        return "ctrl"
    return k


def _h(s):
    return hashlib.blake2b(s.encode(), digest_size=5).hexdigest()


def _netcls(n):
    if not n:
        return "none"
    if is_ground(n):
        return "gnd"
    if is_supply(n):
        return "vdd"
    c = classify_port(n)
    return c or "int"


def _role(kind, role, pos):
    if kind in ("nmos", "pmos", "njfet", "pjfet") and role in ("d", "s"):
        return "ds"
    if kind in ("res", "cap", "ind") or (kind == "switch" and role in ("p", "n")):
        return "t"
    if kind == "subckt":
        return f"x{pos}"
    return role


def wl_colors(c, rounds=3):
    col, adj = {}, {}
    for i, d in enumerate(c.devices):
        dn = ("d", d.name)
        col[dn] = f"D:{d.kind}" + (f"{len(d.pins)}" if d.kind == "subckt" else "")
        adj.setdefault(dn, [])
        for pos, (role, net) in enumerate(d.pins.items()):
            if not net or (d.kind in ("nmos", "pmos") and role == "b"):
                continue
            nn = ("n", net)
            if nn not in col:
                col[nn] = "N:" + ("gnd" if is_ground(net) else "vdd" if is_supply(net) else "sig")
                adj[nn] = []
            lab = _role(d.kind, role, pos)
            adj[dn].append((lab, nn))
            adj[nn].append((lab, dn))
    hist = [{v[1]: col[v] for v in col if v[0] == "d"}]
    for _ in range(rounds):
        new = {}
        for v, c0 in col.items():
            nb = sorted(f"{lab}>{col[u]}" for lab, u in adj[v])
            new[v] = _h(c0 + "|" + ",".join(nb))
        col = new
        hist.append({v[1]: col[v] for v in col if v[0] == "d"})
    return hist


def struct_roles(c, st=None):
    st = st or recognize(c)
    R = defaultdict(set)
    for a, b, s in st.diff_pairs:
        R[a].add("diff")
        R[b].add("diff")
    for m in st.mirrors:
        devs, g, diode = m
        for x in devs:
            R[x].add("mir_diode" if x == diode else "mir_out")
    for lo, up in st.cascodes:
        R[lo].add("casc_lo")
        R[up].add("casc_hi")
    for t in st.cross_coupled:
        for x in t:
            R[x].add("xc")
    for n, p in st.inverters:
        R[n].add("inv_n")
        R[p].add("inv_p")
    for x in st.tails:
        R[x].add("tail")
    for a, b in st.sym_pairs:
        R[a].add("sym")
        R[b].add("sym")
    for x in st.self_sym:
        R[x].add("selfsym")
    return R


def _num(name):
    m = re.findall(r"\d+", name)
    return int(m[-1]) if m else -1


def _feat(c, st=None):
    st = st or recognize(c)
    roles = struct_roles(c, st)
    rn = {}
    for d in c.devices:
        ms = Counter()
        for pos, (r, n) in enumerate(d.pins.items()):
            if d.kind in ("nmos", "pmos") and r == "b":
                continue
            ms[(_role(d.kind, r, pos), _netcls(n))] += 1
        if d.kind in ("nmos", "pmos", "npn", "pnp"):
            g = d.pins.get("g", d.pins.get("b"))
            dr = d.pins.get("d", d.pins.get("c"))
            if g is not None and g == dr:
                ms[("diode", "1")] += 1
        rn[d.name] = ms
    # name-number rank within kind
    byk = defaultdict(list)
    for d in c.devices:
        byk[d.kind].append(d.name)
    rank = {}
    for k, ns in byk.items():
        ns = sorted(ns, key=lambda s: (_num(s), s))
        for i, n in enumerate(ns):
            rank[n] = i / max(1, len(ns) - 1)
    nbr = defaultdict(set)
    bynet = defaultdict(set)
    for d in c.devices:
        for r, n in d.pins.items():
            if n and not (is_ground(n) or is_supply(n)) and not (d.kind in ("nmos", "pmos") and r == "b"):
                bynet[n].add(d.name)
    for n, ds in bynet.items():
        for a in ds:
            nbr[a] |= ds - {a}
    return roles, rn, rank, nbr


def _jac(a: Counter, b: Counter):
    if not a and not b:
        return 1.0
    inter = sum((a & b).values())
    uni = sum((a | b).values())
    return inter / uni if uni else 0.0


def match(cq, ce, use_names=True, stq=None, ste=None):
    """{query device: exemplar device} and per-match score."""
    qd = [d for d in cq.devices]
    ed = [d for d in ce.devices]
    if not qd or not ed:
        return {}, {}
    hq, he = wl_colors(cq), wl_colors(ce)
    rq, nq, kq, Nq = _feat(cq, stq)
    re_, ne, ke, Ne = _feat(ce, ste)
    iq = {d.name: i for i, d in enumerate(qd)}
    ie = {d.name: j for j, d in enumerate(ed)}
    B = np.full((len(qd), len(ed)), -1e3)
    for i, a in enumerate(qd):
        for j, b in enumerate(ed):
            if kclass(a.kind) != kclass(b.kind):
                continue
            if a.kind == "subckt" and len(a.pins) != len(b.pins):
                s = 0.2
            else:
                s = 1.0 if a.kind == b.kind else 0.5
            for k in range(1, len(hq)):
                if hq[k].get(a.name) == he[k].get(b.name):
                    s += ROUND_W[k]
            s += _jac(nq[a.name], ne[b.name])
            s += _jac(Counter(rq.get(a.name, ())), Counter(re_.get(b.name, ())))
            if use_names:
                if a.name.lower() == b.name.lower():
                    s += 0.4
                if abs(kq.get(a.name, 0) - ke.get(b.name, 0)) < 1e-9:
                    s += 0.2
                else:
                    s += 0.2 * (1 - min(1.0, abs(kq.get(a.name, 0) - ke.get(b.name, 0))))
            B[i, j] = s
    valid = B > -1e2
    S = np.where(valid, B, 0.0)
    for _ in range(ITERS):
        S2 = B.copy()
        for i, a in enumerate(qd):
            na = [iq[x] for x in Nq.get(a.name, ())]
            if not na:
                continue
            for j, b in enumerate(ed):
                if not valid[i, j]:
                    continue
                nb = [ie[x] for x in Ne.get(b.name, ())]
                if not nb:
                    continue
                sub = S[np.ix_(na, nb)]
                # each query neighbour's best partner among the exemplar's neighbours, normalised
                t = float(np.mean(sub.max(axis=1)))
                deg_pen = abs(len(na) - len(nb)) / max(len(na), len(nb))
                S2[i, j] = B[i, j] + LAMBDA * t * (1 - 0.5 * deg_pen)
        S = np.where(valid, S2, 0.0)
        mx = S.max() if S.size else 1.0
        if mx > 0:
            S = S / mx * B[valid].max()           # keep the scale of B
    cost = np.where(valid, -S, 1e6)
    ri, ci = linear_sum_assignment(cost)
    m, sc = {}, {}
    for i, j in zip(ri, ci):
        if valid[i, j]:
            m[qd[i].name] = ed[j].name
            sc[qd[i].name] = float(S[i, j])
    return m, sc


def net_map(cq, ce, dmap):
    """{exemplar net: query net} by majority vote of matched devices' pins (MOS d/s by the better of the two role
    assignments against the already-voted nets / rail classes)."""
    bq = {d.name: d for d in cq.devices}
    be = {d.name: d for d in ce.devices}
    votes = defaultdict(Counter)
    for q, e in dmap.items():
        dq, de = bq[q], be[e]
        roles = [r for r in de.pins if r in dq.pins and not (dq.kind in ("nmos", "pmos") and r == "b")]
        swap = False
        if dq.kind in ("nmos", "pmos", "njfet", "pjfet") and "d" in roles and "s" in roles:
            def ok(rq, re__):
                return _netcls(dq.pins[rq]) == _netcls(de.pins[re__])
            straight = ok("d", "d") + ok("s", "s")
            crossed = ok("d", "s") + ok("s", "d")
            swap = crossed > straight
        if dq.kind in ("res", "cap", "ind") and "p" in roles and "n" in roles:
            def ok2(rq, re__):
                return _netcls(dq.pins[rq]) == _netcls(de.pins[re__])
            swap = (ok2("p", "n") + ok2("n", "p")) > (ok2("p", "p") + ok2("n", "n"))
        for r in roles:
            rq = r
            if swap:
                rq = {"d": "s", "s": "d", "p": "n", "n": "p"}.get(r, r)
            ne, nq = de.pins.get(r), dq.pins.get(rq)
            if ne and nq:
                votes[ne][nq] += 1
    out = {}
    used = Counter()
    for ne, cnt in sorted(votes.items(), key=lambda kv: -max(kv[1].values())):
        nq, k = cnt.most_common(1)[0]
        out[ne] = nq
    return out
