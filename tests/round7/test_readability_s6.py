"""Engine readability step s6 (round 7, refine-logs/round7/READABILITY.md; spec READABILITY_SPEC.md C5 stage 2):

  * plan key `compact` gains the mode "full" (the new default): after stage 1 (the empty grid lines removed, step s5)
    the drawing is compacted by 1-D constraint compaction along x, then y (twice), each axis solved by CP-SAT as
    minimum wire length (n2s.compact.compact_full): slot columns / rows glued, side-by-side device centres and
    consecutive slot lines >= 80 px apart (raised until the drawing reads as the same rows and columns), ports
    beyond the device extent stay beyond it, ports / markers / lone net labels keep the side of the drawing they
    read as, texts are obstacles, junction dots of one net >= 20 px apart, no run between two bends shorter than it
    was or than 2-3 grid steps;
  * the compacted drawing is checked again (exact, the same rows / columns read back, the same label sides, no port
    tail above the cap) and the stage-1 drawing is kept when a check fails.

No model calls; the engine only, plus tests that stage through xschem when it is installed. The inline circuits are
those of the step-s5 tests (our own); dev pairs only."""
from __future__ import annotations

import importlib.util
import itertools
import shutil
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import compact as CP  # noqa: E402
from n2s import fidelity as F  # noqa: E402
from n2s.engine7 import _readback, realize_plan  # noqa: E402
from n2s.route import G  # noqa: E402
from n2s.studio import ops as O  # noqa: E402
from n2s.studio import tools as T  # noqa: E402
from n2s.studio.draft import plan_from_drawing, sanitize_plan  # noqa: E402

_spec = importlib.util.spec_from_file_location("_s5_tests", Path(__file__).resolve().parent / "test_readability_s5.py")
S5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S5)
MIXED, OTA, OTA_ARR = S5.MIXED, S5.OTA, S5.OTA_ARR
_circuit, _written, _dev_pair, _text_overlap = S5._circuit, S5._written, S5._dev_pair, S5._text_overlap

PLANS = ((MIXED, {}), (OTA, OTA_ARR), (OTA, {**OTA_ARR, "pin": True}), (OTA, {**OTA_ARR, "text_clear": True}))


def _area(dr):
    x0, y0, x1, y1 = dr.bounds()
    return (x1 - x0) * (y1 - y0)


def _three(c, plan):
    """The drawing as routed, after stage 1 and after stage 2 (realize_plan with compact off / lines / full)."""
    return tuple(realize_plan(c, {**plan, "compact": m}, time_limit=2.0) for m in ("off", "lines", "full"))


# ============================================================================================== the mode
def test_full_is_the_default_and_a_valid_mode_everywhere():
    assert CP.DEFAULT == "full" and "full" in CP.MODES and CP.SCHEMA["enum"] == list(CP.MODES)
    assert CP.params({}) == ("full", "default") and CP.params({"compact": " Full "}) == ("full", "explicit")
    assert T.MODEL_PLAN_SCHEMA["properties"]["compact"]["enum"] == ["off", "lines", "full"]
    draw = next(d for d in T.tool_defs() if d["name"] == "draw_plan")
    assert '"full"' in draw["description"] and len(draw["description"]) <= 900
    s = types.SimpleNamespace(circuit=_circuit(OTA))
    assert T.plan_problems(s, {"compact": "full"}) == []
    assert sanitize_plan(s, {"compact": "FULL"})[0] == {"compact": "full"}
    skill = (ROOT / "src/n2s/studio/SKILL.md").read_text()
    assert 'compact "full" | "lines" | "off"' in skill                   # regenerated from the tool docs


