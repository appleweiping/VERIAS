"""Circuit data model and SPICE / Spectre-style netlist parsing.

Round 3 (WP-A, ROUND3_PLAN.md §2.2, I7 §4.1-4.5): `parse_netlist` delegates to the strict front end in `n2s.spice`
(lexer -> grammar -> params -> ledger). Every physical line has exactly one owner statement in `Circuit.ledger`;
unsupported input is rejected with `file:line` (one UnsupportedNetlistError listing every rejected statement in strict
mode, the default); nothing is dropped silently.

Profiles and value types (lead decision K3):
  * parse_netlist(text, name)                     strict round-3 front end; Device.model / Device.params keep the
                                                  round-2 types (str / {key: str}); flattened parameters hold the
                                                  evaluated literal, `params_raw` the verbatim text.
  * parse_netlist(text, name, profile='r3')       the same front end with `model: Canon | None` and
                                                  `params: {key: Canon}` (§2.2).
  * parse_netlist(text, name, profile='r2')       the round-2 parser, verbatim (bit-identical round-2 regression).
`load_analoggenie_jsonl` keeps profile='r2' by default (AnalogGenie benchmark of the round-2 engine).
`flatten_circuit` dispatches on the circuit: a round-2 parse (no ledger, no statement dialect) is flattened by the
round-2 code, a round-3 parse by the scoped flatten (§2.2: Device.path includes the device name; hierarchy keyed by
path tuples; '/'-joined names; instance parameters, `m`, `.global`, local rail names stay local, black boxes,
`legacy_names` with the round-2 spelling).
`Circuit.to_spice()` keeps the round-2 text for round-2 circuits; round-3 circuits are written by
`eda.spice_out.write_spice` (WP-E) when implemented, else by an interim writer with `*n2s:map` name pragmas so that
`parse(c.to_spice())` restores every instance name. `topology_view(c)` is the frozen round-2 prompt text.

Supported syntax: see `n2s.spice.grammar` (SPICE element letters, generic boxes, Spectre instance syntax, directives).
"""
from __future__ import annotations

import contextvars
import hashlib
import re
from contextlib import contextmanager
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # annotations only: no import-time dependency on the round-3 modules
    from .eda.names import NameMap
    from .semantics import Canon
    from .spice.ledger import Ledger, Statement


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
    """A `.subckt` definition kept after flatten (black boxes, hierarchy; undrawn ones compare as C1 cards).
    The front end stores definitions as `SubcktCell` (a Circuit with these fields), which keeps the round-2 readers
    of `Circuit.subckts` (`.devices`, `.ports`) working."""
    name: str
    ports: tuple = ()
    defaults: dict = field(default_factory=dict)         # {key: Canon} from the .subckt line
    local_params: dict = field(default_factory=dict)     # {key: Canon} from .param inside the body
    body: list = field(default_factory=list)             # list[Device]
    drawn: bool = False


_HINST_ALIASES = {"params": "params_inst", "ports": "portmap", "env": "env_resolved"}


@dataclass
class HInst:
    """One node of the instance tree with its per-instance parameter binding (I8 §4.2, I6 §4.9 instance level).
    Mapping-style access is supported for the I6/I8 readers: h['cell'], h['params'] (= params_inst), h['ports']."""
    path: tuple
    cell: str
    portmap: dict = field(default_factory=dict)          # subckt port -> outer net
    params_inst: dict = field(default_factory=dict)      # instance overrides, raw
    env_resolved: dict = field(default_factory=dict)     # resolved parameter environment {name: Decimal | raw text}
    m: Decimal = Decimal(1)
    children: list = field(default_factory=list)         # child paths
    devices: list = field(default_factory=list)          # leaf device paths owned directly by this instance

    def __getitem__(self, key):
        k = _HINST_ALIASES.get(key, key)
        try:
            return getattr(self, k)
        except AttributeError:
            raise KeyError(key) from None

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default


class PathDict(dict):
    """{path tuple: HInst}. Keys are path tuples (§2.2, lead decision K1); lookups also accept the '/'-joined string
    ('X1', 'X1/X2') for readers that address instances by name."""

    @staticmethod
    def _k(key):
        if isinstance(key, str):
            return tuple(key.split("/"))
        return key

    def __getitem__(self, key):
        return dict.__getitem__(self, self._k(key))

    def __contains__(self, key):
        return dict.__contains__(self, self._k(key))

    def get(self, key, default=None):
        return dict.get(self, self._k(key), default)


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
# I2 §4.2: GROUND_NAMES split into true grounds and negative supplies. `is_ground` keeps the round-2 union (profile
# 'r2'); round-3 code asks `rail_kind` / `is_true_ground` / `is_neg_supply`.
NEG_SUPPLY = frozenset({"vee", "vneg", "vnb"})
TRUE_GROUND = frozenset(GROUND_NAMES - NEG_SUPPLY)


@dataclass
class Device:
    name: str
    kind: str                      # see PIN_ROLES keys, or 'subckt'
    pins: dict                     # role -> net (insertion ordered)
    model: str = ""
    params: dict = field(default_factory=dict)
    # --- round-3 IR fields (§2.2; filled by the strict front end; unused by round-2 code) ---
    path: tuple = ()               # identity (instance path incl. the device name); () = not set (round-2 parser)
    letter: str = ""               # original element letter, for exact re-emission
    spiceprefix: str = ""          # e.g. 'X' for an X-called PDK MOS
    pin_names: tuple | None = None   # subckt / blackbox port names, in order
    params_raw: dict = field(default_factory=dict)     # verbatim source text; specialized_params emit bound values
    param_scope: dict = field(default_factory=dict)    # key -> '<expr>@<inst_path>' provenance for flattened scopes
    specialized_params: set = field(default_factory=set)  # bound leaf keys whose expression cannot use deck globals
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
    # --- round-3 IR fields (§2.2; filled by the strict front end / WP-C / WP-I; unused by round-2 code) ---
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
        ground = _is_ground_r2 if _is_r2_circuit(self) else is_ground_r3
        return [n for n in self.nets() if ground(n)]

    def supply_nets(self):
        return [n for n in self.nets() if is_supply(n)]

    def to_spice(self) -> str:
        """Serialize as SPICE text. Round-2 circuits (no ledger, no statement dialect): the round-2 text, unchanged.
        Round-3 circuits: eda.spice_out.write_spice (WP-E) when implemented, else the interim writer with
        '*n2s:map' name pragmas, so that parse_netlist(c.to_spice()) restores every instance name (I7 §4.3, §4.5)."""
        if _is_r2_circuit(self):
            return _to_spice_r2(self)
        try:
            from .eda.spice_out import write_spice
            return write_spice(self)
        except NotImplementedError:
            return _write_spice_interim(self)

    @property
    def top_ports(self):
        return list(self.interface.ports)


@dataclass
class SubcktCell(Circuit):
    """A `.subckt` definition as parsed by the strict front end: a Circuit (round-2 readers use `.devices`, `.ports`)
    carrying the §2.2 SubcktDef fields."""
    defaults: dict = field(default_factory=dict)         # {key: text | Canon} from the .subckt line
    local_params: dict = field(default_factory=dict)     # {key: text | Canon} from .param inside the body
    drawn: bool = False

    @property
    def body(self):
        return self.devices


