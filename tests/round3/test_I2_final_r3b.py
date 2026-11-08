"""I2 final contract, review round 3b (final design stage, refine-logs/round3/I2_design.md).

Verifier-side tests the review asked for, plus the settled API and result schema (names reconciled with I1):
  A. implied bulk: ONE shared rule for generator and verifier; an undrawn rail is never implied        review MF1, MF2
  B. visible-only verdict: hidden attributes are cross-checked, never trusted                            review MF2
  C. typed text: untyped text is never an anchor and never connects                                      review MF3
  D. alias rules: text-less supply glyph only for a declared global supply; .global honoured             review MF4
  E. correspondence: orbit reported, undecided never verified, fast path == anchored VF2                 review MF5
  F. API: explicit equivalence modes; schema-3 result fields; no re-used round-2 field names             review MF7
GUARD tests pass on the round-2 code and must keep passing. Every other test FAILS on the round-2 code.

Supersedes test_I2_contract_r3.py::test_evaluate_reports_both_contracts_in_new_columns: the column names are now
I1's (exact_topo, exact_topo_nobulk, exact_bound) plus I2's (interface_complete, interface_complete_native, verified).
In test_I2_port_binding.py and test_I2_contract_r3.py, read `exact_strict` as `verified` and `ports_named` as
`ports_bound` (the `verified(ev)` helper below does this).
Run: PYTHONPATH=<repo>/src python -m pytest -q tests/round3/test_I2_final_r3b.py
"""
from __future__ import annotations

import random
import re
from xml.etree.ElementTree import tostring

import pytest

try:
    import defusedxml.ElementTree as ET
except ImportError:  # pragma: no cover
    import xml.etree.ElementTree as ET

from n2s.drawio import read_drawio, to_drawio
from n2s.graph import equivalent
from n2s.netlist import Circuit, Device, parse_netlist
from n2s.pipeline import evaluate, generate

OTA = """* 5T OTA
M1 n1 vinp ntail 0 nmos
M2 vout vinn ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 vout n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
.end"""

# AnalogGenie pattern (11 AG-dev circuits, ALIGN ring_oscillator): the NMOS bulk rail appears on no other pin
BULK_ONLY = """* bulk-only ground rail
M1 out inp tail VSS nmos4
M2 outb inn tail VSS nmos4
R1 VDD out 1k
R2 VDD outb 1k
I1 tail ib 1u
.end"""

TWO_LOW = """* two low rails (0 and vee) drawn; NMOS bulks on 0
M1 out in 0 0 nmos
M2 out2 in2 0 0 nmos
R1 vdd out 1k
R2 vdd out2 1k
R3 x vee 1k
R4 x 0 1k
V1 vdd 0 1
V2 vee 0 -1
.end"""

ISLAND = """* anchor-preserving automorphism: two identical capacitors between two unnamed nets
V1 in 0 1
R1 in 0 1k
C1 a b 1p
C2 a b 1p
.end"""


# ------------------------------------------------------------------------------------------------- helpers
def verified(ev):
    return ev["verified"] if "verified" in ev else ev["exact_strict"]


def codes(ev):
    """Issue codes reported by evaluate (schema 3: ';'-joined 'issues')."""
    return ev["issues"]


def drawing(text, name="c", **kw):
    c = parse_netlist(text, name)
    sch, st, pl = generate(c, time_limit=5.0, seed=0, **kw)
    return c, sch, to_drawio(sch)


def ev_file(c, text):
    return evaluate(c, read_drawio(text, name=c.name), via_drawio=False)


def cells(root):
    """(holder, mxCell, role) for bare mxCells (round-2 writer) and <object>/<UserObject> wrappers (I7 writer)."""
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


def text_of(holder, cell):
    return ((holder.get("label") if holder is not cell else cell.get("value")) or "").split("<br>")[0].split("\n")[0].strip()


def set_text(holder, cell, t):
    if holder is not cell:
        holder.set("label", t)
    else:
        cell.set("value", t)


def edit(text, fn):
    root = ET.fromstring(text)
    n = fn(root)
    assert n, "fixture: the edit touched no cell"
    return tostring(root, encoding="unicode")


def visible_texts(text):
    return {text_of(h, c) for h, c, r in cells(ET.fromstring(text)) if r in ("port", "netlabel", "gnd", "vdd")}


def anchor_point(text, name):
    """A point on the drawn net that carries the visible name `name` (the pin of its port or label)."""
    sch = read_drawio(text)
    for i in sch.insts.values():
        if (i.label or "").strip() == name and i.role in ("port", "netlabel"):
            return i.pin_xy("t")
    raise AssertionError(f"fixture: no visible {name}")


