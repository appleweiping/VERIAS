"""Circuit analysis brief (round 6): what an analog engineer reads off a netlist before drawing it.

`brief(engine)` returns {'text': prompt-ready text, 'data': JSON-able facts}. Facts are exact topology; recognizer
outputs are labelled HINTS because they can be wrong (round-4 diagnosis H3: rails, ports, missed latches).

  * devices: type, model, terminal nets, size parameters
  * nets: every connection (device.terminal), rail / port flags
  * current branches: channel paths supply -> ground through MOS channels and two-terminals (each is a column
    candidate: one current path per column)
  * drive graph: which device's drain/source net drives which devices' gates (signal flow, feedback = cycles)
  * diode-connected devices (gate tied to drain), devices whose gate is a port, clocked devices
  * recognizer hints: differential pairs, current mirrors, cascodes, cross-coupled pairs, inverters, tails,
    symmetric pairs, stages, name-based port roles
"""
from __future__ import annotations

from collections import defaultdict

CHANNEL = {"nmos": ("d", "s"), "pmos": ("d", "s"), "npn": ("c", "e"), "pnp": ("c", "e"), "res": ("p", "n"),
           "cap": ("p", "n"), "ind": ("p", "n"), "diode": ("a", "k"), "isrc": ("p", "n"), "vsrc": ("p", "n")}
SIZE_KEYS = ("w", "l", "nf", "nfin", "m", "mult", "value", "area")


def _fmt_params(d) -> str:
    from n2s.eda.spice_out import _raw_params
    try:
        raw = _raw_params(d)
    except Exception:  # noqa: BLE001
        raw = dict(d.params or {})
    keys = [k for k in raw if k.lower() in SIZE_KEYS] + [k for k in raw if k.lower() not in SIZE_KEYS
                                                         and k.lower() not in ("inst", "ctrl")]
    return " ".join(f"{k}={raw[k]}" for k in keys[:8])


def _cell_channel(d):
    """(supply pin net, ground pin net) of a cell instance whose symbol classifies them (realize.CELL_SYMBOLS), or
    None: the cell's own current path from its supply to its ground pin (round 6b, dev cdb_wl: the latch stack
    vps -> MP1 -> net8 -> xI2 -> vgnd was missing from the branches)."""
    from n2s.realize import CELL_SYMBOLS
    sym = CELL_SYMBOLS.get(str(getattr(d.model, "text", d.model)))
    pc = getattr(sym, "port_class", None) or {}
    sp = [d.pins[r] for r, k in pc.items() if k == "supply" and r in d.pins]
    gp = [d.pins[r] for r, k in pc.items() if k == "ground" and r in d.pins]
    return (sp[0], gp[0]) if sp and gp else None


def current_branches(c, supply, ground, limit: int = 40, max_len: int = 12) -> list:
    """Simple channel paths from a supply net to a ground net (device chains), shortest first, at most `limit`.
    Round 6b (dev i2n_039: 'VDD -> M12 -> net13 -> R4 -> net6 -> C1 -> net7 -> M16 -> 0' steered the plan): DC paths
    only - a capacitor carries no branch current; a cell instance conducts from its supply pin to its ground pin."""
    adj = defaultdict(list)
    for d in c.devices:
        if d.kind in ("subckt", "blackbox"):
            cc = _cell_channel(d)
            if cc and cc[0] != cc[1]:
                adj[cc[0]].append((d.name, cc[1]))
                adj[cc[1]].append((d.name, cc[0]))
            continue
        t = CHANNEL.get(d.kind) if d.kind != "cap" else None
        if not t or t[0] not in d.pins or t[1] not in d.pins:
            continue
        a, b = d.pins[t[0]], d.pins[t[1]]
        if a == b:
            continue
        adj[a].append((d.name, b))
        adj[b].append((d.name, a))
    out = []
    sup, gnd = set(supply), set(ground)
    for s in sorted(sup):
        stack = [(s, [s], [])]
        while stack and len(out) < limit * 4:
            net, nets, devs = stack.pop()
            if len(devs) > max_len:
                continue
            for dn, nxt in sorted(adj[net], reverse=True):
                if dn in devs or nxt in nets:
                    continue
                if nxt in gnd:
                    out.append((devs + [dn], nets + [nxt]))
                elif nxt not in sup:
                    stack.append((nxt, nets + [nxt], devs + [dn]))
    out.sort(key=lambda x: (len(x[0]), x[0]))
    seen, res = set(), []
    for devs, nets in out:
        k = tuple(devs)
        if k in seen:
            continue
        seen.add(k)
        res.append({"devices": devs, "nets": nets})
        if len(res) >= limit:
            break
    return res