def _to_spice_r2(self) -> str:
    """Round-2 Circuit.to_spice body (verbatim)."""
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
    (e.g. an LDO's VIN declared as the supply by the LLM intent). Metrics are computed outside it.

    Deprecated shim (I6 §4.2): the round-2 ContextVar behaviour is unchanged (profile 'r2'); the context value is
    the explicit RoleMap built by `roles.from_rail_context` (WP-H) when that is implemented, else None. Round-3 code
    passes the RoleMap as an argument instead of reading ambient state."""
    tok = _RAILS.set((frozenset(supply), frozenset(ground)))
    try:
        yield _rolemap_for(supply, ground)
    finally:
        _RAILS.reset(tok)


def _rolemap_for(supply, ground):
    try:
        from .roles import from_rail_context
        return from_rail_context(supply, ground)
    except NotImplementedError:
        return None
    except Exception:  # noqa: BLE001 - the shim must never change round-2 behaviour
        return None


def current_rails():
    """(supply, ground) frozensets of the innermost rail_context (empty outside one)."""
    return _RAILS.get()


def is_ground_by_name(net: str) -> bool:
    """Frozen legacy ground names; R3 role inference uses its explicit helper."""
    return net.lower() in GROUND_NAMES


def is_ground_by_name_r3(net: str) -> bool:
    # round 5: grounds match by pattern like supplies do (vss_ota, gnd_core next to vdd_ota); was the exact list only
    n = net.lower()
    return n in GROUND_NAMES or bool(re.fullmatch(r"(a|d)?(vss|gnd)[a-z0-9_]*!?", n))


def is_supply_by_name(net: str) -> bool:
    n = net.lower()
    return n in SUPPLY_NAMES or bool(re.fullmatch(r"(a|d)?vdd[a-z0-9_]*!?", n)) or bool(re.fullmatch(r"vcc[a-z0-9_]*", n))


def is_ground(net: str) -> bool:
    return is_ground_by_name(net) or net in _RAILS.get()[1]


def is_ground_r3(net: str) -> bool:
    return is_ground_by_name_r3(net) or net in _RAILS.get()[1]


def _is_ground_r2(net: str) -> bool:
    """Frozen round-2 names, including its existing explicit rail context."""
    return net.lower() in GROUND_NAMES or net in _RAILS.get()[1]


def is_supply(net: str) -> bool:
    return (is_supply_by_name(net) or net in _RAILS.get()[0]) and net not in _RAILS.get()[1]


def is_true_ground(net: str) -> bool:
    """Node 0 and the ground names (I2 §4.2; negative supplies excluded)."""
    return net.lower() in TRUE_GROUND


def is_neg_supply(net: str) -> bool:
    """Negative-supply names (vee, vneg, vnb; I2 §3.5 railspec row 'negative supply')."""
    return net.lower() in NEG_SUPPLY


def rail_kind(net: str, iface: Interface | None = None):
    """'ground' | 'supply' | 'negsupply' | 'body' | None: the interface's rail declaration first, then node 0 and the
    name lists (TRUE_GROUND, NEG_SUPPLY, supply names). Never reads the ambient rail_context."""
    if iface is not None and net in (iface.rails or {}):
        return iface.rails[net].kind
    if iface is not None and net == iface.ground:
        return "ground"
    if is_true_ground(net):
        return "ground"
    if is_neg_supply(net):
        return "negsupply"
    if is_supply_by_name(net):
        return "supply"
    return None


# ============================================================================= round-2 parser (verbatim, profile='r2')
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


def _parse_netlist_r2(text: str, name: str = "circuit", flatten: bool = False) -> Circuit:
    """Parse SPICE or Spectre-style netlist text into a Circuit (top level). Round-2 parser, verbatim."""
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


def _flatten_circuit_r2(c: Circuit, sep: str = ".") -> Circuit:
    """Inline subcircuit instances whose definitions are present (recursive). Round-2 flatten, verbatim."""
    out = Circuit(name=c.name, devices=[], ports=list(c.ports))

    def expand(dev: Device, prefix: str, netmap: dict, depth: int):
        if dev.kind == "subckt" and dev.model in c.subckts and depth < 16:
            sub = c.subckts[dev.model]
            outer = list(dev.pins.values())
            local = {p: netmap.get(o, o) for p, o in zip(sub.ports, outer)}
            for sd in sub.devices:
                new_map = {}
                for role, n in sd.pins.items():
                    new_map[n] = local.get(n, n if (_is_ground_r2(n) or is_supply(n)) else f"{prefix}{dev.name}{sep}{n}")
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


def _is_r2_circuit(c) -> bool:
    """True for a circuit from the round-2 parser (or built by round-2 code): no ledger and no statement dialect."""
    if getattr(c, "ledger", None) is not None or getattr(c, "dialect", None) is not None:
        return False
    for d in c.devices:
        if getattr(d, "dialect", None) is not None:
            return False
    for s in (getattr(c, "subckts", {}) or {}).values():
        if getattr(s, "ledger", None) is not None or getattr(s, "dialect", None) is not None:
            return False
        for d in getattr(s, "devices", []) or []:
            if getattr(d, "dialect", None) is not None:
                return False
    return True


# ============================================================================= round-3 front end
_PARSE_DEFAULTS = {"strict": True, "title": None, "dialect": "auto", "base_dir": None, "search_path": (),
                   "allow_blackbox": False, "restore_names": True, "registry": None, "file": None,
                   "duplicates": "reject", "ground_aliases": True}


def parse_netlist(text: str, name: str = "circuit", flatten: bool = False, strict: bool = True, title=None,
                  dialect: str = "auto", base_dir=None, search_path=(), allow_blackbox: bool = False,
                  restore_names: bool = True, *, profile: str | None = None, registry=None,
                  file: str | None = None, duplicates: str = "reject", ground_aliases: bool = True) -> Circuit:
    """Parse a SPICE deck (or fragment) into a Circuit (I7 §4.2 API).

    strict        True: every unsupported statement is rejected and ONE UnsupportedNetlistError lists them all
                  ('file:line: reason: raw'); False: the Circuit is returned with the rejections in its ledger
                  (`ledger.complete` False) and without the rejected devices.
    title         None (library default, fragment semantics: no title line) | False (same, explicit) | True (line 1 is
                  the title) | 'auto' (line 1 is the title if it is a comment or does not parse; a first line that
                  parses as a valid statement raises TitleAmbiguityError in strict mode).
    dialect       'auto' | 'spice' | 'ngspice' | 'hspice' | 'ltspice' | 'spectre' | 'spectre_inst'.
    flatten       expand subcircuit instances (scoped parameters, m, .global, black boxes, '/' paths, hierarchy).
    base_dir, search_path   where .include / .lib files are resolved (cycle guard).
    allow_blackbox          flatten: an instance of an undefined subckt becomes a recorded black box.
    restore_names           apply '*n2s:map' pragmas (names written by eda.spice_out / the interim writer).
    profile       None: round-2 value types (str); 'r3': Canon values (§2.2); 'r2': the round-2 parser, verbatim.
    duplicates    'reject' (default): a duplicate instance name in a scope rejects the statement; 'rename': the
                  round-2 policy (second occurrence renamed <name>_<k>), recorded on the statement (AnalogGenie loader).
    registry      PDK primitive lookup `registry(model) -> (kind, pin_order[, n_optional]) | None`; default
                  pdk.lookup (WP-I) when implemented, else the interim rules in spice.grammar; False disables it.
    """
    if profile == "r2":
        given = {"strict": strict, "title": title, "dialect": dialect, "base_dir": base_dir,
                 "search_path": search_path, "allow_blackbox": allow_blackbox, "restore_names": restore_names,
                 "registry": registry, "file": file, "duplicates": duplicates, "ground_aliases": ground_aliases}
        odd = sorted(k for k, v in given.items() if v != _PARSE_DEFAULTS[k])
        if odd:
            raise ValueError(f"profile='r2' is the round-2 parser; it takes no {odd}")
        return _parse_netlist_r2(text, name, flatten)
    if profile not in (None, "r3"):
        raise ValueError(f"unknown profile {profile!r} (None, 'r2' or 'r3')")
    translated = None
    if dialect in ("auto", "spectre"):
        from .spice.spectre import looks_like_spectre, spectre_to_spice
        if looks_like_spectre(text):         # round 5: Cadence Spectre decks (ALIGN CircuitsDatabase), line for line
            translated = spectre_to_spice(text, strict=strict, source=file or "<input>", registry=registry)
            text, dialect = translated, "spice"
    deck = _Deck(text, name, strict=strict, title=title, dialect=dialect, base_dir=base_dir, search_path=search_path,
                 registry=registry, file=file or "<input>", restore_names=restore_names, duplicates=duplicates)
    if translated or not ground_aliases:
        deck.ground_aliases = ()             # Spectre has no gnd == 0 alias: a net named GND stays GND; cards written
                                             # from a circuit carry its canonical names (ground_aliases=False)
    c = deck.build()
    if translated is not None:
        c.meta["spectre_translation"] = {"source_dialect": "spectre", "parsed_dialect": "spice",
                                        "source_sha256": translated.source_sha256,
                                        "source_text": translated.source_text,
                                        "source_trace": translated.source_trace,
                                        "excluded_statements": [{"line": line, "raw": raw}
                                                                for line, raw in translated.dropped]}
        if translated.dropped:
            # A lenient translated parse may retain an audited exclusion, but
            # cannot advertise the strict complete-source ledger contract.
            rejected = dict(translated.dropped)
            for statement in c.ledger.statements:
                if statement.line in rejected:
                    statement.raw = rejected[statement.line]
                    statement.dialect = "spectre"
                    statement.disposition = "rejected"
                    statement.reason = "excluded unsupported Spectre statement during lenient translation"
            c.ledger.complete = False
    if flatten and (c.subckts or any(d.kind == "subckt" for d in c.devices)):
        c = _flatten_r3(c, allow_blackbox=allow_blackbox, strict=strict, legacy_sep="_")
    if profile == "r3":
        to_canon(c)
    return c


def parse_deck(path, **kw) -> Circuit:
    """Parse a deck file: title='auto', base_dir = the file's folder, file name in every ledger record."""
    p = Path(path)
    kw.setdefault("title", "auto")
    kw.setdefault("base_dir", p.parent)
    kw.setdefault("file", str(p))
    return parse_netlist(p.read_text(errors="replace"), kw.pop("name", p.stem), **kw)


def parse_top(text: str, name: str, *, top: str | None = None, **kw) -> Circuit:
    """Parse a (possibly hierarchical) deck and return its flattened top cell with the declared interface filled
    (I2 §4.3: the parser fills Circuit.interface for the chosen top cell). The top cell is `top`, else the deck's
    top-level devices if any, else the subckt that no other subckt instantiates, preferring the one named like
    `name`, else the last defined (the datasets.load_spice_top rule)."""
    allow_bb = kw.pop("allow_blackbox", False)
    strict = kw.get("strict", True)
    profile = kw.pop("profile", None)
    keep = kw.pop("keep_cells", None)
    keep = keep_cells_of(text) if keep is None else set(keep)
    c = parse_netlist(text, name, flatten=False, **kw)
    aliases = dict(getattr(c.interface, "aliases", None) or {})
    pin_dirs = c.meta.get("pin_dirs", {})
    if top is None and c.devices:
        flat = _flatten_r3(c, allow_blackbox=allow_bb, strict=strict, legacy_sep="_", keep_cells=keep) \
            if c.subckts else c
        # round 7 (generality): top-level devices with ports declared by xschem's '**.subckt' comment / pin directives
        dt = (c.meta.get("declared_top") or {}).get("ports")
        written = list(dt) if dt else list(pin_dirs)
        kept = _keep_ground_port(flat, written, aliases, _global_ground(c, aliases))
        if kept is not None:
            ports, dirs = _kept_ground_ports(written, kept, aliases, pin_dirs)     # round 7 (generality follow-up)
            ports = ports if dt else [p for p in ports if p in set(flat.nets())]
            flat.interface = _declared_interface(ports, flat, dirs, c.dialect)
            _kept_ground_iface(flat.interface, kept, aliases)
    else:
        cell = _choose_top(c, name, top)
        holder = _holder_for(c, cell, name)
        flat = _flatten_r3(holder, allow_blackbox=allow_bb, strict=strict, legacy_sep="_", keep_cells=keep)
        flat.ports = list(cell.ports)
        written = cell.__dict__.get("_ports_written") or flat.ports
        kept = _keep_ground_port(flat, written, aliases, _global_ground(c, aliases))
        dirs = pin_dirs if kept is None else _kept_ground_ports(written, kept, aliases, pin_dirs)[1]
        flat.interface = _declared_interface(flat.ports, flat, dirs, c.dialect)
        if kept is not None:
            _kept_ground_iface(flat.interface, kept, aliases)
        # Selecting a subcircuit as the top expands its body directly, without an X instance for expand() to mark.
        # Keep the original definition for hierarchy/source provenance, but classify it as already represented by
        # the flattened devices. Undrawn/blackbox definitions still participate in the circuit-card contract.
        flat.subckts[cell.name].drawn = True
    if profile == "r3":
        to_canon(flat)
    return flat


def _keep_ground_port(flat: Circuit, written, aliases: dict, global_ground: bool = False) -> str | None:
    """Round 7 (generality): a declared port of the top cell spelled as the dialect's ground alias (xschem's `gnd`
    port, `GND`) keeps its name. SPICE still reads it as node 0 - every pin on 0 or on another alias spelling joins
    it, as in ngspice - but the net is named, drawn and netlisted as the declared port (typed ground by its name,
    with its direction). Before, the alias turned the port into node 0: it vanished from the drawing and lost its
    direction (Netgen PIN_MISMATCH 'gnd' vs '0'). Renames node 0 of the flattened top in place; returns the kept
    name (the first such port in declared order) or None. Decks without such a port are unchanged.
    Round 7 (generality follow-up): a second declared spelling of node 0 (GND beside gnd, a literal 0) is the same
    node, hence the same port - listed once, not twice; global_ground (the deck declares an alias of node 0 global,
    `.GLOBAL GND`): the global list names the kept net instead of node 0, which no longer exists. Without such a card
    the list keeps its implicit '0' (as every deck has it), so no `.global` card is invented."""
    kept = next((p for p in written or () if aliases.get(p) == "0"), None)
    if kept is None:
        return None
    for d in flat.devices:
        d.pins = {r: (kept if n == "0" else n) for r, n in d.pins.items()}
        if (d.refs or {}).get("v_nodes"):
            d.refs["v_nodes"] = [kept if n == "0" else n for n in d.refs["v_nodes"]]
    flat.ports = list(dict.fromkeys(kept if p == "0" else p for p in flat.ports))
    if global_ground and "0" in (flat.globals or ()):
        flat.globals = {kept if g == "0" else g for g in flat.globals}
    if isinstance(getattr(flat, "net_origin", None), dict) and "0" in flat.net_origin:
        flat.net_origin[kept] = flat.net_origin.pop("0")
    return kept


def _global_ground(c: Circuit, aliases: dict) -> bool:
    """Round 7 (generality follow-up): the deck declares a spelling of node 0 global (`.GLOBAL GND`, xschem's ground
    symbol); read from the statement ledger, as the parser folds that spelling into node 0."""
    dia = _GROUND_ALIASES.get(getattr(c, "dialect", None) or "spice", ())
    for s in getattr(getattr(c, "ledger", None), "statements", None) or ():
        if s.cls == "global" and any(aliases.get(t.text) == "0" or t.text.lower() in dia for t in s.tokens[1:]):
            return True
    return False


def _kept_ground_ports(written, kept: str, aliases: dict, pin_dirs: dict):
    """Round 7 (generality follow-up): (ports, pin directions) of a top whose ground port kept its name
    (_keep_ground_port). Every declared spelling of node 0 (gnd beside GND, a literal 0) is that one port: listed once,
    at the first one's place, with the directions of all of them joined - equal directions stay, different ones give
    'inout' - so a second spelling neither duplicates the port nor loses its direction. Other ports are unchanged."""
    def ground(p):
        return p == "0" or aliases.get(p) == "0"
    ports = list(dict.fromkeys(kept if ground(p) else p for p in written or ()))
    dirs = {pin_dirs.get(p) for p in written or () if ground(p)} - {None}
    out = dict(pin_dirs)
    if dirs:
        out[kept] = dirs.pop() if len(dirs) == 1 else "inout"
    return ports, out


def _kept_ground_iface(iface: Interface, kept: str, aliases: dict):
    """The interface of a top whose ground port kept its name (_keep_ground_port): ground = that net, the parser's
    alias record points to it."""
    iface.ground = kept
    iface.aliases = {a: kept for a, t in aliases.items() if t == "0" and a != kept}


def _choose_top(c: Circuit, name: str, top: str | None):
    subs = c.subckts
    if top is not None:
        for k, s in subs.items():
            if k.lower() == top.lower():
                return s
        raise KeyError(f"no subckt {top!r} in {name}")
    if not subs:
        raise ValueError(f"{name}: no devices and no subckt definitions")
    used = {d.model.lower() for s in subs.values() for d in s.devices if d.kind == "subckt"}
    tops = [s for n, s in subs.items() if n.lower() not in used] or list(subs.values())
    return next((s for s in tops if s.name.lower() == name.lower()), tops[-1])


def _holder_for(c: Circuit, cell, name: str) -> Circuit:
    h = Circuit(name=name, devices=list(cell.devices), ports=list(cell.ports), subckts=c.subckts)
    _copy_deck_fields(c, h)
    h.__dict__["_selected_top"] = cell.name
    return h


def _copy_deck_fields(src: Circuit, dst: Circuit):
    for f in ("title", "models", "params", "globals", "options", "sim_context", "directives", "ledger", "dialect",
              "requires", "net_origin"):
        v = getattr(src, f)
        setattr(dst, f, type(v)(v) if isinstance(v, (dict, set, list)) else v)
    dst.meta = dict(src.meta)
    dst.interface = src.interface


# ----------------------------------------------------------------------------- deck assembly
_PRAGMA_RE = re.compile(r"^\*n2s:map\s+(inst|net)\s+(\S+)\s+(\S+)\s*$", re.I)
_PINDIR_RE = re.compile(r"^\*\.(ipin|opin|iopin)\s+(\S+)", re.I)
_XSCHEM_SUBCKT_RE = re.compile(r"^\*\*\s*\.subckt\s+(\S+)\s*(.*)$", re.I)
_GROUND_ALIASES = {"spice": ("gnd",), "ngspice": ("gnd",), "hspice": ("gnd", "gnd!", "ground")}
_PDK_LIB_RE = re.compile(r"(sky130|sg13g2|ihp|gf180|open_pdks|pdk)", re.I)


def _read_text(p: Path) -> str:
    return p.read_text(errors="replace")


class _Deck:
    """Builds a Circuit (top level + subckt definitions) and its Ledger from one deck."""

    def __init__(self, text, name, *, strict, title, dialect, base_dir, search_path, registry, file, restore_names,
                 duplicates="reject"):
        from .spice import grammar as G
        from .spice import lexer as LX
        from .spice import ledger as LG
        self.G, self.LX, self.LG = G, LX, LG
        self.text = text
        self.name = name
        self.strict = strict
        self.title_arg = title
        self.dialect = LX.detect_dialect(text, dialect)
        self.base_dir = Path(base_dir) if base_dir is not None else None
        self.search_path = [Path(p) for p in (search_path or ())]
        self.registry = registry
        self.file = file
        self.restore_names = restore_names
        if duplicates not in ("reject", "rename"):
            raise ValueError(f"duplicates must be 'reject' or 'rename', got {duplicates!r}")
        self.duplicates = duplicates
        if title not in (None, False, True, "auto"):
            raise ValueError(f"title must be None, False, True or 'auto', got {title!r}")
        self.title_policy = {None: "none", False: "false", True: "true", "auto": "auto"}[title]
        if self.dialect == "spectre" and title is True:
            raise ValueError("Spectre decks have no title line (title=True is not allowed)")

    # ------------------------------------------------------------------ lexing (with includes)
    def _lex(self, text, file, title, stack):
        LX = self.LX
        stmts = LX.lex(text, file=file, dialect=self.dialect if file == self.file else self.dialect,
                       title=True if title is True else None)
        out = []
        for rs in stmts:
            rs.file = file
            out.append(rs)
            if rs.block is None and rs.tokens:
                w = rs.tokens[0].text.lower()
                if w in (".include", ".inc", ".lib") and not (w == ".lib" and len(rs.tokens) == 2
                                                               and not self._looks_like_file(rs.tokens[1].text)):
                    self._resolve_include(rs, out, stack)
        return out

    @staticmethod
    def _looks_like_file(tok: str) -> bool:
        t = tok.strip("'\"")
        return tok[:1] in "'\"" or "/" in t or "." in t

    def _find(self, fname: str, here: Path | None):
        p = Path(fname)
        cands = []
        if p.is_absolute():
            cands.append(p)
        else:
            for base in ([here] if here is not None else []) + ([self.base_dir] if self.base_dir else []) + \
                    self.search_path:
                if base is not None:
                    cands.append(base / p)
        for q in cands:
            try:
                if q.is_file():
                    return q
            except OSError:
                continue
        return None

    def _resolve_include(self, rs, out, stack):
        toks = rs.tokens
        w = toks[0].text.lower()
        rs.include = {"kind": w, "file": None, "section": None, "resolved": None, "status": None}
        if len(toks) < 2:
            rs.include["status"] = "syntax"
            return
        fname = toks[1].text.strip("'\"")
        rs.include["file"] = fname
        if w == ".lib":
            if len(toks) >= 3:
                rs.include["section"] = toks[2].text
        here = Path(rs.file).parent if rs.file and rs.file != "<input>" else None
        p = self._find(fname, here)
        if p is None:
            rs.include["status"] = "unresolved"
            return
        real = str(p.resolve())
        if real in stack:
            rs.include["status"] = "cycle"
            return
        text = _read_text(p)
        rs.include["resolved"] = str(p)
        rs.include["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        if rs.include["section"] is not None:
            text = _lib_section(text, rs.include["section"])
            if text is None:
                rs.include["status"] = "section_missing"
                return
        rs.include["status"] = "ok"
        sub = self._lex(text, str(p), None, stack + [real])
        for s in sub:
            s.included_by = rs
        out.extend(sub)

    # ------------------------------------------------------------------ build
    def build(self) -> Circuit:
        G, LG = self.G, self.LG
        raws = self._lex(self.text, self.file, self.title_arg, [])
        led = LG.Ledger(title_policy=self.title_policy, dialect=self.dialect, file=self.file,
                        n_lines=len(self.text.splitlines()))
        self.led = led
        info = G.DeckInfo(dialect=self.dialect, registry=self.registry,
                          case_sensitive=self.dialect == "spectre")
        self.info = info
        # pass 1: classes, scopes, cards known to the element grammar
        recs = []
        scope_stack = []
        spectre_block = None
        for rs in raws:
            cls, disp = G.classify_statement(rs, rs.dialect)
            rec = _Rec(rs=rs, cls=cls, disp=disp, scope=scope_stack[-1] if scope_stack else None)
            recs.append(rec)
            if spectre_block is not None and cls not in ("comment", "blank"):
                rec.reject(f"inside the rejected Spectre definition at line {spectre_block}")
                if cls == "spectre_kw" and rs.tokens and rs.tokens[0].text.lower() == "ends":
                    spectre_block = None
                continue
            if cls == "spectre_kw":
                kw = rs.tokens[0].text.lower() if rs.tokens else ""
                rec.reject(f"Spectre '{kw}' statement is outside the supported subset (Spectre instance syntax only)")
                if kw == "subckt":
                    spectre_block = rs.lines[0]
                continue
            if cls == "subckt":
                self._pass1_subckt(rec, scope_stack)
            elif cls == "ends":
                if scope_stack:
                    rec.ends_of = scope_stack.pop()
                else:
                    rec.reject("'.ends' without an open '.subckt'")
            elif cls == "model":
                self._pass1_model(rec)
            elif cls == "param":
                self._pass1_param(rec)
        for name in scope_stack:
            self.unclosed = name
        # pass 2
        top = Circuit(name=self.name, devices=[])
        top.dialect = self.dialect
        self.top = top
        self.cells = {}                         # lower name -> SubcktCell
        self.params_raw = {"<top>": {}}         # scope -> {name: text}
        self.param_where = {}                   # (scope, name) -> rec
        self.models = {}
        self.globals_ = {"0"}
        self.options, self.sim = {}, {}
        self.directives = []
        self.pragmas = []
        self.pin_dirs = {}
        self.declared_top = None
        self.requires = set()
        self.aliases = {}
        for rec in recs:
            if rec.disp == "rejected" and rec.reason:
                continue
            self._pass2(rec)
        for name in scope_stack:
            r = next((x for x in recs if x.cls == "subckt" and x.cell_name == name), None)
            if r is not None and r.disp != "rejected":
                r.reject(f"'.subckt {name}' is not closed by '.ends'")
        self._check_duplicates(recs)
        self._check_refs(recs)
        self._check_includes(recs)
        self._title_auto(recs)
        # circuit assembly
        devs_top = [r.device for r in recs if r.device is not None and r.scope is None and r.disp != "rejected"]
        top.devices = devs_top
        for cell in self.cells.values():
            cell.devices = [r.device for r in recs if r.device is not None and r.scope is not None
                            and r.scope.lower() == cell.name.lower() and r.disp != "rejected"]
        top.subckts = {c.name: c for c in self.cells.values()}
        self._canon_nets(top)
        self._fill_cards(top)
        self._fill_interface(top)
        top.directives = self.directives
        self._ledger(recs, top)
        if self.restore_names:
            self._apply_pragmas(top)
        for d in top.devices:
            _derive_oriented(d, top)
        if self.strict:
            rej = led.rejected()
            if rej:
                amb = [r for r in recs if r.title_ambiguous]
                cls_ = LG.TitleAmbiguityError if amb else LG.UnsupportedNetlistError
                raise cls_(led.error_message(), statements=rej)
        return top

    # ------------------------------------------------------------------ pass 1 helpers
    def _pass1_subckt(self, rec, scope_stack):
        toks = rec.rs.tokens
        if len(toks) < 2:
            rec.reject("'.subckt' without a name")
            return
        name = toks[1].text
        ports, defaults, seen_kw = [], {}, False
        for t in toks[2:]:
            if t.text.lower() == "params:":
                seen_kw = True
                continue
            if self.G.is_kv(t.text):
                k, v = self.G.split_kv(t.text)
                defaults[k.lower()] = v
                seen_kw = True
            elif seen_kw:
                rec.reject(f"'.subckt {name}': port {t.text!r} after the parameters")
                return
            else:
                ports.append(t.text)
        low = name.lower()
        if low in self.info.subckts:
            rec.reject(f"duplicate '.subckt {name}' definition")
            return
        self.info.subckts[low] = (name, tuple(ports))
        self.info.params.setdefault(low, set()).update(defaults)
        rec.cell_name = name
        rec.cell_ports = tuple(ports)
        rec.cell_defaults = defaults
        scope_stack.append(name)

    def _pass1_model(self, rec):
        toks = rec.rs.tokens
        if len(toks) < 3:
            rec.reject("'.model' needs a name and a type")
            return
        name = toks[1].text
        typ_tok = toks[2].text
        m = re.match(r"^([A-Za-z_][\w]*)\s*(\(.*)?$", typ_tok, re.S)
        if not m:
            rec.reject(f"'.model {name}': {typ_tok!r} is not a model type")
            return
        mtype = m.group(1).lower()
        body = []
        if m.group(2):
            body.append(m.group(2))
        body += [t.text for t in toks[3:]]
        params = _model_params(" ".join(body))
        if params is None:
            rec.reject(f"'.model {name}': parameter list does not parse")
            return
        low = name.lower()
        if low in self.info.models:
            rec.reject(f"duplicate '.model {name}'")
            return
        self.info.models[low] = (name, mtype, params)
        rec.model_card = (name, mtype, params)

    def _pass1_param(self, rec):
        scope = rec.scope.lower() if rec.scope else "<top>"
        names = set()
        for t in rec.rs.tokens[1:]:
            if self.G.is_kv(t.text):
                names.add(self.G.split_kv(t.text)[0].lower())
        self.info.params.setdefault(scope, set()).update(names)

    # ------------------------------------------------------------------ pass 2
    def _pass2(self, rec):
        cls = rec.cls
        rs = rec.rs
        if cls == "element":
            self._element(rec)
        elif cls == "subckt":
            cell = SubcktCell(name=rec.cell_name, devices=[], ports=list(rec.cell_ports))
            cell.dialect = rs.dialect
            cell.defaults = dict(rec.cell_defaults)
            cell.meta["src"] = f"{rs.file}:{rs.lines[0]}"
            self.cells[rec.cell_name.lower()] = cell
            self.params_raw.setdefault(rec.cell_name.lower(), {})
            rec.disp = "applied"
            rec.ref = rec.cell_name
        elif cls == "ends":
            rec.disp = "applied"
            if rec.ends_of and len(rs.tokens) >= 2 and rs.tokens[1].text.lower() != rec.ends_of.lower():
                # ngspice ends the innermost definition whatever the name says (ALIGN telescopic_ota.sp writes
                # '.ends ota' for '.subckt telescopic_ota'); recorded, not rejected
                rec.reason = f"note: '.ends {rs.tokens[1].text}' closes '.subckt {rec.ends_of}' (name ignored)"
        elif cls == "model":
            name, mtype, params = rec.model_card
            self.models[name] = (name, mtype, params, rec)
            rec.disp = "applied"
            rec.ref = name
        elif cls == "param":
            self._param(rec)
        elif cls == "global":
            nets = [t.text for t in rs.tokens[1:]]
            if not nets:
                rec.reject("'.global' without nets")
            else:
                self.globals_.update(nets)
                rec.disp = "applied"
        elif cls in ("include", "lib"):
            self._include(rec)
        elif cls == "end":
            rec.disp = "applied"
        elif cls == "title":
            if rs.block == "title":
                self.top.title = rs.raw.strip()
                rec.disp = "title"
            else:
                self.top.title = rs.code.strip()[len(rs.tokens[0].text):].strip() if rs.tokens else ""
                rec.disp = "applied"
        elif cls == "option":
            self._option(rec)
        elif cls == "temp":
            vals = [t.text for t in rs.tokens[1:]]
            if len(vals) != 1:
                rec.reject("'.temp' with several values (temperature sweep) is not supported" if vals
                           else "'.temp' without a value")
            else:
                self.sim["temp"] = vals[0]
                rec.disp = "applied"
        elif cls == "func":
            if rec.disp == "rejected":
                rec.reject("'.func' / '.function' is only supported for LTspice decks (opaque text)")
            else:
                self.requires.add("func")
                self.directives.append(rec)
        elif cls in ("analysis", "output", "measure", "ic", "nodeset", "control"):
            rec.disp = "kept_verbatim"
            self.directives.append(rec)
        elif cls == "pragma":
            m = _PRAGMA_RE.match(rs.raw.strip())
            if m and self.restore_names:
                self.pragmas.append((m.group(1).lower(), m.group(2), m.group(3)))
                rec.disp = "applied"
            else:
                rec.cls, rec.disp = "comment", "comment"
        elif cls == "comment":
            txt = rs.raw.strip()
            m = _PINDIR_RE.match(txt)
            if m:
                self.pin_dirs[m.group(2)] = {"ipin": "in", "opin": "out", "iopin": "inout"}[m.group(1).lower()]
            m = _XSCHEM_SUBCKT_RE.match(txt)
            if m and self.declared_top is None:
                self.declared_top = (m.group(1), [p for p in m.group(2).split() if "=" not in p])
            rec.disp = "comment"
        elif cls in ("blank", "after_end"):
            rec.disp = "comment"
        elif cls == "simulator":
            m = re.match(r"^\s*simulator\s+lang\s*=\s*(spectre|spice)\b", rs.code, re.I)
            if not m:
                rec.reject("'simulator' statement other than 'simulator lang=spectre|spice'")
            else:
                rec.disp = "applied"
        elif cls in ("alter", "if", "data"):
            rec.reject(f"'{rs.tokens[0].text}' is not supported (MVP)")
        elif cls == "unknown":
            w = rs.tokens[0].text if rs.tokens else rs.code.strip()
            rec.reject(f"unknown directive {w!r}")
        else:
            rec.reject(f"unsupported statement class {cls!r}")

    def _element(self, rec):
        G = self.G
        rs = rec.rs
        scope = rec.scope
        try:
            el = G.parse_element(rs, self.info, scope=scope.lower() if scope else None)
        except G.GrammarError as e:
            rec.reject(str(e))
            return
        d = Device(name=el.name, kind=el.kind, pins=dict(el.pins), model=el.model, params=dict(el.params))
        d.path = (el.name,)
        d.letter = el.letter
        d.spiceprefix = el.spiceprefix
        d.pin_names = el.pin_names
        d.params_raw = dict(el.params_raw)
        d.refs = dict(el.refs)
        d.expr = el.expr
        d.kind_source = el.kind_source
        d.dialect = el.dialect
        d.src = f"{rs.file}:{rs.lines[0]}"
        d.generic = el.generic
        if d.kind in ("nmos", "pmos"):
            pp = {}
            for role, keys in (("d", ("ad", "pd", "nrd")), ("s", ("as", "ps", "nrs"))):
                rec_ = frozenset((k, d.params[k]) for k in keys if k in d.params)
                if rec_:
                    pp[role] = rec_
            d.pin_params = pp
        if d.kind == "coupling":
            self.requires.add("K")
        rec.device = d
        rec.disp = "generic" if el.generic else "device"
        rec.ref = el.name
        rec.notes = el.notes

    def _param(self, rec):
        G = self.G
        scope = rec.scope.lower() if rec.scope else "<top>"
        toks = rec.rs.tokens[1:]
        if not toks:
            rec.reject("'.param' without assignments")
            return
        bad = [t.text for t in toks if not G.is_kv(t.text)]
        if bad:
            rec.reject(f"'.param': {bad[0]!r} is not a name=value assignment")
            return
        ps = self.params_raw.setdefault(scope, {})
        for t in toks:
            k, v = G.split_kv(t.text)
            kv = G.value_kind(v, _numd(rec.rs.dialect))
            if kv == "ambiguous":
                rec.reject(f"'.param {k}': ambiguous number {v!r}")
                return
            if k.lower() in ps:
                rec.reject(f"'.param {k}' defined twice in scope {scope}")
                return
        for t in toks:
            k, v = G.split_kv(t.text)
            ps[k.lower()] = v
            self.param_where[(scope, k.lower())] = (rec, k)
            if rec.scope:
                cell = self.cells.get(scope)
                if cell is not None:
                    cell.local_params[k.lower()] = v
        rec.disp = "applied"

    def _option(self, rec):
        G = self.G
        keys = []
        for t in rec.rs.tokens[1:]:
            if G.is_kv(t.text):
                k, v = G.split_kv(t.text)
            else:
                k, v = t.text, None
            keys.append((k.lower(), v))
        if not keys:
            rec.reject("'.option' without keys")
            return
        applied, kept = False, False
        for k, v in keys:
            if k in G.OPTION_KEYS_REJECTED:
                rec.reject(f"'.option {k}' is not supported (it rescales device values)")
                return
            if k in G.OPTION_KEYS_APPLIED:
                if v is None:
                    rec.reject(f"'.option {k}' needs a value")
                    return
                if k == "parhier":
                    if v.lower() not in ("global", "local"):
                        rec.reject(f"'.option parhier={v}': expected global or local")
                        return
                    self.options["parhier"] = v.lower()
                else:
                    self.sim[k] = v
                applied = True
            elif k in G.OPTION_KEYS_KEPT or k in G.OPTION_KEYS_KEPT_EXTRA:
                kept = True
            else:
                rec.reject(f"unknown option {k!r} ('.option {k}' is not in the supported subset)")
                return
        rec.disp = "applied" if applied else "kept_verbatim"
        if kept:
            self.directives.append(rec)

    def _include(self, rec):
        rs = rec.rs
        inc = getattr(rs, "include", None)
        w = rs.tokens[0].text.lower() if rs.tokens else ""
        if w == ".endl":
            rec.reject("'.lib' section definitions are not supported (MVP)")
            return
        if inc is None:
            # '.lib name' without a file: a section definition
            rec.reject("'.lib' section definitions are not supported (MVP)")
            return
        st = inc.get("status")
        if st == "ok":
            rec.disp = "applied"
            rec.sha256 = inc.get("sha256")
            self.directives.append(rec)
        elif st == "unresolved":
            rec.pending_external = True
            rec.disp = "external_ref"
            rec.sha256 = None
            self.directives.append(rec)
        elif st == "cycle":
            rec.reject(f"include cycle on {inc.get('file')}")
        elif st == "section_missing":
            rec.reject(f"section {inc.get('section')!r} not found in {inc.get('file')}")
        else:
            rec.reject("'.include' / '.lib' without a file name")

    # ------------------------------------------------------------------ checks
    def _key(self, name: str) -> str:
        return name if self.dialect == "spectre" else name.lower()

    def _check_duplicates(self, recs):
        """Duplicate instance names within a scope (case-insensitive outside Spectre) are rejected (I7 §4.2), or,
        with duplicates='rename', renamed '<name>_<k>' as round 2 did (recorded on the statement)."""
        seen = {}
        count = {}
        taken = {(r.scope.lower() if r.scope else None, self._key(r.device.name))
                 for r in recs if r.device is not None and r.disp != "rejected"}
        for r in recs:
            if r.device is None or r.disp == "rejected":
                continue
            sc = r.scope.lower() if r.scope else None
            k = (sc, self._key(r.device.name))
            if k in seen:
                first = seen[k]
                if self.duplicates == "rename":
                    old = r.device.name
                    n = count.get((sc, old), 0)
                    while True:
                        n += 1
                        new = f"{old}_{n}"
                        if (sc, self._key(new)) not in taken:
                            break
                    count[(sc, old)] = n
                    taken.add((sc, self._key(new)))
                    r.device.name = new
                    r.device.path = (new,)
                    r.ref = new
                    r.reason = (f"note: duplicate instance name {old!r} (first at {first.rs.file}:"
                                f"{first.rs.lines[0]}) renamed {new!r} (duplicates='rename')")
                    seen[(sc, self._key(new))] = r
                    continue
                r.reject(f"duplicate instance name {r.device.name!r} (first at {first.rs.file}:{first.rs.lines[0]})")
                r.device = None
            else:
                seen[k] = r

    def _check_refs(self, recs):
        by_scope = {}
        nets_scope = {}
        for r in recs:
            if r.device is None or r.disp == "rejected":
                continue
            s = r.scope.lower() if r.scope else None
            by_scope.setdefault(s, {})[self._key(r.device.name)] = r.device
            nets_scope.setdefault(s, set()).update(n.lower() for n in r.device.pins.values())
        for r in recs:
            d = r.device
            if d is None or r.disp == "rejected" or not d.refs:
                continue
            s = r.scope.lower() if r.scope else None
            names = by_scope.get(s, {})
            problems = []
            ctrl = d.refs.get("ctrl")
            if ctrl is not None:
                t = names.get(self._key(ctrl[-1]))
                if t is None:
                    problems.append(f"controlling source {ctrl[-1]!r} is not defined in this scope")
                elif t.kind != "vsrc":
                    problems.append(f"controlling source {ctrl[-1]!r} is a {t.kind}, not a voltage source")
            if d.kind == "coupling":
                ls = [x[-1] for x in d.refs.get("l", [])]
                if len({self._key(x) for x in ls}) < len(ls) or len(ls) < 2:
                    problems.append("a coupling needs two or more distinct inductors")
                for x in ls:
                    t = names.get(self._key(x))
                    if t is None:
                        problems.append(f"inductor {x!r} is not defined in this scope")
                    elif t.kind != "ind":
                        problems.append(f"{x!r} is a {t.kind}, not an inductor")
            for x in d.refs.get("i_branches", []) or []:
                t = names.get(self._key(x[-1]))
                if t is None:
                    problems.append(f"branch current I({x[-1]}) refers to an undefined element")
                elif t.kind != "vsrc":
                    problems.append(f"branch current I({x[-1]}) refers to a {t.kind}, not a voltage source")
            for n in d.refs.get("v_nodes", []) or []:
                if n.lower() not in nets_scope.get(s, set()) and n != "0":
                    problems.append(f"V({n}) refers to a node that no element connects")
            if problems:
                r.reject(f"{d.name}: " + "; ".join(problems))
                r.device = None

    def _check_includes(self, recs):
        """An unresolved .include/.lib is accepted as an external PDK reference only when it names a PDK library and
        no device of the deck depends on an unknown definition; otherwise it is rejected (I7 §4.2)."""
        pend = [r for r in recs if getattr(r, "pending_external", False)]
        if not pend:
            return
        unknown = []
        defined = {k for k in self.cells}
        for r in recs:
            d = r.device
            if d is None or r.disp == "rejected":
                continue
            if d.kind == "subckt" and d.model.lower() not in defined:
                unknown.append(d.name)
            elif d.kind in ("nmos", "pmos", "npn", "pnp") and d.kind_source == "heuristic":
                unknown.append(d.name)
        for r in pend:
            f = r.rs.include.get("file") or ""
            if _PDK_LIB_RE.search(f) and not unknown:
                r.disp = "external_ref"
                r.reason = "PDK library not on the search path; devices resolved through the PDK registry"
            else:
                r.reject(f"unresolved include {f!r}" + (f" (needed by {', '.join(unknown[:5])})" if unknown else ""))
                if r in self.directives:
                    self.directives.remove(r)

    def _title_auto(self, recs):
        if self.title_policy != "auto" or self.dialect == "spectre":
            return
        first = next((r for r in recs if r.cls != "blank"), None)
        if first is None:
            return
        if first.rs.file != self.file:
            return
        if first.cls in ("comment", "pragma"):
            first.cls, first.disp = "title", "title"
            first.reason = None
            self.top.title = first.rs.raw.strip()
            return
        if first.disp == "rejected":
            first.cls, first.disp = "title", "title"
            first.reason = None
            first.device = None
            self.top.title = first.rs.raw.strip()
            first.rs.block = "title"
            return
        what = first.device.name if first.device is not None else first.rs.code.strip().split()[0]
        if self.strict:
            first.reject(f"title='auto' is ambiguous: line {first.rs.lines[0]} parses as a valid "
                         f"{'element ' + what if first.cls == 'element' else 'statement ' + what} and could also be "
                         f"the title line; pass title=True or title=False")
            first.title_ambiguous = True
            first.device = None
        else:
            first.notes = list(getattr(first, "notes", [])) + ["title='auto': first line kept as a statement"]

    # ------------------------------------------------------------------ nets, cards, interface
    def _canon_nets(self, top: Circuit):
        aliases = getattr(self, "ground_aliases", None)
        if aliases is None:
            aliases = _GROUND_ALIASES.get(self.dialect, ())
        applied = {}
        cs = self.dialect == "spectre"

        def scope_canon(ports, devices):
            first = {}

            def canon(n):
                if n.lower() in aliases:
                    applied[n] = "0"
                    return "0"
                if cs:
                    return n
                return first.setdefault(n.lower(), n)
            ports2 = [canon(p) for p in ports]
            for d in devices:
                d.pins = {r: canon(n) for r, n in d.pins.items()}
                if d.refs.get("v_nodes"):
                    d.refs["v_nodes"] = [canon(n) for n in d.refs["v_nodes"]]
            return ports2, canon

        top.ports, canon_top = scope_canon(top.ports, top.devices)
        for cell in self.cells.values():
            cell.__dict__["_ports_written"] = list(cell.ports)     # round 7 (generality): see parse_top
            cell.ports, _ = scope_canon(cell.ports, cell.devices)
        gl = set()
        for g in self.globals_:
            gl.add("0" if g.lower() in aliases else (g if cs else canon_top(g)))
        if self.dialect in ("hspice", "spectre"):
            for d in [*top.devices, *(x for c in self.cells.values() for x in c.devices)]:
                for n in d.pins.values():
                    if n.endswith("!"):
                        gl.add(n)
        self.globals_ = gl
        self.aliases = {k: v for k, v in applied.items() if k != v}

    def _fill_cards(self, top: Circuit):
        from .spice import params as PR
        from .semantics import Canon, canon_value
        nd = PR.num_dialect(self.dialect)
        for name, (nm, mtype, params, rec) in self.models.items():
            canon = {}
            for k, v in params.items():
                try:
                    canon[k] = canon_value(v, nd, strict=False)
                except Exception:  # noqa: BLE001
                    canon[k] = Canon("text", str(v), None, None, nd)
            lvl = params.get("level")
            top.models[nm] = ModelCard(name=nm, type=mtype, level=lvl, params_raw=dict(params), params=canon)
        # .param: qualified names, evaluated values where the scope allows
        q = PR.qualify_collisions({s: dict(ps) for s, ps in self.params_raw.items() if ps})
        glob = self.params_raw.get("<top>", {})
        top_scope = PR.Scope(path="<top>", local=glob)
        for (scope, n), qn in sorted(q.items(), key=lambda kv: (kv[0][0] != "<top>", kv[0][0], kv[0][1])):
            text = self.params_raw[scope][n]
            if scope == "<top>":
                sc = top_scope
                spath = "<top>"
            else:
                cell = self.cells.get(scope)
                sc = PR.Scope(path=f"{cell.name if cell else scope}/", local=self.params_raw.get(scope, {}),
                              defaults=cell.defaults if cell else {}, parent=top_scope,
                              cell=cell.name if cell else scope)
                spath = sc.path
            try:
                cv = PR.evaluate_param(text, sc, glob, self.dialect, self.options)
                cv = Canon(cv.kind, text, cv.value, spath, nd)
            except PR.ParamError as e:
                if e.kind == "number":
                    rec, k = self.param_where.get((scope, n), (None, n))
                    if rec is not None:
                        rec.reject(f"'.param {k}': {e}")
                cv = Canon("expr", text, None, spath, nd)
            top.params[qn] = cv
        top.globals = set(self.globals_)
        top.options = dict(self.options)
        top.sim_context = dict(self.sim)
        top.requires = set(self.requires)
        deck = _DeckCtx(params=dict(glob), params_by_scope={k: dict(v) for k, v in self.params_raw.items()},
                        dialect=self.dialect, options=dict(self.options), globals=set(self.globals_),
                        registry=self.registry, top=top, pin_dirs=dict(self.pin_dirs))
        top.__dict__["_deck"] = deck
        top.meta["source"] = self.file
        if self.pin_dirs:
            top.meta["pin_dirs"] = dict(self.pin_dirs)
        if self.declared_top:
            top.meta["declared_top"] = {"name": self.declared_top[0], "ports": list(self.declared_top[1])}
        for cell in self.cells.values():
            cell.__dict__["_deck"] = deck
            cell.globals = set(self.globals_)

    def _fill_interface(self, top: Circuit):
        iface = Interface(dialect=self.dialect)
        iface.aliases = dict(self.aliases)
        nets = set(top.nets())
        if self.declared_top:
            ports = self.declared_top[1]
            iface = _declared_interface(ports, top, self.pin_dirs, self.dialect)
            iface.aliases = dict(self.aliases)
        elif self.pin_dirs:
            ports = [p for p in self.pin_dirs if p in nets]
            iface = _declared_interface(ports, top, self.pin_dirs, self.dialect)
            iface.aliases = dict(self.aliases)
        _fill_rails(iface, nets, top.globals)
        top.interface = iface
        top.net_origin = {n: "user" for n in nets}

    # ------------------------------------------------------------------ ledger
    def _ledger(self, recs, top):
        LG = self.LG
        led = self.led
        for r in recs:
            rs = r.rs
            st = LG.Statement(id=f"{rs.file}:{rs.lines[0]}", file=rs.file, lines=tuple(rs.lines), raw=rs.raw,
                              dialect=rs.dialect, cls=r.cls, disposition=r.disp, ref=r.ref, reason=r.reason,
                              scope=r.scope)
            st.sha256 = getattr(r, "sha256", None)
            st.tokens = _statement_tokens(rs, r, LG)
            r.statement = st
            led.statements.append(st)
            for ln in rs.owned:
                if rs.file == self.file:
                    if ln in led.line_owner:
                        led.coverage_errors.append(f"line {ln} owned twice ({led.line_owner[ln]}, {st.id})")
                    led.line_owner[ln] = st.id
                else:
                    led.include_owner[(rs.file, ln)] = st.id
            if r.cls in ("element", "param", "subckt", "model", "global", "option", "temp", "include", "lib", "ic",
                         "nodeset", "analysis", "output", "measure", "end", "ends", "simulator", "func") \
                    and rs.block is None:
                errs = _coverage(rs, st.tokens)
                if errs:
                    led.coverage_errors.append(f"{st.id}: {errs}")
        missing = [k for k in range(1, led.n_lines + 1) if k not in led.line_owner]
        if missing:
            led.coverage_errors.append(f"lines without owner: {missing[:10]}")
        no_role = [(s.id, t.text) for s in led.statements for t in s.tokens if not t.role]
        if no_role:
            led.coverage_errors.append(f"tokens without a role: {no_role[:5]}")
        led.complete = not led.rejected() and not led.coverage_errors
        # directives: Statement objects in order (C2 + .ic/.nodeset)
        top.directives = [r.statement for r in self.directives if r.disp != "rejected"]
        for d in top.devices:
            pass
        top.ledger = led
        for cell in self.cells.values():
            cell.ledger = None

    def _apply_pragmas(self, top: Circuit):
        if not self.pragmas:
            return
        from dataclasses import replace
        from .eda.names import fold, parse_pragmas, restore

        # The native writer percent-encodes IR names and SPICE folds emitted node spellings. Use its inverse
        # codec for device identities, all typed references and ports; a literal dict lookup misses both cases.
        name_map, _ = parse_pragmas("\n".join(f"*n2s:map {k} {e} {ir}" for k, e, ir in self.pragmas))
        fmt = top.dialect or "spice"
        inst = {e: ir for ir, e in name_map.inst.items()}
        net = {e: ir for ir, e in name_map.net.items()}
        restore(top, name_map, fmt)
        for sub in getattr(top, "subckts", {}).values():   # round 5: names inside definitions (Spectre decks whose
            if isinstance(sub, Circuit) and sub is not top:  # instance names gained an element letter)
                restore(sub, name_map, fmt)
        inverse = {fold(e, fmt): ir for e, ir in net.items()}

        def rn(n):
            return inverse.get(fold(n, fmt), n) if isinstance(n, str) else n

        top.globals = {rn(g) for g in top.globals}
        iface = top.interface
        iface.rails = {rn(n): replace(r, net=rn(r.net), domain=rn(r.domain)) for n, r in iface.rails.items()}
        iface.aliases = {rn(n): rn(target) for n, target in iface.aliases.items()}
        iface.ground = rn(iface.ground)
        iface.ground_alias = rn(iface.ground_alias)
        iface.supply_alias = rn(iface.supply_alias)
        top.name_map = name_map
        top.meta["name_map_applied"] = {"inst": inst, "net": net}


@dataclass
class _Rec:
    rs: object
    cls: str
    disp: str
    scope: str | None = None
    reason: str | None = None
    device: Device | None = None
    ref: str | None = None
    cell_name: str | None = None
    cell_ports: tuple = ()
    cell_defaults: dict = field(default_factory=dict)
    ends_of: str | None = None
    model_card: tuple | None = None
    statement: object = None
    notes: list = field(default_factory=list)
    title_ambiguous: bool = False
    sha256: str | None = None
    pending_external: bool = False

    def reject(self, reason: str):
        self.disp = "rejected"
        self.reason = reason


def _numd(dialect):
    from .spice.params import num_dialect
    return num_dialect(dialect)


def _model_params(text: str):
    """{key: raw text} of a .model parameter list ('(level=1 vto=0.7)', 'is=1e-14 n=1.05', 'Ron=1, Roff=1Meg')."""
    t = text.strip()
    if not t:
        return {}
    while t.startswith("(") and t.endswith(")"):
        t = t[1:-1].strip()
    t = t.replace("(", " ").replace(")", " ").replace(",", " ")
    from .spice.lexer import tokenize
    out = {}
    for tok in tokenize(t, 0):
        m = re.match(r"^([A-Za-z_][\w.]*)=(.*)$", tok.text, re.S)
        if m:
            out[m.group(1).lower()] = m.group(2)
        elif re.match(r"^[A-Za-z_][\w]*$", tok.text):
            out[tok.text.lower()] = ""            # flags such as VDMOS 'pchan'
        else:
            return None
    return out


def _lib_section(text: str, section: str):
    """Lines of `.lib <section>` ... `.endl` in a library file, or None."""
    out, on = [], False
    for line in text.splitlines():
        s = line.strip().split()
        if s and s[0].lower() == ".lib" and len(s) == 2 and s[1].lower() == section.lower():
            on = True
            out.append("")
            continue
        if on and s and s[0].lower() == ".endl":
            return "\n".join(out)
        out.append(line if on else "")
    return None


def _statement_tokens(rs, rec, LG):
    """Tokens of a statement with roles: grammar roles for elements, directive roles for directives, one token per
    line for blocks, plus comment and continuation tokens."""
    toks = []
    block = rs.block
    if block is not None or rec.cls in ("comment", "pragma", "blank", "after_end", "control", "title") \
            and rs.block is not None:
        role = {"title": "title_text", "control": "control_text", "after_end": "after_end_text",
                "comment": "comment", "blank": None}.get(block or rec.cls, "comment")
        if rec.cls == "pragma":
            role = "pragma"
        if rec.cls == "title":
            role = "title_text"
        if role is None:
            return []
        lines = rs.raw.split("\n")
        for k, ln in zip(rs.owned, lines):
            s = ln.strip()
            if not s:
                continue
            col = len(ln) - len(ln.lstrip())
            toks.append(LG.Token(text=s, line=k, col=col, end=col + len(s), role=role))
        return toks
    if rec.cls == "element" and rec.disp != "rejected":
        toks = [t for t in rs.tokens]
    else:
        for i, t in enumerate(rs.tokens):
            if not t.role:
                if i == 0:
                    t.role = "directive" if rec.cls != "element" else "name"
                elif i == 1 and rec.cls in ("subckt", "model"):
                    t.role = "directive_arg"
                elif i == 2 and rec.cls == "model":
                    t.role = "directive_arg"
                elif rec.cls in ("param",) or (rec.cls in ("subckt", "model", "option") and "=" in t.text):
                    t.role = "param"
                elif rec.cls == "subckt" and t.text.lower() == "params:":
                    t.role = "keyword"
                elif rec.cls == "subckt":
                    t.role = "node"
                elif rec.cls == "element":
                    t.role = "name" if i == 0 else "directive_arg"
                else:
                    t.role = "directive_arg"
        toks = list(rs.tokens)
    for (line, col, text) in rs.comments:
        toks.append(LG.Token(text=text, line=line, col=col, end=col + len(text), role="comment"))
    for (line, col, ch) in rs.markers:
        toks.append(LG.Token(text=ch, line=line, col=col, end=col + 1, role="continuation"))
    return toks


def _coverage(rs, tokens) -> str:
    """'' when the tokens cover every non-blank character of the statement's lines exactly once, else a message."""
    lines = dict(zip(rs.owned, rs.raw.split("\n")))
    want = {(k, c) for k, ln in lines.items() for c, ch in enumerate(ln) if not ch.isspace()}
    got = {}
    for t in tokens:
        a, b = getattr(t, "offset", None), getattr(t, "stop", None)
        if a is not None and b is not None and rs.pos:
            for i in range(a, b):
                p = rs.pos[i] if i < len(rs.pos) else None
                if p is not None and not rs.code[i].isspace():
                    got[p] = got.get(p, 0) + 1
        else:
            ln = lines.get(t.line, "")
            for c in range(t.col, min(t.end, len(ln))):
                if not ln[c].isspace():
                    got[(t.line, c)] = got.get((t.line, c), 0) + 1
    miss = sorted(want - set(got))
    dup = sorted(p for p, n in got.items() if n > 1)
    extra = sorted(set(got) - want)
    if not (miss or dup or extra):
        return ""
    return f"uncovered {miss[:3]} doubly covered {dup[:3]} outside {extra[:3]}"


def _fill_rails(iface: Interface, nets, globals_):
    rails = dict(iface.rails)
    if "0" in nets:
        rails.setdefault("0", RailDecl("0", "ground", "node0"))
    for g in sorted(globals_ or ()):
        if g == "0" or g not in nets:
            continue
        k = rail_kind(g)
        if k is not None:
            rails.setdefault(g, RailDecl(g, k, "global", g if k == "supply" else None))
    for n in sorted(nets):
        if n in rails:
            continue
        k = rail_kind(n)
        if k is not None:
            rails[n] = RailDecl(n, k, "name_list", n if k == "supply" else None)
    iface.rails = rails


def _declared_interface(ports, c: Circuit, pin_dirs: dict, dialect) -> Interface:
    iface = Interface(dialect=dialect or "spice", source="declared", aliases=dict(getattr(c.interface, "aliases", {}) or {}))
    decls = []
    for i, p in enumerate(ports):
        k = rail_kind(p)
        role = {"ground": "ground", "supply": "supply", "negsupply": "negsupply"}.get(k, "signal")
        decls.append(PortDecl(name=p, index=i, direction=pin_dirs.get(p), role=role, source="declared"))
    iface.ports = decls
    _fill_rails(iface, set(c.nets()) | set(ports), c.globals)
    return iface


def _derive_oriented(d: Device, c: Circuit):
    """Device.oriented for R/C/L (I7 §4.4): K member, ic= or another sign-dependent key, or a referenced branch
    current. Other kinds keep False (their terminal roles are explicit; MOS d/s symmetry is the verifier's rule)."""
    if d.kind not in ("res", "cap", "ind"):
        return
    if "ic" in {k.lower() for k in d.params}:
        d.oriented = True
        return
    me = tuple(d.path) if d.path else (d.name,)
    for x in c.devices:
        refs = x.refs or {}
        names = []
        if "ctrl" in refs:
            names.append(refs["ctrl"])
        names += list(refs.get("l", []) or []) + list(refs.get("i_branches", []) or [])
        if any(tuple(n) == me for n in names):
            d.oriented = True
            return


# ============================================================================= flatten
def flatten_circuit(c: Circuit, sep: str | None = None, *, allow_blackbox: bool = False,
                    strict: bool = True) -> Circuit:
    """Inline subcircuit instances whose definitions are present (recursive).

    Round-2 circuits (no ledger, no statement dialect) are flattened by the round-2 code, unchanged (`sep` joins the
    names, default '.'; rail-named nets are global). Circuits from the strict front end get the scoped flatten (§2.2,
    I7 §4.2): instance and subckt parameters are bound per scope, `m` combines per dialect, `.global` nets stay global,
    every other local net is prefixed, black boxes are kept, Device.path is the instance path plus the device name and
    the instance tree is in `Circuit.hierarchy` (keyed by path tuples). Names are the '/'-joined path; a caller that
    passes `sep` explicitly (the round-2 call sites, e.g. datasets.load_spice_top with sep='_') keeps that spelling,
    so round-2 artifacts keep their names until the call site moves to `parse_top` / `parse_netlist(flatten=True)`."""
    if _is_r2_circuit(c):
        return _flatten_circuit_r2(c, sep or ".")
    return _flatten_r3(c, allow_blackbox=allow_blackbox, strict=strict, legacy_sep=sep or "_", name_sep=sep or "/")


class _DeckCtx:
    """Deck-level context of a strict-front-end parse, attached (private attribute `_deck`) to the top circuit and
    every SubcktCell, so that a flatten of a circuit assembled by other code (datasets.load_spice_top's holder) still
    sees the global .param values, .global nets, options and cards of the deck."""
    __slots__ = ("params", "params_by_scope", "dialect", "options", "globals", "registry", "top", "pin_dirs")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))

    def get(self, k, default=None):
        v = getattr(self, k, None)
        return default if v is None else v

    def __repr__(self):
        return f"<deck {self.dialect}>"

    def __deepcopy__(self, memo):
        return self


