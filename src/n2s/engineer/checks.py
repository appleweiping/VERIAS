"""House-rule checks on a SAVED xschem drawing (round 6): the executable side of the house rules.

`review(sch_path, c, facts, plan=None)` reads the .sch (n2s.xs.read) and returns
    {'findings': [{'rule', 'severity', 'where', 'msg'}], 'metrics': {...}, 'score': float}
Severities: 'error' (the drawing is ambiguous or unreadable: overlaps, wires through bodies, collinear overlapping
wires), 'warn' (a house rule is broken), 'info'. `score` is the house cost used to compare versions of one circuit
(lower is better): 10 per error + 2 per warning + crossings + 0.05 per bend + small area/label terms.

Rules (ids match knowledge/house_rules.md):
  R1 supply above / ground below: along every current branch devices nearer the supply are drawn higher
  R2 signal flow: input ports on the left/outer edge, outputs on the right/outer edge; no port terminal inside
  R3 symmetry: each matched pair at one height, mirrored, and pairs of one differential core share one axis
  R4 stacks: a cascode device sits directly above/below the device it cascodes (same column)
  R5 mirrors: devices of a current mirror at one height, gates joined
  R6 labels: clocks/biases may be labels; nets of the forward signal path are wires
  R7 legibility: no overlapping bodies/texts, no text on wires, no wire through a body, few crossings and bends
  R8 compactness: reasonable aspect ratio and no large empty bands
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from ..xs.read import read_sch, text_box, text_items

DEVICE_TYPES = ("nmos", "pmos", "npn", "pnp", "resistor", "capacitor", "inductor", "diode", "vsource", "isource",
                "vcvs", "vccs", "cccs", "ccvs", "primitive", "subcircuit")


def _seg_box_hit(a, b, box, pad=0.0):
    (x1, y1), (x2, y2) = a, b
    bx0, by0, bx1, by1 = box[0] + pad, box[1] + pad, box[2] - pad, box[3] - pad
    if bx0 >= bx1 or by0 >= by1:
        return False
    if abs(y1 - y2) < 1e-9:
        return by0 < y1 < by1 and max(min(x1, x2), bx0) < min(max(x1, x2), bx1)
    if abs(x1 - x2) < 1e-9:
        return bx0 < x1 < bx1 and max(min(y1, y2), by0) < min(max(y1, y2), by1)
    return False


def _box_overlap(a, b, pad=0.0):
    return a[0] + pad < b[2] - pad and b[0] + pad < a[2] - pad and a[1] + pad < b[3] - pad and b[1] + pad < a[3] - pad


def _crossings(wires):
    hs = [w for w in wires if abs(w.y1 - w.y2) < 1e-9 and abs(w.x1 - w.x2) > 1e-9]
    vs = [w for w in wires if abs(w.x1 - w.x2) < 1e-9 and abs(w.y1 - w.y2) > 1e-9]
    out = []
    for h in hs:
        x0, x1 = sorted((h.x1, h.x2))
        for v in vs:
            y0, y1 = sorted((v.y1, v.y2))
            if x0 < v.x1 < x1 and y0 < h.y1 < y1:
                out.append((v.x1, h.y1))
    return out


def _collinear_overlaps(wires):
    out = []
    by_line = defaultdict(list)
    for w in wires:
        if abs(w.y1 - w.y2) < 1e-9:
            by_line[("h", w.y1)].append(tuple(sorted((w.x1, w.x2))))
        elif abs(w.x1 - w.x2) < 1e-9:
            by_line[("v", w.x1)].append(tuple(sorted((w.y1, w.y2))))
    for k, segs in by_line.items():
        segs.sort()
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                if segs[j][0] >= segs[i][1]:
                    break
                ov = min(segs[i][1], segs[j][1]) - segs[j][0]
                if ov > 1e-6:
                    out.append((k, segs[i], segs[j]))
    return out


def _bends(wires):
    """Corners: points where exactly one horizontal and one vertical wire end meet (L turns)."""
    ends = defaultdict(lambda: [0, 0])
    for w in wires:
        hor = abs(w.y1 - w.y2) < 1e-9
        for p in ((w.x1, w.y1), (w.x2, w.y2)):
            ends[p][0 if hor else 1] += 1
    return sum(1 for h, v in ends.values() if h == 1 and v == 1)


def _wire_components(doc):
    """Union-find over wire segments (shared end points, T junctions) and the instance pins lying on them; returns a
    function point -> component id (a point on no wire is its own component)."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    segs = [((w.x1, w.y1), (w.x2, w.y2)) for w in doc.wires]
    pts = {p for s_ in segs for p in s_}
    for i in doc.insts:
        pts |= set(i.pins().values())
    for k, (a, b) in enumerate(segs):
        union(("w", k), a)
        union(("w", k), b)
        for p in pts:
            if p != a and p != b and _on_seg(p, a, b):
                union(("w", k), p)
    return lambda p: find(p)


