"""I6 -- conflict-resolved structure recognition, functional hierarchy, hierarchical draw.io output.

Every test asserts the CORRECT behaviour and therefore FAILS on the round-2 code (HEAD 6ca9248):

* recognize.recognize() enumerates differential pairs pairwise with no mutual exclusion (the `used_dp` set at
  recognize.py:93/105 is filled but never read), so three same-type MOS on one tail give three pairs; the seeds all
  enter `sym` (recognize.py:157-162) and the tail is appended once per pair (recognize.py:138-141).
* place.symmetry_groups() merges every pair that shares a non-rail net into ONE axis group (place.py:126-133), so the
  hard constraints x[a]+x[b]=A2, r[a]=r[b] (place.py:210-215) force two partners of a shared device onto the same slot
  -> AllDifferent (place.py:172) is violated -> INFEASIBLE -> _place_single silently re-solves the WHOLE island with
  use_symmetry=False (place.py:333-335), dropping every valid pair and the tail-on-axis cost as well; the returned
  Placement reports status OPTIMAL and carries no trace of the relaxation.
* place.island_split() is a connected-components cut on name-classified nets (place.py:408-441): the partition
  changes when nets are renamed and can tear a recognized current mirror / bias branch apart.
* netlist.flatten_circuit() keeps no instance tree (netlist.py:346-369); drawio.to_drawio() emits every cell with
  parent="1" (drawio.py:67,87,94,110) and drawio.read_drawio() ignores `parent` (drawio.py:182-215), so a grouped /
  collapsed draw.io container (the natural carrier of an expandable functional hierarchy) is mis-read.

Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I6
  PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I6_hierarchy_recognition.py
"""
from __future__ import annotations

import copy
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import replace

import pytest

import n2s.place as P
from n2s import datasets as D
from n2s.drawio import cell_index, read_drawio, to_drawio
from n2s.extract import extract
from n2s.graph import equivalent
from n2s.metrics import readability
from n2s.netlist import parse_netlist
from n2s.pipeline import generate
from n2s.place import island_split, place, symmetry_groups
from n2s.recognize import recognize

# ---------------------------------------------------------------------------------------------- circuits
# Stage 1: three same-type NMOS share the tail t (e.g. a 3-input summing / offset-trim input stage).
# Stage 2: a clean differential pair M5/M6 with mirror load M8/M9 and its own tail M7, driven by o1/o2.
# The matched context (o1/o2 -> M5/M6, R1/R2) makes (M1, M2) the differential pair; M3 is an extra input branch.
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

# bias generator (I1, M8, M9, M10) + two-stage Miller amplifier, connected only through vbn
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

HIER = """* hierarchical: bias cell + two OTA instances in cascade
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
X1 a b o1 vbn ota
X2 o1 c o2 vbn ota
.end"""


# LDO: VIN is the regulator's SUPPLY input (all PMOS sources and bulks on it) but is not in SUPPLY_NAMES, so the
# recognizer treats it as a signal net shared by the PMOS sources -> spurious "differential pairs" (MP,M4), (MP,M7),
# (M4,M7) with common source VIN (85% of all diff-pair conflicts over AnalogGenie are of this kind, see I6 report).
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


@pytest.fixture(scope="module")
def tri():
    return parse_netlist(TRI, "tri")


def test_supply_role_net_is_not_a_tail():
    """VIN carries the sources AND bulks of every PMOS and drives no gate: it is a supply rail by topology."""
    c = parse_netlist(LDO, "ldo")
    st = recognize(c)
    bad = [p for p in st.diff_pairs if p[2] == "VIN"]
    assert not bad, f"PMOS on the supply input VIN reported as differential pairs: {bad}"


def test_supply_role_net_is_not_cut_as_an_input_label():
    """island_split classifies nets by name (VIN -> 'in') and cuts the LDO's supply input into net labels"""
    c = parse_netlist(LDO, "ldo")
    parts, auto = island_split(c)
    assert "VIN" not in auto, f"supply input VIN drawn as an input-net label and used to cut islands: islands={parts}, auto={auto}"


