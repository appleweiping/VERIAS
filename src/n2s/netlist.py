"""Circuit data model and SPICE / Spectre-style netlist parsing.

Supported syntax
  * Berkeley SPICE: M/Q/R/C/L/D/V/I/E/F/G/H/X cards, '+' continuations, .subckt/.ends,
    .model (to resolve device polarity), comments ('*', ';', '$', '//').
  * Spectre-style instance lines as used by AnalogGenie / Cadence exports:
    ``M0 (d g s b) nmos4``, ``R1 (a b) resistor``, ``I5 (n1 n2 ...) TRANSMISSION_GATE``.
"""
from __future__ import annotations

import contextvars
import re
from contextlib import contextmanager
from dataclasses import dataclass, field
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # annotations only: no import-time dependency on the round-3 modules
    from .eda.names import NameMap
    from .semantics import Canon
    from .spice.ledger import Ledger, Statement

# Round-3 IR skeleton (WP0, refine-logs/ROUND3_PLAN.md §2.2). Every field added below has a round-2-compatible default
# and is read by no round-2 code path, so profile='r2' output is unchanged. Behaviour (filling the fields) belongs to
# the owners: WP-A (front end, flatten, Interface), WP-B (Canon values), WP-C (Interface binding), WP-I (PDK hook).
# Known differences between this skeleton and §2.2, kept on purpose until WP-A/WP-B switch the parser:
#   * Device.name stays a stored field (round-2 identity); §2.2 identity is Device.path with name == '/'.join(path).
#   * Device.model stays the raw model token (str) and Device.params the raw {key: text} dict of round 2; the §2.2
#     targets (model: Canon | None, params: dict[str, Canon]) arrive with WP-A/WP-B; params_raw is the verbatim layer.
#   * Circuit.ports (list of names) and Circuit.subckts (name -> Circuit) keep their round-2 types; the declared
#     interface lives in Circuit.interface, the §2.2 SubcktDef cards are a WP-A migration.


# ----------------------------------------------------------------------------- interface and rails (I2 + I6 body role)
@dataclass(frozen=True)
class PortDecl:
    """One declared (else inferred) top-level port (I2 §4.2)."""
    name: str
    index: int = 0
    direction: str | None = None     # 'in' | 'out' | 'inout' | None
    role: str = "signal"             # 'signal' | 'supply' | 'ground' | 'negsupply' | 'bias' | 'clock'
    source: str = "inferred"         # 'declared' | 'cli' | 'inferred'


@dataclass(frozen=True)
class RailDecl:
    """One rail of the interface (I2 §3.5 railspec rows; I6 R0 body role)."""
    net: str
    kind: str                        # 'ground' | 'supply' | 'negsupply' | 'body'
    source: str = "name_list"        # 'node0' | 'global' | 'declared' | 'i2_spec' | 'name_list' | 'R0' | 'R1' | 'R3'
    domain: str | None = None        # supply domain name (inferred supplies keep their own name)


@dataclass
class Interface:
    """Fixed port bindings and rails of a circuit (§2.2). Always present on a Circuit; empty in round 2."""
    ports: list = field(default_factory=list)            # list[PortDecl]; top_ports == interface.ports
    rails: dict = field(default_factory=dict)            # net -> RailDecl
    ground: str = "0"
    aliases: dict = field(default_factory=dict)          # parser-applied (dialect ground aliases, .connect)
    ground_alias: str | None = None                      # declared global ground shown by an 'alias' cell
    supply_alias: str | None = None                      # declared global supply shown by an 'alias' cell
    dialect: str = "spice"
    source: str = "inferred"                             # 'declared' | 'inferred' | 'mixed'


# ----------------------------------------------------------------------------- cards, hierarchy
@dataclass
class ModelCard:
    """A parsed `.model` card (C1 item; §2.2)."""
    name: str
    type: str
    level: str | None = None
    params_raw: dict = field(default_factory=dict)       # verbatim {key: text}
    params: dict = field(default_factory=dict)           # {key: Canon}


@dataclass
class SubcktDef:
    """A `.subckt` definition kept after flatten (black boxes, hierarchy; undrawn ones compare as C1 cards)."""
    name: str
    ports: tuple = ()
    defaults: dict = field(default_factory=dict)         # {key: Canon} from the .subckt line
    local_params: dict = field(default_factory=dict)     # {key: Canon} from .param inside the body
    body: list = field(default_factory=list)             # list[Device]
    drawn: bool = False


