"""Literal native-text controls; no native tool, Circuit or source oracle calls."""
from dataclasses import FrozenInstanceError, asdict, dataclass, replace
import ast
import hashlib
import inspect
import json
from pathlib import Path

import pytest

from n2s import native_facts as N


ORACLE = Path(__file__).with_name("native_facts_oracle")
EXPECTED = json.loads((ORACLE / "EXPECTED_CASES_v2.json").read_text())
ORIGIN = N.NativeFormatOrigin("synthetic_fixture", "independent hand-authored literal")


def scan(text):
    return N.scan_native_text(text, syntax=N.NativeSyntax())


def fixture(name):
    return scan((ORACLE / "fixtures" / name).read_bytes())


def scope(text):
    if text == "deck":
        return N.DECK
    if text == "global":
        return N.GLOBAL
    return N.NativeScope("subcircuit", text.split(":", 1)[1])


def entry(row):
    return N.NameEntry(N.NameKey(row["kind"], scope(row["scope"]), row["identity"]),
                       row["emitted"], row.get("invocation"))


def independent_names():
    rows = [entry(r) for r in EXPECTED["lexical_entries"]]
    rows.extend(N.NameEntry(N.NameKey(k, scope(s), name), emitted)
                for k, s, name, emitted in EXPECTED["scoped_inventory_supplement"])
    return N.LexicalNameMap(tuple(rows))


def fmt(name, form, *, local=N.DECK, emitted=None, model=None, value=None, area=False):
    invocation = form[0]
    counts = {"M4": 4, "Q3": 3, "Q4": 4, "D2": 2, "R2": 2, "C2": 2, "L2": 2,
              "V2": 2, "I2": 2, "X": 4}
    roles = {"M4": ("d", "g", "s", "b"), "Q3": ("c", "b", "e"),
             "Q4": ("c", "b", "e", "substrate"), "X": ("d", "g", "s", "b")}
    pin_roles = roles.get(form, ("p", "n"))
    pins = tuple(N.NativePinSlot(r, i + 1) for i, r in enumerate(pin_roles))
    n = counts[form]
    if model is None and form in ("M4", "D2", "Q3", "Q4", "X"):
        model = n + 1
    cursor = max([n, model or 0, value if isinstance(value, int) else 0]) + 1
    if form in ("V2", "I2"):
        value, cursor = N.NativeTail(3), None
    return N.NativeCardFormat(local, emitted or N.encode_name(N.NameKey("instance", local, name),
                                                             invocation=invocation),
                              invocation, form, pins, ORIGIN, model, value,
                              (N.NativeFieldSlot("area", cursor, True),) if area else (), cursor)


def positive_setup(qform="Q3"):
    entries, formats = [], []
    for name, invocation, emitted in EXPECTED["positive_decoder_fixture"]["instance_entries"]:
        entries.append(N.NameEntry(N.NameKey("instance", N.DECK, name), emitted, invocation))
        if invocation == "M":
            descriptor = fmt(name, "M4", emitted=emitted)
        elif invocation == "Q":
            descriptor = fmt(name, qform if name == "Qamb" else "Q3", emitted=emitted, area=True)
        elif name == "Rvalue":
            descriptor = fmt(name, "R2", emitted=emitted, value=3)
        elif name == "Rmodel":
            descriptor = fmt(name, "R2", emitted=emitted, model=3)
        elif name == "Rtwo":
            descriptor = fmt(name, "R2", emitted=emitted, model=3, value=4)
        else:
            descriptor = fmt(name, "V2" if invocation == "V" else "X", emitted=emitted)
        formats.append(descriptor)
    return N.LexicalNameMap(tuple(entries)), tuple(formats)


def decode_positive(qform="Q3"):
    names, formats = positive_setup(qform)
    return N.decode_native_deck(fixture("presence_encoded.spice"), names, formats=formats)


def by_identity(facts):
    return {c.identity.identity.identity: c for c in facts.cards if c.identity.identity}


def codes(facts):
    return {i.code for i in facts.issues}


def test_import_is_from_requested_staging_root():
    import os
    root = Path(os.environ.get("N2S_REPO", Path(__file__).resolve().parents[2]))
    assert Path(N.__file__).resolve() == root / "src/n2s/native_facts.py"


def test_independent_files_match_both_frozen_receipts():
    for receipt, key in (("PRE_IMPLEMENTATION_FREEZE.json", "frozen_files"),
                         ("PRE_IMPLEMENTATION_FREEZE_v2.json", "files")):
        data = json.loads((ORACLE / receipt).read_text())
        for original, expected in data[key].items():
            p = ORACLE / ("fixtures/" + Path(original).name if "/fixtures/" in original else Path(original).name)
            assert p.is_file()
            assert hashlib.sha256(p.read_bytes()).hexdigest() == expected


