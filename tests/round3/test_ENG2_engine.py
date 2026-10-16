"""ENG2 (WP-F engine factorization / routing / baselines + WP-G realization / symbols) -- unit tests of the pieces that
the cross-package acceptance tests cannot reach before the other groups merge (display.py is FE1's, railspec.py /
binding.py are VER-C's, extract.py / drawio.py are WP-D's, pipeline.py / metrics.py WP-K's). Stub APIs of those
modules are replaced here by small reference implementations of their specified behaviour (monkeypatch), so these tests
pin ENG2's side of each contract.

Run on the server: PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 python -m pytest -q tests/round3/test_ENG2_engine.py
"""
from __future__ import annotations

import dataclasses
import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if (ROOT / "src" / "n2s").exists():
    sys.path.insert(0, str(ROOT / "src"))

os.environ.setdefault("N2S_CPSAT_DET", "1")
os.environ.setdefault("N2S_CPSAT_WORKERS", "2")

import n2s.place as P  # noqa: E402
import n2s.realize as R  # noqa: E402
from n2s.config import EngineConfig, Repr, profile  # noqa: E402
from n2s.datasets import HANDMADE  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.graph import equivalent  # noqa: E402
from n2s.netlist import is_ground_by_name, is_supply_by_name, parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402
from n2s.schematic import Schematic, Wire  # noqa: E402

FIVE_T = """* 5T OTA
M1 x inp tail 0 nmos
M2 out inn tail 0 nmos
M3 x x vdd vdd pmos
M4 out x vdd vdd pmos
M5 tail vb 0 0 nmos
.end"""

BULK_ONLY = """* bulk-only ground rail
M1 out inp tail VSS nmos4
M2 outb inn tail VSS nmos4
R1 VDD out 1k
R2 VDD outb 1k
I1 tail ib 1u
.end"""

SPLIT = """* split supplies with a negative rail and a body net
M1 out in 0 vbody nmos
R1 vdd out 10k
R2 out vee 10k
C1 out 0 1p
.end"""

TWO_STAGE = """* two separated stages joined by one net (container fixture)
M1 a in 0 0 nmos
R1 vdd a 1k
C1 a 0 1p
M2 out a 0 0 nmos
R2 vdd out 1k
C2 out 0 1p
.end"""

HAS_NODE = shutil.which("node") is not None


def _exact(c, sch):
    return bool(equivalent(c, extract(read_drawio(to_drawio(sch)))[0], "strict"))


def _place(c, st=None):
    st = st or recognize(c)
    return P.place(c, st, seed=0, islands=False), st


# ------------------------------------------------------------------------------------------- reference stand-ins
def _ref_implied_bulk(kind, drawn):
    want = "low" if kind == "nmos" else "high"
    cands = sorted(n for n, cl in drawn.items() if cl == want)
    return cands[0] if len(cands) == 1 else None


def _ref_rail_class(net, iface):
    n = net.lower()
    if net == "0":
        return "node0"
    if n in ("vee", "vneg"):
        return "negsupply"
    if n == "vbody":
        return "body"
    if is_ground_by_name(net):
        return "ground"
    if is_supply_by_name(net):
        return "supply"
    return None


def _ref_rail_text(net, iface):
    cl = _ref_rail_class(net, iface)
    return {"node0": ("gnd", "", None), "ground": ("gnd", net, None), "negsupply": ("vneg", net, None),
            "supply": ("vdd", net, None), "body": ("body", net, None)}[cl]


def _ref_render_text(dev, c=None, policy="dl", plan=None, dialect=None):
    out = [dev.name]
    if dev.model and dev.kind in ("nmos", "pmos", "npn", "pnp", "diode"):
        out.append(str(dev.model))
    for k, v in (dev.params or {}).items():
        if k not in ("inst", "ctrl"):
            out.append(str(v) if k == "value" else f"{k}={v}")
    return out


@pytest.fixture
def stand_ins(monkeypatch):
    import n2s.binding as B
    import n2s.display as D
    import n2s.railspec as RS
    monkeypatch.setattr(B, "implied_bulk", _ref_implied_bulk)
    monkeypatch.setattr(RS, "rail_class", _ref_rail_class)
    monkeypatch.setattr(RS, "rail_text", _ref_rail_text)
    monkeypatch.setattr(D, "render_text", _ref_render_text)
    monkeypatch.setattr(D, "legend", lambda c, dialect=None: {})
    monkeypatch.setattr(D, "display_plan", lambda c, policy="dl", dialect=None: None, raising=False)
    monkeypatch.setattr(D, "legend_lines", lambda c, plan=None, dialect=None: [], raising=False)


