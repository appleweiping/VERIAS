"""WP-M3 probe engine: Pool, budgets, (K, S) selection, tie-break, arms, PLAN_V3 (METHOD_V3 §2.3-2.7, §5.1;
§7.2 test_M3_search.py). Targets `probe.m3.search` / `probe.m3.agent`; the production port (WP-J) retargets them.
No LLM call: ANCHOR-arm tests feed fixture plans to `validate_plan` directly or hit the CacheMiss path."""
from __future__ import annotations

import math
from dataclasses import replace

import pytest

pytest.importorskip("ortools")

from probe.m3 import agent as AG  # noqa: E402
from probe.m3 import hierarchy as H  # noqa: E402
from probe.m3 import search as S  # noqa: E402
from probe.m3.config import ProbeConfig, diff  # noqa: E402
from probe.m3.roles import matched_edit  # noqa: E402
from probe.m3.testing import ctx_of  # noqa: E402

CFG = ProbeConfig()


def fixture_plan(ctx, verdicts=True):
    h = ctx.h
    st = list(h.stage_ids)
    blocks = [{"id": f"B{i}", "stages": [s], "function": "gain"} for i, s in enumerate(st)]
    pv = []
    if verdicts:
        pv = [{"a": p[0], "b": p[1], "verdict": "do_not_mirror"} for p in ctx.pc.soft[:1]] + \
             [{"a": p[0], "b": p[1], "verdict": "mirror"} for p in ctx.pc.unenforced[:1]] + \
             [{"a": p[0], "b": p[1], "verdict": "do_not_mirror"} for p in ctx.pc.hard[:1]]
    return {"function": "opamp", "signal_in": ["vinp", "vinn"], "signal_out": ["vout"],
            "blocks": blocks, "primary": {"order": [f"B{i}" for i in reversed(range(len(st)))]},
            "alternatives": [{"order": [f"B{i}" for i in range(len(st))]}], "pair_verdicts": pv,
            "label_nets": ["n1"], "rows": {"M1": 0}, "rails": {"supply": ["n2"]}, "symmetry_pairs": [["M1", "M8"]]}


@pytest.fixture(scope="module")
def runs():
    ctx = ctx_of("fx_multi")
    ev = S.Evaluator()
    twin = S.run_method(ctx, "anchor_v3_twin", CFG, ev, keep_pool=True)
    anchor = S.run_method(ctx, "anchor_v3", CFG, ev, keep_pool=True, plan=fixture_plan(ctx))
    miss = S.run_method(ctx, "anchor_v3", CFG, ev, keep_pool=True)
    twinE = S.run_method(ctx, "anchor_v3_twinE", CFG, ev, keep_pool=True)
    return {"ctx": ctx, "ev": ev, "twin": twin, "anchor": anchor, "miss": miss, "twinE": twinE}


def test_anchor_and_twin_differ_only_in_llm_sources(runs):
    """Both arms run `run_arm` with one config; the only inputs that differ are the slot generator, the soft-edit
    source, the tie-break order source, the direction source and the bonus. Field domains: every Arrangement field
    an LLM slot can set is produced by some zero-LLM generator."""
    import inspect
    src = inspect.getsource(S.run_method)
    assert src.count("run_arm(") >= 5
    ctx = runs["ctx"]
    sl = AG.anchor_slots(ctx, CFG, fixture_plan(ctx))
    assert set(sl) == {"slots", "pairs", "direction", "order", "status", "plan"}
    assert diff(replace(CFG, bonus="dE"), CFG) == {"bonus": ("dE", "none")}
    # field domains: partitions coarser than ZS (stage unions), bands, mirrors, satellites, orders
    gen = H.prox_enumerate(ctx) + H.gen_part(ctx, 3) + H.gen_rand(ctx, 6)
    cur = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
    gen += H.arrangement_neighbours(cur, ctx)
    have = {"coarser_partition": any(len(a.partition) < len(ctx.z.ZS.partition) and
                                     all(u.startswith("S") for b in a.partition for u in b) for a in gen),
            "top": any(a.top for a in gen), "bottom": any(a.bottom for a in gen), "mirror": any(a.mirror for a in gen),
            "order": len({tuple(a.order) for a in gen}) > 1}
    assert all(have.values()), have
    # satellites: an LLM block can attach_to only if it is a <= 2-device stage union, i.e. a <= 2-device stage; on
    # every fixture with such a stage (sharing a net with a larger stage) the zero-LLM decorate produces satellites
    for name in ("fx_srcbias", "fx_twostage", "fx_ota5", "fx_multi"):
        cx = ctx_of(name)
        h = cx.h
        small = [s for s in h.stage_ids if h.units[s].n_core <= 2 and any(
            H.shared_nets(cx.by, h, (s,), (t,), cx.rm.rails) for t in h.stage_ids if h.units[t].n_core > 2)]
        if small:
            outs = [H.decorate(cx.z.ZS, cx, cx.side_fn)] + H.gen_rand(cx, 4) + H.prox_enumerate(cx)
            assert any(a.satellites for a in outs), name


