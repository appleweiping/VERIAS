"""Draft -> plan: extract the layout intent of a drawing (Claude's draft, or any drawing) as an engine plan.

The engine plan is the common currency of every decision source (STUDIO_SPEC.md). A drawing's intent is:
  rows / cols   device centres clustered into rows and columns (tie 0.35 pitch, as the DF metric), as soft slots;
  orient        per transistor: gate side (L/R) and whether it is drawn upside down (drain/collector below); none for
                a transistor drawn sideways (rotated by 90 degrees: drain/collector pointing left or right), whose gate
                side would only be a tie-break and which the engine draws upright anyway;
  label_nets    nets the drawing joins by name (more than one wired piece and a label/marker on the net), minus rails;
                always emitted (also empty): the drawing's own label decisions, so the engine's label policy after
                placement (n2s.labelpolicy, plan key label_policy; readability step s3) stays off for these plans;
  port_side     side of each port label relative to the device bounding box;
  rails         {supply: [...], ground: [...]}: the nets the drawing marks with power / ground markers that are not
                rails by their name (n2s.railpolicy.drawing_rails; readability step s7, spec C6), e.g. an LDO's VIN
                drawn with a supply arrow; emitted only when there is one (a plan without the key and with rows keeps
                the engine default: no extra rail);
  axis          per two-terminal part: 'V' if its two pins differ more in y than in x, else 'H';
  first         per two-terminal part: the pin role drawn on top (V) or on the left (H), by net (a non-polar part whose
                drawing binds a role to the deck's other net is read by its nets, as the engine binds them); per
                horizontal switch: the pin drawn on the left. axis / first are emitted with and without pin
                (readability step s2: the soft placer honours them too, n2s.pinplace.two_terminal_pose).
Realising this plan with the engine keeps the draft's arrangement while the engine guarantees exact connectivity
(candidate B of the draft -> realise design, LLM_DESIGN.md section 6). The same function gives the oracle plan
when applied to the official drawing (evaluation only).

With pin=True the plan asks for pinned placement (n2s.pinplace: rows / cols are HARD slots, the CP-SAT placer is not
used), label_pitch "keep" (the draft's label nets stay labels at a wider pitch rung; n2s.labelpitch) and the rest of
the drawn intent:
  rows / cols   the same clusters, except that a cluster spanning more than SPAN pitch (single linkage chains rows
                drawn at staggered heights into one) is split at its widest internal gap until none does;
  orient  also for JFETs (gate side); a transistor drawn sideways (channel horizontal) has no entry here either and is
          recorded in not_carried;
  pin     True;
  axis, first  as without pin (above);
  flip_h  per block whose pins are drawn on the sides opposite to the engine's block symbol (majority of the pins
          whose net identifies them);
  xy      device centres in the drawing's own device pitch (splits devices that share a row and column cluster);
  not_carried  drawn orientation the engine cannot draw (rotated transistors, upside-down JFETs, rotated or upside-down
          blocks, vertical switches, controlled sources drawn horizontal, upside down or with their control pins on
          the right), reported by pinned placement.
Without pin the pin-only keys (pin, flip_h, xy, not_carried: n2s.pinplace.PIN_ONLY_KEYS) are absent and rows / cols /
orient are the round-7 ones, except that a sideways transistor gets no orient entry (readability step s1; it used to
get flip_v true, i.e. drawn upside down). pin=True's plan minus the pin-only keys equals the pin=False plan whenever
span splitting changes no row / column cluster.

`sanitize_plan(session, plan)` turns that intent into a plan the workbench accepts (n2s.studio.tools.PLAN_SCHEMA and
plan_problems): only the engine-plan keys ('source' dropped), no device or net the circuit lacks, port sides only
for declared ports (the engine places port terminals only for ports), and every dropped item recorded with why.
"""
from __future__ import annotations

from ..drawing import Drawing, label_nets, orientation_descriptor
from ..netlist import Circuit, is_ground, is_supply

TIE = 0.35
SPAN = 0.6                    # pin=True: largest extent (device pitches) of one row / column cluster (dev, pinned
                              # oracle: 0.5 also splits rows drawn at slightly staggered heights, e.g. ag-3030)


