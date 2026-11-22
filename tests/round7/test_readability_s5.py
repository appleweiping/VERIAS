"""Engine readability step s5 (round 7, refine-logs/round7/READABILITY.md; spec READABILITY_SPEC.md C8 text, C5
stage 1):

  * with plan key `text_clear` (default false) realize reserves the texts xschem actually draws: device names and
    values at the house symbols' text positions (realize.device_text_boxes), marker and port names and the port
    glyph (realize.marker_boxes), with xschem's own text extents (n2s.textmetrics); a port on a vertical tail is
    never mirrored (the writer draws it unmirrored); a side port tries its anchor's exit lane a step or two further
    out first; a rail marker never covers its own pin's stub or exit. Without the key realize draws exactly as at
    step s4;
  * after the engine ladder, the empty grid lines are removed (n2s.compact, plan key `compact`, default "lines"); the
    drawing is re-checked (exact, the same rows / columns read back, no port tail above the cap) and kept uncompacted
    (or compacted on one axis) when a check fails; compaction never adds a wire through a text.

No model calls; the engine only, plus tests that stage through xschem when it is installed. The inline circuits are
our own; dev pairs only."""
from __future__ import annotations

import importlib.util
import json
import random
import shutil
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import compact as CP  # noqa: E402
from n2s import realize as R  # noqa: E402
from n2s.drawing import Drawing  # noqa: E402
from n2s.engine7 import realize_plan  # noqa: E402
from n2s.io.xschem import read_sch, sinst_text_boxes, write_xschem  # noqa: E402
from n2s.route import G  # noqa: E402
from n2s.studio import ops as O  # noqa: E402
from n2s.studio import tools as T  # noqa: E402
from n2s.studio.draft import plan_from_drawing, sanitize_plan  # noqa: E402
from n2s.textmetrics import text_extent  # noqa: E402

MIXED = """* parts with printed values, a source, a block and both MOS kinds (n2s readability test circuit)
.subckt buf a y vdd vss
M1 y a vss vss nmos
M2 y a vdd vdd pmos
.ends buf
.subckt dut VDD VSS IN OUT
V1 VDD VSS 1.8
I1 VDD N1 10u
R1 N1 VSS 10k
R2 IN N2 1Meg
C1 N2 VSS 2p
M1 OUT N2 N1 VSS nmos
M2 OUT OUT VDD VDD pmos
M3 N4 N2 N1 N4 nmos
R3 N4 VDD 4.7k
X1 OUT N3 VDD VSS buf
C2 N3 VSS 100f
.ends dut
.end
"""

OTA = """* five-transistor OTA with a bias mirror, a clamp diode and a load cap (n2s readability test circuit)
.subckt dut VDD VSS VINP VINN VOUT IBIAS
M1 X VINP T VSS nmos W=2u L=0.5u
M2 VOUT VINN T VSS nmos W=2u L=0.5u
M3 X X VDD VDD pmos W=4u L=0.5u
M4 VOUT X VDD VDD pmos W=4u L=0.5u
M5 T IBIAS VSS VSS nmos W=2u L=1u
M6 IBIAS IBIAS VSS VSS nmos W=2u L=1u
D1 VOUT VDD dclamp
CL VOUT VSS 1p
.ends dut
.end
"""
OTA_ARR = {"rows": {"M3": 0, "M4": 0, "D1": 0, "M1": 1, "M2": 1, "CL": 1, "M5": 2, "M6": 2},
           "cols": {"M3": 0, "M1": 0, "M5": 0, "M4": 1, "M2": 1, "M6": 1, "D1": 2, "CL": 2},
           "label_nets": ["T"], "port_side": {"VOUT": "R", "IBIAS": "B", "VINP": "L"}}


def _circuit(deck, name="t"):
    from n2s.bench7 import load_design
    return load_design(deck, name, flatten=False)


