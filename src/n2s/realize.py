"""Placement (slots) -> geometric schematic: symbols, rails, ports, routed wires, labels.

Plan presentation requests carried by the placement (round 7, see place.py) are honoured here:
  * `pl.flipV[dev]` (plan orient flip_v): a MOS swaps its drawn drain/source (also when both are on one net), a BJT
    is drawn vertically flipped; polar two-terminals already follow the placement's upper/lower nets;
  * `pl.fixed` (plan orient gate): the gate side is never re-optimised (nor the side of its symmetric partner);
  * `pl.pairs` (plan pairs): flipped jointly like recognised symmetric pairs;
  * `pl.port_sides` (plan port_side L|R|T|B): the port terminal goes beyond the device extent on that side, next to
    the net's outermost terminal on that side; if there is no room, the default placement is used (the drawing then
    shows where the port went, and the plan-adherence readback reports it). With `port_tail` (pitches; readability
    step s4, spec C4b) a port whose straight tail would be longer is drawn at that terminal's free exit instead, a
    routed tail longer than that is cut back (or the glyph re-hung), and the side is recorded in
    meta["port_side_unmet"]; the anchor and the glyph follow the anchor pin's exit lane (fewer tail bends).
Ports are always wired to their net where the drawing allows it (step s4, spec C4c/d): a port whose route fails is
re-hung on a straight stub off the routed tree (meta["ports_rehung"]); a port net drawn with labels gets its port
glyph in place of the label of its outermost pin toward its side - on a tail out to that side, or at the pin's label
stub (meta["ports_at_label"]) - instead of a name-joined pin.
Without such requests (an empty plan) the placement of round 2 is kept.
Texts (readability step s5, spec C8): with `text_clear` (plan key) the routing grid reserves every text the xschem
writer draws - device names and values at the house symbols' own text positions (device_text_boxes), marker and port
names and the port glyph (marker_boxes), with xschem's text extents (n2s.textmetrics) - so no wire runs through one;
without it the round-2 label boxes are reserved (_label_box: the draw.io emission's name position, no value), as before
step s5."""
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
        # Bulk is implied (3-terminal symbol with @body attribute) when tied to source (b == s) or to the single rail
        rail_implied = bool(rails) and (
            (k == "nmos" and is_ground(b) and rails.get("gnd") == [b])
            or (k == "pmos" and is_supply(b) and rails.get("vdd") == [b])
        )
        implied = rail_implied or (b == dev.pins.get("s"))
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


def rail_label_nets(c: Circuit) -> set:
    """Rails of the rail context (netlist.rail_context: a plan's `rails`, the supply-like detector; readability step
    s7) that realize draws with rail-name labels instead of markers: a supply (ground) of the context when the deck
    also has a supply (ground) named as such. Each marker kind is one implied-bulk root in the drawing (extract binds a
    3-terminal MOS's bulk to THE supply / ground marker net), so a second supply marker net would turn every
    3-terminal PMOS bulked on the named supply into a 4-terminal one with a supply marker per bulk."""
    from .netlist import is_ground_by_name, is_supply_by_name
    nets = c.nets()
    out = set()
    for test, by_name in ((is_supply, is_supply_by_name), (is_ground, is_ground_by_name)):
        rail = [n for n in nets if test(n)]
        if any(by_name(n) for n in rail):
            out |= {n for n in rail if not by_name(n)}
    return out