def span_ranks(vals: dict, tie: float, span: float) -> dict:
    """Cluster rank per key: single-linkage 1-D clusters (a gap > tie starts a new one, as fidelity.cluster_ranks),
    then every cluster extending over more than `span` is split at its widest internal gap (the gap nearest the
    cluster's middle, then the first, on a tie) until none does. Clusters within `span` are exactly cluster_ranks'."""
    items = sorted(vals.items(), key=lambda kv: (kv[1], str(kv[0])))
    clusters, cur = [], []
    for k, v in items:
        if cur and v - cur[-1][1] > tie:
            clusters.append(cur)
            cur = []
        cur.append((k, v))
    if cur:
        clusters.append(cur)
    out: list = []

    def split(cl):
        if len(cl) < 2 or cl[-1][1] - cl[0][1] <= span:
            out.append(cl)
            return
        mid = (cl[0][1] + cl[-1][1]) / 2.0
        i = max(range(len(cl) - 1), key=lambda j: (round(cl[j + 1][1] - cl[j][1], 9),
                                                    -round(abs((cl[j][1] + cl[j + 1][1]) / 2.0 - mid), 9), -j))
        split(cl[:i + 1])
        split(cl[i + 1:])

    for cl in clusters:
        split(cl)
    return {k: r for r, cl in enumerate(out) for k, _v in cl}


def sideways(d, kind: str) -> bool:
    """A transistor of `kind` drawn rotated by 90 degrees: its drain / collector and source / emitter pins differ more
    in x than in y (the drain points left or right). False when either pin is missing."""
    hi, lo = ("c", "e") if kind in ("npn", "pnp") else ("d", "s")
    a, b = d.pins.get(hi), d.pins.get(lo)
    return a is not None and b is not None and abs(a.y - b.y) < abs(a.x - b.x)


def plan_from_drawing(dr: Drawing, circuit: Circuit | None = None, *, tie: float = TIE, pin: bool = False,
                      wire_internal: bool = False) -> dict:
    from ..fidelity import cluster_ranks, pitch

    names = set(dr.devices)
    if circuit is not None:
        names &= {d.name for d in circuit.devices}
    cen = {n: dr.devices[n].center() for n in names}
    if not cen:
        return {}
    p = pitch(cen)
    if pin:                   # hard slots: no chained row / column (it would become ONE hard row / column)
        rows = span_ranks({n: y for n, (x, y) in cen.items()}, tie * p, SPAN * p)
        cols = span_ranks({n: x for n, (x, y) in cen.items()}, tie * p, SPAN * p)
    else:
        rows = cluster_ranks({n: y for n, (x, y) in cen.items()}, tie * p)
        cols = cluster_ranks({n: x for n, (x, y) in cen.items()}, tie * p)
    orient = {}
    for n in names:
        d = dr.devices[n]
        if d.kind in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet"):
            if sideways(d, d.kind):
                continue          # drawn rotated: no gate side / flip_v intent (pin=True lists it in not_carried)
            od = orientation_descriptor(d)
            if od.get("gate") in ("L", "R"):
                # 'normal' drain direction: NMOS/NPN/JFET drain up; PMOS/PNP source up (drain down)
                normal = "D" if d.kind in ("pmos", "pnp") else "U"
                orient[n] = {"gate": od["gate"], "flip_v": od.get("drain") not in (None, normal)}
    # label_nets: minus rails (the engine's rail policy). wire_internal (LLM_SPEC R4, an exploration since round 8):
    # also minus auto-named internal nets (brief net_class 'internal', e.g. net7 / n12), which the engine then wires.
    # Out of the method by default: on the merged engine it gains DF-X +0.0037 on dev_confirm90 but fails the
    # pre-registered readability non-inferiority (crossings +0.39 [+0.11, +0.74], bends +4.1 [+1.7, +7.3];
    # DEV_LOG 2026-11-22 "components"), so it is a fidelity / readability trade-off, not a component
    if wire_internal:
        from .brief import net_class
        ln = sorted(n for n in label_nets(dr) if net_class(n) not in ("rail_ground", "rail_supply", "internal"))
    else:
        ln = sorted(n for n in label_nets(dr) if not (is_ground(n) or is_supply(n)))
    x0, y0, x1, y1 = _device_box(dr, names)
    port_side = {}
    for lab in dr.labels:
        if lab.kind != "port" or not lab.net or is_ground(lab.net) or is_supply(lab.net):
            continue
        dl, dr_, du, dd = lab.x - x0, x1 - lab.x, lab.y - y0, y1 - lab.y
        side = min((("L", dl), ("R", dr_), ("T", du), ("B", dd)), key=lambda t: t[1])[0]
        port_side.setdefault(lab.net, side)
    axis, first = _two_terminal_intent(dr, circuit, names)
    out = {"rows": {n: int(r) for n, r in rows.items()}, "cols": {n: int(c) for n, c in cols.items()},
           "orient": orient, "label_nets": ln, "port_side": port_side, "axis": axis, "first": first,
           "source": dr.meta.get("source", "drawing")}
    from ..railpolicy import drawing_rails
    rails = drawing_rails(dr, circuit)
    if rails["supply"] or rails["ground"]:          # readability step s7: the drawing's own extra rails
        out["rails"] = rails
    if pin:
        out.update(_pin_intent(dr, circuit, names, cen, p, orient))
        # round 8 (K2 fix; results/r8/k2_label_keep.md): the draft's label nets stay labels. Under mode "first" a
        # label net with one pin short of room for its label rolled back to a wire tree across the drawing (21 / 90
        # dev drafts); "keep" takes a wider rung where the labels fit, and compaction removes the room they did not
        # need. On the 90 dev_confirm90 drafts (no model call): DF-X +0.0032 (p 0.003), crossings -0.26, bends -1.56,
        # util -0.0017 (non-inferior). drivers knob -lpfirst: as before.
        out["label_pitch"] = "keep"
    return out


