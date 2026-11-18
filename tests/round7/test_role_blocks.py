"""Round 7: role-sided named-pin block symbols for sub-circuit instances in editor-scripting drafts.

One symbol per definition the drawn cell instances (io/xschem_hier.role_blocks): the engine's block geometry
(realize.choose_symbol -> symbols.subckt_symbol, sides by symbols.block_pin_side), pins named exactly as the
definition's ports, shipped into the job directory by the Session, read back with the instance roles, and staged by
the gate for drawn cells (cell symbol + .sch) and opaque behavioural cells (n2s_blk_* block). The generic
n2s_sub<n>.sym stays accepted. The drafting prompts (LLM-direct and the draft arms) name the symbol, its pins and
their sides only for decks with such instances.

The xschem tests are skipped when xschem is not installed.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import load_design  # noqa: E402
from n2s.io import xschem as X  # noqa: E402
from n2s.io import xschem_hier as XH  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

HAS_XSCHEM = X.find_xschem() is not None
needs_xschem = pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")

# a drawable cell (transistors) and an opaque behavioural cell (B source) with instance parameters
DECK = """\
* role block test
.subckt ota VDD VSS INP INN OUT
M1 OUT INN VSS VSS nmos
M2 OUT INP VDD VDD pmos
.ends ota
.subckt cmpb VDD VIP VIN VOUT params: vlow=0
Bcmp VOUT 0 V={vlow+V(VDD)*0.5*(1+tanh((V(VIP)-V(VIN))/1m))}
.ends cmpb
.subckt dut in ref out dec vdd vss
X1 vdd vss in fb fb ota
X2 vdd fb ref dec cmpb vlow=0
R1 fb out 1k
R2 out vss 2k
.ends dut
.end
"""


def _circuit():
    return load_design(DECK, "dut", flatten=False)


# ============================================================================================ geometry and naming
def test_role_blocks_are_the_engines_block_geometry_with_port_names():
    from n2s.realize import block_name_widths, choose_symbol

    c = _circuit()
    b = XH.role_blocks(c)
    assert list(b) == ["ota", "cmpb"]
    ota = b["ota"]
    assert ota.file == "ota.sym" and ota.stype == "subcircuit" and ota.kind == "subckt"
    assert [p[0] for p in ota.pins] == ["VDD", "VSS", "INP", "INN", "OUT"]      # exact port spelling, port order
    assert X.role_block_sides(ota) == {"VDD": "top", "VSS": "bottom", "INP": "left", "INN": "left", "OUT": "right"}
    assert X.role_block_sides(b["cmpb"]) == {"VDD": "top", "VIP": "left", "VIN": "left", "VOUT": "right"}
    x1 = next(d for d in c.devices if d.name == "X1")
    sym, _pm = choose_symbol(x1, None, None, block_name_widths(c))           # the engine's own block symbol
    assert {r.lower(): (x, y) for r, x, y in ota.pins} == {r: tuple(map(float, xy)) for r, xy in sym.pins.items()}
    assert (ota.w, ota.h) == (sym.w, sym.h)


def test_role_block_file_names():
    assert X.role_block_file("opamp") == "opamp.sym"
    assert X.role_block_file("Preamp") == "Preamp.sym"
    assert X.role_block_file("a/b") == "n2s_cell_a_b.sym"                    # not a plain file name
    assert X.role_block_file("n2s_gnd") == "n2s_cell_n2s_gnd.sym"            # taken by a house symbol
    assert X.role_block_file("n2s_sub3") == "n2s_cell_n2s_sub3.sym"


def test_role_blocks_skip_undefined_and_plain_decks():
    assert XH.role_blocks(parse_netlist("R1 a b 1k\n.end\n", "p")) == {}
    undefined = load_design(".subckt dut a b\nX1 a b somecell\n.ends dut\n.end\n", "dut", flatten=False)
    assert XH.role_blocks(undefined) == {}


def test_shipped_symbol_reads_back_with_instance_roles(tmp_path):
    c = _circuit()
    b = XH.role_blocks(c)
    XH.ship_role_blocks(b, tmp_path)
    txt = (tmp_path / "ota.sym").read_text()
    assert "type=subcircuit" in txt and "n2s_kind" not in txt
    assert [m for m in re.findall(r"\{name=(\S+) dir=inout", txt)] == ["VDD", "VSS", "INP", "INN", "OUT"]
    sch = tmp_path / "sub" / "d.sch"                           # a draft elsewhere: found through extra_dirs
    sch.parent.mkdir()
    sch.write_text(X.XSCHEM_HEADER + "\nG {}\nK {}\nV {}\nS {}\nE {}\n"
                   "C {ota.sym} 100 100 0 0 {name=X1 disp=X1 model=ota}\n")
    assert "X1" not in X.read_xschem(sch).devices                       # not next to the file: missing
    d = X.read_xschem(sch, extra_dirs=(tmp_path,)).devices["X1"]
    assert d.kind == "subckt" and d.model == "ota"
    assert list(d.pins) == ["vdd", "vss", "inp", "inn", "out"]         # = netlist._resolve_x_cards roles
    assert (d.pins["out"].x, d.pins["out"].y) == (100 + b["ota"].pin_xy()["OUT"][0],
                                                  100 + b["ota"].pin_xy()["OUT"][1])


def test_subcircuit_symbol_case_and_repeated_ports():
    """_subcircuit_symbol maps a block's pins to the definition's ports by instance role: lower case, repeated names
    suffixed _2 (netlist._resolve_x_cards), also when the port name has an underscore (was: split at '_')."""
    eng = X.HouseSym("blk.sym", "subckt", "primitive", (("p_minus", 0.0, 20.0), ("p_minus_2", 0.0, 40.0),
                                                         ("out", 60.0, 20.0)), w=60.0, h=60.0)
    h = XH._subcircuit_symbol("tcell", eng, ["P_MINUS", "p_minus", "Out"])
    assert [p[0] for p in h.pins] == ["P_MINUS", "p_minus", "Out"]
    assert [(p[1], p[2]) for p in h.pins] == [(0.0, 20.0), (0.0, 40.0), (60.0, 20.0)]
    back = X.HouseSym("tcell.sym", "subckt", "subcircuit", (("a", 0.0, 20.0), ("A", 0.0, 40.0)), w=60.0, h=60.0)
    h2 = XH._subcircuit_symbol("tcell2", back, ["a", "A"])     # a read-back cell symbol in port case
    assert [(p[0], p[2]) for p in h2.pins] == [("a", 20.0), ("A", 40.0)]
    gen = X.house_symbol("n2s_sub2.sym")
    assert [p[0] for p in XH._subcircuit_symbol("tcell3", gen, ["IN", "OUT"]).pins] == ["IN", "OUT"]
    with pytest.raises(X.GeometryMismatch):
        XH._subcircuit_symbol("tcell4", eng, ["a", "b", "c"])


# ============================================================================================ prompts
def test_prompts_name_the_role_blocks_only_for_decks_with_instances():
    from n2s.baselines.llm_direct7 import BLOCK_NOTE, instance_attributes, symbol_table

    c = _circuit()
    plain = parse_netlist("R1 a b 1k\n.end\n", "p")
    assert symbol_table(plain) == symbol_table() and BLOCK_NOTE not in symbol_table()
    t = symbol_table(c)
    assert BLOCK_NOTE in t and "n2s_sub<n>.sym is still accepted" in t
    assert "  n2s_sub<n>.sym (n = number of pins" in t                    # the generic block is still listed
    assert ("  ota.sym (.subckt ota): kind=subckt pins VDD(30,0) VSS(30,80) INP(0,30) INN(0,50) OUT(80,30); "
            "left INP INN; right OUT; top VDD; bottom VSS") in t.splitlines()
    a = instance_attributes(c)
    assert ("  X1 [VDD->vdd top, VSS->vss bottom, INP->in left, INN->fb left, OUT->fb right]: C {ota.sym} x y rot "
            "flip {name=X1 disp=X1 model=ota}") in a.splitlines()
    assert re.search(r"X2 \[VDD->vdd top, VIP->fb left, VIN->ref left, VOUT->dec right\]: C \{cmpb\.sym\} x y rot "
                     r"flip \{name=X2 disp=X2 model=cmpb vlow=0 format=\"@name @pinlist @symname vlow=@vlow\"\}", a)
    assert "n2s_sub" not in a


# ============================================================================================ the gate
def _draft_from_hints(s, path: Path, generic: bool = False, orient: dict | None = None) -> Path:
    """A draft written the way the prompts say: every instance from its attribute hint, placed apart, each pin
    joined to its net by a net label, the cell's ports as port markers. generic=True draws the blocks with the
    generic n2s_sub<n>.sym instead (pins p0.. in port order); `orient` {instance: (rot, flip[, 'generic'])} draws
    an instance rotated / flipped (and, with 'generic', with n2s_sub<n>.sym)."""
    orient = orient or {}
    from n2s.baselines.llm_direct7 import instance_attributes

    devs = {d.name: d for d in s.circuit.devices}
    lines = [X.XSCHEM_HEADER, "G {}", "K {}", "V {}", "S {}", "E {}"]
    k = 0
    for i, ln in enumerate(instance_attributes(s.circuit).splitlines()[1:]):
        m = re.match(r"^  (\S+) \[.*\]: C \{(\S+)\} x y rot flip (\{.*\})$", ln)
        assert m, ln
        name, sym, props = m.groups()
        d = devs[name]
        rot, flip, *how = orient.get(name, (0, 0))
        if (generic or "generic" in how) and d.kind == "subckt":
            sym = f"n2s_sub{len(d.pins)}.sym"
            fmt = "@name @pinlist @model" + "".join(f" {k}=@{k}" for k in d.params)
            props = X._props({"name": name, "model": d.model, **dict(d.params),
                              **({"format": fmt} if d.params else {})})
        sd = X.load_sym(sym, X.library_dirs([s.out]))
        x0, y0 = 400 * i, 0
        lines.append(f"C {{{sym}}} {x0} {y0} {rot} {flip} {props}")
        names = list(sd.pin_order)
        nets = list(d.pins.values()) if d.kind == "subckt" else [d.pins[r] for r in names]
        for pn, net in zip(names, nets):
            k += 1
            px, py = X.xs_xf(sd.pins[pn], rot, flip)
            lines.append(f"C {{n2s_lab_pin.sym}} {x0 + px:g} {y0 + py:g} 0 0 {{name=l{k} lab={net}}}")
    for j, p in enumerate(s.circuit.ports):
        lines.append(f"C {{n2s_iopin.sym}} {-200} {100 * j} 0 0 {{name=p{j} lab={p}}}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path


@needs_xschem
def test_session_ships_role_blocks_and_the_gate_accepts_them(tmp_path):
    from n2s.studio.session import Session

    s = Session(DECK, tmp_path / "job", "dut", render=False)
    assert set(s.blocks) == {"ota", "cmpb"}
    assert sorted(f.name for f in (tmp_path / "job").glob("*.sym")) == ["cmpb.sym", "ota.sym"]
    v = s.from_sch(_draft_from_hints(s, tmp_path / "job" / "drafts" / "draft0.sch"), "draft0", None, source="llm")
    assert v.deliverable, v.checks
    assert list(v.metrics["cells"]) == ["ota"] and v.metrics["primitive_blocks"] == ["cmpb"]
    top = Path(v.sch).read_text()
    assert re.search(r"^C \{ota\.sym\} ", top, re.M)                          # drawn cell: its cell symbol
    assert re.search(r"^C \{n2s_blk_cmpb_4_\w+\.sym\} .*vlow=0", top, re.M)   # opaque: an engine-style block
    net = X.netlist_xschem(v.sch, extra_dirs=[v.dir])
    assert re.search(r"^X1 vdd vss in fb fb ota$", net, re.M), net
    assert re.search(r"^X2 vdd fb ref dec cmpb vlow=0$", net, re.M), net
    assert re.search(r"^\.subckt ota VDD VSS INP INN OUT", net, re.M | re.I), net
    cell_sym = (Path(v.dir) / "ota.sym").read_text()                          # same geometry as the shipped one
    assert re.findall(r"^B 5 .*$", cell_sym, re.M) == re.findall(r"^B 5 .*$", (tmp_path / "job" / "ota.sym")
                                                                  .read_text(), re.M)
    fin = s.finalize(v.idx)
    assert fin.idx == v.idx and (tmp_path / "job" / "final" / "ota.sym").exists()
    # the generic block stays accepted
    g = s.from_sch(_draft_from_hints(s, tmp_path / "job" / "drafts" / "draft1.sch", generic=True), "draft1", None,
                   source="llm")
    assert g.deliverable, g.checks
    # a wrong pin (two nets swapped on the named symbol) is caught and blamed
    bad = tmp_path / "job" / "drafts" / "draft2.sch"
    txt = (tmp_path / "job" / "drafts" / "draft0.sch").read_text()
    bad.write_text(txt.replace("lab=in}", "lab=TMP}").replace("lab=ref}", "lab=in}").replace("lab=TMP}", "lab=ref}"))
    b = s.from_sch(bad, "draft2", None, source="llm")
    assert not b.deliverable and not b.checks["named_ok"]


@needs_xschem
def test_engine_versions_unchanged_by_shipping(tmp_path):
    """The engine's drawing does not depend on the shipped symbols: the same version sha with and without them."""
    from n2s.studio.session import Session

    s1 = Session(DECK, tmp_path / "a", "dut", render=False)
    v1 = s1.from_plan({}, "rules")
    s2 = Session(DECK, tmp_path / "b", "dut", render=False)
    for f in (tmp_path / "b").glob("*.sym"):
        f.unlink()
    v2 = s2.from_plan({}, "rules")
    assert v1.deliverable and v1.sha == v2.sha


