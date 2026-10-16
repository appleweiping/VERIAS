"""Two-level verification of container drawings (WP-H; ROUND3_PLAN.md §2.4 part Q; I6 §4.13).

quotient_check(sch, c, h): Q(c, H) contracts each block into a super-node whose pins are its boundary nets; Q(sch) has
one super-node per container with its hports as name-bound pins, plus root-level wires, design-level devices and
rails. Passes iff Q(sch) == Q(c, H) with fixed bindings (hport name <-> net), there is no unported crossing and no
transit, and device-to-container membership equals the hierarchy's ownership. Concretely:
  * membership: every container holds exactly the devices of one block (Hierarchy leaf, or a block of the given
    partition, e.g. a METHOD_V3 arrangement); a block of >= `min_devices` devices has a container; every other device
    sits at the root;
  * binding: every hport is connected (geometrically: pins, wires, dots, junctions, labels by name) to exactly the
    netlist net it names, and that net is a boundary net of its container's block; every boundary net of a container's
    block is bound by an hport of that container or by a net label inside it;
  * quotient: two containers whose hports are connected carry the same net, and each boundary net links exactly the
    blocks that the circuit's partition links;
  * no unported crossing (a wire crossing a container border away from an hport of that container) and no transit (a
    wire of a net with no terminal in the container running through its interior).
view_check(sch, c): reports collapsed containers; passes only if none is collapsed (or the collapsed view is the
generated block page, sch.meta['block_page']). File-level (level 1, the I1/I2 verifier) and view-level results are
reported separately. drawio.view_check / drawio.quotient_check (imported by the I6 tests) re-export these (WP-D).

Geometry convention: Container.x/y/w/h, HPort.x/y, Inst.x/y and wire points are absolute page coordinates (the reader
resolves the parent chain, I6 §4.13 "Read").

Contract note (WP0 skeleton test): every function raises NotImplementedError on an unsupported argument.
"""
from __future__ import annotations

TOL = 1.5


