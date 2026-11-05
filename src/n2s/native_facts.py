"""Pure observations of native SPICE text, without source or Circuit defaults.

Format descriptors describe actual emitted pin/field positions, not expected
connectivity. Physical-format provenance is checked by the future saved-file
observer; parsing this module alone is not native execution or N_strict proof.

Bounded syntax: node identities must be unquoted ASCII scalar tokens from
letters/digits and _./:!#%+-. Other spellings remain raw with unsupported issues.
Inline semicolon comments end at a physical newline. Semicolons inside quotes
or braces remain literal. Semicolons within bare parentheses are retained but
unsupported because their actual dialect semantics have not been established.
An intervening standalone comment/blank line before a '+' continuation is also
explicitly unsupported. RawToken.raw is the joined logical token (LF and no '+');
raw_bytes and physical spans preserve the exact original physical representation.
The first active .end terminates deck observations. Meaningful trailer text is
retained with an unsupported issue; trailer comments/blank lines are allowed.
Control regions are opaque until the first .endc, without nested interpretation;
an .end within that region is data and does not terminate the deck.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, is_dataclass
from functools import lru_cache
import re
from types import UnionType
from typing import Literal, Union, get_args, get_origin, get_type_hints


def native_fold(value: str) -> str:
    """SPICE's ASCII case comparison, preserving non-ASCII characters."""
    return value.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"))


def _keyed_parts(raw: str):
    """A comparison operator inside a positional expression is not a key."""
    match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_.$]*)=(.*)", raw, re.S)
    return match.groups() if match else None


class NativeContractError(ValueError):
    def __init__(self, code: str, detail: str = ""):
        self.code = code
        super().__init__(code + (": " + detail if detail else ""))


def _immutable(value):
    if isinstance(value, (list, dict, set, bytearray)):
        raise TypeError("native facts require immutable records and tuples")
    if isinstance(value, tuple):
        for item in value:
            _immutable(item)
    elif is_dataclass(value):
        if not value.__dataclass_params__.frozen:
            raise TypeError("native facts reject nonfrozen dataclass records")
        for field in fields(value):
            _immutable(getattr(value, field.name))


@lru_cache(maxsize=None)
def _field_types(cls):
    return get_type_hints(cls)


def _matches_type(value, annotation):
    origin, args = get_origin(annotation), get_args(annotation)
    if origin in (Union, UnionType):
        return any(_matches_type(value, option) for option in args)
    if origin is Literal:
        return any(type(value) is type(option) and value == option for option in args)
    if origin is tuple:
        if not isinstance(value, tuple):
            return False
        if len(args) == 2 and args[1] is Ellipsis:
            return all(_matches_type(item, args[0]) for item in value)
        return len(value) == len(args) and all(_matches_type(item, expected) for item, expected in zip(value, args))
    if annotation in (str, bytes, bool, int, type(None)):
        return type(value) is annotation
    return isinstance(value, annotation)


class _Record:
    def __post_init__(self):
        _immutable(self)
        annotations = _field_types(type(self))
        for field in fields(self):
            if not _matches_type(getattr(self, field.name), annotations[field.name]):
                raise TypeError(f"{type(self).__name__}.{field.name} requires {annotations[field.name]}")

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class NativeScope(_Record):
    kind: Literal["deck", "subcircuit", "global"] = "deck"
    identity: str = ""

    def __post_init__(self):
        super().__post_init__()
        if self.kind not in ("deck", "subcircuit", "global") or (
            bool(self.identity) != (self.kind == "subcircuit")
        ):
            raise NativeContractError("invalid_native_scope")


DECK = NativeScope()
GLOBAL = NativeScope("global")


@dataclass(frozen=True)
class RawSpan(_Record):
    start_line: int
    start_column: int
    end_line: int
    end_column: int


@dataclass(frozen=True)
class NativeIssue(_Record):
    code: str
    detail: str = ""
    statement_index: int | None = None
    span: RawSpan | None = None


@dataclass(frozen=True)
class RawToken(_Record):
    raw: str
    span: RawSpan


@dataclass(frozen=True)
class RawScopeRef(_Record):
    declaration_statement_index: int
    emitted_name_raw: str


