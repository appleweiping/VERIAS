"""Round 7, work package latch-side (refine-logs/round7/diag_comparators.json rule D): a latch fed only through
current-mirror copies of another stage's diode loads is drawn right of that stage on its own axis (flag latchside), a
side-out stage is joined to its driver by name (flag sidesplit), and when every verified candidate has severe text
defects the designer key compares them in steps of one device text (flag sevstep). Run with N2S_PROFILE=r3 and
PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "cdb_lfa_comparator_not_clocked.sp").exists(),
                          reason="ALIGN pair inputs not built")


def _r5(name, latchside=False, sidesplit=False, loadmirror=True):
    """Context and rule intent as scripts/r4_run_designer.job builds them for an r5 arm with pairsizes."""
    from n2s.intent import rule_intent, topology_supplies
    from n2s.mirror_pairs import add_to_context, unify_axis_groups
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    item = load_item(INPUTS / f"{name}.sp")
    item["declared_supply"] = topology_supplies(item["circuit"])
    ctx = arrangement_context(item, seed_block=0)
    ctx._r5_roles = rule_intent(ctx, "r5").port_roles
    ctx._r7_pairs, ctx._r7_loadmirror = True, loadmirror
    ctx._r7_latchside, ctx._r7_sidesplit = latchside, sidesplit
    add_to_context(ctx)
    it = rule_intent(ctx, "r5")
    unify_axis_groups(ctx, it.axis_groups)
    return ctx, it


def _stage(ctx, dev):
    return ctx.h.stage_of[dev]


@need
def test_latch_fed_by_mirrors_unclocked_comparator():
    from n2s.intent import latch_fed_by_mirrors
    ctx, _ = _r5("cdb_lfa_comparator_not_clocked")
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    latch, pre = _stage(ctx, "M10"), _stage(ctx, "M0")
    assert {"M3", "M4", "M6", "M7", "M8", "M10"} <= set(ctx.h.units[latch].devices)
    assert {"M1", "M2"} <= set(ctx.h.units[pre].devices)
    assert latch_fed_by_mirrors(ctx, latch, pre, rails) == (latch, pre)
    assert latch_fed_by_mirrors(ctx, pre, latch, rails) == (latch, pre)          # either order of the flow sort
    buf = _stage(ctx, "M14")                       # the output buffer: fed by the latch's nodes, not by mirrors
    assert latch_fed_by_mirrors(ctx, buf, latch, rails) is None


@need
@pytest.mark.parametrize("name", ["cdb_lfa_current_mirror_ota", "cdb_lfa_cascode_current_mirror_ota",
                                  "cdb_tb_single_ended_ota_testbench_cm_ota", "cdb_wl_double_tail_sense_amplifier",
                                  "ex_high_speed_comparator"])
def test_latch_fed_by_mirrors_needs_both_conditions(name):
    """The mirror-linked OTAs have no cross-coupled pair in the fed stage; the latch circuits feed their latch through
    signal nets, not only through mirror copies."""
    from n2s.intent import latch_fed_by_mirrors
    ctx, _ = _r5(name)
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    st = ctx.h.stage_ids
    assert all(latch_fed_by_mirrors(ctx, a, b, rails) is None for a in st for b in st if a != b)


@need
def test_rule_intent_latch_right_of_preamp_own_axis():
    ctx0, it0 = _r5("cdb_lfa_comparator_not_clocked")
    ctx1, it1 = _r5("cdb_lfa_comparator_not_clocked", latchside=True)
    latch, pre = _stage(ctx1, "M10"), _stage(ctx1, "M0")
    assert any(latch in ag and pre in ag for ag in it0.axis_groups)            # flag off: one shared axis group
    assert [latch] in it1.axis_groups and not any(latch in ag and len(ag) > 1 for ag in it1.axis_groups)
    assert [latch, "right_of", pre] in it1.relations
    assert not any({r[0], r[2]} == {latch, pre} and r[1] in ("above", "below") for r in it1.relations)
    assert [r for r in it1.relations if r != [latch, "right_of", pre]] == it0.relations
    assert it0.split_nets == [] and it1.split_nets == []                        # sidesplit is its own flag
    buf = _stage(ctx1, "M14")                      # the side-out output buffer (C28), right of the latch
    assert ctx1._r7_side_stages == [(latch, pre), (buf, latch)]
    assert not hasattr(ctx0, "_r7_side_stages")


@need
def test_flags_off_intent_unchanged():
    """Without the flags (attributes absent) the intent is the one of an arm without them."""
    ctx, it = _r5("cdb_lfa_comparator_not_clocked")
    from n2s.intent import rule_intent
    for a in ("_r7_latchside", "_r7_sidesplit"):
        delattr(ctx, a)
    it2 = rule_intent(ctx, "r5")
    assert it2.relations == it.relations and it2.axis_groups == it.axis_groups and it2.split_nets == it.split_nets
    assert not hasattr(ctx, "_r7_split_far") and not hasattr(ctx, "_r7_side_stages")


@need
def test_sidesplit_joins_output_buffer_by_name():
    ctx, it = _r5("cdb_lfa_comparator_not_clocked", latchside=True, sidesplit=True)
    assert it.split_nets == ["Von", "Vop"]
    buf = set(ctx.h.units[_stage(ctx, "M14")].devices)
    assert set(ctx._r7_split_far) == {"Von", "Vop"} and all(set(f) == buf for f in ctx._r7_split_far.values())


@need
def test_sidesplit_only_where_a_side_out_stage_exists():
    ctx, it = _r5("cdb_lfa_current_mirror_ota", latchside=True, sidesplit=True)
    assert it.split_nets == [] and not getattr(ctx, "_r7_split_far", None)


def _pool(sevs, steps=True, lines=3):
    from probe.m3.designer_search import DesignerPool
    p = object.__new__(DesignerPool)
    p.cfg = SimpleNamespace(severe_steps=steps)
    p.cands = [SimpleNamespace(m={"verified": True, "visual_severe": s}) for s in sevs]
    p._dev_lines = lines
    return p


def test_severe_step_buckets():
    p = _pool([3, 6, 9, 15])
    assert [p.severe_step(s) for s in (3, 4, 6, 7, 9, 10, 15)] == [0, 0, 0, 1, 1, 2, 3]
    clean = _pool([0, 6, 9])                       # a clean candidate: the counts are compared as they are
    assert [clean.severe_step(s) for s in (0, 3, 6)] == [0, 3, 6]
    unver = _pool([6, 9])
    unver.cands.append(SimpleNamespace(m={"verified": False, "visual_severe": 0}))
    assert unver.severe_step(9) == 0               # unverified candidates do not set the minimum


def test_device_text_lines_most_common():
    from probe.m3.designer_search import DesignerPool
    p = object.__new__(DesignerPool)
    p._dev_lines = None
    insts = {f"d{i}": SimpleNamespace(role="device", label=lab) for i, lab in
             enumerate(["M1\nw=1u\nl=1u", "M2\nw=1u\nl=1u", "R1\nr=1k"])}
    insts["p"] = SimpleNamespace(role="port", label="a\nb\nc\nd")
    c = SimpleNamespace(ev=SimpleNamespace(sch=SimpleNamespace(insts=insts)))
    assert p.device_text_lines([c]) == 3


def test_sevstep_key_off_unchanged():
    from probe.m3.designer_search import DesignerPool
    p = object.__new__(DesignerPool)
    p.cfg = SimpleNamespace()
    p.selection = "designer"
    p._dco = {0: {"DCO": 5.0}}
    c = SimpleNamespace(idx=0, m={"verified": True, "hard": 0, "visual_severe": 9, "S": 1.0})
    p.cands = [c]
    assert p.key(c) == (0, 0, 9, 5.0, 1.0, 0)
    p.cfg = SimpleNamespace(severe_steps=True)
    p._dev_lines = 3
    assert p.key(c) == (0, 0, 0, 5.0, 1.0, 0)


def _beside_pool(centers, violations=()):
    from probe.m3.designer_search import DesignerPool
    p = object.__new__(DesignerPool)
    p.ctx = SimpleNamespace(h=SimpleNamespace(units={"A": SimpleNamespace(devices=("a1", "a2")),
                                                     "B": SimpleNamespace(devices=("b1", "b2")),
                                                     "C": SimpleNamespace(devices=("c1",))}))
    p._dco = {0: {"DCO": 1.0, "details": {"relation_violations": [list(v) for v in violations]}}}
    p._lay = {0: SimpleNamespace(centers=centers)}
    return p, SimpleNamespace(idx=0, m={"verified": True})


def test_stages_beside():
    side = {"a1": (0, 0), "a2": (100, 100), "b1": (300, 0), "b2": (400, 100)}
    p, c = _beside_pool(side)
    assert p.stages_beside(c, [("B", "A")])
    assert not p.stages_beside(c, [("A", "B")])                                  # order matters
    band = {"a1": (0, 0), "a2": (100, 100), "b1": (300, 300), "b2": (400, 400)}  # right, but in a band below
    p, c = _beside_pool(band)
    assert not p.stages_beside(c, [("B", "A")])
    over = {"a1": (0, 0), "a2": (350, 100), "b1": (300, 0), "b2": (400, 100)}   # interleaved columns
    p, c = _beside_pool(over)
    assert not p.stages_beside(c, [("B", "A")])
    p, c = _beside_pool(side, violations=[("C", "left_of", "A")])               # a relation of these stages broken
    assert not p.stages_beside(c, [("B", "A")])
    p, c = _beside_pool(side, violations=[("C", "left_of", "D")])               # other stages' relations: no matter
    assert p.stages_beside(c, [("B", "A")])


def test_realize_split_wired_one_name_per_block():
    """A net joining two blocks (Placement.split_nets) whose far block has two pins on it: with split_wired the far
    pins are wired as one piece and named once (two names in all), and the drawing is still equivalent."""
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    from n2s.netlist import parse_top
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    c = parse_top(".subckt t a y vdd vss\nm1 n a vss vss nmos\nm2 n n vdd vdd pmos\n"
                  "m3 y n vss vss nmos\nm4 y n vdd vdd pmos\n.ends t\n", "t", profile="r3", title=False)
    st = recognize(c)
    pl = place(c, st)
    far = frozenset({"m3", "m4"})
    far = frozenset(d.name for d in c.devices if d.name.lower() in far)
    counts = {}
    for wired in (False, True):
        pl.split_nets = {"n": far}
        pl.split_wired = frozenset({"n"}) if wired else frozenset()
        sch = realize(c, pl, st)
        assert "n" in sch.meta.get("split_nets", [])
        ext, _ = extract(read_drawio(to_drawio(sch)))
        assert equivalent(c, ext, "strict")
        counts[wired] = sum(1 for i in sch.insts.values() if i.role == "netlabel" and (i.net or "") == "n")
    assert counts[False] == 3 and counts[True] == 2