def drive_graph(c, rails) -> dict:
    """{device: [devices whose gate/base/control is on a net this device's channel terminal drives]}."""
    gate_of = defaultdict(set)
    for d in c.devices:
        for r in ("g", "b") if d.kind in ("nmos", "pmos", "npn", "pnp") else ():
            if r == "b" and d.kind in ("nmos", "pmos"):
                continue
            if r in d.pins and d.pins[r] not in rails:
                gate_of[d.pins[r]].add(d.name)
    out = {}
    from n2s.recognize import classify_port
    for d in c.devices:
        t = CHANNEL.get(d.kind)
        if d.kind in ("subckt", "blackbox"):
            # round 6b (dev audit, i2n_016: the op-amp output closing a regulation loop drove nothing): a cell drives
            # the gates on its pins that are not inputs by name
            nets = {n for r, n in d.pins.items() if classify_port(str(r)) not in ("in", "clk", "bias")} - set(rails)
        elif not t or d.kind == "cap":           # round 6b: a capacitor couples, it does not drive (dev i2n_039)
            continue
        else:
            nets = {d.pins.get(t[0]), d.pins.get(t[1])} - set(rails) - {None}
        tgt = sorted({x for n in nets for x in gate_of.get(n, ()) if x != d.name})
        if tgt:
            out[d.name] = tgt
    return out


_PAIR_SUFFIXES = (("p", "n"), ("p", "m"), ("+", "-"), ("P", "N"), ("P", "M"))


def port_pairs(ports) -> list:
    """Differential port pairs by name (vinp/vinn, outp/outm, in+/in-): the two names differ only in the final
    p/n (or p/m, +/-) marker. Round 6b (dev cdb_wl: in1/in2, out1/out2 gave no symmetry axis): numbered twins
    x1/x2 of the same input or output class (by name) with no third member."""
    import re

    from n2s.recognize import classify_port
    S, out = set(ports), []
    for a in sorted(ports):
        for x, y in _PAIR_SUFFIXES:
            if a.endswith(x) and len(a) > len(x):
                b = a[: -len(x)] + y
                if b in S and (a, b) not in out and (b, a) not in out:
                    out.append((a, b))
        m = re.match(r"^(.+?)(_?)1$", a)
        if m:
            b, third = m.group(1) + m.group(2) + "2", m.group(1) + m.group(2) + "3"
            ka = classify_port(a)
            if b in S and third not in S and ka in ("in", "out") and classify_port(b) == ka and (a, b) not in out:
                out.append((a, b))
    return out


def switch_devices(c) -> set:
    """MOS transistors used as clocked switches: the gate is a clock / phase net (recognize.clock_like)."""
    from n2s.recognize import clock_like
    return {d.name for d in c.devices if d.kind in ("nmos", "pmos") and clock_like(str(d.pins.get("g", "")), c)}


