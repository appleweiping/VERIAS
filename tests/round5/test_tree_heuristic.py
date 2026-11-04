"""Bounded exact tree-distance opt-in; legacy geometry and native semantics stay checked."""
from dataclasses import replace
import hashlib
import shutil

import pytest

import n2s.route as R
from n2s.config import profile
from n2s.drawio import to_drawio
from n2s.netlist import parse_top
from n2s.place import Placement, analyze_devices, place
from n2s.realize import realize
from n2s.recognize import recognize


@pytest.mark.parametrize("bounds,tree", [
    ((0, 0, 4, 3), {(0, 0)}),
    ((-4, -3, 3, 2), {(-4, -3), (3, 2), (0, 0)}),
    ((10, -8, 15, -4), {(10, -5), (11, -5), (11, -6), (15, -4)}),
])
def test_integer_distance_field_matches_bruteforce_l1_with_translated_bounds(bounds, tree):
    router = R.Router(bounds, set(), tree_heuristic="tree_l1")
    field, reason = router._tree_l1_field(tree)
    assert reason is None
    for x in range(bounds[0], bounds[2] + 1):
        for y in range(bounds[1], bounds[3] + 1):
            assert field[y - bounds[1], x - bounds[0]] == min(abs(x - tx) + abs(y - ty) for tx, ty in tree)
    # The next call sees the grown tree; no stale field is cached on the Router.
    tree.add((bounds[2], bounds[1]))
    grown, _ = router._tree_l1_field(tree)
    assert grown[0, -1] == 0


def bends(path):
    return sum((b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1])
               for a, b, c in zip(path, path[1:], path[2:]))


@pytest.mark.parametrize("size,source,expected_expansions", [(256, (100, 60), (22137, 64)),
                                                            (512, (200, 100), (68537, 104))])
def test_sparse_l_tree_reduces_real_expansions_without_a_wall_time_assertion(size, source, expected_expansions):
    tree = {(x, 0) for x in range(size + 1)} | {(0, y) for y in range(size + 1)}
    term = R.Terminal("a", source, "R", None)
    paths, expansions = [], []
    for mode in ("bbox", "tree_l1"):
        router = R.Router((0, 0, size, size), set(), bend_cost=4, cross_cost=0, near_cost=0, par_cost=0,
                          tree_heuristic=mode)
        router.term_cells[source] = "a"
        path = router.search("a", term, tree, {}, {})
        assert path[0] == source and path[1] == (source[0] + 1, source[1]) and path[-1] in tree
        assert all(abs(b[0] - a[0]) + abs(b[1] - a[1]) == 1 for a, b in zip(path, path[1:]))
        assert router.last_search_stats["effective"] == mode
        paths.append(path)
        expansions.append(router.last_search_stats["expanded"])
    assert expansions == list(expected_expansions)
    assert expansions[1] < expansions[0] // 20
    assert paths[0] == paths[1]  # fixture-specific observation, not a general optimality guarantee
    assert len(paths[1]) - 1 == source[1] + 1 and bends(paths[1]) == 1


@pytest.mark.parametrize("kind", ["empty", "immediate_join", "blocked_first", "outside_first"])
def test_search_that_cannot_need_a_heuristic_does_not_allocate_a_field(monkeypatch, kind):
    router = R.Router((0, 0, 10, 10), {(2, 1)} if kind == "blocked_first" else set(), tree_heuristic="tree_l1")
    monkeypatch.setattr(router, "_tree_l1_field", lambda tree: pytest.fail("needless distance-field allocation"))
    src = R.Terminal("n", (1, 1) if kind != "outside_first" else (10, 1), "R", None)
    tree = set() if kind == "empty" else {(2, 1)} if kind == "immediate_join" else {(8, 8)}
    path = router.search("n", src, tree, {}, {})
    assert (path is not None) == (kind == "immediate_join")
    assert router.last_search_stats["effective"] == "not_used"
    assert router.last_search_stats["expanded"] == 0


@pytest.mark.parametrize("penalty", ["bend_cost", "cross_cost", "near_cost", "par_cost", "region_w", "hist"])
@pytest.mark.parametrize("value", [-0.25, float("nan"), float("inf")])
def test_unsafe_extra_costs_explicitly_fall_back_to_bbox(penalty, value):
    router = R.Router((0, 0, 8, 8), set(), tree_heuristic="tree_l1")
    if penalty == "hist":
        router.hist[(7, 7)] = value
    else:
        setattr(router, penalty, value)
    router.search("n", R.Terminal("n", (1, 1), "R", None), {(6, 1)}, {}, {}, max_expand=50)
    assert router.last_search_stats["effective"] == "bbox"
    assert router.last_search_stats["fallback_reason"] == "negative_or_nonfinite_penalty"
    assert router.heuristic_stats["fallback_reasons"] == {"negative_or_nonfinite_penalty": 1}


