"""Fair rendering of baseline drawings (Weave, ELK) before they are scored and shown to judges.

* add_ltspice_dots: LTspice draws a junction dot wherever three or more wire arms / pins meet; our .asc reader
  dropped them, so Weave drawings looked ambiguous at T-junctions. Dots are only added where wires already
  connect (at wire ends), so connectivity is unchanged.
* prune_residue: our LTspice adaptation for Weave adds helper supply sources that are removed before scoring;
  their stub wires and flags are dropped here (geometric components that touch no device pin and carry at most
  one net name).
* add_port_labels: Weave and ELK do not name port nets; we attach one net label per named port net (at a free
  device pin, on a short stub), so judges compare layouts, not annotation.
Every edit is kept only if the drawing still passes the isomorphism check against the netlist.

Round 3 (WP-C; I2 §4.9, §6 items 1-2), behind the engine configuration (`cfg`, else `EngineConfig.from_env()`):
* cfg.port_policy == 'interface': the ports to annotate are `binding.required_names(c)` -- the same declared (else
  inferred) interface ANCHOR must draw -- instead of `classify_port` over all nets;
* cfg.gate == 'cert': every added label is checked with the name-bound contract,
  `binding.verify_file(c, trial, VerifyPolicy(mode='nobulk')).sound`, so a label hung on the wrong net is rejected;
  `fair_render` keeps an edit only if the drawing stays sound (exact_bound, 'nobulk' policy).
Profile 'r2' keeps the round-2 code path unchanged (anonymous 'nobulk' isomorphism, classify_port).
"""
from __future__ import annotations

import copy

from ..extract import UF, _near, _on_segment, extract
from ..graph import equivalent
from ..realize import _netlabel_symbol
from ..recognize import classify_port
from ..schematic import Inst, Wire


def _cfg(cfg):
    if cfg is not None:
        return cfg
    from ..config import EngineConfig
    return EngineConfig.from_env()


def _bound_check(cfg) -> bool:
    return getattr(cfg, "gate", "r2") == "cert"


def _interface_ports(cfg) -> bool:
    return getattr(cfg, "port_policy", "classify_port") == "interface"


def _sound(c, sch) -> bool:
    """The name-bound check of an annotated drawing (exact_bound under the 'nobulk' policy, I2 §4.9)."""
    from ..binding import VerifyPolicy, verify_file
    return verify_file(c, sch, VerifyPolicy(mode="nobulk")).sound


def _label_ok(c, sch, net) -> bool:
    """An added label is accepted iff the drawing is sound with it, or -- when the drawing is unsound for another
    reason (e.g. a text-less ground glyph on a circuit without node 0) -- the drawn net now carrying the name `net`
    corresponds to the reference net `net` (its device-pin incidence, by instance name; binding.verify_file
    stats['bound_names']). A label on the wrong net is rejected either way."""
    from .. import railspec
    from ..binding import VerifyPolicy, verify_file
    v = verify_file(c, sch, VerifyPolicy(mode="nobulk"))
    return v.sound or railspec.key(net, getattr(c, "interface", None)) in v.stats.get("bound_names", ())

DIRV = {"L": (-1, 0), "R": (1, 0), "U": (0, -1), "D": (0, 1)}


def _segs(sch):
    return [(k, a, b) for k, w in enumerate(sch.wires) for a, b in zip(w.pts, w.pts[1:])]


def _dev_pins(sch):
    return [(inst, r, inst.pin_xy(r)) for inst in sch.insts.values() if inst.role == "device" for r in inst.sym.pins]


def add_ltspice_dots(sch):
    segs = _segs(sch)
    pins = [p for _, _, p in _dev_pins(sch)]
    ends = {}
    for w in sch.wires:
        for p in (w.pts[0], w.pts[-1]):
            ends[(round(p[0], 1), round(p[1], 1))] = p
    have = [(x, y) for (x, y, _) in sch.dots.values()]
    n = 0
    for p in ends.values():
        arms = 0
        for _, a, b in segs:
            if _near(p, a) or _near(p, b):
                arms += 1
            elif _on_segment(p, a, b):
                arms += 2
        arms += sum(1 for q in pins if _near(p, q))
        if arms >= 3 and not any(_near(p, q) for q in have):
            n += 1
            sch.dots[f"ltdot{n}"] = (p[0], p[1], "")
            have.append(p)
    return n


