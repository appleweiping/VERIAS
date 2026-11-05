"""Compare production facts with independently frozen literal-source observations.

External originals/goldens are not redistributed. Set N2S_SOURCE_ORACLE_DIR for
another checkout's separately verified evidence package. No geometry is given to
the adapters; only this reviewer module reads original ASC contacts.
"""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import hashlib
import json
import os
from pathlib import Path

import pytest

from .asc import asy, contact_graph
from .literal import limited_json, literal_source, xschem_declared_pins

CASES = ("AG_DEV_01", "AG_DEV_02", "MICK_DEV_01", "MICK_DEV_03", "SG_DEV_01", "SG_DEV_09", "CI2N_DEV_01", "CI2N_DEV_08")
BASE = Path(os.environ.get("N2S_SOURCE_ORACLE_DIR", "/workspace/n2s-cloud/continuation/source-oracle-A113-01"))


def checked(path, sha):
    raw = Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha, path
    return raw


@pytest.fixture(scope="module")
def frozen():
    if not (BASE / "EXPECTED_FREEZE.json").is_file():
        pytest.skip("independent external source-oracle package unavailable")
    value = json.loads((BASE / "EXPECTED_FREEZE.json").read_text())
    assert value["production_modules_imported"] == []
    assert tuple(value["golden"]) == CASES
    for path, facts in value["checked_inputs"].items():
        checked(path, facts["sha256"])
    return value


def expected(frozen, cid):
    item = frozen["golden"][cid]
    return json.loads(checked(item["path"], item["sha256"]))


def schemas(frozen):
    # These explicit primitive roles come from separately read, hashed B5 source
    # declarations. The sole category normalization is capacitor -> cap.
    from n2s.source_adapters import TerminalSchema
    from n2s.source_contract import Origin
    items = json.loads(checked(frozen["schema_evidence"], frozen["schema_evidence_sha256"]))
    return tuple(TerminalSchema(k, {"capacitor": "cap"}.get(v["kind"], v["kind"]),
                                tuple(p["name"] for p in v["ordered_pins"]), Origin(v["source_path"], v["sha256"]))
                 for k, v in items.items())


def adapt(frozen, cid, raw=None):
    from n2s import source_adapters as adapters
    item = frozen["golden"][cid]["producer_fixture"]
    data = checked(item["path"], item["sha256"]) if raw is None else raw
    options = {"source_name": item["path"]}
    if raw is None: options["expected_sha256"] = item["sha256"]
    if cid.startswith("AG"): return adapters.adapt_spectre_fragment(data, **options)
    if cid.startswith("SG"): return adapters.adapt_spice_source(data, schemas=schemas(frozen), **options)
    if cid.startswith("MICK"): return adapters.adapt_lt_manifest(data, **options)
    return adapters.adapt_limited_json(data, **options)


def terminal_view(device):
    return [{"order": t.order, "role": t.role, "net": t.net} for t in device.terminals]


def parameters(device):
    assert all(p.value.state == "supplied" for p in device.parameters)
    return [(p.name, p.value.raw) for p in device.parameters]


def assert_full(actual, want, family):
    assert actual.root_interface.state == "not_declared" and actual.root_interface.formals == ()
    assert actual.explicit_aliases == ()
    records = want.get("devices", want.get("components"))
    assert len(actual.devices) == len(records)
    for observed, row in zip(actual.devices, records, strict=True):
        assert observed.identity == row.get("identity", row.get("instance"))
        assert terminal_view(observed) == row["terminals"]
        if family == "MICK":
            kind = {"npn": "npn", "res": "res", "voltage": "vsrc"}[row["source_symbol"]]
            assert observed.kind == kind and observed.source_type == row["source_symbol"]
            stock = row["stock_symbol_attributes"]
            assert observed.invocation == stock["Prefix"]
            assert [(p.name, p.value.raw)for p in observed.source_attributes] == [(p["name"], p["value"])for p in row["source_attributes"]]
            assert [(p.name, p.value.raw)for p in observed.stock_attributes] == list(stock.items())
            value = dict((p["name"], p["value"]) for p in row["source_attributes"]).get("Value")
            params = [] if kind == "npn" or value is None else [("value", value)]
            model = value if kind == "npn" else None
        else:
            assert observed.kind == {"capacitor": "cap", "voltage": "vsrc"}.get(row["kind"], row["kind"])
            # Spectre names have no SPICE invocation-letter semantics: Q/M in
            # the frozen lexical record is only the original name initial.
            assert observed.invocation == ("spectre_instance" if family == "AG" else row["invocation"])
            params = [(p["name"], p["raw"]) for p in row["parameters"]]
            model = row["model"]["raw"]
        assert parameters(observed) == params
        assert observed.model.raw == model and observed.model.state == ("supplied" if model is not None else "unspecified")
        assert observed.model_definition.state == ("unresolved" if model is not None else "not_applicable")
        if model is not None: assert observed.model_definition.raw == model
        assert all(p.value.state == "unspecified" and p.value.raw is None and p.value.reason
                   for p in observed.unknown_fields)
        assert not ({p.name.casefold()for p in observed.parameters} &
                    {p.name.casefold()for p in observed.unknown_fields})
        for name in ("W", "L", "area", "m", "mult", "nf", "value"):
            supplied = [raw for key, raw in params if key.casefold() == name.casefold()]
            fact = observed.parameter(name)
            assert fact.state == ("supplied" if supplied else "unspecified")
            assert fact.raw == (supplied[0] if supplied else None)
            if not supplied: assert fact.reason


