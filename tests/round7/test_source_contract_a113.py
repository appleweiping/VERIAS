"""A113 value/presence contract controls; no native or circuit construction."""
from dataclasses import FrozenInstanceError
import json

import pytest

from n2s.source_contract import FieldFact, Origin, ParameterFact, SourceFacts, InterfaceFact


ORIGIN = Origin("unit-source", "0" * 64, "line:1")


@pytest.mark.parametrize("raw", ["", "0", "1", "{10k*(1-x)}"])
def test_supplied_values_are_distinct_from_absence(raw):
    supplied = FieldFact("supplied", raw, ORIGIN)
    absent = FieldFact("unspecified", None, ORIGIN, "not in source")
    assert supplied != absent
    assert supplied.raw == raw


@pytest.mark.parametrize("args", [
    ("unknown", None, ORIGIN, "reason"),
    ("supplied", None, ORIGIN),
    ("unspecified", None, ORIGIN),
    ("unresolved", "model", ORIGIN),
    ("not_applicable", "1", ORIGIN, "reason"),
])
def test_invalid_presence_records_fail(args):
    with pytest.raises(ValueError):
        FieldFact(*args)


def test_serialization_preserves_unresolved_and_empty_strings():
    facts = SourceFacts("unit", ORIGIN, "", (), (),
                        InterfaceFact(None, "not_declared", (), ORIGIN),
                        metadata=(ParameterFact("empty", FieldFact("supplied", "", ORIGIN)),
                                  ParameterFact("definition", FieldFact("unresolved", "pdk", ORIGIN, "version absent"))))
    data = json.loads(facts.to_json())
    assert data["metadata"][0]["value"]["raw"] == ""
    assert data["metadata"][1]["value"]["state"] == "unresolved"
    assert data["root_interface"]["state"] == "not_declared"
    assert "Circuit" not in data
    with pytest.raises(FrozenInstanceError):
        facts.raw_source = "modified"
    with pytest.raises(FrozenInstanceError):
        facts.metadata[0].value.raw = "modified"


def test_mutable_nested_container_rejected():
    with pytest.raises(TypeError, match="immutable"):
        SourceFacts("unit", ORIGIN, "", [], (), InterfaceFact(None, "not_declared", (), ORIGIN))
