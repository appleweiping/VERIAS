"""Reference-free designer objective (round 4): how well a drawing realizes a designer intent (n2s.intent).

No reference drawing is used; the intent defines what is expected, so each arm is scored against its own intent and
the comparison between arms is made by the reference-based designer fidelity (n2s.designer_fidelity) only.

cost = X                      crossings (as J)
     + Lw_sig                 label symbols on nets the intent does not ask to label (as J's Lw, intent labels free)
     + 2 * pair_miss          intent pairs not drawn as mirror images
     + 2 * axis_excess        extra vertical symmetry axes inside one intent axis group
     + 1 * side_miss          drawn ports not on their intended side
     + 2 * rel_miss           violated group relations (above/below/left_of/right_of)
     + 0.5 * label_wired      intent label nets drawn as wires only
     + 0.05 * B               bends (20 bends = one crossing)
     + 1 * max(0, aspect - 2.5)
The weights are fixed before any round-4 run (a structural violation costs about two crossings) and never tuned.
"""
from __future__ import annotations

from .designer_fidelity import Layout, _mirrored_pair, layout_from_schematic, pitch, port_sides

W = {"X": 1.0, "Lw_sig": 1.0, "pair_miss": 2.0, "axis_excess": 2.0, "side_miss": 1.0, "rel_miss": 2.0,
     "label_wired": 0.5, "B": 0.05, "aspect": 1.0, "ref_miss": 1.0, "face_miss": 0.5, "flow_miss": 1.0}
ASPECT_FREE = 2.5


def _k(s):
    return (s or "").lower()


TEXT_ROLES = ("legend", "alias", "directives", "header", "annot")


def _extent(sch, lay):
    """(width, height) of the drawing for the aspect term. Round 5 (review 2): the extent of the drawn circuit -
    device, port, label and rail symbols and wires, without the text blocks below it. Before, the term used the
    spread of device CENTRES, which is ~0 wide for a single column: flipping one transistor (gate to the other side)
    moved its centre and halved the 'aspect', so the objective preferred flipped gates in stacked drawings."""
    if sch is None:
        xs = [p[0] for p in lay.centers.values()] or [0]
        ys = [p[1] for p in lay.centers.values()] or [0]
        return max(xs) - min(xs) + 1.0, max(ys) - min(ys) + 1.0
    xs, ys = [], []
    for i in sch.insts.values():
        if i.role in TEXT_ROLES or str(i.role).startswith("text"):
            continue
        x0, y0, x1, y1 = i.bbox()
        xs += [x0, x1]
        ys += [y0, y1]
    for w in sch.wires:
        for x, y in w.pts:
            xs.append(x)
            ys.append(y)
    if not xs:
        return 1.0, 1.0
    return max(xs) - min(xs) + 1.0, max(ys) - min(ys) + 1.0


MOS_LIKE = ("nmos", "pmos", "npn", "pnp")


def _composition_centres(lay):
    """Round 7 (R5, flag aspectglyph): device positions that a gate flip does not move - a transistor at its channel
    lead (the mean x of its drain / source or collector / emitter pins: the column line), every other device at its
    centre. A flipped gate moves a transistor's glyph centre by one glyph width, so the centre spread rewarded a flip
    that widens a tall drawing (the adder's MN1, with a wire loop round the drawing)."""
    out = {}
    for d, c in lay.centers.items():
        p = lay.pins.get(d) or {}
        lead = [p[r][0] for r in ("d", "s", "c", "e") if r in p]
        out[d] = (sum(lead) / len(lead), c[1]) if lay.kinds.get(d) in MOS_LIKE and len(lead) >= 2 else c
    return out


def _glyph_extent(sch):
    """Round 7 (R5): (width, height) of the drawn composition - device, port, label and rail glyphs, every transistor
    counted with its glyph on both sides of its channel lead (flip-invariant) - without wires (a wire detour never
    makes a drawing better proportioned) and without the text blocks below it."""
    xs, ys = [], []
    for i in sch.insts.values():
        if i.role in TEXT_ROLES or str(i.role).startswith("text"):
            continue
        x0, y0, x1, y1 = i.bbox()
        if i.role == "device" and str(i.sym.name).lower().startswith(MOS_LIKE):
            lead = x0 if i.flipH else x1            # the glyph hangs left of its lead unless flipped
            x0, x1 = lead - (x1 - x0), lead + (x1 - x0)
        xs += [x0, x1]
        ys += [y0, y1]
    if not xs:
        return 1.0, 1.0
    return max(xs) - min(xs) + 1.0, max(ys) - min(ys) + 1.0


