"""I6 final design, review-2 contract (refine-logs/round3/I6_design.md, sections 3 and 4).

Complements test_I6_hierarchy_recognition.py (analysis stage) and test_I6_final_contract.py (first final design).
Every test asserts behaviour the final design requires and FAILS on the round-2 code (HEAD 6ca9248). The groups map
to the review-2 must-fix items:
  A  roles (must-fix 2): explicit RoleMap that survives worker threads; stimulus / unvalued sources, bulk-only nets and
     passive output hubs are not rails
  B  k-way nodes (must-fix 1): the losing device of an odd node is recorded on the composite
  C  symmetry semantics (must-fix 3): budget exhaustion and out-of-range plan targets never drop hard symmetry;
     symmetric pairs stay mirrored after column compaction
  D  hierarchy (must-fix 4): block-size control; one owner per device (compensation at the design level)
  E  containers and read-back (must-fix 5): disjoint containers holding only their members; boundary port cells bound by
     name (quotient check); <object>-wrapped cells; free text is an annotation; parent-relative edge waypoints
  F  placement reuse (must-fix 9): the cache solves once per (partition, seed), never per label set

Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I6/final2
  PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src /media/lenovo/data2/anaconda3/envs/n2s/bin/python \
      -m pytest -q test_I6_review2_contract.py
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest

import n2s.place as P
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.graph import equivalent
from n2s.metrics import readability
from n2s.netlist import parse_netlist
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

LDO1 = """* LDO: VIN1 is the regulator's supply input (name class 'in')
MP VOUT ng VIN1 VIN1 pmos
M3 n1 n1 VIN1 VIN1 pmos
M4 ng n1 VIN1 VIN1 pmos
M1 n1 VFB tail 0 nmos
M2 ng VREF tail 0 nmos
M5 tail VB 0 0 nmos
M6 pb pb VIN1 VIN1 pmos
M7 VB pb VIN1 VIN1 pmos
M8 VB VB 0 0 nmos
I1 pb 0 5u
R1 VOUT VFB 100k
R2 VFB 0 100k
CL VOUT 0 1u
.end"""

CE_AMP = """* common-emitter stage driven by a signal source
V1 vcc 0 12
V2 v_signal 0 SINE(0 10m 1k)
C1 v_signal b 10u
R1 vcc b 47k
R2 b 0 10k
Q1 c b e npn
RC vcc c 4.7k
RE e 0 1k
.end"""

WELL = """* PMOS pair whose bulks go to a net that only ties bulks
M0 cs vbp vdd vdd pmos
M1 o1 inp cs nw pmos
M2 o2 inn cs nw pmos
M3 o1 o1 0 0 nmos
M4 o2 o1 0 0 nmos
.end"""

NOSUP = """* no declared supply: resistor-loaded NMOS pair (ag0099-like VOUT nets)
M1 VOUT1 inp t 0 nmos
M2 VOUT2 inn t 0 nmos
M3 t vb 0 0 nmos
R1 n9 VOUT1 10k
R2 n9 VOUT2 10k
R3 VOUT1 0 100k
R4 VOUT2 0 100k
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

# a 24-resistor string is one channel-connected stage; its taps gate a differential pair
LADDER = "* resistor string biasing a pair\n" + "\n".join(
    f"R{i} {'vdd' if i == 1 else f'n{i - 1}'} {'0' if i == 24 else f'n{i}'} 1k" for i in range(1, 25)) + """
M1 o1 n12 t 0 nmos
M2 o2 n13 t 0 nmos
M3 t vb 0 0 nmos
R25 vdd o1 10k
R26 vdd o2 10k
.end"""


def _c(txt, name="c"):
    return parse_netlist(txt, name)


def _pairs(st):
    return {tuple(sorted(p)) for p in st.sym_pairs}


def _need(mod, attr):
    try:
        m = __import__(mod, fromlist=[attr])
        return getattr(m, attr)
    except (ImportError, AttributeError) as e:
        pytest.fail(f"{mod}.{attr} is required by the design: {e!r}")


def _role(st, net):
    roles = getattr(st, "net_roles", None)
    if not roles:
        pytest.fail("Structures.net_roles is missing")
    r = roles.get(net)
    return getattr(r, "role", r)


