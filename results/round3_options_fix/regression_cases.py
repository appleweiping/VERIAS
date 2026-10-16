"""Preserve applied and verbatim .OPTION semantics through the actual drawing."""
from copy import deepcopy

import pytest

from n2s.config import profile
from n2s.extract import parse_directive_lines
from n2s.graph import verify
from n2s.netlist import parse_top
from n2s.semantics import ctx_items

OPTIONS = ".OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST"
DECK = OPTIONS + "\n.subckt cell vin out vss\nR1 vin out 1k\nR2 out vss 2k\n.ends\n"


def test_kept_options_and_flag_roundtrip_without_extra_applied_options():
    source = parse_top(DECK, "cell", profile="r3", dialect="hspice", title=False)
    cards = parse_directive_lines([OPTIONS], typed=True, dialect="hspice")
    actual = deepcopy(source)
    for name in ("options", "sim_context", "directives"):
        setattr(actual, name, cards[name])
    assert actual.options == source.options == {"parhier": "local"}
    assert not cards["unparsed"]
    assert ctx_items(source) == ctx_items(actual)
    assert verify(source, actual).verified


@pytest.mark.parametrize("changed", [OPTIONS.replace("INGOLD=2", "INGOLD=3"),
                                    OPTIONS.replace(" POST", "")])
def test_kept_option_change_and_removed_flag_are_detected(changed):
    source = parse_top(DECK, "cell", profile="r3", dialect="hspice", title=False)
    actual = parse_top(DECK.replace(OPTIONS, changed), "cell", profile="r3", dialect="hspice", title=False)
    result = verify(source, actual)
    assert not result.verified and not result.exact_attr
    assert any(issue.code == "CardMismatch" for issue in result.issues)


def test_applied_temperatures_and_kept_flags_remain_distinct():
    cards = parse_directive_lines([".option temp=27 tnom=30 post"], typed=True, dialect="hspice")
    assert cards["sim_context"] == {"temp": "27", "tnom": "30"}
    assert cards["options"] == {}
    assert cards["directives"] and not cards["unparsed"]


def test_actual_saved_drawing_preserves_options_and_rejects_edits(tmp_path):
    from n2s.drawio import read_drawio, to_drawio
    from n2s.pipeline import evaluate, generate
    source = parse_top(DECK, "cell", profile="r3", dialect="hspice", title=False)
    schematic, _, _ = generate(source, cfg=profile("r3"), time_limit=1, seed=0)
    path = tmp_path / "options.drawio"
    path.write_text(to_drawio(schematic), encoding="utf-8")
    saved = path.read_text(encoding="utf-8")
    assert "INGOLD=2" in saved and " POST" in saved
    for text, expected in ((saved, True), (saved.replace("INGOLD=2", "INGOLD=3"), False),
                           (saved.replace(" POST", ""), False)):
        path.write_text(text, encoding="utf-8")
        actual = read_drawio(path.read_text(encoding="utf-8"), scene=True)
        verdict = evaluate(source, actual, via_drawio=False, cfg=profile("r3"))
        assert verdict["verified"] is expected

