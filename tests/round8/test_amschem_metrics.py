"""AMSchem metrics (n2s.amschem_metrics) and the Core40 importer (n2s.io.amschem) on hand cases."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from n2s import amschem_metrics as M  # noqa: E402
from n2s.drawing import DDevice, DPin, Drawing, DWire  # noqa: E402
from n2s.io import amschem as A  # noqa: E402


def _mos(name, x, y, flip=False, kind="nmos"):
    gx = x + 20 if flip else x - 20
    return DDevice(name, kind, x, y, pins={"d": DPin("d", x, y - 30, "d" + name), "g": DPin("g", gx, y, "g"),
                                           "s": DPin("s", x, y + 30, "0")}, bbox=(x - 20, y - 30, x + 20, y + 30))


def _dr(*devs, wires=()):
    d = Drawing("t", unit=10.0)
    for v in devs:
        d.devices[v.name] = v
    d.wires = list(wires)
    return d


def test_count_similarity_is_the_published_formula():
    assert M.s_count(0, 0) == 1.0
    assert M.s_count(3, 1) == 1 - 2 / 3
    assert M.s_count(1, 0) == 0.0
    assert M.s_count(0, 4) == 0.0


def test_relations_and_orientation_against_the_reference():
    ref = _dr(_mos("M1", 0, 0), _mos("M2", 100, 0), _mos("M3", 0, 200))
    same = _dr(_mos("M1", 0, 0), _mos("M2", 140, 10), _mos("M3", 10, 260))
    s = M.scores(same, ref)
    assert s["n_pairs"] == 3 and s["S_rel"] == 1.0 and s["S_orient"] == 1.0
    swapped = _dr(_mos("M1", 100, 0), _mos("M2", 0, 0, flip=True), _mos("M3", 0, 200))
    s = M.scores(swapped, ref)
    # M1-M2 reversed; M1-M3: M3 below M1 along the dominant axis in both; M2-M3: ref below, cand below
    assert s["S_rel"] == 2 / 3
    assert s["S_orient"] == 2 / 3                       # M2's gate on the other side


def test_wire_through_an_unrelated_body_is_an_overlap_and_invalidates():
    ref = _dr(_mos("M1", 0, 0))
    cand = _dr(_mos("M1", 0, 0), wires=[DWire("other", [(-60, 0), (60, 0)])])
    s = M.scores(cand, ref, deliverable=True)
    assert s["R_overlap"] >= 1 and not s["valid_amschem"]
    agg = M.aggregate([s, M.scores(ref, ref, True), None])
    assert agg["n"] == 3 and agg["valid"] == 1 / 3
    assert agg["S_rel"] == 0.0                         # single-device drawings have no pair: counted 0
    assert agg["S_orient"] == 1 / 3                     # only the valid output counts; invalid and failed are 0


def test_spectre_to_spice_renames_cards_and_puts_blackboxes_first():
    scs = A.read_scs("subckt top VDD VSS out\n  PMO (out g VDD VDD) pmos\n  U1 (out a b) opamp\n"
                     "  U2 (a b) opamp\n  SRE (out VSS) capacitor\n  R1 (a VSS) resistor\nends top\n")
    deck, ren, bb = A.to_spice(scs)
    assert ren == {"PMO": "MPMO", "U1": "XU1", "U2": "XU2", "SRE": "CSRE", "R1": "R1"}
    assert bb == {"opamp": [2, 3]}
    lines = deck.splitlines()
    assert lines.index(".subckt opamp_2 p0 p1") < lines.index(".subckt top VDD VSS out")
    assert "XU1 out a b opamp_3" in lines and "XU2 a b opamp_2" in lines and "MPMO out g VDD VDD pmos" in lines


def test_reference_pins_take_the_netlist_roles_and_correspond():
    scs = A.read_scs("subckt top VDD VSS\n  M1 (d g VSS VSS) nmos\n  Q1 (d b VSS) npn\nends top\n")
    deck, ren, _ = A.to_spice(scs)
    from n2s.bench7 import load_design
    circ = load_design(deck, "top", flatten=False)
    kinds = {d.name: (d.kind, len(d.pins)) for d in circ.devices}
    ir = {"meta": {"name": "t"}, "instances": [
        {"instance_id": "M1", "kind": "nmos", "template_symbol": "nmos", "bbox": {"x": 0, "y": 0, "width": 40,
         "height": 60}, "orientation": 0, "mirror": False, "ports": [
            {"terminal_id": "drain", "x": 30, "y": 0, "net": "d"}, {"terminal_id": "gate", "x": 0, "y": 30, "net": "g"},
            {"terminal_id": "source", "x": 30, "y": 60, "net": "VSS"}],
         "electrical": {"order": ["drain", "gate", "source"], "implicit_body": "VSS", "model": "nmos"}},
        {"instance_id": "Q1", "kind": "unknown_device", "template_symbol": "npn", "bbox": {"x": 100, "y": 0,
         "width": 40, "height": 60}, "orientation": 0, "mirror": False, "ports": [
            {"terminal_id": "conn0", "x": 130, "y": 0, "net": "d"}, {"terminal_id": "conn1", "x": 100, "y": 30,
             "net": "b"}, {"terminal_id": "conn2", "x": 130, "y": 60, "net": "VSS"}],
         "electrical": {"order": ["conn0", "conn1", "conn2"], "model": "npn"}}],
        "segments": [{"net": "d", "p0": {"x": 30, "y": 0}, "p1": {"x": 130, "y": 0}}], "net_labels": [],
        "subckt_ports": []}
    ref = A.read_reference(ir, ren, kinds)
    assert set(ref.devices["Q1"].pins) == {"c", "b", "e"} and ref.devices["Q1"].pins["b"].net == "b"
    assert ref.meta["implicit_pins"] == {"M1": {"b": "VSS"}}
    chk = A.correspondence(ref, circ)
    assert not chk["problems"]


def test_benchmark_registry_resolves_pairs_and_locks_core40():
    from n2s import benches
    assert "core40" in benches.LOCKED and "test" in benches.LOCKED
    man = benches.manifest()["pairs"]
    splits = {r["split"] for r in man}
    assert {"dev", "val", "test"} <= splits
    core = [r for r in man if r["split"] == "core40"]
    if core:                                           # the import ran (data/r8_core40/manifest.json committed)
        assert len(core) == 40 and benches.pair_dir(core[0]["id"]).parent.name == "r8_core40"
    assert benches.pair_dir("ag-1047").parent.name == "r7_bench"
