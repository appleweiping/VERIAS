"""Round 7: DF-X official-drawing fidelity suite (src/n2s/fidelity.py)."""
from __future__ import annotations

import gzip
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import DDevice, DLabel, DPin, Drawing, DWire  # noqa: E402
from n2s.fidelity import (  # noqa: E402
    adjusted_rand_index, best_score, compactness, content_free_baseline, correspond, correspond_info,
    kendall_tau_b, mirror_drawing, net_map, random_baseline, score,
)

U = 10.0


# ---------------------------------------------------------------------------------------------- builders
def mos(name, kind, cx, cy, nets, gate="L", drain_up=None, body=False):
    """MOS centred at (cx, cy): gate lead 2 grid to one side, channel 1 grid to the other, d/s 3 grid up/down."""
    if drain_up is None:
        drain_up = kind == "nmos"
    sg = -1 if gate == "L" else 1
    chx = cx - sg * U
    gy = cy
    dy = cy - 3 * U if drain_up else cy + 3 * U
    sy = cy + 3 * U if drain_up else cy - 3 * U
    pins = {"d": DPin("d", chx, dy, nets["d"]), "g": DPin("g", cx + sg * 2 * U, gy, nets["g"]),
            "s": DPin("s", chx, sy, nets["s"])}
    if body:
        pins["b"] = DPin("b", cx - sg * 2 * U, cy, nets["b"])
    return DDevice(name, kind, cx, cy, pins=pins, bbox=(cx - 2 * U, cy - 3 * U, cx + 2 * U, cy + 3 * U))


def two(name, kind, cx, cy, p, n, vertical=True, roles=("p", "n")):
    a, b = roles
    if vertical:
        pins = {a: DPin(a, cx, cy - 3 * U, p), b: DPin(b, cx, cy + 3 * U, n)}
        box = (cx - U, cy - 3 * U, cx + U, cy + 3 * U)
    else:
        pins = {a: DPin(a, cx - 3 * U, cy, p), b: DPin(b, cx + 3 * U, cy, n)}
        box = (cx - 3 * U, cy - U, cx + 3 * U, cy + U)
    return DDevice(name, kind, cx, cy, pins=pins, bbox=box)


def drawing(name, devs, wires=(), junctions=(), labels=()):
    d = Drawing(name=name, unit=U)
    for dev in devs:
        d.devices[dev.name] = dev
    d.wires = [DWire(n, [tuple(p) for p in pts]) for n, pts in wires]
    d.junctions = list(junctions)
    d.labels = [DLabel(n, x, y, k, n) for n, x, y, k in labels]
    return d


def ota5(single_ended=True, body=False):
    """Clean 5T OTA (single-ended mirror load) or its fully symmetric variant (PMOS loads biased by vbp)."""
    lo, ro = ("x", "out") if single_ended else ("outm", "outp")
    lg = "x" if single_ended else "vbp"
    devs = [
        mos("M3", "pmos", 10, 0, {"d": lo, "g": lg, "s": "vdd", "b": "vdd"}, gate="R", body=body),
        mos("M4", "pmos", 90, 0, {"d": ro, "g": lg, "s": "vdd", "b": "vdd"}, gate="L", body=body),
        mos("M1", "nmos", -10, 80, {"d": lo, "g": "inp", "s": "tail", "b": "gnd"}, gate="L", body=body),
        mos("M2", "nmos", 110, 80, {"d": ro, "g": "inm", "s": "tail", "b": "gnd"}, gate="R", body=body),
        mos("M5", "nmos", 40, 170, {"d": "tail", "g": "vb", "s": "gnd", "b": "gnd"}, gate="L", body=body),
    ]
    wires = [
        (lg, [(30, 0), (70, 0)]),
        (lo, [(0, 30), (0, 50)]),
        (ro, [(100, 30), (100, 50)]),
        ("vdd", [(0, -30), (0, -40), (100, -40), (100, -30)]),
        ("tail", [(0, 110), (0, 120), (100, 120), (100, 110)]),
        ("tail", [(50, 120), (50, 140)]),
        ("gnd", [(50, 200), (50, 210)]),
        ("inp", [(-30, 80), (-50, 80)]),
        ("inm", [(130, 80), (150, 80)]),
        ("vb", [(20, 170), (0, 170)]),
        (ro, [(100, 40), (140, 40)]),
    ]
    junctions = [(50, 120, "tail"), (100, 40, ro)]
    labels = [("vdd", 50, -40, "power"), ("gnd", 50, 210, "ground"), ("inp", -50, 80, "port"),
              ("inm", 150, 80, "port"), ("vb", 0, 170, "port"), (ro, 140, 40, "port")]
    if single_ended:
        wires += [("x", [(50, 0), (50, 40), (0, 40)])]
        junctions += [(50, 0, "x"), (0, 40, "x")]
    else:
        wires += [("vbp", [(50, 0), (50, -20)]), ("outm", [(0, 40), (-40, 40)])]
        junctions += [(50, 0, "vbp"), (0, 40, "outm")]
        labels += [("vbp", 50, -20, "port"), ("outm", -40, 40, "port")]
    return drawing("ota5" if single_ended else "ota5_sym", devs, wires, junctions, labels)


