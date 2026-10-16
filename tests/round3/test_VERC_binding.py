"""VER-C (WP-C) -- the name-bound binding contract, tested through its own API (binding.verify_file,
Binding.interface / equivalent_bound, required_names, railspec, names), independent of pipeline.evaluate (WP-K) and
of the round-3 generator (WP-G). The acceptance files (test_I2_*.py) reach the same functions through evaluate().

Drawings come from the current generator (pipeline.generate); every edit is a visible-text or hidden-attribute edit of
the serialized file, as a user would make it in diagrams.net.
Run: PYTHONPATH=src python -m pytest -q tests/round3/test_VERC_binding.py
"""
from __future__ import annotations

import base64
import copy
import random
import re
import zlib
from urllib.parse import quote
from xml.etree.ElementTree import tostring

import pytest

try:
    import defusedxml.ElementTree as ET
except ImportError:  # pragma: no cover
    import xml.etree.ElementTree as ET

from n2s import binding, names, railspec
from n2s.binding import Binding, VerifyPolicy, equivalent_bound, required_names, verify_file
from n2s.drawio import read_drawio, to_drawio
from n2s.netlist import Circuit, Device, Interface, PortDecl, RailDecl, parse_netlist
from n2s.pipeline import generate
from n2s.config import profile

OTA = """* 5T OTA
M1 n1 vinp ntail 0 nmos
M2 vout vinn ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 vout n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
.end"""
OTA_VSS = OTA.replace(" 0 nmos", " VSS nmos").replace("vbias 0 ", "vbias VSS ")
BULK_ONLY = """* bulk-only ground rail
M1 out inp tail VSS nmos4
M2 outb inn tail VSS nmos4
R1 VDD out 1k
R2 VDD outb 1k
I1 tail ib 1u
.end"""
TWO_LOW = """* two low rails
M1 out in 0 0 nmos
M2 out2 in2 0 0 nmos
R1 vdd out 1k
R2 vdd out2 1k
R3 x vee 1k
R4 x 0 1k
V1 vdd 0 1
V2 vee 0 -1
.end"""
ISLAND = """* two identical capacitors between two unnamed nets
V1 in 0 1
R1 in 0 1k
C1 a b 1p
C2 a b 1p
.end"""
TWO_DOMAINS = """* digital inverter on dvdd driving a source follower on avdd
M1 vo1 vin 0 0 nmos
M2 vo1 vin dvdd dvdd pmos
M3 avdd vo1 vout 0 nmos
R1 vout 0 10k
.end"""
SPLIT_RAIL = """* BJT pair between vcc and vee, output biased to ground
Q1 c1 vinp e 0 npn
Q2 vout vinn e 0 npn
R1 vcc c1 10k
R2 vcc vout 10k
RE e vee 5k
RL vout 0 100k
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
RING = """* starved ring oscillator: rail-like declared ports vccx / vssx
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

_CACHE = {}


def drawing(text, name="c", **kw):
    key = (text, name, tuple(sorted(kw.items())))
    if key not in _CACHE:
        c = parse_netlist(text, name)
        # This binding API suite deliberately exercises legacy bare-cell files;
        # the r3 object-file edit adapters are covered by test_VERC_port_binding_r3.
        sch, st, pl = generate(c, time_limit=5.0, seed=0, cfg=profile("r2"), **kw)
        _CACHE[key] = (c, to_drawio(sch, cfg=profile("r2")))
    c, txt = _CACHE[key]
    return copy.deepcopy(c), txt


def cells(root):
    out, inner = [], set()
    for el in root.iter():
        if el.tag in ("object", "UserObject"):
            c = el.find("mxCell")
            if c is not None:
                inner.add(id(c))
                m = re.search(r"n2s=([a-z_]+);", c.get("style") or "")
                out.append((el, c, el.get("n2s_role") or (m.group(1) if m else None)))
    for el in root.iter("mxCell"):
        if id(el) not in inner:
            m = re.search(r"n2s=([a-z_]+);", el.get("style") or "")
            out.append((el, el, m.group(1) if m else None))
    return out


