# Portions adapted from virtuoso-bridge-lite (https://github.com/Arcadia-1/virtuoso-bridge-lite), src/virtuoso_bridge/virtuoso/schematic/manifest.py, MIT License, Copyright (c) 2025-2026 Zhishuai Zhang, Xintian Li, Nan Sun, Lu Jie.
#   Adapted parts: the engineering-number parse/compare (`_engineering_number`, `_parameter_values_match` ->
#   `parse_number`, `values_equal`) and the partition-bijection split/merged reporting of `verify_manifest_circuit`
#   (-> `_partition`, `SplitNet`, `MergedNet`).
"""Verification v2 (round 7): the correctness contract checked after every change.

All checks work on round-2 `netlist.Circuit` objects (a `drawing.Drawing` gives one with `Drawing.to_circuit()`).
Hierarchy: both sides are compared flattened (`netlist.flatten_circuit`) and, when both keep subcircuit
definitions, each definition is also compared on its own, by name (diffs carry `scope` = the definition name; '' is
the flattened top). To check a drawn cell against a deck that only defines it as a `.subckt`, pass `cell(deck, name)`.

    compare_named(src, drawn, *, params=True, labels=None) -> NamedResult
        Name-bound equality. Every source device appears in the drawing under its own name (case-insensitive; a
        missing SPICE element letter is tolerated: '1' ~ 'M1') with the same kind and model; ONE injective net map
        source -> drawn is shared by all devices (MOS d/s and R/C/L ends may swap per device: the orientations are
        searched with propagation and small backtracking); parameters are equal (numbers by value with SPICE
        suffixes incl. meg, case-insensitive; expressions textually, modulo case and blanks; m/mult/nf default 1);
        declared ports are present by name and bound to the mapped nets; no extra device; no drawn net joins two
        source nets (an open pin is its own net on both sides); ground/supply nets keep their names; internal nets
        may be renamed to FRESH names, but a visible drawn name (label / port; `labels`) that names a different
        source net is a mislabel; drawn ports on a flat source sit on the source net of their name; mutual
        inductances (K cards) are present under their names with the same coupled inductor set (the source
        inductors' drawn devices) and the same coefficient (coupling_values_equal: numbers by value, anything
        else as text with its braces / quotes); a drawn K card that is not a valid coupling (netlist.
        coupling_problem) is a `malformed_coupling` unless it reproduces the source card of its name. Every
        difference is a typed record (`Diff` subclasses) with blame (device / device.pin). Ground spellings
        0 / gnd / gnd! are one node on both sides (SPICE semantics); nothing else is collapsed. Subcircuit
        instance pins are bound to the definition's ports by role name, not by dict order.

    iso(src, drawn, *, body='auto', strict_ds=False, budget=2_000_000) -> IsoResult
        Anonymous device-net graph isomorphism (names ignored): device kinds as node colours (subcircuit instances
        by cell name), net colours = rail class (ground / supply / signal; ports of compared definitions are
        coloured too), edge label = multiset of terminal roles (MOS d/s merged to 'ds' unless strict_ds; R/C/L
        ends interchangeable). Only the exact ground spellings 0/gnd/gnd! are collapsed: 'vss' stays a separate
        node when it appears next to '0'. Couplings are nodes too (colour 'K', one edge per coupled inductor),
        so a lost or re-attached coupling breaks the isomorphism. Bodies: 'compare' keeps MOS body pins,
        'ignore' drops them, 'auto' drops them iff either side leaves them unwritten or has every body on its
        conventional rail (NMOS -> ground, PMOS -> supply). Engine: Weisfeiler-Lehman colour refinement (an
        invariant: differing colours prove a mismatch), then networkx VF2 on the refined colours, then (symmetric circuits such as rings and
        arrays, where VF2 backtracks for long) an exact individualization-refinement search; all under one
        node-visit budget. A budget hit is never a mismatch (exact=None, budget_exceeded=True).

    device_type_f1(a, b), connection_f1(a, b)   partial credit (multiset F1)
    netgen_lvs(spice_a, spice_b, cell_a, cell_b) -> {ran, match, verdict, log_tail, ...}   Netgen LVS, batch mode
        (generic setup: MOS d/s and R/C/L ends permutable, no parallel/series merging, properties compared)
    lvs_spice(c, cell) / netgen_circuits(a, b)     a Circuit as an LVS deck / Netgen on two Circuits
    verify_pair(src, drawn) -> dict                compare_named + iso + partial credit, JSON-ready
    stage_twice(build, src) -> StageResult         build/check twice from disk; identical results required
"""
from __future__ import annotations

import hashlib
import inspect
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

import networkx as nx
from networkx.algorithms import isomorphism as nx_iso

from .netlist import (
    PIN_ROLES,
    SYMMETRIC_2T,
    Circuit,
    expandable,
    flatten_circuit,
    is_ground_by_name,
    is_supply_by_name,
)

MOS = ("nmos", "pmos")
# terminals that may swap per device (as Netgen's `permute default`)
PERMUTE = {"nmos": ("d", "s"), "pmos": ("d", "s"), "res": ("p", "n"), "cap": ("p", "n"), "ind": ("p", "n")}
GROUND_ALIASES = frozenset({"0", "gnd", "gnd!"})        # the only spellings collapsed into one node
ELEMENT_LETTER = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "res": "R", "cap": "C", "ind": "L",
                  "diode": "D", "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H",
                  "subckt": "X"}
PARAM_DEFAULTS = {"m": "1", "mult": "1", "nf": "1"}    # a missing key equals its default
IGNORED_PARAMS = frozenset({"inst"})                     # provenance keys, not electrical (round-2 extract adds 'inst')
ORIENT_BUDGET = 200_000                                  # branch points of the d/s / R-C-L orientation search
# Editor-generated names of unlabelled nets (xschem / Virtuoso 'net12', round-2 extract '_u3', LTspice 'N001',
# Eagle 'N$4', KiCad 'Net-(R1-Pad2)', round-6 'n2s_auto_*', ours '(unconnected M1.g)' / 'n2s_open_*'). Such a name
# is not visible in the drawing, so it may coincide with the name of a different source net without a mislabel.
AUTO_NET_RE = re.compile(r"(?i)^(?:#?net\d+|_u\d+|n\d{3}|n\$\d+|net-\(.*\)|n2s_(?:auto|open)_.*|\(unconnected .*\))$")


def is_auto_net(name: str) -> bool:
    """Is `name` an editor-generated net name (checked on its last hierarchical segment, 'X1.net3' -> 'net3')?"""
    return bool(AUTO_NET_RE.match(name)) or bool(AUTO_NET_RE.match(name.rsplit(".", 1)[-1]))


# ============================================================================ numbers (adapted from VB, MIT)
_NUM_RE = re.compile(r"\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)\s*([a-zA-Z]*)\s*")
_SCALE = {"t": 1e12, "g": 1e9, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15, "a": 1e-18}