def assert_literal_ledger(actual, want):
    source_lines = [p["raw"]for p in want["physical_lines"]]
    owned = [line for st in actual.statements for line in st.owned_lines]
    assert sorted(owned) == list(range(1, len(source_lines) + 1)) and len(owned) == len(set(owned))
    for statement in actual.statements:
        assert statement.raw == "\n".join(source_lines[i - 1]for i in statement.owned_lines)
    for observed, original in zip(actual.devices, want["devices"], strict=True):
        assert observed.origin.locator == f"line:{original['lines'][0]}"
        source = next(st for st in actual.statements if st.origin.locator == observed.origin.locator)
        assert source.raw == original["raw"] and list(source.owned_lines) == original["lines"]
    # A control block may be one statement in the producer, but every literal
    # directive/command must retain its exact bytes and grouping in that block.
    for directive in want["directives"]:
        assert any(directive["raw"] in st.raw for st in actual.statements)
    assert len(actual.dependencies) == len(want["dependencies"])
    for observed, original in zip(actual.dependencies, want["dependencies"], strict=True):
        assert observed.reference.state == "unresolved" and observed.reference.raw == original["raw"]
    assert actual.interfaces == ()  # *.IPIN comments and dataset port lists are not subcircuit declarations.


@pytest.mark.parametrize("cid", CASES)
def test_all_eight_complete_typed_facts_match_independent_frozen_source(frozen, cid):
    item = frozen["golden"][cid]; want = expected(frozen, cid); facts = adapt(frozen, cid)
    raw = checked(item["producer_fixture"]["path"], item["producer_fixture"]["sha256"])
    assert facts.raw_source == raw.decode()
    assert facts.origin.sha256 == hashlib.sha256(raw).hexdigest()
    assert all(c.status not in ("pass", "passed", "verified") for c in facts.capabilities)
    if cid.startswith("CI2N"):
        assert facts.root_interface.state == "not_declared" and facts.explicit_aliases == ()
        assert facts.circuit_type.raw == want["ckt_type"]
        assert len(facts.components) == len(want["components"])
        for seen, row, statement, raw_row in zip(facts.components, want["components"], facts.statements, want["row_ledger"], strict=True):
            assert seen.row_id == row["row_id"] and seen.source_type == row["source_type"]
            assert terminal_view(seen) == row["terminals"]
            assert json.loads(statement.raw) == raw_row["raw"]
            unknown = {p.name: p.value for p in seen.unknown_fields}
            assert set(unknown) >= {"bulk", "model", "model_definition", "W", "L", "m", "value", "bench", "internal_definition"}
            assert all(v.state == "unspecified" and v.raw is None and v.reason for v in unknown.values())
            assert not hasattr(seen, "identity") and not hasattr(seen, "model")
    else:
        assert_full(facts, want, cid.split("_")[0])
        if cid.startswith("SG"):
            supplied = {s.master: s for s in schemas(frozen)}
            for dev in facts.devices:
                if dev.invocation == "X":
                    assert dev.schema_origin == supplied[dev.model.raw].origin
        if cid.startswith(("AG", "SG")): assert_literal_ledger(facts, want)
        else:
            observed = [(st.kind, st.raw) for st in facts.statements[len(facts.devices):]]
            assert observed == [(row["kind"], row["text"]) for row in want["source_text"]]