def ladder(n_rows=3, n_cols=4, seed=7):
    """A chain of common-source stages on a grid (no automorphisms), ports at both ends, alternating gate sides."""
    rng = random.Random(seed)
    order = list(range(n_rows * n_cols))
    rng.shuffle(order)                                     # placement order != name order
    devs = []
    for k, i in enumerate(order):
        r, c = divmod(k, n_cols)
        kind = "nmos" if (i % 3) else "pmos"
        rail = "gnd" if kind == "nmos" else "vdd"
        devs.append(mos(f"M{i + 1:02d}", kind, c * 80, r * 100,
                        {"d": f"n{i + 1}", "g": f"n{i}", "s": rail, "b": rail}, gate="L" if c % 2 == 0 else "R"))
    last = n_rows * n_cols
    labels = [("n0", -60, 100, "port"), (f"n{last}", (n_cols - 1) * 80 + 60, 100, "port")]
    return drawing("ladder", devs, labels=labels)


def renamed(d: Drawing, prefix="X"):
    m = {n: f"{prefix}{i}" for i, n in enumerate(sorted(d.devices, reverse=True))}
    out = Drawing(name=d.name + "#ren", unit=d.unit, wires=list(d.wires), junctions=list(d.junctions),
                  labels=list(d.labels))
    for n, dev in d.devices.items():
        out.devices[m[n]] = DDevice(m[n], dev.kind, dev.x, dev.y, dev.rot, dev.mirror, dict(dev.pins), dev.bbox)
    return out, m


