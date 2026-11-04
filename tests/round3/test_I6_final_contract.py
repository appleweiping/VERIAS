"""I6 final design contract (refine-logs/round3/I6_design.md). Complements test_I6_hierarchy_recognition.py.

Every test in classes A-F asserts the behaviour the final design requires and FAILS on the round-2 code (HEAD 6ca9248).
Class G is a regression guard that PASSES on HEAD and must keep passing: the frozen legacy hint text keeps the cached
LLM intents replayable after the recognizer changes (design section 6, decision D3).

Corrections to test_I6_hierarchy_recognition.py:
  * test_grouped_drawio_reads_back_identically[True] asserted unchanged readability metrics for a COLLAPSED container,
    i.e. metrics of hidden content; it is superseded here by test_collapsed_container_is_a_view_with_ports and
    test_edge_on_container_is_rejected (the MVP emits expanded containers only).
  * test_conflict_resolved_by_matched_context encodes one heuristic as ground truth; it stays, and is complemented by a
    genuinely symmetric three-way case that must become a bank (test_symmetric_three_way_is_a_bank).

Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I6/final
  PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src:/media/lenovo/data2/netlist2schematic/r3/I6 \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I6_final_contract.py
"""
from __future__ import annotations

import random
import xml.etree.ElementTree as ET
from collections import Counter

import pytest

import n2s.place as P
from n2s.drawio import read_drawio, to_drawio
from n2s.netlist import Circuit, Device, parse_netlist
from n2s.pipeline import generate
from n2s.recognize import recognize

TRI = """* three MOS sharing a tail + clean second stage
M1 o1 va t 0 nmos
M2 o2 vb t 0 nmos
M3 o3 vc t 0 nmos
M4 t vbn 0 0 nmos
R1 vdd o1 10k
R2 vdd o2 10k
R3 vdd o3 10k
M5 p1 o1 t2 0 nmos
M6 p2 o2 t2 0 nmos
M7 t2 vbn 0 0 nmos
M8 p1 p1 vdd vdd pmos
M9 p2 p1 vdd vdd pmos
.end"""

# genuinely symmetric three-input stage: no context distinguishes any pairing -> bank (no hard symmetry)
TRI3 = """* symmetric three-input stage
M1 o1 va t 0 nmos
M2 o2 vb t 0 nmos
M3 o3 vc t 0 nmos
M4 t vbn 0 0 nmos
R1 vdd o1 10k
R2 vdd o2 10k
R3 vdd o3 10k
.end"""

# ag0007-like: two interleaved input pairs on one tail (gates VIN1, VIN1, VIN2, VIN2)
QUAD = """* split input pair, two output branches per input
M8 a1 vin1 t 0 nmos
M9 a2 vin1 t 0 nmos
M10 b1 vin2 t 0 nmos
M11 b2 vin2 t 0 nmos
M12 t vb3 0 0 nmos
R1 vdd a1 10k
R2 vdd a2 10k
R3 vdd b1 10k
R4 vdd b2 10k
.end"""

# ag0080-like StrongARM input stage: input pair and cross-coupled pair on the same clocked tail
LATCH = """* strongarm-type: input pair M2/M3 and cross-coupled M8/M9 share net14, clocked tail M0
M0 net14 clk vdd vdd pmos
M2 out1 vin1 net14 vdd pmos
M3 out2 vin2 net14 vdd pmos
M8 x22 x12 net14 vdd pmos
M9 x12 x22 net14 vdd pmos
M4 out1 clk 0 0 nmos
M5 out2 clk 0 0 nmos
M6 x22 out1 0 0 nmos
M7 x12 out2 0 0 nmos
.end"""

# ag0134-like DDA input quad: two BJT pairs on one emitter node, collectors cross-tied
DDA = """* differential difference input quad
Q4 c34 vin1 e17 npn
Q5 c24 vin2 e17 npn
Q2 c34 fb2 e17 npn
Q3 c24 fb3 e17 npn
Q6 e17 vbq 0 npn
L0 vcc c34 1u
L1 vcc c24 1u
Q10 vcc c24 fb2 npn
Q11 vcc c34 fb3 npn
R4 fb2 0 1k
R5 fb3 0 1k
.end"""

BIAS_AMP = """* bias generator + two-stage amplifier
I1 n10 0 10u
M8 n10 n10 vdd vdd pmos
M9 vbn n10 vdd vdd pmos
M10 vbn vbn 0 0 nmos
M1 n1 vinp tail 0 nmos
M2 n2 vinn tail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 tail vbn 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbn 0 0 nmos
Cc n2 vout 1p
.end"""

