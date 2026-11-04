"""I2 (round 3, design stage) -- the parts of the binding contract added after the design review
(refine-logs/round3/I2_design.md). Companion of test_I2_port_binding.py.

Tests marked GUARD pass on the round-2 code and must keep passing (accept-side: semantics-preserving edits must stay
verified). All other tests assert the final contract and FAIL on the round-2 code.

  A. device identity is a total bijection (unknown / erased / duplicated instance labels)            review MF1
  B. names round-trip through the file: bus bits, markup-like names, route-key characters            review MF2
  C. one strict alias rule: an unlabeled ground glyph is node 0, nothing else                        review MF3/MF4
  D. the verdict is computed from what is visible; hidden metadata may not contradict it             review MF5
  E. identical-connectivity device swaps are decided jointly with the parameters (needs I1)         review MF6
  F. the reference circuit is right before it is used as the anchor (parser, flatten; with I7)      review MF7
  G. accept side: geometric edits, reference-side relabelings, notes, markup                        review MF8
  H. API: interface-bound `equivalent`, `topo_equivalent`, split result columns                     review MF8
  I. required names come from the declared interface and declared/rail-like nets                   review SF1/SF4/SF8

Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I2/final && PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q -p no:cacheprovider -rA test_I2_contract_r3.py
"""
from __future__ import annotations

import copy
import html
import re
from html.parser import HTMLParser
from xml.etree.ElementTree import tostring

import pytest

try:  # files are untrusted input
    import defusedxml.ElementTree as ET
except ImportError:  # pragma: no cover
    import xml.etree.ElementTree as ET

from n2s.drawio import read_drawio, to_drawio
from n2s.graph import equivalent
from n2s.netlist import Circuit, Device, parse_netlist
from n2s.pipeline import evaluate, generate

# ------------------------------------------------------------------------------------------------- circuits
OTA = """* 5T OTA
M1 n1 vinp ntail 0 nmos
M2 vout vinn ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 vout n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
.end"""

# AnalogGenie style: the reference node is VSS and there is no node 0 (all 197 AG-dev/AG-test circuits)
OTA_VSS = OTA.replace(" 0 nmos", " VSS nmos").replace("vbias 0 ", "vbias VSS ")

ONLY_VEE = """* split rail without a node 0
Q1 c1 vinp e vee npn
Q2 vout vinn e vee npn
R1 vcc c1 10k
R2 vcc vout 10k
RE e vee 5k
.end"""

BUS = """* bus-bit names (Cadence notation; 5 ALIGN raw files use it)
M1 out<0> in<0> 0 0 nmos
M2 out<1> in<1> 0 0 nmos
R1 vdd out<0> 1k
R2 vdd out<1> 1k
.end"""

PAR = """* two identically connected devices that differ only in size
M1 vout vin 0 0 nch W={w1} L=1u
M2 vout vin 0 0 nch W={w2} L=1u
R1 vdd vout 10k
.end"""

HIER = """* declared interface whose names carry no in/out keyword
.subckt amp a b y vdd vss
M1 n1 a nt vss nmos
M2 y b nt vss nmos
M3 n1 n1 vdd vdd pmos
M4 y n1 vdd vdd pmos
M5 nt nb vss vss nmos
M6 nb nb vss vss nmos
I1 vdd nb 10u
.ends amp
"""

RING = """* starved ring oscillator (after ALIGN ring_oscillator): rail-like declared ports vccx / vssx
.subckt ro_stage vi vo vssx vccx vctl
mp0 vo vi vctl vccx p
mn0 vo vi vssx vssx n
.ends ro_stage
.subckt ring vctl vo vccx vssx
xi0 vo n1 vssx vccx vctl ro_stage
xi1 n1 n2 vssx vccx vctl ro_stage
xi2 n2 vo vssx vccx vctl ro_stage
.ends ring
"""


# ------------------------------------------------------------------------------------------------- helpers
def verified(ev):
    """The contract flag; falls back to the round-2 flag so that GUARD tests run on both versions."""
    return ev["verified"] if "verified" in ev else ev["exact_strict"]


def drawing(text, name="c", **kw):
    c = parse_netlist(text, name)
    sch, st, pl = generate(c, time_limit=5.0, seed=0, **kw)
    return c, sch, to_drawio(sch)