def parse_number(value) -> float | None:
    """SPICE engineering number -> float, or None if `value` is not a plain number.

    Case-insensitive; the first letters of the suffix decide ('meg' and 'mil' before 'm'), later letters are units
    ('10pF', '1MEGohm', '2.5ns'); a suffix without a scale letter is a unit ('5V'). 'x' (HSPICE mega vs ngspice 1) and
    a bare 'e' (malformed exponent) are ambiguous -> None, as is anything else after the number ('4k7')."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    m = _NUM_RE.fullmatch(str(value))
    if not m:
        return None
    mant, suf = float(m.group(1)), m.group(2).lower()
    if not suf:
        return mant
    if suf.startswith("meg"):
        return mant * 1e6
    if suf.startswith("mil"):
        return mant * 25.4e-6
    if suf[0] in ("x", "e"):
        return None
    return mant * _SCALE.get(suf[0], 1.0)


def _num_eq(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-24)


def _norm_text(v) -> str:
    s = re.sub(r"\s+", "", str(v)).lower()
    if len(s) >= 2 and (s[0], s[-1]) in (("{", "}"), ("'", "'"), ('"', '"')):
        s = s[1:-1]
    return s


_TOK_RE = re.compile(r"[(){}=]|[^\s,(){}=]+")


def coupling_values_equal(a, b) -> bool:
    """Coupling coefficients equal? Numbers by value (SPICE suffixes); anything else as text without blanks,
    case-insensitively, delimiters kept: a K card's `kk` and `{kk}` differ in SPICE (a parameter is substituted only
    inside braces), so values_equal's outer-brace / quote stripping does not apply. A plain number inside braces or
    quotes is that number (`{0.5}` == `0.5`)."""
    def num(v):
        t = str(v).strip()
        if len(t) >= 2 and (t[0], t[-1]) in (("{", "}"), ("'", "'"), ('"', '"')):
            t = t[1:-1]
        return parse_number(t)

    na, nb = num(a), num(b)
    if na is not None and nb is not None:
        return _num_eq(na, nb)
    return re.sub(r"\s+", "", str(a)).lower() == re.sub(r"\s+", "", str(b)).lower()


def values_equal(a, b) -> bool:
    """Parameter values equal? Numbers by value (SPICE suffixes); otherwise token by token (numeric tokens by value,
    others case-insensitively: 'DC 1.8' == 'dc 1800m'), else the whole text modulo case/blanks/outer {} or quotes."""
    if a is None or b is None:
        return a is None and b is None
    na, nb = parse_number(a), parse_number(b)
    if na is not None and nb is not None:
        return _num_eq(na, nb)
    ta, tb = _TOK_RE.findall(str(a)), _TOK_RE.findall(str(b))
    if ta and len(ta) == len(tb):
        same = True
        for x, y in zip(ta, tb):
            nx_, ny_ = parse_number(x), parse_number(y)
            if nx_ is not None and ny_ is not None:
                same = _num_eq(nx_, ny_)
            else:
                same = x.lower() == y.lower()
            if not same:
                break
        if same:
            return True
    return _norm_text(a) == _norm_text(b)


# ============================================================================ typed diffs
def _term(t) -> str:
    return f"{t[0]}.{t[1]}"


@dataclass(kw_only=True)
class Diff:
    """One difference between source and drawing. `scope` = '' (flattened top) or a subcircuit definition name."""
    scope: str = ""
    kind = "diff"

    def terminals(self) -> list[tuple[str, str]]:
        return []

    def devices(self) -> list[str]:
        d = getattr(self, "device", None)
        return [d] if d else sorted({t[0] for t in self.terminals()})

    def blame(self) -> list[str]:
        """What to look at: 'dev.pin' terminals for net diffs, device names for device diffs, port names."""
        ts = self.terminals()
        if ts:
            return [_term(t) for t in ts]
        return self.devices()

    def message(self) -> str:
        return self.kind

    def __str__(self) -> str:
        return (f"[{self.scope}] " if self.scope else "") + self.message()

    def to_dict(self) -> dict:
        d = json.loads(json.dumps(asdict(self)))     # tuples -> lists (stable, JSON-ready)
        return {"kind": self.kind, **d}


@dataclass
class MissingDevice(Diff):
    device: str
    src_kind: str = ""
    kind = "missing_device"

    def message(self):
        return f"device {self.device} ({self.src_kind}) is not in the drawing"


@dataclass
class ExtraDevice(Diff):
    device: str
    drawn_kind: str = ""
    kind = "extra_device"

    def message(self):
        return f"device {self.device} ({self.drawn_kind}) is in the drawing but not in the source"


@dataclass
class KindMismatch(Diff):
    device: str
    src: str
    drawn: str
    kind = "kind_mismatch"

    def message(self):
        return f"{self.device}: kind {self.src} drawn as {self.drawn}"


@dataclass
class ModelMismatch(Diff):
    device: str
    src: str
    drawn: str
    kind = "model_mismatch"

    def message(self):
        return f"{self.device}: model {self.src or '(none)'} drawn as {self.drawn or '(none)'}"


@dataclass
class PinMismatch(Diff):
    device: str
    src_roles: tuple
    drawn_roles: tuple
    kind = "pin_mismatch"

    def message(self):
        return f"{self.device}: pins {list(self.src_roles)} drawn as {list(self.drawn_roles)}"


@dataclass
class ParamMismatch(Diff):
    device: str
    name: str
    src: str | None
    drawn: str | None
    kind = "param_mismatch"

    def message(self):
        if self.drawn is None:
            return f"{self.device}: parameter {self.name}={self.src} is missing in the drawing"
        if self.src is None:
            return f"{self.device}: extra parameter {self.name}={self.drawn} in the drawing"
        return f"{self.device}: parameter {self.name}={self.src} drawn as {self.drawn}"


@dataclass
class SplitNet(Diff):
    """A source net whose terminals landed on several drawn nets. `groups`: drawn net -> [(device, drawn pin)], the
    main piece first (spelled like the source net, else the largest); the other groups are the likely
    misconnections and are what `blame()` returns."""
    src_net: str
    groups: dict
    kind = "split_net"

    def terminals(self):
        return [t for ts in list(self.groups.values())[1:] for t in ts] or \
            [t for ts in self.groups.values() for t in ts]

    def devices(self):
        return sorted({t[0] for ts in self.groups.values() for t in ts})

    def message(self):
        parts = "; ".join(f"{x}: {', '.join(_term(t) for t in ts)}" for x, ts in self.groups.items())
        return f"source net {self.src_net} is split over drawn nets ({parts})"


@dataclass
class MergedNet(Diff):
    """A drawn net that joins several source nets. `terminals_by_src`: source net -> [(device, drawn pin)], the
    owner first (the source net spelled like the drawn net, else the largest); `blame()` returns the others."""
    drawn_net: str
    src_nets: list
    terminals_by_src: dict = field(default_factory=dict)
    kind = "merged_net"

    def terminals(self):
        return [t for ts in list(self.terminals_by_src.values())[1:] for t in ts] or \
            [t for ts in self.terminals_by_src.values() for t in ts]

    def devices(self):
        return sorted({t[0] for ts in self.terminals_by_src.values() for t in ts})

    def message(self):
        parts = "; ".join(f"{s}: {', '.join(_term(t) for t in ts)}" for s, ts in self.terminals_by_src.items())
        return f"drawn net {self.drawn_net} joins source nets {self.src_nets} ({parts})"


@dataclass
class PortMissing(Diff):
    port: str
    kind = "port_missing"

    def devices(self):
        return []

    def blame(self):
        return [f"port:{self.port}"]

    def message(self):
        return f"port {self.port} is not drawn"


@dataclass
class PortNetMismatch(Diff):
    """Source port `port` maps to drawn net `expected`, but the drawn port of that name sits on `actual`."""
    port: str
    expected: str
    actual: str
    kind = "port_net_mismatch"

    def devices(self):
        return []

    def blame(self):
        return [f"port:{self.port}"]

    def message(self):
        return f"port {self.port} should be on drawn net {self.expected} but is on {self.actual}"


@dataclass
class ExtraPort(Diff):
    port: str
    kind = "extra_port"

    def devices(self):
        return []

    def blame(self):
        return [f"port:{self.port}"]

    def message(self):
        return f"drawn port {self.port} is not a port of the source"


@dataclass
class PortOrder(Diff):
    src_order: list
    drawn_order: list
    kind = "port_order"

    def devices(self):
        return []

    def blame(self):
        return [f"port:{p}" for p, q in zip(self.src_order, self.drawn_order) if str(p).lower() != str(q).lower()]

    def message(self):
        return f"pin order {self.src_order} drawn as {self.drawn_order}"


@dataclass
class MissingCoupling(Diff):
    """A mutual inductance (K card) of the source with no coupling of its name in the drawing."""
    name: str
    inductors: list = field(default_factory=list)
    value: str = ""
    kind = "missing_coupling"

    def devices(self):
        return list(self.inductors)

    def blame(self):
        return [f"coupling:{self.name}"]

    def message(self):
        return f"{self.name} is missing in the drawing (couples {' '.join(self.inductors)}, k={self.value})"


@dataclass
class ExtraCoupling(Diff):
    """A drawn coupling with no source coupling of its name, or (`duplicate`) a second drawn card of a name the
    source has once."""
    name: str
    inductors: list = field(default_factory=list)
    value: str = ""
    duplicate: bool = False
    kind = "extra_coupling"

    def devices(self):
        return list(self.inductors)

    def blame(self):
        return [f"coupling:{self.name}"]

    def message(self):
        if self.duplicate:
            return (f"{self.name} is drawn more than once: this one (couples {' '.join(self.inductors)}, "
                    f"k={self.value}) is not in the source")
        return f"{self.name} is in the drawing but not in the source (couples {' '.join(self.inductors)})"


@dataclass
class MalformedCoupling(Diff):
    """A drawn K card that is not a valid coupling of its scope (netlist.coupling_problem: fewer than two
    references, a reference that is not an inductor of the scope, no coefficient) and has no source card of its
    name. Never silently dropped: xschem netlists it into the delivered file."""
    name: str
    inductors: list = field(default_factory=list)
    value: str = ""
    problem: str = ""
    kind = "malformed_coupling"

    def devices(self):
        return []

    def blame(self):
        return [f"coupling:{self.name}"]

    def message(self):
        card = " ".join([self.name, *self.inductors, self.value]).rstrip()
        return f"{self.name} in the drawing is not a valid coupling ({self.problem}): `{card}`"


@dataclass
class CouplingMismatch(Diff):
    """A coupling present on both sides under one name whose coupled inductors (`what`='inductors', as sets,
    case-insensitive) or coefficient (`what`='value', values_equal) differ."""
    name: str
    what: str
    expected: str
    actual: str
    kind = "coupling_mismatch"

    def devices(self):
        return []

    def blame(self):
        return [f"coupling:{self.name}"]

    def message(self):
        if self.what == "inductors":
            return f"{self.name} couples {self.actual or '(nothing)'} in the drawing, {self.expected} in the source"
        if not str(self.actual).strip():
            return f"{self.name}: coefficient {self.expected} in the source is drawn without a coefficient"
        return f"{self.name}: coefficient {self.expected} in the source is drawn as {self.actual}"


@dataclass
class MissingSubckt(Diff):
    name: str
    kind = "missing_subckt"

    def devices(self):
        return []

    def blame(self):
        return [f"subckt:{self.name}"]

    def message(self):
        return f"subcircuit definition {self.name} is not in the drawing"


@dataclass
class ExtraSubckt(Diff):
    name: str
    kind = "extra_subckt"

    def devices(self):
        return []

    def blame(self):
        return [f"subckt:{self.name}"]

    def message(self):
        return f"subcircuit definition {self.name} is in the drawing but not in the source"


@dataclass
class RailMismatch(Diff):
    """A clean (unsplit, unmerged) net whose name is a ground/supply name on one side and a different name on the
    other: global rails keep their names (0/gnd/gnd! are one spelling). `terms`: its terminals (device, drawn pin)."""
    src_net: str
    drawn_net: str
    terms: list = field(default_factory=list)
    kind = "rail_mismatch"

    def terminals(self):
        return [tuple(t) for t in self.terms]

    def message(self):
        return f"rail name changed: source net {self.src_net} is drawn as {self.drawn_net}"


@dataclass
class NetNameMismatch(Diff):
    """A visible drawn net name belongs to a different source net: drawn net `drawn_net` is spelled like source net
    `owner` but holds none of `owner`'s terminals; it carries source net `src_net` (the largest source net on it).
    Typical cause: swapped or misplaced net labels / port labels. `terms`: the drawn net's terminals."""
    src_net: str
    drawn_net: str
    owner: str
    terms: list = field(default_factory=list)
    kind = "net_name_mismatch"

    def terminals(self):
        return [tuple(t) for t in self.terms]

    def message(self):
        return (f"drawn net {self.drawn_net} is named like source net {self.owner} but carries source net "
                f"{self.src_net}")


DIFF_KINDS = {c.kind: c for c in (MissingDevice, ExtraDevice, KindMismatch, ModelMismatch, PinMismatch,
                                  ParamMismatch, SplitNet, MergedNet, RailMismatch, NetNameMismatch, PortMissing,
                                  PortNetMismatch, ExtraPort, PortOrder, MissingSubckt, ExtraSubckt,
                                  MissingCoupling, ExtraCoupling, CouplingMismatch, MalformedCoupling)}


@dataclass
class NamedResult:
    ok: bool
    diffs: list = field(default_factory=list)
    net_map: dict = field(default_factory=dict)       # flattened top: source net -> drawn net (majority)
    swapped: list = field(default_factory=list)       # devices drawn with d/s (or R/C/L ends) exchanged
    renamed: list = field(default_factory=list)       # [(source net, drawn net)] with different names
    counts: dict = field(default_factory=dict)
    scopes: list = field(default_factory=list)        # '' (flattened top) + compared definition names
    sub_maps: dict = field(default_factory=dict)      # definition -> its net map
    notes: list = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.ok

    def by_kind(self, kind: str, scope: str | None = None) -> list:
        return [d for d in self.diffs if d.kind == kind and (scope is None or d.scope == scope)]

    def blame(self) -> list[str]:
        out: list[str] = []
        for d in self.diffs:
            for b in d.blame():
                if b not in out:
                    out.append(b)
        return out

    def summary(self) -> str:
        if self.ok:
            return (f"name-bound exact: {self.counts.get('devices', 0)} devices, {self.counts.get('nets', 0)} nets, "
                    f"{self.counts.get('params_checked', 0)} parameters")
        c = Counter(d.kind for d in self.diffs)
        return "name-bound FAIL: " + ", ".join(f"{k} x{n}" for k, n in sorted(c.items()))

    def to_dict(self) -> dict:
        return {"ok": self.ok, "diffs": [d.to_dict() for d in self.diffs], "net_map": dict(self.net_map),
                "swapped": list(self.swapped), "renamed": [list(p) for p in self.renamed],
                "counts": dict(self.counts), "scopes": list(self.scopes),
                "sub_maps": {k: dict(v) for k, v in self.sub_maps.items()}, "notes": list(self.notes)}


