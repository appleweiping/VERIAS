"""Round-6b code review, group A (engine / realize / draw.io / session selection): regression tests for the confirmed
findings - the pitch ladder and its all-label fallback, the rule search's round-6 selection (draw.io vertical text,
piece-label order, the declared-pins switch), the switch contracts of labelled plan-side ports, the rules draft
record, profile r2 byte identity, cell text boxes, standalone pin cells, free pins on the grid, the plan-fidelity
measure and the one delivery key shared by Session.select and scripts/r6_reselect.py.

Run: source scripts/env_local.sh && python -m pytest tests/round6b -q
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/r6_bench"
FIX = Path(__file__).parent / "fixtures"


def _plan(eng, name, **ports):
    from n2s.engineer.plan import validate
    raw = json.load(open(FIX / name))
    raw["ports"] = {**raw.get("ports", {}), **ports}
    return validate(raw, eng.c, rails=eng.rails)


@pytest.fixture(scope="module")
def dtail():
    from n2s.engineer.engine import Engine
    return Engine(BENCH / "ex_double_tail_sense_amplifier/input.sp")


def _sch(meta=None):
    return SimpleNamespace(meta=dict(meta or {}))


def _err(*codes, severity="error"):
    return [{"code": c, "severity": severity} for c in codes]


# ------------------------------------------------------------------------------------------ findings 0 / 2 / 18
def test_rung_failure_judges_pitch_independence_positively():
    """A rung stops the ladder only when the verifier ran, topology and binding are exact, routing left nothing and
    every error code is pitch-independent (a structural gate gives no verdict; a lint error such as UnattachedPin
    climbs: the linear equalizers certify at rung 100 in round 6)."""
    from n2s.engineer.engine import _rung_failure
    exact = {"exact_topo": True, "exact_bound": True}
    rf = lambda meta: _rung_failure(0, (160, 140), _sch(meta))["geometric"]     # noqa: E731
    assert rf({}) is True                                                     # strict / bbstrict: no verdict
    assert rf({"production_verdict": {**exact, "issue_details": _err("RailMissing")}}) is False
    assert rf({"production_verdict": {**exact, "issue_details": _err("RailMissing") + _err(
        "FreeTextNearWire", severity="warning")}}) is False                   # warnings do not decide
    assert rf({"production_verdict": {**exact, "issue_details": _err("UnattachedPin")}}) is True
    assert rf({"production_verdict": {**exact, "issue_details": _err("PortMissing")}}) is True
    assert rf({"production_verdict": {**exact, "issue_details": _err("RailMissing")},
               "unnamed_ports": ["CLK"]}) is True
    assert rf({"production_verdict": {**exact, "issue_details": _err("RailMissing")},
               "route_failed_nets": ["net3"]}) is True
    assert rf({"production_verdict": {"exact_topo": True, "exact_bound": False,
                                      "issue_details": _err("RailMissing")}}) is True
    many = _err(*["CardMismatch"] * 8, "UnattachedPin")                       # the record keeps 8 codes; the
    out = _rung_failure(0, (160, 140), _sch({"production_verdict": {**exact, "issue_details": many}}))
    assert len(out["issues"]) == 8 and out["geometric"] is True              # judgement reads all of them


def _scripted_ladder(monkeypatch, eng, plan, mode):
    """Fast stand-ins for realize / verify / measure: the ladder's control flow on the real engine.
    mode 'mixed': at every rung the rail-glyph-first variant fails pitch-independently, the round-6 variant with a
    route failure; 'pure': both variants of rung 0 fail pitch-independently. The engine-label step fails; the
    all-label drawing certifies when all_label_ok."""
    import n2s.realize as RZ
    import probe.m3.drawing as DR
    from n2s.netlist import is_ground, is_supply
    from n2s.schematic import Schematic
    sig = {n for n in eng.ctx.c.nets() if not (is_ground(n) or is_supply(n))}
    victim = sorted(sig - set(plan.labels))[0]
    calls = []

    def realize(c, pl, st, label_nets=(), pitch=None, rail_labels=False, cfg=None, **kw):
        s = Schematic(name="fake")
        s.meta["_call"] = {"labels": set(label_nets), "pitch": pitch, "rl": rail_labels,
                           "rgf": bool(getattr(cfg.representation, "rail_glyph_first", False))}
        return s

    def verify(ctx, sch, mode_="strict"):
        call = sch.meta["_call"]
        if call["labels"] >= sig:
            calls.append("all-label")
            return mode.endswith("ok"), "<x/>"
        if call["labels"] > set(plan.labels):
            calls.append("engine-label")
            return False, "<x/>"
        calls.append("ladder")
        indep = {"exact_topo": True, "exact_bound": True, "issue_details": _err("RailMissing")}
        if call["rgf"] or (mode.startswith("pure") and call["pitch"] == DR.PITCH_LADDER[0]):
            sch.meta["production_verdict"] = indep
        else:
            sch.meta.update(production_verdict={"exact_topo": False, "exact_bound": False}, route_failed_nets=[victim])
        return False, "<x/>"
    monkeypatch.setattr(RZ, "realize", realize)
    monkeypatch.setattr(DR, "verify", verify)
    monkeypatch.setattr(DR, "measure", lambda *a, **k: {})
    return calls


def test_mixed_rung_still_reaches_the_all_label_fallback(monkeypatch, dtail):
    """Finding 2/18: a pitch-independent failure of ONE rail variant while the other fails geometrically does not stop
    the ladder, and the all-label fallback still runs (the shipped code delivered the uncertified rung-0 drawing)."""
    plan = _plan(dtail, "ex_double_tail_plan.json")
    calls = _scripted_ladder(monkeypatch, dtail, plan, "mixed_ok")
    d = dtail._draw_variant(plan, True, False)
    assert calls.count("ladder") == 8 and "all-label" in calls
    assert d.verified and d.rung == 100
    assert not any(f.get("pitch_independent") for f in d.info["rung_failures"])


def test_mixed_rung_without_cure_keeps_the_last_rung_as_round6(monkeypatch, dtail):
    plan = _plan(dtail, "ex_double_tail_plan.json")
    _scripted_ladder(monkeypatch, dtail, plan, "mixed_fail")
    d = dtail._draw_variant(plan, True, False)
    assert not d.verified and d.rung == 3                     # the ladder ran to the end: no stopped drawing


def test_pitch_independent_stop_still_tries_all_labels(monkeypatch, dtail):
    """Finding 0: a pitch-independent stop skips the wider pitches, not the all-label fallback; the small stopped
    drawing is delivered only when nothing certifies."""
    plan = _plan(dtail, "ex_double_tail_plan.json")
    calls = _scripted_ladder(monkeypatch, dtail, plan, "pure_ok")
    d = dtail._draw_variant(plan, True, False)
    assert calls.count("ladder") == 2 and "all-label" in calls
    assert d.verified and d.rung == 100
    calls = _scripted_ladder(monkeypatch, dtail, plan, "pure_fail")
    d = dtail._draw_variant(plan, True, False)
    assert calls.count("ladder") == 2 and calls.count("all-label") == 3
    assert not d.verified and d.rung == 0 and d.info["rung_failures"][-1].get("pitch_independent")


# ------------------------------------------------------------------------------------------ findings 3 / 6 / 15
def test_declared_pins_switch_is_threaded_like_the_others():
    from n2s.config import Repr
    from n2s.engineer import engine
    from probe.m3 import drawing
    from probe.m3.config import ProbeConfig
    assert Repr().declared_pins is True and ProbeConfig().declared_pins is True
    assert '"declared_pins"' in inspect.getsource(drawing.draw)
    assert inspect.getsource(engine.Engine).count('"declared_pins"') >= 2


def test_vertical_text_side_follows_the_geometry_context():
    """The draw.io object writer and realize._label_box agree on the side of one-line text for every side / vertical
    class, flipped or not, with and without round6_text_geometry (the rule search: round-6 right side)."""
    from n2s.drawio import _label_style_r3, _sym_class
    from n2s.realize import _label_box, round6_text_geometry
    from n2s.schematic import Inst
    from n2s.symbols import LIB
    seen = set()
    for ctx in (False, True):
        for name, sym in LIB.items():
            cls = _sym_class(name)
            if cls not in ("side", "vert"):
                continue
            for flip in (False, True):
                i = Inst(id="d", sym=sym, x=100, y=100, flipH=flip, role="device", label="RLOAD1")
                if ctx:
                    with round6_text_geometry():
                        st, b = _label_style_r3(i, 1), _label_box(i)
                else:
                    st, b = _label_style_r3(i, 1), _label_box(i)
                if b is None:
                    continue
                left = "labelPosition=left" in st
                assert left == (b[2] <= 100 + 1e-6), (name, flip, ctx, st, b)
                if cls == "vert" and flip:
                    assert left == (not ctx)
                    seen.add(ctx)
    assert seen == {False, True}


def test_piece_label_order_is_round6_under_the_context():
    """Middle-first piece labels are a round-6b change: under round6_text_geometry the candidates keep round 6's
    order (the first straight cell of the routed piece); otherwise the middle of the piece is named."""
    from n2s.realize import G, _place_label_near, round6_text_geometry
    from n2s.schematic import Schematic
    edges = [((x, 0), (x + 1, 0)) for x in range(10)]
    a = _place_label_near(Schematic(name="a"), [], edges, "n1", set(), set())
    with round6_text_geometry():
        b = _place_label_near(Schematic(name="b"), [], edges, "n1", set(), set())
    assert a[1].pin_xy("t")[0] == 5 * G
    assert b[1].pin_xy("t")[0] == 1 * G


@pytest.fixture(scope="module")
def cmfb_rules():
    from n2s.engineer.engine import Engine
    eng = Engine(BENCH / "cdb_lfa_telescopic_ota_fully_differential_sc_cmfb/input.sp")
    return eng, eng.rules_draft()


def test_rule_search_selects_as_round6_on_sc_cmfb(cmfb_rules):
    """sc_cmfb: the round-6 search found no certified candidate (the declared-pin false alarm) and fell back to idx 0;
    with the declared pins switched off inside the search it selects idx 0 again, and the current engine's redraw (pins
    drawn) certifies it. The record describes the delivered redraw (finding 8)."""
    eng, d = cmfb_rules
    assert d.info["selected_idx"] == 0
    assert d.verified and d.info["port_policy_redraw"] is not None
    assert d.metrics.get("rung") == d.rung and d.info["search_metrics"]["verified"] is False


def test_declared_pins_off_restores_round6_and_on_puts_them_on_the_grid(cmfb_rules):
    from n2s.engineer.plan import from_placement, validate
    eng, d = cmfb_rules
    plan = validate(from_placement(d.pl, d.labels).to_dict(), eng.c, rails=eng.rails)
    on = eng._draw_variant(plan, True, False)
    assert {"vdd", "vss"} <= set(on.sch.meta.get("unconnected_ports", []))
    for i in on.sch.insts.values():                        # finding 23: every port pin on the 10-unit grid
        if i.role == "port":
            assert all(v % 10 == 0 for v in i.pin_xy("t")), (i.id, i.pin_xy("t"))
    free = [i for i in on.sch.insts.values() if i.role == "port" and (i.net or i.label) in ("vdd", "vss")]
    left = [i.pin_xy("t")[0] for i in on.sch.insts.values() if i.role == "port" and not i.flipH and i not in free]
    assert free and all(i.pin_xy("t")[0] == min(left) for i in free)     # the outermost left pin column
    eng.cfg = replace(eng.cfg, declared_pins=False)
    try:
        off = eng._draw_variant(plan, True, False)
    finally:
        eng.cfg = replace(eng.cfg, declared_pins=True)
    assert not off.sch.meta.get("unconnected_ports")


def test_free_port_pin_lands_on_the_interface_column_grid():
    from n2s.realize import _place_free_port
    from n2s.schematic import Inst, Schematic
    from n2s.symbols import LIB
    s = Schematic(name="t")
    s.add(Inst(id="dev_M1", sym=LIB["nmos3"], x=200, y=100, role="device", label="M1"))
    s.add(Inst(id="port_a", sym=LIB["port"], x=140, y=125, role="port", net="a", label="a"))      # pin (150, 130)
    s.add(Inst(id="port_b", sym=LIB["port_in"], x=130, y=145, role="port", net="b", label="b"))   # pin (150, 150)
    p = _place_free_port(s, "vdd", set(), LIB["port_inout"])
    px, py = p.pin_xy("t")
    assert px == 150 and py % 10 == 0 and py >= 190


# ------------------------------------------------------------------------------------------ findings 7 / 17
def test_label_port_edge_off_wires_the_plan_edge_pin(dtail):
    """label_port_edge=False with a plan side: the pre-audit form - the edge pin wired to the anchor pin, the other
    pins labelled (label_ports_kept); on: labels at every pin and a standalone edge pin."""
    plan = _plan(dtail, "ex_double_tail_plan.json", CLK="left")
    pins = sum(1 for dev in dtail.c.devices for n in dev.pins.values() if n == "CLK")
    old = dtail.cfg                         # round 6b v3: label_port_edge is off by default (no floating pins)
    dtail.cfg = replace(old, label_port_edge=True)
    try:
        on = dtail._draw_variant(plan, True, False)
    finally:
        dtail.cfg = old
    assert on.verified and "CLK" in on.sch.meta.get("label_ports_edge", [])
    dtail.cfg = replace(old, label_port_edge=False)
    try:
        off = dtail._draw_variant(plan, True, False)
    finally:
        dtail.cfg = old
    assert off.verified and "CLK" in off.sch.meta.get("label_ports_kept", [])
    labs = [i for i in off.sch.insts.values() if i.role == "netlabel" and (i.net or i.label) == "CLK"]
    assert len(labs) == pins - 1


def test_straight_tap_order_follows_the_plan_port_switches(monkeypatch, dtail):
    import n2s.realize as RZ
    plan = _plan(dtail, "ex_double_tail_plan.json")
    seen = []
    orig = RZ._place_port_edge

    def rec(sch, anchor, net, side, blocked, avoid, **kw):
        seen.append((net, kw.get("span")))
        return orig(sch, anchor, net, side, blocked, avoid, **kw)
    monkeypatch.setattr(RZ, "_place_port_edge", rec)
    sided = {n for n, s in plan.ports.items() if s in ("left", "right")} - set(plan.labels)
    dtail._draw_variant(plan, True, False)
    assert any(s is not None for n, s in seen if n in sided)
    seen.clear()
    dtail.cfg = replace(dtail.cfg, port_band_pitch=False, port_lead_level=False)
    try:
        dtail._draw_variant(plan, True, False)
    finally:
        dtail.cfg = replace(dtail.cfg, port_band_pitch=True, port_lead_level=True)
    assert seen and all(s is None for n, s in seen if n in sided)


# ------------------------------------------------------------------------------------------ finding 22
def test_standalone_edge_pin_cell_stays_blocked(monkeypatch, dtail):
    """A labelled port net's edge pin stands alone (joined by name): its pin cell is blocked while routing, so no other
    net's wire can touch the pin (extract joins a pin lying on any wire)."""
    import n2s.routers as RT
    from n2s.config import profile
    from n2s.engineer.plan import compile_placement
    from n2s.netlist import rail_context
    from n2s.realize import G, realize
    from probe.m3.drawing import PITCH_LADDER, _patched
    plan = _plan(dtail, "ex_double_tail_plan.json")
    caught = []
    for name in list(RT.ROUTERS):
        if RT.LEVEL.get(name) == "grid":
            fn = RT.ROUTERS[name]
            monkeypatch.setitem(RT.ROUTERS, name, lambda t, b, *a, _fn=fn, **k: (caught.append(set(b)), _fn(t, b, *a, **k))[1])
    ctx = dtail.ctx
    pl = compile_placement(plan, ctx)
    sides = {n: ("L" if s == "left" else "R") for n, s in plan.ports.items() if s in ("left", "right")}
    cfg = profile("r3").replace(containers="off", representation={"label_port": "keep", "port_bar": True})
    with rail_context(ctx.rm.supply, ctx.rm.ground), _patched(dtail.cfg):
        sch = realize(ctx.c, pl, ctx.st, label_nets=set(plan.labels), pitch=PITCH_LADDER[0], cfg=cfg,
                      port_sides=sides, route_kw={"rrr_iters": 4})
    alone = set(sch.meta.get("label_ports_edge", [])) | (set(sch.meta.get("auto_port_named", []))
                                                          - set(sch.meta.get("auto_port_wired", [])))
    assert alone and len(caught) == 1
    for i in sch.insts.values():
        if i.role == "port" and (i.net or i.label) in alone:
            px, py = i.pin_xy("t")
            assert (px // G, py // G) in caught[0]
            for w in sch.wires:
                for (x0, y0), (x1, y1) in zip(w.pts, w.pts[1:]):
                    on = min(x0, x1) <= px <= max(x0, x1) and min(y0, y1) <= py <= max(y0, y1)
                    assert not on or w.net == (i.net or i.label), (i.id, w.net)


# ------------------------------------------------------------------------------------------ finding 20
def test_multiline_cell_text_box_is_where_the_house_writer_draws():
    """Amplifier-shaped cell with a 2-line label ('XI1' / 'OPAMP'): the reserved box holds both house-writer lines at
    cell_text_xy (beside the body), flipped or not; the draw.io copy starts at the same corner."""
    from n2s.display import line_boxes
    from n2s.engineer.cells import cell_symbol
    from n2s.realize import CELL_NAMES_SIDE, _label_box, cell_text_xy, label_style
    from n2s.schematic import Inst
    sym = cell_symbol("OPAMP", ["inp", "inn", "out", "vdd", "vss"])
    added = sym.name not in CELL_NAMES_SIDE
    CELL_NAMES_SIDE.add(sym.name)
    try:
        (nx, ny), (cx, cy) = cell_text_xy(sym)
        assert ny > 0                                         # amplifier shape: beside the body's upper part
        for flip in (False, True):
            i = Inst(id="dev_XI1", sym=sym, x=200, y=300, flipH=flip, role="device", label="XI1\nOPAMP",
                     attrs={"n2s_label_dy": "8"})
            b = _label_box(i)
            one = _label_box(Inst(id="dev_XI1", sym=sym, x=200, y=300, flipH=flip, role="device", label="XI1"))
            assert b[1] <= 300 + ny - 3 + 1e-6 and b[3] >= 300 + ny + 26 - 1e-6     # both house lines, no dy
            assert b[1] == one[1] and (b[0] >= 200 + sym.w if not flip else b[2] <= 200)
            frag, (dx, dy) = label_style(i)
            st = dict(kv.split("=", 1) for kv in frag.strip(";").split(";"))
            cell = SimpleNamespace(lines=["XI1", "OPAMP"], geom=(200, 300, sym.w, sym.h), offset=(dx, dy))
            boxes = line_boxes(cell, st)
            assert abs(boxes[0][1] - (300 + ny)) < 1e-6
            for bx in boxes:
                assert b[0] - 1e-6 <= bx[0] and bx[2] <= b[2] + 1e-6 and b[1] <= bx[1] and bx[3] <= b[3] + 1e-6
    finally:
        if added:
            CELL_NAMES_SIDE.discard(sym.name)


# ------------------------------------------------------------------------------------------ finding 8
def test_rules_draft_record_describes_the_delivered_redraw(monkeypatch):
    import probe.m3.drawing as DR
    import probe.m3.search  # noqa: F401  the search keeps its own reference to draw
    from n2s.engineer.engine import Engine
    eng = Engine(BENCH / "ag_389/input.sp")
    orig = DR.draw

    def draw(ctx, pl, labels=frozenset(), cfg=None):           # the redraw reports a recognisable rung
        sch, rung, ok, text = orig(ctx, pl, labels, cfg)
        return sch, rung + 2, ok, text
    monkeypatch.setattr(DR, "draw", draw)
    d = eng.rules_draft()
    assert d.verified and d.rung == d.info["port_policy_redraw"] >= 2
    assert d.metrics["rung"] == d.rung
    assert d.info["search_metrics"]["rung"] == d.rung - 2


# ------------------------------------------------------------------------------------------ finding 16
R2_GOLDEN = {"ag0920/0": "2acbd981a2d1", "ag0920/22": "badef560655f", "ag1350/0": "f83a3cc55903",
             "ag1350/21": "307d889f9434", "ag2404/0": "4adac3fb7318", "ag2404/2": "8e05a043e4be"}


@pytest.mark.skipif(os.environ.get("PYTHONHASHSEED") != "0", reason="r2 hashes need PYTHONHASHSEED=0")
def test_profile_r2_stays_byte_identical(monkeypatch):
    """Regression gate R-3: realize + the round-2 writer under profile 'r2' give the round-2 bytes (hashes of 43f81de,
    identical at e4cd666 and 1115606): the round-6b text geometry, port and label policy are r3 changes."""
    for k, v in (("N2S_PROFILE", "r2"), ("N2S_CPSAT_WORKERS", "1"), ("N2S_CPSAT_DET", "1"),
                 ("N2S_DATA", str(ROOT / "data"))):
        monkeypatch.setenv(k, v)
    from n2s import datasets as D
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.netlist import is_ground, is_supply
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    if not D.AG_PATH.exists():                     # the module may have been imported before N2S_DATA was set
        monkeypatch.setattr(D, "AG_PATH", ROOT / "data/raw/analoggenie.jsonl")
    if not D.AG_PATH.exists():
        pytest.skip("AnalogGenie source not available")
    r2 = profile("r2")
    items = {it["id"]: it for it in D.analoggenie() if it["id"] in {"ag0920", "ag1350", "ag2404"}}
    got = {}
    for cid in ("ag0920", "ag1350", "ag2404"):
        c = items[cid]["circuit"]
        st = recognize(c, cfg=r2)
        pl = place(c, st, time_limit=5, cfg=r2)
        alln = {n for n in c.nets() if not (is_ground(n) or is_supply(n))}
        for ln in (set(), alln):
            x = to_drawio(realize(c, pl, st, label_nets=ln, cfg=r2), cfg=r2)
            got[f"{c.name}/{len(ln)}"] = hashlib.sha1(x.encode()).hexdigest()[:12]
    assert got == R2_GOLDEN


def test_r2_writer_keeps_the_round2_label_style():
    from n2s.drawio import _label_style
    from n2s.schematic import Inst
    from n2s.symbols import LIB
    vert = next(n for n in LIB if n.endswith("_v"))
    for name in ("nmos3", vert):
        for flip in (False, True):
            st = _label_style(Inst(id="d", sym=LIB[name], x=0, y=0, flipH=flip, role="device", label="R1"))
            assert "spacing=2;" in st
            if name == vert:
                assert st.startswith("labelPosition=right")


# ------------------------------------------------------------------------------------------ finding 4
def test_fidelity_honoured_keeps_the_round6_meaning():
    from n2s.engineer.engine import fidelity
    from n2s.schematic import Schematic
    plan = SimpleNamespace(devices={})

    def fid(rollbacks, merged=()):
        s = Schematic(name="f")
        s.meta.update(label_rollbacks=list(rollbacks), label_merged=list(merged))
        return fidelity(plan, SimpleNamespace(sch=s, port_sides={}, rung=0))
    f = fid(["vbiasn"], ["net7"])
    assert f["honoured"] is False and f["honoured_wires_ok"] is True       # a planned label drawn as a wire counts
    f = fid([], ["net7"])
    assert f["honoured"] is True                                           # merged pieces are plan-language (R6.2)
    f = fid(["clk"])
    assert f["honoured"] is False and f["honoured_wires_ok"] is False


# ------------------------------------------------------------------------------------------ finding 5
def test_reselect_uses_the_live_selection_key():
    """scripts/r6_reselect.choose and Session.select deliver the same version: score, then the smaller drawing, then
    the latest; an operations action's intermediate redraw is never a candidate."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import r6_reselect
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    from n2s.engineer.session import Session, Version

    def ver(idx, score, w, h, ok=True, inter=False, tag="rev"):
        return Version(idx=idx, tag=tag, dir=Path("."), sch=Path(f"v{idx}.sch"), png=Path(f"v{idx}.png"), sha256="",
                       electrical_ok=ok, lvs={}, review={"score": score, "metrics": {"width": w, "height": h}},
                       engine_info={"intermediate": True} if inter else {})
    cases = [
        [ver(0, 4.85, 640, 560), ver(1, 4.85, 700, 560)],                          # tie: the smaller drawing
        [ver(0, 7.75, 1000, 700), ver(1, 7.75, 940, 700), ver(2, 7.75, 1000, 700)],
        [ver(0, 5.0, 100, 100), ver(1, 3.0, 100, 100, inter=True), ver(2, 4.0, 900, 900)],   # intermediate skipped
        [ver(0, 5.0, 100, 100), ver(1, 5.0, 100, 100), ver(2, 2.0, 50, 50, ok=False)],       # exact tie: latest
        [ver(0, 3.0, 10, 10), ver(1, 9.0, 10, 10), ver(2, 1.0, 10, 10, inter=True)],         # 'last' skips it too
    ]
    for vs in cases:
        sess = SimpleNamespace(versions=vs, events=[])
        for pol in ("best", "last"):
            live = Session.select(sess, pol)
            v, _ = r6_reselect.choose([x.summary() for x in vs], pol)
            assert (live.idx if live else None) == (v["idx"] if v else None), (pol, [x.idx for x in vs])
    v, _ = r6_reselect.choose([ver(0, 4.85, 640, 560, tag="rules").summary(),
                               ver(1, 4.85, 700, 560, tag="redraw").summary()], "redraw")
    assert v["idx"] == 0