def ev_file(c, text):
    return evaluate(c, read_drawio(text, name=c.name), via_drawio=False)


class _Txt(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []

    def handle_data(self, d):
        self.out.append(d)


class Cell:
    """One electrical cell as a draw.io user edits it: a bare mxCell (round-2 writer) or an <object>/<UserObject>
    wrapper with an inner mxCell (I7's writer). `text` is what the user sees; setting it is a visible edit."""

    def __init__(self, holder, cell):
        self.holder, self.cell = holder, cell

    @property
    def style(self):
        return self.cell.get("style") or ""

    @property
    def raw(self):
        return (self.holder.get("label") if self.holder is not self.cell else self.cell.get("value")) or ""

    @property
    def text(self):
        v = self.raw
        if self.holder is not self.cell and self.holder.get("placeholders") == "1":
            v = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: self.holder.get(m.group(1), ""), v)
        if "html=1" in self.style:
            p = _Txt()
            p.feed(re.sub(r"(?i)<br\s*/?>", "\n", v))
            p.close()
            v = "".join(p.out)
        return v

    def set_text(self, t, html=False):
        st = self.style
        if html and "html=1" not in st:                 # what draw.io does when a user formats the label
            st = st.replace("html=0;", "") + "html=1;"
            self.cell.set("style", st)
        if self.holder is not self.cell:
            self.holder.set("label", t)
        else:
            self.cell.set("value", t)


def cells_of(root, role):
    out, inner = [], set()
    for el in root.iter():
        if el.tag in ("object", "UserObject"):
            c = el.find("mxCell")
            if c is not None and (el.get("n2s_role") == role or f"n2s={role};" in (c.get("style") or "")):
                out.append(Cell(el, c))
            if c is not None:
                inner.add(id(c))
    for el in root.iter("mxCell"):
        if id(el) not in inner and f"n2s={role};" in (el.get("style") or ""):
            out.append(Cell(el, el))
    return out


def shown_texts(root, role):
    return [c.text for c in cells_of(root, role)]


def edit(text, fn):
    root = ET.fromstring(text)
    n = fn(root)
    assert n, "fixture: the edit touched no cell"
    return tostring(root, encoding="unicode")


def set_values(mapping, roles=("port", "netlabel", "vdd", "gnd", "device")):
    """Exchange visible texts; a device text is matched on its first line (the instance name)."""
    def f(root):
        n = 0
        for r in roles:
            for c in cells_of(root, r):
                t = c.text
                first, _, rest = t.partition("\n")
                if first.strip() in mapping:
                    c.set_text(mapping[first.strip()] + (("\n" + rest) if rest else ""))
                    n += 1
        return n
    return f


def set_device_identities(mapping):
    """Rename the visible identity and its serialized cross-check together."""
    visible = set_values(mapping, roles=("device",))
    def f(root):
        n = visible(root)
        for c in cells_of(root, "device"):
            stored = c.holder.get("n2s_name")
            if stored in mapping:
                c.holder.set("n2s_name", mapping[stored])
        return n
    return f


def geometry_parents(root):
    """Actual parent cells, including ids carried by object wrappers."""
    idx = {c.get("id"): c for c in root.iter("mxCell") if c.get("id")}
    for obj in root.iter():
        if obj.tag in ("object", "UserObject") and obj.get("id") and obj.find("mxCell") is not None:
            idx[obj.get("id")] = obj.find("mxCell")
    return idx


def erase_texts(*roles):
    def f(root):
        cs = [c for r in roles for c in cells_of(root, r)]
        for c in cs:
            c.set_text("")
        return len(cs)
    return f


def with_hidden_wire_nets(text, sch):
    """Make sure every wire carries the hidden n2snet attribute of the round-2 writer (the new writer may drop it)."""
    def f(root):
        n = 0
        for c in root.iter("mxCell"):
            m = re.fullmatch(r"w(\d+)", c.get("id") or "")
            if m and "n2snet=" not in (c.get("style") or ""):
                c.set("style", (c.get("style") or "") + f"n2snet={sch.wires[int(m.group(1))].net};")
            n += bool(m)
        return n
    return edit(text, f)