@dataclass(frozen=True)
class RawStatement(_Record):
    index: int
    raw: str
    physical_lines: tuple[int, ...]
    tokens: tuple[RawToken, ...]
    scope: RawScopeRef | None
    kind: str


@dataclass(frozen=True)
class RawDeclaration(_Record):
    name_raw: str
    formals_raw: tuple[str, ...]
    parameters_raw: tuple[str, ...]
    kind: str
    statement_index: int


@dataclass(frozen=True)
class RawGlobal(_Record):
    token_raw: str
    statement_index: int


@dataclass(frozen=True)
class ObservedNativeGlobals(_Record):
    declarations: tuple[RawGlobal, ...] = ()

    def contains(self, token: str) -> bool:
        return any(native_fold(d.token_raw) == native_fold(token) for d in self.declarations)


@dataclass(frozen=True)
class NativeSyntax(_Record):
    dialect: str = "xschem_spice"
    case_policy: str = "ascii_insensitive"
    title_line_policy: str = "none"
    continuation_policy: str = "plus"
    comment_policy: str = "star_semicolon"
    wrapper_comment_policy: str = "xschem"
    ground_alias_policy: str = "disabled"

    def __post_init__(self):
        super().__post_init__()
        if (self.dialect not in ("spice", "xschem_spice") or self.case_policy != "ascii_insensitive"
                or self.title_line_policy not in ("none", "first_line")
                or self.continuation_policy != "plus" or self.comment_policy != "star_semicolon"
                or self.wrapper_comment_policy not in ("none", "xschem")
                or self.ground_alias_policy not in ("disabled", "unknown")):
            raise NativeContractError("unsupported_native_syntax")


@dataclass(frozen=True)
class RawNativeDeck(_Record):
    raw_bytes: bytes
    raw_text: str | None
    statements: tuple[RawStatement, ...]
    declarations: tuple[RawDeclaration, ...]
    globals: ObservedNativeGlobals
    issues: tuple[NativeIssue, ...]
    syntax: NativeSyntax


def _tokens(text, positions, index):
    result, issues = [], []
    i = 0
    while i < len(text):
        if text[i].isspace():
            i += 1
            continue
        if text[i] == ";":
            # '+' continuation lines have already been assembled, but SPICE
            # inline comments end at the physical newline, not at the end of
            # the assembled statement. Keep scanning the following line.
            end = text.find("\n", i)
            i = len(text) if end < 0 else end + 1
            continue
        start, quote, stack = i, None, []
        while i < len(text):
            char = text[i]
            if quote:
                if char == "\\" and i + 1 < len(text):
                    i += 2
                    continue
                if char == quote:
                    quote = None
            elif char in "\"'":
                quote = char
            elif char in "{(":
                stack.append(char)
            elif char in "})":
                if not stack or stack[-1] != ("{" if char == "}" else "("):
                    issues.append(NativeIssue("native_unbalanced_delimiter", char, index))
                else:
                    stack.pop()
            elif char == ";" and "(" in stack and "{" not in stack:
                issues.append(NativeIssue("native_ambiguous_parenthesized_semicolon", text[start:i + 1], index))
            elif not stack and (char.isspace() or char == ";"):
                break
            i += 1
        a, b = positions[start], positions[max(start, i - 1)]
        span = RawSpan(a[0], a[1], b[0], b[1] + 1)
        result.append(RawToken(text[start:i], span))
        if quote or stack:
            issues.append(NativeIssue("native_unterminated_token", text[start:i], index, span))
        # A comment semicolon is handled by the outer loop. Delimited semicolons
        # retain their raw token; bare parentheses additionally carry an issue.
    return tuple(result), issues


