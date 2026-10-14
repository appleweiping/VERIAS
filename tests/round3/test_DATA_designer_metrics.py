"""WP-I (group DATA) -- unit tests of the designer-agreement metrics (n2s.designer_metrics; I8 §4.7-4.8; METHOD_V3 §4.1
tau / MP). Pure functions on hand-made geometry: no engine, no data, no LLM. Run anywhere:
    PYTHONHASHSEED=0 python -m pytest -q tests/round3/test_DATA_designer_metrics.py
"""
from __future__ import annotations

import itertools
import random
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

from n2s import designer_metrics as M  # noqa: E402
from n2s.netlist import Circuit, Device  # noqa: E402
from n2s.schematic import Inst, Schematic, Wire  # noqa: E402
from n2s.symbols import Symbol  # noqa: E402

MOS_PINS = {"d": (40, 0), "g": (0, 30), "s": (40, 60), "b": (40, 30)}


def _sch(pos: dict, flips: dict | None = None, kind="nmos", pin_map=None) -> Schematic:
    sch = Schematic(name="t")
    for k, (x, y) in pos.items():
        sym = Symbol(kind, 40, 60, dict(MOS_PINS))
        sch.add(Inst(id=f"i_{k}", sym=sym, x=x, y=y, role="device", dev=k, label=k,
                     flipH=bool((flips or {}).get(k)), pin_map=dict(pin_map or {})))
    return sch


# ----------------------------------------------------------------------------------------------- tau-b
def test_tau_b_identity_reverse_and_ties():
    assert M.kendall_tau_b([1, 2, 3, 4], [1, 2, 3, 4]) == (1.0, 6)
    assert M.kendall_tau_b([4, 3, 2, 1], [1, 2, 3, 4]) == (-1.0, 6)
    t, n = M.kendall_tau_b([1, 1, 2], [1, 2, 3])          # one generated tie: tau-b = 2 / sqrt(2 * 3)
    assert t == pytest.approx(2 / (2 * 3) ** 0.5) and n == 2
    assert M.kendall_tau_b([1, 2, 3], [5, 5, 5]) == (None, 0)   # reference axis all level: skipped
    assert M.kendall_tau_b([7, 7, 7], [1, 2, 3]) == (0.0, 0)    # generated axis all level: 0


def test_order_agreement_of_a_drawing_with_itself_is_one_on_both_axes():
    sch = _sch({"A": (0, 0), "B": (100, 50), "C": (200, 200), "D": (50, 300)})
    r = M.order_agreement(sch, sch)
    assert r["tau_x"] == pytest.approx(1) and r["tau_y"] == pytest.approx(1) and r["tau"] == pytest.approx(1)


def test_own_slot_null_has_exact_zero_expectation():
    """I8 §4.7 a: E[tau-b] = 0 under a uniform assignment of names to the drawing's own slots, whatever the geometry
    and the ties (exhaustive over all 7! permutations)."""
    rng = random.Random(5)
    gen = {f"d{i}": (rng.choice([0, 100, 200]), rng.choice([0, 0, 60, 120])) for i in range(7)}
    ref = {f"d{i}": (rng.choice([0, 50]), rng.random() * 300) for i in range(7)}
    names = sorted(gen)
    slots = [gen[k] for k in names]
    tot = cnt = 0.0
    for perm in itertools.permutations(names):
        t = M.order_agreement_xy(dict(zip(perm, slots)), ref)["tau"]
        tot += t
        cnt += 1
    assert abs(tot / cnt) < 1e-12


def test_quantization_tolerance_makes_near_level_pairs_ties():
    a = {"A": (0, 0), "B": (100, 2), "C": (200, 300)}     # A and B level within the 5 px grid
    b = {"A": (0, 10), "B": (100, 0), "C": (200, 300)}
    r = M.order_agreement_xy(a, b, tol=5.0)
    assert r["n_pairs_y"] == 2                              # the A/B pair is tied in the generated drawing


def test_name_map_maps_renamed_drawings_back_to_reference_names():
    ref = _sch({"Mtail": (0, 200), "Minp": (-100, 100), "Minn": (100, 100)})
    gen = _sch({"M3": (0, 200), "M1": (-100, 100), "M2": (100, 100)})
    r = M.order_agreement(gen, ref, name_map={"M3": "Mtail", "M1": "Minp", "M2": "Minn"})
    assert r["n_common"] == 3 and r["tau"] == pytest.approx(1)