def note(cid, val, xy, w=80, h=20):
    x, y = xy                                       # an untyped draw.io text whose anchor (x, y+h) is at xy
    return (f'<mxCell id="{cid}" value="{val}" style="text;html=1;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y - h}" width="{w}" height="{h}" as="geometry"/></mxCell>')


@pytest.fixture
def force_three_terminal(monkeypatch):
    """A generator that implies every MOS bulk (the round-2 behaviour for bulk-only rails), on either code version."""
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


# ------------------------------------------------------------------------------------------------- A. implied bulk
def test_GUARD_unedited_drawing_verifies():
    c, sch, txt = drawing(OTA)
    assert verified(ev_file(c, txt))


def test_bulk_only_rail_is_drawn_by_name():
    c, sch, txt = drawing(BULK_ONLY)
    ev = ev_file(c, txt)
    assert "vss" in {t.lower() for t in visible_texts(txt)}, "the NMOS bulk rail VSS is drawn nowhere"
    assert verified(ev)


def test_three_terminal_mos_without_a_drawn_bulk_rail_is_not_verified(force_three_terminal):
    c, sch, txt = drawing(BULK_ONLY)
    assert "vss" not in {t.lower() for t in visible_texts(txt)}, "fixture: VSS must be undrawn"
    ev = ev_file(c, txt)
    assert verified(ev) is False, "an invisible bulk connection (VSS) verifies"
    assert "ImpliedBulkUnresolved" in codes(ev)


def test_three_terminal_nmos_with_two_drawn_low_rails_is_not_verified(force_three_terminal):
    c, sch, txt = drawing(TWO_LOW)
    # round 6b: the generator declares the bulk default ('nmos bulk = 0', a visible alias cell the verifier reads);
    # without that declaration the bulk of a 3-terminal NMOS is ambiguous
    for iid in [i.id for i in sch.insts.values() if i.role == "alias" and "bulk" in (i.label or "")]:
        sch.insts.pop(iid)
    ev = ev_file(c, to_drawio(sch))
    assert verified(ev) is False and "ImpliedBulkUnresolved" in codes(ev), "0 and vee are both drawn: the bulk is ambiguous"


def test_generator_and_verifier_share_one_implied_bulk_rule():
    from n2s.binding import implied_bulk
    from n2s.realize import three_terminal_ok
    assert implied_bulk("nmos", {"0": "low", "vdd": "high"}) == "0"
    assert implied_bulk("nmos", {"0": "low", "vee": "low"}) is None
    assert implied_bulk("pmos", {"0": "low"}) is None
    d = Device("M1", "nmos", {"d": "o", "g": "i", "s": "0", "b": "0"})
    assert three_terminal_ok(d, {"0": "low"}) and not three_terminal_ok(d, {"0": "low", "vee": "low"})


# ------------------------------------------------------------------------------------------------- B. visible only
def test_hidden_bulk_attribute_does_not_make_an_undrawn_rail_visible(force_three_terminal):
    c, sch, txt = drawing(BULK_ONLY)

    def f(root):
        n = 0
        for h, cell, r in cells(root):
            if r == "device":
                if h is not cell:
                    h.set("n2s_bulk", "VSS")
                else:
                    cell.set("style", (cell.get("style") or "") + "n2s_bulk=VSS;")
                n += 1
        return n
    ev = ev_file(c, edit(txt, f))
    assert verified(ev) is False, "a hidden n2s_bulk=VSS made an undrawn rail count as drawn"


def test_hidden_device_name_disagreeing_with_the_visible_text_is_an_error():
    c, sch, txt = drawing(OTA)

    def f(root):
        for h, cell, r in cells(root):
            if r == "device" and text_of(h, cell) == "M1":
                if h is not cell:
                    h.set("n2s_name", "M2")
                else:
                    cell.set("style", (cell.get("style") or "") + "n2s_name=M2;")
                return 1
        return 0
    ev = ev_file(c, edit(txt, f))
    assert verified(ev) is False and "HiddenVisibleMismatch" in codes(ev)


# ------------------------------------------------------------------------------------------------- C. typed text
def test_untyped_text_is_never_an_anchor_and_never_connects():
    c, sch, txt = drawing(OTA)
    pa, pb = anchor_point(txt, "vinp"), anchor_point(txt, "vout")
    bad = txt.replace("</root>", note("u1", "see note 1", pa) + note("u2", "see note 1", pb)
                      + note("u3", "W=2u L=180n", (-400, -400)) + "</root>")
    ev = ev_file(c, bad)
    assert verified(ev), "two identical free-text notes shorted vinp and vout (or an annotation became a name)"
    assert "UntypedText" in codes(ev), "untyped text must be inventoried as a warning"