@pytest.mark.parametrize("row", EXPECTED["lexical_entries"])
def test_literal_encoding_and_inverse(row):
    e = entry(row)
    assert N.encode_name(e.key, invocation=e.invocation) == row["emitted"]
    nm = N.LexicalNameMap((e,))
    if e.key.kind == "scope":
        got = nm.decode_scope(e.emitted.upper())
    elif e.key.kind == "instance":
        got = nm.decode_instance(e.emitted.lower(), scope=e.key.scope)
    else:
        globals_ = N.ObservedNativeGlobals((N.RawGlobal(e.emitted, 0),)) if e.key.scope == N.GLOBAL else N.ObservedNativeGlobals()
        got = nm.decode_node(e.emitted.upper(), scope=N.DECK if e.key.scope == N.GLOBAL else e.key.scope,
                             observed_globals=globals_, ground_semantics=())
    assert got.identity == e.key


def test_map_roundtrip_and_immutable_nested_records():
    nm = independent_names()
    assert N.LexicalNameMap.from_dict(nm.to_dict()) == nm
    with pytest.raises(FrozenInstanceError):
        nm.entries = ()
    with pytest.raises(FrozenInstanceError):
        nm.entries[0].key.identity = "changed"
    with pytest.raises(TypeError):
        N.LexicalNameMap(list(nm.entries))


def test_duplicate_import_identity_rejected_before_dict():
    row = asdict(independent_names().entries[0])
    with pytest.raises(N.NativeContractError, match="map_duplicate_identity"):
        N.LexicalNameMap.from_dict({"entries": [row, row]})


@pytest.mark.parametrize("kind", ["observed_component", "electrical_label"])
def test_real_node_namespace_collision_precedes_noncanonical(kind):
    a = N.NameEntry(N.NameKey("electrical_label", N.DECK, "a"), "n2sl_d_n61")
    b = N.NameEntry(N.NameKey(kind, N.DECK, "b"), "N2SL_D_N61")
    with pytest.raises(N.NativeContractError, match="map_emitted_collision"):
        N.LexicalNameMap((a, b))


def test_global_local_collision():
    a = N.NameEntry(N.NameKey("electrical_label", N.GLOBAL, "VDD"), "n2sl_g_n564444")
    b = N.NameEntry(N.NameKey("observed_component", N.DECK, "a"), "N2SL_G_N564444")
    with pytest.raises(N.NativeContractError, match="map_global_shadow_collision"):
        N.LexicalNameMap((a, b))


def test_instance_and_node_are_separate_namespaces():
    a = N.NameEntry(N.NameKey("instance", N.DECK, "a"), "Mn2si_d_n61", "M")
    b = N.NameEntry(N.NameKey("electrical_label", N.DECK, "b"), "Mn2si_d_n61")
    with pytest.raises(N.NativeContractError) as exc:
        N.LexicalNameMap((a, b))
    assert exc.value.code == "map_noncanonical_emission"


@pytest.mark.parametrize("key", [N.NameKey("observed_component", N.GLOBAL, "a"),
                                  N.NameKey("scope", N.NativeScope("subcircuit", "x"), "a")])
def test_invalid_scope_kind(key):
    with pytest.raises(N.NativeContractError, match="map_invalid_scope_kind"):
        N.encode_name(key)


def test_unknown_encoded_or_auto_net_never_recovers_name():
    nm = independent_names()
    for token in ("n2sl_d_n46616b65", "net23"):
        obs = nm.decode_node(token, scope=N.DECK, observed_globals=N.ObservedNativeGlobals(), ground_semantics=())
        assert obs.identity is None
        assert obs.raw_token == token and obs.native_namespace == "node_local"


def test_prefix_is_not_stripped():
    nm = independent_names()
    obs = nm.decode_instance("Mn2si_d_n5531", scope=N.DECK)
    assert obs.identity is None
    assert obs.issues[0].code == "native_invocation_mismatch"