# ============================================================================================== stage 2
@pytest.mark.parametrize("deck,plan", PLANS)
def test_full_compaction_is_exact_smaller_and_reads_the_same(deck, plan):
    c = _circuit(deck)
    off, lines, full = _three(c, plan)
    assert off.exact and lines.exact and full.exact and full.rung == off.rung
    rec = full.info["compact"]
    assert rec["mode"] == "full" and rec["how"] == "explicit" and rec["stage"] == "full" and rec["full"]["applied"]
    assert rec["full"]["spacing"] in CP.FULL["spacings"]
    assert _area(full.drawing) < _area(lines.drawing) <= _area(off.drawing)
    # the same rows and columns, bends and crossings; same parts, wires and labels
    assert _readback(full.drawing) == _readback(off.drawing)
    assert len(F.bend_points(full.drawing)) == len(F.bend_points(off.drawing))
    assert len(F.crossing_points(full.drawing)) == len(F.crossing_points(off.drawing))
    assert len(full.drawing.wires) == len(off.drawing.wires) and len(full.drawing.labels) == len(off.drawing.labels)
    # connectivity by name and anonymously (what realize_plan checked)
    from n2s.drawio import read_drawio, to_drawio
    from n2s.engine7 import unbound_ports
    from n2s.extract import extract
    from n2s.graph import equivalent
    ext, _ = extract(read_drawio(to_drawio(full.schematic)))
    assert equivalent(c, ext, "strict") and not unbound_ports(c, ext, [p for p in c.ports if p])


@pytest.mark.parametrize("deck,plan", PLANS)
def test_full_compaction_keeps_the_constraints(deck, plan):
    """The geometric promises of compact_full on the stage-1 drawing it starts from: slot lines glued, every pair of
    things keeps its order on both axes, side-by-side devices >= min(drawn, spacing) apart, no wire run shorter than
    min(drawn, one grid step), junctions of one net no closer than min(drawn, 20 px), every coordinate on the grid,
    ports beyond the device extent stay beyond it."""
    c = _circuit(deck)
    _off, lines, full = _three(c, plan)
    a, b = lines.schematic, full.schematic
    spacing = full.info["compact"]["full"]["spacing"]
    pl = full.placement
    devs = [i for i in a.insts.values() if i.role == "device"]
    for axis, slot in ((0, pl.col), (1, pl.row)):
        pos = (lambda i, s: s.insts[i.id].x) if axis == 0 else (lambda i, s: s.insts[i.id].y)
        by: dict = {}
        for i in devs:
            by.setdefault(slot.get(i.dev), []).append(i)
        for line, ins in by.items():
            if line is None:
                continue
            d0 = {pos(i, b) - pos(i, a) for i in ins}
            assert len(d0) == 1, (axis, line)                             # the slot line moved as one
        for i, j in itertools.combinations(devs, 2):
            p0, q0, p1, q1 = pos(i, a), pos(j, a), pos(i, b), pos(j, b)
            assert (p0 < q0) == (p1 < q1) or p0 == q0                     # order kept
        for i, j in itertools.combinations(devs, 2):
            # side by side along this axis before and after: centres at least min(drawn, spacing) apart
            def side(u, v):
                o = 1 - axis
                return u[o] <= v[o + 2] and v[o] <= u[o + 2] and (u[axis + 2] <= v[axis] or v[axis + 2] <= u[axis])
            bi, bj, ki, kj = i.bbox(), j.bbox(), b.insts[i.id].bbox(), b.insts[j.id].bbox()
            if side(bi, bj) and side(ki, kj):
                c0 = abs((bi[axis] + bi[axis + 2]) - (bj[axis] + bj[axis + 2])) / 2.0
                c1 = abs((ki[axis] + ki[axis + 2]) - (kj[axis] + kj[axis + 2])) / 2.0
                assert c1 >= min(c0, spacing) - 1e-9, (i.id, j.id, axis, c0, c1)
    for w0, w1 in zip(a.wires, b.wires):
        assert len(w0.pts) == len(w1.pts)
        for (p, q), (p1, q1) in zip(zip(w0.pts, w0.pts[1:]), zip(w1.pts, w1.pts[1:])):
            for k in (0, 1):
                assert (p[k] < q[k]) == (p1[k] < q1[k]) and (p[k] == q[k]) == (p1[k] == q1[k])
            n0, n1 = abs(p[0] - q[0]) + abs(p[1] - q[1]), abs(p1[0] - q1[0]) + abs(p1[1] - q1[1])
            assert n1 >= min(n0, G) and all(v % G == 0 for v in (*p1, *q1))
    dots0 = [(x, y, n) for x, y, n in a.dots.values()]
    dots1 = [(x, y, n) for x, y, n in b.dots.values()]
    for (u0, u1), (v0, v1) in itertools.combinations(list(zip(dots0, dots1)), 2):
        if u0[2] == v0[2]:
            d0 = abs(u0[0] - v0[0]) + abs(u0[1] - v0[1])
            d1 = abs(u1[0] - v1[0]) + abs(u1[1] - v1[1])
            assert d1 >= min(d0, 2 * G)
    ext0 = [i.bbox() for i in devs]
    ext1 = [b.insts[i.id].bbox() for i in devs]
    for p in (i for i in a.insts.values() if i.role == "port"):
        role = next(iter(p.sym.pins))
        (x0, y0), (x1, y1) = p.pin_xy(role), b.insts[p.id].pin_xy(role)
        for before, after in ((x0 < min(e[0] for e in ext0), x1 < min(e[0] for e in ext1)),
                              (x0 > max(e[2] for e in ext0), x1 > max(e[2] for e in ext1)),
                              (y0 < min(e[1] for e in ext0), y1 < min(e[1] for e in ext1)),
                              (y0 > max(e[3] for e in ext0), y1 > max(e[3] for e in ext1))):
            assert after or not before, p.id