def _on_seg(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if abs(ax - bx) < 1e-9:
        return abs(px - ax) < 1e-9 and min(ay, by) <= py <= max(ay, by)
    if abs(ay - by) < 1e-9:
        return abs(py - ay) < 1e-9 and min(ax, bx) <= px <= max(ax, bx)
    return False


def review(sch_path, c, facts: dict, plan=None) -> dict:
    doc = read_sch(sch_path)
    from .evaluate import drawn_names
    devnames = {d.name.lower(): d for d in c.devices}
    insts = doc.insts
    spelled = drawn_names(c)                            # 'M.xi11.Mxm0' / 'Mxm44_1_' as written -> IR names
    dev_i = {spelled.get(i.name.lower(), i.name.lower()): i for i in insts
             if spelled.get(i.name.lower(), i.name.lower()) in devnames and i.type in DEVICE_TYPES}
    F = []

    def add(rule, sev, where, msg):
        F.append({"rule": rule, "severity": sev, "where": sorted(set(where)) if where else [], "msg": msg})

    # ---------------------------------------------------------------- geometry basics
    body = {}
    for n, i in dev_i.items():
        x0, y0, x1, y1 = i.bbox()
        body[n] = (x0, y0, x1, y1)
    centers = {n: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for n, b in body.items()}
    # R7: overlapping bodies
    names = sorted(body)
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            if _box_overlap(body[names[a]], body[names[b]], pad=3):
                add("R7", "error", [names[a], names[b]], f"device symbols {names[a]} and {names[b]} overlap")
    # R7: wire through a device body (a wire crossing the body interior, not ending on the device's pin)
    for w in doc.wires:
        for n, bx in body.items():
            if _seg_box_hit((w.x1, w.y1), (w.x2, w.y2), bx, pad=4):
                add("R7", "error", [n], f"a wire ({w.x1:g},{w.y1:g})-({w.x2:g},{w.y2:g}) runs through the body of {n}")
    # R7: collinear overlapping wires (ambiguous connectivity)
    for k, s1, s2 in _collinear_overlaps(doc.wires):
        add("R7", "error", [], f"two wires overlap on the same line ({k[0]} at {k[1]:g}: {s1} and {s2})")
    # R7: texts
    texts = []
    for i in insts:
        for lines, x, y, al, size, pr in text_items(i):
            texts.append((i.name, text_box(lines, x, y, al, size), " ".join(l for l in lines if l.strip())))
    for k in range(len(texts)):
        for m in range(k + 1, len(texts)):
            (na, ba, ta), (nb, bb, tb) = texts[k], texts[m]
            if na != nb and _box_overlap(ba, bb, pad=1):
                add("R7", "warn", [na, nb], f"text '{ta[:30]}' of {na} overlaps text '{tb[:30]}' of {nb}")
    for nm, bx, tx in texts:
        hits = [w for w in doc.wires if _seg_box_hit((w.x1, w.y1), (w.x2, w.y2), bx, pad=1.5)]
        if hits:
            add("R7", "warn", [nm], f"text '{tx[:30]}' of {nm} lies on {len(hits)} wire(s)")
        for n, b in body.items():
            if n != nm.lower() and _box_overlap(bx, b, pad=2):
                add("R7", "warn", [nm, n], f"text '{tx[:30]}' of {nm} overlaps the symbol of {n}")
    X = _crossings(doc.wires)
    if X:
        add("R7", "info", [], f"{len(X)} wire crossing(s) at " + ", ".join(f"({x:g},{y:g})" for x, y in X[:6]))

    # ---------------------------------------------------------------- R1 current branches top -> bottom
    bad_r1 = set()
    for br in facts.get("current_branches", [])[:40]:
        ys = [centers[d.lower()][1] for d in br["devices"] if d.lower() in centers]
        for a, b in zip(ys, ys[1:]):
            if b < a - 1:
                bad_r1.add(tuple(br["devices"]))
                break
    for br in sorted(bad_r1)[:6]:
        add("R1", "warn", list(br), "current branch not drawn top (supply) to bottom (ground): " + " -> ".join(br))

    # ---------------------------------------------------------------- R2 ports on the outer edge, flow L -> R
    port_i = [i for i in insts if i.type in ("ipin", "opin", "iopin") and i.props.get("lab")]
    rails = set(facts.get("supply", [])) | set(facts.get("ground", []))
    if body:
        xs0 = min(b[0] for b in body.values())
        xs1 = max(b[2] for b in body.values())
        ys0 = min(b[1] for b in body.values())
        ys1 = max(b[3] for b in body.values())
        gate_only = {}
        for d in c.devices:
            for r, n in d.pins.items():
                g = (d.kind in ("nmos", "pmos") and r == "g") or (d.kind in ("npn", "pnp") and r == "b")
                gate_only[n] = gate_only.get(n, True) and g
        for p in port_i:
            net = p.props["lab"]
            if net in rails or gate_only.get(net):      # bias / clock nets that only drive gates may sit at their bar
                continue
            px, py = p.x, p.y
            inside = xs0 + 20 < px < xs1 - 20 and ys0 + 20 < py < ys1 - 20
            if inside:
                add("R2", "warn", [net], f"port {net} terminal sits inside the drawing at ({px:g},{py:g}); "
                    "ports belong on the outer edge (inputs left, outputs right; bias/clock may enter from the side)")
    roles = (facts.get("hints") or {}).get("port_roles_by_name", {})
    pdir = dict(roles)
    if plan is not None:
        pdir.update({k: {"in": "in", "out": "out"}.get(v, v) for k, v in getattr(plan, "port_dirs", {}).items()})
    pin = {p.props["lab"]: p.x for p in port_i}
    ins = [pin[n] for n, r in pdir.items() if r == "in" and n in pin]
    outs = [pin[n] for n, r in pdir.items() if r == "out" and n in pin]
    if ins and outs and len(ins) == 1 and len(outs) == 1 and ins[0] > outs[0]:
        add("R2", "warn", [], "the input port is right of the output port: signal should flow left to right")

    # ---------------------------------------------------------------- R3 symmetry
    pairs = []
    hints = facts.get("hints") or {}
    for p in hints.get("symmetric_pairs", []) + [x[:2] for x in hints.get("differential_pairs", [])] + \
            hints.get("cross_coupled", []):
        pairs.append(tuple(sorted(x.lower() for x in p[:2])))
    if plan is not None:
        pairs += [tuple(sorted(x.lower() for x in p)) for p in plan.pairs]
    pairs = sorted(set(p for p in pairs if p[0] in dev_i and p[1] in dev_i and p[0] != p[1]))
    axes = []
    for a, b in pairs:
        ia, ib = dev_i[a], dev_i[b]
        ca, cb = centers[a], centers[b]
        if abs(ca[1] - cb[1]) > 1:
            add("R3", "warn", [a, b], f"matched pair {a}/{b} not at the same height (dy={cb[1] - ca[1]:g})")
            continue
        if ia.flip == ib.flip and dev_i[a].type in ("nmos", "pmos", "npn", "pnp"):
            add("R3", "warn", [a, b], f"matched pair {a}/{b} not drawn as mirror images (both face the same way)")
        axes.append(((ca[0] + cb[0]) / 2, a, b))
    if len(axes) >= 2:
        # pairs that share nets belong to one core: their axes should coincide
        nets_of = {d.name.lower(): set(d.pins.values()) - rails for d in c.devices}
        for k in range(len(axes)):
            for m in range(k + 1, len(axes)):
                xa, a1, a2 = axes[k]
                xb, b1, b2 = axes[m]
                linked = (nets_of.get(a1, set()) | nets_of.get(a2, set())) & (nets_of.get(b1, set()) | nets_of.get(b2, set()))
                if linked and abs(xa - xb) > 5:
                    add("R3", "warn", [a1, a2, b1, b2], f"pairs {a1}/{a2} and {b1}/{b2} share nets but their symmetry "
                        f"axes differ (x={xa:g} vs {xb:g}): one differential core should have one axis")

    # ---------------------------------------------------------------- R4 cascode stacks
    def chan_x(n):
        pins = dev_i[n].pins()
        for r in ("d", "s", "c", "e", "p", "n"):
            if r in pins:
                return pins[r][0]
        return centers[n][0]
    for lo, up in hints.get("cascodes(lower,upper)", []):
        lo, up = lo.lower(), up.lower()
        if lo in body and up in body:
            dx = abs(chan_x(lo) - chan_x(up))
            if dx > 25:
                add("R4", "warn", [lo, up], f"cascode {up} is not drawn directly above/below {lo} (dx={dx:g})")
    # ---------------------------------------------------------------- R5 mirrors
    for m in hints.get("current_mirrors", []):
        ds = [d.lower() for d in m["devices"] if d.lower() in centers]
        ys = {round(centers[d][1]) for d in ds}
        if len(ds) >= 2 and len(ys) > 1:
            add("R5", "warn", ds, f"current mirror {', '.join(ds)} not at one height")
    # ---------------------------------------------------------------- R6 labels on the forward path
    comp = _wire_components(doc)
    lab_pts = defaultdict(list)
    for i in insts:
        if i.type == "label" and i.props.get("lab") and i.sym.startswith("n2s_lab"):
            pt = next(iter(i.pins().values()), (i.x, i.y))
            lab_pts[i.props["lab"]].append(comp(pt))
    # a net is CONNECTED BY LABELS when its labels sit on two or more separate wire components; labels that all hang
    # on one wired component only name the node (junction / node-name tags) and are not counted
    lab_nets = {n: len(cs) for n, cs in lab_pts.items() if len(set(cs)) >= 2}
    drive = facts.get("drives_gates_of", {})
    fwd_nets = set()
    by = {d.name: d for d in c.devices}
    for a, tgts in drive.items():
        d = by.get(a)
        if d is None:
            continue
        for r in ("d", "c"):
            n = d.pins.get(r)
            if n and n not in rails and any(by[t].pins.get("g") == n or by[t].pins.get("b") == n for t in tgts if t in by):
                fwd_nets.add(n)
    clkish = {n for n, r in roles.items() if r in ("clk", "bias")}
    for n, k in lab_nets.items():
        if n in fwd_nets and n not in clkish:
            add("R6", "warn", [n], f"forward signal net {n} is drawn with {k} name label(s); draw it as a wire")

    # ---------------------------------------------------------------- R8 compactness and metrics
    allx, ally = [], []
    for w in doc.wires:
        allx += [w.x1, w.x2]
        ally += [w.y1, w.y2]
    for b in body.values():
        allx += [b[0], b[2]]
        ally += [b[1], b[3]]
    W = (max(allx) - min(allx)) if allx else 0
    H = (max(ally) - min(ally)) if ally else 0
    aspect = (max(W, H) / max(1.0, min(W, H))) if W and H else 1.0
    if aspect > 3.2:
        add("R8", "info", [], f"drawing aspect ratio {aspect:.1f}:1 is unusually elongated")
    area_per_dev = (W * H) / max(1, len(body))
    if area_per_dev > 60000:
        add("R8", "info", [], f"sparse drawing: {area_per_dev / 1000:.0f}k units^2 per device")
    wl = sum(abs(w.x2 - w.x1) + abs(w.y2 - w.y1) for w in doc.wires)
    bends = _bends(doc.wires)
    n_err = sum(f["severity"] == "error" for f in F)
    n_warn = sum(f["severity"] == "warn" for f in F)
    metrics = {"n_devices": len(body), "errors": n_err, "warnings": n_warn, "crossings": len(X), "bends": bends,
               "wirelength": round(wl), "width": round(W), "height": round(H), "aspect": round(aspect, 2),
               "labels": sum(lab_nets.values()), "label_nets": sorted(lab_nets), "wires": len(doc.wires),
               "by_rule": {r: sum(f["rule"] == r and f["severity"] != "info" for f in F)
                           for r in ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8")}}
    score = 10 * n_err + 2 * n_warn + len(X) + 0.05 * bends + 0.3 * sum(lab_nets.values()) + \
        1e-6 * W * H / max(1, len(body))
    metrics["score"] = round(score, 3)
    return {"findings": F, "metrics": metrics, "score": round(score, 3)}


def findings_text(rep: dict, limit: int = 40) -> str:
    F = sorted(rep["findings"], key=lambda f: ({"error": 0, "warn": 1, "info": 2}[f["severity"]], f["rule"]))
    m = rep["metrics"]
    L = [f"house-rule score {rep['score']} (lower is better): {m['errors']} errors, {m['warnings']} warnings, "
         f"{m['crossings']} crossings, {m['bends']} bends, {m['labels']} net labels, size {m['width']}x{m['height']}"]
    for f in F[:limit]:
        L.append(f"- [{f['severity']}] {f['rule']}: {f['msg']}")
    if len(F) > limit:
        L.append(f"- ... {len(F) - limit} more")
    return "\n".join(L)


__all__ = ["review", "findings_text"]
