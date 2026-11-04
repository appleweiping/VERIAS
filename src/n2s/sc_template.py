"""Switched-capacitor drawing template (round 5, review 2: the official ALIGN SC filters).

A fully differential switched-capacitor network around ONE amplifier glyph is drawn by designers in a fixed way:
the amplifier in the middle, its two halves mirrored about the HORIZONTAL axis through it ('+' input and the top
output above, '-' input and the bottom output below); each half's signal runs left to right in straight horizontal
chains (series switches and capacitors drawn horizontally), switches and capacitors to a reference net (analog ground,
supply) hang vertically from the chain node towards the axis, feedback elements run above the forward chains (in the
outer rows) to the output node right of the amplifier, an element that joins an input port straight to the amplifier
input sits on the amplifier's input line, and output loads sit right of the outputs.

`detect(c, rails, port_roles)` recognises the structure from connectivity alone (never from names except the phase
test for switches): one OTA glyph (n2s.cell_symbols), every other device a two-terminal element (capacitor, resistor,
or a MOS whose gate is a clock phase, i.e. a switch), and two disjoint halves reached from the amplifier's two
input/output sides. `placement(ctx)` returns an n2s Placement (rows, columns, orientations, alignment rules) or None
when anything does not fit the template; the engine then routes, verifies and scores it like any other candidate.
"""
from __future__ import annotations

import copy
from collections import deque

SWITCH_KINDS = ("nmos", "pmos")
PASSIVES = ("cap", "res", "ind")
MAX_PATHS = 2000


def formal_role_map(device, ordered_ports):
    """Complete legacy positional or declared-name roles; reject mixed schemas."""
    ports = tuple(ordered_ports)
    names = tuple(getattr(device, "pin_names", None) or ())
    roles = tuple(device.pins)
    if not ports or len(set(ports)) != len(ports) or names != ports or len(roles) != len(ports):
        return None
    if roles == tuple(f"p{i}" for i in range(len(ports))):
        return dict(zip(ports, roles))
    if roles == ports:
        return {p: p for p in ports}
    return None


def formal_cell_glyph(device, cell, function, ordered_ports):
    """Use the existing glyph geometry with actual declared physical pin roles."""
    from dataclasses import replace
    from .symbols import cell_glyph
    mapping = formal_role_map(device, ordered_ports)
    if mapping is None:
        raise ValueError(f"{device.name}: incomplete or ambiguous declared cell pin roles")
    symbol = cell_glyph(cell, function, len(device.pins), ordered_ports)
    if tuple(device.pins) == tuple(symbol.pins):
        return symbol  # frozen legacy positional geometry/serialization
    return replace(symbol, pins={mapping[p]: symbol.pins[f"p{i}"] for i, p in enumerate(ordered_ports)})


def _ends(d, is_phase):
    """Two-terminal view of an element: (a, b) or None."""
    if d.kind in PASSIVES and "p" in d.pins and "n" in d.pins:
        return d.pins["p"], d.pins["n"]
    if d.kind in SWITCH_KINDS and is_phase(d.pins.get("g")):
        return d.pins["d"], d.pins["s"]
    return None