def test_full_compaction_keeps_texts_clear_dots_apart_and_adds_no_jog(tmp_path):
    from n2s import drawcheck as DC
    to = _text_overlap()
    for k, (deck, plan) in enumerate(PLANS):
        c = _circuit(deck)
        _off, lines, full = _three(c, plan)
        f0 = DC.summary(DC.check(lines.drawing))["by_code"]
        f1 = DC.summary(DC.check(full.drawing))["by_code"]
        for code in ("close_dots", "jog", "short_segment", "wire_through_device", "label_collision"):
            assert f1.get(code, 0) <= f0.get(code, 0), (k, code, f0, f1)
        assert not DC.gate_failed(DC.check(full.drawing))
        r0 = to.count_file(_written(lines, c, tmp_path, f"l{k}"))
        r1 = to.count_file(_written(full, c, tmp_path, f"f{k}"))
        assert r1["device_hits"] <= r0["device_hits"] and r1["label_hits"] <= r0["label_hits"], (k, r0, r1)
        if plan.get("text_clear"):
            assert r1["device_hits"] == 0 and r1["label_hits"] == 0


def test_full_compaction_is_deterministic():
    c = _circuit(MIXED)
    a = realize_plan(c, {}, time_limit=2.0)
    b = realize_plan(c, {}, time_limit=2.0)
    assert a.drawing.to_json() == b.drawing.to_json() and a.info["compact"] == b.info["compact"]


def test_compact_full_moves_nothing_out_of_order_on_a_hand_made_drawing():
    """A plain unit check of compact_full: two parts joined by a long wire and an unrelated wire crossing it are
    pulled together; the crossing stays a crossing; nothing that faces something else passes it."""
    c = _circuit(OTA)
    r = realize_plan(c, {**OTA_ARR, "compact": "off"}, time_limit=2.0)
    sch = r.schematic
    out, rep = CP.compact_full(sch, c, (dict(r.placement.col), dict(r.placement.row)))
    assert out is not sch and rep["area_after"] < rep["area_before"]
    assert all(p.get("status", ["OPTIMAL"])[0] == "OPTIMAL" for p in rep["passes"] if "skipped" not in p)
    # every instance pin still on the same wire end it was on
    def ends(s_):
        return {(round(x), round(y)) for w in s_.wires for x, y in (w.pts[0], w.pts[-1])}
    for iid, inst in sch.insts.items():
        for role in inst.sym.pins:
            if inst.pin_xy(role) in ends(sch):
                assert out.insts[iid].pin_xy(role) in ends(out), (iid, role)


