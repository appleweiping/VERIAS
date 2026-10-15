"""test_I2_port_binding.py read against schema 3, as ACCEPTANCE.md (WP-C row) and I2 §4.10 prescribe: `exact_strict`
is read as `verified` and `ports_named` as `ports_bound` (schema 3 does not emit the round-2 names, decision D-9).

The 15 tests of the analysis stage are run unchanged under profile r3 (N2S_PROFILE=r3: the round-3 behaviour they
specify), with `evaluate` returning the two round-2 keys as aliases of the schema-3 fields. Skips, with the owner:
  * a test that reaches `pipeline.evaluate` skips while it does not emit schema 3 (WP-K);
  * a test of `graph.equivalent` / `iso_net_mapping` skips while graph.py has no name-bound modes (VER-G; detected by
    `graph.topo_equivalent`). `binding.equivalent_bound` / `bound_mapping` give those verdicts already
    (tests/round3/test_VERC_binding.py::test_interface_bound_equivalence_of_two_netlists).
The original file is kept as written (it is not a WP-C file); the integrator may apply the same two-key reading there.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
PB = importlib.import_module("test_I2_port_binding")
NAMES = sorted(n for n in dir(PB) if n.startswith("test_") and callable(getattr(PB, n)))
GRAPH_TESTS = {"test_equivalence_is_not_invariant_to_port_renaming", "test_supply_domains_are_bound_by_name",
               "test_ground_and_negative_rail_are_distinct", "test_isomorphism_mapping_respects_names"}


@pytest.fixture
def schema3_reading(monkeypatch):
    monkeypatch.setenv("N2S_PROFILE", "r3")
    orig = PB.evaluate

    def evaluate(*a, **k):
        out = orig(*a, **k)
        if out.get("schema") != 3 or "verified" not in out:
            pytest.skip("pipeline.evaluate does not emit schema 3 yet (WP-K)")
        out.setdefault("exact_strict", out["verified"])
        out.setdefault("ports_named", out["ports_bound"])
        return out
    monkeypatch.setattr(PB, "evaluate", evaluate)


@pytest.mark.parametrize("name", NAMES)
def test_port_binding_read_as_schema3(name, schema3_reading):
    import n2s.graph as graph
    if name in GRAPH_TESTS and not hasattr(graph, "topo_equivalent"):
        pytest.skip("graph.equivalent has no name-bound modes yet (VER-G)")
    getattr(PB, name)()


def test_all_fifteen_are_collected():
    assert len(NAMES) == 15, NAMES
