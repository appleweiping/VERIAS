"""Round 7 (NSX generality test), step 5: reference annotation of a designer's xschem drawing (layout ground truth).

The designer's .sch is read with the frozen reference reader exactly as `n2s.datasets.nsx_reference` does
(`n2s.eda.xschem_read.read_sch` with the item's own symbol directories first, then the pinned PDK / xschem libraries;
`accept_reference` against xschem's own simulation-mode netlist: two-way validation, pin-coordinate match,
`wired_pin_share` >= 0.5; designer-mirrored pairs from pin geometry with `mirror_pairs_from_pins`). The result is
written in the ALIGN-Ref annotation schema of data/align_pairs/annotations/*.json, restricted to the fields that
scripts/r5_layout_fidelity.py (n2s.designer_fidelity.load_reference / score) reads:

  devices[]        netlist_name (C-raw name of the generation input), netlist_kind, center (centre of the symbol's
                   bounding box, the same rule the metric applies to generated drawings), gate_side (side of the
                   gate pin), source_toward (direction drain -> source); designer_name kept for traceability
  ports[]          net (framework net name), anchor (centre of the ipin/opin/iopin symbol, as for generated port
                   glyphs), drawn_as "pin_stub" for signal ports; SUPPLY / GROUND ports (a rail net or a port the
                   front end types supply / ground) are written as drawn_as "supply_pin_stub", which the metric does
                   not score: the ALIGN annotations keep supply pins out of the port-side term ("Supply pin: kept
                   out of the port-side term (rail in 'rails')", 108 of their 112 rail ports), and our drawings show
                   rails as rail symbols, never as port pins, so a scored rail port would be a miss by construction.
                   side = the side DF itself computes (n2s.designer_fidelity.port_sides with the net membership of
                   the C-raw deck); it is stored for the reader only, the metric recomputes it.
  rails[]          nets typed as rails by the framework (name rules) plus nets drawn with vdd/gnd symbols
  net_presentation nets whose pins lie on >= 2 wire islands joined only by equal-name labels / ports:
                   "label_only" (no wire at all) or "split_wire_and_labels"; others "wire" / "wire_and_label"
  symmetry[]       designer-mirrored pairs from pin geometry (frozen `mirror_pairs_from_pins`, vertical axis), plus
                   pairs mirrored about a horizontal axis by the same rule on transposed coordinates (flagged)
Rows / columns are not stored: the metric derives them from the centres. Groups are not used by DF (secondary
terms only) and are left empty.

What DF (scripts/r5_layout_fidelity.py -> n2s.designer_fidelity.score) actually uses for a generated drawing:
devices[].netlist_name + center (tau_x_inv, tau_y, ari_row, ari_col), symmetry[].pairs + axis (pair_recall),
ports[] with drawn_as "pin_stub" (port_side, with the deck's net membership), net_presentation + rails (label_f1).
devices[].gate_side / source_toward are loaded but NOT used when the scored drawing has pin geometry (every generated
drawing): they only enter the pin-less mirror test of annotation-vs-annotation comparisons. They are scored here as a
separate, explicitly reported orientation agreement (scripts/r7_nsx/layout_fidelity.py), not inside DF.

Coordinates are xschem schematic units (y grows downward, like draw.io and the ALIGN images); DF normalises each
drawing by its own device pitch. Names: designer instance names -> C-raw names through <inputs>/<id>.rename.json
(`dev`, inverted), designer nets -> framework nets through its `net` map (the strict front end folds case and maps
`gnd` to node 0). Evaluation data only: the generator never reads these files.

`--check` also writes <nsx>/annotations/<id>.check.png: the reader's own geometry (wires, symbol boxes, pins) with the
annotation drawn on it (C-raw / designer names, gate side, drain->source arrow, ports, label nets, mirror axes),
to be compared with the xschem rendering <nsx>/designer/<id>.png.

usage: python scripts/r7_nsx/annotate_from_sch.py --ids c_x,c_y [--nsx /tmp/claude-0/r7/nsx] [--check]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT / "src", ROOT, HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import r7common as R  # noqa: E402

XSCHEM_LIB = os.environ.get("N2S_XSCHEM_LIBRARY", "/root/eda/envs/eda/share/xschem/xschem_library")
MOS = ("nmos", "pmos")


def _side(dx, dy):
    if abs(dx) >= abs(dy):
        return "left" if dx < 0 else "right"
    return "top" if dy < 0 else "bottom"


def _dir(dx, dy):
    if abs(dy) >= abs(dx):
        return "down" if dy > 0 else "up"
    return "right" if dx > 0 else "left"


def _unmapped(dn: str) -> str:
    """Name of a designer device without a C-raw counterpart: a '?' PREFIX, so the metric's rstrip('?') can never
    turn it into a real C-raw name (a '?' suffix would: 'M3?' -> 'm3', which may be another device)."""
    return "?" + dn


def metric_port_sides(ann: dict, deck) -> list:
    """The side DF computes for each port anchor: n2s.designer_fidelity.port_sides with the deck's net membership
    (left / right of all devices of its net, else above / below them, else interior; tolerance 0.1 pitch)."""
    from n2s.designer_fidelity import Layout, net_devices_from_netlist, port_sides
    centers = {d["netlist_name"].lower(): tuple(d["center"]) for d in ann["devices"]}
    nd = net_devices_from_netlist(deck, set(centers))
    out = []
    for p in ann["ports"]:
        net = p["net"].lower()
        s = port_sides(Layout(centers=centers, ports={net: [tuple(p["anchor"])]}), nd).get(net) or set()
        out.append(next(iter(s)) if len(s) == 1 else None)
    return out


def _on_segment(p, a, b, eps=1e-6) -> bool:
    (px, py), (ax, ay), (bx, by) = p, a, b
    if (min(ax, bx) - eps <= px <= max(ax, bx) + eps) and (min(ay, by) - eps <= py <= max(ay, by) + eps):
        return abs((bx - ax) * (py - ay) - (by - ay) * (px - ax)) <= eps * max(1.0, math.hypot(bx - ax, by - ay))
    return False


class _UF:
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
            self.p[max(ra, rb)] = min(ra, rb)


def net_islands(sch) -> dict:
    """{designer net: {'islands': n islands holding a device pin or port, 'wires': n wire segments,
    'labels': n name labels}} from geometry alone (no merging by equal label names)."""
    xs = sch.meta["xschem"]
    uf = _UF()
    segs = []
    for k, w in enumerate(sch.wires):
        for a, b in zip(w.pts, w.pts[1:]):
            segs.append((len(segs), tuple(a), tuple(b), w.net))
    for i, a, b, _ in segs:
        uf.find(("w", i))
    for i, a, b, _ in segs:
        for j, c, d, _ in segs:
            if i != j and (_on_segment(a, c, d) or _on_segment(b, c, d)):
                uf.union(("w", i), ("w", j))
    points = []          # (node, xy, net, kind)
    dev_pins = {}
    for dn, info in xs["devices"].items():
        inst = sch.insts.get(info["inst"])
        if inst is None:
            continue
        for role in inst.sym.pins:
            net = (info.get("pins") or {}).get(role)
            node = ("p", dn, role)
            points.append((node, tuple(float(v) for v in inst.pin_xy(role)), net, "device"))
            dev_pins[node] = net
    for iid, inst in sch.insts.items():
        if inst.role in ("port", "netlabel", "gnd", "vdd"):
            for r in inst.sym.pins:
                points.append((("l", iid, r), tuple(float(v) for v in inst.pin_xy(r)), inst.net,
                               "port" if inst.role == "port" else "label"))
    by_xy = {}
    for node, xy, net, kind in points:
        uf.find(node)
        by_xy.setdefault((round(xy[0], 3), round(xy[1], 3)), []).append(node)
        for i, a, b, _ in segs:
            if _on_segment(xy, a, b):
                uf.union(node, ("w", i))
    for nodes in by_xy.values():
        for n1, n2 in zip(nodes, nodes[1:]):
            uf.union(n1, n2)
    out = {}
    island_net = {}
    for node, xy, net, kind in points:
        if net is None:
            continue
        r = uf.find(node)
        d = out.setdefault(net, {"islands": set(), "labels": 0, "wires": 0, "ports": 0})
        if kind in ("device", "port"):
            d["islands"].add(r)
        if kind == "label":
            d["labels"] += 1
        if kind == "port":
            d["ports"] += 1
        island_net[r] = net
    for i, a, b, net in segs:
        if net in out:
            out[net]["wires"] += 1
    return {n: {"islands": len(v["islands"]), "labels": v["labels"], "wires": v["wires"], "ports": v["ports"]}
            for n, v in out.items()}


def transposed_pairs(pins: dict, kinds: dict) -> set:
    """Pairs mirrored about a horizontal axis: the frozen vertical-axis rule on transposed pin coordinates."""
    from n2s.wpi.designer_metrics import mirror_pairs_from_pins
    tp = {d: {r: (xy[1], xy[0]) for r, xy in p.items()} for d, p in pins.items()}
    return mirror_pairs_from_pins(tp, kinds)


def annotate(cid: str, nsx: Path) -> dict:
    from n2s.designer_metrics import device_kinds, mirror_pairs_from_pins, pin_coords
    from n2s.eda.xschem_read import accept_reference, default_sym_dirs, read_sch
    ren = R.load_json(nsx / "inputs" / f"{cid}.rename.json")
    craw_of = {}
    for craw, dn in ren["dev"].items():
        craw_of.setdefault(dn, craw)
    # round 7 (hierarchical cells): a sub-cell instance the designer draws as one symbol ('x1') stands for the C-raw
    # devices flattened under it ('x1/M5_'); it is named by their common C-raw instance path, which the metric
    # (n2s.designer_fidelity: ref.subckts, net_devices_from_netlist) maps every flattened child to
    sub_of = {}
    for craw, dn in ren["dev"].items():
        if "/" in dn and "/" in craw:
            sub_of.setdefault(dn.split("/", 1)[0], set()).add(craw.split("/", 1)[0])

    def ref_name(dn):
        """C-raw name of a designer symbol: its device (the rename map holds the netlist spelling, which xschem may
        prefix with X: .sch instance X0 -> netlist XX0), or the instance path of the sub-cell it draws."""
        subs = sub_of.get(dn) or set()
        return (craw_of.get(dn) or craw_of.get("X" + dn) or craw_of.get("x" + dn)
                or (next(iter(subs)) if len(subs) == 1 else None))
    netmap = ren["net"]
    dirs = list(ren["sym_dirs"]) + default_sym_dirs(str(nsx / "pdk"), XSCHEM_LIB)
    sch = read_sch(ren["sch"], dirs)
    spice = Path(ren["sim_netlist"]).read_text(encoding="utf-8", errors="replace")
    acc = accept_reference(sch, spice, ren["pdk"])
    xs = sch.meta["xschem"]
    reader_to_xschem = dict(acc.get("net_map") or {})     # reader net (#net<k> / label) -> xschem netlist net

    def fnet(rnet):
        x = reader_to_xschem.get(rnet, rnet)
        return netmap.get(x, x)
    pins = pin_coords(sch)
    kinds = device_kinds(sch)
    for dn, info in xs["devices"].items():
        kinds[dn] = info["kind"]
    vpairs = mirror_pairs_from_pins(pins, kinds)
    hpairs = transposed_pairs(pins, kinds) - vpairs
    devices, unmapped = [], []
    cent = {}
    for dn, info in sorted(xs["devices"].items()):
        inst = sch.insts[info["inst"]]
        x0, y0, x1, y1 = inst.bbox()
        c = ((x0 + x1) / 2, (y0 + y1) / 2)
        cent[dn] = c
        p = pins.get(dn, {})
        rec = {"designer_name": dn, "netlist_name": ref_name(dn) if info["kind"] != "subckt" else craw_of.get(dn),
               "netlist_kind": info["kind"],
               "center": [round(c[0], 3), round(c[1], 3)], "bbox": [x0, y0, x1, y1],
               "xschem_symbol": info["sym"], "rot_flip": [inst.attrs.get("rot"), inst.attrs.get("flip")]}
        if info["kind"] in MOS and "g" in p:
            rec["gate_side"] = _side(p["g"][0] - c[0], p["g"][1] - c[1])
        if info["kind"] in MOS and "s" in p and "d" in p:
            rec["source_toward"] = _dir(p["s"][0] - p["d"][0], p["s"][1] - p["d"][1])
        if rec["netlist_name"] is None and info["kind"] == "subckt" and ref_name(dn):
            rec["netlist_name"] = ref_name(dn)
            rec["netlist_devices"] = sorted(c for c, x in ren["dev"].items() if "/" in x and x.split("/", 1)[0] == dn)
        if rec["netlist_name"] is None:
            unmapped.append(dn)
            rec["netlist_name"] = _unmapped(dn)
        devices.append(rec)
    ports = []
    rail_nets = set(ren.get("rails_seen_by_framework") or {})
    port_role = {p["name"]: p.get("role") for p in ren.get("ports") or []}
    drawn_rails = {}
    for iid, inst in sorted(sch.insts.items()):
        if inst.role == "port" and inst.net:
            x0, y0, x1, y1 = inst.bbox()
            a = ((x0 + x1) / 2, (y0 + y1) / 2)
            supply = fnet(inst.net) in rail_nets or port_role.get(inst.net) in ("supply", "ground")
            rec = {"net": fnet(inst.net), "designer_net": inst.net, "anchor": [a[0], a[1]], "side": None,
                   "drawn_as": "supply_pin_stub" if supply else "pin_stub", "declared_port": True,
                   "xschem_symbol": inst.attrs.get("xschem_sym")}
            if supply:
                rec["note"] = ("supply / ground pin: kept out of the port-side term, as in the ALIGN annotations "
                               "(our drawings show rails as rail symbols, not as port pins)")
            ports.append(rec)
        elif inst.role in ("gnd", "vdd") and inst.net:
            drawn_rails.setdefault(fnet(inst.net), inst.role)
    rails = [{"net": n, "kind": (ren.get("rails_seen_by_framework") or {}).get(n), "drawn_as":
              ("rail_symbol" if n in drawn_rails else "named_net")} for n in sorted(rail_nets | set(drawn_rails))]
    isl = net_islands(sch)
    pres = []
    for dnet, v in sorted(isl.items()):
        if v["islands"] >= 2:
            style = "label_only" if v["wires"] == 0 else "split_wire_and_labels"
        else:
            style = "wire_and_label" if v["labels"] else "wire"
        pres.append({"net": fnet(dnet), "designer_net": dnet, "style": style, **v})
    sym = []
    for pairs, axis, src in ((vpairs, "vertical", "pin geometry (n2s mirror_pairs_from_pins, frozen)"),
                             (hpairs, "horizontal", "pin geometry, transposed (same rule about a horizontal axis)")):
        groups = {}
        for pr in sorted(sorted(p) for p in pairs):
            a, b = pr
            k = 0 if axis == "vertical" else 1
            coord = round((cent[a][k] + cent[b][k]) / 2, 1)
            groups.setdefault(coord, []).append([ref_name(a) or _unmapped(a), ref_name(b) or _unmapped(b)])
        for coord, prs in sorted(groups.items()):
            sym.append({"axis": axis, "coord": coord, "pairs": prs, "source": src})
    ann = {"circuit": cid, "image": str(nsx / "designer" / f"{cid}.png"), "netlist": ren["deck"],
           "image_px": None, "coordinate_convention": "xschem schematic units, y grows downward",
           "devices": devices, "abstract_symbols": [], "ports": ports, "rails": rails, "net_presentation": pres,
           "symmetry": sym, "groups": [],
           "reference_acceptance": {k: acc.get(k) for k in ("accepted", "two_way", "pin_match", "wired_pin_share",
                                                             "n_devices", "issues", "dangling_pins")},
           "unmapped_designer_devices": unmapped,
           "provenance": {"sch": ren["sch"], "repo": ren["repo"], "sha": ren["sha"], "path": ren["path"],
                          "license": ren.get("license"), "reader": "n2s.eda.xschem_read (frozen) via "
                          "scripts/r7_nsx/annotate_from_sch.py", "sym_dirs": dirs,
                          "designer_to_craw": craw_of, "designer_net_to_framework": netmap,
                          "reader_net_to_xschem": reader_to_xschem},
           "conventions": {"port_side_scored": "drawn_as == pin_stub only (signal ports); supply / ground ports are "
                                               "supply_pin_stub, kept out of the port-side term (ALIGN convention)",
                           "side": "as DF computes it (port_sides with the deck's net membership); informational",
                           "orientation": "gate_side / source_toward are not DF terms; scripts/r7_nsx/"
                                          "layout_fidelity.py reports them as a separate orientation agreement"}}
    for p, s in zip(ann["ports"], metric_port_sides(ann, ren["deck"])):
        p["side"] = s
    return ann, sch


def check_png(ann: dict, sch, path: Path):
    """Reader geometry + annotation overlay as SVG/PNG (independent of xschem's own renderer)."""
    xs, ys = [], []
    for w in sch.wires:
        for x, y in w.pts:
            xs.append(x)
            ys.append(y)
    for inst in sch.insts.values():
        x0, y0, x1, y1 = inst.bbox()
        xs += [x0, x1]
        ys += [y0, y1]
    pad = 60
    X0, Y0, X1, Y1 = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad
    W, H = X1 - X0, Y1 - Y0
    label_nets = {p["designer_net"] for p in ann["net_presentation"] if p["style"] in ("label_only",
                                                                                       "split_wire_and_labels")}
    el = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0} {Y0} {W} {H}" width="{W}" height="{H}">',
          f'<rect x="{X0}" y="{Y0}" width="{W}" height="{H}" fill="white"/>']
    for w in sch.wires:
        col = "#d08000" if w.net in label_nets else "#3060c0"
        pts = " ".join(f"{x},{y}" for x, y in w.pts)
        el.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"/>')
    for inst in sch.insts.values():
        x0, y0, x1, y1 = inst.bbox()
        if inst.role == "device":
            el.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="#999"/>')
        elif inst.role in ("port", "netlabel", "gnd", "vdd"):
            col = {"port": "#c00000", "netlabel": "#d08000"}.get(inst.role, "#008000")
            for r in inst.sym.pins:
                px, py = inst.pin_xy(r)
                el.append(f'<circle cx="{px}" cy="{py}" r="3" fill="{col}"/>')
            el.append(f'<text x="{x1 + 2}" y="{y0 + 8}" font-size="11" fill="{col}">{inst.net or ""}</text>')
    for d in ann["devices"]:
        cx, cy = d["center"]
        el.append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="black"/>')
        el.append(f'<text x="{cx + 6}" y="{cy - 6}" font-size="12" font-weight="bold">{d["netlist_name"]}'
                  f' ({d["designer_name"]})</text>')
        gs = d.get("gate_side")
        if gs:
            dx, dy = {"left": (-18, 0), "right": (18, 0), "top": (0, -18), "bottom": (0, 18)}[gs]
            el.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + dx}" y2="{cy + dy}" stroke="green" stroke-width="3"/>')
        st = d.get("source_toward")
        if st:
            dx, dy = {"left": (-14, 0), "right": (14, 0), "up": (0, -14), "down": (0, 14)}[st]
            el.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + dx}" y2="{cy + dy}" stroke="purple" stroke-width="2" '
                      f'stroke-dasharray="3,2"/><text x="{cx + dx}" y="{cy + dy + 10}" font-size="9" fill="purple">S</text>')
    for p in ann["ports"]:
        ax, ay = p["anchor"]
        el.append(f'<rect x="{ax - 5}" y="{ay - 5}" width="10" height="10" fill="none" stroke="red" stroke-width="2"/>'
                  f'<text x="{ax + 7}" y="{ay + 14}" font-size="11" fill="red">port {p["net"]} [{p["side"]}'
                  f'{", not scored (supply)" if p["drawn_as"] != "pin_stub" else ""}]</text>')
    for s in ann["symmetry"]:
        if s["axis"] == "vertical":
            el.append(f'<line x1="{s["coord"]}" y1="{Y0}" x2="{s["coord"]}" y2="{Y1}" stroke="magenta" '
                      f'stroke-dasharray="8,6"/>')
        else:
            el.append(f'<line x1="{X0}" y1="{s["coord"]}" x2="{X1}" y2="{s["coord"]}" stroke="magenta" '
                      f'stroke-dasharray="8,6"/>')
        for a, b in s["pairs"]:
            da = next((d for d in ann["devices"] if d["netlist_name"] == a), None)
            db = next((d for d in ann["devices"] if d["netlist_name"] == b), None)
            if da and db:
                el.append(f'<line x1="{da["center"][0]}" y1="{da["center"][1]}" x2="{db["center"][0]}" '
                          f'y2="{db["center"][1]}" stroke="magenta" stroke-width="1"/>')
    acc = ann["reference_acceptance"]
    el.append(f'<text x="{X0 + 5}" y="{Y0 + 16}" font-size="14">{ann["circuit"]}: accepted={acc["accepted"]} '
              f'two_way={acc["two_way"]} pin_match={acc["pin_match"]} wired={acc["wired_pin_share"]:.2f}; '
              f'label nets: {sorted({p["net"] for p in ann["net_presentation"] if p["designer_net"] in label_nets})}'
              f'</text>')
    el.append("</svg>")
    svg = path.with_suffix(".svg")
    svg.write_text("\n".join(el), encoding="utf-8")
    import cairosvg
    cairosvg.svg2png(url=str(svg), write_to=str(path), output_width=1400, background_color="white")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--nsx", default=str(R.NSX))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    ids = R.parse_ids(a.ids)
    R.require_p0(ids)
    nsx = Path(a.nsx)
    out = nsx / "annotations"
    out.mkdir(parents=True, exist_ok=True)
    for cid in ids:
        if not (nsx / "inputs" / f"{cid}.rename.json").exists():
            print(f"{cid}: no generation input (skipped)")
            continue
        ann, sch = annotate(cid, nsx)
        (out / f"{cid}.json").write_text(json.dumps(ann, indent=1) + "\n", encoding="utf-8")
        if a.check:
            check_png(ann, sch, out / f"{cid}.check.png")
        acc = ann["reference_acceptance"]
        lab = sorted({p["net"] for p in ann["net_presentation"] if p["style"] in ("label_only",
                                                                                 "split_wire_and_labels")})
        print(f"{cid}: {len(ann['devices'])} devices ({len(ann['unmapped_designer_devices'])} unmapped), "
              f"{len(ann['ports'])} ports, pairs {[p for s in ann['symmetry'] for p in s['pairs']]}, label nets {lab}; "
              f"reference accepted={acc['accepted']} (two_way={acc['two_way']}, pin_match={acc['pin_match']}, "
              f"wired_pin_share={acc['wired_pin_share']:.2f}) {acc['issues'][:3]}", flush=True)


if __name__ == "__main__":
    main()
