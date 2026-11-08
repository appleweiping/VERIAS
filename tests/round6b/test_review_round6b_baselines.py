"""Round-6b review findings 26 and 27 (baseline protocol): the baselines are drawn and verified under the SAME symbol
rules as our method, gated by the same switches (n2s.config.Repr bulk_strap / bjt_sub3 / bulk_default).

26  The ELK arm (baselines.elk.run, n2s.engineer.loop 'elk') chose its symbols by the round-2 rule: 4-terminal BJTs with
    '0' grounds beside VSS (ag_378, ag_605), 4-terminal NMOS whose bulk wires ran along the gate rows, every SC-filter
    switch 4-terminal, no strap symbols - and was then charged by the v3 checks these rules fix.
27  The direct-drawing library could not use the engine's declared bulk default (SC filter: vss and agnd are both
    drawn grounds, the engine declares 'nmos bulk = vss' and draws every switch 3-terminal): it offered only
    nmos4 / nmos_sw4 / sw_n4_h, and its drawing format could not place the declaration.

Both now use realize.bulk_policy (the engine's own block, factored out), under loop.baseline_cfg(engine).

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_review_round6b_baselines.py -q
"""
from __future__ import annotations

import dataclasses
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/r6_bench"
AG378 = BENCH / "ag_378/input.sp"          # Q0/Q1 pnp with substrate 0, NMOS bulks on VSS
AG605 = BENCH / "ag_605/input.sp"          # Q0/Q1 npn with substrate 0
SCF = BENCH / "ex_switched_capacitor_filter/input.sp"   # telescopic_ota cell + SC filter top (vss, agnd, vdd)
HAS_XSCHEM = shutil.which("xschem") is not None
MOS_BJT = ("nmos", "pmos", "npn", "pnp")
STRAP = ".subckt st VDD VSS IN BIAS OUT\nM3 OUT OUT VDD VDD pmos4\nM1 OUT IN n1 n1 nmos4\nM2 n1 BIAS VSS VSS nmos4\n" \
        ".ends st\n.end\n"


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


def _engine(deck, cid=None, **off):
    """Engine of a flat deck, or of the top cell of SCF (its OTA cell registered first, as run_design does); `off`
    switches engine rules off (the ablation)."""
    from n2s.engineer.design import cell_views, register_cell
    from n2s.engineer.engine import Engine
    views = cell_views(deck)
    if views:
        for cell, _top, view in views[:-1]:
            register_cell(cell, view)
        cell, _top, view = views[-1]
        eng = Engine(deck, cell, item={"id": cell, "circuit": view, "path": str(deck)})
    else:
        eng = Engine(deck, cid)
    if off:
        eng.cfg = dataclasses.replace(eng.cfg, **off)
    return eng


def _syms(sch):
    return {i.dev: i.sym.name for i in sch.insts.values() if i.role == "device"}


def _aliases(sch):
    return [i.label for i in sch.insts.values() if i.role == "alias"]


_DRAFTS = {}                # (deck, cell, switches off) -> the engine's draft (drawn once per module run)