@dataclass
class HInst:
    """One node of the instance tree with its per-instance parameter binding (I8 §4.2, I6 §4.9 instance level)."""
    path: tuple
    cell: str
    portmap: dict = field(default_factory=dict)          # subckt port -> outer net
    params_inst: dict = field(default_factory=dict)      # instance overrides, raw
    env_resolved: dict = field(default_factory=dict)     # resolved parameter environment
    m: Decimal = Decimal(1)
    children: list = field(default_factory=list)         # child paths


# ----------------------------------------------------------------------------- model
PIN_ROLES = {
    "nmos": ("d", "g", "s", "b"),
    "pmos": ("d", "g", "s", "b"),
    "npn": ("c", "b", "e"),
    "pnp": ("c", "b", "e"),
    "res": ("p", "n"),
    "cap": ("p", "n"),
    "ind": ("p", "n"),
    "diode": ("a", "k"),
    "vsrc": ("p", "n"),
    "isrc": ("p", "n"),
    "vcvs": ("p", "n", "cp", "cn"),
    "vccs": ("p", "n", "cp", "cn"),
    "cccs": ("p", "n"),
    "ccvs": ("p", "n"),
}
TWO_TERMINAL = {"res", "cap", "ind", "diode", "vsrc", "isrc", "cccs", "ccvs"}
SYMMETRIC_2T = {"res", "cap", "ind"}  # pin order irrelevant

GROUND_NAMES = {"0", "gnd", "gnd!", "vss", "vss!", "avss", "dvss", "vgnd", "agnd", "dgnd", "vssa", "gnda", "vee", "vneg", "vnb"}
SUPPLY_NAMES = {"vdd", "vdd!", "vcc", "avdd", "dvdd", "vdda", "vpwr", "vdd1", "vdd2", "vddh", "vddl", "vpos", "vpb", "vccd", "vdd_a"}


@dataclass
class Device:
    name: str
    kind: str                      # see PIN_ROLES keys, or 'subckt'
    pins: dict                     # role -> net (insertion ordered)
    model: str = ""
    params: dict = field(default_factory=dict)
    # --- round-3 IR fields (§2.2; WP0 skeleton, filled by WP-A/WP-B; unused by round-2 code) ---
    path: tuple = ()               # identity (instance path); () = not set (round-2 parser)
    letter: str = ""               # original element letter, for exact re-emission
    spiceprefix: str = ""          # e.g. 'X' for an X-called PDK MOS
    pin_names: tuple | None = None   # subckt / blackbox port names, in order
    params_raw: dict = field(default_factory=dict)     # verbatim {key: text}; authoritative for emission
    param_scope: dict = field(default_factory=dict)    # key -> '<expr>@<inst_path>' provenance for flattened scopes
    pin_params: dict = field(default_factory=dict)     # role -> frozenset of pin-attached records (ad/pd/nrd, as/ps/nrs)
    mult: Decimal = Decimal(1)     # effective multiplicity: m x X-level m along the path
    refs: dict = field(default_factory=dict)           # typed relations: {'ctrl': DevRef} | {'l': [...], 'k': Canon} | ...
    expr: str | None = None        # B / VALUE expression (opaque; references extracted)
    oriented: bool = False         # derived: terminal order is semantic (K member, ic=, branch-current reference)
    kind_source: str = ""          # model_card | keyword | registry | part_table | heuristic | drawing
    dialect: str | None = None     # statement dialect; None = round-2 parser
    src: str | None = None         # ledger statement id
    blackbox: bool = False         # opaque-but-exact elements
    generic: bool = False

    def nets(self):
        return list(self.pins.values())