@pytest.mark.parametrize("bounds,tree,reason", [
    ((0, 0, 2_000_000, 2), {(4, 1)}, "field_cell_cap"),
    ((0, 0, 8, 8), {(9, 2)}, "out_of_bounds_tree"),
    ((0, 0, 8, 8), {(6, 1), (9, 2)}, "out_of_bounds_tree"),
    ((0.0, 0, 8, 8), {(6, 1)}, "noninteger_bounds"),
])
def test_guarded_field_fallback_does_not_allocate(monkeypatch, bounds, tree, reason):
    import numpy as np
    router = R.Router(bounds, set(), tree_heuristic="tree_l1")
    monkeypatch.setattr(np, "ones", lambda *a, **kw: pytest.fail("guard must run before allocation"))
    router.search("n", R.Terminal("n", (1, 1), "R", None), tree, {}, {}, max_expand=20)
    assert router.last_search_stats["effective"] == "bbox"
    assert router.last_search_stats["fallback_reason"] == reason


def test_invalid_policy_conflicts_and_actual_cap_hit_are_explicit():
    with pytest.raises(ValueError, match="tree_heuristic"):
        R.Router((0, 0, 5, 5), set(), tree_heuristic="manhattan")
    router = R.Router((0, 0, 8, 8), set(), tree_heuristic="tree_l1")
    with pytest.raises(ValueError, match="conflicts"):
        R.route_all({}, set(), (0, 0, 8, 8), router=router, tree_heuristic="bbox")
    path = router.search("n", R.Terminal("n", (1, 1), "R", None), {(7, 7)}, {}, {}, max_expand=0)
    assert path is None and router.last_search_stats["expansion_cap_hit"]
    assert router.last_search_stats["expanded"] == 1 and router.heuristic_stats["expansion_cap_hits"] == 1
    result = R.route_all({}, set(), (0, 0, 8, 8), router=router)
    assert result.stats["tree_heuristic"] is router.heuristic_stats
    assert result.stats["tree_heuristic"]["scope"] == "router_lifetime"
    assert router.tree_heuristic == "tree_l1"  # omission does not overwrite an existing router's policy


def _fixed_divider_fixture(engine):
    from scripts.verify_align_ngspice import DIVIDER_SOURCE
    cfg = profile(engine).replace(containers="off")
    circuit = parse_top(DIVIDER_SOURCE, "divider", top="divider", profile=engine, title=True)
    structures = recognize(circuit, cfg=cfg)
    placement = Placement(row={"R1": 0, "R2": 1, "C1": 1}, col={"R1": 0, "R2": 0, "C1": 1},
                          info=analyze_devices(circuit)[0], n_rows=2, n_cols=2)
    return cfg, circuit, structures, placement


def _assert_fixed_r3_pin_geometry(drawing):
    # Independently replayed at preserved09d4ca21: the merged serializer changes
    # label representation, not any device/pin/wire geometry or route stats.
    assert {name: {role: drawing.insts[name].pin_xy(role) for role in ("p", "n")}
            for name in ("dev_R1", "dev_R2", "dev_C1")} == {
                "dev_R1": {"p": (90, 110), "n": (150, 110)},
                "dev_R2": {"p": (120, 240), "n": (120, 300)},
                "dev_C1": {"p": (280, 240), "n": (280, 300)},
            }


@pytest.mark.parametrize("engine,expected_sha", [
    pytest.param("r2", "fc1f40fd184bab82023f1b9d1d5698f5477f6f24ed9ae65a6af00d8ef4ad25fe", id="r2-frozen"),
    # R3 serializer baseline v2: Claude1dd5d1cb escapes labels containing HTML
    # attribute text. Here '<input>:line' metadata selects literal device labels
    # instead of placeholders. Archived09d4ca21 reproduced v1 SHA0a851db6...;
    # structured XML diff has only three label/placeholder attribute changes.
    pytest.param("r3", "952a9fe692a8afa6a956f9363fd8b62b30dae1a10ba289ab9a56ac66d8108806",
                 id="r3-v2-r7-escaped-labels"),
])
def test_default_and_explicit_bbox_keep_versioned_drawing_bytes_and_route_stats(engine, expected_sha):
    cfg, circuit, structures, placement = _fixed_divider_fixture(engine)
    outputs = []
    for kwargs in ({}, {"tree_heuristic": "bbox"}):
        drawing = realize(circuit, placement, structures, cfg=cfg, route_kw=kwargs)
        text = to_drawio(drawing, writer=cfg.writer)
        outputs.append((text, drawing.meta["route_stats"]))
        assert hashlib.sha256(text.encode()).hexdigest() == expected_sha
        assert drawing.meta["route_stats"] == {"n_nets": 4, "initial_crossings": 0, "initial_failed": 0,
                                               "round_crossings": [], "round_failed": [], "best_round": 0,
                                               "final_crossings": 0, "final_failed": 0}
        if engine == "r3":
            _assert_fixed_r3_pin_geometry(drawing)
    # Policy omission is independently identical to explicit bbox; changing a
    # serializer baseline cannot make a default-policy change pass this check.
    assert outputs[0] == outputs[1]