def _deck_ctx(c: Circuit):
    d = c.__dict__.get("_deck")
    if d is not None:
        return d
    for s in (c.subckts or {}).values():
        dd = getattr(s, "__dict__", {}).get("_deck")
        if dd is not None:
            return dd
    return _DeckCtx(params={}, params_by_scope={}, dialect=c.dialect or "spice", options=dict(c.options or {}),
                    globals=set(c.globals or {"0"}), registry=None, top=None, pin_dirs={})


def _fmt_value(v: Decimal, dialect: str) -> str:
    from .spice import numbers as NUM
    from decimal import localcontext, Context
    with localcontext(Context(prec=50)):
        v = v.normalize()
    if len(v.as_tuple().digits) > 15:
        with localcontext(Context(prec=15)):
            v = +v
    if dialect == "spectre":
        t = format(v, "g") if v != v.to_integral_value() or abs(v) >= Decimal("1e15") else format(v, "f")
        return t
    return NUM.format_eng(v)


class _FlattenError(Exception):
    pass


# how a device m combines with instance m along the path: HSPICE multiplies (plan §2.2 "m x X-level m"); ngspice-41
# replaces it by the outermost instance m (measured: device m=2 in X m=3 gives @m[m]=3, nested X m=2 in X m=3 gives 3);
# generic SPICE leaves it undecided, so a deck whose meaning depends on it is rejected in strict mode
_M_SEMANTICS = {"hspice": "product", "spectre": "product", "spectre_inst": "product", "ngspice": "ngspice"}


