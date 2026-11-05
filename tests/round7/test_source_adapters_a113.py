"""A113 adapter controls plus hash-checked local admitted-input smoke checks.

These are executor tests, not the independent source oracle.  External source
bytes are not redistributed in Git.  The reviewer owns complete golden facts.
"""
import hashlib
import json
import os
from pathlib import Path

import pytest

from n2s.source_adapters import (
    SourceAdapterError, TerminalSchema, adapt_limited_json, adapt_lt_manifest,
    adapt_spectre_fragment, adapt_spice_source,
)
from n2s.source_contract import LimitedSourceFacts, Origin, SourceFacts


SCHEMA_ORIGIN = Origin("pinned-schema-control", "0" * 64)


def schema(master="sky130_fd_pr__nfet_01v8", kind="nmos", roles=("D", "G", "S", "B")):
    return TerminalSchema(master, kind, roles, SCHEMA_ORIGIN)


def test_spectre_retains_fourth_terminal_absence_and_literal_rails():
    source = "Q0 (net23 VIN1 net22 0) npn\nQ3 (IB1 IB1 VSS 0) npn\n"
    result = adapt_spectre_fragment(source)
    assert [(t.role, t.net) for t in result.devices[1].terminals] == [
        ("C", "IB1"), ("B", "IB1"), ("E", "VSS"), ("S", "0")]
    assert result.devices[0].model.raw == "npn"
    assert result.devices[0].model_definition.state == "unresolved"
    assert result.devices[0].parameter("area").state == "unspecified"
    assert result.to_dict()["devices"][0]["unknown_fields"][0]["value"]["state"] == "unspecified"
    assert result.explicit_aliases == ()
    assert result.root_interface.state == "not_declared"
    assert result.raw_source == source


def test_spectre_does_not_accept_implicit_bulk():
    with pytest.raises(SourceAdapterError, match="inferred a terminal"):
        adapt_spectre_fragment("M0 (d g s) nmos3\n")


def test_spectre_parameter_case_is_semantic_and_lookup_is_explicit():
    facts = adapt_spectre_fragment("M1 (d g s b) nmos4 foo=1 Foo=2 W=3 w=4\n")
    device = facts.devices[0]
    assert facts.case_policy == device.case_policy == "sensitive"
    assert [(p.name, p.value.raw) for p in device.parameters] == [("foo", "1"), ("Foo", "2"), ("W", "3"), ("w", "4")]
    assert device.parameter("foo").raw == "1"
    assert device.parameter("Foo").raw == "2"
    assert device.parameter("fOo").state == "unspecified"
    assert device.parameter("W").raw == "3"
    assert device.parameter("w").raw == "4"


def test_spectre_absence_does_not_alias_parameter_case():
    device = adapt_spectre_fragment("M1 (d g s b) nmos4 NF=2\n").devices[0]
    assert device.parameter("NF").raw == "2"
    assert device.parameter("nf").state == "unspecified"
    assert [(p.name, p.value.raw) for p in device.parameters] == [("NF", "2")]


def test_spectre_source_identity_preserves_case_without_definition_guessing():
    facts = adapt_spectre_fragment("Q1 (c b e 0) npn\nq1 (C B E 0) pnp\n")
    assert [(d.identity, d.model.raw) for d in facts.devices] == [("Q1", "npn"), ("q1", "pnp")]
    assert [t.net for t in facts.devices[0].terminals] == ["c", "b", "e", "0"]
    assert [t.net for t in facts.devices[1].terminals] == ["C", "B", "E", "0"]


@pytest.mark.parametrize("source", ["X1 (a b c) Mystery\n", "X1 (a b c) mystery\n", "model Foo nmos\n", "subckt Foo a b\n", ".model Foo nmos\nM1 (d g s b) FOO\n", ".model Foo nmos\n.model foo pmos\n", ".subckt Foo A a\n.ends Foo\n", ".param foo=1\nM1 (d g s b) nmos4\n", "Q1 (c b e 0) NPN\n"])
def test_undefined_master_and_unsupported_native_spectre_declarations_fail(source):
    with pytest.raises(SourceAdapterError):
        adapt_spectre_fragment(source)


