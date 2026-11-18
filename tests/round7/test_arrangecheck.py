"""Reference-free arrangement checks (n2s.studio.arrangecheck; LLM_SPEC R2) and the learned rates behind the mirror rule.
Synthetic drawings, no xschem, no model."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import DDevice, DLabel, Drawing, DPin  # noqa: E402
from n2s.netlist import Circuit, Device  # noqa: E402
from n2s.studio import arrangecheck as AC  # noqa: E402

KNOW = ROOT / "src/n2s/studio/knowledge"


def mos(name, kind, x, y, gate, d, g, s, sideways=False):
    """A transistor centred at (x, y): drain up, source down, the gate on side `gate` ('L' / 'R'); sideways: the
    channel horizontal (drain left, source right, gate below)."""
    if sideways:
        pins = {"d": DPin("d", x - 10, y, d), "s": DPin("s", x + 10, y, s), "g": DPin("g", x, y + 10, g)}
    else:
        gx = x - 10 if gate == "L" else x + 10
        pins = {"d": DPin("d", x, y - 10, d), "s": DPin("s", x, y + 10, s), "g": DPin("g", gx, y, g)}
    return DDevice(name, kind, pins=pins, bbox=(x - 10, y - 10, x + 10, y + 10))


def drawing(*devs, labels=()):
    return Drawing("t", devices={d.name: d for d in devs}, labels=list(labels))


def test_shared_gate_pair_drawn_same_side_is_flagged_with_one_flip():
    # a mirror: M1 / M2 on gate net NB and source VSS, both gates left -> gates face each other: flip M1 to R
    dr = drawing(mos("M1", "nmos", 0, 0, "L", "a", "NB", "vss"), mos("M2", "nmos", 40, 0, "L", "b", "NB", "vss"))
    [f] = AC.sym_neighbours(dr)
    assert (f["a"], f["b"], f["relation"], f["drawn"], f["want"]) == ("M1", "M2", "gate+channel", "same", "inward")
    assert f["flip"] == ["M1"] and f["orient"] == {"M1": "R", "M2": "L"}
    txt = AC.finding_text(f, {"rates": {"sym_inward@gate_channel": {"rate": 0.72, "n": 180}}})
    assert "M1 and M2 share gate net NB" in txt and "both gates left" in txt
    assert "facing each other (72% of 180 dev cases)" in txt and txt.endswith("flip M1 (orient M1 gate R).")


def test_diff_pair_faces_outward_and_rail_only_pairs_have_no_rule():
    # a differential pair on tail net t drawn inward -> outward: both flip; a pair sharing only ground: no rule
    dp = drawing(mos("M1", "nmos", 0, 0, "R", "o1", "inp", "t"), mos("M2", "nmos", 40, 0, "L", "o2", "inn", "t"))
    [f] = AC.sym_neighbours(dp)
    assert (f["relation"], f["drawn"], f["want"], sorted(f["flip"])) == ("channel", "inward", "outward", ["M1", "M2"])
    rail = drawing(mos("M1", "nmos", 0, 0, "L", "o1", "a", "gnd"), mos("M2", "nmos", 40, 0, "L", "o2", "b", "gnd"))
    [e] = AC.neighbour_pairs(rail)
    assert e["relation"] == "rail" and e["want"] is None and AC.sym_neighbours(rail) == []
    # drawn as the rule asks: nothing to report
    ok = drawing(mos("M1", "nmos", 0, 0, "L", "o1", "inp", "t"), mos("M2", "nmos", 40, 0, "R", "o2", "inn", "t"))
    assert AC.sym_neighbours(ok) == []


def test_cross_coupled_and_series_relations():
    xc = drawing(mos("M1", "nmos", 0, 0, "L", "x", "y", "t"), mos("M2", "nmos", 40, 0, "L", "y", "x", "t"))
    [f] = AC.sym_neighbours(xc)
    assert f["relation"] == "cross_coupled" and f["want"] == "inward"
    se = drawing(mos("M1", "nmos", 0, 0, "L", "a", "c1", "m"), mos("M2", "nmos", 40, 0, "L", "m", "c2", "b"))
    [e] = AC.neighbour_pairs(se)
    assert e["relation"] == "series" and e["want"] is None


def test_neighbours_are_per_kind_rows_and_skip_sideways_or_stacked_devices():
    dr = drawing(mos("M1", "nmos", 0, 0, "L", "a", "NB", "vss"),
                 mos("P1", "pmos", 20, 0, "L", "a", "NB", "vdd"),          # another kind between: still neighbours
                 mos("M2", "nmos", 40, 0, "L", "b", "NB", "vss"),
                 mos("M3", "nmos", 0, 60, "L", "c", "NB", "vss"),          # another row
                 mos("M4", "nmos", 80, 0, "L", "d", "NB", "vss", sideways=True))
    pairs = AC.neighbour_pairs(dr)
    assert [(e["a"], e["b"]) for e in pairs] == [("M1", "M2")]
    assert AC.gate_side(dr.devices["M4"]) is None


def test_conflicting_pairs_keep_the_sides_already_drawn_right():
    # M1-M2 already face each other (M2 gate L); M2-M3 also share the gate but M3 is drawn left too: making M2-M3
    # face each other would need M2 gate R, which breaks M1-M2: reported as a conflict, never flipped
    dr = drawing(mos("M1", "nmos", 0, 0, "R", "a", "NB", "vss"), mos("M2", "nmos", 40, 0, "L", "b", "NB", "vss"),
                 mos("M3", "nmos", 80, 0, "L", "c", "NB", "vss"))
    rep = AC.sym_report(dr)
    assert rep["findings"] == [] and [(c["a"], c["b"]) for c in rep["conflicts"]] == [("M2", "M3")]
    assert rep["conflicts"][0]["clash"] == {"M2": "L"}


def test_circuit_nets_take_precedence_and_rails_include_drawn_markers():
    dr = drawing(mos("M1", "nmos", 0, 0, "L", "a", "x", "s1"), mos("M2", "nmos", 40, 0, "L", "b", "y", "s1"),
                 labels=[DLabel("s1", 0, 10, kind="ground")])
    assert AC.neighbour_pairs(dr)[0]["relation"] == "rail"           # s1 carries a ground marker: a rail
    c = Circuit("t", [Device("M1", "nmos", {"d": "a", "g": "NB", "s": "s1", "b": "s1"}),
                      Device("M2", "nmos", {"d": "b", "g": "NB", "s": "s1", "b": "s1"})])
    assert AC.neighbour_pairs(dr, c)[0]["relation"] == "gate+channel"   # the deck says they share the gate


def test_mirror_plan_sets_only_the_flipped_gate_sides():
    f = {"flip": ["M1"], "orient": {"M1": "R", "M2": "L"}}
    plan = {"rows": {"M1": 0, "M2": 0}, "orient": {"M1": {"gate": "L", "flip_v": True}, "M2": {"gate": "L"}}}
    p2, applied = AC.mirror_plan(plan, [f])
    assert applied == {"M1": "R"} and p2["orient"]["M1"] == {"gate": "R", "flip_v": True}
    assert p2["orient"]["M2"] == {"gate": "L"} and plan["orient"]["M1"]["gate"] == "L"      # the input is untouched
    p3, applied3 = AC.mirror_plan({"rows": {"M1": 0}}, [f])
    assert applied3 == {"M1": "R"} and p3["orient"] == {"M1": {"gate": "R"}}


def test_learned_conventions_carry_the_mirror_rates_for_h37():
    from n2s.studio.brief import render_rules

    conv = json.loads((KNOW / "learned_conventions.json").read_text())
    r = conv["rates"]
    for k in ("sym_inward@shared_gate", "sym_inward@gate_channel", "sym_inward@gate_only", "sym_inward@cross_coupled",
              "sym_outward@shared_channel", "sym_outward@rail_only", "sym_mirrored@shared_gate"):
        assert r[k]["n"] > 50 and 0 < r[k]["rate"] < 1, k
    assert r["sym_inward@shared_gate"]["n"] == r["sym_inward@gate_channel"]["n"] + r["sym_inward@gate_only"]["n"]
    assert r["sym_outward@shared_channel"]["rate"] > 0.6 > r["sym_outward@rail_only"]["rate"]
    txt = render_rules("({{pct:rates.sym_inward@shared_gate}}, {{pct:rates.sym_outward@shared_channel}})", conv)
    assert "{{" not in txt and "%" in txt
    for rel in AC.RULE_ORDER:                      # every rule relation has its rate in the knowledge file
        assert AC.RATE_KEY[rel] in r