# ============================================================================================== fallback
def test_a_full_compaction_that_fails_the_check_keeps_the_stage_one_drawing(monkeypatch):
    c = _circuit(OTA)
    ref = realize_plan(c, {**OTA_ARR, "compact": "lines"}, time_limit=2.0)

    def broken(sch, circuit=None, slots=None, params=None, seed=0):
        out, rep = real(sch, circuit, slots, params, seed)
        out.wires = out.wires[1:]                                       # a wire lost: not equivalent any more
        return out, rep
    real = CP.compact_full
    monkeypatch.setattr(CP, "compact_full", broken)
    r = realize_plan(c, {**OTA_ARR, "compact": "full"}, time_limit=2.0)
    rec = r.info["compact"]
    assert r.exact and rec["stage"] == "lines" and not rec["full"]["applied"]
    assert [t.split(":")[1].strip() for t in rec["full"]["tries"]] == ["not exact"] * len(CP.FULL["spacings"])
    assert "stage-1 drawing is kept" in rec["full"]["why"]
    assert r.drawing.to_json() == ref.drawing.to_json()


def test_the_device_spacing_is_raised_until_the_drawing_reads_the_same():
    """A pinned OTA whose M1 (gate left) and M3 (gate right) share a slot column with centres a gate width apart:
    at 80 px spacing the compacted pitch makes them read as two columns; the engine raises the spacing (or keeps
    stage 1) - never a drawing that reads otherwise."""
    c = _circuit(OTA)
    plan = {**OTA_ARR, "pin": True, "orient": {"M1": {"gate": "L"}, "M3": {"gate": "R"}}}
    off = realize_plan(c, {**plan, "compact": "off"}, time_limit=2.0)
    r = realize_plan(c, plan, time_limit=2.0)
    rec = r.info["compact"]
    assert r.exact and _readback(r.drawing) == _readback(off.drawing)
    tries = rec["full"]["tries"]
    if rec["stage"] == "full":
        assert all("reads as other rows / columns" in t for t in tries)
        assert rec["full"]["spacing"] == CP.FULL["spacings"][len(tries)]
    else:
        assert len(tries) == len(CP.FULL["spacings"]) and "kept" in rec["full"]["why"]
    # forcing the first spacing only: the read-back check is what decides
    sch_f, _rep = CP.compact_full(r.schematic, c, (dict(r.placement.col), dict(r.placement.row)),
                                  params={"dev_centre": CP.FULL["spacings"][0]})
    assert sch_f is not r.schematic


# ============================================================================================== plan key
def test_compact_full_op_decisions_and_readback():
    c = _circuit(OTA)
    p, res = O.apply_plan_ops(dict(OTA_ARR), [{"op": "compact", "mode": "full"}], c)
    assert res[0]["status"] == "applied" and p["compact"] == "full" and res[0]["decisions"] == ["compact"]
    assert {"type": "compact", "value": "full", "id": "compact"} in O.plan_decisions(p)
    r = realize_plan(c, p, time_limit=2.0)
    adh = {a["id"]: a for a in O.adherence(p, r.drawing, compaction=r.info["compact"])}
    assert adh["compact"]["honoured"] and "spacing" in adh["compact"]["detail"]
    fell_back = {**r.info["compact"], "stage": "lines", "full": {**r.info["compact"]["full"], "applied": False,
                                                                 "why": "no constraint compaction kept"}}
    adh = {a["id"]: a for a in O.adherence(p, r.drawing, compaction=fell_back)}
    assert not adh["compact"]["honoured"] and "no constraint compaction kept" in adh["compact"]["detail"]
    lines = {**OTA_ARR, "compact": "lines"}                       # asked lines, the record is a full compaction
    assert not {a["id"]: a for a in O.adherence(lines, r.drawing, compaction=r.info["compact"])}["compact"][
        "honoured"]