def _pin_intent(dr: Drawing, circuit, names, cen: dict, p: float, orient: dict) -> dict:
    """The drawn intent pinned placement needs beyond rows / cols (see the module doc); updates `orient` in place
    (JFET gate sides added, rotated transistors removed)."""
    from ..pinplace import TWO_TERMINAL

    axis, first, flip_h, nc = {}, {}, {}, []
    cdev = {d.name: d for d in (circuit.devices if circuit is not None else [])}

    def note(n, what, why):
        nc.append({"dev": n, "what": what, "why": why})

    for n in sorted(names):
        d = dr.devices[n]
        kind = cdev[n].kind if n in cdev else d.kind
        P = d.pins
        if kind in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet"):
            hi, lo = ("c", "e") if kind in ("npn", "pnp") else ("d", "s")
            a, b = P.get(hi), P.get(lo)
            if sideways(d, kind):
                orient.pop(n, None)       # channel drawn horizontally: its 'gate side' is a tie-break, not intent
                note(n, "rotated transistor", "drawn rotated by 90 degrees (channel horizontal); the engine draws "
                                              "transistors upright, gate side and direction left to the engine")
                continue
            if kind in ("njfet", "pjfet"):
                g, (cx, _cy) = P.get("g"), d.center()
                if n not in orient and g is not None and abs(g.x - cx) > 1e-9:
                    orient[n] = {"gate": "L" if g.x < cx else "R"}
                if a is not None and b is not None and a.y > b.y:
                    note(n, "orient.flip_v", "JFET drawn upside down (drain below source); the engine draws JFETs "
                                             "drain up")
        elif kind in TWO_TERMINAL or kind == "switch":
            ax, fi, nt = _drawn_pose(d, kind, cdev.get(n))
            if ax is not None:
                axis[n] = ax
            if fi is not None:
                first[n] = fi
            if nt is not None:
                note(n, *nt)
        elif kind in ("vcvs", "vccs"):
            a, b = P.get("p"), P.get("n")
            if a is not None and b is not None:
                if abs(a.y - b.y) < abs(a.x - b.x):
                    note(n, "axis H", f"{kind} drawn horizontally; the engine draws controlled sources vertical")
                elif a.y > b.y:
                    note(n, "orient.flip_v", f"{kind} drawn upside down (n above p); the engine draws p on top")
            cs = [P[r] for r in ("cp", "cn") if r in P]
            if a is not None and b is not None and cs and abs(a.y - b.y) >= abs(a.x - b.x) and \
                    sum(q.x for q in cs) / len(cs) > (a.x + b.x) / 2.0 + 1e-9:
                note(n, "flip_h", f"{kind} drawn with its control pins on the right; the engine draws them on the "
                                  "left")
        elif n in cdev and kind not in ("nmos", "pmos", "npn", "pnp"):
            rot, upside = _block_pose(d, cdev[n], circuit)
            if rot:
                note(n, "rotated block", "most of its pins are drawn on the top/bottom sides where the engine's "
                                         "block symbol has them left/right, or the reverse (drawn rotated, or with a "
                                         "symbol of its own); the engine draws its block symbol upright")
                continue
            if upside:
                note(n, "orient.flip_v", "block drawn upside down (its top pins at the bottom); the engine's block "
                                         "symbol is mirrored left/right only")
            f = _block_mirrored(d, cdev[n], circuit)
            if f is not None:
                flip_h[n] = f
    out = {"pin": True, "axis": axis, "first": first}
    if flip_h:
        out["flip_h"] = flip_h
    out["xy"] = {n: [round(x / p, 3), round(y / p, 3)] for n, (x, y) in sorted(cen.items())}
    if nc:
        out["not_carried"] = nc
    return out