# ------------------------------------------------------------------------------------------------ A. roles
def test_rolemap_is_explicit_and_survives_worker_threads():
    """netlist.rail_context is a ContextVar: ThreadPoolExecutor workers do not inherit it (r3/I6/final2/faults_I6r.out:
    1 pair in the main thread, 4 in a worker). Roles must be an explicit argument."""
    infer_roles = _need("n2s.roles", "infer_roles")
    c = _c(LDO1, "ldo1")
    rm = infer_roles(c)
    assert rm.role("VIN1") == "supply", rm.role("VIN1")
    main = recognize(c, roles=rm)
    with ThreadPoolExecutor(2) as ex:
        other = ex.submit(lambda: recognize(c, roles=rm)).result()
    assert _pairs(main) == _pairs(other), (_pairs(main), _pairs(other))
    assert not [p for p in main.diff_pairs if p[2] == "VIN1"], main.diff_pairs


def test_stimulus_source_is_not_a_rail():
    st = recognize(_c(CE_AMP, "ce"))
    assert _role(st, "vcc") == "supply"
    assert _role(st, "v_signal") not in ("supply", "ground"), _role(st, "v_signal")


def test_bulk_only_net_is_a_body_net_not_a_supply_domain():
    st = recognize(_c(WELL, "well"))
    assert _role(st, "nw") == "body", _role(st, "nw")
    assert ("M1", "M2") in {tuple(sorted((a, b))) for a, b, _ in st.diff_pairs}, st.diff_pairs


def test_passive_output_hub_is_not_a_rail():
    """rule R4 (passive hub) is removed: it made VOUT/IOUT nets rails (16 'out'-class nets in AnalogGenie with declared
    rails, 248 unnamed rails in name-free mode; r3/I6/final2/rails2_I6r.out)"""
    st = recognize(_c(NOSUP, "nosup"))
    for n in ("VOUT1", "VOUT2"):
        assert _role(st, n) not in ("supply", "ground"), (n, _role(st, n))


# ------------------------------------------------------------------------------------------------ B. k-way nodes
def test_losing_device_of_an_odd_node_is_recorded_on_the_composite():
    st = recognize(_c(TRI, "tri"))
    comps = [x for x in (getattr(st, "composites", None) or []) if x.get("node") == "t"]
    assert comps, f"no composite record for node t: {getattr(st, 'composites', None)}"
    assert comps[0].get("extras") == ["M3"], comps[0]


# ------------------------------------------------------------------------------------------------ C. symmetry
def _mirrored(st, pl):
    groups = getattr(st, "axis_groups", None)
    if groups is None:
        pytest.fail("Structures.axis_groups is missing")
    bad = []
    for g in groups:
        sums = {pl.col[a] + pl.col[b] for a, b in g}
        rows_ok = all(pl.row[a] == pl.row[b] for a, b in g)
        if len(sums) != 1 or not rows_ok or any(pl.col[a] == pl.col[b] for a, b in g):
            bad.append((g, [(pl.row[a], pl.col[a], pl.row[b], pl.col[b]) for a, b in g]))
    return bad


def test_budget_exhaustion_keeps_hard_symmetry():
    """the round-2 fallback (place.py L333-335) also fires on UNKNOWN; the design returns the constructive symmetric
    placement of the feasibility lemma instead (r3/I6/final2/symfeas_I6r.out: fix-to-constructive is OPTIMAL on all
    probe circuits, a 0.005 det-s solve is UNKNOWN even with the hint)"""
    c = _c(TRI, "tri")
    st = recognize(c)
    pl = P.place(c, st, time_limit=1e-4, seed=0)
    assert getattr(pl, "relaxed", None) == [], getattr(pl, "relaxed", None)
    assert getattr(pl, "budget_exhausted", None) is not None, "Placement must say whether the budget ran out"
    assert not _mirrored(st, pl)


def test_out_of_range_plan_targets_do_not_disable_symmetry():
    """plan rows/cols slacks have domains [0, R] / [0, C+64] (place.py L262-271): a target outside makes the model
    infeasible and the round-2 fallback drops all symmetry (then raises)."""
    c = _c(BIAS_AMP, "ba")
    st = recognize(c)
    pl = P.place(c, st, plan={"cols": {"M1": 500}, "rows": {"M6": 40}}, time_limit=2.0, seed=0)
    assert getattr(pl, "relaxed", None) == []
    assert not _mirrored(st, pl)


def test_symmetry_survives_column_compaction():
    c = _c(TRI, "tri")
    st = recognize(c)
    pl = P.place(c, st, time_limit=3.0, seed=0)
    assert not _mirrored(st, pl)


