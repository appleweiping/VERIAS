"""Placement (slots) -> geometric schematic: symbols, rails, ports, routed wires, labels.

Plan presentation requests carried by the placement (round 7, see place.py) are honoured here:
  * `pl.flipV[dev]` (plan orient flip_v): a MOS swaps its drawn drain/source (also when both are on one net), a BJT
    is drawn vertically flipped; polar two-terminals already follow the placement's upper/lower nets;
  * `pl.fixed` (plan orient gate): the gate side is never re-optimised (nor the side of its symmetric partner);
  * `pl.pairs` (plan pairs): flipped jointly like recognised symmetric pairs;
  * `pl.port_sides` (plan port_side L|R|T|B): the port terminal goes beyond the device extent on that side, next to
    the net's outermost terminal on that side; if there is no room, the default placement is used (the drawing then
    shows where the port went, and the plan-adherence readback reports it).
Without such requests (an empty plan) the result is exactly the one of round 2."""
from __future__ import annotations

import re

from .netlist import Circuit, is_ground, is_supply
from .place import Placement
from .recognize import Structures, classify_port
from .route import DIRS, G, Terminal, base_net, connect_to_tree, edges_to_polylines, route_all
from .schematic import Inst, Schematic, Wire
from .symbols import LIB, Symbol, subckt_symbol

PX, PY = 160, 140          # slot pitch (px)
LABEL_DY_4T = 22           # 4-terminal MOS: label offset below the bulk pin
OX, OY = 120, 80           # origin offset (px)