def text_of(h, c):
    return ((h.get("label") if h is not c else c.get("value")) or "").split("<br>")[0].split("\n")[0].strip()


def set_text(h, c, t):
    if h is not c:
        h.set("label", t)
    else:
        c.set("value", t)


def edit(text, fn):
    root = ET.fromstring(text)
    n = fn(root)
    assert n, "fixture: the edit touched no cell"
    return tostring(root, encoding="unicode")


def swap_texts(mapping, roles=("port", "netlabel", "vdd", "gnd", "device")):
    def f(root):
        n = 0
        for h, c, r in cells(root):
            if r in roles and text_of(h, c) in mapping:
                set_text(h, c, mapping[text_of(h, c)])
                n += 1
        return n
    return f


def codes(v):
    return {i.code for i in v.issues}


def point_of(text, name):
    for i in read_drawio(text).insts.values():
        if (i.label or "").strip() == name and i.role in ("port", "netlabel"):
            return i.pin_xy("t")
    raise AssertionError(name)


def note(cid, val, xy, w=80, h=20):
    x, y = xy
    return (f'<mxCell id="{cid}" value="{val}" style="text;html=1;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y - h}" width="{w}" height="{h}" as="geometry"/></mxCell>')


@pytest.fixture
def force_three_terminal(monkeypatch):
    import n2s.realize as R
    orig = R.choose_symbol

    def cs(dev, *a, **k):
        sym, pm = orig(dev, *a, **k)
        if dev.kind in ("nmos", "pmos") and "b" in pm:
            sym, pm = R.LIB[f"{dev.kind}3"], {k2: v for k2, v in pm.items() if k2 != "b"}
        return sym, pm
    monkeypatch.setattr(R, "choose_symbol", cs)
    if hasattr(R, "three_terminal_ok"):
        monkeypatch.setattr(R, "three_terminal_ok", lambda *a, **k: True)
    _CACHE.clear()
    yield
    _CACHE.clear()


# ================================================================================================ names
def test_names_codec():
    assert names.canon(" Vinp ") == "vinp" and names.canon("Vinp", "spectre") == "Vinp"
    assert names.canon(None) == "" and names.canon("A", None) == "a"
    assert names.decode_label("<b>M1</b>", html=True) == "M1"
    assert names.decode_label("out<0>", html=True) == "out<0>"                 # not a tag: kept, as in a browser
    assert names.decode_label("a&amp;b&lt;c&gt;", html=True) == "a&b<c>"
    assert names.decode_label("M1<br>W=1u", html=True) == "M1\nW=1u"
    assert names.decode_label("x<b>", html=False) == "x<b>"                    # html=0 is verbatim
    assert names.decode_label("x&nbsp;y", html=True) == "x y"
    assert names.encode_label("x<b>") == ("x<b>", "html=0;")
    assert names.first_line("\n M3 \nW=2u") == "M3"
    assert names.is_name_token("k#2") and not names.is_name_token("W=2u") and not names.is_name_token("see note")
    assert names.route_key("vdd!") == ("vdd!", "net", 0)
    assert names.hier_join(("X1", "M1")) == "X1/M1" and names.hier_split("X1/M1") == ("X1", "M1")
    with pytest.raises(ValueError):
        names.hier_join(("X1", "a/b"))
    assert names.collisions(["A", "a", "b"]) == {"a": ["A", "a"]}
    assert names.collisions(["A", "a"], "spectre") == {}