def test_ref_agree_kappa_reports_chance_and_kappa():
    ref = _sch({k: (i * 100, (i % 3) * 80) for i, k in enumerate("ABCDEF")})
    r = M.ref_agree_kappa(ref, ref, n_perm=200, seed=0)
    assert r["ref_agree"] == pytest.approx(1.0)
    assert 0 < r["ref_agree_chance"] < 1 and r["ref_agree_kappa"] == pytest.approx(1.0)


# ----------------------------------------------------------------------------------------------- ARI
def test_adjusted_rand_index():
    assert M.adjusted_rand_index([0, 0, 1, 1], [5, 5, 7, 7]) == pytest.approx(1.0)
    assert M.adjusted_rand_index([0, 0, 1, 1], [0, 1, 0, 1]) == pytest.approx(-0.5)
    assert M.adjusted_rand_index([0], [0]) is None


def test_grouping_ari_rows_and_columns():
    ref = _sch({"A": (0, 0), "B": (100, 0), "C": (0, 200), "D": (100, 200)})
    gen = _sch({"A": (0, 0), "B": (100, 3), "C": (0, 200), "D": (100, 203)})
    assert M.grouping_ari(gen, ref, axis=1) == pytest.approx(1.0)
    assert M.grouping_ari(gen, ref, axis=0) == pytest.approx(1.0)
    swapped = _sch({"A": (0, 0), "C": (100, 0), "B": (0, 200), "D": (100, 200)})
    assert M.grouping_ari(swapped, ref, axis=1) < 0.5


# ----------------------------------------------------------------------------------------------- mirrored pairs
def test_mirror_pairs_flipH_equals_rotated_and_flipped_symbol():
    """Pin geometry defines mirroring, so a flipH copy and an explicitly mirrored symbol give the same pair, and two
    copies drawn the same way are not a pair (I8 §4.7 c)."""
    sch = _sch({"MA": (0, 0), "MB": (100, 0), "MC": (300, 0), "MD": (400, 0)}, flips={"MB": True})
    kinds = {k: "nmos" for k in ("MA", "MB", "MC", "MD")}
    assert M.mirror_pairs_from_pins(M.pin_coords(sch), kinds) == {frozenset({"MA", "MB"})}
    mirrored_sym = Symbol("nmos_m", 40, 60, {"d": (0, 0), "g": (40, 30), "s": (0, 60), "b": (0, 30)})
    sch2 = _sch({"MA": (0, 0)})
    sch2.add(Inst(id="i_MB", sym=mirrored_sym, x=100, y=0, role="device", dev="MB", label="MB"))
    assert M.mirror_pairs_from_pins(M.pin_coords(sch2), {"MA": "nmos", "MB": "nmos"}) == {frozenset({"MA", "MB"})}


def test_mirror_pairs_are_a_matching_by_smallest_distance_and_same_kind_only():
    pins = {"A": {"d": (-20, 0), "g": (-40, 30), "s": (-20, 60)},
            "B": {"d": (20, 0), "g": (40, 30), "s": (20, 60)},
            "C": {"d": (220, 0), "g": (240, 30), "s": (220, 60)}}          # also a mirror image of A (axis x=100)
    assert M.mirror_pairs_from_pins(pins, {"A": "nmos", "B": "nmos", "C": "nmos"}) == {frozenset({"A", "B"})}
    assert M.mirror_pairs_from_pins(pins, {"A": "nmos", "B": "pmos", "C": "nmos"}) == {frozenset({"A", "C"})}
    two_t = {"R1": {"p": (0, 0), "n": (0, 60)}, "R2": {"p": (100, 0), "n": (100, 60)}}
    assert M.mirror_pairs_from_pins(two_t, {"R1": "res", "R2": "res"}) == set()
    assert M.position_pairs(two_t, {"R1": "res", "R2": "res"}) == {frozenset({"R1", "R2"})}