# ============================================================================================ review fixes
DECK2 = DECK.replace("X2 vdd fb ref dec cmpb vlow=0", "X2 vdd fb ref dec cmpb vlow=0\nX3 vdd vss ref dec dec ota")


@needs_xschem
@pytest.mark.parametrize("orient", [{"X3": (1, 0)}, {"X3": (2, 0)}, {"X1": (3, 1), "X3": (2, 1)},
                                    {"X1": (1, 0), "X3": (1, 0), "X2": (2, 0)}])
def test_role_block_instances_in_any_orientation(tmp_path, orient):
    """Review finding: block_house took a role-block instance's rotation into the block, so two instances of one
    drawn cell in different rotations raised GeometryMismatch (rot1) or got the first one's pin geometry and split
    nets (rot2). The role geometry is now a solve_placement candidate: orientation recovered, one cell symbol."""
    from n2s.studio.session import Session

    s = Session(DECK2, tmp_path / "job", "dut", render=False)
    v = s.from_sch(_draft_from_hints(s, tmp_path / "job" / "drafts" / "d.sch", orient=orient), "d", None,
                   source="llm")
    assert v.deliverable, v.checks
    top = Path(v.sch).read_text()
    for name, (rot, flip) in orient.items():
        assert re.search(r"^C \{\S+\.sym\} \S+ \S+ %d %d \{name=%s " % (rot, flip, name), top, re.M), (name, top)
    cell_sym = (Path(v.dir) / "ota.sym").read_text()                          # unrotated role geometry
    assert re.findall(r"^B 5 .*$", cell_sym, re.M) == re.findall(r"^B 5 .*$", (tmp_path / "job" / "ota.sym")
                                                                  .read_text(), re.M)