def prune_residue(sch):
    """Drop wires and flags in geometric components that touch no device pin (helper-source leftovers)."""
    uf = UF()
    segs = _segs(sch)
    items = []                                   # (key, point)
    for inst, r, p in _dev_pins(sch):
        items.append((("d", inst.id, r), p))
    for inst in sch.insts.values():
        if inst.role in ("netlabel", "gnd", "vdd", "port"):
            for r in inst.sym.pins:
                items.append((("i", inst.id), inst.pin_xy(r)))
    for k, _, _ in segs:
        uf.find(("w", k))
    for key, p in items:
        uf.find(key)
        for k, a, b in segs:
            if _on_segment(p, a, b):
                uf.union(key, ("w", k))
    for k, w in enumerate(sch.wires):
        for p in (w.pts[0], w.pts[-1]):
            for k2, a, b in segs:
                if k2 != k and _on_segment(p, a, b):
                    uf.union(("w", k), ("w", k2))
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if _near(items[i][1], items[j][1]):
                uf.union(items[i][0], items[j][0])
    comps = {}
    for key in list(uf.p):
        comps.setdefault(uf.find(key), []).append(key)
    drop_w, drop_i = set(), set()
    for members in comps.values():
        if any(m[0] == "d" for m in members):
            continue
        names = {(sch.insts[m[1]].label or sch.insts[m[1]].net or sch.insts[m[1]].role or "").lower()
                 for m in members if m[0] == "i"}
        if len(names) > 1:                      # bridges two names: keep (would change connectivity)
            continue
        drop_w |= {m[1] for m in members if m[0] == "w"}
        drop_i |= {m[1] for m in members if m[0] == "i"}
    if drop_w:
        sch.wires = [w for k, w in enumerate(sch.wires) if k not in drop_w]
    for iid in drop_i:
        sch.insts.pop(iid, None)
    return len(drop_w), len(drop_i)


def _escape(inst, role):
    x, y = inst.pin_xy(role)
    x0, y0, x1, y1 = inst.bbox()
    d = {"L": abs(x - x0), "R": abs(x - x1), "U": abs(y - y0), "D": abs(y - y1)}
    return min(d, key=d.get)


def _box_hits(box, sch, skip=()):
    from ..realize import _label_box
    bx0, by0, bx1, by1 = box
    for inst in sch.insts.values():
        if inst.id in skip:
            continue
        boxes = [inst.bbox()]
        if inst.role in ("device", "vdd", "gnd", "port"):      # also keep clear of the instance's name text
            lb = _label_box(inst)
            if lb:
                boxes.append(lb)
        for x0, y0, x1, y1 in boxes:
            if bx0 < x1 and x0 < bx1 and by0 < y1 and y0 < by1:
                return True
    for w in sch.wires:
        for (ax, ay), (bx, by) in zip(w.pts, w.pts[1:]):
            if min(ax, bx) <= bx1 and bx0 <= max(ax, bx) and min(ay, by) <= by1 and by0 <= max(ay, by):
                return True
    return False