# ------------------------------------------------------------------------------------------------- D. alias rules
def test_textless_supply_glyph_is_not_a_name():
    c, sch, txt = drawing(OTA)

    def f(root):
        n = 0
        for h, cell, r in cells(root):
            if r == "vdd" and text_of(h, cell):
                set_text(h, cell, "")
                n += 1
        return n
    ev = ev_file(c, edit(txt, f))
    assert verified(ev) is False, "a text-less supply glyph verifies as vdd without a declared global supply"


def test_global_directive_is_honoured_by_flatten():
    deck = """.global vbn
.subckt cell a
M1 a vbn 0 0 nmos
.ends
X1 n1 cell
X2 n2 cell
V1 vbn 0 1
R1 n1 n2 1k
.end"""
    c = parse_netlist(deck, "glob", flatten=True)
    gates = {d.pins["g"] for d in c.devices if d.kind == "nmos"}
    assert gates == {"vbn"}, f".global ignored: gates on {sorted(gates)}"


# ------------------------------------------------------------------------------------------------- E. correspondence
def test_orbit_is_reported_and_the_convention_score_is_its_minimum():
    c, sch, txt = drawing(ISLAND)
    ev = ev_file(c, txt)
    assert verified(ev)
    assert ev["orbit_size"] == 2 and ev["orbit_capped"] is False
    assert ev["convention_score"] <= ev["convention_score_max"]


def test_undecided_is_never_verified():
    from n2s.binding import VerifyPolicy, verify_file
    c, sch, txt = drawing(OTA)
    v = verify_file(c, txt, VerifyPolicy(timeout_s=0.0, force_path="vf2"))
    assert v.undecided and not v.verified and not v.sound
    ev = evaluate(c, read_drawio(txt, name=c.name), via_drawio=False, policy=VerifyPolicy(timeout_s=0.0, force_path="vf2"))
    assert ev["verify_undecided"] is True and ev["verified"] is False


def test_fast_path_and_anchored_vf2_agree_under_random_relabelings():
    from n2s.binding import VerifyPolicy, verify_file
    c, sch, txt = drawing(OTA)
    rng = random.Random(7)
    inner = sorted({"n1", "ntail"})
    for k in range(10):
        ren = {n: f"q{rng.randrange(10**6)}" for n in inner}
        devs = [Device(d.name, d.kind, {r: ren.get(n, n) for r, n in d.pins.items()}, d.model, dict(d.params))
                for d in c.devices]
        rng.shuffle(devs)
        for d in devs:
            if d.kind in ("nmos", "pmos") and rng.random() < 0.5:
                d.pins["d"], d.pins["s"] = d.pins["s"], d.pins["d"]
        ref = Circuit(name=c.name, devices=devs, ports=list(c.ports or []))
        file_ = txt if k % 2 == 0 else edit(txt, lambda root: sum(
            set_text(h, cell, {"vinp": "vinn", "vinn": "vinp"}[text_of(h, cell)]) is None
            for h, cell, r in cells(root) if r in ("port", "netlabel") and text_of(h, cell) in ("vinp", "vinn")))
        a = verify_file(ref, file_, VerifyPolicy(force_path="fast"))
        b = verify_file(ref, file_, VerifyPolicy(force_path="vf2"))
        assert (a.sound, a.mapping) == (b.sound, b.mapping), k
        assert a.sound is (k % 2 == 0), k


# ------------------------------------------------------------------------------------------------- F. API and schema
def test_equivalence_modes_are_explicit():
    from n2s.graph import topo_equivalent
    a = parse_netlist(OTA, "a")
    b = parse_netlist(OTA.replace("M1 n1 vinp", "M1 n1 vinX").replace("M2 vout vinn", "M2 vout vinp")
                      .replace("vinX", "vinn"), "b")
    assert equivalent(a, b, "topo") and topo_equivalent(a, b, "strict"), "round-2 semantics must stay available"
    assert equivalent(a, b, "strict") is False, "the default mode binds the interface names"
    c = parse_netlist(OTA.replace("ntail", "tailnode"), "c")
    assert equivalent(a, c, "strict"), "internal net names are free"


def test_result_schema_3_fields():
    c, sch, txt = drawing(OTA)
    ev = ev_file(c, txt)
    need = {"schema", "exact_topo", "exact_topo_nobulk", "exact_bound", "interface_complete", "interface_complete_native",
            "verified", "verify_undecided", "ports_source", "ports_total", "ports_bound", "ports_native", "ports_missing",
            "rails_total", "rails_bound", "devices_bound", "issues", "orbit_size", "convention_score_max"}
    assert need <= set(ev), sorted(need - set(ev))
    assert ev["schema"] == 3
    assert "exact_strict" not in ev and "ports_named" not in ev, "round-2 field names must not carry a new meaning"