@needs_xschem
def test_mixed_block_symbols_name_the_instances(tmp_path):
    from n2s.studio.session import Session

    s = Session(DECK2, tmp_path / "job", "dut", render=False)
    v = s.from_sch(_draft_from_hints(s, tmp_path / "job" / "drafts" / "m.sch", orient={"X3": (0, 0, "generic")}),
                   "m", None, source="llm")
    assert not v.deliverable
    err = v.checks["error"]
    assert "GeometryMismatch: ota: instances X1 (ota.sym" in err and "X3 (n2s_sub5.sym" in err
    assert "must use the same symbol" in err


def test_role_candidate_recovers_the_rotation():
    from n2s.drawing import DDevice, DPin

    b = XH.role_blocks(_circuit())
    X.use_role_blocks(b)
    try:
        h = b["ota"]
        roles = X._port_roles([p for p, _x, _y in h.pins])
        pins = {}
        for r, (_p, x, y) in zip(roles, h.pins):
            qx, qy = X.xs_xf((x, y), 1, 1)
            pins[r] = DPin(r, 500 + qx, 300 + qy, "")
        dev = DDevice("X9", "subckt", pins=pins, model="ota", symbol="ota.sym")
        pl = X.solve_placement(dev)
        assert (pl.rot, pl.flip, pl.x, pl.y) == (1, 1, 500.0, 300.0)
        assert X.house_symbol(pl.sym).w == h.w and X.house_symbol(pl.sym).h == h.h
        unrot = DDevice("X8", "subckt", pins={r: DPin(r, x, y, "") for r, (_p, x, y) in zip(roles, h.pins)},
                        model="ota", symbol="ota.sym", bbox=(0.0, 0.0, h.w, h.h))
        assert X.solve_placement(unrot).sym == pl.sym                        # one block in every orientation
        assert X.house_symbol(pl.sym).pins == X.block_house(unrot, register=False).pins   # = the unrotated block
        eng = DDevice("X7", "subckt", pins=dict(pins), model="ota", symbol="blk_ota_x")   # engine drawing: unchanged
        assert X.solve_placement(eng).sym == X.block_house(eng).file
    finally:
        X.use_role_blocks(None)