def scan_native_text(text: str | bytes, *, syntax: NativeSyntax) -> RawNativeDeck:
    """Scan all actual lines without opening includes or interpreting controls."""
    if not isinstance(text, (str, bytes)):
        raise TypeError("native input must be text or bytes")
    data = text.encode("utf-8") if isinstance(text, str) else text
    try:
        raw_text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return RawNativeDeck(data, None, (), (), ObservedNativeGlobals(),
                             (NativeIssue("native_invalid_utf8", f"bytes:{exc.start}:{exc.end}"),), syntax)
    groups, issues = [], []
    for lineno, physical in enumerate(raw_text.splitlines(keepends=True), 1):
        content = physical.rstrip("\r\n")
        offset = len(content) - len(content.lstrip())
        continuation = content[offset:offset + 1] == "+"
        if continuation and groups and groups[-1][3]:
            group = groups[-1]
            group[0] += physical
            group[1].append(lineno)
            group[2].append((content[offset + 1:], lineno, offset + 1))
        else:
            if continuation:
                issues.append(NativeIssue("native_orphan_continuation", f"line:{lineno}"))
            groups.append([physical, [lineno], [(content, lineno, 0)],
                           bool(content.strip()) and not content.lstrip().startswith(("*", ";"))])
    statements, declarations, globals_ = [], [], []
    stack, defined, instances = [], set(), set()
    control, terminated = False, False
    known_directives = {".end", ".model", ".param", ".include", ".inc", ".lib", ".endl",
                        ".option", ".options", ".temp", ".ic", ".nodeset", ".save",
                        ".op", ".ac", ".tran", ".dc", ".step", ".measure", ".meas"}
    for index, (raw, lines, parts, _) in enumerate(groups):
        logical, positions = "", []
        for part, lineno, offset in parts:
            if logical:
                logical += "\n"
                positions.append((lineno, max(0, offset - 1)))
            logical += part
            positions.extend((lineno, offset + c) for c in range(len(part)))
        stripped = logical.lstrip()
        scope = stack[-1] if stack else None
        kind, tokens = "blank", ()
        if stripped:
            wrapper = (syntax.wrapper_comment_policy == "xschem" and
                       native_fold(stripped).startswith(("**.subckt", "**.ends")))
            if wrapper and not control and not terminated:
                start = len(logical) - len(stripped) + 2
                tokens, found = _tokens(logical[start:], positions[start:], index)
                issues.extend(found)
                kind = "xschem_transport"
            elif stripped.startswith(("*", ";")):
                kind = "comment"
            elif syntax.title_line_policy == "first_line" and lines[0] == 1:
                kind = "title"
            else:
                tokens, found = _tokens(logical, positions, index)
                issues.extend(found)
                head = native_fold(tokens[0].raw) if tokens else ""
                if terminated:
                    kind = "inactive_after_end"
                    issues.append(NativeIssue("native_statement_after_end", head, index))
                elif control and head != ".endc":
                    kind = "control_data"
                elif head == ".end":
                    kind, terminated = "directive", True
                    if len(tokens) != 1:
                        issues.append(NativeIssue("native_invalid_end", "unexpected trailing tokens", index))
                elif head == ".control":
                    kind, control = "control_start", True
                elif head == ".endc":
                    if not control:
                        issues.append(NativeIssue("native_orphan_endc", "", index))
                    kind, control = "control_end", False
                elif head == ".subckt":
                    kind = "subcircuit_start"
                    if len(tokens) < 2:
                        issues.append(NativeIssue("native_invalid_subcircuit", "missing name", index))
                    else:
                        if stack:
                            issues.append(NativeIssue("native_nested_definition", "", index))
                        name = native_fold(tokens[1].raw)
                        if name in defined:
                            issues.append(NativeIssue("native_duplicate_definition", tokens[1].raw, index))
                        defined.add(name)
                        scope = RawScopeRef(index, tokens[1].raw)
                        stack.append(scope)
                elif head == ".ends":
                    kind = "subcircuit_end"
                    if not stack:
                        issues.append(NativeIssue("native_orphan_ends", "", index))
                    else:
                        if len(tokens) > 1 and native_fold(tokens[1].raw) != native_fold(stack[-1].emitted_name_raw):
                            issues.append(NativeIssue("native_scope_end_mismatch", tokens[1].raw, index))
                        stack.pop()
                elif head == ".global":
                    kind = "global"
                    if len(tokens) < 2:
                        issues.append(NativeIssue("native_empty_global", "", index))
                    globals_.extend(RawGlobal(t.raw, index) for t in tokens[1:])
                elif head.startswith("."):
                    kind = "directive" if head in known_directives else "unsupported_statement"
                    if kind == "unsupported_statement":
                        issues.append(NativeIssue("native_statement_unsupported", head, index))
                else:
                    kind = "device"
                    key = (scope, head)
                    if key in instances:
                        issues.append(NativeIssue("native_duplicate_instance", tokens[0].raw, index))
                    instances.add(key)
        if tokens and (kind == "subcircuit_start" or
                       kind == "xschem_transport" and native_fold(tokens[0].raw) == ".subckt"):
            if len(tokens) >= 2:
                formals, params, in_params = [], [], False
                for token in tokens[2:]:
                    if native_fold(token.raw) == "params:" or _keyed_parts(token.raw) is not None:
                        in_params = True
                    (params if in_params else formals).append(token.raw)
                declarations.append(RawDeclaration(tokens[1].raw, tuple(formals), tuple(params),
                                                   "xschem_transport" if kind == "xschem_transport" else "ordinary", index))
        statements.append(RawStatement(index, raw, tuple(lines), tokens, scope, kind))
    for scope in stack:
        issues.append(NativeIssue("native_unclosed_subcircuit", scope.emitted_name_raw,
                                  scope.declaration_statement_index))
    if control:
        issues.append(NativeIssue("native_unclosed_control"))
    return RawNativeDeck(data, raw_text, tuple(statements), tuple(declarations),
                         ObservedNativeGlobals(tuple(globals_)), tuple(issues), syntax)