# ---------------------------------------------------------------------------------------------- A. recognition
def test_shared_tail_diff_pairs_are_mutually_exclusive(tri):
    st = recognize(tri)
    use = Counter(d for a, b, _ in st.diff_pairs for d in (a, b))
    multi = {d: k for d, k in use.items() if k > 1}
    assert not multi, f"devices claimed by several differential pairs {multi}; diff_pairs={st.diff_pairs}"


def test_symmetry_pairs_form_a_matching(tri):
    """each device has at most one mirror partner -- otherwise the hard symmetry model is infeasible"""
    st = recognize(tri)
    use = Counter(d for p in st.sym_pairs for d in p)
    multi = {d: k for d, k in use.items() if k > 1}
    assert not multi, f"devices in several symmetric pairs {multi}; sym_pairs={st.sym_pairs}"


def test_conflict_resolved_by_matched_context(tri):
    """(M1, M2) drive the matched second stage (M5/M6) and matched loads (R1/R2); (M1, M3)/(M2, M3) do not."""
    st = recognize(tri)
    stage1 = [tuple(sorted((a, b))) for a, b, _ in st.diff_pairs if {a, b} <= {"M1", "M2", "M3"}]
    assert stage1 == [("M1", "M2")], f"selected stage-1 pair(s) {stage1}; expected exactly [('M1', 'M2')]"


def test_tails_listed_once(tri):
    st = recognize(tri)
    assert len(st.tails) == len(set(st.tails)), f"duplicated tails {st.tails}"


def test_tail_to_pair_is_not_a_cascode(tri):
    """a tail transistor whose drain is the common source of a pair is not a cascode of each pair device"""
    st = recognize(tri)
    bad = [p for p in st.cascodes if p[0] in ("M4", "M7")]
    assert not bad, f"tail->pair reported as cascode stacks: {bad}"


def test_recognizer_reports_confidence_and_rejected_alternatives(tri):
    st = recognize(tri)
    cands = getattr(st, "candidates", None)
    assert cands is not None, "Structures exposes no scored candidate list (no confidence, no conflict record)"
    rejected = [k for k in cands if getattr(k, "status", None) == "rejected" or (isinstance(k, dict) and k.get("status") == "rejected")]
    assert rejected, "the competing pairs (M1,M3)/(M2,M3) are not recorded as rejected alternatives"
    for k in cands:
        conf = getattr(k, "confidence", None) if not isinstance(k, dict) else k.get("confidence")
        assert conf is not None and 0.0 <= conf <= 1.0, f"candidate without confidence in [0,1]: {k}"


def test_symmetry_groups_have_one_partner_per_device(tri):
    st = recognize(tri)
    groups, _ = symmetry_groups(st, tri)
    for g in groups:
        use = Counter(d for p in g for d in p)
        multi = {d: k for d, k in use.items() if k > 1}
        assert not multi, f"axis group {g} assigns several partners to {multi} -> hard model infeasible"


# ---------------------------------------------------------------------------------------------- B. placement
def test_no_silent_whole_island_symmetry_fallback(tri, monkeypatch):
    calls = []
    orig = P._place_single

    def rec(c, st=None, plan=None, time_limit=10.0, seed=0, use_symmetry=True, use_rows=True, workers=4):
        calls.append(use_symmetry)
        return orig(c, st, plan, time_limit, seed, use_symmetry, use_rows, workers)

    monkeypatch.setattr(P, "_place_single", rec)
    pl = place(tri, recognize(tri), time_limit=5.0, seed=0)
    assert False not in calls, (f"_place_single was re-run with use_symmetry=False (calls={calls}); every symmetric pair "
                                f"of the island was dropped, placement status still reads {pl.status!r}")


def test_valid_pairs_keep_mirror_symmetry_and_tail_on_axis(tri):
    pl = place(tri, recognize(tri), time_limit=5.0, seed=0)
    problems = []
    for a, b in (("M5", "M6"), ("M8", "M9")):
        if pl.row[a] != pl.row[b]:
            problems.append(f"{a}/{b} not on one row ({pl.row[a]} vs {pl.row[b]})")
        if pl.flipH.get(a) == pl.flipH.get(b):
            problems.append(f"{a}/{b} not mirrored (flipH {pl.flipH.get(a)}/{pl.flipH.get(b)})")
    if 2 * pl.col["M7"] != pl.col["M5"] + pl.col["M6"]:
        problems.append(f"tail M7 off the M5/M6 axis (cols M5={pl.col['M5']} M6={pl.col['M6']} M7={pl.col['M7']})")
    assert not problems, "; ".join(problems)


