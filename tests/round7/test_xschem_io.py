"""Round 7: xschem / LTspice I/O for the drawing IR and headless rendering (src/n2s/io/{xschem,ltspice,render}.py).

Fast, deterministic, offline; the xschem tests are skipped when xschem is not installed.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.datasets import HANDMADE  # noqa: E402
from n2s.drawing import DDevice, DLabel, DPin, DWire, Drawing, from_schematic, transform  # noqa: E402
from n2s.graph import equivalent  # noqa: E402
from n2s.io import ltspice as LT  # noqa: E402
from n2s.io import render as R  # noqa: E402
from n2s.io import xschem as X  # noqa: E402
from n2s.netlist import PIN_ROLES, parse_netlist  # noqa: E402
from n2s.symbols import LIB, subckt_symbol  # noqa: E402

HAS_XSCHEM = X.find_xschem() is not None
needs_xschem = pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
LT_SP = ROOT / "examples" / "all_outputs_round2" / "netlists" / "ltspice"


# ============================================================================================ fixtures
@pytest.fixture(scope="module")
def ota():
    from n2s.pipeline import generate
    c = parse_netlist(HANDMADE["hm_ota5t"], "ota5t")
    sch, _st, _pl = generate(c, time_limit=5.0, seed=0)
    return c, from_schematic(sch, c)


@pytest.fixture(scope="module")
def ota_sch(ota, tmp_path_factory):
    c, dr = ota
    return X.write_xschem(dr, tmp_path_factory.mktemp("ota") / "ota5t.sch")


@pytest.fixture(autouse=True)
def _no_display(monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)        # everything must work headless


# ============================================================================================ house library
def test_house_library_files_are_generated_and_current():
    assert X.house_library_up_to_date() == []
    for f in list(X.HOUSE) + list(X.LABEL_SYMS):
        assert (X.HOUSE_DIR / f).is_file(), f


def test_house_pin_offsets_equal_engine_symbols():
    for f, h in X.HOUSE.items():
        sd = X.parse_sym((X.HOUSE_DIR / f).read_text(), f)
        if h.kind == "subckt":
            ref = subckt_symbol("X", len(h.pins)).pins
        else:
            ref = LIB[h.engine].pins
        assert {r: (x, y) for r, x, y in h.pins} == {r: tuple(map(float, v)) for r, v in ref.items()}, f
        assert sd.pins == {r: tuple(map(float, v)) for r, v in ref.items()}, f
        if h.kind in PIN_ROLES:                       # pins listed in netlist order
            assert sd.pin_order == [r for r in PIN_ROLES[h.kind] if r in sd.pins], f
    for eng in LIB:
        if eng in ("gnd", "vdd", "port"):
            continue
        assert X.engine_to_house(eng) in X.HOUSE, eng
    assert X.engine_to_house("sub_opamp_5") == "n2s_sub5.sym"


# ============================================================================================ conventions
@needs_xschem
def test_xschem_rot_flip_convention_by_netlisting(tmp_path):
    """Place a house nmos4 in all 8 orientations, hang a uniquely named label on every computed pin position and let
    xschem netlist it: every terminal must land on its own label. Then the reader must agree with drawing.transform."""
    h = X.house_symbol("n2s_nmos4.sym")
    lines = [X.XSCHEM_HEADER, "G {}", "K {}", "V {}", "S {}", "E {}"]
    k = 0
    for rot in range(4):
        for flip in (0, 1):
            k += 1
            ox, oy = 200 * k, 100
            lines.append(f"C {{n2s_nmos4.sym}} {ox} {oy} {rot} {flip} {{name=M{k} model=nch}}")
            for r, px, py in h.pins:
                dx, dy = X.xs_xf((px, py), rot, flip)
                lines.append(f"C {{n2s_lab_pin.sym}} {ox + dx} {oy + dy} 0 0 {{name=n2s_l{k}{r} lab=n{k}_{r}}}")
    p = tmp_path / "orient.sch"
    p.write_text("\n".join(lines) + "\n")
    net = X.netlist_xschem(p)
    for k in range(1, 9):
        m = re.search(rf"^M{k} (\S+) (\S+) (\S+) (\S+) nch", net, re.M)
        assert m, net
        assert m.groups() == tuple(f"n{k}_{r}" for r in "dgsb"), m.groups()
    dr = X.read_xschem(p)
    k = 0
    for rot in range(4):
        for flip in (0, 1):
            k += 1
            d = dr.devices[f"M{k}"]
            assert (d.rot, d.mirror) == X.xs_to_drawing_orient(rot, flip)
            assert X.drawing_to_xs_orient(d.rot, d.mirror) == (rot, flip)
            for r, px, py in h.pins:
                tx, ty = transform(px, py, d.rot, d.mirror)
                assert (d.x + tx, d.y + ty) == (d.pins[r].x, d.pins[r].y)
                assert d.pins[r].net == f"n{k}_{r}"


@needs_xschem
def test_reader_connectivity_rules_match_xschem(tmp_path):
    """Pins on wire interiors, T-junctions, crossings that do not connect, pin-to-pin abutment, stock symbols:
    our geometric reader and xschem's netlister must give the same circuit."""
    sch = """v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N -100 30 100 30 {}
N 20 -50 20 50 {}
N 300 -100 300 100 {}
N 250 0 350 0 {}
N 500 0 600 0 {}
N 550 0 550 50 {}
N 20 -80 20 -50 {}
N -20 0 -60 0 {}
C {nmos4.sym} 0 0 0 0 {name=M1 model=nch w=1u l=1u}
C {nmos4.sym} 0 60 0 0 {name=M2 model=nch}
C {res.sym} 300 130 0 0 {name=R1 value=1k}
C {lab_pin.sym} 300 -100 0 0 {name=l1 lab=A}
C {lab_pin.sym} 250 0 0 0 {name=l2 lab=B}
C {lab_pin.sym} 600 0 0 0 {name=l3 lab=C}
C {res.sym} 550 80 0 0 {name=R2 value=2k}
C {gnd.sym} 20 90 0 0 {name=l4 lab=GND}
C {vdd.sym} 20 -80 0 0 {name=l5 lab=VDD}
C {lab_pin.sym} -60 0 0 0 {name=l6 lab=IN}
C {lab_pin.sym} 300 160 0 0 {name=l7 lab=A}
C {lab_pin.sym} 550 110 0 0 {name=l8 lab=GND}
"""
    p = tmp_path / "rules.sch"
    p.write_text(sch)
    ours = X.drawing_circuit(X.read_xschem(p))
    theirs = X.xschem_circuit(p)
    assert len(ours.devices) == len(theirs.devices) == 4
    assert equivalent(ours, theirs, "strict")
    d = {x.name: x for x in X.read_xschem(p).devices.values()}
    assert d["R1"].kind == "res" and set(d["R1"].pins) == {"p", "n"} and d["R1"].params["value"] == "1k"
    assert d["M1"].params.get("w") == "1u" and d["M2"].params.get("w") == "5u"     # template default
    assert d["M1"].pins["s"].net == d["M1"].pins["b"].net                          # pins on a wire interior
    assert d["M1"].pins["s"].net == d["M2"].pins["d"].net                          # abutting pins
    assert d["M1"].pins["d"].net == "VDD"


