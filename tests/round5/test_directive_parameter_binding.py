"""Header parameter cards resolve from their complete visible declaration scope."""
from decimal import Decimal
from copy import copy

from n2s import semantics as S
from n2s.extract import extract, parse_directive_lines
from n2s.netlist import parse_top
from n2s.realize import _directive_lines, _text_box_inst
from n2s.schematic import Schematic


def test_forward_reference_matches_strict_frontend_without_replacing_expression():
    lines = [".param b0=vdd", ".param b6=vdd", ".param vdd=0.85"]
    source = parse_top("\n".join(lines) + "\n.subckt cell a b\nR0 a b 1k\n.ends cell\n",
                       "cell", top="cell", title=False, profile="r3")
    cards = parse_directive_lines(lines, typed=True)
    for name in ("b0", "b6"):
        actual = cards["params"][name]
        assert actual.kind == "expr" and actual.text == "vdd"
        assert actual.value == Decimal("0.85")
        assert actual == source.params[name]
    assert _directive_lines(source)[:3] == lines


def test_multihop_forward_reference_uses_complete_environment():
    lines = [f".param p{i}=p{i + 1}" for i in range(12)] + [".param p12=2.5k"]
    cards = parse_directive_lines(lines, typed=True)
    assert cards["params"]["p0"].text == "p1"
    assert cards["params"]["p0"].value == Decimal("2500")


def test_quoted_expression_text_is_preserved_verbatim():
    text = "'vdd + 0.1'"
    cards = parse_directive_lines([f".param gain={text}", ".param vdd=0.85"], typed=True)
    assert cards["params"]["gain"].text == text
    assert cards["params"]["gain"].value == Decimal("0.95")


def test_last_duplicate_declaration_is_used_by_all_references():
    cards = parse_directive_lines([".param a=1k", ".param b=a", ".param a=2k"], typed=True)
    assert cards["params"]["a"].value == Decimal("2000")
    assert cards["params"]["b"].value == Decimal("2000")


def test_cycles_and_missing_names_remain_unresolved():
    cards = parse_directive_lines([".param a=b", ".param b=a", ".param c=missing"], typed=True)
    assert all(value.value is None for value in cards["params"].values())
    assert [cards["params"][key].text for key in ("a", "b", "c")] == ["b", "a", "missing"]


def test_changing_or_removing_visible_definition_still_changes_card_contract():
    original = parse_directive_lines([".param b0=vdd", ".param vdd=0.85"], typed=True)
    changed = parse_directive_lines([".param b0=vdd", ".param vdd=0.95"], typed=True)
    missing = parse_directive_lines([".param b0=vdd"], typed=True)
    assert original["params"]["b0"] != changed["params"]["b0"]
    assert original["params"]["b0"] != missing["params"]["b0"]
    assert changed["params"]["b0"].value == Decimal("0.95")
    assert missing["params"]["b0"].value is None
    from n2s.graph import verify
    source = parse_top(".param b0=vdd\n.param vdd=0.85\n.subckt cell a b\nR0 a b 1k\n.ends cell\n",
                       "cell", top="cell", profile="r3", title=False)
    for cards in (changed, missing):
        actual = copy(source)
        actual.params = cards["params"]
        verdict = verify(source, actual)
        assert not verdict.verified
        assert any(issue.code == "CardMismatch" for issue in verdict.issues)


def test_visible_directive_boxes_share_the_existing_header_scope():
    drawing = Schematic(name="split_parameters", header={"n2s_version": "3", "n2s_ir": "canon"})
    drawing.add(_text_box_inst("first", "directives", [".param b0=vdd"], 0, 0))
    drawing.add(_text_box_inst("second", "directives", [".param vdd=0.85"], 0, 100))
    actual, _ = extract(drawing, naming="r3", ir="canon")
    assert actual.params["b0"].value == Decimal("0.85")
    assert actual.params["b0"].text == "vdd"
    assert len(S.ctx_items(actual)[0]) == 2


def test_string_ir_preserves_raw_parameters_but_device_environment_is_complete():
    cards = parse_directive_lines([".param b0=vdd", ".param vdd=0.85"], typed=False)
    assert cards["params"] == {"b0": "vdd", "vdd": "0.85"}
    assert cards["env"]["b0"].value == Decimal("0.85")


def test_case_sensitive_spectre_parameters_keep_existing_identity():
    cards = parse_directive_lines([".param b=A", ".param A=1k", ".param a=2k"],
                                  dialect="spectre", typed=True)
    assert cards["params"]["A"].value == Decimal("1000")
    assert cards["params"]["a"].value == Decimal("2000")
    assert cards["params"]["b"].value == Decimal("1000")