def test_no_role_block_for_case_duplicate_ports():
    """Review finding: ports differing only in case (`A a B`, respelled into duplicates) or repeated gave a block
    with two pins of one name; such definitions get no role block (drafts use n2s_sub<n>.sym)."""
    for hdr in ("A a B", "a a b", "p_minus p_minus s"):
        c = load_design(f".subckt cc {hdr}\nR1 a b 1k\n.ends cc\nX1 n1 n2 n3 cc\nR9 n1 0 1k\n.end\n", "t",
                        flatten=False)
        assert XH.role_blocks(c) == {}, hdr


def test_block_note_says_one_symbol_per_definition():
    from n2s.baselines.llm_direct7 import BLOCK_NOTE

    assert "same\n    symbol (all <definition>.sym or all n2s_sub<n>.sym" in BLOCK_NOTE


# ---- parameter defaults of drawn cells
PDECK = """\
.subckt xf p1 p2 s1 s2 params: k=1 lp=2n w={2*lp}
LP p1 p2 {lp}
LS s1 s2 {w}
K1 lp ls {k}
.ends xf
X1 a vss b vss xf k=0.8 lp=3n
X2 b vss c vss xf
R1 a vss 1k
R2 c vss 1k
.end
"""


def test_subckt_defaults_are_parsed():
    from n2s.netlist import subckt_defaults

    c = parse_netlist(PDECK, "t")
    assert c.subckts["xf"].params == {"k": "1", "lp": "2n", "w": "{2*lp}"}
    assert subckt_defaults(["gain=1e6", "vocm=0"]) == {"gain": "1e6", "vocm": "0"}     # as xschem writes them
    assert subckt_defaults(["PARAMS:", "A=1"]) == {"a": "1"}
    assert XH.cell_template({"k": "1", "w": "{2*lp}"}) == "name=X1 k=1 w=\\{2*lp\\}"