# ============================================================================================ engine -> xschem
@needs_xschem
def test_engine_ota_netlists_equivalent(ota, ota_sch):
    c, _dr = ota
    net = X.netlist_xschem(ota_sch)
    ext = X.parse_xschem_netlist(net, "ota5t")
    assert equivalent(c, ext, "strict")
    assert {d.name for d in ext.devices} == {d.name for d in c.devices}
    assert all(d.model == {"nmos": "nmos", "pmos": "pmos"}[d.kind] for d in ext.devices)
    lvs = X.parse_xschem_netlist(X.netlist_xschem(ota_sch, lvs=True), "ota5t")
    assert equivalent(c, lvs, "strict") and set(lvs.ports) >= {"vinp", "vinn", "vout"}


def test_engine_ota_writes_without_geometric_change(ota):
    _c, dr = ota
    wires, recs = X.drawing_to_records(dr)
    devs = [r for r in recs if r.sym in X.HOUSE]
    assert len(devs) == len(dr.devices)
    for r in devs:
        d = dr.devices[r.props["name"]]
        h = X.house_symbol(r.sym)
        assert r.sym == X.engine_to_house(d.symbol)          # the engine's own symbol
        assert r.rot == 0 and r.flip == int(d.mirror)        # engine flipH only: no rotation
        for role, p in d.pins.items():
            tx, ty = X.xs_xf(h.pin_xy()[role], r.rot, r.flip)
            assert (r.x + tx, r.y + ty) == (p.x, p.y)


@needs_xschem
def test_engine_ota_read_back_and_reopen(ota, ota_sch):
    c, dr = ota
    d2 = X.read_xschem(ota_sch)
    assert set(d2.devices) == set(dr.devices)
    for n, d in d2.devices.items():
        assert d.kind == dr.devices[n].kind and d.model == dr.devices[n].model
        assert {r: (p.x, p.y) for r, p in d.pins.items()} == {r: (p.x, p.y) for r, p in dr.devices[n].pins.items()}
        assert {r: p.net for r, p in d.pins.items()} == {r: p.net for r, p in dr.devices[n].pins.items()}
    assert sorted(d2.junctions) == sorted(dr.junctions)
    assert sorted((lab.kind, lab.net, lab.x, lab.y) for lab in d2.labels) == \
        sorted((lab.kind, lab.net, lab.x, lab.y) for lab in dr.labels)
    assert equivalent(c, X.drawing_circuit(d2), "strict")
    assert equivalent(c, d2.to_circuit(), "nobulk")
    r = X.assert_roundtrip(ota_sch, require_identical=True)
    assert r["identical"] and r["semantic"]


