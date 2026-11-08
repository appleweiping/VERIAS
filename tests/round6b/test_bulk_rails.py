"""Round-6b bulk and rail clutter (bulk audit): body-to-source strap symbols, the model token stated once by the legend,
bulk-only nets named at their pins, the router's bulk exit, BJT substrates on node 0, inverted rail pins joined to their
sibling's glyph, and the checker findings that see these defects.

Every new realization behaviour has a switch in n2s.config.Repr (default True); each test also draws the round-6
form with the switch off, and every drawing must pass the engine certificate (xschem + Netgen where installed).

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_bulk_rails.py -q
"""
from __future__ import annotations

import dataclasses
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HAS_XSCHEM = shutil.which("xschem") is not None


def _deck(tmp_path, name, body):
    p = tmp_path / f"{name}.sp"
    p.write_text(f".subckt {name} {body[0]}\n" + "\n".join(body[1:]) + f"\n.ends {name}\n.end\n", encoding="utf-8")
    return p


def _engine(deck, cid, **off):
    from n2s.engineer.engine import Engine
    eng = Engine(deck, cid)
    if off:
        eng.cfg = dataclasses.replace(eng.cfg, **off)
    return eng


def _plan(eng, raw):
    from n2s.engineer.plan import validate
    return validate(raw, eng.c, rails=eng.rails, source="saved")


def _syms(d):
    return {i.dev: i.sym.name for i in d.sch.insts.values() if i.role == "device"}


# ------------------------------------------------------------------------------------------------ 1 strap symbol
STRAP = ["VDD VSS IN BIAS OUT", "M3 OUT OUT VDD VDD pmos4", "M1 OUT IN n1 n1 nmos4", "M2 n1 BIAS VSS VSS nmos4"]
STRAP_PLAN = {"devices": {"M3": {"col": 0, "row": 0}, "M1": {"col": 0, "row": 1, "gate": "left"},
                          "M2": {"col": 0, "row": 2}}, "ports": {"IN": "left", "BIAS": "left", "OUT": "right"}}


def test_source_tied_bulk_is_drawn_as_a_strap_symbol(tmp_path):
    """ag_1049 / ag_642: a bulk tied to its own (non-rail) source was a 4-terminal pin routed as a net, which ran along
    the gate row and joined the facing bulk of the mirrored twin. Now the body is strapped to the source inside the
    symbol (nmos_bs3 / pmos_bs3); the certificate reads the bulk as the net at the symbol's source pin."""
    deck = _deck(tmp_path, "bs", STRAP)
    eng = _engine(deck, "bs")
    d = eng._draw_variant(_plan(eng, STRAP_PLAN), True, False)
    assert d.verified and d.rung < 100
    assert _syms(d)["M1"] == "nmos_bs3"
    assert _syms(d)["M2"] == "nmos3" and _syms(d)["M3"] == "pmos3"
    m1 = d.sch.insts["dev_M1"]
    assert "b" not in m1.pin_map and set(m1.sym.pins) == {"d", "g", "s"}
    off = _engine(deck, "bs", bulk_strap=False)
    d0 = off._draw_variant(_plan(off, STRAP_PLAN), True, False)
    assert d0.verified and _syms(d0)["M1"] == "nmos4"


def test_strap_symbol_reads_back_with_bulk_equal_source():
    """Shape semantics shared with the LTspice '_lt3' shapes: extract and binding take the bulk from the source pin."""
    from n2s.binding import shape_kind
    from n2s.extract import SYM_KIND
    from n2s.symbols import LIB, SOURCE_BULK_SUFFIXES
    for k in ("nmos", "pmos"):
        s = LIB[f"{k}_bs3"]
        assert SYM_KIND[s.name] == k and shape_kind(s.name) == k
        assert s.name.endswith(SOURCE_BULK_SUFFIXES) and set(s.pins) == {"d", "g", "s"}
        assert s.pins == LIB[f"{k}3"].pins


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_strap_symbol_netlists_the_source_as_bulk(tmp_path):
    """House writer: the strap symbol netlists its bulk as '@@s' (exact by construction); xschem + Netgen agree."""
    from n2s.engineer.session import Session
    deck = _deck(tmp_path, "bs", STRAP)
    eng = _engine(deck, "bs")
    s = Session(deck, tmp_path / "s", "bs", "test", engine=eng)
    p = _plan(eng, STRAP_PLAN)
    d = s.draw_plan(p)
    v = s.from_draft(d, "plan", plan=p)
    assert v.electrical_ok, v.lvs.get("summary")
    net = (v.dir / "xschem_netlist.spice").read_text().lower().split("\n")
    m1 = next(ln.split() for ln in net if ln.startswith("m1 "))
    assert m1[3] == m1[4]                                   # bulk = source in the netlist line


