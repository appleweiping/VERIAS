"""Round-6b fairness fix of the direct-drawing baseline (arms 'direct' / 'direct_loop'), without model calls.

The round-6 direct prompt offered a fixed list of 21 symbols: no cell / black-box symbol, no npn4/pnp4, no switch glyph,
and llm_direct.to_schematic skipped a component with an unknown symbol silently. These tests check that the library
offered per circuit (llm_direct.direct_library) draws every device with all its terminals, that a scripted direct
drawing made from the engine's own rules draft converts with no dropped component (and, with xschem, is electrically
exact through the loop's direct branch), and that an unknown symbol or a missing pin is an explicit build error.

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_direct_baseline.py -q
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/r6_bench"
BLACKBOX = BENCH / "i2n_016/input.sp"                         # X1 ... OPAMP_SE (undefined macro), dev split
HIER = BENCH / "cdb_wl_double_tail_sense_amplifier/input.sp"  # three cells below the top, dev split
BJT4 = BENCH / "ag_605/input.sp"                              # Q0 IOUT1 IB1 net3 0 npn (substrate pin), dev split
HAS_XSCHEM = shutil.which("xschem") is not None
SMALL = {"target": 1, "max_attempts": 4, "max_seconds": 60, "proxy_candidates": 1}   # one rules draft, quickly


@pytest.fixture(autouse=True)
def _cell_registry():
    """Cell symbols are a process-wide registry (n2s.realize.CELL_SYMBOLS): restore it after each test."""
    import n2s.realize as RZ
    from n2s.xs import house
    saved = dict(RZ.CELL_SYMBOLS), set(RZ.CELL_NAMES_SIDE), dict(house.CELL_PORT_SPELLING)
    yield
    RZ.CELL_SYMBOLS.clear(), RZ.CELL_SYMBOLS.update(saved[0])
    RZ.CELL_NAMES_SIDE.clear(), RZ.CELL_NAMES_SIDE.update(saved[1])
    house.CELL_PORT_SPELLING.clear(), house.CELL_PORT_SPELLING.update(saved[2])


def _register(cell, view):
    """Register a drawn cell's symbol exactly as n2s.engineer.design.run_design does after drawing it."""
    import n2s.realize as RZ
    from n2s.engineer.cells import cell_symbol
    from n2s.xs.house import CELL_PORT_SPELLING
    ports = [p.name for p in (view.interface.ports if getattr(view, "interface", None) else [])] or list(view.ports)
    RZ.CELL_SYMBOLS[cell] = cell_symbol(cell, ports, view)
    CELL_PORT_SPELLING[cell] = dict(getattr(view, "port_spelling", None) or {})
    RZ.CELL_NAMES_SIDE.add(RZ.CELL_SYMBOLS[cell].name)


def _top_engine():
    """Engine of the top cell of the hierarchical deck, its children registered first (run_design order)."""
    from n2s.engineer.design import cell_views
    from n2s.engineer.engine import Engine
    views = cell_views(HIER)
    assert len(views) == 4 and views[-1][1], [v[0] for v in views]
    for cell, is_top, view in views[:-1]:
        _register(cell, view)
    cell, _, view = views[-1]
    return Engine(HIER, cell, item={"id": cell, "circuit": view, "path": str(HIER)})


def _engine(deck):
    from n2s.engineer.engine import Engine
    return _top_engine() if deck == HIER else Engine(deck)


def _terminals(inst):
    """{device terminal: point} of a drawn device instance."""
    return {inst.pin_map.get(sr, sr): inst.pin_xy(sr) for sr in inst.sym.pins}