LDO = """* LDO: VIN is the regulator's supply input
MP VOUT ng VIN VIN pmos
M3 n1 n1 VIN VIN pmos
M4 ng n1 VIN VIN pmos
M1 n1 VFB tail 0 nmos
M2 ng VREF tail 0 nmos
M5 tail VB 0 0 nmos
M6 pb pb VIN VIN pmos
M7 VB pb VIN VIN pmos
M8 VB VB 0 0 nmos
I1 pb 0 5u
R1 VOUT VFB 100k
R2 VFB 0 100k
CL VOUT 0 1u
.end"""

# real tails that a naive 'sources and bulks only' supply rule would kill
BODY_TIED_PMOS_PAIR = """* PMOS pair in its own well: bulks tied to the common source, PMOS tail
M0 cs vbp vdd vdd pmos
M1 o1 inp cs cs pmos
M2 o2 inn cs cs pmos
M3 o1 o1 0 0 nmos
M4 o2 o1 0 0 nmos
.end"""

RES_TAIL_PAIR = """* NMOS pair with a resistor tail
M1 o1 inp cs 0 nmos
M2 o2 inn cs 0 nmos
RT cs 0 5k
R1 vdd o1 10k
R2 vdd o2 10k
.end"""

# external bias pin with a non-bias name ('q7') on the tail and the output current source
EXT_BIAS = """* external bias pin q7 (name gives no hint)
M1 n1 inp tail 0 nmos
M2 n2 inn tail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 tail q7 0 0 nmos
M6 out n2 vdd vdd pmos
M7 out q7 0 0 nmos
.end"""

HIER_P = """* hierarchical with instance parameters
.subckt ota inp inn out vbn
M1 n1 inp tail 0 nmos
M2 out inn tail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 out n1 vdd vdd pmos
M5 tail vbn 0 0 nmos
.ends
.subckt bias vbn
I1 vdd vbn 10u
M8 vbn vbn 0 0 nmos
.ends
XB vbn bias
X1 a b o1 vbn ota m=2
X2 o1 c o2 vbn ota
.end"""


def _c(txt, name="c"):
    return parse_netlist(txt, name)


def _pairs(st):
    return {tuple(sorted(p)) for p in st.sym_pairs}


def _status(st, kind_filter=None):
    cands = getattr(st, "candidates", None)
    assert cands is not None, "Structures has no candidate list (status / margin / reason)"
    return {tuple(sorted(k.devices)): k for k in cands if kind_filter is None or k.kind in kind_filter}


# ------------------------------------------------------------------------------------------- A. joint selection
def test_tri_joint_selection_by_net_mirror_agreement():
    """isolated per-seed support is 1/1/1 for the three stage-1 seeds (reviewer check B); only the agreement of
    (M1,M2)'s mirror map (o1<->o2) with the accepted second stage (M5,M6) separates it"""
    st = recognize(_c(TRI, "tri"))
    stage1 = sorted(tuple(sorted((a, b))) for a, b, _ in st.diff_pairs if {a, b} <= {"M1", "M2", "M3"})
    assert stage1 == [("M1", "M2")], f"stage-1 pairs {stage1}"
    cs = _status(st, ("diff", "diff_pair"))
    for k in (("M1", "M3"), ("M2", "M3")):
        assert cs[k].status == "rejected" and cs[k].reason, f"{k} not recorded as a rejected alternative with a reason"
    m = cs[("M1", "M2")].margin
    assert 0.0 < m < float("inf"), f"accepted (M1,M2) carries no finite margin score: {m}"


def test_symmetric_three_way_is_a_bank():
    st = recognize(_c(TRI3, "tri3"))
    assert not any({a, b} <= {"M1", "M2", "M3"} for a, b, _ in st.diff_pairs), st.diff_pairs
    assert not any(set(p) & {"M1", "M2", "M3"} for p in st.sym_pairs), f"hard symmetry on an undecidable 3-way node {st.sym_pairs}"
    banks = getattr(st, "banks", None)
    assert banks and any(set(b["devices"]) >= {"M1", "M2", "M3"} for b in banks), f"no bank structure: {banks}"