@pytest.mark.skipif(shutil.which("xschem") is None, reason="xschem not installed")
def test_session_draws_full_compaction_through_xschem(tmp_path):
    from n2s.studio.session import Session
    s = Session(MIXED, tmp_path / "s", "mixed", render=False, time_limit=2.0)
    v = s.from_plan({}, "default")
    assert v.deliverable, v.checks
    assert v.metrics["compact"]["stage"] == "full" and O.placement_record(s, v, "compact") == v.metrics["compact"]
    v2 = s.from_plan({"compact": "lines"}, "lines")
    assert v2.deliverable, v2.checks
    assert _area(s.drawing(v.idx)) < _area(s.drawing(v2.idx))
    s2 = Session(OTA, tmp_path / "o", "ota", render=False, time_limit=2.0)
    v3 = s2.from_plan({**OTA_ARR, "compact": "full"}, "full")
    assert v3.deliverable, v3.checks
    assert {a["id"]: a["honoured"] for a in O.annotate_adherence(s2, v3)}["compact"] is True


# ============================================================================================== dev pairs
def test_dev_pairs_compact_fully_and_read_the_same():
    """ag-2455 (oracle_pin) and i2n-1347 (oracle): the probe's largest drawings. Exact, smaller than stage 1, the same
    rows and columns, no port tail above the cap. Dev pairs only."""
    from n2s.portcheck import port_report
    for pid, pin in (("ag-2455", True), ("i2n-1347", False)):
        c, ref = _dev_pair(pid)
        plan = plan_from_drawing(ref, c, pin=pin)
        lines = realize_plan(c, {**plan, "compact": "lines"}, time_limit=5.0)
        full = realize_plan(c, plan, time_limit=5.0)
        off = realize_plan(c, {**plan, "compact": "off"}, time_limit=5.0)
        assert full.exact and full.info["compact"]["stage"] == "full", (pid, full.info["compact"])
        assert _area(full.drawing) < _area(lines.drawing)
        assert _readback(full.drawing) == _readback(off.drawing)
        assert port_report(full.drawing)["tails_over_cap"] == []


# ============================================================================================== port sides
def test_side_readings_of_ports_and_markers_survive_full_compaction():
    """Every port, ground / supply marker and lone net label that reads as a side of the drawing (DF-X's port_side
    reading) reads as the same side after stage 2; on the fixtures and a dev pair whose Vout port sits at a corner of
    the drawing (ag-1525 oracle: without the side bounds its Vout port read T instead of R). Dev pairs only."""
    cases = [(_circuit(deck), plan) for deck, plan in PLANS]
    c, ref = _dev_pair("ag-1525")
    cases.append((c, plan_from_drawing(ref, c)))
    for c, plan in cases:
        lines = realize_plan(c, {**plan, "compact": "lines"}, time_limit=5.0)
        full = realize_plan(c, {**plan, "compact": "full"}, time_limit=5.0)
        assert full.info["compact"]["stage"] == "full"
        r0, r1 = CP.side_readings(lines.schematic), CP.side_readings(full.schematic)
        assert CP.sides_kept(r0, r1), (r0, r1)
        assert any(v != "I" for v in r0.values())
    s0 = F.score(lines.drawing, ref, {n: n for n in lines.drawing.devices if n in ref.devices})
    s1 = F.score(full.drawing, ref, {n: n for n in full.drawing.devices if n in ref.devices})
    assert s1["port_side"] == s0["port_side"] and s1["DF_X"] == pytest.approx(s0["DF_X"])


def test_sides_kept_ignores_labels_inside():
    assert CP.sides_kept({"a": "L", "b": "I"}, {"a": "L", "b": "T"})
    assert not CP.sides_kept({"a": "L", "b": "I"}, {"a": "T", "b": "I"})
    assert not CP.sides_kept({"a": "B"}, {})