# ---------------------------------------------------------------------------------------------- statistics
def test_kendall_and_ari_basics():
    assert kendall_tau_b([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)
    assert kendall_tau_b([3, 2, 1], [1, 2, 3]) == pytest.approx(-1.0)
    assert kendall_tau_b([1, 2, 3], [0, 0, 0]) is None
    assert kendall_tau_b([0, 0, 0], [1, 2, 3]) == 0.0
    assert adjusted_rand_index([0, 0, 1, 1], [5, 5, 7, 7]) == pytest.approx(1.0)
    assert adjusted_rand_index([0, 0, 0], [1, 1, 1]) == 1.0


# ---------------------------------------------------------------------------------------------- correspondence
def test_identical_drawings_score_one():
    for ref in (ota5(), ota5(single_ended=False), ladder()):
        s = best_score(ref, ref)
        assert s["matched"] and s["identity"] and s["map_index"] == 0
        assert s["DF_X"] == pytest.approx(1.0)
        assert s["procrustes"] == pytest.approx(0.0, abs=1e-9) and s["pck50"] == 1.0
        assert s["crossings_ratio"] == 1.0 and s["bends_ratio"] == 1.0


def test_single_ended_ota_has_only_identity():
    maps = correspond(ota5(), ota5())
    assert maps == [{n: n for n in ota5().devices}]


def test_symmetric_ota_automorphism():
    ref = ota5(single_ended=False)
    info = correspond_info(ref, ref)
    maps = info["maps"]
    assert len(maps) >= 2
    assert maps[0] == {n: n for n in ref.devices}                    # identity first
    swap = {"M1": "M2", "M2": "M1", "M3": "M4", "M4": "M3", "M5": "M5"}
    assert swap in maps
    assert info["mode"] == "exact"


def test_renamed_candidate_is_matched():
    ref = ota5()
    cand, m = renamed(ref)
    maps = correspond(cand, ref)
    assert maps == [{v: k for k, v in m.items()}]
    s = best_score(cand, ref)
    assert not s["identity"] and s["DF_X"] == pytest.approx(1.0)


def test_non_isomorphic_is_unmatched():
    ref = ota5()
    cand = ota5()
    cand.devices["M5"].pins["g"].net = "inp"                     # different connectivity
    assert correspond(cand, ref) == []
    s = best_score(cand, ref)
    assert s["matched"] is False and s["DF_X"] is None


def test_large_automorphism_groups_and_wl_blind_pairs():
    import time
    # ten identical resistors in parallel: 10! automorphisms, enumeration capped at max_maps
    par = drawing("par", [two(f"R{i}", "res", i * 40, 0, "a", "b") for i in range(10)])
    t = time.time()
    maps = correspond(par, par, max_maps=64)
    assert len(maps) == 64 and len({tuple(sorted(m.items())) for m in maps}) == 64
    assert maps[0] == {n: n for n in par.devices}
    # a ring of six resistors vs two rings of three: colour refinement alone cannot tell them apart
    ring6 = drawing("r6", [two(f"R{i}", "res", i * 40, 0, f"n{i}", f"n{(i + 1) % 6}") for i in range(6)])
    ring33 = drawing("r33", [two(f"R{i}", "res", i * 40, 0, f"n{i}", f"n{(i + 1) % 3 + 3 * (i // 3)}")
                             for i in range(6)])
    assert correspond(ring6, ring33) == [] and correspond(ring33, ring6) == []
    assert len(correspond(ring6, ring6)) == 12                      # dihedral group of the hexagon
    assert time.time() - t < 10


def test_body_rule_and_ds_swap():
    ref = ota5(body=True)
    cand = ota5(body=False)
    assert correspond(cand, ref)                                  # bodies ignored: one side lacks them
    # drain/source swapped on M5 (pin named d at the source position): still isomorphic, orientation still agrees
    cand2 = ota5()
    p = cand2.devices["M5"].pins
    p["d"], p["s"] = DPin("d", 50, 200, "gnd"), DPin("s", 50, 140, "tail")
    s = best_score(cand2, ota5())
    assert s["matched"] and s["orient"] == pytest.approx(1.0) and s["DF_X"] == pytest.approx(1.0)


def _rename_nets(d: Drawing, m: dict) -> Drawing:
    out = Drawing.from_dict(d.to_dict())
    for dev in out.devices.values():
        for pin in dev.pins.values():
            pin.net = m.get(pin.net, pin.net)
    for w in out.wires:
        w.net = m.get(w.net, w.net)
    for lab in out.labels:
        lab.net = m.get(lab.net, lab.net)
    out.junctions = [(x, y, m.get(n, n)) for x, y, n in out.junctions]
    return out


def test_marker_classes_and_fallback():
    ref = ota5()
    # rename the rails so that only markers (not names) tell the classes
    cand = _rename_nets(ota5(), {"vdd": "top", "gnd": "bot"})
    info = correspond_info(cand, ref)
    assert info["maps"] and info["mode"] == "exact"
    nm = net_map(cand, ref, info["maps"][0])
    assert nm["top"] == "vdd" and nm["bot"] == "gnd"
    # without markers only the reference tells the classes: the compatible tier matches the unmarked nets
    cand.labels = []
    info = correspond_info(cand, ref)
    assert info["maps"] and info["mode"] == "compatible"
    assert net_map(cand, ref, info["maps"][0])["top"] == "vdd"


def _cs_amp(src_rail, res_rail, markers):
    """Common-source stage: M1 (d=out, g=in, s=src_rail) with R1 from res_rail to out."""
    labels = [("in", -20, 60, "port"), ("out", 40, 30, "port")]
    labels += [(n, 10, y, k) for n, y, k in markers]
    return drawing("cs", [mos("M1", "nmos", 0, 60, {"d": "out", "g": "in", "s": src_rail}),
                          two("R1", "res", 10, 0, res_rail, "out")], labels=labels)


def test_swapped_rails_are_unmatched():
    """Ground and supply classes are kept in every tier: a candidate with the rails swapped is another circuit."""
    ref = _cs_amp("gnd", "vdd", [("vdd", -30, "power"), ("gnd", 90, "ground")])
    bad = _cs_amp("vdd", "gnd", [("gnd", -30, "ground"), ("vdd", 90, "power")])
    assert correspond(bad, ref) == [] and correspond_info(bad, ref)["mode"] is None
    s = best_score(bad, ref)
    assert s["matched"] is False and s["DF_X"] is None
    # the same swap with anonymous rail names but markers telling the classes: still unmatched
    anon = _rename_nets(bad, {"vdd": "n1", "gnd": "n2"})
    assert correspond(anon, ref) == []
    # one side without any rail evidence: the compatible tier may match it
    blank = _rename_nets(_cs_amp("gnd", "vdd", []), {"vdd": "n1", "gnd": "n2"})
    info = correspond_info(blank, ref)
    assert info["mode"] == "compatible" and info["maps"] == [{"M1": "M1", "R1": "R1"}]
    assert net_map(blank, ref, info["maps"][0]) == {"n1": "vdd", "n2": "gnd", "in": "in", "out": "out"}
    assert best_score(ref, ref)["corr_mode"] == "exact"


def _tgate(na, nb):
    """Transmission gate between ports na (left) and nb (right): its two ends are twin nets."""
    mn = DDevice("MN", "nmos", 50, 60, pins={"d": DPin("d", 80, 60, nb), "s": DPin("s", 20, 60, na),
                                             "g": DPin("g", 50, 90, "ctl")}, bbox=(20, 40, 80, 90))
    mp = DDevice("MP", "pmos", 50, 0, pins={"d": DPin("d", 80, 0, nb), "s": DPin("s", 20, 0, na),
                                            "g": DPin("g", 50, -30, "ctlb")}, bbox=(20, -30, 80, 20))
    return drawing("tg", [mn, mp],
                   wires=[(na, [(20, 0), (20, 60)]), (na, [(20, 30), (-20, 30)]), (nb, [(80, 0), (80, 60)]),
                          (nb, [(80, 30), (120, 30)])],
                   junctions=[(20, 30, na), (80, 30, nb)],
                   labels=[(na, -20, 30, "port"), (nb, 120, 30, "port"), ("ctl", 50, 90, "port"),
                           ("ctlb", 50, -30, "port")])


def test_twin_nets_take_the_best_completion():
    ref = _tgate("A", "B")
    cand = _tgate("zz", "aa")                      # the same picture, only the net names differ
    info = correspond_info(cand, ref)
    assert info["maps"] == [{"MN": "MN", "MP": "MP"}] and len(info["free_nets"][0]) == 1
    s = best_score(cand, ref)
    assert s["DF_X"] == pytest.approx(1.0) and s["port_side"] == 1.0
    assert s["net_map"]["zz"] == "A" and s["net_map"]["aa"] == "B" and s["n_twin_cells"] == 1
    assert net_map(cand, ref, {"MN": "MN", "MP": "MP"}) == {"zz": "A", "aa": "B", "ctl": "ctl", "ctlb": "ctlb"}
    assert score(cand, ref, {"MN": "MN", "MP": "MP"})["DF_X"] == pytest.approx(1.0)
    # names that already match keep the identity completion
    assert best_score(ref, ref)["net_map"]["A"] == "A"


def _cdac(order, n=8):
    devs = []
    for slot, i in enumerate(order):
        x = slot * 60
        devs.append(two(f"C{i}", "cap", x, 0, "top", f"b{i}"))
        devs.append(mos(f"S{i}", "nmos", x + 10, 90, {"d": f"b{i}", "g": "clk", "s": "gnd"}))
    labels = [("top", -60, -30, "port"), ("clk", -60, 90, "port"), ("gnd", 0, 140, "ground")]
    return drawing("cdac", devs, labels=labels)


def test_large_automorphism_group_uses_geometry():
    """8 interchangeable branches (8! automorphisms, more than max_maps): the geometrically nearest map is tried."""
    ref = _cdac(list(range(8)))
    cand = _cdac([4, 5, 6, 7, 0, 1, 2, 3])        # the identical picture, branches named in another order
    s = best_score(cand, ref)
    assert s["n_maps"] == 64 and s["DF_X"] == pytest.approx(1.0)
    assert s["procrustes"] == pytest.approx(0.0, abs=1e-9) and s["pck50"] == 1.0
    assert s["dmap"]["C0"] == "C4" and s["dmap"]["S7"] == "S3"
    # for its mirror image, the map nearest to the mirrored geometry is among the first maps (mirror-guided search)
    mir = mirror_drawing(cand)
    order = [4, 5, 6, 7, 0, 1, 2, 3]
    by_slot = {**{f"C{i}": f"C{k}" for k, i in enumerate(order)}, **{f"S{i}": f"S{k}" for k, i in enumerate(order)}}
    assert correspond_info(mir, ref)["maps"].index(by_slot) == 2     # identity, direct-nearest, mirror-nearest
    m = best_score(mir, ref)
    assert m["tau_x_abs"] == pytest.approx(1.0) and m["orient_inv"] == 1.0 and m["port_side_mirror"] == 1.0
    assert m["DF_X"] > 0.95                                         # port_side is not mirror-invariant
    assert score(mir, ref, by_slot)["procrustes"] == pytest.approx(0.0, abs=1e-6)


def test_signal_net_renaming_is_invariant():
    """The anonymised condition: renaming signal nets never changes the score of an identical picture."""
    for ref in (ota5(), ota5(single_ended=False), _tgate("A", "B"), ladder()):
        nets = sorted({n for n in ref.nets() if n not in ("vdd", "gnd")})
        m = {n: f"q{len(nets) - i:03d}" for i, n in enumerate(nets)}       # reversed name order
        s = best_score(_rename_nets(ref, m), ref)
        assert s["matched"] and s["DF_X"] == pytest.approx(1.0), ref.name


def test_blank_wire_nets_are_resolved():
    """A drawing read back without wire nets (as draw.io files from Weave) scores like the named one."""
    ref = ota5()
    ref.devices["M6"] = two("M6", "res", -60, 170, "vb", "gnd")
    ref.wires += [DWire("gnd", [(-60, 200), (-60, 210)])]
    ref.labels += [DLabel("vb", -60, 140, "net", "vb"), DLabel("gnd", -60, 210, "ground", "gnd")]
    blank = Drawing.from_dict(ref.to_dict())
    for w in blank.wires:
        w.net = ""
    blank.junctions = [(x, y, "") for x, y, _n in blank.junctions]
    for lab in blank.labels:
        if lab.kind == "ground":
            lab.net = ""
    s, s0 = best_score(blank, ref), best_score(ref, ref)
    assert s["DF_X"] == pytest.approx(1.0)
    assert s["bends_cand"] == s0["bends_ref"] > 0 and s["crossings_cand"] == s0["crossings_ref"]
    assert s["label_f1"] == pytest.approx(1.0) and s["markers_cand"] == s0["markers_ref"]
    assert s["wires_unknown_cand"] == len(ref.wires) and s["wires_unresolved_cand"] == 0
    # a wire of unknown net touching two nets is a visual short: label decisions are undefined, not wrong
    short = Drawing.from_dict(blank.to_dict())
    short.wires.append(DWire("", [(-50, 80), (-50, 170), (0, 170)]))     # joins inp and vb
    s2 = best_score(short, ref)
    assert s2["wire_conflicts_cand"] == 1 and s2["label_f1"] is None and s2["label_f1_undefined"]
    assert s2["DF_X"] is not None


# ---------------------------------------------------------------------------------------------- invariances
def test_mirrored_candidate_keeps_invariant_terms():
    for ref in (ota5(), ota5(single_ended=False), ladder()):
        cand = mirror_drawing(ref)
        s = score(cand, ref, {n: n for n in ref.devices})
        assert s["tau_x"] == pytest.approx(-1.0)
        assert s["tau_x_abs"] == pytest.approx(1.0)
        assert s["orient_inv"] == pytest.approx(1.0)
        assert s["orient"] < 1.0                                  # gate sides flipped
        if s["pair_recall"] is not None:
            assert s["pair_recall"] == pytest.approx(1.0)
        assert s["procrustes"] == pytest.approx(0.0, abs=1e-6)  # reflection allowed
        assert s["row_ari"] == pytest.approx(1.0) and s["col_ari"] == pytest.approx(1.0)
        assert s["port_side_mirror"] == pytest.approx(1.0)
        assert s["DF_X"] >= 0.75
    # a symmetric circuit's mirror image is (up to the tail device) its own relabelling: the automorphism wins
    ref = ota5(single_ended=False)
    cand = mirror_drawing(ref)
    s = best_score(cand, ref)
    s_id = score(cand, ref, {n: n for n in ref.devices})
    assert s["map_index"] == 1 and s["DF_X"] > s_id["DF_X"] and s["DF_X"] >= 0.95
    assert s["port_side"] == pytest.approx(1.0) and s_id["port_side"] < 1.0


def test_pair_recall_counts_reference_pairs():
    ref = ota5()
    s = score(ref, ref, {n: n for n in ref.devices})
    assert s["n_pairs_ref"] == 2 and s["pair_recall"] == 1.0
    cand = ota5()                                                 # M2 drawn with its gate on the left: pair broken
    cand.devices["M2"] = mos("M2", "nmos", 110, 80, {"d": "out", "g": "inm", "s": "tail"}, gate="L")
    s = score(cand, ref, {n: n for n in ref.devices})
    assert s["pair_recall"] == pytest.approx(0.5)
    assert s["orient"] == pytest.approx(0.8)


def test_pair_facing_is_a_facing_aware_column_beside_pair_recall():
    """Review r7-llm: pair_recall is facing-free (a gates-inward reference pair counts when the candidate draws it
    gates-outward). pair_facing (not a DF-X term) asks for the reference's facing over its neighbour mirror pairs;
    pair_mirror_nbr counts the mirroring alone. A global left / right flip keeps every facing."""
    ref = ota5()                                    # M3 / M4 gates facing each other, M1 / M2 gates facing outward
    s = score(ref, ref, {n: n for n in ref.devices})
    assert s["n_pairs_nbr_ref"] == 2 and s["pair_facing"] == 1.0 and s["pair_mirror_nbr"] == 1.0
    m = score(mirror_drawing(ref), ref, {n: n for n in ref.devices})
    assert m["pair_facing"] == 1.0
    cand = ota5()                                   # both pairs mirrored the other way: M3 / M4 out, M1 / M2 in
    for name, kind, x, y, nets, gate in (("M3", "pmos", 10, 0, {"d": "x", "g": "x", "s": "vdd"}, "L"),
                                         ("M4", "pmos", 90, 0, {"d": "out", "g": "x", "s": "vdd"}, "R"),
                                         ("M1", "nmos", -10, 80, {"d": "x", "g": "inp", "s": "tail"}, "R"),
                                         ("M2", "nmos", 110, 80, {"d": "out", "g": "inm", "s": "tail"}, "L")):
        cand.devices[name] = mos(name, kind, x, y, nets, gate=gate)
    c = score(cand, ref, {n: n for n in ref.devices})
    assert c["pair_recall"] == 1.0 and c["pair_mirror_nbr"] == 1.0 and c["pair_facing"] == 0.0
    assert "pair_facing" not in c["df_terms"] and c["df_terms"] == s["df_terms"]
    # a pair with a transistor of its kind between them is a mirror pair for pair_recall, not a neighbour pair
    three = drawing("three", [mos("A", "nmos", 0, 0, {"d": "a", "g": "g", "s": "t"}, gate="L"),
                              mos("B", "nmos", 60, 0, {"d": "b", "g": "h", "s": "t"}, gate="L"),
                              mos("C", "nmos", 120, 0, {"d": "c", "g": "g", "s": "t"}, gate="R")])
    t = score(three, three, {n: n for n in three.devices})
    assert t["n_pairs_ref"] == 2 and t["n_pairs_nbr_ref"] == 1          # A-C and B-C mirrored; only B-C neighbours


def test_random_permutation_scores_low():
    ref = ladder()
    ident = {n: n for n in ref.devices}
    vals = [score(random_baseline(ref, seed), ref, ident)["DF_X"] for seed in range(12)]
    assert sum(vals) / len(vals) < 0.45
    assert max(vals) < 0.8
    best = [best_score(random_baseline(ref, seed), ref)["DF_X"] for seed in range(4)]
    assert all(v < 0.8 for v in best)
    cf = best_score(content_free_baseline(ref), ref)
    assert cf["matched"] and cf["DF_X"] < 0.8
    assert best_score(ref, ref)["DF_X"] == pytest.approx(1.0)


def test_label_f1_through_net_map():
    ref = ota5()
    # reference draws 'vb' as two labelled pieces: a stub at M5.g and a label next to the vb port
    ref.devices["M6"] = two("M6", "res", -60, 170, "vb", "gnd")
    ref.wires += [DWire("gnd", [(-60, 200), (-60, 210)])]
    ref.labels += [DLabel("vb", -60, 140, "net", "vb"), DLabel("gnd", -60, 210, "ground", "gnd")]
    cand, m = renamed(ref)
    s = best_score(cand, ref)
    assert s["label_f1"] == pytest.approx(1.0) and s["label_tp"] >= 1
    # candidate wires vb in one piece instead: label decision differs
    wired = renamed(ref)[0]
    wired.wires = wired.wires + [DWire("vb", [(0, 170), (0, 130), (-60, 130), (-60, 140)])]
    s2 = best_score(wired, ref)
    assert s2["label_f1"] is not None and s2["label_f1"] < s["label_f1"]


def test_wire_level_counts():
    ref = ota5()
    s = score(ref, ref, {n: n for n in ref.devices})
    assert s["crossings_ref"] == 0 and s["labels_ref"] == 0 and s["markers_ref"] == 2
    assert s["bends_ref"] >= 3
    cand = ota5()
    cand.wires.append(DWire("zz", [(25, -60), (25, 60)]))       # crosses the vdd wire and the x gate line
    s2 = score(cand, ref, {n: n for n in ref.devices})
    assert s2["crossings_cand"] >= 2 and s2["crossings_ratio"] > 1.0


def test_drawing_without_pin_nets_scores_one():
    """Nets outside the isomorphism (here: no pin nets at all) fall back to same-name nets."""
    ref = ota5()
    for dev in ref.devices.values():
        for p in dev.pins.values():
            p.net = ""
    s = best_score(ref, ref)
    assert s["matched"] and s["DF_X"] == pytest.approx(1.0) and s["port_side"] == pytest.approx(1.0)


def test_scoring_many_maps_is_fast():
    import time
    big = ladder(n_rows=10, n_cols=20)                                  # 200 devices
    t = time.time()
    s = best_score(random_baseline(big, 1), big)
    assert s["matched"] and s["DF_X"] < 0.5
    sym = ota5(single_ended=False)
    assert best_score(sym, sym, max_maps=64)["n_maps"] == 2
    assert time.time() - t < 30


# ---------------------------------------------------------------------------------------------- compactness
def test_compactness_regular_grid():
    devs = [two(f"R{i}", "res", (i % 3) * 60, (i // 3) * 60, f"a{i}", f"b{i}") for i in range(9)]
    c = compactness(drawing("grid", devs))
    assert c["pitch"] == 60.0
    assert c["util"] == pytest.approx(9 * 3600 / (200 * 200))
    assert c["nn_med"] == pytest.approx(6.0)
    assert c["strip"] == pytest.approx(1.0)
    row = compactness(drawing("row", devs[:3]))
    assert row["strip"] == pytest.approx(200 / 80)
    loose = compactness(drawing("loose", [two(f"R{i}", "res", (i % 3) * 150, (i // 3) * 150, "a", "b")
                                          for i in range(9)]))
    assert loose["util"] < 0.36 < c["util"] and loose["nn_med"] == pytest.approx(15.0)
    assert compactness(drawing("empty", []))["util"] is None


# ---------------------------------------------------------------------------------------------- serialization
def test_score_after_json_roundtrip():
    ref = ota5(single_ended=False)
    back = Drawing.from_json(ref.to_json())
    assert best_score(back, ref)["DF_X"] == pytest.approx(1.0)


# ---------------------------------------------------------------------------------------------- DF-X versions (R0)
def switch(name, cx, cy, p, n, cp=None, cn=None, vertical=False):
    """Switch with its branch p-n along one axis; with cp / cn the 4-pin xschem symbol (control across the branch),
    without them a 2-pin reference switch (Gallery symbols draw no control pins)."""
    dev = two(name, "switch", cx, cy, p, n, vertical=vertical)
    if cp is not None:
        if vertical:
            dev.pins.update({"cp": DPin("cp", cx - 2 * U, cy, cp), "cn": DPin("cn", cx + 2 * U, cy, cn)})
        else:
            dev.pins.update({"cp": DPin("cp", cx, cy - 2 * U, cp), "cn": DPin("cn", cx, cy + 2 * U, cn)})
    return dev


def sc_pair(four_pin: bool, vertical=False):
    """A switch sampling 'in' onto a capacitor (the switched-capacitor case of the R0 artefact)."""
    sw = switch("S1", 0, 0, "in", "x", *(("clk", "gnd") if four_pin else (None, None)), vertical=vertical)
    return drawing("sc", [sw, two("C1", "cap", 60, 40, "x", "gnd"), two("R1", "res", -60, 40, "in", "gnd")])


def test_v2_switch_orientation_ignores_control_pins():
    ref = sc_pair(four_pin=False)
    cand = sc_pair(four_pin=True)
    ident = {n: n for n in ref.devices}
    s = score(cand, ref, ident)
    assert s["dfx_version"] == 2 and s["orient_inv"] == pytest.approx(1.0) and s["n_orient"] == 3
    # version 1: the 4-pin switch has no descriptor, the 2-pin reference switch has one, so it never agreed
    assert s["v1"]["orient_inv"] == pytest.approx(2 / 3) and s["DF_X_v1"] < s["DF_X"]
    s1 = score(cand, ref, ident, version=1)
    assert s1["dfx_version"] == 1 and "DF_X_v1" not in s1
    assert s1["DF_X"] == pytest.approx(s["DF_X_v1"]) and s1["orient_inv"] == pytest.approx(2 / 3)
    # the branch is still an orientation: a vertical switch against a horizontal one disagrees
    assert score(sc_pair(four_pin=True, vertical=True), ref, ident)["orient_inv"] == pytest.approx(2 / 3)
    # 4-pin against 4-pin: version 1 left the switch out of the orientation terms, version 2 compares its branch
    s44 = score(cand, sc_pair(four_pin=True), ident)
    assert s44["n_orient"] == 3 and s44["v1"]["n_orient"] == 2 and s44["orient_inv"] == pytest.approx(1.0)
    # the switch's ends are matched through the net map, like a two-terminal part's
    flipped = sc_pair(four_pin=True)
    sw = flipped.devices["S1"]
    sw.pins["p"], sw.pins["n"] = DPin("p", sw.pins["n"].x, 0, "in"), DPin("n", sw.pins["p"].x, 0, "x")
    assert score(flipped, ref, ident)["orient"] == pytest.approx(2 / 3)


def test_orient_view_drops_switch_controls():
    from n2s.fidelity import orient_view
    sw = switch("S1", 0, 0, "a", "b", "c", "gnd")
    assert set(orient_view(sw).pins) == {"p", "n"} and set(sw.pins) == {"p", "n", "cp", "cn"}
    assert orient_view(sw, version=1) is sw
    m = mos("M1", "nmos", 0, 0, {"d": "d", "g": "g", "s": "s"})
    assert orient_view(m) is m
    with pytest.raises(ValueError):
        score(drawing("a", [m]), drawing("a", [m]), {"M1": "M1"}, version=3)


def vsrc_ctl(name, kind, cx, cy, p, n, cp=None, cn=None, ctl_flip=False, out_flip=False):
    """A voltage-controlled source (vccs / vcvs) with its output branch p-n vertical. With cp / cn our 4-pin symbol
    (n2s_vccs.sym: the control pins on the left, cp above cn), without them the 2-pin symbol 176 of 177 dev official
    vccs / vcvs are drawn with. ctl_flip swaps the control pins' positions, out_flip the output pins' (nets kept)."""
    dev = two(name, kind, cx, cy, p, n)
    if out_flip:
        dev.pins["p"], dev.pins["n"] = DPin("p", cx, cy + 3 * U, p), DPin("n", cx, cy - 3 * U, n)
    if cp is not None:
        ya, yb = (cy + U, cy - U) if ctl_flip else (cy - U, cy + U)
        dev.pins.update({"cp": DPin("cp", cx - 4 * U, ya, cp), "cn": DPin("cn", cx - 4 * U, yb, cn)})
    return dev


def gm_pair(kind="vccs", four_pin=True, **flips):
    """A transconductor stage: G1 drives 'out' from the control 'in' (the small-signal case of the artefact)."""
    g = vsrc_ctl("G1", kind, 0, 0, "out", "gnd", *(("in", "gnd") if four_pin else (None, None)), **flips)
    return drawing("gm", [g, two("R1", "res", 60, 0, "out", "gnd"), two("R2", "res", -60, 0, "in", "gnd")])


@pytest.mark.parametrize("kind", ["vccs", "vcvs"])
def test_v2_controlled_source_orientation_ignores_control_pins(kind):
    ref = gm_pair(kind, four_pin=False)
    ident = {n: n for n in ref.devices}
    base = score(gm_pair(kind), ref, ident)
    assert base["orient_inv"] == pytest.approx(1.0) and base["n_orient"] == 3
    # version 1: the 4-pin source has no descriptor, the 2-pin reference one has, so it never agreed
    assert base["v1"]["orient_inv"] == pytest.approx(2 / 3) and base["DF_X_v1"] < base["DF_X"]
    # a source flipped in its control pins only scores as unflipped under version 2, and is unchanged under version 1
    ctl = score(gm_pair(kind, ctl_flip=True), ref, ident)
    assert ctl["orient_inv"] == pytest.approx(1.0) and ctl["DF_X"] == pytest.approx(base["DF_X"])
    assert ctl["DF_X_v1"] == pytest.approx(base["DF_X_v1"]) and ctl["v1"]["orient_inv"] == pytest.approx(2 / 3)
    assert score(gm_pair(kind, ctl_flip=True), ref, ident, version=1)["DF_X"] == pytest.approx(base["DF_X_v1"])
    # a flip of its output pins still counts under version 2 (version 1 never saw the source)
    out = score(gm_pair(kind, out_flip=True), ref, ident)
    assert out["orient_inv"] == pytest.approx(2 / 3) and out["DF_X"] < base["DF_X"]
    assert out["DF_X_v1"] == pytest.approx(base["DF_X_v1"])
    # 4-pin against 4-pin (the one official 4-pin vcvs on dev): version 1 left the source out, version 2 compares
    # its output branch; a control flip still does not count, an output flip does
    four = gm_pair(kind)
    s44 = score(gm_pair(kind, ctl_flip=True), four, ident)
    assert s44["n_orient"] == 3 and s44["v1"]["n_orient"] == 2 and s44["orient_inv"] == pytest.approx(1.0)
    assert score(gm_pair(kind, out_flip=True), four, ident)["orient_inv"] == pytest.approx(2 / 3)
    # the scores name the version-2 definition; a version-1 score does not carry it
    assert base["dfx_control_kinds"] == ["switch", "vccs", "vcvs"]
    assert "dfx_control_kinds" not in score(gm_pair(kind), ref, ident, version=1)
    assert best_score(gm_pair(kind), ref)["dfx_control_kinds"] == ["switch", "vccs", "vcvs"]
    assert best_score(ladder(), ota5())["dfx_control_kinds"] == ["switch", "vccs", "vcvs"]      # unmatched too


def test_orient_view_drops_controls_of_switches_and_voltage_controlled_sources_only():
    from n2s.fidelity import CONTROL_PINS, orient_view
    assert CONTROL_PINS == {"switch": ("cp", "cn"), "vccs": ("cp", "cn"), "vcvs": ("cp", "cn")}
    for kind in ("vccs", "vcvs"):
        g = vsrc_ctl("G1", kind, 0, 0, "out", "gnd", "in", "gnd")
        assert set(orient_view(g).pins) == {"p", "n"} and set(g.pins) == {"p", "n", "cp", "cn"}
        assert orient_view(g, version=1) is g
        two_pin = vsrc_ctl("G2", kind, 0, 0, "out", "gnd")
        assert orient_view(two_pin) is two_pin
    for kind in ("cccs", "ccvs"):                    # current controlled: 2-pin kinds, nothing to drop
        f = two("F1", kind, 0, 0, "out", "gnd")
        assert orient_view(f) is f


def _label_case():
    """cand draws 'vb' as two labelled pieces; ref wires every net in one piece (no label nets at all)."""
    cand, ref = ota5(), ota5()
    for d in (cand, ref):
        d.devices["M6"] = two("M6", "res", -60, 170, "vb", "gnd")
        d.wires += [DWire("gnd", [(-60, 200), (-60, 210), (50, 210)])]
    cand.labels += [DLabel("vb", -60, 140, "net", "vb")]
    ref.wires += [DWire("vb", [(0, 170), (0, 130), (-60, 130), (-60, 140)])]
    return cand, ref


def test_v2_label_f1_undefined_for_empty_reference_set():
    cand, ref = _label_case()
    ident = {n: n for n in ref.devices}
    s = score(cand, ref, ident)
    assert s["label_f1"] is None and s["label_f1_undefined"] == "no label nets in ref"
    assert (s["label_tp"], s["label_fp"], s["label_fn"]) == (0, 1, 0)
    # the term leaves the mean, which is taken over the remaining terms (as for any undefined term)
    assert "label_f1" not in s["df_terms"] and len(s["df_terms"]) == 7
    assert s["DF_X"] == pytest.approx(sum(s[k] for k in s["df_terms"]) / len(s["df_terms"]))
    # version 1 scored the one drawn label as F1 = 0
    assert s["v1"]["label_f1"] == 0.0 and "label_f1" in s["v1"]["df_terms"]
    assert s["DF_X_v1"] == pytest.approx(sum(s["v1"].get(k, s.get(k)) for k in s["v1"]["df_terms"]) / 8)
    # both empty: undefined in both versions; a non-empty reference set: defined in both, and equal
    s0 = score(ref, ref, ident)
    assert s0["label_f1"] is None and s0["v1"]["label_f1"] is None and s0["DF_X"] == pytest.approx(s0["DF_X_v1"])
    back = score(ref, cand, ident)                   # reference has 'vb' as labels, the candidate wires it
    assert back["label_f1"] == 0.0 and back["v1"]["label_f1"] == 0.0 and back["DF_X"] == pytest.approx(back["DF_X_v1"])


def test_versions_agree_without_the_artefacts_and_best_score_carries_v1():
    ref = ota5()
    ref.devices["M6"] = two("M6", "res", -60, 170, "vb", "gnd")
    ref.wires += [DWire("gnd", [(-60, 200), (-60, 210)])]
    ref.labels += [DLabel("vb", -60, 140, "net", "vb"), DLabel("gnd", -60, 210, "ground", "gnd")]
    cand = renamed(ref)[0]
    s = best_score(cand, ref)
    assert s["dfx_version"] == 2 and s["DF_X"] == pytest.approx(s["DF_X_v1"]) and s["v1"]["map_index"] == s["map_index"]
    s1 = best_score(cand, ref, version=1)
    assert s1["DF_X"] == pytest.approx(s["DF_X_v1"]) and s1["dfx_version"] == 1
    c2, r2 = _label_case()
    b = best_score(c2, r2)
    assert b["matched"] and b["label_f1"] is None and b["DF_X_v1"] == pytest.approx(best_score(c2, r2, version=1)["DF_X"])
    assert best_score(ladder(), ota5())["DF_X_v1"] is None           # unmatched: None in both versions


# ---------------------------------------------------------------------------------------------- harvested Gallery IR
def _gallery_ir_files(n=3):
    root = ROOT / "data" / "external" / "gallery_ir"
    if not root.exists():
        return []
    files = sorted(list(root.rglob("*.json")) + list(root.rglob("*.json.gz")))
    return files[: max(n * 4, n)]


@pytest.mark.skipif(not _gallery_ir_files(), reason="data/external/gallery_ir not harvested")
def test_gallery_ir_self_score():
    done = 0
    for f in _gallery_ir_files():
        raw = gzip.decompress(f.read_bytes()).decode("utf-8") if f.suffix == ".gz" else f.read_text("utf-8")
        try:
            obj = json.loads(raw)
            d = Drawing.from_dict(obj.get("drawing", obj) if isinstance(obj, dict) else obj)
        except (TypeError, KeyError, ValueError):
            continue
        if len(d.devices) < 2:
            continue
        s = best_score(d, d, max_maps=16)
        assert s["matched"], f.name
        assert s["DF_X"] == pytest.approx(1.0), f.name
        done += 1
        if done == 3:
            break
    if done == 0:
        pytest.skip("no Gallery IR file with >= 2 devices")