def designer_cost(sch, intent, readability: dict | None = None, c=None) -> dict:
    """Terms and total cost of drawing `sch` (an n2s Schematic read back from the saved file) under `intent`; `c` (the
    circuit) gives net membership for the port-side rule."""
    from .metrics import readability as _readability
    rd = readability or _readability(sch)
    rails = {_k(n) for n in list(intent.supply) + list(intent.ground)}
    lay = layout_from_schematic(sch, rails=rails)
    nd = None
    if c is not None:
        nd = {}
        for d in c.devices:
            for n in d.pins.values():
                nd.setdefault(_k(n), set()).add(_k(d.name))
    return designer_cost_layout(lay, intent, rd, sch, nd)


def designer_cost_layout(lay: Layout, intent, rd: dict, sch=None, net_devices=None, port_labels: bool = False,
                         extent: bool = False, flow: bool = True) -> dict:
    """port_labels (round 5): a port terminal of a net that is also drawn with name labels is one more name symbol
    (the port joins the net by name, as a label does); before round 5 a net drawn as 'one label + one port' was free.
    extent (round 5, review 2): when the device centres form one column or one row, the aspect term uses the drawn
    circuit's extent (`_extent`) instead of the centres' spread (degenerate there: ~0 wide)."""
    rails = {_k(n) for n in list(intent.supply) + list(intent.ground)}
    want_labels = {_k(n) for n in intent.label_nets}
    # round 6: a net joining two drawn blocks by name (intent.split_nets) is meant to carry exactly two names, one per
    # block; drawn as one wire it misses its split, drawn by more labels the extra ones cost as usual
    split = {_k(n) for n in getattr(intent, "split_nets", None) or ()} - want_labels
    # label symbols per net (>= 2 symbols = a net drawn by labels)
    counts = {}
    if sch is not None:
        for i in sch.insts.values():
            if i.role == "netlabel" and i.net:
                counts[_k(i.net)] = counts.get(_k(i.net), 0) + 1
        if port_labels:
            # round 7 (flag biasnames): a split bias net's port terminal is its interface, not an extra name (each of
            # its two wired pieces carries its own label)
            named = {_k(n) for n in getattr(intent, "bias_nets", None) or ()}
            for i in sch.insts.values():
                if i.role == "port" and i.net and counts.get(_k(i.net), 0) >= 1 and _k(i.net) not in named:
                    counts[_k(i.net)] += 1
    det = {"signal_labels": sorted(n for n, k in counts.items() if k >= 2 and n not in rails and n not in want_labels
                                    and n != "0" and not (n in split and k == 2)),
           "wired_label_nets": sorted(n for n in want_labels | split if counts.get(n, 0) < 2), "unmirrored_pairs": [],
           "split_axes": [], "side_violations": [], "relation_violations": []}
    lw_sig = sum(counts[n] - (2 if n in split else 0) for n in det["signal_labels"])
    label_wired = len(det["wired_label_nets"])
    tol = max(5.0, 0.15 * pitch(lay.centers)) if lay.centers else 5.0
    pair_miss, axes = 0, {}
    gof = {_k(d): g for d, g in intent.group_of().items()}
    # round 7 (rf R4): the two local pairs of a commutating quad (intent.quads) have their own axes; they count as
    # extra axes only when they do not mirror each other about the group's main axis (A1 + A2 = 2 A0)
    qloc = {}
    for qi, (p1, p2) in enumerate(getattr(intent, "quads", None) or ()):
        qloc[tuple(sorted(map(_k, p1)))] = (qi, 0)
        qloc[tuple(sorted(map(_k, p2)))] = (qi, 1)
    qax = {}
    for a, b in intent.pairs:
        a, b = _k(a), _k(b)
        if a not in lay.centers or b not in lay.centers:
            continue
        ok, ax = _mirrored_pair(lay, a, b, getattr(intent, "pair_axis", "vertical") or "vertical", tol,
                                ends_free=getattr(intent, "ends_free", False))
        if not ok:
            pair_miss += 1
            det["unmirrored_pairs"].append([a, b])
            continue
        for gi, ag in enumerate(intent.axis_groups):
            ga, gb = gof.get(a), gof.get(b)
            if ga in ag or gb in ag:
                if tuple(sorted((a, b))) in qloc:
                    qi, side = qloc[tuple(sorted((a, b)))]
                    qax.setdefault((gi, qi), [None, None])[side] = ax
                else:
                    axes.setdefault(gi, []).append(ax)
                break
    for (gi, qi), (ax1, ax2) in sorted(qax.items()):
        main = sorted(axes.get(gi, []))
        if ax1 is not None and ax2 is not None and main:
            runs, cur = [], [main[0]]          # the group's main axis: its largest cluster of pair axes
            for u, v in zip(main, main[1:]):
                if v - u > 2 * tol:
                    runs.append(cur)
                    cur = []
                cur.append(v)
            runs.append(cur)
            big = max(runs, key=len)
            if abs(ax1 + ax2 - 2 * sum(big) / len(big)) <= 2 * tol:
                det.setdefault("nested_quads", []).append(qi)
                continue
        axes.setdefault(gi, []).extend(v for v in (ax1, ax2) if v is not None)
    axis_excess = 0
    for gi, vals in axes.items():
        vals = sorted(vals)
        clusters = 1
        sizes, run = [], 1
        for u, v in zip(vals, vals[1:]):
            if v - u > 2 * tol:
                clusters += 1
                sizes.append(run)
                run = 1
            else:
                run += 1
        sizes.append(run)
        if getattr(intent, "axis_per_pair", False):
            # round 7: every pair off the main axis costs (a pair mirrored about a second axis is not symmetric to
            # the reviewer); before, a second axis cost the same however many pairs left the shared one
            axis_excess += len(vals) - max(sizes)
        else:
            axis_excess += clusters - 1
        if clusters > 1:
            det["split_axes"].append({"axis_group": intent.axis_groups[gi], "n_axes": clusters})
    sides = port_sides(Layout(centers=lay.centers, ports=lay.ports), net_devices)
    for n, s in intent.port_sides.items():
        if _k(n) in sides and s not in sides[_k(n)]:
            det["side_violations"].append({"net": n, "want": s, "drawn": sorted(sides[_k(n)])})
    side_miss = len(det["side_violations"])
    cent = {}
    for g in intent.groups:
        pts = [lay.centers[_k(d)] for d in g["devices"] if _k(d) in lay.centers]
        if pts:
            ys = [p[1] for p in pts]
            xs = [p[0] for p in pts]
            cent[g["id"]] = (min(xs), max(xs), min(ys), max(ys), sum(xs) / len(xs), sum(ys) / len(ys))
    rel_miss = 0
    for a, rel, b in intent.relations:
        if a not in cent or b not in cent:
            continue
        A, B = cent[a], cent[b]
        ok = {"above": A[5] < B[5] - tol, "below": A[5] > B[5] + tol, "left_of": A[4] < B[4] - tol,
              "right_of": A[4] > B[4] + tol}[rel]
        if not ok:
            rel_miss += 1
            det["relation_violations"].append([a, rel, b])
    # round 7: a current-mirror reference (intent.references) is drawn in the row of its outputs, left of them
    # (ref_miss), and faces the nearest one across the gate line (face_miss)
    ref_miss = face_miss = 0
    det["reference_violations"] = []
    for ref, outs in getattr(intent, "references", None) or ():
        R = _k(ref)
        os_ = [_k(o) for o in outs if _k(o) in lay.centers]
        if R not in lay.centers or not os_:
            continue
        rx, ry = lay.centers[R]
        o = min(os_, key=lambda q: (abs(lay.centers[q][1] - ry), abs(lay.centers[q][0] - rx), q))
        ox, oy = lay.centers[o]
        if abs(oy - ry) > tol or rx >= min(lay.centers[q][0] for q in os_) - tol:
            ref_miss += 1
            det["reference_violations"].append([ref, "row/left", o])
        elif not (lay.gate_side.get(R) == "right" and lay.gate_side.get(o) == "left"):
            face_miss += 1
            det["reference_violations"].append([ref, "facing", o])
    # round 7: current flows down a private series stack - the upper device of such a stack is drawn above the lower
    flow_miss = 0
    if flow:
        for t, b in getattr(intent, "stacks", None) or ():
            T, B_ = _k(t), _k(b)
            if T in lay.centers and B_ in lay.centers and lay.centers[T][1] >= lay.centers[B_][1] - tol:
                flow_miss += 1
                det.setdefault("flow_violations", []).append([t, b])
    if getattr(intent, "aspect_glyph", False):
        # round 7 (R5): the shape term judges how the devices and pins are composed - transistors at their channel
        # leads (a gate flip moves nothing) and, for one column / row, the glyph extent without wires
        cc = _composition_centres(lay)
        w, h = _extent(None, Layout(centers=cc))
        if extent and cc and sch is not None and min(w, h) < 0.5 * pitch(cc):
            w, h = _glyph_extent(sch)
    else:
        w, h = _extent(None, lay)
        if extent and lay.centers and min(w, h) < 0.5 * pitch(lay.centers):
            w, h = _extent(sch, lay)    # one column / one row of centres: their spread says nothing about the shape
    aspect = max(w / h, h / w)
    terms = {"X": rd.get("crossings", 0), "Lw_sig": lw_sig, "pair_miss": pair_miss, "axis_excess": axis_excess,
             "side_miss": side_miss, "rel_miss": rel_miss, "label_wired": label_wired, "B": rd.get("bends", 0),
             "aspect": max(0.0, aspect - ASPECT_FREE)}
    if getattr(intent, "references", None):
        terms.update(ref_miss=ref_miss, face_miss=face_miss)
    if getattr(intent, "stacks", None):
        terms.update(flow_miss=flow_miss)
    total = sum(W[k] * v for k, v in terms.items())
    return {**terms, "aspect_raw": round(aspect, 3), "DCO": round(total, 4), "details": det}


__all__ = ["designer_cost", "designer_cost_layout", "W", "ASPECT_FREE"]
