"""Benchmark datasets.

T-AG  : AnalogGenie topologies (2,950 netlists shipped with the Masala-CHAI repo; 1-72 devices)
T-AL  : ALIGN-public real designs (hierarchical HSPICE, flattened; BSD-3)
T-HM  : a few hand-written textbook circuits used in examples
"""
from __future__ import annotations

import os
import random
from pathlib import Path

from .netlist import Circuit, Device, flatten_circuit, load_analoggenie_jsonl, parse_netlist

# Repository data by default; N2S_DATA overrides (the round-2 server used /media/lenovo/data2/netlist2schematic/data)
DATA = Path(os.environ.get("N2S_DATA", str(Path(__file__).resolve().parents[2] / "data")))
AG_PATH = DATA / "raw" / "analoggenie.jsonl"
ALIGN_DIR = DATA / "raw" / "align_examples"


def size_tier(n: int) -> str:
    if n <= 10:
        return "S(<=10)"
    if n <= 25:
        return "M(11-25)"
    if n <= 45:
        return "L(26-45)"
    return "XL(>45)"


def analoggenie(exclude_subckt=True):
    out = []
    for i, cap, c in load_analoggenie_jsonl(str(AG_PATH)):
        if exclude_subckt and any(d.kind == "subckt" for d in c.devices):
            continue
        out.append({"id": c.name, "circuit": c, "caption": cap, "source": "AnalogGenie"})
    return out


def stratified(items, per_tier: int, seed: int = 0):
    rng = random.Random(seed)
    tiers = {}
    for it in items:
        tiers.setdefault(size_tier(len(it["circuit"].devices)), []).append(it)
    out = []
    for t in sorted(tiers):
        pool = tiers[t]
        rng.shuffle(pool)
        out += pool[:per_tier]
    return out


def load_spice_top(text: str, name: str) -> Circuit:
    """Parse a (possibly hierarchical) SPICE file and return the flattened top cell."""
    c = parse_netlist(text, name=name)
    if c.devices and not c.subckts:
        return c
    if not c.devices and c.subckts:
        used = {d.model for s in c.subckts.values() for d in s.devices if d.kind == "subckt"}
        tops = [s for n, s in c.subckts.items() if n not in used]
        if not tops:
            tops = list(c.subckts.values())
        # prefer the one named like the file, else the last defined
        top = next((s for s in tops if s.name.lower() == name.lower()), tops[-1])
        holder = Circuit(name=name, devices=list(top.devices), ports=list(top.ports), subckts=c.subckts,
                         couplings=list(top.couplings))
        flat = flatten_circuit(holder, sep="_")
        flat.ports = list(top.ports)
        return _norm_bulk_kinds(flat)
    return flatten_circuit(c, sep="_") if c.subckts else c


def _norm_bulk_kinds(c: Circuit) -> Circuit:
    return c


def align():
    out = []
    for p in sorted(ALIGN_DIR.glob("*.sp")):
        try:
            c = load_spice_top(p.read_text(errors="ignore"), p.stem)
        except Exception:  # noqa: BLE001
            continue
        if not c.devices or any(d.kind == "subckt" for d in c.devices):
            continue
        out.append({"id": f"al_{p.stem}", "circuit": c, "caption": None, "source": "ALIGN"})
    return out


HANDMADE = {
    "hm_ota5t": """* 5T OTA
M1 out1 vinp tail 0 nmos
M2 vout vinn tail 0 nmos
M3 out1 out1 vdd vdd pmos
M4 vout out1 vdd vdd pmos
M5 tail vbn 0 0 nmos
.end""",
    "hm_twostage": """* two-stage Miller op-amp
M1 n1 vinn ntail 0 nmos
M2 n2 vinp ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbias 0 0 nmos
Cc n2 vout 1p
CL vout 0 2p
.end""",
}


def handmade():
    return [{"id": k, "circuit": parse_netlist(v, k), "caption": None, "source": "handmade"} for k, v in HANDMADE.items()]


LT_DIR = DATA / "raw" / "circuits_ltspice"


def circuits_ltspice():
    """Human-drawn LTspice schematics (github.com/mick001/Circuits-LTSpice; Schemato/Weave test set).
    Keep circuits drawn only with basic symbols; the netlist is extracted from the human drawing,
    which also serves as the human reference layout ('ref_schematic')."""
    from .baselines.weave import asc_to_schematic
    from .extract import extract
    out = []
    for p in sorted(LT_DIR.rglob("*.asc")):
        try:
            text = p.read_text(errors="ignore")
            sch = asc_to_schematic(text, p.stem)
        except Exception:  # noqa: BLE001
            continue
        if sch.meta.get("unsupported"):
            continue
        c, stats = extract(sch, name="lt_" + p.stem)
        if not c.devices or stats.get("unattached_pins", 0) > 0:
            continue
        # drop duplicate device names (rare in hand drawings)
        if len({d.name for d in c.devices}) != len(c.devices):
            continue
        cid = "lt_" + "".join(ch if ch.isalnum() else "_" for ch in p.stem)[:40]
        c.name = cid
        # LTspice shows a junction dot wherever 3+ wire arms meet; our .asc reader drops them (same rule as for Weave)
        from .baselines.annotate import add_ltspice_dots
        add_ltspice_dots(sch)
        out.append({"id": cid, "circuit": c, "caption": None, "source": "Circuits-LTSpice", "ref_schematic": sch,
                    "path": str(p)})
    return out


def anonymize(item, seed=0):
    """Name-robustness variant: every net except ground renamed to n<k> (random order), ground -> 0,
    device lines shuffled. Captions are kept. 'orig_circuit' keeps the true names for scoring conventions."""
    from .netlist import Device, is_ground_by_name
    c = item["circuit"]
    rng = random.Random(seed)
    nets = [n for n in c.nets() if not is_ground_by_name(n)]
    rng.shuffle(nets)
    ren = {n: f"n{k + 1}" for k, n in enumerate(nets)}
    for n in c.nets():
        if is_ground_by_name(n):
            ren[n] = "0"
    devs = [Device(d.name, d.kind, {r: ren[x] for r, x in d.pins.items()}, d.model, dict(d.params)) for d in c.devices]
    rng.shuffle(devs)
    c2 = Circuit(name=c.name + "_anon", devices=devs)
    return {"id": item["id"] + "_anon", "circuit": c2, "caption": item.get("caption"), "source": item["source"] + "-anon",
            "orig_circuit": c, "rename": ren}


def anon_set(per_tier=15, seed=0):
    base = [it for it in stratified(analoggenie(), per_tier, seed) if size_tier(len(it["circuit"].devices)) != "XL(>45)"]
    return [anonymize(it, seed) for it in base]
