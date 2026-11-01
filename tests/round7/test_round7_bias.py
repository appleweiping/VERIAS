"""Round 7, bias package (refine-logs/round7/diag_telescopic.json R2 / R5, diag_ota_bias.json R6 / R7): bias diode
chains as complete blocks (flag biaschain), compile_intent's bands (flag bandfix), stacked band branches over their
series partners (flags branchcols / branchrows), in-netlist bias voltages joined by name (flag biasnames), a bias
mirror's copy that feeds a diode generator in the core joins the bias block (flag biascopy).
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
CASCODE = "cdb_lfa_cascode_current_mirror_ota"
STACKED = "cdb_lfa_telescopic_ota_stacked_single_ended"
need = pytest.mark.skipif(not (INPUTS / f"{CASCODE}.sp").exists(), reason="ALIGN pair inputs not built")


def _ctx(name, **item_flags):
    from n2s.intent import topology_supplies
    from run_align_deepseek import load_item
    from probe.m3.config import ProbeConfig
    from probe.m3.context import build_ctx
    item = load_item(INPUTS / f"{name}.sp")
    item["declared_supply"] = topology_supplies(item["circuit"])
    item.update(item_flags)
    return build_ctx(item, ProbeConfig(seed_block=0, gate="verified", production=True, llm_pairs="on"))


def _intent(ctx, **flags):
    from n2s.intent import rule_intent
    from n2s.mirror_pairs import add_to_context, unify_axis_groups
    for k, v in flags.items():
        setattr(ctx, k, v)
    ctx._r5_roles = rule_intent(ctx, "r5").port_roles
    ctx._r7_pairs = ctx._r7_loadmirror = True
    add_to_context(ctx)
    it = rule_intent(ctx, "r5")
    unify_axis_groups(ctx, it.axis_groups)
    return it


def _stage_sets(ctx):
    return {frozenset(ctx.h.units[s].devices) for s in ctx.h.stage_ids}


@need
def test_bias_diode_chains_are_complete_blocks():
    from probe.m3.hierarchy import bias_diode_chains
    ctx = _ctx(CASCODE)
    assert sorted(bias_diode_chains(ctx.c, ctx.rm.res)) == [["m1ndown", "m1nup"], ["m1pdown", "m1pup"]]
    # off: the n-bias chain is merged into the output stage as a tiny block (vendored refine_blocks unchanged)
    assert not any({"m1nup", "m1ndown"} == set(s) for s in _stage_sets(ctx))
    on = _ctx(CASCODE, bias_chains=True)
    sets = _stage_sets(on)
    assert frozenset({"m1nup", "m1ndown"}) in sets and frozenset({"m1pup", "m1pdown"}) in sets
    assert max(len(s) for s in sets) == 8                        # output 8 + input 8 (m14 still joins the input)
    # a bias stage that is more than a chain (reference source, mirror bank, chain) is not one
    st = _ctx(STACKED)
    assert bias_diode_chains(st.c, st.rm.res) == []
    assert _stage_sets(_ctx(STACKED, bias_chains=True)) == _stage_sets(st)


@need
def test_bias_split_nets():
    from n2s.intent import bias_split_nets
    ctx = _ctx(CASCODE, bias_chains=True)
    got = bias_split_nets(ctx)
    assert sorted(got) == ["vbiasn", "vbiasp"]
    assert got["vbiasn"][1] == frozenset({"m1nup", "m1ndown"}) and got["vbiasp"][1] == frozenset({"m1pup", "m1pdown"})
    # the stacked telescopic OTA: Vbiasp (cascode gates m6 / m7) is joined by name; d1 (m5 / m5s -> m4 / m4s) and
    # net9 (m16 / m16s -> m17 / m17s) are current-mirror lines through split transistors and stay wired
    assert sorted(bias_split_nets(_ctx(STACKED))) == ["vbiasp"]
    # with the mirror copy m17 / m17s in the bias block (flag biascopy), its drain Vbiasn feeds the core's diode stack
    # m10..m11s (case B) and is joined by name too
    st = _ctx(STACKED, bias_copies=True)
    got = bias_split_nets(st)
    assert sorted(got) == ["vbiasn", "vbiasp"] and {"m17", "m17s", "m16"} <= got["vbiasn"][1]
    # mirror references of the OTA family are never split
    for name in ("cdb_lfa_five_transistor_ota", "ex_telescopic_ota", "cdb_lfa_current_mirror_ota"):
        assert bias_split_nets(_ctx(name)) == {}, name


@need
def test_bias_copy_joins_its_reference_block():
    from n2s.intent import bias_copies, eff_source, channel_terminals, split_chain
    st = _ctx(STACKED)
    on, rails = channel_terminals(st.c), set(st.rm.supply) | set(st.rm.ground)
    by = st.by
    assert [x.name for x in split_chain(on, rails, by["m13"])] == ["m13", "m13s", "m14", "m14s"]
    assert eff_source(on, rails, by["m5"]) == eff_source(on, rails, by["m4"]) == "vss"     # split mirror m5 -> m4
    sets = _stage_sets(st)
    on_ = _ctx(STACKED, bias_copies=True)
    moved = _stage_sets(on_)
    bias = next(s for s in moved if "m16" in s)
    assert {"m17", "m17s"} <= bias and len(bias) == 15
    core = next(s for s in moved if "m10" in s)
    assert not core & {"m17", "m17s"} and len(core) == 14
    assert sets != moved
    # the recognizer on the raw blocks: one move, the copy and its split partner
    blocks = [{"role": st.h.units[s].role, "devices": set(st.h.units[s].devices)} for s in st.h.stage_ids]
    got = bias_copies(st.c, blocks, rails)
    assert [(names, blocks[a]["role"], blocks[b]["role"]) for names, a, b in got] == \
        [(("m17", "m17s"), "input", "bias")]
    # no other circuit of the OTA / comparator families has such a copy
    for name in (CASCODE, "cdb_lfa_current_mirror_ota", "ex_telescopic_ota", "cdb_lfa_five_transistor_ota"):
        assert _stage_sets(_ctx(name, bias_copies=True)) == _stage_sets(_ctx(name)), name


@need
def test_bias_names_intent_and_detached_generator_below():
    ctx = _ctx(CASCODE, bias_chains=True)
    it = _intent(ctx, _r7_biasnames=True)
    assert it.bias_nets == ["vbiasn", "vbiasp"] and set(it.bias_nets) <= set(it.split_nets)
    gof = it.group_of()
    gn, gp = gof["m1nup"], gof["m1pup"]
    rel = {(a, r) for a, r, b in it.relations}
    assert (gn, "below") in rel and (gp, "below") in rel and (gn, "left_of") not in rel
    assert set(ctx._r7_bias_split) == {"vbiasn", "vbiasp"}
    # the stacked telescopic OTA's bias block also carries the wired d1 / net9 lines: it stays left of the core
    st = _ctx(STACKED)
    it2 = _intent(st, _r7_biasnames=True)
    assert it2.bias_nets == ["vbiasp"]
    g3 = it2.group_of()["m13"]
    assert [g3, "left_of", it2.group_of()["m0"]] in it2.relations
    assert not any(r[0] == g3 and r[1] == "below" for r in it2.relations)
    # off: nothing changes
    off = _intent(_ctx(STACKED), _r7_biasnames=False)
    assert off.bias_nets == [] and off.split_nets == []


@need
def test_bandfix_keeps_relation_free_block_in_main_band():
    from probe.m3.designer_search import compile_intent
    ctx = _ctx(STACKED)
    it = _intent(ctx)
    gof = it.group_of()
    s1, s2, s3 = gof["m0"], gof["m1"], gof["m13"]                 # NMOS half, PMOS half, bias block
    assert [s2, "above", s1] in it.relations and [s3, "left_of", s1] in it.relations

    def stack(flag):
        ctx._r7_bandfix = flag
        a = next(a for a in compile_intent(ctx, it)["arrangements"] if a.source == "intent_stack")
        name = lambda bs: {u for b in bs for u in a.partition[b]}       # noqa: E731
        return name(a.order), name(a.top), name(a.bottom)
    main, top, bottom = stack(False)
    assert top == {s2, s3} and main == {s1}                       # the bug: the bias block joins the top band
    main, top, bottom = stack(True)
    assert top == {s2} and main == {s1, s3} and not bottom


@need
def test_bandfix_merge_keeps_vertical_relations():
    from probe.m3.designer_search import compile_intent
    ctx = _ctx(CASCODE, bias_chains=True)
    it = _intent(ctx, _r7_biasnames=True)
    gof = it.group_of()

    def merge(flag):
        ctx._r7_bandfix = flag
        a = next(a for a in compile_intent(ctx, it)["arrangements"] if a.source == "intent_merge")
        name = lambda bs: [sorted(u for u in a.partition[b]) for b in bs]       # noqa: E731
        return name(a.order), name(a.top), name(a.bottom)
    main, top, bottom = merge(True)
    assert main == [sorted([gof["m15"], gof["m18"]])] and not top
    assert sorted(bottom) == sorted([[gof["m1nup"]], [gof["m1pup"]]])
    main, top, bottom = merge(False)
    assert len(main) == 3 and not top and not bottom


def _info(upper, lower):
    return SimpleNamespace(upper=upper, lower=lower, vertical=True)


def test_branch_cols_maps_band_branches_over_series_partners():
    from probe.m3.place import _branch_cols
    # host (main band): m9 / m8 at columns 0 / 2 (axis column 1 between them); band: m6 / m7 in adjacent columns,
    # m1 / m2 above them, c1 right of m7; m6 / m7's lower nets are m9 / m8's upper nets
    infos = {"m9": _info("vpgate", "a"), "m8": _info("vout", "b"), "m6": _info("x6", "vpgate"),
             "m7": _info("x7", "vout"), "m1": _info("vdd", "x6"), "m2": _info("vdd", "x7"), "c1": _info("vout", "vss")}
    ctx = SimpleNamespace(infos=infos)
    pairs = [("m6", "m7"), ("m1", "m2"), ("m8", "m9")]
    local = {"m1": 0, "m6": 0, "m2": 1, "m7": 1, "c1": 2}
    lrows = {"m1": 0, "m2": 0, "m6": 1, "m7": 1, "c1": 2}
    row = {"m9": 5, "m8": 5}
    col = {"m9": 10, "m8": 12}
    tcol, off = _branch_cols(ctx, local, lrows, -1, pairs, row, col, {"m9", "m8"})
    assert tcol == {"m1": 10, "m6": 10, "m2": 12, "m7": 12, "c1": 13}
    assert off == 3                                                # m6 / m7 (local row 1) right above row 5
    # no series partner: no map (the uniform coaxial shift stays)
    infos2 = dict(infos, m6=_info("x6", "elsewhere"), m7=_info("x7", "elsewhere2"))
    assert _branch_cols(SimpleNamespace(infos=infos2), local, lrows, -1, pairs, row, col, {"m9", "m8"}) is None
    # crossed partners would reverse the columns: no map
    col2 = {"m9": 12, "m8": 10}
    assert _branch_cols(ctx, local, lrows, -1, pairs, row, col2, {"m9", "m8"}) is None


def test_tight_cols_moves_unpaired_member_outward():
    from probe.m3.place import _tight_cols
    pairs = [("m6", "m7"), ("m1", "m2")]
    members = {"m1": 0, "m2": 0, "m6": 0, "m7": 0, "c1": 0}
    tcol = {"m1": 10, "m6": 10, "m2": 12, "m7": 12, "c1": 12}
    lrows = {"m1": 0, "m2": 0, "m6": 1, "m7": 1, "c1": 2}
    taken = {(5, 10), (5, 12), (5, 11)}                            # m9 / m8 and the axis device at row 5
    out = _tight_cols(members, tcol, lrows, 3, pairs, taken)
    assert out == {"m1": 10, "m6": 10, "m2": 12, "m7": 12, "c1": 13}     # c1 (row 5) right of m8, outward
    assert _tight_cols(members, tcol, lrows, 4, pairs, taken) is None    # a paired member's cell is taken


@need
def test_branch_cols_only_for_the_intents_stacked_halves():
    """branchcols maps a band block's branches over its series partners only in a main-band block the intent puts it
    above (below): the stacked telescopic OTA's PMOS half (S2 above S1) puts m6 / m7 over m9 / m8; without the
    intent's vertical relation (ctx._r7_vrel empty) the composition is the coaxial one of the flag off."""
    from dataclasses import replace

    from probe.m3.designer_search import compile_intent, vertical_stage_relations
    from probe.m3.place import compose, make_state
    ctx = _ctx(STACKED)
    ctx._r7_bandfix = True
    it = _intent(ctx)
    gof = it.group_of()
    st = {g: {s for s in ctx.h.stage_ids if set(ctx.h.units[s].devices) & {d for d, x in gof.items() if x == g}}
          for g in (gof["m1"], gof["m0"])}
    assert vertical_stage_relations(ctx, it) == [(frozenset(st[gof["m1"]]), frozenset(st[gof["m0"]]))]
    comp = compile_intent(ctx, it)
    arr = next(a for a in comp["arrangements"] if a.source == "intent_stack")
    cfg = replace(ctx.cfg, coaxial=True)
    state = make_state(ctx, arr, comp["pairs"], 0, ctx.cache, cfg)
    off, _, _ = compose(ctx, state, coaxial=True)
    ctx._r7_vrel = vertical_stage_relations(ctx, it)
    on, _, _ = compose(ctx, state, coaxial=True, branch_cols=True)
    assert (on.col["m6"], on.col["m7"]) == (on.col["m9"], on.col["m8"])
    assert (off.col["m6"], off.col["m7"]) != (off.col["m9"], off.col["m8"])
    ctx._r7_vrel = []
    same, _, _ = compose(ctx, state, coaxial=True, branch_cols=True, branch_rows=True)
    assert (same.row, same.col) == (off.row, off.col)
    # no intent above / below relation in the five-transistor OTA: nothing to map
    five = _ctx("cdb_lfa_five_transistor_ota")
    assert vertical_stage_relations(five, _intent(five)) == []