def add_port_labels(sch, c, check=True, cfg=None):
    """One net label per named port net that the drawing does not name yet."""
    cfg = _cfg(cfg)
    drawn = {(i.label or "").strip().lower() for i in sch.insts.values() if i.role in ("port", "netlabel", "vdd", "gnd")}
    devs = {d.name: d for d in c.devices}
    if _interface_ports(cfg):
        from .. import railspec
        from ..binding import required_names
        iface = getattr(c, "interface", None)
        shown = {railspec.key(i.label or "", iface) for i in sch.insts.values()
                 if i.role in ("port", "netlabel", "vdd", "gnd", "vneg", "body") and (i.label or "").strip()}
        ports = [p.name for p in required_names(c)[0] if railspec.key(p.name, iface) not in shown]
    else:
        ports = sorted(n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk") and n.lower() not in drawn)
    added = 0
    for net in ports:
        cands = []
        for inst, r, p in _dev_pins(sch):
            d = devs.get(inst.dev or "")
            if d is None:
                continue
            role = (inst.pin_map or {}).get(r, r)
            if d.pins.get(role) == net:
                cands.append((inst, r, p))
        tries = []                               # (priority, skip instance, start point, direction, junction?)
        for inst, r, p in cands:                 # 0: pin exit direction, 1: sideways (never into the symbol)
            esc = _escape(inst, r)
            side = ("U", "D") if esc in ("L", "R") else ("L", "R")
            tries += [(0, inst.id, p, esc, False)] + [(1, inst.id, p, d, False) for d in side]
        # 2: hang the label off a straight run of the net's own wire (a T-junction with a dot)
        for a, b in _net_segments(sch, [p for _, _, p in cands]):
            horiz, vert = abs(a[1] - b[1]) < 1e-6, abs(a[0] - b[0]) < 1e-6
            if not (horiz or vert) or abs(a[0] - b[0]) + abs(a[1] - b[1]) < 40:
                continue
            for t in (0.5, 0.25, 0.75):
                q = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                q = (q[0], a[1]) if horiz else (a[0], q[1])
                tries += [(2, None, q, d, True) for d in (("U", "D") if horiz else ("L", "R"))]
        tries.sort(key=lambda t: t[0])           # stable
        placed = False
        for _, skip_id, p, esc, junction in tries:
            if _try_label(sch, c, net, p, esc, skip_id, junction, check, dists=(20, 30, 40, 60, 80, 100, 120, 160),
                          cfg=cfg):
                placed = True
                break
        if not placed:                           # last resort: the label on a pin (no stub), like an LTspice flag
            for prio, skip_id, p, esc, junction in tries:
                if prio in (0, 1) and _try_label(sch, c, net, p, esc, skip_id, junction, check, dists=(0,), cfg=cfg):
                    placed = True
                    break
        added += placed
    return added


def _try_label(sch, c, net, p, esc, skip_id, junction, check, dists=(20, 30, 40, 60, 80, 100, 120, 160, 0), cfg=None):
    bound = _bound_check(_cfg(cfg))
    sym = _netlabel_symbol(net)
    w, h = sym.w, sym.h
    ex, ey = DIRV[esc]
    # same label geometry as our flow (realize._place_label): text continues a horizontal stub,
    # or sits beside the end of a vertical stub; dist 0 (last resort, pins only): the label sits on the pin itself,
    # like an LTspice flag
    variants = [(esc == "L", False), (esc == "L", True)] if esc in ("L", "R") else [(False, esc == "D"), (True, esc == "D")]
    for dist in dists:
        if dist == 0 and (junction or skip_id is None):
            continue
        sx, sy = p[0] + ex * dist, p[1] + ey * dist
        skip = (skip_id,) if skip_id else ()
        if dist:
            # the stub must not touch anything but its start point: probe it without its first 2 px
            probe = (min(p[0] + 2 * ex, sx), min(p[1] + 2 * ey, sy), max(p[0] + 2 * ex, sx), max(p[1] + 2 * ey, sy))
            if _box_hits(probe, sch, skip=skip):
                continue
        for flipH, flipV in variants:
            x0 = sx - w if flipH else sx
            y0 = sy if flipV else sy - h
            lab_box = (x0 - 2, y0 - (0 if flipV else 4), x0 + w + 2, y0 + h + (4 if flipV else 0))
            if _box_hits(lab_box, sch, skip=skip if dist == 0 else ()):
                continue
            lab = Inst(id=f"portlab_{net}", sym=sym, x=x0, y=y0, flipH=flipH, flipV=flipV, role="netlabel", net=net, label=net)
            trial = copy.deepcopy(sch)
            trial.add(lab)
            if dist:
                trial.wires.append(Wire(net=net, pts=[p, (sx, sy)]))
            if junction:
                trial.dots[f"portdot_{net}"] = (p[0], p[1], net)
            if check and not (_label_ok(c, trial, net) if bound else equivalent(c, extract(trial)[0], "nobulk")):
                continue
            sch.insts, sch.wires, sch.dots = trial.insts, trial.wires, trial.dots
            return True
    return False


def _net_segments(sch, pin_pts):
    """Wire segments geometrically connected to any of the given pin points (one net's drawn tree)."""
    segs = _segs(sch)
    uf = UF()
    for k, _, _ in segs:
        uf.find(("w", k))
    for k, w in enumerate(sch.wires):
        for p in (w.pts[0], w.pts[-1]):
            for k2, a, b in segs:
                if k2 != k and _on_segment(p, a, b):
                    uf.union(("w", k), ("w", k2))
    roots = set()
    for p in pin_pts:
        for k, a, b in segs:
            if _on_segment(p, a, b):
                roots.add(uf.find(("w", k)))
    return [(a, b) for k, a, b in segs if uf.find(("w", k)) in roots]


def fair_render(sch, c, cfg=None):
    """Apply all three steps; each is undone if it breaks exactness (round 2: the anonymous 'nobulk' isomorphism;
    cfg.gate == 'cert': soundness, exact_bound under the 'nobulk' policy). Returns a dict of what was changed."""
    cfg = _cfg(cfg)
    check = (lambda s: _sound(c, s)) if _bound_check(cfg) else (lambda s: equivalent(c, extract(s)[0], "nobulk"))
    info = {}
    base_ok = check(sch)
    trial = copy.deepcopy(sch)
    nw, ni = prune_residue(trial)
    if not base_ok or check(trial):
        sch.wires, sch.insts = trial.wires, trial.insts
        info["pruned_wires"], info["pruned_flags"] = nw, ni
    info["dots"] = add_ltspice_dots(sch)
    # round 3: every label is checked (its own binding), also on a drawing that is unsound for another reason
    info["port_labels"] = add_port_labels(sch, c, check=base_ok or _bound_check(cfg), cfg=cfg)
    return info
