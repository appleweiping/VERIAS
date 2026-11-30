"""Geometric connectivity extraction: drawn schematic -> Circuit (the 'LVS' of our flow).

Electrical rules (standard schematic convention, also what image->netlist readers assume):
  * a wire end touching a pin, a dot, or any point of another wire connects to it (T-junction)
  * two wires whose interiors cross do NOT connect unless a junction dot sits on the crossing
  * equal net labels / port names / rail labels are the same net
  * 3-terminal MOS symbols tie bulk to the (single) ground rail for NMOS, supply rail for PMOS
"""
from __future__ import annotations

from .netlist import Circuit, Device, PIN_ROLES
from .schematic import Schematic

TOL = 1.5


class UF:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def _on_segment(p, a, b, tol=TOL):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if abs(ax - bx) <= tol:   # vertical
        return abs(px - ax) <= tol and min(ay, by) - tol <= py <= max(ay, by) + tol
    if abs(ay - by) <= tol:   # horizontal
        return abs(py - ay) <= tol and min(ax, bx) - tol <= px <= max(ax, bx) + tol
    # oblique segment (LLM drawings): distance to segment
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + t * dx, ay + t * dy
    return (px - qx) ** 2 + (py - qy) ** 2 <= tol * tol


def _near(p, q, tol=TOL):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


SYM_KIND = {"nmos3": "nmos", "nmos4": "nmos", "pmos3": "pmos", "pmos4": "pmos", "nmos_lt3": "nmos", "pmos_lt3": "pmos", "npn": "npn", "pnp": "pnp",
            "res_v": "res", "res_h": "res", "cap_v": "cap", "cap_h": "cap", "ind_v": "ind", "ind_h": "ind",
            "diode_v": "diode", "diode_h": "diode", "vsrc": "vsrc", "isrc": "isrc", "vcvs": "vcvs", "vccs": "vccs",
            "cccs": "cccs", "ccvs": "ccvs", "njfet": "njfet", "pjfet": "pjfet", "switch": "switch",
            # EEschematic baseline (baselines/eeschematic.py): their symbol geometry, our kinds
            "nmos_ee": "nmos", "pmos_ee": "pmos", "npn_ee": "npn", "pnp_ee": "pnp", "vsrc_ee": "vsrc", "isrc_ee": "isrc",
            "res_ee_h": "res", "res_ee_v": "res", "cap_ee_h": "cap", "cap_ee_v": "cap", "ind_ee_h": "ind", "ind_ee_v": "ind",
            "diode_ee_h": "diode", "diode_ee_v": "diode"}


