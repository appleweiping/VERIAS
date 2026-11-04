"""Round 7, work package 'wireline' (refine-logs/round7/diag_wireline.json): R2 parallel replica cells side by side
(flags replicas, chainrows), R4 the inverter-like column about its horizontal line (flags invcolumn, biastee) and R5 the
aspect term of the objective without flips or wires (flag aspectglyph). Every flag is off by default; the tests check
the recognizers on the ALIGN pairs (they fire only where the diagnosis says) and that nothing changes with the flags off.
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "cdb_wl_adder.sp").exists(), reason="ALIGN pair inputs not built")
BASE = "rules+r5+facelock+portaxis+refmirror+pairsizes+loadmirror+flowmiss+axispair"


def _job_ctx(name, flags=()):
    """The context as scripts/r4_run_designer.job builds it for the round-7 base arm (plus the given flags)."""
    from n2s.intent import rule_intent, topology_supplies
    from n2s.mirror_pairs import add_to_context
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    item = load_item(INPUTS / f"{name}.sp")
    item["declared_supply"] = topology_supplies(item["circuit"])
    ctx = arrangement_context(item, seed_block=0)
    ctx._r5_roles = rule_intent(ctx, "r5").port_roles
    ctx._r7_pairs = True
    ctx._r7_loadmirror = True
    add_to_context(ctx)
    if "chainrows" in flags:
        from probe.m3.context import vertical_chain_rows
        ctx.R = vertical_chain_rows(ctx)
    if "replicas" in flags:
        from n2s.mirror_pairs import apply_replicas, replica_cells
        ctx._r7_replica_report = apply_replicas(ctx, replica_cells(ctx))
    if "biastee" in flags:
        from probe.m3.place import apply_bias_tees
        apply_bias_tees(ctx)
    return ctx


# ------------------------------------------------------------------------------------------- R2 replica cells
@need
def test_replica_cells_only_on_the_vgas():
    from n2s.mirror_pairs import replica_cells
    cells = replica_cells(_job_ctx("cdb_wl_variable_gain_amplifier_4_level"))
    assert [c["switch"] for c in cells] == [None, "s0", "s1"]           # always-on cell first, then by control port
    assert cells[0]["pairs"] == [("MN00", "MN02"), ("MN01", "MN03")] and cells[0]["chain"] == ["MN04", "MN05"]
    assert cells[1]["chain"] == ["MN12", "MN13", "MN14", "MN15"]
    assert cells[2]["chain"] == ["MN20", "MN21", "MN22", "MN23"]
    assert [c["switch"] for c in replica_cells(_job_ctx("cdb_wl_variable_gain_amplifier"))] == [None, "s0"]
    for name in ("cdb_wl_linear_equalizer_4_switches", "cdb_rf_mixer", "cdb_wl_double_tail_sense_amplifier",
                 "ex_high_speed_comparator", "cdb_lfa_telescopic_ota_fully_differential", "cdb_wl_adder"):
        assert replica_cells(_job_ctx(name)) == [], name


@need
def test_apply_replicas_splits_groups_stages_and_intent():
    from n2s.intent import rule_intent
    from n2s.mirror_pairs import unify_axis_groups
    ctx = _job_ctx("cdb_wl_variable_gain_amplifier_4_level", ("chainrows", "replicas"))
    reps = ctx._r7_replicas
    assert len(reps) == 3 and len(set(reps)) == 3
    main = set(ctx.h.units[reps[0]].devices)
    assert {"R0", "R1", "MN00", "MN02", "MN04", "MN05"} <= main            # the shared loads go with the first cell
    assert {"MN12", "MN13", "MN14", "MN15", "MN08", "MN10"} == set(ctx.h.units[reps[1]].devices) - {"MN09", "MN11"}
    assert [sorted(g) for g in ctx.groups] == [[("MN00", "MN02"), ("MN01", "MN03"), ("R0", "R1")],
                                               [("MN08", "MN10"), ("MN09", "MN11")],
                                               [("MN16", "MN18"), ("MN17", "MN19")]]
    assert ctx.selfs == {0: ["MN04", "MN05"], 1: ["MN12", "MN13", "MN14", "MN15"], 2: ["MN20", "MN21", "MN22", "MN23"]}
    it = rule_intent(ctx, "r5")
    assert sorted(it.axis_groups) == sorted([[s] for s in reps])           # one axis per cell
    rel = [r for r in it.relations if r[1] == "above"]
    assert rel == []                                                       # side by side, not stacked
    assert [reps[0], "left_of", reps[1]] in it.relations and [reps[1], "left_of", reps[2]] in it.relations
    assert unify_axis_groups(ctx, it.axis_groups) == []                    # replica groups never merged
    assert ctx.R == 7                                                      # chainrows: R1 + six MOS in series


@need
def test_replica_cells_keep_side_by_side_in_one_leaf():
    from probe.m3.config import ProbeConfig
    from probe.m3.place import leaf_spec
    ctx = _job_ctx("cdb_wl_variable_gain_amplifier", ("chainrows", "replicas"))
    devs = [d.name for d in ctx.c.devices]
    spec = leaf_spec(ctx, devs, ctx.pairs0, 0, cfg=ProbeConfig())
    a, b = ctx._r7_replica_devs
    assert (tuple(d for d in spec.members if d in a), tuple(d for d in spec.members if d in b)) in spec.prec
    plain = _job_ctx("cdb_wl_variable_gain_amplifier")
    assert leaf_spec(plain, devs, plain.pairs0, 0, cfg=ProbeConfig()).prec == ()


@need
def test_compose_keeps_replica_order_after_a_block_swap():
    """A partition that merges two replicas into one block (main + s0) and keeps the third apart, with the blocks
    swapped: the composed drawing still reads main | s0 | s1 from left to right."""
    from dataclasses import replace

    import probe.m3.hierarchy as H
    from probe.m3.config import ProbeConfig
    from probe.m3.place import compose, make_state
    ctx = _job_ctx("cdb_wl_variable_gain_amplifier_4_level", ("chainrows", "replicas"))
    part = next(a for a in H.gen_part(ctx, 3) if any(len(b) == 2 and set(b) <= set(ctx._r7_replicas)
                                                     for b in a.partition))
    swapped = replace(part, order=tuple(reversed(part.order)))
    for a in (part, swapped):
        pl, _, _ = compose(ctx, make_state(ctx, a, ctx.pairs0, 0, ctx.cache, ProbeConfig()))
        xs = [sum(pl.col[d] for d in rd) / len(rd) for rd in ctx._r7_replica_devs]
        assert xs == sorted(xs), (a.order, xs)


def test_replicas_in_order_selection_check():
    """The selection rule's convention check: replica cells in their own x-ranges, left to right in drawing order."""
    from n2s.designer_fidelity import Layout
    from probe.m3.designer_search import DesignerPool

    class Ctx:
        _r7_replicas = ["S2", "S3"]

    class Pool:                                       # the attributes the check reads
        ctx = Ctx()

        def __init__(self, lay, violations=()):
            self._lay = {0: lay}
            self.violations = list(violations)

        def dco(self, c):
            return {"details": {"relation_violations": self.violations}}

    class Cand:
        idx = 0
    reps = [("A1", "A2"), ("B1", "B2")]
    side_by_side = Layout(centers={"a1": (0, 0), "a2": (100, 0), "b1": (200, 0), "b2": (300, 0)})
    interleaved = Layout(centers={"a1": (0, 0), "a2": (250, 0), "b1": (200, 0), "b2": (300, 0)})
    reversed_ = Layout(centers={"a1": (200, 0), "a2": (300, 0), "b1": (0, 0), "b2": (100, 0)})
    assert DesignerPool.replicas_in_order(Pool(side_by_side), Cand(), reps)
    assert not DesignerPool.replicas_in_order(Pool(interleaved), Cand(), reps)
    assert not DesignerPool.replicas_in_order(Pool(reversed_), Cand(), reps)
    # the bias block right of the first cell (a violated relation that involves a replica stage)
    assert not DesignerPool.replicas_in_order(Pool(side_by_side, [["S1", "left_of", "S2"]]), Cand(), reps)
    assert DesignerPool.replicas_in_order(Pool(side_by_side, [["S1", "above", "S9"]]), Cand(), reps)