def test_pair_f1_and_mirror_pair_f1():
    r = M.pair_f1([("a", "b"), ("c", "d")], [("b", "a"), ("e", "f")])
    assert (r["tp"], r["fp"], r["fn"]) == (1, 1, 1) and r["f1"] == pytest.approx(0.5)
    assert M.pair_f1([], [])["f1"] is None
    sch = _sch({"MA": (0, 0), "MB": (100, 0), "MC": (300, 0)}, flips={"MB": True})
    c = Circuit("t", [Device(k, "nmos", {"d": "x", "g": "y", "s": "z", "b": "z"}) for k in ("MA", "MB", "MC")])
    r = M.mirror_pair_f1(sch, [("MA", "MB"), ("MC", "MX")], c)      # MX is not drawn: not counted as gold
    assert r["f1"] == pytest.approx(1.0) and r["fn"] == 0


def test_pin_coords_follow_pin_map():
    sch = _sch({"M1": (0, 0)}, pin_map={"d": "s", "s": "d"})       # symbol pin d carries device pin s
    p = M.pin_coords(sch)["M1"]
    assert p["s"] == (40.0, 0.0) and p["d"] == (40.0, 60.0)


# ----------------------------------------------------------------------------------------------- terminal order
def test_terminal_order_excludes_mos_bulk_but_keeps_bjt_base():
    ref = {"M1": {"d": (0, 0), "g": (-20, 30), "s": (0, 60), "b": (0, 30)}}
    gen = {"M1": {"d": (0, 0), "g": (-20, 30), "s": (0, 60), "b": (0, 100)}}   # only the bulk moved
    assert M.terminal_order_agreement(gen, ref, kinds={"M1": "nmos"}) == pytest.approx(1.0)
    ref_q = {"Q1": {"c": (0, 0), "b": (-20, 30), "e": (0, 60)}}
    gen_q = {"Q1": {"c": (0, 0), "b": (-20, 100), "e": (0, 60)}}               # base moved below the emitter
    assert M.terminal_order_agreement(gen_q, ref_q, kinds={"Q1": "npn"}) == pytest.approx(2 / 3)


def test_terminal_order_level_generated_pair_is_a_disagreement_and_none_without_pairs():
    ref = {"R1": {"p": (0, 0), "n": (0, 60)}}
    assert M.terminal_order_agreement({"R1": {"p": (0, 0), "n": (60, 0)}}, ref) == 0.0
    assert M.terminal_order_agreement({"R1": {"p": (0, 0), "n": (60, 0)}}, {"R1": {"p": (0, 0), "n": (60, 0)}}) is None


def test_default_orientation_baseline():
    ref = {"M1": {"d": (0, 0), "g": (-20, 30), "s": (0, 60)}, "M2": {"d": (100, 60), "g": (80, 30), "s": (100, 0)}}
    base = M.default_orientation_pins(ref, {"M1": "nmos", "M2": "nmos"})
    assert M.terminal_order_agreement(base, ref, kinds={"M1": "nmos", "M2": "nmos"}) == pytest.approx(0.5)


# ----------------------------------------------------------------------------------------------- label style
def test_label_decisions_and_f1():
    sch = Schematic(name="t")
    lab = Symbol("netlabel", 20, 10, {"t": (0, 10)})
    for k, net in enumerate(["vbias", "vbias", "clk", "vdd", "vdd", "x"]):
        sch.add(Inst(id=f"l{k}", sym=lab, x=10 * k, y=0, role="netlabel", net=net, label=net))
    assert M.label_decisions(sch) == {"vbias"}                    # >= 2 labels, rails excluded
    assert M.label_f1({"vbias"}, {"vbias", "clk"}) == pytest.approx((1.0, 0.5, 2 / 3))
    assert M.label_f1(set(), set()) == (1.0, 1.0, 1.0)
    assert M.label_counts({"a", "b"}, {"b", "c"}) == (1, 1, 1)


# ----------------------------------------------------------------------------------------------- conventions vs gold
OTA = [("Minp", "nmos", {"d": "x", "g": "vinp", "s": "tail", "b": "0"}),
       ("Minn", "nmos", {"d": "vout", "g": "vinn", "s": "tail", "b": "0"}),
       ("Mload1", "pmos", {"d": "x", "g": "x", "s": "vdd", "b": "vdd"}),
       ("Mload2", "pmos", {"d": "vout", "g": "x", "s": "vdd", "b": "vdd"}),
       ("Mtail", "nmos", {"d": "tail", "g": "vbn", "s": "0", "b": "0"})]