def translate(dx, dy):
    def f(root):
        idx = geometry_parents(root)
        n = 0
        for c in root.iter("mxCell"):
            g = c.find("mxGeometry")
            parent = idx.get(c.get("parent"))
            if g is None or (parent is not None and parent.find("mxGeometry") is not None):
                continue  # children inherit the parent's translation
            if g.get("x") is not None or g.get("y") is not None:
                g.set("x", str(float(g.get("x", 0)) + dx))
                g.set("y", str(float(g.get("y", 0)) + dy))
                n += 1
            for p in g.iter("mxPoint"):
                if p.get("as") != "offset":
                    p.set("x", str(float(p.get("x", 0)) + dx))
                    p.set("y", str(float(p.get("y", 0)) + dy))
        return n
    return f


def mirror(root):
    idx = geometry_parents(root)
    xs = [float(g.get("x")) + float(g.get("width", 0)) for g in root.iter("mxGeometry") if g.get("x") is not None]
    xs += [float(p.get("x", 0)) for p in root.iter("mxPoint") if p.get("as") != "offset"]
    W = max(xs) + 100.0
    n = 0
    text_ids = {cid for cid, c in idx.items() if "n2s=netlabel" in (c.get("style") or "")}
    for c in root.iter("mxCell"):                  # edges attached to text cells: mirror the attachment fraction
        if c.get("edge") == "1":
            st = c.get("style") or ""
            if c.get("source") in text_ids:
                st = re.sub(r"exitX=([\d.]+)", lambda m: f"exitX={1 - float(m.group(1)):g}", st)
            if c.get("target") in text_ids:
                st = re.sub(r"entryX=([\d.]+)", lambda m: f"entryX={1 - float(m.group(1)):g}", st)
            c.set("style", st)
    for c in root.iter("mxCell"):
        g = c.find("mxGeometry")
        if g is None:
            continue
        st = c.get("style") or ""
        parent = idx.get(c.get("parent"))
        pg = parent.find("mxGeometry") if parent is not None else None
        frame_width = float(pg.get("width", 0)) if pg is not None else W
        if c.get("vertex") == "1" and g.get("x") is not None:
            g.set("x", str(frame_width - float(g.get("x")) - float(g.get("width", 0))))
            if "n2s=netlabel" in st:
                st = re.sub(r"points=\[\[([\d.]+),", lambda m: f"points=[[{1 - float(m.group(1)):g},", st)
            elif "n2s=dot" not in st:
                st = st.replace("flipH=1;", "") if "flipH=1;" in st else st + "flipH=1;"
            c.set("style", st)
            n += 1
        for p in g.iter("mxPoint"):
            if p.get("as") != "offset":
                p.set("x", str(frame_width - float(p.get("x", 0))))
    return n


def ref_variant(c, fn_dev=None, ren=None):
    devs = []
    for d in c.devices:
        pins = {r: (ren or {}).get(n, n) for r, n in d.pins.items()}
        if fn_dev:
            pins = fn_dev(d, pins)
        devs.append(Device(d.name, d.kind, pins, d.model, dict(d.params)))
    return Circuit(name=c.name, devices=devs, ports=list(c.ports or []))


# ================================================================================ A. device identity (MF1)
def test_unknown_device_label_is_not_verified():
    c, sch, txt = drawing(OTA, "ota")
    ev = ev_file(c, edit(txt, set_values({"M3": "M9"}, roles=("device",))))
    assert verified(ev) is False, "a drawing that names M9 (no such device) and omits M3 verifies"
    assert ev.get("devices_bound") is False


def test_erased_device_label_is_not_verified():
    c, sch, txt = drawing(OTA, "ota")
    ev = ev_file(c, edit(txt, set_values({"M4": ""}, roles=("device",))))
    assert verified(ev) is False, "a drawing whose M4 carries no instance name verifies"
    assert ev.get("devices_bound") is False


def test_duplicated_device_label_is_not_verified():
    """Rejected on round 2 only by accident (graph nodes are keyed by name); the contract must say why."""
    c, sch, txt = drawing(OTA, "ota")
    ev = ev_file(c, edit(txt, set_values({"M2": "M1"}, roles=("device",))))
    assert verified(ev) is False
    assert ev.get("devices_bound") is False


# ================================================================================ B. names round-trip (MF2)
def test_bus_bit_names_round_trip():
    c, sch, txt = drawing(BUS, "bus")
    back = sorted({i.label for i in read_drawio(txt).insts.values() if i.role in ("port", "netlabel")})
    assert back == ["in<0>", "in<1>", "out<0>", "out<1>"], back
    assert verified(ev_file(c, txt))