def test_compose_signature_defaults_off():
    import inspect

    from probe.m3.config import ProbeConfig
    from probe.m3.place import compose
    p = inspect.signature(compose).parameters
    assert p["branch_cols"].default is False and p["branch_rows"].default is False
    cfg = ProbeConfig()
    assert not (cfg.bias_names or cfg.branch_cols or cfg.branch_rows)


def test_objective_port_of_split_bias_net_is_no_extra_name():
    from n2s.designer_fidelity import Layout
    from n2s.designer_objective import designer_cost_layout
    from n2s.intent import Intent
    from n2s.schematic import Inst, Schematic
    from n2s.symbols import LIB
    s = Schematic(name="t")
    for i in range(2):
        s.add(Inst(id=f"l{i}", sym=LIB["port"], x=10 * i, y=0, role="netlabel", net="vb", label="vb"))
    s.add(Inst(id="p0", sym=LIB["port"], x=50, y=0, role="port", net="vb", label="vb"))
    lay = Layout(centers={"a": (0.0, 0.0), "b": (100.0, 0.0)})
    plain = designer_cost_layout(lay, Intent(split_nets=["vb"]), {}, s, port_labels=True)
    named = designer_cost_layout(lay, Intent(split_nets=["vb"], bias_nets=["vb"]), {}, s, port_labels=True)
    assert plain["Lw_sig"] == 1                                    # round 6 accounting: the port is a third name
    assert named["Lw_sig"] == 0 and named["label_wired"] == 0      # flag biasnames: two labels + its interface


def test_runner_documents_and_plumbs_the_flags():
    text = (ROOT / "scripts/r4_run_designer.py").read_text(encoding="utf-8")
    for f in ("bandfix", "branchcols", "branchrows", "biaschain", "biasnames", "biascopy"):
        assert f"          {f} " in text, f
    assert 'item["bias_chains"] = True' in text and 'item["bias_copies"] = True' in text
    assert "ctx._r7_bandfix" in text and "ctx._r7_biasnames" in text
    # accepted into the production set after the package trial (refine-logs/round7/HANDOFF.md)
    from r4_run_designer import R7_FLAGS
    assert {"bandfix", "branchcols", "branchrows", "biaschain", "biasnames", "biascopy"} <= set(R7_FLAGS)