def _drawn_pose(d, kind: str, cdev) -> tuple:
    """(axis, first, note) of a drawn two-terminal part or switch: axis 'V' | 'H' (two-terminal parts: V if its two
    pins differ more in y than in x) or None; first = the deck role of the pin drawn on top (V) / on the left (H),
    by net (_first_by_net), or None; note = (what, why) for not_carried (a switch drawn vertically) or None."""
    from ..pinplace import TWO_TERMINAL, two_roles

    P = d.pins
    if kind in TWO_TERMINAL:
        r1, r2 = two_roles(kind)
        a, b = P.get(r1), P.get(r2)
        if a is None or b is None or len(P) != 2:
            return None, None, None
        vertical = abs(a.y - b.y) >= abs(a.x - b.x)
        return ("V" if vertical else "H",
                _first_by_net(r1 if ((a.y < b.y) if vertical else (a.x < b.x)) else r2, P, cdev, r1, r2), None)
    if kind == "switch":
        a, b = P.get("p"), P.get("n")
        if a is None or b is None:
            return None, None, None
        if abs(a.y - b.y) > abs(a.x - b.x):
            return None, None, ("axis V", "switch drawn vertically; the engine's switch symbol is horizontal")
        return None, _first_by_net("p" if a.x < b.x else "n", P, cdev, "p", "n"), None
    return None, None, None


def _two_terminal_intent(dr: Drawing, circuit, names) -> tuple:
    """(axis, first) of the drawing's two-terminal parts and switches (_drawn_pose), in name order: emitted by
    plan_from_drawing with or without pin (readability step s2: the soft placer honours them too)."""
    from ..pinplace import TWO_TERMINAL

    cdev = {d.name: d for d in (circuit.devices if circuit is not None else [])}
    axis, first = {}, {}
    for n in sorted(names):
        d = dr.devices[n]
        kind = cdev[n].kind if n in cdev else d.kind
        if kind in TWO_TERMINAL or kind == "switch":
            ax, fi, _nt = _drawn_pose(d, kind, cdev.get(n))
            if ax is not None:
                axis[n] = ax
            if fi is not None:
                first[n] = fi
    return axis, first


def _first_by_net(role, pins, cdev, r1, r2):
    """The deck role of the pin drawn first: `role`, unless the drawing binds that role to the deck's OTHER net (a
    non-polar part drawn reversed; the engine binds pins by the deck's roles), then the other role."""
    if cdev is None:
        return role
    other = r2 if role == r1 else r1
    net = (pins.get(role).net if pins.get(role) is not None else "") or ""
    mine, theirs = cdev.pins.get(role), cdev.pins.get(other)
    if net and mine != theirs and net != mine and net == theirs:
        return other
    return role