# ---------------------------------------------------------------------------------------------- C. partition
def test_islands_invariant_to_net_renaming():
    c = parse_netlist(BIAS_AMP, "ba")
    named, _ = island_split(c)
    an = D.anonymize({"id": "ba", "circuit": c, "source": "t"}, 0)
    anon, _ = island_split(an["circuit"])
    key = lambda parts: sorted(tuple(sorted(p)) for p in parts)  # noqa: E731
    # C-anon intentionally renames devices as well as nets. Compare the same
    # identities through its recorded bijection, not raw Cc versus C1 names.
    back = {new: old for old, new in an["dev_rename"].items()}
    restored = [[back[d] for d in part] for part in anon]
    assert key(named) == key(restored), (key(named), key(restored))
    net_only = copy.deepcopy(c)
    for device in net_only.devices:
        device.pins = {role: an["net_rename"].get(net, net) for role, net in device.pins.items()}
    renamed_parts, _ = island_split(net_only)
    assert key(named) == key(renamed_parts)

    # Avoid a vacuous one-island control: carry semantic roles through the
    # bijection and compare the three nontrivial functional leaves too.
    from n2s.hierarchy import build_hierarchy
    from n2s.roles import RoleMap
    roles = recognize(c).roles
    rename = an["net_rename"]
    mapped_roles = RoleMap(roles.mode, {rename.get(n, n): replace(r, net=rename.get(n, n))
                                      for n, r in roles.roles.items()}, roles.calibrated)
    original = build_hierarchy(c, recognize(c, roles=roles), roles=roles)
    renamed = build_hierarchy(an["circuit"], recognize(an["circuit"], roles=mapped_roles), roles=mapped_roles)
    leaves = key([n.devices for n in original.leaves()])
    assert leaves == key([{"I1", "M8", "M9", "M10"}, {"M1", "M2", "M3", "M4", "M5"}, {"M6", "M7"}])
    assert leaves == key([[back[d] for d in n.devices] for n in renamed.leaves()])


def test_islands_do_not_tear_bias_branch_apart():
    c = parse_netlist(BIAS_AMP, "ba")
    parts, auto = island_split(c)
    where = {d: i for i, p in enumerate(parts) for d in p}
    assert where["M10"] == where["M9"], (f"M10 (diode load of the bias branch M9) is drawn as a separate island; "
                                         f"islands={parts}, auto labels={auto}")


# ---------------------------------------------------------------------------------------------- D. hierarchy
def test_flatten_keeps_instance_hierarchy():
    c = parse_netlist(HIER, "hier", flatten=True)
    tree = getattr(c, "hierarchy", None)
    paths = {d.name: getattr(d, "path", None) for d in c.devices}
    assert tree is not None or all(p is not None for p in paths.values()), (
        f"flattening discards the instance tree (devices only carry prefixed names {sorted(paths)[:4]}...; "
        f"subckts kept={list(c.subckts)})")


def test_drawio_output_carries_functional_containers(tmp_path):
    c = parse_netlist(BIAS_AMP, "ba")
    sch, st, pl = generate(c, time_limit=5.0)
    xml = to_drawio(sch)
    (tmp_path / "source.drawio").write_text(xml)
    assert equivalent(c, extract(read_drawio(xml))[0], "strict"), "precondition: actual saved source verifies"
    root = ET.fromstring(xml)
    cells = {identifier: cell for identifier, (_, cell) in cell_index(root).items()}
    containers = {i for i, x in cells.items() if "container=1" in (x.get("style") or "") or "group" in (x.get("style") or "")}
    assert containers, "no group/container cells: the drawing has no expandable functional hierarchy"
    par = {d: cells[f"dev_{d}"].get("parent") for d in ("M1", "M2", "M8", "M9")}
    assert par["M1"] == par["M2"] and par["M1"] in containers, f"input pair not inside one functional container: {par}"
    assert par["M8"] == par["M9"] and par["M8"] in containers and par["M8"] != par["M1"], par