@needs_xschem
def test_drawn_cells_carry_their_parameter_defaults(tmp_path):
    """Review finding: the cell symbols had template name=X1 only, so xschem wrote `.subckt xf p1 p2 s1 s2` without
    the defaults and an instance that passes no k left {k} undefined; the gate did not compare defaults."""
    from n2s import verify as V
    from n2s.studio.session import Session

    s = Session(PDECK, tmp_path / "job", "t", render=False)
    v = s.from_plan({}, "rules")
    assert v.deliverable, v.checks
    net = X.netlist_xschem(v.sch, extra_dirs=[v.dir])
    assert re.search(r"^\.subckt xf p1 p2 s1 s2 +k=1 lp=2n w=\{2\*lp\}$", net, re.M), net
    assert re.search(r"^X2 \S+ vss \S+ vss xf$", net, re.M)                  # instances: their own parameters only
    drawn = X.xschem_circuit(v.sch, extra_dirs=[v.dir])
    assert drawn.subckts["xf"].params == {"k": "1", "lp": "2n", "w": "{2*lp}"}
    sym = Path(v.dir) / "xf.sym"                                                 # the old writer's cell symbol
    sym.write_text(re.sub(r'template="[^\n]*"', 'template="name=X1"', sym.read_text()))
    msgs = [str(x) for x in V.compare_named(s.circuit, X.xschem_circuit(v.sch, extra_dirs=[v.dir])).diffs]
    assert "[xf] .subckt xf: parameter k=1 is missing in the drawing" in msgs and len(msgs) == 3