_KEEP_RE = re.compile(r"(?im)^\s*\*\s*n2s:keep\s+(.+?)\s*$")


def keep_cells_of(text: str) -> set:
    """Cells whose instances stay unexpanded ('*n2s:keep CELL [CELL ...]' comment pragmas; round 5): the drawing shows
    them as blocks / gate symbols, and every reader of the deck (generator, certificate, re-verification) builds the
    same reference circuit from the same pragma."""
    out = set()
    for m in _KEEP_RE.finditer(text or ""):
        out.update(m.group(1).split())
    return out


def _flatten_r3(c: Circuit, *, allow_blackbox: bool = False, strict: bool = True, legacy_sep: str = "_",
                name_sep: str = "/", keep_cells=()) -> Circuit:
    from .spice import params as PR
    from .spice.ledger import UnsupportedNetlistError
    ctx = _deck_ctx(c)
    dialect = ctx.get("dialect") or c.dialect or "spice"
    options = ctx.get("options") or {}
    glob_params = dict(ctx.get("params") or {})
    pbs = ctx.get("params_by_scope") or {}
    globals_ = set(ctx.get("globals") or c.globals or {"0"})
    cs = dialect == "spectre"
    gmap = {(g if cs else g.lower()): g for g in globals_}
    cells = {}
    for k, s in (c.subckts or {}).items():
        cells[k if cs else k.lower()] = s
    out = Circuit(name=c.name, devices=[], ports=list(c.ports))
    src = c
    if c.ledger is None and ctx.get("top") is not None:
        src = ctx.top                           # a holder built by other code: the deck's cards live on its top
    _copy_deck_fields(src, out)
    if src is not c:
        out.meta.update(c.meta)
    out.__dict__["_deck"] = ctx
    from copy import copy
    out.subckts = {name: copy(definition) for name, definition in (c.subckts or {}).items()}
    out.globals = set(globals_)
    hier = PathDict()
    legacy_dev, legacy_net = {}, {}
    origin = {}
    problems = []
    top_scope = PR.Scope(path="<top>", local=glob_params)
    selected = c.__dict__.get("_selected_top")
    if selected is not None:
        cell = cells.get(selected if cs else selected.lower())
        top_scope = PR.Scope(path=f"{cell.name}/", local=dict(cell.local_params or {}),
                             defaults=dict(cell.defaults or {}), parent=top_scope, cell=cell.name)
    nd = PR.num_dialect(dialect)
    expanded = set()

    def key(n):
        return n if cs else n.lower()

    def is_global(n):
        return key(n) in gmap or n == "0" or (dialect in ("hspice", "spectre") and n.endswith("!"))

    def legacy_net_of(n, ipath):
        if not ipath:
            return n
        if is_ground_r3(n) or is_supply(n):
            return n
        return legacy_sep.join(ipath + (n,))

    def eval_text(text, scope):
        return PR.evaluate_both(text, scope, glob_params, dialect, options)[0]

    def bind_params(dev, scope, ipath, mchain):
        """(params, param_scope, values, mult) of a leaf device in `scope`. `mchain` = the explicit instance m values
        along the path (outermost first)."""
        mult_path = Decimal(1)
        for x in mchain:
            mult_path *= x
        params = dict(dev.params)
        pscope = {}
        values = {}
        where = "/".join(ipath) if ipath else "<top>"
        raw = dict(dev.params_raw or dev.params)
        for k, t in raw.items():
            if k in ("ctrl",) or k in ("v", "i", "value", "vol", "cur", "table", "laplace") and dev.generic:
                continue
            if dev.kind in ("vsrc", "isrc") and k == "value":
                parts = str(t).split()
                if len(parts) != 1:
                    continue
            if dev.kind == "coupling" and k != "k":
                continue
            st = PR.NUM.classify(str(t).strip(), nd)[0]
            if st == "num":
                values[k] = (str(t), PR.NUM.parse_number(str(t).strip(), nd), None)
                continue
            try:
                v = eval_text(str(t), scope)
            except PR.ParamError as e:
                if e.kind in ("precedence", "number", "cycle"):
                    raise _FlattenError(f"{'/'.join(ipath + (dev.name,))}: {e}") from e
                values[k] = (str(t), None, where)
                continue
            params[k] = _fmt_value(v, nd)
            pscope[k] = f"{t}@{where}"
            values[k] = (str(t), v, where)
        m_dev = Decimal(1)
        m_unresolved = False
        if "m" in raw:
            mv = values.get("m", (None, None, None))[1]
            if mv is None:
                st = PR.NUM.classify(str(raw["m"]).strip(), nd)
                mv = st[1] if st[0] == "num" else None
            if mv is not None:
                m_dev = mv
            m_unresolved = mv is None
        mult = m_dev * mult_path
        ng = mchain[0] if mchain else m_dev        # ngspice-41: the outermost instance m replaces the device m
        if mult != ng:
            sem = _M_SEMANTICS.get(dialect)
            if sem is None:
                raise _FlattenError(
                    f"{'/'.join(ipath + (dev.name,))}: effective multiplicity is {_fmt_value(mult, nd)} as the "
                    f"product of m along the instance path (HSPICE) but {_fmt_value(ng, nd)} in ngspice-41 (the "
                    f"outermost instance m replaces the device m); the dialect does not decide: give dialect=")
            if sem == "ngspice":
                mult = ng
        if mult_path != 1 or "m" in raw:
            if mult != m_dev or "m" not in params:
                params["m"] = _fmt_value(mult, nd)
                if mult_path != 1:
                    pscope["m"] = f"{raw.get('m', '1')}*{_fmt_value(mult_path, nd)}@{where}"
            # round 7 (generality): an m the scope cannot resolve (a designer's parameterized cell: m=M_P) stays
            # unresolved - recording the counting fallback 1 as its value made it equal the default m=1 on the input
            # side only, and the certificate rejected every drawing ('expected None, got M_P')
            values["m"] = (raw.get("m", "1"), None if m_unresolved else mult, where)
        return params, pscope, values, mult

    def leaf(dev, ipath, netmap, scope, mchain, hparent):
        # round 7 (generality, hierarchical cells): a top-level device whose name a '*n2s:map' pragma restored to a
        # flattened hierarchical name ('x1/M2' from 'M.x1.M2') keeps the path the restore gave it, ('x1', 'M2'), so that
        # every writer and checker spells it as the deck does (n2s.eda.names.dev_path); the name is unchanged
        own = tuple(getattr(dev, "path", ()) or ())
        path = ipath + (own if not ipath and len(own) > 1 and name_sep.join(own) == dev.name else (dev.name,))
        name = name_sep.join(path)
        params, pscope, values, mult = bind_params(dev, scope, ipath, mchain)
        pins = {}
        for r, n in dev.pins.items():
            pins[r] = mapnet(n, ipath, netmap)
        d = Device(name=name, kind=dev.kind, pins=pins, model=dev.model, params=params)
        d.path = path
        for f in ("letter", "spiceprefix", "pin_names", "expr", "kind_source", "dialect", "src", "blackbox",
                  "generic", "oriented"):
            setattr(d, f, getattr(dev, f))
        d.params_raw = dict(dev.params_raw)
        if ipath:   # round 7 (hierarchical cells): a PDK passive's body / substrate net, kept by the converter as the
            for k in [k for k in d.params_raw if str(k).lower().startswith("n2s_")]:   # parameter n2s_<role>=<net>
                net = str(d.params_raw[k]).strip()                                    # (n2s.wpi.pdk), is a net of
                if net and not re.search(r"[\s=(){}'\"]", net):                        # this sub-cell: mapped as a pin
                    d.params_raw[k] = mapnet(net, ipath, netmap)
                    if k in d.params:
                        d.params[k] = d.params_raw[k]
        d.param_scope = pscope
        global_scope = PR.Scope(path="<top>", local=glob_params)
        for k in pscope:
            text, value, _ = values.get(k, (None, None, None))
            if value is None:
                continue
            try:
                global_value = eval_text(str(text), global_scope)
            except PR.ParamError:
                global_value = None
            if value != global_value:
                d.specialized_params.add(k)
        d.mult = mult
        d.__dict__["_pvalues"] = values
        refs = {}
        for rel, val in (dev.refs or {}).items():
            if rel == "ctrl":
                refs[rel] = ipath + (tuple(val)[-1],)
            elif rel == "l":
                refs[rel] = [ipath + (tuple(x)[-1],) for x in val]
            elif rel == "i_branches":
                refs[rel] = [ipath + (tuple(x)[-1],) for x in val]
            elif rel == "v_nodes":
                refs[rel] = [mapnet(n, ipath, netmap) for n in val]
            else:
                refs[rel] = val
        d.refs = refs
        if "ctrl" in d.params and "ctrl" in refs:
            d.params["ctrl"] = name_sep.join(refs["ctrl"])
        if dev.kind in ("nmos", "pmos"):
            d.pin_params = {r: frozenset((k, params.get(k, v)) for k, v in rec) for r, rec in
                            (dev.pin_params or {}).items()}
        out.devices.append(d)
        legacy_dev[name] = legacy_sep.join(path)
        if hparent is not None:
            hparent.devices.append(path)
        return d

    def mapnet(n, ipath, netmap):
        if n in netmap:
            return netmap[n]
        if is_global(n):
            g = gmap.get(key(n), n)
            origin.setdefault(g, "user")
            return g
        if not ipath:
            origin.setdefault(n, "user")
            return n
        new = name_sep.join(ipath + (n,))
        origin[new] = "hier"
        legacy_net[new] = legacy_net_of(n, ipath)
        return new

    keep = {key(k) for k in keep_cells}

    def expand(dev, ipath, netmap, scope, mchain, hparent, depth):
        if dev.kind != "subckt":
            leaf(dev, ipath, netmap, scope, mchain, hparent)
            return
        cell = cells.get(key(dev.model))
        path = ipath + (dev.name,)
        name = name_sep.join(path)
        if cell is not None and key(dev.model) in keep and len(dev.pins) == len(cell.ports):
            kd = leaf(dev, ipath, netmap, scope, mchain, hparent)     # kept unexpanded (*n2s:keep): one block device
            kd.model = cell.name
            kd.pin_names = tuple(cell.ports)
            return
        if cell is None:
            if allow_blackbox:
                bb = leaf(dev, ipath, netmap, scope, mchain, hparent)
                bb.kind, bb.blackbox = "blackbox", True
                bb.meta_note = "undefined subckt kept as a black box"
                return
            problems.append((dev, f"{name}: subckt {dev.model!r} is not defined (flatten; allow_blackbox=True "
                                  f"keeps it as a black box)"))
            return
        if not cell.devices:
            bb = leaf(dev, ipath, netmap, scope, mchain, hparent)
            bb.kind, bb.blackbox = "blackbox", True
            bb.pin_names = tuple(cell.ports)
            bb.pins = {p: bb.pins[r] for p, r in zip(cell.ports, list(bb.pins))} if len(cell.ports) == len(bb.pins) \
                else bb.pins
            return
        if depth > 64 or any(h == key(dev.model) for h in _stack):
            problems.append((dev, f"{name}: recursive instantiation of {dev.model!r}"))
            return
        outer = [mapnet(n, ipath, netmap) for n in dev.pins.values()]
        if len(outer) != len(cell.ports):
            problems.append((dev, f"{name}: {len(outer)} nodes for subckt {cell.name} with {len(cell.ports)} ports"))
            return
        inst_raw = {k: v for k, v in (dev.params_raw or dev.params).items()}
        m_inst = Decimal(1)
        if "m" in inst_raw:
            try:
                st = PR.NUM.classify(str(inst_raw["m"]).strip(), nd)
                m_inst = st[1] if st[0] == "num" else eval_text(str(inst_raw["m"]), scope)
            except PR.ParamError as e:
                raise _FlattenError(f"{name}: m={inst_raw['m']}: {e}") from e
        inst_params = {k: v for k, v in inst_raw.items() if k != "m"}
        local = dict(pbs.get(key(cell.name), {}) or cell.local_params or {})
        child = PR.Scope(path="/".join(path) + "/", instance=inst_params, local=local,
                         defaults=dict(cell.defaults or {}), parent=scope, cell=cell.name)
        env = {}
        for n in list(child.defaults) + list(child.local) + list(child.instance):
            try:
                env[n] = PR._ScopedEval(glob_params, PR.precedence(dialect, options) or "local_first",
                                        dialect).name_value(n, child)
            except PR.ParamError:
                env[n] = (child.instance.get(n) or child.local.get(n) or child.defaults.get(n))
        portmap = {p: o for p, o in zip(cell.ports, outer)}
        h = HInst(path=path, cell=cell.name, portmap=portmap, params_inst=dict(inst_raw), env_resolved=env,
                  m=m_inst)
        hier[path] = h
        if hparent is not None:
            hparent.children.append(path)
        expanded.add(key(cell.name))
        local_map = {}
        for p, o in zip(cell.ports, outer):
            local_map[p] = o
        _stack.append(key(dev.model))
        try:
            for sd in cell.devices:
                expand(sd, path, local_map, child, mchain + ((m_inst,) if "m" in inst_raw else ()), h,
                       depth + 1)
        finally:
            _stack.pop()

    _stack: list = []
    try:
        for d in c.devices:
            expand(d, (), {}, top_scope, (), None, 0)
    except _FlattenError as e:
        problems.append((None, str(e)))
    if problems:
        led = c.ledger
        msgs = []
        for dev, why in problems:
            sid = getattr(dev, "src", None) if dev is not None else None
            msgs.append(f"{sid or c.name}: {why}")
            if led is not None and sid is not None:
                for s in led.statements:
                    if s.id == sid:
                        s.disposition, s.reason = "rejected", why
                led.complete = False
        if strict:
            raise UnsupportedNetlistError(f"{len(msgs)} problem(s) flattening {c.name}:\n" +
                                          "\n".join("  " + m for m in msgs))
        out.meta["flatten_problems"] = msgs
    for k, s in out.subckts.items():
        if key(k) in expanded:
            try:
                s.drawn = True
            except AttributeError:
                pass
    out.hierarchy = hier
    out.legacy_names = {"devices": legacy_dev, "nets": legacy_net}
    out.net_origin = {n: origin.get(n, "user") for n in out.nets()}
    for p in out.ports:
        out.net_origin.setdefault(p, "user")
    if not out.interface.ports and out.ports:
        out.interface = _declared_interface(out.ports, out, ctx.get("pin_dirs") or {}, dialect)
    else:
        iface = Interface(**{f: getattr(out.interface, f) for f in ("ports", "ground", "aliases", "ground_alias",
                                                                     "supply_alias", "dialect", "source")})
        iface.rails = {}
        _fill_rails(iface, set(out.nets()), out.globals)
        out.interface = iface
    for d in out.devices:
        _derive_oriented(d, out)
    return out


