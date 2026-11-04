"""I2 -- equivalence with fixed port / name bindings.

Every test asserts the CORRECT behaviour of the verifier and therefore FAILS on the round-2 code:
the "exact" check (graph.equivalent / pipeline.evaluate) is an anonymous graph isomorphism in which a net node
carries only its rail class (gnd / vdd / sig) and a device node only its kind, and `ports_named` only tests that
a port name string occurs somewhere in the drawing.  Consequently any bijective renaming of visible names inside
a class (vinp<->vinn, avdd<->dvdd, 0<->vee, M3<->M5, internal label nets) is accepted as "exact".

Run (server):
  PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I2_port_binding.py
"""
from __future__ import annotations

import copy
import re
import xml.etree.ElementTree as ET

import pytest

from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.graph import equivalent
from n2s.netlist import parse_netlist
from n2s.pipeline import evaluate, generate
from n2s.place import place
from n2s.realize import realize
from n2s.recognize import recognize

# ---------------------------------------------------------------------------------------------- circuits
OTA = """* 5T OTA: vinp is the non-inverting input (vout follows vinp)
M1 n1 vinp ntail 0 nmos
M2 vout vinn ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 vout n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
.end"""

# same devices, inputs exchanged: a different circuit (the feedback sign of any loop around it flips)
OTA_IN_SWAPPED = OTA.replace("M1 n1 vinp", "M1 n1 vinn").replace("M2 vout vinn", "M2 vout vinp")

TWO_DOMAINS = """* digital inverter on dvdd driving an analog source follower on avdd
M1 vo1 vin 0 0 nmos
M2 vo1 vin dvdd dvdd pmos
M3 avdd vo1 vout 0 nmos
R1 vout 0 10k
.end"""
TWO_DOMAINS_SWAPPED = TWO_DOMAINS.replace("vin dvdd dvdd", "vin avdd avdd").replace("M3 avdd", "M3 dvdd")

SPLIT_RAIL = """* BJT long-tailed pair between vcc and the negative rail vee, output biased to ground
Q1 c1 vinp e 0 npn
Q2 vout vinn e 0 npn
R1 vcc c1 10k
R2 vcc vout 10k
RE e vee 5k
RL vout 0 100k
.end"""
# load returned to vee and tail returned to ground: electrically a different bias point
SPLIT_RAIL_SWAPPED = SPLIT_RAIL.replace("RE e vee", "RE e 0").replace("RL vout 0", "RL vout vee")

ONLY_VEE = """* only rails are vcc and vee (no 0 node): vee is a negative supply, not ground
Q1 c1 vinp e vee npn
Q2 vout vinn e vee npn
R1 vcc c1 10k
R2 vcc vout 10k
RE e vee 5k
.end"""


# ---------------------------------------------------------------------------------------------- helpers
def _drawing(net_text, name="c", **kw):
    c = parse_netlist(net_text, name, profile="r3")
    sch, st, pl = generate(c, time_limit=5.0, seed=0, **kw)
    return c, to_drawio(sch)


def _holders(root):
    for holder in root.iter():
        if holder.tag in ("object", "UserObject") and holder.find("mxCell") is not None:
            yield holder, holder.find("mxCell")
        elif holder.tag == "mxCell" and holder.get("id") is not None:
            yield holder, holder


def _visible_lines(holder, cell):
    raw = (holder.get("label") if holder is not cell else cell.get("value")) or ""
    if holder is not cell and holder.get("placeholders") == "1":
        raw = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: holder.get(m.group(1), ""), raw)
    return re.split(r"(?i)<br\s*/?>|\n", raw)


def _edit_values(drawio_text, mapping, roles=("port", "netlabel", "vdd", "gnd", "device")):
    """Exchange the *visible text* of cells (what a user edits in diagrams.net); geometry is untouched."""
    root = ET.fromstring(drawio_text)
    n = 0
    for holder, cell in _holders(root):
        style = cell.get("style") or ""
        m = re.search(r"n2s=([a-z]+)", style)
        if not m or m.group(1) not in roles:
            continue
        lines = _visible_lines(holder, cell)
        v = lines[0]
        if v in mapping:
            lines[0] = mapping[v]
            holder.set("label" if holder is not cell else "value", "<br>".join(lines))
            holder.attrib.pop("placeholders", None)
            n += 1
    assert n >= 2, f"edit touched {n} cells -- fixture did not draw the names it should"
    return ET.tostring(root, encoding="unicode")


def _evaluate_file(c, drawio_text):
    sch = read_drawio(drawio_text, name=c.name)
    return evaluate(c, sch, via_drawio=False)        # exactly the edited deliverable, like scripts/rescore.py


