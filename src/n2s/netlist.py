"""Circuit data model and SPICE / Spectre-style netlist parsing.

Supported syntax
  * Berkeley SPICE: M/Q/R/C/L/D/V/I/E/F/G/H/X cards, '+' continuations, .subckt/.ends,
    .model (to resolve device polarity), comments ('*', ';', '$', '//').
  * Mutual inductance: ``K<name> L1 L2 [L3 ...] <coefficient>`` (2 or more inductors, as some dialects allow) is kept
    per scope in ``Circuit.couplings`` (name, inductor names as written, coefficient text verbatim); it is not a
    device (no pins). Inductor references are case-insensitive, like every SPICE name. Every K card is kept, also
    one that is not a valid coupling of its scope (a reference that is no inductor of the scope, fewer than two
    references, no coefficient): `Coupling.problem` says what is wrong, and the comparison reports it instead of
    the card disappearing on one side. Spectre's ``K1 mutual_inductor coupling=0.9 ind1=L1 ind2=L2`` is read too.
  * Spectre-style instance lines as used by AnalogGenie / Cadence exports:
    ``M0 (d g s b) nmos4``, ``R1 (a b) resistor``, ``I5 (n1 n2 ...) TRANSMISSION_GATE``.
"""
from __future__ import annotations

import contextvars
import re
from contextlib import contextmanager
from dataclasses import dataclass, field

# ----------------------------------------------------------------------------- model
PIN_ROLES = {
    "nmos": ("d", "g", "s", "b"),
    "pmos": ("d", "g", "s", "b"),
    "npn": ("c", "b", "e"),
    "pnp": ("c", "b", "e"),
    "njfet": ("d", "g", "s"),
    "pjfet": ("d", "g", "s"),
    "switch": ("p", "n", "cp", "cn"),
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

    def nets(self):
        return list(self.pins.values())


@dataclass
class Coupling:
    """A mutual-inductance statement `K<name> L1 L2 [...] <value>` of one scope: a netlist element without pins."""
    name: str
    inductors: tuple               # inductor names as written (2 or more); compare case-insensitively
    value: str = ""                # the coupling coefficient, text verbatim ('1', '{k}', '0.99')
    # why the card is not a valid coupling of its scope ('' = valid; coupling_problem); set by parse_netlist, not
    # part of equality
    problem: str = field(default="", compare=False)

    def key(self) -> tuple:
        return (self.name.lower(), frozenset(x.lower() for x in self.inductors))

    def card(self) -> str:
        return " ".join([self.name, *self.inductors, self.value]).rstrip()


@dataclass
class Circuit:
    name: str
    devices: list
    ports: list = field(default_factory=list)
    subckts: dict = field(default_factory=dict)   # name -> Circuit (definitions, if present)
    # a definition with behavioural cards (B sources), which the device model cannot represent: its instances stay
    # opaque blocks when flattening - the same rule the hierarchical writer uses (xschem_hier.behavioural_cells), so
    # the deck and xschem's netlist of the drawing are compared on equal terms
    opaque: bool = False
    couplings: list = field(default_factory=list)  # Coupling statements of this scope (K cards)
    # a definition's parameter defaults (`.subckt name ports params: k=1 l1=1n`; keys lower case, values verbatim):
    # an instance that does not pass a parameter gets its default, so the delivered netlist must carry them
    params: dict = field(default_factory=dict)
    # set on a cell drawn on its own (io/xschem_hier.cell_circuit): model -> the longest instance name of that model in
    # the whole design, so every instance of one definition gets one block symbol (realize.block_name_widths)
    design_block_names: dict = field(default_factory=dict)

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
        """Serialize as Berkeley-SPICE-like text (pins in canonical role order). Device names get their element
        letter when they lack it (`X1.LP` -> `LX1.LP`); a coupling's references are spelled like the emitted device
        they name (case-insensitive), so the K card still couples those inductors."""
        lines = [f"* {self.name}"]
        emitted = {d.name.lower(): _prefixed(d.name, _LETTER.get(d.kind, "X")) for d in self.devices}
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
        for k in self.couplings:
            refs = " ".join(emitted.get(x.lower(), x) for x in k.inductors)
            lines.append(f"{_prefixed(k.name, 'K')} {refs} {k.value}".rstrip())
        lines.append(".end")
        return "\n".join(lines)


def _prefixed(name, letter):
    return name if name[:1].upper() == letter else letter + name


_LETTER = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "subckt": "X", "res": "R", "cap": "C", "ind": "L",
           "diode": "D", "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H"}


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


def rail_roles() -> tuple[frozenset, frozenset]:
    """(supply, ground) nets of the current rail context (empty outside one)."""
    return _RAILS.get()