# ============================================================================= Canon values (profile 'r3', K3)
def to_canon(c: Circuit) -> Circuit:
    """Switch Device.model / Device.params of a strict-front-end circuit to the §2.2 types (in place):
    model -> Canon('id') | None (bare kind keywords give None), params -> {key: Canon} (Canon.text = the raw text or
    expression, Canon.value = the evaluated value, Canon.scope = the scope path). Subckt bodies are converted too."""
    from .semantics import Canon, canon_model, canon_source, canon_value
    from .spice import params as PR

    def conv_dev(d: Device, env: dict):
        nd = PR.num_dialect(d.dialect or c.dialect)
        vals = d.__dict__.get("_pvalues", {})
        newp = {}
        for k, v in d.params.items():
            if isinstance(v, Canon):
                newp[k] = v
                continue
            raw = d.params_raw.get(k, v)
            if k == "ctrl":
                newp[k] = Canon("id", str(v), None, None, nd)
                continue
            if d.kind in ("vsrc", "isrc") and k == "value":
                newp[k] = canon_source(str(raw), nd, vals.get(k, (None, None, None))[2])
                continue
            if k in vals:
                text, value, scope = vals[k]
                kind = "num" if PR.NUM.classify(str(text).strip(), nd)[0] == "num" else "expr"
                newp[k] = Canon(kind, str(text), value, scope, nd)
                continue
            try:
                newp[k] = canon_value(str(raw), nd, None, env, strict=False)
            except Exception:  # noqa: BLE001
                newp[k] = Canon("text", str(raw), None, None, nd)
        d.params = newp
        d.model = canon_model(d.model, d.kind, nd) if d.model else None
        if d.pin_params:
            d.pin_params = {r: frozenset((k, newp.get(k, v)) for k, v in rec) for r, rec in d.pin_params.items()}
        if d.kind == "coupling" and "k" in d.refs and not isinstance(d.refs["k"], Canon):
            d.refs["k"] = newp.get("k") or canon_value(str(d.refs["k"]), nd, strict=False)

    env = dict(c.params or {})
    for d in c.devices:
        conv_dev(d, env)
    for s in (c.subckts or {}).values():
        for d in getattr(s, "devices", []) or []:
            if not isinstance(d.params, dict) or any(isinstance(v, Canon) for v in d.params.values()):
                continue
            conv_dev(d, env)
        nd = PR.num_dialect(getattr(s, "dialect", None) or c.dialect)
        for attr in ("defaults", "local_params"):
            dd = getattr(s, attr, None)
            if isinstance(dd, dict):
                setattr(s, attr, {k: (v if isinstance(v, Canon) else canon_value(str(v), nd, None, None,
                                                                                    strict=False))
                                  for k, v in dd.items()})
    c.meta["value_types"] = "canon"
    return c