# ------------------------------------------------------------------------------------------- contacts
def test_contact_audit_events_and_origins():
    from n2s.contacts import contact_audit
    sch = Schematic(name="x")
    sch.wires = [Wire(net="a", pts=[(0, 50), (100, 50)]), Wire(net="b", pts=[(50, 0), (50, 50)]),
                 Wire(net="c", pts=[(0, 80), (100, 80)]), Wire(net="d", pts=[(60, 80), (140, 80)]),
                 Wire(net="e", pts=[(200, 0), (200, 100)]), Wire(net="f", pts=[(150, 50), (250, 50)]),
                 Wire(net="", pts=[(300, 0), (300, 10)])]
    sch.meta["wire_origin"] = ["router", "adapter", "router", "router", "router", "router", "router"]
    r = contact_audit(sch)
    assert (r["t_contact"], r["overlap"], r["pin_touch"], r["pin_coincide"], r["netless_wires"]) == (1, 1, 0, 0, 1), r
    assert r["by_origin"]["adapter"]["t_contact"] == 1 and r["by_origin"]["router"]["overlap"] == 1
    # a pin of net g on a wire of net a is a pin touch; a same-net pin is not
    from n2s.schematic import Inst
    from n2s.symbols import LIB
    sch.add(Inst(id="p1", sym=LIB["port"], x=10, y=45, role="port", net="g", label="g"))      # pin at (20, 50)
    sch.add(Inst(id="p2", sym=LIB["port"], x=70, y=45, role="port", net="a", label="a"))      # pin at (80, 50)
    assert contact_audit(sch)["pin_touch"] == 1


# ------------------------------------------------------------------------------------------- registries
def test_registries_and_levels():
    from n2s.placers import PLACERS
    from n2s.routers import EXTERNAL, LEVEL, ROUTERS
    assert {"anchor", "reduced", "cfree", "template", "from_drawing", "elk", "weave"} <= set(PLACERS)
    assert {"anchor", "anchor_rrr0", "blind0", "libavoid", "elk_ia", "native"} <= set(ROUTERS)
    assert LEVEL["libavoid"] == "grid" and LEVEL["elk_ia"] == "drawing" and LEVEL["native"] == "native"
    assert set(EXTERNAL) <= set(ROUTERS)


def test_from_drawing_fidelity_and_orientation_levels():
    from n2s.placers import PLACERS
    c = parse_netlist(FIVE_T, "five_t")
    pl, st = _place(c)
    src = R.realize(c, pl, st)
    for level, check in (("none", lambda fl: not fl), ("native", lambda fl: fl == {d for d in pl.flipH if pl.flipH[d]})):
        cfg = EngineConfig(gate_side=level)
        p2 = PLACERS["from_drawing"](c, st, source=src, col_gap=45, cfg=cfg)
        assert p2.fidelity["tau_x"] > 0.9 and p2.fidelity["tau_y"] > 0.9 and p2.fidelity["ok"], p2.fidelity
        assert check({d for d, f in p2.flipH.items() if f}), (level, p2.flipH)
    p3 = PLACERS["from_drawing"](c, st, source=to_drawio(src), cfg=EngineConfig(gate_side="mirror_only"))
    fl = {d for d, f in p3.flipH.items() if f}
    assert len(fl & {"M1", "M2"}) == 1 and "M5" not in fl, fl


def test_cfree_reduced_and_template_placers():
    from n2s.placers import PLACERS
    c = parse_netlist(HANDMADE["hm_twostage"], "two")
    st = recognize(c)
    for name in ("cfree", "reduced", "template"):
        pl = PLACERS[name](c, st, seed=0, cfg=EngineConfig(gate_side="none"))
        slots = {(pl.row[d.name], pl.col[d.name]) for d in c.devices}
        assert len(slots) == len(c.devices), name
        assert not any(pl.flipH.values()), (name, pl.flipH)
        assert pl.placer == name
        assert _exact(c, R.realize(c, pl, st)), name
    pl = PLACERS["cfree"](c, st, seed=0)
    import math
    assert pl.n_rows <= math.ceil(math.sqrt(len(c.devices))) + 1