def _engine_draft(eng):
    """The engine's own drawing of a grid plan (every non-rail net labelled: quick to route)."""
    from n2s.engineer.plan import validate
    key = (str(eng.deck), eng.c.name, tuple(sorted(k for k in ("bulk_strap", "bjt_sub3", "bulk_default")
                                                   if getattr(eng.cfg, k, True) is False)))
    if key not in _DRAFTS:
        c = eng.c
        devs = [d.name for d in c.devices if d.pins]
        raw = {"devices": {d: {"col": i % 6, "row": i // 6} for i, d in enumerate(devs)},
               "labels": [n for n in c.nets() if n not in eng.rails]}
        d = eng._draw_variant(validate(raw, c, rails=eng.rails, source="saved"), True, False)
        assert d.verified
        _DRAFTS[key] = d
    return _DRAFTS[key]


def _elk(eng):
    from n2s.engineer.loop import elk_drawing
    return elk_drawing(eng)[0]                      # the loop's elk branch


def _certificate(eng, sch) -> dict:
    """The r3 certificate of a drawing (pipeline.evaluate; exact_bound = name-bound exact, bulks included)."""
    from n2s.config import profile
    from n2s.pipeline import evaluate
    sch.meta.update(writer="object", profile="r3")
    return evaluate(eng.c, sch, cfg=profile("r3"))


# ============================================================================================ 26: the ELK arm
@pytest.mark.parametrize("deck", [AG378, AG605, SCF], ids=["ag_378", "ag_605", "sc_filter_top"])
def test_elk_draws_the_engine_symbols_and_stays_exact(deck):
    """ELK picks, device by device, the symbol the engine draws (3-terminal BJT on node 0 and no '0' glyph, NMOS
    3-terminal on VSS once node 0 is not planned, every SC switch 3-terminal under the declared 'nmos bulk = vss'
    with its visible cell) and its drawing stays name-bound exact (bulks included)."""
    eng = _engine(deck, deck.parent.name)
    draft = _engine_draft(eng)
    sch = _elk(eng)
    assert _syms(sch) == _syms(draft.sch)
    s = _syms(sch)
    glyph_nets = {i.net for i in sch.insts.values() if i.role in ("gnd", "vdd", "vneg", "body")}
    if deck == AG378:
        assert s["Q0"] == s["Q1"] == "pnp" and s["M3"] == s["M5"] == "nmos3" and "0" not in glyph_nets
    elif deck == AG605:
        assert s["Q0"] == s["Q1"] == "npn" and "0" not in glyph_nets
    else:
        nm = [d.name for d in eng.c.devices if d.kind == "nmos"]
        assert len(nm) == 12 and all(s[m] == "nmos3" for m in nm)
        assert _aliases(sch) == _aliases(draft.sch) == ["nmos bulk = vss"]
    cert = _certificate(eng, sch)
    assert cert["exact_bound"] and cert["exact_topo"], cert.get("issues")
    if deck == SCF:                      # the drawing relies on its declaration: without it the bulks are ambiguous
        sch.insts.pop(next(i.id for i in sch.insts.values() if i.role == "alias"))
        assert not _certificate(eng, sch)["exact_bound"]


def test_elk_follows_the_engine_switches():
    """An ablation that switches a rule off removes it from ELK too: bjt_sub3 / bulk_default off -> 4-terminal BJTs on
    a '0' glyph and 4-terminal NMOS (the engine's round-6 form); bulk_strap off -> no strap symbol."""
    import tempfile
    off = _engine(AG378, "ag_378", bjt_sub3=False, bulk_default=False)
    s0, d0 = _elk(off), _engine_draft(off)
    assert _syms(s0) == _syms(d0.sch)
    assert _syms(s0)["Q0"] == "pnp4" and _syms(s0)["M3"] == "nmos4"
    assert any(i.role == "gnd" and i.net == "0" for i in s0.insts.values())
    with tempfile.TemporaryDirectory() as td:
        deck = Path(td) / "st.sp"
        deck.write_text(STRAP, encoding="utf-8")
        on, no = _engine(deck, "st"), _engine(deck, "st", bulk_strap=False)
        assert _syms(_elk(on))["M1"] == "nmos_bs3" and _syms(_elk(no))["M1"] == "nmos4"
        assert _syms(_elk(on)) == _syms(_engine_draft(on).sch)


def test_elk_round2_profile_is_the_round2_drawing():
    """Profile r2 (bulk_rule / rail_text 'r2') keeps the round-2 ELK baseline: 4-terminal BJTs and NMOS, '0' glyphs
    named by the round-2 text rule (two ground rails: every ground glyph named)."""
    from n2s.baselines import elk
    from n2s.config import profile
    eng = _engine(AG378, "ag_378")
    with eng.ctx.rails_ctx():
        sch = elk.run(eng.c, cfg=profile("r2"))
    s = _syms(sch)
    assert s["Q0"] == "pnp4" and s["M3"] == "nmos4" and not _aliases(sch)
    zero = [i for i in sch.insts.values() if i.role == "gnd" and i.net == "0"]
    assert zero and all(i.label == "0" for i in zero)


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_loop_elk_arm_draws_under_the_engine_config(tmp_path, monkeypatch):
    """The loop's elk branch passes the engine's configuration (loop.baseline_cfg): with the BJT-substrate and
    bulk-default rules switched off on the engine, ELK draws the round-6 symbols; on, the round-6b ones. Both are
    exact in xschem (name-bound + Netgen against the deck)."""
    from n2s.baselines import elk
    from n2s.engineer.loop import run
    seen = []
    real = elk.run

    def spy(c, *a, cfg=None, **k):
        seen.append(cfg)
        return real(c, *a, cfg=cfg, **k)
    monkeypatch.setattr(elk, "run", spy)
    for tag, off in (("on", {}), ("off", {"bjt_sub3": False, "bulk_default": False})):
        rec = run(AG378, tmp_path / tag, "elk", engine=_engine(AG378, "ag_378", **off), log=lambda *a: None)
        assert rec["electrical_ok"], rec["lvs"]
        text = next((tmp_path / tag / "steps").glob("*_elk/*.sch")).read_text(encoding="utf-8")
        assert ("pnp4" in text) if off else ("pnp4" not in text and "{n2s_pnp_" in text), tag
    assert [c.representation.bjt_sub3 for c in seen] == [True, False]


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_elk_names_a_context_rail_port_it_routes_as_a_net(tmp_path):
    """Double-tail sense amplifier: the rail context makes the port 'vps' a supply, but the engine (railspec) draws it
    as a net, and so does ELK now. The loop's ELK drawing names it as a port (ensure_ports used to skip every
    context rail, so the drawing had an unnamed vps net and a stray 'vps' pin: name-bound FAIL, Netgen
    PIN_MISMATCH); the whole design is exact."""
    from n2s.engineer.design import run_design
    deck = BENCH / "cdb_wl_double_tail_sense_amplifier/input.sp"
    r = run_design(deck, tmp_path / "out", "elk", log=lambda *a: None)
    assert r["electrical_ok"], r["cell_records"]
    for cell, cr in r["cell_records"].items():
        assert "Netgen MATCH vs original deck" in str(cr["lvs"]), (cell, cr["lvs"])


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_elk_arm_of_the_sc_filter_is_exact_in_xschem(tmp_path):
    """The whole SC-filter design through the elk arm (both cells): the top cell is drawn with 3-terminal switches
    and its saved file shows 'nmos bulk = vss'; every cell is name-bound exact and Netgen MATCHes the deck."""
    from n2s.engineer.design import run_design
    r = run_design(SCF, tmp_path / "out", "elk", log=lambda *a: None)
    assert r["electrical_ok"], r["cell_records"]
    for cell, cr in r["cell_records"].items():
        assert "Netgen MATCH vs original deck" in str(cr["lvs"]), (cell, cr["lvs"])
    top = next((tmp_path / "out" / "cells" / "switched_capacitor_filter" / "steps").glob("*_elk/*.sch"))
    text = top.read_text(encoding="utf-8")
    assert "nmos bulk = vss" in text and "nmos4" not in text


# ============================================================================================ 27: the direct library
def test_direct_library_offers_the_declared_bulk_default():
    """SC filter top: the library declares 'nmos bulk = vss' as the engine does and offers the 3-terminal NMOS and
    switch symbols; with the switch off, only the 4-terminal ones (the engine's round-6 form)."""
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.loop import baseline_cfg
    eng = _engine(SCF)
    nm = [d.name for d in eng.c.devices if d.kind == "nmos"]
    with eng.ctx.rails_ctx():
        lib = direct_library(eng.c, cfg=baseline_cfg(eng))
        off = _engine(SCF, bulk_default=False)
        lib0 = direct_library(off.c, cfg=baseline_cfg(off))
    assert lib.bulk_default == {"nmos": "vss"}
    assert all({"nmos3", "nmos_sw3", "sw_n3_h"} <= set(lib.usable[m]) for m in nm)
    assert "Declared bulk default" in lib.doc() and "declares 'nmos bulk = vss'" in lib.doc()
    assert "- nmos3: size" in lib.doc()
    assert not lib0.bulk_default and all(lib0.usable[m] == ["nmos4", "nmos_sw4", "sw_n4_h"] for m in nm)
    assert "bulk = vss" not in lib0.doc()


def test_direct_library_drops_an_undrawn_node0_like_the_engine():
    """ag_378: node 0 is only the BJT substrate; the engine does not plan it, so M3/M5 imply their VSS bulk and the
    library offers nmos3 (it did not); with bjt_sub3 and bulk_default off (the engine's round-6 form), '0' is planned
    again, the NMOS bulk is ambiguous and the BJTs are 4-terminal only."""
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.loop import baseline_cfg
    on, off = _engine(AG378, "ag_378"), _engine(AG378, "ag_378", bjt_sub3=False, bulk_default=False)
    with on.ctx.rails_ctx():
        lib, lib0 = direct_library(on.c, cfg=baseline_cfg(on)), direct_library(off.c, cfg=baseline_cfg(off))
    assert "nmos3" in lib.usable["M3"] and lib.usable["Q0"] == ["pnp", "pnp4"]
    assert "nmos3" not in lib0.usable["M3"] and lib0.usable["Q0"] == ["pnp4"]
    es = _syms(_engine_draft(on).sch)
    assert all(es[d.name] in lib.usable[d.name] for d in on.c.devices if d.kind in MOS_BJT)


def test_direct_library_plans_the_rails_the_engine_draws():
    """ag_393: the rail context makes net029 a ground, but the engine draws only railspec rails (VSS), so M3/M5 imply
    their VSS bulk; the library planned net029 too and withheld nmos3. Every engine symbol is now offered, and ELK
    (drawing the engine's rails) picks it."""
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.loop import baseline_cfg
    eng = _engine(BENCH / "ag_393/input.sp", "ag_393")
    with eng.ctx.rails_ctx():
        lib = direct_library(eng.c, cfg=baseline_cfg(eng))
    es = _syms(_engine_draft(eng).sch)
    assert es["M3"] == es["M5"] == "nmos3"
    assert all(es[d.name] in lib.usable[d.name] for d in eng.c.devices if d.kind in MOS_BJT)
    sch = _elk(eng)
    assert _syms(sch) == es and "net029" not in {i.net for i in sch.insts.values() if i.role == "gnd"}
    assert _certificate(eng, sch)["exact_bound"]


def _direct_json(sch, lib) -> dict:
    """An engine drawing in the direct format (as tests/round6b/test_direct_baseline.py: flips chosen so every terminal
    lands where the engine drew it), without its text blocks: the model writes no declaration."""
    from n2s.symbols import LIB
    comps, labels = [], []
    for i in sch.insts.values():
        if i.role == "device":
            want = {i.pin_map.get(sr, sr): i.pin_xy(sr) for sr in i.sym.pins}
            sym, pm = lib.symbols[i.sym.name], lib.pin_map(i.dev, i.sym.name)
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


def test_direct_drawing_relying_on_the_default_gets_its_declaration():
    """A direct drawing with 3-terminal switches converts (round 6b raised DirectDrawingError) and gets the visible
    'nmos bulk = vss' cell; the certificate reads it (exact_bound), and fails without it. A drawing with no
    3-terminal NMOS gets no declaration. (The direct format's ground glyphs stay text-less in memory - the round-2
    rule; the house writer shows each by its net name - so the copy checked here names them as the saved file does.)"""
    from n2s.baselines.llm_direct import direct_library, to_schematic
    from n2s.engineer.loop import _direct_draft, baseline_cfg
    eng = _engine(SCF)
    cfg = baseline_cfg(eng)
    draft = _engine_draft(eng)
    with eng.ctx.rails_ctx():
        lib = direct_library(eng.c, cfg=cfg)
        obj = _direct_json(draft.sch, lib)
        sch = _direct_draft(obj, eng.c, cfg).sch            # the loop's conversion
        bare = to_schematic({"components": [x for x in obj["components"] if not x["symbol"].startswith("nmos")]},
                            "t", c=eng.c, cfg=cfg)
    assert sum(_syms(sch)[d.name] == "nmos3" for d in eng.c.devices if d.kind == "nmos") == 12
    assert _aliases(sch) == ["nmos bulk = vss"] and not _aliases(bare)
    for i in sch.insts.values():
        if i.role == "gnd":
            i.label = i.net
    assert _certificate(eng, sch)["exact_bound"]
    sch.insts.pop(next(i.id for i in sch.insts.values() if i.role == "alias"))
    assert "ImpliedBulkUnresolved" in str(_certificate(eng, sch).get("issues"))


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_direct_arm_draws_the_bulk_default_exactly(tmp_path):
    """Through the loop's direct arm (system prompt with the circuit's library, conversion, xschem build, checks),
    each cell's reply being the engine's own drawing in the direct format: the top cell's prompt declares the default,
    its 3-terminal switches build, the saved file shows 'nmos bulk = vss', and every cell is exact (Netgen MATCH)."""
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.design import cell_views, run_design
    from n2s.engineer.engine import Engine
    from n2s.engineer.loop import baseline_cfg
    from n2s.model import ScriptedClient
    views = {cell: view for cell, _, view in cell_views(SCF)}

    def reply(req):                     # tag 'direct:<cid>:direct'; the top cell's cid is the deck stem
        cid = req.tag.split(":")[1]
        view = views.get(cid) or list(views.values())[-1]
        eng = Engine(SCF, cid, item={"id": cid, "circuit": view, "path": str(SCF)})
        with eng.ctx.rails_ctx():
            obj = _direct_json(_engine_draft(eng).sch, direct_library(eng.c, cfg=baseline_cfg(eng)))
        return json.dumps({"understanding": {}, "drawing": obj})
    client = ScriptedClient(fn=reply)
    r = run_design(SCF, tmp_path / "out", "direct", client=client, log=lambda *a: None)
    assert "Declared bulk default" in client.calls[-1].system and "nmos3: size" in client.calls[-1].system
    assert "Declared bulk default" not in client.calls[0].system   # the OTA cell: one ground rail, nothing declared
    assert r["electrical_ok"], r["cell_records"]
    for cell, cr in r["cell_records"].items():
        assert "Netgen MATCH vs original deck" in str(cr["lvs"]), (cell, cr["lvs"])
    top = next((tmp_path / "out" / "cells" / "switched_capacitor_filter" / "steps").glob("*_direct/*.sch"))
    assert "nmos bulk = vss" in top.read_text(encoding="utf-8")
