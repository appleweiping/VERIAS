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
    pid = "ag_605"                                       # the only dev-split current mirror (one family)
    assert man[pid]["split"] == "dev"
    # category rule: only current mirrors of OTHER families (v2: the original test split is development data too)
    assert all(e["category"] == "current_mirror" and e["family_id"] != man[pid]["family_id"] for e in select(pid))
    eng = Engine(root / "data/r6_bench" / pid / "input.sp", pid)
    ex = select(pid, c=eng.c, st=eng.ctx.st)
    assert len(ex) == 2 and all(e["family_id"] != man[pid]["family_id"] for e in ex)
    assert all(man[e["pair"]]["split"] in ("dev", "test") for e in ex)
    # a cell of a hierarchical design resolves to its pair (family exclusion) and is not the pair's own deck
    cell_deck = tmp_path / pid / "plan_loop_ex" / "cells" / "cellx" / "cellx.sp"
    cell_deck.parent.mkdir(parents=True)
    cell_deck.write_text("* x\n")
    assert pair_of(cell_deck) == (pid, False)
    assert pair_of(root / "data/r6_bench" / pid / "input.sp") == (pid, True)


def test_cell_rail_pins_by_connectivity():
    from types import SimpleNamespace as NS

    from n2s.engineer.cells import classify_ports

    def mos(kind, d, g, s, b):
        return NS(kind=kind, pins={"d": d, "g": g, "s": s, "b": b}, model="m")
    c = NS(devices=[mos("pmos", "d1", "d2", "vps", "vps"), mos("pmos", "d2", "d1", "vps", "vps"),
                    mos("nmos", "d1", "d2", "vgnd", "vgnd"), mos("nmos", "d2", "d1", "vgnd", "vgnd")])
    cls = classify_ports(["d1", "d2", "vps", "vgnd"], c)
    assert cls["vps"] == "supply" and cls["vgnd"] == "ground"
    c2 = NS(devices=[mos("pmos", "out", "in", "vp", "vp"), mos("nmos", "out", "in", "vn", "vn")])
    cls2 = classify_ports(["in", "out", "vp", "vn"], c2)
    assert cls2["vp"] == "supply" and cls2["vn"] == "ground" and cls2["in"] == "in" and cls2["out"] == "out"


def test_node_fed_through_a_resistor_from_an_internal_node_is_not_a_supply():
    from pathlib import Path

    from n2s.engineer.engine import Engine
    root = Path(__file__).resolve().parents[2]
    e = Engine(root / "data/r6_bench/ag_642/input.sp", "ag_642")
    assert "net42" not in e.ctx.rm.supply and "VDD" in e.ctx.rm.supply


def test_marked_picture_shares_ids_with_the_findings_list():
    from n2s.engineer.checks import findings_text, ordered_findings
    from n2s.xs.tiles import marked_svg
    rep = {"score": 3.0, "metrics": {"errors": 0, "warnings": 1, "crossings": 0, "bends": 0, "labels": 0,
                                    "width": 400, "height": 300},
           "findings": [{"rule": "R7", "severity": "info", "where": [], "msg": "jog", "kind": "jog", "cost": 0.5,
                         "at": [10.0, 20.0, 30.0, 20.0]},
                        {"rule": "R2", "severity": "warn", "where": ["vin"], "msg": "port off the edge",
                         "at": [390.0, 100.0, 400.0, 110.0]},
                        {"rule": "R7", "severity": "info", "where": [], "msg": "X", "kind": "crossing_expected",
                         "cost": 1.0, "at": [50.0, 50.0]}]}
    of = ordered_findings(rep)
    assert [i for i, _ in of] == ["F1", "F2", "F3"] and of[0][1]["severity"] == "warn"
    txt = findings_text(rep)
    assert "- F1 [warn] R2: port off the edge" in txt and "- F2 [info] R7: jog" in txt
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300" viewBox="0 0 400 300"></svg>'
    out, n = marked_svg(svg, of)
    assert n == 2 and ">F1<" in out and ">F2<" in out and ">F3<" not in out   # the expected latch X is not marked
    import re
    xs = [float(x) for x in re.findall(r'<text x="([-\d.]+)"', out)]
    assert all(4 <= x <= 400 for x in xs)                  # tags stay inside the drawing


def test_brief_branches_are_dc_paths_and_numbered_ports_pair():
    from pathlib import Path

    from n2s.engineer.analysis import brief, port_pairs
    from n2s.engineer.engine import Engine
    assert port_pairs(["in1", "in2", "out1", "out2", "net1", "net2", "VDD1", "VDD2", "a1", "a2", "a3"]) == \
        [("in1", "in2"), ("out1", "out2")]
    root = Path(__file__).resolve().parents[2]
    b = brief(Engine(root / "data/r6_bench/i2n_039/input.sp", "i2n_039"))
    assert not any("C1" in br["devices"] for br in b["data"]["current_branches"])    # no DC path through a capacitor
    assert "C1" not in b["data"]["drives_gates_of"]
    assert "not a placement" in b["text"]