@pytest.mark.parametrize("source", [".subckt c A a\n.ends c\n", ".model Foo nmos\n.model foo pmos\n", ".subckt Foo a b\n.ends Foo\n.subckt foo c d\n.ends foo\n"])
def test_spice_case_insensitive_duplicate_identifiers_fail(source):
    with pytest.raises(SourceAdapterError, match="duplicate"):
        adapt_spice_source(source)


def test_spice_lookup_and_ends_follow_recorded_insensitive_policy():
    facts = adapt_spice_source(".model Foo nmos\nM1 d g s b fOO W=1\n.subckt Cell A B\n.ends cELL\nX1 p n CELL\n")
    assert facts.case_policy == facts.devices[0].case_policy == "insensitive"
    assert facts.devices[0].model_definition.raw == ".model Foo nmos"
    assert facts.devices[0].parameter("w").raw == "1"
    assert [t.role for t in facts.devices[1].terminals] == ["A", "B"]


def test_spice_local_models_do_not_leak_between_scopes_or_into_root():
    source = (".model shared nmos\nM0 d g s b shared\n"
              ".subckt A d g s b\n.model shared nmos\nM1 d g s b SHARED\n.ends A\n"
              ".subckt B d g s b\n.model shared pmos\nM1 d g s b shared\n.ends B\n"
              "M2 d g s b shared\n")
    facts = adapt_spice_source(source)
    assert [(d.identity, d.scope, d.kind, d.model_definition.raw) for d in facts.devices] == [
        ("M0", None, "nmos", ".model shared nmos"),
        ("M1", "A", "nmos", ".model shared nmos"),
        ("M1", "B", "pmos", ".model shared pmos"),
        ("M2", None, "nmos", ".model shared nmos"),
    ]
    assert facts.devices[1].model_definition.origin.locator == "line:4"
    assert facts.devices[2].model_definition.origin.locator == "line:8"


@pytest.mark.parametrize("model_type,instance,expected_kind", [
    ("NMOS", "M1 d g s b fOO", "nmos"),
    ("PMOS", "M1 d g s b fOO", "pmos"),
    ("NPN", "Q1 c b e fOO", "npn"),
    ("PNP", "Q1 c b e fOO", "pnp"),
])
def test_spice_model_type_keyword_normalization_preserves_raw_card(model_type, instance, expected_kind):
    card = f".model Foo {model_type}"
    facts = adapt_spice_source(card + "\n" + instance + "\n")
    device = facts.devices[0]
    assert device.kind == expected_kind
    assert device.model.raw == "fOO"
    assert device.model_definition.raw == card
    assert facts.statements[0].raw == card


def test_x_invocation_model_expression_and_parameter_case_survive():
    result = adapt_spice_source("XM1 d g s b sky130_fd_pr__nfet_01v8 W=0.42 L=0.15 NF=1 AD='W*0.29'\n",
                                schemas=(schema(),))
    device = result.devices[0]
    assert device.invocation == "X" and device.kind == "nmos"
    assert [p.name for p in device.parameters] == ["W", "L", "NF", "AD"]
    assert device.parameter("ad").raw == "'W*0.29'"
    assert device.parameter("m").state == "unspecified"
    assert device.parameter("mult").state == "unspecified"
    assert device.model_definition.state == "unresolved"


@pytest.mark.parametrize("line,schemas", [
    ("XM1 d g s unknown_master", (schema(),)),
    ("XM1 d g s sky130_fd_pr__nfet_01v8", (schema(),)),
    ("M1 d g s b unknown_model", ()),
    ("R1 a b 1k W=1 w=2", ()),
    (".invent_devices 1", ()),
    (".end\nR1 a b 1k", ()),
])
def test_unsupported_or_ambiguous_source_rejected(line, schemas):
    with pytest.raises(SourceAdapterError):
        adapt_spice_source(line, schemas=schemas)


