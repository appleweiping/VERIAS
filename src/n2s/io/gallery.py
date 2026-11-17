"""analog-canvas Gallery project -> editor-neutral Drawing IR (round 7).

The Gallery holds exact-geometry redraws of the official figures of several datasets. Each harvested entry
(`data/external/gallery/<source>/entries/<id>.json.gz`) is a dict

    {entry, status, projectText (JSON string of the project), netlist: {format, text, instances, diagnostics}}

`netlist.text` is the SPICE netlist analog-canvas extracted from the drawing, and `netlist.instances` maps each
instance id to the 0-based line index of its first card line in that text.

Only facts about the data format are used here (no analog-canvas code). Verified on the full harvest
(6,211 entries, 2026-11-17):

  * A pin's absolute position is `instance.coordinate + T(pin.at)`, where T rotates the offset clockwise (screen
    coordinates, y down) by `rotation` and *then* mirrors it: 'horizontal' x -> -x, 'vertical' y -> -y, 'both'
    both. On the first 1,949 entries all 7,260 pin-on-pin contacts coincide exactly under this rule (mirror-first
    or counter-clockwise orders break 74-354 of them) and 98.9 % of route segments are axis-aligned (the rest are
    drawn cross-overs and 45-degree parts). Rotations include 45 and 315.
  * The effective symbol variant is the instance's `variant`, else `defaults.instancesByType[type].variant`, else
    the symbol's `defaultVariantId`. Variants hide pins (`hiddenPinNames`: B of the 3-terminal MOS, VDD/VSS of
    'signal-pins' op-amps) and primitives. A hidden pin is drawn only when a route or contact ends on it (dashed
    bulk routes end on the auxiliary pin); otherwise its net goes to `meta['implicit_pins']`.
  * A route is a straight polyline start -> legs[...] -> end; every endpoint or leg is {terminal: [inst, pin]},
    {junction: id} or {coordinate: [x, y]}. A terminal may be named by the bound model terminal instead of the
    symbol pin (`circuitBinding`). Junction role 'branch' is a drawn dot; 'route-anchor' a plain anchor point.
  * Net labels are annotations anchored on a route leg at parameter t, on a junction ('object'), or free (bound
    to the net by id; snapped to the nearest point of that net within SNAP_GRID grid steps).
  * Card node order: the definition's `electrical.pinOrder`; for X cards whose model is a `.subckt` in the
    netlist text (behavioural blocks, hierarchical cells) that block's port line, mapped to pins through the
    definition's subcircuit ports / circuitBinding; else the definition's `subcircuit.ports`. The netlister
    writes K-coupled inductors in dot order, so a card whose order contradicts the wiring is permuted where other
    devices on the same wired groups support it (`meta['parse']['card_order_fixed']`). Zero-volt current-sense
    sources it inserts (`V__icm_sense_*`) are dropped and their internal node merged into the sensed net.

  * Evidence (`connectivityEvidence`) names its owner by `owner.objectId` (markers) or `owner.annotationId`
    (net / power labels); a power label whose evidence has `powerDomain: 'ground'` is a ground label.

Kinds (instance type -> netlist kind; survey of every type in the harvest, 2026-11-17, see `explicit_kind`)
  * Primitives, by the definition's `electrical.deviceClass`: mos -> nmos / pmos (`mosBulkClass`; depletion
    types included), bjt -> npn / pnp, jfet -> njfet / pjfet (the polarity is in the type name), resistor -> res
    (variable, photo-, speaker), capacitor -> cap (variable, polarized), inductor -> ind (2 pins; compact,
    variable), diode -> diode (zener, LED, Schottky), voltage-source -> vsrc (battery, sine, pulse, microphone,
    ammeter), current-source -> isrc, vcvs vccs cccs ccvs, switch -> switch (ideal, simple, closed, externally
    controlled). Multi-pin inductors by type: center-tap-inductor -> ctind, tcoil, xfmr.
  * Behavioural blocks (netlisted as X cards of built-in models; not in netlist.PIN_ROLES, pins keep lowercase
    names): every `opamp*` symbol (wide, differential, crossed, inputs-swapped) -> opamp; comparator;
    voltage-amplifier -> amp; transconductance and differential-transconductance (gm blocks) -> ota; inverter
    buffer and/nand/or/nor/xor/xnor gates -> inv buf and nand or nor xor xnor; d-flip-flop -> dff; adder;
    multiplier -> mult; crystal -> xtal; potentiometer -> pot (pins p, w, n); ujt; put; shockley-diode ->
    shockley.
  * Cells: hierarchical-symbol-* instances and external subcircuits (`circuitBinding`, e.g. sym-dda) -> subckt.
  * Anything else falls back to the card letter, else the sanitised type name, and is listed in
    `meta['parse']['unmapped_types']` (the batch converter totals them; a test fails on any).

  * Without the extracted netlist (a bare project dict) pins take the names of their canvas groups: ground claim,
    cell terminal, net-label / name claim, else the canvas net id. On the harvest this bare reading partitions the
    drawn pins exactly like the netlist-backed one in 99.3 % of entries (the rest are the canvas's own
    `connections.unrouted` gaps); scripts/r7/build_gallery_ir.py reports it per entry.

Public API
  read_gallery_project(entry_json)  -> Drawing (validation in Drawing.meta['check'])
  load_entry(path)                  -> entry dict from a .json.gz / .json file
  check_drawing(dr)                 -> validation dict (also the geometric connectivity check)
  geometric_connectivity(dr)        -> net-agnostic wired pieces, label joins, unreachable nets, shorts
  full_circuit(dr)                  -> Drawing.to_circuit() with implicit pins restored (roles of PIN_ROLES only)
  explicit_kind(type, el, target)   -> netlist kind of an instance type by an explicit rule, or None
  canvas_transform / ir_orientation -> the pin transform and its Drawing (rot, mirror) equivalent
"""
from __future__ import annotations

import gzip
import itertools
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from ..drawing import DDevice, DLabel, DPin, Drawing, DWire, net_components
from ..netlist import PIN_ROLES, Circuit, Device

MARKER_TYPES = {"ground": "ground", "vdd-port": "power", "port": "port", "port-filled": "port"}
DIRECTION = {"input": "in", "output": "out", "inout": "inout", "passive": "", "": ""}

# definition electrical.deviceClass -> netlist kind (MOS / BJT polarity comes from the instance type)
CLASS_KIND = {
    "resistor": "res", "capacitor": "cap", "inductor": "ind", "diode": "diode",
    "voltage-source": "vsrc", "current-source": "isrc", "vccs": "vccs", "vcvs": "vcvs", "cccs": "cccs",
    "ccvs": "ccvs", "switch": "switch",
}
# instance type -> kind, for types whose definition has no deviceClass (behavioural blocks) or needs refinement
# (multi-pin inductors). Every type of the harvest resolves through `explicit_kind` (module docstring, 'Kinds').
TYPE_KIND = {
    "nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp", "njfet": "njfet", "pjfet": "pjfet",
    "opamp": "opamp", "opamp-wide": "opamp", "opamp-differential": "opamp", "opamp-differential-crossed": "opamp",
    "opamp-differential-wide": "opamp", "opamp-differential-wide-crossed": "opamp", "opamp-inputs-swapped": "opamp",
    "comparator": "comparator", "voltage-amplifier": "amp", "crystal": "xtal",
    "transconductance": "ota", "differential-transconductance": "ota",
    "inverter": "inv", "buffer": "buf", "and-gate": "and", "nand-gate": "nand", "or-gate": "or",
    "nor-gate": "nor", "xor-gate": "xor", "xnor-gate": "xnor", "d-flip-flop": "dff",
    "adder": "adder", "multiplier": "mult", "potentiometer": "pot",
    "ujt": "ujt", "put": "put", "shockley-diode": "shockley",
    "center-tap-inductor": "ctind", "tcoil": "tcoil", "xfmr": "xfmr",
}
_OPAMP_TYPE = re.compile(r"^opamp(-|$)")          # future op-amp symbol variants
# SPICE card letter -> kind (last resort for unknown types)
LETTER_KIND = {"R": "res", "C": "cap", "L": "ind", "D": "diode", "V": "vsrc", "I": "isrc", "S": "switch",
               "W": "switch", "E": "vcvs", "G": "vccs", "F": "cccs", "H": "ccvs", "X": "subckt", "B": "bsrc",
               "J": "njfet"}