# ------------------------------------------------------------------------------------------------ D. hierarchy
def test_block_size_control():
    build_hierarchy = _need("n2s.hierarchy", "build_hierarchy")
    c = _c(LADDER, "ladder")
    h = build_hierarchy(c, recognize(c))
    leaves = [n for n in h.walk() if n.kind == "stage"]
    sizes = sorted(len(n.devices) for n in leaves)
    assert max(sizes) <= 16, f"oversized stage not split: {sizes}"
    small = [n for n in leaves if len(n.devices) <= 2 and n.role != "bias"]
    assert not small, f"tiny stages not merged: {[(n.role, n.devices) for n in small]}"


def test_every_device_has_exactly_one_owner():
    build_hierarchy = _need("n2s.hierarchy", "build_hierarchy")
    c = _c(BIAS_AMP, "ba")
    h = build_hierarchy(c, recognize(c))
    own = Counter(d for n in h.walk() if n.kind == "stage" for d in n.devices)
    assert all(v == 1 for v in own.values()), own
    assert h.owner("Cc").kind == "design", "a compensation capacitor bridging stages belongs to the design level"
    assert set(own) | {"Cc"} == {d.name for d in c.devices}


# ------------------------------------------------------------------------------------------------ E. containers
def _cells(xml):
    """id -> dict(style, parent, vertex, edge, geo(x,y,w,h), value, attrs, cell) with <object>/<UserObject> unwrapped"""
    root = ET.fromstring(xml)
    out = {}
    for el in root.iter():
        if el.tag in ("object", "UserObject"):
            cell = el.find("mxCell")
            cid, val, attrs = el.get("id"), el.get("label", ""), dict(el.attrib)
        elif el.tag == "mxCell":
            cell, cid, val, attrs = el, el.get("id"), el.get("value", ""), dict(el.attrib)
        else:
            continue
        if cid is None or cell is None:
            continue
        g = cell.find("mxGeometry")
        geo = tuple(float(g.get(k, 0)) for k in ("x", "y", "width", "height")) if g is not None else (0, 0, 0, 0)
        out[cid] = {"style": cell.get("style") or "", "parent": cell.get("parent"), "vertex": cell.get("vertex"),
                    "edge": cell.get("edge"), "geo": geo, "value": re.sub(r"<[^>]+>", "", val or "").strip(),
                    "attrs": attrs, "cell": cell}
    return out


def _abs(cells, cid):
    x, y, w, h = cells[cid]["geo"]
    p = cells[cid]["parent"]
    while p in cells and p not in ("0", "1"):
        x, y = x + cells[p]["geo"][0], y + cells[p]["geo"][1]
        p = cells[p]["parent"]
    return x, y, w, h


def _containers(cells):
    return [k for k, v in cells.items() if "container=1" in v["style"]]


def test_containers_are_disjoint_and_hold_only_their_members():
    """contig_saved_I6r.out: on the round-2 ANCHOR drawings the stage boxes overlap in 56/61 (AG-dev) and 60/62
    (AG-test) circuits with >= 2 stages, so containers need placement support (block-wise placement)."""
    c = _c(BIAS_AMP, "ba")
    sch, st, pl = generate(c, time_limit=3.0)
    cells = _cells(to_drawio(sch))
    conts = _containers(cells)
    assert len(conts) >= 2, "stage containers are emitted"
    boxes = {k: _abs(cells, k) for k in conts}
    ks = sorted(boxes)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            ax, ay, aw, ah = boxes[a]
            bx, by_, bw, bh = boxes[b]
            nested = cells[a]["parent"] == b or cells[b]["parent"] == a
            assert nested or not (ax < bx + bw and bx < ax + aw and ay < by_ + bh and by_ < ay + ah), (a, b)
    for k, v in cells.items():
        if v["vertex"] == "1" and "n2s=device" in v["style"]:
            x, y, w, h = _abs(cells, k)
            cx, cy = x + w / 2, y + h / 2
            inside = [b for b, (bx, by_, bw, bh) in boxes.items() if bx <= cx <= bx + bw and by_ <= cy <= by_ + bh]
            owner = v["parent"] if v["parent"] in boxes else None
            assert inside == ([owner] if owner else []), (k, owner, inside)