def test_interleaved_quad_is_one_multi_pair():
    st = recognize(_c(QUAD, "quad"))
    comp = [x for x in getattr(st, "composites", []) if x["kind"] == "multi_pair"]
    assert len(comp) == 1, f"composites {getattr(st, 'composites', None)}"
    gate = {"M8": "vin1", "M9": "vin1", "M10": "vin2", "M11": "vin2"}
    for a, b in comp[0]["pairs"]:
        assert {gate[a], gate[b]} == {"vin1", "vin2"}, f"pair {a},{b} does not pair the two inputs"


def test_strongarm_input_and_cross_coupled_pairs_both_accepted():
    st = recognize(_c(LATCH, "latch"))
    pairs = _pairs(st)
    assert ("M2", "M3") in pairs and ("M8", "M9") in pairs, pairs
    assert any(x["kind"] == "latch" for x in getattr(st, "composites", [])), getattr(st, "composites", None)


def test_dda_quad_pairs_inputs_with_inputs():
    st = recognize(_c(DDA, "dda"))
    pairs = _pairs(st)
    assert ("Q4", "Q5") in pairs and ("Q2", "Q3") in pairs, pairs
    assert not pairs & {("Q3", "Q4"), ("Q2", "Q5")}, f"input paired with a feedback device: {pairs}"


@pytest.mark.parametrize("txt", [TRI, TRI3, QUAD, LATCH, DDA, LDO, BIAS_AMP])
def test_structures_hold_accepted_items_only(txt):
    st = recognize(_c(txt))
    use = Counter(d for p in st.sym_pairs for d in p)
    assert all(v == 1 for v in use.values()), f"sym_pairs give a device several partners: {st.sym_pairs}"
    use = Counter(d for a, b, _ in st.diff_pairs for d in (a, b))
    assert all(v == 1 for v in use.values()), f"diff_pairs overlap: {st.diff_pairs}"
    assert len(st.tails) == len(set(st.tails)), st.tails


def test_llm_symmetry_pairs_obey_one_partner():
    from n2s.agent import intent_to_plan, validate_intent
    c = _c(TRI, "tri")
    st = recognize(c)
    it = validate_intent({"symmetry_pairs": [["M1", "M2"], ["M1", "M3"], ["M5", "M6"]]}, c)
    _, st2, _ = intent_to_plan(it, c, st)
    use = Counter(d for p in st2.sym_pairs for d in p)
    assert all(v == 1 for v in use.values()), f"LLM/rule pair union gives several partners: {st2.sym_pairs}"


# ------------------------------------------------------------------------------------------- B. net roles
def test_supply_input_is_a_named_supply_domain():
    c = _c(LDO, "ldo")
    st = recognize(c)
    roles = getattr(st, "net_roles", None)
    assert roles and roles["VIN"].role == "supply", f"net roles {roles}"
    assert 0.0 <= roles["VIN"].confidence <= 1.0
    assert not [p for p in st.diff_pairs if p[2] == "VIN"], st.diff_pairs


@pytest.mark.parametrize("txt,pair", [(BODY_TIED_PMOS_PAIR, ("M1", "M2")), (RES_TAIL_PAIR, ("M1", "M2"))])
def test_real_tails_survive_rail_inference(txt, pair):
    st = recognize(_c(txt))
    assert pair in {tuple(sorted((a, b))) for a, b, _ in st.diff_pairs}, f"real tail lost: {st.diff_pairs}"


def test_external_bias_pin_role_from_structures():
    st = recognize(_c(EXT_BIAS, "eb"))
    roles = getattr(st, "net_roles", None)
    assert roles and roles["q7"].role == "bias", f"q7 gates the tail and the output current source: {roles and roles.get('q7')}"
    assert roles["inp"].role == "signal_in" and roles["inn"].role == "signal_in"


def _rename(c, seed=0):
    rng = random.Random(seed)
    nets = [n for n in c.nets() if n not in ("0", "vdd", "VIN")]
    rng.shuffle(nets)
    nren = {n: f"q{i}" for i, n in enumerate(nets)}
    nren.update({"0": "0", "vdd": "vdd", "VIN": "VIN"})
    dren = {d.name: f"{d.name[0]}z{i}" for i, d in enumerate(sorted(c.devices, key=lambda d: rng.random()))}
    devs = [Device(dren[d.name], d.kind, {r: nren[x] for r, x in d.pins.items()}, d.model, dict(d.params)) for d in c.devices]
    rng.shuffle(devs)
    return Circuit(c.name + "_r", devs), {v: k for k, v in dren.items()}