@need
def test_vertical_chain_rows_only_on_the_vgas():
    from probe.m3.context import vertical_chain_rows
    assert vertical_chain_rows(_job_ctx("cdb_wl_variable_gain_amplifier")) == 7
    for name in ("cdb_wl_adder", "cdb_wl_single_to_differential_converter", "cdb_lfa_telescopic_ota_stacked_single_ended",
                 "cdb_wl_linear_equalizer_2_switches"):
        ctx = _job_ctx(name)
        assert vertical_chain_rows(ctx) == ctx.R, name


# ------------------------------------------------------------------------------------------- R4 inverter-like column
@need
def test_inverter_columns():
    from probe.m3.place import inverter_columns
    (tia,) = inverter_columns(_job_ctx("cdb_wl_transimpedance_amplifier"))
    assert tia == ("vout", "P0", "N0", ("P1", "P0", "N0", "N1"), "vin", ("R0",), ())
    (add,) = inverter_columns(_job_ctx("cdb_wl_adder"))
    assert add == ("vout", "MP0", "MN0", ("MP1", "MP0", "MN0", "MN1"), "vin", (), ("R2",))
    (s2d,) = inverter_columns(_job_ctx("cdb_wl_single_to_differential_converter"))
    assert s2d[:5] == ("n2", "MN0", "MN1", ("R1", "MN0", "MN1", "R2"), "vin") and s2d[5] == ()
    for name in ("cdb_lfa_five_transistor_ota", "ex_switched_capacitor_filter", "cdb_rf_lna",
                 "cdb_lfa_non_overlapping_clock_generator", "cdb_wl_variable_gain_amplifier"):
        assert inverter_columns(_job_ctx(name)) == (), name