# ================================================================================================ railspec
def test_railspec_classes_text_and_resolver():
    iface = Interface()
    assert railspec.rail_class("0", iface) == "node0"
    assert railspec.rail_class("vss", iface) == "ground" and railspec.rail_class("VEE", iface) == "negsupply"
    assert railspec.rail_class("avdd", iface) == "supply" and railspec.rail_class("vinp", iface) is None
    assert railspec.rail_text("0", iface) == ("gnd", "", None)
    assert railspec.rail_text("VSS", iface) == ("gnd", "VSS", None)
    assert railspec.rail_text("vee", iface) == ("vneg", "vee", None)
    assert railspec.rail_text("dvdd", iface) == ("vdd", "dvdd", None)
    with pytest.raises(ValueError):
        railspec.rail_text("vinp", iface)
    dec = Interface(ground_alias="VSS", supply_alias="VCC", aliases={"gnd": "0"},
                    rails={"vb": RailDecl("vb", "body", "R0")})
    assert railspec.rail_class("gnd", dec) == "node0"                        # parser alias
    assert railspec.rail_text("VSS", dec) == ("gnd", "", "ground = VSS")
    assert railspec.rail_text("VCC", dec) == ("vdd", "", "supply = VCC")
    assert railspec.rail_text("vb", dec) == ("body", "vb", None)
    # resolver = inverse of the writer
    assert railspec.resolve("gnd", "", iface) == "0"
    assert railspec.resolve("gnd", "", dec, {"ground": "VSS"}) == "VSS"
    assert railspec.resolve("gnd", "", dec) == "0"                           # no visible alias cell
    assert railspec.resolve("vdd", "", dec, {"supply": "vcc"}) == "VCC"
    assert railspec.resolve("vdd", "", iface).code == "TextlessSupplyGlyph"
    assert railspec.resolve("vneg", "", iface).code == "TextlessSupplyGlyph"
    assert railspec.resolve("vdd", " avdd ", iface) == "avdd"
    assert railspec.parse_alias_cell("ground = VSS") == ("ground", "VSS")
    assert railspec.parse_alias_cell("W=2u L=1u") is None
    assert railspec.xschem_rail("0", iface) == ("gnd.sym", "0") and railspec.ltspice_flag("vss", iface) == "vss"


# ================================================================================================ implied bulk
def test_one_shared_implied_bulk_rule():
    assert binding.implied_bulk("nmos", {"0": "low", "vdd": "high"}) == "0"
    assert binding.implied_bulk("nmos", {"0": "low", "vee": "low"}) is None
    assert binding.implied_bulk("pmos", {"0": "low"}) is None
    d = Device("M1", "nmos", {"d": "o", "g": "i", "s": "0", "b": "0"})
    assert binding.three_terminal_ok(d, {"0": "low"}) and not binding.three_terminal_ok(d, {"0": "low", "vee": "low"})


# ================================================================================================ the contract
def test_unedited_drawing_is_verified_with_a_unique_named_correspondence():
    c, txt = drawing(OTA)
    v = verify_file(c, txt)
    assert v.sound and v.complete and v.verified and not v.undecided, (v.stats, [i.code for i in v.errors()])
    assert v.orbit_size == 1 and v.orbit_capped is False
    named = {v.ename[k]: r for k, r in v.mapping.items() if v.ename.get(k)}
    assert named["vinp"] == "vinp" and named["vinn"] == "vinn" and named["vout"] == "vout"
    assert v.ports["total"] == v.ports["bound"] == 4 and v.ports["source"] == "inferred"
    assert v.stats["mode"] == "n2s" and v.stats["path"] == "fast"


def test_swapped_port_texts_are_unsound_and_counted_misbound():
    c, txt = drawing(OTA)
    v = verify_file(c, edit(txt, swap_texts({"vinp": "vinn", "vinn": "vinp"})))
    assert not v.sound and not v.verified and v.stats["cause"] == "no_correspondence"
    assert v.ports["bound"] == v.ports["total"] - 2 and sorted(v.ports["misbound"]) == ["vinn", "vinp"]
    assert v.complete                                    # still shown by name (binding is part of soundness)


@pytest.mark.parametrize("mapping", [{"M3": "M9"}, {"M4": ""}, {"M2": "M1"}, {"M3": "M5", "M5": "M3"}])
def test_device_identity_is_a_total_bijection(mapping):
    c, txt = drawing(OTA)
    v = verify_file(c, edit(txt, swap_texts(mapping, roles=("device",))))
    assert not v.verified
    if len(mapping) == 1:
        assert v.stats["devices_bound"] is False and v.stats["cause"] == "device_binding"
        assert codes(v) & {"DeviceUnknown", "DeviceUnnamed", "DeviceDuplicate", "DeviceMissing"}