@pytest.mark.parametrize("name", ["x<b>", "d[3]", "k#2", "q@1", "s!1", "a/b", "Mixed_Case"])
def test_label_names_round_trip(name):
    """The name a user sees in draw.io, the name the reader returns and any hidden copy must all be the name.
    Round 2: 'x<b>' is shown as 'x' (html=1 label) and read back as 'x'; route keys cut '#', '@', '!' (route.base_net)."""
    net = f"""M1 out vin 0 0 nmos
R1 vdd out 1k
M2 {name} out 0 0 nmos
R2 vdd {name} 1k
M3 q2 {name} 0 0 nmos
R3 vdd q2 1k
.end"""
    c, sch, txt = drawing(net, "names", label_nets=(name,))
    root = ET.fromstring(txt)
    labs = shown_texts(root, "netlabel")
    assert labs and all(v == name for v in labs), f"visible label texts {labs} != {name!r}"
    rd = read_drawio(txt)
    assert {i.label for i in rd.insts.values() if i.role == "netlabel"} == {name}
    hidden = {w.net for w in rd.wires if w.net}
    assert hidden <= set(c.nets()), f"hidden wire nets {sorted(hidden - set(c.nets()))} are not netlist names"
    assert verified(ev_file(c, txt))


# ================================================================================ C. one strict alias rule (MF3, MF4)
def test_GUARD_node0_as_unlabeled_ground_verifies():
    c, sch, txt = drawing(OTA, "ota")
    assert verified(ev_file(c, txt))


def test_non_canonical_ground_is_drawn_by_name():
    """AnalogGenie: VSS is the reference and there is no node 0. A text-less ground glyph means node 0 in LTspice,
    KiCad and xschem, so VSS must be shown by name."""
    c, sch, txt = drawing(OTA_VSS, "ag_like")
    gl = [t.strip().lower() for t in shown_texts(ET.fromstring(txt), "gnd")]
    assert gl and all(v == "vss" for v in gl), f"ground glyph texts {gl}"
    assert verified(ev_file(c, txt))


def test_vss_as_unlabeled_ground_is_rejected():
    c, sch, txt = drawing(OTA_VSS, "ag_like")
    bad = edit(txt, erase_texts("gnd"))
    assert verified(ev_file(c, bad)) is False, "a text-less ground glyph (node 0) verifies as VSS"


def test_vee_without_its_name_is_rejected():
    """Round 2 draws the only negative rail as a text-less ground glyph (node 0). With its name removed from whatever
    glyph carries it (ground glyph on round 2, labelled negative-supply glyph after the fix) it must not verify."""
    c, sch, txt = drawing(ONLY_VEE, "vee")
    bad = edit(txt, erase_texts("gnd", "vneg"))
    assert verified(ev_file(c, bad)) is False, "a negative supply drawn without its name verifies"


# ================================================================================ D. visible only (MF5)
def test_hidden_wire_nets_may_not_contradict_visible_names():
    c, sch, txt = drawing(OTA, "ota")
    txt = with_hidden_wire_nets(txt, sch)
    ev = ev_file(c, edit(txt, set_values({"vinp": "vinn", "vinn": "vinp"})))
    assert verified(ev) is False
    assert ev.get("hidden_mismatch", 0) >= 1, "stale hidden n2snet values after a visible edit are not reported"


def test_scrambled_hidden_wire_nets_make_the_file_unverified():
    c, sch, txt = drawing(OTA, "ota")
    txt = with_hidden_wire_nets(txt, sch)
    bad = edit(txt, lambda r: sum(1 for x in r.iter("mxCell") if "n2snet=vinp;" in (x.get("style") or "")
                                  and x.set("style", x.get("style").replace("n2snet=vinp;", "n2snet=vbias;")) is None))
    assert verified(ev_file(c, bad)) is False, "hidden metadata contradicting the picture is not an error"


# ================================================================================ E. joint correspondence with I1 (MF6)
def test_GUARD_swap_of_identical_devices_is_accepted():
    c, sch, txt = drawing(PAR.format(w1="1u", w2="1u"), "par")
    stale = ev_file(c, edit(txt, set_values({"M1": "M2", "M2": "M1"}, roles=("device",))))
    assert not verified(stale) and stale["hidden_mismatch"] == 2
    assert verified(ev_file(c, edit(txt, set_device_identities({"M1": "M2", "M2": "M1"}))))