def _direct_json(sch, lib) -> dict:
    """The engine's draft in the direct drawing format: every device with the engine's symbol (flips chosen so that
    every terminal lands where the engine drew it: the direct format has no pin map), rails and ports as gnd / vdd /
    port glyphs on their pin points, net labels on their anchors, wires and junctions as drawn."""
    from n2s.symbols import LIB
    comps, labels = [], []
    for i in sch.insts.values():
        if i.role == "device":
            want = _terminals(i)
            sym = lib.symbols[i.sym.name]
            pm = lib.pin_map(i.dev, sym.name)
            flips = [(i.flipH, i.flipV), (i.flipH, not i.flipV), (not i.flipH, i.flipV), (not i.flipH, not i.flipV)]
            fh, fv = next(f for f in flips if all(sym.pin(sr, i.x, i.y, *f) == want[pm.get(sr, sr)] for sr in sym.pins))
            comps.append({"name": i.dev, "symbol": sym.name, "x": i.x, "y": i.y, "flipH": fh, "flipV": fv})
        elif i.role in ("gnd", "vdd", "vneg", "body", "port"):
            g = LIB["vdd" if i.role == "vdd" else "port" if i.role == "port" else "gnd"]
            (px, py), (tx, ty) = i.pin_xy("t"), g.pins["t"]
            comps.append({"name": i.id, "symbol": g.name, "x": px - (g.w - tx if i.flipH else tx), "y": py - ty,
                          "flipH": bool(i.flipH), "flipV": False, "net": i.net or i.label or "0"})
        elif i.role == "netlabel":
            px, py = i.pin_xy("t")
            labels.append({"net": i.net or i.label, "x": px, "y": py})
    return json.loads(json.dumps({"components": comps, "labels": labels,
                                  "wires": [[list(p) for p in w.pts] for w in sch.wires],
                                  "junctions": [[x, y] for (x, y, _n) in sch.dots.values()]}))


# ------------------------------------------------------------------------------------------- the library offered
@pytest.mark.parametrize("deck", [BLACKBOX, BJT4], ids=["blackbox", "bjt4"])
def test_library_draws_every_device_with_all_its_terminals(deck):
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.loop import DIRECT_HELP, _direct_lib
    eng = _engine(deck)
    lib = direct_library(eng.c)
    text = DIRECT_HELP.format(lib=_direct_lib(eng.c))
    for d in eng.c.devices:
        if not d.pins:
            continue
        ok = lib.usable[d.name]
        assert ok, f"no symbol offered for {d.name} ({d.kind})"
        full = [n for n in ok if set(lib.pin_map(d.name, n).get(sr, sr) for sr in lib.symbols[n].pins) == set(d.pins)]
        assert full, f"{d.name}: no offered symbol draws all of {sorted(d.pins)} (bulk / substrate included)"
        assert d.name in text and all(f"- {n}: size" in text for n in ok)
    names = {d.name: d for d in eng.c.devices}
    if deck == BLACKBOX:
        assert lib.usable["X1"] == ["sub_OPAMP_SE_3"] and "black box OPAMP_SE" in text
        assert "p0 (inn) = net3, p1 (inp) = net2, p2 (out) = net7" in text
        assert names["X1"].kind == "blackbox"
    else:
        # round 6b: a substrate on node 0 is the SPICE default, so the 3-terminal BJT the engine draws is offered too
        assert all(lib.usable[q] == ["npn", "npn4"] for q in ("Q0", "Q1")) and "s=(20,60)" in text


def test_library_of_every_cell_of_a_hierarchical_design():
    """Each cell's view offers the symbols of the cells it instantiates (registered children first, as run_design)."""
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.design import cell_views
    seen_cells = 0
    for cell, is_top, view in cell_views(HIER):
        lib = direct_library(view)
        for d in view.devices:
            ok = lib.usable[d.name]
            assert ok, f"{cell}: no symbol offered for {d.name} ({d.kind})"
            if d.kind == "subckt":
                seen_cells += 1
                sym = lib.symbols[ok[0]]
                assert ok[0].startswith("sub_") and set(sym.pins) == set(d.pins), (cell, d.name, ok)
        _register(cell, view)
    assert seen_cells == 3                                    # xI0, xI1 in common_centroid_np; xI2 in the top cell