@need
def test_bias_tees():
    from probe.m3.place import apply_bias_tees, bias_tees
    assert bias_tees(_job_ctx("cdb_wl_adder")) == {"R1": ("top", "vbp"), "R0": ("bottom", "vbn")}
    assert bias_tees(_job_ctx("cdb_wl_single_to_differential_converter")) == {"R0": ("top", "vb")}
    assert bias_tees(_job_ctx("cdb_wl_transimpedance_amplifier")) == {}
    ctx = _job_ctx("cdb_wl_adder")
    assert not ctx.infos["R1"].vertical
    apply_bias_tees(ctx)
    assert (ctx.infos["R1"].upper, ctx.infos["R1"].lower, ctx.infos["R1"].vertical) == ("vbp", "n3", True)
    assert (ctx.infos["R0"].upper, ctx.infos["R0"].lower) == ("n1", "vbn")


@need
def test_leaf_spec_column_terms_follow_the_flags():
    from probe.m3.config import ProbeConfig
    from probe.m3.place import leaf_spec
    ctx = _job_ctx("cdb_wl_adder")
    devs = [d.name for d in ctx.c.devices]
    off = leaf_spec(ctx, devs, ctx.pairs0, 0, cfg=ProbeConfig())
    assert (off.columns, off.feedback, off.loads, off.tees) == ((), (), (), ())
    on = leaf_spec(ctx, devs, ctx.pairs0, 0, cfg=ProbeConfig(inv_column=True, bias_tee=True))
    assert on.columns == (("MP0", "MN0"),) and on.loads == (("R2", "MP0", "MN0"),) and on.feedback == ()
    assert set(on.tees) == {("R1", "top"), ("R0", "bottom")}
    assert on.key("x") != off.key("x")
    tia = _job_ctx("cdb_wl_transimpedance_amplifier")
    spec = leaf_spec(tia, [d.name for d in tia.c.devices], tia.pairs0, 0, cfg=ProbeConfig(inv_column=True))
    assert spec.feedback == (("R0", "P0", "N0"),)


