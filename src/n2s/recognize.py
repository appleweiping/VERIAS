"""Rule-based analog structure recognition.

Produces method-independent annotations used both as placement constraints and as the
reference for convention metrics (so all methods are scored against the same structures).
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field

from .netlist import Circuit, Device, is_ground, is_supply

MOS = ("nmos", "pmos")
BJT = ("npn", "pnp")


@dataclass
class Structures:
    diff_pairs: list = field(default_factory=list)        # (a, b, common_source_net)
    mirrors: list = field(default_factory=list)           # [devices], gate net, diode device
    cascodes: list = field(default_factory=list)          # (lower, upper)
    cross_coupled: list = field(default_factory=list)     # (a, b)
    inverters: list = field(default_factory=list)         # (nmos, pmos)
    tails: list = field(default_factory=list)             # device names
    sym_pairs: list = field(default_factory=list)         # (a, b) mirror-symmetric pairs
    self_sym: list = field(default_factory=list)          # devices on the symmetry axis
    ports_in: list = field(default_factory=list)
    ports_out: list = field(default_factory=list)
    ports_bias: list = field(default_factory=list)
    ports_clk: list = field(default_factory=list)

    def as_dict(self):
        return {k: v for k, v in self.__dict__.items()}


def _upper_lower(d: Device):
    """(upper_net, lower_net) for current-carrying devices, by convention."""
    k = d.kind
    if k == "nmos":
        return d.pins["d"], d.pins["s"]
    if k == "pmos":
        return d.pins["s"], d.pins["d"]
    if k == "npn":
        return d.pins["c"], d.pins["e"]
    if k == "pnp":
        return d.pins["e"], d.pins["c"]
    if k == "diode":
        return d.pins["a"], d.pins["k"]
    if k == "njfet":
        return d.pins["d"], d.pins["s"]
    if k == "pjfet":
        return d.pins["s"], d.pins["d"]
    if k in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        return d.pins["p"], d.pins["n"]
    return None


def _ctrl(d: Device):
    return d.pins.get("g") if d.kind in MOS else d.pins.get("b") if d.kind in BJT else None


_INTERNAL = re.compile(r"^(net|n|node|_n|_u|x)\d+$", re.I)


def classify_port(net: str):
    n = net.lower()
    if is_ground(net) or is_supply(net):
        return "rail"
    if _INTERNAL.match(n):
        return None
    if re.search(r"clk|phi|ck\d|clock", n):
        return "clk"
    if re.search(r"out|vo\b|^vo|^o\d|ioutput", n):
        return "out"
    if re.search(r"bias|^vb|^ib|^vcm|^vref|^iref|^vbn|^vbp|casc|^vc\d", n):
        return "bias"
    if re.search(r"in|^vi|^vp$|^vn$|^ip$|^im$|^inp|^inn", n):
        return "in"
    return "other"


def recognize(c: Circuit) -> Structures:
    st = Structures()
    devs = [d for d in c.devices]
    mos = [d for d in devs if d.kind in MOS]
    bjt = [d for d in devs if d.kind in BJT]
    trans = mos + bjt

    def src(d):
        return d.pins.get("s") if d.kind in MOS else d.pins.get("e")

    def drn(d):
        return d.pins.get("d") if d.kind in MOS else d.pins.get("c")

    # Index transistors and all devices by net to avoid O(|D|^2) scans on large industrial netlists (up to 978+ devs)
    trans_by_src: dict = {}
    trans_by_drn: dict = {}
    mos_n_by_gd: dict = {}
    devs_by_net: dict = {}
    for d in devs:
        for n_pin in set(d.pins.values()):
            if n_pin:
                devs_by_net.setdefault(n_pin, []).append(d)
    for d in trans:
        s_net, d_net = src(d), drn(d)
        if s_net:
            trans_by_src.setdefault(s_net, []).append(d)
        if d_net:
            trans_by_drn.setdefault(d_net, []).append(d)
    for d in mos:
        if d.kind == "nmos":
            mos_n_by_gd.setdefault((d.pins["g"], d.pins["d"]), []).append(d)

    # differential pairs & cross-coupled pairs: both require shared source/emitter net
    used_dp = set()
    for s, group_s in trans_by_src.items():
        if len(group_s) < 2:
            continue
        non_rail = not (is_ground(s) or is_supply(s))
        for a, b in itertools.combinations(group_s, 2):
            if a.kind != b.kind:
                continue
            if non_rail and _ctrl(a) != _ctrl(b) and drn(a) != drn(b) and _ctrl(a) != drn(a) and _ctrl(b) != drn(b):
                st.diff_pairs.append((a.name, b.name, s))
                used_dp.update((a.name, b.name))
            if _ctrl(a) == drn(b) and _ctrl(b) == drn(a):
                st.cross_coupled.append((a.name, b.name))

    # current mirrors: shared control net & source net, at least one diode-connected
    groups = {}
    for d in trans:
        groups.setdefault((d.kind, _ctrl(d), src(d)), []).append(d)
    for (kind, g, s), ds in groups.items():
        if len(ds) >= 2:
            diode = [d.name for d in ds if drn(d) == g]
            if diode:
                st.mirrors.append(([d.name for d in ds], g, diode[0]))

    # cascodes: same polarity, lower.drain == upper.source
    for a in trans:
        dn_a = drn(a)
        if not dn_a or is_ground(dn_a) or is_supply(dn_a):
            continue
        for b in trans_by_src.get(dn_a, ()):
            if a.name != b.name and a.kind == b.kind and a.kind in ("nmos", "npn", "pmos", "pnp"):
                st.cascodes.append((a.name, b.name))

    # inverters
    for p in mos:
        if p.kind == "pmos":
            for n in mos_n_by_gd.get((p.pins["g"], p.pins["d"]), ()):
                st.inverters.append((n.name, p.name))

    # tails: transistor whose drain is the common source of a diff pair
    for a, b, s in st.diff_pairs:
        for d in trans_by_drn.get(s, ()):
            if d.name not in (a, b):
                st.tails.append(d.name)

    # symmetry propagation from diff pairs / cross-coupled pairs
    by_name = {d.name: d for d in devs}
    sym = set()
    net_pair = {}                       # mirrored nets: net -> its mirror image
    seeds = [(a, b) for a, b, _ in st.diff_pairs] + list(st.cross_coupled)

    def add_net_pairs(x, y):
        for r in x.pins:
            u, v = x.pins[r], y.pins.get(r)
            if v is not None and u != v:
                net_pair.setdefault(u, v)
                net_pair.setdefault(v, u)

    frontier = []
    for a, b in seeds:
        p = tuple(sorted((a, b)))
        if p not in sym:
            sym.add(p)
            frontier.append(p)
            add_net_pairs(by_name[a], by_name[b])
    in_pair = {n for p in sym for n in p}
    while frontier:
        a, b = frontier.pop()
        da, db = by_name[a], by_name[b]
        for role in da.pins:
            na, nb = da.pins[role], db.pins.get(role)
            if nb is None or na == nb or is_ground(na) or is_supply(na):
                continue
            for x in devs_by_net.get(na, ()):
                if x.name in in_pair:
                    continue
                for y in devs_by_net.get(nb, ()):
                    if y.name in in_pair or y.name == x.name or y.kind != x.kind:
                        continue
                    ok, mirrored = True, 0
                    for r, u in x.pins.items():
                        v = y.pins.get(r)
                        if v is None:
                            ok = False
                            break
                        if u == v:
                            continue
                        if net_pair.get(u) == v:
                            mirrored += 1
                            continue
                        ok = False
                        break
                    if ok and mirrored:
                        p = tuple(sorted((x.name, y.name)))
                        sym.add(p)
                        in_pair.update(p)
                        frontier.append(p)
                        add_net_pairs(x, y)
                        break
    st.sym_pairs = sorted(sym)
    in_pairs = {n for p in st.sym_pairs for n in p}
    # self-symmetric: devices sharing a net that both members of a pair share (e.g., tail)
    for a, b, s in st.diff_pairs:
        for d in devs_by_net.get(s, ()):
            if d.name not in in_pairs:
                st.self_sym.append(d.name)
    st.self_sym = sorted(set(st.self_sym))

    # ports
    for net in c.nets():
        cls = classify_port(net)
        if cls == "in":
            st.ports_in.append(net)
        elif cls == "out":
            st.ports_out.append(net)
        elif cls == "bias":
            st.ports_bias.append(net)
        elif cls == "clk":
            st.ports_clk.append(net)
    return st


def upper_lower(d: Device):
    return _upper_lower(d)