@dataclass(frozen=True)
class NameKey(_Record):
    kind: str
    scope: NativeScope
    identity: str


@dataclass(frozen=True)
class NativeFormatOrigin(_Record):
    kind: Literal["actual_saved_format", "synthetic_fixture"]
    locator: str

    def __post_init__(self):
        super().__post_init__()
        if self.kind not in ("actual_saved_format", "synthetic_fixture") or not self.locator:
            raise NativeContractError("invalid_format_origin")


@dataclass(frozen=True)
class GroundFormatEvidence(_Record):
    origin: NativeFormatOrigin
    observation_kind: str
    label_raw: str | None = None
    semantic: str = "spice_ground0"

    def __post_init__(self):
        super().__post_init__()
        if (self.semantic != "spice_ground0" or self.observation_kind not in ("ground_glyph", "electrical_label")
                or self.observation_kind == "electrical_label" and self.label_raw != "0"):
            raise NativeContractError("invalid_ground_evidence")


@dataclass(frozen=True)
class NativeGlobalFormatEvidence(_Record):
    emitted_token: str
    origin: NativeFormatOrigin
    requires_global_declaration: bool = True

    def __post_init__(self):
        super().__post_init__()
        if not self.emitted_token or self.requires_global_declaration is not True:
            raise NativeContractError("invalid_global_evidence")


@dataclass(frozen=True)
class GroundEntry(_Record):
    evidence: GroundFormatEvidence
    emitted: str = "0"

    def __post_init__(self):
        super().__post_init__()
        if self.emitted != "0":
            raise NativeContractError("invalid_ground_entry")


def encode_name(key: NameKey, *, invocation: str | None = None) -> str:
    if not key.identity or not isinstance(key.scope, NativeScope):
        raise NativeContractError("map_invalid_identity")
    scope = key.scope
    if key.kind not in ("instance", "electrical_label", "observed_component", "scope"):
        raise NativeContractError("map_invalid_kind")
    if ((key.kind == "scope" and scope.kind != "deck") or
            (scope.kind == "global" and key.kind != "electrical_label")):
        raise NativeContractError("map_invalid_scope_kind")
    payload = key.identity.encode("utf-8").hex()
    if key.kind == "scope":
        if invocation is not None:
            raise NativeContractError("map_invalid_invocation")
        return "n2ss_n" + payload
    tag = {"deck": "d", "global": "g", "subcircuit": "s" + scope.identity.encode("utf-8").hex()}[scope.kind]
    if key.kind == "instance":
        if invocation not in tuple("MDVIQRCLX"):
            raise NativeContractError("map_invalid_invocation")
        return invocation + "n2si_" + tag + "_n" + payload
    if invocation is not None:
        raise NativeContractError("map_invalid_invocation")
    return ("n2sl_" if key.kind == "electrical_label" else "n2so_") + tag + "_n" + payload