def test_supply_domains_and_negative_rail_are_bound_by_name():
    c, txt = drawing(TWO_DOMAINS, "dom")
    assert verify_file(c, txt).verified
    bad = edit(txt, swap_texts({"avdd": "dvdd", "dvdd": "avdd"}, roles=("vdd", "netlabel", "port")))
    assert not verify_file(c, bad).sound


def test_three_terminal_mos_without_a_drawn_bulk_rail(force_three_terminal):
    c, txt = drawing(BULK_ONLY, "bo")
    v = verify_file(c, txt)
    assert not v.verified and "ImpliedBulkUnresolved" in codes(v) and v.stats["cause"] == "implied_bulk"
    # a hidden n2s_bulk never makes an undrawn rail visible
    hid = edit(txt, lambda root: sum(1 for h, cell, r in cells(root) if r == "device"
                                     and cell.set("style", (cell.get("style") or "") + "n2s_bulk=VSS;") is None))
    assert not verify_file(c, hid).verified
    # nobulk policy: the bulk is not compared, so an unresolved implied bulk is only a warning
    vn = verify_file(c, txt, VerifyPolicy(mode="nobulk"))
    assert "ImpliedBulkUnresolved" in codes(vn) and all(i.severity == "warning" for i in vn.issues
                                                         if i.code == "ImpliedBulkUnresolved")


def test_three_terminal_nmos_with_two_drawn_low_rails(force_three_terminal):
    c, txt = drawing(TWO_LOW, "tl")
    v = verify_file(c, txt)
    assert not v.verified and "ImpliedBulkUnresolved" in codes(v)


def test_hidden_device_name_disagreeing_with_the_visible_text():
    c, txt = drawing(OTA)

    def f(root):
        for h, cell, r in cells(root):
            if r == "device" and text_of(h, cell) == "M1":
                cell.set("style", (cell.get("style") or "") + "n2s_name=M2;")
                return 1
        return 0
    v = verify_file(c, edit(txt, f))
    assert not v.verified and "HiddenVisibleMismatch" in codes(v) and v.stats["cause"] == "hidden_mismatch"
    assert verify_file(c, edit(txt, f), VerifyPolicy(enforce_hidden="never")).verified


def test_legacy_hidden_wire_nets_are_reported_and_enforced_with_a_header():
    c, txt = drawing(OTA)
    scr = edit(txt, lambda r: sum(1 for x in r.iter("mxCell") if "n2snet=vinp;" in (x.get("style") or "")
                                  and x.set("style", x.get("style").replace("n2snet=vinp;", "n2snet=vbias;")) is None))
    legacy = verify_file(c, scr)
    assert legacy.verified and legacy.stats["hidden_mismatch"] >= 1 and "HiddenMismatchLegacy" in codes(legacy)
    assert not verify_file(c, scr, VerifyPolicy(enforce_hidden="always")).verified
    hdr = re.sub(r'<mxCell id="0"\s*/>', '<object id="0" n2s_version="3"><mxCell/></object>', scr, count=1)
    assert hdr != scr, "fixture: no root cell"
    v = verify_file(c, hdr)
    assert v.stats["header"] and not v.verified and "HiddenVisibleMismatch" in codes(v)
    r3 = hdr.replace("n2snet=", "n2s_net=")               # the round-3 key spelling on bare wire cells
    v = verify_file(c, r3)
    assert not v.verified and "HiddenVisibleMismatch" in codes(v)
    assert verify_file(c, re.sub(r'<mxCell id="0"\s*/>', '<object id="0" n2s_version="3"><mxCell/></object>',
                                 txt, count=1).replace("n2snet=", "n2s_net=")).verified


def test_untyped_text_is_never_an_anchor_and_never_connects():
    c, txt = drawing(OTA)
    pa, pb = point_of(txt, "vinp"), point_of(txt, "vout")
    bad = txt.replace("</root>", note("u1", "see note 1", pa) + note("u2", "see note 1", pb)
                      + note("u3", "W=2u L=180n", (-400, -400)) + "</root>")
    v = verify_file(c, bad)
    assert v.verified and "UntypedText" in codes(v) and v.stats["free_text"] == 3