@need
def test_tia_feedback_resistor_beside_the_column():
    """The TIA under invcolumn: R0 one column left of the MOS column, in a row between P0 and N0, drawn with its vin end
    away from the column and the vin pin in line with it (the official drawing)."""
    from dataclasses import replace

    from probe.m3.drawing import draw
    from probe.m3.place import make_state, placement
    ctx = _job_ctx("cdb_wl_transimpedance_amplifier")
    cfg = replace(ctx.cfg, inv_column=True, port_outward=True, port_tap=True, rail_bus=True, glyphs=True,
                  mirror_face=True, inv_cols=True)
    st = make_state(ctx, ctx.z.ZS, ctx.pairs0, 0, ctx.cache, cfg)
    pl, _, _ = placement(ctx, st, cfg)
    assert pl.col["R0"] < pl.col["P0"] == pl.col["N0"]
    assert pl.row["P0"] < pl.row["R0"] < pl.row["N0"]
    assert pl.toward == {"R0": "vout"} and pl.port_ends == {"vin": ("R0",)}
    sch, rung, ok, _ = draw(ctx, pl, frozenset(), cfg)
    assert ok
    r0 = sch.insts["dev_R0"]
    pins = {r: r0.pin_xy(s) for s, r in r0.pin_map.items()}
    assert pins["p"][0] < pins["n"][0]                    # vin end left, vout end towards the column
    port = sch.insts["port_vin"]
    assert abs(port.pin_xy("t")[1] - pins["p"][1]) <= 20 and port.pin_xy("t")[0] < pins["p"][0]


# ------------------------------------------------------------------------------------------- R5 aspect term
def test_aspect_glyph_ignores_gate_flips():
    from n2s.designer_fidelity import Layout
    from n2s.designer_objective import designer_cost_layout
    from n2s.intent import Intent

    def lay(flip):
        # a tall column: two transistors (lead x = 100) and a resistor 160 to the left; the lower transistor flipped
        gx = 120 if flip else 80
        return Layout(centers={"m1": (80, 0), "m2": (gx, 600), "r": (-60, 300)},
                      kinds={"m1": "nmos", "m2": "nmos", "r": "res"},
                      pins={"m1": {"d": (100, -30), "s": (100, 30), "g": (60, 0)},
                            "m2": {"d": (100, 570), "s": (100, 630), "g": (140 if flip else 60, 600)},
                            "r": {"p": (-100, 300), "n": (-20, 300)}})
    old = [designer_cost_layout(lay(f), Intent(), {})["aspect_raw"] for f in (False, True)]
    new = [designer_cost_layout(lay(f), Intent(aspect_glyph=True), {})["aspect_raw"] for f in (False, True)]
    assert old[0] != old[1]                               # the flip moved a centre and changed the shape term
    assert new[0] == new[1]                               # the composition did not change


def test_glyph_extent_is_flip_invariant_and_wire_free():
    from n2s.designer_objective import _glyph_extent
    from n2s.schematic import Inst, Schematic, Wire
    from n2s.symbols import LIB
    sym = LIB["nmos3"] if "nmos3" in LIB else next(s for k, s in LIB.items() if k.startswith("nmos"))

    def sch(flip, wire):
        s = Schematic(name="t")
        x = 100 if flip else 100 - sym.w                  # the same lead line x = 100
        s.add(Inst(id="dev_m1", sym=sym, x=x, y=0, flipH=flip, role="device", dev="m1"))
        s.add(Inst(id="dev_m2", sym=sym, x=x, y=300, flipH=False if flip else True, role="device", dev="m2"))
        if wire:
            s.wires.append(Wire(net="n", pts=[(100, 0), (900, 0), (900, 300)]))
        return s
    assert _glyph_extent(sch(False, False)) == _glyph_extent(sch(True, False)) == _glyph_extent(sch(True, True))