def extract(sch: Schematic, name="extracted"):
    uf = UF()
    pins = []      # (key, (x,y))
    rail_keys = {"gnd": [], "vdd": []}     # pins of drawn rail symbols: their nets are rails, whatever their name
    for inst in sch.insts.values():
        if inst.role in ("gnd", "vdd"):
            rail_keys[inst.role].append(("pin", inst.id, "t"))
        for role in inst.sym.pins:
            pins.append((("pin", inst.id, role), inst.pin_xy(role)))
            uf.find(("pin", inst.id, role))
        # net names are case-insensitive (SPICE/LTspice); labels, ports and named rail symbols share one key space
        if inst.role in ("netlabel", "port") and inst.label:
            uf.union(("pin", inst.id, "t"), ("net", inst.label.strip().lower()))
        elif inst.role == "gnd":
            lab = (inst.label or "").strip().lower()
            uf.union(("pin", inst.id, "t"), ("net", lab) if lab else ("rail", "gnd:"))
        elif inst.role == "vdd":
            uf.union(("pin", inst.id, "t"), ("net", (inst.label or "VDD").strip().lower()))
    dots = [(("dot", did), (x, y)) for did, (x, y, _) in sch.dots.items()]
    segs = []      # (wire_key, a, b)
    h_segs: dict[tuple[int, int], list] = {}
    v_segs: dict[tuple[int, int], list] = {}
    ob_segs: list = []
    BCELL = 16.0   # strictly larger than TOL=1.5, so +/-1 bucket covers all within-TOL hits identically
    SPAN = 256.0
    stats = {"dangling_ends": 0, "unattached_pins": 0}
    for k, w in enumerate(sch.wires):
        wk = ("w", k)
        uf.find(wk)
        for a, b in zip(w.pts, w.pts[1:]):
            segs.append((wk, a, b))
            if abs(a[1] - b[1]) <= TOL:
                by_idx = int(a[1] // BCELL)
                sx0, sx1 = int((min(a[0], b[0]) - TOL) // SPAN), int((max(a[0], b[0]) + TOL) // SPAN)
                for sx in range(sx0, sx1 + 1):
                    h_segs.setdefault((sx, by_idx), []).append((wk, a, b))
            elif abs(a[0] - b[0]) <= TOL:
                bx_idx = int(a[0] // BCELL)
                sy0, sy1 = int((min(a[1], b[1]) - TOL) // SPAN), int((max(a[1], b[1]) + TOL) // SPAN)
                for sy in range(sy0, sy1 + 1):
                    v_segs.setdefault((bx_idx, sy), []).append((wk, a, b))
            else:
                ob_segs.append((wk, a, b))

    def _cand_segs(p):
        gx, gy = int(p[0] // BCELL), int(p[1] // BCELL)
        sx, sy = int(p[0] // SPAN), int(p[1] // SPAN)
        for dy in (-1, 0, 1):
            for s in h_segs.get((sx, gy + dy), ()):
                yield s
        for dx in (-1, 0, 1):
            for s in v_segs.get((gx + dx, sy), ()):
                yield s
        for s in ob_segs:
            yield s

    all_pts = pins + dots
    pt_grid: dict[tuple[int, int], list] = {}
    for key, p in all_pts:
        pt_grid.setdefault((int(p[0] // BCELL), int(p[1] // BCELL)), []).append((key, p))

    # pins / dots touching wires
    for key, p in all_pts:
        for wk, a, b in _cand_segs(p):
            if _on_segment(p, a, b):
                uf.union(key, wk)
    # wire ends touching other wires (T-junctions) or coincident ends
    ends = []
    for k, w in enumerate(sch.wires):
        ends.append((("w", k), w.pts[0]))
        ends.append((("w", k), w.pts[-1]))
    for wk, p in ends:
        touched = False
        for wk2, a, b in _cand_segs(p):
            if wk2 != wk and _on_segment(p, a, b):
                uf.union(wk, wk2)
                touched = True
        if not touched:
            gx, gy = int(p[0] // BCELL), int(p[1] // BCELL)
            near_any = any(
                _near(p, q)
                for dx in (-1, 0, 1)
                for dy in (-1, 0, 1)
                for _, q in pt_grid.get((gx + dx, gy + dy), ())
            )
            if not near_any:
                stats["dangling_ends"] += 1
    # coincident pins (symbols abutting pin-to-pin)
    pin_grid: dict[tuple[int, int], list] = {}
    for idx_p, (pkey, pxy) in enumerate(pins):
        gx, gy = int(pxy[0] // BCELL), int(pxy[1] // BCELL)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for prev_key, prev_xy in pin_grid.get((gx + dx, gy + dy), ()):
                    if _near(pxy, prev_xy):
                        uf.union(prev_key, pkey)
        pin_grid.setdefault((gx, gy), []).append((pkey, pxy))

    # rail bookkeeping for implied bulks (3-terminal MOS): a net is a ground (supply) rail if a ground (supply)
    # symbol is drawn on it -- this covers rails declared by role, e.g. an LDO's VIN -- or if its name says so
    from .netlist import is_ground_by_name, is_supply_by_name
    gnd_roots, vdd_roots = set(), set()
    for key in list(uf.p):
        if key == ("rail", "gnd:") or (key[0] == "net" and is_ground_by_name(key[1])):
            gnd_roots.add(uf.find(key))
        elif key[0] == "net" and is_supply_by_name(key[1]):
            vdd_roots.add(uf.find(key))
    gnd_roots |= {uf.find(k) for k in rail_keys["gnd"]}
    vdd_roots |= {uf.find(k) for k in rail_keys["vdd"]} - gnd_roots
    gnd_roots = sorted(gnd_roots, key=str)
    vdd_roots = sorted(vdd_roots, key=str)

    # name components (pre-index members by root in O(|U|) instead of O(|U|^2))
    members_by_root: dict = {}
    all_label_names = set()
    for m in list(uf.p):
        members_by_root.setdefault(uf.find(m), []).append(m)
        if isinstance(m, tuple) and m and m[0] == "net":
            all_label_names.add(m[1])
    names = {}
    used_names = set(all_label_names)
    counter = [0]

    def comp_name(root):
        if root in names:
            return names[root]
        members = members_by_root.get(root, ())
        labs = sorted({m[1] for m in members if isinstance(m, tuple) and m and m[0] == "net"})
        unnamed_gnd = any(m == ("rail", "gnd:") for m in members)
        if unnamed_gnd and not labs:
            nm = "0"
        elif labs:
            nm = labs[0]
            if len(labs) > 1:
                stats["label_conflicts"] = stats.get("label_conflicts", 0) + 1
        else:   # synthetic names must never collide with a real (label) name
            while True:
                counter[0] += 1
                nm = f"_u{counter[0]}"
                if nm not in used_names:
                    break
        names[root] = nm
        used_names.add(nm)
        return nm

    devices = []
    for inst in sch.insts.values():
        if inst.role != "device":      # rails/labels/ports/helpers carry no device
            continue
        sname = inst.sym.name
        if sname.startswith(("sub_", "blk_")):
            kind = "subckt"
            model = sname.split("_")[1]
            label = inst.label or inst.id
            devname, model = (label.split(":", 1) + [model])[:2] if ":" in label else (label, model)
        else:
            kind = SYM_KIND.get(sname)
            if kind is None:
                continue
            devname, model = (inst.label or inst.dev or inst.id), ""
        pins_d = {}
        for role in inst.sym.pins:
            root = uf.find(("pin", inst.id, role))
            members = members_by_root.get(root, ())
            if len(members) <= 1:
                stats["unattached_pins"] += 1
            pins_d[role] = comp_name(root)
        if kind in ("nmos", "pmos") and "b" not in pins_d and (
            sname.endswith("_lt3") or devname in (getattr(sch, "meta", None) or {}).get("source_tied_bulk", ())
        ):
            pm_inst = getattr(inst, "pin_map", None) or {}
            src_sym_pin = next((sr for sr, dr in pm_inst.items() if dr == "s"), "s")
            pins_d["b"] = pins_d.get(src_sym_pin, pins_d["s"])  # 3-terminal MOS with bulk tied to true source pin
        if kind in ("nmos", "pmos") and "b" not in pins_d:
            roots = gnd_roots if kind == "nmos" else vdd_roots
            pins_d["b"] = comp_name(roots[0]) if roots else ("0" if kind == "nmos" else "VDD")
        if kind in PIN_ROLES:
            order = PIN_ROLES[kind]
            if not all(r in pins_d for r in order):
                continue
            pins_d = {r: pins_d[r] for r in order}
        devices.append(Device(name=devname, kind=kind, pins=pins_d, model=model, params={"inst": inst.id}))
    return Circuit(name=name, devices=devices), stats