# ============================================================================ hierarchy helpers
def _gcanon(n: str) -> str:
    return "0" if n.lower() in GROUND_ALIASES else n


def _is_rail_name(n: str) -> bool:
    return n.lower() in GROUND_ALIASES or is_ground_by_name(n) or is_supply_by_name(n)


def _port_roles(ports) -> list[str]:
    """Pin roles of an instance of a definition with these ports (as round-2 parse_netlist names them: lower case,
    repeated names get '_2', '_3', ...)."""
    names, seen = [], {}
    for p in ports:
        k = str(p).lower()
        seen[k] = seen.get(k, 0) + 1
        names.append(k if seen[k] == 1 else f"{k}_{seen[k]}")
    return names


def _positional(pins: dict, n: int) -> bool:
    return len(pins) == n and all(re.fullmatch(r"p\d+", str(k)) for k in pins)


def _aligned(c: Circuit) -> tuple[Circuit, list]:
    """`c` with every subcircuit instance's pins listed in its definition's port order (role-named pins matched to
    the port names case-insensitively; the model spelled like the definition). `flatten_circuit` and the SPICE export
    bind instance pins to ports by position, so an instance whose pins come in another order (a role-keyed dict from
    a drawing) would otherwise be wired to the wrong ports. Returns (circuit, issues): issues = [(scope, instance,
    definition roles, instance roles)] for instances whose pins fit neither the port names nor (positional 'p0..')
    the port count. `c` itself is not modified."""
    if not c.subckts:
        return c, []
    defs = {k.lower(): (k, v) for k, v in c.subckts.items()}
    issues: list = []

    def fix(devs, scope):
        out = []
        for d in devs:
            hit = defs.get((d.model or "").lower()) if d.kind == "subckt" else None
            if hit is not None:
                key, sub = hit
                roles = _port_roles(sub.ports)
                low = {str(k).lower(): v for k, v in d.pins.items()}
                if len(low) == len(d.pins) and set(low) == set(roles):
                    if list(low) != roles or d.model != key:
                        d = type(d)(d.name, d.kind, {r: low[r] for r in roles}, key, dict(d.params or {}))
                elif _positional(d.pins, len(roles)):
                    if d.model != key:
                        d = type(d)(d.name, d.kind, dict(d.pins), key, dict(d.params or {}))
                else:
                    issues.append((scope, d.name, tuple(roles), tuple(d.pins)))
            out.append(d)
        return out

    subs = {k: Circuit(v.name, fix(v.devices, k), list(v.ports), dict(v.subckts or {}), opaque=v.opaque,
                       couplings=list(v.couplings), params=dict(getattr(v, "params", None) or {}))
            for k, v in c.subckts.items()}
    return Circuit(c.name, fix(c.devices, ""), list(c.ports), subs, couplings=list(c.couplings)), issues


def _flat(c: Circuit) -> Circuit:
    if not c.subckts:
        return c
    return flatten_circuit(_aligned(c)[0])


def _lookup(d: dict, name: str):
    """Case-insensitive dict lookup (SPICE names)."""
    if name in d:
        return d[name]
    low = name.lower()
    for k, v in d.items():
        if k.lower() == low:
            return v
    return None


def cell(c: Circuit, name: str) -> Circuit:
    """The definition `name` of `c` as a stand-alone Circuit (its ports; the other definitions kept so nested
    instances can be flattened). Use it when the drawing is one cell of a deck that defines it as a `.subckt`."""
    sub = _lookup(c.subckts, name)
    if sub is None:
        raise KeyError(name)
    others = {k: v for k, v in c.subckts.items() if v is not sub}
    return Circuit(sub.name, list(sub.devices), list(sub.ports), others, couplings=list(sub.couplings),
                   params=dict(getattr(sub, "params", None) or {}))


def _common_defs(src: Circuit, drawn: Circuit):
    """[(name, src def, drawn def or None)] and drawn-only names, when both sides keep definitions."""
    if not (src.subckts and drawn.subckts):
        return [], []
    # only definitions that are drawn as cells are compared as definitions; opaque ones (behavioural, empty) are
    # blocks on both sides (netlist.expandable)
    pairs = [(n, s, _lookup(drawn.subckts, n)) for n, s in src.subckts.items() if expandable(src.subckts, n)]
    low = {n.lower() for n in src.subckts}
    extra = [n for n in drawn.subckts if n.lower() not in low]
    return pairs, extra


# ============================================================================ name-bound comparison
def _inst_key(name: str, kind: str) -> str:
    letter = ELEMENT_LETTER.get(kind, "X").lower()
    low = name.lower()
    return low if low.startswith(letter) else letter + low


def _spellings(c: Circuit) -> dict:
    """lower-case net name -> the one spelling used for it (ground aliases -> '0'; of several spellings of one SPICE
    node, 'OUT' / 'out', the smallest, so the choice does not depend on device order)."""
    groups: dict = {}
    for d in c.devices:
        for n in d.pins.values():
            if n:
                g = _gcanon(n)
                groups.setdefault(g.lower(), set()).add(g)
    return {k: min(v) for k, v in groups.items()}


def _match_names(src_devs: list, drawn_devs: list) -> tuple[dict, set]:
    """({src index: drawn Device}, {used drawn indices}): exact name (case-insensitive) first, then with the SPICE
    element letter added ('1' ~ 'M1')."""
    out: dict[int, object] = {}
    used: set[int] = set()
    by_low: dict[str, int] = {}
    for j, x in enumerate(drawn_devs):
        by_low.setdefault(x.name.lower(), j)
    for i, d in enumerate(src_devs):
        j = by_low.get(d.name.lower())
        if j is not None and j not in used:
            out[i] = drawn_devs[j]
            used.add(j)
    by_key: dict[str, int] = {}
    for j, x in enumerate(drawn_devs):
        if j not in used:
            by_key.setdefault(_inst_key(x.name, x.kind), j)
    for i, d in enumerate(src_devs):
        if i in out:
            continue
        j = by_key.get(_inst_key(d.name, d.kind))
        if j is not None and j not in used:
            out[i] = drawn_devs[j]
            used.add(j)
    return out, used


def _compare_couplings(src: Circuit, drawn: Circuit, dev_map: dict, scope: str) -> list:
    """Name-bound comparison of the mutual inductances of one scope. A source coupling is found by name
    (case-insensitive; a missing K letter tolerated, as for devices; among drawn cards of one name the one equal to
    the source card first); its inductors are mapped to the drawn devices matched to them (`dev_map`: lower-case
    source name -> drawn name) and compared as sets, case-insensitively; the coefficient with coupling_values_equal
    (numbers by value, anything else textually with its delimiters). Every drawn card is accounted for: a second
    card of a source name is an extra (duplicate), an unmatched card that is not a valid coupling of the drawn scope
    (netlist.coupling_problem) a malformed_coupling, any other unmatched card an extra_coupling."""
    from .netlist import coupling_problem

    sk = list(getattr(src, "couplings", None) or [])
    dk = list(getattr(drawn, "couplings", None) or [])
    if not sk and not dk:
        return []
    out: list = []
    by_low: dict = {}
    for j, k in enumerate(dk):
        by_low.setdefault(k.name.lower(), []).append(j)
    used: set = set()
    src_names = {k.name.lower() for k in sk} | {k.name.lower()[1:] if k.name.lower().startswith("k")
                                                else "k" + k.name.lower() for k in sk}

    def same(k, x) -> bool:
        want = sorted(dev_map.get(i.lower(), i).lower() for i in k.inductors)
        return want == sorted(i.lower() for i in x.inductors) and coupling_values_equal(k.value, x.value)

    for k in sk:
        low = k.name.lower()
        alt = low[1:] if low.startswith("k") else "k" + low
        cand = [j for j in by_low.get(low, []) + by_low.get(alt, []) if j not in used]
        if not cand:
            out.append(MissingCoupling(k.name, list(k.inductors), str(k.value), scope=scope))
            continue
        j = next((j for j in cand if same(k, dk[j])), cand[0])
        used.add(j)
        x = dk[j]
        want = sorted({dev_map.get(i.lower(), i).lower() for i in k.inductors})
        got = sorted({i.lower() for i in x.inductors})
        if want != got or len(k.inductors) != len(x.inductors):
            out.append(CouplingMismatch(x.name, "inductors", " ".join(k.inductors), " ".join(x.inductors),
                                        scope=scope))
        if not coupling_values_equal(k.value, x.value):
            out.append(CouplingMismatch(x.name, "value", str(k.value), str(x.value), scope=scope))
    for j, x in enumerate(dk):
        if j in used:
            continue
        problem = getattr(x, "problem", "") or coupling_problem(x, drawn.devices)
        if x.name.lower() in src_names:
            out.append(ExtraCoupling(x.name, list(x.inductors), str(x.value), duplicate=True, scope=scope))
        elif problem:
            out.append(MalformedCoupling(x.name, list(x.inductors), str(x.value), problem, scope=scope))
        else:
            out.append(ExtraCoupling(x.name, list(x.inductors), str(x.value), scope=scope))
    return out


def _compare_defaults(src: Circuit, drawn: Circuit, scope: str) -> list:
    """A definition's parameter defaults (`.subckt ... params: k=1`): every source default present in the drawn
    definition with an equal value (values_equal), no extra one. An instance that omits a parameter takes the
    default, so a drawn `.subckt` without it leaves the parameter undefined in the delivered netlist."""
    a = {str(k).lower(): v for k, v in (getattr(src, "params", None) or {}).items()}
    b = {str(k).lower(): v for k, v in (getattr(drawn, "params", None) or {}).items()}
    out = []
    for k in sorted(set(a) | set(b)):
        if k not in b or k not in a or not values_equal(a[k], b[k]):
            out.append(ParamMismatch(f".subckt {src.name}", k, None if k not in a else str(a[k]),
                                     None if k not in b else str(b[k]), scope=scope))
    return out


def _params_of(dev) -> dict:
    return {str(k).lower(): v for k, v in (dev.params or {}).items()
            if v not in (None, "") and str(k).lower() not in IGNORED_PARAMS}