# ============================================================================================ merge review (r7-llm)
FLAT = """\
* flat deck staged by another thread
R1 a b 1k
R2 b 0 2k
C1 b 0 1p
.end
"""


def test_role_blocks_are_per_thread():
    """Merge review finding 1: the role geometry registry was one process-wide dict, replaced by every stage. It is
    per context now: a set in another thread does not reach this one, and using_role_blocks restores on exit."""
    import threading

    b = XH.role_blocks(_circuit())
    assert X._ROLE_GEOM.get() == {}
    with X.using_role_blocks(b):
        assert set(X._ROLE_GEOM.get()) == {"ota", "cmpb"}
        seen = {}

        def other():
            seen["before"] = dict(X._ROLE_GEOM.get())       # a new thread starts without this thread's blocks
            X.use_role_blocks(None)                         # another session's stage (no role blocks)
            seen["after"] = dict(X._ROLE_GEOM.get())

        th = threading.Thread(target=other)
        th.start()
        th.join()
        assert seen == {"before": {}, "after": {}}
        assert set(X._ROLE_GEOM.get()) == {"ota", "cmpb"}   # untouched here
    assert X._ROLE_GEOM.get() == {}


@needs_xschem
def test_role_block_draft_staged_while_another_thread_stages(tmp_path, monkeypatch):
    """Merge review finding 1 (run_studio / run_direct --jobs 2): while this thread's stage drew its cells with the
    engine, another pair staged in another thread replaced the role geometry, so a correct draft whose instances of
    one cell are drawn in different rotations failed with GeometryMismatch (and a single rotated instance gave its
    rotated geometry to the cell symbol). Deterministic: the other thread stages a flat deck inside write_design."""
    import threading

    import n2s.engine7 as E
    from n2s.studio.session import Session

    real = E.realize_plan
    me = threading.current_thread()
    others = []

    def realize_with_another_stage(*a, **k):
        if threading.current_thread() is me and not others:      # once, from this thread's write_design
            def other():
                s2 = Session(FLAT, tmp_path / "flat", "flat", render=False)
                others.append(s2.from_plan({}, "rules").deliverable)

            th = threading.Thread(target=other)
            th.start()
            th.join()
        return real(*a, **k)

    s = Session(DECK2, tmp_path / "job", "dut", render=False)
    draft = _draft_from_hints(s, tmp_path / "job" / "drafts" / "d.sch", orient={"X3": (2, 0)})
    monkeypatch.setattr(E, "realize_plan", realize_with_another_stage)
    v = s.from_sch(draft, "d", None, source="llm")
    assert others and all(others)                           # the other pair really staged meanwhile
    assert v.deliverable, v.checks
    assert re.search(r"^C \{\S+\.sym\} \S+ \S+ 2 0 \{name=X3 ", Path(v.sch).read_text(), re.M)
    cell_sym = (Path(v.dir) / "ota.sym").read_text()                          # the shipped (unrotated) role block
    assert re.findall(r"^B 5 .*$", cell_sym, re.M) == re.findall(r"^B 5 .*$", (tmp_path / "job" / "ota.sym")
                                                                  .read_text(), re.M)