def _mk(name, kind, pins, model="", params=None, symbol=""):
    return DDevice(name=name, kind=kind, pins={r: DPin(r, x, y, n) for r, (x, y, n) in pins.items()}, model=model,
                   params=dict(params or {}), symbol=symbol)


@needs_xschem
def test_names_models_params_preserved(tmp_path):
    dr = Drawing("pp")
    dr.devices["M7"] = _mk("M7", "pmos", {"d": (40, 60, "out"), "g": (0, 30, "in"), "s": (40, 0, "vdd"),
                                          "b": (40, 30, "vdd")}, "pch_lvt", {"w": "2u", "l": "180n", "nf": "2"})
    dr.devices["load"] = _mk("load", "res", {"p": (110, 60, "out"), "n": (110, 120, "0")}, "",
                             {"value": "10k", "tc1": "1e-3"})
    dr.devices["V1"] = _mk("V1", "vsrc", {"p": (220, 0, "vdd"), "n": (220, 60, "0")}, "", {"value": "DC 1.8 AC 1"})
    dr.devices["X3"] = _mk("X3", "subckt", {"p0": (300, 20, "in"), "p1": (300, 40, "out"), "p2": (360, 20, "vdd")},
                           "opamp")
    dr.labels = [DLabel("vdd", 40, 0, "power"), DLabel("0", 110, 120, "ground"), DLabel("in", 0, 30, "port", "", "in"),
                 DLabel("out", 40, 60, "port", "", "out"), DLabel("vdd", 220, 0, "power"),
                 DLabel("0", 220, 60, "ground"), DLabel("in", 300, 20, "net"), DLabel("out", 300, 40, "net"),
                 DLabel("vdd", 360, 20, "net")]
    dr.wires = [DWire("out", [(40, 60), (110, 60)]), DWire("vdd", [(40, 0), (40, 30)])]    # bulk strapped to source
    p = X.write_xschem(dr, tmp_path / "pp.sch")
    net = X.netlist_xschem(p)
    assert re.search(r"^M7 out in vdd vdd pch_lvt w=2u l=180n nf=2$", net, re.M), net
    assert re.search(r"^Rload out 0 10k tc1=1e-3$", net, re.M), net          # name without the R prefix
    assert re.search(r"^V1 vdd 0 DC 1\.8 AC 1$", net, re.M), net
    assert re.search(r"^X3 in out vdd opamp$", net, re.M), net
    c = X.parse_xschem_netlist(net)
    assert equivalent(dr.to_circuit(), c, "strict")
    d2 = X.read_xschem(p)
    assert d2.devices["M7"].model == "pch_lvt" and d2.devices["M7"].params == {"w": "2u", "l": "180n", "nf": "2"}
    assert d2.devices["load"].params == {"value": "10k", "tc1": "1e-3"}
    assert d2.devices["V1"].params == {"value": "DC 1.8 AC 1"}
    assert d2.devices["X3"].model == "opamp" and d2.devices["X3"].kind == "subckt"
    assert [lab.direction for lab in d2.labels if lab.kind == "port"] == ["in", "out"]
    assert X.roundtrip_xschem(p)["identical"]


@needs_xschem
def test_mos_drain_source_swap_keeps_symbol_and_netlist(tmp_path):
    # engine pin_map swap: device drain drawn at the nmos3 symbol's source position
    dr = Drawing("sw")
    dr.devices["M1"] = _mk("M1", "nmos", {"d": (40, 60, "a"), "g": (0, 30, "g"), "s": (40, 0, "b")}, "nmos",
                           symbol="nmos3")
    dr.labels = [DLabel("a", 40, 60, "net"), DLabel("g", 0, 30, "net"), DLabel("b", 40, 0, "net"),
                 DLabel("0", 100, 100, "ground")]
    pl = X.solve_placement(dr.devices["M1"])
    assert (pl.sym, pl.rot, pl.flip, pl.swapped) == ("n2s_nmos3.sym", 0, 0, True)
    p = X.write_xschem(dr, tmp_path / "sw.sch")
    assert re.search(r"^M1 a g b 0 nmos$", X.netlist_xschem(p), re.M)
    d2 = X.read_xschem(p)
    assert {r: (q.x, q.y, q.net) for r, q in d2.devices["M1"].pins.items()} == \
        {r: (q.x, q.y, q.net) for r, q in dr.devices["M1"].pins.items()}
    assert d2.meta["bulk"] == {"M1": "0"}