def test_raw_ledger_continuation_spans_controls_and_directives():
    raw = fixture("raw_presence.spice")
    assert b"".join(s.raw.encode() for s in raw.statements) == raw.raw_bytes
    stmt = next(s for s in raw.statements if s.tokens and s.tokens[0].raw == "Mraw")
    expected = EXPECTED["raw_presence"]["Mraw"]
    assert stmt.physical_lines == tuple(expected["physical_lines"])
    assert [t.raw for t in stmt.tokens] == expected["raw_tokens"]
    for name, idx in (("W_token", 6), ("L_token", 7), ("m_token", 8)):
        assert list(asdict(stmt.tokens[idx].span).values()) == expected["spans"][name]
    control = next(s for s in raw.statements if s.raw.startswith("Mnot_a_device"))
    assert control.kind == "control_data"
    assert any(s.raw.strip() == '.include "DO_NOT_OPEN.lib"' for s in raw.statements)
    assert raw.declarations[0].formals_raw == ("In", "Out", "UNUSED")


@pytest.mark.parametrize("text, code", [
    ('M1 d g s b mod W="broken\n', "native_unterminated_token"),
    (".subckt A n\n.ends B\n", "native_scope_end_mismatch"),
    (".subckt A p\n.subckt B q\n.ends B\n.ends A\n", "native_nested_definition"),
    ("+ W=1\n", "native_orphan_continuation"),
    (".mystery a\n", "native_statement_unsupported"),
    (".control\nrun\n", "native_unclosed_control"),
])
def test_scanner_retains_malformed_input(text, code):
    raw = scan(text)
    assert raw.raw_text == text and raw.raw_bytes == text.encode()
    assert code in codes(raw)


def test_invalid_utf8_retains_every_byte_without_replacement():
    data = bytes.fromhex("4d31206120ff0a")
    raw = scan(data)
    assert raw.raw_bytes == data and raw.raw_text is None and raw.statements == ()
    assert raw.issues[0].code == "native_invalid_utf8"


def test_crlf_is_preserved():
    raw = scan("R1 a b 1k\r\n")
    assert raw.raw_bytes == b"R1 a b 1k\r\n"
    assert raw.statements[0].raw.endswith("\r\n")


@pytest.mark.parametrize("name", ["Mbare", "Mraw", "Mzero", "Rvalue", "Rmodel", "Rtwo", "Vstim", "Xphys"])
def test_independent_literal_presence(name):
    c = by_identity(decode_positive())[name]
    expected = EXPECTED["raw_presence"][name]
    if "nodes_raw" in expected:
        assert c.nodes_raw == tuple(expected["nodes_raw"])
    if "model_raw" in expected:
        assert c.model_raw == expected["model_raw"]
    if "master_raw" in expected:
        assert c.model_raw == expected["master_raw"]
    if "value_raw" in expected:
        assert c.value_raw == expected["value_raw"]
    if "stimulus_raw" in expected:
        assert c.value_raw == expected["stimulus_raw"]
    if "parameters" in expected:
        assert [[p.raw_name, p.value_raw] for p in c.parameters] == expected["parameters"]
    if name == "Mbare":
        assert c.parameters == ()
    if name == "Xphys":
        assert c.invocation_raw == "X"


def test_explicit_empty_value_retained_with_issue():
    facts = decode_positive()
    p = by_identity(facts)["Mempty"].parameters[0]
    assert (p.raw_name, p.value_raw) == ("w", "")
    assert "native_empty_parameter_value" in codes(facts)


@pytest.mark.parametrize("qform, nodes, model, area", [
    ("Q3", ("C", "B", "E"), "pnp", "2"),
    ("Q4", ("C", "B", "E", "pnp"), "2", None),
])
def test_q_ambiguity_resolved_only_by_explicit_format(qform, nodes, model, area):
    c = by_identity(decode_positive(qform))["Qamb"]
    assert c.nodes_raw == nodes and c.model_raw == model
    positional = [p for p in c.parameters if p.origin_kind == "positional"]
    assert [p.value_raw for p in positional] == ([] if area is None else [area])
    assert all(p.raw_name is None and p.semantic_name == "area" for p in positional)


def test_optional_area_keeps_first_key_and_duplicate_area():
    facts = decode_positive()
    cards = by_identity(facts)
    assert [(p.raw_name, p.value_raw) for p in cards["Qkey"].parameters] == [("m", "2")]
    assert [(p.raw_name, p.semantic_name, p.value_raw) for p in cards["Qboth"].parameters] == [
        (None, "area", "2"), ("area", "area", "3")]
    assert "native_duplicate_parameter" in codes(facts)


