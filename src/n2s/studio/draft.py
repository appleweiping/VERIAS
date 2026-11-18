"""Draft -> plan: extract the layout intent of a drawing (Claude's draft, or any drawing) as an engine plan.

The engine plan is the common currency of every decision source (STUDIO_SPEC.md). A drawing's intent is:
  rows / cols   device centres clustered into rows and columns (tie 0.35 pitch, as the DF metric), as soft slots;
  orient        per transistor: gate side (L/R) and whether it is drawn upside down (drain/collector below);
  label_nets    nets the drawing joins by name (more than one wired piece and a label/marker on the net), minus rails;
  port_side     side of each port label relative to the device bounding box.
Realising this plan with the engine keeps the draft's arrangement while the engine guarantees exact connectivity
(candidate B of the draft -> realise design, LLM_DESIGN.md section 6). The same function gives the oracle plan
when applied to the official drawing (evaluation only).

With pin=True the plan asks for pinned placement (n2s.pinplace: rows / cols are HARD slots, the CP-SAT placer is not
used) and carries the rest of the drawn intent:
  pin     True;
  axis    per two-terminal part: 'V' if its two pins differ more in y than in x, else 'H';
  first   per two-terminal part: the pin role drawn on top (V) or on the left (H);
  orient  also for JFETs (gate side);
  flip_h  per block whose pins are drawn on the sides opposite to the engine's block symbol (majority of the pins
          whose net identifies them);
  xy      device centres in the drawing's own device pitch (splits devices that share a row and column cluster).
Without pin the output is exactly the round-7 one (these keys are absent).

`sanitize_plan(session, plan)` turns that intent into a plan the workbench accepts (n2s.studio.tools.PLAN_SCHEMA and
plan_problems): only the engine-plan keys ('source' dropped), no device or net the circuit lacks, port sides only
for declared ports (the engine places port terminals only for ports), and every dropped item recorded with why.
"""
from __future__ import annotations

from ..drawing import Drawing, label_nets, orientation_descriptor
from ..netlist import Circuit, is_ground, is_supply

TIE = 0.35


def plan_from_drawing(dr: Drawing, circuit: Circuit | None = None, *, tie: float = TIE, pin: bool = False) -> dict:
    from ..fidelity import cluster_ranks, pitch

    names = set(dr.devices)
    if circuit is not None:
        names &= {d.name for d in circuit.devices}
    cen = {n: dr.devices[n].center() for n in names}
    if not cen:
        return {}
    p = pitch(cen)
    rows = cluster_ranks({n: y for n, (x, y) in cen.items()}, tie * p)
    cols = cluster_ranks({n: x for n, (x, y) in cen.items()}, tie * p)
    orient = {}
    for n in names:
        d = dr.devices[n]
        if d.kind in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet"):
            od = orientation_descriptor(d)
            if od.get("gate") in ("L", "R"):
                # 'normal' drain direction: NMOS/NPN/JFET drain up; PMOS/PNP source up (drain down)
                normal = "D" if d.kind in ("pmos", "pnp") else "U"
                orient[n] = {"gate": od["gate"], "flip_v": od.get("drain") not in (None, normal)}
    ln = sorted(n for n in label_nets(dr) if not (is_ground(n) or is_supply(n)))
    x0, y0, x1, y1 = _device_box(dr, names)
    port_side = {}
    for lab in dr.labels:
        if lab.kind != "port" or not lab.net or is_ground(lab.net) or is_supply(lab.net):
            continue
        dl, dr_, du, dd = lab.x - x0, x1 - lab.x, lab.y - y0, y1 - lab.y
        side = min((("L", dl), ("R", dr_), ("T", du), ("B", dd)), key=lambda t: t[1])[0]
        port_side.setdefault(lab.net, side)
    out = {"rows": {n: int(r) for n, r in rows.items()}, "cols": {n: int(c) for n, c in cols.items()},
           "orient": orient, "label_nets": ln, "port_side": port_side,
           "source": dr.meta.get("source", "drawing")}
    if pin:
        out.update(_pin_intent(dr, circuit, names, cen, p, orient))
    return out


def _pin_intent(dr: Drawing, circuit, names, cen: dict, p: float, orient: dict) -> dict:
    """The drawn intent pinned placement needs beyond rows / cols (see the module doc); updates `orient` in place
    with the JFET gate sides."""
    from ..pinplace import TWO_TERMINAL, two_roles

    axis, first, flip_h = {}, {}, {}
    cdev = {d.name: d for d in (circuit.devices if circuit is not None else [])}
    for n in sorted(names):
        d = dr.devices[n]
        kind = cdev[n].kind if n in cdev else d.kind
        if kind in ("njfet", "pjfet") and n not in orient:
            g, (cx, _cy) = d.pins.get("g"), d.center()
            if g is not None and abs(g.x - cx) > 1e-9:
                orient[n] = {"gate": "L" if g.x < cx else "R"}
        elif kind in TWO_TERMINAL:
            r1, r2 = two_roles(kind)
            a, b = d.pins.get(r1), d.pins.get(r2)
            if a is None or b is None or len(d.pins) != 2:
                continue
            vertical = abs(a.y - b.y) >= abs(a.x - b.x)
            axis[n] = "V" if vertical else "H"
            first[n] = r1 if ((a.y < b.y) if vertical else (a.x < b.x)) else r2
        elif n in cdev and kind not in ("nmos", "pmos", "npn", "pnp", "vcvs", "vccs", "switch"):
            f = _block_mirrored(d, cdev[n], circuit)
            if f is not None:
                flip_h[n] = f
    out = {"pin": True, "axis": axis, "first": first}
    if flip_h:
        out["flip_h"] = flip_h
    out["xy"] = {n: [round(x / p, 3), round(y / p, 3)] for n, (x, y) in sorted(cen.items())}
    return out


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
    malformed values, and non-plan keys (e.g. 'source') are dropped; a key that plan_problems still rejects as a
    whole is dropped last."""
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


def _sanitize_pin_keys(c, p: dict, drop) -> None:
    """The pinned-placement keys of `p` (n2s.pinplace.PIN_KEYS; present only when tools.PLAN_KEYS accepts them),
    reduced in place to well-formed entries for known devices; everything removed is recorded with `drop`."""
    from ..pinplace import HORIZONTAL_OK, TWO_TERMINAL, two_roles

    kinds = {d.name: d.kind for d in c.devices}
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
            elif key in ("axis", "first") and k not in TWO_TERMINAL:
                drop(key, d, f"{k} is not a two-terminal part")
            elif key == "axis" and v not in ("V", "H"):
                drop(key, d, f"axis {v!r} is not V or H")
            elif key == "axis" and v == "H" and k not in HORIZONTAL_OK:
                drop(key, d, f"no horizontal {k} symbol")
            elif key == "first" and v not in two_roles(k):
                drop(key, d, f"{v!r} is not a pin role of a {k} ({'/'.join(two_roles(k))})")
            elif key == "flip_h" and not isinstance(v, bool):
                drop(key, d, f"{v!r} is not a boolean")
            elif key == "xy" and not (isinstance(v, (list, tuple)) and len(v) == 2 and all(
                    isinstance(t, (int, float)) and not isinstance(t, bool) for t in v)):
                drop(key, d, f"{v!r} is not [x, y]")
            else:
                keep[d] = list(v) if key == "xy" else v
        if not isinstance(p[key], dict):
            drop(key, p[key], "not an object")
        p[key] = keep
