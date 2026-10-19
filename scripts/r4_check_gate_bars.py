"""Round 4: find port terminals that sit on a gate bar (mentor request, 2026-10-19).

A gate bar is the straight horizontal run a net needs between two of its pins on one row that face each other (the
left pin exits to the right, the right pin exits to the left) with no other device in between, e.g. the shared gate of
a mirrored pair; label nets have no bar and are skipped. A port symbol
placed on that run forces the wire to detour around it (telescopic_ota_with_bias, port d1 between m15 and m12).
For every drawing this reports each such port, and whether the two facing pins are joined by one straight segment.

Reads only the saved .drawio (pin nets from the wire end points), so it needs no solver.

usage: python scripts/r4_check_gate_bars.py FILE_OR_DIR [...] [--glob 'cand_*.drawio'] [--json OUT]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.drawio import read_drawio  # noqa: E402


def _escape(inst, role):
    """Exit direction of a symbol pin (same rule as realize._escape)."""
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


def _straight(wires, net, y, x0, x1):
    """True if the union of the net's horizontal segments on row y covers [x0, x1]."""
    segs = []
    for w in wires:
        if w.net != net:
            continue
        for (ax, ay), (bx, by) in zip(w.pts, w.pts[1:]):
            if ay == by == y:
                segs.append((min(ax, bx), max(ax, bx)))
    segs.sort()
    reach = x0
    for a, b in segs:
        if a > reach:
            break
        reach = max(reach, b)
    return reach >= x1


def check(text: str) -> list:
    sch = read_drawio(text)
    pin_net = {}
    for w in sch.wires:
        for p in w.pts:
            pin_net.setdefault((float(p[0]), float(p[1])), w.net)
    rows = {}                                  # net -> [(x, y, escape, owner)]
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        for role in inst.sym.pins:
            esc = _escape(inst, role)
            if esc not in ("L", "R"):
                continue
            x, y = inst.pin_xy(role)
            net = pin_net.get((float(x), float(y)))
            if net:
                rows.setdefault(net, []).append((float(x), float(y), esc, inst.attrs.get("n2s_name", inst.id)))
    labelled = {i.net for i in sch.insts.values() if i.role == "netlabel" and i.net}
    bodies = [(i.attrs.get("n2s_name", i.id), i.bbox()) for i in sch.insts.values() if i.role == "device"]

    def device_between(y, x0, x1, ends):
        """Another device body on the row between the two pins: no straight bar is possible there."""
        return any(n not in ends and bx0 < x1 and bx1 > x0 and by0 <= y <= by1 for n, (bx0, by0, bx1, by1) in bodies)

    out = []
    for inst in sch.insts.values():
        if inst.role != "port" or not inst.net or inst.net in labelled:   # a label net has no bar to straighten
            continue
        bx0, by0, bx1, by1 = inst.bbox()
        pins = rows.get(inst.net, [])
        for y in sorted({p[1] for p in pins}):
            row = sorted(p for p in pins if p[1] == y)
            for a, b in zip(row, row[1:]):
                if (a[2] == "R" and b[2] == "L" and a[0] < bx0 and bx1 < b[0] and by0 <= y <= by1
                        and not device_between(y, a[0], b[0], (a[3], b[3]))):
                    out.append({"port": inst.net, "row_y": y, "between": [a[3], b[3]], "x": [a[0], b[0]],
                                "straight": _straight(sch.wires, inst.net, y, a[0], b[0])})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--glob", default="*.drawio")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    files = []
    for p in map(Path, a.paths):
        files += sorted(p.rglob(a.glob)) if p.is_dir() else [p]
    res, n_bad = {}, 0
    for f in files:
        hits = check(f.read_text(encoding="utf-8"))
        if hits:
            res[str(f)] = hits
            n_bad += 1
    print(f"{n_bad} of {len(files)} drawings have a port on a gate bar")
    for f, hits in res.items():
        for h in hits:
            print(f"  {f}: port {h['port']} between {h['between'][0]} and {h['between'][1]} "
                  f"(row y={h['row_y']:.0f}; bar straight: {h['straight']})")
    if a.json:
        Path(a.json).write_text(json.dumps({"n_files": len(files), "n_bad": n_bad, "hits": res}, indent=1),
                                encoding="utf-8")


if __name__ == "__main__":
    main()