def _block_pose(d, cdev, circuit) -> tuple:
    """(rotated, upside_down) of a drawn block against the engine's block symbol (n2s.realize.choose_symbol), by
    majority over the pins whose net names one drawn pin and one symbol pin: each pin's side (L/R/T/B) on the symbol
    vs the side of the drawn device's box it is nearest to. Rotated: most such pins changed between a left/right and
    a top/bottom side; upside down (not rotated): most top/bottom pins are on the opposite side."""
    from ..realize import block_name_widths, choose_symbol

    try:
        sym, pm = choose_symbol(cdev, None, None, block_name_widths(circuit))
    except Exception:  # noqa: BLE001 - no symbol, no decision
        return False, False
    xs = [q.x for q in d.pins.values()]
    ys = [q.y for q in d.pins.values()]
    if not xs:
        return False, False
    bx0, by0, bx1, by1 = d.bbox or (min(xs), min(ys), max(xs), max(ys))
    drawn: dict = {}
    for pin in d.pins.values():
        if pin.net:
            drawn.setdefault(pin.net.lower(), []).append(pin)
    roles: dict = {}
    for srole, drole in pm.items():
        net = cdev.pins.get(drole)
        if net:
            roles.setdefault(net.lower(), []).append(srole)

    def sym_side(r):
        x, y = sym.pins[r]
        return "L" if x == 0 else "R" if x == sym.w else "T" if y == 0 else "B" if y == sym.h else None

    sides = []
    for net, ps in drawn.items():
        rs = roles.get(net) or []
        if len(ps) != 1 or len(rs) != 1 or rs[0] not in sym.pins:
            continue
        s = sym_side(rs[0])
        q = ps[0]
        t = min((("L", q.x - bx0), ("R", bx1 - q.x), ("T", q.y - by0), ("B", by1 - q.y)), key=lambda kv: kv[1])[0]
        if s is not None:
            sides.append((s, t))
    if not sides:
        return False, False
    turned = sum((s in "LR") != (t in "LR") for s, t in sides)
    if 2 * turned > len(sides):
        return True, False
    tb = [(s, t) for s, t in sides if s in "TB" and t in "TB"]
    opp = sum(s != t for s, t in tb)
    return False, bool(tb) and 2 * opp > len(tb)


def _block_mirrored(d, cdev, circuit) -> bool | None:
    """True / False: the block is drawn with its pins on the opposite / same left-right sides as the engine's block
    symbol (n2s.realize.choose_symbol), by majority over the pins whose net names one drawn pin and one symbol pin;
    None without such pins or on a tie."""
    from ..realize import block_name_widths, choose_symbol

    try:
        sym, pm = choose_symbol(cdev, None, None, block_name_widths(circuit))
    except Exception:  # noqa: BLE001 - no symbol, no decision
        return None
    cx = d.center()[0]
    drawn: dict = {}
    for pin in d.pins.values():
        if pin.net:
            drawn.setdefault(pin.net.lower(), []).append(pin)
    roles: dict = {}
    for srole, drole in pm.items():
        net = cdev.pins.get(drole)
        if net:
            roles.setdefault(net.lower(), []).append(srole)
    same = opp = 0
    for net, ps in drawn.items():
        rs = roles.get(net) or []
        if len(ps) != 1 or len(rs) != 1 or rs[0] not in sym.pins:
            continue
        sx = sym.pins[rs[0]][0] - sym.w / 2.0
        dx = ps[0].x - cx
        if abs(sx) < 1e-9 or abs(dx) < 1e-9:
            continue
        if (sx < 0) == (dx < 0):
            same += 1
        else:
            opp += 1
    if same == opp:
        return None
    return opp > same


def _device_box(dr: Drawing, names) -> tuple:
    xs, ys = [], []
    for n in names:
        cx, cy = dr.devices[n].center()
        xs.append(cx)
        ys.append(cy)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 0, 0)


