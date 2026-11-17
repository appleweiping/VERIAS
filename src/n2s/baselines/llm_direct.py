"""Baseline: the LLM draws the whole schematic directly (coordinates + wires) in a JSON format
over the SAME symbol library; we convert it to the shared IR and score it with the same LVS + metrics.
(Representative of end-to-end LLM drawing, e.g. Schemato-style / zero-shot frontier LLMs.)"""
from __future__ import annotations

import json

from ..llm import chat, extract_json
from ..netlist import Circuit
from ..schematic import Inst, Schematic, Wire
from ..symbols import LIB

TYPE2SYM = {
    ("nmos", 3): "nmos3", ("nmos", 4): "nmos4", ("pmos", 3): "pmos3", ("pmos", 4): "pmos4",
    "npn": "npn", "pnp": "pnp", "vsrc": "vsrc", "isrc": "isrc", "vcvs": "vcvs", "vccs": "vccs",
    "cccs": "cccs", "ccvs": "ccvs", "gnd": "gnd", "vdd": "vdd", "port": "port",
}


def _library_doc():
    lines = []
    for name in ("nmos3", "nmos4", "pmos3", "pmos4", "npn", "pnp", "res_v", "res_h", "cap_v", "cap_h", "ind_v", "ind_h",
                 "diode_v", "diode_h", "vsrc", "isrc", "vcvs", "vccs", "gnd", "vdd", "port"):
        s = LIB[name]
        pins = ", ".join(f"{r}=({x},{y})" for r, (x, y) in s.pins.items())
        lines.append(f"- {name}: size {s.w}x{s.h}; pins (relative to top-left, unflipped): {pins}")
    return "\n".join(lines)


PROMPT = """Draw a clean, textbook-style schematic for the SPICE netlist below.

Symbol library (coordinates in pixels; all pins lie on a 10-px grid). flipH mirrors a symbol horizontally:
a pin at (x,y) moves to (w-x, y). flipV mirrors vertically: (x, h-y).
{lib}
Notes: nmos3/pmos3 imply bulk tied to ground/supply respectively; use nmos4/pmos4 when the bulk goes elsewhere.
'_v' passives are vertical, '_h' horizontal. 'gnd' is a ground symbol (pin t on top), 'vdd' a supply symbol
(pin t at the bottom, label = supply net name), 'port' an I/O terminal (pin t), 'label' a net-name label (anchor point).

Return ONLY JSON:
{{"components": [{{"name": "<device name or unique id>", "symbol": "<library name>", "x": int, "y": int,
                   "flipH": bool, "flipV": bool, "net": "<for gnd/vdd/port/label: the net name>"}}],
  "labels": [{{"net": "<net>", "x": int, "y": int}}],
  "wires": [[[x, y], [x, y], ...]],
  "junctions": [[x, y]]}}
Rules: every device of the netlist appears once with its exact name; wires are axis-aligned polylines whose ends
touch pins, junctions, or other wires; wires that only cross do not connect; equal labels connect.
Supply on top, ground at the bottom, inputs left, outputs right, matched pairs mirror-symmetric.

Netlist:
```
{netlist}
```"""


def messages(c: Circuit):
    return [{"role": "user", "content": PROMPT.format(lib=_library_doc(), netlist=c.to_spice())}]


def to_schematic(obj: dict, name="llm_direct") -> Schematic:
    sch = Schematic(name=name)
    for k, comp in enumerate(obj.get("components") or []):
        sname = str(comp.get("symbol", ""))
        if sname not in LIB:
            continue
        sym = LIB[sname]
        role = sname if sname in ("gnd", "vdd", "port") else "device"
        nm = str(comp.get("name", f"c{k}"))
        net = comp.get("net")
        inst = Inst(id=f"c{k}", sym=sym, x=int(comp.get("x", 0)), y=int(comp.get("y", 0)),
                    flipH=bool(comp.get("flipH")), flipV=bool(comp.get("flipV")), role=role,
                    label=(net or "") if role in ("vdd", "port") else ("" if role == "gnd" else nm),
                    net=net, dev=nm if role == "device" else None)
        sch.add(inst)
    from ..realize import _netlabel_symbol
    for k, lab in enumerate(obj.get("labels") or []):
        net = str(lab.get("net", ""))
        s = _netlabel_symbol(net)
        x, y = int(lab.get("x", 0)), int(lab.get("y", 0))
        sch.add(Inst(id=f"l{k}", sym=s, x=x, y=y - s.h, role="netlabel", net=net, label=net))
    for w in obj.get("wires") or []:
        try:
            pts = [(float(p[0]), float(p[1])) for p in w]
        except (TypeError, ValueError, IndexError):
            continue
        if len(pts) >= 2:
            sch.wires.append(Wire(net="", pts=pts))
    for k, j in enumerate(obj.get("junctions") or []):
        try:
            sch.dots[f"j{k}"] = (float(j[0]), float(j[1]), None)
        except (TypeError, ValueError, IndexError):
            pass
    return sch


def run(c: Circuit, model: str, sample_id: int = 0, temperature: float = 0.0, tag="direct"):
    r = chat(model, messages(c), temperature=temperature, sample_id=sample_id, max_tokens=16000, tag=tag)
    info = {"usage": r["usage"], "latency": r["latency"], "cached": r["cached"]}
    try:
        obj = extract_json(r["text"])
        sch = to_schematic(obj, c.name)
        info["parse_ok"] = True
    except Exception as e:  # noqa: BLE001
        sch = Schematic(name=c.name)
        info["parse_ok"] = False
        info["error"] = repr(e)[:200]
    return sch, info
