"""Round 6b components toward reproducing the official drawing: fully differential amplifier polarity order and the
designer label convention (anonymous internal nodes are wired)."""
from types import SimpleNamespace

from n2s.engineer.cells import cell_symbol
from n2s.engineer.engine import designer_label_ok, policy_labels


def test_fully_differential_amp_has_plus_input_and_minus_output_on_top():
    ports = ["d1", "vdd", "vinn", "vinp", "vss", "vbiasn", "vbiasp1", "vbiasp2", "voutn", "voutp"]
    s = cell_symbol("telescopic_ota", ports)
    assert s.shape == "amp"
    assert s.pins["vinp"][1] < s.pins["vinn"][1]          # '+' input above '-'
    assert s.pins["voutn"][1] < s.pins["voutp"][1]        # '-' output above '+': the top path inverts
    assert s.pin_signs == {"vinp": "+", "vinn": "-"}      # the named pair carries its marks beside the bias input


def test_fd_order_also_when_declared_the_other_way():
    s = cell_symbol("fd_amp", ["inp", "inn", "outp", "outn", "vdd", "vss"])
    assert s.pins["inp"][1] < s.pins["inn"][1]
    assert s.pins["outn"][1] < s.pins["outp"][1]


def test_single_output_amp_keeps_declared_order():
    s = cell_symbol("OPAMP", ["inn", "inp", "out", "vdd", "vss"])
    assert s.pins["inn"][1] < s.pins["inp"][1]
    assert s.pin_signs == {"inn": "-", "inp": "+"}


def test_designer_label_convention():
    c = SimpleNamespace(ports=["vinp", "vinn", "out"], devices=[])
    assert not designer_label_ok("net4", c)
    assert not designer_label_ok("net090", c)
    assert not designer_label_ok("n12", c)
    assert designer_label_ok("vref2", c)                    # a named reference line
    assert designer_label_ok("VB1", c)
    assert designer_label_ok("clk", c)                      # a clock by name
    assert designer_label_ok("vinp", c)                     # a port split over two halves


def test_policy_labels_splits_the_plan_labels():
    c = SimpleNamespace(ports=["vin"], devices=[])
    plan = SimpleNamespace(labels=["net9", "vin", "phi1", "net43", "vbias"], devices={})
    kept, wired = policy_labels(plan, c)
    assert kept == ["vin", "phi1", "vbias"]
    assert wired == ["net9", "net43"]