def _orient_exact(f: dict, g: dict, perm: list, budget: int):
    """Orientation (0 straight / 1 swapped) for every permutable device consistent with the injective map (f, g)
    built from the fixed pins; propagation + iterative backtracking. Returns a list, None (infeasible) or 'budget'."""
    n = len(perm)
    orient: list = [None] * n
    trail: list = []

    def pairs(i, o):
        sa, sb, xa, xb = perm[i]
        return ((sa, xa), (sb, xb)) if o == 0 else ((sa, xb), (sb, xa))

    def feasible(i, o):
        (s1, x1), (s2, x2) = pairs(i, o)
        if (s1 == s2) != (x1 == x2):
            return False
        return f.get(s1, x1) == x1 and g.get(x1, s1) == s1 and f.get(s2, x2) == x2 and g.get(x2, s2) == s2

    def apply(i, o):
        orient[i] = o
        trail.append(("o", i))
        for s, x in pairs(i, o):
            if s not in f:
                f[s] = x
                trail.append(("f", s))
            if x not in g:
                g[x] = s
                trail.append(("g", x))

    def undo(mark):
        while len(trail) > mark:
            t, k = trail.pop()
            if t == "o":
                orient[k] = None
            elif t == "f":
                del f[k]
            else:
                del g[k]

    def propagate(items):
        while True:
            rest, progressed = [], False
            for i in items:
                a, b = feasible(i, 0), feasible(i, 1)
                if not a and not b:
                    return None
                if a and b and set(pairs(i, 0)) != set(pairs(i, 1)):
                    rest.append(i)
                    continue
                apply(i, 0 if a else 1)
                progressed = True
            if not rest or not progressed:
                return rest
            items = rest

    unresolved = propagate(list(range(n)))
    frames: list = []
    steps = 0
    while True:
        if unresolved is None:                       # dead end: backtrack
            while frames:
                mark, items, o = frames.pop()
                undo(mark)
                if o == 0 and feasible(items[0], 1):
                    frames.append((mark, items, 1))
                    apply(items[0], 1)
                    unresolved = propagate(items[1:])
                    break
            else:
                return None
            continue
        if not unresolved:
            return [o if o is not None else 0 for o in orient]
        steps += 1
        if steps > budget:
            return "budget"
        i = unresolved[0]
        mark = len(trail)
        o = 0 if feasible(i, 0) else (1 if feasible(i, 1) else None)
        if o is None:
            unresolved = None
            continue
        frames.append((mark, unresolved, o))
        apply(i, o)
        unresolved = propagate(unresolved[1:])


def _orient_heuristic(fixed_pairs: list, perm: list) -> list:
    """No consistent orientation exists: choose orientations that add the fewest split/merge conflicts (greedy,
    then single-flip improvement), so that blame points at the real misconnections."""
    cnt: Counter = Counter()
    deg_s: Counter = Counter()
    deg_x: Counter = Counter()

    def add(p, k=1):
        before = cnt[p]
        cnt[p] = before + k
        if before <= 0 < cnt[p]:
            deg_s[p[0]] += 1
            deg_x[p[1]] += 1
        elif before > 0 >= cnt[p]:
            deg_s[p[0]] -= 1
            deg_x[p[1]] -= 1

    def pairs(i, o):
        sa, sb, xa, xb = perm[i]
        return ((sa, xa), (sb, xb)) if o == 0 else ((sa, xb), (sb, xa))

    def cost(i, o):
        c = 0
        for p in set(pairs(i, o)):
            if cnt[p] <= 0:
                c += (deg_s[p[0]] > 0) + (deg_x[p[1]] > 0)
        return c

    for p in fixed_pairs:
        add(p)
    orient = [0] * len(perm)
    for i in range(len(perm)):
        orient[i] = 0 if cost(i, 0) <= cost(i, 1) else 1
        for p in pairs(i, orient[i]):
            add(p)
    for _ in range(12):
        changed = False
        for i in range(len(perm)):
            for p in pairs(i, orient[i]):
                add(p, -1)
            if cost(i, 1 - orient[i]) < cost(i, orient[i]):
                orient[i] = 1 - orient[i]
                changed = True
            for p in pairs(i, orient[i]):
                add(p)
        if not changed:
            break
    return orient


def _partition(terms: list):
    """terms: [(src net, drawn net, device, drawn pin)] -> (by_src, by_drawn), each net -> other net -> terminals.
    (Partition bijection as in VB's verify_manifest_circuit: a source net on >1 drawn nets is split, a drawn net
    holding >1 source nets is merged.)"""
    by_src: dict = {}
    by_drawn: dict = {}
    for s, x, dev, pin in terms:
        by_src.setdefault(s, {}).setdefault(x, []).append((dev, pin))
        by_drawn.setdefault(x, {}).setdefault(s, []).append((dev, pin))
    return by_src, by_drawn


def _ordered(groups: dict, own: str = "") -> dict:
    """Groups with the owner first: the net spelled like `own` (case-insensitive), then the largest, then by name."""
    low = own.lower()
    return {k: sorted(v) for k, v in sorted(groups.items(),
                                            key=lambda kv: (kv[0].lower() != low, -len(kv[1]), kv[0]))}


def _compare_scope(src: Circuit, drawn: Circuit, scope: str, params: bool, is_def: bool, rails: bool = True,
                   visible=None):
    diffs: list = []
    counts = Counter()
    notes: list = []
    match, used = _match_names(src.devices, drawn.devices)
    fixed: list = []           # (s, x, device, drawn pin)
    perm: list = []            # (device, ra, rb, sa, sb, xa, xb)

    # An open pin is its own one-terminal net on either side: a drawn connection on a pin the source leaves open
    # then shows up as a merge into the drawn net (and a source connection drawn open as a split). Both synthetic
    # names use the drawn instance name, so a pin open on both sides maps onto itself. Net names are SPICE names:
    # case-insensitive, each side's nets spelled one way (`_spellings`).
    sspell, xspell = _spellings(src), _spellings(drawn)

    def xnet(x, r):
        n = x.pins.get(r) or ""
        return xspell[_gcanon(n).lower()] if n else f"(unconnected {x.name}.{r})"

    def snet(d, x, r):
        n = d.pins.get(r) or ""
        return sspell[_gcanon(n).lower()] if n else f"(unconnected {x.name}.{r})"

    for i, d in enumerate(src.devices):
        x = match.get(i)
        if x is None:
            diffs.append(MissingDevice(d.name, d.kind, scope=scope))
            continue
        counts["devices"] += 1
        kind_ok = d.kind == x.kind
        if not kind_ok:
            diffs.append(KindMismatch(x.name, d.kind, x.kind, scope=scope))
        if (d.model or "").lower() != (x.model or "").lower():
            diffs.append(ModelMismatch(x.name, d.model or "", x.model or "", scope=scope))
        if kind_ok and set(d.pins) != set(x.pins):
            diffs.append(PinMismatch(x.name, tuple(d.pins), tuple(x.pins), scope=scope))
        common = [r for r in d.pins if r in x.pins and (d.pins[r] or x.pins[r])]   # open on both sides: skipped
        pr = PERMUTE.get(d.kind) if kind_ok else None
        if pr and all(q in d.pins and q in x.pins for q in pr) and any(q in common for q in pr):
            ra, rb = pr
            perm.append((x.name, ra, rb, snet(d, x, ra), snet(d, x, rb), xnet(x, ra), xnet(x, rb)))
            common = [r for r in common if r not in pr]
        for r in common:
            fixed.append((snet(d, x, r), xnet(x, r), x.name, r))
        if params:
            ps, px = _params_of(d), _params_of(x)
            for k in sorted(set(ps) | set(px)):
                a, b = ps.get(k), px.get(k)
                counts["params_checked"] += 1
                if a is None or b is None:
                    dflt = PARAM_DEFAULTS.get(k)
                    if dflt is not None and values_equal(a if a is not None else b, dflt):
                        continue
                    diffs.append(ParamMismatch(x.name, k, None if a is None else str(a),
                                               None if b is None else str(b), scope=scope))
                elif not values_equal(a, b):
                    diffs.append(ParamMismatch(x.name, k, str(a), str(b), scope=scope))
    for j, x in enumerate(drawn.devices):
        if j not in used:
            diffs.append(ExtraDevice(x.name, x.kind, scope=scope))
    diffs += _compare_couplings(src, drawn, {src.devices[i].name.lower(): x.name for i, x in match.items()}, scope)
    counts["couplings"] += len(getattr(src, "couplings", None) or [])

    # ---- one injective net map shared by all devices (orientation search for permutable pins). Rails are seeded
    # with their own names (a ground/supply keeps its name), so a symmetric choice never trades a rail for a signal.
    seeds: list = []
    if rails:
        seeds = [(s, xspell[k]) for k, s in sorted(sspell.items()) if _is_rail_name(s) and k in xspell]
    f: dict = {}
    g: dict = {}
    consistent = True
    for s, x, _dev, _pin in fixed:
        if f.get(s, x) != x or g.get(x, s) != s:
            consistent = False
            break
        f[s], g[x] = x, s
    pq = [(sa, sb, xa, xb) for (_n, _ra, _rb, sa, sb, xa, xb) in perm]
    orient = None
    if consistent:
        fs, gs = dict(f), dict(g)
        for s, x in seeds:
            if fs.get(s, x) == x and gs.get(x, s) == s:
                fs[s], gs[x] = x, s
        for f0, g0 in ((fs, gs), (f, g)) if seeds else ((f, g),):
            orient = _orient_exact(dict(f0), dict(g0), pq, ORIENT_BUDGET)
            if orient == "budget":
                notes.append(f"{scope or 'top'}: orientation search budget exceeded; d/s and R/C/L blame is "
                             "heuristic")
                orient = None
                break
            if orient is not None:
                break
    if orient is None:
        orient = _orient_heuristic([(s, x) for s, x, _d, _p in fixed] + seeds, pq)
    terms = list(fixed)
    swapped = []
    for (name, ra, rb, sa, sb, xa, xb), o in zip(perm, orient):
        if o == 0:
            terms += [(sa, xa, name, ra), (sb, xb, name, rb)]
        else:
            terms += [(sa, xb, name, rb), (sb, xa, name, ra)]
            if sa != sb or xa != xb:
                swapped.append(name)
    by_src, by_drawn = _partition(terms)
    for s in sorted(by_src):
        if len(by_src[s]) > 1:
            diffs.append(SplitNet(s, _ordered(by_src[s], s), scope=scope))
    for x in sorted(by_drawn):
        if len(by_drawn[x]) > 1:
            grp = _ordered(by_drawn[x], x)
            diffs.append(MergedNet(x, sorted(grp), grp, scope=scope))
    net_map = {s: next(iter(_ordered(xs, s))) for s, xs in sorted(by_src.items())}
    counts["nets"] = sum(1 for s in by_src if not s.startswith("(unconnected "))
    if rails:                  # global rails keep their names (reported only where no split/merge already blames)
        for s, x in net_map.items():
            if len(by_src[s]) == 1 and len(by_drawn[x]) == 1 and s.lower() != x.lower() and \
                    (_is_rail_name(s) or _is_rail_name(x)):
                diffs.append(RailMismatch(s, x, sorted(by_src[s][x]), scope=scope))
    src_names: dict = {}       # lower-case source net name -> its spelling (all device nets, then declared ports)
    src_names.update(sspell)
    for p in src.ports:
        src_names.setdefault(_gcanon(p).lower(), _gcanon(p))
    dport_low = {_gcanon(p).lower() for p in drawn.ports}

    def shown(x: str) -> bool:     # is this drawn net name visible in the drawing (label, port, rail marker)?
        if x.lower() in dport_low:
            return True
        if visible is None:
            return not is_auto_net(x)
        return x.lower() in visible

    # ---- ports (what the source declares)
    if src.ports:
        dports = {_gcanon(p).lower(): p for p in drawn.ports}
        sports = {_gcanon(p).lower() for p in src.ports}
        lower_map = {s.lower(): x for s, x in net_map.items()}
        for p in src.ports:
            hit = dports.get(_gcanon(p).lower())
            if hit is None:
                diffs.append(PortMissing(p, scope=scope))
                continue
            want = lower_map.get(_gcanon(p).lower())
            if want is not None and want.lower() != _gcanon(hit).lower():
                diffs.append(PortNetMismatch(p, want, hit, scope=scope))
        for k, p in dports.items():
            if k not in sports:
                diffs.append(ExtraPort(p, scope=scope))
        so = [_gcanon(p).lower() for p in src.ports]
        do = [_gcanon(p).lower() for p in drawn.ports]
        if is_def and set(so) == set(do) and so != do:
            diffs.append(PortOrder(list(src.ports), list(drawn.ports), scope=scope))

    # ---- visible net names: renaming a net to a fresh name is free, but a label / port that carries the name of a
    # DIFFERENT source net is a mislabel (swapped input labels, 'out' on the mirror node). Rails and declared ports
    # that already have their own diff are not reported twice.
    covered = {d.drawn_net.lower() for d in diffs if isinstance(d, RailMismatch)} | \
        {str(d.actual).lower() for d in diffs if isinstance(d, PortNetMismatch)}
    for x in sorted(by_drawn):
        owner = src_names.get(x.lower())
        if owner is None or x.lower() in covered or not shown(x):
            continue
        if any(s.lower() == x.lower() for s in by_drawn[x]):
            continue           # holds (part of) its namesake: a split / merge diff blames the rest
        grp = _ordered(by_drawn[x])
        diffs.append(NetNameMismatch(next(iter(grp)), x, owner, sorted(t for ts in grp.values() for t in ts),
                                     scope=scope))
        covered.add(x.lower())
    # a drawn port on a flat source (no declared ports) must sit on the source net of its name, if there is one;
    # ports on device nets were checked just above, this catches ports on nets without device terminals
    if not src.ports and drawn.ports:
        lower_map = {s.lower(): x for s, x in net_map.items()}
        for p in drawn.ports:
            k = _gcanon(p).lower()
            s = src_names.get(k)
            want = lower_map.get(s.lower()) if s is not None else None
            if want is not None and want.lower() != k and k not in covered:
                diffs.append(PortNetMismatch(p, want, p, scope=scope))
                covered.add(k)
    return diffs, net_map, sorted(swapped), counts, notes


