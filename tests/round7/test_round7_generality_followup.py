"""Round 7 (generality follow-up): items of the independent review of the generality fixes (refine-logs/round7/HANDOFF.md,
'independent review of the generality fixes'):
  1  Repr.rail_prune (flag railprune): a rail glyph the router could not join to its pins is removed, its pins' piece is
     named by a label; n2s.metrics.floating_rail_glyphs + flag floatrail: a rail glyph attached to no device pin is a
     severe visual defect in the designer key (a candidate with one loses)
  3  n2s.netlist.parse_top: `.GLOBAL GND` with a kept ground port; two declared spellings of node 0 (gnd / GND / 0)
  4  scripts/oracles/netgen_lvs.py: one-sided simulation-only MOS properties are not compared (W, L, nf, m are)
  5  scripts/r7_nsx/check_craw.py: the gnd / 0 alias only for a port declared gnd; a port drawn as node 0 is flagged
(item 2, the dsrail unit test, is test_round7_generality.test_ds_rail_ties_drain_and_source_to_one_glyph)
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT / "src", ROOT, ROOT / "scripts", ROOT / "scripts" / "r7_nsx"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

# a dummy whose drain and source sit on the ground rail (bulk on its own net): the D = S tie of flag dsrail
DUMMY = "* top\n.subckt top a o vdd vss\nM1 o a vss vss nmos\nM2 o a vdd vdd pmos\nM3 vss a vss sub nmos\n.ends top\n.end\n"


def _parse(text, **kw):
    from n2s.netlist import parse_top
    kw.setdefault("profile", "r3")
    kw.setdefault("title", False)
    return parse_top(text, "t", **kw)


def _draw(text, rep, pitch=(200, 170), unreachable_tie=False):
    """(circuit, drawing, certificate verdict on the saved file). unreachable_tie: the router cannot reach the glyph of
    a tie (a routing key holding a rail glyph and two pins of one device), as on NSX-dev c_e93952bb6c34."""
    import n2s.route as RT
    from n2s.config import profile
    from n2s.drawio import read_drawio, to_drawio
    from n2s.netlist import rail_context
    from n2s.pipeline import evaluate
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    orig = RT._route_net

    def route_net(rt, net, terms):
        glyph = [t for t in terms if t.owner[0] == "pin" and str(t.owner[1]).startswith("rail")]
        rest = [t for t in terms if t not in glyph]
        owners = [t.owner[1] for t in rest if t.owner[0] == "pin"]
        if not glyph or not any(owners.count(o) >= 2 for o in owners):
            return orig(rt, net, terms)
        edges, deg, left = orig(rt, net, rest) if len(rest) >= 2 else (set(), {}, list(rest[1:]))
        return edges, deg, left + glyph
    c = _parse(text)
    st = recognize(c)
    cfg = profile("r3").replace(containers="off").replace(representation=rep)
    if unreachable_tie:
        RT._route_net = route_net
    try:
        with rail_context(("vdd",), ("vss",)):
            pl = place(c, st, time_limit=5.0, seed=0)
            sch = realize(c, pl, st, cfg=cfg, pitch=pitch)
            ev = evaluate(c, read_drawio(to_drawio(sch, cfg=cfg), scene=True), cfg=profile("r3"))
    finally:
        RT._route_net = orig
    return c, sch, bool(ev["verified"])


def _pins_by_name(sch):
    from n2s.extract import extract_drawn
    return {d.name: dict(d.pins) for d in extract_drawn(sch).devices}


# ------------------------------------------------------------------------------------------------- 1 floating glyphs
def test_floating_rail_glyph_check():
    """A rail glyph attached to no device pin is found - alone, or with only a label of its own; a glyph wired to a
    device is not; a glyph of a net no device touches (a declared rail pin the body never uses) is exempt."""
    from n2s.metrics import floating_rail_glyphs
    from n2s.realize import _netlabel_symbol
    from n2s.schematic import Inst, Wire
    from n2s.symbols import LIB
    c, sch, ok = _draw(DUMMY, {"rail_bus": True, "lone_labels": True, "ds_rail": True})
    assert ok and floating_rail_glyphs(sch, c) == []
    sch.add(Inst(id="rail_x", sym=LIB["gnd"], x=2000, y=2000, role="gnd", net="vss", label="vss"))
    assert floating_rail_glyphs(sch, c) == ["rail_x"]
    p = sch.insts["rail_x"].pin_xy("t")                       # its own label on a stub: still attached to no device
    sym = _netlabel_symbol("vss")
    lab = sch.add(Inst(id="lab_x", sym=sym, x=p[0], y=p[1] - 60, role="netlabel", net="vss", label="vss"))
    q = lab.pin_xy(next(iter(sym.pins)))
    sch.wires.append(Wire(net="vss", pts=[p, (p[0], q[1]), q]))
    assert floating_rail_glyphs(sch, c) == ["rail_x"]
    sch.wires.append(Wire(net="vss", pts=[p, sch.insts["dev_M3"].pin_xy("s")]))   # a wire to a device pin: attached
    assert floating_rail_glyphs(sch, c) == []
    sch.wires.pop()
    sch.insts.pop("rail_x")
    sch.add(Inst(id="unused_0", sym=LIB["vdd"], x=3000, y=3000, role="vdd", net="vbat", label="vbat"))
    assert floating_rail_glyphs(sch, c) == [] and floating_rail_glyphs(sch) == ["unused_0"]


def test_rail_prune_removes_an_unreached_tie_glyph():
    """The router cannot reach the tie glyph: before, the glyph stayed on a piece of its own (with its own label, or
    with nothing when no label fits); with Repr.rail_prune it is removed, the tied pins keep their rail by a label, and
    the drawing still verifies with the same connectivity."""
    from n2s.metrics import floating_rail_glyphs
    rep = {"rail_bus": True, "lone_labels": True, "ds_rail": True}
    c, old, ok_old = _draw(DUMMY, rep, unreachable_tie=True)
    assert ok_old and floating_rail_glyphs(old, c)            # verified, but with an unattached glyph
    c, new, ok_new = _draw(DUMMY, {**rep, "rail_prune": True}, unreachable_tie=True)
    assert ok_new and floating_rail_glyphs(new, c) == []
    assert new.meta.get("pruned_rail_glyphs") == ["vss"]
    assert _pins_by_name(new) == _pins_by_name(old)
    assert _pins_by_name(new)["M3"]["d"] == _pins_by_name(new)["M3"]["s"] == "vss"
    # nothing to prune when the router reaches every glyph: the drawing is unchanged
    c, a, _ = _draw(DUMMY, rep)
    c, b, _ = _draw(DUMMY, {**rep, "rail_prune": True})
    from n2s.drawio import to_drawio
    assert to_drawio(a) == to_drawio(b)


def test_floatrail_measure_and_designer_key():
    """drawing.measure counts floating glyphs under the flag only; DesignerPool.key ranks a verified candidate with one
    below every verified candidate without one, whatever their designer cost or severe text count."""
    from n2s.drawio import to_drawio
    from probe.m3.designer_search import FLOAT_RAIL_SEVERITY, DesignerPool
    from probe.m3.drawing import measure
    c, sch, ok = _draw(DUMMY, {"rail_bus": True, "lone_labels": True, "ds_rail": True}, unreachable_tie=True)
    ctx = SimpleNamespace(c=c, rm=SimpleNamespace(supply=("vdd",), ground=("vss",)))
    assert "float_rails" not in measure(ctx, sch, to_drawio(sch), ok, 0, set())
    assert measure(ctx, sch, to_drawio(sch), ok, 0, set(), SimpleNamespace(float_rail=True))["float_rails"] == 1

    def cand(idx, dco, severe, floating):
        return SimpleNamespace(idx=idx, dco=dco, m={"verified": True, "hard": 0, "visual_severe": severe,
                                                     "float_rails": floating, "S": 0})
    pool = DesignerPool.__new__(DesignerPool)
    pool.selection, pool.dco = "designer", (lambda c: {"DCO": c.dco})
    a, b = cand(0, 1.0, 0, 1), cand(1, 9.0, 12, 0)
    pool.cfg = SimpleNamespace(float_rail=False)
    assert min((a, b), key=pool.key) is a                     # flag off: as before (designer cost decides)
    pool.cfg = SimpleNamespace(float_rail=True)
    assert min((a, b), key=pool.key) is b and pool.key(a)[2] >= FLOAT_RAIL_SEVERITY


def test_rail_prune_and_floatrail_flags_are_plumbed():
    from n2s.config import Repr
    from probe.m3.config import ProbeConfig
    assert Repr().rail_prune is False and ProbeConfig().rail_prune is False and ProbeConfig().float_rail is False
    src = (ROOT / "scripts" / "r4_run_designer.py").read_text(encoding="utf-8")
    for flag in ("railprune", "floatrail"):
        assert f'"{flag}" in flags' in src
    draw_src = (ROOT / "probe" / "m3" / "drawing.py").read_text(encoding="utf-8")
    assert 'rep["rail_prune"] = True' in draw_src


# ------------------------------------------------------------------------------------------------- 3 parse_top
def test_global_gnd_follows_the_kept_ground_port():
    c = _parse("** sch_path: /x/a.sch\n**.subckt top a gnd\n*.ipin a\n*.iopin gnd\nM1 o a GND GND nmos\n"
               "R1 o gnd 1k\n**.ends\n.GLOBAL GND\n.end\n")
    assert "0" not in c.globals and "gnd" in c.globals and "0" not in set(c.nets())
    c = _parse("* top\n*.iopin gnd\n.global gnd\n.subckt top a gnd\nM1 o a gnd gnd nmos\n.ends top\n.end\n")
    assert c.globals == {"gnd"}
    c = _parse("* top\n*.iopin gnd\n.subckt top a gnd\nM1 o a gnd gnd nmos\n.ends top\n.end\n")
    assert c.globals == {"0"}                                 # no card: the implicit node-0 entry, no card invented
    c = _parse("* top\n.global gnd\n.subckt top a vss\nM1 o a gnd vss nmos\n.ends top\n.end\n")
    assert c.globals == {"0"} and c.devices[0].pins["s"] == "0"   # no kept port: unchanged


def test_two_declared_spellings_of_ground_are_one_port():
    for text in ("* top\n*.ipin gnd\n*.iopin GND\n.subckt top a gnd GND\nM1 o a GND GND nmos\nR1 o gnd 1k\n.ends top\n"
                 ".end\n",
                 "** sch_path: /x/a.sch\n**.subckt top a gnd GND\n*.ipin a\n*.ipin gnd\n*.iopin GND\n"
                 "M1 o a GND GND nmos\nR1 o gnd 1k\n**.ends\n.end\n"):
        c = _parse(text)
        names = [p.name for p in c.interface.ports]
        assert names.count("gnd") == 1 and "GND" not in names, names
        assert {p.name: p.direction for p in c.interface.ports}["gnd"] == "inout"   # in + inout joined
        assert c.ports in ([], ["a", "gnd"]) and "GND" not in c.interface.rails
    c = _parse("* top\n*.ipin gnd\n.subckt top a gnd 0\nM1 o a 0 0 nmos\nR1 o gnd 1k\n.ends top\n.end\n")
    assert c.ports == ["a", "gnd"] and {p.name: p.direction for p in c.interface.ports}["gnd"] == "in"
    c = _parse("* top\n*.ipin gnd\n.subckt top a gnd\nM1 o a 0 0 nmos\n.ends top\n.end\n")     # one spelling: as before
    assert c.ports == ["a", "gnd"] and {p.name: p.direction for p in c.interface.ports}["gnd"] == "in"


# ------------------------------------------------------------------------------------------------- 4 Netgen
SIM_MOS = ("* a\n.subckt top d g s\nM1 d g s s sky130_fd_pr__nfet_01v8 L=0.15 W=1 nf=1 ad=0.29 as=0.29 pd=2.58 "
           "ps=2.58 nrd=0.29 nrs=0.29 sa=0 sb=0 sd=0 mult=1 m=1\n.ends top\n.end\n")
LVS_MOS = "* b\n.subckt top d g s\nM1 d g s s sky130_fd_pr__nfet_01v8 L=0.15 W=1 nf=1 m=1\n.ends top\n.end\n"


def test_one_sided_simulation_only_properties(tmp_path):
    from oracles.netgen_lvs import one_sided_sim_props
    a, b = tmp_path / "a.spice", tmp_path / "b.spice"
    a.write_text(SIM_MOS)
    b.write_text(LVS_MOS)
    got = one_sided_sim_props(a, b)
    assert got[1] == {"sky130_fd_pr__nfet_01v8": ["ad", "as", "mult", "nrd", "nrs", "pd", "ps", "sa", "sb", "sd"]}
    assert got[2] == {}
    b.write_text(LVS_MOS.replace("m=1", "m=1 ad=0.5 mult=1"))      # carried by both sides: compared, not ignored
    assert "ad" not in one_sided_sim_props(a, b)[1]["sky130_fd_pr__nfet_01v8"]
    b.write_text(SIM_MOS)
    assert one_sided_sim_props(a, b) == {1: {}, 2: {}}


def test_netgen_ignores_one_sided_simulation_properties_only(tmp_path):
    from oracles.netgen_lvs import available, lvs, setup_file
    if not available():
        pytest.skip("netgen not installed")
    a = tmp_path / "a.spice"
    a.write_text(SIM_MOS)

    def run(text, **kw):
        b = tmp_path / "b.spice"
        b.write_text(text)
        return lvs(a, "top", b, "top", setup=setup_file("bound"), prefix=tmp_path / "r", **kw)["verdict"]
    assert run(LVS_MOS) == "MATCH"
    assert run(LVS_MOS, sim_one_sided=False) == "MATCH_PROPERTY_ERRORS"          # as before the change
    for k, v in (("W=1", "W=2"), ("L=0.15", "L=0.3"), ("nf=1", "nf=2"), (" nf=1", ""), ("m=1", "m=2")):
        assert run(LVS_MOS.replace(k, v)) == "MATCH_PROPERTY_ERRORS", (k, v)       # W, L, nf, m still compared


# ------------------------------------------------------------------------------------------------- 5 check_craw
def test_check_craw_ground_alias_only_for_a_declared_gnd_port():
    from check_craw import check_drawing
    sim = ("** sch_path: /x/t.sch\n**.subckt t vin vout gnd\n*.ipin vin\n*.opin vout\n*.iopin gnd\n"
           "XM3 vout vin gnd gnd sg13_lv_nmos w=1u l=0.13u ng=1 m=1\n**.ends\n.end\n")

    def drawing(gnd):
        lvs = (f".subckt extracted vin vout {gnd}\nM1 vout vin {gnd} {gnd} sg13_lv_nmos w=1u l=0.13u ng=1 m=1\n"
               ".ends\n")
        return lvs, f"*.ipin vin\n*.opin vout\n*.iopin {gnd}\n" + lvs
    ren = {"dev": {"M1": "M3"}, "net": {"vin": "vin", "vout": "vout", "gnd": "gnd"}}
    assert check_drawing(ren, sim, *drawing("gnd"))["ok"]                       # the kept port
    old = {**ren, "net": {**ren["net"], "gnd": "0"}}                           # an older map: gnd -> node 0
    assert check_drawing(old, sim, *drawing("gnd"))["ok"]                       # declared gnd: the alias applies
    r = check_drawing(old, sim, *drawing("0"))                                  # the port renamed to node 0
    assert not r["ok"] and any("node 0" in x for x in r["port_issues"]), r
    sim2 = sim.replace("gnd", "agnd")                                          # a port not declared gnd: no alias
    ren2 = {"dev": {"M1": "M3"}, "net": {"vin": "vin", "vout": "vout", "agnd": "0"}}
    r = check_drawing(ren2, sim2, *drawing("gnd"))
    assert not r["ok"] and r["port_issues"], r