def quotient_check(sch, c, h, min_devices: int = 3) -> dict:
    """{'ok', 'issues', 'unported', 'transit_crossings', 'membership_ok', 'binding_ok', ...} for a container drawing
    (`ok` is None when the drawing has no containers)."""
    if not hasattr(sch, "containers"):
        raise NotImplementedError("containers.quotient_check needs a round-3 Schematic (containers, hports)")
    from .extract import UF, _on_segment
    blocks = _blocks_of(h)
    by = {d.name: d for d in c.devices}
    rails = _rail_test(c, h)
    issues = []
    rep = {"ok": None, "issues": issues, "unported": 0, "transit_crossings": 0, "membership_ok": None,
           "binding_ok": None, "n_containers": len(sch.containers), "n_hports": len(getattr(sch, "hports", {}) or {}),
           "missing_ports": [], "misbound": []}
    if not sch.containers:
        issues.append("no containers")
        return rep
    # ---------------------------------------------------------------- membership
    dev_inst = {}
    for iid, inst in sch.insts.items():
        if inst.role == "device":
            name = (inst.dev or (inst.label or "").split("\n")[0].split(":")[0] or iid).strip()
            if name in by:
                dev_inst[name] = iid
    boxes = {k: (ct.x, ct.y, ct.x + ct.w, ct.y + ct.h) for k, ct in sch.containers.items()}

    def centre(iid):
        x0, y0, x1, y1 = sch.insts[iid].bbox()
        return (x0 + x1) / 2, (y0 + y1) / 2

    def inside(p, box, strict=False):
        x, y = p
        x0, y0, x1, y1 = box
        if strict:
            return x0 + TOL < x < x1 - TOL and y0 + TOL < y < y1 - TOL
        return x0 - TOL <= x <= x1 + TOL and y0 - TOL <= y <= y1 + TOL
    cont_devs = {}
    for k, ct in sch.containers.items():
        mem = [m for m in (ct.members or []) if m in sch.insts]
        if mem:
            ds = {sch.insts[m].dev or m for m in mem if sch.insts[m].role == "device"}
            ds = {d for d in ds if d in by} | {d for d, iid in dev_inst.items() if iid in mem}
        else:
            ds = {d for d, iid in dev_inst.items() if inside(centre(iid), boxes[k], strict=True)}
        cont_devs[k] = ds
    block_of = {}
    for bi, b in enumerate(blocks):
        for d in b:
            block_of[d] = bi
    cont_block = {}
    mem_ok = True
    for k, ds in sorted(cont_devs.items()):
        cand = {block_of.get(d) for d in ds}
        if len(cand) == 1 and None not in cand and set(blocks[cand.pop()]) == ds:
            cont_block[k] = block_of[next(iter(ds))]
        else:
            mem_ok = False
            issues.append(f"membership: container {k} holds {sorted(ds)}, which is not one block of the hierarchy")
    in_cont = {d for ds in cont_devs.values() for d in ds}
    for bi, b in enumerate(blocks):
        if len(b) >= min_devices and bi not in cont_block.values():
            mem_ok = False
            issues.append(f"membership: block {bi} ({len(b)} devices) has no container")
    for d in by:
        if d not in in_cont and block_of.get(d) in cont_block.values():
            mem_ok = False
            issues.append(f"membership: device {d} outside the container of its block")
    rep["membership_ok"] = mem_ok
    # ---------------------------------------------------------------- connectivity (geometric, hports as junctions)
    uf = UF()
    pins = []
    for iid, inst in sch.insts.items():
        for role in inst.sym.pins:
            key = ("pin", iid, role)
            uf.find(key)
            pins.append((key, inst.pin_xy(role)))
        if inst.role in ("netlabel", "port") and inst.label:
            uf.union(("pin", iid, "t"), ("name", inst.label.strip().lower()))
        elif inst.role in ("gnd", "vdd") and inst.label:
            uf.union(("pin", iid, "t"), ("name", inst.label.strip().lower()))
    hp = getattr(sch, "hports", {}) or {}
    for hid, p in hp.items():
        uf.find(("hport", hid))
        pins.append((("hport", hid), (p.x, p.y)))
    for did, (x, y, _n) in sch.dots.items():
        uf.find(("dot", did))
        pins.append((("dot", did), (x, y)))
    segs = []
    for k, w in enumerate(sch.wires):
        uf.find(("w", k))
        for a, b in zip(w.pts, w.pts[1:]):
            segs.append((("w", k), a, b))
    for key, p in pins:
        for wk, a, b in segs:
            if _on_segment(p, a, b):
                uf.union(key, wk)
    for k, w in enumerate(sch.wires):
        for p in (w.pts[0], w.pts[-1]):
            for wk2, a, b in segs:
                if wk2 != ("w", k) and _on_segment(p, a, b):
                    uf.union(("w", k), wk2)
    for i in range(len(pins)):
        for j in range(i + 1, len(pins)):
            (ka, pa), (kb, pb) = pins[i], pins[j]
            if abs(pa[0] - pb[0]) <= TOL and abs(pa[1] - pb[1]) <= TOL:
                uf.union(ka, kb)
    comp_nets = {}
    for d, iid in dev_inst.items():
        inst = sch.insts[iid]
        # The file reader uses symbol pin roles directly; generated Inst.pin_map
        # is an in-memory convenience and is absent after a saved-file round trip.
        pin_map = inst.pin_map or {r: r for r in inst.sym.pins}
        for srole, drole in pin_map.items():
            net = by[d].pins.get(drole)
            if net is not None:
                comp_nets.setdefault(uf.find(("pin", iid, srole)), set()).add(net)
    # ---------------------------------------------------------------- bindings
    # design-level interface elements (port terminals, net labels, named rail glyphs) are pins of the root super-node:
    # a block net that reaches one of them outside the container crosses the border like a boundary net
    bind_ok = True
    bnets = {bi: _boundary(c, b, rails) for bi, b in enumerate(blocks)}
    block_nets = {bi: {n for d in b if d in by for n in by[d].pins.values()} for bi, b in enumerate(blocks)}
    lower = {n.lower(): n for n in c.nets()}
    ext_pos = {}
    for iid, inst in sch.insts.items():
        if inst.role in ("port", "netlabel") and (inst.label or inst.net):
            nm = lower.get((inst.label or inst.net or "").strip().lower())
            if nm is not None:
                ext_pos.setdefault(nm, []).append(inst.pin_xy("t") if "t" in inst.sym.pins else centre(iid))
    for p in getattr(getattr(c, "interface", None), "ports", None) or []:
        ext_pos.setdefault(p.name, [])
    req = {}
    for k, bi in cont_block.items():
        outside = {n for n, pts in ext_pos.items() if n in block_nets[bi] and any(not inside(q, boxes[k]) for q in pts)}
        req[k] = set(bnets[bi]) | outside
    allowed = {k: req[k] | {n for n in ext_pos if n in block_nets[bi]} for k, bi in cont_block.items()}
    port_nets = {}
    for hid, p in sorted(hp.items()):
        k = p.container
        if k not in cont_block:
            bind_ok = False
            issues.append(f"binding: hport {hid} on unknown or unmatched container {k}")
            continue
        got = comp_nets.get(uf.find(("hport", hid)), set())
        net = (p.net or "").strip()
        if not got:
            bind_ok = False
            issues.append(f"binding: hport {hid} ({net}) is connected to no device pin")
        elif got != {net} and {g.lower() for g in got} != {net.lower()}:
            bind_ok = False
            rep["misbound"].append(hid)
            issues.append(f"binding: hport {hid} is named {net!r} but connects net(s) {sorted(got)}")
        if net not in allowed[k] and net.lower() not in {x.lower() for x in allowed[k]}:
            bind_ok = False
            issues.append(f"binding: hport {hid} names {net!r}, not a boundary net of container {k}")
        port_nets.setdefault(k, set()).add(net.lower())
    for k, bi in sorted(cont_block.items()):
        labs = {(sch.insts[i].label or "").strip().lower() for i in sch.insts
                if sch.insts[i].role == "netlabel" and inside(sch.insts[i].pin_xy("t"), boxes[k])}
        for n in sorted(req[k]):
            if n.lower() not in port_nets.get(k, set()) and n.lower() not in labs:
                bind_ok = False
                rep["missing_ports"].append((k, n))
                issues.append(f"binding: boundary net {n} of container {k} has no hport and no label inside")
    rep["binding_ok"] = bind_ok
    # ---------------------------------------------------------------- quotient: which blocks each net links
    q_ok = True
    linked = {}
    for hid, p in hp.items():
        if p.container in cont_block:
            linked.setdefault(uf.find(("hport", hid)), set()).add(cont_block[p.container])
    for root, bs in linked.items():
        nets = comp_nets.get(root, set())
        for n in nets:
            want = {bi for bi, bn in bnets.items() if (n in bn or (n in ext_pos and n in block_nets[bi]))
                    and bi in cont_block.values()}
            if not bs <= want:
                q_ok = False
                issues.append(f"quotient: net {n} links containers of blocks {sorted(bs)}, expected within {sorted(want)}")
    # ---------------------------------------------------------------- unported crossings and transits
    hpos = {}
    for hid, p in hp.items():
        hpos.setdefault(p.container, []).append((p.x, p.y))
    unported = transit = 0
    for wk, a, b in segs:
        nets = comp_nets.get(uf.find(wk), set())
        for k, box in boxes.items():
            for pt in _border_hits(a, b, box):
                if not any(abs(pt[0] - q[0]) <= TOL + 0.5 and abs(pt[1] - q[1]) <= TOL + 0.5 for q in hpos.get(k, [])):
                    unported += 1
                    issues.append(f"unported crossing: wire {wk[1]} crosses container {k} at {pt}")
            if k in cont_block and nets and _through(a, b, box):
                own = {n for d in blocks[cont_block[k]] for n in by[d].pins.values()}
                if not (nets & own):
                    transit += 1
                    issues.append(f"transit: wire {wk[1]} of {sorted(nets)} runs through container {k}")
    rep["unported"] = unported
    rep["transit_crossings"] = transit
    rep["quotient_ok"] = q_ok
    rep["ok"] = bool(mem_ok and bind_ok and q_ok and unported == 0 and transit == 0)
    return rep