@dataclass(frozen=True)
class NameEntry(_Record):
    key: NameKey
    emitted: str
    invocation: str | None = None


@dataclass(frozen=True)
class NameObservation(_Record):
    raw_token: str
    native_namespace: str
    native_scope: NativeScope | None
    native_key: str
    identity: NameKey | None = None
    status: str = "unmapped"
    issues: tuple[NativeIssue, ...] = ()


@dataclass(frozen=True)
class LexicalNameMap(_Record):
    entries: tuple[NameEntry, ...] = ()
    ground: GroundEntry | None = None
    version: str = "n2s.lexical_name_map.v1"

    def __post_init__(self):
        super().__post_init__()
        if self.version != "n2s.lexical_name_map.v1":
            raise NativeContractError("map_unknown_version")
        originals, emitted, globals_, locals_ = set(), set(), set(), set()
        for entry in self.entries:
            if entry.key in originals:
                raise NativeContractError("map_duplicate_identity")
            originals.add(entry.key)
            kind, scope = entry.key.kind, entry.key.scope
            namespace = "node" if kind in ("electrical_label", "observed_component") else kind
            folded = native_fold(entry.emitted)
            token = (namespace, scope if kind != "scope" else DECK, folded)
            if token in emitted:
                raise NativeContractError("map_emitted_collision")
            emitted.add(token)
            if namespace == "node":
                (globals_ if scope.kind == "global" else locals_).add(folded)
        if globals_ & locals_:
            raise NativeContractError("map_global_shadow_collision")
        for entry in self.entries:
            expected = encode_name(entry.key, invocation=entry.invocation)
            if entry.emitted != expected:
                code = "map_invocation_mismatch" if entry.key.kind == "instance" and entry.emitted[:1] != entry.invocation else "map_noncanonical_emission"
                raise NativeContractError(code, entry.emitted)

    @classmethod
    def from_entries(cls, entries: tuple[NameEntry, ...], *, ground=None):
        return cls(entries, ground)

    @classmethod
    def from_dict(cls, data):
        def record(value, allowed, required=()):
            if not isinstance(value, dict):
                raise TypeError("lexical-map import requires dictionary records")
            if set(value) - set(allowed):
                raise NativeContractError("map_unknown_field")
            if set(required) - set(value):
                raise NativeContractError("map_missing_field")
            return value

        record(data, ("version", "entries", "ground"))
        if not isinstance(data.get("entries", ()), (list, tuple)):
            raise TypeError("lexical-map entries must be a sequence of records")
        entries = []
        for row in data.get("entries", ()):
            record(row, ("key", "emitted", "invocation"), ("key", "emitted"))
            k = record(row["key"], ("kind", "scope", "identity"), ("kind", "scope", "identity"))
            scope = record(k["scope"], ("kind", "identity"), ("kind",))
            entries.append(NameEntry(NameKey(k["kind"], NativeScope(**scope), k["identity"]),
                                     row["emitted"], row.get("invocation")))
        g = data.get("ground")
        ground = None
        if g is not None:
            record(g, ("evidence", "emitted"), ("evidence",))
            evidence = dict(record(g["evidence"], ("origin", "observation_kind", "label_raw", "semantic"),
                                   ("origin", "observation_kind")))
            origin = record(evidence["origin"], ("kind", "locator"), ("kind", "locator"))
            evidence["origin"] = NativeFormatOrigin(**origin)
            ground = GroundEntry(GroundFormatEvidence(**evidence), g.get("emitted", "0"))
        return cls(tuple(entries), ground, data.get("version", "n2s.lexical_name_map.v1"))

    def _lookup(self, token, kinds, scope):
        return next((e.key for e in self.entries if e.key.kind in kinds and e.key.scope == scope
                     and native_fold(e.emitted) == native_fold(token)), None)

    def decode_scope(self, token: str) -> NameObservation:
        key = self._lookup(token, ("scope",), DECK)
        issues = () if key else (NativeIssue("native_scope_unmapped", token),)
        return NameObservation(token, "definition", DECK, native_fold(token), key,
                               "mapped" if key else "unmapped", issues)

    def decode_instance(self, token: str, *, scope: NativeScope) -> NameObservation:
        key = self._lookup(token, ("instance",), scope)
        issues = ()
        if key is None:
            mismatch = any(e.key.kind == "instance" and e.key.scope == scope
                           and native_fold(e.emitted[1:]) == native_fold(token[1:]) for e in self.entries)
            issues = (NativeIssue("native_invocation_mismatch" if mismatch else "native_instance_unmapped", token),)
        return NameObservation(token, "instance", scope, native_fold(token), key,
                               "mapped" if key else "unmapped", issues)

    def decode_node(self, token: str, *, scope: NativeScope,
                    observed_globals: ObservedNativeGlobals,
                    ground_semantics: tuple[GroundFormatEvidence, ...]) -> NameObservation:
        if any(not isinstance(e, GroundFormatEvidence) for e in ground_semantics):
            raise NativeContractError("invalid_ground_evidence")
        if token == "0":
            explained = bool(ground_semantics)
            issues = () if explained else (NativeIssue("unexplained_native_ground", token),)
            return NameObservation(token, "intrinsic_ground", None, "0", None,
                                   "explained" if explained else "unexplained", issues)
        actual_scope = GLOBAL if observed_globals.contains(token) else scope
        if re.fullmatch(r"[A-Za-z0-9_./:!#%+\-]+", token) is None:
            return NameObservation(token, "node_global" if actual_scope == GLOBAL else "node_local",
                                   actual_scope, native_fold(token), None, "unsupported",
                                   (NativeIssue("native_node_scalar_unsupported", token),))
        key = self._lookup(token, ("electrical_label", "observed_component"), actual_scope)
        return NameObservation(token, "node_global" if actual_scope == GLOBAL else "node_local",
                               actual_scope, native_fold(token), key, "mapped" if key else "unmapped")