def detect(c, rails, port_roles=None, *, analysis_input_boundaries=None):
    """Structure dict or None (see module doc)."""
    from .cell_symbols import cell_function
    from .realize import is_phase_net
    rails = set(rails)
    fns = {str(k).lower(): cell_function(v) for k, v in (c.subckts or {}).items()}
    amps = [d for d in c.devices if d.kind == "subckt" and (fns.get(str(d.model).lower()) or {}).get("kind") == "ota"]
    if len(amps) != 1:
        return None
    amp = amps[0]
    fn = fns[str(amp.model).lower()]
    names = list(getattr(amp, "pin_names", None) or [])
    if len(names) != len(amp.pins) or len(fn.get("in", [])) != 2 or len(fn.get("out", [])) not in (1, 2):
        return None
    definition = next((v for k, v in c.subckts.items() if str(k).lower() == str(amp.model).lower()), None)
    role_of = formal_role_map(amp, getattr(definition, "ports", ()))
    if role_of is None:
        return None
    try:
        ins = [amp.pins[role_of[n]] for n in fn["in"]]          # '+' (top) first
        outs = [amp.pins[role_of[n]] for n in fn["out"]]        # top output first
        in_roles = [role_of[n] for n in fn["in"]]
        out_roles = [role_of[n] for n in fn["out"]]
    except KeyError:
        return None
    if len(set(ins)) != 2 or len(set(outs)) != len(outs) or set(ins) & set(outs) or (set(ins) | set(outs)) & rails:
        return None
    elems = {}
    for d in c.devices:
        if d is amp:
            continue
        e = _ends(d, is_phase_net)
        if e is None or e[0] == e[1]:
            return None
        elems[d.name] = e
    if len(elems) < 4:
        return None
    ports = ({p.name for p in (getattr(c.interface, "ports", None) or [])}
             if analysis_input_boundaries is None else set(analysis_input_boundaries))
    amp_nets = set(ins) | set(outs)
    sources = {n for n in ports if n not in rails and n not in amp_nets}      # input-side ports (vinp, vinn ...)
    adj = {}
    for name, (a, b) in elems.items():
        for x, y in ((a, b), (b, a)):
            adj.setdefault(x, []).append((name, y))
    # halves: nets reached from each amplifier side without passing a rail, a source port or the other side
    top_seed = {ins[0], outs[0]}
    bot_seed = {ins[1], outs[-1]} if len(outs) == 2 else {ins[1]}
    half = {}
    for h, seeds in ((0, top_seed), (1, bot_seed)):
        q = deque(seeds)
        for s in seeds:
            if half.get(s, h) != h:
                return None
            half[s] = h
        while q:
            n = q.popleft()
            for _, m in adj.get(n, ()):
                if m in rails or m in sources:
                    continue
                if m in half:
                    if half[m] != h:
                        return None                   # the two halves touch: not a mirrored SC network
                    continue
                half[m] = h
                q.append(m)
    if len(outs) == 1 and outs[0] in half and half[outs[0]] != 0:
        return None
    role = {}
    ehalf = {}
    for name, (a, b) in elems.items():
        hs = {half[n] for n in (a, b) if n in half}
        if len(hs) != 1:
            return None                               # an element between two sources / rails, or across halves
        ehalf[name] = hs.pop()
        if a in rails or b in rails:
            role[name] = "shunt"
        elif a in sources or b in sources:
            role[name] = "input"
        else:
            role[name] = "series"
    return {"amp": amp.name, "ins": ins, "outs": outs, "in_roles": in_roles, "out_roles": out_roles,
            "elems": elems, "half": half, "ehalf": ehalf, "role": role, "sources": sources, "rails": rails,
            "adj": adj}


def _forward(st, h):
    """(depth of each forward net of half h, set of feedback nets). A forward net lies on a simple path from an input
    element to the amplifier input that avoids the output; depth = most elements from it to the input."""
    ip = st["ins"][h]
    outs = set(st["outs"])
    elems, half, role = st["elems"], st["half"], st["role"]
    nets_h = {n for n, v in half.items() if v == h}
    sadj = {}
    for name, (a, b) in elems.items():
        if role[name] != "series" or st["ehalf"][name] != h:
            continue
        for x, y in ((a, b), (b, a)):
            sadj.setdefault(x, []).append(y)
    starts = sorted({n for name, (a, b) in elems.items() if role[name] == "input" and st["ehalf"][name] == h
                     for n in (a, b) if n in nets_h})
    depth = {ip: 0}
    n_paths = 0

    def dfs(n, path):
        nonlocal n_paths
        if n_paths > MAX_PATHS:
            return
        if n == ip:
            n_paths += 1
            k = len(path) - 1
            for i, m in enumerate(path):
                depth[m] = max(depth.get(m, 0), k - i)
            return
        for m in sadj.get(n, ()):
            if m in path or m in outs:
                continue
            dfs(m, path + [m])
    for s in starts:
        dfs(s, [s])
    if n_paths > MAX_PATHS:
        return None, None
    feedback = {n for n in nets_h if n not in depth and n not in outs}
    return depth, feedback


def _out_dist(st, h, feedback):
    """Fewest series elements from each feedback net of half h to the half's output."""
    ot = st["outs"][0] if h == 0 or len(st["outs"]) == 1 else st["outs"][1]
    dist = {ot: 0}
    q = deque([ot])
    while q:
        n = q.popleft()
        for name, m in st["adj"].get(n, ()):
            if st["role"].get(name) != "series" or m not in feedback or m in dist:
                continue
            dist[m] = dist[n] + 1
            q.append(m)
    return dist


