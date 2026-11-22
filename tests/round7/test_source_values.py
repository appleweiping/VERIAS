"""Source values (readability review F6): an empty quoted DC value of a V / I source is no value."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from n2s.netlist import parse_netlist  # noqa: E402


def _dev(deck, name):
    return next(d for d in parse_netlist(deck).devices if d.name == name)


def test_empty_quoted_dc_value_is_dropped():
    deck = 'Vin n4 0 "" AC 1\nR1 n4 0 1k\n.end\n'
    assert _dev(deck, "Vin").params.get("value") == "AC 1"
    assert _dev("Vin n4 0 '' AC 1\nR1 n4 0 1k\n.end\n", "Vin").params.get("value") == "AC 1"


def test_other_source_values_are_unchanged():
    assert _dev("V1 a 0 DC 1.8\nR1 a 0 1k\n.end\n", "V1").params.get("value") == "DC 1.8"
    assert _dev('V1 a 0 PULSE(0 1 0 1n 1n 5n 10n)\nR1 a 0 1k\n.end\n', "V1").params.get("value") \
        == "PULSE(0 1 0 1n 1n 5n 10n)"
    assert "value" not in (_dev('V1 a 0 ""\nR1 a 0 1k\n.end\n', "V1").params or {})