@dataclass(frozen=True)
class NativePinSlot(_Record):
    role: str
    token_index: int


@dataclass(frozen=True)
class NativeFieldSlot(_Record):
    name: str
    token_index: int
    optional: bool = False


@dataclass(frozen=True)
class NativeTail(_Record):
    start_token: int


@dataclass(frozen=True)
class NativeCardFormat(_Record):
    scope: NativeScope
    emitted_instance: str
    invocation: str
    form: str
    pins: tuple[NativePinSlot, ...]
    provenance: NativeFormatOrigin
    model_slot: int | None = None
    value_slot: int | NativeTail | None = None
    positional_fields: tuple[NativeFieldSlot, ...] = ()
    keyed_parameters_start: int | None = None

    def __post_init__(self):
        super().__post_init__()
        counts = {"M4": 4, "D2": 2, "V2": 2, "I2": 2, "Q3": 3, "Q4": 4,
                  "R2": 2, "C2": 2, "L2": 2}
        if (self.form not in (*counts, "X") or self.invocation != self.form[0]
                or self.scope.kind == "global" or not self.emitted_instance
                or native_fold(self.emitted_instance[:1]) != native_fold(self.invocation)):
            raise NativeContractError("native_invalid_format")
        n = len(self.pins)
        if (n != counts.get(self.form, n) or n < 1 or
                tuple(p.token_index for p in self.pins) != tuple(range(1, n + 1))
                or len({p.role for p in self.pins}) != n or any(not p.role for p in self.pins)):
            raise NativeContractError("native_invalid_pin_slots")
        if self.form in ("V2", "I2"):
            if (self.model_slot is not None or self.value_slot != NativeTail(3)
                    or self.positional_fields or self.keyed_parameters_start is not None):
                raise NativeContractError("native_invalid_source_tail")
            return
        positions = list(range(1, n + 1))
        if self.model_slot is not None:
            positions.append(self.model_slot)
        if isinstance(self.value_slot, int):
            positions.append(self.value_slot)
        elif self.value_slot is not None:
            raise NativeContractError("native_invalid_value_slot")
        if any(p < 1 for p in positions) or len(positions) != len(set(positions)):
            raise NativeContractError("native_overlapping_slots")
        if self.form not in ("R2", "C2", "L2") and (self.model_slot != n + 1 or self.value_slot is not None):
            raise NativeContractError("native_invalid_model_slot")
        if self.form in ("R2", "C2", "L2") and self.model_slot is None and self.value_slot is None:
            raise NativeContractError("native_missing_field_slot")
        cursor = max(positions) + 1
        if set(positions) != set(range(1, cursor)):
            raise NativeContractError("native_unclaimed_format_slot")
        if self.positional_fields:
            if (self.form not in ("D2", "Q3", "Q4") or
                    self.positional_fields != (NativeFieldSlot("area", cursor, True),)):
                raise NativeContractError("native_invalid_positional_field")
        if self.keyed_parameters_start != cursor:
            raise NativeContractError("native_invalid_parameter_cursor")