# ============================================================================= emission
def topology_view(c: Circuit) -> str:
    """The round-2 `to_spice` text, byte-identical for round-2 circuits (frozen prompt view, I7 §4.5). For strict-
    front-end circuits it uses the round-2 spellings (`legacy_names`) and the round-2 value token (params_raw
    'value'), and omits kinds round 2 did not have (couplings, generic boxes, black boxes)."""
    if _is_r2_circuit(c):
        return _to_spice_r2(c)
    ldev = (c.legacy_names or {}).get("devices", {})
    lnet = (c.legacy_names or {}).get("nets", {})
    lines = [f"* {c.name}"]
    for d in c.devices:
        if d.kind in ("coupling", "generic", "blackbox"):
            continue
        name = ldev.get(d.name, d.name)
        nets = " ".join(lnet.get(n, n) for r, n in d.pins.items() if not (d.kind in ("npn", "pnp") and r == "s"))
        if d.kind in ("nmos", "pmos"):
            lines.append(f"{_prefixed(name, 'M')} {nets} {d.kind.upper()}")
        elif d.kind in ("npn", "pnp"):
            lines.append(f"{_prefixed(name, 'Q')} {nets} {d.kind.upper()}")
        elif d.kind == "subckt":
            lines.append(f"{_prefixed(name, 'X')} {nets} {d.model}")
        else:
            letter = {"res": "R", "cap": "C", "ind": "L", "diode": "D", "vsrc": "V", "isrc": "I",
                      "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H"}[d.kind]
            val = (d.params_raw or {}).get("value", d.params.get("value", ""))
            lines.append(f"{_prefixed(name, letter)} {nets} {val}".rstrip())
    lines.append(".end")
    return "\n".join(lines)