def test_hard_pair_sets_identical_across_arms(runs):
    hh = {c.state.pairs.hard_hash() for r in ("twin", "anchor", "miss") for c in runs[r]["_pool"].cands}
    assert len(hh) == 1


def test_matched_soft_pair_edit_counts(runs):
    ctx = runs["ctx"]
    sp = runs["anchor"]["_pool"]
    llm_edits = {c.state.pairs.edits for c in sp.cands if c.slot.startswith("llm")}
    assert len(llm_edits) == 1
    edits = next(iter(llm_edits))
    n_drop = sum(1 for e in edits if e[1] == "drop")
    n_add = sum(1 for e in edits if e[1] == "add")
    m = matched_edit(ctx.pairs0, ctx.pc, n_drop, n_add)
    assert sum(1 for e in m.edits if e[1] == "drop") == n_drop and sum(1 for e in m.edits if e[1] == "add") == n_add
    assert all(e[2] == "matched" for e in m.edits) and m.hard == ctx.pairs0.hard
    assert runs["twin"]["n_soft_edits"] == 0                  # a standalone twin has 0


def test_verdicts_scope_is_the_three_proposal_slots(runs):
    ctx = runs["ctx"]
    pool = runs["anchor"]["_pool"]
    for c in pool.cands:
        if c.stage == "arr" and (c.slot == "zs" or c.slot.startswith("res")):
            assert c.state.pairs == ctx.pairs0
        if c.parent is not None and c.stage in ("move", "label"):
            assert c.state.pairs == pool.cands[c.parent].state.pairs


def test_budget_accounting_is_identical(runs):
    for r in ("twin", "anchor", "miss", "twinE"):
        row = runs[r]
        assert row["n_eval_arr"] <= 8
        assert row["n_eval_move"] <= row["E_move"] and row["n_eval_label"] <= row["E_lab"] == 8
    assert runs["twin"]["E_move"] == 12 + runs["twin"]["bonus_dE"]
    for r in ("anchor", "miss", "twinE"):
        assert runs[r]["E_move"] == 12 and runs[r]["bonus_dE"] == 0
    for r in ("twin", "anchor"):
        p = runs[r]["_pool"]
        assert p.n_refill_dup >= 0 and p.n_refill_short >= 0       # refills come from the shared reserve in both


def test_latency_bonus_formula_net_of_prox():
    ctx = ctx_of("fx_twostage")
    cfg = replace(CFG, bonus="dE")
    for tier, base in (("S", 73), ("M", 11), ("L", 4)):
        ctx.tier = tier
        assert S.bonus_evals(ctx, cfg) == (base, base)
        t_eval = S.T_EVAL_R2[tier]
        assert S.bonus_evals(ctx, cfg, tprox_median=2.5 * t_eval) == (max(0, base - 2), base)
    assert S.bonus_evals(ctx, CFG) == (0, 0)


class _E:
    def __init__(self, m):
        self.m = m


def _cand(i, K, S_, B=0, J=None):
    m = {"K": K, "S": S_, "B": B, "J": K if J is None else J, "verified": not math.isinf(K)}
    return S.Cand(i, None, frozenset(), _E(m), "x", "arr")


def test_selection_and_acceptance_are_lexicographic():
    # E19 (ag1028 net30): a label edit with dJ = +2, dB = -13 lowers the additive S but raises J -> rejected
    base = _cand(0, 7, 7 + 0.2 * 40)
    lab = _cand(1, 9, 9 + 0.2 * 27)
    assert lab.m["S"] < base.m["S"] + 3 and not S.better(lab, base)
    assert S.better(_cand(2, 6, 99), base)                   # dK < 0 wins whatever S
    assert S.better(_cand(3, 7, 7.5), base)                  # equal K, lower S
    assert not S.better(_cand(4, 7, 16), base)            # equal K, higher S
    assert min([base, lab, _cand(5, 7, 15)], key=lambda c: c.KS) is base
    assert not S.better(_cand(6, math.inf, math.inf), base)


def test_score_xl_has_no_convention_term(runs):
    row = runs["twin"]
    assert "convention_score" not in row
    m = runs["twin"]["_pool"].cands[0].m
    assert set(m) >= {"K", "S", "J", "B", "WL", "area", "hard"} and "conv" not in m


def test_tiebreak_only_on_equal_integer_K_with_bend_cap(runs):
    pool = runs["twin"]["_pool"]
    ctx = runs["ctx"]
    ch, info = pool.select(ctx.z.order, ctx.z.direction)
    ver = [c for c in pool.cands if c.m["verified"]]
    dstar = min(ver, key=lambda c: c.KS)
    assert ch.m["K"] == dstar.m["K"]                         # the tie-break never changes K
    assert ch.m["B"] <= dstar.m["B"] + 2                     # never more than 2 extra bends
    # 'none' returns d* itself
    p2 = S.Pool(ctx, replace(CFG, tie="none"), runs["ev"], "twin")
    p2.cands = pool.cands
    ch2, _ = p2.select(ctx.z.order, ctx.z.direction)
    assert ch2 is dstar


