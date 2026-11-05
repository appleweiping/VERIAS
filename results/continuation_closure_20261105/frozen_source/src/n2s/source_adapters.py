"""Source-only adapters: no file loading, Circuit construction or inferred defaults.

Callers supply bytes and explicit schemas.  Raw source and presence are retained
before the existing low-level grammar classifies elements.  No includes are opened.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import re

from .source_contract import (
    CapabilityFact, DependencyFact, DeviceFact, FieldFact, InterfaceFact,
    LimitedComponentFact, LimitedSourceFacts, Origin, ParameterFact,
    SourceFacts, StatementFact, TerminalFact,
)
from .spice import grammar as G, lexer as LX


class SourceAdapterError(ValueError):
    """An input cannot be represented without losing or inventing source facts."""


@dataclass(frozen=True)
class TerminalSchema:
    master: str
    kind: str
    roles: tuple[str, ...]
    origin: Origin

    def __post_init__(self):
        if not self.master or not self.roles or len(set(self.roles)) != len(self.roles):
            raise ValueError("schema requires a master and distinct ordered roles")
        if not isinstance(self.roles, tuple):
            raise TypeError("schema roles must be a tuple")


def _input(data, source_name, expected_sha256):
    if not isinstance(data, (str, bytes)):
        raise SourceAdapterError("input must be source text or bytes, never a file path object")
    raw = data.encode("utf-8") if isinstance(data, str) else data
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise SourceAdapterError("source SHA256 mismatch")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceAdapterError("source is not UTF-8") from exc
    return text, Origin(source_name, digest)


def _at(origin, locator):
    return replace(origin, locator=locator)


def _supplied(raw, origin, kind="text"):
    return FieldFact("supplied", raw, origin, value_kind=kind)


def _missing(origin, reason="not present in source", state="unspecified", raw=None):
    return FieldFact(state, raw, origin, reason)


def _value_kind(raw):
    if raw.startswith(("{", "'", '"')) or re.search(r"[*/()]", raw):
        return "expression"
    if re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?[a-zA-Z]*", raw):
        return "numeric_literal"
    return "text"


def _root(origin):
    return InterfaceFact(None, "not_declared", (), origin, "source does not declare a root subcircuit")


def _capabilities(limited=False):
    return (
        CapabilityFact("source", "limited" if limited else "structural", "source facts only"),
        CapabilityFact("producer", "not_run", "adapter does not construct a drawing"),
        CapabilityFact("native", "not_run", "no native tool invoked"),
        CapabilityFact("numerics", "not_provided" if limited else "not_validated", "no simulation or model substitution"),
    )


def _parameters(tokens, origin, key):
    result, seen = [], set()
    for tok in tokens:
        if not G.is_kv(tok.text):
            continue
        name, value = G.split_kv(tok.text)
        if key(name) in seen:
            raise SourceAdapterError(f"duplicate parameter {name!r}: {origin.locator}")
        seen.add(key(name))
        result.append(ParameterFact(name, _supplied(value, _at(origin, f"{origin.locator}:token:{tok.col}"), _value_kind(value))))
    return tuple(result)


def _absent_parameters(kind, parameters, origin, key=str.casefold):
    """Serialize relevant missing fields too, without inventing default values."""
    fields = {
        "nmos": ("W", "L", "nf", "m", "mult", "ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd"),
        "pmos": ("W", "L", "nf", "m", "mult", "ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd"),
        "npn": ("area", "m", "mult"), "pnp": ("area", "m", "mult"),
        "res": ("value", "W", "L", "m", "mult"),
        "cap": ("value", "W", "L", "m", "mult", "MF"),
        "vsrc": ("value",), "isrc": ("value",),
    }.get(kind, ())
    supplied = {key(p.name) for p in parameters}
    return tuple(ParameterFact(name, _missing(origin)) for name in fields if key(name) not in supplied)


def adapt_spectre_fragment(data, *, source_name="<input>", expected_sha256=None) -> SourceFacts:
    """Read case-sensitive primitive instance fragments and comments only.

    Native Spectre declarations and hybrid SPICE dot directives are outside the
    frozen fragment subset. Unknown masters are rejected; no positional P0/P1
    roles are invented for an unresolved master.
    """
    return _adapt_text(data, "spectre", (), source_name, expected_sha256)


def adapt_spice_source(data, *, schemas=(), source_name="<input>", expected_sha256=None) -> SourceFacts:
    return _adapt_text(data, "spice", tuple(schemas), source_name, expected_sha256)


def _adapt_text(data, dialect, schemas, source_name, expected_sha256):
    text, origin = _input(data, source_name, expected_sha256)
    case_policy = "sensitive" if dialect == "spectre" else "insensitive"
    key = (lambda s: s) if case_policy == "sensitive" else str.casefold
    schema_by_master = {}
    for schema in schemas:
        master_key = key(schema.master)
        if master_key in schema_by_master:
            raise SourceAdapterError("duplicate terminal schema")
        schema_by_master[master_key] = schema

    def registry(master):
        schema = schema_by_master.get(key(master))
        return (schema.kind, schema.roles, 0) if schema else None

    statements, devices, dependencies, interfaces, pending = [], [], [], [], []
    names, scope, owned, definitions, model_cards, subckt_defs = set(), None, [], {}, {}, {}
    raw_statements = LX.lex(text, file=source_name, dialect=dialect, title=False)
    for index, stmt in enumerate(raw_statements):
        where = _at(origin, f"line:{stmt.lines[0]}")
        owned.extend(stmt.owned)
        if stmt.issues:
            raise SourceAdapterError(f"{where.locator}: {'; '.join(stmt.issues)}")
        cls, disposition = G.classify_statement(stmt, dialect)
        if disposition == "rejected":
            raise SourceAdapterError(f"{where.locator}: unsupported {cls} statement")
        if dialect == "spectre" and cls not in ("element", "comment", "blank"):
            raise SourceAdapterError("declarations/directives are outside the Spectre primitive fragment subset")
        if cls == "after_end":
            # The lexer deliberately retains the tail; do not hide electrical cards there.
            for line in stmt.raw.splitlines():
                line = line.strip()
                if line and not line.startswith(("*", ";", "//", "$")) and line.casefold() != ".end":
                    raise SourceAdapterError("electrical text after .end")
        if cls == "subckt":
            if scope is not None:
                raise SourceAdapterError("nested subcircuit declaration")
            toks = [t.text for t in stmt.tokens]
            if len(toks) < 2:
                raise SourceAdapterError("subcircuit name missing")
            scope = toks[1]
            formals = tuple(t for t in toks[2:] if not G.is_kv(t) and t.casefold() != "params:")
            if len({key(name) for name in formals}) != len(formals):
                raise SourceAdapterError("duplicate subcircuit formal")
            if key(scope) in subckt_defs:
                raise SourceAdapterError("duplicate subcircuit definition")
            subckt_defs[key(scope)] = (scope, formals)
            interfaces.append(InterfaceFact(scope, "declared", formals, where))
        statements.append(StatementFact(index, cls, stmt.raw, where, tuple(stmt.owned), scope))
        if cls in ("include", "lib"):
            dependencies.append(DependencyFact(cls, _missing(where, "dependency not resolved by source adapter", "unresolved", stmt.code), index))
        elif cls == "model":
            toks = [t.text for t in stmt.tokens]
            if len(toks) < 3:
                raise SourceAdapterError("incomplete model declaration")
            model_key = (key(scope) if scope is not None else None, key(toks[1]))
            if model_key in model_cards:
                raise SourceAdapterError("duplicate model declaration under source case policy")
            model_cards[model_key] = (toks[1], toks[2], stmt.raw)
            definitions[model_key] = (stmt.raw, where)
        elif cls == "element":
            pending.append((stmt, where, scope))
        elif cls == "ends":
            if scope is None:
                raise SourceAdapterError(".ends without a subcircuit")
            if len(stmt.tokens) > 1 and key(stmt.tokens[1].text) != key(scope):
                raise SourceAdapterError(".ends name mismatch")
            scope = None
        elif cls not in ("comment", "blank", "after_end", "control", "end", "subckt", "param", "analysis", "output", "measure", "ic", "nodeset", "global"):
            raise SourceAdapterError(f"{where.locator}: unsupported source directive {cls}")
    if scope is not None:
        raise SourceAdapterError("unterminated subcircuit")
    if sorted(owned) != list(range(1, len(text.splitlines()) + 1)):
        raise SourceAdapterError("source line ownership is incomplete or duplicated")
    for stmt, where, scope in pending:
        schema = None
        # Snapshot raw parameters before grammar normalizes keys/mutates tokens.
        parameters = _parameters(stmt.tokens, where, key)
        original_tokens = tuple(t.text for t in stmt.tokens)
        # Resolve only global plus this statement's local model scope.  A later
        # child's same-named model must never reclassify an earlier child.
        scope_key = key(scope) if scope is not None else None
        available_models = {name: card for (sc, name), card in model_cards.items() if sc is None}
        available_models.update({name: card for (sc, name), card in model_cards.items() if sc == scope_key})
        # SPICE model type keywords are case-insensitive; only this semantic
        # grammar projection is folded. Original card/type spelling remains in
        # model_cards and the statement/definition raw facts.
        ctx_models = {name: (card[0], card[1].lower(), card[2]) for name, card in available_models.items()}
        ctx_subckts = dict(subckt_defs)
        if dialect == "spectre":
            # Declarations are excluded above. Guard the grammar's lower-cased
            # built-in keyword table instead of accepting a new master alias.
            if len(original_tokens) < 3:
                raise SourceAdapterError("incomplete Spectre instance")
            master = original_tokens[2]
            if master != master.lower() and master.lower() in G.KIND_KEYWORDS:
                raise SourceAdapterError("unproved case-sensitive master alias")
        ctx = G.DeckInfo(dialect=dialect, registry=registry if schemas else False,
                         models=ctx_models, subckts=ctx_subckts,
                         case_sensitive=case_policy == "sensitive")
        try:
            el = G.parse_element(stmt, ctx, scope)
        except G.GrammarError as exc:
            raise SourceAdapterError(f"{where.locator}: {exc}") from exc
        if el.kind_source == "heuristic":
            raise SourceAdapterError("heuristic device classification is not source evidence")
        declared_subckt = subckt_defs.get(key(el.model))
        if el.kind == "subckt" and not declared_subckt:
            raise SourceAdapterError("unresolved master has no authoritative terminal schema")
        instance_key = (scope_key, key(el.name))
        if instance_key in names:
            raise SourceAdapterError("duplicate source instance identity")
        names.add(instance_key)
        if el.syntax == "spectre":
            node_group = original_tokens[1]
            actual_count = len(node_group[1:-1].split())
            if actual_count != len(el.pins):
                raise SourceAdapterError("grammar inferred a terminal absent from raw source")
            invocation = "spectre_instance"
            role_names = declared_subckt[1] if declared_subckt else tuple(r.upper() for r in el.pins)
        else:
            invocation = original_tokens[0][0].upper()
            schema = schema_by_master.get(key(el.model))
            if invocation == "X" and schema is None and key(el.model) not in subckt_defs:
                raise SourceAdapterError("X master requires an explicit terminal schema or source definition")
            # Independent sources use ordered positive/negative terminals.  The
            # grammar's internal p/n spelling is not an author-facing role name.
            role_names = (("+", "-") if invocation in ("V", "I") else
                          schema.roles if schema else declared_subckt[1] if declared_subckt else
                          tuple(r.upper() for r in el.pins))
        if len(role_names) != len(el.pins):
            raise SourceAdapterError("source/schema terminal count mismatch")
        terminals = tuple(TerminalFact(i + 1, role, net, where) for i, (role, net) in enumerate(zip(role_names, el.pins.values())))
        # The grammar's positional value/area fields are raw source tokens too.
        # This set only recognizes the grammar's lossy projection of raw k=v
        # tokens.  It is NOT used for source identity, duplicates or lookups.
        grammar_kv_names = {p.name.lower() for p in parameters}
        for name, value in el.params_raw.items():
            if name not in grammar_kv_names:
                parts = [t.text for t in stmt.tokens if t.role == "value_part"]
                if value not in original_tokens and not (name == "value" and value == " ".join(parts)):
                    raise SourceAdapterError("grammar introduced or transformed an absent parameter")
                parameters += (ParameterFact(name, _supplied(value, where, _value_kind(value))),)
        model = _supplied(el.model, where, "model_token") if el.model else _missing(where, "this source card supplies no model token")
        definition = definitions.get((scope_key, key(el.model))) or definitions.get((None, key(el.model)))
        model_definition = (_supplied(definition[0], definition[1], "model_definition") if definition else
                            _missing(where, "model definition not supplied", "unresolved", el.model) if el.model else
                            _missing(where, "no model token in this source card", "not_applicable"))
        devices.append(DeviceFact(el.name, el.kind, el.model or el.kind, invocation, terminals, model,
                                  model_definition, parameters, where, scope=scope,
                                  schema_origin=schema.origin if schema else None,
                                  unknown_fields=_absent_parameters(el.kind, parameters, where, key),
                                  case_policy=case_policy))
    return SourceFacts("spectre_fragment" if dialect == "spectre" else "spice_source", origin, text,
                       tuple(devices), tuple(statements), _root(origin), tuple(interfaces),
                       tuple(dependencies), capabilities=_capabilities(), case_policy=case_policy)


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise SourceAdapterError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def _json_input(data, source_name, expected_sha256):
    text, origin = _input(data, source_name, expected_sha256)
    try:
        obj = json.loads(text, object_pairs_hook=_unique_object,
                         parse_constant=lambda x: (_ for _ in ()).throw(SourceAdapterError(f"invalid JSON constant {x}")))
    except (json.JSONDecodeError, TypeError) as exc:
        raise SourceAdapterError("invalid JSON source") from exc
    if not isinstance(obj, dict):
        raise SourceAdapterError("source JSON must be an object")
    return text, origin, obj


def _keys(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= set(obj) or set(obj) - set(required) - set(optional):
        raise SourceAdapterError(f"unexpected object fields; required {tuple(required)}")


def _string(value):
    if not isinstance(value, str) or not value:
        raise SourceAdapterError("expected nonempty source string")
    return value


def _row_raws(text, field):
    """Find exact array entry slices using JSON decoding, not re-serialized rows."""
    decoder = json.JSONDecoder()
    pos = text.index("{") + 1
    ws = lambda i: i + len(text[i:]) - len(text[i:].lstrip())
    while True:
        pos = ws(pos)
        if text[pos] == "}":
            break
        key, pos = decoder.raw_decode(text, pos)
        pos = ws(pos) + 1  # validated colon
        pos = ws(pos)
        if key == field:
            if text[pos] != "[":
                raise SourceAdapterError("expected source row array")
            pos += 1
            rows = []
            while True:
                pos = ws(pos)
                if text[pos] == "]":
                    return tuple(rows)
                start = pos
                _, pos = decoder.raw_decode(text, pos)
                rows.append(text[start:pos])
                pos = ws(pos)
                if text[pos] == ",":
                    pos += 1
        _, pos = decoder.raw_decode(text, pos)
        pos = ws(pos)
        if text[pos] == ",":
            pos += 1
    raise SourceAdapterError("source row array missing")


_LIMITED_PORTS = {
    "PMOS": frozenset(("Drain", "Gate", "Source")),
    "NMOS": frozenset(("Drain", "Gate", "Source")),
    "Res": frozenset(("Pos", "Neg")), "Cap": frozenset(("Pos", "Neg")),
    "Diso_amp": frozenset(("InN", "InP", "Out")),
}


def adapt_limited_json(data, *, source_name="<input>", expected_sha256=None) -> LimitedSourceFacts:
    text, origin, obj = _json_input(data, source_name, expected_sha256)
    _keys(obj, ("ckt_netlist",), ("ckt_type",))
    if not isinstance(obj["ckt_netlist"], list):
        raise SourceAdapterError("ckt_netlist must be an array")
    components, statements = [], []
    raws = _row_raws(text, "ckt_netlist")
    for i, row in enumerate(obj["ckt_netlist"]):
        _keys(row, ("component_type", "port_connection"))
        typ = _string(row["component_type"])
        ports = row["port_connection"]
        if typ not in _LIMITED_PORTS or not isinstance(ports, dict) or set(ports) != _LIMITED_PORTS[typ]:
            raise SourceAdapterError(f"unsupported limited type/known-port schema: {typ}")
        where = _at(origin, f"/ckt_netlist/{i}")
        terminals = tuple(TerminalFact(n + 1, role, _string(net), _at(origin, f"/ckt_netlist/{i}/port_connection/{role}"))
                          for n, (role, net) in enumerate(ports.items()))
        unknown = tuple(ParameterFact(k, _missing(where)) for k in
                        ("model", "model_definition", "value", "W", "L", "nf", "m", "bulk", "internal_definition", "bench"))
        components.append(LimitedComponentFact(f"row:{i}", typ, terminals, unknown, where))
        statements.append(StatementFact(i, "limited_component", raws[i], where))
    circuit_type = _supplied(_string(obj["ckt_type"]), _at(origin, "/ckt_type")) if "ckt_type" in obj else _missing(origin)
    return LimitedSourceFacts("limited_json", origin, text, tuple(components), tuple(statements),
                              _root(origin), circuit_type, capabilities=_capabilities(True))


def adapt_lt_manifest(data, *, source_name="<input>", expected_sha256=None) -> SourceFacts:
    text, origin, obj = _json_input(data, source_name, expected_sha256)
    _keys(obj, ("schema", "case", "scope", "provenance", "stock_library", "components", "nets", "source_text",
                "layout_fields_included", "omitted_source_fields", "native_or_numeric_validated", "author_exact_model_identity"))
    if obj["schema"] != "n2s.source_only_coordinate_free_connectivity.v1" or obj["layout_fields_included"] is not False:
        raise SourceAdapterError("expected coordinate-free source manifest")
    if obj["native_or_numeric_validated"] is not False:
        raise SourceAdapterError("manifest must not imply native/numerical validation")
    _keys(obj["provenance"], ("repository", "commit", "source_path", "source_sha256", "official_pin_proof", "official_pin_proof_sha256"))
    for value in obj["provenance"].values():
        _string(value)  # paths remain inert metadata; never open them
    if not all(isinstance(obj[k], list) for k in ("components", "nets", "source_text", "omitted_source_fields")):
        raise SourceAdapterError("manifest arrays required")
    devices, statements, contacts, identities = [], [], {}, set()
    raws = _row_raws(text, "components")
    schemas = {"npn": ("npn", "QN", ("C", "B", "E")), "res": ("res", "R", ("A", "B")),
               "voltage": ("vsrc", "V", ("+", "-"))}
    for i, row in enumerate(obj["components"]):
        _keys(row, ("instance", "source_symbol", "source_attributes", "stock_symbol_attributes", "terminals"))
        name, symbol = _string(row["instance"]), _string(row["source_symbol"])
        if name.casefold() in identities or symbol not in schemas:
            raise SourceAdapterError("duplicate instance or unsupported source symbol")
        identities.add(name.casefold())
        kind, prefix, roles = schemas[symbol]
        where = _at(origin, f"/components/{i}")
        if not isinstance(row["source_attributes"], list):
            raise SourceAdapterError("source attribute array required")
        attrs, attrmap = [], {}
        for attr in row["source_attributes"]:
            _keys(attr, ("name", "value"))
            key, value = _string(attr["name"]), attr["value"]
            if not isinstance(value, str) or key.casefold() in attrmap:
                raise SourceAdapterError("invalid or duplicate source attribute")
            if key.casefold() not in ("instname", "value", "prefix"):
                raise SourceAdapterError("unsupported source electrical attribute")
            attrmap[key.casefold()] = value
            attrs.append(ParameterFact(key, _supplied(value, where, _value_kind(value))))
        if attrmap.get("instname") != name:
            raise SourceAdapterError("source instance attribute mismatch")
        stock = row["stock_symbol_attributes"]
        _keys(stock, ("Value", "Prefix", "Description"))
        if stock["Prefix"] != prefix or not all(isinstance(v, str) for v in stock.values()):
            raise SourceAdapterError("stock source symbol/prefix mismatch")
        if "prefix" in attrmap and attrmap["prefix"] != prefix:
            raise SourceAdapterError("unsupported source prefix override")
        if not isinstance(row["terminals"], list) or len(row["terminals"]) != len(roles):
            raise SourceAdapterError("source symbol terminal count mismatch")
        terminals = []
        for order, (term, role) in enumerate(zip(row["terminals"], roles), 1):
            _keys(term, ("order", "role", "net"))
            if type(term["order"]) is not int or term["order"] != order or term["role"] != role:
                raise SourceAdapterError("source symbol ordered roles mismatch")
            net = _string(term["net"])
            contacts[(name, order)] = net
            terminals.append(TerminalFact(order, role, net, where))
        value = attrmap.get("value")
        model = _supplied(value, where, "model_token") if symbol == "npn" and value is not None else _missing(where)
        definition = _missing(where, "author-exact model definition/version unproven", "unresolved", value) if symbol == "npn" else _missing(where, "no source model token", "not_applicable")
        params = () if symbol == "npn" or value is None else (ParameterFact("value", _supplied(value, where, _value_kind(value))),)
        devices.append(DeviceFact(name, kind, symbol, prefix, tuple(terminals), model, definition, params, where,
                                  tuple(attrs), tuple(ParameterFact(k, _supplied(v, where)) for k, v in stock.items()),
                                  unknown_fields=_absent_parameters(kind, params, where), case_policy="insensitive"))
        statements.append(StatementFact(len(statements), "manifest_component", raws[i], where))
    seen, net_names, aliases = set(), set(), []
    for net in obj["nets"]:
        _keys(net, ("name", "source_labels", "terminals"))
        name = _string(net["name"])
        if name in net_names or not isinstance(net["source_labels"], list) or not isinstance(net["terminals"], list):
            raise SourceAdapterError("invalid net partition")
        net_names.add(name)
        labels = tuple(_string(x) for x in net["source_labels"])
        if len(set(labels)) != len(labels) or not net["terminals"]:
            raise SourceAdapterError("duplicate labels or empty source net")
        if labels and name not in labels:
            raise SourceAdapterError("named source net missing its label")
        if len(labels) > 1:
            aliases.append(labels)
        for term in net["terminals"]:
            _keys(term, ("instance", "order"))
            _string(term["instance"])
            if type(term["order"]) is not int:
                raise SourceAdapterError("net contact order must be an integer")
            key = (term["instance"], term["order"])
            if key in seen or contacts.get(key) != name:
                raise SourceAdapterError("net partition disagrees with ordered component contacts")
            seen.add(key)
    if seen != set(contacts):
        raise SourceAdapterError("net partition omits source contacts")
    for i, row in enumerate(obj["source_text"]):
        _keys(row, ("kind", "text"))
        if row["kind"] not in ("directive", "comment") or not isinstance(row["text"], str):
            raise SourceAdapterError("unknown source text entry")
        statements.append(StatementFact(len(statements), row["kind"], row["text"], _at(origin, f"/source_text/{i}")))
    metadata = tuple(ParameterFact(k, _supplied(json.dumps(v, ensure_ascii=False), _at(origin, "/" + k), "json"))
                     for k, v in obj.items() if k not in ("components", "source_text"))
    return SourceFacts("lt_coordinate_free", origin, text, tuple(devices), tuple(statements), _root(origin),
                       explicit_aliases=tuple(aliases), metadata=metadata, capabilities=_capabilities(),
                       case_policy="insensitive")