_EMIT_LETTER = {"res": "R", "cap": "C", "ind": "L", "diode": "D", "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G",
                "cccs": "F", "ccvs": "H", "coupling": "K", "subckt": "X", "blackbox": "X", "nmos": "M", "pmos": "M",
                "npn": "Q", "pnp": "Q"}
_BARE = {"res": {"resistor", "res"}, "cap": {"capacitor", "cap"}, "ind": {"inductor", "ind"},
         "vsrc": {"vsource"}, "isrc": {"isource"}, "diode": {"diode"}}


def _emit_name(d: Device) -> str:
    letter = d.letter or _EMIT_LETTER.get(d.kind, "X")
    if d.spiceprefix:
        letter = d.spiceprefix
    if d.generic:
        letter = d.letter
    name = d.name
    if name[:1].upper() == letter.upper() and "/" not in name:
        return name
    return f"{letter}.{'.'.join(d.path or tuple(name.split('/')))}" if (d.path and len(d.path) > 1) or "/" in name \
        else f"{letter}{name}"


def _write_spice_interim(c: Circuit) -> str:
    """Interim deck writer (until eda.spice_out.write_spice, WP-E): '*n2s:map' pragmas for every renamed instance,
    cards, devices from their verbatim parameter text, kept testbench statements, '.end'."""
    from .semantics import Canon
    lines = [f"* {c.name}"]
    body = []
    emitted = {}
    used = set()
    for d in c.devices:
        e = _emit_name(d)
        if e.lower() in used:
            raise ValueError(f"write_spice: emitted instance name {e!r} collides")
        used.add(e.lower())
        emitted[d.name] = e
    for d in c.devices:
        if emitted[d.name] != d.name:
            lines.append(f"*n2s:map inst {emitted[d.name]} {d.name}")
    for g in sorted(c.globals or ()):
        if g != "0":
            lines.append(f".global {g}")
    for k, v in (c.options or {}).items():
        lines.append(f".option {k}={v}")
    if "temp" in (c.sim_context or {}):
        lines.append(f".temp {c.sim_context['temp']}")
    deck = _deck_ctx(c)
    for k, v in (deck.get("params") or {}).items():
        lines.append(f".param {k}={v}")
    for name, mc in (c.models or {}).items():
        ps = " ".join(f"{k}={v}" if v != "" else k for k, v in mc.params_raw.items())
        lines.append(f".model {mc.name} {mc.type}" + (f" ({ps})" if ps else ""))
    flat_devs = {id(d) for d in c.devices}
    if any(d.kind == "subckt" for d in c.devices):
        for cell in (c.subckts or {}).values():
            if getattr(cell, "drawn", False) and not any(d.kind == "subckt" and d.model.lower() == cell.name.lower()
                                                          for d in c.devices):
                continue
            dflt = " ".join(f"{k}={v}" for k, v in (getattr(cell, "defaults", {}) or {}).items())
            lines.append(f".subckt {cell.name} {' '.join(cell.ports)}" + (f" params: {dflt}" if dflt else ""))
            for k, v in (getattr(cell, "local_params", {}) or {}).items():
                lines.append(f".param {k}={v}")
            for d in cell.devices:
                lines.append(_device_line(d, d.name))
            lines.append(f".ends {cell.name}")
    for d in c.devices:
        body.append(_device_line(d, emitted[d.name], emitted))
    lines += body
    for s in c.directives or []:
        raw = getattr(s, "raw", str(s))
        lines.append(raw)
    lines.append(".end")
    del flat_devs, Canon
    return "\n".join(lines)


