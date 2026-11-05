# Vendored from pw-server r3/I6/final2/common_I6r.py (sha256 a20f96c715b0697038a80f9d60eb6db159be3dafd2fc6f839a7249e407e5a9fa).
# Vendoring edits (imports only): the sys.path line and the module-level run_bench import were removed, proto_I6 is
# imported relatively, and sets() imports run_bench lazily. Every function body is unchanged, except one round-7
# edit behind a default-off parameter: refine_blocks(keep=...) (flag biaschain; empty keep = the vendored body).
"""I6 round-3 review-2 probes: shared helpers (read-only use of dev sources and of r3/I6/final/proto_I6.py).

- sets(): benchmark sets as in sweep_I6.py
- declared(c): name-list rails (the default 'declared rails' policy of the design)
- rename_keep(c, keep): rename every net not in `keep` and every device, shuffle device order
- structures(c, res): accepted-only Structures, axis groups and tail lists from a prototype result (as place_probe_I6)
- solve_model(...): the round-2 CP-SAT placement model (place._place_single, copied via place_probe_I6.place_variant)
  with optional solution hint / fix-to-hint, and optional block contiguity (NoOverlap2D over block boxes, axis groups
  split per block, cross-block coaxiality soft)
- constructive(c, groups, blocks): the one-row mirrored placement of the feasibility lemma
- refine_blocks(c, res): stage partition of the prototype + tiny-block merge + oversized-stage split
"""
from __future__ import annotations

import math
import random
import sys
from collections import Counter, defaultdict

import networkx as nx  # noqa: E402
from ortools.sat.python import cp_model  # noqa: E402

import n2s.place as P  # noqa: E402
from n2s import datasets as D  # noqa: E402
from n2s.netlist import Circuit, Device, is_ground_r3 as is_ground, is_ground_by_name_r3 as is_ground_by_name, is_supply, is_supply_by_name  # noqa: E402
from n2s.recognize import Structures, recognize  # noqa: E402
from .proto_I6 import TR, conns_of, ctrl, drn, src, term_class  # noqa: E402


def sets(names):
    from run_bench import load_set  # vendoring edit: lazy import
    allsets = {"AG-dev": lambda: load_set("ag_main", 30, 0), "AG-test": lambda: load_set("ag_test", 30, 1),
               "ALIGN-main": lambda: load_set("align_main", 0, 0), "LTspice": lambda: load_set("ltspice", 0, 0),
               "AG-all": lambda: D.analoggenie()}
    return {k: allsets[k]() for k in names}


def declared(c):
    g = tuple(sorted(n for n in c.nets() if is_ground_by_name(n)))
    s = tuple(sorted(n for n in c.nets() if is_supply_by_name(n)))
    if "0" not in g and "0" in c.nets():
        g = g + ("0",)
    return g, s


def rename_keep(c, keep, seed=0):
    rng = random.Random(seed)
    nets = [n for n in c.nets() if n not in keep]
    perm = list(range(len(nets)))
    rng.shuffle(perm)
    nren = {n: f"q{perm[i] + 1}" for i, n in enumerate(nets)}
    nren.update({k: k for k in keep})
    ids = list(range(len(c.devices)))
    rng.shuffle(ids)
    dren = {d.name: f"{d.name[0]}z{ids[i] + 1}" for i, d in enumerate(c.devices)}
    devs = [Device(dren[d.name], d.kind, {r: nren[x] for r, x in d.pins.items()}, d.model, dict(d.params)) for d in c.devices]
    rng.shuffle(devs)
    return Circuit(name=c.name + "_ren", devices=devs), nren, dren


def structures(c, res):
    st0 = recognize(c)
    groups = [list(map(tuple, g)) for g in res["groups"]]
    selfs = {}
    gi_of = {d: gi for gi, g in enumerate(groups) for p in g for d in p}
    for k in res["seeds"].values():
        if k.status == "accepted" and k.kind == "diff":
            for t in res["tails"]:
                if t in [d.name for d in c.devices if k.node in d.pins.values()]:
                    selfs.setdefault(gi_of[k.key[0]], []).append(t)
    st = Structures(diff_pairs=[(k.key[0], k.key[1], k.node) for k in res["seeds"].values()
                                if k.status == "accepted" and k.kind == "diff"],
                    mirrors=[(m["devices"], m["gate"], m["ref"]) for m in res["mirrors"]], cascodes=res["cascodes"],
                    tails=res["tails"], sym_pairs=[tuple(p) for p in res["pairs"]],
                    self_sym=sorted({t for v in selfs.values() for t in v}),
                    ports_in=st0.ports_in, ports_out=st0.ports_out, ports_bias=st0.ports_bias, ports_clk=st0.ports_clk)
    return st, groups, {k: sorted(set(v)) for k, v in selfs.items()}