# ------------------------------------------------------------------------------------------- route
def test_route_stats_and_junction_switch():
    from n2s.config import RouterConfig
    from n2s.route import Router
    c = parse_netlist(HANDMADE["hm_twostage"], "two")
    pl, st = _place(c)
    sch = R.realize(c, pl, st)
    s = sch.meta["route_stats"]
    assert {"initial_crossings", "round_crossings", "final_crossings", "final_failed", "best_round"} <= set(s)
    rt = Router((0, 0, 10, 10), set(), junction_rules=False)
    assert rt.junction_rules is False
    sch2 = R.realize(c, pl, st, cfg=EngineConfig(router=RouterConfig(junction_rules=False)))
    assert _exact(c, sch2)


def test_tuple_route_keys_never_cut_net_names():
    from n2s.route import RouteKey, base_net
    assert base_net("vdd!") == "vdd" and base_net(RouteKey("vdd!", "rail", 3)) == "vdd!"
    c = parse_netlist("* names with separators\nM1 a#1 in@x 0 0 nmos\nR1 vdd a#1 1k\nR2 a#1 out! 1k\nC1 out! 0 1p\n.end", "sep")
    pl, st = _place(c)
    cfg = EngineConfig().replace(router={"tuple_keys": True})
    sch = R.realize(c, pl, st, cfg=cfg)
    nets = {w.net for w in sch.wires}
    assert "a#1" in nets and "a" not in nets, nets
    assert _exact(c, sch)


# ------------------------------------------------------------------------------------------- realize: r2 identity
def test_r2_profile_drawing_is_the_default_drawing(monkeypatch):
    monkeypatch.delenv("N2S_PROFILE", raising=False)
    c = parse_netlist(HANDMADE["hm_twostage"], "two")
    pl, st = _place(c)
    a = to_drawio(R.realize(c, pl, st))
    b = to_drawio(R.realize(c, pl, st, cfg=profile("r2")))
    assert a == b


def test_attrs_are_the_device_record():
    c = parse_netlist("* div\nV1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\nM1 d vout 0 0 nch W=1u L=0.18u m=2\n"
                      "R3 vin d 5k\nF1 d 0 V1 2\n.end", "div")
    pl, st = _place(c)
    sch = R.realize(c, pl, st)
    a = sch.insts["dev_R2"].attrs
    assert a["n2s_name"] == "R2" and a["n2s_kind"] == "res" and a["n2s_p_value"] == "2k"
    m = sch.insts["dev_M1"].attrs
    assert m["n2s_model"] == "nch" and m["n2s_p_w"] == "1u" and m["n2s_bulk"] == "0"
    assert sch.insts["dev_F1"].attrs["n2s_ref_ctrl"] == "V1"


# ------------------------------------------------------------------------------------------- representation levels
@pytest.mark.parametrize("rails", ["routed", "free"])
def test_rail_representation_levels_stay_exact(rails):
    c = parse_netlist(HANDMADE["hm_twostage"], "two")
    pl, st = _place(c)
    sch = R.realize(c, pl, st, representation=Repr(rails=rails), cfg=profile("r2"))
    assert _exact(c, sch)
    n_glyph = sum(1 for i in sch.insts.values() if i.role in ("gnd", "vdd"))
    rail_nets = {n for n in c.nets() if is_ground_by_name(n) or is_supply_by_name(n)}
    if rails == "routed":
        assert n_glyph <= len(rail_nets)
        assert all(i.label for i in sch.insts.values() if i.role in ("gnd", "vdd")), "routed glyphs are labelled"


def test_label_ports_representation():
    c = parse_netlist(FIVE_T, "five_t")
    pl, st = _place(c)
    sch = R.realize(c, pl, st, representation=Repr(ports="label"))
    assert not any(i.role == "port" for i in sch.insts.values())
    assert _exact(c, sch)


