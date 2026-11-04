"""Label space, structural net roles and crossing participation.  Port target: `n2s/labels.py` (WP-J).

- `struct_roles` is a port of the I3 final design (`r3/I3/I3g_roles.py::struct_roles`, sha256 4491ebb9...), unchanged
  except that rails come from the active rail context (the probe engine always calls it inside the RoleMap context).
- `label_space(c, 'g_free')` = I8 §4.5 A(c): non-rail nets with >= 2 device-pin incidences, MOS bulk excluded.
- `eligible(ctx)` = `label_space(c, 'g_free')` minus the nets on the Z-src forward main path (METHOD_V3 §2.3; D-M4).
- `crossing_nets(sch)` = I3 pilot rule (same as `metrics.readability`): nets taking part in >= 1 proper crossing.
"""
from __future__ import annotations

import itertools
from collections import defaultdict

CONV_S = ("bias_ref", "gate_ext", "clk_named")
VIOL_S = ("sig_in", "fb", "chan", "isolated")
MOS = ("nmos", "pmos")
BJT = ("npn", "pnp")
PASSIVE = ("res", "cap", "ind", "diode")
INDEP = ("vsrc", "isrc")


def _ctrl(d):
    return d.pins.get("g") if d.kind in MOS else d.pins.get("b") if d.kind in BJT else None


def _drn(d):
    return d.pins.get("d") if d.kind in MOS else d.pins.get("c") if d.kind in BJT else None


def _src(d):
    return d.pins.get("s") if d.kind in MOS else d.pins.get("e") if d.kind in BJT else None


def struct_roles(c, st, use_names=True):
    """dict net -> structural role for every non-rail net of circuit c (I3 §6.3; port of I3g_roles.struct_roles)."""
    import networkx as nx

    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    from n2s.recognize import classify_port

    rail = lambda n: is_ground(n) or is_supply(n)  # noqa: E731
    nets = [n for n in c.nets() if not rail(n)]
    gate_pins, drive_pins, indep_pins = defaultdict(int), defaultdict(int), defaultdict(int)
    diode_ref = set()
    G = nx.DiGraph()
    G.add_nodes_from(nets)
    drn_edges, src_edges = set(), set()
    for d in c.devices:
        k = d.kind
        if k in MOS or k in BJT:
            g, dr, s = _ctrl(d), _drn(d), _src(d)
            if g is not None and g == dr:
                diode_ref.add(g)
            for role, n in d.pins.items():
                if rail(n) or (k in MOS and role == "b"):
                    continue
                if n == g and role in ("g", "b"):
                    gate_pins[n] += 1
                elif role in ("d", "c") and n == g:
                    pass
                else:
                    drive_pins[n] += 1
            for out, kind_ in ((dr, "d"), (s, "s")):
                if g and out and not rail(g) and not rail(out) and g != out:
                    G.add_edge(g, out)
                    (drn_edges if kind_ == "d" else src_edges).add((g, out))
        elif k in ("vcvs", "vccs"):
            for role, n in d.pins.items():
                if rail(n):
                    continue
                (gate_pins if role in ("cp", "cn") else drive_pins)[n] += 1
            for a in (d.pins.get("cp"), d.pins.get("cn")):
                for b in (d.pins.get("p"), d.pins.get("n")):
                    if a and b and not rail(a) and not rail(b) and a != b:
                        G.add_edge(a, b)
                        drn_edges.add((a, b))
        elif k in PASSIVE:
            a, b = list(d.pins.values())[:2]
            for n in (a, b):
                if not rail(n):
                    drive_pins[n] += 1
            if not rail(a) and not rail(b) and a != b:
                G.add_edge(a, b)
                G.add_edge(b, a)
        elif k in INDEP:
            for n in d.pins.values():
                if not rail(n):
                    indep_pins[n] += 1
        else:
            for n in d.pins.values():
                if not rail(n):
                    drive_pins[n] += 1
    trans = {d.name: d for d in c.devices if d.kind in MOS or d.kind in BJT}
    gate_only = {n for n in nets if drive_pins[n] == 0 and gate_pins[n] > 0}
    sig_in = set()
    for a, b, _s in st.diff_pairs:
        for x in (a, b):
            g = _ctrl(trans[x]) if x in trans else None
            if g and not rail(g):
                sig_in.add(g)
    if use_names:
        sig_in |= {n for n in gate_only if classify_port(n) == "in"}
        sig_in -= {n for n in gate_only if classify_port(n) in ("bias", "clk")}
    sig_path = set()
    for s in sig_in:
        if s in G:
            sig_path |= nx.descendants(G, s)
    sig_path -= sig_in
    Gf = G.copy()
    Gf.remove_edges_from([e for e in src_edges if e not in drn_edges])
    fb = set()
    for comp in nx.strongly_connected_components(Gf):
        if len(comp) < 2:
            continue
        if any((u, v) in drn_edges for u in comp for v in comp if u != v and Gf.has_edge(u, v)):
            fb |= {n for n in comp if drive_pins[n] > 0 and gate_pins[n] > 0}
    roles = {}
    for n in nets:
        driven = drive_pins[n] > 0
        if n in diode_ref and n not in sig_path and n not in sig_in:
            r = "bias_ref"
        elif not driven:
            if gate_pins[n] == 0:
                r = "isolated" if n not in diode_ref else "bias_ref"
            elif n in sig_in:
                r = "sig_in"
            else:
                r = "gate_ext"
        elif n in fb:
            r = "fb"
        else:
            r = "chan"
        if use_names and r in ("chan", "fb", "isolated") and gate_pins[n] > 0 and classify_port(n) == "clk":
            r = "clk_named"
        roles[n] = r
    return roles


