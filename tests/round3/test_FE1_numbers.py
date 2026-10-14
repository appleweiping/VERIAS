"""FE1 (WP-B part 1) -- spice.numbers: per-dialect scale tables, exact Decimals, ambiguity rejection, exact display.

The ORACLE table below was measured with ngspice-41 on the server (2026-10-14, r3/wp/FE1/ng_scale*.sh): ngspice -b,
`print @r<i>[resistance]`, default mode, `ngbehavior=hs` and `ngbehavior=lt`. Every token our parser accepts must
agree with ngspice in the matching mode; every token where the simulators disagree must be rejected (strict mode).

Run: PYTHONPATH=src python -m pytest -q -p no:cacheprovider tests/round3/test_FE1_numbers.py
"""
from __future__ import annotations

import random
import sys
from decimal import Decimal as D
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if (ROOT / "src" / "n2s").exists():
    sys.path.insert(0, str(ROOT / "src"))

from n2s.spice.numbers import (AmbiguousScale, canon_number, classify, format_eng,  # noqa: E402
                               parse_number)

# token -> ngspice-41 value in default mode / hs mode / lt mode (None: not measured in that mode)
ORACLE = {
    "1a": ("1e-18", "1e-18", "1"), "1A": ("1e-18", None, None), "1x": ("1", "1", "1"), "1X": ("1", "1", "1"),
    "4k7": ("4e3", "4e3", "4.7e3"), "1mil": ("2.54e-5", "2.54e-5", "2.54e-5"), "1meg": ("1e6", "1e6", "1e6"),
    "1MEG": ("1e6", None, None), "1M": ("1e-3", "1e-3", "1e-3"), "1m": ("1e-3", None, None),
    "1MEGohm": ("1e6", None, None), "2.5ns": ("2.5e-9", None, None), "1F": ("1e-15", None, None),
    "10pF": ("1e-11", None, None), "1.e3": ("1e3", None, None), "1g": ("1e9", None, None), "1t": ("1e12", None, None),
    "1e": ("1", "1", "1"), "1u5": ("1e-6", "1e-6", "1.5e-6"), "3atto": ("3e-18", None, None),
    "1ma": ("1e-3", None, None), "1xyz": ("1", None, None), "0.5k": ("500", None, None), "1_0": ("1", None, None),
    "25%": ("25", "25", "25"), "2x5": (None, "2", "2"),
}
MODE_DIALECT = (("spice", 0), ("ngspice", 0), ("hspice", 1), ("ltspice", 2))


@pytest.mark.parametrize("tok", sorted(ORACLE))
def test_accepted_tokens_agree_with_the_ngspice_oracle(tok):
    """GUARD: whatever we accept equals ngspice's value in the dialect's mode; disagreements are rejections."""
    for dialect, col in MODE_DIALECT:
        want = ORACLE[tok][col]
        got = parse_number(tok, dialect)
        if got is None or want is None:
            continue
        assert got == D(want), (tok, dialect, got, want)


@pytest.mark.parametrize("tok,dialect", [("1x", "spice"), ("1x", "hspice"), ("1x", "ltspice"), ("4k7", "spice"),
                                         ("4k7", "hspice"), ("1u5", "ngspice"), ("1e", "spice"), ("25%", "spice"),
                                         ("1_0", "spice"), ("2x5", "hspice"), ("2N3904", "spice"),
                                         ("1Meg", "spectre"), ("1_", "spectre"), ("10pF", "spectre"),
                                         ("1kOhm", "spectre")])
def test_ambiguous_tokens_are_rejected_in_strict_mode(tok, dialect):
    assert classify(tok, dialect)[0] == "ambiguous"
    assert parse_number(tok, dialect) is None
    with pytest.raises(AmbiguousScale):
        canon_number(tok, dialect)


def test_spice_m_is_milli_meg_is_mega_case_insensitive():
    for t in ("1M", "1m", "1mV", "1MHz"):
        assert parse_number(t, "spice") == D("1e-3"), t
    for t in ("1Meg", "1MEG", "1meg", "1MEGohm"):
        assert parse_number(t, "spice") == D("1e6"), t
    assert parse_number("1mil", "spice") == D("25.4e-6")
    assert parse_number("1F", "spice") == D("1e-15")          # SPICE: F is femto, not farad