def _visible_names(labels) -> set | None:
    """`labels` -> lower-case canonical drawn net names that are visible, or None (use the AUTO_NET_RE rule).
    Accepts an iterable of net names or anything with a `.labels` list of objects with `.net` (a drawing.Drawing)."""
    if labels is None:
        return None
    items = getattr(labels, "labels", labels)
    if isinstance(items, str):
        items = [items]
    out = set()
    for it in items:
        n = getattr(it, "net", it)
        if n:
            out.add(_gcanon(str(n)).lower())
    return out


def compare_named(src: Circuit, drawn: Circuit, *, params: bool = True, rails: bool = True,
                  labels=None) -> NamedResult:
    """Name-bound comparison of a drawn circuit against its source (see the module docstring). With `rails`
    (default) a net named as a ground/supply on either side must keep its name (`rail_mismatch` otherwise).

    Net names: an internal net may be renamed to a fresh name, but a VISIBLE drawn name that is the name of a
    different source net is a `net_name_mismatch` (swapped or misplaced labels). `labels` says which drawn names are
    visible: the drawn net names carrying a net label / port / rail marker (an iterable of names, or a
    `drawing.Drawing`, whose `labels` are used). Default None: every drawn name is visible except editor-generated
    ones (`AUTO_NET_RE`: xschem 'net12', extract '_u3', LTspice 'N001', ...). Drawn ports are always visible."""
    visible = _visible_names(labels)
    diffs, net_map, swapped, counts, notes = _compare_scope(_flat(src), _flat(drawn), "", params, False, rails,
                                                            visible)
    scopes = [""]
    sub_maps: dict = {}
    pairs, extra = _common_defs(src, drawn)
    for name, sdef, ddef in pairs:
        if ddef is None:
            diffs.append(MissingSubckt(name, scope=name))
            continue
        scopes.append(name)
        d2, m2, _sw, c2, n2 = _compare_scope(sdef, ddef, name, params, True, rails, visible)
        diffs += d2
        if params:
            diffs += _compare_defaults(sdef, ddef, name)
        sub_maps[name] = m2
        notes += n2
        counts["def_devices"] += c2.get("devices", 0)
    for name in extra:
        diffs.append(ExtraSubckt(name, scope=name))
    # subcircuit instances whose pins do not fit their definition (flattening binds pins by position, so such an
    # instance is reported here, at the instance, unless a by-name definition comparison already reported it)
    seen_pm = {(d.scope.lower(), d.device.lower()) for d in diffs if isinstance(d, PinMismatch)}
    for sc, dev, roles, got in _aligned(drawn)[1]:
        if (sc.lower(), dev.lower()) not in seen_pm:
            diffs.append(PinMismatch(dev, roles, got, scope=sc))
    renamed = sorted((s, x) for s, x in net_map.items() if s != x and not s.startswith("(unconnected "))
    return NamedResult(ok=not diffs, diffs=diffs, net_map=net_map, swapped=swapped, renamed=renamed,
                       counts=dict(counts), scopes=scopes, sub_maps=sub_maps, notes=notes)


# ============================================================================ anonymous isomorphism
class _BudgetExceeded(Exception):
    pass


class _BudgetMatcher(nx_iso.GraphMatcher):
    """VF2 with a node-visit budget: every candidate pair tested counts as one visit."""

    def __init__(self, g1, g2, budget, **kw):
        super().__init__(g1, g2, **kw)
        self.budget = budget
        self.visits = 0

    def syntactic_feasibility(self, g1_node, g2_node):
        self.visits += 1
        if self.visits > self.budget:
            raise _BudgetExceeded
        return super().syntactic_feasibility(g1_node, g2_node)


@dataclass
class IsoResult:
    exact: bool | None                      # None: undecided (budget hit), never a mismatch
    mode: str = "lenient"                   # 'strict' (MOS d/s kept apart) | 'lenient'
    bodies_only: bool = False               # not exact, but exact once MOS bodies are ignored
    budget_exceeded: bool = False
    mapping: dict | None = None             # {'devices': {src: drawn}, 'nets': {src: drawn}} when exact
    bodies_ignored: bool = False
    visits: int = 0
    reason: str = ""
    scopes: dict = field(default_factory=dict)   # definition name -> IsoResult (both sides keep definitions)

    def __bool__(self) -> bool:
        return self.exact is True

    def to_dict(self) -> dict:
        return {"exact": self.exact, "mode": self.mode, "bodies_only": self.bodies_only,
                "budget_exceeded": self.budget_exceeded, "mapping": self.mapping,
                "bodies_ignored": self.bodies_ignored, "visits": self.visits, "reason": self.reason,
                "scopes": {k: v.to_dict() for k, v in self.scopes.items()}}


def _rail_class(net: str) -> str:
    if net.lower() in GROUND_ALIASES or is_ground_by_name(net):
        return "gnd"
    if is_supply_by_name(net):
        return "sup"
    return "sig"


def _kind_color(d) -> str:
    return f"sub:{(d.model or '').lower()}" if d.kind == "subckt" else d.kind


def _role(kind: str, role: str, strict_ds: bool) -> str:
    if kind in MOS and role in ("d", "s"):
        return role if strict_ds else "ds"
    if kind in SYMMETRIC_2T:
        return "t"
    return role


def _bodies_unwritten(c: Circuit) -> bool:
    return any(not d.pins.get("b") for d in c.devices if d.kind in MOS)


def _bodies_conventional(c: Circuit) -> bool:
    mos = [d for d in c.devices if d.kind in MOS]
    return bool(mos) and all((_rail_class(d.pins["b"]) == "gnd") if d.kind == "nmos" else
                             (_rail_class(d.pins["b"]) == "sup") for d in mos)


def ignore_bodies(a: Circuit, b: Circuit, body: str = "auto") -> bool:
    """The body rule: 'compare' -> False, 'ignore' -> True, 'auto' -> True iff either side leaves MOS bodies
    unwritten or has all of them on their conventional rail (NMOS on ground, PMOS on supply)."""
    if body not in ("auto", "compare", "ignore"):
        raise ValueError(f"body must be 'auto', 'compare' or 'ignore', not {body!r}")
    if body != "auto":
        return body == "ignore"
    return any(_bodies_unwritten(c) or _bodies_conventional(c) for c in (a, b))


def iso_graph(c: Circuit, *, strict_ds: bool = False, drop_body: bool = False, port_color: bool = False) -> nx.Graph:
    """Device-net graph for the anonymous comparison (node attr 'col', edge attr 'lab' = joined sorted roles)."""
    g = nx.Graph()
    ports = {_gcanon(p).lower() for p in c.ports} if port_color else set()
    for d in c.devices:
        dn = ("D", d.name)
        g.add_node(dn, col="D:" + _kind_color(d), name=d.name)
        for role, net in d.pins.items():
            if drop_body and d.kind in MOS and role == "b":
                continue
            if not net:
                net_id, col, name = ("U", d.name, role), "sig", f"(unconnected {d.name}.{role})"
            else:
                key = "\x00gnd" if net.lower() in GROUND_ALIASES else net.lower()     # SPICE: case-insensitive
                net_id, col, name = ("N", key), _rail_class(net), net
                if _gcanon(net).lower() in ports:
                    col += ":port"
            if net_id not in g:
                g.add_node(net_id, col="N:" + col, name=name)
            lab = _role(d.kind, role, strict_ds)
            if g.has_edge(dn, net_id):
                g[dn][net_id]["roles"] = tuple(sorted(g[dn][net_id]["roles"] + (lab,)))
            else:
                g.add_edge(dn, net_id, roles=(lab,))
    by_low = {d.name.lower(): ("D", d.name) for d in c.devices}
    for k in getattr(c, "couplings", None) or []:          # mutual inductances: a node per K card
        kn = ("K", k.name)
        g.add_node(kn, col="K", name=k.name)
        for ind in k.inductors:
            dn = by_low.get(ind.lower())
            if dn is None:                                # a reference to no device: its own dangling node
                dn = ("KU", k.name, ind.lower())
                g.add_node(dn, col="KU", name=ind)
            if g.has_edge(kn, dn):
                g[kn][dn]["roles"] = tuple(sorted(g[kn][dn]["roles"] + ("k",)))
            else:
                g.add_edge(kn, dn, roles=("k",))
    for _u, _v, e in g.edges(data=True):
        e["lab"] = "|".join(e["roles"])
    return g


def _adjacency(g: nx.Graph) -> dict:
    adj = g.graph.get("_adj")
    if adj is None:
        adj = g.graph["_adj"] = {n: [(g[n][m]["lab"], m) for m in g[n]] for n in g.nodes}
    return adj