# number of node tokens of a SPICE card by its letter (X: everything before the model; M/Q from pinOrder)
LETTER_NODES = {"R": 2, "C": 2, "L": 2, "D": 2, "V": 2, "I": 2, "B": 2, "S": 4, "W": 2, "E": 4, "G": 4,
                "F": 2, "H": 2, "M": 4, "Q": 3, "J": 3}
# role of card node k when that node is not a drawn pin (controlled sources and switches)
LETTER_IMPLICIT = {"S": ("p", "n", "cp", "cn"), "E": ("p", "n", "cp", "cn"), "G": ("p", "n", "cp", "cn")}
_ROLE_MAP = {
    "mos": {"D": "d", "G": "g", "S": "s", "B": "b"},
    "bjt": {"C": "c", "B": "b", "E": "e"},
    "jfet": {"D": "d", "G": "g", "S": "s"},
    "diode": {"A": "a", "K": "k"},
    "pot": {"1": "p", "2": "n", "W": "w"},
}
_TWO_PIN_NAMES = (("1", "2"), ("+", "-"), ("P1", "P2"), ("P", "N"))


# ============================================================================ small helpers
def load_entry(path) -> dict:
    """Read one harvested entry (`.json.gz` or `.json`)."""
    p = Path(path)
    if p.suffix == ".gz":
        with gzip.open(p, "rt", encoding="utf-8") as f:
            return json.load(f)
    return json.loads(p.read_text(encoding="utf-8"))


def _xy(at) -> tuple[float, float]:
    if isinstance(at, dict):
        return float(at.get("x", 0.0)), float(at.get("y", 0.0))
    return float(at[0]), float(at[1])


def _r(v: float) -> float:
    v = round(v, 6)
    return 0.0 if v == 0 else v


def canvas_transform(px: float, py: float, rotation: float, mirror: str) -> tuple[float, float]:
    """analog-canvas pin offset -> screen offset: rotate clockwise (y down) by `rotation`, then mirror."""
    r = rotation % 360
    if r == 0:
        x, y = px, py
    elif r == 90:
        x, y = -py, px
    elif r == 180:
        x, y = -px, -py
    elif r == 270:
        x, y = py, -px
    else:
        a = math.radians(r)
        x, y = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
    if mirror in ("horizontal", "both"):
        x = -x
    if mirror in ("vertical", "both"):
        y = -y
    return x, y


def ir_orientation(rotation: float, mirror: str) -> tuple[int, bool]:
    """Canvas (rotation, mirror) -> Drawing (rot, mirror-horizontal-after-rotation) with the same pin transform.

    vertical = horizontal o R180, both = R180, so `drawing.transform(p, *ir_orientation(r, m))` equals
    `canvas_transform(p, r, m)`."""
    r = int(round(rotation)) % 360
    if mirror == "vertical":
        return (r + 180) % 360, True
    if mirror == "both":
        return (r + 180) % 360, False
    return r, mirror == "horizontal"


def _runs_text(fmt) -> str:
    """Plain text of a rich-text {runs: [{children: [...]}]} block."""
    if not isinstance(fmt, dict):
        return ""
    out = []

    def walk(x):
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            walk(x.get("children", []))

    walk(fmt.get("runs", []))
    return "".join(out).strip()


class _UF:
    def __init__(self):
        self.p: dict = {}

    def find(self, a):
        p = self.p
        p.setdefault(a, a)
        root = a
        while p[root] != root:
            root = p[root]
        while p[a] != root:
            p[a], a = root, p[a]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


# ============================================================================ netlist cards
def _card_lines(text: str) -> list[str]:
    return text.split("\n")


def _card_at(lines: list[str], idx: int) -> str:
    """The card starting at line `idx`, with '+' continuation lines joined."""
    if idx < 0 or idx >= len(lines):
        return ""
    card = lines[idx].strip()
    k = idx + 1
    while k < len(lines) and lines[k].lstrip().startswith("+"):
        card += " " + lines[k].lstrip()[1:].strip()
        k += 1
    return card


def _split_card(card: str, n_pins: int | None) -> tuple[str, list[str], str, dict]:
    """SPICE card -> (name, nodes, model, params). `n_pins` is the definition's pin count (MOS/BJT X cards)."""
    toks = card.split()
    if not toks:
        return "", [], "", {}
    name = toks[0]
    params: dict = {}
    rest: list[str] = []
    for t in toks[1:]:
        if t.lower() == "params:":
            continue
        if "=" in t and not t.startswith("{"):
            k, v = t.split("=", 1)
            params[k.lower()] = v
        else:
            rest.append(t)
    letter = name[:1].upper()
    model = ""
    if letter == "X":
        nodes, model = rest[:-1], (rest[-1] if rest else "")
    elif letter in ("M", "Q", "J"):
        k = n_pins or LETTER_NODES[letter]
        nodes, model = rest[:k], (rest[k] if len(rest) > k else "")
    else:
        k = LETTER_NODES.get(letter, 2)
        nodes, tail = rest[:k], rest[k:]
        if letter in ("D", "S", "W"):
            model = tail[0] if tail else ""
        elif letter in ("F", "H"):
            if tail:
                params.setdefault("ctrl", tail[0])
            if len(tail) > 1:
                params.setdefault("value", " ".join(tail[1:]))
        elif tail:
            params.setdefault("value", " ".join(tail))
    return name, nodes, model, params


def _subckt_blocks(lines: list[str]) -> dict[str, dict]:
    """name -> {ports: [...], start, end} for every .subckt block in the netlist text."""
    out: dict[str, dict] = {}
    stack: list[str] = []
    for i, raw in enumerate(lines):
        t = raw.split()
        if not t:
            continue
        kw = t[0].lower()
        if kw == ".subckt" and len(t) >= 2:
            ports = []
            for p in t[2:]:
                if p.lower() == "params:" or "=" in p:
                    break
                ports.append(p)
            out[t[1]] = {"ports": ports, "start": i, "end": len(lines)}
            stack.append(t[1])
        elif kw == ".ends" and stack:
            out[stack.pop()]["end"] = i
    return out


def _device_cards(lines: list[str], start: int, end: int) -> list[int]:
    """Line indices of device cards (first lines) inside a block."""
    out = []
    for i in range(start + 1, min(end, len(lines))):
        s = lines[i].strip()
        if not s or s[0] in "*.+;" or s.startswith("//"):
            continue
        if s[0].isalpha():
            out.append(i)
    return out


_SENSE_NODE = re.compile(r"^__icm_sense_node_")
_GREEK = {"α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "epsilon", "θ": "theta", "λ": "lambda",
          "μ": "mu", "π": "pi", "ρ": "rho", "σ": "sigma", "τ": "tau", "φ": "phi", "ϕ": "phi", "χ": "chi",
          "ψ": "psi", "ω": "omega", "Φ": "phi", "Ω": "omega", "Δ": "delta"}


def _norm_name(s: str) -> str:
    """Spelling-insensitive pin/port name (the netlister writes 'phi3' for a pin named 'φ3')."""
    s = "".join(_GREEK.get(ch, ch) for ch in s)
    return re.sub(r"[^a-z0-9+\-<>\[\]]", "", s.lower())


def _pin_aliases(project: dict, defs: dict) -> dict[str, dict[str, str]]:
    """symbol type -> {other name of a pin: symbol pin name}, from a definition's circuitBinding (model terminal
    ids of an external subcircuit) and its subcircuit ports (port name -> pinName)."""
    ext_terms = {}
    for ed in project.get("externalSubcircuitDefinitions", []) or []:
        for t in ed.get("terminals", []) or []:
            if t.get("id") and t.get("name"):
                ext_terms[t["id"]] = t["name"]
    out: dict[str, dict[str, str]] = {}
    for sid, cd in defs.items():
        m: dict[str, str] = {}
        for b in ((cd.get("circuitBinding") or {}).get("terminals") or []):
            nm = ext_terms.get(b.get("terminalId"))
            if nm and b.get("pinName"):
                m[nm] = b["pinName"]
        for port in ((cd.get("subcircuit") or {}).get("ports") or []):
            if port.get("name") and port.get("pinName"):
                m.setdefault(port["name"], port["pinName"])
        if m:
            out[sid] = m
    return out