def _netlabel_symbol(text: str) -> Symbol:
    w = max(20, 10 * ((len(text) * 7 + 9) // 10))
    return Symbol(f"netlabel_{w}", w, 10, {"t": (0, 10)}, [], label_xy=(2, 0))


def choose_symbol(dev, info, rails, block_names=None):
    k = dev.kind
    if k in ("nmos", "pmos"):
        b = dev.pins["b"]
        implied = (k == "nmos" and is_ground(b) and len(rails["gnd"]) == 1) or \
                  (k == "pmos" and is_supply(b) and len(rails["vdd"]) == 1)
        sym = LIB[f"{k}3"] if implied else LIB[f"{k}4"]
        # drawn drain/source follow the (possibly swapped) orientation from place.analyze_devices;
        # MOS drain/source are interchangeable under our 'ds' role matching
        top_role = "d" if k == "nmos" else "s"
        swap = (info is not None and info.upper is not None and dev.pins[top_role] != info.upper
                and dev.pins["d"] != dev.pins["s"])
        dr, sr = ("s", "d") if swap else ("d", "s")
        pm = {"d": dr, "g": "g", "s": sr} if implied else {"d": dr, "g": "g", "s": sr, "b": "b"}
        return sym, pm
    if k in ("npn", "pnp"):
        return LIB[k], {"c": "c", "b": "b", "e": "e"}
    if k in ("njfet", "pjfet"):
        return LIB[k], {"d": "d", "g": "g", "s": "s"}
    if k == "switch" and set(dev.pins) == {"p", "n", "cp", "cn"}:
        return LIB["switch"], {r: r for r in ("p", "n", "cp", "cn")}
    if k in ("res", "cap", "ind", "diode"):
        sym = LIB[f"{k}_{'v' if info.vertical else 'h'}"]
        roles = ("a", "k") if k == "diode" else ("p", "n")
        return sym, {roles[0]: roles[0], roles[1]: roles[1]}
    if k in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        return LIB[k], {r: r for r in LIB[k].pins}
    # every instance of one cell must share one symbol geometry (hierarchical <cell>.sym, ENGINE_ISSUES 2), and the
    # "<name>:<model>" text inside the box must fit (text over a pin blocks its route): the box is sized from the
    # longest instance name of this model in the circuit (block_names: model -> longest name), not from this one
    longest = (block_names or {}).get(dev.model) or dev.name
    sym = subckt_symbol(dev.model or "X", len(dev.pins), list(dev.pins), label=f"{longest}:{dev.model}")
    return sym, {r: r for r in dev.pins}


PRIMITIVE_KINDS = ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet", "res", "cap", "ind", "diode", "vsrc", "isrc",
                   "vcvs", "vccs", "cccs", "ccvs", "switch")


def block_name_widths(c: Circuit) -> dict:
    """model -> its longest instance name among the circuit's block instances (sizes the shared block symbol)."""
    out: dict = {}
    for d in c.devices:
        if d.kind not in PRIMITIVE_KINDS:
            if len(d.name) > len(out.get(d.model, "")):
                out[d.model] = d.name
    return out


def _escape(inst: Inst, role):
    lx, ly = inst.sym.pins[role]
    if inst.flipH:
        lx = inst.sym.w - lx
    if inst.flipV:
        ly = inst.sym.h - ly
    if ly == 0:
        return "U"
    if ly == inst.sym.h:
        return "D"
    if lx == 0:
        return "L"
    if lx == inst.sym.w:
        return "R"
    return "U"


def _cell(p):
    return (p[0] // G, p[1] // G)


def realize(c: Circuit, pl: Placement, st: Structures, label_nets=(), port_nets=None, route_kw=None,
            port_classes=None, pitch=None, rail_labels=False) -> Schematic:
    """rail_labels (last-resort fallback only): rail pins get rail-name labels first, and any rail symbol that is
    still needed carries the rail's name, so every rail connection is made by name."""
    px_, py_ = pitch or (PX, PY)
    sch = Schematic(name=c.name)
    rails = {"gnd": sorted({n for n in c.nets() if is_ground(n)}), "vdd": sorted({n for n in c.nets() if is_supply(n)})}
    by = {d.name: d for d in c.devices}
    block_names = block_name_widths(c)

    # ---------------------------------------------------------------- device instances
    for d in c.devices:
        info = pl.info[d.name]
        sym, pm = choose_symbol(d, info, rails, block_names)
        want_v = bool(pl.flipV.get(d.name, False))         # only a plan orient sets it (place.py)
        if want_v and d.kind in ("nmos", "pmos") and pm.get("d") == "d" and d.pins["d"] == d.pins["s"]:
            pm = {**pm, "d": "s", "s": "d"}                 # same net on both ends: swap the drawn roles anyway
        xc = OX + pl.col[d.name] * px_
        top = OY + pl.row[d.name] * py_
        flipH = bool(pl.flipH.get(d.name, False))
        flipV = False
        if sym.name.startswith(("nmos", "pmos", "npn", "pnp")):
            x0 = xc if flipH else xc - sym.w
            y0 = top
            if want_v and d.kind in ("npn", "pnp"):
                flipV = True
        elif sym.name.endswith("_v") or sym.name in ("vsrc", "isrc", "cccs", "ccvs"):
            x0, y0 = xc - sym.w // 2, top
            first = list(pm)[0]
            if info.upper is not None and d.pins[first] != info.upper:
                flipV = True
        elif sym.name.endswith("_h"):
            x0, y0 = xc - sym.w // 2, top + 20
        elif sym.name.startswith(("sub_", "blk_")):
            x0, y0 = xc - sym.w // 2, top
            x0 -= x0 % G
        else:
            x0, y0 = xc - sym.w // 2, top
        inst = Inst(id=f"dev_{d.name}", sym=sym, x=x0, y=y0, flipH=flipH, flipV=flipV,
                    label=d.name if d.kind != "subckt" else f"{d.name}:{d.model}", role="device", dev=d.name, pin_map=pm)
        sch.add(inst)

    from .ablation import on as abl
    if not abl("noflip"):
        _optimize_flips(sch, c, st, fixed=getattr(pl, "fixed", None), extra_pairs=getattr(pl, "pairs", None))

    # horizontal passives: put pin 'p' toward the side of its other connections (unless a pinned plan fixed the side)
    side_fixed = set(getattr(pl, "fixed", None) or ())
    for d in c.devices:
        inst = sch.insts[f"dev_{d.name}"]
        if inst.sym.name.endswith("_h") and d.name not in side_fixed:
            roles = list(inst.pin_map)
            xs_other = [sch.insts[f"dev_{o.name}"].x for o in c.devices if o.name != d.name and d.pins[roles[0]] in o.pins.values()]
            if xs_other and sum(xs_other) / len(xs_other) > inst.x + inst.sym.w / 2:
                inst.flipH = True

    # ---------------------------------------------------------------- blocked cells (bodies + labels)
    blocked = set()
    for inst in list(sch.insts.values()):
        _block_inst(inst, blocked)
        lb = _label_box(inst)
        if lb:
            _block_box(lb, blocked)

    # ---------------------------------------------------------------- terminals per net
    terms = {}
    if port_nets is None:
        port_nets = {n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")}
    port_nets = set(port_nets)
    label_nets = set(label_nets)
    rail_jobs = []
    reserved = {}          # pin exit cells (2 deep) -> owning net; keeps pins reachable
    for d in c.devices:
        inst = sch.insts[f"dev_{d.name}"]
        for srole, drole in inst.pin_map.items():
            net = d.pins[drole]
            p = inst.pin_xy(srole)
            t = Terminal(net, _cell(p), _escape(inst, srole), ("pin", inst.id, srole))
            ex, ey = DIRS[t.escape]
            for k in (1, 2):
                cc = (t.cell[0] + ex * k, t.cell[1] + ey * k)
                if cc not in blocked:
                    reserved.setdefault(cc, net)
            if is_ground(net) or is_supply(net):
                rail_jobs.append((t, net))
            else:
                terms.setdefault(net, []).append(t)

    def avoid(net):
        """cells a new symbol/label for `net` must not cover"""
        return blocked | {cc for cc, n in reserved.items() if n != net}

    # rails: a local power symbol per rail pin, along the pin's escape direction
    nid = 0
    for t, net in rail_jobs:
        nid += 1
        sym = LIB["gnd"] if is_ground(net) else LIB["vdd"]
        owner = t.owner[1] if t.owner and str(t.owner[1]).startswith("dev_") else ""
        # a plan-flipped device, or a block whose fixed pin sides put a rail on the 'wrong' side (e.g. a block's
        # top-side VDD pin tied to ground): the marker is drawn upside down on a straight stub
        wrong_side = (sym.name == "gnd" and t.escape == "U") or (sym.name == "vdd" and t.escape == "D")
        is_block = bool(owner) and getattr(by.get(owner[4:]), "kind", "") not in PRIMITIVE_KINDS
        if owner and (pl.flipV.get(owner[4:], False) or (is_block and wrong_side)):
            placed = _place_rail_upside(sch, t, sym, net, nid, blocked, rails, avoid(net), named=rail_labels)
            if placed is not None:
                rinst, rterm = placed
                terms.setdefault(f"{net}#{nid}", []).extend([t, rterm])
                continue
        if rail_labels:
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is not None:
                terms[f"{net}@r{nid}"] = [t, label_terminal(lab, t, f"{net}@r{nid}")]
                continue
        # 1) rail symbol on a straight stub, 2) rail-name label at the pin, 3) rail symbol nearby, 4) wire
        placed = _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=False, named=rail_labels)
        if placed is None:
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is not None:
                terms[f"{net}@r{nid}"] = [t, label_terminal(lab, t, f"{net}@r{nid}")]
                continue
            placed = _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=True, named=rail_labels)
        if placed is None:
            terms.setdefault(net, []).append(t)
            continue
        rinst, rterm = placed
        terms.setdefault(f"{net}#{nid}", []).extend([t, rterm])

    # ports: one terminal symbol per port net, near its outermost pin, along that pin's exit
    port_sides = dict(getattr(pl, "port_sides", None) or {})

    def add_port(net):
        cls = (port_classes or {}).get(net) or classify_port(net)
        ts = terms[net]
        req = str(port_sides.get(net) or "").upper()[:1]
        if req in ("L", "R", "T", "B"):
            pinst, esc = _place_port_side(sch, ts, net, req, blocked, avoid(net))
            if pinst is not None:
                ts.append(Terminal(net, _cell(pinst.pin_xy("t")), esc, ("pin", pinst.id, "t")))
                return
        if cls == "out":
            anchor = max(ts, key=lambda t: (t.escape == "R", t.cell[0]))
            side = "R"
        else:
            anchor = min(ts, key=lambda t: (t.escape != "L", t.cell[0]))
            side = "L"
        if anchor.escape in ("L", "R"):
            side = anchor.escape
        pinst = _place_port(sch, anchor, net, side, blocked, avoid(net))
        if pinst is not None:
            pt = Terminal(net, _cell(pinst.pin_xy("t")), "L" if pinst.flipH else "R", ("pin", pinst.id, "t"))
            ts.append(pt)
            return
        if len(ts) == 1:                    # no room for a terminal; a single pin can take a label right away
            lab = _place_label(sch, ts[0], net, blocked, avoid(net))
            if lab is not None:
                ts.append(label_terminal(lab, ts[0], net))
                return
            sch.meta.setdefault("unnamed_ports", []).append(net)
            return
        # multi-pin net: a label on a pin's exit would cut that pin off the net, so name it after routing
        # by hanging a label off a straight run of its routed tree
        post_name.append(net)

    post_name = []
    for net in sorted(port_nets):
        if net not in terms or net in label_nets:
            continue
        add_port(net)

    # nets requested as labels: each pin gets its own label -- all-or-nothing, otherwise the
    # net stays a routed wire (a pin without its label would silently drop out of the net)
    for net in sorted(label_nets):
        if net not in terms:
            continue
        snapshot = set(blocked)
        new = []
        for t in terms[net]:
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is None:
                break
            new.append((t, lab))
        if len(new) < len(terms[net]):
            for _, lab in new:
                sch.insts.pop(lab.id, None)
            blocked.clear()
            blocked.update(snapshot)
            sch.meta.setdefault("label_rollbacks", []).append(net)
            if net in port_nets:            # drawn as wire after all: it still needs its port terminal (name)
                add_port(net)
            continue
        terms.pop(net)
        for i, (t, lab) in enumerate(new):
            terms[f"{net}@{i}"] = [t, label_terminal(lab, t, f"{net}@{i}")]

    # ---------------------------------------------------------------- route
    allc = [t.cell for ts in terms.values() for t in ts] + list(blocked)
    xs = [c_[0] for c_ in allc]
    ys = [c_[1] for c_ in allc]
    bounds = (min(xs) - 8, min(ys) - 8, max(xs) + 8, max(ys) + 8)
    kw = dict(route_kw or {})
    kw["reserved"] = reserved
    res = route_all(terms, blocked, bounds, **kw)
    rt = res.router

    # unroutable leftovers -> net labels on every disconnected piece (connectivity stays exact)
    unresolved = []
    for key, leftovers in res.failed.items():
        net = base_net(key)
        edges = res.net_edges.setdefault(key, set())
        connected = [t for t in terms[key] if t not in leftovers]
        wire_cells = _wire_cells(res)
        # label the routed piece (attached anywhere on its tree)
        if connected:
            lab = _place_label_near(sch, connected, edges, net, blocked, avoid(net) | wire_cells)
            if lab is not None:
                lt0, lab_inst = lab
                if not connect_to_tree(rt, key, lt0, edges, connected):
                    sch.insts.pop(lab_inst.id, None)
        for t in leftovers:
            lab = _place_label(sch, t, net, blocked, avoid(net) | _wire_cells(res))
            if lab is None:
                unresolved.append(net)
                continue
            lt = label_terminal(lab, t, key)
            pe = set()
            ok = connect_to_tree(rt, f"{key}!{t.cell}", lt, pe, [t])
            if ok:
                edges.update(pe)
            else:
                sch.insts.pop(lab.id, None)
                unresolved.append(net)
    # port nets without room for a terminal: hang one name label off the routed tree (failed nets are already
    # labeled with their name piece by piece above)
    for net in post_name:
        if net in res.failed or net not in terms:
            continue
        edges = res.net_edges.setdefault(net, set())
        lab = _place_label_near(sch, terms[net], edges, net, blocked, avoid(net) | _wire_cells(res))
        if lab is not None:
            lt0, lab_inst = lab
            if connect_to_tree(rt, net, lt0, edges, terms[net]):
                continue
            sch.insts.pop(lab_inst.id, None)
        sch.meta.setdefault("unnamed_ports", []).append(net)
    if unresolved:
        sch.meta["unresolved"] = sorted(set(unresolved))

    # ---------------------------------------------------------------- wires + dots
    dot_id = 0
    for key, edges in res.net_edges.items():
        net = base_net(key)
        keep = {t.cell for t in terms.get(key, [])}
        deg = {}
        for a, b in edges:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        joins = {cc for cc, k in deg.items() if k >= 3}
        keep |= joins
        for line in edges_to_polylines(edges, keep):
            pts = [(cx * G, cy * G) for cx, cy in line]
            sch.wires.append(Wire(net=net, pts=pts))
        for j in joins:
            dot_id += 1
            sch.dots[f"dot{dot_id}"] = (j[0] * G, j[1] * G, net)
    sch.meta["route_failed_nets"] = sorted({base_net(k) for k in res.failed})
    sch.meta["label_nets"] = sorted(label_nets)
    sch.meta["placement"] = {"rows": pl.n_rows, "cols": pl.n_cols, "status": pl.status, "solve_time": pl.solve_time}
    return sch


def _wire_cells(res):
    out = set()
    for edges in res.net_edges.values():
        for a, b in edges:
            out.add(a)
            out.add(b)
    return out


def _block_inst(inst: Inst, blocked: set):
    x0, y0, x1, y1 = inst.bbox()
    for cx in range(x0 // G, x1 // G + 1):
        for cy in range(y0 // G, y1 // G + 1):
            blocked.add((cx, cy))


def _block_box(box, blocked):
    x0, y0, x1, y1 = box
    for cx in range(int(x0) // G, int(x1) // G + 1):
        for cy in range(int(y0) // G, int(y1) // G + 1):
            blocked.add((cx, cy))


def _label_box(inst: Inst):
    """Approximate text box of the instance label (must match drawio emission)."""
    if not inst.label or inst.role in ("netlabel", "dot"):
        return None
    tw = 7 * len(inst.label) + 4
    if inst.role == "device":
        n = inst.sym.name
        if n.startswith(("nmos", "pmos", "npn", "pnp")):
            # opposite the gate; 4-terminal MOS: below the bulk pin so the bulk exit stays free
            dy = LABEL_DY_4T if n in ("nmos4", "pmos4") else 0
            if inst.flipH:
                return (inst.x - 4 - tw, inst.y + 22 + dy, inst.x - 2, inst.y + 38 + dy)
            return (inst.x + inst.sym.w + 2, inst.y + 22 + dy, inst.x + inst.sym.w + 4 + tw, inst.y + 38 + dy)
        if n.endswith("_v") or n in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
            return (inst.x + inst.sym.w + 2, inst.y + 22, inst.x + inst.sym.w + 4 + tw, inst.y + 38)
        if n.startswith("blk_"):     # inside the box (drawio: centred label); covered by the body block already
            cx, cy = inst.x + inst.sym.w / 2, inst.y + inst.sym.h / 2
            return (cx - tw / 2, cy - 8, cx + tw / 2, cy + 8)
        if n.endswith("_h") or n.startswith("sub_"):
            cx = inst.x + inst.sym.w / 2
            return (cx - tw / 2, inst.y - 16, cx + tw / 2, inst.y - 2)
    if inst.role == "vdd":
        cx = inst.x + inst.sym.w / 2
        if inst.flipV:                  # upside-down marker (plan flip_v only): text below it
            return (cx - tw / 2, inst.y + inst.sym.h - 2, cx + tw / 2, inst.y + inst.sym.h + 14)
        return (cx - tw / 2, inst.y - 14, cx + tw / 2, inst.y + 2)
    if inst.role == "gnd" and inst.label:
        cx = inst.x + inst.sym.w / 2
        if inst.flipV:
            return (cx - tw / 2, inst.y - 14, cx + tw / 2, inst.y)
        return (cx - tw / 2, inst.y + inst.sym.h, cx + tw / 2, inst.y + inst.sym.h + 14)
    if inst.role == "port":
        if inst.flipH:
            return (inst.x + inst.sym.w + 2, inst.y - 4, inst.x + inst.sym.w + 4 + tw, inst.y + 14)
        return (inst.x - 4 - tw, inst.y - 4, inst.x - 2, inst.y + 14)
    return None


def _free(box, blocked):
    x0, y0, x1, y1 = box
    for cx in range(int(x0) // G, int(x1) // G + 1):
        for cy in range(int(y0) // G, int(y1) // G + 1):
            if (cx, cy) in blocked:
                return False
    return True


def _stub_free(t: Terminal, dist, avoid):
    ex, ey = DIRS[t.escape]
    return all((t.cell[0] + ex * k, t.cell[1] + ey * k) not in avoid for k in range(1, dist // G + 1))


def _place_rail(sch, t: Terminal, sym: Symbol, net, nid, blocked, rails, avoid, ring=True, named=False):
    px, py = t.cell[0] * G, t.cell[1] * G
    ex, ey = DIRS[t.escape]
    from .netlist import is_ground_by_name
    show_label = named or sym.name == "vdd" or (sym.name == "gnd" and (len(rails["gnd"]) > 1 or not is_ground_by_name(net)))
    label = net if show_label else ""
    for dist in (10, 20, 30, 40, 60):
        sx, sy = px + ex * dist, py + ey * dist          # where the stub ends
        if sym.name == "vdd":
            x0, y0 = sx - 10, sy - 20 - (0 if t.escape == "U" else 10)
        else:
            x0, y0 = sx - 10, sy + (0 if t.escape == "D" else 10)
        inst = Inst(id=f"rail{nid}", sym=sym, x=x0, y=y0, role=sym.name, net=net, label=label)
        box = (x0, y0, x0 + sym.w, y0 + sym.h)
        lb = _label_box(inst)
        if not _free(box, avoid) or (lb and not _free(lb, avoid)) or not _stub_free(t, dist, avoid):
            continue
        return _commit_rail(sch, inst, lb, blocked, net, nid, sym)
    if not ring:
        return None
    # fallback: nearest free spot around the pin (the router draws the connection)
    esc = "D" if sym.name == "vdd" else "U"
    ax, ay = DIRS[esc]
    for r in range(2, 9):
        ring = [(dx, dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if max(abs(dx), abs(dy)) == r]
        ring.sort(key=lambda d: (abs(d[0]) + abs(d[1]), d))
        for dx, dy in ring:
            sx, sy = (t.cell[0] + dx) * G, (t.cell[1] + dy) * G     # rail pin location
            if sym.name == "vdd":
                x0, y0 = sx - 10, sy - 20
            else:
                x0, y0 = sx - 10, sy
            inst = Inst(id=f"rail{nid}", sym=sym, x=x0, y=y0, role=sym.name, net=net, label=label)
            box = (x0, y0, x0 + sym.w, y0 + sym.h)
            lb = _label_box(inst)
            acc = (sx // G + ax, sy // G + ay)
            if _free(box, avoid) and (not lb or _free(lb, avoid)) and acc not in avoid:
                return _commit_rail(sch, inst, lb, blocked, net, nid, sym)
    return None


def _commit_rail(sch, inst, lb, blocked, net, nid, sym, esc=None):
    sch.add(inst)
    _block_inst(inst, blocked)
    if lb:
        _block_box(lb, blocked)
    rp = inst.pin_xy("t")
    blocked.discard(_cell(rp))
    esc = esc or ("D" if sym.name == "vdd" else "U")
    return inst, Terminal(f"{net}#{nid}", _cell(rp), esc, ("pin", inst.id, "t"))


def _place_rail_upside(sch, t: Terminal, sym: Symbol, net, nid, blocked, rails, avoid, named=False):
    """Rail marker for a pin that faces the 'wrong' way (a ground pin escaping up, a supply pin escaping down), which
    only a plan's flip_v produces: the marker is drawn upside down at the end of a straight stub. None otherwise."""
    if not ((sym.name == "gnd" and t.escape == "U") or (sym.name == "vdd" and t.escape == "D")):
        return None
    from .netlist import is_ground_by_name
    px, py = t.cell[0] * G, t.cell[1] * G
    ex, ey = DIRS[t.escape]
    show_label = named or sym.name == "vdd" or (len(rails["gnd"]) > 1 or not is_ground_by_name(net))
    label = net if show_label else ""
    for dist in (10, 20, 30, 40, 60):
        sx, sy = px + ex * dist, py + ey * dist
        x0, y0 = sx - 10, (sy - sym.h if sym.name == "gnd" else sy)
        inst = Inst(id=f"rail{nid}", sym=sym, x=x0, y=y0, flipV=True, role=sym.name, net=net, label=label)
        box = (x0, y0, x0 + sym.w, y0 + sym.h)
        lb = _label_box(inst)
        if not _free(box, avoid) or (lb and not _free(lb, avoid)) or not _stub_free(t, dist, avoid):
            continue
        return _commit_rail(sch, inst, lb, blocked, net, nid, sym, esc=OPP[t.escape])
    return None


def _device_extent(sch):
    boxes = [i.bbox() for i in sch.insts.values() if i.role == "device"]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def _place_port_side(sch, ts, net, side, blocked, avoid):
    """Port terminal of `net` on a requested side of the drawing (plan port_side): beyond the device extent on that
    side, level with the net's outermost terminal there. Returns (inst, escape of the port terminal) or (None, None).
    """
    ext = _device_extent(sch)
    if ext is None or not ts:
        return None, None
    X0, Y0, X1, Y1 = ext
    if side == "R":
        anchor = max(ts, key=lambda t: (t.cell[0], t.escape == "R"))
    elif side == "L":
        anchor = min(ts, key=lambda t: (t.cell[0], t.escape != "L"))
    elif side == "T":
        anchor = min(ts, key=lambda t: (t.cell[1], t.escape != "U"))
    else:
        anchor = max(ts, key=lambda t: (t.cell[1], t.escape == "D"))
    px, py = anchor.cell[0] * G, anchor.cell[1] * G

    def up10(v):
        return int(-(-v // G) * G)

    offsets = (0, -20, 20, -40, 40, -60, 60)
    if side in ("L", "R"):
        d0 = max(40, up10((X1 + 20 - px) if side == "R" else (px - X0 + 20)))
        for dist in range(d0, d0 + 160, 20):
            for dy in offsets:
                if side == "L":
                    inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px - dist - 10, y=py + dy - 5, role="port", net=net,
                                label=net)
                else:
                    inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px + dist, y=py + dy - 5, flipH=True, role="port",
                                net=net, label=net)
                if _free(inst.bbox(), avoid) and _free(_label_box(inst), avoid):
                    return _commit_port(sch, inst, blocked), ("R" if side == "L" else "L")
        return None, None
    d0 = max(40, up10((py - Y0 + 20) if side == "T" else (Y1 + 20 - py)))
    for dist in range(d0, d0 + 160, 20):
        for dx in offsets:
            yy = py - dist if side == "T" else py + dist          # the port's connection point
            inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px + dx - 10, y=yy - 5, role="port", net=net, label=net)
            if _free(inst.bbox(), avoid) and _free(_label_box(inst), avoid):
                return _commit_port(sch, inst, blocked), ("D" if side == "T" else "U")
    return None, None


def _commit_port(sch, inst, blocked):
    sch.add(inst)
    _block_inst(inst, blocked)
    _block_box(_label_box(inst), blocked)
    blocked.discard(_cell(inst.pin_xy("t")))
    return inst


def _place_port(sch, anchor: Terminal, net, side, blocked, avoid):
    px, py = anchor.cell[0] * G, anchor.cell[1] * G
    for dist in (40, 60, 80, 100, 140, 180):
        for dy in (0, -20, 20, -40, 40, -60, 60):
            if side == "L":
                inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px - dist - 10, y=py + dy - 5, role="port", net=net, label=net)
            else:
                inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px + dist, y=py + dy - 5, flipH=True, role="port", net=net, label=net)
            if _free(inst.bbox(), avoid) and _free(_label_box(inst), avoid):
                sch.add(inst)
                _block_inst(inst, blocked)
                _block_box(_label_box(inst), blocked)
                blocked.discard(_cell(inst.pin_xy("t")))
                return inst
    return None


OPP = {"L": "R", "R": "L", "U": "D", "D": "U"}


def _place_label(sch, t: Terminal, net, blocked, avoid=None):
    """Net label at the end of a short stub leaving terminal t along its escape direction.
    The label's anchor point is its 't' pin; text extends away from the stub."""
    avoid = blocked if avoid is None else avoid
    ex, ey = DIRS[t.escape]
    sym = _netlabel_symbol(net)
    px, py = t.cell[0] * G, t.cell[1] * G
    if t.escape in ("L", "R"):          # text continues the stub; above or below the wire line
        variants = [(t.escape == "L", False), (t.escape == "L", True)]
    else:                               # text beside the stub end; right or left of it
        variants = [(False, t.escape == "D"), (True, t.escape == "D")]
    for dist in (10, 20, 30, 40, 60, 80):
        sx, sy = px + ex * dist, py + ey * dist
        if not _stub_free(t, dist, avoid):
            continue
        for flipH, flipV in variants:
            x0 = sx - sym.w if flipH else sx
            y0 = sy if flipV else sy - sym.h
            box = (x0, y0 - (0 if flipV else 4), x0 + sym.w, y0 + sym.h + (4 if flipV else 0))
            bx = set()
            _block_box(box, bx)
            bx.discard((sx // G, sy // G))      # the anchor cell is where the wire ends
            if all(cc not in avoid for cc in bx):
                k = sch.meta.get("_lab_n", 0) + 1      # per-schematic counter: ids depend only on this drawing
                sch.meta["_lab_n"] = k
                inst = Inst(id=f"lab{k}", sym=sym, x=x0, y=y0, flipH=flipH, flipV=flipV,
                            role="netlabel", net=net, label=net)
                sch.add(inst)
                blocked.update(bx)
                return inst
    return None


def _place_label_near(sch, pins, edges, net, blocked, avoid):
    """Label for an already-routed piece of a net: hang it off a straight wire cell (or a pin
    if the piece has no wire yet). Returns (label_terminal, label_inst) or None."""
    deg, nbrs = {}, {}
    for a, b in edges:
        for u, v in ((a, b), (b, a)):
            deg[u] = deg.get(u, 0) + 1
            nbrs.setdefault(u, []).append(v)
    cands = []
    for cc, k in deg.items():
        if k == 2:
            (a, b) = nbrs[cc]
            if a[0] == b[0]:          # vertical run -> branch left/right
                cands += [Terminal(net, cc, "R", None), Terminal(net, cc, "L", None)]
            elif a[1] == b[1]:
                cands += [Terminal(net, cc, "U", None), Terminal(net, cc, "D", None)]
    if not edges:
        cands = list(pins)
    for t in cands:
        lab = _place_label(sch, t, net, blocked, avoid)
        if lab is not None:
            return label_terminal(lab, t, net), lab
    return None


def label_terminal(lab: Inst, t_from: Terminal, net):
    return Terminal(net, _cell(lab.pin_xy("t")), OPP[t_from.escape], ("pin", lab.id, "t"))


def _optimize_flips(sch, c, st, passes=3, fixed=None, extra_pairs=None):
    """Local search over gate/base sides using real pin coordinates (net half-perimeter).
    Channel pins stay on the column axis; symmetric pairs flip jointly (mirrored). Devices whose gate side a plan
    fixed (`fixed`) are never toggled, nor are pairs with such a member; `extra_pairs` (a plan's pairs) flip
    jointly and replace recognised pairs that share a device with them."""
    from .netlist import is_ground, is_supply
    insts = {d.name: sch.insts[f"dev_{d.name}"] for d in c.devices}
    flippable = {n for n, i in insts.items() if i.sym.name.startswith(("nmos", "pmos", "npn", "pnp"))}
    net_pins = {}
    dev_nets = {}
    for d in c.devices:
        inst = insts[d.name]
        for srole, drole in inst.pin_map.items():
            net = d.pins[drole]
            if is_ground(net) or is_supply(net):
                continue
            net_pins.setdefault(net, []).append((inst, srole))
            dev_nets.setdefault(d.name, set()).add(net)

    def hp(net):
        pts = [i.pin_xy(r) for i, r in net_pins[net]]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    def toggle(name):
        i = insts[name]
        xc = i.x + i.sym.w if not i.flipH else i.x
        i.flipH = not i.flipH
        i.x = xc if i.flipH else xc - i.sym.w

    fixed = set(fixed or ())
    extra = [tuple(p) for p in (extra_pairs or [])]
    used = {d for p in extra for d in p}
    pairs = [(a, b) for a, b in st.sym_pairs if a in flippable and b in flippable and not ({a, b} & used)]
    pairs += [(a, b) for a, b in extra if a in flippable and b in flippable]
    in_pair = {d for p in pairs for d in p}
    flippable = flippable - fixed
    pairs = [(a, b) for a, b in pairs if a not in fixed and b not in fixed]
    for _ in range(passes):
        improved = False
        for name in sorted(flippable - in_pair):
            nets = dev_nets.get(name, set())
            before = sum(hp(n) for n in nets)
            toggle(name)
            if sum(hp(n) for n in nets) < before:
                improved = True
            else:
                toggle(name)
        for a, b in pairs:
            nets = dev_nets.get(a, set()) | dev_nets.get(b, set())
            before = sum(hp(n) for n in nets)
            toggle(a)
            toggle(b)
            if sum(hp(n) for n in nets) < before:
                improved = True
            else:
                toggle(a)
                toggle(b)
        if not improved:
            break