def test_boundary_ports_bind_every_crossing_net(tmp_path):
    quotient_check = _need("n2s.drawio", "quotient_check")
    build_hierarchy = _need("n2s.hierarchy", "build_hierarchy")
    c = _c(BIAS_AMP, "ba")
    sch, st, pl = generate(c, time_limit=3.0)
    h = build_hierarchy(c, st)
    xml = to_drawio(sch)
    saved = read_drawio(xml)
    assert equivalent(c, extract(saved)[0], "strict"), "precondition: actual saved source verifies"
    # METHOD_V3 §2/§3.3: the selected arrangement may merge whole I6 stages
    # (including satellites). Check the actual final partition and prove it
    # does not split or invent source-stage memberships.
    leaves = [set(n.devices) for n in h.leaves()]
    blocks = [set(block["devices"]) for block in pl.blocks]
    assert set().union(*blocks) == set().union(*leaves)
    for block in blocks:
        contained = [leaf for leaf in leaves if leaf & block]
        assert all(leaf <= block for leaf in contained)
        assert set().union(*contained) == block
    assert len(blocks) < len(leaves), "precondition: fixture exercises a real stage-union/satellite merge"
    rep = quotient_check(saved, c, pl)
    assert rep["ok"], rep
    wrong = quotient_check(saved, c, h)
    assert wrong["ok"] is False and wrong["membership_ok"] is False, wrong
    (tmp_path / "source.drawio").write_text(xml)
    cells = _cells(xml)
    for k in _containers(cells):
        ports = [p for p, v in cells.items() if v["parent"] == k and "n2s=hport" in v["style"]]
        if len(ports) >= 2:
            a, b = ports[:2]
            ca, cb = cells[a], cells[b]
            root = ET.fromstring(xml)
            for el in root.iter():
                eid = el.get("id")
                if eid == a:
                    el.set("label" if el.tag in ("object", "UserObject") else "value", cb["value"])
                elif eid == b:
                    el.set("label" if el.tag in ("object", "UserObject") else "value", ca["value"])
            changed = ET.tostring(root, encoding="unicode")
            mutated = _cells(changed)
            assert ca["value"] != cb["value"]
            assert (mutated[a]["value"], mutated[b]["value"]) == (cb["value"], ca["value"])
            (tmp_path / "swapped-boundary-names.drawio").write_text(changed)
            bad = quotient_check(read_drawio(changed), c, pl)
            assert bad["ok"] is False and bad["binding_ok"] is False, bad
            return
    pytest.fail("no container with two boundary ports")


def test_object_wrapped_cells_keep_id_and_label():
    """draw.io wraps a cell in <object id=.. label=..> as soon as a custom property is added; the round-2 reader keys
    cells by mxCell@id (None here) and takes the label from mxCell@value (absent)."""
    c = _c(BIAS_AMP, "ba")
    sch, _, _ = generate(c, time_limit=2.0)
    root = ET.fromstring(to_drawio(sch))
    rt = root.find(".//root")
    for i, x in enumerate(list(rt)):
        if x.get("id") == "dev_M1":
            obj = ET.Element("object", {"id": "dev_M1", "label": x.get("value") or "", "note": "designer property"})
            x.attrib.pop("id")
            x.attrib.pop("value", None)
            rt.remove(x)
            obj.append(x)
            rt.insert(i, obj)
    s = read_drawio(ET.tostring(root, encoding="unicode"))
    assert "dev_M1" in s.insts and (s.insts["dev_M1"].dev or "").startswith("M1"), \
        {k: v.dev for k, v in s.insts.items() if v.role == "device"}


def test_free_text_is_an_annotation_not_a_net_label():
    """faults_I6r.out (b): a free text 'vinp' touching a vout wire is read as a net label and shorts the nets."""
    c = _c(BIAS_AMP, "ba")
    sch, _, _ = generate(c, time_limit=2.0)
    x0, y0 = next(w for w in sch.wires if w.net == "vout").pts[0]
    root = ET.fromstring(to_drawio(sch))
    rt = root.find(".//root")
    cell = ET.SubElement(rt, "mxCell", {"id": "note1", "value": "vinp", "style": "text;html=1;", "vertex": "1",
                                        "parent": "1"})
    ET.SubElement(cell, "mxGeometry", {"x": str(x0), "y": str(y0 - 20), "width": "60", "height": "20", "as": "geometry"})
    s = read_drawio(ET.tostring(root, encoding="unicode"))
    ext, _ = extract(s)
    assert equivalent(c, ext, "strict"), "a free text annotation changed the extracted connectivity"
    assert "vinp" in (s.meta.get("annotations") or []), s.meta