def test_textless_supply_glyph_is_not_a_name():
    c, txt = drawing(OTA)
    bad = edit(txt, lambda root: sum(1 for h, cell, r in cells(root) if r == "vdd" and text_of(h, cell)
                                     and set_text(h, cell, "") is None))
    v = verify_file(c, bad)
    assert not v.verified and "TextlessSupplyGlyph" in codes(v)
    # the round-2 single-ground convention (comparison tables only) reads it as the unique supply
    assert verify_file(c, bad, VerifyPolicy(ground_glyph="single_ground")).sound


def test_textless_ground_is_node0_unless_a_declared_global_ground_is_shown():
    c, txt = drawing(OTA_VSS, "ag_like")
    erased = edit(txt, lambda root: sum(1 for h, cell, r in cells(root) if r == "gnd" and text_of(h, cell)
                                        and set_text(h, cell, "") is None) or 1)
    v = verify_file(c, erased)
    assert not v.sound and v.stats["cause"] == "ground_glyph_not_node0"
    legend = ('<mxCell id="n2s_alias_legend" value="ground = VSS" style="text;html=0;n2s=alias;" vertex="1" '
              'parent="1"><mxGeometry x="-2000" y="-2000" width="120" height="16" as="geometry"/></mxCell>')
    c2 = copy.deepcopy(c)
    c2.interface.ground_alias = "VSS"
    assert verify_file(c2, erased.replace("</root>", legend + "</root>")).sound
    assert not verify_file(c2, erased).sound                     # declared but not shown: node 0
    assert not verify_file(c, erased.replace("</root>", legend + "</root>")).sound   # shown but not declared


def test_orbit_of_an_anchor_preserving_automorphism():
    c, txt = drawing(ISLAND, "isl")
    v = verify_file(c, txt)
    assert v.verified and v.orbit_size == 2 and v.orbit_capped is False
    lo, hi = binding.orbit_metrics(v, lambda nm: len(nm))
    assert lo == hi


def test_undecided_is_never_verified():
    c, txt = drawing(OTA)
    v = verify_file(c, txt, VerifyPolicy(timeout_s=0.0, force_path="vf2"))
    assert v.undecided and not v.verified and not v.sound and v.stats["cause"] == "undecided"


def test_fast_path_and_anchored_vf2_agree_under_random_relabelings():
    c, txt = drawing(OTA)
    rng = random.Random(7)
    for k in range(10):
        ren = {n: f"q{rng.randrange(10**6)}" for n in ("n1", "ntail")}
        devs = [Device(d.name, d.kind, {r: ren.get(n, n) for r, n in d.pins.items()}, d.model, dict(d.params))
                for d in c.devices]
        rng.shuffle(devs)
        for d in devs:
            if d.kind in ("nmos", "pmos") and rng.random() < 0.5:
                d.pins["d"], d.pins["s"] = d.pins["s"], d.pins["d"]
        ref = Circuit(name=c.name, devices=devs, ports=list(c.ports or []))
        f = txt if k % 2 == 0 else edit(txt, swap_texts({"vinp": "vinn", "vinn": "vinp"}, roles=("port", "netlabel")))
        a = verify_file(ref, f, VerifyPolicy(force_path="fast"))
        b = verify_file(ref, f, VerifyPolicy(force_path="vf2"))
        assert (a.sound, a.mapping) == (b.sound, b.mapping), k
        assert a.sound is (k % 2 == 0), k


