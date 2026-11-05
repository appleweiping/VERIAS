"""Immutable source observations, independent of Circuit, geometry and simulation.

Absence is part of the observation.  These records deliberately have no conversion
to the downstream Circuit/Device model, whose defaults are not source evidence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, is_dataclass
import json
from typing import Literal

FieldState = Literal["supplied", "unspecified", "unresolved", "not_applicable"]
CasePolicy = Literal["sensitive", "insensitive"]


@dataclass(frozen=True)
class Origin:
    source: str
    sha256: str
    locator: str = ""


@dataclass(frozen=True)
class FieldFact:
    state: FieldState
    raw: str | None
    origin: Origin
    reason: str = ""
    value_kind: str = "text"

    def __post_init__(self):
        if self.state not in ("supplied", "unspecified", "unresolved", "not_applicable"):
            raise ValueError("unknown field state")
        if self.state == "supplied" and self.raw is None:
            raise ValueError("supplied field requires raw text (empty text is allowed)")
        if self.state != "supplied" and not self.reason:
            raise ValueError("non-supplied field requires a reason")
        if self.state in ("unspecified", "not_applicable") and self.raw is not None:
            raise ValueError("absent field cannot contain supplied raw text")


@dataclass(frozen=True)
class ParameterFact:
    name: str
    value: FieldFact


@dataclass(frozen=True)
class TerminalFact:
    order: int
    role: str
    net: str
    origin: Origin

    def __post_init__(self):
        if self.order < 1 or not self.role or not self.net:
            raise ValueError("terminal requires positive order, role and net")


@dataclass(frozen=True)
class StatementFact:
    index: int
    kind: str
    raw: str
    origin: Origin
    owned_lines: tuple[int, ...] = ()
    scope: str | None = None


@dataclass(frozen=True)
class InterfaceFact:
    name: str | None
    state: Literal["declared", "not_declared", "source_hint"]
    formals: tuple[str, ...]
    origin: Origin
    reason: str = ""


@dataclass(frozen=True)
class DeviceFact:
    identity: str
    kind: str
    source_type: str
    invocation: str
    terminals: tuple[TerminalFact, ...]
    model: FieldFact
    model_definition: FieldFact
    parameters: tuple[ParameterFact, ...]
    origin: Origin
    source_attributes: tuple[ParameterFact, ...] = ()
    stock_attributes: tuple[ParameterFact, ...] = ()
    scope: str | None = None
    schema_origin: Origin | None = None
    unknown_fields: tuple[ParameterFact, ...] = ()
    case_policy: CasePolicy = "sensitive"

    def __post_init__(self):
        if self.case_policy not in ("sensitive", "insensitive"):
            raise ValueError("unknown semantic case policy")
        _require_immutable(self)

    def parameter(self, name: str) -> FieldFact:
        """Lookup under the recorded source policy, never a global case-fold rule."""
        key = (lambda s: s) if self.case_policy == "sensitive" else str.casefold
        found = [p.value for p in self.parameters + self.unknown_fields if key(p.name) == key(name)]
        if len(found) > 1:
            raise ValueError("ambiguous parameter name")
        return found[0] if found else FieldFact(
            "unspecified", None, self.origin, "not present in source")


@dataclass(frozen=True)
class DependencyFact:
    kind: str
    reference: FieldFact
    statement: int


@dataclass(frozen=True)
class CapabilityFact:
    name: str
    status: str
    reason: str


class _JsonRecord:
    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


def _require_immutable(value):
    if isinstance(value, (dict, list, set, bytearray)):
        raise TypeError("source contracts require immutable nested records/tuples")
    if isinstance(value, tuple):
        for item in value:
            _require_immutable(item)
    elif is_dataclass(value):
        for f in fields(value):
            _require_immutable(getattr(value, f.name))


@dataclass(frozen=True)
class SourceFacts(_JsonRecord):
    source_format: str
    origin: Origin
    raw_source: str
    devices: tuple[DeviceFact, ...]
    statements: tuple[StatementFact, ...]
    root_interface: InterfaceFact
    interfaces: tuple[InterfaceFact, ...] = ()
    dependencies: tuple[DependencyFact, ...] = ()
    explicit_aliases: tuple[tuple[str, ...], ...] = ()
    metadata: tuple[ParameterFact, ...] = ()
    capabilities: tuple[CapabilityFact, ...] = ()
    schema: str = "n2s.source_facts.v1"
    case_policy: CasePolicy = "sensitive"

    def __post_init__(self):
        if self.case_policy not in ("sensitive", "insensitive"):
            raise ValueError("unknown semantic case policy")
        _require_immutable(self)


@dataclass(frozen=True)
class LimitedComponentFact:
    row_id: str
    source_type: str
    terminals: tuple[TerminalFact, ...]
    unknown_fields: tuple[ParameterFact, ...]
    origin: Origin


@dataclass(frozen=True)
class LimitedSourceFacts(_JsonRecord):
    source_format: str
    origin: Origin
    raw_source: str
    components: tuple[LimitedComponentFact, ...]
    statements: tuple[StatementFact, ...]
    root_interface: InterfaceFact
    circuit_type: FieldFact
    explicit_aliases: tuple[tuple[str, ...], ...] = ()
    capabilities: tuple[CapabilityFact, ...] = ()
    schema: str = "n2s.limited_source_facts.v1"
    case_policy: CasePolicy = "sensitive"

    def __post_init__(self):
        if self.case_policy not in ("sensitive", "insensitive"):
            raise ValueError("unknown semantic case policy")
        _require_immutable(self)