def _wl_step(adj: dict, lab: dict, palette: dict) -> dict:
    out = {}
    for n, nbrs in adj.items():
        key = (lab[n], tuple(sorted((el, lab[m]) for el, m in nbrs)))
        c = palette.get(key)
        if c is None:
            c = palette[key] = len(palette)
        out[n] = c
    return out


def _refine_labels(ga: nx.Graph, gb: nx.Graph, la: dict, lb: dict, counter: list | None = None):
    """Weisfeiler-Lehman colour refinement of both graphs in lockstep, from colourings `la`/`lb`, until the partition
    is stable. Colours are small ints from one palette shared by both graphs (equal signature = equal colour).
    Returns (la, lb), or None as soon as the colour multisets differ (no isomorphism respects the starting
    colourings). `counter[0]` is increased by the node visits spent."""
    adj_a, adj_b = _adjacency(ga), _adjacency(gb)
    palette: dict = {}
    classes = len(set(la.values()))
    while True:
        na, nb = _wl_step(adj_a, la, palette), _wl_step(adj_b, lb, palette)
        if counter is not None:
            counter[0] += len(na) + len(nb)
        if Counter(na.values()) != Counter(nb.values()):
            return None
        la, lb = na, nb
        k = len(set(la.values()))
        if k == classes:
            return la, lb
        classes = k


class _IRBudget(Exception):
    pass


def _ir_search(ga: nx.Graph, gb: nx.Graph, la: dict, lb: dict, budget: int):
    """Individualization-refinement (nauty-style, without automorphism pruning): fix one node of the smallest
    non-trivial colour class of `gb`, try every same-coloured node of `ga`, re-refine, recurse. Exact; robust on
    symmetric circuits (rings, arrays) where plain VF2 backtracks for long. Returns (True, {ga: gb} | False | None
    (budget), visits)."""
    counter = [0]

    def rec(la, lb, depth):
        cells: dict = {}
        for n, c in lb.items():
            cells.setdefault(c, []).append(n)
        nontrivial = [(len(v), c) for c, v in cells.items() if len(v) > 1]
        if not nontrivial:
            inv = {c: n for n, c in lb.items()}
            m = {u: inv[c] for u, c in la.items()}
            for u, v in m.items():
                if ga.nodes[u]["col"] != gb.nodes[v]["col"]:
                    return None
            for u1, u2, e in ga.edges(data=True):
                v1, v2 = m[u1], m[u2]
                if not gb.has_edge(v1, v2) or gb[v1][v2]["lab"] != e["lab"]:
                    return None
            return m
        _size, cell = min(nontrivial)
        v = min(cells[cell], key=str)
        mark = -1 - depth                       # refined colours are >= 0: a negative mark is unique
        for u in sorted((n for n, c in la.items() if c == cell), key=str):
            counter[0] += 1
            if counter[0] > budget:
                raise _IRBudget
            la2, lb2 = dict(la), dict(lb)
            la2[u] = lb2[v] = mark
            ref = _refine_labels(ga, gb, la2, lb2, counter)
            if counter[0] > budget:
                raise _IRBudget
            if ref is None:
                continue
            got = rec(ref[0], ref[1], depth + 1)
            if got is not None:
                return got
        return None

    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, ga.number_of_nodes() + 1000))     # one level per individualized node
    try:
        m = rec(la, lb, 0)
    except (_IRBudget, RecursionError):
        return None, counter[0]
    finally:
        sys.setrecursionlimit(old_limit)
    return (m if m is not None else False), counter[0]


def _mapping(ga: nx.Graph, gb: nx.Graph, m: dict) -> dict:
    mp = {"devices": {}, "nets": {}}
    for u, v in sorted(m.items(), key=lambda kv: str(kv[0])):
        if u[0] == "KU":
            continue
        key = "devices" if u[0] == "D" else "couplings" if u[0] == "K" else "nets"
        mp.setdefault(key, {})[ga.nodes[u]["name"]] = gb.nodes[v]["name"]
    return mp