# ------------------------------------------------------------------------------------------- scripted drawings
@pytest.mark.parametrize("deck", [BLACKBOX, BJT4, HIER], ids=["blackbox", "bjt4", "hier_top"])
def test_scripted_direct_drawing_of_the_rules_draft_drops_nothing(deck):
    from n2s.baselines.llm_direct import direct_library, to_schematic
    eng = _engine(deck)
    draft = eng.rules_draft(budget=SMALL)
    lib = direct_library(eng.c)
    obj = _direct_json(draft.sch, lib)
    sch = to_schematic(obj, eng.c.name, c=eng.c)
    want = {i.dev: _terminals(i) for i in draft.sch.insts.values() if i.role == "device"}
    got = {i.dev: _terminals(i) for i in sch.insts.values() if i.role == "device"}
    placed = [i.dev for i in sch.insts.values() if i.role == "device"]
    assert sorted(placed) == sorted(d.name for d in eng.c.devices if d.pins)   # every device, once
    assert got == want                                          # every terminal where the engine drew it
    from n2s.railspec import implicit_pin
    for d in eng.c.devices:
        missing = {r for r in set(d.pins) - set(got[d.name]) if not implicit_pin(d, r, eng.c.interface)}
        assert missing <= ({"b"} if d.kind in ("nmos", "pmos") else set()), (d.name, missing)   # (implied bulk;
        #                                                         round 6b: a BJT substrate on node 0 is the default)
    assert len(sch.wires) == len(draft.sch.wires) and not sch.meta.get("dropped")
    if deck == HIER:
        assert next(i for i in sch.insts.values() if i.dev == "xI2").sym.name == "sub_common_centroid_np_4"


def test_unknown_symbol_and_missing_pins_are_explicit_errors():
    from n2s.baselines.llm_direct import DirectDrawingError, to_schematic
    from n2s.engineer.loop import _direct_draft
    eng = _engine(BJT4)
    base = {"components": [{"name": "Q0", "symbol": "npn4", "x": 0, "y": 0},
                           {"name": "R0", "symbol": "res_v", "x": 100, "y": 0}]}
    assert len(to_schematic(base, "t", c=eng.c).insts) == 2
    assert len(to_schematic({"components": [{"name": "Q1", "symbol": "npn", "x": 0, "y": 0}]}, "t",
                            c=eng.c).insts) == 1           # round 6b: substrate on node 0 implied (SPICE default)
    bad = {"components": base["components"] + [{"name": "Q1", "symbol": "res_v", "x": 200, "y": 0},
                                                {"name": "R1", "symbol": "resistor", "x": 300, "y": 0},
                                                {"name": "M9", "symbol": "res_v", "x": 400, "y": 0}]}
    with pytest.raises(DirectDrawingError) as ei:
        _direct_draft(bad, eng.c)                              # the loop's conversion: raises, never drops
    msg = str(ei.value)
    assert "R1: unknown symbol 'resistor'" in msg
    assert "Q1 (npn; terminals c b e s) cannot be drawn with res_v (no pin for c, b, e): use npn / npn4" in msg
    assert "M9: no device of the netlist has this name" in msg
    assert len(ei.value.problems) == 3
    # the round-2 reproduction path (llm_direct.run) keeps skipping, but records what it skipped
    sch = to_schematic({"components": [{"name": "R1", "symbol": "resistor"}]}, "t", strict=False)
    assert not sch.insts and sch.meta["dropped"] == ["R1: unknown symbol 'resistor' (not in the library offered "
                                                     "for this circuit)"]