# ---------------------------------------------------------------------------------------------- 1. the user's counterexample
def test_swapped_differential_input_labels_are_not_verified():
    c, txt = _drawing(OTA, "ota")
    ok = _evaluate_file(c, txt)
    # ACCEPTANCE.md WP-C: verified is name-bound fidelity, ports_bound counts
    # correct bindings. The legacy topology field cannot express these edits.
    assert ok["verified"] and ok["ports_bound"] == ok["ports_total"]
    bad = _evaluate_file(c, _edit_values(txt, {"vinp": "vinn", "vinn": "vinp"}))
    # the file now says the inverting input drives the diode side: it is NOT the input circuit
    assert bad["verified"] is False, (bad["verified"], bad["ports_bound"], bad["ports_total"])


def test_ports_named_counts_only_correctly_bound_names():
    c, txt = _drawing(OTA, "ota")
    positive = _evaluate_file(c, txt)
    assert positive["verified"] and positive["ports_bound"] == positive["ports_total"]
    bad = _evaluate_file(c, _edit_values(txt, {"vinp": "vinn", "vinn": "vinp"}))
    # vinp and vinn are visible but each on the other's net -> at most total-2 correctly bound port names
    assert bad["ports_bound"] <= bad["ports_total"] - 2, (bad["ports_bound"], bad["ports_total"])


def test_equivalence_is_not_invariant_to_port_renaming():
    a = parse_netlist(OTA, "a")
    b = parse_netlist(OTA_IN_SWAPPED, "b")
    assert equivalent(a, b, "strict") is False


# ---------------------------------------------------------------------------------------------- 2. supply domains / ground aliases
def test_supply_domains_are_bound_by_name():
    a = parse_netlist(TWO_DOMAINS, "a")
    b = parse_netlist(TWO_DOMAINS_SWAPPED, "b")
    assert equivalent(a, b, "strict") is False          # dvdd and avdd are different supplies


def test_swapped_supply_rail_symbols_are_not_verified():
    c, txt = _drawing(TWO_DOMAINS, "dom")
    assert _evaluate_file(c, txt)["verified"]
    bad = _evaluate_file(c, _edit_values(txt, {"avdd": "dvdd", "dvdd": "avdd"}, roles=("vdd", "netlabel", "port")))
    assert bad["verified"] is False


def test_ground_and_negative_rail_are_distinct():
    a = parse_netlist(SPLIT_RAIL, "a")
    b = parse_netlist(SPLIT_RAIL_SWAPPED, "b")
    assert equivalent(a, b, "strict") is False          # 0 and vee are both class 'gnd' today


def test_negative_rail_keeps_its_name_in_the_drawing():
    c, txt = _drawing(ONLY_VEE, "vee")
    ev = _evaluate_file(c, txt)
    assert ev["verified"]
    ext, _ = extract(read_drawio(txt))
    # the drawing must still say 'vee'; today it is drawn as an unlabeled ground symbol and re-read as net '0'
    assert "vee" in {n.lower() for n in ext.nets()}, sorted(ext.nets())