from functools import lru_cache as _lru_cache

_SUP_RE = re.compile(r"(?:(?:a|d)?vdd[a-z0-9_]*!?|vcc[a-z0-9_]*)")


@_lru_cache(maxsize=8192)
def is_ground_by_name(net: str) -> bool:
    return net.lower() in GROUND_NAMES


@_lru_cache(maxsize=8192)
def is_supply_by_name(net: str) -> bool:
    n = net.lower()
    return n in SUPPLY_NAMES or bool(_SUP_RE.fullmatch(n))


def is_ground(net: str) -> bool:
    sup, gnd = _RAILS.get()
    return is_ground_by_name(net) or (bool(gnd) and net in gnd)


def is_supply(net: str) -> bool:
    sup, gnd = _RAILS.get()
    if gnd and net in gnd:
        return False
    return is_supply_by_name(net) or (bool(sup) and net in sup)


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
        elif out and out[-1].endswith("\\"):       # HSPICE / Spectre continuation: a line ending in a backslash
            out[-1] = out[-1][:-1].rstrip() + " " + line.strip()
        else:
            out.append(line.strip())
    if out and out[-1].endswith("\\"):
        out[-1] = out[-1][:-1].rstrip()
    return out


def model_cards(text: str) -> str:
    """The `.model` cards of a deck (continuations joined), one per line: the polarity table of its devices."""
    return "\n".join(l for l in _join_continuations(text) if l.split() and l.split()[0].lower() == ".model")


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
            elif typ in ("njf", "pjf"):
                models[t[1].lower()] = "njfet" if typ == "njf" else "pjfet"

    top = Circuit(name=name, devices=[])
    stack = [top]
    for l in lines:
        t = l.split()
        if not t:
            continue
        kw = t[0].lower()
        if kw == ".subckt":
            hdr = []
            for p_ in t[2:]:
                if p_.lower().rstrip(":") in ("params", "param") or "=" in p_:
                    break
                hdr.append(p_)
            sub = Circuit(name=t[1], devices=[], ports=hdr, params=subckt_defaults(t[2 + len(hdr):]))
            top.subckts[t[1]] = sub
            stack.append(sub)
            continue
        if kw == ".ends":
            if len(stack) > 1:
                stack.pop()
            continue
        if kw.startswith(".") or kw in ("end", "simulator", "global", "include", "parameters"):
            continue
        if kw[:1] == "k" and not _SPECTRE_RE.match(l):
            stack[-1].couplings.append(parse_coupling(l))      # every K card is kept (problem: check_couplings)
            continue
        dev = _parse_device_line(l, models)
        if dev is not None:
            stack[-1].devices.append(dev)
        elif t[0][:1] in ("B", "b"):
            stack[-1].opaque = True
    for scope in [top, *top.subckts.values()]:
        _resolve_x_cards(scope, top.subckts, models)
    if not any(l.lower().startswith("simulator lang=spectre") for l in lines):
        for scope in [top, *top.subckts.values()]:     # SPICE node names are case-insensitive
            _canon_case(scope)
    for scope in [top, *top.subckts.values()]:
        check_couplings(scope)
    if flatten and top.subckts:
        top = flatten_circuit(top)
    _uniquify_names(top)
    return top


_NUMBER_TOKEN = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?[a-zA-Z]*")


_DEFAULT_RE = re.compile(r"([A-Za-z_][\w.]*)\s*=\s*(\{[^}]*\}|'[^']*'|\"[^\"]*\"|[^\s=]+)")


def subckt_defaults(tokens) -> dict:
    """Parameter defaults of a `.subckt` header after its ports (`params: k=1 l1=1n`, the `params:` keyword optional,
    as xschem writes them): {name (lower case): value text}."""
    text = " ".join(tokens)
    text = re.sub(r"(?i)^\s*params?\s*:", " ", text)
    return {k.lower(): v for k, v in _DEFAULT_RE.findall(text)}