def port_symmetry(c, rails) -> tuple:
    """Round 6b (dev M5: the brief's 'differential pairs' of an SC filter were a phi1 and a phi2 switch sharing a node,
    and the model mirrored the wrong devices): the mirror symmetry of the circuit found from its differential port
    pairs - start from the net map vinp<->vinn, voutp<->voutn, ... and pair devices of the same kind, model and sizes
    whose pins map through it (an internal net may be paired on the way, as the recognizer's propagation does), until
    nothing changes. Returns (device pairs, net pairs)."""
    from n2s.recognize import _match
    pp = port_pairs([n for n in c.nets()])
    if not pp:
        return [], {}
    net_pair = {}
    for a, b in pp:
        net_pair[a], net_pair[b] = b, a

    def sig(d):
        return (d.kind, str(getattr(d.model, "text", d.model) or ""), tuple(sorted((k, str(v)) for k, v in
                                                                                 (d.params or {}).items())))
    devs = sorted(c.devices, key=lambda d: d.name)
    used, pairs = set(), []
    changed = True
    while changed:
        changed = False
        for x in devs:
            if x.name in used or not any(n in net_pair for n in x.pins.values()):
                continue
            for y in devs:
                if y.name in used or y.name == x.name or sig(y) != sig(x):
                    continue
                ents = _match(x, y, net_pair, set(rails), True)
                if ents is None:
                    continue
                for u, v in ents:
                    net_pair.setdefault(u, v)
                    net_pair.setdefault(v, u)
                pairs.append(tuple(sorted((x.name, y.name))))
                used.update((x.name, y.name))
                changed = True
                break
    return sorted(pairs), net_pair