@pytest.mark.skipif(not shutil.which("xschem") or not shutil.which("ngspice"), reason="native EDA tools unavailable")
def test_r3_v2_label_baseline_passes_actual_saved_native_pins_attributes_ports_and_simulation(tmp_path):
    from scripts.verify_align_ngspice import diagnostic_fixture, required_structural_checks_passed, verify_saved_drawing
    cfg, source, structures, placement = _fixed_divider_fixture("r3")
    default = realize(source, placement, structures, cfg=cfg, route_kw={})
    bbox = realize(source, placement, structures, cfg=cfg, route_kw={"tree_heuristic": "bbox"})
    text = to_drawio(default, writer=cfg.writer)
    assert text == to_drawio(bbox, writer=cfg.writer)
    _assert_fixed_r3_pin_geometry(default)
    saved = tmp_path / "baseline.drawio"
    saved.write_text(text)
    deck, top, bench = diagnostic_fixture("divider")
    result = verify_saved_drawing(source, saved, source_deck=deck, top=top, out_dir=tmp_path / "native", testbench=bench)
    assert result["drawing"]["status"] == "passed"
    assert required_structural_checks_passed(result), result
    assert result["pin_fidelity"]["pins_compared"] == 6
    assert result["simulation"]["status"] == "passed", result


def test_probe_forwards_only_optin_and_separates_evaluator_cache(monkeypatch):
    from probe.m3 import drawing as DR, hierarchy as H, place as PL, search as S
    from probe.m3.config import ProbeConfig
    from probe.m3.testing import ctx_of
    import n2s.realize as RZ
    cfg = ProbeConfig(production=True, gate="verified", label_port="keep")
    ctx = ctx_of("fx_ota5", cfg)
    state = PL.make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, 0, ctx.cache, cfg)
    actual_realize, options = RZ.realize, []

    def recorded(*args, **kwargs):
        options.append(kwargs["route_kw"].copy())
        return actual_realize(*args, **kwargs)

    monkeypatch.setattr(RZ, "realize", recorded)
    evaluator = S.Evaluator()
    baseline = evaluator(ctx, state, (), cfg)
    optin = evaluator(ctx, state, (), replace(cfg, tree_heuristic="tree_l1"))
    assert baseline is not optin and evaluator.n_computed == 2
    assert evaluator(ctx, state, (), cfg) is baseline
    assert "tree_heuristic" not in options[0] and options[-1]["tree_heuristic"] == "tree_l1"
    assert baseline.m["verified"] and optin.m["verified"]
    stats = optin.sch.meta["route_stats"]["tree_heuristic"]
    assert stats["requested"] == "tree_l1" and stats["effective_searches"]["tree_l1"] > 0
    assert stats["searches"] == sum(stats["effective_searches"].values())
    assert stats["expanded"] > 0 and stats["fallback_reasons"] == {}
    assert optin.m["realization_attempts"][-1]["route_stats"]["tree_heuristic"] == stats


@pytest.mark.skipif(not shutil.which("xschem") or not shutil.which("ngspice"), reason="native EDA tools unavailable")
@pytest.mark.parametrize("fixture", ["divider", "five_transistor"])
@pytest.mark.parametrize("mode", ["bbox", "tree_l1"])
def test_both_modes_preserve_source_and_pass_saved_native_pins_attributes_ports_and_simulation(fixture, mode, tmp_path):
    from n2s.pipeline import evaluate
    from scripts.verify_align_ngspice import diagnostic_fixture, required_structural_checks_passed, verify_saved_drawing
    deck, top, bench = diagnostic_fixture(fixture)
    source = parse_top(deck, top, top=top, profile="r3", title=True)
    before = {d.name: (dict(d.pins), dict(d.params), d.model) for d in source.devices}
    cfg = profile("r3").replace(containers="off", bulk_rule="bulk4")
    structures = recognize(source, cfg=cfg)
    placement = place(source, structures, cfg=cfg, seed=0, time_limit=0.3)
    drawing = realize(source, placement, structures, cfg=cfg, route_kw={"tree_heuristic": mode})
    path = tmp_path / "schematic.drawio"
    path.write_text(to_drawio(drawing), encoding="utf-8")
    assert evaluate(source, drawing, cfg=cfg)["verified"]
    result = verify_saved_drawing(source, path, source_deck=deck, top=top, out_dir=tmp_path / "native", testbench=bench)
    assert required_structural_checks_passed(result), result
    assert result["drawing"]["status"] == "passed" and result["simulation"]["status"] == "passed", result
    assert {d.name: (d.pins, d.params, d.model) for d in source.devices} == before
