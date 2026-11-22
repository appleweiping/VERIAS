"""AMSchem Core40 benchmark import (round 8, benchmark B1): Spectre netlist -> SPICE deck, ground-truth geometry IR ->
reference Drawing, and the correspondence check between the two.

AMSchem (arXiv:2611.12333) releases 40 cases (www.amschem.com/benchmark, AMSchem-core40-dataset.zip): per case a
Spectre-style `netlist.scs` (one `subckt <name> <ports>` block of `<inst> (<nets>) <model>` lines, no values), a
human-authored `reference.png`, and `ground_truth.geometry.ir.json`, the validated editable geometry of the reference:
instances with bbox / orientation / mirror and terminals with positions and nets, wire segments with nets, net labels,
port / supply / ground symbols, and per instance `electrical.order` (the terminal ids in netlist order).

Conversion (deterministic, no information beyond the two files):
  * models nmos / pmos / npn / pnp / resistor / capacitor / isource / vsource become M / Q / R / C / I / V cards; every
    other model (opamp, box, resistor2_) is a black-box sub-circuit X card. An instance whose name does not start with
    its card letter gets the letter prepended (PMO -> MPMO, U1 -> XU1, SRE -> CSRE); the reference is renamed alike, so
    devices stay matched by instance id (AMSchem matches by netlist instance identifiers).
  * a black-box model gets one `.subckt <model>[_<arity>] p0 .. p<n-1>` per arity used in the deck, holding a single
    zero-current behavioural card (B_bb p0 p1 I=0), so the cell is an opaque block (n2s.io.xschem_hier.behavioural_cells)
    whose pins are in netlist order. The netlist gives no pin names, and the reference's +/- marks do not identify the
    inputs consistently, so the pins stay p0..p<n-1>.
  * the top cell keeps its ports (`.subckt <top> <ports>`), device order and net names as given.

Reference drawing: devices at their bbox, terminals as pins with the role of their netlist position (MOS drain / gate /
source / body; others by `electrical.order`), an undrawn MOS body recorded as an implicit pin; wire segments as
two-point wires; net labels; port symbols as port labels (in / out / bias -> in), vdd symbols as power and gnd / vss
symbols as ground labels.

    read_scs(text) -> dict(top, ports, instances=[(name, nets, model)])
    to_spice(scs) -> (deck_text, rename {scs name: card name}, blackboxes {model: [arity, ...]})
    read_reference(ir_json, rename, kinds) -> Drawing
    import_case(case_dir) -> dict(deck, reference: Drawing, check)
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from ..drawing import DDevice, DLabel, DPin, Drawing, DWire
from ..netlist import PIN_ROLES

CARD = {"nmos": ("M", "nmos"), "pmos": ("M", "pmos"), "npn": ("Q", "npn"), "pnp": ("Q", "pnp"),
        "resistor": ("R", "res"), "capacitor": ("C", "cap"), "isource": ("I", "isrc"), "vsource": ("V", "vsrc")}
PORT_KINDS = {"signal_port_in": "in", "signal_port_out": "out", "signal_port_bias": "in"}
_INST = re.compile(r"^\s*(\S+)\s*\(([^)]*)\)\s*(\S+)\s*(.*)$")


def read_scs(text: str) -> dict:
    top, ports, inst = "", [], []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        w = line.split()
        if w[0] == "subckt":
            top, ports = w[1], w[2:]
        elif w[0] == "ends":
            continue
        else:
            m = _INST.match(line)
            if not m:
                raise ValueError(f"unreadable Spectre line: {line!r}")
            if m.group(4):
                raise ValueError(f"instance parameters are not expected in Core40: {line!r}")
            inst.append((m.group(1), m.group(2).split(), m.group(3)))
    if not top:
        raise ValueError("no subckt header")
    return {"top": top, "ports": ports, "instances": inst}


def card_name(name: str, model: str) -> str:
    letter = CARD.get(model, ("X", "subckt"))[0]
    return name if name[:1].upper() == letter else letter + name


def to_spice(scs: dict) -> tuple:
    rename, arity = {}, defaultdict(set)
    for name, nets, model in scs["instances"]:
        if model not in CARD:
            arity[model].add(len(nets))
    bb_name = {(m, n): (m if len(ns) == 1 else f"{m}_{n}") for m, ns in arity.items() for n in ns}
    lines = [f".subckt {scs['top']} {' '.join(scs['ports'])}".rstrip()]
    for name, nets, model in scs["instances"]:
        cn = card_name(name, model)
        if cn in rename.values():
            raise ValueError(f"card name {cn} of {name} collides")
        rename[name] = cn
        if model in CARD:
            letter, kind = CARD[model]
            if letter == "M" and len(nets) != 4:
                raise ValueError(f"{name}: MOS with {len(nets)} terminals")
            if letter == "Q" and len(nets) != 3:
                raise ValueError(f"{name}: BJT with {len(nets)} terminals")
            if letter in "RCIV" and len(nets) != 2:
                raise ValueError(f"{name}: two-terminal {model} with {len(nets)} terminals")
            lines.append(" ".join([cn, *nets] + ([model] if letter in "MQ" else [])))
        else:
            lines.append(" ".join([cn, *nets, bb_name[(model, len(nets))]]))
    lines.append(f".ends {scs['top']}")
    defs = []                                  # black-box definitions first: the design is the LAST .subckt
    for (m, n), cell in sorted(bb_name.items(), key=lambda kv: kv[1]):
        pins = [f"p{i}" for i in range(n)]
        defs += [f".subckt {cell} {' '.join(pins)}", f"B_bb {pins[0]} {pins[min(1, n - 1)]} I=0", f".ends {cell}"]
    return "\n".join(defs + lines + [".end"]) + "\n", rename, {m: sorted(ns) for m, ns in arity.items()}


def _roles(kind: str, n: int) -> tuple:
    return PIN_ROLES.get(kind) or tuple(f"p{i}" for i in range(n))


def read_reference(ir: dict, rename: dict, kinds: dict) -> Drawing:
    """`kinds` {card name: (netlist kind, terminal count)} from the deck."""
    dr = Drawing(name=ir["meta"]["name"], unit=10.0)
    implicit = {}
    for inst in ir["instances"]:
        kind, tpl = inst["kind"], inst.get("template_symbol", "")
        ports = inst.get("ports") or []
        if kind in PORT_KINDS or kind in ("gnd", "vdd") or tpl in ("gnd", "vdd", "vss"):
            if not ports:
                continue
            p = ports[0]
            lk = "port" if kind in PORT_KINDS else ("power" if tpl == "vdd" else "ground")
            dr.labels.append(DLabel(net=p["net"], x=float(p["x"]), y=float(p["y"]), kind=lk, text=p["net"],
                                    direction=PORT_KINDS.get(kind, "")))
            continue
        iid = inst["instance_id"]
        if iid not in rename:
            raise ValueError(f"reference instance {iid} ({kind}) has no netlist card")
        name = rename[iid]
        nkind, nterm = kinds[name]
        order = list((inst.get("electrical") or {}).get("order") or [])
        roles = _roles(nkind, nterm)
        mos = nkind in ("nmos", "pmos")
        pins = {}
        for p in ports:
            tid = p["terminal_id"]
            if mos:
                role = {"drain": "d", "gate": "g", "source": "s", "body": "b"}[tid]
            else:
                if tid not in order:
                    raise ValueError(f"{iid}: terminal {tid} not in electrical.order {order}")
                role = roles[order.index(tid)]
            pins[role] = DPin(role, float(p["x"]), float(p["y"]), p["net"])
        if mos and "b" not in pins and (inst.get("electrical") or {}).get("implicit_body"):
            implicit[name] = {"b": inst["electrical"]["implicit_body"]}
        b = inst["bbox"]
        x0, y0 = float(b["x"]), float(b["y"])
        x1, y1 = x0 + float(b["width"]), y0 + float(b["height"])
        dr.devices[name] = DDevice(name=name, kind=nkind if nkind in PIN_ROLES else "subckt", x=(x0 + x1) / 2,
                                   y=(y0 + y1) / 2, rot=int(inst.get("orientation") or 0) % 360,
                                   mirror=bool(inst.get("mirror")), pins=pins, bbox=(x0, y0, x1, y1),
                                   model=(inst.get("electrical") or {}).get("model", ""), symbol=tpl)
    for s in ir.get("segments") or []:
        dr.wires.append(DWire(net=s["net"], pts=[(float(s["p0"]["x"]), float(s["p0"]["y"])),
                                                 (float(s["p1"]["x"]), float(s["p1"]["y"]))]))
    for lab in ir.get("net_labels") or []:
        net = lab.get("net") or lab.get("text")
        x, y = lab.get("x"), lab.get("y")
        if (x is None or y is None) and lab.get("bbox"):
            x, y = lab["bbox"]["x"], lab["bbox"]["y"]
        dr.labels.append(DLabel(net=net, x=float(x), y=float(y), kind="net", text=lab.get("text") or net))
    dr.meta = {"source": "amschem_core40", "implicit_pins": implicit,
               "subckt_ports": [p.get("name") for p in ir.get("subckt_ports") or []],
               "canvas": ir["meta"].get("canvas")}
    return dr


def correspondence(dr: Drawing, circ) -> dict:
    """The reference against its netlist: the same devices, and every drawn pin on the netlist's net of its role (an
    undrawn MOS body checked through the implicit pin), plus the geometric connectivity check of the drawing."""
    from .gallery import check_drawing

    problems = []
    cards = {d.name: d for d in circ.devices}
    if set(cards) != set(dr.devices):
        problems.append(f"devices differ: only netlist {sorted(set(cards) - set(dr.devices))}, only drawing "
                        f"{sorted(set(dr.devices) - set(cards))}")
    for name, dev in dr.devices.items():
        c = cards.get(name)
        if c is None:
            continue
        want = dict(zip(_roles(c.kind, len(c.pins)), c.pins)) if not isinstance(c.pins, dict) else dict(c.pins)
        for role, p in dev.pins.items():
            if want.get(role) != p.net:
                problems.append(f"{name}.{role}: drawn on {p.net}, netlist {want.get(role)}")
        for role, net in (dr.meta.get("implicit_pins", {}).get(name) or {}).items():
            if want.get(role) != net:
                problems.append(f"{name}.{role} (implicit): {net}, netlist {want.get(role)}")
        missing = set(want) - set(dev.pins) - set(dr.meta.get("implicit_pins", {}).get(name) or {})
        if missing:
            problems.append(f"{name}: pins not drawn {sorted(missing)}")
    chk = check_drawing(dr)
    return {"ok": not problems and chk["ok"], "problems": problems, "geometric": {k: chk[k] for k in (
        "ok", "failed", "unreachable_nets", "shorts", "label_shorts", "pins_without_net", "segments",
        "axis_aligned_share")}}


def import_case(case_dir) -> dict:
    from ..bench7 import load_design

    case_dir = Path(case_dir)
    scs = read_scs((case_dir / "netlist.scs").read_text())
    deck, rename, bb = to_spice(scs)
    circ = load_design(deck, scs["top"], flatten=False)
    kinds = {d.name: (d.kind, len(d.pins)) for d in circ.devices}
    ir = json.loads((case_dir / "ground_truth.geometry.ir.json").read_text())
    ref = read_reference(ir, rename, kinds)
    return {"deck": deck, "reference": ref, "rename": rename, "blackboxes": bb, "circuit": circ,
            "check": correspondence(ref, circ), "n_dev": len(circ.devices)}
