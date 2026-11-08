"""Baseline: generic layered graph drawing (ELK 'layered' + orthogonal hyperedge routing via elkjs)
on the device–pin hypergraph, with our symbols and fixed pin positions. No analog conventions.
Rail pins get their own local rail symbol (as in our method) so rails are not drawn as long wires."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ..netlist import Circuit
from ..place import analyze_devices
from ..realize import choose_symbol
from ..schematic import Inst, Schematic, Wire
from ..symbols import LIB

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "elk_layout.js"


def _side(sym, x, y):
    if y == 0:
        return "NORTH"
    if y == sym.h:
        return "SOUTH"
    if x == 0:
        return "WEST"
    return "EAST"


def run(c: Circuit, direction="RIGHT", timeout=300, fair=True, cfg=None):
    """The ELK baseline arm (n2s.engineer.loop 'elk'): elkjs layered layout + orthogonal routing of the device-pin
    hypergraph; every rail pin gets its own local rail glyph. Round 6b (fairness, review finding 26): the symbols and
    rail glyphs follow the engine configuration `cfg` (default EngineConfig.active(); the engineer loop passes the r3
    configuration the engine draws with, its round-6b switches included), so ELK is drawn and verified under the same
    symbol rules as our method: realize.bulk_policy (body-to-source strap symbols, a BJT substrate on node 0 drawn
    3-terminal, node 0 planned only when a drawn pin carries it, the declared bulk default with its visible
    'nmos bulk = N' cell) over the rails the engine draws as glyphs (railspec under rail_text 'railspec': the planned
    rails of the rule ARE the drawn glyphs, so the 3-terminal symbols read back exactly). Each rule is gated by the
    engine's switch (config.Repr bulk_strap / bjt_sub3 / bulk_default). The text of the gnd / vdd glyphs keeps the
    round-2 rule of this baseline (vneg / body glyphs are named): the saved drawing shows every rail by its net name
    (house writer), and the in-memory text decides only the draw.io reading and the cost of the fair-render label
    check (annotate; with railspec text its name-bound search did not finish on cdb_rf_mixer). A configuration with
    bulk_rule and rail_text 'r2' (profile 'r2') draws exactly the round-2 ELK baseline (reproduction)."""
    from types import SimpleNamespace

    from ..config import EngineConfig
    from ..realize import _Rails, _text_blocks, bulk_policy
    cfg = EngineConfig.active(cfg)
    infos, _ = analyze_devices(c)
    rsp = _Rails(c, cfg)                     # which nets are rail glyphs, with which glyph (as realize)
    rails = rsp.r2
    bp = bulk_policy(c, cfg, rsp.planned(c))
    nodes, edges = [], []
    syms = {}
    net_ports = {}
    rail_k = 0
    for d in c.devices:
        sym, pm = bp.choose(d, infos[d.name], rails)
        syms[d.name] = (sym, pm)
        ports = []
        for srole, drole in pm.items():
            px, py = sym.pins[srole]
            pid = f"{d.name}::{srole}"
            ports.append({"id": pid, "x": px, "y": py, "width": 0, "height": 0,
                          "layoutOptions": {"org.eclipse.elk.port.side": _side(sym, px, py)}})
            net = d.pins[drole]
            if rsp.is_rail(net):
                rail_k += 1
                rs = LIB[rsp.glyph_of[net]]
                rid = f"rail{rail_k}"
                rx, ry = rs.pins["t"]
                nodes.append({"id": rid, "width": rs.w, "height": rs.h, "labels": [{"text": net}],
                              "layoutOptions": {"org.eclipse.elk.portConstraints": "FIXED_POS"},
                              "ports": [{"id": rid + "::t", "x": rx, "y": ry, "width": 0, "height": 0,
                                         "layoutOptions": {"org.eclipse.elk.port.side": _side(rs, rx, ry)}}]})
                edges.append({"id": f"e{len(edges)}", "sources": [pid], "targets": [rid + "::t"], "net": net})
            else:
                net_ports.setdefault(net, []).append(pid)
        nodes.append({"id": d.name, "width": sym.w, "height": sym.h,
                      "layoutOptions": {"org.eclipse.elk.portConstraints": "FIXED_POS"}, "ports": ports})
    for net, pids in net_ports.items():      # star decomposition; ELK merges edges sharing a port
        for t in pids[1:]:
            edges.append({"id": f"e{len(edges)}", "sources": [pids[0]], "targets": [t], "net": net})
    graph = {"id": "root", "layoutOptions": {
        "org.eclipse.elk.algorithm": "layered", "org.eclipse.elk.direction": direction,
        "org.eclipse.elk.edgeRouting": "ORTHOGONAL", "org.eclipse.elk.spacing.nodeNode": "40",
        "org.eclipse.elk.layered.mergeEdges": "true",
        "org.eclipse.elk.layered.spacing.nodeNodeBetweenLayers": "60",
        "org.eclipse.elk.layered.spacing.edgeEdgeBetweenLayers": "10", "org.eclipse.elk.spacing.edgeEdge": "10"},
        "children": nodes, "edges": [{k: v for k, v in e.items() if k != "net"} for e in edges]}
    t0 = __import__("time").time()
    p = subprocess.run(["node", str(SCRIPT)], input=json.dumps(graph), capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError("elk failed: " + p.stderr[:400])
    out = json.loads(p.stdout)
    sch = Schematic(name=c.name)
    sch.meta["t_gen"] = __import__("time").time() - t0       # ELK layout time (before our port labels)
    pos = {n["id"]: (n["x"], n["y"]) for n in out["children"]}
    for d in c.devices:
        sym, pm = syms[d.name]
        x, y = pos[d.name]
        sch.add(Inst(id=f"dev_{d.name}", sym=sym, x=x, y=y, role="device", dev=d.name, label=d.name, pin_map=pm))
    for n in out["children"]:
        if n["id"].startswith("rail"):
            net = n.get("labels", [{}])[0].get("text", "")
            role = rsp.glyph_of.get(net, "gnd")
            if role in ("gnd", "vdd"):      # the round-2 rail text of this baseline
                text = net if (role == "vdd" or len(rails["gnd"]) > 1) else ""
            else:                           # railspec vneg / body glyphs: never text-less
                text = net
            sch.add(Inst(id=n["id"], sym=LIB[role], x=n["x"], y=n["y"], role=role, net=net, label=text))
    netof = {e["id"]: e["net"] for e in edges}
    dk = 0
    for e in out.get("edges", []):
        for sec in e.get("sections", []):
            pts = [(sec["startPoint"]["x"], sec["startPoint"]["y"])]
            pts += [(b["x"], b["y"]) for b in sec.get("bendPoints", [])]
            pts.append((sec["endPoint"]["x"], sec["endPoint"]["y"]))
            sch.wires.append(Wire(net=netof.get(e["id"], ""), pts=pts))
        for jp in e.get("junctionPoints", []) or []:
            dk += 1
            sch.dots[f"j{dk}"] = (jp["x"], jp["y"], netof.get(e["id"], ""))
    if fair:            # name the port nets like the other methods do (baselines/annotate.py)
        from .annotate import add_port_labels
        sch.meta["port_labels"] = add_port_labels(sch, c)
    if bp.legend:       # the declared bulk default ('nmos bulk = N'), below the drawing as realize places it
        _text_blocks(sch, c, cfg.replace(text_policy="topology"), SimpleNamespace(legend=bp.legend))
    return sch


# ===================================================================================== round 3 (WP-F; I5 §5.4.7, §5.5)
ELK_DIR = {"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0)}
RAIL_SEED_DIST = 30          # px between a rail pin and its seeded rail node


def _elk_graph_options(direction, seed, interactive):
    opts = {"org.eclipse.elk.algorithm": "layered", "org.eclipse.elk.direction": direction,
            "org.eclipse.elk.edgeRouting": "ORTHOGONAL", "org.eclipse.elk.spacing.nodeNode": "40",
            "org.eclipse.elk.layered.mergeEdges": "true",
            "org.eclipse.elk.layered.spacing.nodeNodeBetweenLayers": "60",
            "org.eclipse.elk.layered.spacing.edgeEdgeBetweenLayers": "10", "org.eclipse.elk.spacing.edgeEdge": "10"}
    if seed is not None:
        opts["org.eclipse.elk.randomSeed"] = str(seed)
    if interactive:
        opts.update({"org.eclipse.elk.layered.cycleBreaking.strategy": "INTERACTIVE",
                     "org.eclipse.elk.layered.layering.strategy": "INTERACTIVE",
                     "org.eclipse.elk.layered.crossingMinimization.strategy": "INTERACTIVE",
                     "org.eclipse.elk.layered.nodePlacement.strategy": "INTERACTIVE"})
    return opts


def _pin_escape(sym, px, py):
    if py == 0:
        return "U"
    if py == sym.h:
        return "D"
    if px == 0:
        return "L"
    return "R"


def layout(c: Circuit, direction="RIGHT", seed=1, positions=None, interactive=False, rails="nodes", rail_seed=True,
           flips=None, slots=None, cfg=None, timeout=300, fair=False):
    """elkjs layered layout + orthogonal routing of the device-pin hypergraph with our symbols (shared
    realize.choose_symbol, so the implied-bulk rule of the active profile applies) and the shared rail text
    (railspec under 'railspec', round-2 text otherwise).
      positions  {device: (x, y)} top-left seeds (e.g. slot positions); with interactive=True ELK keeps their order
                 (cycle breaking, layering, crossing minimisation and node placement INTERACTIVE)
      rails      'nodes': every rail pin gets its own rail glyph as an ELK node joined by an edge (ELK routes it);
                 rail_seed=True seeds that node RAIL_SEED_DIST px from its pin along the pin's exit (the I5 §2.4 B
                 adapter fix: no post-hoc stubs or labels)
      flips      {device: bool} mirrored gate sides (port positions mirrored)
      slots      a Placement: placement fidelity (Kendall tau-b of slot columns / rows vs ELK x / y centres) is
                 written to sch.meta['fidelity'] (I5 flags tau < 0.8)
    Returns the Schematic; meta: t_gen (ELK time), router 'elk_ia' when interactive, fidelity."""
    from ..config import EngineConfig
    from ..realize import _device_text, _Rails, device_attrs, text_plan
    if rails != "nodes":
        raise ValueError(f"elk.layout: rails={rails!r} (only 'nodes' is supported)")
    cfg = EngineConfig.active(cfg)
    infos, _ = analyze_devices(c)
    rs = _Rails(c, cfg)
    plan = text_plan(c, cfg)
    planned = rs.planned(c) if cfg.bulk_rule == "implied_bulk" else None
    on_pins = {n for d in c.devices for r, n in d.pins.items() if not (d.kind in ("nmos", "pmos") and r == "b")}
    nodes, edges, syms, net_ports = [], [], {}, {}
    rail_k = 0
    for d in c.devices:
        if not d.pins:
            continue
        if cfg.bulk_rule == "r2":
            sym, pm = choose_symbol(d, infos[d.name], rs.r2)
        else:
            sym, pm = choose_symbol(d, infos[d.name], rs.r2, bulk_rule=cfg.bulk_rule, planned=planned,
                                    bulk_on_pin=d.pins.get("b") in on_pins)
        fl = bool(flips and flips.get(d.name)) and sym.name.startswith(("nmos", "pmos", "npn", "pnp"))
        syms[d.name] = (sym, pm, fl)
        ports = []
        x0, y0 = (positions or {}).get(d.name, (None, None))
        for srole, drole in pm.items():
            px, py = sym.pins[srole]
            if fl:
                px = sym.w - px
            pid = f"{d.name}::{srole}"
            ports.append({"id": pid, "x": px, "y": py, "width": 0, "height": 0,
                          "layoutOptions": {"org.eclipse.elk.port.side": _side(sym, px, py)}})
            net = d.pins[drole]
            if rs.is_rail(net):
                rail_k += 1
                rsym = LIB[rs.glyph_of[net]]
                rid = f"rail{rail_k}"
                rx, ry = rsym.pins["t"]
                rnode = {"id": rid, "width": rsym.w, "height": rsym.h, "labels": [{"text": net}],
                         "layoutOptions": {"org.eclipse.elk.portConstraints": "FIXED_POS"},
                         "ports": [{"id": rid + "::t", "x": rx, "y": ry, "width": 0, "height": 0,
                                    "layoutOptions": {"org.eclipse.elk.port.side": _side(rsym, rx, ry)}}]}
                if rail_seed and x0 is not None:
                    ex, ey = ELK_DIR[_pin_escape(sym, px, py)]
                    ax, ay = x0 + px + ex * RAIL_SEED_DIST, y0 + py + ey * RAIL_SEED_DIST
                    rnode["x"], rnode["y"] = ax - rx, ay - ry
                nodes.append(rnode)
                edges.append({"id": f"e{len(edges)}", "sources": [pid], "targets": [rid + "::t"], "net": net})
            else:
                net_ports.setdefault(net, []).append(pid)
        node = {"id": d.name, "width": sym.w, "height": sym.h,
                "layoutOptions": {"org.eclipse.elk.portConstraints": "FIXED_POS"}, "ports": ports}
        if cfg.text_policy == "dl":          # ELK node sizes: the device text is an outside node label ELK spaces for
            from ..realize import DEVICE_FONT_PX, _g3
            lines = _device_text(d, c, cfg, plan).split("\n")
            cw, lh = _g3()
            node["labels"] = [{"text": lines[0], "width": max(len(s) for s in lines) * cw * DEVICE_FONT_PX,
                               "height": len(lines) * lh * DEVICE_FONT_PX}]
            node["layoutOptions"]["org.eclipse.elk.nodeLabels.placement"] = \
                "OUTSIDE V_CENTER " + ("H_LEFT" if fl else "H_RIGHT")
        if x0 is not None:
            node["x"], node["y"] = x0, y0
        nodes.append(node)
    for net, pids in net_ports.items():      # star decomposition; ELK merges edges sharing a port
        for t in pids[1:]:
            edges.append({"id": f"e{len(edges)}", "sources": [pids[0]], "targets": [t], "net": net})
    graph = {"id": "root", "layoutOptions": _elk_graph_options(direction, seed, interactive), "children": nodes,
             "edges": [{k: v for k, v in e.items() if k != "net"} for e in edges]}
    t0 = __import__("time").time()
    p = subprocess.run(["node", str(SCRIPT)], input=json.dumps(graph), capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError("elk failed: " + p.stderr[:400])
    out = json.loads(p.stdout)
    sch = Schematic(name=c.name)
    sch.meta["t_gen"] = __import__("time").time() - t0
    sch.meta["router"] = "elk_ia" if interactive else "elk"
    pos = {n["id"]: (n["x"], n["y"]) for n in out["children"]}
    for d in c.devices:
        if d.name not in syms:
            continue
        sym, pm, fl = syms[d.name]
        x, y = pos[d.name]
        inst = Inst(id=f"dev_{d.name}", sym=sym, x=x, y=y, flipH=fl, role="device", dev=d.name,
                    label=_device_text(d, c, cfg, plan), pin_map=pm)
        inst.attrs = device_attrs(d, c)
        sch.add(inst)
    for n in out["children"]:
        if n["id"].startswith("rail"):
            net = n.get("labels", [{}])[0].get("text", "")
            glyph = rs.glyph_of.get(net, "gnd")
            if rs.mode == "railspec":
                text = rs.text_of.get(net, "")
            else:
                text = net if (glyph == "vdd" or len(rs.r2["gnd"]) > 1) else ""
            sch.add(Inst(id=n["id"], sym=LIB[glyph], x=n["x"], y=n["y"], role=glyph, net=net, label=text))
    netof = {e["id"]: e["net"] for e in edges}
    dk = 0
    for e in out.get("edges", []):
        for sec in e.get("sections", []):
            pts = [(sec["startPoint"]["x"], sec["startPoint"]["y"])]
            pts += [(b["x"], b["y"]) for b in sec.get("bendPoints", [])]
            pts.append((sec["endPoint"]["x"], sec["endPoint"]["y"]))
            sch.wires.append(Wire(net=netof.get(e["id"], ""), pts=pts))
        for jp in e.get("junctionPoints", []) or []:
            dk += 1
            sch.dots[f"j{dk}"] = (jp["x"], jp["y"], netof.get(e["id"], ""))
    if slots is not None:
        from ..placers import FIDELITY_MIN, kendall_tau_b
        nm = sorted(d for d in syms if d in slots.col)
        cx = [pos[d][0] + syms[d][0].w / 2 for d in nm]
        cy = [pos[d][1] + syms[d][0].h / 2 for d in nm]
        fid = {"tau_x": round(kendall_tau_b([slots.col[d] for d in nm], cx), 3),
               "tau_y": round(kendall_tau_b([slots.row[d] for d in nm], cy), 3), "n_dev": len(nm)}
        fid["ok"] = fid["tau_x"] >= FIDELITY_MIN and fid["tau_y"] >= FIDELITY_MIN
        sch.meta["fidelity"] = fid
    if fair:
        from .annotate import add_port_labels
        sch.meta["port_labels"] = add_port_labels(sch, c)
    return sch


def candidates(c: Circuit, k: int = 4, fair: bool = True, cfg=None):
    """Budget-matched native ELK candidates (ELK@K): direction {RIGHT, DOWN} x org.eclipse.elk.randomSeed {1, 2, ...}
    in that order, k drawings; the caller selects among the verified ones with the method's own selection rule."""
    dirs = ("RIGHT", "DOWN")
    out = []
    for i in range(k):
        d, s = dirs[i % 2], 1 + i // 2
        sch = layout(c, direction=d, seed=s, cfg=cfg, fair=fair)
        sch.meta["candidate"] = {"direction": d, "seed": s}
        out.append(sch)
    return out
