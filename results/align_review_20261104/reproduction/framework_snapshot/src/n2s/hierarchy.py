"""Functional hierarchy (WP-H; I6 §4.9-4.9.1; ROUND3_DECISIONS.md amendment 7: hierarchy must earn its place through
block-wise placement; METHOD_V3 §2.2-2.4 arrangement objects live in hierarchy_arr below).

Ownership invariant: each device is owned by exactly one node (a stage leaf, the design/instance level for relation
devices such as a Miller capacitor bridging two stages, or an 'other' stage). Relations (compensation,
bias_distribution, feedback) never own devices; they are an overlay. Structure children of a stage record the accepted
structures inside it (they own nothing; members in .evidence['members']).

Construction (I6 §4.9; port of the prototype stage_hierarchy + refine_blocks, with the canonical min-cut):
  1. instance level from Device.path (path[:-1] = instance path, ROUND3_PLAN §2.2) / Circuit.hierarchy; stages are
     built inside each instance;
  2. stages = channel-connected components over non-rail, non-body nets (MOS d/s, BJT c/e, R/L/sources, controlled-
     source outputs; gate nets and capacitors cut); accepted pairs kept together;
  3. bias generator: stages not reachable from signal_in gates (closed forward under "drives a net that gates a device
     of") that contain a diode reference or a current source and drive a gate net are bias stages; bias stages that
     drive each other merge into one bias block;
  4. capacitors: to a rail -> the stage of the other node; bridging stages -> owned by the parent level and listed in
     a 'compensation' relation; a mirror spanning stages is a 'bias_distribution' relation;
  5. roles by multi-source BFS from the input stages (gated by signal_in; fallback control_in): input / output (reached,
     no forward out-edge) / gain / other; an edge A->B is feedback iff dist[B] <= dist[A];
  6. block-size control: merge stages with <= T_min non-capacitor devices (not a complete accepted structure, not the
     only bias block) into a consumer, else a driver, else a neighbour (bias prefers bias; ties: most shared nets,
     same role, canonical WL signature). Reconciliation of the two I6 contract files: a tiny stage on the signal path
     (role input / gain / output) merges only into a neighbour of the same role, so a two-device output stage stays a
     stage (test_I6_final_contract.py::test_stage_hierarchy_bias_amp) while fragments without a signal role are merged
     (test_I6_review2_contract.py::test_block_size_control). Split stages with > K_max non-capacitor devices by a
     canonical balanced min-cut (CP-SAT, one worker, fixed seed; macros = accepted pairs, composites with tails,
     mirrors, cascode stacks; edge weight = shared non-rail nets; first macro fixed to side 0), recursively; parts keep
     the parent's role with part '1', '2', ...;
  7. signal flow and feedback recomputed on the final leaves; boundary nets exclude rails and body nets.
Renaming invariance (I6 §4.9.1): node ids are role + WL signature of the members + part (+ '#k' for WL-identical
duplicates), never names; instance names break only ties between WL-equivalent devices.

Contract note (WP0 skeleton test): every function / method raises NotImplementedError on an unsupported argument.
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field
from typing import NamedTuple

NODE_KINDS = ("design", "instance", "stage", "structure", "device")
STAGE_ROLES = ("bias", "input", "gain", "output", "other", "testbench")
RELATION_KINDS = ("compensation", "bias_distribution", "feedback")
SIGNAL_ROLES = ("input", "gain", "output")
K_MAX = 16
T_MIN = 2


@dataclass
class HNode:
    id: str                       # canonical: role + WL signature + part index (name-free)
    kind: str                     # one of NODE_KINDS
    role: str = "other"           # STAGE_ROLES, or the structure kind for kind='structure'
    devices: list = field(default_factory=list)      # devices OWNED by this node (leaf membership)
    children: list = field(default_factory=list)     # list[HNode]
    ports: dict = field(default_factory=dict)        # boundary net -> direction (in / out / bias / inout)
    margin: float = 0.0
    evidence: dict = field(default_factory=dict)
    path: tuple = ()              # instance path for kind='instance'
    part: str = ""                # '' or '1', '2', ... for split parts

    def walk(self):
        """Pre-order iterator over this node and its descendants."""
        if self.kind not in NODE_KINDS:
            raise NotImplementedError(f"HNode kind {self.kind!r}")
        stack = [self]
        while stack:
            n = stack.pop()
            yield n
            stack.extend(reversed(n.children))


@dataclass
class HRelation:
    kind: str                     # one of RELATION_KINDS; overlay, never owns devices
    devices: tuple = ()
    blocks: tuple = ()            # HNode ids
    nets: tuple = ()
    device: str | None = None     # the single device of a compensation relation (e.g. the Miller capacitor)


class FlowEdge(NamedTuple):
    """One stage-level signal-flow edge: the net driven by `src` gates a device of `dst`."""
    src: str
    dst: str
    net: str
    src_role: str
    dst_role: str


@dataclass
class SignalFlow:
    edges: list = field(default_factory=list)        # FlowEdge (src_block, dst_block, net, roles)
    feedback: list = field(default_factory=list)     # back edges (FlowEdge) with .src_role / .dst_role
    dist: dict = field(default_factory=dict)         # block id -> BFS distance from the input stages
    inputs: list = field(default_factory=list)       # input block ids


@dataclass
class Hierarchy:
    root: HNode
    relations: list = field(default_factory=list)    # list[HRelation]
    signal_flow: SignalFlow = field(default_factory=SignalFlow)
    roles: object = None                             # roles.RoleMap incl. S10 signal_out
    circuit: object = None                           # the Circuit it was built for (boundary nets)
    merged: dict = field(default_factory=dict)       # diagnostics: merges, splits, unsplittable blocks

    def owner(self, dev: str) -> HNode:
        if self.root.kind != "design":
            raise NotImplementedError(f"Hierarchy root kind {self.root.kind!r}")
        for n in self.root.walk():
            if dev in n.devices:
                return n
        raise KeyError(dev)

    def leaves(self) -> list:
        if self.root.kind != "design":
            raise NotImplementedError(f"Hierarchy root kind {self.root.kind!r}")
        return [n for n in self.root.walk() if n.kind == "stage"]

    def node(self, nid: str) -> HNode:
        if self.root.kind != "design":
            raise NotImplementedError(f"Hierarchy root kind {self.root.kind!r}")
        for n in self.root.walk():
            if n.id == nid:
                return n
        raise KeyError(nid)

    def members(self, node) -> set:
        """Devices owned by `node` or its descendants (`node` may be an HNode or an id)."""
        if self.root.kind != "design":
            raise NotImplementedError(f"Hierarchy root kind {self.root.kind!r}")
        n = self.node(node) if isinstance(node, str) else node
        return {d for x in n.walk() for d in x.devices}

    def boundary_nets(self, node) -> set:
        """Nets with a terminal inside `node` and one outside, excluding rails and body nets."""
        if self.circuit is None:
            raise NotImplementedError("Hierarchy.boundary_nets needs the circuit (built by build_hierarchy)")
        inside = self.members(node)
        rm = self.roles
        ins, outs = set(), set()
        for d in self.circuit.devices:
            for n in d.pins.values():
                if rm is not None and (rm.is_rail(n) or rm.is_body(n)):
                    continue
                (ins if d.name in inside else outs).add(n)
        return ins & outs

    def walk(self):
        """Pre-order iterator over every node (tests call h.walk())."""
        if self.root.kind != "design":
            raise NotImplementedError(f"Hierarchy root kind {self.root.kind!r}")
        return self.root.walk()

    def partition(self) -> list:
        """Leaf device lists (canonical leaf order) plus one singleton per design/instance-level device."""
        if self.root.kind != "design":
            raise NotImplementedError(f"Hierarchy root kind {self.root.kind!r}")
        out = [list(n.devices) for n in self.leaves()]
        for n in self.root.walk():
            if n.kind in ("design", "instance"):
                out.extend([d] for d in n.devices)
        return out


def build_hierarchy(c, st, roles=None, kmax: int = K_MAX, tmin: int = T_MIN) -> Hierarchy:
    """S9-S10 of the inference order: stages, bias merge, ownership, overlay, signal flow, block-size control."""
    if kmax < 2 or tmin < 0:
        raise NotImplementedError(f"build_hierarchy: kmax={kmax}, tmin={tmin} not supported")
    import networkx as nx

    from .canon import set_signature, stable_colours
    from .recognize import TR, _ctrl, _drn, _src, recognize
    from .roles import NetRole, with_roles
    if st is None or getattr(st, "version", "r2") != "r3":
        st = recognize(c, roles=roles) if roles is not None else recognize(c, mode="declared")
    rm = roles if roles is not None else st.roles
    by = {d.name: d for d in c.devices}
    sc = stable_colours(c, rm)                    # stable WL colours: name-free tie-breaks (I6 §4.9.1)
    dk = {k[1]: v for k, v in sc.items() if k[0] == "D"}
    nk = {k[1]: v for k, v in sc.items() if k[0] == "N"}
    crank = {n: i for i, n in enumerate(sorted(by, key=lambda x: (dk[x], x)))}

    def blocked(n):
        return n is None or rm.is_rail(n) or rm.is_body(n)

    def inst(d):
        p = tuple(getattr(by[d], "path", ()) or ())
        return p[:-1] if len(p) > 1 else ()

    def channel(d):
        if d.kind in TR:
            ch = [_drn(d), _src(d)]
        elif d.kind in ("vcvs", "vccs"):
            ch = [d.pins.get("p"), d.pins.get("n")]
        else:
            ch = list(d.pins.values())
        return [n for n in ch if not blocked(n)]

    def gates(d):
        if d.kind in TR:
            return [n for n in (_ctrl(d),) if not blocked(n)]
        if d.kind in ("vcvs", "vccs"):
            return [n for n in (d.pins.get("cp"), d.pins.get("cn")) if not blocked(n)]
        return []

    caps = [d.name for d in c.devices if d.kind == "cap"]
    noncap = sorted((n for n in by if by[n].kind != "cap"), key=crank.get)
    # ------------------------------------------------------------------ 2. stages (within each instance)
    g = nx.Graph()
    g.add_nodes_from(noncap)
    bynet = defaultdict(list)
    for name in noncap:
        for n in channel(by[name]):
            bynet[n].append(name)
    for n in sorted(bynet):
        per_inst = defaultdict(list)
        for x in bynet[n]:
            per_inst[inst(x)].append(x)
        for xs in per_inst.values():
            for a, b in zip(xs, xs[1:]):
                g.add_edge(a, b)
    for a, b in st.sym_pairs:
        if a in g and b in g and inst(a) == inst(b):
            g.add_edge(a, b)
    comps = sorted((set(cc) for cc in nx.connected_components(g)), key=lambda s: min(crank[d] for d in s))
    where = {d: i for i, cc in enumerate(comps) for d in cc}
    drives = defaultdict(set)
    for n, ds in bynet.items():
        for d in ds:
            drives[where[d]].add(n)
    gated_by = defaultdict(set)
    for name in noncap:
        for n in gates(by[name]):
            gated_by[n].add(where[name])
    nrole = {n: r.role for n, r in rm.roles.items()}
    sig_in = {n for n, r in nrole.items() if r == "signal_in"} or {n for n, r in nrole.items() if r == "control_in"}
    stage_in = defaultdict(set)
    for name in noncap:
        for n in gates(by[name]):
            stage_in[where[name]].add(n)
    # ------------------------------------------------------------------ 3. bias generator
    reach = {i for i in range(len(comps)) if stage_in[i] & sig_in}
    frontier = sorted(reach)
    while frontier:
        i = frontier.pop()
        for n in drives[i]:
            for j in gated_by.get(n, ()):
                if j not in reach:
                    reach.add(j)
                    frontier.append(j)
    bias_only = set()
    for i in range(len(comps)):
        dn = [n for n in drives[i] if gated_by.get(n)]
        has_ref = any(by[d].kind in TR and _ctrl(by[d]) == _drn(by[d]) for d in comps[i]) or \
            any(by[d].kind == "isrc" for d in comps[i])
        if i not in reach and has_ref and dn:
            bias_only.add(i)
    bg = nx.Graph()
    bg.add_nodes_from(sorted(bias_only))
    for i in sorted(bias_only):
        for n in drives[i]:
            for j in gated_by.get(n, ()):
                if j in bias_only and j != i and inst_of_comp(comps, i, inst) == inst_of_comp(comps, j, inst):
                    bg.add_edge(i, j)
    blocks = []
    for cc in sorted(nx.connected_components(bg), key=lambda s: min(s)):
        blocks.append({"devices": set().union(*(comps[i] for i in cc)), "role": "bias", "part": ""})
    for i in range(len(comps)):
        if i not in bias_only:
            blocks.append({"devices": set(comps[i]), "role": None, "part": ""})
    # ------------------------------------------------------------------ 4. capacitors
    design_devs = []

    def net_blocks():
        out = defaultdict(set)
        for bi, b in enumerate(blocks):
            for d in b["devices"]:
                for n in channel(by[d]) + gates(by[d]):
                    out[n].add(bi)
        return out
    nb = net_blocks()
    for cap in sorted(caps, key=crank.get):
        ends = [n for n in by[cap].pins.values() if not blocked(n)]
        bs = sorted({b for n in ends for b in nb.get(n, ()) if inst_of_block(blocks[b], inst) == inst(cap)})
        if len(bs) >= 2:
            design_devs.append(cap)
        elif bs:
            blocks[bs[0]]["devices"].add(cap)
        else:
            blocks.append({"devices": {cap}, "role": "other", "part": ""})
    # ------------------------------------------------------------------ 5. roles (signal flow on stage blocks)
    _assign_roles(blocks, by, gates, channel, sig_in, nrole)
    # ------------------------------------------------------------------ 6. block-size control
    atoms = _atoms(st, by, _drn, TR)
    blocks, merged = _merge_tiny(blocks, by, rm, dk, channel, gates, atoms, tmin, inst, nk)
    blocks, splits, unsplit = _split_large(blocks, by, rm, dk, crank, atoms, kmax, nk)
    # ------------------------------------------------------------------ nodes
    blocks.sort(key=lambda b: min(crank[d] for d in b["devices"]))
    ids, seen = [], defaultdict(int)
    for b in blocks:
        base = f"{b['role'] or 'other'}:{set_signature(b['devices'], dk)}" + (f":{b['part']}" if b["part"] else "")
        seen[base] += 1
        ids.append(base if seen[base] == 1 else f"{base}#{seen[base]}")
    leaves = [HNode(id=nid, kind="stage", role=b["role"] or "other",
                    devices=sorted(b["devices"], key=crank.get), part=b["part"],
                    evidence={"merged": b.get("merged", 0), "unsplittable": bool(b.get("unsplittable"))})
              for nid, b in zip(ids, blocks)]
    bidx = {d: i for i, b in enumerate(blocks) for d in b["devices"]}
    # flow on the final leaves
    flow = _flow(leaves, by, bidx, gates, channel, sig_in)
    # relations
    relations = []
    for cap in design_devs:
        ends = [n for n in by[cap].pins.values() if not blocked(n)]
        bs = sorted({bidx[d.name] for n in ends for d in c.devices if d.name in bidx and n in d.pins.values()
                     and d.name != cap})
        relations.append(HRelation("compensation", (cap,), tuple(leaves[i].id for i in bs), tuple(sorted(ends)), cap))
    for devs, gate, _ref in st.mirrors:
        bs = sorted({bidx[d] for d in devs if d in bidx})
        if len(bs) >= 2:
            relations.append(HRelation("bias_distribution", tuple(sorted(devs, key=crank.get)),
                                       tuple(leaves[i].id for i in bs), (gate,)))
    for e in flow.feedback:
        relations.append(HRelation("feedback", (), (e.src, e.dst), (e.net,)))
    # structure children (accepted structures inside one stage)
    for comp in st.composites:
        members = sorted({d for p in comp["pairs"] for d in p} | set(comp["tail"]) | set(comp["extras"]), key=crank.get)
        ls = {bidx[d] for d in members if d in bidx}
        if len(ls) == 1:
            leaf = leaves[ls.pop()]
            leaf.children.append(HNode(id=f"{leaf.id}/{comp['kind']}:{set_signature(members, dk)}", kind="structure",
                                       role=comp["kind"], margin=comp["margin"], evidence={"members": members}))
    for devs, gate, _ref in st.mirrors:
        ls = {bidx[d] for d in devs if d in bidx}
        if len(ls) == 1:
            leaf = leaves[ls.pop()]
            members = sorted(devs, key=crank.get)
            leaf.children.append(HNode(id=f"{leaf.id}/mirror:{set_signature(members, dk)}", kind="structure",
                                       role="mirror", evidence={"members": members}))
    # instance level
    root = HNode(id="design", kind="design", role="design", devices=[])
    inst_nodes = {(): root}

    def inst_node(path):
        if path in inst_nodes:
            return inst_nodes[path]
        parent = inst_node(path[:-1])
        h = getattr(c, "hierarchy", None) or {}
        hi = h.get(path)
        node = HNode(id="inst:" + "/".join(path), kind="instance", role=getattr(hi, "cell", "") or "instance",
                     path=path, evidence={"cell": getattr(hi, "cell", None)})
        parent.children.append(node)
        inst_nodes[path] = node
        return node
    for leaf in leaves:
        inst_node(inst(leaf.devices[0])).children.append(leaf)
    for cap in design_devs:
        inst_node(inst(cap)).devices.append(cap)
    # S10: signal_out and ports
    driven_by, sensed_by = defaultdict(set), defaultdict(set)
    for i, leaf in enumerate(leaves):
        for d in leaf.devices:
            for n in channel(by[d]):
                driven_by[n].add(i)
            for n in gates(by[d]):
                sensed_by[n].add(i)
    upd = {}
    for i, leaf in enumerate(leaves):
        if leaf.role != "output":
            continue
        for n in sorted({n for d in leaf.devices for n in channel(by[d])}):
            if not (sensed_by.get(n, set()) - {i}) and nrole.get(n) == "internal":
                upd[n] = NetRole(n, "signal_out", "S10", 1.0, 0.7310585786300049, (), None)
    rm2 = with_roles(rm, upd) if upd else rm
    h = Hierarchy(root=root, relations=relations, signal_flow=flow, roles=rm2, circuit=c,
                  merged={"merges": merged, "splits": splits, "unsplittable": unsplit})
    for i, leaf in enumerate(leaves):
        ports = {}
        for n in sorted(h.boundary_nets(leaf)):
            r = rm2.role(n)
            if r == "bias":
                ports[n] = "bias"
            elif i in driven_by.get(n, ()) and (driven_by.get(n, set()) | sensed_by.get(n, set())) - {i}:
                ports[n] = "out" if not (driven_by.get(n, set()) - {i}) else "inout"
            else:
                ports[n] = "in"
        leaf.ports = ports
        leaf.margin = 1.0
    return h


def inst_of_comp(comps, i, inst):
    """Instance path of a stage component (all members share it by construction)."""
    if not comps[i]:
        raise NotImplementedError("empty stage component")
    return inst(next(iter(comps[i])))


def inst_of_block(b, inst):
    """Instance path of a block (first member)."""
    if not b["devices"]:
        raise NotImplementedError("empty block")
    return inst(sorted(b["devices"])[0])


def _assign_roles(blocks, by, gates, channel, sig_in, nrole):
    """Stage roles by multi-source BFS from the input stages (prototype rules)."""
    if blocks is None:
        raise NotImplementedError("no blocks")
    bidx = {d: bi for bi, b in enumerate(blocks) for d in b["devices"]}
    sigb = [bi for bi, b in enumerate(blocks) if b["role"] != "bias"]
    succ = defaultdict(set)
    for bi in sigb:
        drv = {n for d in blocks[bi]["devices"] for n in channel(by[d])}
        for d, j in bidx.items():
            if j == bi or blocks[j]["role"] == "bias":
                continue
            if any(n in drv for n in gates(by[d])):
                succ[bi].add(j)
    inputs = [bi for bi in sigb if any(n in sig_in for d in blocks[bi]["devices"] for n in gates(by[d]))]
    if not inputs:
        ctl_in = {n for n, r in nrole.items() if r == "control_in"}
        inputs = [bi for bi in sigb if any(n in ctl_in for d in blocks[bi]["devices"] for n in gates(by[d]))]
    dist = {s: 0 for s in inputs}
    q = list(inputs)
    while q:
        u = q.pop(0)
        for v in sorted(succ[u]):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    fwd_out = {u: {v for v in succ[u] if u in dist and v in dist and dist[v] > dist[u]} for u in sigb}
    for bi in sigb:
        b = blocks[bi]
        if b["role"]:
            continue
        if bi in inputs:
            b["role"] = "input"
        elif bi in dist and not fwd_out[bi]:
            b["role"] = "output"
        elif bi in dist:
            b["role"] = "gain"
        else:
            b["role"] = "other"


def _atoms(st, by, drn, TR):
    """Macros that block-size control never cuts: accepted pairs, composites with their tails, mirrors, cascodes."""
    if st is None:
        raise NotImplementedError("no structures")
    atoms = [set(p) for p in st.sym_pairs]
    for comp in st.composites:
        atoms.append({d for p in comp["pairs"] for d in p} | set(comp["tail"]))
    for b in st.banks:
        atoms.append(set(b["devices"]) | set(b.get("tail", ())))
    atoms += [set(m[0]) for m in st.mirrors]
    atoms += [set(cc) for cc in st.cascodes]
    return atoms


def _merge_tiny(blocks, by, rm, dk, channel, gates, atoms, tmin, inst, nk=None):
    """Merge stages with <= tmin non-capacitor devices (I6 §4.9 step 6; see the module docstring). Ties are broken by
    name-free signatures (WL colours of the block's devices, then of its nets)."""
    if tmin < 0:
        raise NotImplementedError("tmin < 0")
    pairset = {frozenset(a) for a in atoms}
    merges = 0
    nk = nk or {}

    def core(b):
        return {d for d in b["devices"] if by[d].kind != "cap"}

    def sig(b):
        return (tuple(sorted(str(dk.get(d, "")) for d in b["devices"])),
                tuple(sorted(str(nk.get(n, "")) for n in nets(b))))

    def drives(b):
        return {n for d in b["devices"] for n in channel(by[d])}

    def gts(b):
        return {n for d in b["devices"] for n in gates(by[d])}

    def nets(b):
        return {n for d in b["devices"] for n in by[d].pins.values() if not (rm.is_rail(n) or rm.is_body(n))}

    def complete(b):
        cs = frozenset(core(b))
        return cs in pairset or any(cs == frozenset(a) for a in atoms)

    def binst(b):
        return inst(sorted(b["devices"])[0])

    while True:
        nbias = sum(1 for b in blocks if b["role"] == "bias")
        tiny = [i for i, b in enumerate(blocks) if 0 < len(core(b)) <= tmin and not complete(b)
                and not (b["role"] == "bias" and nbias == 1)]
        if not tiny:
            break
        tiny.sort(key=lambda i: (sig(blocks[i]), i))
        done = False
        for i in tiny:
            bi = blocks[i]
            dr, gt, nt = drives(bi), gts(bi), nets(bi)
            others = [j for j in range(len(blocks)) if j != i and blocks[j]["devices"] and binst(blocks[j]) == binst(bi)]
            if bi["role"] in SIGNAL_ROLES:
                others = [j for j in others if blocks[j]["role"] == bi["role"]]
            cons = [j for j in others if dr & gts(blocks[j])]
            drv = [j for j in others if gt & drives(blocks[j])]
            nbr = [j for j in others if nt & nets(blocks[j])]
            if bi["role"] == "bias":
                pref = [j for j in nbr if blocks[j]["role"] == "bias"] or cons or drv or nbr
            else:
                pref = cons or drv or nbr
            if not pref:
                continue
            j = max(pref, key=lambda j: (len(nt & nets(blocks[j])), blocks[j]["role"] == bi["role"], sig(blocks[j]), -j))
            blocks[j]["devices"] |= bi["devices"]
            blocks[j]["merged"] = blocks[j].get("merged", 0) + 1
            bi["devices"] = set()
            merges += 1
            done = True
            break
        blocks = [b for b in blocks if b["devices"]]
        if not done:
            break
    return blocks, merges


def _split_large(blocks, by, rm, dk, crank, atoms, kmax, nk=None):
    """Split stages with > kmax non-capacitor devices by a canonical balanced min-cut (recursive)."""
    if kmax < 2:
        raise NotImplementedError("kmax < 2")
    out, splits, unsplit = [], 0, 0
    stack = list(blocks)
    while stack:
        b = stack.pop(0)
        core = [d for d in b["devices"] if by[d].kind != "cap"]
        if len(core) <= kmax:
            out.append(b)
            continue
        uf = {d: d for d in b["devices"]}

        def find(a):
            while uf[a] != a:
                uf[a] = uf[uf[a]]
                a = uf[a]
            return a
        for a in atoms:
            a_in = sorted((d for d in a if d in uf), key=crank.get)
            for u, v in zip(a_in, a_in[1:]):
                uf[find(u)] = find(v)
        mac = defaultdict(set)
        for d in b["devices"]:
            mac[find(d)].add(d)
        macs = sorted(mac.values(), key=lambda s: (tuple(sorted(str(dk.get(d, "")) for d in s)), min(crank[d] for d in s)))
        if len(macs) < 2:
            b["unsplittable"] = True
            unsplit += 1
            out.append(b)
            continue
        nk_ = nk or {}
        sigs = [(tuple(sorted(str(dk.get(d, "")) for d in s)),
                 tuple(sorted(str(nk_.get(n, "")) for d in s for n in by[d].pins.values()))) for s in macs]
        side = _min_cut(macs, by, rm, kmax, sigs)
        parts = [set().union(*[macs[i] for i in range(len(macs)) if side[i] == k]) for k in (0, 1)]
        if not parts[0] or not parts[1]:
            b["unsplittable"] = True
            unsplit += 1
            out.append(b)
            continue
        splits += 1
        for k, devs in enumerate(parts):
            stack.append({"role": b["role"], "devices": devs, "part": b["part"] + str(k + 1)})
    return out, splits, unsplit


def _min_cut(macs, by, rm, kmax, sigs=None):
    """Balanced min-cut bisection of the macro graph (CP-SAT, one worker, seed 0). Returns side per macro.
    Canonical tie-break among optimal cuts (name-free): with sigs (one signature per macro), lexicographically
    minimise, signature class by signature class in sorted order, the number of side-1 macros of that class."""
    if len(macs) < 2:
        raise NotImplementedError("min-cut needs >= 2 macros")
    from ortools.sat.python import cp_model

    from .recognize import _CpSolver
    size = [sum(1 for d in s if by[d].kind != "cap") or 1 for s in macs]
    total = sum(size)
    mnets = [{n for d in s for n in by[d].pins.values() if not (rm.is_rail(n) or rm.is_body(n))} for s in macs]
    edges = [(i, j, len(mnets[i] & mnets[j])) for i in range(len(macs)) for j in range(i + 1, len(macs))
             if mnets[i] & mnets[j]]
    cap = kmax if total <= 2 * kmax else math.ceil(total / 2)
    cap = max(cap, max(size))
    while True:
        m = cp_model.CpModel()
        x = [m.NewBoolVar(f"x{i}") for i in range(len(macs))]
        m.Add(x[0] == 0)
        s1 = sum(size[i] * x[i] for i in range(len(macs)))
        m.Add(s1 >= 1)
        m.Add(s1 <= min(cap, total - 1))
        m.Add(total - s1 <= cap)
        cut = []
        for i, j, w in edges:
            e = m.NewBoolVar(f"e{i}_{j}")
            m.Add(e >= x[i] - x[j])
            m.Add(e >= x[j] - x[i])
            cut.append(w * e)
        imb = m.NewIntVar(0, total, "imb")
        m.AddAbsEquality(imb, total - 2 * s1)
        m.Minimize((total + 1) * sum(cut) + imb)
        s = _CpSolver()
        s.parameters.num_workers = 1
        s.parameters.random_seed = 0
        s.parameters.max_deterministic_time = 0.5 if len(macs) > 24 else 2.0
        st = s.Solve(m)
        if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            sol = [s.Value(v) for v in x]
            if st == cp_model.OPTIMAL and sigs is not None:
                opt = int(round(s.ObjectiveValue()))
                m.Add((total + 1) * sum(cut) + imb <= opt)
                spent = 0.0
                for sg in sorted(set(sigs)):
                    cls = [x[i] for i in range(len(macs)) if sigs[i] == sg]
                    if len(cls) == len(macs) or spent > 3.0:      # nothing to decide / tie-break budget used up
                        break
                    m.Minimize(sum(cls))
                    s2 = _CpSolver()
                    s2.parameters.num_workers = 1
                    s2.parameters.random_seed = 0
                    s2.parameters.max_deterministic_time = 0.5
                    st2 = s2.Solve(m)
                    spent += s2.ResponseProto().deterministic_time
                    if st2 != cp_model.OPTIMAL:
                        break
                    sol = [s2.Value(v) for v in x]
                    m.Add(sum(cls) <= int(round(s2.ObjectiveValue())))
            return sol
        if cap >= total - 1:
            break
        cap += 1
    half, acc, side = total / 2, 0, []          # canonical halving (never reached for >= 2 macros)
    for i in range(len(macs)):
        side.append(0 if acc < half or i == 0 else 1)
        acc += size[i]
    return side


def _flow(leaves, by, bidx, gates, channel, sig_in):
    """Signal flow on the final leaves: A->B if a net driven by A gates a device of B; feedback iff dist[B] <= dist[A]."""
    if leaves is None:
        raise NotImplementedError("no leaves")
    sig = [i for i, n in enumerate(leaves) if n.role != "bias"]
    succ = defaultdict(dict)
    for i in sig:
        drv = {n for d in leaves[i].devices for n in channel(by[d])}
        for d, j in sorted(bidx.items()):
            if j == i or leaves[j].role == "bias":
                continue
            for n in gates(by[d]):
                if n in drv:
                    succ[i].setdefault(j, set()).add(n)
    inputs = [i for i in sig if leaves[i].role == "input"]
    dist = {s: 0 for s in inputs}
    q = list(inputs)
    while q:
        u = q.pop(0)
        for v in sorted(succ[u]):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    fl = SignalFlow(dist={leaves[i].id: d for i, d in dist.items()}, inputs=[leaves[i].id for i in inputs])
    for u in sorted(succ):
        for v in sorted(succ[u]):
            for n in sorted(succ[u][v]):
                e = FlowEdge(leaves[u].id, leaves[v].id, n, leaves[u].role, leaves[v].role)
                fl.edges.append(e)
                if u in dist and v in dist and dist[v] <= dist[u]:
                    fl.feedback.append(e)
    return fl


# METHOD_V3 §2.2-2.5 arrangement objects and zero-LLM generators (implemented in n2s/arrangement.py, WP-H)
from .arrangement import (Arrangement, ArrCtx, Direction, PairClasses, PairSet, ReserveStream, Zsrc,  # noqa: E402
                          alt_partitions, arrangement_neighbours, arrangements_random, build_ctx, classify_pairs,
                          decorate, default_pairset, from_plan, gen_part, make_arr, matched_edit, prox_enumerate,
                          soft_edit, split_union, stage_view, undecorated, undecorated_sat_only, with_blocks,
                          with_satellites, zsrc)

__all__ = ["NODE_KINDS", "STAGE_ROLES", "RELATION_KINDS", "K_MAX", "T_MIN", "HNode", "HRelation", "FlowEdge",
           "SignalFlow", "Hierarchy", "build_hierarchy", "Arrangement", "ArrCtx", "Direction", "PairClasses", "PairSet",
           "ReserveStream", "Zsrc", "alt_partitions", "arrangement_neighbours", "arrangements_random", "build_ctx",
           "classify_pairs", "decorate", "default_pairset", "from_plan", "gen_part", "make_arr", "matched_edit",
           "prox_enumerate", "soft_edit", "split_union", "stage_view", "undecorated", "undecorated_sat_only",
           "with_blocks", "with_satellites", "zsrc"]
