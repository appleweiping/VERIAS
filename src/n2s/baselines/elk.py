"""Baseline: generic layered graph drawing (ELK 'layered' + orthogonal hyperedge routing via elkjs)
on the device–pin hypergraph, with our symbols and fixed pin positions. No analog conventions.
Rail pins get their own local rail symbol (as in our method) so rails are not drawn as long wires."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ..netlist import Circuit, is_ground, is_supply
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


def run(c: Circuit, direction="RIGHT", timeout=300, fair=True):
    infos, _ = analyze_devices(c)
    rails = {"gnd": sorted({n for n in c.nets() if is_ground(n)}), "vdd": sorted({n for n in c.nets() if is_supply(n)})}
    nodes, edges = [], []
    syms = {}
    net_ports = {}
    rail_k = 0
    for d in c.devices:
        sym, pm = choose_symbol(d, infos[d.name], rails)
        syms[d.name] = (sym, pm)
        ports = []
        for srole, drole in pm.items():
            px, py = sym.pins[srole]
            pid = f"{d.name}::{srole}"
            ports.append({"id": pid, "x": px, "y": py, "width": 0, "height": 0,
                          "layoutOptions": {"org.eclipse.elk.port.side": _side(sym, px, py)}})
            net = d.pins[drole]
            if is_ground(net) or is_supply(net):
                rail_k += 1
                rs = LIB["gnd"] if is_ground(net) else LIB["vdd"]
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
            rs = LIB["gnd"] if n["width"] == LIB["gnd"].w and any(lbl.get("text") and is_ground(lbl["text"]) for lbl in n.get("labels", [])) else LIB["vdd"]
            net = n.get("labels", [{}])[0].get("text", "")
            role = "gnd" if is_ground(net) else "vdd"
            rs = LIB["gnd"] if role == "gnd" else LIB["vdd"]
            sch.add(Inst(id=n["id"], sym=rs, x=n["x"], y=n["y"], role=role, net=net,
                         label=net if (role == "vdd" or len(rails["gnd"]) > 1) else ""))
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
    return sch