def layout(st):
    """{device: (tier, col, orientation)} for both halves (tier counted from the axis, 0 = amplifier row), plus the
    trunk columns; None when two devices would share a slot or a net has no column."""
    out = {}
    cols = {}
    plans = []
    for h in (0, 1):
        depth, feedback = _forward(st, h)
        if depth is None:
            return None
        dist = _out_dist(st, h, feedback)
        if any(n not in dist for n in feedback):
            return None                               # a feedback node that does not reach the output
        plans.append((depth, feedback, dist))
    dmax = max(max(p[0].values()) for p in plans)
    emax = max([max([p[2][n] for n in p[1]], default=0) for p in plans])
    x_in = 2 * dmax + 1
    x_amp = x_in + 1
    x_out = max(x_amp + 2, x_in + 2 * emax + 2)
    for h, (depth, feedback, dist) in enumerate(plans):
        ip = st["ins"][h]
        ot = st["outs"][0] if h == 0 or len(st["outs"]) == 1 else st["outs"][1]
        col = {n: x_in - 2 * d for n, d in depth.items()}
        for n in feedback:
            col[n] = x_out - 2 * dist[n]
        col[ot] = x_out
        cols[h] = col
        used = {}

        def put(name, tier, c, orient):
            if (tier, c) in used:
                return False
            used[(tier, c)] = name
            out[name] = (h, tier, c, orient)
            return True
        names = sorted(n for n, v in st["ehalf"].items() if v == h)
        # direct elements first (input -> amplifier input, amplifier output loads), then chains, feedback, shunts
        for name in names:
            a, b = st["elems"][name]
            r = st["role"][name]
            if r == "input":
                n = a if b in st["sources"] else b
                if n not in col:
                    return None
                if n == ip:
                    if not put(name, 0, x_in - 1, "h"):
                        return None
                elif n in depth:
                    if not put(name, 2, col[n] - 1, "h"):
                        return None
                else:
                    return None                       # an input that feeds a feedback node: not in the template
            elif r == "shunt" and ot in (a, b):
                if not put(name, 0, x_out + 1, "h"):
                    return None
        for name in names:
            a, b = st["elems"][name]
            r = st["role"][name]
            if r != "series":
                continue
            if a not in col or b not in col:
                return None
            ca, cb = col[a], col[b]
            if {a, b} == {ip, ot}:
                ok = put(name, 1, (x_in + x_out) // 2, "h")      # direct feedback (integrating capacitor)
            elif a in depth and b in depth:
                if abs(ca - cb) != 2:
                    return None
                ok = put(name, 2, (ca + cb) // 2, "h")             # forward chain
            else:
                fb = a if a in feedback else b
                other = b if fb == a else a
                c0 = col[fb] - 1 if col[other] < col[fb] else col[fb] + 1
                ok = put(name, 3, c0, "h")                         # feedback chain (outer row)
            if not ok:
                return None
        for name in names:
            a, b = st["elems"][name]
            if st["role"][name] != "shunt" or ot in (a, b):
                continue
            n = b if a in st["rails"] else a
            if n not in col:
                return None
            if n in depth:
                tier = 1 if n != ip else None
            else:
                tier = 2                                            # hangs from the feedback row
            if tier is None or not put(name, tier, col[n], "v"):
                return None
    return {"slots": out, "cols": cols, "x_in": x_in, "x_amp": x_amp, "x_out": x_out}


def placement(ctx, struct=None):
    """Placement of the template for the analysis context `ctx` (probe.m3.context), or None."""
    from .place import DevInfo, Placement
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    st = struct or detect(ctx.c, rails)
    if st is None:
        return None
    lay = layout(st)
    if lay is None:
        return None
    slots = lay["slots"]
    tmax = max(t for _, t, _, _ in slots.values())
    A = tmax
    row, col, info, flipH, flipV = {}, {}, {}, {}, {}
    for name, (h, tier, c, orient) in slots.items():
        row[name] = A - tier if h == 0 else A + tier
        col[name] = c
        a, b = st["elems"][name]
        cmap = lay["cols"][h]
        d = ctx.by[name]
        if orient == "h":
            ca = cmap.get(a, -1 if a in st["sources"] else 10 ** 6)
            cb = cmap.get(b, -1 if b in st["sources"] else 10 ** 6)
            left, right = (a, b) if ca <= cb else (b, a)
            info[name] = DevInfo(name, d.kind, left, right, False, False)
        else:
            node = b if a in st["rails"] else a
            ref = a if node == b else b
            if d.kind in SWITCH_KINDS:
                # a switch keeps its node pin role on the chain side; the bottom half is the vertical mirror image
                info[name] = DevInfo(name, d.kind, node, ref, True, True)
                flipV[name] = h == 1
            else:
                up, lo = (node, ref) if h == 0 else (ref, node)
                info[name] = DevInfo(name, d.kind, up, lo, True, False)
        flipH[name] = False
    # shunts that flank one chain element (columns c and c + 2 of one tier) face each other, as drawn officially
    for h in (0, 1):
        for tier in sorted({t for _, (hh, t, _, o) in slots.items() if hh == h and o == "v"}):
            sh = sorted((c, n) for n, (hh, t, c, o) in slots.items() if hh == h and t == tier and o == "v")
            k = 0
            while k + 1 < len(sh):
                if sh[k + 1][0] - sh[k][0] == 2:
                    flipH[sh[k + 1][1]] = True
                    k += 2
                else:
                    k += 1
    amp = st["amp"]
    row[amp], col[amp] = A, lay["x_amp"]
    info[amp] = copy.copy(ctx.infos[amp])
    flipH[amp] = False
    if set(row) != {d.name for d in ctx.c.devices}:
        return None
    # alignment (applied by realize after the glyph/text clearances): the amplifier centred on the mirror axis of
    # the first pair of tier >= 1; tier-0 elements on the amplifier pin they join
    align = []
    by_slot = {(h, t, c): n for n, (h, t, c, _) in slots.items()}
    pair = next(((by_slot[(0, t, c)], by_slot[(1, t, c)]) for (h, t, c) in sorted(by_slot, key=lambda k: (k[1], k[2]))
                 if h == 0 and t >= 1 and (1, t, c) in by_slot), None)
    if pair is not None:
        ra = next(iter(ctx.by[pair[0]].pins))
        align.append(("center_between", amp, (pair[0], ra), (pair[1], ra)))
    for name, (h, tier, c, _) in slots.items():
        if tier != 0:
            continue
        a, b = st["elems"][name]
        dv = ctx.by[name]
        if c < lay["x_amp"]:
            net, arole = st["ins"][h], st["in_roles"][h]
        else:
            k = 0 if h == 0 or len(st["outs"]) == 1 else 1
            net, arole = st["outs"][k], st["out_roles"][k]
        my = next(r for r, n in dv.pins.items() if n == net)
        align.append(("pin_to_pin", name, my, amp, arole))
    pl = Placement(row=row, col=col, flipH=flipH, flipV={n: flipV.get(n, False) for n in row}, info=info,
                   n_rows=max(row.values()) + 1, n_cols=max(col.values()) + 1, status="SC_TEMPLATE")
    pl.align = align
    pl.auto_labels = set()
    return pl


def phase_label_nets(c):
    """Clock-phase nets with >= 2 pins (drawn by name labels at each switch gate, as the official SC drawings do)."""
    from .realize import is_phase_net
    cnt = {}
    for d in c.devices:
        for n in d.pins.values():
            cnt[n] = cnt.get(n, 0) + 1
    return frozenset(n for n, k in cnt.items() if is_phase_net(n) and k >= 2)


# ----------------------------------------------------------------------------------------------- round 7: ladder
# Round 7 (flag scladder; refine-logs/round7/diag_power_logic.json rule D b): a switched-capacitor network WITHOUT an
# amplifier between one input and one output port (a switched-capacitor DC-DC converter) is drawn by designers as a
# two-rail ladder read left to right: the flying capacitors are vertical rungs in the order of the series (charge)
# path from the input to the output, the input switch sits on the top line at the left, each series switch runs from
# the bottom plate of one rung up to the top plate of the next, the last one up to the output (right), switches from
# a top plate to the output (or to the next top plate) sit on the top line right of their rung, switches from a bottom
# plate to ground on the bottom line left of it (to the next bottom plate: right of it), and the clock phases are
# named at every switch gate. Recognised from connectivity, the clock-phase test for switches and the input / output
# port roles only.
LADDER_MAX_PATHS = 2          # the series path must be unique: a second one means another kind of network


def _phase_switch(d, is_phase):
    """Round 7 (ladder): the channel ends (a, b) of a MOS gated by a clock phase (a switch), or None."""
    if d.kind in SWITCH_KINDS and is_phase(d.pins.get("g")):
        a, b = d.pins.get("d"), d.pins.get("s")
        if a is not None and b is not None and a != b:
            return a, b
    return None


def detect_ladder(c, supply, ground, port_roles=None):
    """Round 7 (flag scladder): structure dict of a switch / capacitor ladder, or None.

    Matches when every device is a capacitor (two pins) or a MOS switch gated by a clock phase (no amplifier, no other
    element), there is at least one capacitor, the ports that are neither rails nor clock phases are exactly one input
    and one output (`port_roles` {net: signal_in | signal_out | ...}, e.g. the r5 intent's; else the port-name classes),
    and exactly one simple path input -> switch -> capacitor -> switch -> ... -> capacitor -> switch -> output exists
    whose switches share one phase and which passes every capacitor (the series charge path). Every other switch must
    join a top plate to the output or to the next top plate (top line), or a bottom plate to ground or to the next
    bottom plate (bottom line); anything else, or two devices in one slot, is no ladder (None)."""
    from .realize import is_phase_net
    supply, ground = set(supply), set(ground)
    rails = supply | ground
    sw, caps, gate = {}, {}, {}
    for d in c.devices:
        if d.kind == "cap" and set(d.pins) == {"p", "n"} and d.pins["p"] != d.pins["n"]:
            caps[d.name] = (d.pins["p"], d.pins["n"])
            continue
        e = _phase_switch(d, is_phase_net)
        if e is None:
            return None                       # an amplifier, a resistor, a plain transistor ...: not a ladder
        sw[d.name], gate[d.name] = e, d.pins["g"]
    if not caps or len(sw) < 2:
        return None
    ports = [p.name for p in (getattr(c.interface, "ports", None) or [])]
    if port_roles is None:
        from .recognize_legacy import classify_port
        port_roles = {n: {"in": "signal_in", "out": "signal_out"}.get(classify_port(n), "other") for n in ports}
    sig = [n for n in ports if n not in rails and not is_phase_net(n)]
    ins = [n for n in sig if port_roles.get(n) == "signal_in"]
    outs = [n for n in sig if port_roles.get(n) == "signal_out"]
    if len(sig) != 2 or len(ins) != 1 or len(outs) != 1:
        return None
    vin, vout = ins[0], outs[0]
    if any(vin in e or vout in e for e in caps.values()):
        return None                           # a capacitor on a port (input / load capacitor): not in the template
    adj_sw, adj_cap = {}, {}
    for adj, elems in ((adj_sw, sw), (adj_cap, caps)):
        for name in sorted(elems):
            a, b = elems[name]
            adj.setdefault(a, []).append((name, b))
            adj.setdefault(b, []).append((name, a))
    K = len(caps)
    bad = rails | {vin, vout} | {g for g in gate.values()}
    paths = []

    def walk(net, nets, seq, phase):
        if len(paths) >= LADDER_MAX_PATHS:
            return
        k = len(seq)                          # even: a switch comes next; odd: a capacitor
        if k % 2 == 0:
            for name, m in adj_sw.get(net, ()):
                if phase is not None and gate[name] != phase:
                    continue
                if k == 2 * K:
                    if m == vout:
                        paths.append((seq + [name], nets + [m]))
                    continue
                if m not in nets and m not in bad:
                    walk(m, nets + [m], seq + [name], gate[name])
        else:
            for name, m in adj_cap.get(net, ()):
                if m not in nets and m not in bad:
                    walk(m, nets + [m], seq + [name], phase)
    walk(vin, [vin], [], None)
    if len(paths) != 1:
        return None
    seq, nets = paths[0]
    top = {k: nets[2 * k - 1] for k in range(1, K + 1)}       # the plate nearer the input on the series path
    bot = {k: nets[2 * k] for k in range(1, K + 1)}
    # slots: name -> (row, col, orientation, a, b); 'h': a = left net, b = right net; 'v': a = upper, b = lower
    slots = {seq[0]: (0, 0, "h", vin, top[1])}
    for k in range(1, K + 1):
        slots[seq[2 * k - 1]] = (1, 2 * k - 1, "v", top[k], bot[k])
        slots[seq[2 * k]] = (1, 2 * k, "v", top[k + 1] if k < K else vout, bot[k])
    for name in sorted(set(sw) - set(seq)):
        a, b = sw[name]
        e = {a, b}
        slot = None
        for k in range(1, K + 1):
            if e == {top[k], vout}:
                slot = (0, 2 * k, "h", top[k], vout)
            elif k < K and e == {top[k], top[k + 1]}:
                slot = (0, 2 * k, "h", top[k], top[k + 1])
            elif bot[k] in e and (e - {bot[k]}) <= ground:
                slot = (2, 2 * k - 2, "h", next(iter(e - {bot[k]})), bot[k])
            elif k < K and e == {bot[k], bot[k + 1]}:
                slot = (2, 2 * k, "h", bot[k], bot[k + 1])
            if slot is not None:
                break
        if slot is None:
            return None                       # a switch the ladder has no place for
        slots[name] = slot
    used = {}
    for name, (r, col, _, _, _) in slots.items():
        if (r, col) in used:
            return None                       # two devices in one slot
        used[(r, col)] = name
    return {"vin": vin, "vout": vout, "K": K, "path": list(seq), "nets": list(nets), "top": top, "bottom": bot,
            "phase": gate[seq[0]], "slots": slots}


def ladder_placement(ctx, struct=None):
    """Round 7 (flag scladder): Placement of the ladder template for the analysis context `ctx` (probe.m3.context), or
    None. Rows: 0 = top line, 1 = rungs and series switches, 2 = bottom line; rung k (1-based) in column 2k - 1."""
    from .place import DevInfo, Placement
    st = struct or detect_ladder(ctx.c, ctx.rm.supply, ctx.rm.ground, getattr(ctx, "_r5_roles", None))
    if st is None:
        return None
    supply, ground = set(ctx.rm.supply), set(ctx.rm.ground)
    row, col, info, flipH, flipV = {}, {}, {}, {}, {}
    for name, (r, cc, orient, a, b) in st["slots"].items():
        d = ctx.by[name]
        row[name], col[name] = r, cc
        if d.kind not in SWITCH_KINDS:
            info[name] = DevInfo(name, d.kind, a, b, True, False)          # a rung: the top plate up
            flipH[name] = flipV[name] = False
            continue
        # a switch keeps its own drain / source at the symbol's drain / source pins (no pin swap: a netlister that
        # keeps MOS pins in order, e.g. Netgen with black-box MOS cells, sees the deck's terminals); the symbol is
        # mirrored instead so that net `a` lands on the left (line switch) or on top (series switch, gate left)
        tr = "d" if d.kind == "nmos" else "s"                 # the role realize.choose_symbol draws left / on top
        mine, other = d.pins[tr], d.pins["s" if tr == "d" else "d"]
        info[name] = DevInfo(name, d.kind, mine, other, orient == "v", orient == "v")
        if orient == "v":
            flipH[name], flipV[name] = False, mine != a
            continue
        flipH[name] = mine != a
        # a line switch's gate and bulk leads hang below it; mirrored vertically they stand above it: when its bulk
        # is a supply (the supply glyph then sits above the lead, its pin at the bottom) and, with no rail bulk, on
        # the top line (the phase name above the line, outside the ladder, as drawn officially)
        bulk = d.pins.get("b")
        flipV[name] = bulk in supply or (bulk not in ground and r == 0)
    if set(row) != {d.name for d in ctx.c.devices}:
        return None
    pl = Placement(row=row, col=col, flipH=flipH, flipV=flipV, info=info, n_rows=max(row.values()) + 1,
                   n_cols=max(col.values()) + 1, status="LADDER_TEMPLATE")
    pl.align = []
    pl.auto_labels = set()
    return pl


__all__ = ["detect", "layout", "placement", "phase_label_nets", "detect_ladder", "ladder_placement"]
