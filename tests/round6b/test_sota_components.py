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


def test_exemplar_retrieval_by_structure_fills_kinds_without_dev_families(tmp_path):
    from pathlib import Path

    from n2s.engineer.engine import Engine
    from n2s.engineer.exemplars import _manifest, pair_of, select
    root = Path(__file__).resolve().parents[2]
    man = _manifest()
    pid = "ag_605"                                       # the only dev current mirror (one family)
    assert man[pid]["split"] == "dev"
    assert select(pid) == []                             # category rule: no other family of its kind
    eng = Engine(root / "data/r6_bench" / pid / "input.sp", pid)
    ex = select(pid, c=eng.c, st=eng.ctx.st)
    assert len(ex) == 2 and all(e["family_id"] != man[pid]["family_id"] for e in ex)
    assert all(man[e["pair"]]["split"] == "dev" for e in ex)
    # a cell of a hierarchical design resolves to its pair (family exclusion) and is not the pair's own deck
    cell_deck = tmp_path / pid / "plan_loop_ex" / "cells" / "cellx" / "cellx.sp"
    cell_deck.parent.mkdir(parents=True)
    cell_deck.write_text("* x\n")
    assert pair_of(cell_deck) == (pid, False)
    assert pair_of(root / "data/r6_bench" / pid / "input.sp") == (pid, True)
