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
    assert info["mode"] == "names+markers"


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


def test_marker_classes_and_fallback():
    ref = ota5()
    cand = ota5()
    # rename the rails so that only markers (not names) tell the classes
    for d in (cand,):
        for dev in d.devices.values():
            for pin in dev.pins.values():
                pin.net = {"vdd": "top", "gnd": "bot"}.get(pin.net, pin.net)
        for w in d.wires:
            w.net = {"vdd": "top", "gnd": "bot"}.get(w.net, w.net)
        for lab in d.labels:
            lab.net = {"vdd": "top", "gnd": "bot"}.get(lab.net, lab.net)
    info = correspond_info(cand, ref)
    assert info["maps"] and info["mode"] == "names+markers"
    nm = net_map(cand, ref, info["maps"][0])
    assert nm["top"] == "vdd" and nm["bot"] == "gnd"
    # without markers the classes differ by name; the last mode (no classes) still matches
    cand.labels = []
    info = correspond_info(cand, ref)
    assert info["maps"] and info["mode"] == "none"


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