def parse_coupling(line: str):
    """A K card -> Coupling; None only when the line is not a K card. Never drops a K card: the references are the
    tokens after the name up to the coefficient, the coefficient is the rest of the line verbatim from the first
    token that is a number, an expression (`{...}`, quotes) or has '=', or else the last token (a bare parameter,
    `K1 L1 L2 Lk`). Spectre's `K1 mutual_inductor coupling=0.9 ind1=L1 ind2=L2` gives references ind1, ind2, ...
    and the coefficient `coupling`. Whether the card is a valid coupling of its scope (2+ references to inductors,
    a coefficient) is decided with the scope's devices (check_couplings); here only the syntax is recorded:
    `K1 L1 0.5`, `K1 L1 L2` (no number: the last token is taken as the coefficient until check_couplings sees
    that it names an inductor) and `K9 L1,L2 1` all parse, with a problem."""
    t = line.split()
    if not t or t[0][:1].upper() != "K":
        return None
    name, rest = t[0], t[1:]
    if rest and rest[0].lower() == "mutual_inductor":                # Spectre
        kv = {}
        for tok in rest[1:]:
            if "=" in tok:
                a, b = tok.split("=", 1)
                kv[a.lower()] = b
        refs = [kv[k] for k in sorted((k for k in kv if re.fullmatch(r"ind\d+", k)), key=lambda k: int(k[3:]))]
        k = Coupling(name, tuple(refs), kv.get("coupling", kv.get("k", "")))
        k.problem = coupling_problem(k)
        return k
    cut = next((i for i, tok in enumerate(rest)
                if tok[:1] in "{'\"" or "=" in tok or _NUMBER_TOKEN.fullmatch(tok)), None)
    if cut is None:                                                  # no number: the last token is the value
        cut = max(len(rest) - 1, 0)
    refs = rest[:cut]
    value = ""
    if cut < len(rest):
        m = re.match(r"^\s*" + r"\s+".join(re.escape(x) for x in t[:1 + cut]) + r"\s+(.*?)\s*$", line)
        value = m.group(1) if m else " ".join(rest[cut:])
    k = Coupling(name=name, inductors=tuple(refs), value=value)
    k.problem = coupling_problem(k)
    return k


def coupling_problem(k: Coupling, devices=None) -> str:
    """Why `k` is not a valid coupling ('' if it is): fewer than two references, no coefficient, and - given the
    scope's `devices` - a reference that names no inductor of the scope (case-insensitive)."""
    out = []
    if len(k.inductors) < 2:
        out.append(f"{len(k.inductors)} inductor reference{'s' if len(k.inductors) != 1 else ''} (needs 2 or more)")
    if devices is not None:
        kind = {d.name.lower(): d.kind for d in devices}
        for x in k.inductors:
            got = kind.get(x.lower())
            if got != "ind":
                out.append(f"{x} is {'a ' + got + ' device' if got else 'not a device of this scope'}, "
                           "not an inductor")
    if not str(k.value).strip():
        out.append("no coefficient")
    return "; ".join(out)


def check_couplings(scope: Circuit) -> None:
    """Settle the couplings of one parsed scope against its devices: a coefficient that is the name of an inductor
    of the scope is a reference (`K1 L1 L2`: no coefficient), and `problem` is set (coupling_problem)."""
    kind = {d.name.lower(): d.kind for d in scope.devices}
    for k in scope.couplings:
        v = str(k.value).strip()
        if v and " " not in v and kind.get(v.lower()) == "ind":
            k.inductors, k.value = (*k.inductors, v), ""
        k.problem = coupling_problem(k, scope.devices)


def resolve_coupling(k: Coupling, devices) -> tuple:
    """The coupling's inductor references spelled like the scope's devices (case-insensitive; unknown names kept)."""
    by_low = {d.name.lower(): d.name for d in devices}
    return tuple(by_low.get(x.lower(), x) for x in k.inductors)


def coupling_groups(couplings) -> list:
    """Coupled windings: connected groups of inductors over the couplings, [(sorted inductor names, [Coupling])],
    in the order of their first coupling. Names compare case-insensitively (first spelling kept)."""
    parent: dict = {}
    spell: dict = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for k in couplings:
        low = [x.lower() for x in k.inductors]
        for x, lx in zip(k.inductors, low):
            spell.setdefault(lx, x)
            find(lx)
        for lx in low[1:]:
            ra, rb = find(low[0]), find(lx)
            if ra != rb:
                parent[ra] = rb
    groups: dict = {}
    order: list = []
    for k in couplings:
        r = find(k.inductors[0].lower())
        if r not in groups:
            groups[r] = []
            order.append(r)
        groups[r].append(k)
    out = []
    for r in order:
        members = sorted({spell[lx] for lx in parent if find(lx) == r}, key=str.lower)
        out.append((members, groups[r]))
    return out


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
            # an empty quoted token is an empty DC value (LTspice writes `Vin n4 0 "" AC 1`): it means no value and
            # is dropped; kept, xschem's save turns the escaped quotes into `""" AC 1"`, read back as `AC 1`, and the
            # name-bound compare fails on a value that was never there (readability review F6)
            val = " ".join(x for x in rest[2:] if x not in ('""', "''"))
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
        if letter == "S" and len(rest) >= 5:   # voltage-controlled switch: S p n cp cn model
            return _make_device(inst, "switch", rest[:4], rest[4], params)
        if letter == "W" and len(rest) >= 4:   # current-controlled switch: W p n vctrl model
            params.setdefault("ctrl", rest[2])
            d = _make_device(inst, "switch", rest[:2] + ["", ""], rest[3], params)
            if d is not None:
                d.pins = {"p": rest[0], "n": rest[1]}
            return d
        if letter == "J":
            model = rest[3] if len(rest) > 3 else "NJF"
            kind = models.get(model.lower()) or ("pjfet" if re.search(r"pjf|pjfet|^p", model.lower()) else "njfet")
            return _make_device(inst, kind if kind in ("njfet", "pjfet") else "njfet", rest[:3], model, params)
        if letter == "X":
            return _make_device(inst, "subckt", rest[:-1], rest[-1], params)
    except (IndexError, ValueError):
        return None
    return None