@pytest.mark.parametrize("form, value", [("R2", "{x==1 ? 2 : 3}"), ("Q3", "'x==1 ? 2 : 3'")])
def test_positional_expression_equals_is_not_a_key(form, value):
    d = fmt("DUT", form, value=3 if form == "R2" else None, area=form == "Q3")
    key = N.NameKey("instance", N.DECK, "DUT")
    names = N.LexicalNameMap((N.NameEntry(key, d.emitted_instance, form[0]),))
    tail = f"a b {value}" if form == "R2" else f"c b e mod {value} m=2"
    result = N.decode_native_deck(scan(d.emitted_instance + " " + tail + "\n"), names, formats=(d,))
    assert result.supported
    if form == "R2":
        assert result.cards[0].value_raw == value
    else:
        assert result.cards[0].parameters[0].raw_name is None
        assert result.cards[0].parameters[0].value_raw == value


def test_parameter_case_duplicates_preserve_both_tokens():
    d = fmt("R1", "R2", value=3)
    names = N.LexicalNameMap((N.NameEntry(N.NameKey("instance", N.DECK, "R1"), d.emitted_instance, "R"),))
    result = N.decode_native_deck(scan(d.emitted_instance + " a b 1k W=1 w=2\n"), names, formats=(d,))
    assert [p.raw_name for p in result.cards[0].parameters] == ["W", "w"]
    assert "native_duplicate_parameter" in codes(result)


@pytest.mark.parametrize("source, expected", [
    ("Rn2si_d_n5231 a b 1k ; comment\n+ m=2\n", [("m", "2")]),
    ("Rn2si_d_n5231 a b 1k; comment\n+ m=2\n", [("m", "2")]),
    ("Rn2si_d_n5231 a b 1k ; first\n+ m=2 ; second\n+ W=3\n", [("m", "2"), ("W", "3")]),
    ("Rn2si_d_n5231 a b 1k\n+ ; comment-only continuation\n+ m=2\n", [("m", "2")]),
    ("Rn2si_d_n5231 a b 1k ; bogus W=9 { ' (\n+ m=2\n", [("m", "2")]),
    ("Rn2si_d_n5231 a b 1k ; comment\r\n+ m=2\r\n", [("m", "2")]),
])
def test_physical_inline_comments_preserve_following_continuation_fields(source, expected):
    d = fmt("R1", "R2", emitted="Rn2si_d_n5231", value=3)
    names = N.LexicalNameMap((N.NameEntry(N.NameKey("instance", N.DECK, "R1"), "Rn2si_d_n5231", "R"),))
    raw = scan(source)
    result = N.decode_native_deck(raw, names, formats=(d,))
    assert result.supported
    assert raw.raw_bytes == source.encode() and raw.statements[0].raw == source
    assert [(p.raw_name, p.value_raw) for p in result.cards[0].parameters] == expected
    assert result.cards[0].parameters[-1].token_span.start_line == source.count("\n")


@pytest.mark.parametrize("value", ['"x; y"', "'x; y'", "{x; y}"])
def test_quoted_and_braced_semicolons_remain_raw(value):
    source = f"Rn2si_d_n5231 a b {value} ; comment\n+ m={{a;b}}\n"
    d = fmt("R1", "R2", emitted="Rn2si_d_n5231", value=3)
    names = N.LexicalNameMap((N.NameEntry(N.NameKey("instance", N.DECK, "R1"), "Rn2si_d_n5231", "R"),))
    result = N.decode_native_deck(scan(source), names, formats=(d,))
    assert result.supported
    assert result.cards[0].value_raw == value
    assert [(p.raw_name, p.value_raw) for p in result.cards[0].parameters] == [("m", "{a;b}")]


@pytest.mark.parametrize("value", ["FUNC(x; y)", "(a;b)"])
def test_bare_parenthesized_semicolon_is_retained_as_unsupported_ambiguity(value):
    source = f"Rn2si_d_n5231 a b 1k m={value}\n"
    d = fmt("R1", "R2", emitted="Rn2si_d_n5231", value=3)
    names = N.LexicalNameMap((N.NameEntry(N.NameKey("instance", N.DECK, "R1"), "Rn2si_d_n5231", "R"),))
    result = N.decode_native_deck(scan(source), names, formats=(d,))
    assert not result.supported
    assert "native_ambiguous_parenthesized_semicolon" in codes(result)
    assert result.cards[0].parameters[0].value_raw == value
    assert result.raw.raw_text == source


def test_interposed_full_comment_is_explicitly_unsupported_not_silent_loss():
    source = "Rn2si_d_n5231 a b 1k\n* intervening comment\n+ m=2\n"
    d = fmt("R1", "R2", emitted="Rn2si_d_n5231", value=3)
    names = N.LexicalNameMap((N.NameEntry(N.NameKey("instance", N.DECK, "R1"), "Rn2si_d_n5231", "R"),))
    result = N.decode_native_deck(scan(source), names, formats=(d,))
    assert not result.supported and "native_orphan_continuation" in codes(result)
    assert result.raw.raw_text == source