def _netlister_aliases(lines: list[str], block: dict | None) -> tuple[dict[str, str], set[int]]:
    """Cards the netlister adds that are not drawn: K (mutual coupling) statements and zero-volt current-sense
    sources `V__icm_sense_* <net> __icm_sense_node_* DC 0` (for current-controlled sources). The sense node is
    the drawn net itself, so it is aliased to the sensed net."""
    alias: dict[str, str] = {}
    aux: set[int] = set()
    if block is None:
        return alias, aux
    for i in _device_cards(lines, block["start"], block["end"]):
        toks = _card_at(lines, i).split()
        if not toks:
            continue
        letter = toks[0][:1].upper()
        if letter == "K":
            aux.add(i)
        elif letter == "V" and len(toks) >= 3 and (_SENSE_NODE.match(toks[1]) or _SENSE_NODE.match(toks[2])):
            aux.add(i)
            a, b = toks[1], toks[2]
            if _SENSE_NODE.match(a):
                a, b = b, a
            alias[b] = a
    for k in list(alias):          # chains (a sensed pin of a sensed pin)
        seen = {k}
        while alias[k] in alias and alias[k] not in seen:
            seen.add(alias[k])
            alias[k] = alias[alias[k]]
    return alias, aux


def _map_nodes(nodes, order, letter, kind, model, blocks, sub, vis_names, alias=None) -> list[tuple[str | None, str]]:
    """Card node k -> (drawn symbol pin name or None, pin/port name). Authorities, in order: the definition's
    pinOrder (primitives); the `.subckt` line of the X card's model in the netlist text (behavioural blocks and
    hierarchical cells), its port names mapped to pins through the definition's subcircuit ports; the
    definition's subcircuit ports; the drawn pin order."""
    out: list[tuple[str | None, str]] = []
    if order:
        imp = LETTER_IMPLICIT.get(letter, ())
        for k in range(len(nodes)):
            if k < len(order):
                out.append((order[k] if order[k] in vis_names else None, order[k]))
            else:
                out.append((None, imp[k] if k < len(imp) else ("sub" if kind in ("npn", "pnp") else f"n{k}")))
        return out
    port_pin = dict(alias or {})
    port_pin.update({p.get("name"): p.get("pinName") for p in (sub.get("ports") or []) if p.get("pinName")})
    if letter == "X" and model in blocks:
        norm = {_norm_name(n): n for n in vis_names}
        for k, pname in enumerate(blocks[model]["ports"][: len(nodes)]):
            cand = port_pin.get(pname) or pname
            hit = cand if cand in vis_names else next((n for n in vis_names if n.lower() == cand.lower()), None)
            if hit is None:
                hit = norm.get(_norm_name(cand))
            out.append((hit, pname))
        return out
    if sub.get("ports"):
        for k, port in enumerate(sub["ports"][: len(nodes)]):
            pn = port.get("pinName") or port.get("name") or f"n{k}"
            out.append((pn if pn in vis_names else None, port.get("name") or pn))
        return out
    for k in range(len(nodes)):
        out.append((vis_names[k], vis_names[k]) if k < len(vis_names) else (None, f"n{k}"))
    return out


def _reconcile_card_order(recs, uf, iface, insts, defs) -> dict[str, dict[str, list[str]]]:
    """Permute a device's card nets over its drawn pins when the wiring says so (see read_gallery_project).

    Evidence for a pin is the set of nets that *other* owners put on its wired canvas group: other devices' card
    nets, cell-port names, and the ground net name for groups holding a ground marker. Greedy: the permutation
    with the largest gain in supported pins is applied first and the evidence updated, until no permutation gains;
    a device is permuted at most once."""
    owners: dict = defaultdict(dict)          # canvas group -> {owner: net}
    for rec in recs:
        for pn, net in rec["pin_net"].items():
            key = ("T", rec["inst"]["id"], pn)
            if key in uf.p:
                owners[uf.find(key)][rec["name"]] = net
    gnd_groups = set()
    for iid, inst in insts.items():
        sym = (defs.get(inst.get("type")) or {}).get("symbol") or {}
        for p in sym.get("pins", [])[:1]:
            key = ("T", iid, p.get("name"))
            if key not in uf.p:
                continue
            t = iface.get(iid)
            if t is not None and t.get("name"):
                owners[uf.find(key)]["<port>"] = t["name"]
            if MARKER_TYPES.get(inst.get("type")) == "ground":
                gnd_groups.add(uf.find(key))
    votes = Counter(n for g in gnd_groups for o, n in owners.get(g, {}).items() if not o.startswith("<"))
    if votes:
        gnd = votes.most_common(1)[0][0]
        for g in gnd_groups:
            owners[g]["<ground>"] = gnd

    cand = []
    for rec in recs:
        pins = [pn for pn in rec["pin_net"] if ("T", rec["inst"]["id"], pn) in uf.p]
        if 2 <= len(pins) <= 5:
            cand.append((rec, pins, [uf.find(("T", rec["inst"]["id"], pn)) for pn in pins]))

    def evaluate(rec, pins, groups):
        others = [{n for o, n in owners[g].items() if o != rec["name"]} for g in groups]
        cur = [rec["pin_net"][pn] for pn in pins]
        if all(not oth or c in oth for c, oth in zip(cur, others)):
            return 0, None
        base = sum(c in oth for c, oth in zip(cur, others))
        best, best_s = None, base
        for perm in itertools.permutations(cur):
            sc = sum(c in oth for c, oth in zip(perm, others))
            if sc > best_s:
                best, best_s = perm, sc
        return best_s - base, best

    fixed: dict[str, dict[str, list[str]]] = {}
    done: set[str] = set()
    for _ in range(len(cand)):
        top = None
        for rec, pins, groups in cand:
            if rec["name"] in done:
                continue
            gain, perm = evaluate(rec, pins, groups)
            if perm is not None and gain > 0 and (top is None or gain > top[0]):
                top = (gain, rec, pins, groups, perm)
        if top is None:
            break
        _gain, rec, pins, groups, perm = top
        fixed[rec["name"]] = {pn: [rec["pin_net"][pn], n] for pn, n in zip(pins, perm) if rec["pin_net"][pn] != n}
        for pn, g, n in zip(pins, groups, perm):
            rec["pin_net"][pn] = n
            owners[g][rec["name"]] = n
        done.add(rec["name"])
    return fixed


# ============================================================================ the reader
def explicit_kind(itype: str, el: dict | None = None, target: dict | None = None) -> str | None:
    """Netlist kind of an instance type by an explicit rule (module docstring, 'Kinds'), or None when only a
    fallback (card letter, type name) would name it. `el` is the definition's `electrical` block (deviceClass,
    mosBulkClass, pinOrder), `target` the instance's `target` ({kind: ...})."""
    el = el or {}
    dclass = el.get("deviceClass")
    if itype in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet"):
        return itype
    if dclass == "mos":
        return el.get("mosBulkClass") or ("pmos" if "pmos" in itype else "nmos")
    if dclass == "bjt":
        return "pnp" if "pnp" in itype else "npn"
    if dclass == "jfet":
        return "pjfet" if "pjfet" in itype or itype.startswith("p") else "njfet"
    if dclass == "inductor":
        return "ind" if len(el.get("pinOrder") or []) == 2 else TYPE_KIND.get(itype)
    if dclass in CLASS_KIND:
        return CLASS_KIND[dclass]
    if itype in TYPE_KIND:
        return TYPE_KIND[itype]
    if _OPAMP_TYPE.match(itype):
        return "opamp"
    if itype.startswith("hierarchical-symbol") or (target or {}).get("kind") in ("subcircuit", "external-subcircuit"):
        return "subckt"
    return None