def test_swap_of_identically_connected_devices_with_different_sizes_is_rejected():
    """Needs I1 (sizes in the drawing and in the correspondence). M1 (W=1u) and M2 (W=4u) share all nets; exchanging
    their labels moves the sizes."""
    c, sch, txt = drawing(PAR.format(w1="1u", w2="4u"), "par")
    assert verified(ev_file(c, edit(txt, set_device_identities({"M1": "M2", "M2": "M1"})))) is False


# ================================================================================ F. the reference is right (MF7, with I7)
def test_flatten_keeps_an_undeclared_local_rail_name_local():
    from n2s.datasets import load_spice_top
    loc = """.subckt blk vin vout vss
M1 vdd vin vss vss nmos
R1 vdd vout 1k
.ends blk
.subckt top vdd vin vout vss
X1 vin vout vss blk
R2 vdd vout 10k
.ends top
"""
    c = load_spice_top(loc, "top")
    m1 = next(d for d in c.devices if d.name.lower().endswith("m1"))
    assert m1.pins["d"] != "vdd", "a subckt-local net named vdd is merged with the top-level supply"


def test_ngspice_ground_alias_gnd_is_node_0():
    c = parse_netlist("M1 out in 0 0 nmos\nR1 vdd out 1k\nC1 out gnd 1p\n.end", "g")
    assert "gnd" not in {n.lower() for n in c.nets()}, f"'gnd' and '0' are two nets: {sorted(c.nets())}"


def test_bjt_substrate_node_is_kept():
    c = parse_netlist(".model qp pnp\nQ1 c b e sub qp\nR1 c 0 1k\nR2 sub 0 1k\n.end", "q")
    q = c.devices[0]
    assert q.kind == "pnp" and "sub" in q.pins.values(), (q.kind, q.model, q.pins)


# ================================================================================ G. accept side (MF8)
def test_GUARD_translated_drawing_verifies():
    c, sch, txt = drawing(OTA, "ota")
    assert verified(ev_file(c, edit(txt, translate(37, 23))))


def test_GUARD_mirrored_drawing_verifies():
    c, sch, txt = drawing(OTA, "ota", label_nets=("n1", "ntail"))
    assert verified(ev_file(c, edit(txt, mirror)))


def test_GUARD_markup_around_names_verifies():
    c, sch, txt = drawing(OTA, "ota")

    def wrap(root):                                  # a user makes every name bold in draw.io
        n = 0
        for r in ("port", "vdd", "device"):
            for x in cells_of(root, r):
                t = x.text
                if t.strip():
                    x.set_text("<b>" + html.escape(t).replace("\n", "<br>") + "</b>", html=True)
                    n += 1
        return n
    assert verified(ev_file(c, edit(txt, wrap)))


def test_GUARD_free_note_is_not_a_net_name():
    c, sch, txt = drawing(OTA, "ota")

    def note(root):
        parent = root.find(".//root")
        parent.append(ET.fromstring('<mxCell id="user_note" value="vinp: + input" style="text;html=1;" vertex="1" '
                                     'parent="1"><mxGeometry x="-900" y="-900" width="120" height="20" as="geometry"/></mxCell>'))
        return 1
    assert verified(ev_file(c, edit(txt, note)))


def test_GUARD_reference_side_relabelings_verify():
    c, sch, txt = drawing(OTA, "ota")
    sch_r = read_drawio(txt, name=c.name)

    def ds(d, p):
        if d.kind in ("nmos", "pmos"):
            p = dict(p, d=p["s"], s=p["d"])
        return p
    for ref in (ref_variant(c, ds),                                     # MOS drain/source exchanged
                Circuit(name=c.name, devices=list(reversed(c.devices))),  # device order
                ref_variant(c, ren={"n1": "zz_int1", "ntail": "zz_int2"}),  # internal nets that are not shown
                ref_variant(c, ren={n: n.upper() for n in c.nets()})):    # SPICE names are case-insensitive
        assert verified(evaluate(ref, copy.deepcopy(sch_r), via_drawio=False)), [d.pins for d in ref.devices][:2]