# ------------------------------------------------------------------------------------------- bulk rule and railspec
def test_implied_bulk_draws_the_bulk_only_rail(stand_ins):
    c = parse_netlist(BULK_ONLY, "bo")
    pl, st = _place(c)
    sch = R.realize(c, pl, st, cfg=EngineConfig(bulk_rule="implied_bulk", rail_text="railspec"))
    syms = {i.dev: i.sym.name for i in sch.insts.values() if i.role == "device"}
    assert syms["M1"] == "nmos4" and syms["M2"] == "nmos4", syms
    assert any(i.role == "gnd" and i.net == "VSS" and i.label == "VSS" for i in sch.insts.values())
    assert _exact(c, sch)
    r2 = R.realize(c, pl, st, cfg=profile("r2"))
    assert {i.dev: i.sym.name for i in r2.insts.values() if i.role == "device"}["M1"] == "nmos3"


def test_three_terminal_ok_is_the_shared_rule(stand_ins):
    from n2s.netlist import Device
    d = Device("M1", "nmos", {"d": "o", "g": "i", "s": "0", "b": "0"})
    assert R.three_terminal_ok(d, {"0": "low"}) and not R.three_terminal_ok(d, {"0": "low", "vee": "low"})


def test_bulk4_draws_every_mos_4_terminal():
    c = parse_netlist(FIVE_T, "five_t")
    pl, st = _place(c)
    sch = R.realize(c, pl, st, cfg=EngineConfig(bulk_rule="bulk4"))
    assert all(i.sym.name.endswith("4") for i in sch.insts.values() if i.role == "device")
    assert _exact(c, sch)


def test_railspec_glyphs_vneg_and_body(stand_ins):
    c = parse_netlist(SPLIT, "split")
    pl, st = _place(c)
    sch = R.realize(c, pl, st, cfg=EngineConfig(rail_text="railspec", bulk_rule="implied_bulk"))
    roles = {(i.role, i.net, i.label) for i in sch.insts.values() if i.role in ("gnd", "vdd", "vneg", "body")}
    assert ("vneg", "vee", "vee") in roles and ("body", "vbody", "vbody") in roles, roles
    assert any(r == "gnd" and n == "0" and lab == "" for r, n, lab in roles)
    assert {i.dev: i.sym.name for i in sch.insts.values() if i.role == "device"}["M1"] == "nmos4"


# ------------------------------------------------------------------------------------------- text policy
def test_dl_text_multiline_boxes_and_text_blocks(stand_ins):
    from n2s.semantics import Canon
    c = parse_netlist("* p\nV1 a 0 1\nR1 a b 20k\nR2 b 0 10k\nM1 b a 0 0 nch w=1u l=1u\n.end", "p")
    c.params = {"rb": Canon("num", "20k")}
    pl, st = _place(c)
    cfg = EngineConfig(text_policy="dl")
    sch = R.realize(c, pl, st, cfg=cfg)
    m1 = sch.insts["dev_M1"]
    assert m1.label.split("\n")[0] == "M1" and "w=1u" in m1.label
    box = R._label_box(m1)
    cw, lh = R._g3()
    n = len(m1.label.split("\n"))
    assert abs((box[3] - box[1]) - n * lh * R.DEVICE_FONT_PX) < 1e-9
    assert abs((box[2] - box[0]) - max(len(s) for s in m1.label.split("\n")) * cw * R.DEVICE_FONT_PX) < 1e-9
    style, off = R.label_style(m1)
    assert "verticalAlign=top" in style and off[1] == 20 + (R.LABEL_DY_4T if m1.sym.name.endswith("4") else 0)
    tpx, tpy = sch.meta["text_pitch"]
    assert (tpx, tpy) == R.text_pitch(i.label for i in sch.insts.values() if i.role == "device")
    assert tpx >= R.PX and tpy >= R.PY + 12 * (2 - 1)
    d = sch.insts["directives"]
    assert ".param rb=20k" in d.label
    routed_y = max(y for w in sch.wires for _, y in w.pts)
    assert d.y > routed_y, "text blocks lie outside the routed area"
    assert len(R.text_lines(m1)) == len(m1.label.split("\n"))
    from n2s.render import to_svg
    svg = to_svg(sch)
    assert svg.count(">w=1u<") == 1 and ".param rb=20k" in svg