def _kind_of(itype: str, el: dict, card_letter: str, target: dict) -> str:
    k = explicit_kind(itype, el, target)
    if k:
        return k
    if (el or {}).get("deviceClass") == "inductor":
        return f"ind{len((el or {}).get('pinOrder') or [])}"
    if card_letter in LETTER_KIND:
        return LETTER_KIND[card_letter]
    return re.sub(r"[^a-z0-9_]+", "_", itype.lower()).strip("_") or "device"


def _role_of(kind: str, el: dict, pin: str, pin_names: list[str]) -> str:
    dclass = (el or {}).get("deviceClass")
    if kind in ("nmos", "pmos") or dclass == "mos":
        r = _ROLE_MAP["mos"].get(pin)
        if r:
            return r
    if kind in ("npn", "pnp") or dclass == "bjt":
        r = _ROLE_MAP["bjt"].get(pin)
        if r:
            return r
    if kind in ("njfet", "pjfet") or dclass == "jfet":
        r = _ROLE_MAP["jfet"].get(pin)
        if r:
            return r
    if kind in ("diode", "pot"):
        r = _ROLE_MAP[kind].get(pin)
        if r:
            return r
    order = list((el or {}).get("pinOrder") or pin_names)
    for a, b in _TWO_PIN_NAMES:
        if pin in (a, b) and a in order and b in order and (len(order) == 2 or kind in CLASS_KIND.values()):
            return "p" if pin == a else "n"
    return pin.lower()


def _visible_pins(sym: dict, variant: dict | None) -> list[dict]:
    hidden = set((variant or {}).get("hiddenPinNames") or [])
    return [p for p in sym.get("pins", []) if p.get("name") not in hidden]


_PATH_TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_PATH_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def _path_points(data: str) -> list[tuple[float, float]]:
    """End and control points of SVG path data (a superset of the curve's extent: Bezier curves lie in the
    hull of their control points; an arc contributes its end points)."""
    pts: list[tuple[float, float]] = []
    toks = _PATH_TOKEN.findall(data)
    i, cmd = 0, "M"
    x = y = sx = sy = 0.0
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                x, y = sx, sy
                continue
        up = cmd.upper()
        n = _PATH_ARGS.get(up, 2)
        if n == 0 or i + n > len(toks) or any(t.isalpha() for t in toks[i:i + n]):
            i += 1
            continue
        a = [float(t) for t in toks[i:i + n]]
        i += n
        rel = cmd.islower()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if up == "H":
            x = a[0] + (x if rel else 0.0)
        elif up == "V":
            y = a[0] + (y if rel else 0.0)
        elif up == "A":
            x, y = a[5] + ox, a[6] + oy
        else:
            for k in range(0, n - 2, 2):
                pts.append((a[k] + ox, a[k + 1] + oy))
            x, y = a[n - 2] + ox, a[n - 1] + oy
        pts.append((x, y))
        if up == "M":
            sx, sy = x, y
            cmd = "l" if rel else "L"       # implicit line-to after a move
    return pts