def block_name_widths(c: Circuit) -> dict:
    """model -> its longest instance name among the block instances of the whole design (sizes the shared block
    symbol): this circuit's devices, every sub-circuit definition it carries, and, for a cell drawn on its own, the
    design-wide map its parent attached (Circuit.design_block_names). Every instance of one definition, in whatever
    cell, must get the same symbol geometry (xschem_hier's GeometryMismatch; B3: ALIGN mimo_bulk, test_vga)."""
    out: dict = dict(getattr(c, "design_block_names", None) or {})
    for scope in [c, *(c.subckts or {}).values()]:
        for d in scope.devices:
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
            port_classes=None, pitch=None, rail_labels=False, port_tail=None, side_tail_off=(),
            text_clear=False) -> Schematic:
    """rail_labels (last-resort fallback only): rail pins get rail-name labels first, and any rail symbol that is
    still needed carries the rail's name, so every rail connection is made by name.
    Rails of the rail context beside a rail of the same role named as such (rail_label_nets; readability step s7)
    always get rail-name labels at their pins instead of markers, placed after the signal label nets.
    port_tail: the longest port tail (in device pitches, `device_pitch`) realize draws; None = no cap and none of the
    step-s4 lane choices (n2s.portpolicy).
    side_tail_off: labelled port nets whose glyph goes to the label stub of a pin, not on a tail out to the side (the
    engine's retry when such a tail could not be routed: meta["port_tail_dropped"]).
    text_clear (plan key text_clear, readability step s5): the routing grid reserves the texts xschem draws - device
    names and values at the house symbols' positions (device_text_boxes), marker and port names and the port glyph
    (marker_boxes) - so no wire runs through them; a port on a vertical tail is never mirrored (the writer draws it
    unmirrored), a side port tries its anchor's exit lane further out first, and a rail marker never covers its own
    pin's stub or exit. False (default): the round-2 reservation (the draw.io label box, _label_box)."""
    px_, py_ = pitch or (PX, PY)
    sch = Schematic(name=c.name)
    sch.meta["text_clear"] = bool(text_clear)
    rails = {"gnd": sorted({n for n in c.nets() if is_ground(n)}), "vdd": sorted({n for n in c.nets() if is_supply(n)})}
    label_rails = rail_label_nets(c)
    sym_rails = {k: [n for n in v if n not in label_rails] for k, v in rails.items()}
    by = {d.name: d for d in c.devices}
    block_names = block_name_widths(c)

    from .spectral_prior import compute_potentials
    v_pot = compute_potentials(c)[0] if len(c.devices) <= 250 else {}
    side_fixed_init = set(getattr(pl, "fixed", None) or ())

    # ---------------------------------------------------------------- device instances
    for d in c.devices:
        info = pl.info[d.name]
        sym, pm = choose_symbol(d, info, sym_rails, block_names)
        if d.kind in ("nmos", "pmos") and "b" not in pm and d.pins.get("b") == d.pins.get("s"):
            sch.meta.setdefault("source_tied_bulk", set()).add(d.name)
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
            if d.kind in ("res", "cap", "ind") and d.name not in side_fixed_init and not bool(pl.flipV.get(d.name, False)):
                p_net, n_net = d.pins.get("p", ""), d.pins.get("n", "")
                if (is_supply(n_net) and not is_supply(p_net)) or (is_ground(p_net) and not is_ground(n_net)):
                    flipV = True
                elif v_pot and v_pot.get(n_net, 0.5) < v_pot.get(p_net, 0.5) - 0.08:
                    flipV = True
                elif info.upper is not None and d.pins[first] != info.upper and v_pot.get(p_net, 0.5) > v_pot.get(n_net, 0.5) + 0.02:
                    flipV = True
            elif info.upper is not None and d.pins[first] != info.upper:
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
        _optimize_flips(sch, c, st, fixed=getattr(pl, "fixed", None), extra_pairs=getattr(pl, "pairs", None),
                        port_sides=getattr(pl, "port_sides", None), row_map=getattr(pl, "row", None))

    # horizontal passives: put pin 'p' toward the side of its other connections (unless a pinned plan fixed the side),
    # and when `pin_align` is active in plan/meta, align y0 to shared same-row drain/source/gate pin track to eliminate Z-jogs
    side_fixed = set(getattr(pl, "fixed", None) or ())
    pin_align = bool(getattr(pl, "pin_align", False))
    all_dev_xs = [sch.insts[f"dev_{o.name}"].x + sch.insts[f"dev_{o.name}"].sym.w / 2 for o in c.devices] or [float(OX)]
    x_port_l, x_port_r = min(all_dev_xs) - 80.0, max(all_dev_xs) + 80.0
    ps_map = dict(getattr(pl, "port_sides", None) or {})
    for pn in (c.ports or []):
        if pn and pn not in ps_map and not (is_ground(pn) or is_supply(pn)):
            cls_p = classify_port(pn)
            if cls_p in ("in", "bias", "clk"):
                ps_map[pn] = "L"
            elif cls_p == "out":
                ps_map[pn] = "R"
    for d in c.devices:
        inst = sch.insts[f"dev_{d.name}"]
        if inst.sym.name.endswith("_h"):
            roles = list(inst.pin_map)
            if d.name not in side_fixed and len(roles) >= 2:
                def _net_xs(net_nm: str) -> list[float]:
                    if not net_nm or is_ground(net_nm) or is_supply(net_nm):
                        return []
                    xs_l = [
                        sch.insts[f"dev_{o.name}"].x + sch.insts[f"dev_{o.name}"].sym.w / 2
                        for o in c.devices if o.name != d.name and net_nm in o.pins.values()
                    ]
                    if ps_map.get(net_nm) == "L":
                        xs_l.append(x_port_l)
                    elif ps_map.get(net_nm) == "R":
                        xs_l.append(x_port_r)
                    return xs_l

                xp_l, xn_l = _net_xs(d.pins[roles[0]]), _net_xs(d.pins[roles[1]])
                cx_inst = inst.x + inst.sym.w / 2
                if xp_l and xn_l:
                    if (sum(xp_l) / len(xp_l)) > (sum(xn_l) / len(xn_l)) + 15.0:
                        inst.flipH = True
                elif xp_l and (sum(xp_l) / len(xp_l)) > cx_inst + 25.0:
                    inst.flipH = True
                elif xn_l and (sum(xn_l) / len(xn_l)) < cx_inst - 25.0:
                    inst.flipH = True
            if pin_align:
                row_d = pl.row.get(d.name)
                peer_ys = []
                for r_sym, r_dev in inst.pin_map.items():
                    net_p = d.pins[r_dev]
                    if is_ground(net_p) or is_supply(net_p):
                        continue
                    for o in c.devices:
                        if o.name == d.name or pl.row.get(o.name) != row_d:
                            continue
                        oi = sch.insts[f"dev_{o.name}"]
                        for osr, odr in oi.pin_map.items():
                            if o.pins[odr] == net_p:
                                peer_ys.append(oi.pin_xy(osr)[1])
                if peer_ys:
                    # Most common or median peer pin y within [top, top + 60] on the 10-px grid
                    top_d = OY + pl.row[d.name] * py_
                    valid_ys = [int(round(y / G) * G) for y in peer_ys if top_d <= y <= top_d + 60]
                    if valid_ys:
                        target_py = sorted(valid_ys)[len(valid_ys) // 2]
                        pin_off_y = inst.sym.pins[next(iter(inst.sym.pins))][1]
                        cand_y = int(target_py - pin_off_y)
                        if cand_y % G == 0:
                            inst.y = cand_y

    # ---------------------------------------------------------------- blocked cells (bodies + their texts)
    # text_clear: the texts xschem draws (name and value at the house symbols' text positions, readability step s5);
    # else the draw.io label box (_label_box), which misses the value and puts a transistor's name lower
    blocked = set()
    for inst in list(sch.insts.values()):
        _block_inst(inst, blocked)
        _block_boxes(_reserved_boxes(sch, inst, by.get(inst.dev)), blocked)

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

    class _AvoidView:
        __slots__ = ("blocked", "reserved", "net", "extra")

        def __init__(self, blk: set, resv: dict, n: str, extra: set | None = None):
            self.blocked = blk
            self.reserved = resv
            self.net = n
            self.extra = extra

        def __contains__(self, cell) -> bool:
            if cell in self.blocked:
                return True
            if self.extra is not None and cell in self.extra:
                return True
            rn = self.reserved.get(cell)
            return rn is not None and rn != self.net

        def __or__(self, other) -> "_AvoidView":
            if not other:
                return self
            ext = (other if isinstance(other, set) else set(other)) if self.extra is None else (self.extra | set(other))
            return _AvoidView(self.blocked, self.reserved, self.net, ext)

    def avoid(net):
        """cells a new symbol/label for `net` must not cover (O(1) lazy membership view)"""
        return _AvoidView(blocked, reserved, net)

    # rails: a local power symbol per rail pin, along the pin's escape direction
    nid = 0
    rail_label_jobs = []
    for t, net in rail_jobs:
        nid += 1
        if net in label_rails:      # a rail of the rail context beside a rail named as such: rail-name labels, never
            rail_label_jobs.append((nid, t, net))     # a marker (rail_label_nets); placed after the signal labels
            continue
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
        # 1) rail symbol on a straight stub, 2) rail-name label at the pin, 3) rail symbol nearby, 4) compact pin label
        placed = _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=False, named=rail_labels)
        if placed is None:
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is not None:
                terms[f"{net}@r{nid}"] = [t, label_terminal(lab, t, f"{net}@r{nid}")]
                continue
            placed = _place_rail(sch, t, sym, net, nid, blocked, rails, avoid(net), ring=True, named=rail_labels)
        if placed is None:
            lab = _place_label(sch, t, net, blocked, avoid(net), compact_fallback=True)
            if lab is not None:
                terms[f"{net}@r{nid}"] = [t, label_terminal(lab, t, f"{net}@r{nid}")]
                continue
            terms.setdefault(net, []).append(t)
            continue
        rinst, rterm = placed
        # Reserve the short L-corridor between t.cell and rterm.cell for `net` so subsequent port glyphs never block it
        rx0, rx1 = min(t.cell[0], rterm.cell[0]), max(t.cell[0], rterm.cell[0])
        ry0, ry1 = min(t.cell[1], rterm.cell[1]), max(t.cell[1], rterm.cell[1])
        if rx1 - rx0 + ry1 - ry0 <= 8:
            for cx_r in range(rx0, rx1 + 1):
                if (cx_r, t.cell[1]) not in blocked:
                    reserved.setdefault((cx_r, t.cell[1]), net)
            for cy_r in range(ry0, ry1 + 1):
                if (rterm.cell[0], cy_r) not in blocked:
                    reserved.setdefault((rterm.cell[0], cy_r), net)
        terms.setdefault(f"{net}#{nid}", []).extend([t, rterm])

    # ports: one terminal symbol per port net, near its outermost pin, along that pin's exit
    port_sides = dict(getattr(pl, "port_sides", None) or {})
    dev_p = device_pitch(sch)
    tail_cap = None if port_tail is None else float(port_tail) * dev_p
    lane_slack = int(dev_p // G) if port_tail is not None else 0
    unmet, rehung, at_label, tail_dropped = [], [], [], []
    side_tail_off = set(side_tail_off or ())

    def req_side(net):
        return str(port_sides.get(net) or "").upper()[:1]

    def add_port(net):
        cls = (port_classes or {}).get(net) or classify_port(net)
        ts = terms[net]
        req = req_side(net)
        if req in ("L", "R", "T", "B"):
            pinst, esc, need = _place_port_side(sch, ts, net, req, blocked, avoid(net), cap=tail_cap,
                                                slack=lane_slack)
            if pinst is not None:
                ts.append(Terminal(net, _cell(pinst.pin_xy("t")), esc, ("pin", pinst.id, "t")))
                return
            if need is not None:            # the tail would exceed the cap: a short tail at the outermost pin
                unmet.append({"net": net, "side": req, "why": "tail", "tail_pitch": round(need / dev_p, 2)})
                pinst, esc = _place_port_exit(sch, _side_anchor(ts, req), net, req, blocked, avoid(net))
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
        port_esc = None
        if net in port_nets:
            # a labelled port net: its port glyph takes the place of the label of its outermost pin toward the
            # requested side (else the side its class suggests: outputs right, the rest left) - the glyph names the
            # net like the labels do. The pin's stub runs out beyond the device extent on that side (as an unlabelled
            # port's tail, within the tail cap) unless the pin faces away from it; otherwise, or when that does not
            # fit, the glyph sits at the label stub of the pin reaching furthest toward the side
            rq = req_side(net)
            side = rq if rq in ("L", "R", "T", "B") else \
                ("R" if ((port_classes or {}).get(net) or classify_port(net)) == "out" else "L")
            if port_tail is not None and net not in side_tail_off:
                ext_ = _device_extent(sch)
                edge = None if ext_ is None else \
                    {"L": ext_[0] // G, "R": ext_[2] // G, "T": ext_[1] // G, "B": ext_[3] // G}[side]
                anchor = _side_anchor(terms[net], side, slack=lane_slack, avoid=avoid(net), edge=edge)
                if anchor.escape != OPP[SIDE_DIR[side]]:     # a pin facing away would need a U-turn: label stub
                    pinst, esc, _need = _place_port_side(sch, [anchor], net, side, blocked, avoid(net), cap=tail_cap,
                                                         slack=lane_slack)
                    if pinst is not None:
                        new.append((anchor, pinst))
                        port_esc = esc
            if not new:
                p_max = 300 if (len(c.devices) >= 150 or any(len(d_.pins) >= 12 for d_ in c.devices)) else 80
                for t in _outward(terms[net], side):
                    pinst = _place_port_stub(sch, t, net, blocked, avoid(net), side, max_dist=p_max)
                    if pinst is not None:
                        new.append((t, pinst))
                        break
        keep_partial = len(c.devices) >= 150 or sum(len(d_.pins) for d_ in c.devices) >= 115 or any(len(d_.pins) >= 12 for d_ in c.devices)
        unlabelled = []
        for t in terms[net]:
            if new and t is new[0][0]:
                continue
            lab = _place_label(sch, t, net, blocked, avoid(net))
            if lab is None:
                if keep_partial:
                    unlabelled.append(t)
                    continue
                break
            new.append((t, lab))
        if (len(new) < len(terms[net]) and not keep_partial) or not new:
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
            if lab.role == "port":
                at_label.append(net)
                if port_esc is not None:        # a side tail: the glyph's terminal faces back into the drawing
                    terms[f"{net}@{i}"][1] = Terminal(f"{net}@{i}", _cell(lab.pin_xy("t")), port_esc,
                                                      ("pin", lab.id, "t"))
        for u in unlabelled:
            ni = min(range(len(new)), key=lambda i: abs(new[i][0].cell[0] - u.cell[0]) + abs(new[i][0].cell[1] - u.cell[1]))
            terms[f"{net}@{ni}"].append(u)

    # rails of the rail context drawn with rail-name labels (rail_label_nets): after the signal labels, which are
    # all-or-nothing per net; a declared port's glyph takes the place of the label of its outermost pin toward the
    # left (as a labelled port net's does); the pins whose label does not fit are wired together and the wire named
    # after routing
    declared_ports = set(c.ports or [])
    glyph_at = {}
    for net in sorted({n for _i, _t, n in rail_label_jobs} & declared_ports):
        for t in _outward([t_ for _i, t_, n in rail_label_jobs if n == net], "L"):
            pinst = _place_port_stub(sch, t, net, blocked, avoid(net), "L")
            if pinst is not None:
                glyph_at[net] = t
                terms[f"{net}@rp"] = [t, label_terminal(pinst, t, f"{net}@rp")]
                at_label.append(net)
                break
    for nid_, t, net in rail_label_jobs:
        if glyph_at.get(net) is t:
            continue
        lab = _place_label(sch, t, net, blocked, avoid(net))
        if lab is not None:
            terms[f"{net}@r{nid_}"] = [t, label_terminal(lab, t, f"{net}@r{nid_}")]
        else:
            terms.setdefault(net, []).append(t)
            if net not in post_name:
                post_name.append(net)

    # ---------------------------------------------------------------- route
    allc = [t.cell for ts in terms.values() for t in ts] + list(blocked)
    xs = [c_[0] for c_ in allc]
    ys = [c_[1] for c_ in allc]
    bounds = (min(xs) - 8, min(ys) - 8, max(xs) + 8, max(ys) + 8)
    pwr_ys = [t.cell[1] for k_, ts_ in terms.items() if "#" in k_ and is_supply(k_.split("#")[0]) for t in ts_]
    gnd_ys = [t.cell[1] for k_, ts_ in terms.items() if "#" in k_ and is_ground(k_.split("#")[0]) for t in ts_]
    kw = dict(route_kw or {})
    kw["reserved"] = reserved
    kw.setdefault("rail_envelope", (min(pwr_ys) if pwr_ys else None, max(gnd_ys) if gnd_ys else None))
    res = route_all(terms, blocked, bounds, **kw)
    rt = res.router

    # unroutable leftovers -> net labels on every disconnected piece (connectivity stays exact)
    unresolved = []
    wire_cells = _wire_cells(res) if (res.failed or post_name) else set()
    for key, leftovers in res.failed.items():
        net = base_net(key)
        edges = res.net_edges.setdefault(key, set())
        connected = [t for t in terms[key] if t not in leftovers]
        # a port glyph the route could not reach: re-hung on a straight stub off the routed piece (a name-joined
        # glyph would float); the old glyph is dropped
        pt = next((t for t in leftovers if t.owner == ("pin", f"port_{net}", "t")), None)
        if pt is not None and connected:
            side = req_side(net) if req_side(net) in ("L", "R", "T", "B") else \
                ("R" if ((port_classes or {}).get(net) or classify_port(net)) == "out" else "L")
            old_glyph = sch.insts.pop(f"port_{net}", None)
            hung = _hang_port(sch, rt, key, net, connected, edges, side, blocked, avoid(net) | wire_cells)
            if hung is not None:
                terms[key] = [t for t in terms[key] if t is not pt] + [hung]
                leftovers = [t for t in leftovers if t is not pt]
                rehung.append(net)
                if not leftovers:
                    continue
            elif key != net:
                # the glyph that stood for one label of a labelled port net: that pin takes a plain label below (the
                # piece is labelled like any unroutable piece) and the port is joined by name (engine7.ensure_ports);
                # engine7 redraws the pitch with this net's glyph at the label stub (side_tail_off) if that fails
                terms[key] = [t for t in terms[key] if t is not pt]
                leftovers = [t for t in leftovers if t is not pt]
                tail_dropped.append(net)
            elif old_glyph is not None:
                sch.add(old_glyph)
        # label the routed piece (attached anywhere on its tree)
        if connected:
            lab = _place_label_near(sch, connected, edges, net, blocked, avoid(net) | wire_cells)
            if lab is not None:
                lt0, lab_inst = lab
                pe0 = set()
                if not connect_to_tree(rt, key, lt0, pe0, connected):
                    sch.insts.pop(lab_inst.id, None)
                else:
                    edges.update(pe0)
                    for a_, b_ in pe0:
                        wire_cells.add(a_)
                        wire_cells.add(b_)
        for t in leftovers:
            lab = _place_label(sch, t, net, blocked, avoid(net) | wire_cells)
            if lab is None:
                unresolved.append(net)
                continue
            lt = label_terminal(lab, t, key)
            pe = set()
            ok = connect_to_tree(rt, f"{key}!{t.cell}", lt, pe, [t])
            if ok:
                edges.update(pe)
                for a_, b_ in pe:
                    wire_cells.add(a_)
                    wire_cells.add(b_)
            else:
                sch.insts.pop(lab.id, None)
                unresolved.append(net)
    # port tails the router drew longer than the cap (a detour around other parts): the tail is taken out of the tree
    # and the glyph re-hung on a straight stub off the rest of it (readability step s4); the side is recorded unmet
    if tail_cap is not None:
        for key in sorted(terms):
            net = base_net(key)
            pt = next((t for t in terms[key] if t.owner == ("pin", f"port_{net}", "t")), None)
            if pt is None or key in res.failed or f"port_{net}" not in sch.insts:
                continue
            edges = res.net_edges.get(key) or set()
            others = [t for t in terms[key] if t is not pt]
            path = _tail_path(edges, pt.cell, {t.cell for t in others})
            if path is None or (len(path) - 1) * G <= tail_cap + 1e-9:
                continue
            old_glyph = sch.insts.pop(f"port_{net}")
            rq = req_side(net)
            side = rq if rq in ("L", "R", "T", "B") else \
                ("R" if ((port_classes or {}).get(net) or classify_port(net)) == "out" else "L")
            cap_cells = int(tail_cap // G)
            hung = None
            # 1) the tail cut back to within the cap, the glyph on a short straight stub at the cut (along the old
            # tail, so the port stays toward its side); 2) the whole tail out, the glyph re-hung off the rest
            cuts = [j for j in range(max(1, len(path) - cap_cells), len(path) - 1)] + [len(path) - 1]
            for j in cuts:
                tail_edges = {(min(a, b), max(a, b)) for a, b in zip(path[:j + 1], path[1:j + 1])}
                undo = _rip_edges(rt, key, tail_edges, keep=path[j])
                edges.difference_update(tail_edges)
                snap = set(blocked)
                w_cur = _wire_cells(res)
                if j < len(path) - 1:
                    a_, b_ = path[j], path[j - 1]
                    esc = {(1, 0): "R", (-1, 0): "L", (0, 1): "D", (0, -1): "U"}[(b_[0] - a_[0], b_[1] - a_[1])]
                    hung = _hang_at(sch, rt, key, net, Terminal(net, a_, esc, None), others, edges, side, blocked,
                                    avoid(net) | w_cur, max_cells=cap_cells - (len(path) - 1 - j))
                else:
                    hung = _hang_port(sch, rt, key, net, others, edges, side, blocked, avoid(net) | w_cur)
                if hung is not None:
                    terms[key] = others + [hung]
                    unmet.append({"net": net, "side": rq or None, "why": "route",
                                  "tail_pitch": round((len(path) - 1) * G / dev_p, 2)})
                    break
                blocked.clear()
                blocked.update(snap)
                edges.update(tail_edges)
                _unrip_edges(rt, undo)
            if hung is None:
                sch.add(old_glyph)
        if post_name:
            wire_cells = _wire_cells(res)
    # port nets without room for a terminal: hang one name label off the routed tree (failed nets are already
    # labeled with their name piece by piece above)
    for net in post_name:
        if net in res.failed or net not in terms:
            continue
        edges = res.net_edges.setdefault(net, set())
        lab = _place_label_near(sch, terms[net], edges, net, blocked, avoid(net) | wire_cells)
        if lab is not None:
            lt0, lab_inst = lab
            pe1 = set()
            if connect_to_tree(rt, net, lt0, pe1, terms[net]):
                edges.update(pe1)
                for a_, b_ in pe1:
                    wire_cells.add(a_)
                    wire_cells.add(b_)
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
    sch.meta["port_side_unmet"] = unmet
    sch.meta["ports_rehung"] = sorted(rehung)
    sch.meta["port_tail_dropped"] = sorted(set(tail_dropped))
    sch.meta["side_tail_off"] = sorted(side_tail_off)
    sch.meta["ports_at_label"] = sorted(n for n in set(at_label) if f"port_{n}" in sch.insts)
    sch.meta["device_pitch"] = dev_p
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


TEXT_EPS = 1.0       # a wire may touch a text box's edge (as scripts/r7/text_overlap.py counts: EPS 1)


def _text_span(lo, hi):
    """Grid indices to block along one axis of a text box: the grid lines inside [lo, hi] shrunk by TEXT_EPS (the
    box includes the font's side bearings and line gap); a box lying between two grid lines blocks both (a wire
    between them would cross it)."""
    import math
    lo, hi = lo + TEXT_EPS, hi - TEXT_EPS
    a, b = math.ceil(lo / G - 1e-9), math.floor(hi / G + 1e-9)
    if a > b:
        a, b = math.floor(lo / G + 1e-9), math.ceil(hi / G - 1e-9)
    return range(a, b + 1)


def _block_text(box, blocked):
    """Block the grid points a wire through the text box would use (readability step s5): every routing step that
    enters the box has an end point inside it, so the points inside are enough - a wire may still run along a grid
    line just outside the text (the old _block_box also took the grid line below each box edge)."""
    x0, y0, x1, y1 = box
    for cx in _text_span(x0, x1):
        for cy in _text_span(y0, y1):
            blocked.add((cx, cy))


def device_text_boxes(inst: Inst, dev=None) -> list:
    """Boxes of the texts xschem draws for a device instance (readability step s5, spec C8): the house symbol's own
    text records (io.xschem house symbols: the name and, for R / C / L and sources, the value right of a vertical part
    or a transistor, opposite its gate; name above and value below a horizontal part; a block's name above and its
    model below), with the instance's @disp / @value / @model, xschem's text extents (n2s.textmetrics) and the
    engine flips (the house symbol's origin is the engine symbol's top-left corner). `dev`: the netlist device (its
    kind, model and value); without it only the name is known. Named-pin blocks (blk_*) write both texts inside
    their body box, which blocks the grid already."""
    if inst.role != "device":
        return []
    n = inst.sym.name
    from .io.xschem import device_text_attrs, engine_to_house, house_symdef, sym_text_boxes
    f = None if n.startswith("blk_") else engine_to_house(n)
    if f is None:
        lb = _label_box(inst)
        return [lb] if lb else []
    name = inst.dev or inst.label
    kind = getattr(dev, "kind", None) or ("subckt" if n.startswith("sub_") else "")
    attrs = device_text_attrs(name, kind, getattr(dev, "model", "") or "", getattr(dev, "params", None) or {})
    w, h = inst.sym.w, inst.sym.h

    def xf(p):
        return (inst.x + (w - p[0] if inst.flipH else p[0]), inst.y + (h - p[1] if inst.flipV else p[1]))
    return [b for _t, _s, b in sym_text_boxes(house_symdef(f), lambda k: attrs.get(k, ""), xf)]


def marker_boxes(inst: Inst) -> list:
    """Boxes xschem draws for a ground / supply marker or a port glyph (readability step s5): the house marker's text
    (io.xschem LABEL_SYMS: a ground's net name right of the symbol at text size 0.2, always drawn; a supply's name
    centred above it; a port's name beyond its 22-unit glyph) and, for a port, that glyph, turned as the xschem writer
    turns the record: an upside-down marker (flipV) is rot 2; a port glyph is mirrored (right of its point) only when
    its wire leaves to the left (flipH; with text_clear vertical tails are never mirrored, as the writer draws them).
    Other roles: []."""
    from .io.xschem import house_symdef, sym_text_boxes, xs_xf
    if inst.role == "gnd":
        f, rot, flip = "n2s_gnd.sym", (2 if inst.flipV else 0), 0
    elif inst.role == "vdd":
        f, rot, flip = "n2s_vdd.sym", (2 if inst.flipV else 0), 0
    elif inst.role == "port":
        f, rot, flip = "n2s_iopin.sym", 0, (1 if inst.flipH else 0)
    else:
        return []
    px, py = inst.pin_xy("t")
    sd = house_symdef(f)

    def xf(p):
        d = xs_xf(p, rot, flip)
        return (px + d[0], py + d[1])
    lab = inst.net or inst.label or ""
    out = [b for _t, _s, b in sym_text_boxes(sd, lambda k: lab if k == "lab" else "", xf)]
    if inst.role == "port":
        x0, y0, x1, y1 = sd.bbox()
        pts = [xf(q) for q in ((x0, y0), (x1, y1))]
        out.append((min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)))
    return out


def _text_clear(sch) -> bool:
    """Whether this schematic is drawn with text_clear (realize's argument, kept in sch.meta)."""
    return bool((getattr(sch, "meta", None) or {}).get("text_clear"))


class _CellBox(tuple):
    """A reserved box blocked cell-wise (_block_box / _free: the grid lines at or below its edges), as every label
    box was before readability step s5."""


def _reserved_boxes(sch, inst: Inst, dev=None) -> list:
    """What an instance's texts (and a port's glyph) reserve on the routing grid: with sch.meta["text_clear"] (plan
    key text_clear, readability step s5) the boxes xschem draws - device_text_boxes / marker_boxes, blocked point-wise
    (_block_text); otherwise the round-2 label box (_label_box), blocked cell-wise."""
    if _text_clear(sch):
        return device_text_boxes(inst, dev) if inst.role == "device" else marker_boxes(inst)
    lb = _label_box(inst)
    return [_CellBox(lb)] if lb else []


def _boxes_free(boxes, avoid) -> bool:
    """No grid point a wire through one of `boxes` would use is in `avoid` (see _block_text; a _CellBox: _free)."""
    for b in boxes:
        if isinstance(b, _CellBox):
            if not _free(b, avoid):
                return False
        elif any((cx, cy) in avoid for cx in _text_span(b[0], b[2]) for cy in _text_span(b[1], b[3])):
            return False
    return True


def _block_boxes(boxes, blocked):
    for b in boxes:
        if isinstance(b, _CellBox):
            _block_box(b, blocked)
        else:
            _block_text(b, blocked)


def _label_box(inst: Inst):
    """Approximate text box of the instance label as the draw.io emission places it (n2s.render, the baselines'
    annotation). Device texts of the xschem deliverable: device_text_boxes."""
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
        lb = _reserved_boxes(sch, inst)
        # text_clear: the marker must not cover the pin's own stub (a pin facing away from its rail - a ground pin
        # facing up - would get its marker drawn over the stub, leaving the pin no way out once texts are reserved)
        stub = {(t.cell[0] + ex * k, t.cell[1] + ey * k) for k in range(1, dist // G + 1)} - {(sx // G, sy // G)} \
            if _text_clear(sch) else set()
        av = (avoid | stub) if stub else avoid
        if not _free(box, av) or not _boxes_free(lb, av) or not _stub_free(t, dist, avoid):
            continue
        return _commit_rail(sch, inst, lb, blocked, net, nid, sym)
    if not ring:
        return None
    # fallback: nearest free spot around the pin (the router draws the connection)
    esc = "D" if sym.name == "vdd" else "U"
    ax, ay = DIRS[esc]
    # text_clear: the pin's own first exit cells stay open (readability step s5): a marker covering them leaves the
    # pin no way out (the marker's text, once reserved, can close the detour the router used to find around it)
    ex, ey = DIRS[t.escape]
    lane = {(t.cell[0] + ex * k, t.cell[1] + ey * k) for k in (1, 2)} if _text_clear(sch) else set()
    av = (avoid | lane) if lane else avoid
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
            lb = _reserved_boxes(sch, inst)
            acc = (sx // G + ax, sy // G + ay)
            if _free(box, av) and _boxes_free(lb, av) and acc not in av:
                return _commit_rail(sch, inst, lb, blocked, net, nid, sym)
    return None


def _commit_rail(sch, inst, lb, blocked, net, nid, sym, esc=None):
    sch.add(inst)
    _block_inst(inst, blocked)
    _block_boxes(lb, blocked)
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
        lb = _reserved_boxes(sch, inst)
        if not _free(box, avoid) or not _boxes_free(lb, avoid) or not _stub_free(t, dist, avoid):
            continue
        return _commit_rail(sch, inst, lb, blocked, net, nid, sym, esc=OPP[t.escape])
    return None


def _device_extent(sch):
    boxes = [i.bbox() for i in sch.insts.values() if i.role == "device"]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def device_pitch(sch) -> float:
    """The drawing's device pitch: the median nearest-neighbour distance of the device centres (fidelity.pitch, as
    n2s.portcheck measures port tails)."""
    from .fidelity import pitch
    cen = {i.id: (i.x + i.sym.w / 2.0, i.y + i.sym.h / 2.0) for i in sch.insts.values() if i.role == "device"}
    return pitch(cen, fallback=6.0 * G) or 6.0 * G


def _side_anchor(ts, side, slack=0, avoid=None, edge=None):
    """The terminal of a net that is outermost toward `side` (ties: the one whose exit faces that side). With `slack`
    (grid cells) a terminal whose exit faces the side is preferred when it is at most that much less far out and its
    straight lane out to `edge` (the device extent's cell coordinate on that side) crosses no cell of `avoid`: its
    tail runs straight."""
    if slack > 0:
        ux, uy = DIRS[SIDE_DIR[side]]
        far = max(t.cell[0] * ux + t.cell[1] * uy for t in ts)

        def clear(t):
            if avoid is None or edge is None:
                return True
            k, c = 1, (t.cell[0] + ux, t.cell[1] + uy)
            while (c[0] * ux + c[1] * uy) <= edge * (ux + uy) + 1 and k < 400:
                if c in avoid:
                    return False
                k, c = k + 1, (c[0] + ux, c[1] + uy)
            return True
        facing = [t for t in ts if t.escape == SIDE_DIR[side] and t.cell[0] * ux + t.cell[1] * uy >= far - slack
                  and clear(t)]
        if facing:
            return max(facing, key=lambda t: (t.cell[0] * ux + t.cell[1] * uy, -t.cell[1] * ux - t.cell[0] * uy))
    if side == "R":
        return max(ts, key=lambda t: (t.cell[0], t.escape == "R"))
    if side == "L":
        return min(ts, key=lambda t: (t.cell[0], t.escape != "L"))
    if side == "T":
        return min(ts, key=lambda t: (t.cell[1], t.escape != "U"))
    return max(ts, key=lambda t: (t.cell[1], t.escape == "D"))


def _lane_first(escape, side):
    """The anchor's own exit-lane offsets of _lane_offsets (empty when the anchor exits along the side)."""
    if escape not in (("U", "D") if side in ("L", "R") else ("L", "R")):
        return ()
    k = DIRS[escape][1] if side in ("L", "R") else DIRS[escape][0]
    return (20 * k, 30 * k, 40 * k)


def _side_order(d0, offsets, lane_first, deeper=2):
    """(distance, sideways offset) order of a side port's glyph positions: with lane offsets (readability step s5),
    the anchor's exit lane `deeper` grid pairs further out comes before a glyph off the lane (the port's text, as
    xschem draws it, may need the extra room; off the lane the tail takes two or three bends); then distance by
    distance in `offsets` order (step s4)."""
    out, seen = [], set()
    for dist in range(d0, d0 + 20 * deeper + 1, 20):
        for o in lane_first:
            out.append((dist, o))
            seen.add((dist, o))
    for dist in range(d0, d0 + 160, 20):
        out += [(dist, o) for o in offsets if (dist, o) not in seen]
    return out


def _lane_offsets(escape, side):
    """Sideways offsets (px) to try for a port glyph beyond `side`, the anchor terminal exiting along `escape`: a
    terminal exiting across the side's direction leaves on a lane two grid steps out, so the glyph goes on that lane
    first (one bend instead of two or three); then the plain order."""
    base = (0, -20, 20, -40, 40, -60, 60)
    across = escape in (("U", "D") if side in ("L", "R") else ("L", "R"))
    if not across:
        return base
    k = DIRS[escape][1] if side in ("L", "R") else DIRS[escape][0]
    first = (20 * k, 30 * k, 40 * k)
    return first + tuple(o for o in base if o not in first)


SIDE_DIR = {"L": "L", "R": "R", "T": "U", "B": "D"}


def _outward(ts, side):
    """Terminals ordered by how far their exit stub reaches toward `side` (outermost first; then exits facing it)."""
    ux, uy = DIRS[SIDE_DIR[side]]

    def reach(t):
        ex, ey = DIRS[t.escape]
        return (t.cell[0] + 3 * ex) * ux + (t.cell[1] + 3 * ey) * uy
    return sorted(ts, key=lambda t: (-reach(t), t.escape != SIDE_DIR[side], t.cell))


def _place_port_side(sch, ts, net, side, blocked, avoid, cap=None, slack=0):
    """Port terminal of `net` on a requested side of the drawing (plan port_side): beyond the device extent on that
    side, level with the net's outermost terminal there. Returns (inst, escape of the port terminal, None), or
    (None, None, tail) when every free position would need a tail longer than `cap` px (straight distance from that
    terminal plus the sideways offset), or (None, None, None) when there is no room. `slack` (grid cells, readability
    step s4): a terminal exiting toward the side may anchor the port when it is at most that much less far out, and
    the glyph is tried first on the anchor's exit lane (see _lane_offsets); 0 keeps the round-2 choice.
    """
    ext = _device_extent(sch)
    if ext is None or not ts:
        return None, None, None
    X0, Y0, X1, Y1 = ext
    edge = {"L": X0 // G, "R": X1 // G, "T": Y0 // G, "B": Y1 // G}[side]
    anchor = _side_anchor(ts, side, slack=slack, avoid=avoid, edge=edge)
    px, py = anchor.cell[0] * G, anchor.cell[1] * G

    def up10(v):
        return int(-(-v // G) * G)

    offsets = _lane_offsets(anchor.escape, side) if slack > 0 else (0, -20, 20, -40, 40, -60, 60)
    lane_first = _lane_first(anchor.escape, side) if (slack > 0 and _text_clear(sch)) else ()
    over = None
    if side in ("L", "R"):
        d0 = max(40, up10((X1 + 20 - px) if side == "R" else (px - X0 + 20)))
        for dist, dy in _side_order(d0, offsets, lane_first):
            if cap is not None and dist + abs(dy) > cap:
                over = d0 if over is None else over
                continue
            if side == "L":
                inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px - dist - 10, y=py + dy - 5, role="port", net=net,
                            label=net)
            else:
                inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px + dist, y=py + dy - 5, flipH=True, role="port",
                            net=net, label=net)
            esc = "R" if side == "L" else "L"
            if _free(inst.bbox(), avoid) and _boxes_free(_reserved_boxes(sch, inst), avoid) and \
                    (slack <= 0 or _lane_free(inst, esc, avoid)):
                return _commit_port(sch, inst, blocked, esc), esc, None
        return None, None, over
    d0 = max(40, up10((py - Y0 + 20) if side == "T" else (Y1 + 20 - py)))
    for dist, dx in _side_order(d0, offsets, lane_first):
        if cap is not None and dist + abs(dx) > cap:
            over = d0 if over is None else over
            continue
        yy = py - dist if side == "T" else py + dist          # the port's connection point
        inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px + dx - 10, y=yy - 5, role="port", net=net, label=net)
        esc = "D" if side == "T" else "U"
        if _free(inst.bbox(), avoid) and _boxes_free(_reserved_boxes(sch, inst), avoid) and \
                (slack <= 0 or _lane_free(inst, esc, avoid)):
            return _commit_port(sch, inst, blocked, esc), esc, None
    return None, None, over


def _lane_free(inst, esc, avoid, depth=2) -> bool:
    """The first `depth` cells along a port terminal's exit `esc` from the glyph's connection cell are free of other
    objects (the glyph's own box does not count: _commit_port opens its exit cell)."""
    cx, cy = _cell(inst.pin_xy("t"))
    ex, ey = DIRS[esc]
    return all((cx + ex * k, cy + ey * k) not in avoid for k in range(1, depth + 1))


def _commit_port(sch, inst, blocked, esc=None):
    """Add a port glyph: its body and text block the routing grid, its connection cell stays open - and so does the
    first cell along the port terminal's exit `esc` when the glyph's own coarse box was all that covered it (the
    box of a glyph hanging below its net covers the cell above its connection point, the one cell its wire must
    take)."""
    conn = _cell(inst.pin_xy("t"))
    free_exit = None
    if esc is not None:
        ex, ey = DIRS[esc]
        free_exit = (conn[0] + ex, conn[1] + ey)
        if free_exit in blocked:
            free_exit = None
    sch.add(inst)
    _block_inst(inst, blocked)
    _block_boxes(_reserved_boxes(sch, inst), blocked)
    blocked.discard(conn)
    if free_exit is not None:
        blocked.discard(free_exit)
    return inst


def _port_glyph(net, sx, sy, flip):
    """A port glyph whose connection point is (sx, sy); flip: the glyph (and its text) to the right of the point."""
    if flip:
        return Inst(id=f"port_{net}", sym=LIB["port"], x=sx, y=sy - 5, flipH=True, role="port", net=net, label=net)
    return Inst(id=f"port_{net}", sym=LIB["port"], x=sx - 10, y=sy - 5, role="port", net=net, label=net)


def _place_port_exit(sch, anchor: Terminal, net, side, blocked, avoid):
    """A port glyph at the free exit of `anchor` (a short tail along the terminal's own escape, the glyph turned
    toward `side`), else beside it on `side` (L / R) or the default side. Returns (inst, escape) or (None, None)."""
    px, py = anchor.cell[0] * G, anchor.cell[1] * G
    esc = anchor.escape
    if esc in ("L", "R"):
        inst = _place_port(sch, anchor, net, esc, blocked, avoid)
        if inst is not None:
            return inst, ("L" if inst.flipH else "R")
    else:
        ey = DIRS[esc][1]
        # text_clear: a vertical tail's glyph is drawn left of its point by the xschem writer, so it is reserved there
        flips = (False,) if _text_clear(sch) else ((True, False) if side == "R" else (False, True))
        for dist in (40, 60, 80, 100, 140, 180):
            for dx in (0, -20, 20, -40, 40):
                for flip in flips:
                    inst = _port_glyph(net, px + dx, py + ey * dist, flip)
                    pe = OPP[esc]
                    if _free(inst.bbox(), avoid) and _boxes_free(_reserved_boxes(sch, inst), avoid) and \
                            _lane_free(inst, pe, avoid):
                        return _commit_port(sch, inst, blocked, pe), pe
    alt = side if side in ("L", "R") else ("L" if esc == "R" else "R")
    inst = _place_port(sch, anchor, net, alt, blocked, avoid)
    if inst is not None:
        return inst, ("L" if inst.flipH else "R")
    return None, None


def _place_port_stub(sch, t: Terminal, net, blocked, avoid, side, max_dist=80):
    """A port glyph at the end of a short straight stub leaving terminal t along its escape (where a net label would
    go): the glyph points away from the stub (L / R exits) or toward `side` (U / D exits). Returns the inst or None."""
    ex, ey = DIRS[t.escape]
    px, py = t.cell[0] * G, t.cell[1] * G
    if t.escape in ("L", "R"):
        flips = (t.escape == "R",)
    else:                           # text_clear: a vertical stub's glyph is drawn left of its point by the writer
        flips = (False,) if _text_clear(sch) else ((True, False) if side == "R" else (False, True))
    for dist in (10, 20, 30, 40, 60, 80, 110, 140, 180, 220, 260, 300):
        if dist > max_dist or not _stub_free(t, dist, avoid):
            continue
        sx, sy = px + ex * dist, py + ey * dist
        for flip in flips:
            inst = _port_glyph(net, sx, sy, flip)
            cells = set()
            _block_box(inst.bbox(), cells)
            _block_boxes(_reserved_boxes(sch, inst), cells)
            cells.discard((sx // G, sy // G))
            if all(cc not in avoid for cc in cells):
                return _commit_port(sch, inst, blocked, OPP[t.escape])
    return None


def _hang_at(sch, rt, key, net, t: Terminal, pins, edges, side, blocked, avoid, max_cells=8):
    """A port glyph on a straight stub of at most `max_cells` cells from tree cell t.cell along t.escape, connected
    back to the tree. Returns the glyph's terminal or None (nothing changed)."""
    if max_cells < 1:
        return None
    snap = set(blocked)
    inst = _place_port_stub(sch, t, net, blocked, avoid, side, max_dist=max_cells * G)
    if inst is None:
        return None
    pt = Terminal(net, _cell(inst.pin_xy("t")), OPP[t.escape], ("pin", inst.id, "t"))
    if connect_to_tree(rt, key, pt, edges, pins):
        return pt
    rt.term_cells.pop(pt.cell, None)
    sch.insts.pop(inst.id, None)
    blocked.clear()
    blocked.update(snap)
    return None


def _hang_port(sch, rt, key, net, pins, edges, side, blocked, avoid):
    """Re-hang the port glyph of `net` on a straight stub off its routed piece (`edges`, terminals `pins`): from a
    straight run of the tree (or a pin, when the piece has no wire yet), the stub whose end reaches furthest toward
    `side` first (_outward). Returns the glyph's terminal (already connected to the tree) or None."""
    deg, nbrs = {}, {}
    for a, b in edges:
        for u, v in ((a, b), (b, a)):
            deg[u] = deg.get(u, 0) + 1
            nbrs.setdefault(u, []).append(v)
    cands = []
    for cc, k in sorted(deg.items()):
        if k == 2:
            (a, b) = nbrs[cc]
            if a[0] == b[0]:
                cands += [Terminal(net, cc, "R", None), Terminal(net, cc, "L", None)]
            elif a[1] == b[1]:
                cands += [Terminal(net, cc, "U", None), Terminal(net, cc, "D", None)]
    if not edges:
        cands = list(pins)
    cands = _outward(cands, side)          # the stub end reaching furthest toward the side first
    for t in cands[:80]:
        snap = set(blocked)
        inst = _place_port_stub(sch, t, net, blocked, avoid, side)
        if inst is None:
            continue
        pt = Terminal(net, _cell(inst.pin_xy("t")), OPP[t.escape], ("pin", inst.id, "t"))
        if connect_to_tree(rt, key, pt, edges, pins):
            return pt
        rt.term_cells.pop(pt.cell, None)
        sch.insts.pop(inst.id, None)
        blocked.clear()
        blocked.update(snap)
    return None


def _place_port(sch, anchor: Terminal, net, side, blocked, avoid):
    px, py = anchor.cell[0] * G, anchor.cell[1] * G
    for dist in (40, 60, 80, 100, 140, 180):
        for dy in (0, -20, 20, -40, 40, -60, 60):
            if side == "L":
                inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px - dist - 10, y=py + dy - 5, role="port", net=net, label=net)
            else:
                inst = Inst(id=f"port_{net}", sym=LIB["port"], x=px + dist, y=py + dy - 5, flipH=True, role="port", net=net, label=net)
            if _free(inst.bbox(), avoid) and _boxes_free(_reserved_boxes(sch, inst), avoid):
                sch.add(inst)
                _block_inst(inst, blocked)
                _block_boxes(_reserved_boxes(sch, inst), blocked)
                blocked.discard(_cell(inst.pin_xy("t")))
                return inst
    return None


OPP = {"L": "R", "R": "L", "U": "D", "D": "U"}


def _place_label(sch, t: Terminal, net, blocked, avoid=None, compact_fallback: bool = True):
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
    if compact_fallback:
        # Staggered single-track fallback for 20-px pitch block pin banks
        for dist in (10, 20, 30, 40, 50, 60, 80, 100, 130, 160, 200, 240, 280, 330, 380):
            sx, sy = px + ex * dist, py + ey * dist
            if not _stub_free(t, dist, avoid):
                continue
            for flipH, flipV in variants:
                x0 = sx - sym.w if flipH else sx
                y0 = sy if flipV else sy - sym.h
                cx0, cx1 = int(x0) // G, int(x0 + sym.w) // G
                cy0 = sy // G
                bx = {(cx, cy0) for cx in range(cx0, cx1 + 1)}
                bx.discard((sx // G, sy // G))
                if (sx // G, sy // G) not in avoid and all(cc not in avoid for cc in bx):
                    k = sch.meta.get("_lab_n", 0) + 1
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


def _tail_path(edges, start, stops):
    """Cells of the wire run from `start` (a port's connection cell, an end of the tree) to the first cell where the
    tree branches, a terminal of `stops` or the run ends; None if `start` is not an end of the tree."""
    nb: dict = {}
    for a, b in edges:
        nb.setdefault(a, []).append(b)
        nb.setdefault(b, []).append(a)
    if len(nb.get(start, ())) != 1:
        return None
    path, prev, cur = [start], None, start
    while True:
        nxt = [c for c in nb[cur] if c != prev]
        if not nxt:
            return path
        prev, cur = cur, nxt[0]
        path.append(cur)
        if len(nb[cur]) != 2 or cur in stops:
            return path


def _rip_edges(rt, key, edges, keep=None):
    """Take `edges` of net `key` out of the router's occupancy (the cells of the run, but not `keep`, lose their node
    marks). Returns what _unrip_edges needs to put them back."""
    undo = {"h": {}, "v": {}, "cells": [], "node": {}}
    for a, b in edges:
        if a[1] == b[1]:
            k = (min(a[0], b[0]), a[1])
            if rt.hedge.get(k) == key:
                undo["h"][k] = rt.hedge.pop(k)
        else:
            k = (a[0], min(a[1], b[1]))
            if rt.vedge.get(k) == key:
                undo["v"][k] = rt.vedge.pop(k)
    cells = {c for e in edges for c in e}
    for c in cells:
        still = any(rt.hedge.get(k) == key for k in ((c[0] - 1, c[1]), c)) or \
            any(rt.vedge.get(k) == key for k in ((c[0], c[1] - 1), c))
        if not still:
            ns = rt.cells.get(c)
            if ns is not None and key in ns:
                ns.discard(key)
                undo["cells"].append(c)
                if not ns:
                    del rt.cells[c]
            if c != keep and rt.node.get(c) == key:
                undo["node"][c] = rt.node.pop(c)
    undo["key"] = key
    return undo


def _unrip_edges(rt, undo):
    rt.hedge.update(undo["h"])
    rt.vedge.update(undo["v"])
    for c in undo["cells"]:
        rt.cells.setdefault(c, set()).add(undo["key"])
    rt.node.update(undo["node"])


def label_terminal(lab: Inst, t_from: Terminal, net):
    return Terminal(net, _cell(lab.pin_xy("t")), OPP[t_from.escape], ("pin", lab.id, "t"))


def _optimize_flips(sch, c, st, passes=3, fixed=None, extra_pairs=None, port_sides=None, row_map=None):
    """Local search over gate/base sides using real pin coordinates (net half-perimeter) + boundary port anchors.
    Channel pins stay on the column axis; symmetric pairs flip jointly (mirrored). Devices whose gate side a plan
    fixed (`fixed`) are never toggled, nor are pairs with such a member; `extra_pairs` (a plan's pairs) flip
    jointly and replace recognised pairs that share a device with them."""
    from .netlist import is_ground, is_supply
    insts = {d.name: sch.insts[f"dev_{d.name}"] for d in c.devices}
    by_dev = {d.name: d for d in c.devices}
    flippable = {n for n, i in insts.items() if i.sym.name.startswith(("nmos", "pmos", "npn", "pnp"))}
    fixed = set(fixed or ())

    def set_gate_side(name: str, want_side: str):
        i = insts[name]
        cur_side = "R" if i.flipH else "L"
        if cur_side != want_side:
            xc = i.x + i.sym.w if not i.flipH else i.x
            i.flipH = not i.flipH
            i.x = xc if i.flipH else xc - i.sym.w

    # Multi-branch (m >= 3) diode-referenced current mirrors in one row: reference faces inward toward followers,
    # and all followers face toward the diode reference (97.6% left-ref / 86.5% right-ref on DEV).
    if row_map:
        by_row_gate: dict[tuple, list[str]] = {}
        for nm in flippable:
            d = by_dev[nm]
            g_role = "g" if d.kind in ("nmos", "pmos") else "b"
            gn = d.pins.get(g_role, "")
            if gn and not (is_ground(gn) or is_supply(gn)):
                by_row_gate.setdefault((d.kind, row_map.get(nm, 0), gn), []).append(nm)
        for (kind_m, _rw, gn), ns_g in by_row_gate.items():
            if len(ns_g) < 3:
                continue
            ns_g.sort(key=lambda nm: (insts[nm].x + (0 if insts[nm].flipH else insts[nm].sym.w), nm))
            d_role = "d" if kind_m in ("nmos", "pmos") else "c"
            diodes = [nm for nm in ns_g if by_dev[nm].pins.get(d_role) == gn]
            if len(diodes) == 1 and diodes[0] == ns_g[0]:
                for idx_m, nm in enumerate(ns_g):
                    if nm not in fixed:
                        set_gate_side(nm, "R" if idx_m == 0 else "L")
                        fixed.add(nm)
            elif len(diodes) == 1 and diodes[0] == ns_g[-1]:
                for idx_m, nm in enumerate(ns_g):
                    if nm not in fixed:
                        set_gate_side(nm, "L" if idx_m == len(ns_g) - 1 else "R")
                        fixed.add(nm)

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

    # Virtual boundary port anchors so port-driven single-ended gates orient toward their boundary port!
    port_anchors: dict[str, tuple[float, float]] = {}
    if insts and len(c.devices) <= 120:
        all_cx = [i.x + i.sym.w / 2.0 for i in insts.values()]
        all_cy = [i.y + i.sym.h / 2.0 for i in insts.values()]
        xl_anc, xr_anc = min(all_cx) - 80.0, max(all_cx) + 80.0
        ym_anc = 0.5 * (min(all_cy) + max(all_cy))
        ps_eff = dict(port_sides or {})
        for pn in (c.ports or []):
            if pn and pn not in ps_eff and not (is_ground(pn) or is_supply(pn)):
                cls_p = classify_port(pn)
                if cls_p in ("in", "bias", "clk"):
                    ps_eff[pn] = "L"
                elif cls_p == "out":
                    ps_eff[pn] = "R"
        for pn, sd in ps_eff.items():
            if pn in net_pins:
                if sd == "L":
                    port_anchors[pn] = (xl_anc, ym_anc)
                elif sd == "R":
                    port_anchors[pn] = (xr_anc, ym_anc)

    if len(c.devices) > 120:
        cap_deg = 16 if len(c.devices) > 250 else 40
        global_buses = {n for n, ps in net_pins.items() if len(ps) > cap_deg}
        if global_buses:
            for gb in global_buses:
                net_pins.pop(gb, None)
            for dn in dev_nets:
                dev_nets[dn] -= global_buses
    if len(c.devices) > 250:
        passes = 1

    def hp(net):
        pts = [i.pin_xy(r) for i, r in net_pins[net]]
        if net in port_anchors:
            pts.append(port_anchors[net])
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    def toggle(name):
        i = insts[name]
        xc = i.x + i.sym.w if not i.flipH else i.x
        i.flipH = not i.flipH
        i.x = xc if i.flipH else xc - i.sym.w

    extra = [tuple(p) for p in (extra_pairs or [])]
    pairs = []
    used = set()
    for a, b in extra + list(st.sym_pairs):
        if a != b and a in flippable and b in flippable and a not in used and b not in used:
            pairs.append((a, b))
            used.add(a)
            used.add(b)
    in_pair = set(used)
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