def test_dl_text_with_the_display_module_agrees_with_the_verifier_estimator():
    """With WP-B/FE1's display.py: device text = render_text with one plan per circuit, legend block = legend_lines,
    and every multi-line label box equals display.text_box of the cell the writer emits with realize.label_style."""
    import n2s.display as D
    if not hasattr(D, "display_plan"):
        pytest.skip("display.py (WP-B/FE1) is not in this tree yet")
    c = parse_netlist("* divider driving a sized device\nV1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\nR3 vin d 5k\n"
                      "M1 d vout 0 0 nch W=1u L=0.18u m=2\n.end", "div")
    pl, st = _place(c)
    # The integrated display contract uses the r3 object writer. The archived
    # r2 bare-cell writer intentionally does not support multi-line attributes.
    sch = R.realize(c, pl, st, cfg=profile("r3").replace(containers="off"))
    plan = D.display_plan(c, "dl")
    for d in c.devices:
        assert sch.insts[f"dev_{d.name}"].label.split("\n") == [str(x) for x in D.render_text(d, c, "dl", plan)]
    leg = D.legend_lines(c, plan)
    if leg:
        assert sch.insts["legend"].label.split("\n") == [str(x) for x in leg]
    checked = 0
    for i in sch.insts.values():
        ls = R.label_style(i)
        if ls is None:
            continue
        style, off = ls
        cell = D.TextCell(id=i.id, role="device", dev=i.dev, lines=i.label.split("\n"), style=style + "fontSize=12;",
                          geom=(i.x, i.y, i.sym.w, i.sym.h), offset=off)
        tb = D.text_box(cell)
        lb = R._label_box(i)
        assert all(abs(a - b) < 1e-6 for a, b in zip(tb, lb)), (i.id, tb, lb)
        checked += 1
    assert checked >= 1
    assert _exact(c, sch)


def test_single_line_text_positions_are_round2():
    c = parse_netlist(FIVE_T, "five_t")
    pl, st = _place(c)
    sch = R.realize(c, pl, st)
    for i in sch.insts.values():
        lb = R._label_box(i)
        if lb and i.label and i.role != "netlabel":
            (tx, ty, s, _), = R.text_lines(i)
            assert ty == (lb[1] + lb[3]) / 2 + 4 and s == i.label


# ------------------------------------------------------------------------------------------- orientation and normalize
def test_gate_side_local_search_absent_in_r3(monkeypatch):
    calls = []
    monkeypatch.setattr(R, "_optimize_flips", lambda *a, **k: calls.append(1))
    c = parse_netlist(FIVE_T, "five_t")
    pl, st = _place(c)
    R.realize(c, pl, st, cfg=profile("r2").replace(gate_side="heuristic"))
    assert calls == []
    R.realize(c, pl, st, cfg=profile("r2"))
    assert calls == [1]
    assert profile("r3").gate_side != "heuristic+local"


def test_normalize_mirror_keeps_crossings_and_verdict_and_puts_seeds_left():
    from n2s.metrics import readability
    c = parse_netlist(HANDMADE["hm_twostage"], "two")
    pl, st = _place(c)
    sch = R.realize(c, pl, st)
    names = sorted(sch.insts[f"dev_{d.name}"].x for d in c.devices)
    left = [d.name for d in c.devices if sch.insts[f"dev_{d.name}"].x == names[0]]
    right = [d.name for d in c.devices if sch.insts[f"dev_{d.name}"].x == names[-1]]
    x_before = readability(sch)["crossings"]
    R.normalize(sch, seeds=right, sinks=left)              # seeds on the right -> mirror
    assert sch.meta["dir_mirrored"]
    xs = lambda ds: sum(sch.insts[f"dev_{d}"].x for d in ds) / len(ds)  # noqa: E731
    assert xs(right) < xs(left)
    assert readability(sch)["crossings"] == x_before and _exact(c, sch)