def _local_ink(sym: dict, variant: dict | None) -> list[tuple[float, float]]:
    """Key points of the symbol's drawn primitives (local coordinates)."""
    hidden = set((variant or {}).get("hiddenPrimitiveParts") or [])
    prims = [p for p in sym.get("primitives", []) if p.get("part") not in hidden]
    prims += list((variant or {}).get("additionalPrimitives") or [])
    pts: list[tuple[float, float]] = []
    for pr in prims:
        if "bounds" in pr and isinstance(pr["bounds"], dict):
            b = pr["bounds"]
            x, y, w, h = float(b.get("x", 0)), float(b.get("y", 0)), float(b.get("width", 0)), float(b.get("height", 0))
            pts += [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
        elif isinstance(pr.get("data"), str):
            pts += _path_points(pr["data"])
        elif "points" in pr:
            pts += [_xy(q) for q in pr["points"]]
        elif "from" in pr and "to" in pr:
            pts += [_xy(pr["from"]), _xy(pr["to"])]
        elif "center" in pr:
            cx, cy = _xy(pr["center"])
            rx = float(pr.get("radius", pr.get("rx", 0)) or 0)
            ry = float(pr.get("radius", pr.get("ry", rx)) or 0)
            pts += [(cx - rx, cy - ry), (cx + rx, cy - ry), (cx - rx, cy + ry), (cx + rx, cy + ry)]
        elif all(k in pr for k in ("x", "y", "width", "height")):
            x, y, w, h = float(pr["x"]), float(pr["y"]), float(pr["width"]), float(pr["height"])
            pts += [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
    return pts


def read_gallery_project(entry_json: dict, *, check: bool = True) -> Drawing:
    """Harvested Gallery entry (or a bare analog-canvas project dict) -> Drawing of its top document.

    Device pins carry the nets of the entry's own SPICE netlist (card nodes mapped to pins as described in the
    module docstring); markers and net labels carry the net their canvas wiring resolves to. Parse diagnostics go
    to `meta['parse']`, the validation (`check_drawing`) to `meta['check']` unless `check=False`. Hierarchical
    projects: only the top document is drawn; its cells appear as `subckt` devices.
    """
    if "projectText" in entry_json:
        project = json.loads(entry_json["projectText"])
        netlist = entry_json.get("netlist") or {}
        entry = entry_json.get("entry") or {}
    else:
        project, netlist, entry = entry_json, {}, {}
    docs = {d["id"]: d for d in project.get("documents", [])}
    top_id = project.get("topDocumentId") or next(iter(docs), None)
    doc = docs.get(top_id) or {}
    defs = {cd["symbol"]["id"]: cd for cd in project.get("componentDefinitions", []) if "symbol" in cd}
    insts = {i["id"]: i for i in doc.get("instances", [])}
    junctions = {j["id"]: j for j in doc.get("junctions", [])}
    grid = float((doc.get("presentation") or {}).get("grid") or 10.0)
    issues: list[str] = []
    pin_alias = _pin_aliases(project, defs)      # symbol type -> {model terminal / port name: symbol pin name}

    # ---------------------------------------------------------------- pin geometry
    pin_cache: dict[tuple[str, str], tuple[float, float] | None] = {}

    type_defaults = (project.get("defaults") or {}).get("instancesByType") or {}

    def variant_of(inst):
        """Effective symbol variant: the instance's, else the project default for its type, else the symbol's."""
        sym = (defs.get(inst["type"]) or {}).get("symbol") or {}
        vid = (inst.get("variant") or (type_defaults.get(inst["type"]) or {}).get("variant")
               or sym.get("defaultVariantId"))
        for v in sym.get("variants", []) or []:
            if v.get("id") == vid:
                return v
        return None

    def canon_pin(iid: str, name: str) -> str:
        """Routes may name a terminal by the bound model terminal (e.g. 'inp1') instead of the pin ('IN1+')."""
        inst = insts.get(iid)
        if inst is None:
            return name
        sym = (defs.get(inst["type"]) or {}).get("symbol") or {}
        if any(p.get("name") == name for p in sym.get("pins", [])):
            return name
        return (pin_alias.get(inst["type"]) or {}).get(name, name)

    def pin_xy(iid: str, name: str):
        name = canon_pin(iid, name)
        key = (iid, name)
        if key in pin_cache:
            return pin_cache[key]
        inst = insts.get(iid)
        at = None
        if inst is not None:
            sym = (defs.get(inst["type"]) or {}).get("symbol") or {}
            v = variant_of(inst)
            for ap in (v or {}).get("auxiliaryPins", []) or []:
                if ap.get("name") == name:
                    at = ap.get("at")
            if at is None:
                for p in sym.get("pins", []):
                    if p.get("name") == name:
                        at = p.get("at")
                        break
        if at is None:
            pin_cache[key] = None
            return None
        ax, ay = _xy(at)
        dx, dy = canvas_transform(ax, ay, float(inst.get("rotation", 0) or 0), inst.get("mirror", "none") or "none")
        cx, cy = _xy(inst["coordinate"])
        pin_cache[key] = (_r(cx + dx), _r(cy + dy))
        return pin_cache[key]

    def endpoint_xy(e: dict):
        if "terminal" in e:
            return pin_xy(e["terminal"][0], e["terminal"][1])
        if "junction" in e:
            j = junctions.get(e["junction"])
            return None if j is None else tuple(_r(c) for c in _xy(j["coordinate"]))
        if "coordinate" in e:
            return tuple(_r(c) for c in _xy(e["coordinate"]))
        return None

    def endpoint_key(e: dict):
        if "terminal" in e:
            return ("T", e["terminal"][0], canon_pin(e["terminal"][0], e["terminal"][1]))
        if "junction" in e:
            return ("J", e["junction"])
        return None

    # ---------------------------------------------------------------- canvas connectivity (routes + contacts)
    uf = _UF()
    routes = doc.get("routes", []) or []
    route_seq: dict[str, list[dict]] = {}
    for r in routes:
        seq = [r["start"]] + list(r.get("legs") or []) + ([r["end"]] if "end" in r else [])
        route_seq[r["id"]] = seq
        keys = [k for k in (endpoint_key(e) for e in seq) if k is not None]
        uf.find(("R", r["id"]))
        for k in keys:
            uf.union(("R", r["id"]), k)
    for c in (doc.get("connections") or {}).get("contacts", []) or []:
        keys = [k for k in (endpoint_key(e) for e in c) if k is not None]
        for k in keys[1:]:
            uf.union(keys[0], k)
    used_terminals = {(k[1], k[2]) for k in uf.p if k[0] == "T"}

    # ---------------------------------------------------------------- netlist cards
    text = netlist.get("text") or ""
    lines = _card_lines(text)
    line_of = {x["instanceId"]: x["line"] for x in netlist.get("instances", []) or []}
    blocks = _subckt_blocks(lines)
    top_name = (doc.get("netlist") or {}).get("name") or doc.get("name") or ""
    top_block = blocks.get(top_name)
    if top_block is None and line_of:      # the block that holds the mapped cards
        first = min(line_of.values())
        top_block = next((b for b in blocks.values() if b["start"] < first < b["end"]), None)
    alias, aux_cards = _netlister_aliases(lines, top_block)
    terminals = list((doc.get("netlist") or {}).get("terminals", []) or [])
    iface = {}
    for t in terminals:
        for iid in t.get("interfaceInstanceIds", []) or []:
            iface[iid] = t

    dr = Drawing(name=entry.get("id") or project.get("name") or top_name, unit=grid)
    canvas_orient: dict[str, list] = {}
    card_dev: dict[int, str] = {}
    devices_without_card: list[str] = []
    unknown_pins: list[str] = []
    used_names: set[str] = set()
    # figure reference names are reserved: a duplicate (or a card-name fallback) never takes another device's name
    reserved = {inst["name"] for inst in doc.get("instances", []) if inst.get("name")
                and inst["type"] not in MARKER_TYPES}
    type_table: dict[str, dict] = {}
    n_instances = 0
    recs: list[dict] = []

    # pass 1: every device instance with its card nodes mapped to symbol pins
    for inst in doc.get("instances", []):
        itype = inst["type"]
        if itype in MARKER_TYPES:
            tt = type_table.setdefault(itype, {"kind": "label:" + MARKER_TYPES[itype], "n": 0, "explicit": True})
            tt["n"] += 1
            continue
        n_instances += 1
        cd = defs.get(itype) or {}
        sym = cd.get("symbol") or {}
        el = cd.get("electrical") or {}
        v = variant_of(inst)
        vis = _visible_pins(sym, v)
        for p in sym.get("pins", []):      # a hidden pin that a route/contact ends on is drawn (auxiliary position)
            if p not in vis and (inst["id"], p.get("name")) in used_terminals:
                vis.append(p)
        vis_names = [p["name"] for p in vis]
        ln = line_of.get(inst["id"])
        card = _card_at(lines, ln) if ln is not None else ""
        letter = card[:1].upper() if card else ""
        target = inst.get("target") or {}
        kind = _kind_of(itype, el, letter, target)
        tt = type_table.setdefault(itype, {
            "kind": kind, "n": 0, "explicit": explicit_kind(itype, el, target) is not None,
            "signature": [el.get("deviceClass"), el.get("mosBulkClass"), len(el.get("pinOrder") or []),
                          target.get("kind")]})
        tt["n"] += 1
        order = list(el.get("pinOrder") or [])
        cname, nodes, model, params = _split_card(card, len(order) or None) if card else ("", [], "", {})
        nodes = [alias.get(n, n) for n in nodes]
        node_pin = _map_nodes(nodes, order, letter, kind, model, blocks, cd.get("subcircuit") or {}, vis_names,
                              pin_alias.get(itype) or {})
        pin_net = {pn: net for (pn, _nm), net in zip(node_pin, nodes) if pn is not None}
        base = inst.get("name") or cname or inst["id"]
        name = base
        if name in used_names or (not inst.get("name") and name in reserved):
            k = 2
            while f"{base}_{k}" in used_names or f"{base}_{k}" in reserved:
                k += 1
            name = f"{base}_{k}"
            issues.append(f"duplicate device name {base} -> {name}")
        used_names.add(name)
        if not card:
            devices_without_card.append(name)
        else:
            card_dev[ln] = name
        imp: dict[str, str] = {}
        imp_terms: dict[str, str] = {}
        for (pn, nm), net in zip(node_pin, nodes):
            if pn is None:
                role = _role_of(kind, el, nm, order) if order else nm.lower()
                imp[role] = net
                imp_terms[nm] = net
        recs.append({"inst": inst, "name": name, "kind": kind, "el": el, "sym": sym, "variant": v, "vis": vis,
                     "vis_names": vis_names, "card": bool(card), "pin_net": pin_net, "imp": imp,
                     "imp_terms": imp_terms, "model": model, "params": params})

    # pass 2: the netlister may write a card's nodes in another order than the definition (e.g. dot order of
    # coupled inductors). Where the wiring contradicts the card and other devices' pins on the same wired groups
    # support a permutation of this card's nodes, take the permutation (recorded in meta['parse']).
    card_order_fixed = _reconcile_card_order(recs, uf, iface, insts, defs)

    # pass 3: build the devices
    pin_net_hint: dict[tuple, str] = {}      # canvas terminal key -> netlist net (drives naming of canvas groups)
    implicit: dict[str, dict[str, str]] = {}
    for rec in recs:
        inst, name, kind, el, sym, v = rec["inst"], rec["name"], rec["kind"], rec["el"], rec["sym"], rec["variant"]
        pins: dict[str, DPin] = {}
        for p in rec["vis"]:
            pn = p["name"]
            role = _role_of(kind, el, pn, rec["vis_names"])
            if role in pins:
                role = f"{role}_{pn.lower()}"
            xy = pin_xy(inst["id"], pn)
            net = rec["pin_net"].get(pn, "")
            if rec["card"] and pn not in rec["pin_net"]:
                unknown_pins.append(f"{name}.{pn}")
            pins[role] = DPin(role, xy[0], xy[1], net)
            if net:
                pin_net_hint[("T", inst["id"], pn)] = net
        if rec["imp"]:
            implicit[name] = rec["imp"]
        for nm, net in rec["imp_terms"].items():      # hidden pins still name canvas nets (nets[].at may be one)
            pin_net_hint.setdefault(("T", inst["id"], nm), net)
        rot = float(inst.get("rotation", 0) or 0)
        mir = inst.get("mirror", "none") or "none"
        irot, imir = ir_orientation(rot, mir)
        if mir in ("vertical", "both"):
            canvas_orient[name] = [rot, mir]
        cx, cy = _xy(inst["coordinate"])
        bbox = None
        ink = _local_ink(sym, v)
        if ink:
            tp = [canvas_transform(x, y, rot, mir) for x, y in ink]
            bbox = (_r(cx + min(q[0] for q in tp)), _r(cy + min(q[1] for q in tp)),
                    _r(cx + max(q[0] for q in tp)), _r(cy + max(q[1] for q in tp)))
        merged_params = {str(k).lower(): str(val) for k, val in (inst.get("parameters") or {}).items()}
        merged_params.update(rec["params"])
        dr.devices[name] = DDevice(name=name, kind=kind, x=_r(cx), y=_r(cy), rot=irot, mirror=imir, pins=pins,
                                   bbox=bbox, model=rec["model"], params=merged_params, symbol=inst["type"])

    # ---------------------------------------------------------------- name the canvas groups
    group_names: dict = defaultdict(Counter)
    for key, net in pin_net_hint.items():
        group_names[uf.find(key)][net] += 1
    conflicts = []
    group_name: dict = {}
    for g, cnt in group_names.items():
        group_name[g] = cnt.most_common(1)[0][0]
        if len(cnt) > 1:
            conflicts.append(sorted(cnt))
    evidence = {}
    for e in doc.get("connectivityEvidence", []) or []:
        o = e.get("owner") or {}
        owner = o.get("objectId") or o.get("annotationId")      # markers / net and power labels
        if owner:
            evidence[owner] = e
    term_by_id = {t.get("id"): t for t in terminals}
    netid_name: dict[str, str] = {}
    for n in doc.get("nets", []) or []:
        at = n.get("at") or {}
        k = endpoint_key(at)
        if k is not None and uf.find(k) in group_name:
            netid_name[n["id"]] = group_name[uf.find(k)]
    for t in terminals:     # a cell terminal names its net
        if t.get("netId") and t.get("name"):
            netid_name.setdefault(t["netId"], t["name"])

    # canvas groups without any card net (a bare project, a device without a card, a bus pin) are named, in this
    # order, by a ground marker's claim, a cell terminal / net label bound to them, a name claim of their canvas
    # net, else the canvas net id; pieces the canvas joins by name thereby share one name
    for iid, inst in insts.items():
        sym = (defs.get(inst["type"]) or {}).get("symbol") or {}
        for p in sym.get("pins", [])[:1]:
            key = ("T", iid, p["name"])
            if MARKER_TYPES.get(inst["type"]) == "ground" and key in uf.p:
                group_name.setdefault(uf.find(key), (evidence.get(iid) or {}).get("name") or "0")
            elif iid in iface and key in uf.p and iface[iid].get("name"):
                group_name.setdefault(uf.find(key), iface[iid]["name"])
    claimed = {e.get("netId"): e.get("name") for e in doc.get("connectivityEvidence", []) or []
               if e.get("kind") == "name-claim" and e.get("netId") and e.get("name")}
    for a in doc.get("annotations", []) or []:
        an = a.get("anchor") or {}
        key = ("R", an.get("routeId")) if an.get("kind") == "route" else (
            ("J", an.get("objectId")) if an.get("kind") == "object" else None)
        if key in uf.p and uf.find(key) not in group_name:
            nm = (claimed.get(a.get("netId")) or netid_name.get(a.get("netId")) or _runs_text(a.get("text"))
                  or a.get("netId"))
            if nm:
                group_name[uf.find(key)] = nm
    for n in doc.get("nets", []) or []:
        k = endpoint_key(n.get("at") or {})
        if k is not None and uf.find(k) not in group_name:
            group_name[uf.find(k)] = claimed.get(n["id"]) or netid_name.get(n["id"]) or n["id"]
            netid_name.setdefault(n["id"], group_name[uf.find(k)])
    pins_net_from_canvas = []
    for rec in recs:
        dev = dr.devices[rec["name"]]
        for p in rec["vis"]:
            role = next((r for r, dp in dev.pins.items() if (dp.x, dp.y) == pin_xy(rec["inst"]["id"], p["name"])
                         and not dp.net), None)
            key = ("T", rec["inst"]["id"], p["name"])
            if role is not None and key in uf.p and uf.find(key) in group_name:
                dev.pins[role].net = group_name[uf.find(key)]
                pins_net_from_canvas.append(f"{dev.name}.{role}")

    def name_for_key(k, fallback=""):
        if k is None:
            return fallback
        return group_name.get(uf.find(k), fallback)

    # ---------------------------------------------------------------- wires and junction dots
    n_endpoints = n_unresolved = 0
    dashed = []
    route_net: dict[str, str] = {}
    for r in routes:
        seq = route_seq[r["id"]]
        pts = []
        for e in seq:
            if "terminal" in e or "junction" in e:
                n_endpoints += 1
            xy = endpoint_xy(e)
            if xy is None:
                n_unresolved += 1
                continue
            pts.append(xy)
        clean = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
        if not clean:
            continue
        if len(clean) == 1:
            clean = clean * 2
        net = name_for_key(("R", r["id"]))
        route_net[r["id"]] = net
        if (r.get("presentation") or "") == "bulk-dashed":
            dashed.append(len(dr.wires))
        dr.wires.append(DWire(net, [(float(x), float(y)) for x, y in clean]))
    for j in doc.get("junctions", []) or []:
        if j.get("role") == "branch":
            x, y = _xy(j["coordinate"])
            dr.junctions.append((_r(x), _r(y), name_for_key(("J", j["id"]))))

    # ---------------------------------------------------------------- markers and labels
    ports_meta = []
    for inst in doc.get("instances", []):
        kind = MARKER_TYPES.get(inst["type"])
        if kind is None:
            continue
        sym = (defs.get(inst["type"]) or {}).get("symbol") or {}
        pins = sym.get("pins", [])
        if not pins:
            issues.append(f"marker {inst['id']} without pin")
            continue
        pn = pins[0]["name"]
        xy = pin_xy(inst["id"], pn)
        term = iface.get(inst["id"])
        net = name_for_key(("T", inst["id"], pn))
        text = ""
        direction = ""
        if kind == "ground":
            ev = evidence.get(inst["id"]) or {}
            text = ev.get("name") or "0"
        else:
            if term is not None:
                text = term.get("name") or ""
                direction = DIRECTION.get(term.get("direction") or "", "")
            if not text:
                for lab in inst.get("labels", []) or []:
                    b = lab.get("bind")
                    if isinstance(b, dict) and b.get("kind") == "net-name":
                        text = netid_name.get(b.get("netId"), "")
                    text = text or _runs_text(lab.get("text")) or _runs_text(lab.get("format"))
                    if text:
                        break
            if not net and term is not None:
                net = netid_name.get(term.get("netId"), "") or text
        if not net:
            net = text
        dr.labels.append(DLabel(net, xy[0], xy[1], kind, text, direction))
        if term is not None:
            ports_meta.append({"name": term.get("name", ""), "direction": term.get("direction", ""),
                               "net": net, "marker": inst["type"]})

    legs: dict[str, tuple[str, int]] = {}
    for r in routes:
        if r.get("legId"):
            legs[r["legId"]] = (r["id"], len(route_seq[r["id"]]) - 1)
        for k, lg in enumerate(r.get("legs") or []):
            legs[lg["id"]] = (r["id"], k + 1)
    label_mismatch = []
    floating = 0
    snapped: list = []

    def text_of(a, net, ev):
        b = a.get("bind")
        text = ""
        if isinstance(b, dict) and b.get("kind") == "cell-terminal-name":
            text = (term_by_id.get(b.get("terminalId")) or {}).get("name", "")
        elif isinstance(b, dict) and b.get("kind") == "net-name":
            text = net
        return text or _runs_text(a.get("text")) or _runs_text(a.get("format")) or ev.get("name", "") or net

    for a in doc.get("annotations", []) or []:
        an = a.get("anchor") or {}
        kind = "power" if a.get("kind") == "power-label" else "net"
        ev = evidence.get(a.get("id")) or {}
        if kind == "power" and ev.get("powerDomain") == "ground":
            kind = "ground"
        xy = None
        geo_net = ""
        if an.get("kind") == "route" and an.get("legId") in legs:
            rid, k = legs[an["legId"]]
            seq = route_seq.get(rid, [])
            if 0 < k < len(seq):
                p0, p1 = endpoint_xy(seq[k - 1]), endpoint_xy(seq[k])
                if p0 is not None and p1 is not None:
                    t = float(an.get("t", 0.5))
                    xy = (_r(p0[0] + t * (p1[0] - p0[0])), _r(p0[1] + t * (p1[1] - p0[1])))
            geo_net = route_net.get(rid, "")
        elif an.get("kind") == "object":
            oid = an.get("objectId")
            if oid in junctions:
                xy = tuple(_r(c) for c in _xy(junctions[oid]["coordinate"]))
                geo_net = name_for_key(("J", oid))
            elif oid in insts:
                sym = (defs.get(insts[oid]["type"]) or {}).get("symbol") or {}
                if sym.get("pins"):
                    pn = sym["pins"][0]["name"]
                    xy = pin_xy(oid, pn)
                    geo_net = name_for_key(("T", oid, pn))
        to_snap = xy is None
        if xy is None:
            fb = an.get("position") or an.get("fallbackPosition")
            if fb is None:
                issues.append(f"annotation {a.get('id')} without position")
                continue
            xy = tuple(_r(c) for c in _xy(fb))
            floating += an.get("kind") != "free"
        net = netid_name.get(a.get("netId"), "") or geo_net
        if to_snap and net:
            # a free label is bound to its net by id and drawn beside a wire stub: its connection point is the
            # nearest point of that net (within SNAP_GRID grid steps); farther labels stay where they are
            hit = _nearest_on_net(dr, net, xy)
            if hit is not None and hit[1] <= SNAP_GRID * grid:
                snapped.append([text_of(a, net, ev), round(hit[1], 3)])
                xy = hit[0]
        if geo_net and net and geo_net != net:
            label_mismatch.append([a.get("id"), net, geo_net])
        text = text_of(a, net, ev)
        dr.labels.append(DLabel(net or text, xy[0], xy[1], kind, text, ""))

    # ---------------------------------------------------------------- connections the canvas left undrawn
    # `connections.unrouted` lists terminals the canvas knows are joined but has no wire for. Groups that only
    # join hidden pins (implicit MOS bulk) are not drawn by design; the others are visible gaps in the redraw.
    drawn_terms = set()
    for rec in recs:
        for p in rec["vis"]:
            drawn_terms.add((rec["inst"]["id"], p["name"]))
    for inst in doc.get("instances", []):
        if inst["type"] in MARKER_TYPES:
            for p in ((defs.get(inst["type"]) or {}).get("symbol") or {}).get("pins", [])[:1]:
                drawn_terms.add((inst["id"], p["name"]))
    unrouted = []
    for grp in (doc.get("connections") or {}).get("unrouted", []) or []:
        ends = [e for e in grp if ("terminal" in e and tuple(e["terminal"]) in drawn_terms) or "junction" in e]
        if len(ends) >= 2:
            nets = sorted({name_for_key(endpoint_key(e)) for e in ends} - {""})
            unrouted.append(nets)

    # ---------------------------------------------------------------- cards that no instance claims
    card_lines = [i for i in (_device_cards(lines, top_block["start"], top_block["end"]) if top_block else [])
                  if i not in aux_cards]
    unmapped = [(_card_at(lines, i).split() or [""])[0] for i in card_lines if i not in card_dev]
    top_ports = list(top_block["ports"]) if top_block else []
    known = {p["name"] for p in ports_meta}
    for p in top_ports:
        if p not in known:
            ports_meta.append({"name": p, "direction": "", "net": p, "marker": ""})

    dr.meta = {
        "source": "analog-canvas-gallery",
        "entry_id": entry.get("id", ""),
        "title": entry.get("name") or project.get("name", ""),
        "schema_version": project.get("schemaVersion"),
        "top_document": doc.get("name", ""),
        "subdocuments": [d.get("name", "") for i, d in docs.items() if i != top_id],
        "ports": ports_meta,
        "subckt_ports": top_ports,
        "implicit_pins": implicit,
        "dashed_wires": dashed,
        "canvas_orientation": canvas_orient,
        "parse": {
            "instances": n_instances,
            "n_cards": len(card_lines),
            "instance_types": dict(sorted(type_table.items())),
            "unmapped_types": sorted(t for t, tt in type_table.items() if not tt["explicit"]),
            "unmapped_cards": unmapped,
            "devices_without_card": devices_without_card,
            "aux_cards": sorted((_card_at(lines, i).split() or [""])[0] for i in aux_cards),
            "net_aliases": dict(sorted(alias.items())),
            "card_order_fixed": card_order_fixed,
            "pins_unmapped_to_card": unknown_pins,
            "pins_net_from_canvas": pins_net_from_canvas,
            "route_endpoints": n_endpoints,
            "route_endpoints_unresolved": n_unresolved,
            "canvas_group_conflicts": conflicts,
            "label_net_mismatch": label_mismatch,
            "labels_off_anchor": floating,
            "labels_snapped": snapped,
            "unrouted": unrouted,
            "issues": issues,
        },
    }
    if check:
        dr.meta["check"] = check_drawing(dr)
    return dr


# ============================================================================ geometric connectivity
SNAP_GRID = 5.0     # free net labels farther than this many grid steps from their net are left floating


def _nearest_on_net(dr: Drawing, net: str, xy) -> tuple[tuple[float, float], float] | None:
    """Nearest point of `net` (its wire segments and device pins) to `xy`, with the distance."""
    px, py = xy
    best = None
    for w in dr.wires:
        if w.net != net:
            continue
        for k in range(len(w.pts) - 1):
            (x0, y0), (x1, y1) = w.pts[k], w.pts[k + 1]
            dx, dy = x1 - x0, y1 - y0
            ll = dx * dx + dy * dy
            t = 0.0 if ll == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / ll))
            q = (_r(x0 + t * dx), _r(y0 + t * dy))
            d = math.hypot(px - q[0], py - q[1])
            if best is None or d < best[1]:
                best = (q, d)
    for dev in dr.devices.values():
        for p in dev.pins.values():
            if p.net == net:
                d = math.hypot(px - p.x, py - p.y)
                if best is None or d < best[1]:
                    best = ((p.x, p.y), d)
    return best


