"""Presence-preserving, flat structural source preparation (A115 phase B).

SourceFacts and policy records are immutable.  Circuit/Device remain mutable:
call check_prepared before consuming them after any computation.  This module
neither parses decks nor writes, flattens, renders, simulates, or discovers models.
Canon's private equivalence key is never evidence of source presence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, is_dataclass
from decimal import Decimal
import hashlib
import json
import re

from .netlist import Circuit, Device, Interface
from .semantics import Canon
from .source_contract import (DeviceFact, FieldFact, InterfaceFact, LimitedSourceFacts,
                              Origin, ParameterFact, SourceFacts)
from .spice.numbers import classify
from .spice.lexer import lex, split_physical_lines


@dataclass(frozen=True)
class SourcePolicy:
    """The one versioned preparation policy; no case/layout/solver switches."""
    version: str = "n2s.source_bridge.flat.v1"


@dataclass(frozen=True)
class ComputationSentinel:
    device: str | None
    field: str
    value: str | None
    source_state: str
    reason: str
    never_emit_as_source: bool = True


@dataclass(frozen=True)
class RoleBinding:
    order: int
    source_role: str
    computation_role: str
    source_net: str


@dataclass(frozen=True)
class DeviceBinding:
    source_scope: str | None
    source_identity: str
    computation_identity: str
    computation_path: tuple[str, ...]
    source_invocation: str
    transport_category: str
    roles: tuple[RoleBinding, ...]
    schema_origin: Origin | None
    parameter_keys: tuple[str, ...]
    mult_source_key: str | None
    mult_source_raw: str | None
    mult_origin: str
    numeric_count: str
    sentinels: tuple[ComputationSentinel, ...]


@dataclass(frozen=True)
class DevicePresence:
    scope: str | None
    identity: str
    model: FieldFact
    model_definition: FieldFact
    parameters: tuple[ParameterFact, ...]
    unknown_fields: tuple[ParameterFact, ...]
    source_attributes: tuple[ParameterFact, ...]
    stock_attributes: tuple[ParameterFact, ...]


@dataclass(frozen=True)
class PresencePolicy:
    devices: tuple[DevicePresence, ...]
    sentinels: tuple[ComputationSentinel, ...]
    serialization: str = "requires_explicit_presence_policy;not_implemented_in_phase_B"


@dataclass(frozen=True)
class SourceBoundary:
    root: InterfaceFact
    children: tuple[InterfaceFact, ...]
    explicit_globals: tuple[str, ...]
    explicit_aliases: tuple[tuple[str, ...], ...]
    scope: str | None = None


@dataclass(frozen=True)
class RequiredName:
    scope: str | None
    name: str
    kind: str
    order: int
    source_net: str
    origin: Origin

    @property
    def electrical_required(self):
        return self.kind in ("declared_formal", "explicit_global", "author_electrical_label")


@dataclass(frozen=True)
class SourceSupport:
    structural: str = "prepared"
    output_glyph: str = "not_checked"
    native: str = "not_run"
    presentation: str = "not_checked"
    numerics: str = "not_validated"
    numerical_closure: tuple[tuple[str, str, str], ...] = ()
    numeric_count_unavailable: tuple[str, ...] = ()


@dataclass(frozen=True)
class ComputationSnapshot:
    """Deterministic JSON of mapped fields, never SPICE or a source oracle."""
    json_text: str
    sha256: str

    def to_dict(self):
        return json.loads(self.json_text)


@dataclass(frozen=True)
class PreparedCase:
    circuit: Circuit
    source_facts: SourceFacts
    policy: SourcePolicy
    source_fingerprint: str
    bindings: tuple[DeviceBinding, ...]
    presence_policy: PresencePolicy
    boundary: SourceBoundary
    required_names: tuple[RequiredName, ...]
    support: SourceSupport
    expected_snapshot_sha256: str


@dataclass(frozen=True)
class PreparedLimited:
    """Only known source records; deliberately has no Circuit/export method."""
    source_facts: LimitedSourceFacts
    source_fingerprint: str
    root_declaration: InterfaceFact
    support: SourceSupport


@dataclass(frozen=True)
class SourceBlocked:
    code: str
    reason: str
    source_facts: object = None
    device: str | None = None


@dataclass(frozen=True)
class BridgeDifference:
    category: str
    field: str
    expected: object
    observed: object
    device: str | None = None
    scope: str | None = None


@dataclass(frozen=True)
class BridgeAudit:
    differences: tuple[BridgeDifference, ...]

    @property
    def ok(self):
        return not self.differences

    @property
    def status(self):
        return "pass" if self.ok else "fail"


class _Blocked(Exception):
    def __init__(self, code, reason, device=None):
        self.code, self.reason, self.device = code, reason, device


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _hash(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _fingerprint(facts, policy):
    return _hash({"source": asdict(facts), "policy": asdict(policy)})


def _source_integrity(facts):
    digest = hashlib.sha256(facts.raw_source.encode("utf-8")).hexdigest()
    if digest != facts.origin.sha256:
        raise _Blocked("SOURCE_INTEGRITY", "raw source SHA256 differs from origin")
    # In-source observations must retain the same origin; schema/library proofs
    # may name separately hashed sources.  Never read any origin path here.
    def visit(record):
        if isinstance(record, Origin):
            if not record.source or not re.fullmatch(r"[0-9a-f]{64}", record.sha256):
                raise _Blocked("SOURCE_PROVENANCE", "missing/invalid origin identity")
            if record.source == facts.origin.source and record.sha256 != digest:
                raise _Blocked("SOURCE_PROVENANCE", "in-source origin SHA256 mismatch")
        elif is_dataclass(record):
            for f in fields(record):
                visit(getattr(record, f.name))
        elif isinstance(record, tuple):
            for item in record:
                visit(item)
    visit(facts)


_DIALECT = {"spectre_fragment": "spectre", "spice_source": "spice",
            "lt_coordinate_free": "ltspice"}
_ROLES = {
    "nmos": {("D", "G", "S", "B"): ("d", "g", "s", "b")},
    "pmos": {("D", "G", "S", "B"): ("d", "g", "s", "b")},
    "npn": {("C", "B", "E"): ("c", "b", "e"),
            ("C", "B", "E", "S"): ("c", "b", "e", "s")},
    "pnp": {("C", "B", "E"): ("c", "b", "e"),
            ("C", "B", "E", "S"): ("c", "b", "e", "s")},
    "res": {("A", "B"): ("p", "n")},
    "cap": {("c0", "c1"): ("p", "n")},
    "vsrc": {("+", "-"): ("p", "n")},
    "isrc": {("+", "-"): ("p", "n")},
}
_TRANSPORT = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q",
              "res": "R", "cap": "C", "vsrc": "V", "isrc": "I"}
_STATEMENTS = frozenset({"device", "element", "comment", "blank", "after_end", "control", "end",
                         "param", "analysis", "output", "measure", "ic", "nodeset", "global",
                         "model", "include", "lib", "directive", "manifest_component"})


def _key(text, case_policy):
    return text if case_policy == "sensitive" else text.casefold()


def _unique(names, case_policy, code, device=None):
    names = list(names)
    keys = [_key(n, case_policy) for n in names]
    if any(not n for n in names) or len(keys) != len(set(keys)):
        raise _Blocked(code, "empty or colliding identities under source case policy", device)


def _validate(facts, policy):
    if type(policy) is not SourcePolicy or policy != SourcePolicy():
        raise _Blocked("UNSUPPORTED_POLICY", "requires the frozen flat.v1 SourcePolicy")
    _source_integrity(facts)
    if facts.schema != "n2s.source_facts.v1" or facts.source_format not in _DIALECT:
        raise _Blocked("UNSUPPORTED_SOURCE_SCHEMA", "unrecognized source schema/format")
    dialect = _DIALECT[facts.source_format]
    if facts.case_policy != ("sensitive" if dialect == "spectre" else "insensitive"):
        raise _Blocked("CASE_POLICY", "dialect and source case policy disagree")
    if (facts.root_interface.state != "not_declared" or facts.interfaces or
            any(d.scope is not None for d in facts.devices) or
            any(s.scope is not None for s in facts.statements)):
        raise _Blocked("HIERARCHY_NOT_PREPARED", "flat policy cannot prepare declared/scoped hierarchy")
    if facts.root_interface.name is not None or facts.root_interface.formals:
        raise _Blocked("INVALID_BOUNDARY", "not_declared root cannot carry a name/formals")
    if facts.explicit_aliases:
        raise _Blocked("ALIAS_POLICY_NOT_PREPARED", "nonempty source aliases require reviewed projection")
    _unique((d.identity for d in facts.devices), facts.case_policy, "IDENTITY_COLLISION")
    # Case folding must not silently merge separately spelled computation nets.
    nets = list(dict.fromkeys(t.net for d in facts.devices for t in d.terminals))
    _unique(nets, facts.case_policy, "NET_IDENTITY_COLLISION")
    if len({s.index for s in facts.statements}) != len(facts.statements):
        raise _Blocked("SOURCE_LEDGER", "duplicate statement index")
    for st in facts.statements:
        if st.kind == "global" and (
                not isinstance(st.raw, str) or not isinstance(st.owned_lines, tuple) or
                any(type(line) is not int or line < 1 for line in st.owned_lines) or
                len(set(st.owned_lines)) != len(st.owned_lines)):
            raise _Blocked("GLOBAL_SCHEMA", "global text/physical-line ownership must be well typed")
    owned = [line for st in facts.statements for line in st.owned_lines]
    if owned:
        lines = facts.raw_source.splitlines()
        if sorted(owned) != list(range(1, len(lines) + 1)):
            raise _Blocked("SOURCE_LEDGER", "physical source line ownership is incomplete/duplicated")
        for st in facts.statements:
            if st.raw != "\n".join(lines[i - 1] for i in st.owned_lines):
                raise _Blocked("SOURCE_LEDGER", "typed statement raw text differs from owned source lines")
    for st in facts.statements:
        if st.kind not in _STATEMENTS:
            raise _Blocked("UNSUPPORTED_STATEMENT", "unsupported typed statement: " + st.kind)
    for d in facts.devices:
        if not isinstance(d, DeviceFact) or d.case_policy != facts.case_policy:
            raise _Blocked("SOURCE_PROVENANCE", "device type/case policy disagrees", d.identity)
        roles = tuple(t.role for t in d.terminals)
        if (roles not in _ROLES.get(d.kind, {}) or
                tuple(t.order for t in d.terminals) != tuple(range(1, len(roles) + 1))):
            raise _Blocked("UNKNOWN_ROLE_SCHEMA", "exact ordered role schema is unsupported", d.identity)
        expected = _TRANSPORT[d.kind]
        if d.invocation == "X":
            if d.schema_origin is None or d.model.state != "supplied":
                raise _Blocked("UNPROVED_SCHEMA", "X requires explicit model and schema origin", d.identity)
        elif d.invocation == "spectre_instance":
            if dialect != "spectre":
                raise _Blocked("INVOCATION_SCHEMA", "Spectre invocation outside Spectre", d.identity)
        elif d.invocation != expected and not (d.invocation == "QN" and d.kind == "npn" and dialect == "ltspice"):
            raise _Blocked("INVOCATION_SCHEMA", "invocation does not match the proved primitive", d.identity)
        _unique((p.name for p in d.parameters + d.unknown_fields), d.case_policy,
                "PARAMETER_COLLISION", d.identity)
        if any(p.value.state != "supplied" for p in d.parameters):
            raise _Blocked("PARAMETER_STATE", "computation parameters must be supplied", d.identity)
        if any(p.value.state == "supplied" for p in d.unknown_fields):
            raise _Blocked("PARAMETER_STATE", "supplied unknown field has no projection", d.identity)
        if d.model.state not in ("supplied", "unspecified", "not_applicable"):
            raise _Blocked("MODEL_TOKEN_UNRESOLVED", "model token identity is unresolved", d.identity)
    return dialect


def _parameter(d, p, dialect):
    raw = p.value.raw
    state, value, reason = classify(raw, dialect)
    is_m = _key(p.name, d.case_policy) == "m"
    if state == "ambiguous" and is_m:
        raise _Blocked("AMBIGUOUS_NUMERIC_M", reason, d.identity)
    if d.kind in ("vsrc", "isrc") and _key(p.name, d.case_policy) == "value":
        # A bare literal may be a DC computation value; waveform/AC/expression
        # specs never acquire a synthesized DC or phase field.
        return Canon("src", raw, value if state == "num" else None, d.scope, dialect)
    kind = "num" if state == "num" else "expr" if p.value.value_kind == "expression" else "text"
    return Canon(kind, raw, value if state == "num" else None, d.scope, dialect)


def _projection(d, dialect):
    roles = tuple(RoleBinding(t.order, t.role, r, t.net)
                  for t, r in zip(d.terminals, _ROLES[d.kind][tuple(t.role for t in d.terminals)], strict=True))
    category = "X" if d.invocation == "X" else _TRANSPORT[d.kind]
    params = {p.name: _parameter(d, p, dialect) for p in d.parameters}
    raw = {p.name: p.value.raw for p in d.parameters}
    model = Canon("id", d.model.raw, None, d.scope, dialect) if d.model.state == "supplied" else None
    m = next((p for p in d.parameters if _key(p.name, d.case_policy) == "m"), None)
    count, status, origin, sentinels = Decimal(1), "available", "computation_sentinel", []
    if m is None or params[m.name].value is None:
        status = "unavailable" if m is not None else "neutral_only"
        origin = "symbolic_m_unavailable" if m is not None else "computation_sentinel"
        state = m.value.state if m is not None else d.parameter("m").state
        sentinels.append(ComputationSentinel(d.identity, "mult", "1", state,
                         "neutral computation count; never evidence of supplied/evaluated m"))
    else:
        count, origin = params[m.name].value, "explicit_literal_m"
    if model is None:
        sentinels.append(ComputationSentinel(d.identity, "model", None, d.model.state,
                         "source supplies no model token"))
    device = Device(d.identity, d.kind, {r.computation_role: r.source_net for r in roles}, model=model,
                    params=params, path=(d.identity,), letter=category, spiceprefix=category,
                    params_raw=raw, mult=count, dialect=dialect, kind_source="source_facts",
                    pin_names=tuple(t.role for t in d.terminals) if d.invocation == "X" else None)
    binding = DeviceBinding(d.scope, d.identity, d.identity, (d.identity,), d.invocation, category,
                            roles, d.schema_origin, tuple(raw), m.name if m else None,
                            m.value.raw if m else None, origin, status, tuple(sentinels))
    presence = DevicePresence(d.scope, d.identity, d.model, d.model_definition, d.parameters,
                              d.unknown_fields, d.source_attributes, d.stock_attributes)
    return device, binding, presence


def _global_nodes(statement, dialect, case_policy):
    """Decode one typed global record, never a deck or executable directive.

    A StatementFact owns only its declaration/continuations and inline comments.
    Separate comment/blank/code records cannot be smuggled into that ownership.
    The bounded node spelling below is deliberately narrower than general SPICE;
    an unsupported spelling blocks rather than becoming a guessed electrical name.
    """
    raw = statement.raw
    if not isinstance(raw, str) or not raw.strip():
        raise _Blocked("GLOBAL_SCHEMA", "global record requires nonempty scalar text")
    physical = split_physical_lines(raw, dialect=dialect)
    decoded = lex(raw, dialect=dialect, title=False)
    if (len(decoded) != 1 or decoded[0].block is not None or decoded[0].issues or
            decoded[0].owned != list(range(1, len(physical) + 1)) or
            any(p.kind != "code" or not p.code.strip() or p.issues for p in physical)):
        raise _Blocked("GLOBAL_SCHEMA", "global record must own exactly one declaration and continuations")
    if physical[0].plus_col is not None or physical[-1].bslash_col is not None:
        raise _Blocked("GLOBAL_SCHEMA", "orphan or unfinished global continuation")
    tokens = [t.text for t in decoded[0].tokens]
    if (len(tokens) < 2 or tokens[0].casefold() != ".global" or
            any(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./!:#\[\]<>-]*", t) is None
                for t in tokens[1:])):
        raise _Blocked("GLOBAL_SCHEMA", "requires .global and supported literal node tokens")
    # Preserve exact lexical spelling. Distinct spellings that mean the same
    # name under an insensitive source cannot become separate computation nets.
    spellings = {}
    for name in tokens[1:]:
        key = _key(name, case_policy)
        if key in spellings and spellings[key] != name:
            raise _Blocked("GLOBAL_SCHEMA", "global names collide under source case policy")
        spellings[key] = name
    return tuple(tokens[1:])


def _boundary_names(facts):
    globals_, names = [], []
    for s in facts.statements:
        if s.kind == "global":
            for token in _global_nodes(s, _DIALECT[facts.source_format], facts.case_policy):
                if any(_key(token, facts.case_policy) == _key(existing, facts.case_policy)
                       and token != existing for existing in globals_):
                    raise _Blocked("GLOBAL_SCHEMA", "global declarations collide under source case policy")
                if token not in globals_:
                    globals_.append(token)
                    names.append(RequiredName(s.scope, token, "explicit_global", len(names) + 1, token, s.origin))
    for m in facts.metadata:
        if m.name != "nets":
            continue
        if m.value.state != "supplied" or m.value.value_kind != "json":
            raise _Blocked("AUTHOR_LABEL_PROVENANCE", "nets metadata must be supplied typed JSON")
        try:
            rows = json.loads(m.value.raw)
            contacts = {(d.identity, t.order): t.net for d in facts.devices for t in d.terminals}
            seen = set()
            for row in rows:
                net, labels = row["name"], row["source_labels"]
                if not isinstance(net, str) or not isinstance(labels, list) or any(not isinstance(x, str) or not x for x in labels):
                    raise ValueError("invalid author label")
                if any(contacts.get((t["instance"], t["order"])) != net for t in row["terminals"]):
                    raise ValueError("author label has unproved terminal incidence")
                if labels and (not row["terminals"] or net not in labels):
                    raise ValueError("author label has no source attachment")
                for label in labels:
                    if label != net or label in seen:
                        raise ValueError("author label alias/duplicate requires separate policy")
                    seen.add(label)
                    names.append(RequiredName(None, label, "author_electrical_label", len(names) + 1, net, m.value.origin))
        except (ValueError, KeyError, TypeError) as exc:
            raise _Blocked("AUTHOR_LABEL_PROVENANCE", str(exc)) from exc
    # Globals and terminals identify the same source-net namespace. Preserve
    # exact source spelling; conflicting insensitive spellings need a separately
    # proved lexical projection and cannot become disconnected computation nets.
    net_names = dict.fromkeys(t.net for d in facts.devices for t in d.terminals)
    net_names.update(dict.fromkeys(globals_))
    _unique(net_names, facts.case_policy, "NET_IDENTITY_COLLISION")
    boundary = SourceBoundary(facts.root_interface, facts.interfaces, tuple(globals_), facts.explicit_aliases)
    return boundary, tuple(names)


def _support(facts, bindings):
    return SourceSupport(numerical_closure=tuple((d.identity, d.model_definition.state, d.model_definition.reason)
                                                for d in facts.devices),
                         numeric_count_unavailable=tuple(b.source_identity for b in bindings
                                                         if b.numeric_count == "unavailable"))


def prepare_full(facts: SourceFacts, policy: SourcePolicy) -> PreparedCase | SourceBlocked:
    if not isinstance(facts, SourceFacts):
        return SourceBlocked("LIMITED_SOURCE_NOT_FULL" if isinstance(facts, LimitedSourceFacts)
                             else "INVALID_SOURCE_TYPE", "requires SourceFacts, never a path/Circuit", facts)
    try:
        dialect = _validate(facts, policy)
        boundary, names = _boundary_names(facts)
        rows = tuple(_projection(d, dialect) for d in facts.devices)
        devices = [r[0] for r in rows]
        bindings, presences = tuple(r[1] for r in rows), tuple(r[2] for r in rows)
        ground = "0" if any(t.net == "0" for d in facts.devices for t in d.terminals) else None
        sentinel = ComputationSentinel(None, "interface.ground", ground, "not_applicable",
                                       "literal-zero computation marker, not a global/alias/declaration")
        presence = PresencePolicy(presences, tuple(s for b in bindings for s in b.sentinels) + (sentinel,))
        fingerprint = _fingerprint(facts, policy)
        circuit = Circuit(facts.root_interface.name or "source", devices, ports=[],
                          interface=Interface(ports=[], ground=ground, dialect=dialect, source="source_facts"),
                          globals=set(boundary.explicit_globals), dialect=dialect, ledger=None,
                          meta={"value_types": "canon", "source_fingerprint": fingerprint,
                                "source_bridge_policy": policy.version})
        # Meta is assigned only for actual Canon fields, including missing models.
        assert all((d.model is None or isinstance(d.model, Canon)) and
                   all(isinstance(p, Canon) for p in d.params.values()) for d in devices)
        prepared = PreparedCase(circuit, facts, policy, fingerprint, bindings, presence, boundary,
                                names, _support(facts, bindings), "")
        return PreparedCase(circuit, facts, policy, fingerprint, bindings, presence, boundary,
                            names, prepared.support, inspect_prepared(prepared).sha256)
    except _Blocked as exc:
        return SourceBlocked(exc.code, exc.reason, facts, exc.device)


def prepare_limited(facts: LimitedSourceFacts) -> PreparedLimited:
    if not isinstance(facts, LimitedSourceFacts):
        raise TypeError("prepare_limited requires LimitedSourceFacts; full sources never fall back")
    try:
        _source_integrity(facts)
        if facts.schema != "n2s.limited_source_facts.v1":
            raise _Blocked("UNSUPPORTED_SOURCE_SCHEMA", "unrecognized limited schema")
        _unique((c.row_id for c in facts.components), facts.case_policy, "IDENTITY_COLLISION")
    except _Blocked as exc:
        raise ValueError(exc.code + ": " + exc.reason) from exc
    return PreparedLimited(facts, _hash({"source": asdict(facts), "policy": "limited.v1"}),
                           facts.root_interface, SourceSupport(structural="limited_known_ports"))


def _canon_view(value):
    if value is None:
        return None
    if not isinstance(value, Canon):
        return {"invalid_type": type(value).__name__, "raw": repr(value)}
    return {"kind": value.kind, "text": value.text,
            "value": str(value.value) if value.value is not None else None,
            "value_type": type(value.value).__name__ if value.value is not None else None,
            "scope": value.scope, "dialect": value.dialect}


def _device_view(d):
    return {"name": d.name, "kind": d.kind, "pins": list(d.pins.items()), "model": _canon_view(d.model),
            "params": [(k, _canon_view(v)) for k, v in d.params.items()], "path": d.path,
            "letter": d.letter, "spiceprefix": d.spiceprefix, "pin_names": d.pin_names,
            "params_raw": list(d.params_raw.items()), "mult": str(d.mult), "mult_type": type(d.mult).__name__,
            "dialect": d.dialect, "kind_source": d.kind_source,
            "extra": {"param_scope": d.param_scope, "specialized_params": sorted(d.specialized_params),
                      "pin_params": d.pin_params, "refs": d.refs, "expr": d.expr,
                      "oriented": d.oriented, "src": d.src, "blackbox": d.blackbox, "generic": d.generic}}


def _circuit_view(c):
    return {"name": c.name, "devices": [_device_view(d) for d in c.devices], "ports": c.ports,
            "interface": asdict(c.interface), "globals": sorted(c.globals), "dialect": c.dialect,
            "ledger": None if c.ledger is None else {"invalid_type": type(c.ledger).__name__},
            "meta": c.meta, "subckts": c.subckts, "hierarchy": c.hierarchy,
            "source_context": {"models": c.models, "params": c.params, "options": c.options,
                               "directives": c.directives, "sim_context": c.sim_context,
                               "name_map": c.name_map, "legacy_names": c.legacy_names,
                               "requires": sorted(c.requires), "title": c.title, "net_origin": c.net_origin}}


def inspect_prepared(prepared: PreparedCase) -> ComputationSnapshot:
    if not isinstance(prepared, PreparedCase) or not isinstance(prepared.circuit, Circuit):
        raise TypeError("inspect_prepared requires a full PreparedCase with Circuit")
    text = _json(_circuit_view(prepared.circuit))
    return ComputationSnapshot(text, hashlib.sha256(text.encode("utf-8")).hexdigest())


def check_prepared(prepared: PreparedCase) -> BridgeAudit:
    """Audit actual fields against retained source facts, plus freeze freshness.

    The construction snapshot is an additional mutation check, not the oracle:
    source projections and immutable binding/presence records are checked anew.
    Comparisons use raw Canon fields, never Canon equality or its private key.
    """
    errors = []
    def compare(category, field, expected, actual, device=None):
        if expected != actual:
            errors.append(BridgeDifference(category, field, expected, actual, device))
    if not isinstance(prepared, PreparedCase):
        return BridgeAudit((BridgeDifference("type", "prepared", "PreparedCase", type(prepared).__name__),))
    f = prepared.source_facts
    try:
        dialect = _validate(f, prepared.policy)
        compare("source_integrity", "source_fingerprint", _fingerprint(f, prepared.policy), prepared.source_fingerprint)
        boundary, names = _boundary_names(f)
        compare("boundary", "boundary", asdict(boundary), asdict(prepared.boundary))
        compare("required_name", "required_names", [asdict(x) for x in names], [asdict(x) for x in prepared.required_names])
        rows = tuple(_projection(d, dialect) for d in f.devices)
        bindings = tuple(r[1] for r in rows)
        compare("source_presence", "bindings", [asdict(x) for x in bindings], [asdict(x) for x in prepared.bindings])
        ground = "0" if any(t.net == "0" for d in f.devices for t in d.terminals) else None
        sentinel = ComputationSentinel(None, "interface.ground", ground, "not_applicable",
                                       "literal-zero computation marker, not a global/alias/declaration")
        expected_presence = PresencePolicy(tuple(r[2] for r in rows),
                                          tuple(s for b in bindings for s in b.sentinels) + (sentinel,))
        compare("source_presence", "presence_policy", asdict(expected_presence), asdict(prepared.presence_policy))
        compare("capability", "support", asdict(_support(f, bindings)), asdict(prepared.support))
        c = prepared.circuit
        if not isinstance(c, Circuit):
            compare("type", "circuit", "Circuit", type(c).__name__)
            return BridgeAudit(tuple(errors))
        compare("identity", "devices.count", len(rows), len(c.devices))
        for source, row, actual in zip(f.devices, rows, c.devices):
            want, observed = _device_view(row[0]), _device_view(actual)
            for field in want:
                category = {"model": "model", "params": "parameter", "pins": "ordered_terminal",
                            "params_raw": "parameter_raw", "letter": "invocation", "spiceprefix": "invocation"}.get(field, "computation")
                compare(category, field, want[field], observed[field], source.identity)
        compare("boundary", "ports", [], c.ports)
        compare("boundary", "interface", asdict(Interface(ports=[], ground=ground, dialect=dialect, source="source_facts")), asdict(c.interface))
        compare("global_alias", "globals", sorted(boundary.explicit_globals), sorted(c.globals))
        compare("source_ledger", "ledger", None, None if c.ledger is None else type(c.ledger).__name__)
        compare("dialect", "circuit.dialect", dialect, c.dialect)
        compare("source_integrity", "meta.source_fingerprint", prepared.source_fingerprint, c.meta.get("source_fingerprint"))
        compare("capability", "meta.value_types", "canon", c.meta.get("value_types"))
        compare("source_integrity", "snapshot_sha256", prepared.expected_snapshot_sha256, inspect_prepared(prepared).sha256)
    except _Blocked as exc:
        errors.append(BridgeDifference("source_integrity", exc.code, "valid source/policy", exc.reason, exc.device))
    except (TypeError, AttributeError, KeyError, ValueError) as exc:
        errors.append(BridgeDifference("invalid_computation", "record", "typed serializable fields", str(exc)))
    return BridgeAudit(tuple(errors))