@dataclass
class Circuit:
    name: str
    devices: list
    ports: list = field(default_factory=list)
    subckts: dict = field(default_factory=dict)   # name -> Circuit (definitions, if present)
    # --- round-3 IR fields (§2.2; WP0 skeleton, filled by WP-A/WP-C/WP-I; unused by round-2 code) ---
    title: str | None = None                      # human title; never enters a prompt
    interface: Interface = field(default_factory=Interface)   # always present; empty in round 2
    net_origin: dict = field(default_factory=dict)            # net -> 'user' | 'hier' | 'generated'
    models: dict = field(default_factory=dict)                # name -> ModelCard (C1)
    params: dict = field(default_factory=dict)                # .param: qualified name -> Canon (C1)
    globals: set = field(default_factory=lambda: {"0"})       # {'0'} | .global | dialect globals ('!')
    options: dict = field(default_factory=dict)               # applied options (parhier)
    sim_context: dict = field(default_factory=dict)           # temp / tnom
    directives: list = field(default_factory=list)            # C2 kept_verbatim Statements, in order
    hierarchy: dict = field(default_factory=dict)             # path tuple -> HInst
    ledger: Ledger | None = None                              # spice.ledger.Ledger (WP-A)
    dialect: str | None = None                                # None = round-2 parser
    name_map: NameMap | None = None                           # eda.names.NameMap (WP-E)
    legacy_names: dict = field(default_factory=dict)          # round-2 spellings for saved-intent replay
    requires: set = field(default_factory=set)                # flags, e.g. {'func'}, {'K'}
    meta: dict = field(default_factory=dict)                  # source, pdk, pdk_version, condition

    # --- queries -------------------------------------------------------------
    def nets(self):
        out = []
        seen = set()
        for d in self.devices:
            for n in d.pins.values():
                if n not in seen:
                    seen.add(n)
                    out.append(n)
        return out

    def net_degree(self):
        deg = {}
        for d in self.devices:
            for n in d.pins.values():
                deg[n] = deg.get(n, 0) + 1
        return deg

    def device(self, name):
        for d in self.devices:
            if d.name == name:
                return d
        raise KeyError(name)

    def ground_nets(self):
        return [n for n in self.nets() if is_ground(n)]

    def supply_nets(self):
        return [n for n in self.nets() if is_supply(n)]

    def to_spice(self) -> str:
        """Serialize as Berkeley-SPICE-like text (pins in canonical role order)."""
        lines = [f"* {self.name}"]
        for d in self.devices:
            nets = " ".join(d.pins.values())
            if d.kind in ("nmos", "pmos"):
                lines.append(f"{_prefixed(d.name, 'M')} {nets} {d.kind.upper()}")
            elif d.kind in ("npn", "pnp"):
                lines.append(f"{_prefixed(d.name, 'Q')} {nets} {d.kind.upper()}")
            elif d.kind == "subckt":
                lines.append(f"{_prefixed(d.name, 'X')} {nets} {d.model}")
            else:
                letter = {"res": "R", "cap": "C", "ind": "L", "diode": "D", "vsrc": "V", "isrc": "I",
                          "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H"}[d.kind]
                val = d.params.get("value", "")
                lines.append(f"{_prefixed(d.name, letter)} {nets} {val}".rstrip())
        lines.append(".end")
        return "\n".join(lines)


def _prefixed(name, letter):
    return name if name[:1].upper() == letter else letter + name


_RAILS = contextvars.ContextVar("n2s_rails", default=(frozenset(), frozenset()))


@contextmanager
def rail_context(supply=(), ground=()):
    """Within this context, nets in `supply`/`ground` are treated as rails by the generator
    (e.g. an LDO's VIN declared as the supply by the LLM intent). Metrics are computed outside it."""
    tok = _RAILS.set((frozenset(supply), frozenset(ground)))
    try:
        yield
    finally:
        _RAILS.reset(tok)


def is_ground_by_name(net: str) -> bool:
    return net.lower() in GROUND_NAMES


def is_supply_by_name(net: str) -> bool:
    n = net.lower()
    return n in SUPPLY_NAMES or bool(re.fullmatch(r"(a|d)?vdd[a-z0-9_]*!?", n)) or bool(re.fullmatch(r"vcc[a-z0-9_]*", n))


def is_ground(net: str) -> bool:
    return is_ground_by_name(net) or net in _RAILS.get()[1]


def is_supply(net: str) -> bool:
    return (is_supply_by_name(net) or net in _RAILS.get()[0]) and net not in _RAILS.get()[1]


# ----------------------------------------------------------------------------- parsing
_SPECTRE_RE = re.compile(r"^\s*([A-Za-z_][\w\.\[\]<>]*)\s*\(([^)]*)\)\s*([A-Za-z_][\w]*)\s*(.*)$")

SPECTRE_MODEL_KIND = {
    "nmos4": "nmos", "nmos": "nmos", "nch": "nmos", "nfet": "nmos", "nmos3": "nmos",
    "pmos4": "pmos", "pmos": "pmos", "pch": "pmos", "pfet": "pmos", "pmos3": "pmos",
    "resistor": "res", "res": "res", "capacitor": "cap", "cap": "cap", "inductor": "ind", "ind": "ind",
    "npn": "npn", "pnp": "pnp", "diode": "diode", "vsource": "vsrc", "isource": "isrc",
    "vcvs": "vcvs", "vccs": "vccs", "cccs": "cccs", "ccvs": "ccvs",
}