@needs_xschem
def test_every_house_kind_netlists(tmp_path):
    """One device per house symbol, each in a different orientation, pins on uniquely named labels."""
    dr = Drawing("all")
    expect = {}
    k = 0
    for f, h in X.HOUSE.items():
        if h.kind == "subckt" and len(h.pins) != 3:
            continue
        k += 1
        rot, flip = X.ORIENTATIONS[k % 8]
        ox, oy = 150 * k, 200
        pins = {}
        for r, px, py in h.pins:
            dx, dy = X.xs_xf((px, py), rot, flip)
            pins[r] = (ox + dx, oy + dy, f"n{k}{r}")
            dr.labels.append(DLabel(f"n{k}{r}", ox + dx, oy + dy, "net"))
        name = f"{X.LETTER[h.kind]}{k}"
        params = {"value": "2"} if h.kind in ("res", "cap", "ind", "vsrc", "isrc", "vcvs", "vccs") else {}
        if h.kind in ("cccs", "ccvs"):
            params = {"ctrl": "V9", "value": "3"}
        model = {"subckt": "blk", "switch": "swm"}.get(h.kind, "")
        dr.devices[name] = _mk(name, h.kind, pins, model, params, h.engine)
        if h.kind in ("nmos", "pmos") and len(h.pins) == 3:
            dr.meta.setdefault("bulk", {})[name] = f"bulk{k}"
        expect[name] = (h.kind, [pins[r][2] for r, _x, _y in h.pins])
    p = X.write_xschem(dr, tmp_path / "all.sch")
    for d in dr.devices.values():                                   # orientation solved back exactly
        pl = X.solve_placement(d)
        assert X.house_symbol(pl.sym).kind == d.kind
    net = X.netlist_xschem(p)
    lines = {ln.split()[0]: ln.split() for ln in net.splitlines() if ln and ln[0].isalpha()}
    for name, (kind, nets) in expect.items():
        toks = lines[name]
        assert toks[1:1 + len(nets)] == nets, (name, toks)
        if kind in ("nmos", "pmos") and len(nets) == 3:
            assert toks[4] == f"bulk{name[1:]}"
        if kind in ("cccs", "ccvs"):
            assert toks[3:5] == ["V9", "3"]
    c = X.parse_xschem_netlist(net)
    ours = X.drawing_circuit(X.read_xschem(p))
    assert {d.name for d in ours.devices} == {d.name for d in c.devices} == set(expect)
    assert {d.kind for d in c.devices} >= {"switch", "njfet", "pjfet", "cccs", "ccvs"}
    assert equivalent(ours, c, "strict")
    assert X.roundtrip_xschem(p)["identical"]


def test_geometry_mismatch_is_a_clear_error():
    dr = LT.read_ltspice(LT.LT_ROOT / "Basics" / "PNP-transistor-biasing.asc")
    with pytest.raises(X.GeometryMismatch, match="exact-geometry"):
        X.to_sch_text(dr)
    bad = _mk("M9", "nmos", {"d": (0, 0, "a"), "g": (5, 5, "b"), "s": (0, 60, "c")})
    with pytest.raises(X.GeometryMismatch, match="M9"):
        X.solve_placement(bad)


@needs_xschem
def test_large_black_box_symbol_written_next_to_sch(tmp_path):
    n = X.MAX_SHIPPED_SUB + 6
    sym = subckt_symbol("big", n)
    dr = Drawing("bb")
    dr.devices["X1"] = _mk("X1", "subckt", {f"p{i}": (100 + sym.pins[f"p{i}"][0], 100 + sym.pins[f"p{i}"][1],
                                                      f"n{i}") for i in range(n)}, "bigcell", symbol=sym.name)
    dr.labels = [DLabel(f"n{i}", 100 + sym.pins[f"p{i}"][0], 100 + sym.pins[f"p{i}"][1], "net") for i in range(n)]
    p = X.write_xschem(dr, tmp_path / "bb.sch")
    assert (tmp_path / f"n2s_sub{n}.sym").is_file()
    net = X.netlist_xschem(p)                                   # long lines continue with '+'
    assert re.search(r"^\+ .*bigcell$", net, re.M), net
    (d,) = X.parse_xschem_netlist(net).devices
    assert (d.name, d.kind, d.model, list(d.pins.values())) == ("X1", "subckt", "bigcell", [f"n{i}" for i in range(n)])
    d2 = X.read_xschem(p).devices["X1"]
    assert d2.model == "bigcell" and {r: q.net for r, q in d2.pins.items()} == {f"p{i}": f"n{i}" for i in range(n)}


def _sch(lines):
    return "\n".join([X.XSCHEM_HEADER, "G {}", "K {}", "V {}", "S {}", "E {}", *lines]) + "\n"


def _stock_grid(syms, extra=None):
    """Every stock/house symbol in all 8 orientations, each pin on its own uniquely named label."""
    lines, k = [], 0
    for s, letter in syms.items():
        sd = X.load_sym(s, X.library_dirs())
        for rot in range(4):
            for flip in (0, 1):
                k += 1
                ox, oy = 200 * k, 100
                lines.append(f"C {{{s}}} {ox} {oy} {rot} {flip} {{name={letter}{k}{(extra or {}).get(s, '')}}}")
                for pn, (px, py) in sd.pins.items():
                    dx, dy = X.xs_xf((px, py), rot, flip)
                    lines.append(f"C {{lab_pin.sym}} {ox + dx} {oy + dy} 0 0 {{name=l{k}{pn} lab=n{k}_{pn}}}")
    return _sch(lines)