# ------------------------------------------------------------------------------------------- containers
def test_containers_hports_and_disjoint_boxes():
    from n2s.place import Placement, analyze_devices
    c = parse_netlist(TWO_STAGE, "ts")
    st = recognize(c)
    info, _ = analyze_devices(c)
    row = {"R1": 0, "M1": 1, "C1": 1, "R2": 0, "M2": 1, "C2": 1}
    col = {"R1": 0, "M1": 0, "C1": 1, "R2": 4, "M2": 4, "C2": 5}
    pl = Placement(row=row, col=col, info=info, n_rows=2, n_cols=6, status="TEST")
    for d in c.devices:
        pl.flipH[d.name] = False
    blocks = [{"id": "a", "role": "input", "devices": ["R1", "M1", "C1"]},
              {"id": "b", "role": "output", "devices": ["R2", "M2", "C2"]}]
    cfg = EngineConfig(containers="blockwise").replace(router={"region_cost": True})
    sch = R.realize(c, pl, st, cfg=cfg, blocks=blocks)
    assert set(sch.containers) == {"blk_a", "blk_b"}, sch.meta.get("containers_skipped")
    a, b = sch.containers["blk_a"], sch.containers["blk_b"]
    assert a.x + a.w <= b.x or b.x + b.w <= a.x, "containers are disjoint"
    assert a.label == "input stage" and "M" not in a.label
    for d in ("R1", "M1", "C1"):
        i = sch.insts[f"dev_{d}"]
        assert a.x <= i.x + i.sym.w / 2 <= a.x + a.w and f"dev_{d}" in a.members
    assert any(h.net == "a" for h in sch.hports.values()), "net 'a' crosses into block b through an hport"
    assert _exact(c, sch)


# ------------------------------------------------------------------------------------------- external routers
@pytest.mark.skipif(not HAS_NODE, reason="node not available")
def test_libavoid_router_draws_an_exact_schematic():
    from n2s.contacts import contact_audit
    from n2s.routers import LIBAVOID_DIR
    if not (LIBAVOID_DIR / "node_modules" / "libavoid-js").exists():
        pytest.skip("libavoid-js not installed")
    c = parse_netlist(FIVE_T, "five_t")
    pl, st = _place(c)
    sch = R.realize(c, pl, st, router="libavoid")
    assert sch.meta["router"] == "libavoid" and sch.meta["route_stats"]["router"] == "libavoid"
    assert _exact(c, sch), sch.meta["route_stats"]
    audit = contact_audit(sch, c)
    assert audit["t_contact"] == 0 and audit["overlap"] == 0, audit


@pytest.mark.skipif(not HAS_NODE, reason="node not available")
def test_elk_ia_redraws_from_the_placement_with_fidelity():
    from n2s.baselines import elk
    if not Path("/media/lenovo/data2/netlist2schematic/tools/weave/cli/node_modules/elkjs").exists():
        pytest.skip("elkjs not available")
    c = parse_netlist(FIVE_T, "five_t")
    pl, st = _place(c)
    sch = R.realize(c, pl, st, router="elk_ia")
    assert sch.meta["router"] == "elk_ia" and {"tau_x", "tau_y"} <= set(sch.meta["fidelity"])
    assert any(i.role in ("gnd", "vdd") for i in sch.insts.values()), "rails are ELK nodes, not post-hoc stubs"
    assert elk.layout(c) is not None


@pytest.mark.skipif(not HAS_NODE, reason="node not available")
def test_elk_layout_with_dl_text_sizes_nodes_for_their_labels(stand_ins):
    from n2s.baselines import elk
    if not Path("/media/lenovo/data2/netlist2schematic/tools/weave/cli/node_modules/elkjs").exists():
        pytest.skip("elkjs not available")
    c = parse_netlist("* p\nV1 a 0 1\nR1 a b 20k\nR2 b 0 10k\nM1 b a 0 0 nch w=1u l=1u\n.end", "p")
    sch = elk.layout(c, cfg=EngineConfig(text_policy="dl"))
    assert sch.insts["dev_M1"].label.startswith("M1\n") and sch.insts["dev_M1"].attrs["n2s_p_w"] == "1u"