def test_markup_wrappers_and_compression_are_read_like_the_plain_file():
    c, txt = drawing(OTA)

    def bold(root):
        n = 0
        for h, cell, r in cells(root):
            if r in ("port", "vdd", "device") and text_of(h, cell):
                cell.set("style", (cell.get("style") or "").replace("html=0;", "") + "html=1;")
                set_text(h, cell, "<b>" + text_of(h, cell).replace("<", "&lt;") + "</b>")
                n += 1
        return n
    assert verify_file(c, edit(txt, bold)).verified

    def wrap(root):                                  # draw.io Edit Data: every cell becomes an <object> wrapper
        groot = root.find(".//root")
        n = 0
        for i, cell in enumerate(list(groot)):
            if cell.tag != "mxCell" or cell.get("id") in ("0", "1"):
                continue
            obj = ET.fromstring(f'<object id="{cell.get("id")}" label=""/>')
            obj.set("label", cell.get("value") or "")
            del cell.attrib["id"]
            cell.attrib.pop("value", None)
            groot.remove(cell)
            obj.append(cell)
            groot.insert(i, obj)
            n += 1
        return n
    assert verify_file(c, edit(txt, wrap)).verified
    root = ET.fromstring(txt)
    model = root.find(".//mxGraphModel")
    raw = quote(tostring(model, encoding="unicode"), safe="")
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    packed = base64.b64encode(co.compress(raw.encode()) + co.flush()).decode()
    assert verify_file(c, f'<mxfile><diagram name="p">{packed}</diagram></mxfile>').verified


def test_foreign_file_typing_rule():
    c, txt = drawing(OTA, "ota", label_nets=("n1", "ntail"))
    foreign = re.sub(r"n2s=[a-z_]+;", "", txt)       # no n2s marker anywhere: a hand-made / third-party file
    pa = point_of(txt, "vout")
    foreign = foreign.replace("</root>", note("u1", "W=2u L=1u", pa) + note("u2", "free", (-500, -500)) + "</root>")
    v = verify_file(c, foreign)
    assert v.stats["mode"] == "foreign" and v.stats["typed_by_rule"] >= 1
    assert v.verified, ([i.code for i in v.errors()], v.stats["cause"])


def test_type_cells_and_case_collision():
    c, txt = drawing(OTA)
    pa = point_of(txt, "vinp")
    t = txt.replace("</root>", note("u1", "see note", pa) + "</root>")
    roles = binding.type_cells(t)
    assert roles["u1"] == "annot" and roles["dev_M1"] == "device"
    assert {r for r in roles.values()} >= {"device", "port", "vdd", "gnd", "annot"}
    ref = copy.deepcopy(c)
    ref.devices.append(Device("R9", "res", {"p": "VOUT", "n": "vout"}))   # 'VOUT' and 'vout' collide in SPICE
    v = verify_file(ref, txt)
    assert not v.sound and "CaseCollision" in codes(v)


def test_schematic_input_and_source_text():
    c = parse_netlist(OTA, "ota")
    sch, st, pl = generate(c, time_limit=5.0, seed=0)
    assert verify_file(c, sch).verified                       # in-memory Schematic: typed by its roles
    rd = read_drawio(to_drawio(sch), name="ota")
    rd.meta["drawio_text"] = to_drawio(sch)
    assert verify_file(c, rd).verified and verify_file(c, rd).stats["source"] == "text"


def test_reference_side_relabelings_verify():
    c, txt = drawing(OTA)

    def variant(fn=None, ren=None):
        devs = []
        for d in c.devices:
            pins = {r: (ren or {}).get(n, n) for r, n in d.pins.items()}
            devs.append(Device(d.name, d.kind, fn(d, pins) if fn else pins, d.model, dict(d.params)))
        return Circuit(name=c.name, devices=devs, ports=list(c.ports or []))
    for ref in (variant(lambda d, p: dict(p, d=p["s"], s=p["d"]) if d.kind in ("nmos", "pmos") else p),
                Circuit(name=c.name, devices=list(reversed(c.devices))),
                variant(ren={"n1": "q_x1", "ntail": "q_x2"}),
                variant(ren={n: n.upper() for n in c.nets()})):
        assert verify_file(ref, txt).verified
    # renaming an invisible net is always sound; whether it stays complete depends on the port inference: the
    # round-2 regex reads 'zz_int1' as an input port ('in' substring), the r3 token rule (WP-H) does not
    v = verify_file(variant(ren={"n1": "zz_int1", "ntail": "zz_int2"}), txt)
    assert v.sound