@needs_xschem
def test_read_write_keeps_each_devices_orientation(tmp_path):
    """read_xschem -> write_xschem is idempotent: an upside-down MOS (rot 2) keeps its rotation instead of becoming an
    unrotated symbol with a drain/source swap, so the source arrow stays on the source."""
    p = tmp_path / "o.sch"
    p.write_text(_stock_grid({"n2s_nmos3.sym": "M", "n2s_pmos4.sym": "M", "n2s_npn.sym": "Q", "n2s_vsrc.sym": "V",
                              "n2s_diode_v.sym": "D", "n2s_res_h.sym": "R"}, {"n2s_nmos3.sym": " body=0"}))
    src = X.read_sch(p)
    want = {i.props["name"]: (i.sym, i.rot, i.flip) for i in src.insts if not i.props["name"].startswith("l")}
    _w, recs = X.drawing_to_records(X.read_xschem(p))
    got = {r.props["name"]: (r.sym, r.rot, r.flip) for r in recs if r.sym in X.HOUSE}
    assert got == want
    assert not any("format" in r.props for r in recs if r.sym in X.HOUSE)
    q = X.write_xschem(X.read_xschem(p), tmp_path / "o2.sch")
    assert equivalent(X.xschem_circuit(p), X.xschem_circuit(q), "strict")


@needs_xschem
def test_stock_to_house_transfer_keeps_pose_and_prefers_native_symbols(tmp_path):
    p = tmp_path / "stock.sch"
    p.write_text(_stock_grid({"nmos4.sym": "M", "pmos4.sym": "M", "res.sym": "R", "capa.sym": "C", "diode.sym": "D"},
                             {"diode.sym": " model=dd"}))
    dr = X.read_xschem(p)
    q = X.write_xschem(dr, tmp_path / "house.sch")
    assert equivalent(X.xschem_circuit(p), X.xschem_circuit(q), "strict")
    src = {i.props["name"]: (i.rot, i.flip) for i in X.read_sch(p).insts if i.sym in ("nmos4.sym", "pmos4.sym")}
    out = X.read_sch(q)
    for i in out.insts:
        nm = i.props.get("name", "")
        if nm in src:                                 # MOS: same pose, no d/s swap
            assert (i.rot, i.flip) == src[nm] and "@@" not in i.props.get("format", ""), (nm, i.rot, i.flip, i.props)
        elif i.sym in X.HOUSE and X.house_symbol(i.sym).kind in ("res", "cap", "diode"):
            assert i.rot in (0, 2), (nm, i.sym, i.rot)   # never a *_v / *_h symbol turned by 90 degrees
    horiz = [i for i in out.insts if i.sym.endswith("_h.sym")]
    assert len(horiz) == 12 and all(i.rot == 0 for i in horiz)    # horizontal: the native *_h symbol, unrotated


def test_horizontal_passive_without_engine_symbol_uses_native_h_symbol():
    for sym in ("res_h", "res", "", "res.sym"):
        d = _mk("R2", "res", {"p": (0, 0, "a"), "n": (60, 0, "b")}, symbol=sym)
        pl = X.solve_placement(d)
        assert (pl.sym, pl.rot, pl.flip) == ("n2s_res_h.sym", 0, 0), sym
    d = _mk("R3", "res", {"p": (0, 0, "a"), "n": (60, 0, "b")}, symbol="n2s_res_v.sym")
    assert X.solve_placement(d).sym == "n2s_res_v.sym"              # an explicit house symbol is kept


@needs_xschem
def test_stock_current_controlled_sources(tmp_path):
    """xschem's cccs.sym / ccvs.sym declare type=vcvs; they must read as cccs / ccvs with their control source."""
    p = tmp_path / "cc.sch"
    p.write_text(_sch([
        "C {vsource.sym} 0 0 0 0 {name=Vc value=\"DC 3\"}", "C {lab_pin.sym} 0 -30 0 0 {name=l1 lab=a}",
        "C {lab_pin.sym} 0 30 0 0 {name=l2 lab=b}", "C {cccs.sym} 200 0 0 0 {name=F1 vnam=Vc value=2}",
        "C {lab_pin.sym} 200 -30 0 0 {name=l3 lab=c}", "C {lab_pin.sym} 200 30 0 0 {name=l4 lab=0}",
        "C {ccvs.sym} 400 0 0 0 {name=H1 vnam=Vc value=3}", "C {lab_pin.sym} 400 -30 0 0 {name=l5 lab=d}",
        "C {lab_pin.sym} 400 30 0 0 {name=l6 lab=0}", "C {vcvs.sym} 600 0 0 0 {name=E1 value=5}",
        "C {lab_pin.sym} 600 -30 0 0 {name=l7 lab=c}", "C {lab_pin.sym} 600 30 0 0 {name=l8 lab=0}",
        "C {lab_pin.sym} 560 -20 0 0 {name=l9 lab=a}", "C {lab_pin.sym} 560 20 0 0 {name=l10 lab=b}"]))
    dr = X.read_xschem(p)
    f, h, e = dr.devices["F1"], dr.devices["H1"], dr.devices["E1"]
    assert (f.kind, set(f.pins), f.params) == ("cccs", {"p", "n"}, {"value": "2", "ctrl": "Vc"})
    assert (h.kind, set(h.pins), h.params) == ("ccvs", {"p", "n"}, {"value": "3", "ctrl": "Vc"})
    assert e.kind == "vcvs" and set(e.pins) == {"p", "n", "cp", "cn"}
    assert equivalent(X.drawing_circuit(dr), X.xschem_circuit(p), "strict")