# ------------------------------------------------------------------------------------------- Weave adapter
def test_weave_netlist_modes():
    from n2s.baselines import weave
    from n2s.netlist import Circuit, Device
    c = parse_netlist("* two grounds\nV1 a agnd 1\nR1 a vss 1k\nR2 agnd vss 47k\nM1 a a vss vss n w=1u l=1u\n"
                      "M2 a a vdd vdd p w=2u l=1u\n.end", "g")
    for mode in ("polarity_safe", "true"):
        net = weave.to_ltspice_netlist(c, mode=mode)
        r2 = next(ln.split() for ln in net.splitlines() if ln.split() and ln.split()[0] == "R2")
        assert r2[1] != r2[2] and r2[3] == "47k", net
    ps = weave.to_ltspice_netlist(c, mode="polarity_safe")
    assert "M2 a a vdd vdd PMOS w=2u l=1u" in ps and "* M2: model=p" in ps
    assert any(ln.startswith(weave.HELPER_PREFIX) and " vss 0 " in ln for ln in ps.splitlines())
    tr = weave.to_ltspice_netlist(c, mode="true")
    assert "M2 a a vdd vdd p w=2u l=1u" in tr and weave.HELPER_PREFIX not in tr
    old = weave.to_ltspice_netlist(c, mode="r2_adapted")
    assert "R2 0 0 1k" in old, "the round-2 adapter (merged grounds, placeholder values) is still reproducible"
    f = Circuit(name="f", devices=[Device("V1", "vsrc", {"p": "a", "n": "0"}, params={"value": "1"}),
                                   Device("F1", "cccs", {"p": "o", "n": "0"}, params={"value": "2"}),
                                   Device("R1", "res", {"p": "o", "n": "0"}, params={"value": "1k"})])
    with pytest.raises(ValueError):
        weave.to_ltspice_netlist(f)
    f.devices[1].params["ctrl"] = "V1"
    assert "F1 o 0 V1 2" in weave.to_ltspice_netlist(f)


def test_weave_readback_attrs_from_symattr():
    from n2s.baselines import weave
    if not (weave.WEAVE_DIR / "symbols.json").exists():
        pytest.skip("Weave not available")
    asc = ("Version 4\nSHEET 1 880 680\nSYMBOL res 32 96 R0\nWINDOW 3 36 76 Left 2\nSYMATTR InstName R1\n"
           "SYMATTR Value 47k\nSYMBOL nmos 96 96 R0\nSYMATTR InstName M1\nSYMATTR Value NMOS\n"
           "SYMBOL f 200 96 R0\nSYMATTR InstName F1\nSYMATTR Value Vsense 2\n")
    sch = weave.asc_to_schematic(asc, "t", show_values=True)
    by = {i.dev: i for i in sch.insts.values() if i.role == "device"}
    assert by["R1"].attrs["n2s_p_value"] == "47k" and by["R1"].label == "R1\n47k"
    assert by["M1"].attrs["n2s_model"] == "NMOS" and by["M1"].attrs["n2s_kind"] == "nmos"
    assert by["F1"].attrs["n2s_ref_ctrl"] == "Vsense" and by["F1"].attrs["n2s_p_value"] == "2"


@pytest.mark.skipif(not HAS_NODE, reason="node not available")
def test_weave_run_keeps_values_and_polarity():
    from n2s.baselines import weave
    if not (weave.WEAVE_DIR / "symbols.json").exists():
        pytest.skip("Weave not available")
    c = parse_netlist("V1 vdd 0 1.8\nR1 vdd out 47k\nC1 out 0 3.3p\nM1 out in 0 0 n w=1u l=180n\n"
                      "M2 out in vdd vdd p w=2u l=180n\nV2 in 0 0.9\n", "wv")
    sch, info = weave.run(c)
    kinds = {i.dev: i.attrs.get("n2s_kind") for i in sch.insts.values() if i.role == "device"}
    assert kinds["M1"] == "nmos" and kinds["M2"] == "pmos", kinds
    vals = {i.dev: i.attrs.get("n2s_p_value") for i in sch.insts.values() if i.role == "device"}
    assert vals["R1"] == "47k" and vals["C1"] == "3.3p", vals
    assert info["survival"]["value"][0] >= 4 and info["survival"]["w"][0] == 0
    ok, errs = weave.verify_asc(info["net"], info["asc"])
    assert ok, errs


def test_g_nr_counts_glyphs_on_non_supply_rails():
    from n2s.netlist import rail_context
    c = parse_netlist("* bias rail\nV1 vb 0 0.6\nM1 o vb 0 0 nmos\nM2 p vb 0 0 nmos\nR1 vdd o 1k\nR2 vdd p 1k\n.end", "gnr")
    with rail_context(supply=["vb"]):
        pl, st = _place(c)
        sch = R.realize(c, pl, st)
    n = sum(1 for i in sch.insts.values() if i.role == "vdd" and i.net == "vb")
    assert sch.meta["g_nr"] == (n if n >= 2 else 0)