def test_missing_descriptor_retains_raw_and_never_guesses_q():
    names, formats = positive_setup()
    raw = fixture("presence_encoded.spice")
    facts = N.decode_native_deck(raw, names, formats=tuple(f for f in formats if "51616d62" not in f.emitted_instance))
    assert "native_format_unavailable" in codes(facts)
    assert "Qamb" not in by_identity(facts)
    assert facts.raw == raw


def test_descriptor_duplicate_overlap_and_missing_card():
    descriptor = fmt("M1", "M4")
    with pytest.raises(N.NativeContractError, match="native_duplicate_format"):
        N.decode_native_deck(scan(""), N.LexicalNameMap(), formats=(descriptor, descriptor))
    with pytest.raises(N.NativeContractError, match="native_overlapping_slots"):
        fmt("R1", "R2", model=3, value=3)
    facts = N.decode_native_deck(scan(""), N.LexicalNameMap(), formats=(descriptor,))
    assert "format_without_native_card" in codes(facts)


def test_missing_model_and_unclaimed_token_are_not_filled():
    descriptor = fmt("M1", "M4")
    nm = N.LexicalNameMap((N.NameEntry(N.NameKey("instance", N.DECK, "M1"), descriptor.emitted_instance, "M"),))
    missing = N.decode_native_deck(scan(descriptor.emitted_instance + " d g s b\n"), nm, formats=(descriptor,))
    assert missing.cards[0].model_raw is None and "native_missing_field" in codes(missing)
    extra = N.decode_native_deck(scan(descriptor.emitted_instance + " d g s b mod extra\n"), nm, formats=(descriptor,))
    assert "native_unclaimed_positional_token" in codes(extra)


def scoped_formats():
    return tuple(fmt("M1", "M4", local=N.NativeScope("subcircuit", name)) for name in ("Amp", "amp")) + (
        N.NativeCardFormat(N.DECK, "Xn2si_d_n5531", "X", "X",
                           (N.NativePinSlot("A", 1), N.NativePinSlot("B", 2)), ORIGIN,
                           model_slot=3, keyed_parameters_start=4),)


def test_real_scope_decode_precedes_descriptor_and_global_resolution():
    result = N.decode_native_deck(fixture("scoped_encoded.spice"), independent_names(), formats=scoped_formats())
    mos = [c for c in result.cards if c.invocation_raw == "M"]
    assert [c.scope.identity for c in mos] == ["Amp", "amp"]
    assert all(c.pins[2].observation.identity.identity == "VDD" for c in mos)
    assert all(c.pins[2].observation.native_namespace == "node_global" for c in mos)
    assert mos[0].pins[3].observation.native_key == mos[1].pins[3].observation.native_key == "0"
    assert "unexplained_native_ground" in codes(result)


def test_map_cannot_replace_deleted_global_declaration():
    formats = scoped_formats()[:2]
    result = N.decode_native_deck(fixture("global_without_declaration.spice"), independent_names(), formats=formats)
    assert "native_global_declaration_missing" in codes(result)
    nodes = [c.pins[2].observation for c in result.cards]
    assert all(n.identity is None and n.native_namespace == "node_local" for n in nodes)
    assert nodes[0].native_scope != nodes[1].native_scope


def test_unknown_scope_never_decoded_by_hex_appearance():
    result = N.decode_native_deck(fixture("unknown_scope.spice"), independent_names(), formats=())
    assert "native_scope_unmapped" in codes(result)
    assert result.interfaces[0].scope is None and result.cards == ()
    assert result.raw.declarations[0].name_raw == "n2ss_n46616b65"


def test_transport_headers_do_not_create_scope_or_drop_empty_interface():
    raw = fixture("comment_transport.spice")
    assert len([d for d in raw.declarations if d.kind == "ordinary"]) == 2
    assert raw.declarations[0].kind == "xschem_transport"
    d = {s.tokens[0].raw: s for s in raw.statements if s.kind == "device"}
    assert d["Rdeck"].scope is None and d["Rdeck2"].scope is None
    assert d["Rinside"].scope.emitted_name_raw == "n2ss_n416d70"
    assert raw.declarations[-1].name_raw == "Empty" and raw.declarations[-1].formals_raw == ()


def test_duplicate_scope_and_local_instance_case_are_reported():
    raw = fixture("raw_scope_collisions.spice")
    assert {"native_duplicate_definition", "native_duplicate_instance"} <= codes(raw)
    assert sum(i.code == "native_duplicate_instance" for i in raw.issues) == 1