def _txt(v) -> str:
    return getattr(v, "text", None) if hasattr(v, "text") and hasattr(v, "kind") else str(v)


def _device_line(d: Device, ename: str, emitted: dict | None = None) -> str:
    emitted = emitted or {}
    raw = dict(d.params_raw or {})
    if not raw:
        raw = {k: _txt(v) for k, v in d.params.items()}
    if d.dialect == "spectre":                 # Spectre numbers (M = mega) re-spelled for a SPICE deck
        from .spice import numbers as NUM
        for k, v in list(raw.items()):
            st, val, _ = NUM.classify(str(v), "spectre")
            if st == "num":
                raw[k] = NUM.format_eng(val)
    nets = " ".join(d.pins.values())
    model = _txt(d.model) if d.model is not None else ""
    if model and model.lower() in _BARE.get(d.kind, set()):
        model = ""
    kv = []
    pos = []
    if d.kind in ("res", "cap", "ind"):
        if "value" in raw:
            pos.append(raw.pop("value"))
        if model:
            pos.append(model)
    elif d.kind in ("vsrc", "isrc"):
        if "value" in raw:
            pos.append(raw.pop("value"))
        elif "dc" in raw:
            pos.append(raw.pop("dc"))
    elif d.kind in ("vcvs", "vccs"):
        if "value" in raw:
            pos.append(raw.pop("value"))
    elif d.kind in ("cccs", "ccvs"):
        ctrl = raw.pop("ctrl", None)
        ctrl = emitted.get(ctrl, ctrl) if ctrl else ctrl
        pos += [ctrl or "", raw.pop("value", "1")]
    elif d.kind == "coupling":
        ls = [emitted.get("/".join(x), "/".join(x)) for x in d.refs.get("l", [])]
        return f"{ename} {' '.join(ls)} {raw.get('k', '')}".rstrip()
    elif d.kind in ("diode",):
        pos.append(model or "D")
        if "area" in raw:
            pos.append(raw.pop("area"))
    elif d.kind in ("npn", "pnp"):
        pos.append(model or d.kind.upper())
        if "area" in raw:
            pos.append(raw.pop("area"))
    elif d.kind in ("nmos", "pmos"):
        pos.append(model or d.kind.upper())
    elif d.kind in ("subckt", "blackbox"):
        pos.append(model)
    elif d.generic:
        if d.model:
            pos.append(model)
        if d.letter == "W" and "ctrl" in raw:
            ctrl = raw.pop("ctrl")
            pos.insert(0, emitted.get(ctrl, ctrl))
        if "area" in raw:
            pos.append(raw.pop("area"))
    for k, v in raw.items():
        if k == "ctrl":
            continue
        kv.append(f"{k}={v}")
    return " ".join(x for x in [ename, nets, *pos, *kv] if x != "")


# ============================================================================= loaders
def load_analoggenie_jsonl(path: str, profile: str | None = "r2"):
    """Yield (idx, caption, Circuit) from the AnalogGenie-format jsonl shipped with Masala-CHAI.
    profile='r2' (default): the round-2 parser (the round-2 benchmark, bit-identical); None / 'r3': the strict front
    end with title=False and dialect='spectre_inst' (I7 §4.2 call-site table)."""
    import json
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            row = json.loads(line)
            msgs = row["messages"]
            caption = next(m["content"] for m in msgs if m["role"] == "user")
            net = next(m["content"] for m in msgs if m["role"] == "assistant")
            if profile == "r2":
                yield i, caption, parse_netlist(net, name=f"ag{i:04d}", profile="r2")
            else:
                yield i, caption, parse_netlist(net, name=f"ag{i:04d}", title=False, dialect="spectre_inst",
                                                profile=profile, duplicates="rename")