def test_round_robin_snapshot_gives_exact_prefix_rows(runs):
    """Z-twin-E rebuilt from the twin's 12-move snapshot equals a separate no-bonus run (same evaluator)."""
    e = runs["twin"]["E_variant"]
    r = runs["twinE"]
    for k in ("J", "X", "Lw", "B", "draw_hash", "pl_hash", "labels"):
        assert e[k] == r[k], k


def test_reassigned_budget_rows_keep_E28():
    ctx = ctx_of("fx_multi")
    ev = S.Evaluator()
    for flag in ("moves_reassign", "labels_reassign"):
        from probe.m3.config import with_flags
        cfg = with_flags(CFG, [flag])
        row = S.run_method(ctx, "anchor_v3_twinE", cfg, ev)
        spent = row["n_eval_arr"] + row["n_eval_move"] + row["n_eval_label"]
        budget = 8 + 12 + 8
        assert spent <= budget
        if flag == "moves_reassign":
            assert row["E_move"] == 0 and row["E_lab"] == 8
        else:
            assert row["E_move"] == 20 and row["E_lab"] == 0


def test_llm_cannot_set_labels_rows_rails_titles_or_new_pairs(runs):
    ctx = runs["ctx"]
    sp = AG.validate_plan(fixture_plan(ctx), ctx)
    assert not hasattr(sp, "label_nets") and not hasattr(sp, "rows") and not hasattr(sp, "rails")
    assert all(p[0] != "M1" or p[1] != "M8" for p, _ in sp.pair_verdicts)
    for a in sp.arrangements:
        assert list(a.titles) == [H.block_title(ctx.h, b) for b in a.partition]
    for k in ("label_nets", "rows", "cols", "relations", "symmetry_pairs", "axis_devices", "rails"):
        assert f'"{k}"' not in AG.SCHEMA
    row = runs["anchor"]
    assert row["labels"] == [] or set(row["labels"]) <= set(ctx.eligible)


def test_plan_v3_prompt_has_no_title_no_zs_order_opaque_cell(runs):
    ctx = runs["ctx"]
    msgs = AG.render_plan_v3(ctx)
    txt = "\n".join(m["content"] for m in msgs)
    assert AG.opaque_name(ctx.cid) in txt and ctx.cid not in txt
    assert "two-stage OTA with separate bias" not in txt and "*" not in txt.split("```")[1]
    zs = [ctx.z.ZS.partition[i][0] for i in ctx.z.ZS.order]
    assert " ".join(zs) not in txt and "->".join(zs) not in txt
    assert "never give coordinates" in txt.lower()
    assert '"rows"' not in txt and '"cols"' not in txt and '"label_nets"' not in txt
    q = txt.split("Soft pair candidates")[1].split("\n")[0]
    for p in ctx.pc.hard:
        assert f"({p[0]},{p[1]})" not in q
    assert AG.prompt_hash(msgs) == AG.prompt_hash(AG.render_plan_v3(ctx))


def test_invalid_or_cachemiss_plan_falls_back_itt(runs):
    m = runs["miss"]
    assert m["llm_status"] == "cache_miss" and m["arm"] == "llm"
    t = runs["twinE"]
    for k in ("J", "X", "B", "draw_hash"):
        assert m[k] == t[k]                                  # slots from the twin mix, the row stays in the ANCHOR arm
    ctx = runs["ctx"]
    sl = AG.anchor_slots(ctx, CFG, {"blocks": []})
    assert sl["status"] == "invalid" and sl["slots"] is None


def test_label_stage_in_eligible_space(runs):
    ctx = runs["ctx"]
    for r in ("twin", "anchor", "miss"):
        for c in runs[r]["_pool"].cands:
            assert set(c.labels) <= set(ctx.eligible)
            assert not (set(c.labels) & set(ctx.z.main_path))


def test_anchor_v3_deterministic_given_cache_and_seeds(runs):
    ctx2 = ctx_of("fx_multi")
    r2 = S.run_method(ctx2, "anchor_v3", CFG, S.Evaluator(), plan=fixture_plan(ctx2))
    r1 = runs["anchor"]
    for k in ("J", "X", "Lw", "B", "draw_hash", "pl_hash", "labels", "arr_key", "n_eval"):
        assert r1[k] == r2[k], k


def test_per_block_routing_not_in_anchor_v3(monkeypatch):
    import n2s.realize as RZ
    import n2s.route as RT
    calls = []
    orig = RT.route_all

    def spy(*a, **k):
        calls.append(k)
        assert "hier" not in k
        return orig(*a, **k)
    # ENG2 dispatches via routers.anchor, which imports the global router at call time.
    # Assert the behaviour at that seam instead of the removed realize.route_all alias.
    monkeypatch.setattr(RT, "route_all", spy)
    ctx = ctx_of("fx_twostage")
    S.run_method(ctx, "anchor_v3_twinE", CFG, S.Evaluator())
    assert calls