def test_schema_only_cap_keeps_actual_two_roles_and_no_scalar_value():
    result = adapt_spice_source("XC a b cap_master W=20 L=20 MF=1\n",
                                schemas=(schema("cap_master", "cap", ("c0", "c1")),))
    cap = result.devices[0]
    assert [t.role for t in cap.terminals] == ["c0", "c1"]
    assert cap.parameter("value").state == "unspecified"
    assert cap.parameter("m").state == "unspecified"


def test_unresolved_dependencies_control_and_every_line_retained():
    source = ('* header\n.lib "/missing/sky130.lib.spice" tt\n'
              '.control\ntran 10p 100n\n.endc\nV1 VDD GND PULSE(1.8 0 5n 0 0 10n 20n)\n.end\n')
    result = adapt_spice_source(source)
    assert result.dependencies[0].reference.state == "unresolved"
    assert '"/missing/sky130.lib.spice" tt' in result.dependencies[0].reference.raw
    assert sorted(n for s in result.statements for n in s.owned_lines) == list(range(1, 8))
    assert next(s for s in result.statements if s.kind == "control").raw == '.control\ntran 10p 100n\n.endc'
    assert result.devices[0].parameter("value").raw == "PULSE(1.8 0 5n 0 0 10n 20n)"
    assert [t.net for t in result.devices[0].terminals] == ["VDD", "GND"]
    assert [t.role for t in result.devices[0].terminals] == ["+", "-"]


def test_explicit_one_is_not_unspecified_and_source_value_parts_retained():
    source = "V1 a 0 DC 0 AC 1\nR1 a 0 1k m=1\nR2 b 0 1k\n"
    result = adapt_spice_source(source)
    assert result.devices[0].parameter("value").raw == "DC 0 AC 1"
    assert result.devices[1].parameter("m").raw == "1"
    assert result.devices[2].parameter("m").state == "unspecified"


def test_real_declared_interface_is_separate_from_root_and_comments():
    source = "*.IPIN imagined\n.subckt child p n\nR1 p n 1k\n.ends child\n"
    result = adapt_spice_source(source)
    assert result.root_interface.state == "not_declared"
    assert result.interfaces[0].formals == ("p", "n")
    assert result.devices[0].scope == "child"
    assert result.statements[0].kind == "comment"


def test_json_is_limited_and_preserves_supplied_role_order():
    source = '{"ckt_netlist":[ {"component_type":"NMOS", "port_connection":{"Drain":"iref", "Gate":"net7", "Source":"GND"}} ]}'
    result = adapt_limited_json(source)
    assert isinstance(result, LimitedSourceFacts) and not isinstance(result, SourceFacts)
    comp = result.components[0]
    assert comp.row_id == "row:0"
    assert [(t.role, t.net) for t in comp.terminals] == [("Drain", "iref"), ("Gate", "net7"), ("Source", "GND")]
    assert next(f for f in comp.unknown_fields if f.name == "bulk").value.state == "unspecified"
    assert result.statements[0].raw.startswith('{"component_type"')
    assert result.raw_source == source
    assert not hasattr(result, "to_spice")


@pytest.mark.parametrize("source", [
    '{"ckt_netlist":[], "ckt_netlist":[]}',
    '{"ckt_netlist":[{"component_type":"NMOS","port_connection":{"Drain":"d","Gate":"g","Source":"s","Bulk":"s"}}]}',
    '{"ckt_netlist":[{"component_type":"Diso_amp","port_connection":{"InN":"n","InP":"p","Out":"o","VDD":"s"}}]}',
    '{"ckt_netlist":[{"component_type":"NMOS","port_connection":{"Drain":"d","Gate":"g"}}]}',
    '{"ckt_netlist":NaN}',
])
def test_unknown_or_injected_limited_fields_rejected(source):
    with pytest.raises(SourceAdapterError):
        adapt_limited_json(source)


def test_expected_source_hash_is_checked_before_parsing():
    with pytest.raises(SourceAdapterError, match="SHA256"):
        adapt_spectre_fragment("Q0 (c b e 0) npn", expected_sha256="0" * 64)


FIXTURE_MANIFEST = Path(os.environ.get("N2S_ADMITTED_FIXTURES", "/workspace/n2s-cloud/continuation/source-adapter-prep-sol-01/FIXTURE_DEPENDENCY_MANIFEST.json"))