@pytest.mark.parametrize("txt", [TRI, BIAS_AMP, LDO, QUAD, LATCH])
def test_recognition_and_hierarchy_invariant_to_renaming(txt):
    from n2s.hierarchy import build_hierarchy
    c = _c(txt)
    c2, back = _rename(c)
    st, st2 = recognize(c), recognize(c2)
    assert _pairs(st) == {tuple(sorted(back[x] for x in p)) for p in st2.sym_pairs}
    h, h2 = build_hierarchy(c, st), build_hierarchy(c2, st2)
    s1 = sorted((n.role, tuple(sorted(n.devices))) for n in h.walk() if n.kind == "stage")
    s2 = sorted((n.role, tuple(sorted(back[x] for x in n.devices))) for n in h2.walk() if n.kind == "stage")
    assert s1 == s2


# ------------------------------------------------------------------------------------------- C. hierarchy
def test_stage_hierarchy_bias_amp():
    from n2s.hierarchy import build_hierarchy
    c = _c(BIAS_AMP, "ba")
    h = build_hierarchy(c, recognize(c))
    stages = {n.role: set(n.devices) for n in h.walk() if n.kind == "stage"}
    assert stages.get("bias") == {"I1", "M8", "M9", "M10"}, stages
    assert stages.get("input") == {"M1", "M2", "M3", "M4", "M5"}, stages
    assert stages.get("output") == {"M6", "M7"}, stages
    rel = {(r.kind, r.device) for r in h.relations}
    assert ("compensation", "Cc") in rel, f"Miller cap must be a parent-level compensation relation: {h.relations}"
    assert any(r.kind == "bias_distribution" and set(r.devices) >= {"M10", "M5", "M7"} for r in h.relations), \
        "the mirror (M10, M5, M7) spans three stages: it must be an inter-block relation, not an atomic leaf"


def test_feedback_is_an_overlay_not_a_subtree():
    from n2s.hierarchy import build_hierarchy
    c = _c(LDO, "ldo")
    h = build_hierarchy(c, recognize(c))
    assert any((e.src_role, e.dst_role) == ("output", "input") for e in h.signal_flow.feedback), h.signal_flow


def test_flatten_keeps_path_and_instance_parameters():
    c = parse_netlist(HIER_P, "hier", flatten=True, profile="r3")
    d = next(x for x in c.devices if x.name.endswith("M1") and "X1" in x.name)
    # ACCEPTANCE K1 / IR §2.2: path is the complete device identity;
    # hierarchy uses instance-path tuples and typed HInst records.
    assert d.path == ("X1", "M1") and d.name == "/".join(d.path), d.path
    hier = getattr(c, "hierarchy", None)
    assert hier and hier[("X1",)].cell == "ota", hier
    inst = hier[("X1",)]
    assert inst.path == ("X1",) and inst.params_inst["m"] == "2" and str(inst.m) == "2"
    assert d.path in inst.devices and float(d.params["m"].value) == 2


# ------------------------------------------------------------------------------------------- D. placement contract
def test_no_fallback_and_relaxations_reported(monkeypatch):
    calls = []
    orig = P._place_single

    def rec(*a, **k):
        calls.append(k.get("use_symmetry", a[6] if len(a) > 6 else True))
        return orig(*a, **k)
    monkeypatch.setattr(P, "_place_single", rec)
    c = _c(TRI, "tri")
    pl = P.place(c, recognize(c), time_limit=5.0, seed=0)
    assert False not in calls, f"whole-island symmetry fallback still present: {calls}"
    assert getattr(pl, "relaxed", None) == [], f"Placement must report relaxed symmetry groups explicitly: {getattr(pl, 'relaxed', None)}"


def test_label_set_does_not_change_placement():
    """design rule L1: label nets affect routing only, identically for ANCHOR, Rules-BoN and every label control"""
    c = _c(BIAS_AMP, "ba")
    st = recognize(c)
    a = P.place(c, st, time_limit=3.0, seed=0)
    b = P.place(c, st, plan={"label_nets": ["n2", "vout"]}, time_limit=3.0, seed=0)
    assert (a.row, a.col) == (b.row, b.col), "the label set changed the placement (island cut)"