def _iso_graphs(ga: nx.Graph, gb: nx.Graph, budget: int):
    """(exact, mapping, visits, reason, budget_exceeded)"""
    if ga.number_of_nodes() != gb.number_of_nodes():
        return False, None, 0, f"node count {ga.number_of_nodes()} vs {gb.number_of_nodes()}", False
    if ga.number_of_edges() != gb.number_of_edges():
        return False, None, 0, f"edge count {ga.number_of_edges()} vs {gb.number_of_edges()}", False
    ca = Counter(a["col"] for _n, a in ga.nodes(data=True))
    cb = Counter(a["col"] for _n, a in gb.nodes(data=True))
    if ca != cb:
        delta = sorted(set((ca - cb).keys()) | set((cb - ca).keys()))
        return False, None, 0, f"node colours differ: {delta[:6]}", False
    if Counter(e["lab"] for *_x, e in ga.edges(data=True)) != Counter(e["lab"] for *_x, e in gb.edges(data=True)):
        return False, None, 0, "terminal-role histograms differ", False
    if sorted(d for _n, d in ga.degree()) != sorted(d for _n, d in gb.degree()):
        return False, None, 0, "degree sequences differ", False
    # Weisfeiler-Lehman colour refinement: an isomorphism invariant, so differing colour multisets prove a mismatch
    # and the refined colours may constrain VF2 (pruning only; no isomorphism is lost)
    ref = _refine_labels(ga, gb, {n: a["col"] for n, a in ga.nodes(data=True)},
                         {n: a["col"] for n, a in gb.nodes(data=True)})
    if ref is None:
        return False, None, 0, "Weisfeiler-Lehman colour refinement differs", False
    for g, lab in ((ga, ref[0]), (gb, ref[1])):
        for n, c in lab.items():
            g.nodes[n]["wl"] = c
    # 1) networkx VF2 on the refined colours. It needs a few dozen visits per node when it works at all; symmetric
    #    graphs (rings, arrays) make it backtrack, so it gets a size-bounded slice of the budget
    vf2_budget = max(1, min(budget // 4, max(20_000, 50 * ga.number_of_nodes())))
    gm = _BudgetMatcher(ga, gb, vf2_budget, node_match=lambda x, y: x["wl"] == y["wl"],
                        edge_match=lambda x, y: x["lab"] == y["lab"])
    try:
        ok = gm.is_isomorphic()
    except (_BudgetExceeded, RecursionError):
        ok = None
    finally:
        try:
            gm.reset_recursion_limit()
        except Exception:  # noqa: BLE001
            pass
    if ok is True:
        return True, _mapping(ga, gb, gm.mapping), gm.visits, "", False
    if ok is False:
        return False, None, gm.visits, "no isomorphism", False
    # 2) symmetric graphs: individualization-refinement with the rest of the budget
    found, ir_visits = _ir_search(ga, gb, ref[0], ref[1], max(1, budget - gm.visits))
    visits = gm.visits + ir_visits
    if found is None:
        return None, None, visits, f"budget of {budget} node visits exceeded (VF2, then individualization)", True
    if found is False:
        return False, None, visits, "no isomorphism", False
    return True, _mapping(ga, gb, found), visits, "", False


def _iso_one(a: Circuit, b: Circuit, body: str, strict_ds: bool, budget: int, port_color: bool) -> IsoResult:
    drop = ignore_bodies(a, b, body)
    mode = "strict" if strict_ds else "lenient"
    ga = iso_graph(a, strict_ds=strict_ds, drop_body=drop, port_color=port_color)
    gb = iso_graph(b, strict_ds=strict_ds, drop_body=drop, port_color=port_color)
    exact, mp, visits, reason, over = _iso_graphs(ga, gb, budget)
    res = IsoResult(exact=exact, mode=mode, budget_exceeded=over, mapping=mp, bodies_ignored=drop,
                    visits=visits, reason=reason)
    if exact is False and not drop and any(d.kind in MOS for d in [*a.devices, *b.devices]):
        ga2 = iso_graph(a, strict_ds=strict_ds, drop_body=True, port_color=port_color)
        gb2 = iso_graph(b, strict_ds=strict_ds, drop_body=True, port_color=port_color)
        ex2, _mp2, v2, _r2, _o2 = _iso_graphs(ga2, gb2, budget)
        res.visits += v2
        res.bodies_only = ex2 is True
        if res.bodies_only:
            res.reason = "differs only in MOS body connections"
    return res


def iso(src: Circuit, drawn: Circuit, *, body: str = "auto", strict_ds: bool = False,
        budget: int = 2_000_000) -> IsoResult:
    """Anonymous isomorphism of the flattened circuits (and of each definition both sides keep, in `scopes`; each
    scope has its own `budget`). `exact` combines all scopes: False if any differs, else None if any hit the
    budget, else True. `mapping` is the flattened top's {'devices', 'nets'} map, source name -> drawn name."""
    top = _iso_one(_flat(src), _flat(drawn), body, strict_ds, budget, False)
    pairs, extra = _common_defs(src, drawn)
    for name, sdef, ddef in pairs:
        if ddef is None:
            top.scopes[name] = IsoResult(exact=False, mode=top.mode, reason="definition missing in the drawing")
        else:
            top.scopes[name] = _iso_one(sdef, ddef, body, strict_ds, budget, True)
    for name in extra:
        top.scopes[name] = IsoResult(exact=False, mode=top.mode, reason="definition not in the source")
    verdicts = [top.exact, *(r.exact for r in top.scopes.values())]
    if any(v is False for v in verdicts):
        if top.exact is not False:
            top.reason = (top.reason + "; " if top.reason else "") + "a subcircuit definition differs"
        top.exact = False
    elif any(v is None for v in verdicts):
        top.exact = None
        top.budget_exceeded = True
    return top


# ============================================================================ partial credit
def _f1(a: Counter, b: Counter) -> float:
    na, nb = sum(a.values()), sum(b.values())
    if na == 0 and nb == 0:
        return 1.0
    return 2.0 * sum((a & b).values()) / (na + nb)


def device_type_f1(a: Circuit, b: Circuit) -> float:
    """Multiset F1 of device kinds (subcircuit instances by cell name) of the flattened circuits."""
    return _f1(Counter(_kind_color(d) for d in _flat(a).devices), Counter(_kind_color(d) for d in _flat(b).devices))


def _connection_tokens(c: Circuit, drop_body: bool) -> Counter:
    nets: dict = {}
    for d in c.devices:
        for role, net in d.pins.items():
            if not net or (drop_body and d.kind in MOS and role == "b"):
                continue
            key = "0" if net.lower() in GROUND_ALIASES else net.lower()
            nets.setdefault(key, (net, []))[1].append(f"{_kind_color(d)}.{_role(d.kind, role, False)}")
    out: Counter = Counter()
    for net, toks in nets.values():
        rc = _rail_class(net)
        if rc != "sig":                           # rails: every terminal paired with its rail class
            for t in toks:
                out[(t, "RAIL:" + rc)] += 1
            continue
        toks = sorted(toks)
        for i in range(len(toks)):
            for j in range(i + 1, len(toks)):
                out[(toks[i], toks[j])] += 1
    return out


def connection_f1(a: Circuit, b: Circuit, *, body: str = "auto") -> float:
    """Multiset F1 of unordered terminal-role pairs per net (terminal = device kind + role, MOS d/s merged, R/C/L
    ends alike); on rail nets every terminal is paired with its rail class (ground / supply) instead. Flattened;
    MOS bodies follow the same body rule as `iso`."""
    fa, fb = _flat(a), _flat(b)
    drop = ignore_bodies(fa, fb, body)
    return _f1(_connection_tokens(fa, drop), _connection_tokens(fb, drop))


# ============================================================================ Netgen LVS
# Generic setup (no PDK). `permute default` covers MOS d/s and resistor ends only, so capacitor ends are added
# (inductor ends already permute). `property parallel none` keeps parallel devices distinct. Netgen 1.5 still merges
# SERIES resistors / capacitors / inductors with the global `property series none`, which hides a missing or extra
# series device and its value change, so `generic_setup` disables series merging per device class and circuit.
_GENERIC_SETUP = ("# n2s.verify generic setup (no PDK)\npermute default\npermute capacitors\nproperty default\n"
                  "property parallel none\n")


def _rcl_classes(*decks: str) -> list[str]:
    """Netgen device classes of the R/C/L cards in the decks: 'r' / 'c' / 'l' for value cards ('R1 a b 1k'), the
    model name for model cards ('R1 a b rpoly w=1u')."""
    out = set()
    for text in decks:
        for ln in (text or "").splitlines():
            s = ln.strip()
            if not s or s[0].upper() not in "RCL":
                continue
            toks = s.replace("(", " ").replace(")", " ").split()
            if len(toks) < 3:
                continue
            tok = toks[3] if len(toks) >= 4 else ""
            if tok and parse_number(tok) is None and "=" not in tok and tok[0] not in "{'\"" and \
                    re.fullmatch(r"[A-Za-z_][\w.$-]*", tok):
                out.add(tok.lower())
            else:
                out.add(s[0].lower())
    return sorted(out)


def generic_setup(*decks: str) -> str:
    """The default Netgen setup for these decks: `_GENERIC_SETUP` plus series merging disabled for every R/C/L
    class that occurs in them (both circuits; a class that is absent would only draw a 'No such cell' warning)."""
    lines = [_GENERIC_SETUP.rstrip("\n")]
    for cl in _rcl_classes(*decks):
        lines += [f"property {{-circuit1 {cl}}} series disable", f"property {{-circuit2 {cl}}} series disable"]
    return "\n".join(lines) + "\n"


# SPICE: the first line of a deck is its title. Netgen reads every line as a card, so a plain-text title would
# become an element. A first line is taken as a title when it is not a comment / dot / continuation card and does
# not have the shape of an element card: (fewest tokens, tokens before the trailing parameters) per element letter.
_CARD_SHAPE = {"M": (5, 6), "Q": (5, 6), "J": (5, 5), "Z": (5, 5), "R": (4, 4), "C": (4, 4), "L": (4, 4),
               "D": (4, 4), "V": (4, 3), "I": (4, 3), "E": (4, 5), "G": (4, 5), "F": (5, 4), "H": (5, 4),
               "S": (6, 6), "W": (5, 5), "T": (5, 5), "K": (4, 3), "B": (4, 3), "X": (3, None)}
_CARD_WORDS = {"dc", "ac", "pulse", "sin", "pwl", "exp", "sffm", "am", "trnoise", "trrandom", "distof1", "distof2",
               "value", "poly", "table", "vol", "cur", "laplace", "freq", "ic", "off", "on", "temp", "dtemp", "m"}


def _param_like(tok: str) -> bool:
    t = tok.strip()
    return ("=" in t or parse_number(t) is not None or t[:1] in "{'\"()" or t[-1:] in "})'\""
            or t.lower().split("(", 1)[0] in _CARD_WORDS)


def _is_title_line(line: str) -> bool:
    s = line.strip()
    if not s or s[0] in ".*+$;":
        return False
    toks = s.split()
    shape = _CARD_SHAPE.get(toks[0][0].upper())
    if shape is None:
        return "=" not in s                  # an element letter we do not model: a card only if it has parameters
    least, pre = shape
    letter = toks[0][0].upper()
    if letter in "BT":
        return "=" not in s                  # B (V= / I=) and T (Z0= TD=) cards always carry parameters
    if letter in "EG" and "=" in s:
        return False                         # E / G with VALUE= / TABLE= ...
    if len(toks) < least:
        return True
    return pre is not None and not all(_param_like(t) for t in toks[pre:])


def _detitle(text: str) -> str:
    """Comment out the deck's first line when it is a plain-text title (see `_is_title_line`)."""
    lines = (text or "").splitlines()
    for i, ln in enumerate(lines):
        if ln.strip():
            if _is_title_line(ln):
                lines[i] = "* " + ln.strip()
            break
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def find_netgen() -> str | None:
    """Netgen executable: $N2S_NETGEN, `netgen-lvs` (Debian/Ubuntu name), /usr/lib/netgen/bin/netgen."""
    env = os.environ.get("N2S_NETGEN")
    if env:
        return env if (os.path.isfile(env) and os.access(env, os.X_OK)) else None
    w = shutil.which("netgen-lvs")
    if w:
        return w
    p = "/usr/lib/netgen/bin/netgen"
    return p if os.path.isfile(p) and os.access(p, os.X_OK) else None


def _global_names(text: str) -> list[str]:
    return [g for ln in re.findall(r"(?im)^\s*\.global\s+(.*)$", text or "") for g in ln.split()]


def _with_globals(text: str, names: list) -> str:
    """Declare in `text` the `.global` nets the other deck declares. Netgen makes a global net an implicit pin of
    every cell using it, and a `Circuit` (so `lvs_spice`) does not record `.global`: one-sided globals would
    otherwise be reported as pin mismatches."""
    have = {g.lower() for g in _global_names(text)}
    add = []
    for g in names:
        if g.lower() not in have:
            have.add(g.lower())
            add.append(g)
    return (f".global {' '.join(add)}\n" + text) if add else text


def _subckt_names(text: str) -> list[str]:
    return re.findall(r"(?im)^\s*\.subckt\s+(\S+)", text)


def _wrap_flat(text: str, cell: str) -> str:
    """A flat deck as one `.subckt <cell>` (no pins) so Netgen can address it; definitions, .model/.param/.global
    cards kept; analysis/control cards dropped."""
    header, defs, top = [], [], []
    depth, in_control, cur = 0, False, None
    for ln in text.splitlines():
        s = ln.strip()
        low = s.lower()
        if not s:
            continue
        if in_control:
            in_control = not low.startswith(".endc")
            continue
        if low.startswith(".control"):
            in_control = True
            continue
        if s.startswith("+"):
            if cur is not None:
                cur.append(ln)
            continue
        if low.startswith(".subckt"):
            depth += 1
            cur = defs
        elif low.startswith(".ends"):
            depth = max(0, depth - 1)
            defs.append(ln)
            cur = defs
            continue
        elif depth > 0:
            cur = defs
        elif s.startswith("*"):
            cur = None
            continue
        elif s.startswith("."):
            cur = header if re.match(r"(?i)\.(model|param|global)\b", s) else None
            if cur is None:
                continue
        else:
            cur = top
        cur.append(ln)
    return "\n".join(["* wrapped by n2s.verify", *header, *defs, f".subckt {cell}", *top, f".ends {cell}",
                      ".end"]) + "\n"


def _pin_table_mismatch(report: str) -> bool:
    """A '**Mismatch**' or '(no matching pin)' row inside a 'Subcircuit pins:' table (pin-matching evidence; the
    same marker on 'Number of devices / nets' lines of a summary is a topology difference)."""
    in_pins = False
    for ln in report.splitlines():
        if ln.startswith("Subcircuit pins:"):
            in_pins = True
            continue
        if in_pins and ln.startswith(("Cell pin lists", "Subcircuit summary:", "Device classes", "Netlists ",
                                      "Circuits ")):
            in_pins = False
        if in_pins and ("**Mismatch**" in ln or "(no matching pin" in ln):
            return True
    return False


def _verdict(report: str) -> str:
    """MATCH | MATCH_PROPERTY_ERRORS | MISMATCH (topology) | PIN_MISMATCH (topology matches, pins do not) | ERROR.
    The final section is the last 'Final result' (newer Netgen) or else the last 'Subcircuit summary:' (the top
    cell is compared last)."""
    if not report.strip():
        return "ERROR"
    if "Final result" in report:
        final = report[report.rfind("Final result"):]
    elif "Subcircuit summary:" in report:
        final = report[report.rfind("Subcircuit summary:"):]
    else:
        final = report
    if re.search(r"do not match", final):
        return "MISMATCH"
    if ("failed pin matching" in final or "Pin lists are different length" in report
            or "No matching pin" in report or _pin_table_mismatch(report)):
        return "PIN_MISMATCH"
    if re.search(r"Circuits match|Netlists match", final):
        if re.search(r"(?i)property errors", final):
            return "MATCH_PROPERTY_ERRORS"
        return "MATCH"
    return "ERROR"


def _tail(text: str, n: int = 25) -> str:
    return "\n".join(text.splitlines()[-n:])


def netgen_lvs(spice_a_text: str, spice_b_text: str, cell_a: str, cell_b: str, *, setup: str | None = None,
               timeout: int = 120) -> dict:
    """Netgen LVS of two SPICE decks in batch mode (temp dir; DISPLAY unset).

    A cell that is not a `.subckt` of its deck is taken as the deck's top level (wrapped as a pin-less subcircuit).
    Returns {ran, match, verdict, topology_match, log_tail, report_tail, binary}: verdict is MATCH |
    MATCH_PROPERTY_ERRORS | MISMATCH | PIN_MISMATCH (Netgen ran: ran=True, match = verdict == 'MATCH') or ERROR |
    TIMEOUT | UNAVAILABLE (ran=False, match=None). `setup` is Tcl setup text (default `generic_setup`: MOS d/s and
    R/C/L ends permutable, properties compared, parallel and series devices kept distinct). A plain-text first line
    (the SPICE title) is commented out before Netgen, which would read it as a card."""
    binary = find_netgen()
    res = {"ran": False, "match": None, "verdict": "UNAVAILABLE", "topology_match": None, "log_tail": "",
           "report_tail": "", "binary": binary, "cell_a": cell_a, "cell_b": cell_b}
    if binary is None:
        res["log_tail"] = "netgen not found (tried $N2S_NETGEN, netgen-lvs, /usr/lib/netgen/bin/netgen)"
        return res
    with tempfile.TemporaryDirectory(prefix="n2s_netgen_") as td:
        tdp = Path(td)
        texts = []
        globs = _global_names(spice_a_text) + _global_names(spice_b_text)
        for fname, text, cname in (("a.spice", spice_a_text, cell_a), ("b.spice", spice_b_text, cell_b)):
            text = _with_globals(_detitle(text), globs)
            if cname.lower() not in {n.lower() for n in _subckt_names(text)}:
                text = _wrap_flat(text, cname)
            (tdp / fname).write_text(text, encoding="utf-8")
            texts.append(text)
        (tdp / "setup.tcl").write_text(setup if setup is not None else generic_setup(*texts), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "DISPLAY"}
        cmd = [binary, "-batch", "lvs", f"a.spice {cell_a}", f"b.spice {cell_b}", "setup.tcl", "report.txt"]
        try:
            p = subprocess.run(cmd, cwd=td, env=env, capture_output=True, text=True, timeout=timeout,
                               stdin=subprocess.DEVNULL, check=False)
        except subprocess.TimeoutExpired as e:
            res.update(verdict="TIMEOUT", log_tail=_tail(str(e.stdout or "")))
            return res
        except OSError as e:
            res.update(verdict="ERROR", log_tail=f"{type(e).__name__}: {e}")
            return res
        log = (p.stdout or "") + (p.stderr or "")
        rp = tdp / "report.txt"
        report = rp.read_text(encoding="utf-8", errors="replace") if rp.exists() else ""
    verdict = _verdict(report)
    ran = verdict in ("MATCH", "MATCH_PROPERTY_ERRORS", "MISMATCH", "PIN_MISMATCH")
    res.update(ran=ran, verdict=verdict, match=(verdict == "MATCH") if ran else None,
               topology_match=(verdict in ("MATCH", "MATCH_PROPERTY_ERRORS")) if ran else None,
               log_tail=_tail(log), report_tail=_tail(report))
    return res


def _inst_name(d) -> str:
    letter = ELEMENT_LETTER.get(d.kind, "X")
    return d.name if d.name[:1].upper() == letter else letter + d.name


def _kv(params: dict, skip=("value",)) -> str:
    """Parameters as k=v; provenance keys (IGNORED_PARAMS, e.g. round-2 extract's 'inst') are never written, as
    compare_named never compares them."""
    return " ".join(f"{k}={v}" for k, v in params.items()
                    if str(k).lower() not in skip and str(k).lower() not in IGNORED_PARAMS and v not in (None, ""))


def _element(d) -> str:
    name = _inst_name(d)
    k = d.kind
    p = dict(d.params or {})

    def net(role, default=None):
        """The pin's net; an open (empty) pin becomes its own dangling net so the card keeps its token count."""
        n = (d.pins or {}).get(role) or default
        return str(n) if n else "n2s_open_" + re.sub(r"\W", "_", f"{name}_{role}")

    if k in MOS:
        nets = [net("d"), net("g"), net("s"), net("b", (d.pins or {}).get("s"))]   # body unwritten: tied to source
        return f"{name} {' '.join(nets)} {d.model or k} {_kv(p)}".rstrip()
    if k in ("npn", "pnp"):
        return f"{name} {net('c')} {net('b')} {net('e')} {d.model or k} {_kv(p)}".rstrip()
    if k in ("res", "cap", "ind"):
        return f"{name} {net('p')} {net('n')} {p.get('value', '1')} {_kv(p)}".rstrip()
    if k == "diode":
        return f"{name} {net('a')} {net('k')} {d.model or 'D'} {_kv(p)}".rstrip()
    if k in ("vsrc", "isrc"):                  # value (DC / PULSE(...) ...) and keyed parameters ('dc=10e-6')
        return " ".join(x for x in (name, net("p"), net("n"), str(p.get("value") or ""), _kv(p)) if x)
    if k in ("vcvs", "vccs"):
        return f"{name} {' '.join(net(r) for r in PIN_ROLES[k])} {p.get('value', '1')} {_kv(p)}".rstrip()
    if k in ("cccs", "ccvs"):
        return f"{name} {net('p')} {net('n')} {p.get('ctrl', 'V0')} {p.get('value', '1')} " \
               f"{_kv(p, ('value', 'ctrl'))}".rstrip()
    return f"{name} {' '.join(net(r) for r in (d.pins or {}))} {d.model} {_kv(p, ())}".rstrip()


def lvs_spice(c: Circuit, cell: str | None = None, ports: list | None = None) -> str:
    """A Circuit as an LVS deck: every definition, then the top level as `.subckt <cell> <ports>`."""
    cell = cell or c.name or "top"
    c = _aligned(c)[0]                 # instance pins in definition port order (the export is positional)
    lines = [f"* {cell} (n2s.verify LVS export)"]
    for name, sub in c.subckts.items():
        lines.append(f".subckt {name} {' '.join(sub.ports)}".rstrip())
        lines += [_element(d) for d in sub.devices]
        lines.append(f".ends {name}")
    lines.append(f".subckt {cell} {' '.join(c.ports if ports is None else ports)}".rstrip())
    lines += [_element(d) for d in c.devices]
    lines += [f".ends {cell}", ".end"]
    return "\n".join(lines) + "\n"


def netgen_circuits(a: Circuit, b: Circuit, cell: str = "top", **kw) -> dict:
    """Netgen LVS of two Circuits, both exported with `lvs_spice` under the same cell name and the ports of `a`."""
    return netgen_lvs(lvs_spice(a, cell), lvs_spice(b, cell, ports=list(a.ports)), cell, cell, **kw)


# ============================================================================ round-trip determinism gate
def verify_pair(src: Circuit, drawn: Circuit, *, params: bool = True, body: str = "auto", strict_ds: bool = False,
                budget: int = 2_000_000, labels=None) -> dict:
    """compare_named + iso + partial credit, as one JSON-ready record. ok = name-bound exact and iso not False.
    `labels`: the drawn names visible in the drawing (see `compare_named`)."""
    nb = compare_named(src, drawn, params=params, labels=labels)
    ir = iso(src, drawn, body=body, strict_ds=strict_ds, budget=budget)
    return {"ok": nb.ok and ir.exact is not False, "named": nb.to_dict(), "iso": ir.to_dict(),
            "device_type_f1": device_type_f1(src, drawn), "connection_f1": connection_f1(src, drawn, body=body),
            "summary": nb.summary() + f"; iso {ir.exact} ({ir.mode}{', bodies ignored' if ir.bodies_ignored else ''})"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    if path.is_dir():
        for p in sorted(q for q in path.rglob("*") if q.is_file()):
            h.update(str(p.relative_to(path)).encode())
            h.update(p.read_bytes())
    else:
        h.update(path.read_bytes())
    return h.hexdigest()


@dataclass
class StageResult:
    ok: bool
    identical: bool
    passes: list = field(default_factory=list)   # [{artifact, sha256, named, iso, ok}]
    same_artifact: bool | None = None
    error: str = ""
    summary: str = ""

    def __bool__(self) -> bool:
        return self.ok

    def to_dict(self) -> dict:
        return asdict(self)


def _takes_pass_no(build) -> bool:
    """Does `build` need a positional argument (the pass number)? Keyword-only and defaulted options do not count."""
    try:
        sig = inspect.signature(build)
    except (TypeError, ValueError):
        return False
    for prm in sig.parameters.values():
        if prm.kind == prm.VAR_POSITIONAL:
            return True
        if prm.kind in (prm.POSITIONAL_ONLY, prm.POSITIONAL_OR_KEYWORD) and prm.default is prm.empty:
            return True
    return False


def _iso_key(d: dict) -> dict:
    out = {k: v for k, v in d.items() if k not in ("visits", "mapping", "scopes")}
    out["scopes"] = {k: _iso_key(v) for k, v in sorted((d.get("scopes") or {}).items())}
    return out


def _gate_key(rec: dict) -> str:
    named = dict(rec["named"])
    named["diffs"] = sorted(json.dumps(x, sort_keys=True, default=str) for x in named.get("diffs", []))
    return json.dumps({"named": named, "iso": _iso_key(rec["iso"])}, sort_keys=True, default=str)


def stage_twice(build, src: Circuit, *, params: bool = True, body: str = "auto", strict_ds: bool = False,
                budget: int = 2_000_000, require_same_artifact: bool = False, labels=None) -> StageResult:
    """Round-trip determinism gate. `build()` (or `build(pass_no)`) stages the drawing to disk, re-reads it and returns
    (artifact_path, drawn_circuit) or (artifact_path, drawn_circuit, labels) (the re-read drawing's visible net
    names or the Drawing itself, see `compare_named`; else `labels` is used); it is called twice. Both passes must
    verify (compare_named exact, iso not False) and give identical compare_named + iso results. With
    `require_same_artifact` the artifact bytes must match too.

    "Identical results" compares the verdict content (`_gate_key`): every compare_named field with the diffs in a
    canonical order, and the iso verdict fields. It leaves out the iso search effort (`visits`) and WHICH isomorphism
    was found (`mapping`): both depend on device order, which a re-reader may change for an identical circuit."""
    takes_arg = _takes_pass_no(build)
    passes: list = []
    keys: list = []
    for k in (1, 2):
        try:
            got = build(k) if takes_arg else build()
            path, drawn, labs = (*got, labels) if len(got) == 2 else got
        except Exception as e:  # noqa: BLE001 - a failing build is a failed gate, reported
            return StageResult(False, False, passes, error=f"pass {k}: build failed: {type(e).__name__}: {e}",
                               summary=f"FAIL: build pass {k}")
        p = Path(path)
        if not p.exists():
            return StageResult(False, False, passes, error=f"pass {k}: artifact {p} is not on disk",
                               summary=f"FAIL: artifact missing on pass {k}")
        rec = verify_pair(src, drawn, params=params, body=body, strict_ds=strict_ds, budget=budget, labels=labs)
        passes.append({"artifact": str(p), "sha256": _sha256(p), "ok": rec["ok"], "named": rec["named"],
                       "iso": rec["iso"]})
        keys.append(_gate_key(rec))
    identical = keys[0] == keys[1]
    same = passes[0]["sha256"] == passes[1]["sha256"]
    ok = identical and passes[0]["ok"] and passes[1]["ok"] and (same or not require_same_artifact)
    why = [] if ok else [w for w, bad in (("results differ between passes", not identical),
                                          ("pass 1 fails verification", not passes[0]["ok"]),
                                          ("pass 2 fails verification", not passes[1]["ok"]),
                                          ("artifact bytes differ", require_same_artifact and not same)) if bad]
    return StageResult(ok, identical, passes, same_artifact=same,
                       summary=("OK: verified twice, identical" if ok else "FAIL: " + "; ".join(why)))


__all__ = [
    "Diff", "MissingDevice", "ExtraDevice", "KindMismatch", "ModelMismatch", "PinMismatch", "ParamMismatch",
    "SplitNet", "MergedNet", "RailMismatch", "NetNameMismatch", "PortMissing", "PortNetMismatch", "ExtraPort",
    "PortOrder", "MissingSubckt", "ExtraSubckt", "MissingCoupling", "ExtraCoupling", "CouplingMismatch",
    "MalformedCoupling", "coupling_values_equal",
    "DIFF_KINDS", "NamedResult", "IsoResult", "StageResult",
    "AUTO_NET_RE", "is_auto_net", "parse_number", "values_equal", "cell", "compare_named", "iso", "iso_graph",
    "ignore_bodies", "device_type_f1", "connection_f1", "find_netgen", "generic_setup", "netgen_lvs", "lvs_spice",
    "netgen_circuits", "verify_pair", "stage_twice",
]