@pytest.fixture(scope="module")
def admitted():
    if not FIXTURE_MANIFEST.is_file():
        pytest.skip("local sealed source fixtures not installed; synthetic contract controls remain portable")
    return json.loads(FIXTURE_MANIFEST.read_text())["fixtures"]


def _schemas():
    return tuple(schema(master, kind, roles) for master, kind, roles in [
        ("sky130_fd_pr__nfet_01v8", "nmos", ("D", "G", "S", "B")),
        ("sky130_fd_pr__pfet_01v8", "pmos", ("D", "G", "S", "B")),
        ("sky130_fd_pr__pfet_01v8_hvt", "pmos", ("D", "G", "S", "B")),
        ("sky130_fd_pr__nfet_g5v0d10v5", "nmos", ("D", "G", "S", "B")),
        ("sky130_fd_pr__pfet_g5v0d10v5", "pmos", ("D", "G", "S", "B")),
        ("sky130_fd_pr__cap_mim_m3_1", "cap", ("c0", "c1")),
    ])


def _adapt(case, data, path, digest=None):
    kwargs = dict(source_name=path, expected_sha256=digest)
    if case.startswith("AG"):
        return adapt_spectre_fragment(data, **kwargs)
    if case.startswith("MICK"):
        return adapt_lt_manifest(data, **kwargs)
    if case.startswith("SG"):
        return adapt_spice_source(data, schemas=_schemas(), **kwargs)
    return adapt_limited_json(data, **kwargs)


def test_all_eight_sealed_local_inputs_smoke(admitted):
    observed = []
    for case in admitted:
        f = case["producer_fixture"]
        data = Path(f["path"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == f["sha256"]
        facts = _adapt(case["case_id"], data, f["path"], f["sha256"])
        items = facts.components if isinstance(facts, LimitedSourceFacts) else facts.devices
        assert sum(len(x.terminals) for x in items) == case["expected_cardinality"].get("terminals", case["expected_cardinality"].get("ordered_terminals"))
        assert facts.root_interface.state == "not_declared"
        assert facts.raw_source == data.decode()
        assert all(c.status != "pass" for c in facts.capabilities)
        observed.append(case["case_id"])
    assert len(set(observed)) == 8


def test_mick_source_attributes_are_not_stock_defaults(admitted):
    case = next(c for c in admitted if c["case_id"] == "MICK_DEV_03")
    f = case["producer_fixture"]
    result = adapt_lt_manifest(Path(f["path"]).read_bytes(), expected_sha256=f["sha256"])
    by_name = {d.identity: d for d in result.devices}
    assert by_name["Pot"].kind == by_name["Potenziometro"].kind == "res"
    assert by_name["Pot"].parameter("value").raw == "{10k*x}"
    assert by_name["Q1"].invocation == "QN"
    assert len(by_name["Q1"].terminals) == 3
    assert by_name["Q1"].model.raw == "2N3904"
    changed = json.loads(result.raw_source)
    next(d for d in changed["components"] if d["instance"] == "Q1")["terminals"][0]["net"] = "mutation"
    with pytest.raises(SourceAdapterError, match="partition"):
        adapt_lt_manifest(json.dumps(changed))


def test_mick_rejects_layout_or_schema_injection(admitted):
    case = next(c for c in admitted if c["case_id"] == "MICK_DEV_01")
    data = json.loads(Path(case["producer_fixture"]["path"]).read_text())
    data["components"][0]["origin"] = [0, 0]
    with pytest.raises(SourceAdapterError, match="fields"):
        adapt_lt_manifest(json.dumps(data))


def test_mick_source_prefix_override_cannot_retain_stale_stock_category(admitted):
    case = next(c for c in admitted if c["case_id"] == "MICK_DEV_03")
    data = json.loads(Path(case["producer_fixture"]["path"]).read_text())
    q1 = next(d for d in data["components"] if d["instance"] == "Q1")
    q1["source_attributes"].append({"name": "Prefix", "value": "X"})
    with pytest.raises(SourceAdapterError, match="prefix override"):
        adapt_lt_manifest(json.dumps(data))
