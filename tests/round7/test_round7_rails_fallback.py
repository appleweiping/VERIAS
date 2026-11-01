"""Round 7, work package rails-fallback (comparator rule C, refine-logs/round7/diag_comparators.json): a rail bus only over
a run of rail pins with no other net's pin between them (flag railrun, Repr.rail_runs), and the rails drawn differently
before a placement falls back to the all-label drawing (flags railtee / raillab, probe.m3.drawing._rail_rungs).
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "ex_high_speed_comparator.sp").exists(), reason="ALIGN pair inputs not built")
BASE = "rules+r5+facelock+portaxis+refmirror+pairsizes+loadmirror+flowmiss+axispair"


def _t(net, cell, esc, dev):
    from n2s.route import Terminal
    return Terminal(net, cell, esc, ("pin", f"dev_{dev}", "s" if net == "vdd" else "d"))


def test_bus_runs_cut_at_other_pins():
    from n2s.realize import _bus_runs
    rail = [_t("vdd", (x, 20), "U", f"p{x}") for x in (10, 20, 30, 40)]
    others = [(t, "vdd") for t in rail]
    assert [[t.cell[0] for t in r] for r in _bus_runs(rail, "vdd", "U", 20, others)] == [[10, 20, 30, 40]]
    cut = others + [(_t("x", (25, 20), "U", "n1"), "x")]                    # another net's pin, same row, same way
    assert [[t.cell[0] for t in r] for r in _bus_runs(rail, "vdd", "U", 20, cut)] == [[10, 20], [30, 40]]
    for t in (_t("x", (25, 20), "D", "n1"),                                 # leaves the other way
              _t("x", (25, 21), "U", "n1"),                                 # another pin row
              _t("x", (45, 20), "U", "n1")):                                # outside the run
        assert len(_bus_runs(rail, "vdd", "U", 20, others + [(t, "x")])) == 1
    assert len(_bus_runs(rail, "vdd", "U", 20, others + [(_t("vdd", (25, 20), "U", "q"), "vdd")])) == 1   # same net


def _buses(others):
    from n2s.realize import _rail_buses
    from n2s.route import DIRS
    from n2s.schematic import Schematic
    sch = Schematic(name="t")
    rail = [_t("vdd", (x, 20), "U", f"p{x}") for x in (10, 20, 30)]
    foreign = _t("x", (25, 20), "U", "n1")
    reserved = {}
    for t in rail + [foreign]:
        ex, ey = DIRS[t.escape]
        for k in (1, 2):
            reserved.setdefault((t.cell[0] + ex * k, t.cell[1] + ey * k), t.net)
    blocked = set()

    def avoid(net):
        return blocked | {cc for cc, n in reserved.items() if n != net}
    bus_edges = {}
    rs = SimpleNamespace(glyph_of={"vdd": "vdd"})
    left, nid = _rail_buses(sch, [(t, "vdd") for t in rail], rs, blocked, avoid, lambda n: None,
                            lambda n, i: f"{n}#{i}", bus_edges, 0,
                            others=None if others is None else [(t, t.net) for t in rail + [foreign]])
    return [sorted(c for c in keep if c[1] == 20) for _, keep in bus_edges.values()], \
        [t.cell for t, _ in left], {k: {a[1] for e in edges for a in e} for k, (edges, _) in bus_edges.items()}


def test_rail_buses_runs():
    """Round 5 behaviour (others=None): one bus over all three pins, pushed 3 cells away by the other net's reserved
    exit and closing that pin in. Round 7 (rail_runs): the bus covers only the run left of the other pin (2 cells
    away); the pin right of it keeps its local glyph."""
    pins, left, rows = _buses(None)
    assert pins == [[(10, 20), (20, 20), (30, 20)]] and left == []
    assert min(rows["vdd#1"]) == 17                       # 3 cells above the pin row: over the reserved exit
    pins, left, rows = _buses(True)
    assert pins == [[(10, 20), (20, 20)]] and left == [(30, 20)]
    assert min(rows["vdd#1"]) == 18


def test_flags_default_off():
    from n2s.config import Repr
    from probe.m3.config import ProbeConfig
    from probe.m3.drawing import _rail_rungs
    assert not Repr().rail_runs and not Repr().rail_tees
    cfg = ProbeConfig()
    assert not (cfg.rail_runs or cfg.rail_tees or cfg.rail_label_rungs)
    assert _rail_rungs(None, None, frozenset(), cfg, "strict", {}, {}, [True]) is None     # nothing drawn when off
    # railintent: a placement of a control proposal (no 'intent_*' arrangement source) never reaches the rail rungs
    on = ProbeConfig(rail_tees=True, rail_label_rungs=True, rail_intent=True)
    assert _rail_rungs(None, SimpleNamespace(arr_source="proxy0"), frozenset(), on, "strict", {}, {}, [True]) is None


def _hsc_official_like():
    """ex_high_speed_comparator under the BASE arm (as scripts/r4_run_designer.job builds it) and the placement of its
    official-like proposal (intent 'merge' arrangement, seed 0: candidate #2 of the r6c / gate-g1 pools)."""
    from n2s.intent import rule_intent, topology_supplies
    from n2s.mirror_pairs import add_to_context, unify_axis_groups
    from n2s.search import arrangement_context
    from probe.m3.designer_search import compile_intent
    from probe.m3.place import make_state, placement
    from run_align_deepseek import load_item
    flags = BASE.split("+")[1:]
    item = load_item(INPUTS / "ex_high_speed_comparator.sp")
    item["declared_supply"] = topology_supplies(item["circuit"])
    ctx = arrangement_context(item, seed_block=0)
    ctx._r5_roles = rule_intent(ctx, "r5").port_roles
    ctx._r7_pairs, ctx._r7_loadmirror = "pairsizes" in flags, "loadmirror" in flags
    add_to_context(ctx)
    it = rule_intent(ctx, "r5")
    unify_axis_groups(ctx, it.axis_groups)
    cfg = replace(ctx.cfg, coaxial=True, label_port="keep", port_bar=True, rail_bus=True, port_outward=True,
                  inv_cols=True, glyphs=True, mirror_face=True, face_lock=True, port_axis=True, port_tap=True)
    comp = compile_intent(ctx, it)
    arr = [a for a in comp["arrangements"] if a.source == "intent_merge"][0]
    pl = placement(ctx, make_state(ctx, arr, comp["pairs"], 0, ctx.cache, cfg), cfg)[0]
    return ctx, cfg, pl, comp["labels"]


@need
def test_hsc_rails_mechanism():
    """The mechanism of rule C on its own example: the official-like HSC placement fails every wired rung because the
    precharge PMOS mp7 / mp8 (outside the NMOS latch, same row) share a vcc bus that runs 3 cells above the latch
    drains (vin_o / vip_o). railrun cuts that bus and the drawing verifies on the pitch ladder; railtee draws the rails
    as local glyphs before the all-label fallback (rung 7+); flags off leave draw() unchanged."""
    from probe.m3.drawing import RUNG_RAIL_LABELS, RUNG_TEES, draw
    ctx, cfg, pl, labels = _hsc_official_like()
    sch0, rung0, ok0, text0 = draw(ctx, pl, labels, cfg)
    if rung0 < 4:
        pytest.skip(f"premise changed: the official-like placement verifies at rung {rung0} without the rule")
    assert ok0
    sch, rung, ok, _ = draw(ctx, pl, labels, replace(cfg, rail_runs=True))
    assert ok and rung < 4 and not sch.meta.get("route_failed_nets")
    sch, rung, ok, _ = draw(ctx, pl, labels, replace(cfg, rail_tees=True))
    assert ok and RUNG_TEES <= rung < RUNG_RAIL_LABELS and not sch.meta.get("rail_buses")
    sch, rung, ok, _ = draw(ctx, pl, labels, replace(cfg, rail_label_rungs=True))
    assert ok and RUNG_RAIL_LABELS <= rung < RUNG_RAIL_LABELS + 4
    # railintent: rescued as an intent arrangement, left to the all-label fallback as a control proposal
    pl.arr_source = "intent_merge"
    _, rung, ok, _ = draw(ctx, pl, labels, replace(cfg, rail_tees=True, rail_intent=True))
    assert ok and RUNG_TEES <= rung < RUNG_RAIL_LABELS
    pl.arr_source = "proxy0"
    _, rung, _, text = draw(ctx, pl, labels, replace(cfg, rail_tees=True, rail_intent=True))
    assert (rung, text) == (rung0, text0)
    _, rung1, _, text1 = draw(ctx, pl, labels, cfg)
    assert (rung1, text1) == (rung0, text0)