SIDES = ("L", "R", "T", "B")


def sanitize_plan(session, plan: dict) -> tuple[dict, dict]:
    """(plan, dropped): `plan` (e.g. plan_from_drawing's result) reduced to what tools.plan_problems accepts for this
    session's circuit. dropped = {key: [{"item", "why"}]} lists everything removed (an empty dict when nothing was).
    Rows / columns / orientation of unknown devices, unknown nets, port sides of nets that are not declared ports,
    malformed values (e.g. an `islands` that is not a boolean, a `label_policy` rate outside [0, 1], a `port_policy`
    tail that is not a positive number of pitches, a `compact` mode other than "full" / "lines" / "off", a `text_clear` that is
    not a boolean, a `rails` entry that is not a net of the circuit, is a rail by its name or is listed twice / in both
    roles, a wire_nets / label_nets / port_side entry of a net the plan's `rails` draws as a rail, an `axis_policy`
    setting of the wrong type, a `route_tree` or `label_pitch` not one of its modes), and non-plan
    keys (e.g. 'source') are dropped; a key that plan_problems still rejects as a whole is dropped last."""
    from .tools import PLAN_KEYS, engine_plan, plan_problems

    c = session.circuit
    devs = {d.name for d in c.devices}
    nets = set(c.nets())
    ports = {p for p in (c.ports or []) if p}
    dropped: dict = {}

    def drop(key, item, why):
        dropped.setdefault(key, []).append({"item": item, "why": why})

    for k in (plan or {}):
        if k not in PLAN_KEYS:
            drop(k, (plan or {})[k], "not an engine-plan key")
    p = engine_plan(plan or {})
    for key in ("rows", "cols"):
        if key not in p:
            continue
        keep = {}
        for d, v in (p[key] or {}).items():
            if d not in devs:
                drop(key, d, "unknown device")
            elif not isinstance(v, int) or isinstance(v, bool):
                drop(key, d, f"slot {v!r} is not an integer")
            else:
                keep[d] = v
        p[key] = keep
    if "orient" in p:
        keep = {}
        for d, o in (p["orient"] or {}).items():
            if d not in devs:
                drop("orient", d, "unknown device")
            elif not isinstance(o, dict) or o.get("gate") not in ("L", "R") or \
                    not isinstance(o.get("flip_v", False), bool) or set(o) - {"gate", "flip_v"}:
                drop("orient", d, f"malformed orientation {o!r}")
            else:
                keep[d] = dict(o)
        p["orient"] = keep
    if "label_nets" in p:
        keep = []
        for n in p["label_nets"] or []:
            if n not in nets:
                drop("label_nets", n, "unknown net")
            elif n not in keep:
                keep.append(n)
        p["label_nets"] = keep
    if "port_side" in p:
        keep = {}
        for n, s in (p["port_side"] or {}).items():
            if n not in nets:
                drop("port_side", n, "unknown net")
            elif n not in ports:
                drop("port_side", n, "not a declared port of the cell")
            elif s not in SIDES:
                drop("port_side", n, f"side {s!r} is not one of {list(SIDES)}")
            else:
                keep[n] = s
        p["port_side"] = keep
    if "islands" in p and not isinstance(p["islands"], bool):
        drop("islands", p.pop("islands"), "not a boolean (true: cut the circuit into islands, false: one placement)")
    if "label_policy" in p:
        _sanitize_label_policy(p, drop)
    if "route_tree" in p:                      # n2s.route (readability step s8)
        from ..route import TREE_MODES as _TREE_MODES
        v = p["route_tree"]
        if isinstance(v, str) and v.strip().lower() in _TREE_MODES:
            p["route_tree"] = v.strip().lower()
        else:
            drop("route_tree", p.pop("route_tree"), f"not one of {', '.join(_TREE_MODES)} (where a net's tree starts)")
    if "label_pitch" in p:                     # n2s.labelpitch (review fix)
        from ..labelpitch import MODES as _LP_MODES
        v = p["label_pitch"]
        if isinstance(v, str) and v.strip().lower() in _LP_MODES:
            p["label_pitch"] = v.strip().lower()
        else:
            drop("label_pitch", p.pop("label_pitch"), f"not one of {', '.join(_LP_MODES)} (the pitch for label nets)")
    if "axis_policy" in p:                     # n2s.axispolicy (readability step s8)
        from ..axispolicy import sanitize as _axis_policy_sanitize
        keep, probs = _axis_policy_sanitize(p["axis_policy"])
        for why in probs:
            drop("axis_policy", p["axis_policy"] if keep is None else why.split(":")[0], why)
        if keep is None:
            p.pop("axis_policy")
        else:
            p["axis_policy"] = keep
    if "port_policy" in p:                     # n2s.portpolicy (readability step s4)
        from ..portpolicy import sanitize as _port_policy_sanitize
        keep, probs = _port_policy_sanitize(p["port_policy"])
        for why in probs:
            drop("port_policy", p["port_policy"] if keep is None else why.split(":")[0], why)
        if keep is None:
            p.pop("port_policy")
        else:
            p["port_policy"] = keep
    if "text_clear" in p and not isinstance(p["text_clear"], bool):        # n2s.realize (readability step s5)
        drop("text_clear", p.pop("text_clear"), "not a boolean (true: wires keep off every text xschem draws)")
    if "rails" in p and isinstance(p["rails"], str):      # n2s.railpolicy (readability step s7): "auto" or drop
        if p["rails"].strip().lower() == "auto":
            p["rails"] = "auto"
        else:
            drop("rails", p.pop("rails"), 'not {supply, ground} or "auto"')
    if "rails" in p and p["rails"] != "auto":
        from ..railpolicy import clean as _rails_clean
        keep, probs = _rails_clean(c, p["rails"])
        for role, item, why in probs:
            drop("rails", item if role in (None, "supply", "ground") else {role: item}, why)
        if keep is None:
            p.pop("rails")
        else:
            p["rails"] = keep
    if isinstance(p.get("rails"), dict):       # a rail of the plan is drawn as a rail: its other decisions go
        rn = {n for role in ("supply", "ground") for n in p["rails"].get(role) or []}
        for key in ("wire_nets", "label_nets"):
            if isinstance(p.get(key), list) and rn & set(p[key]):
                for n in [x for x in p[key] if x in rn]:
                    drop(key, n, "a rail of the plan (rails): drawn with its markers")
                p[key] = [x for x in p[key] if x not in rn]
        if isinstance(p.get("port_side"), dict):
            for n in [x for x in p["port_side"] if x in rn]:
                drop("port_side", n, "a rail of the plan (rails): its port pin is joined by name")
                p["port_side"].pop(n)
    if "compact" in p:                         # n2s.compact (readability steps s5, s6)
        from ..compact import MODES as _COMPACT_MODES
        v = p["compact"]
        if isinstance(v, str) and v.strip().lower() in _COMPACT_MODES:
            p["compact"] = v.strip().lower()
        else:
            drop("compact", p.pop("compact"), f"not one of {', '.join(_COMPACT_MODES)} (compaction after routing)")
    _sanitize_pin_keys(c, p, drop)
    errs = plan_problems(session, p)
    if errs:                                   # anything still rejected: drop the whole key it names
        for key in list(p):
            mine = [e for e in errs if e.startswith(f"plan.{key}")]
            if mine:
                drop(key, p.pop(key), "rejected by plan_problems: " + "; ".join(mine)[:300])
        errs = plan_problems(session, p)
        if errs:
            drop("plan", p, "rejected by plan_problems: " + "; ".join(errs)[:300])
            p = {}
    return p, dropped