def view_check(sch, c) -> dict:
    """{'ok', 'collapsed_containers': [...], ...} - the view-state check (`ok` None without containers)."""
    if not hasattr(sch, "meta"):
        raise NotImplementedError("containers.view_check needs a Schematic")
    conts = getattr(sch, "containers", None) or {}
    collapsed = sorted(set(k for k, ct in conts.items() if getattr(ct, "collapsed", False))
                       | set((sch.meta or {}).get("collapsed") or []))
    page = bool((sch.meta or {}).get("block_page"))
    rep = {"collapsed_containers": collapsed, "block_page": page, "n_containers": len(conts), "issues": []}
    if not conts and not collapsed:
        rep["ok"] = None
        return rep
    rep["ok"] = (not collapsed) or page
    if collapsed and not page:
        rep["issues"].append(f"collapsed container(s) {collapsed} hide their members and boundary ports")
    return rep


def _blocks_of(h) -> list:
    """Device sets of the blocks: Hierarchy leaves (plus nothing for design-level devices), or a given partition."""
    if hasattr(h, "leaves"):
        return [list(n.devices) for n in h.leaves()]
    if hasattr(h, "blocks"):
        return [list(b["devices"]) if isinstance(b, dict) else list(b[1]) if isinstance(b, tuple) else list(b)
                for b in h.blocks]
    if isinstance(h, (list, tuple)):
        return [list(b) for b in h]
    raise NotImplementedError(f"containers: unsupported hierarchy object {type(h).__name__}")


