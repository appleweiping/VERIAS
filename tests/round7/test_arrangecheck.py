"""Reference-free arrangement checks (n2s.studio.arrangecheck; LLM_SPEC R2) and the learned rates behind the mirror rule.
Synthetic drawings, no xschem, no model."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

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


def test_weak_facing_relations_ask_for_mirror_images_without_a_facing():
    """Review r7-llm: a facing is claimed only where its dev rate is >= FACING_MIN_RATE. Shared gate only (56%) and
    one clock gate (29%) ask for mirror images by flipping either device; a weak pair already mirrored the other way
    is told the facing is optional. The learned conventions carry the rates the wording rests on."""
    conv = json.loads((KNOW / "learned_conventions.json").read_text())
    rates = conv["rates"]
    assert rates["sym_inward@gate_only"]["rate"] < AC.FACING_MIN_RATE <= rates["sym_inward@gate_channel"]["rate"]
    assert rates["sym_inward@clock_gate"]["rate"] < AC.FACING_MIN_RATE and rates["sym_mirrored@gate_only"]["n"] > 0
    # gate only (different drains, different sources): both gates left
    dr = drawing(mos("M1", "nmos", 0, 0, "L", "a", "NB", "x1"), mos("M2", "nmos", 40, 0, "L", "b", "NB", "x2"))
    [f] = AC.sym_neighbours(dr)
    assert f["relation"] == "gate" and AC.weak_facing(f, conv) and AC.rate_keys(f)[1] == "sym_mirrored@gate_only"
    txt = AC.finding_text(f, conv)
    assert "as mirror images (80% of" in txt and "facing either way (gates facing each other in 56% of" in txt
    assert txt.endswith("flip M1 (orient M1 gate R) or flip M2 (orient M2 gate R).")
    assert "designers draw such a pair as mirror images with the gates facing" not in txt
    assert "editor op flip M1) or flip M2 (editor op flip M2)" in AC.finding_text(f, conv, "draft")
    # the same pair on a clock gate (two clocked switches): its own rates
    ck = drawing(mos("M1", "nmos", 0, 0, "L", "a", "clk", "x1"), mos("M2", "nmos", 40, 0, "L", "b", "clk", "x2"))
    [g] = AC.sym_neighbours(ck)
    assert AC.rate_keys(g) == ("sym_inward@clock_gate", "sym_mirrored@clock_gate") and AC.weak_facing(g, conv)
    assert "(a clock gate)" in AC.finding_text(g, conv) and "facing either way" in AC.finding_text(g, conv)
    # a weak pair already mirrored, gates outward: the facing is optional
    out = drawing(mos("M1", "nmos", 0, 0, "L", "a", "NB", "x1"), mos("M2", "nmos", 40, 0, "R", "b", "NB", "x2"))
    [h] = AC.sym_neighbours(out)
    assert h["drawn"] == "outward" and "already mirror images" in AC.finding_text(h, conv)
    # a strong relation keeps its facing claim; without conventions nothing is weak (no rate to judge by)
    sg = drawing(mos("M1", "nmos", 0, 0, "L", "a", "NB", "vss"), mos("M2", "nmos", 40, 0, "L", "b", "NB", "vss"))
    [k] = AC.sym_neighbours(sg)
    assert not AC.weak_facing(k, conv) and "with the gates facing each other (72% of" in AC.finding_text(k, conv)
    assert not AC.weak_facing(f, None) and "facing each other" in AC.finding_text(f)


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


# ============================================================================================== R3 findings
from n2s.drawing import DWire  # noqa: E402


def _pair_circuit():
    """A resistively loaded NMOS differential pair: M1 / M2 on tail net t, loads R1 / R2 to vdd."""
    return Circuit("t", [Device("M1", "nmos", {"d": "o1", "g": "inp", "s": "t"}),
                         Device("M2", "nmos", {"d": "o2", "g": "inn", "s": "t"}),
                         Device("R1", "res", {"p": "vdd", "n": "o1"}), Device("R2", "res", {"p": "vdd", "n": "o2"})])


def res(name, x, y, p, n):
    return DDevice(name, "res", pins={"p": DPin("p", x, y - 10, p), "n": DPin("n", x, y + 10, n)},
                   bbox=(x - 5, y - 10, x + 5, y + 10))


def _pair_drawing(wired=True, gates=("L", "R")):
    """Loads above the pair; with wired=True the drains are wired to their loads and the sources to each other."""
    dr = drawing(mos("M1", "nmos", 0, 60, gates[0], "o1", "inp", "t"), mos("M2", "nmos", 80, 60, gates[1], "o2", "inn", "t"),
                 res("R1", 0, 20, "vdd", "o1"), res("R2", 80, 20, "vdd", "o2"))
    if wired:
        dr.wires = [DWire("o1", [(0, 30), (0, 50)]), DWire("o2", [(80, 30), (80, 50)]),
                    DWire("t", [(0, 70), (0, 80), (80, 80), (80, 70)])]
    else:
        dr.labels = [DLabel(n, x, y) for n, x, y in (("o1", 0, 30), ("o1", 0, 50), ("o2", 80, 30), ("o2", 80, 50),
                                                       ("t", 0, 70), ("t", 80, 70))]
    return dr


def test_label_only_counts_devices_reached_only_through_labels_and_the_must_fix():
    c = _pair_circuit()
    lo = AC.label_only(_pair_drawing(wired=False), c)
    assert lo["devices"] == ["M1", "M2", "R1", "R2"] and lo["eligible"] == 4 and lo["share"] == 1.0
    assert lo["nets"] == ["o1", "o2", "t"]
    assert AC.repair_finding(_pair_drawing(wired=False), c) is not None
    lo = AC.label_only(_pair_drawing(wired=True), c)
    assert lo["devices"] == [] and lo["share"] == 0.0 and AC.repair_finding(_pair_drawing(wired=True), c) is None
    # a wire on a rail never joins devices: the loads' shared vdd wire leaves them label-only on o1 / o2
    dr = _pair_drawing(wired=False)
    dr.wires = [DWire("vdd", [(0, 10), (80, 10)]), DWire("t", [(0, 70), (0, 80), (80, 80), (80, 70)])]
    lo = AC.label_only(dr, c)
    assert lo["devices"] == ["R1", "R2"] and lo["share"] == 0.5 and AC.repair_finding(dr, c) is None   # not > 0.5
    msg = AC.label_only_message(AC.label_only(_pair_drawing(wired=False), c),
                                {"distributions": {"label_only_share": {"mean": 0.0017}},
                                 "rates": {"label_only_over_half": {"k": 1, "n": 2391}}})
    assert msg.startswith("4 of 4 devices (M1, M2, R1, R2) reach every other device only through net labels")
    assert "more than half in 1 of 2391 drawings" in msg and "not yet a schematic" in msg


class _Pred:
    """A prior stand-in: M1 above R1 (y) with p 0.9, R1 left_of R2 (x) with p 0.9, M1 left_of M2 with p 0.6."""

    def predict_pairs(self, c, st=None):
        return [("M1", "R1", [0.4, 0.3, 0.3], [0.9, 0.05, 0.05]), ("R1", "R2", [0.9, 0.05, 0.05], [0.1, 0.8, 0.1]),
                ("M1", "M2", [0.6, 0.2, 0.2], [0.1, 0.8, 0.1])]


def test_prior_conflicts_only_confident_relations_read_mirror_free():
    c = _pair_circuit()
    pc = AC.prior_conflicts(_pair_drawing(), c, _Pred(), rationale=False)
    # M1 drawn below R1 against p 0.9 'above'; R1 left of R2 as predicted; M1-M2 rows agree; x of M1-M2 p 0.6 ignored
    assert pc["mirrored"] is False and pc["confident"] == 2                # p >= 0.85: M1-R1 y, R1-R2 x
    assert pc["conflicts"] == [{"a": "M1", "b": "R1", "axis": "y", "drawn": "below", "want": "above", "p": 0.9}]
    # the whole drawing mirrored left-right: x relations are read mirror-free, so no x conflict appears
    dr = _pair_drawing()
    for d in dr.devices.values():
        for p in d.pins.values():
            p.x = -p.x
        d.bbox = (-d.bbox[2], d.bbox[1], -d.bbox[0], d.bbox[3])
    pc = AC.prior_conflicts(dr, c, _Pred(), rationale=False)
    assert pc["mirrored"] is True and [x["axis"] for x in pc["conflicts"]] == ["y"]


def test_findings_suggest_operations_by_what_can_act_on_the_version():
    c = _pair_circuit()
    dr = _pair_drawing(gates=("L", "L"))                 # the pair drawn with both gates left: one mirror finding
    for mode, op in (("draft", {"op": "flip", "dev": "M2"}), ("pinned", {"op": "orient", "dev": "M2", "gate": "R"}),
                     ("engine", {"op": "orient", "dev": "M2", "gate": "R"})):
        r = AC.findings(dr, c, pred=_Pred().predict_pairs(c), mode=mode, rationale=False)
        mf = [f for f in r["findings"] if f["code"] == "mirror_same_side"]
        assert len(mf) == 1 and mf[0]["ops"] == [op] and mf[0]["devices"] == ["M1", "M2"]
        assert mf[0]["evidence"]["want"] == "outward" and mf[0]["box"] == [-10, 50, 90, 70]
        [pc] = [f for f in r["findings"] if f["code"] == "prior_conflict"]
        assert pc["evidence"] == {"axis": "y", "drawn": "below", "want": "above", "p": 0.9}
        if mode == "engine":
            assert pc["ops"] == [{"op": "relate", "a": "M1", "rel": "above", "b": "R1"}]
        elif mode == "pinned":                            # soft relations are refused on a pinned plan: place
            # R1 is in row 0, so M1 cannot go above it: R1 moves below M1 instead
            assert pc["ops"] == [{"op": "place", "dev": "R1", "row": 2, "col": 0}]
        else:
            assert pc["ops"] == [{"op": "move", "dev": "M1", "dx": 0, "dy": -80}]     # one pitch (40) above R1
            assert all(x % 10 == 0 for x in (pc["ops"][0]["dx"], pc["ops"][0]["dy"]))
        assert r["summary"]["mirror"] == 1 and r["summary"]["prior_conflicts"] == 1
    # with a drawn grid given (the pinned plan's), place targets that grid
    r = AC.findings(dr, c, pred=_Pred().predict_pairs(c), mode="pinned", rationale=False,
                    grid={"M1": (3, 0), "M2": (3, 1), "R1": (1, 0), "R2": (1, 1)})
    [pc] = [f for f in r["findings"] if f["code"] == "prior_conflict"]
    assert pc["ops"] == [{"op": "place", "dev": "M1", "row": 0, "col": 0}]
    with pytest.raises(ValueError, match="mode"):
        AC.findings(dr, c, mode="other")


def test_strip_label_only_terms_and_the_request_text():
    c = _pair_circuit()
    wide = drawing(*[mos(f"M{i}", "nmos", 40 * i, 0, "L", f"d{i}", f"g{i}", "vss") for i in range(1, 7)])
    conv = {"distributions": {"aspect@simple": {"n": 100, "p50": 1.2, "p90": 2.3}}}
    sc = AC.strip_check(wide, conv)
    assert sc["class"] == "simple" and sc["aspect"] == 6.0 and sc["flagged"] is True
    assert AC.strip_check(wide, None)["flagged"] is None and AC.size_class(26) == "complex"
    r = AC.findings(wide, None, conv=conv, mode="pinned")
    [f] = [f for f in r["findings"] if f["code"] == "strip"]
    assert "6.0 times as wide as tall" in f["message"] and "median 1.2, 90% at most 2.3" in f["message"]
    s = {"mirror": 1, "ruled": 4, "prior_conflicts": 2, "prior_confident": 4, "strip": True, "must_fix": True}
    assert AC.arrangement_term(s) == -(0.25 + 0.5 + 1.0) and AC.label_only_term(s, 4.0) == -4.0
    assert AC.label_only_term({**s, "must_fix": False}, 4.0) == 0.0 and AC.arrangement_term(None) is None
    # the request lists must-fix first and at most per_code findings of each kind
    lo = AC.findings(_pair_drawing(wired=False, gates=("L", "L")), c, mode="draft")["findings"]
    fs = lo + [{"id": f"a{10 + k}", "code": "prior_conflict", "severity": "check", "devices": ["M1", "R1"],
                "box": [0, 0, 1, 1], "message": f"m{k}", "ops": []} for k in range(8)]
    txt = AC.findings_text(fs, per_code=3).splitlines()
    assert "[label_only_device MUST FIX]" in txt[0] and "[mirror_same_side]" in txt[1]
    assert sum("[prior_conflict]" in x for x in txt) == 3 and txt[-1] == "(+5 more prior_conflict findings of lower weight)"


def test_learned_conventions_carry_the_r3_tables():
    conv = json.loads((KNOW / "learned_conventions.json").read_text())
    d = conv["distributions"]
    for cls in ("simple", "medium", "complex"):
        e = d[f"aspect@{cls}"]
        assert e["n"] > 100 and 1.0 < e["p50"] < e["p90"] <= e["max"]
    assert d["aspect@simple"]["p90"] < d["aspect@medium"]["p90"] < d["aspect@complex"]["p90"]
    lo = d["label_only_share"]
    assert lo["n"] > 2000 and lo["p90"] == 0.0 and lo["max"] < 1.0
    assert conv["rates"]["label_only_over_half"]["rate"] < 0.005        # the must-fix almost never fires on officials