def _ota_drawing():
    c = Circuit("ota", [Device(n, k, dict(p)) for n, k, p in OTA])
    pos = {"Mload1": (0, 0), "Mload2": (100, 0), "Minp": (0, 100), "Minn": (100, 100), "Mtail": (50, 200)}
    flips = {"Mload2": True, "Minn": True}
    sch = Schematic(name="ota")
    for n, k, _ in OTA:
        pins = {"d": (40, 0), "g": (0, 30), "s": (40, 60), "b": (40, 30)} if k == "nmos" else \
               {"s": (40, 0), "g": (0, 30), "d": (40, 60), "b": (40, 30)}
        x, y = pos[n]
        sch.add(Inst(id=n, sym=Symbol(k, 40, 60, pins), x=x, y=y, role="device", dev=n, label=n, flipH=flips.get(n, False),
                     pin_map={r: r for r in pins}))
    return c, sch


def test_conventions_with_gold_call_no_generator_component(monkeypatch):
    import n2s.metrics as MET
    import n2s.recognize as RC

    def boom(*a, **k):
        raise AssertionError("generator component called")
    for mod in (MET, RC):
        for name in ("recognize", "classify_port", "upper_lower"):
            if hasattr(mod, name):
                monkeypatch.setattr(mod, name, boom)
    c, sch = _ota_drawing()
    gt = {"ports": {"vinp": "in", "vinn": "in", "vout": "out", "vbn": "bias"},
          "structures": {"mirror_pairs": [["Mload1", "Mload2"]], "diff_pairs": [["Minp", "Minn"]]}}
    r = M.conventions(sch, c, gt=gt)
    assert r["gt"] is True
    assert r["symmetry"] == pytest.approx(1.0)                # both gold pairs drawn mirror-symmetric
    assert r["pmos_above_nmos"] == pytest.approx(1.0)
    assert r["flow_down"] == pytest.approx(1.0)
    assert r["signal_flow"] is not None


def test_conventions_with_gold_detect_an_unmirrored_gold_pair():
    c, sch = _ota_drawing()
    sch.insts["Minn"].flipH = False
    gt = {"ports": {}, "structures": {"diff_pairs": [["Minp", "Minn"]]}}
    assert M.conventions(sch, c, gt=gt)["symmetry"] == 0.0


def test_flow_terminals_use_kind_and_rails_only():
    sup, gnd = {"vdd"}, {"0"}
    assert M.flow_terminals(Device("M1", "nmos", {"d": "a", "g": "b", "s": "0", "b": "0"}), sup, gnd) == ("a", "0")
    assert M.flow_terminals(Device("M2", "pmos", {"d": "a", "g": "b", "s": "vdd", "b": "vdd"}), sup, gnd) == ("vdd", "a")
    assert M.flow_terminals(Device("R1", "res", {"p": "0", "n": "a"}), sup, gnd) == ("a", "0")
    assert M.flow_terminals(Device("R2", "res", {"p": "a", "n": "b"}), sup, gnd) is None


# ----------------------------------------------------------------------------------------------- baselines
def test_content_free_layouts_cover_every_device_and_are_seeded():
    names = [f"M{i}" for i in range(7)]
    a = M.content_free_layouts(names, seed=3)
    b = M.content_free_layouts(names, seed=3)
    assert a == b and set(a) == {"random_grid", "export_order", "name_order", "export_row"}
    assert all(set(v) == set(names) for v in a.values())


def test_wired_pin_share_counts_pins_on_wires():
    from n2s.eda.xschem_read import wired_pin_share
    sch = _sch({"M1": (0, 0)})
    sch.wires.append(Wire(net="a", pts=[(40, 0), (40, -50)]))       # drain wired
    sch.wires.append(Wire(net="b", pts=[(-30, 30), (0, 30)]))       # gate wired (end point)
    assert wired_pin_share(sch) == pytest.approx(2 / 4)