def _sanitize_label_policy(p: dict, drop) -> None:
    """plan["label_policy"] (n2s.labelpolicy) reduced in place: "none" (any case) is kept as "none"; a dict keeps a
    rate in [0, 1] and a whole span >= 0 (other entries dropped one by one; when none is kept the key goes: an empty
    object would turn the policy on, an empty object given as such is kept); anything else is dropped whole."""
    v = p["label_policy"]
    if isinstance(v, str) and v.strip().lower() == "none":
        p["label_policy"] = "none"
        return
    if not isinstance(v, dict):
        drop("label_policy", p.pop("label_policy"), 'not {rate, span} or "none"')
        return
    keep = {}
    for k, x in v.items():
        num = isinstance(x, (int, float)) and not isinstance(x, bool)
        if k == "rate" and num and 0 <= x <= 1:
            keep[k] = float(x)
        elif k == "span" and num and x >= 0 and float(x) == int(x):
            keep[k] = int(x)
        else:
            drop("label_policy", {k: x}, "rate must be a number in [0, 1], span a whole number >= 0; no other entries"
                 if k in ("rate", "span") else f"unknown entry {k!r} (rate, span)")
    if v and not keep:                         # every entry dropped: a malformed value, not "on with defaults"
        p.pop("label_policy")
        return
    p["label_policy"] = keep