def label_space(c, gate: str = "g_free") -> list:
    """Sorted admissible label nets. g_free: non-rail nets with >= 2 device-pin incidences, MOS bulk excluded.
    g_name: non-rail and classify_port(n) is not None (round-2 rule)."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    from n2s.recognize import classify_port
    if gate == "g_name":
        return sorted(n for n in c.nets() if not (is_ground(n) or is_supply(n)) and classify_port(n) is not None)
    if gate != "g_free":
        raise ValueError(gate)
    cnt = defaultdict(int)
    for d in c.devices:
        for role, n in d.pins.items():
            if d.kind in MOS and role == "b":
                continue
            cnt[n] += 1
    return sorted(n for n, k in cnt.items() if k >= 2 and not (is_ground(n) or is_supply(n)))


def crossing_nets(sch) -> dict:
    """{net: number of proper crossings it takes part in} (junction dots excluded; same rule as readability)."""
    from n2s.metrics import _proper_cross, _segments
    segs = _segments(sch)
    dots = [(x, y) for (x, y, _) in sch.dots.values()]
    cnt = {}
    for s1, s2 in itertools.combinations(segs, 2):
        if s1[0] == s2[0]:
            continue
        p = _proper_cross(s1, s2)
        if p is None or any(abs(p[0] - d[0]) < 2 and abs(p[1] - d[1]) < 2 for d in dots):
            continue
        for s in (s1, s2):
            if s[1]:
                cnt[s[1]] = cnt.get(s[1], 0) + 1
    return cnt


def reader_path_metrics(c, drawn_labels, roles, sig_in=None, outs=None):
    """lookups_io and fb_broken (evaluation only; never enters selection). Port of I3g_roles.reader_path_metrics."""
    import networkx as nx

    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    from n2s.recognize import classify_port
    rail = lambda n: is_ground(n) or is_supply(n)  # noqa: E731
    G = nx.DiGraph()
    G.add_nodes_from(n for n in c.nets() if not rail(n))
    for d in c.devices:
        if d.kind in MOS or d.kind in BJT:
            g = _ctrl(d)
            for out in (_drn(d), _src(d)):
                if g and out and not rail(g) and not rail(out) and g != out:
                    G.add_edge(g, out)
        elif d.kind in PASSIVE:
            a, b = list(d.pins.values())[:2]
            if not rail(a) and not rail(b) and a != b:
                G.add_edge(a, b)
                G.add_edge(b, a)
        elif d.kind in ("vcvs", "vccs"):
            for a in (d.pins.get("cp"), d.pins.get("cn")):
                for b in (d.pins.get("p"), d.pins.get("n")):
                    if a and b and not rail(a) and not rail(b) and a != b:
                        G.add_edge(a, b)
    lab = set(drawn_labels)
    ins = sig_in if sig_in is not None else ([n for n, r in roles.items() if r == "sig_in"] or
                                              [n for n in roles if classify_port(n) == "in"])
    outs = outs if outs is not None else [n for n in roles if classify_port(n) == "out"]
    best = None
    for s in ins:
        if s not in G:
            continue
        dist = nx.single_source_dijkstra_path_length(G, s, weight=lambda u, v, a: 1 if v in lab else 0)
        for t in outs:
            if t in dist:
                v = dist[t] + (1 if s in lab else 0)
                best = v if best is None else min(best, v)
    fb_nets = [n for n, r in roles.items() if r == "fb"]
    return {"lookups_io": best, "fb_broken": int(any(n in lab for n in fb_nets)) if fb_nets else None,
            "has_fb": bool(fb_nets)}


__all__ = ["CONV_S", "VIOL_S", "struct_roles", "label_space", "crossing_nets", "reader_path_metrics"]