# ------------------------------------------------------------------------------------------- E. draw.io containers
def test_emitted_containers_are_expanded_and_read_back():
    c = _c(BIAS_AMP, "ba")
    sch, st, pl = generate(c, time_limit=5.0)
    xml = to_drawio(sch)
    root = ET.fromstring(xml)
    conts = [x for x in root.iter("mxCell") if "container=1" in (x.get("style") or "")]
    assert conts and all(x.get("collapsed") != "1" for x in conts), "MVP emits expanded stage containers"
    from n2s.extract import extract
    from n2s.graph import equivalent
    ext, _ = extract(read_drawio(xml))
    assert equivalent(c, ext, "strict")


def test_edge_on_container_is_rejected():
    c = _c(BIAS_AMP, "ba")
    sch, _, _ = generate(c, time_limit=5.0)
    root = ET.fromstring(to_drawio(sch))
    rt = root.find(".//root")
    cont = ET.SubElement(rt, "mxCell", {"id": "blk", "value": "input stage", "style": "swimlane;container=1;",
                                        "vertex": "1", "parent": "1"})
    ET.SubElement(cont, "mxGeometry", {"x": "0", "y": "0", "width": "100", "height": "100", "as": "geometry"})
    e = next(x for x in rt.iter("mxCell") if x.get("edge") == "1")
    e.set("target", "blk")
    with pytest.raises(ValueError):
        read_drawio(ET.tostring(root, encoding="unicode"))


def test_collapsed_container_is_a_view_with_ports(tmp_path):
    """S10 replacement: the expanded-only MVP rejects a real collapsed view even when its source graph is retained."""
    from n2s.drawio import cell_index, view_check
    from n2s.extract import extract
    from n2s.graph import equivalent
    c = _c(BIAS_AMP, "ba")
    sch, _, _ = generate(c, time_limit=5.0)
    xml = to_drawio(sch)
    expanded = read_drawio(xml)
    assert equivalent(c, extract(expanded)[0], "strict"), "precondition: source drawing verifies"
    assert view_check(expanded, c)["ok"] is True
    root = ET.fromstring(xml)
    cells = cell_index(root)
    identifier = next(key for key, (_, cell) in cells.items()
                      if "container=1" in cell.get("style", "")
                      and sum(child.get("parent") == key and "n2s=device" in child.get("style", "")
                              for _, child in cells.values()) >= 2)
    member_parents = {key: cell.get("parent") for key, (_, cell) in cells.items()
                      if cell.get("parent") == identifier}
    assert len(member_parents) >= 2
    cells[identifier][1].set("collapsed", "1")
    changed = ET.tostring(root, encoding="unicode")
    assert changed != xml
    (tmp_path / "expanded-source.drawio").write_text(xml)
    (tmp_path / "collapsed-actual-container.drawio").write_text(changed)
    collapsed = read_drawio(changed)
    assert equivalent(c, extract(collapsed)[0], "strict"), "source graph alone cannot approve a hidden view"
    assert {key: (inst.x, inst.y) for key, inst in expanded.insts.items()} == {
        key: (inst.x, inst.y) for key, inst in collapsed.insts.items()}
    changed_cells = cell_index(ET.fromstring(changed))
    assert all(changed_cells[key][1].get("parent") == parent for key, parent in member_parents.items())
    rep = view_check(collapsed, c)
    assert rep["collapsed_containers"] == [identifier] and rep["ok"] is False, rep


# ------------------------------------------------------------------------------------------- G. regression guard
GOLDEN_TRI_HINTS = ("differential pairs: (M1,M2) common source t, (M1,M3) common source t, (M2,M3) common source t, "
                    "(M5,M6) common source t2\ncurrent mirrors: ['M8', 'M9'] (diode M8)\ncascode stacks (lower,upper): "
                    "(M4,M1), (M4,M2), (M4,M3), (M7,M5), (M7,M6)\ncandidate symmetric pairs: (M1,M2), (M1,M3), (M2,M3), "
                    "(M5,M6), (M8,M9), (R1,R2)\nrails: vdd, 0")


def test_legacy_hint_text_frozen():
    """agent._hints feeds the planner/critic prompts whose text keys the LLM cache (llm._key): the prompt hints must
    come from a frozen legacy recognizer, otherwise every cached ANCHOR intent is invalidated."""
    from n2s.agent import _hints
    try:
        from n2s.recognize_legacy import recognize as legacy
    except ImportError:
        legacy = recognize       # HEAD: the current recognizer IS the legacy one
    c = _c(TRI, "tri")
    assert _hints(c, legacy(c)) == GOLDEN_TRI_HINTS