# ================================================================================================ netlist vs netlist
def test_interface_bound_equivalence_of_two_netlists():
    a = parse_netlist(OTA, "a")
    swapped = parse_netlist(OTA.replace("M1 n1 vinp", "M1 n1 vinX").replace("M2 vout vinn", "M2 vout vinp")
                            .replace("vinX", "vinn"), "b")
    assert not equivalent_bound(a, swapped)
    assert equivalent_bound(a, parse_netlist(OTA.replace("n1", "zz1").replace("ntail", "zz2"), "c"))
    assert equivalent_bound(a, parse_netlist(OTA.replace("ntail", "tailnode"), "c"))
    d1 = parse_netlist(TWO_DOMAINS, "d1")
    d2 = parse_netlist(TWO_DOMAINS.replace("vin dvdd dvdd", "vin avdd avdd").replace("M3 avdd", "M3 dvdd"), "d2")
    assert not equivalent_bound(d1, d2)
    s1 = parse_netlist(SPLIT_RAIL, "s1")
    s2 = parse_netlist(SPLIT_RAIL.replace("RE e vee", "RE e 0").replace("RL vout 0", "RL vout vee"), "s2")
    assert not equivalent_bound(s1, s2)
    fd = parse_netlist("M1 voutn vinp ntail 0 nmos\nM2 voutp vinn ntail 0 nmos\nR1 vdd voutn 10k\nR2 vdd voutp 10k\n"
                       "M5 ntail vbias 0 0 nmos\n.end", "fd")
    fd2 = Circuit(name="d", devices=[copy.deepcopy(fd.devices[i]) for i in (1, 0, 2, 3, 4)])
    m = binding.bound_mapping(fd, fd2)
    assert m is not None and all(k == v for k, v in m.items())
    b = Binding.interface(a, swapped)
    assert b.nets["vinp"] == "vinp" and b.nets["ntail"] is None


# ================================================================================================ required names
def test_required_names_declared_interface_and_rail_like_ports():
    from n2s.datasets import load_spice_top
    ports, rails, src = required_names(load_spice_top(HIER, "amp"))
    assert src == "declared" and [p.name for p in ports] == ["a", "b", "y"] and {"vdd", "vss"} <= set(rails)
    ports, rails, src = required_names(load_spice_top(RING, "ring"))
    assert {"vccx", "vssx"} <= set(rails) and [p.name for p in ports] == ["vctl", "vo"]
    c = parse_netlist(OTA, "ota")
    ports, rails, src = required_names(c)
    assert src == "inferred" and [p.name for p in ports] == ["vbias", "vinn", "vinp", "vout"]
    c.interface = Interface(ports=[PortDecl("vinp", 0, "in", "signal", "declared"),
                                   PortDecl("vout", 1, "out", "signal", "declared")])
    ports, rails, src = required_names(c)
    assert [p.name for p in ports] == ["vinp", "vout"] and src == "declared"


def test_effective_interface_is_what_must_be_drawn():
    from n2s.datasets import load_spice_top
    c = load_spice_top(RING, "ring")
    eff = binding.effective_interface(c)
    sig = [p.name for p in eff.ports if p.role == "signal"]
    assert sig == ["vctl", "vo"] and eff.source == "declared"
    assert railspec.rail_class("vssx", eff) == "ground" and railspec.rail_class("vccx", eff) == "supply"
    assert railspec.rail_text("vssx", eff) == ("gnd", "vssx", None)
    c.interface = eff                                     # idempotent: the same required names
    assert [p.name for p in required_names(c)[0]] == ["vctl", "vo"] and {"vccx", "vssx"} <= set(required_names(c)[1])
    ota = parse_netlist(OTA, "ota")
    e2 = binding.effective_interface(ota)
    assert [p.name for p in e2.ports] == ["vbias", "vinn", "vinp", "vout"] and e2.source == "inferred"
    assert ota.interface.ports == []                      # the reference is not modified