def brief(eng, netlist_text: str | None = None, max_netlist_chars: int = 12000) -> dict:
    c, ctx = eng.ctx.c, eng.ctx
    supply, ground = sorted(ctx.rm.supply), sorted(ctx.rm.ground)
    rails = set(supply) | set(ground)
    ports = [getattr(p, "name", p) for p in (getattr(getattr(c, "interface", None), "ports", None) or [])] or \
        list(c.ports or [])
    from n2s.recognize import classify_port
    devs = []
    for d in c.devices:
        from n2s.eda.spice_out import _model_text
        devs.append({"name": d.name, "type": d.kind, "model": _model_text(d), "pins": dict(d.pins),
                     "params": _fmt_params(d)})
    nets = defaultdict(list)
    for d in c.devices:
        for r, n in d.pins.items():
            nets[n].append(f"{d.name}.{r}")
    diode = [d.name for d in c.devices if d.kind in ("nmos", "pmos") and d.pins.get("g") == d.pins.get("d")]
    gate_ports = sorted({d.name for d in c.devices if d.kind in ("nmos", "pmos") and d.pins.get("g") in ports})
    st = ctx.st
    # round 6b (dev M5: wrong hints made the brief hurt SC filters): clocked switches are not differential pairs, and
    # the symmetric pairs come from the circuit's mirror symmetry about its differential ports when it has one
    sw = switch_devices(c)
    sym_ports, _np = port_symmetry(c, rails)
    in_ports = {d for p in sym_ports for d in p}
    sym, seen = [], set()
    for x in [tuple(p) for p in sym_ports] + [tuple(x) for x in st.sym_pairs
                                              if not (set(x) & in_ports) and not (set(x) <= sw)]:
        if frozenset(x) not in seen:
            seen.add(frozenset(x))
            sym.append(list(x))
    hints = {
        "differential_pairs": [list(x[:2]) + [x[2]] for x in st.diff_pairs if not (set(x[:2]) <= sw)],
        "clocked_switches": sorted(sw),
        # round 6b (dev i2n_007): the diode (the mirror's reference) first
        "current_mirrors": [{"devices": sorted(m[0], key=lambda x: (x != m[2], x)), "gate_net": m[1], "diode": m[2]}
                            for m in st.mirrors],
        "cascodes(lower,upper)": [list(x) for x in st.cascodes],
        "cross_coupled": [list(x) for x in st.cross_coupled],
        "inverters(n,p)": [list(x) for x in st.inverters],
        "tail_devices": list(st.tails),
        "symmetric_pairs": sym,
        "on_symmetry_axis": list(st.self_sym),
        "stages": [{"id": s, "role": getattr(ctx.h.units[s], "role", ""), "devices": list(ctx.h.units[s].devices)}
                   for s in ctx.h.stage_ids],
        "port_roles_by_name": {p: classify_port(p) for p in ports},
    }
    branches = current_branches(c, supply, ground)
    drive = drive_graph(c, rails)
    data = {"cell": eng.cid, "n_devices": len(c.devices), "supply": supply, "ground": ground, "ports": ports,
            "devices": devs, "nets": {n: v for n, v in sorted(nets.items())}, "current_branches": branches,
            "drives_gates_of": drive, "diode_connected": diode, "gate_is_port": gate_ports, "hints": hints}
    L = []
    if netlist_text:
        t = netlist_text if len(netlist_text) <= max_netlist_chars else netlist_text[:max_netlist_chars] + "\n...[truncated]"
        L += ["## Input netlist (as given)", "```", t.rstrip(), "```"]
    L += [f"## Facts (exact, from the parsed netlist): cell {eng.cid}, {len(c.devices)} devices",
          f"supply rails: {supply}; ground rails: {ground}; ports (declared order): {ports}", "",
          "### Devices (name type model | terminals | sizes)"]
    for d in devs:
        pins = " ".join(f"{r}={n}" for r, n in d["pins"].items())
        L.append(f"- {d['name']} {d['type']} {d['model']} | {pins} | {d['params']}")
    subs = [d for d in c.devices if d.kind == "subckt"]
    if subs:
        from n2s.realize import CELL_SYMBOLS
        L += ["", "### Subcircuit instances (preserved hierarchy: each is ONE symbol here; its cell is drawn separately)"]
        for d in subs:
            cell = str(getattr(d.model, "text", d.model))
            sym = CELL_SYMBOLS.get(cell)
            if sym is not None:
                side = {}
                for r, (x, y) in sorted(sym.pins.items(), key=lambda kv: (kv[1][1], kv[1][0])):  # top to bottom
                    side.setdefault("left" if x == 0 else "right" if x == sym.w else "top" if y == 0 else "bottom",
                                    []).append(f"{r}={d.pins.get(r)}" + (
                                        f" ({sym.pin_signs[r]})" if r in (getattr(sym, "pin_signs", None) or {}) else ""))
                desc = f"{getattr(sym, 'shape', 'box')} symbol {sym.w}x{sym.h}; pins " + \
                    "; ".join(f"{k}: {', '.join(v)}" for k, v in side.items())
            else:
                desc = "box symbol; pins " + ", ".join(f"{r}={n}" for r, n in d.pins.items())
            L.append(f"- {d.name}: instance of cell `{cell}` ({desc})")
    L += ["", "### Nets (non-rail): connections"]
    for n, v in sorted(nets.items()):
        if n in rails:
            continue
        tag = " [PORT]" if n in ports else ""
        L.append(f"- {n}{tag}: {', '.join(v)}")
    L += ["", "### Current branches (supply -> ground channel paths; device chain)"]
    for b in branches[:25]:
        L.append("- " + " -> ".join(f"{n}" if i % 2 == 0 else f"[{x}]" for i, (n, x) in
                                     enumerate(_interleave(b["nets"], b["devices"]))))
    if len(branches) > 25:
        L.append(f"- ... {len(branches) - 25} more")
    L += ["", "### Drive graph (channel net of A drives the gate of B)"]
    for a, bs in sorted(drive.items()):
        L.append(f"- {a} -> {', '.join(bs)}")
    L += ["", f"diode-connected (gate = drain): {diode}", f"gate driven directly by a port: {gate_ports}", "",
          "## Recognizer HINTS (automatic; may be wrong or incomplete - check them against the facts)",
          "(The order of names inside a hint is alphabetical, not a placement: it says nothing about left / right or "
          "top / bottom.)"]
    for k, v in hints.items():
        L.append(f"- {k}: {v}")
    return {"text": "\n".join(L), "data": data}


def _interleave(nets, devs):
    out = []
    for i, n in enumerate(nets):
        out.append((n, None))
        if i < len(devs):
            out.append((devs[i], devs[i]))
    return [(x if y is None else y, y) for x, y in out]


__all__ = ["brief", "current_branches", "drive_graph"]