# ------------------------------------------------------------------------------------------- through the loop
def _scripted_run(deck, out, obj):
    from n2s.engineer.loop import run
    from n2s.model import ScriptedClient
    client = ScriptedClient(replies=[json.dumps({"understanding": {"function": "test"}, "drawing": obj})])
    rec = run(deck, out, "direct", client=client, log=lambda *a: None)
    return rec, client


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
@pytest.mark.parametrize("deck", [BLACKBOX, BJT4], ids=["blackbox", "bjt4"])
def test_scripted_direct_drawing_is_electrically_exact_through_the_loop(deck, tmp_path):
    """The direct arm itself (system prompt with the circuit's library, conversion, xschem build, checks) accepts the
    engine's drawing written in the direct format: the devices that failed in round 6 can now be drawn."""
    from n2s.baselines.llm_direct import direct_library
    eng = _engine(deck)
    obj = _direct_json(eng.rules_draft(budget=SMALL).sch, direct_library(eng.c))
    rec, client = _scripted_run(deck, tmp_path / "ok", obj)
    sysp = client.calls[0].system
    assert ("sub_OPAMP_SE_3: size" in sysp) if deck == BLACKBOX else ("npn4: size" in sysp)
    assert rec["electrical_ok"], rec["versions"][-1]
    bad = json.loads(json.dumps(obj))
    bad["components"][0]["symbol"] = "no_such_symbol"
    rec2, _ = _scripted_run(deck, tmp_path / "bad", bad)
    v = rec2["versions"][0]
    assert not rec2["electrical_ok"] and "DirectDrawingError" in v["error"]
    assert "unknown symbol 'no_such_symbol'" in v["error"]


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_hierarchical_design_through_the_direct_arm(tmp_path):
    """Round 6: the parent cell of a hierarchical design could not draw its X instances ('missing device ...').
    run_design with the direct arm, each cell's reply being the engine's own draft of that cell in the direct format:
    every cell, the top included, is electrically exact (name-bound check + Netgen against the original deck)."""
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.design import cell_views, run_design
    from n2s.engineer.engine import Engine
    from n2s.model import ScriptedClient
    views = {cell: view for cell, _, view in cell_views(HIER)}

    def reply(req):                                     # tag 'direct:<cid>:direct'; the top cell's cid is the deck stem
        cid = req.tag.split(":")[1]
        view = views.get(cid) or list(views.values())[-1]
        eng = Engine(HIER, cid, item={"id": cid, "circuit": view, "path": str(HIER)})
        obj = _direct_json(eng.rules_draft(budget=SMALL).sch, direct_library(eng.c))
        return json.dumps({"understanding": {}, "drawing": obj})
    client = ScriptedClient(fn=reply)
    r = run_design(HIER, tmp_path / "out", "direct", client=client, log=lambda *a: None)
    assert len(client.calls) == 4 and "sub_common_centroid_np_4: size" in client.calls[-1].system
    assert r["electrical_ok"], r["cell_records"]
    for cell, cr in r["cell_records"].items():
        assert "Netgen MATCH vs original deck" in str(cr["lvs"]), (cell, cr["lvs"])


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_direct_loop_sees_why_its_first_drawing_did_not_build(tmp_path):
    """Fairness (round 6b): a first direct drawing that cannot be built is shown to the model with the build error
    (no picture yet), and its corrected drawing is built - as our own loop sees a failed build."""
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.loop import run
    from n2s.model import ScriptedClient
    eng = _engine(BJT4)
    good = _direct_json(eng.rules_draft(budget=SMALL).sch, direct_library(eng.c))
    bad = json.loads(json.dumps(good))
    bad["components"][0]["symbol"] = "no_such_symbol"
    client = ScriptedClient(replies=[json.dumps({"understanding": {}, "drawing": bad}),
                                     json.dumps({"problems": ["unknown symbol"], "action": "revise", "drawing": good}),
                                     json.dumps({"problems": [], "action": "accept", "drawing": None})])
    rec = run(BJT4, tmp_path / "dl", "direct_loop", client=client, log=lambda *a: None)
    assert [v["tag"] for v in rec["versions"]][:2] == ["direct", "drev1"]
    assert "could not be built" in client.calls[1].messages[-1].text and not client.calls[1].messages[-1].images
    assert rec["electrical_ok"]