# ================================================================================ H. API (MF8)
def test_GUARD_equivalent_ignores_internal_net_names():
    a = parse_netlist(OTA, "a")
    b = parse_netlist(OTA.replace("n1", "zz1").replace("ntail", "zz2"), "b")
    assert equivalent(a, b, "strict")


def test_topo_equivalent_keeps_the_round2_semantics():
    from n2s.graph import topo_equivalent
    a = parse_netlist(OTA, "a")
    b = parse_netlist(OTA.replace("M1 n1 vinp", "M1 n1 vinn").replace("M2 vout vinn", "M2 vout vinp"), "b")
    assert topo_equivalent(a, b, "strict") and not equivalent(a, b, "strict")


def test_evaluate_reports_both_contracts_in_new_columns():
    c, sch, txt = drawing(OTA, "ota")
    ev = ev_file(c, txt)
    for k in ("exact_topo", "exact_topo_nobulk", "exact_bound", "interface_complete", "verified",
              "ports_bound", "rails_bound", "devices_bound", "hidden_mismatch", "verify_undecided"):
        assert k in ev, k
    assert "exact_strict" not in ev, "the round-2 column name must not carry a new meaning"


def test_ports_bound_counts_correct_bindings_only():
    c, sch, txt = drawing(OTA, "ota")
    ev = ev_file(c, edit(txt, set_values({"vinp": "vinn", "vinn": "vinp"})))
    assert ev["ports_bound"] == ev["ports_total"] - 2, (ev.get("ports_bound"), ev.get("ports_total"))
    assert not verified(ev)
    assert any(i["code"] == "AliasConflict" for i in ev["issue_details"])


def test_GUARD_ports_bound_counts_all_unambiguous_bindings():
    c, sch, txt = drawing(OTA, "ota")
    ev = ev_file(c, txt)
    assert verified(ev)
    assert ev["ports_bound"] == ev["ports_total"] == 4
    assert ev["ports_misbound"] == 0 and ev["ports_missing"] == ""


@pytest.mark.parametrize("operation", ["translate", "mirror"])
def test_GUARD_xml_transforms_preserve_absolute_pin_and_wire_geometry(operation):
    c, _, txt = drawing(OTA, "ota", label_nets=("n1", "ntail"))
    before = read_drawio(txt)
    fn = translate(37, 23) if operation == "translate" else mirror
    after = read_drawio(edit(txt, fn))
    first = next(i for i in before.insts.values() if i.sym.pins)
    role = next(iter(first.sym.pins))
    axis_sum = first.pin_xy(role)[0] + after.insts[first.id].pin_xy(role)[0]
    def expected(point):
        x, y = point
        return (x + 37, y + 23) if operation == "translate" else (axis_sum - x, y)
    for iid, inst in before.insts.items():
        for r in inst.sym.pins:
            assert after.insts[iid].pin_xy(r) == pytest.approx(expected(inst.pin_xy(r)))
    for old_wire, new_wire in zip(before.wires, after.wires):
        assert len(old_wire.pts) == len(new_wire.pts)
        for old_point, new_point in zip(old_wire.pts, new_wire.pts):
            assert new_point == pytest.approx(expected(old_point))


# ================================================================================ I. required names (should-fix)
def test_rail_like_declared_ports_are_required_rails():
    from n2s.datasets import load_spice_top
    c = load_spice_top(RING, "ring")
    sch, st, pl = generate(c, time_limit=5.0, seed=0)
    ev = evaluate(c, sch)
    from n2s.binding import verify_file
    verdict = verify_file(c, to_drawio(sch))
    assert {"vccx", "vssx"} <= set(verdict.rails["required"]), verdict.rails
    assert ev["rails_total"] == len(verdict.rails["required"])
    assert ev["rails_bound"] == ev["rails_total"]
    assert verified(ev), (ev.get("rails_missing"), ev.get("ports_missing"))


def test_baseline_annotation_uses_the_declared_interface():
    from n2s.baselines import annotate
    from n2s.datasets import load_spice_top
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    c = load_spice_top(HIER, "amp")
    st = recognize(c)
    pl = place(c, st, time_limit=5.0, seed=0)
    sch = realize(c, pl, st, port_nets=set())
    annotate.add_port_labels(sch, c, check=True)
    named = {(i.label or "").lower() for i in sch.insts.values() if i.role in ("netlabel", "port")}
    assert {"a", "b", "y"} <= named, sorted(named)