def _group(xml: str, dev_ids, gid="grp_in", collapsed=False):
    """Wrap the given device cells (and the wires running only between them) into a draw.io container, with
    parent-relative child geometry exactly as draw.io stores it. The rendered drawing is unchanged."""
    root = ET.fromstring(xml)
    rt = root.find(".//root")
    # IDs/data live on object holders; parent/style/geometry on their mxCell.
    byid = {identifier: cell for identifier, (_, cell) in cell_index(root).items()}
    cells = list(byid.values())
    geos = [byid[i].find("mxGeometry") for i in dev_ids]
    gx = min(float(g.get("x")) for g in geos) - 10
    gy = min(float(g.get("y")) for g in geos) - 10
    gw = max(float(g.get("x")) + float(g.get("width")) for g in geos) - gx + 10
    gh = max(float(g.get("y")) + float(g.get("height")) for g in geos) - gy + 10
    cont = ET.Element("mxCell", {"id": gid, "value": "input stage", "style": "swimlane;container=1;collapsible=1;",
                                 "vertex": "1", "parent": "1"})
    if collapsed:
        cont.set("collapsed", "1")
    g = ET.SubElement(cont, "mxGeometry", {"x": str(gx), "y": str(gy), "width": str(gw), "height": str(gh), "as": "geometry"})
    if collapsed:
        ET.SubElement(g, "mxRectangle", {"x": str(gx), "y": str(gy), "width": "120", "height": "30", "as": "alternateBounds"})
    rt.insert(2, cont)
    members = set(dev_ids)
    for i in dev_ids:
        geo = byid[i].find("mxGeometry")
        byid[i].set("parent", gid)
        geo.set("x", str(float(geo.get("x")) - gx))
        geo.set("y", str(float(geo.get("y")) - gy))
    for c in cells:
        if c.get("edge") == "1" and c.get("source") in members and c.get("target") in members:
            c.set("parent", gid)
            for p in c.iter("mxPoint"):
                p.set("x", str(float(p.get("x")) - gx))
                p.set("y", str(float(p.get("y")) - gy))
    return ET.tostring(root, encoding="unicode")


@pytest.mark.parametrize("collapsed", [False, pytest.param(True, marks=pytest.mark.skip(
    reason="Retired by tests/round3/ACCEPTANCE.md S10; replacements: test_I6_final_contract.py::"
           "test_collapsed_container_is_a_view_with_ports and ::test_edge_on_container_is_rejected"))])
def test_grouped_drawio_reads_back_identically(collapsed, tmp_path):
    from n2s.config import profile
    cfg = replace(profile("r3"), containers="off")
    c = parse_netlist(BIAS_AMP, "ba", profile="r3")
    sch, st, pl = generate(c, time_limit=5.0, cfg=cfg)
    flat_xml = to_drawio(sch, cfg=cfg)
    a = read_drawio(flat_xml)
    ext_a, _ = extract(a)
    assert not a.containers, "the expanded-group fixture starts from a genuinely flat drawing"
    assert equivalent(c, ext_a, "strict"), "precondition: ungrouped drawing verifies"
    grp_xml = _group(flat_xml, ["dev_M1", "dev_M2", "dev_M5"], collapsed=collapsed)
    assert grp_xml != flat_xml
    (tmp_path / "source.drawio").write_text(flat_xml)
    (tmp_path / "expanded-group.drawio").write_text(grp_xml)
    b = read_drawio(grp_xml)
    ext_b, _ = extract(b)
    assert {k: (v.x, v.y) for k, v in a.insts.items()} == {k: (v.x, v.y) for k, v in b.insts.items()}
    assert [w.pts for w in a.wires] == [w.pts for w in b.wires]
    ra, rb = readability(a), readability(b)
    diff = {k: (ra[k], rb[k]) for k in ("crossings", "bends", "symbol_overlaps", "wire_through_symbol", "oblique_segments")
            if k in ra and ra[k] != rb.get(k)}
    assert equivalent(c, ext_b, "strict") and not diff, (
        f"grouping cells into a {'collapsed ' if collapsed else ''}container (visually identical drawing) changes the "
        f"read-back: equivalent={equivalent(c, ext_b, 'strict')}, metric changes={diff}")