def _write_hier(tmp_path):
    (tmp_path / "child.sym").write_text(
        "v {xschem version=3.4.4 file_version=1.2\n}\nG {}\nK {type=subcircuit\nformat=\"@name @pinlist @symname\"\n"
        "template=\"name=x1\"\n}\nV {}\nS {}\nE {}\nL 4 -20 -20 20 -20 {}\nL 4 -20 20 20 20 {}\n"
        "B 5 -22.5 -2.5 -17.5 2.5 {name=A dir=in}\nB 5 17.5 -2.5 22.5 2.5 {name=B dir=out}\n")
    (tmp_path / "child.sch").write_text(_sch([
        "C {res.sym} 0 0 0 0 {name=R1 value=1k}", "C {ipin.sym} 0 -30 0 0 {name=p1 lab=A}",
        "C {opin.sym} 0 30 0 0 {name=p2 lab=B}"]))
    top = tmp_path / "top.sch"
    top.write_text(_sch([
        "C {child.sym} 0 0 0 0 {name=x1}", "C {child.sym} 200 0 0 0 {name=x2}",
        "C {lab_pin.sym} -20 0 0 0 {name=l1 lab=in}", "C {lab_pin.sym} 20 0 0 0 {name=l2 lab=mid}",
        "C {lab_pin.sym} 180 0 0 0 {name=l3 lab=mid}", "C {lab_pin.sym} 220 0 0 0 {name=l4 lab=out}",
        "C {res.sym} 400 0 0 0 {name=R9 value=5k}", "C {lab_pin.sym} 400 -30 0 0 {name=l5 lab=out}",
        "C {lab_pin.sym} 400 30 0 0 {name=l6 lab=0}"]))
    return top


@needs_xschem
def test_hierarchical_netlist_keeps_top_and_definitions_apart(tmp_path):
    top = _write_hier(tmp_path)
    for lvs in (False, True):
        c = X.parse_xschem_netlist(X.netlist_xschem(top, lvs=lvs), "top")
        assert c.ports == [] and sorted(d.name for d in c.devices) == ["R9", "x1", "x2"], lvs
        assert list(c.subckts) == ["child"] and [d.name for d in c.subckts["child"].devices] == ["R1"]
        assert c.subckts["child"].ports == ["A", "B"]
    dr = X.read_xschem(top)
    assert {r: q.net for r, q in dr.devices["x1"].pins.items()} == {"a": "in", "b": "mid"}   # named like the ports
    assert equivalent(X.drawing_circuit(dr), X.xschem_circuit(top), "strict")
    # a child definition after a top cell with ports must not replace the top's ports
    net = ("**.subckt top in out\n*.ipin in\n*.opin out\nx1 in out child\n**.ends\n"
           ".subckt child A B\n*.ipin A\n*.opin B\nR1 A B 1k\n.ends\n.end\n")
    c = X.parse_xschem_netlist(net, "top")
    assert c.ports == ["in", "out"] and [d.name for d in c.devices] == ["x1"] and c.devices[0].pins == {"a": "in",
                                                                                                    "b": "out"}


