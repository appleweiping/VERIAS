"""A benign formatting operator must preserve actual visible name semantics."""
import xml.etree.ElementTree as ET

from tests.round3.test_EVALA_oracles import amp_drawing  # noqa: F401 -- real offline fixture
from n2s.drawio import read_drawio
from n2s.extract import extract
from scripts.verify_align_ngspice import compare_pin_fidelity
import i1_mutate as mutations
import mutation_verify as oracle
from n2s.graph import equivalent


def _cells(text):
    root = ET.fromstring(text)
    return root, {holder.get("id"): (holder, cell) for holder, cell in mutations._cells(root)}


def test_html_rewrite_preserves_actual_pins_and_existing_html_styles(amp_drawing):
    source, _, original = amp_drawing
    changed, _ = mutations.mutate(original, "B3", seed=0)
    assert changed is not None
    _, before = _cells(original)
    _, after = _cells(changed)
    assert any("html=0;" in cell.get("style", "") for _, cell in before.values())
    checked = 0
    for identifier, (holder, cell) in after.items():
        label = mutations._label(holder, cell)
        if not label.startswith("<div><span"):
            continue
        assert "html=1;" in cell.get("style", "")
        old_style = before[identifier][1].get("style", "")
        if "html=1;" in old_style:
            assert cell.get("style") == old_style
        checked += 1
    assert checked >= 2
    actual, _ = extract(read_drawio(changed), naming="r3", ir="canon")
    assert compare_pin_fidelity(source, actual)["status"] == "passed"
    assert oracle.v_r2(source, changed) is True
    assert oracle.v_r3(source, changed) is True


def test_literal_markup_remains_a_real_name_change_and_is_rejected(amp_drawing):
    source, _, original = amp_drawing
    changed, _ = mutations.mutate(original, "B3", seed=0)
    root, cells = _cells(changed)
    touched = []
    for identifier, (holder, cell) in cells.items():
        if holder.get("n2s_role") == "port" and mutations._label(holder, cell).startswith("<div><span"):
            cell.set("style", cell.get("style").replace("html=1;", "html=0;"))
            touched.append(identifier)
    assert len(touched) >= 2
    literal = ET.tostring(root, encoding="unicode")
    actual, _ = extract(read_drawio(literal), naming="r3", ir="canon")
    assert compare_pin_fidelity(source, actual)["status"] == "failed"
    assert oracle.v_r3(source, literal) is False


def test_round2_oracle_is_explicitly_topology_while_r3_rejects_erased_identity(amp_drawing):
    source, _, original = amp_drawing
    assert oracle.v_r3(source, original) is True
    changed, _ = mutations.mutate(original, "N8", seed=0)
    actual = oracle._extracted(changed)
    assert equivalent(source, actual, "topo") is True
    assert equivalent(source, actual, "strict") is False
    assert oracle.v_r2(source, changed) is True
    assert oracle.v_r3(source, changed) is False