@pytest.mark.parametrize("kind", [None, "ground_glyph", "electrical_label"])
def test_intrinsic_zero_partition_independent_of_saved_evidence(kind):
    entries, formats = [], []
    for name, emitted in EXPECTED["intrinsic_zero"]["scope_map"]:
        local = N.NativeScope("subcircuit", name)
        entries.append(N.NameEntry(N.NameKey("scope", N.DECK, name), emitted))
        f = fmt("R1", "R2", local=local, value=3)
        entries.append(N.NameEntry(N.NameKey("instance", local, "R1"), f.emitted_instance, "R"))
        formats.append(f)
    evidence = () if kind is None else (N.GroundFormatEvidence(ORIGIN, kind, "0" if kind == "electrical_label" else None),)
    result = N.decode_native_deck(fixture("intrinsic_zero.spice"), N.LexicalNameMap(tuple(entries)),
                                 formats=tuple(formats), format_semantics=evidence)
    nodes = [c.pins[1].observation for c in result.cards]
    assert [(n.native_namespace, n.native_scope, n.native_key) for n in nodes] == [
        ("intrinsic_ground", None, "0"), ("intrinsic_ground", None, "0")]
    assert all(n.identity is None for n in nodes)
    assert ("unexplained_native_ground" in codes(result)) == (kind is None)
    assert result.supported == (kind is not None)


def test_comments_controls_and_format_provenance_do_not_supply_globals():
    raw = scan("*.global supply\n.control\necho .global supply\n.endc\n")
    evidence = N.NativeGlobalFormatEvidence("supply", ORIGIN)
    result = N.decode_native_deck(raw, N.LexicalNameMap(), formats=(), format_semantics=(evidence,))
    assert result.globals == () and "native_global_declaration_missing" in codes(result)


def test_explicit_global_without_map_still_global():
    result = N.decode_native_deck(scan(".global supply\n"), N.LexicalNameMap(), formats=())
    assert result.globals[0].native_namespace == "node_global" and result.globals[0].identity is None


def test_ground_map_entry_alone_does_not_supply_saved_format_proof():
    evidence = N.GroundFormatEvidence(ORIGIN, "ground_glyph")
    nm = N.LexicalNameMap((), N.GroundEntry(evidence))
    node = nm.decode_node("0", scope=N.DECK, observed_globals=N.ObservedNativeGlobals(), ground_semantics=())
    assert (node.native_namespace, node.native_key) == ("intrinsic_ground", "0")
    assert node.status == "unexplained" and node.issues[0].code == "unexplained_native_ground"


def test_no_production_source_circuit_or_native_dependencies():
    tree = ast.parse(Path(N.__file__).read_text())
    imports = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    imports += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    assert set(imports) <= {"__future__", "dataclasses", "functools", "re", "types", "typing"}
    for function in (N.scan_native_text, N.decode_native_deck):
        assert not ({"source", "circuit", "pins", "incidence", "sidecar", "registry"} & set(inspect.signature(function).parameters))


def test_changing_external_expected_incidence_cannot_change_observation():
    raw = fixture("presence_encoded.spice")
    names, formats = positive_setup()
    before = N.decode_native_deck(raw, names, formats=formats)
    unrelated_sidecar = {"pins": {"Mbare": {"d": "invented"}}}
    unrelated_sidecar["pins"]["Mbare"]["d"] = "other"
    assert N.decode_native_deck(raw, names, formats=formats) == before
    with pytest.raises(TypeError):
        N.decode_native_deck(raw, names, formats=formats, sidecar=unrelated_sidecar)


@pytest.mark.parametrize("token", ['"a b"', "{a+b}", "(a+b)", "a,b", "a[0]", "µ"])
def test_unsupported_node_scalar_keeps_raw_and_fails_closed(token):
    d = fmt("R1", "R2", emitted="Rn2si_d_n5231", value=3)
    names = N.LexicalNameMap((N.NameEntry(N.NameKey("instance", N.DECK, "R1"), "Rn2si_d_n5231", "R"),))
    source = f"Rn2si_d_n5231 {token} b 1k\n"
    result = N.decode_native_deck(scan(source), names, formats=(d,))
    assert not result.supported and "native_node_scalar_unsupported" in codes(result)
    assert result.cards[0].nodes_raw[0] == token
    assert result.cards[0].pins[0].observation.identity is None
    assert result.raw.raw_text == source


