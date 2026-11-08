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


def current_branches(c, supply, ground, limit: int = 40, max_len: int = 12) -> list:
    """Simple channel paths from a supply net to a ground net (device chains), shortest first, at most `limit`."""
    adj = defaultdict(list)
    for d in c.devices:
        t = CHANNEL.get(d.kind)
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
        elif not t:
            continue
        else:
            nets = {d.pins.get(t[0]), d.pins.get(t[1])} - set(rails) - {None}
        tgt = sorted({x for n in nets for x in gate_of.get(n, ()) if x != d.name})
        if tgt:
            out[d.name] = tgt
    return out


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
    hints = {
        "differential_pairs": [list(x[:2]) + [x[2]] for x in st.diff_pairs],
        "current_mirrors": [{"devices": list(m[0]), "gate_net": m[1], "diode": m[2]} for m in st.mirrors],
        "cascodes(lower,upper)": [list(x) for x in st.cascodes],
        "cross_coupled": [list(x) for x in st.cross_coupled],
        "inverters(n,p)": [list(x) for x in st.inverters],
        "tail_devices": list(st.tails),
        "symmetric_pairs": [list(x) for x in st.sym_pairs],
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
                for r, (x, y) in sym.pins.items():
                    side.setdefault("left" if x == 0 else "right" if x == sym.w else "top" if y == 0 else "bottom",
                                    []).append(f"{r}={d.pins.get(r)}")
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
          "## Recognizer HINTS (automatic; may be wrong or incomplete - check them against the facts)"]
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