def constructive(c, groups, blocks=None):
    """Feasibility-lemma placement: one row; inside each block (or the whole circuit) pair j at columns
    (start+j, start+n_b-1-j), unpaired devices in the middle."""
    names = [d.name for d in c.devices]
    order = blocks if blocks else [names]
    allp = [p for g in groups for p in g]
    col, start = {}, 0
    for b in order:
        bs = set(b)
        pin = [p for p in allp if p[0] in bs and p[1] in bs]
        nb = len(b)
        paired = set()
        for j, (a, bb) in enumerate(pin):
            col[a], col[bb] = start + j, start + nb - 1 - j
            paired |= {a, bb}
        rest = [d for d in b if d not in paired]
        for k, d in enumerate(rest):
            col[d] = start + len(pin) + k
        start += nb
    return {d: 0 for d in names}, col


def solve_model(c, st, groups, selfs, time_limit=10.0, seed=0, hint=None, fix=False, blocks=None, workers=4,
                interleave=True, sym=True):
    infos, lvl = P.analyze_devices(c)
    names = [d.name for d in c.devices]
    n = len(names)
    by = {d.name: d for d in c.devices}
    above, below = {}, {}
    for nm, inf in infos.items():
        if inf.upper is not None and inf.vertical:
            below.setdefault(inf.upper, []).append(nm)
            above.setdefault(inf.lower, []).append(nm)
    chain = 1
    if oriented_levels := [v for k, v in lvl.items() if not is_ground(k)]:
        chain = max(oriented_levels) + 1
    R = max(1, min(chain, n)) + (1 if any(not i.vertical for i in infos.values()) else 0)
    C = max(2, n)
    m = cp_model.CpModel()
    r = {d: m.NewIntVar(0, R - 1, f"r_{d}") for d in names}
    x = {d: m.NewIntVar(0, C - 1, f"x_{d}") for d in names}
    m.AddAllDifferent([r[d] * C + x[d] for d in names])
    cost = []
    W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT, W_PLAN, W_WIDTH = 60, 12, 8, 40, 2, 3, 2, 6, 1
    W_GND = 6
    for net, tops in above.items():
        if is_ground(net) or is_supply(net):
            continue
        for t in tops:
            for b in below.get(net, []):
                if t == b:
                    continue
                s = m.NewIntVar(0, R, f"so_{t}_{b}")
                m.Add(r[t] + 1 <= r[b] + s)
                cost.append(W_ORDER * s)
    for nm, inf in infos.items():
        if inf.upper is not None and inf.vertical:
            if is_supply(inf.upper):
                cost.append(W_RAIL * r[nm])
            if is_ground(inf.lower) and not is_supply(inf.upper):
                dv = m.NewIntVar(0, R, f"gb_{nm}")
                m.Add(dv == (R - 1) - r[nm])
                cost.append(W_GND * dv)
    for net, tops in above.items():
        bots = below.get(net, [])
        if len(tops) == 1 and len(bots) == 1 and not (is_ground(net) or is_supply(net)):
            t, b = tops[0], bots[0]
            dx = m.NewIntVar(0, C, f"st_{t}_{b}")
            m.AddAbsEquality(dx, x[t] - x[b])
            cost.append(W_STACK * dx)
    # symmetry (optionally split per block)
    blk_of = {d: bi for bi, b in enumerate(blocks) for d in b} if blocks else {}
    g2, s2, cross = [], {}, []
    for gi, grp in enumerate(groups if sym else []):
        parts = defaultdict(list)
        for p in grp:
            parts[blk_of.get(p[0], -1)].append(p)
        ids = []
        for k in sorted(parts):
            g2.append(parts[k])
            ids.append(len(g2) - 1)
        for t in selfs.get(gi, []):
            tgt = next((i for i in ids if blk_of.get(g2[i][0][0], -1) == blk_of.get(t, -1)), ids[0])
            s2.setdefault(tgt, []).append(t)
        cross.append(ids)
    axes = {}
    for gi, grp in enumerate(g2):
        A2 = m.NewIntVar(0, 2 * (C - 1), f"axis_{gi}")
        axes[gi] = A2
        for a, b in grp:
            m.Add(r[a] == r[b])
            m.Add(x[a] + x[b] == A2)
            m.Add(x[a] != x[b])
        for d in s2.get(gi, []):
            dv = m.NewIntVar(0, 2 * C, f"sa_{d}")
            m.AddAbsEquality(dv, 2 * x[d] - A2)
            cost.append(W_SYM * dv)
    for ids in cross:
        for i, j in zip(ids, ids[1:]):
            dv = m.NewIntVar(0, 2 * C, f"ca_{i}_{j}")
            m.AddAbsEquality(dv, axes[i] - axes[j])
            cost.append(W_SYM * dv)
    nets = {}
    for d in c.devices:
        for role, net in d.pins.items():
            if is_ground(net) or is_supply(net):
                continue
            nets.setdefault(net, set()).add(d.name)
    for net, ds in nets.items():
        ds = sorted(ds)
        if len(ds) < 2:
            continue
        lo = m.NewIntVar(0, C - 1, f"xl_{net}")
        hi = m.NewIntVar(0, C - 1, f"xh_{net}")
        rlo = m.NewIntVar(0, R - 1, f"rl_{net}")
        rhi = m.NewIntVar(0, R - 1, f"rh_{net}")
        for d in ds:
            m.Add(lo <= x[d])
            m.Add(hi >= x[d])
            m.Add(rlo <= r[d])
            m.Add(rhi >= r[d])
        w = 1 if len(ds) <= 4 else 0.5
        cost.append(int(W_HPWL * 2 * w) * (hi - lo))
        cost.append(W_VSPAN * (rhi - rlo))
    width = m.NewIntVar(0, C - 1, "width")
    for d in names:
        m.Add(width >= x[d])
    cost.append(W_WIDTH * 3 * width)
    paired = {d for g in g2 for p in g for d in p}
    for d in names:
        nets_d = set(by[d].pins.values())
        if any(nn in st.ports_in for nn in nets_d) and d not in paired:
            cost.append(W_PORT * x[d])
        if any(nn in st.ports_out for nn in nets_d):
            dvx = m.NewIntVar(0, C, f"po_{d}")
            m.Add(dvx == width - x[d])
            cost.append(W_PORT * dvx)
    if blocks:
        ivx, ivy = [], []
        for bi, b in enumerate(blocks):
            xl, xh = m.NewIntVar(0, C - 1, f"bxl{bi}"), m.NewIntVar(0, C - 1, f"bxh{bi}")
            yl, yh = m.NewIntVar(0, R - 1, f"byl{bi}"), m.NewIntVar(0, R - 1, f"byh{bi}")
            for d in b:
                m.Add(xl <= x[d])
                m.Add(xh >= x[d])
                m.Add(yl <= r[d])
                m.Add(yh >= r[d])
            sx, ex = m.NewIntVar(1, C, f"bsx{bi}"), m.NewIntVar(1, C, f"bex{bi}")
            m.Add(sx == xh - xl + 1)
            m.Add(ex == xh + 1)
            sy, ey = m.NewIntVar(1, R, f"bsy{bi}"), m.NewIntVar(1, R, f"bey{bi}")
            m.Add(sy == yh - yl + 1)
            m.Add(ey == yh + 1)
            ivx.append(m.NewIntervalVar(xl, sx, ex, f"ix{bi}"))
            ivy.append(m.NewIntervalVar(yl, sy, ey, f"iy{bi}"))
        m.AddNoOverlap2D(ivx, ivy)
    if hint:
        for d in names:
            m.AddHint(r[d], min(hint[0][d], R - 1))
            m.AddHint(x[d], min(hint[1][d], C - 1))
    m.Minimize(sum(cost))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = workers
    solver.parameters.random_seed = seed
    solver.parameters.max_deterministic_time = time_limit
    solver.parameters.interleave_search = interleave
    solver.parameters.max_time_in_seconds = 12 * time_limit
    if fix:
        solver.parameters.fix_variables_to_their_hinted_value = True
    import time as _t
    t0 = _t.perf_counter()
    status = solver.Solve(m)
    wall = _t.perf_counter() - t0
    info = {"status": solver.StatusName(status), "wall": round(wall, 3),
            "det": round(solver.ResponseProto().deterministic_time, 3), "R": R, "C": C}
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, info, None
    info.update(obj=solver.ObjectiveValue(), bound=solver.BestObjectiveBound())
    row = {d: solver.Value(r[d]) for d in names}
    col = {d: solver.Value(x[d]) for d in names}
    used_c, used_r = sorted(set(col.values())), sorted(set(row.values()))
    rc, rr = {v: i for i, v in enumerate(used_c)}, {v: i for i, v in enumerate(used_r)}
    pl = P.Placement(row={d: rr[v] for d, v in row.items()}, col={d: rc[v] for d, v in col.items()}, info=infos,
                     n_rows=len(used_r), n_cols=len(used_c), status=solver.StatusName(status),
                     objective=solver.ObjectiveValue(), solve_time=solver.WallTime())
    P._choose_orientations(c, pl, st, groups)
    info["used_cols"] = len(used_c)
    return pl, info, (row, col)


