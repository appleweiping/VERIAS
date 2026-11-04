"""I1 -- parameter-aware electrical equivalence and parameter-preserving output.

Every test (except the two marked GUARD) asserts the CORRECT behaviour and therefore FAILS on the round-2 code:

  * graph.circuit_graph / graph.equivalent (src/n2s/graph.py:39-68) label a device node with its kind only
    (``d.kind`` or ``sub:<model>``); Device.model and Device.params (netlist.py:41-46) never enter the check, and
    the CCCS/CCVS controlling source (params['ctrl'], netlist.py:311) is not an edge of the graph;
  * realize.realize (src/n2s/realize.py:103-104) labels a device with its name only, and extract.extract
    (src/n2s/extract.py:166,184) rebuilds every non-subckt device with model="" and params={"inst": id}, so the
    emitted draw.io file carries no value/model/size, and a re-read file cannot be compared on them;
  * pipeline.evaluate (src/n2s/pipeline.py:39-40) reports exact_strict from that anonymous topology check;
  * Circuit.to_spice (src/n2s/netlist.py:89-106) writes MOS/BJT as NMOS/PMOS/NPN/PNP and drops all params except
    'value' (F/H lose their controlling source), the Weave adapter (baselines/weave.py:154-174) replaces every value
    with a placeholder, and the LTspice reader (baselines/weave.py:128-131) keeps only InstName;
  * the parser loses or garbles sizes that occur in the ALIGN benchmark (``nfin= 12``, ``.param``, subckt-instance
    parameters, ``R2 a b resistor r=rb``).

Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I1 && \
  PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I1_param_equivalence.py
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from n2s.agent import realize_intent
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.graph import equivalent
from n2s.netlist import parse_netlist
from n2s.pipeline import evaluate
from n2s.recognize import recognize


# ------------------------------------------------------------------------------------------------- helpers
_SFX = [("meg", 1e6), ("mil", 25.4e-6), ("t", 1e12), ("g", 1e9), ("k", 1e3), ("m", 1e-3), ("u", 1e-6),
        ("n", 1e-9), ("p", 1e-12), ("f", 1e-15), ("a", 1e-18)]


def spice_num(s):
    """SPICE number with scale suffix (case-insensitive; M = milli, MEG = mega; trailing units ignored)."""
    s = str(s).strip().lower().strip("{}'\"")
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)([a-z]*)", s)
    if not m:
        return None
    x, sfx = float(m.group(1)), m.group(2)
    for k, f in _SFX:
        if sfx.startswith(k):
            return x * f
    return x


def same_number(a, b, rel=1e-9):
    x, y = spice_num(a), spice_num(b)
    return x is not None and y is not None and abs(x - y) <= rel * max(abs(x), abs(y), 1e-30)


def ckt(text, name="c"):
    return parse_netlist(text, name=name)


def eq(a_text, b_text, mode="strict"):
    return equivalent(ckt(a_text, "a"), ckt(b_text, "b"), mode)


def draw(c):
    """Rules-only drawing of c (the deterministic engine behind every ANCHOR candidate)."""
    sch, ev = realize_intent(c, recognize(c), {})
    return sch, ev


def visible_texts(drawio_text):
    root = ET.fromstring(drawio_text)
    out = []
    for holder, cell in device_and_text_holders(root):
        raw = holder.get("label") if holder is not cell else cell.get("value")
        raw = raw or ""
        if holder is not cell and holder.get("placeholders") == "1":
            raw = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: holder.get(m.group(1), ""), raw)
        v = re.sub(r"<[^>]+>", " ", raw)
        if v.strip():
            out.append(v)
    return out


def device_and_text_holders(root):
    """Actual visible holders in either supported draw.io encoding."""
    for holder in root.iter():
        if holder.tag in ("object", "UserObject") and holder.find("mxCell") is not None:
            yield holder, holder.find("mxCell")
        elif holder.tag == "mxCell" and holder.get("id") is not None:
            yield holder, holder


def device_value(d):
    """the scalar 'value' of a two-terminal / source device, with SPICE source keywords stripped"""
    v = (d.params or {}).get("value", "")
    toks = [t for t in str(v).split() if t.lower() not in ("dc",)]
    return toks[0] if toks else ""


# ------------------------------------------------------------------------------------------------- circuits
DIVIDER = """* resistive divider: vout = 1.8 V * 2k / 3k = 1.2 V
V1 vin 0 DC 1.8
R1 vin vout 1k
R2 vout 0 2k
.end"""

ALIGN_5T_OTA = """.subckt five_transistor_ota vbias vss vdd von vin vip
mn1 tail vbias vss vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=8
mn2 von vin tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mn3 vop vip tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mp4 von vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
mp5 vop vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
.ends five_transistor_ota
"""   # verbatim from ALIGN-public examples/five_transistor_ota.sp (BSD-3), the benchmark input


# ================================================================================ A. the equivalence contract
@pytest.mark.parametrize("a,b,what", [
    ("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1Meg\nV1 a 0 1", "resistor 1k -> 1Meg"),
    ("R1 a 0 1Meg\nV1 a 0 1", "R1 a 0 1M\nV1 a 0 1", "resistor 1Meg -> 1M (SPICE M = milli)"),
    ("C1 a 0 1p\nV1 a 0 1", "C1 a 0 10p\nV1 a 0 1", "capacitor 1p -> 10p"),
    ("V1 a 0 DC 1.8\nR1 a 0 1k", "V1 a 0 DC 3.3\nR1 a 0 1k", "supply 1.8 V -> 3.3 V"),
    ("D1 a 0 D1N4148\nV1 a 0 1", "D1 a 0 BAT54\nV1 a 0 1", "diode model"),
    ("M1 d g 0 0 nch_lvt W=1u L=180n\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch_hvt W=1u L=180n\nV1 d 0 1\nV2 g 0 1",
     "MOS model (threshold flavour)"),
    ("M1 d g 0 0 nch W=1u L=180n\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch W=2u L=180n\nV1 d 0 1\nV2 g 0 1", "MOS width"),
    ("M1 d g 0 0 nch_lvt W=1u L=180n\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch_hvt W=4u L=180n\nV1 d 0 1\nV2 g 0 1",
     "MOS model and width (user example)"),
    ("M1 d g 0 0 nch W=1u L=180n m=8\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch W=1u L=180n m=16\nV1 d 0 1\nV2 g 0 1",
     "MOS multiplicity m"),
    ("M1 d g 0 0 nch W=1u L=180n nf=2\nV1 d 0 1\nV2 g 0 1", "M1 d g 0 0 nch W=1u L=180n nf=4\nV1 d 0 1\nV2 g 0 1",
     "MOS fingers nf"),
    ("E1 o 0 i 0 10\nV1 i 0 1\nR1 o 0 1k", "E1 o 0 i 0 100\nV1 i 0 1\nR1 o 0 1k", "VCVS gain"),
    ("G1 o 0 i 0 1m\nV1 i 0 1\nR1 o 0 1k", "G1 o 0 i 0 2m\nV1 i 0 1\nR1 o 0 1k", "VCCS transconductance"),
    ("H1 o 0 V1 1k\nV1 i 0 1\nR1 i 0 1k\nR2 o 0 1k", "H1 o 0 V1 2k\nV1 i 0 1\nR1 i 0 1k\nR2 o 0 1k", "CCVS transresistance"),
    ("X1 a b 0 opamp gain=100\nV1 a 0 1\nR1 b 0 1k", "X1 a b 0 opamp gain=10\nV1 a 0 1\nR1 b 0 1k",
     "subcircuit instance parameter"),
])
def test_attribute_change_is_not_equivalent(a, b, what):
    assert not eq(a, b), f"strict equivalence ignores {what}"


def test_cccs_controlling_source_is_part_of_the_circuit():
    """F1 mirrors the current of V1 (through R1) vs. the current of V2 (through R2): different circuits."""
    base = "V1 a 0 1\nR1 a 0 1k\nV2 b 0 2\nR2 b 0 3k\nF1 o 0 {} 2\nR3 o 0 1k"
    assert not eq(base.format("V1"), base.format("V2")), "the CCCS controlling source is not compared"


def test_param_aware_isomorphism_without_names():
    """No names in common: the value pattern alone decides (1k on top and 2k below vs. the reverse)."""
    a = "V1 vin 0 1.8\nR1 vin vout 1k\nR2 vout 0 2k"
    b = "Vs n1 0 1.8\nRa n1 n2 2k\nRb n2 0 1k"
    assert not eq(a, b), "divider ratio 2/3 and 1/3 are reported equivalent"


def test_GUARD_equal_values_in_different_spellings_stay_equivalent():
    """GUARD (passes today, must keep passing): the comparison must be numeric, not textual."""
    assert eq("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1000\nV1 a 0 1")
    assert eq("R1 a 0 1k\nV1 a 0 1", "R1 a 0 1e3\nV1 a 0 1")
    assert eq("C1 a 0 1p\nV1 a 0 1", "C1 a 0 1e-12\nV1 a 0 1")


def test_GUARD_mos_drain_source_symmetry_kept():
    """GUARD: MOS drain/source stay interchangeable when parameters are compared."""
    assert eq("M1 d g s 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k",
              "M1 s g d 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k")


# ================================================================================ B. the emitted file
def test_divider_drawing_shows_values():
    c = ckt(DIVIDER, "divider")
    sch, ev = draw(c)
    assert ev["verified"] and ev["exact_full"] is True
    txt = " | ".join(visible_texts(to_drawio(sch)))
    missing = [v for v in ("1.8", "1k", "2k") if not re.search(rf"(?<![\w.]){re.escape(v)}(?![\w.])", txt, re.I)]
    assert not missing, f"values {missing} are not visible in the emitted drawing; visible text: {txt}"


def test_divider_reextraction_preserves_values():
    c = ckt(DIVIDER, "divider")
    sch, _ = draw(c)
    ext, _ = extract(read_drawio(to_drawio(sch)))
    got = {d.name: device_value(d) for d in ext.devices}
    want = {"V1": "1.8", "R1": "1k", "R2": "2k"}
    wrong = {k: got.get(k) for k, v in want.items() if not same_number(got.get(k, ""), v)}
    assert not wrong, f"re-extracted values {wrong} != {want} (extracted params: {[d.params for d in ext.devices]})"


def test_one_drawing_is_not_exact_for_two_different_designs():
    """The divider drawing is reported as an exact rendering of a 1.2 V divider AND of a ~1.8 V one."""
    c = ckt(DIVIDER, "divider")
    sch, ev = draw(c)
    assert ev["verified"] and ev["exact_full"] is True
    other = ckt(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 1Meg"), "divider")
    changed = evaluate(other, sch)
    assert changed["exact_topo"] is True
    assert changed["exact_full"] is False and changed["verified"] is False, \
        "a drawing without values verifies against any sizing"  # ACCEPTANCE.md S1


def test_swapped_device_labels_are_detected():
    """Exchange the R1/R2 texts in the emitted file: R1 (1k) now names the lower resistor (2k)."""
    c = ckt(DIVIDER, "divider")
    sch, positive = draw(c)
    assert positive["verified"] and positive["exact_full"] is True
    root = ET.fromstring(to_drawio(sch))
    edited = []
    for holder, cell in device_and_text_holders(root):
        if "n2s=device" not in (cell.get("style") or ""):
            continue
        raw = holder.get("label") if holder is not cell else cell.get("value")
        raw = raw or ""
        if holder is not cell and holder.get("placeholders") == "1":
            raw = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: holder.get(m.group(1), ""), raw)
        lines = re.split(r"(?i)<br\s*/?>|\n", raw)
        if lines[0] not in ("R1", "R2"):
            continue
        edited.append(lines[0])
        lines[0] = {"R1": "R2", "R2": "R1"}[lines[0]]
        holder.set("label" if holder is not cell else "value", "<br>".join(lines))
        holder.attrib.pop("placeholders", None)
    assert sorted(edited) == ["R1", "R2"], "mutation must change both actual visible device names"
    tampered = read_drawio(ET.tostring(root, encoding="unicode"), name="divider")
    changed = evaluate(c, tampered, via_drawio=False)
    assert changed["verified"] is False and changed["exact_full"] is False, \
        "device identity (and hence its value) is not bound: swapped labels still verify"


# ================================================================================ C. a real benchmark design (ALIGN)
def _align_ota(mutate=None):
    from n2s.datasets import load_spice_top
    text = ALIGN_5T_OTA if mutate is None else mutate(ALIGN_5T_OTA)
    return load_spice_top(text, "five_transistor_ota")


def test_align_ota_multiplicity_mutation_detected():
    a = _align_ota()
    b = _align_ota(lambda t: t.replace("mn2 von vin tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16",
                                       "mn2 von vin tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=1"))
    assert not equivalent(a, b, "strict"), "input-pair multiplicity 16 -> 1 (a 16x current-density change) passes"


def test_align_ota_drawing_preserves_sizes():
    c = _align_ota()
    sch, ev = draw(c)
    assert ev["verified"] and ev["exact_full"] is True
    ext, _ = extract(read_drawio(to_drawio(sch)))
    byname = {d.name.lower(): d for d in ext.devices}
    lost = []
    for d in c.devices:
        e = byname.get(d.name.lower())
        for k in ("w", "l", "nfin", "nf", "m"):
            if e is None or not same_number(e.params.get(k, ""), d.params[k]):
                lost.append(f"{d.name}.{k}")
        if e is None or e.model.lower() != d.model.lower():
            lost.append(f"{d.name}.model")
    assert not lost, f"{len(lost)} device attributes lost in the emitted file, e.g. {lost[:6]}"


# ================================================================================ D. IR / parser losses (ALIGN syntax)
def test_param_with_space_after_equals():
    """ALIGN sc_dc_dc_converter.sp writes 'nfin= 12'."""
    c = ckt("m8 vout phi1 net7 vss nmos_rvt w=270e-6 l=20e-9 nfin= 12 nf=832")
    assert same_number(c.devices[0].params.get("nfin", ""), "12"), c.devices[0].params


def test_resistor_model_name_is_not_its_value():
    """HSPICE 'Rxxx n1 n2 mname r=val' (ALIGN single_to_differential_converter.sp: 'R2 ... resistor r=rb')."""
    d = ckt("R2 a b resistor r=20k").devices[0]
    assert str(d.params.get("value", "")).lower() != "resistor", d.params


def test_dotparam_inside_subckt_is_resolved_on_flatten():
    """ALIGN adder.sp: '.subckt nfet2x d g s b' / '.param p1=2' / devices with nf=p1."""
    text = (".subckt nfet2x d g s b\n.param p1=2\nM0 d g s b nmos_rvt w=270e-9 l=20e-9 nfin=4 nf=p1\n.ends nfet2x\n"
            "XI0 a b 0 0 nfet2x\nV1 a 0 1\nV2 b 0 1\n")
    c = parse_netlist(text, "t", flatten=True)
    m = [d for d in c.devices if d.kind == "nmos"][0]
    assert same_number(m.params.get("nf", ""), "2"), m.params


def test_subckt_instance_parameter_override_on_flatten():
    text = (".subckt inv in out w=1u\nM1 out in 0 0 nch w={w} l=180n\n.ends inv\n"
            "X1 a b inv w=2u\nV1 a 0 1\nR1 b 0 1k\n")
    c = parse_netlist(text, "t", flatten=True)
    m = [d for d in c.devices if d.kind == "nmos"][0]
    assert same_number(m.params.get("w", ""), "2u"), m.params


def test_subckt_instance_multiplier_on_flatten():
    text = (".subckt inv in out\nM1 out in 0 0 nch w=1u l=180n\n.ends inv\n"
            "X1 a b inv m=4\nV1 a 0 1\nR1 b 0 1k\n")
    c = parse_netlist(text, "t", flatten=True)
    m = [d for d in c.devices if d.kind == "nmos"][0]
    assert same_number(m.params.get("m", "1"), "4"), f"X-instance m=4 lost: {m.params}"


# ================================================================================ E. re-netlisting (to_spice)
def test_to_spice_preserves_mos_model_and_sizes():
    c = ckt("M1 d g s b nch_lvt W=1u L=180n m=2\nV1 d 0 1")
    out = c.to_spice().lower()
    assert "nch_lvt" in out and "w=1u" in out and "l=180n" in out and "m=2" in out, out


def test_to_spice_roundtrip_preserves_cccs_control():
    c = ckt("V1 a 0 0\nR1 a 0 1k\nF1 out 0 V1 2\nR2 out 0 1k")
    f = [d for d in parse_netlist(c.to_spice(), "rt").devices if d.kind == "cccs"][0]
    assert f.params.get("ctrl", "").upper() == "V1" and same_number(f.params.get("value", ""), "2"), \
        f"to_spice -> {c.to_spice()!r}; re-parsed F1 params {f.params}"


# ================================================================================ F. baselines under a parameter-aware check
def test_weave_adapter_passes_true_values():
    from n2s.baselines.weave import to_ltspice_netlist
    c = ckt("R1 vdd out 47k\nC1 out 0 3.3p\nM1 out in 0 0 nch_lvt W=1u L=180n\n")
    net = to_ltspice_netlist(c).lower()
    assert "47k" in net and "3.3p" in net and "nch_lvt" in net and "w=1u" in net, net


ASC = """Version 4
SHEET 1 880 680
SYMBOL res 96 96 R0
SYMATTR InstName R1
SYMATTR Value 10k
SYMBOL cap 288 96 R0
SYMATTR InstName C1
SYMATTR Value 4.7n
"""


def test_ltspice_reader_keeps_values():
    from n2s.baselines import weave
    if not (weave.WEAVE_DIR / "symbols.json").exists():
        pytest.skip("Weave symbol table not available on this host")
    ext, _ = extract(weave.asc_to_schematic(ASC, "lt"))
    got = {d.name: device_value(d) for d in ext.devices}
    assert same_number(got.get("R1", ""), "10k") and same_number(got.get("C1", ""), "4.7n"), \
        f"SYMATTR Value dropped by the LTspice reader: {got}"