@needs_xschem
def test_engine_named_pin_block(tmp_path):
    """An engine named-pin block (subckt_symbol with interface names) converts with no geometric change; its terminals
    netlist in the definition's port order, not the drawing's side order."""
    ports = ["out", "inp", "vss", "inn", "vdd"]
    deck = (".subckt amp " + " ".join(ports) + "\nM1 out inn vss vss nmos\nM2 out inp vdd vdd pmos\n.ends\n"
            "X1 o i 0 o vdd amp\nR1 o 0 1k\n")
    c = parse_netlist(deck, "blk")
    x1 = next(d for d in c.devices if d.name == "X1")
    sym = subckt_symbol("amp", 5, list(x1.pins))                    # as realize.choose_symbol
    assert list(sym.pins) != list(x1.pins)                          # side order differs from the port order
    dr = Drawing("blk")
    pins = {r: (100 + sym.pins[r][0], 100 + sym.pins[r][1], x1.pins[r]) for r in sym.pins}
    dr.devices["X1"] = _mk("X1", "subckt", pins, "amp", symbol=sym.name)
    dr.devices["R1"] = _mk("R1", "res", {"p": (300, 100, "o"), "n": (300, 160, "0")}, "", {"value": "1k"},
                           symbol="res_v")
    dr.labels = [DLabel(n, x, y, "net") for x, y, n in pins.values()] + \
        [DLabel("o", 300, 100, "net"), DLabel("0", 300, 160, "net")]
    p = X.write_xschem(dr, tmp_path / "blk.sch", circuit=c)
    gen = sorted(f.name for f in tmp_path.glob("n2s_blk_*.sym"))
    assert len(gen) == 1 and gen[0].startswith("n2s_blk_amp_5_")
    net = X.netlist_xschem(p)
    assert re.search(r"^X1 o i 0 o vdd amp$", net, re.M), net
    ext = X.parse_xschem_netlist(net, "blk", {m: s.ports for m, s in c.subckts.items()})
    assert equivalent(c, ext, "strict")
    d2 = X.read_xschem(p).devices["X1"]
    assert {r: (q.x, q.y, q.net) for r, q in d2.pins.items()} == {r: (x, y, n) for r, (x, y, n) in pins.items()}
    assert d2.kind == "subckt" and d2.model == "amp"
    assert X.roundtrip_xschem(p)["identical"]
    # an engine drawing of the same deck converts too (pins exactly on the generated symbol)
    from n2s.pipeline import generate
    sch, _st, _pl = generate(c, time_limit=5.0, seed=0)
    eng = from_schematic(sch, c)
    _w, recs = X.drawing_to_records(eng, c)
    (r,) = [r for r in recs if r.props.get("name") == "X1"]
    h = X.house_symbol(r.sym)
    assert [q[0] for q in h.pins] == [rr.lower() for rr in ports]
    for role, q in eng.devices["X1"].pins.items():
        tx, ty = X.xs_xf(h.pin_xy()[role], r.rot, r.flip)
        assert (r.x + tx, r.y + ty) == (q.x, q.y)


# ============================================================================================ LTspice
BENCH3 =("lt_PNP_transistor_biasing", "lt_Full_bridge_rectifier", "lt_A_class_amplifier_bjt")


def _bench_path(cid):
    return next(p for p in LT.benchmark_paths() if LT.bench_id(p) == cid)


@pytest.mark.parametrize("cid", BENCH3)
def test_ltspice_benchmark_files_parse_to_plausible_circuits(cid):
    dr = LT.read_ltspice(_bench_path(cid))
    assert not dr.meta.get("unknown_symbols") and not dr.meta.get("unattached_pins")
    c = dr.to_circuit()
    ref = parse_netlist((LT_SP / f"{cid}.sp").read_text(), cid)
    assert equivalent(ref, c, "strict")
    for d in dr.devices.values():
        assert set(d.pins) == set(PIN_ROLES[d.kind]), d
        assert len({p.net for p in d.pins.values()}) >= 2 or d.kind in ("nmos", "pmos"), d   # not shorted
    kinds = {d.kind for d in dr.devices.values()}
    if cid == "lt_PNP_transistor_biasing":
        q = dr.devices["Q1"]
        assert q.kind == "pnp" and q.model == "2N2907" and (q.rot, q.mirror) == (180, False)
        assert dr.devices["R3"].params == {"value": "11.2k"}
        assert {lab.kind for lab in dr.labels} == {"ground"}
    elif cid == "lt_Full_bridge_rectifier":
        assert sum(d.kind == "diode" for d in dr.devices.values()) == 4
    else:
        assert "npn" in kinds and "res" in kinds


def test_ltspice_all_round2_benchmark_circuits_match_round2_netlists():
    paths = LT.benchmark_paths()
    assert len(paths) == len(LT.ROUND2_BENCH52) == 52
    for p in paths:
        cid = LT.bench_id(p)
        ref = parse_netlist((LT_SP / f"{cid}.sp").read_text(), cid)
        assert equivalent(ref, LT.read_ltspice(p).to_circuit(), "strict"), cid
    assert len(LT.benchmark_paths(which="eligible")) > 52     # mirrored-symbol circuits round 2 dropped


def test_ltspice_mirror_rotate_convention():
    """M90 = rotate 90 clockwise, then mirror: the two M90 capacitors of Common-emitter-BJT land on wire ends."""
    p = LT.LT_ROOT / "Amplifiers" / "Common-emitter-BJT.asc"
    dr = LT.read_ltspice(p)
    m90 = [d for d in dr.devices.values() if d.rot == 90 and d.mirror]
    assert len(m90) == 2 and not dr.meta.get("unattached_pins")
    assert all(len({q.net for q in d.pins.values()}) == 2 for d in m90)


def test_ltspice_unknown_symbols_are_reported():
    rows = {r["id"]: r for r in LT.ltspice_inventory()}
    assert len(rows) >= 120
    r = rows["lt_Inverting_sum"]
    assert r["unknown_symbols"] and not r["round2_eligible"] and "unsupported" in r["reason"]
    assert all("error" not in r for r in rows.values())