def _on_seg(px, py, a, b, tol) -> bool:
    (x0, y0), (x1, y1) = a, b
    if not (min(x0, x1) - tol <= px <= max(x0, x1) + tol and min(y0, y1) - tol <= py <= max(y0, y1) + tol):
        return False
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy)
    if n < 1e-12:
        return math.hypot(px - x0, py - y0) <= tol
    return abs((px - x0) * dy - (py - y0) * dx) / n <= tol


def geometric_connectivity(dr: Drawing, tol: float | None = None) -> dict:
    """Net-agnostic reading of the drawing, as a person reads the figure.

    Pieces: device pins, wire polylines, junction dots and label/marker points are joined when a point lies on a
    wire segment (T-joints, ends) or two points coincide; crossing segment interiors do not join. Pieces are then
    joined through the labels/markers attached to them that name the same net (the name a label shows is the
    net it is bound to; markers touching nothing join nothing).

    Returns: unreachable nets (pins of one netlist net in more than one joined group), shorts (one wired piece
    holding pins of several nets), label shorts (a label join merging several nets), label-joined nets, floating
    labels and per-net piece counts.
    """
    tol = dr.unit * 0.25 if tol is None else tol
    cell = max(dr.unit * 4.0, 8 * tol, 1.0)
    uf = _UF()
    points: list[tuple[tuple, float, float]] = []
    for d in dr.devices.values():
        for r, p in d.pins.items():
            points.append((("pin", d.name, r), p.x, p.y))
    for j, (x, y, _n) in enumerate(dr.junctions):
        points.append((("junc", j), x, y))
    for k, lab in enumerate(dr.labels):
        points.append((("lab", k), lab.x, lab.y))
    seg_grid: dict[tuple[int, int], list] = defaultdict(list)
    for i, w in enumerate(dr.wires):
        uf.find(("wire", i))
        for k, (x, y) in enumerate(w.pts):
            points.append((("wire", i), x, y))
        for k in range(len(w.pts) - 1):
            a, b = w.pts[k], w.pts[k + 1]
            gx0, gx1 = int(math.floor((min(a[0], b[0]) - tol) / cell)), int(math.floor((max(a[0], b[0]) + tol) / cell))
            gy0, gy1 = int(math.floor((min(a[1], b[1]) - tol) / cell)), int(math.floor((max(a[1], b[1]) + tol) / cell))
            for gx in range(gx0, gx1 + 1):
                for gy in range(gy0, gy1 + 1):
                    seg_grid[(gx, gy)].append((i, a, b))
    pt_grid: dict[tuple[int, int], list] = defaultdict(list)
    for key, x, y in points:
        uf.find(key)
        g = (int(math.floor(x / cell)), int(math.floor(y / cell)))
        for i, a, b in seg_grid.get(g, ()):
            if key != ("wire", i) and _on_seg(x, y, a, b, tol):
                uf.union(key, ("wire", i))
        pt_grid[g].append((key, x, y))
    for (gx, gy), lst in pt_grid.items():
        near = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                near += pt_grid.get((gx + dx, gy + dy), [])
        for ka, xa, ya in lst:
            for kb, xb, yb in near:
                if ka != kb and abs(xa - xb) <= tol and abs(ya - yb) <= tol:
                    uf.union(ka, kb)

    piece_nets: dict = defaultdict(set)
    pin_piece: dict = {}
    for d in dr.devices.values():
        for r, p in d.pins.items():
            root = uf.find(("pin", d.name, r))
            pin_piece[(d.name, r)] = root
            if p.net:
                piece_nets[root].add(p.net)
    shorts = sorted(sorted(s) for s in piece_nets.values() if len(s) > 1)
    # label joins: pieces showing the same text join (ground markers by their claim name)
    attached_roots = {uf.find(key) for key, _x, _y in points if key[0] != "lab"}
    label_root = {}
    floating = []
    for k, lab in enumerate(dr.labels):
        root = uf.find(("lab", k))
        key = (lab.net or lab.text).strip()
        label_root[k] = (root, key)
        if root not in attached_roots:
            floating.append(lab.text or lab.net)
    juf = _UF()
    for k, (root, key) in label_root.items():
        if root in attached_roots and key:
            juf.union(("piece", root), ("key", key))
    net_groups: dict[str, set] = defaultdict(set)
    net_pieces: dict[str, set] = defaultdict(set)
    for d in dr.devices.values():
        for r, p in d.pins.items():
            if p.net:
                root = pin_piece[(d.name, r)]
                net_pieces[p.net].add(root)
                net_groups[p.net].add(juf.find(("piece", root)))
    unreachable = {n: len(g) for n, g in net_groups.items() if len(g) > 1}
    group_nets: dict = defaultdict(set)
    for n, gs in net_groups.items():
        for g in gs:
            group_nets[g].add(n)
    label_shorts = sorted(sorted(ns) for ns in group_nets.values() if len(ns) > 1)
    label_joined = sorted(n for n, ps in net_pieces.items() if len(ps) > 1 and n not in unreachable)
    return {
        "nets": len(net_groups),
        "unreachable": dict(sorted(unreachable.items())),
        "shorts": shorts,
        "label_shorts": label_shorts,
        "label_joined": label_joined,
        "floating_labels": sorted(floating),
        "pieces": {n: len(ps) for n, ps in sorted(net_pieces.items()) if len(ps) > 1},
    }