@dataclass(frozen=True)
class NativeParameter(_Record):
    raw_name: str | None
    semantic_name: str
    value_raw: str
    origin_kind: str
    token_span: RawSpan


@dataclass(frozen=True)
class NativePin(_Record):
    role: str
    observation: NameObservation


@dataclass(frozen=True)
class NativeCard(_Record):
    scope: NativeScope
    identity: NameObservation
    identity_raw: str
    invocation_raw: str
    pins: tuple[NativePin, ...]
    model_raw: str | None
    value_raw: str | None
    parameters: tuple[NativeParameter, ...]
    statement_index: int

    @property
    def nodes_raw(self):
        return tuple(p.observation.raw_token for p in self.pins)


@dataclass(frozen=True)
class NativeInterface(_Record):
    raw: RawDeclaration
    scope: NativeScope | None
    formals: tuple[NameObservation, ...]


@dataclass(frozen=True)
class NativeFacts(_Record):
    raw: RawNativeDeck
    cards: tuple[NativeCard, ...]
    interfaces: tuple[NativeInterface, ...]
    globals: tuple[NameObservation, ...]
    issues: tuple[NativeIssue, ...]

    @property
    def supported(self):
        return not self.issues


def decode_native_deck(raw: RawNativeDeck, names: LexicalNameMap, *,
                       formats: tuple[NativeCardFormat, ...],
                       format_semantics: tuple[NativeGlobalFormatEvidence | GroundFormatEvidence, ...] = ()) -> NativeFacts:
    """Decode observed fields; source expectations never enter this function."""
    _immutable(formats)
    _immutable(format_semantics)
    issues, cards, interfaces = list(raw.issues), [], []
    ground = tuple(e for e in format_semantics if isinstance(e, GroundFormatEvidence))
    for e in format_semantics:
        if not isinstance(e, (NativeGlobalFormatEvidence, GroundFormatEvidence)):
            raise NativeContractError("invalid_format_semantics")
        if isinstance(e, NativeGlobalFormatEvidence) and not raw.globals.contains(e.emitted_token):
            issues.append(NativeIssue("native_global_declaration_missing", e.emitted_token))
    for e in names.entries:
        if e.key.scope == GLOBAL and not raw.globals.contains(e.emitted):
            issues.append(NativeIssue("native_global_declaration_missing", e.emitted))
    scope_map = {}
    for decl in raw.declarations:
        if decl.kind == "ordinary":
            obs = names.decode_scope(decl.name_raw)
            issues.extend(obs.issues)
            scope_map[decl.statement_index] = NativeScope("subcircuit", obs.identity.identity) if obs.identity else None
    format_map = {}
    for fmt in formats:
        key = (fmt.scope, native_fold(fmt.emitted_instance))
        if key in format_map:
            raise NativeContractError("native_duplicate_format", fmt.emitted_instance)
        format_map[key] = fmt
    used = set()

    def node(token, scope, index):
        obs = names.decode_node(token, scope=scope, observed_globals=raw.globals, ground_semantics=ground)
        issues.extend(NativeIssue(i.code, i.detail, index, i.span) for i in obs.issues)
        if raw.syntax.ground_alias_policy == "unknown" and native_fold(token) == "gnd":
            issues.append(NativeIssue("native_ground_alias_context_unsupported", token, index))
        return obs

    for decl in raw.declarations:
        scope = scope_map.get(decl.statement_index) if decl.kind == "ordinary" else DECK
        formals = tuple(node(t, scope, decl.statement_index) for t in decl.formals_raw) if scope else ()
        interfaces.append(NativeInterface(decl, scope, formals))
    globals_out = tuple(node(g.token_raw, DECK, g.statement_index) for g in raw.globals.declarations)
    for statement in raw.statements:
        if statement.kind != "device":
            continue
        scope = scope_map.get(statement.scope.declaration_statement_index) if statement.scope else DECK
        if scope is None:
            continue
        tokens = statement.tokens
        identity = names.decode_instance(tokens[0].raw, scope=scope)
        issues.extend(NativeIssue(i.code, i.detail, statement.index) for i in identity.issues)
        key = (scope, native_fold(tokens[0].raw))
        fmt = format_map.get(key)
        if fmt is None:
            issues.append(NativeIssue("native_format_unavailable", tokens[0].raw, statement.index))
            continue
        used.add(key)
        if native_fold(tokens[0].raw[:1]) != native_fold(fmt.invocation):
            issues.append(NativeIssue("native_invocation_mismatch", tokens[0].raw, statement.index))
        claimed = {0}

        def field(position, label):
            if position is None:
                return None
            claimed.add(position)
            if position >= len(tokens) or _keyed_parts(tokens[position].raw) is not None:
                issues.append(NativeIssue("native_missing_field", label, statement.index))
                return None
            return tokens[position].raw

        pins = []
        for pin in fmt.pins:
            value = field(pin.token_index, "pin:" + pin.role)
            if value is not None:
                pins.append(NativePin(pin.role, node(value, scope, statement.index)))
        model, value = field(fmt.model_slot, "model"), None
        if isinstance(fmt.value_slot, NativeTail):
            start = fmt.value_slot.start_token
            if start >= len(tokens):
                issues.append(NativeIssue("native_missing_field", "stimulus", statement.index))
            else:
                # Preserve the complete original stimulus span, including spaces.
                first, last = tokens[start].span, tokens[-1].span
                lines = raw.raw_text.splitlines(keepends=True)
                starts = [0]
                for line in lines:
                    starts.append(starts[-1] + len(line))
                value = raw.raw_text[starts[first.start_line - 1] + first.start_column:
                                     starts[last.end_line - 1] + last.end_column]
                claimed.update(range(start, len(tokens)))
        else:
            value = field(fmt.value_slot, "value")
        parameters = []
        cursor = fmt.keyed_parameters_start
        if cursor is not None:
            if fmt.positional_fields and cursor < len(tokens) and _keyed_parts(tokens[cursor].raw) is None:
                token = tokens[cursor]
                parameters.append(NativeParameter(None, "area", token.raw, "positional", token.span))
                claimed.add(cursor)
                cursor += 1
            for pos in range(cursor, len(tokens)):
                token = tokens[pos]
                parts = _keyed_parts(token.raw)
                if parts is None:
                    issues.append(NativeIssue("native_unclaimed_positional_token", token.raw, statement.index, token.span))
                    continue
                name, content = parts
                parameters.append(NativeParameter(name, native_fold(name), content, "keyed", token.span))
                claimed.add(pos)
                if content == "":
                    issues.append(NativeIssue("native_empty_parameter_value", name, statement.index, token.span))
        seen = set()
        for param in parameters:
            if param.semantic_name in seen:
                issues.append(NativeIssue("native_duplicate_parameter", param.semantic_name, statement.index, param.token_span))
            seen.add(param.semantic_name)
        for pos, token in enumerate(tokens):
            if pos not in claimed:
                issues.append(NativeIssue("native_unclaimed_token", token.raw, statement.index, token.span))
        cards.append(NativeCard(scope, identity, tokens[0].raw, tokens[0].raw[:1], tuple(pins),
                                model, value, tuple(parameters), statement.index))
    for key, fmt in format_map.items():
        if key not in used:
            issues.append(NativeIssue("format_without_native_card", fmt.emitted_instance))
    return NativeFacts(raw, tuple(cards), tuple(interfaces), globals_out, tuple(issues))