def _rail_test(c, h):
    rm = getattr(h, "roles", None)
    if rm is not None:
        return lambda n: rm.is_rail(n) or rm.is_body(n)
    if c is None:
        raise NotImplementedError("containers: no circuit")
    from .netlist import is_ground, is_supply
    return lambda n: is_ground(n) or is_supply(n)


def _boundary(c, devices, rails) -> set:
    """Nets with a terminal inside the block and one outside (rails and body nets excluded)."""
    if c is None:
        raise NotImplementedError("containers: no circuit")
    inside = set(devices)
    ins, outs = set(), set()
    for d in c.devices:
        for n in d.pins.values():
            if rails(n):
                continue
            (ins if d.name in inside else outs).add(n)
    return ins & outs


def _border_hits(a, b, box) -> list:
    """Points where segment a-b (axis-aligned) crosses the border of `box` transversally (from strictly inside to
    strictly outside); touching or running along the border is not a crossing."""
    if a == b:
        return []
    x0, y0, x1, y1 = box
    (ax, ay), (bx, by_) = a, b
    out = []
    if abs(ay - by_) <= TOL:                      # horizontal
        if not (y0 + TOL < ay < y1 - TOL):
            return []
        lo, hi = min(ax, bx), max(ax, bx)
        for xe in (x0, x1):
            if lo + TOL < xe < hi - TOL:
                out.append((xe, ay))
    elif abs(ax - bx) <= TOL:                     # vertical
        if not (x0 + TOL < ax < x1 - TOL):
            return []
        lo, hi = min(ay, by_), max(ay, by_)
        for ye in (y0, y1):
            if lo + TOL < ye < hi - TOL:
                out.append((ax, ye))
    else:
        raise NotImplementedError("containers: oblique wire segments are not supported by the quotient check")
    return out


def _through(a, b, box) -> bool:
    """True iff the segment runs through the strict interior of `box`."""
    if a == b:
        return False
    x0, y0, x1, y1 = box
    (ax, ay), (bx, by_) = a, b
    if abs(ay - by_) <= TOL:
        return y0 + TOL < ay < y1 - TOL and min(ax, bx) < x1 - TOL and max(ax, bx) > x0 + TOL
    if abs(ax - bx) <= TOL:
        return x0 + TOL < ax < x1 - TOL and min(ay, by_) < y1 - TOL and max(ay, by_) > y0 + TOL
    raise NotImplementedError("containers: oblique wire segments are not supported by the quotient check")


__all__ = ["quotient_check", "view_check"]