# ------------------------------------------------------------------------------------------------ 5 BJT substrate 0
BJT = ROOT / "data/r6_bench/ag_378/input.sp"
BJT_PLAN = {"devices": {"M9": {"col": 0, "row": 0}, "M8": {"col": 1, "row": 0}, "M7": {"col": 2, "row": 0},
                        "M6": {"col": 3, "row": 0}, "M5": {"col": 0, "row": 1}, "M3": {"col": 1, "row": 1},
                        "Q1": {"col": 2, "row": 1}, "R1": {"col": 3, "row": 1}, "R0": {"col": 2, "row": 2},
                        "Q0": {"col": 3, "row": 2}, "R2": {"col": 4, "row": 1}}}


def test_canonical_substrate_rule_on_both_sides():
    """'Q0 c b e 0 npn' and 'Q0 c b e npn' are one device (SPICE default substrate): the comparisons drop a node-0
    substrate on both sides; a substrate on another net stays a pin."""
    from n2s.graph import equivalent
    from n2s.netlist import Circuit, Device
    from n2s.railspec import canon_substrate, default_substrate
    q4 = Device(name="Q0", kind="npn", pins={"c": "a", "b": "b", "e": "VSS", "s": "0"})
    q3 = Device(name="Q0", kind="npn", pins={"c": "a", "b": "b", "e": "VSS"})
    qx = Device(name="Q0", kind="npn", pins={"c": "a", "b": "b", "e": "VSS", "s": "sub"})
    r = Device(name="R1", kind="res", pins={"p": "a", "n": "b"})
    assert default_substrate(q4) and not default_substrate(q3) and not default_substrate(qx)
    assert "s" not in canon_substrate(q4).pins and "s" in q4.pins          # a copy; the reference is not modified
    assert equivalent(Circuit("x", [q4, r]), Circuit("y", [q3, r]), "strict")
    assert not equivalent(Circuit("x", [qx, r]), Circuit("y", [q3, r]), "strict")


def test_bjt_on_node0_is_three_terminal_and_frees_the_nmos_bulk():
    """ag_378: 'Q0 VSS VSS net028 0 pnp' was drawn 4-terminal with a text-less '0' ground beside the named VSS grounds,
    and the planned '0' rail made every NMOS bulk ambiguous (4-terminal with VSS stubs). Now the BJTs are 3-terminal,
    node 0 is not planned (no drawn pin carries it) and M3/M5 imply their VSS bulk. Both forms are certified."""
    eng = _engine(BJT, "ag_378")
    d = eng._draw_variant(_plan(eng, BJT_PLAN), True, False)
    assert d.verified and d.rung < 100
    s = _syms(d)
    assert s["Q0"] == "pnp" and s["Q1"] == "pnp"
    assert s["M3"] == "nmos3" and s["M5"] == "nmos3"
    assert not any(i.role == "gnd" and (i.net or "") == "0" for i in d.sch.insts.values())
    assert any(d_.pins.get("s") == "0" for d_ in eng.c.devices if d_.kind == "pnp")      # reference untouched
    off = _engine(BJT, "ag_378", bjt_sub3=False, bulk_default=False)
    d0 = off._draw_variant(_plan(off, BJT_PLAN), True, False)
    assert d0.verified and _syms(d0)["Q0"] == "pnp4" and _syms(d0)["M3"] == "nmos4"
    # (with the substrate still drawn, the declared bulk default 'nmos bulk = VSS' would make M3/M5 3-terminal too)


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_three_terminal_bjt_netlists_its_substrate_as_written(tmp_path):
    """House writer: the 3-terminal BJT netlists the source's '0' (@n2s_sub), so the xschem line is the source
    statement; re-checked against a freshly parsed, unmodified reference."""
    from n2s.engineer.loader import load_deck
    from n2s.engineer.session import Session
    from n2s.xs.verify import check
    eng = _engine(BJT, "ag_378")
    s = Session(BJT, tmp_path / "s", "ag_378", "test", engine=eng)
    p = _plan(eng, BJT_PLAN)
    d = s.draw_plan(p)
    v = s.from_draft(d, "plan", plan=p)
    assert v.electrical_ok, v.lvs.get("summary")
    lines = [ln.split() for ln in (v.dir / "xschem_netlist.spice").read_text().splitlines() if ln[:1] in "Qq"]
    assert sorted(ln[:3] + ln[4:6] for ln in lines) == [["Q0", "VSS", "VSS", "0", "pnp"],
                                                        ["Q1", "VSS", "VSS", "0", "pnp"]]   # (internal nets renamed)
    r = check(s.ed, load_deck(BJT)["circuit"], BJT)
    assert r["ok"], r.get("summary")