# --------------------------------------------------------------------------------------------- block refinement
def _channel_nets(d, rl, gio=None):
    if d.kind in TR:
        ch = [drn(d), src(d)]
    elif d.kind in ("vcvs", "vccs"):
        ch = [d.pins.get("p"), d.pins.get("n")]
    elif gio and d.name in gio:            # round 7 (n2s, flag glyphio): a gate glyph drives its output only
        ch = [d.pins.get(r) for r in gio[d.name][1]]
    else:
        ch = list(d.pins.values())
    return {n for n in ch if n is not None and n not in rl}


def refine_blocks(c, res, kmax=16, tmin=2, merge=True, split=True, keep=()):
    """Stage blocks of the prototype (proto_I6.stage_hierarchy) + block-size control.
    merge: a block with <= tmin non-capacitor devices that is not a complete accepted pair / composite / mirror and is
           not the only bias block is merged into a consumer (a block gated by a net it drives), else a driver, else a
           neighbour; ties: most shared nets, same role, then canonical (WL) signature.
    split: a block with > kmax non-capacitor devices is bisected (Kernighan-Lin on the macro graph: accepted pairs and
           composites with their tails, mirrors and cascode stacks contracted; nodes inserted in WL order) until
           every part has <= kmax devices or is a single macro.
    keep (round 7, flag biaschain): device sets of blocks that are complete structures of their own (a bias diode
           chain) and are never merged as tiny blocks; empty = the vendored behaviour.
    Returns list of {"role", "devices", "part"} and the list of devices not in any block (compensation caps)."""
    rails = res["rails"]
    rl = rails.supply | rails.ground
    by = {d.name: d for d in c.devices}
    dk = res["dk"]
    gio = res.get("glyph_io") or {}        # round 7 (n2s, flag glyphio): gate glyphs read inputs, drive outputs
    blocks = [{"role": b["role"], "devices": set(b["devices"]), "part": ""} for b in res["stages"]["blocks"]]
    inblk = {d for b in blocks for d in b["devices"]}
    loose = sorted(d.name for d in c.devices if d.name not in inblk)
    pairs = [tuple(p) for p in res["pairs"]]
    pairset = {frozenset(p) for p in pairs}
    mirr = [frozenset(m["devices"]) for m in res["mirrors"]]
    # composite node groups: accepted seeds sharing a node + tails on that node
    node_groups = defaultdict(set)
    for k in res["seeds"].values():
        if k.status in ("accepted", "bank") and k.node is not None:
            node_groups[k.node] |= set(k.key)
    for nde, ds in list(node_groups.items()):
        ds |= {d.name for d in c.devices if d.kind in TR and drn(d) == nde and d.name not in ds}
    atoms = [set(p) for p in pairs] + [set(v) for v in node_groups.values()] + [set(m) for m in mirr] + \
            [set(cc) for cc in res["cascodes"]]

    def core(b):
        return {d for d in b["devices"] if by[d].kind != "cap"}

    def sig(b):
        return tuple(sorted(str(dk.get(d, "")) for d in b["devices"]))

    def drives(b):
        return set().union(*[_channel_nets(by[d], rl, gio) for d in b["devices"]]) if b["devices"] else set()

    def gates(b):
        out = set()
        for d in b["devices"]:
            dv = by[d]
            if dv.kind in TR and ctrl(dv) not in rl:
                out.add(ctrl(dv))
            if dv.kind in ("vcvs", "vccs"):
                out |= {dv.pins.get("cp"), dv.pins.get("cn")} - rl - {None}
            if d in gio:                   # round 7 (flag glyphio): glyph inputs gate like transistor gates
                out |= {dv.pins.get(r) for r in gio[d][0]} - rl - {None}
        return out

    def nets(b):
        return {n for d in b["devices"] for n in by[d].pins.values() if n not in rl}

    keep = {frozenset(k) for k in keep}          # round 7 (flag biaschain): kept whole, never merged as tiny

    def complete_structure(b):
        cs = core(b)
        if keep and frozenset(cs) in keep:      # round 7 (flag biaschain)
            return True
        return any(cs == a for a in atoms) or frozenset(cs) in pairset

    if merge:
        while True:
            nbias = sum(1 for b in blocks if b["role"] == "bias")
            tiny = [i for i, b in enumerate(blocks) if 0 < len(core(b)) <= tmin and not complete_structure(b)
                    and not (b["role"] == "bias" and nbias == 1)]
            if not tiny:
                break
            tiny.sort(key=lambda i: sig(blocks[i]))
            done = False
            for i in tiny:
                bi = blocks[i]
                dr, gt, nt = drives(bi), gates(bi), nets(bi)
                others = [j for j in range(len(blocks)) if j != i and blocks[j]["devices"]]
                cons = [j for j in others if dr & gates(blocks[j])]
                drv = [j for j in others if gt & drives(blocks[j])]
                nb = [j for j in others if nt & nets(blocks[j])]
                if bi["role"] == "bias":
                    pref = [j for j in nb if blocks[j]["role"] == "bias"] or cons or drv or nb
                else:
                    pref = cons or drv or nb
                if not pref:
                    continue
                j = max(pref, key=lambda j: (len(nt & nets(blocks[j])), blocks[j]["role"] == bi["role"], sig(blocks[j])))
                blocks[j]["devices"] |= bi["devices"]
                blocks[j]["merged"] = blocks[j].get("merged", 0) + 1
                bi["devices"] = set()
                done = True
                break
            blocks = [b for b in blocks if b["devices"]]
            if not done:
                break
    if split:
        out = []
        stack = list(blocks)
        while stack:
            b = stack.pop(0)
            cs = core(b)
            if len(cs) <= kmax:
                out.append(b)
                continue
            # macro graph
            uf = {d: d for d in b["devices"]}

            def find(a):
                while uf[a] != a:
                    uf[a] = uf[uf[a]]
                    a = uf[a]
                return a
            for a in atoms:
                a_in = [d for d in a if d in uf]
                for u, v in zip(a_in, a_in[1:]):
                    uf[find(u)] = find(v)
            mac = defaultdict(set)
            for d in b["devices"]:
                mac[find(d)].add(d)
            macs = sorted(mac.values(), key=lambda s: (tuple(sorted(str(dk.get(d, "")) for d in s)), sorted(s)))
            if len(macs) < 2:
                b["unsplittable"] = True
                out.append(b)
                continue
            G = nx.Graph()
            for i in range(len(macs)):
                G.add_node(i)
            mnets = [{n for d in s for n in by[d].pins.values() if n not in rl} for s in macs]
            for i in range(len(macs)):
                for j in range(i + 1, len(macs)):
                    w = len(mnets[i] & mnets[j])
                    if w:
                        G.add_edge(i, j, weight=w)
            # initial partition: canonical order, first half by device count
            tot = sum(len(s) for s in macs)
            acc, A = 0, set()
            for i in range(len(macs)):
                if acc < tot / 2:
                    A.add(i)
                    acc += len(macs[i])
            Bp = set(range(len(macs))) - A
            if not Bp:
                Bp = {max(A)}
                A -= Bp
            try:
                A, Bp = nx.algorithms.community.kernighan_lin_bisection(G, partition=(A, Bp), weight="weight", seed=0)
            except Exception:  # noqa: BLE001
                pass
            for k, side in enumerate((A, Bp)):
                devs = set().union(*[macs[i] for i in side])
                stack.append({"role": b["role"], "devices": devs, "part": (b["part"] + str(k + 1))})
        blocks = out
    return blocks, loose


def block_stats(c, blocks):
    by = {d.name: d for d in c.devices}
    sizes = [sum(1 for d in b["devices"] if by[d].kind != "cap") for b in blocks]
    sizes = [s for s in sizes if s > 0]
    n = sum(1 for d in c.devices if d.kind != "cap") or 1
    return sizes, (max(sizes) / n if sizes else 0)