@pytest.mark.parametrize("cid", ("MICK_DEV_01", "MICK_DEV_03"))
def test_original_asc_and_official_asy_reproduce_all_frozen_contacts(frozen, cid):
    library_paths = {Path(p).stem: p for p in frozen["checked_inputs"] if p.endswith(("npn.asy", "res.asy", "voltage.asy"))}
    libraries = {name: asy(checked(path, frozen["checked_inputs"][path]["sha256"])) for name, path in library_paths.items()}
    source = frozen["golden"][cid]["raw_source"]
    result = contact_graph(checked(source["path"], source["sha256"]), libraries)
    want = expected(frozen, cid)
    assert result["components"] == want["components"]
    assert result["source_text"] == want["source_text"]
    assert result["ambiguous_crossings"] == 0 and result["net_count"] == want["net_count"]


@pytest.mark.parametrize("cid", ("SG_DEV_01", "SG_DEV_09"))
def test_source_child_b5_order_and_incomplete_numbering_are_not_invented_formals(frozen, cid):
    want = expected(frozen, cid)
    paths = {Path(p).stem: p for p in frozen["checked_inputs"] if p.endswith(".sym")}
    for name, original in want["source_symbol_interfaces"].items():
        path = paths[name]
        assert xschem_declared_pins(checked(path, frozen["checked_inputs"][path]["sha256"])) == original
    if cid == "SG_DEV_09":
        pins = want["source_symbol_interfaces"]["dac_drive"]
        assert [p["name"]for p in pins] == ["VAPWR", "VDPWR", "ctrl", "out", "VGND"]
        assert [p["sim_pinnumber"]for p in pins] == ["3", "2", "4", None, "1"]


@pytest.mark.parametrize("cid,old,new", [("AG_DEV_01", "net23 VIN1", "net22 VIN1"),
                                        ("AG_DEV_01", ") npn", ") pnp"),
                                        ("AG_DEV_02", "VCLK3 VDD", "VCLK2 VDD"),
                                        ("SG_DEV_01", "W=30 L=30", "W=31 L=30"),
                                        ("SG_DEV_01", " MF=1", " MF=1 M=1"),
                                        ("SG_DEV_09", "XM8_X1", "MM8_X1"),
                                        ("SG_DEV_09", "3.3", "0")])
def test_source_terminal_model_value_presence_and_invocation_mutations_reject(frozen, cid, old, new):
    from n2s.source_adapters import SourceAdapterError
    source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode(); assert old in raw
    changed = raw.replace(old, new, 1)
    # The independent reader itself observes the copied-source difference.
    schema_rows = json.loads((BASE / "SCHEMAS.json").read_text())
    schema_view = {k: (v["kind"], tuple(p["name"]for p in v["ordered_pins"]))for k,v in schema_rows.items()}
    try:
        independent = literal_source(changed, dialect="spectre_fragment" if cid.startswith("AG") else "spice", schemas=schema_view)
    except ValueError:
        independent = None
    if independent is not None: assert independent["devices"] != expected(frozen, cid)["devices"]
    try:
        actual = adapt(frozen, cid, changed)
    except SourceAdapterError:
        return
    with pytest.raises(AssertionError): assert_full(actual, expected(frozen, cid), cid.split("_")[0])


@pytest.mark.parametrize("field_name,value", [("terminal", "net7"), ("bulk", "GND"), ("type", "PMOS")])
def test_limited_json_same_count_role_and_hidden_bulk_mutations_reject(frozen, field_name, value):
    from n2s.source_adapters import SourceAdapterError
    cid = "CI2N_DEV_08"; source = frozen["golden"][cid]["raw_source"]
    obj = json.loads(checked(source["path"], source["sha256"]))
    row = obj["ckt_netlist"][14]
    if field_name == "terminal": row["port_connection"]["Drain"] = value
    elif field_name == "bulk": row["port_connection"]["Bulk"] = value
    else: row["component_type"] = value
    text = json.dumps(obj)
    if field_name == "bulk":
        with pytest.raises(ValueError): limited_json(text)
        with pytest.raises(SourceAdapterError): adapt(frozen, cid, text)
    else:
        oracle = limited_json(text)
        assert oracle["components"] != expected(frozen, cid)["components"]
        actual = adapt(frozen, cid, text)
        assert terminal_view(actual.components[14]) != expected(frozen, cid)["components"][14]["terminals"] or actual.components[14].source_type != expected(frozen, cid)["components"][14]["source_type"]