# ------------------------------------------------------------------------------------------------ 2 model token
TEL = ROOT / "data/r6_bench/ex_telescopic_ota/input.sp"


def _device_lines(d):
    return {i.dev: (i.label or "").split("\n") for i in d.sch.insts.values() if i.role == "device"}


def test_model_token_is_stated_once_by_the_legend():
    """ALIGN decks (bare n/p models, kind_source 'heuristic'): rounds 3-6 repeated the model on every transistor (76
    devices over 6 dev pairs, every SC-filter switch) although the legend line '<model> (<kind>): ...' states it.
    Now the legend header states it once. The round-6 rule stays available to the rule search (round6_text_geometry,
    generator and verifier alike), and a drawing saved under it still verifies."""
    from n2s.config import profile
    from n2s.pipeline import evaluate
    from n2s.realize import round6_text_geometry
    eng = _engine(TEL, "tel")
    heur = {d.name: str(getattr(d.model, "text", d.model)) for d in eng.c.devices
            if getattr(d, "kind_source", "") == "heuristic"}
    assert heur
    raw = {"devices": {d.name: {"col": i % 4, "row": i // 4} for i, d in enumerate(eng.c.devices) if d.pins}}
    p = _plan(eng, raw)
    d = eng._draw_variant(p, True, False)
    assert d.verified
    lines = _device_lines(d)
    assert not any(ln.strip() == heur[n] for n in heur for ln in lines[n][1:])
    legend = next(i for i in d.sch.insts.values() if i.role == "legend").label
    assert all(f"{m} (" in legend for m in set(heur.values()))
    with round6_text_geometry():
        d6 = eng._draw_variant(p, True, False)
    assert d6.verified
    assert all(any(ln.split()[0] == heur[n] for ln in _device_lines(d6)[n][1:] if ln.split()) for n in heur)
    ev = evaluate(eng.ctx.c, d6.sch, cfg=profile("r3"))       # saved under the round-6 rule, checked now
    assert ev["verified"] and ev["visible_consistent"], ev.get("issues")


# ------------------------------------------------------------------------------------------------ 3 bulk-only nets
BONLY = ["VDD VSS A B", "R1 VDD A resistor", "R2 VDD B resistor", "M1 A B VSS nb nmos4", "M2 B A VSS nb nmos4"]
BONLY_PLAN = {"devices": {"R1": {"col": 0, "row": 0}, "R2": {"col": 2, "row": 0},
                          "M1": {"col": 0, "row": 1, "gate": "left"}, "M2": {"col": 2, "row": 1, "gate": "right"}},
              "pairs": [["M1", "M2"]]}


def _review(eng, d, facts=None):
    """House review of a draft without xschem (the house objects parsed back, as the saved file would be)."""
    from n2s.engineer.checks import review_doc
    from n2s.xs.house import house_doc, objects_to_sch
    from n2s.xs.read import parse_sch
    doc = house_doc(d.sch, eng.c, cell="t")
    sdoc = parse_sch(objects_to_sch(doc), symbols=doc.symbols)
    return review_doc(sdoc, eng.c, facts or {"supply": ["VDD"], "ground": ["VSS"]}), sdoc


def test_bulk_only_net_is_named_at_its_bulk_pins(tmp_path):
    """ag_1049 net94: a net whose every pin is a MOS bulk was wired between the two facing bulk pins, on the row of the
    two gate wires, so the latch inputs looked joined. Now each bulk pin gets a short stub and a label (fidelity
    'bulk_labels', not a plan label or a rollback), and the checker charges no label cost for it."""
    from n2s.realize import bulk_only_nets
    deck = _deck(tmp_path, "bo", BONLY)
    eng = _engine(deck, "bo")
    assert bulk_only_nets(eng.c) == {"nb"}
    d = eng._draw_variant(_plan(eng, BONLY_PLAN), True, False)
    assert d.verified and d.rung < 100
    assert d.fidelity["bulk_labels"] == ["nb"] and "nb" not in d.fidelity["label_rollbacks"]
    assert "nb" not in d.labels and not d.fidelity["engine_labels"]
    assert sum(i.role == "netlabel" and i.net == "nb" for i in d.sch.insts.values()) == 2
    assert not any(w.net == "nb" and len(w.pts) > 1 and abs(w.pts[0][0] - w.pts[-1][0]) > 20 for w in d.sch.wires)
    rev, _ = _review(eng, d)
    assert "nb" in rev["metrics"]["label_nets"]
    assert not any(f.get("kind") == "needless_label" for f in rev["findings"])
    off = _engine(deck, "bo", bulk_labels=False)
    d0 = off._draw_variant(_plan(off, BONLY_PLAN), True, False)
    assert d0.verified and not d0.fidelity["bulk_labels"]
    assert not any(i.role == "netlabel" and i.net == "nb" for i in d0.sch.insts.values())
    import n2s.engineer.checks as CK
    orig = CK._bulk_only
    CK._bulk_only = lambda c: set()
    try:                                        # the same drawing, as the checker scored bulk labels before
        charged, _ = _review(eng, d)
    finally:
        CK._bulk_only = orig
    assert charged["score"] - rev["score"] >= 0.3 * 2 - 1e-9        # two label pieces of nb were charged


# ------------------------------------------------------------------------------------------------ 4 bulk exit
BEXIT = ["VDD VSS INP INN OUTP OUTN BIAS", "R1 VDD OUTP resistor", "R2 VDD OUTN resistor",
         "M1 OUTP INP t nb nmos4", "M2 OUTN INN t nb nmos4", "M3 t BIAS VSS VSS nmos4", "M4 nb BIAS VSS VSS nmos4"]
BEXIT_PLAN = {"devices": {"R1": {"col": 0, "row": 0}, "R2": {"col": 3, "row": 0}, "M4": {"col": 1, "row": 0},
                          "M1": {"col": 0, "row": 1, "gate": "left"}, "M2": {"col": 3, "row": 1, "gate": "right"},
                          "M3": {"col": 1, "row": 2}},
              "pairs": [["M1", "M2"], ["R1", "R2"]], "ports": {"INP": "left", "INN": "right"}}


def _bulk_runs(sch, stub=20):
    """Length of the horizontal wire chain leaving each drawn side bulk pin away from its gate (engine drawing)."""
    hs = {}
    for w in sch.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            if abs(a[1] - b[1]) < 1e-9 and abs(a[0] - b[0]) > 1e-9:
                hs.setdefault(a[1], []).append(tuple(sorted((a[0], b[0]))))
    out = {}
    for i in sch.insts.values():
        if i.role != "device" or "b" not in i.sym.pins or "g" not in i.sym.pins:
            continue
        (bx, by), (gx, gy) = i.pin_xy("b"), i.pin_xy("g")
        if abs(by - gy) > 1e-9:
            continue
        cur, grown, d = bx, True, 1 if bx > gx else -1
        while grown:
            grown = False
            for a, b in hs.get(by, []):
                if d > 0 and abs(a - cur) < 1e-6 and b > cur or d < 0 and abs(b - cur) < 1e-6 and a < cur:
                    cur, grown = (b if d > 0 else a), True
        out[i.dev] = abs(cur - bx)
    return out


def test_bulk_wire_turns_off_the_gate_line(tmp_path):
    """ag_1049 net43 / ag_642 M5: a bulk on another internal net was routed straight between the two facing bulk pins
    of a mirrored pair, on the gate row, so the input lines seemed to run through the pair. The router now pays for
    horizontal steps beyond a 2-cell stub on the bulk side of the gate row (cost only), so the bulk wire turns off."""
    deck = _deck(tmp_path, "be", BEXIT)
    eng = _engine(deck, "be")
    d = eng._draw_variant(_plan(eng, BEXIT_PLAN), True, False)
    assert d.verified and d.rung < 100
    assert _syms(d)["M1"] == "nmos4" and _syms(d)["M2"] == "nmos4"
    runs = _bulk_runs(d.sch)
    assert runs["M1"] <= 20 and runs["M2"] <= 20, runs
    off = _engine(deck, "be", bulk_exit=False)
    d0 = off._draw_variant(_plan(off, BEXIT_PLAN), True, False)
    assert d0.verified
    assert max(_bulk_runs(d0.sch).values()) > 20                 # the round-6 router ran it along the gate row


# ------------------------------------------------------------------------------------------------ 6 inverted rail pin
MOSCAP = ["VDD IN OUT", "R1 VDD OUT resistor", "M1 OUT IN 0 0 nmos4", "M2 0 OUT 0 0 nmos4"]   # ground = node 0
MOSCAP_PLAN = {"devices": {"R1": {"col": 0, "row": 0}, "M1": {"col": 0, "row": 1, "gate": "left"},
                           "M2": {"col": 1, "row": 1, "gate": "left"}}, "ports": {"IN": "left", "OUT": "right"}}


def test_inverted_rail_pin_joins_its_siblings_glyph(tmp_path):
    """i2n_007 M16 (a MOS capacitor, d = s = b = ground): the drain pin faces up, away from a ground glyph, and took a
    glyph of its own above-right of the device. Now it is strapped to the source's ground stub (one glyph); the
    sibling's glyph stands on a stub of >= 3 cells so the strap can T-join it."""
    from n2s.realize import RAIL_JOIN_STUB
    deck = _deck(tmp_path, "mc", MOSCAP)
    eng = _engine(deck, "mc")
    d = eng._draw_variant(_plan(eng, MOSCAP_PLAN), True, False)
    assert d.verified and d.rung < 100
    assert d.sch.meta.get("rail_pin_joined") == ["M2"]
    gnd = [i for i in d.sch.insts.values() if i.role == "gnd"]

    def ground_marks(s):                    # ground glyphs + ground-name labels
        return sum(i.role == "gnd" or (i.role == "netlabel" and i.net == "0") for i in s.insts.values())
    off = _engine(deck, "mc", rail_pin_join=False)
    d0 = off._draw_variant(_plan(off, MOSCAP_PLAN), True, False)
    assert d0.verified and not d0.sch.meta.get("rail_pin_joined")
    assert ground_marks(d.sch) == ground_marks(d0.sch) - 1
    m2 = d.sch.insts["dev_M2"]
    src = m2.pin_xy(next(sr for sr, r in m2.pin_map.items() if r == "s"))
    below = [i for i in gnd if abs(i.pin_xy("t")[0] - src[0]) < 1e-6 and i.pin_xy("t")[1] > src[1]]
    assert below and below[0].pin_xy("t")[1] - src[1] >= RAIL_JOIN_STUB      # the source's glyph on a long stub
    assert not any(i.pin_xy("t")[1] < m2.pin_xy(next(sr for sr, r in m2.pin_map.items() if r == "d"))[1]
                   for i in gnd if abs(i.pin_xy("t")[0] - src[0]) < 60)     # no ground glyph above the drain


# ------------------------------------------------------------------------------------------------ 7 checker findings
def _kinds(rev, sev=("warn",)):
    out = {}
    for f in rev["findings"]:
        if f["severity"] in sev and f.get("kind"):
            out[f["kind"]] = out.get(f["kind"], 0) + 1
    return out


def test_checker_sees_bulk_wires_on_the_gate_row_and_bulk_only_wires(tmp_path):
    """B1 / B2: the round-6 drawings (switches off) are reported; the round-6b drawings are clean."""
    for body, plan, sw, kind in ((BEXIT, BEXIT_PLAN, "bulk_exit", "bulk_on_gate_row"),
                                 (BONLY, BONLY_PLAN, "bulk_labels", "bulk_only_wire")):
        deck = _deck(tmp_path, "k", body)
        for on in (False, True):
            eng = _engine(deck, "k", **({} if on else {sw: False}))
            d = eng._draw_variant(_plan(eng, plan), True, False)
            assert d.verified
            rev, _ = _review(eng, d)
            assert (kind in _kinds(rev)) is (not on), (kind, on, _kinds(rev))
            if kind in _kinds(rev):
                f = next(f for f in rev["findings"] if f.get("kind") == kind)
                assert f["rule"] in ("R6", "R7") and f["severity"] == "warn"


def test_checker_sees_a_rail_glyph_on_the_wrong_side_and_two_ground_styles(tmp_path):
    """B3 (i2n_007 M16: a ground glyph above the drain it serves) and B4 (ag_378: unnamed node-0 grounds of the BJT
    substrates beside the named VSS grounds) on the round-6 drawings; clean with the round-6b rules."""
    deck = _deck(tmp_path, "mc", MOSCAP)
    for on in (False, True):
        eng = _engine(deck, "mc", **({} if on else {"rail_pin_join": False}))
        d = eng._draw_variant(_plan(eng, MOSCAP_PLAN), True, False)
        rev, _ = _review(eng, d, {"supply": ["VDD"], "ground": ["0"]})
        assert ("rail_glyph_side" in _kinds(rev)) is (not on), _kinds(rev)
    for on in (False, True):
        eng = _engine(BJT, "ag_378", **({} if on else {"bjt_sub3": False, "bulk_default": False}))
        d = eng._draw_variant(_plan(eng, BJT_PLAN), True, False)
        rev, _ = _review(eng, d)
        assert ("ground_styles" in _kinds(rev)) is (not on), _kinds(rev)


def test_checker_sees_ground_above_supply_in_one_column(tmp_path):
    """B5 / R1.4 (ex_double_tail: the reset NMOS to VSS stacked over the load PMOS to VDD in one column)."""
    body = ["VDD VSS IN A B", "R1 VDD A resistor", "R2 B VSS resistor", "M1 A IN VSS VSS nmos4",
            "M2 B IN VDD VDD pmos4"]
    deck = _deck(tmp_path, "gs", body)
    eng = _engine(deck, "gs")
    bad = {"devices": {"R1": {"col": 0, "row": 0}, "M1": {"col": 0, "row": 1}, "M2": {"col": 0, "row": 2},
                       "R2": {"col": 0, "row": 3}}, "spacing": "wide"}       # (room for both glyphs between rows)
    good = {"devices": {"R1": {"col": 0, "row": 0}, "M1": {"col": 0, "row": 1}, "M2": {"col": 1, "row": 0},
                        "R2": {"col": 1, "row": 1}}, "spacing": "wide"}
    rb, _ = _review(eng, eng._draw_variant(_plan(eng, bad), True, False))
    rg, _ = _review(eng, eng._draw_variant(_plan(eng, good), True, False))
    assert _kinds(rb).get("ground_above_supply") == 1 and "ground_above_supply" not in _kinds(rg)
    assert next(f for f in rb["findings"] if f.get("kind") == "ground_above_supply")["rule"] == "R1"


def test_checker_sees_the_repeated_model_token_and_bulk_pins_on_one_rail(tmp_path):
    """B6 (the model of a one-model polarity written on every device) on a round-6-rule drawing; B7 (info) when every
    NMOS bulk is one rail but a second ground-class rail makes the implied bulk ambiguous."""
    from n2s.realize import round6_text_geometry
    eng = _engine(TEL, "tel")
    p = _plan(eng, {"devices": {d.name: {"col": i % 4, "row": i // 4} for i, d in enumerate(eng.c.devices)}})
    with round6_text_geometry():
        d6 = eng._draw_variant(p, True, False)
    rev6, _ = _review(eng, d6, {"supply": ["vdd"], "ground": ["0"]})
    rev, _ = _review(eng, eng._draw_variant(p, True, False), {"supply": ["vdd"], "ground": ["0"]})
    assert _kinds(rev6).get("model_repeated") == 2 and "model_repeated" not in _kinds(rev)
    deck = _deck(tmp_path, "b7", B7)
    for on in (False, True):
        eng = _engine(deck, "b7", **({} if on else {"bulk_default": False, "bulk_strap": False}))
        d = eng._draw_variant(_plan(eng, B7_PLAN), True, False)
        assert d.verified and all(_syms(d)[m] == ("nmos3" if on else "nmos4") for m in ("M1", "M2", "M3"))
        rev, _ = _review(eng, d, {"supply": ["VDD"], "ground": ["VSS", "AGND"]})
        assert ("bulk_pins_drawn" in _kinds(rev, ("info",))) is (not on)


# ------------------------------------------------------------------------------------------------ 8 bulk default
B7 = ["VDD VSS AGND IN OUT", "R1 VDD OUT resistor", "M1 OUT IN x VSS nmos4", "M2 x IN y VSS nmos4",
      "M3 y IN VSS VSS nmos4", "C1 OUT AGND capacitor"]       # two ground rails; every NMOS bulk on VSS
B7_PLAN = {"devices": {"R1": {"col": 0, "row": 0}, "M1": {"col": 0, "row": 1}, "M2": {"col": 0, "row": 2},
                       "M3": {"col": 0, "row": 3}, "C1": {"col": 1, "row": 1}}}


def test_declared_bulk_default_with_two_ground_rails(tmp_path):
    """SC filters: vss and agnd are both drawn ground rails, so no NMOS could imply its bulk and every switch carried a
    vss bulk stub. When every NMOS bulk is one of those rails, that rail is the declared bulk default: a visible
    'nmos bulk = VSS' cell (drawn next to the legend, read by the verifier) and 3-terminal devices. The declaration is
    what the verifier reads: a wrong one, or none, fails the certificate."""
    from n2s.config import profile
    from n2s.pipeline import evaluate
    from n2s.railspec import parse_bulk_default
    deck = _deck(tmp_path, "b7", B7)
    eng = _engine(deck, "b7")
    d = eng._draw_variant(_plan(eng, B7_PLAN), True, False)
    assert d.verified and all(_syms(d)[m] == "nmos3" for m in ("M1", "M2", "M3"))
    alias = [i for i in d.sch.insts.values() if i.role == "alias"]
    assert [parse_bulk_default(i.label) for i in alias] == [("nmos", "VSS")]
    ok = evaluate(eng.ctx.c, d.sch, cfg=profile("r3"))
    assert ok["verified"], ok.get("issues")
    alias[0].label = "nmos bulk = AGND"                     # a wrong declaration: the bulks read back as AGND
    bad = evaluate(eng.ctx.c, d.sch, cfg=profile("r3"))
    assert not bad["verified"]
    d.sch.insts.pop(alias[0].id)                            # no declaration: the bulk is ambiguous again
    none = evaluate(eng.ctx.c, d.sch, cfg=profile("r3"))
    assert not none["verified"] and "ImpliedBulkUnresolved" in str(none.get("issues"))


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_declared_bulk_default_is_exact_in_xschem(tmp_path):
    from n2s.engineer.session import Session
    deck = _deck(tmp_path, "b7", B7)
    eng = _engine(deck, "b7")
    s = Session(deck, tmp_path / "s", "b7", "test", engine=eng)
    p = _plan(eng, B7_PLAN)
    d = s.draw_plan(p)
    v = s.from_draft(d, "plan", plan=p)
    assert v.electrical_ok, v.lvs.get("summary")
    assert "nmos bulk = VSS" in v.sch.read_text()