@pytest.mark.parametrize("token", ["net23", "a/b", "n:3", "net#1", "VDD!", "n-2", "n_3"])
def test_bounded_native_node_scalars_remain_unmapped_without_source_guess(token):
    observed = N.LexicalNameMap().decode_node(token, scope=N.DECK,
        observed_globals=N.ObservedNativeGlobals(), ground_semantics=())
    assert observed.raw_token == token and observed.identity is None and observed.issues == ()


@pytest.mark.parametrize("path", [(), ("entries", 0), ("entries", 0, "key"),
    ("entries", 0, "key", "scope"), ("ground",), ("ground", "evidence"),
    ("ground", "evidence", "origin")])
def test_unknown_fields_rejected_at_every_nested_map_boundary(path):
    ground = N.GroundEntry(N.GroundFormatEvidence(ORIGIN, "ground_glyph"))
    data = N.LexicalNameMap(independent_names().entries, ground).to_dict()
    target = data
    for key in path:
        target = target[key]
    target["expected_incidence"] = ["forbidden"]
    with pytest.raises(N.NativeContractError, match="map_unknown_field"):
        N.LexicalNameMap.from_dict(data)


def test_nested_ground_map_roundtrip_keeps_typed_provenance():
    ground = N.GroundEntry(N.GroundFormatEvidence(ORIGIN, "electrical_label", "0"))
    names = N.LexicalNameMap(independent_names().entries, ground)
    assert N.LexicalNameMap.from_dict(names.to_dict()) == names


@dataclass
class MutableLocator:
    text: str


@dataclass(frozen=True)
class FrozenUntypedLocator:
    text: str


@pytest.mark.parametrize("locator", [MutableLocator("before"), FrozenUntypedLocator("before"), ["before"], 7])
def test_provenance_rejects_mutable_or_untyped_locator(locator):
    with pytest.raises(TypeError):
        N.NativeFormatOrigin("synthetic_fixture", locator)


@pytest.mark.parametrize("make", [
    lambda: N.GroundFormatEvidence("untyped provenance", "ground_glyph"),
    lambda: N.NativeGlobalFormatEvidence("VDD", "untyped provenance"),
    lambda: N.GroundEntry("untyped evidence"),
    lambda: N.NameEntry("untyped key", "Rn2si_d_n61", "R"),
    lambda: N.RawSpan(True, 0, 1, 1),
    lambda: N.NativeParameter(None, "area", "1", "positional", "untyped span"),
])
def test_native_record_fields_require_their_immutable_types(make):
    with pytest.raises(TypeError):
        make()


def termination_setup():
    descriptor = fmt("a", "R2", value=3)
    names = N.LexicalNameMap((N.NameEntry(N.NameKey("instance", N.DECK, "a"),
                                        "Rn2si_d_n61", "R"),))
    return names, descriptor


@pytest.mark.parametrize("ending", [".end\n", ".END\r\n", "  .EnD ; trailer\n"])
def test_deck_end_keeps_preceding_card_and_blocks_later_duplicate(ending):
    names, descriptor = termination_setup()
    source = "Rn2si_d_n61 a b 1k\n" + ending + "Rn2si_d_n61 c d 2k\n"
    result = N.decode_native_deck(scan(source), names, formats=(descriptor,))
    assert [c.nodes_raw for c in result.cards] == [("a", "b")]
    assert [c.value_raw for c in result.cards] == ["1k"]
    assert "native_statement_after_end" in codes(result) and not result.supported
    assert "native_duplicate_instance" not in codes(result)
    assert result.raw.statements[-1].kind == "inactive_after_end"
    assert result.raw.raw_bytes == source.encode() and "".join(s.raw for s in result.raw.statements) == source


def test_post_end_card_never_becomes_active_even_with_exact_descriptor():
    names, descriptor = termination_setup()
    result = N.decode_native_deck(scan(".end\nRn2si_d_n61 a b 1k\n"), names, formats=(descriptor,))
    assert result.cards == () and not result.supported
    assert {"native_statement_after_end", "format_without_native_card"} <= codes(result)
    assert [t.raw for t in result.raw.statements[1].tokens] == ["Rn2si_d_n61", "a", "b", "1k"]