def _reparent_waypoint_edge(xml, *, preserve_old_origin, nested):
    """Encode the same page geometry under a new parent, optionally making the old fixture's real error."""
    root = ET.fromstring(xml)
    rt = root.find(".//root")
    def origin(identifier):
        if identifier not in byid or identifier in ("0", "1"):
            return (0, 0)
        cell = byid[identifier]
        x, y = origin(cell.get("parent"))
        geo = cell.find("mxGeometry")
        if cell.get("vertex") == "1" and geo is not None:
            x += float(geo.get("x", 0))
            y += float(geo.get("y", 0))
        return x, y

    # Use cells from this mutable tree, preserving their original holders.
    from n2s.drawio import cell_index
    byid = {identifier: cell for identifier, (_, cell) in cell_index(root).items()}
    edge = next(e for e in rt.iter("mxCell") if e.get("edge") == "1" and e.get("source") in byid and e.get("target") in byid
                and byid[e.get("source")].get("vertex") == "1" and byid[e.get("target")].get("vertex") == "1"
                and e.find("mxGeometry/Array") is not None
                and ((origin(e.get("parent")) != (0, 0)) == nested))
    members = [edge.get("source"), edge.get("target")]
    geos = [byid[m].find("mxGeometry") for m in members]
    old = {m: origin(byid[m].get("parent")) for m in members}
    edge_origin = origin(edge.get("parent"))
    X0 = min(float(g.get("x")) + old[m][0] for m, g in zip(members, geos)) - 40
    Y0 = min(float(g.get("y")) + old[m][1] for m, g in zip(members, geos)) - 40
    cont = ET.SubElement(rt, "mxCell", {"id": "blk", "value": "", "style": "swimlane;container=1;startSize=0;",
                                        "vertex": "1", "parent": "1"})
    ET.SubElement(cont, "mxGeometry", {"x": str(X0), "y": str(Y0), "width": "4000", "height": "4000", "as": "geometry"})
    for m, g in zip(members, geos):
        byid[m].set("parent", "blk")
        g.set("x", str(float(g.get("x")) + (old[m][0] if preserve_old_origin else 0) - X0))
        g.set("y", str(float(g.get("y")) + (old[m][1] if preserve_old_origin else 0) - Y0))
    edge.set("parent", "blk")
    for p in edge.iter("mxPoint"):
        p.set("x", str(float(p.get("x", 0)) + (edge_origin[0] if preserve_old_origin else 0) - X0))
        p.set("y", str(float(p.get("y", 0)) + (edge_origin[1] if preserve_old_origin else 0) - Y0))
    return ET.tostring(root, encoding="unicode")


@pytest.mark.parametrize("nested", [False, True], ids=["flat-parent", "existing-nested-parent"])
def test_edge_waypoints_inside_a_container_are_parent_relative(nested, tmp_path):
    from dataclasses import replace
    from n2s.config import profile
    cfg = profile("r3") if nested else replace(profile("r3"), containers="off")
    c = parse_netlist(BIAS_AMP, "ba", profile="r3")
    sch, _, _ = generate(c, time_limit=2.0, cfg=cfg)
    xml = to_drawio(sch, cfg=cfg)
    a = read_drawio(xml)
    assert equivalent(c, extract(a)[0], "strict"), "precondition: source drawing verifies"
    changed = _reparent_waypoint_edge(xml, preserve_old_origin=True, nested=nested)
    assert changed != xml
    (tmp_path / "source.drawio").write_text(xml)
    (tmp_path / "reparented.drawio").write_text(changed)
    b = read_drawio(changed)
    assert {k: (v.x, v.y) for k, v in a.insts.items()} == {k: (v.x, v.y) for k, v in b.insts.items()}
    assert [w.pts for w in a.wires] == [w.pts for w in b.wires]
    ra, rb = readability(a), readability(b)
    diff = {k: (ra[k], rb[k]) for k in ("crossings", "bends", "oblique_segments", "wire_through_symbol") if ra.get(k) != rb.get(k)}
    ext_b, _ = extract(b)
    assert equivalent(c, ext_b, "strict") and not diff, diff
    if nested:
        broken = _reparent_waypoint_edge(xml, preserve_old_origin=False, nested=True)
        (tmp_path / "missing-old-origin-negative.drawio").write_text(broken)
        malformed = read_drawio(broken)
        assert [w.pts for w in malformed.wires] != [w.pts for w in a.wires]
        assert equivalent(c, extract(malformed)[0], "strict") is False


# ------------------------------------------------------------------------------------------------ F. reuse
def test_placement_cache_solves_once_per_seed_not_per_label_set():
    cache_cls = getattr(P, "PlacementCache", None)
    if cache_cls is None:
        pytest.fail("place.PlacementCache is required by the design")
    c = _c(BIAS_AMP, "ba")
    st = recognize(c)
    cache = cache_cls()
    pls = [P.place(c, st, plan={"label_nets": lab}, seed=sd, time_limit=1.0, cache=cache)
           for sd, lab in ((0, ["vbn"]), (0, []), (1, ["vbn"]))]
    assert cache.n_solves == 2, cache.n_solves
    assert (pls[0].row, pls[0].col) == (pls[1].row, pls[1].col)