def test_asc_wire_contact_mutation_changes_the_independent_source_observation(frozen):
    cid = "MICK_DEV_03"; item = frozen["golden"][cid]; source = item["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode()
    libraries = {Path(p).stem: asy(checked(p, f["sha256"]))for p,f in frozen["checked_inputs"].items()if p.endswith(("npn.asy", "res.asy", "voltage.asy"))}
    assert "WIRE 272 176 272 144" in raw
    mutated = contact_graph(raw.replace("WIRE 272 176 272 144", "WIRE 272 168 272 144", 1), libraries)
    assert mutated["components"] != expected(frozen, cid)["components"]


@pytest.mark.parametrize("cid", ("MICK_DEV_01", "MICK_DEV_03"))
def test_mick_same_count_model_or_expression_mutation_is_rejected_by_frozen_oracle(frozen, cid):
    raw = json.loads(checked(frozen["golden"][cid]["producer_fixture"]["path"], frozen["golden"][cid]["producer_fixture"]["sha256"]))
    target = next(c for c in raw["components"]if c["instance"] == ("Q1" if cid.endswith("01")else "Pot"))
    attr = next(a for a in target["source_attributes"]if a["name"] == "Value")
    attr["value"] = "2N3906" if cid.endswith("01") else "{10k*(1-x)}"
    actual = adapt(frozen, cid, json.dumps(raw))
    with pytest.raises(AssertionError): assert_full(actual, expected(frozen, cid), "MICK")


def test_explicit_defaults_and_unknowns_are_distinct_source_facts(frozen):
    cid = "AG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode()
    base = adapt(frozen, cid)
    for value in ("0", "1"):
        changed = raw.replace(") npn", f") npn m={value}", 1)
        actual = adapt(frozen, cid, changed)
        assert base.devices[0].parameter("m").state == "unspecified"
        assert actual.devices[0].parameter("m").state == "supplied"
        assert actual.devices[0].parameter("m").raw == value
    # Empty supplied text is distinguishable in the contract, never absent.
    from n2s.source_contract import FieldFact
    empty = FieldFact("supplied", "", base.origin)
    assert empty.state == "supplied" and empty.raw == ""


def test_unclassified_electrical_statement_does_not_disappear(frozen):
    from n2s.source_adapters import SourceAdapterError
    cid = "SG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode().replace(".end", "Zbad one two unknown\n.end", 1)
    with pytest.raises(ValueError): literal_source(raw, dialect="spice", schemas={})
    with pytest.raises(SourceAdapterError): adapt(frozen, cid, raw)


def test_immutable_limited_facts_cannot_be_filled_with_hidden_supplies(frozen):
    actual = adapt(frozen, "CI2N_DEV_01")
    with pytest.raises(FrozenInstanceError): actual.components[4].terminals = ()
    assert [t.role for t in actual.components[4].terminals] == ["InN", "InP", "Out"]
    assert not hasattr(actual, "devices")


def test_spectre_case_distinct_parameter_tokens_and_absence_remain_distinct(frozen):
    cid = "AG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode()
    changed = raw.replace(") npn", ") npn foo=1 Foo=2 W=3 w=4", 1)
    independent = literal_source(changed, dialect="spectre_fragment")
    assert [(p["name"], p["raw"])for p in independent["devices"][0]["parameters"]] == [("foo", "1"), ("Foo", "2"), ("W", "3"), ("w", "4")]
    actual = adapt(frozen, cid, changed).devices[0]
    assert parameters(actual) == [("foo", "1"), ("Foo", "2"), ("W", "3"), ("w", "4")]
    for name, value in (("foo", "1"), ("Foo", "2"), ("W", "3"), ("w", "4")):
        assert actual.parameter(name).state == "supplied" and actual.parameter(name).raw == value
    assert actual.parameter("FOO").state == "unspecified" and actual.parameter("FOO").raw is None


def test_spectre_model_definition_lookup_is_case_sensitive(frozen):
    from n2s.source_adapters import SourceAdapterError
    cid = "AG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode()
    # Distinct custom model identifiers are intentional in Spectre. The raw
    # declaration and use are the oracle, with no grammar-based reconstruction.
    changed = ".model Foo npn\n.model foo pnp\n" + raw.replace(") npn", ") Foo", 1)
    try:
        actual = adapt(frozen, cid, changed).devices[0]
    except SourceAdapterError:
        return  # A strict fragment-only adapter may decline model declarations.
    assert actual.model.raw == "Foo" and actual.kind == "npn"
    assert actual.model_definition.state == "supplied"
    assert actual.model_definition.raw == ".model Foo npn"


def test_spectre_wrong_case_model_reference_never_binds_other_definition(frozen):
    from n2s.source_adapters import SourceAdapterError
    cid = "AG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode()
    changed = ".model Foo npn\n" + raw.replace(") npn", ") foo", 1)
    try:
        actual = adapt(frozen, cid, changed).devices[0]
    except SourceAdapterError:
        return  # Unsupported unresolved custom kind may decline, never backfill.
    assert actual.model.raw == "foo" and actual.model_definition.state == "unresolved"


def test_spice_case_duplicate_formals_are_rejected(frozen):
    from n2s.source_adapters import SourceAdapterError
    cid = "SG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode()
    changed = ".subckt cell A a\n" + raw.replace(".end", ".ends cell\n.end", 1)
    with pytest.raises(SourceAdapterError): adapt(frozen, cid, changed)


def test_fourth_bjt_terminal_is_not_invented_after_source_deletion(frozen):
    from n2s.source_adapters import SourceAdapterError
    cid = "AG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode().replace("net22 0)", "net22)", 1)
    with pytest.raises(ValueError): literal_source(raw, dialect="spectre_fragment")
    try:
        actual = adapt(frozen, cid, raw)
    except SourceAdapterError:
        return
    # A source-fact observer may retain a genuine three-terminal source. It
    # must never fill the deleted substrate from the original expected facts.
    assert len(actual.devices[0].terminals) == 3
    assert [t.role for t in actual.devices[0].terminals] == ["C", "B", "E"]
    with pytest.raises(AssertionError): assert_full(actual, expected(frozen, cid), "AG")