def check_drawing(dr: Drawing) -> dict:
    """Per-entry validation: parse coverage, wire geometry and the geometric connectivity check.

    `ok` holds when nothing in `failed` fired: every netlist net reachable, no geometric short (one wired piece
    with pins of several nets) or label short (a same-name join merging several nets), every pin on a net, every
    route endpoint resolved, every card mapped to a device and every device to a card, as many devices as cards,
    and no device instance lost (`meta['parse']['instances']`, when known)."""
    parse = dr.meta.get("parse", {})
    segs = axis = 0
    for w in dr.wires:
        for k in range(len(w.pts) - 1):
            (x0, y0), (x1, y1) = w.pts[k], w.pts[k + 1]
            if abs(x0 - x1) < 1e-9 and abs(y0 - y1) < 1e-9:
                continue
            segs += 1
            axis += abs(x0 - x1) < 1e-6 or abs(y0 - y1) < 1e-6
    pins_without_net = sorted(f"{d.name}.{r}" for d in dr.devices.values() for r, p in d.pins.items() if not p.net)
    geo = geometric_connectivity(dr)
    comps = net_components(dr)
    drawn_nets = dr.nets()
    imp_nets = {n for m in (dr.meta.get("implicit_pins") or {}).values() for n in m.values()}
    n_cards = parse.get("n_cards", len(dr.devices))
    unrouted_nets = {n for grp in parse.get("unrouted", []) for n in grp}
    unresolved = parse.get("route_endpoints_unresolved", 0)
    n_inst = parse.get("instances", len(dr.devices))
    conditions = {
        "unreachable_nets": bool(geo["unreachable"]),
        "shorts": bool(geo["shorts"]),
        "label_shorts": bool(geo["label_shorts"]),
        "pins_without_net": bool(pins_without_net),
        "route_endpoints_unresolved": bool(unresolved),
        "cards_unmapped": bool(parse.get("unmapped_cards")),
        "devices_without_card": bool(parse.get("devices_without_card")),
        "devices_ne_cards": len(dr.devices) != n_cards,
        "devices_lost": len(dr.devices) != n_inst,
    }
    failed = [k for k, bad in conditions.items() if bad]
    return {
        "ok": not failed,
        "failed": failed,
        "devices": len(dr.devices),
        "instances": n_inst,
        "cards": n_cards,
        "cards_unmapped": len(parse.get("unmapped_cards", [])),
        "devices_without_card": len(parse.get("devices_without_card", [])),
        "pins": sum(len(d.pins) for d in dr.devices.values()),
        "pins_without_net": pins_without_net,
        "route_endpoints": parse.get("route_endpoints", 0),
        "route_endpoints_unresolved": unresolved,
        "segments": segs,
        "axis_aligned_share": round(axis / segs, 4) if segs else 1.0,
        "wires": len(dr.wires),
        "labels": dict(Counter(lab.kind for lab in dr.labels)),
        "nets_drawn": len(drawn_nets),
        "implicit_only_nets": sorted(imp_nets - drawn_nets),
        "unreachable_nets": geo["unreachable"],
        "shorts": geo["shorts"],
        "label_shorts": geo["label_shorts"],
        "label_joined_nets": geo["label_joined"],
        "labels_snapped": len(parse.get("labels_snapped", [])),
        "floating_labels": geo["floating_labels"],
        "net_components_gt1": {n: c for n, c in sorted(comps.items()) if c > 1},
        "canvas_group_conflicts": len(parse.get("canvas_group_conflicts", [])),
        "label_net_mismatch": len(parse.get("label_net_mismatch", [])),
        "unrouted_nets": sorted(unrouted_nets),
        "unreachable_explained": sorted(set(geo["unreachable"]) & unrouted_nets),
    }


# ============================================================================ circuits
def full_circuit(dr: Drawing) -> Circuit:
    """The drawing's connectivity with implicit (hidden) pins restored where the role belongs to the kind
    (MOS bulk 'b', controlled-source 'cp'/'cn'); pins are ordered as in netlist.PIN_ROLES."""
    imp = dr.meta.get("implicit_pins") or {}
    devs = []
    for d in dr.devices.values():
        pins = {r: p.net for r, p in d.pins.items()}
        roles = PIN_ROLES.get(d.kind)
        for r, n in (imp.get(d.name) or {}).items():
            if roles and r in roles and r not in pins:
                pins[r] = n
        if roles and set(roles) <= set(pins):
            pins = {**{r: pins[r] for r in roles}, **{r: n for r, n in pins.items() if r not in roles}}
        devs.append(Device(d.name, d.kind, pins, d.model, dict(d.params)))
    ports = sorted({lab.net for lab in dr.labels if lab.kind == "port" and lab.net})
    return Circuit(dr.name, devs, ports)