def test_ltspice_text_semantics():
    asc = "\n".join([
        "Version 4", "SHEET 1 880 680",
        "WIRE 48 -32 48 0", "WIRE 0 80 -64 80", "WIRE 48 96 48 128", "WIRE 48 -32 160 -32",
        "FLAG 48 128 0", "FLAG -64 80 in", "IOPIN -64 80 In", "FLAG 160 -32 OUT",
        "SYMBOL nmos 0 0 R0", "SYMATTR InstName M1", "SYMATTR Value BSS123", "SYMATTR Value2 l=1u w=10u",
        "SYMBOL res 144 -128 R0", "SYMATTR InstName R1", "SYMATTR Value 4.7k",
        "FLAG 160 -128 vcc", "WIRE 160 -128 160 -112",
        "TEXT 0 200 Left 2 !.tran 1m",
    ])
    dr = LT.read_ltspice(asc, name="t")
    m = dr.devices["M1"]
    assert m.model == "BSS123" and m.params == {"l": "1u", "w": "10u"}
    assert (m.pins["b"].x, m.pins["b"].y, m.pins["b"].net) == (m.pins["s"].x, m.pins["s"].y, m.pins["s"].net) \
        == (48, 96, "0")
    assert m.pins["g"].net == "in" and m.pins["d"].net == "OUT"
    assert dr.devices["R1"].pins["n"].net == "OUT" and dr.devices["R1"].pins["p"].net == "vcc"
    ports = [lab for lab in dr.labels if lab.kind == "port"]
    assert [(p.net, p.direction) for p in ports] == [("in", "in")]
    assert dr.meta["directives"] == [".tran 1m"] and dr.meta["bulk_tied_to_source"] == ["M1"]
    assert dr.unit == 16


# ============================================================================================ rendering
def _is_png(p):
    return Path(p).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


@needs_xschem
def test_render_sch_headless(ota_sch, tmp_path):
    png = R.render(ota_sch, tmp_path / "ota.png")
    svg = R.render(ota_sch, tmp_path / "ota.svg")
    assert _is_png(png) and png.stat().st_size > 2000
    text = svg.read_text()
    assert text.lstrip().startswith("<svg") and "sha256=" in text and "M1" in text
    b = R.render_sch(ota_sch, tmp_path / "ota_batch.png", via="batch")
    assert _is_png(b)


@needs_xschem
def test_render_drawing_via_xschem_and_python(ota, tmp_path):
    _c, dr = ota
    assert _is_png(R.render(dr, tmp_path / "eng.png"))                     # engine drawing -> house symbols
    lt = LT.read_ltspice(_bench_path("lt_A_class_amplifier_bjt"))
    out = R.render(lt, tmp_path / "lt.png")                              # LTspice geometry -> python fallback
    assert _is_png(out)
    svg = R.render(lt, tmp_path / "lt.svg")
    assert all(name in svg.read_text() for name in lt.devices)
    js = tmp_path / "lt.json"
    js.write_text(lt.to_json())
    assert R.render(js, tmp_path / "lt_json.svg").read_text().startswith("<svg")
    with pytest.raises(X.GeometryMismatch):
        R.render(lt, tmp_path / "lt_x.svg", backend="xschem")


def test_python_renderer_without_xschem(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "find_xschem", lambda: None)
    lt = LT.read_ltspice(_bench_path("lt_PNP_transistor_biasing"))
    out = R.render(lt, tmp_path / "pnp.png")
    assert _is_png(out)
    assert "Q1" in R.drawing_to_svg(lt)


PARAM_CELL_DECK = """* a drawable cell instancing a parameterised cell (the ag-748 shape)
.subckt gainstage ip in op on params: gain=10
EP op 0 ip in {gain}
EN on 0 in ip {gain}
.ends gainstage
.subckt pre a b c d
X1 a b c d gainstage gain=1e6
.ends pre
.subckt dut i1 i2 o1 o2
X1 i1 i2 o1 o2 pre
R1 o1 o2 1k
.ends dut
.end
"""


@needs_xschem
def test_cell_instance_parameters_survive_the_hierarchical_writer(tmp_path):
    """An instance parameter inside a drawn cell (X1 ... gainstage gain=1e6 in cell `pre`) is netlisted by xschem
    from the cell schematic and passes the name-bound gate (it was dropped before: every arm failed ag-748)."""
    from n2s.studio.session import Session
    s = Session(PARAM_CELL_DECK, tmp_path / "pc", "pc", render=False)
    v = s.from_plan({}, "rules")
    assert v.deliverable, v.checks
    pre = (Path(v.dir) / "pre.sch").read_text()
    assert re.search(r"\{gainstage\.sym\}.*gain=1e6 format=\"@name @pinlist @symname gain=@gain\"", pre), pre