def test_lt_source_prefix_override_cannot_leave_stale_effective_invocation(frozen):
    from n2s.source_adapters import SourceAdapterError
    cid = "MICK_DEV_03"; source = frozen["golden"][cid]["producer_fixture"]
    raw = json.loads(checked(source["path"], source["sha256"]))
    q = next(c for c in raw["components"]if c["instance"] == "Q1")
    q["source_attributes"].append({"name": "Prefix", "value": "X"})
    try:
        actual = adapt(frozen, cid, json.dumps(raw))
    except SourceAdapterError:
        return
    observed = next(d for d in actual.devices if d.identity == "Q1")
    assert observed.invocation == "X"  # Source override must not silently remain stock QN.


def test_undefined_spectre_master_does_not_acquire_invented_port_roles(frozen):
    from n2s.source_adapters import SourceAdapterError
    cid = "AG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode().replace(") npn", ") Mystery", 1)
    with pytest.raises(ValueError): literal_source(raw, dialect="spectre_fragment")
    with pytest.raises(SourceAdapterError): adapt(frozen, cid, raw)


@pytest.mark.parametrize("declaration", [".model Foo npn", ".subckt cell A B", ".ends cell"])
def test_spectre_fragment_does_not_silently_accept_spice_dot_declarations(frozen, declaration):
    from n2s.source_adapters import SourceAdapterError
    cid = "AG_DEV_01"; source = frozen["golden"][cid]["raw_source"]
    raw = checked(source["path"], source["sha256"]).decode()
    changed = declaration + "\n" + raw
    if declaration.startswith(".subckt"):
        changed += "\n.ends cell"
    with pytest.raises(SourceAdapterError): adapt(frozen, cid, changed)


def test_spice_sibling_model_definitions_do_not_share_second_pass_kind():
    from n2s.source_adapters import adapt_spice_source
    raw = (".subckt one d g s b\n.model local nmos\nM1 d g s b local\n.ends one\n"
           ".subckt two d g s b\n.model local pmos\nM2 d g s b local\n.ends two\n.end\n")
    facts = adapt_spice_source(raw)
    assert [(d.scope, d.identity, d.kind, d.model.raw, d.model_definition.raw)for d in facts.devices] == [
        ("one", "M1", "nmos", "local", ".model local nmos"),
        ("two", "M2", "pmos", "local", ".model local pmos")]


def test_spice_child_model_does_not_retype_top_level_device():
    from n2s.source_adapters import adapt_spice_source
    raw = (".model shared nmos\nMtop d0 g0 s0 b0 shared\n"
           ".subckt child d g s b\n.model shared pmos\nMchild d g s b shared\n.ends child\n.end\n")
    facts = adapt_spice_source(raw)
    assert [(d.scope, d.identity, d.kind, d.model_definition.raw)for d in facts.devices] == [
        (None, "Mtop", "nmos", ".model shared nmos"),
        ("child", "Mchild", "pmos", ".model shared pmos")]


def test_spice_uppercase_model_type_preserves_literal_and_semantic_kind():
    from n2s.source_adapters import adapt_spice_source
    raw = ".model Foo NMOS\nM1 d g s b fOo\n.end\n"
    facts = adapt_spice_source(raw)
    assert facts.devices[0].kind == "nmos"
    assert facts.devices[0].model.raw == "fOo"
    assert facts.devices[0].model_definition.raw == ".model Foo NMOS"
    assert [t.net for t in facts.devices[0].terminals] == ["d", "g", "s", "b"]