RING = """* starved ring oscillator (after ALIGN ring_oscillator): vccx feeds only the PMOS bulks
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


def test_bulk_only_rail_is_drawn_and_bound():
    from n2s.datasets import load_spice_top
    c = load_spice_top(RING, "ring")
    assert any(d.kind == "pmos" and d.pins["b"] == "vccx" for d in c.devices)
    sch, st, pl = generate(c, time_limit=5.0, seed=0)
    ev = evaluate(c, sch)
    assert ev["verified"]
    ext, _ = extract(read_drawio(to_drawio(sch)))
    bulks = {d.pins["b"].lower() for d in ext.devices if d.kind == "pmos"}
    # the PMOS bulk rail must be the netlist's vccx, shown by name -- today it is implied by a 3-terminal symbol,
    # never drawn, and re-read under an invented name
    assert bulks == {"vccx"}, bulks


# ---------------------------------------------------------------------------------------------- 3. names beyond ports
FD = """* fully differential pair with resistive loads
M1 voutn vinp ntail 0 nmos
M2 voutp vinn ntail 0 nmos
R1 vdd voutn 10k
R2 vdd voutp 10k
M5 ntail vbias 0 0 nmos
.end"""


def test_isomorphism_mapping_respects_names():
    """iso_net_mapping feeds the convention metrics (pipeline.evaluate) and the anonymized-arm rescoring
    (scripts/run_bench.py). For a drawing that IS the netlist (same names, devices listed in another order) the
    correspondence must be the identity; an arbitrary automorphism maps vinp->vinn, voutp->voutn."""
    from n2s.graph import iso_net_mapping
    from n2s.netlist import Circuit, Device
    c = parse_netlist(FD, "fd")
    order = [1, 0, 2, 3, 4]
    c2 = Circuit(name="d", devices=[Device(c.devices[i].name, c.devices[i].kind, dict(c.devices[i].pins),
                                           c.devices[i].model, dict(c.devices[i].params)) for i in order])
    m = iso_net_mapping(c, c2, "strict")
    assert m is not None
    wrong = {k: v for k, v in m.items() if k != v}
    assert not wrong, wrong
def test_swapped_device_labels_are_not_verified():
    c, txt = _drawing(OTA, "ota")
    assert _evaluate_file(c, txt)["verified"]
    bad = _evaluate_file(c, _edit_values(txt, {"M3": "M5", "M5": "M3"}, roles=("device",)))
    # M3 (diode PMOS load) and M5 (NMOS tail) exchanged: parameters keyed by instance name would land on the wrong device
    assert bad["verified"] is False


def test_renamed_internal_label_nets_are_not_verified():
    c, txt = _drawing(OTA, "ota", label_nets=("n1", "ntail"))
    root = ET.fromstring(txt)
    assert _evaluate_file(c, txt)["verified"]
    assert sum(_visible_lines(h, m)[0] in ("n1", "ntail") for h, m in _holders(root)) >= 4
    bad = _evaluate_file(c, _edit_values(txt, {"n1": "ntail", "ntail": "n1"}, roles=("netlabel",)))
    # every visible name must denote the net of that name
    assert bad["verified"] is False


def test_unknown_port_name_is_not_verified():
    c, txt = _drawing(OTA, "ota")
    assert _evaluate_file(c, txt)["verified"]
    bad = _evaluate_file(c, _edit_values(txt, {"vout": "vx", "vbias": "vy"}, roles=("port", "netlabel")))
    # the output and bias pins of the interface are no longer named as in the netlist
    assert bad["verified"] is False


# ---------------------------------------------------------------------------------------------- 4. which nets are ports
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

HIER2 = """* top cell with a sub-block: the sub-block's internal net 'inp' is not a port of the top cell
.subckt buf i o vdd vss
M1 inp i vss vss nmos
M2 inp inp vdd vdd pmos
M3 o inp vss vss nmos
M4 o o vdd vdd pmos
.ends buf
.subckt top vin vout vdd vss
X1 vin vmid vdd vss buf
X2 vmid vout vdd vss buf
.ends top
"""


def test_declared_subckt_ports_are_the_interface():
    from n2s.datasets import load_spice_top
    c = load_spice_top(HIER, "amp")
    assert [p.lower() for p in c.ports] == ["a", "b", "y", "vdd", "vss"]
    sch, st, pl = generate(c, time_limit=5.0, seed=0)
    ev = evaluate(c, sch)
    # R3 reports signal ports and rails on separate axes. Every declared name
    # is bound, while internal nets are not promoted into either boundary.
    assert [p.name for p in c.interface.ports if p.role == "signal"] == ["a", "b", "y"]
    assert ev["verified"] and ev["ports_total"] == ev["ports_bound"] == 3
    assert ev["rails_total"] == ev["rails_bound"] == 2
    assert ev["ports_missing"] == ev["rails_missing"] == ""


def test_flattened_internal_net_is_not_a_port():
    from n2s.datasets import load_spice_top
    c = load_spice_top(HIER2, "top")
    assert [p.lower() for p in c.ports] == ["vin", "vout", "vdd", "vss"]
    sch, st, pl = generate(c, time_limit=5.0, seed=0)
    ev = evaluate(c, sch)
    # vin/vout plus the two declared rails are the complete boundary; hierarchy
    # names and vmid remain internal rather than becoming extra formal ports.
    assert [p.name for p in c.interface.ports] == ["vin", "vout", "vdd", "vss"]
    assert ev["verified"] and ev["ports_total"] == ev["ports_bound"] == 2, (ev["ports_total"], ev["ports_missing"],
                                    sorted(n for n in c.nets()))
    assert ev["rails_total"] == ev["rails_bound"] == 2
    assert ev["ports_missing"] == ev["rails_missing"] == ""


# ---------------------------------------------------------------------------------------------- 5. baseline annotation
def test_baseline_port_label_check_is_name_aware():
    """baselines/annotate.add_port_labels re-verifies every added label with the anonymous check, so a port
    label hung on the wrong net is accepted. Correct behaviour: rejected."""
    from n2s.baselines import annotate
    c = parse_netlist(OTA, "ota")
    st = recognize(c)
    pl = place(c, st, time_limit=5.0, seed=0)
    sch = realize(c, pl, st, port_nets=set())             # a drawing that names no port (like Weave / ELK)
    inst = sch.insts["dev_M2"]                            # M2's gate is net vinn
    srole = next(r for r, d in inst.pin_map.items() if d == "g")
    p = inst.pin_xy(srole)
    accepted = {}
    for net in ("vinn", "vinp"):
        for esc in ("L", "R", "U", "D"):
            trial = copy.deepcopy(sch)
            if annotate._try_label(trial, c, net, p, esc, inst.id, False, True):
                accepted[net] = esc
                break
    assert "vinn" in accepted, "control: the correct label must be placeable here"
    assert "vinp" not in accepted, f"label 'vinp' accepted on the vinn pin (direction {accepted.get('vinp')})"