def test_port_direction_mismatch_when_both_sides_declare():
    from n2s.symbols import Symbol
    c = parse_netlist(OTA, "ota")
    sch, st, pl = generate(c, time_limit=5.0, seed=0)
    port = next(i for i in sch.insts.values() if i.role == "port" and i.label == "vout")
    port.sym = Symbol("port_out", port.sym.w, port.sym.h, dict(port.sym.pins), [])   # an output-direction glyph
    assert verify_file(c, sch).sound                     # the reference declares no direction: nothing to compare
    c.interface = Interface(ports=[PortDecl("vout", 0, "out", "signal", "declared")])
    assert verify_file(c, sch).sound
    c.interface = Interface(ports=[PortDecl("vout", 0, "in", "signal", "declared")])
    v = verify_file(c, sch)
    assert not v.sound and "PortDirectionMismatch" in codes(v)


# ================================================================================================ baseline annotation
def _unnamed_ota():
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    c = parse_netlist(OTA, "ota")
    st = recognize(c)
    pl = place(c, st, time_limit=5.0, seed=0)
    return c, realize(c, pl, st, port_nets=set())          # a drawing that names no port (like Weave / ELK)


@pytest.mark.parametrize("prof", ["r2", "r3"])
def test_annotation_label_check(prof):
    from n2s.baselines import annotate
    from n2s.config import profile
    c, sch = _unnamed_ota()
    inst = sch.insts["dev_M2"]                              # M2's gate is net vinn
    srole = next(r for r, d in inst.pin_map.items() if d == "g")
    p = inst.pin_xy(srole)
    accepted = {}
    for net in ("vinn", "vinp"):
        for esc in ("L", "R", "U", "D"):
            trial = copy.deepcopy(sch)
            if annotate._try_label(trial, c, net, p, esc, inst.id, False, True, cfg=profile(prof)):
                accepted[net] = esc
                break
    assert "vinn" in accepted
    if prof == "r3":
        assert "vinp" not in accepted, "a label hung on the wrong net passes the name-bound check"
    else:
        assert "vinp" in accepted                           # round 2: the anonymous check (kept under profile r2)


def test_annotation_uses_the_declared_interface_under_r3():
    from n2s.baselines import annotate
    from n2s.config import profile
    from n2s.datasets import load_spice_top
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    c = load_spice_top(HIER, "amp")
    st = recognize(c)
    pl = place(c, st, time_limit=5.0, seed=0)
    sch = realize(c, pl, st, port_nets=set())
    annotate.add_port_labels(sch, c, check=True, cfg=profile("r3"))
    named = {(i.label or "").lower() for i in sch.insts.values() if i.role in ("netlabel", "port")}
    assert {"a", "b", "y"} <= named, sorted(named)
    v = verify_file(c, sch)
    # every added label is bound to its net (the round-2 generator draws VSS text-less, so the drawing itself is
    # unsound: ground_glyph_not_node0 -- the annotation is checked per label, not blocked by that)
    assert {"a", "b", "y"} <= set(v.stats["bound_names"]) and v.ports["shown"] == 3 and v.ports["native"] == 0


def test_fair_render_keeps_the_drawing_sound_under_r3():
    from n2s.baselines import annotate
    from n2s.config import profile
    c, sch = _unnamed_ota()
    info = annotate.fair_render(sch, c, cfg=profile("r3"))
    assert info["port_labels"] >= 1
    v = verify_file(c, sch)
    assert v.sound and v.complete and v.ports["native"] < v.ports["total"]


def test_schema3_fields():
    c, txt = drawing(OTA)
    f = binding.schema3_fields(c, txt)
    need = {"exact_bound", "interface_complete", "interface_complete_native", "verified", "verify_undecided",
            "ports_source", "ports_total", "ports_bound", "ports_native", "ports_missing", "rails_total",
            "rails_bound", "devices_bound", "issues", "orbit_size", "convention_score_max", "rails_required",
            "hidden_mismatch"}
    assert need <= set(f), sorted(need - set(f))
    assert f["exact_bound"] and f["verified"] and f["orbit_size"] == 1
    assert f["convention_score"] is not None and f["convention_score"] <= f["convention_score_max"]
    assert "exact_strict" not in f and "ports_named" not in f