def _mos_polarity(model: str, models: dict) -> str:
    m = model.lower()
    if m in models:
        return models[m]
    if m in SPECTRE_MODEL_KIND and SPECTRE_MODEL_KIND[m] in ("nmos", "pmos"):
        return SPECTRE_MODEL_KIND[m]
    # heuristics: sky130_fd_pr__pfet_01v8, pch_lvt, PMOS, p18, etc.
    if re.search(r"(^|_|\b)(p|pmos|pfet|pch)", m) and not re.search(r"(^|_|\b)(n|nmos|nfet|nch)", m):
        return "pmos"
    if "pmos" in m or "pfet" in m or "pch" in m:
        return "pmos"
    return "nmos"


def _bjt_polarity(model: str, models: dict) -> str:
    m = model.lower()
    if m in models:
        return models[m]
    return "pnp" if "pnp" in m else "npn"


def _join_continuations(text: str):
    out = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        s = line.lstrip()
        if s.startswith("*") or s.startswith("//"):
            continue
        # strip inline comments
        for tok in (";", "$ ", "//"):
            idx = line.find(tok)
            if idx > 0:
                line = line[:idx]
        if s.startswith("+") and out:
            out[-1] += " " + s[1:].strip()
        else:
            out.append(line.strip())
    return out


def parse_netlist(text: str, name: str = "circuit", flatten: bool = False) -> Circuit:
    """Parse SPICE or Spectre-style netlist text into a Circuit (top level)."""
    lines = _join_continuations(text)
    models = {}
    for l in lines:
        t = l.split()
        if t and t[0].lower() == ".model" and len(t) >= 3:
            typ = t[2].lower().split("(")[0]
            if typ in ("nmos", "pmos", "npn", "pnp"):
                models[t[1].lower()] = typ
            elif typ in ("d",):
                models[t[1].lower()] = "diode"

    top = Circuit(name=name, devices=[])
    stack = [top]
    for l in lines:
        t = l.split()
        if not t:
            continue
        kw = t[0].lower()
        if kw == ".subckt":
            sub = Circuit(name=t[1], devices=[], ports=[p for p in t[2:] if "=" not in p])
            top.subckts[t[1]] = sub
            stack.append(sub)
            continue
        if kw == ".ends":
            if len(stack) > 1:
                stack.pop()
            continue
        if kw.startswith(".") or kw in ("end", "simulator", "global", "include", "parameters"):
            continue
        dev = _parse_device_line(l, models)
        if dev is not None:
            stack[-1].devices.append(dev)
    if not any(l.lower().startswith("simulator lang=spectre") for l in lines):
        for scope in [top, *top.subckts.values()]:     # SPICE node names are case-insensitive
            _canon_case(scope)
    if flatten and top.subckts:
        top = flatten_circuit(top)
    _uniquify_names(top)
    return top


def _canon_case(c: Circuit):
    """Within one scope, spell every net like its first occurrence (ports first), so D1/d1 are one node.
    Netlists without case collisions are unchanged."""
    first = {}

    def canon(n):
        return first.setdefault(n.lower(), n)

    c.ports = [canon(p) for p in c.ports]
    for d in c.devices:
        d.pins = {r: canon(n) for r, n in d.pins.items()}


def _parse_params(tokens):
    params, rest = {}, []
    for tok in tokens:
        if "=" in tok:
            k, v = tok.split("=", 1)
            params[k.lower()] = v
        else:
            rest.append(tok)
    return params, rest