def test_spectre_scale_factors_are_case_sensitive_and_M_is_mega():
    assert parse_number("1M", "spectre") == D("1e6")
    assert parse_number("1m", "spectre") == D("1e-3")
    assert parse_number("1K", "spectre") == parse_number("1k", "spectre") == D("1e3")
    assert parse_number("25%", "spectre") == parse_number("25c", "spectre") == D("0.25")
    assert parse_number("1M", "spectre") == parse_number("1Meg", "spice")
    assert parse_number("1M", "spectre") != parse_number("1M", "spice")


def test_ltspice_r_notation_and_no_atto():
    assert parse_number("4k7", "ltspice") == D("4.7e3")
    assert parse_number("1u5", "ltspice") == D("1.5e-6")
    assert parse_number("2meg2", "ltspice") == D("2.2e6")
    assert parse_number("1a", "ltspice") == D(1)
    assert parse_number("1a", "spice") == D("1e-18")


def test_hspice_x_has_its_documented_meaning_only_when_not_strict():
    with pytest.raises(AmbiguousScale):
        canon_number("2x", "hspice")
    assert canon_number("2x", "hspice", strict=False).value == D("2e6")
    with pytest.raises(AmbiguousScale):
        canon_number("2x", "spice", strict=False)               # no documented meaning outside HSPICE


def test_values_are_exact_decimals():
    assert parse_number("270e-9", "spice") == parse_number("270n", "spice") == parse_number("0.27u", "spice") \
        == D("2.7e-7")
    assert parse_number("0.1", "spice") + parse_number("0.2", "spice") == D("0.3")
    v = parse_number("1.234567890123456789012345678901234567890k", "spice")
    assert str(v.normalize()) != "" and v == D("1234.567890123456789012345678901234567890")


def test_identifiers_are_not_numbers():
    for t in ("nch", "nch_lvt", "D1N4148", "BAT54", "{rb}", "p1", "Vsense", ""):
        assert classify(t, "spice")[0] == "none", t
        assert parse_number(t, "spice") is None
        with pytest.raises(ValueError):
            canon_number(t, "spice")


def test_every_caller_states_the_dialect():
    with pytest.raises(TypeError):
        parse_number("1k")                                        # noqa
    with pytest.raises(ValueError):
        parse_number("1k", "eldo")


def test_canon_number_carries_text_value_and_dialect():
    c = canon_number("1M", "spectre")
    assert (c.kind, c.text, c.value, c.dialect) == ("num", "1M", D("1e6"), "spectre")
    assert c == canon_number("1Meg", "spice") and c != canon_number("1M", "spice")


@pytest.mark.parametrize("val,text", [("270e-9", "270n"), ("0.18e-6", "180n"), ("1000", "1k"), ("1.8", "1.8"),
                                      ("2.2e6", "2.2Meg"), ("1e-18", "1e-18"), ("0", "0"), ("-1.5e-3", "-1.5m"),
                                      ("47000", "47k"), ("1234.5678", "1.2345678k"), ("1e15", "1e15"),
                                      ("3.3e-12", "3.3p"), ("1e-15", "1f"), ("999e12", "999T"), ("0.5", "500m"),
                                      ("100", "100"), ("2.50", "2.5"), ("1E+3", "1k")])
def test_format_eng(val, text):
    assert format_eng(D(val)) == text
    assert parse_number(text, "spice") == D(val)


def test_format_eng_round_trips_exactly_in_every_spice_dialect():
    rng = random.Random(0)
    for _ in range(2000):
        digits = "".join(rng.choice("0123456789") for _ in range(rng.randint(1, 30))).lstrip("0") or "7"
        d = D(digits).scaleb(rng.randint(-40, 30))
        if rng.random() < 0.3:
            d = -d
        t = format_eng(d)
        for dialect in ("spice", "ngspice", "hspice", "ltspice"):
            assert parse_number(t, dialect) == d, (d, t, dialect)
