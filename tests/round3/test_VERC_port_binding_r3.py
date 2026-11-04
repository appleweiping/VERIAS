"""test_I2_port_binding.py read against schema 3, as ACCEPTANCE.md (WP-C row) and I2 §4.10 prescribe: `exact_strict`
is read as `verified` and `ports_named` as `ports_bound` (schema 3 does not emit the round-2 names, decision D-9).

The 15 analysis-stage scenarios use profile r3 and its object-label editing format, with `evaluate` returning the
two round-2 keys as aliases of schema-3 fields. Four-terminal BJT output now preserves its actual substrate
pin; the negative-rail identity obligation still applies. Skips, with the owner:
  * a test that reaches `pipeline.evaluate` skips while it does not emit schema 3 (WP-K);
  * a test of `graph.equivalent` / `iso_net_mapping` skips while graph.py has no name-bound modes (VER-G; detected by
    `graph.topo_equivalent`). `binding.equivalent_bound` / `bound_mapping` give those verdicts already
    (tests/round3/test_VERC_binding.py::test_interface_bound_equivalence_of_two_netlists).
The original file is kept as written (it is not a WP-C file); the integrator may apply the same two-key reading there.
"""
from __future__ import annotations

import importlib
import sys
import re
import html
import xml.etree.ElementTree as ET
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

    def edit_values(text, mapping, roles=("port", "netlabel", "vdd", "gnd", "device")):
        # Schema 3 stores editable visible labels on <object>; mxCell.value is the historical writer format.
        root = ET.fromstring(text)
        changed = 0
        for obj in root.iter("object"):
            cell = obj.find("mxCell")
            role = re.search(r"(?:^|;)n2s=([a-z]+)(?:;|$)", cell.get("style", "")) if cell is not None else None
            accepted = set(roles) | ({"hport"} if {"port", "netlabel"} & set(roles) else set())
            if not role or role.group(1) not in accepted:
                continue
            from n2s.display import decode_label
            label = re.sub(r"%([^%]+)%", lambda m: obj.get(m.group(1), m.group(0)), obj.get("label", ""))
            lines = decode_label(label)
            if lines and lines[0] in mapping:
                lines[0] = mapping[lines[0]]
                obj.set("label", "<br>".join(html.escape(x) for x in lines))
                changed += 1
        assert changed >= 2, f"edit touched {changed} object labels"
        return ET.tostring(root, encoding="unicode")
    monkeypatch.setattr(PB, "_edit_values", edit_values)


@pytest.mark.parametrize("name", NAMES)
def test_port_binding_read_as_schema3(name, schema3_reading, tmp_path):
    import n2s.graph as graph
    if name in GRAPH_TESTS and not hasattr(graph, "topo_equivalent"):
        pytest.skip("graph.equivalent has no name-bound modes yet (VER-G)")
    if name == "test_negative_rail_keeps_its_name_in_the_drawing":
        c, text = PB._drawing(PB.ONLY_VEE, "vee")
        ev = PB._evaluate_file(c, text)
        # Continuation A-077 adds actual npn4 geometry. Preserve the original
        # rail obligation and verify the newly supported substrate, rather than
        # requiring the old unsupported-output failure to remain forever.
        assert ev["verified"] is True, ev
        ext, _ = PB.extract(PB.read_drawio(text))
        assert "vee" in {n.lower() for n in ext.nets()} and "0" not in ext.nets()
        source_bjts = {d.name: d.pins for d in c.devices if d.kind == "npn"}
        saved_bjts = {d.name: d.pins for d in ext.devices if d.kind == "npn"}
        assert len(source_bjts) == 2 and saved_bjts == source_bjts
        assert all(set(pins) == {"c", "b", "e", "s"} and pins["s"] == "vee"
                   for pins in saved_bjts.values())
        root = ET.fromstring(text)
        changed = 0
        for holder, cell in PB._holders(root):
            if PB._visible_lines(holder, cell) == ["vee"]:
                holder.set("label" if holder is not cell else "value", "0")
                changed += 1
        assert changed > 0, "the negative must change a real visible rail identity"
        mutant = ET.tostring(root, encoding="unicode")
        assert mutant != text
        (tmp_path / "source-npn4-vee.drawio").write_text(text)
        (tmp_path / "wrong-visible-ground.drawio").write_text(mutant)
        bad = PB._evaluate_file(c, mutant)
        assert bad["verified"] is False, bad
    elif name == "test_renamed_internal_label_nets_are_not_verified":
        c, text = PB._drawing(PB.OTA, "ota", label_nets=("n1", "ntail"))
        root = ET.fromstring(text)
        assert sum(x.get("label") in ("n1", "ntail") for x in root.iter("object")) >= 4
        bad = PB._evaluate_file(c, PB._edit_values(text, {"n1": "ntail", "ntail": "n1"}, roles=("netlabel",)))
        assert bad["exact_strict"] is False
    else:
        getattr(PB, name)()


def test_all_fifteen_are_collected():
    assert len(NAMES) == 15, NAMES