def _parse_device_line(line: str, models: dict):
    m = _SPECTRE_RE.match(line)
    if m:  # Spectre-style
        inst, nets, model, tail = m.group(1), m.group(2).split(), m.group(3), m.group(4)
        params, _ = _parse_params(tail.split())
        kind = SPECTRE_MODEL_KIND.get(model.lower())
        if kind is None:
            if model.lower() in models:
                kind = models[model.lower()]
            else:
                kind = "subckt"
        return _make_device(inst, kind, nets, model, params)

    t = line.split()
    inst = t[0]
    letter = inst[0].upper()
    params, rest = _parse_params(t[1:])
    try:
        if letter == "M":
            nets, model = rest[:4], (rest[4] if len(rest) > 4 else "nmos")
            if len(rest) == 4:  # 3-terminal form 'M1 d g s MODEL'
                nets, model = rest[:3] + [rest[2]], rest[3]
            return _make_device(inst, _mos_polarity(model, models), nets, model, params)
        if letter == "Q":
            nets = rest[:3]
            model = rest[3] if len(rest) > 3 else "npn"
            if len(rest) > 4 and rest[4].lower() in models:  # substrate node given
                model = rest[4]
            return _make_device(inst, _bjt_polarity(model, models), nets, model, params)
        if letter in "RCL":
            kind = {"R": "res", "C": "cap", "L": "ind"}[letter]
            if len(rest) > 2:
                params.setdefault("value", rest[2])
            return _make_device(inst, kind, rest[:2], "", params)
        if letter == "D":
            return _make_device(inst, "diode", rest[:2], rest[2] if len(rest) > 2 else "D", params)
        if letter in "VI":
            val = " ".join(rest[2:])
            if val:
                params.setdefault("value", val)
            return _make_device(inst, "vsrc" if letter == "V" else "isrc", rest[:2], "", params)
        if letter in "EG":
            if len(rest) > 4:
                params.setdefault("value", rest[4])
            return _make_device(inst, "vcvs" if letter == "E" else "vccs", rest[:4], "", params)
        if letter in "FH":
            params.setdefault("ctrl", rest[2] if len(rest) > 2 else "")
            if len(rest) > 3:
                params.setdefault("value", rest[3])
            return _make_device(inst, "cccs" if letter == "F" else "ccvs", rest[:2], "", params)
        if letter == "X":
            return _make_device(inst, "subckt", rest[:-1], rest[-1], params)
    except (IndexError, ValueError):
        return None
    return None


def _make_device(inst, kind, nets, model, params):
    if kind == "subckt":
        pins = {f"p{i}": n for i, n in enumerate(nets)}
    else:
        roles = PIN_ROLES[kind]
        nets = list(nets)
        if kind in ("nmos", "pmos") and len(nets) == 3:
            nets = nets + [nets[2]]
        if len(nets) < len(roles):
            return None
        pins = {r: n for r, n in zip(roles, nets)}
    return Device(name=inst, kind=kind, pins=pins, model=model, params=params)


def _uniquify_names(c: Circuit):
    seen = {}
    for d in c.devices:
        if d.name in seen:
            seen[d.name] += 1
            d.name = f"{d.name}_{seen[d.name]}"
        else:
            seen[d.name] = 0


def flatten_circuit(c: Circuit, sep: str = ".") -> Circuit:
    """Inline subcircuit instances whose definitions are present (recursive)."""
    out = Circuit(name=c.name, devices=[], ports=list(c.ports))

    def expand(dev: Device, prefix: str, netmap: dict, depth: int):
        if dev.kind == "subckt" and dev.model in c.subckts and depth < 16:
            sub = c.subckts[dev.model]
            outer = list(dev.pins.values())
            local = {p: netmap.get(o, o) for p, o in zip(sub.ports, outer)}
            for sd in sub.devices:
                new_map = {}
                for role, n in sd.pins.items():
                    new_map[n] = local.get(n, n if (is_ground(n) or is_supply(n)) else f"{prefix}{dev.name}{sep}{n}")
                sd2 = Device(name=f"{prefix}{dev.name}{sep}{sd.name}", kind=sd.kind,
                             pins={r: new_map[n] for r, n in sd.pins.items()}, model=sd.model, params=dict(sd.params))
                expand(sd2, "", {}, depth + 1)
        else:
            out.devices.append(Device(name=dev.name, kind=dev.kind,
                                      pins={r: netmap.get(n, n) for r, n in dev.pins.items()},
                                      model=dev.model, params=dict(dev.params)))

    for d in c.devices:
        expand(d, "", {}, 0)
    return out


def load_analoggenie_jsonl(path: str):
    """Yield (idx, caption, Circuit) from the AnalogGenie-format jsonl shipped with Masala-CHAI."""
    import json
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            row = json.loads(line)
            msgs = row["messages"]
            caption = next(m["content"] for m in msgs if m["role"] == "user")
            net = next(m["content"] for m in msgs if m["role"] == "assistant")
            yield i, caption, parse_netlist(net, name=f"ag{i:04d}")