def test_post_end_global_cannot_retroactively_union_active_nodes():
    names, descriptor = termination_setup()
    global_entry = N.NameEntry(N.NameKey("electrical_label", N.GLOBAL, "VDD"), "n2sl_g_n564444")
    names = N.LexicalNameMap(names.entries + (global_entry,))
    source = "Rn2si_d_n61 a n2sl_g_n564444 1k\n.end\n.global n2sl_g_n564444\n"
    result = N.decode_native_deck(scan(source), names, formats=(descriptor,))
    observed = result.cards[0].pins[1].observation
    assert (observed.native_namespace, observed.native_scope, observed.identity) == ("node_local", N.DECK, None)
    assert result.globals == () and result.raw.globals.declarations == ()
    assert {"native_statement_after_end", "native_global_declaration_missing"} <= codes(result)
    assert not result.supported


def test_active_global_before_end_stays_global_while_trailing_declaration_is_inert():
    names, descriptor = termination_setup()
    source = ".global supply\nRn2si_d_n61 supply other 1k\n.end\n.global other\n"
    result = N.decode_native_deck(scan(source), names, formats=(descriptor,))
    assert [p.observation.native_namespace for p in result.cards[0].pins] == ["node_global", "node_local"]
    assert [g.raw_token for g in result.globals] == ["supply"]
    assert not result.raw.globals.contains("other")


@pytest.mark.parametrize("trailer", [
    ".global supply\n", ".subckt n2ss_n55 a b\n.ends n2ss_n55\n",
    ".control\n.global supply\n.endc\n", ".end\n", ".include missing.spice\n"])
def test_meaningful_trailer_retained_but_never_adds_active_scope_globals_or_control(trailer):
    source = ".end\r\n" + trailer
    result = N.decode_native_deck(scan(source), N.LexicalNameMap(), formats=())
    assert result.cards == result.interfaces == result.globals == ()
    assert result.raw.declarations == result.raw.globals.declarations == ()
    assert result.raw.raw_bytes == source.encode()
    assert all(s.kind == "inactive_after_end" for s in result.raw.statements[1:])
    assert sum(i.code == "native_statement_after_end" for i in result.issues) == len(trailer.splitlines())
    assert "native_unclosed_control" not in codes(result) and not result.supported


@pytest.mark.parametrize("trailer", ["", "\n \r\n", "* comment\n; comment\n",
    "**.subckt saved a b\n**.ends saved\n"])
def test_deck_end_allows_only_blank_and_comment_trailer(trailer):
    source = ".end\n" + trailer
    result = N.decode_native_deck(scan(source), N.LexicalNameMap(), formats=())
    assert result.supported and result.interfaces == () and result.raw.declarations == ()
    assert result.raw.raw_text == source
    assert all(s.kind in ("blank", "comment") for s in result.raw.statements[1:])


@pytest.mark.parametrize("prefix", [".control\n.end\n.endc\n",
    ".control\n.control\n.end\n.endc\n"])
def test_end_in_opaque_control_does_not_terminate_active_deck(prefix):
    names, descriptor = termination_setup()
    source = prefix + "Rn2si_d_n61 a b 1k\n.end\n"
    result = N.decode_native_deck(scan(source), names, formats=(descriptor,))
    assert result.supported and len(result.cards) == 1
    assert all(s.kind == "control_data" for s in result.raw.statements[1:-3])


def test_end_in_unclosed_control_does_not_fabricate_control_exit():
    raw = scan(".control\n.end\n.global supply\n")
    assert raw.globals.declarations == () and "native_unclosed_control" in codes(raw)
    assert [s.kind for s in raw.statements] == ["control_start", "control_data", "control_data"]


def test_inactive_ends_cannot_repair_scope_unclosed_at_deck_end():
    raw = scan(".subckt n2ss_n55 a b\n.end\n.ends n2ss_n55\n")
    assert {"native_unclosed_subcircuit", "native_statement_after_end"} <= codes(raw)
    assert len(raw.declarations) == 1 and raw.statements[-1].kind == "inactive_after_end"


@pytest.mark.parametrize("ending", [".end unexpected\n", ".end\n+ unexpected\n"])
def test_malformed_end_still_terminates_without_hiding_extra_tokens(ending):
    names, descriptor = termination_setup()
    source = ending + "Rn2si_d_n61 a b 1k\n"
    result = N.decode_native_deck(scan(source), names, formats=(descriptor,))
    assert {"native_invalid_end", "native_statement_after_end"} <= codes(result)
    assert result.cards == () and result.raw.raw_text == source


def test_unknown_directive_and_commented_end_do_not_terminate_deck():
    names, descriptor = termination_setup()
    source = "*.end\n.endx\nRn2si_d_n61 a b 1k\n.end\n"
    result = N.decode_native_deck(scan(source), names, formats=(descriptor,))
    assert len(result.cards) == 1 and "native_statement_unsupported" in codes(result)
    assert "native_statement_after_end" not in codes(result)