def _sanitize_pin_keys(c, p: dict, drop) -> None:
    """The pinned-placement keys of `p` (n2s.pinplace.PIN_KEYS; axis / first are soft-path keys too and are validated
    the same way with or without pin), reduced in place to well-formed entries for known devices; a `first` that
    names the net on one of the part's pins is mapped to that pin's role (pinplace.first_role); everything removed is
    recorded with `drop`."""
    import math

    from ..pinplace import (
        FIRST_KINDS,
        FLIP_H_OK,
        HORIZONTAL_OK,
        PRIMITIVE,
        TWO_TERMINAL,
        first_role,
    )

    kinds = {d.name: d.kind for d in c.devices}
    devices = {d.name: d for d in c.devices}
    if "pin" in p and not isinstance(p["pin"], bool):
        drop("pin", p.pop("pin"), "not a boolean")
    for key in ("axis", "first", "flip_h", "xy"):
        if key not in p:
            continue
        keep = {}
        for d, v in (p[key] or {}).items() if isinstance(p[key], dict) else ():
            k = kinds.get(d)
            if k is None:
                drop(key, d, "unknown device")
            elif key == "axis" and k not in TWO_TERMINAL:
                drop(key, d, f"{k} is not a two-terminal part")
            elif key == "first" and k not in FIRST_KINDS:
                drop(key, d, f"{k} is not a two-terminal part or a switch")
            elif key == "axis" and v not in ("V", "H"):
                drop(key, d, f"axis {v!r} is not V or H")
            elif key == "axis" and v == "H" and k not in HORIZONTAL_OK:
                drop(key, d, f"no horizontal {k} symbol")
            elif key == "first" and first_role(devices[d], v)[0] is None:
                drop(key, d, first_role(devices[d], v)[1])
            elif key == "flip_h" and not isinstance(v, bool):
                drop(key, d, f"{v!r} is not a boolean")
            elif key == "flip_h" and k in PRIMITIVE and k not in FLIP_H_OK:
                drop(key, d, f"a {k} takes no flip_h (blocks only)")
            elif key == "xy" and not (isinstance(v, (list, tuple)) and len(v) == 2 and all(
                    isinstance(t, (int, float)) and not isinstance(t, bool) and math.isfinite(t) for t in v)):
                drop(key, d, f"{v!r} is not [x, y] of two finite numbers")
            else:
                keep[d] = list(v) if key == "xy" else first_role(devices[d], v)[0] if key == "first" else v
        if not isinstance(p[key], dict):
            drop(key, p[key], "not an object")
        p[key] = keep
    if "not_carried" in p:
        keep = []
        items = p["not_carried"] if isinstance(p["not_carried"], list) else []
        if not isinstance(p["not_carried"], list):
            drop("not_carried", p["not_carried"], "not a list")
        for e in items:
            if isinstance(e, dict) and e.get("dev") in kinds and isinstance(e.get("what"), str) and e["what"] and \
                    isinstance(e.get("why", ""), str) and not set(e) - {"dev", "what", "why"}:
                keep.append(dict(e))
            else:
                drop("not_carried", e, "not {dev (a device of the circuit), what, why}")
        p["not_carried"] = keep