def _text_overlap():
    spec = importlib.util.spec_from_file_location("_text_overlap", ROOT / "scripts/r7/text_overlap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _written(r, c, tmp_path, name="d"):
    return write_xschem(r.drawing, tmp_path / name / "design.sch", c)


def _dev_pair(pid):
    d = ROOT / "data/external/r7_bench" / pid
    if not (d / "input.sp").exists():
        pytest.skip("benchmark input not present (data/external is not in git)")
    split = {q["id"]: q["split"] for q in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    assert split[pid] == "dev"                                                # never val / test here
    return _circuit((d / "input.sp").read_text(), pid), Drawing.from_json((d / "reference.json").read_text())


# ============================================================================================== C8: text
def test_text_extents_match_the_xschem_calibration():
    """Widths and heights xschem 3.4.4 reports (instance_bbox under a virtual X server) for these strings."""
    for s, size, w, h in (("XM1234", 0.2, 41.1, 13), ("VDD", 0.2, 23.1, 13), ("MMMMMMMMMM", 0.2, 100, 13),
                          ("abcdefghij", 0.2, 52.1, 13), ("1k", 0.2, 10, 13), ("M1", 0.25, 17, 16)):
        ew, eh = text_extent(s, size)
        assert abs(ew - w) < 0.25 and eh == h, (s, size, ew, eh)


def test_engine_device_texts_are_the_texts_the_xschem_writer_draws(tmp_path):
    """Every device's reserved text boxes are the boxes of the texts in the written .sch (names, values, flipped and
    upside-down parts, horizontal parts; a named-pin block writes its texts inside its body)."""
    c = _circuit(MIXED)
    by = {d.name: d for d in c.devices}
    for plan in ({}, {"axis": {"R2": "H", "C1": "V"}, "first": {"R3": "VDD"}}):
        r = realize_plan(c, plan, time_limit=2.0)
        assert r.exact
        eng = {i.dev: sorted(tuple(round(v, 2) for v in b) for b in R.device_text_boxes(i, by.get(i.dev)))
               for i in r.schematic.insts.values() if i.role == "device"}
        doc = read_sch(_written(r, c, tmp_path, str(len(plan))))
        seen = 0
        for inst in doc.insts:
            name = inst.props.get("name")
            if inst.sd is None or name not in eng or inst.sym.startswith("n2s_blk_"):
                continue
            xs = sorted(tuple(round(v, 2) for v in b) for _t, _s, b in sinst_text_boxes(inst))
            assert eng[name] == xs, (name, eng[name], xs)
            seen += 1
        assert seen == len([d for d in c.devices if d.kind != "subckt"])
        values = {inst.props.get("name"): inst.props.get("value") for inst in doc.insts}
        assert values["R1"] == "10k" and values["C2"] == "100f"          # values are printed, so they are reserved


def test_marker_and_port_boxes_are_the_ones_the_writer_draws(tmp_path):
    c = _circuit(OTA)
    r = realize_plan(c, {**OTA_ARR, "text_clear": True}, time_limit=2.0)
    eng = {}
    for inst in r.schematic.insts.values():
        if inst.role in ("gnd", "vdd", "port"):
            p = inst.pin_xy("t")
            eng[(round(p[0]), round(p[1]))] = [tuple(round(v, 2) for v in b) for b in R.marker_boxes(inst)]
    doc = read_sch(_written(r, c, tmp_path))
    n = 0
    for inst in doc.insts:
        key = (round(inst.x), round(inst.y))
        if inst.sd is None or inst.sd.type not in ("label", "ipin", "opin", "iopin") or key not in eng:
            continue
        for _t, _s, b in sinst_text_boxes(inst):
            assert tuple(round(v, 2) for v in b) in eng[key]
        n += 1
    assert n >= 8


def test_no_wire_runs_through_any_text_on_the_fixtures(tmp_path):
    """text_clear: no wire through any text, compacted or not; without it compaction adds no hit to the routed
    drawing's."""
    to = _text_overlap()
    for deck, plan in ((MIXED, {}), (OTA, OTA_ARR), (OTA, {})):
        c = _circuit(deck)
        hits = {}
        for clear in (True, False):
            for mode in ("off", "lines"):
                r = realize_plan(c, {**plan, "compact": mode, "text_clear": clear}, time_limit=2.0)
                assert r.info["text_clear"] == {"on": clear}
                res = to.count_file(_written(r, c, tmp_path, f"{len(plan)}{mode}{clear}{len(deck)}"))
                hits[clear, mode] = (res["device_hits"], res["label_hits"])
        assert hits[True, "off"] == hits[True, "lines"] == (0, 0), hits
        assert hits[False, "lines"] == hits[False, "off"], hits


def test_text_blocking_catches_every_routing_step_into_the_box():
    """A routing step (a unit edge between grid points) that enters a text box, shrunk by TEXT_EPS, has an end point
    among the blocked points; a wire along a grid line outside the box stays free."""
    rng = random.Random(0)
    for _ in range(400):
        x0, y0 = rng.uniform(0, 60), rng.uniform(0, 60)
        box = (x0, y0, x0 + rng.uniform(2, 45), y0 + rng.uniform(2, 20))
        blocked: set = set()
        R._block_text(box, blocked)
        e = R.TEXT_EPS
        ix0, iy0, ix1, iy1 = box[0] + e, box[1] + e, box[2] - e, box[3] - e
        for cx in range(-1, 13):
            for cy in range(-1, 13):
                for dx, dy in ((1, 0), (0, 1)):
                    a, b = (cx * G, cy * G), ((cx + dx) * G, (cy + dy) * G)
                    if dy == 0:
                        enters = iy0 < a[1] < iy1 and max(a[0], ix0) < min(b[0], ix1)
                    else:
                        enters = ix0 < a[0] < ix1 and max(a[1], iy0) < min(b[1], iy1)
                    if enters:
                        assert (cx, cy) in blocked or (cx + dx, cy + dy) in blocked, (box, a, b)
    blocked = set()
    R._block_text((44.0, 2.0, 68.0, 15.0), blocked)                     # a name right of a transistor's top
    assert blocked == {(5, 1), (6, 1)}                                  # the rows at 0 and 20 stay free


def test_a_port_on_a_vertical_tail_is_never_mirrored():
    c = _circuit(OTA)
    for plan in (OTA_ARR, {**OTA_ARR, "port_side": {"VOUT": "B", "IBIAS": "T", "VINP": "B"}}):
        r = realize_plan(c, {**plan, "text_clear": True}, time_limit=2.0)
        dirs = CP._wire_dirs(r.schematic)
        for inst in r.schematic.insts.values():
            if inst.role == "port":
                p = inst.pin_xy("t")
                d = dirs.get((round(p[0]), round(p[1])), set())
                if d and not (d & {"L", "R"}):
                    assert not inst.flipH, (inst.id, d)


def test_side_ports_try_the_exit_lane_further_out_first():
    order = R._side_order(40, R._lane_offsets("R", "B"), R._lane_first("R", "B"))
    assert order[:9] == [(40, 20), (40, 30), (40, 40), (60, 20), (60, 30), (60, 40), (80, 20), (80, 30), (80, 40)]
    assert order[9] == (40, 0) and len(order) == len(set(order))
    assert R._lane_first("D", "B") == () and R._side_order(40, (0, -20), ())[:2] == [(40, 0), (40, -20)]


# ============================================================================================== C5 stage 1: gl1
def test_removable_keeps_one_free_line_per_gap():
    assert CP.removable({1, 2, 5, 9}) == [4, 7, 8]
    assert CP.removable({3}) == [] and CP.removable(set()) == []
    assert CP._bracket(44.0, 61.0) == range(4, 8) and CP._bracket(40.0, 60.0) == range(4, 7)


def test_compaction_removes_empty_lines_keeps_the_drawing_exact_and_is_idempotent():
    c = _circuit(MIXED)
    off = realize_plan(c, {"compact": "off"}, time_limit=2.0)
    on = realize_plan(c, {"compact": "lines"}, time_limit=2.0)            # stage 1 (the default before step s6)
    from n2s.engine7 import _readback
    assert _readback(on.drawing) == _readback(off.drawing)                 # the same rows and columns
    assert off.exact and on.exact and on.rung == off.rung
    rec = on.info["compact"]
    assert rec["mode"] == "lines" and rec["how"] == "explicit" and rec["applied"]
    assert rec["removed_cols"] + rec["removed_rows"] > 0 and rec["area_after"] < rec["area_before"]
    assert off.info["compact"] == {"mode": "off", "how": "explicit", "applied": False}
    b0, b1 = off.drawing.bounds(), on.drawing.bounds()
    assert (b1[2] - b1[0]) * (b1[3] - b1[1]) < (b0[2] - b0[0]) * (b0[3] - b0[1])
    # the same parts, wires and labels, in the same order on both axes; nothing left to remove
    assert len(on.drawing.wires) == len(off.drawing.wires) and len(on.drawing.labels) == len(off.drawing.labels)
    for axis in (0, 1):
        k0 = [n for n, _ in sorted(off.drawing.devices.items(), key=lambda t: (t[1].center()[axis], t[0]))]
        k1 = [n for n, _ in sorted(on.drawing.devices.items(), key=lambda t: (t[1].center()[axis], t[0]))]
        assert k0 == k1
    cols, rows = CP.occupied(on.schematic, c)
    assert CP.removable(cols) == [] and CP.removable(rows) == []
    # the compacted drawing is the one realize_plan checked: connectivity by name and anonymously
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    ext, _ = extract(read_drawio(to_drawio(on.schematic)))
    assert equivalent(c, ext, "strict")


def test_a_compaction_that_fails_the_check_keeps_the_routed_drawing(monkeypatch):
    c = _circuit(OTA)
    ref = realize_plan(c, {**OTA_ARR, "compact": "off"}, time_limit=2.0)

    def broken(sch, circuit=None, axes="xy"):
        out, rep = real(sch, circuit, axes)
        if out is sch:
            return out, rep
        out.wires = out.wires[1:]                                       # a wire lost: not equivalent any more
        return out, rep
    real = CP.compact_lines
    monkeypatch.setattr(CP, "compact_lines", broken)
    r = realize_plan(c, {**OTA_ARR, "compact": "lines"}, time_limit=2.0)
    assert r.exact and not r.info["compact"]["applied"] and "kept" in r.info["compact"]["why"]
    assert "xy: not exact" in r.info["compact"]["why"]
    assert r.drawing.to_json() == ref.drawing.to_json()


def test_compaction_keeps_texts_clear_and_dots_apart_on_the_fixtures(tmp_path):
    from n2s import drawcheck as DC
    to = _text_overlap()
    for deck, plan in ((MIXED, {"text_clear": True}), (OTA, {**OTA_ARR, "text_clear": True})):
        c = _circuit(deck)
        off = realize_plan(c, {**plan, "compact": "off"}, time_limit=2.0)
        on = realize_plan(c, plan, time_limit=2.0)
        f0 = DC.summary(DC.check(off.drawing))["by_code"]
        f1 = DC.summary(DC.check(on.drawing))["by_code"]
        assert f1.get("close_dots", 0) <= f0.get("close_dots", 0)
        assert not DC.gate_failed(DC.check(on.drawing))
        res = to.count_file(_written(on, c, tmp_path, f"x{len(deck)}"))
        assert res["device_hits"] == 0 and res["label_hits"] == 0


def test_pinned_plans_are_compacted_without_changing_how_they_read():
    """A pinned plan is compacted like any other; where removing the empty lines of an axis would make two parts of
    one slot column (their centres a gate width apart) read as two columns, that axis is kept as routed."""
    from n2s.engine7 import _readback
    c = _circuit(OTA)
    for plan in ({**OTA_ARR, "pin": True}, {**OTA_ARR, "pin": True, "orient": {"M1": {"gate": "L"},
                                                                                 "M3": {"gate": "R"}}}):
        off = realize_plan(c, {**plan, "compact": "off"}, time_limit=2.0)
        pin = realize_plan(c, {**plan, "compact": "lines"}, time_limit=2.0)
        rec = pin.info["compact"]
        assert pin.exact and pin.info["pinned"] and rec["mode"] == "lines"
        assert rec["applied"] or "reads as other rows / columns" in rec["why"], rec
        assert _readback(pin.drawing) == _readback(off.drawing)


# ============================================================================================== plan key
def test_compact_params_schema_and_validation():
    assert CP.params({}) == (CP.DEFAULT, "default") and CP.params({"compact": "OFF"}) == ("off", "explicit")
    assert CP.params({"compact": "tight"}) == (CP.DEFAULT, "default")    # not a mode: the default
    assert CP.params({"compact": "full"}) == ("full", "explicit")        # readability step s6
    assert "compact" in T.MODEL_PLAN_KEYS and T.PLAN_KEYS.count("compact") == 1
    assert T.MODEL_PLAN_SCHEMA["properties"]["compact"] is CP.SCHEMA
    draw = next(d for d in T.tool_defs() if d["name"] == "draw_plan")
    assert "compact" in draw["description"] and len(draw["description"]) <= 900
    s = types.SimpleNamespace(circuit=_circuit(OTA))
    assert T.plan_problems(s, {"compact": "off"}) == [] and T.plan_problems(s, {"compact": "lines"}) == []
    assert T.plan_problems(s, {"compact": "tight"}) and T.plan_problems(s, {"compact": True})
    assert sanitize_plan(s, {"compact": "Lines"})[0] == {"compact": "lines"}
    p, dropped = sanitize_plan(s, {"compact": "tight", "port_side": {"VOUT": "R"}})
    assert p == {"port_side": {"VOUT": "R"}} and dropped["compact"][0]["item"] == "tight"


def test_compact_op_decisions_and_readback():
    c = _circuit(OTA)
    p, res = O.apply_plan_ops(dict(OTA_ARR), [{"op": "compact", "mode": "off"}], c)
    assert res[0]["status"] == "applied" and p["compact"] == "off" and res[0]["decisions"] == ["compact"]
    assert "compact(mode)" in O.ops_help()
    for bad in ({"mode": "tight"}, {"mode": "yes"}, {}):
        _, r_ = O.apply_plan_ops({}, [{"op": "compact", **bad}], c)
        assert r_[0]["status"] == "refused", bad
    assert {"type": "compact", "value": "off", "id": "compact"} in O.plan_decisions(p)
    assert not [d for d in O.plan_decisions({}) if d["type"] == "compact"]
    on = {**OTA_ARR, "compact": "lines"}
    r = realize_plan(c, on, time_limit=2.0)
    adh = {a["id"]: a for a in O.adherence(on, r.drawing, compaction=r.info["compact"])}
    assert adh["compact"]["honoured"] and "removed" in adh["compact"]["detail"]
    adh = {a["id"]: a for a in O.adherence(p, r.drawing, compaction=r.info["compact"])}
    assert not adh["compact"]["honoured"]                                 # asked off, the record compacted
    adh = {a["id"]: a for a in O.adherence(on, r.drawing)}
    assert not adh["compact"]["honoured"] and "no compaction record" in adh["compact"]["detail"]
    failed = {**r.info["compact"], "applied": False, "why": "kept"}
    assert not {a["id"]: a for a in O.adherence(on, r.drawing, compaction=failed)}["compact"]["honoured"]


@pytest.mark.skipif(shutil.which("xschem") is None, reason="xschem not installed")
def test_session_records_the_compaction_and_reads_it_back(tmp_path):
    from n2s.studio.session import Session
    s = Session(OTA, tmp_path / "s", "ota", render=False, time_limit=2.0)
    v = s.from_plan({**OTA_ARR, "compact": "lines"}, "compact")
    assert v.deliverable, v.checks
    assert v.metrics["compact"]["applied"] and O.placement_record(s, v, "compact") == v.metrics["compact"]
    assert {a["id"]: a["honoured"] for a in O.annotate_adherence(s, v)}["compact"] is True
    v2 = s.from_plan({**OTA_ARR, "compact": "off"}, "routed")
    assert v2.deliverable, v2.checks
    assert {a["id"]: a["honoured"] for a in O.annotate_adherence(s, v2)}["compact"] is True
    b1, b2 = s.drawing(v.idx).bounds(), s.drawing(v2.idx).bounds()
    assert (b1[2] - b1[0]) * (b1[3] - b1[1]) < (b2[2] - b2[0]) * (b2[3] - b2[1])


# ============================================================================================== dev pairs
def test_compaction_keeps_port_tails_within_the_cap_on_dev_pairs():
    """ag-1324 (oracle) and ar-2393 (oracle_pin), with text_clear: removing every empty line put a port tail above 3
    device pitches (the cap is measured in the drawing's pitch, which compaction shrinks); the engine then compacts
    one axis only or keeps the routed drawing. Dev pairs only."""
    from n2s.portcheck import port_report
    for pid, pin in (("ag-1324", False), ("ar-2393", True)):
        c, ref = _dev_pair(pid)
        for clear in (True, False):
            r = realize_plan(c, {**plan_from_drawing(ref, c, pin=pin), "text_clear": clear}, time_limit=5.0)
            assert r.exact and port_report(r.drawing)["tails_over_cap"] == [], (pid, clear, r.info["compact"])


def test_dev_pair_names_and_ports_stay_clear_of_wires(tmp_path):
    """text_clear. i2n-1732: wires run through five transistor names (MP0..MP4) in every arm without it; ag-2533 /
    ag-2456: port and ground-marker names. Dev pairs only."""
    to = _text_overlap()
    for pid, how in (("i2n-1732", "oracle"), ("i2n-1732", "rules"), ("ag-2533", "rules"), ("ag-2456", "pin")):
        c, ref = _dev_pair(pid)
        plan = {} if how == "rules" else plan_from_drawing(ref, c, pin=how == "pin")
        r = realize_plan(c, {**plan, "text_clear": True}, time_limit=5.0)
        assert r.exact and r.info["compact"]["mode"] == CP.DEFAULT, (pid, how, r.info["compact"])
        res = to.count_file(_written(r, c, tmp_path, f"{pid}_{how}"))
        assert res["device_hits"] == 0 and res["label_hits"] == 0, (pid, how, res["hits"])


def test_a_rail_marker_never_covers_its_own_pin_stub_with_text_clear():
    """dev pair i2n-1187 (rules): V1's VSS pin faces up; its ground marker was drawn over the pin's own stub, and once
    the marker's name is reserved the pin had no way out (no pitch exact: the all-label rung). Dev pairs only."""
    c, _ref = _dev_pair("i2n-1187")
    r = realize_plan(c, {"text_clear": True}, time_limit=5.0)
    assert r.exact and r.rung == 0, (r.rung, r.info["route_failed"])


# ============================================================================================== text_clear key
def _load_s4_realize(monkeypatch):
    import subprocess
    src = subprocess.run(["git", "show", "6c44608f:src/n2s/realize.py"], cwd=ROOT, capture_output=True)
    if src.returncode != 0:
        pytest.skip("git history with step s4 not available")
    m = types.ModuleType("n2s.realize")
    m.__package__ = "n2s"
    m.__file__ = str(ROOT / "src/n2s/realize.py")
    monkeypatch.setitem(sys.modules, "n2s.realize", m)
    exec(compile(src.stdout.decode(), "6c44608f:realize.py", "exec"), m.__dict__)
    _r = m.realize
    m.realize = lambda *a, text_clear=False, **k: _r(*a, **k)
    return m


def test_without_text_clear_the_engine_routes_exactly_as_step_s4(monkeypatch):
    """Plans without text_clear, drawn without compaction, are byte-identical to the step-s4 engine (on the 120 probe
    drawings too: READABILITY.md, step s5)."""
    cases = [(OTA, {}), (OTA, OTA_ARR), (OTA, {**OTA_ARR, "pin": True}), (MIXED, {})]
    new = [realize_plan(_circuit(d), {**p, "compact": "off"}, time_limit=2.0).drawing.to_json() for d, p in cases]
    import n2s.realize as cur
    _load_s4_realize(monkeypatch)
    old = [realize_plan(_circuit(d), {**p, "compact": "off"}, time_limit=2.0).drawing.to_json() for d, p in cases]
    monkeypatch.setitem(sys.modules, "n2s.realize", cur)
    assert new == old


def test_text_clear_key_schema_sanitize_op_and_readback():
    assert "text_clear" in T.MODEL_PLAN_KEYS and T.PLAN_KEYS.count("text_clear") == 1
    assert T.MODEL_PLAN_SCHEMA["properties"]["text_clear"]["type"] == "boolean"
    draw = next(d for d in T.tool_defs() if d["name"] == "draw_plan")
    assert "text_clear" in draw["description"] and len(draw["description"]) <= 900
    c = _circuit(OTA)
    s = types.SimpleNamespace(circuit=c)
    assert T.plan_problems(s, {"text_clear": True}) == [] and T.plan_problems(s, {"text_clear": "yes"})
    p, dropped = sanitize_plan(s, {"text_clear": "yes", "compact": "off"})
    assert p == {"compact": "off"} and dropped["text_clear"][0]["item"] == "yes"
    assert sanitize_plan(s, {"text_clear": False})[0] == {"text_clear": False}
    p, res = O.apply_plan_ops(dict(OTA_ARR), [{"op": "text_clear", "value": True}], c)
    assert res[0]["status"] == "applied" and p["text_clear"] is True and res[0]["decisions"] == ["text_clear"]
    assert O.apply_plan_ops({}, [{"op": "text_clear", "value": "maybe"}], c)[1][0]["status"] == "refused"
    assert {"type": "text_clear", "value": True, "id": "text_clear"} in O.plan_decisions(p)
    r = realize_plan(c, p, time_limit=2.0)
    adh = {a["id"]: a for a in O.adherence(p, r.drawing, text=r.info["text_clear"])}
    assert adh["text_clear"]["honoured"]
    r0 = realize_plan(c, OTA_ARR, time_limit=2.0)
    assert r0.info["text_clear"] == {"on": False}
    assert not {a["id"]: a for a in O.adherence(p, r0.drawing, text=r0.info["text_clear"])}["text_clear"]["honoured"]
    assert not {a["id"]: a for a in O.adherence(p, r.drawing)}["text_clear"]["honoured"]


@pytest.mark.skipif(shutil.which("xschem") is None, reason="xschem not installed")
def test_session_records_text_clear_and_reads_it_back(tmp_path):
    from n2s.studio.session import Session
    s = Session(OTA, tmp_path / "s", "ota", render=False, time_limit=2.0)
    v = s.from_plan({**OTA_ARR, "text_clear": True}, "clear")
    assert v.deliverable, v.checks
    assert v.metrics["text_clear"] == {"on": True}
    assert {a["id"]: a["honoured"] for a in O.annotate_adherence(s, v)}["text_clear"] is True