_X_MOS = re.compile(r"(^|_)(n|p)fet|(^|_)(n|p)ch(_|$)|(^|_)(n|p)mos|nmos|pmos", re.I)
_X_BJT = re.compile(r"(^|_)(npn|pnp)", re.I)


def _resolve_x_cards(scope: Circuit, subckts: dict, models: dict):
    """X cards: a PDK transistor called as a sub-circuit (sky130_fd_pr__nfet_01v8, nch_lvt, ...) with no local
    definition becomes a MOS/BJT device (the card name is kept); an instance of a defined sub-circuit names its
    pins after the definition's ports (lower case), so roles read like the cell interface (inp, out, vdd, ...)."""
    out = []
    for d in scope.devices:
        if d.kind == "subckt":
            nets = list(d.pins.values())
            if d.model in subckts:
                ports = subckts[d.model].ports
                if len(ports) == len(nets):
                    names, seen = [], {}
                    for p_ in ports:
                        k = p_.lower()
                        seen[k] = seen.get(k, 0) + 1
                        names.append(k if seen[k] == 1 else f"{k}_{seen[k]}")
                    d.pins = dict(zip(names, nets))
            elif _X_MOS.search(d.model or "") and len(nets) in (3, 4):
                d2 = _make_device(d.name, _mos_polarity(d.model, models), nets, d.model, d.params)
                if d2 is not None:
                    d = d2
            elif _X_BJT.search(d.model or "") and len(nets) in (3, 4):
                d2 = _make_device(d.name, _bjt_polarity(d.model, models), nets[:3], d.model, d.params)
                if d2 is not None:
                    d = d2
        out.append(d)
    scope.devices = out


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


def expandable(subckts: dict, model: str, _stack=()) -> bool:
    """A definition that can be inlined - and drawn as an editable cell: present, non-empty, no behavioural cards,
    and every sub-circuit instance in it expandable too. Anything else stays an opaque block on both sides of a
    comparison (the rule of xschem_hier.drawable_cells)."""
    sub = subckts.get(model) or next((v for k, v in subckts.items() if k.lower() == (model or "").lower()), None)
    if sub is None or sub.opaque or not sub.devices or model in _stack:
        return False
    return all(d.kind != "subckt" or expandable(subckts, d.model, _stack + (model,)) for d in sub.devices)


def flatten_circuit(c: Circuit, sep: str = ".") -> Circuit:
    """Inline subcircuit instances whose definitions are expandable (recursive); others stay opaque blocks.
    Couplings of an inlined definition are renamed like its devices (`X1.K1` couples `X1.LP` `X1.LS`)."""
    out = Circuit(name=c.name, devices=[], ports=list(c.ports),
                  couplings=[Coupling(k.name, resolve_coupling(k, c.devices), k.value, k.problem)
                             for k in c.couplings])

    def expand(dev: Device, prefix: str, netmap: dict, depth: int):
        model = dev.model if dev.model in c.subckts else next(
            (k for k in c.subckts if k.lower() == (dev.model or "").lower()), dev.model)
        if dev.kind == "subckt" and model in c.subckts and expandable(c.subckts, model) and depth < 16:
            sub = c.subckts[model]
            keys = [k.lower() for k in dev.pins]
            if set(keys) == {p_.lower() for p_ in sub.ports} and len(keys) == len(sub.ports):
                by_name = {k.lower(): v for k, v in dev.pins.items()}   # pins named after the ports: bind by name
                outer = [by_name[p_.lower()] for p_ in sub.ports]
            else:
                outer = list(dev.pins.values())                            # positional (p0.. or unknown names)
            local = {p: netmap.get(o, o) for p, o in zip(sub.ports, outer)}
            pre = f"{prefix}{dev.name}{sep}"
            for k in sub.couplings:
                out.couplings.append(Coupling(pre + k.name, tuple(pre + x for x in resolve_coupling(k, sub.devices)),
                                              k.value, k.problem))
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
