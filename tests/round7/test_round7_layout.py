"""Round 7 (layout conventions by cause, refine-logs/round7/): latch pairs, split transistors, reference mirrors, own-name
sizes in mirror-pair detection, load-mirror-linked stages, series stacks, the objective's new terms and the facing lock.
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "data/align_pairs/inputs"
need = pytest.mark.skipif(not (INPUTS / "cdb_wl_adder.sp").exists(), reason="ALIGN pair inputs not built")


def _ctx(name):
    from run_align_deepseek import load_item
    from probe.m3.config import ProbeConfig
    from probe.m3.context import build_ctx
    return build_ctx(load_item(INPUTS / f"{name}.sp"), ProbeConfig(seed_block=0, gate="verified", production=True,
                                                                    llm_pairs="on"))


def _parse(text):
    from n2s.netlist import parse_top
    return parse_top(text, "t", profile="r3", title=False)


def test_cross_coupled():
    from probe.m3.place import cross_coupled
    c = _parse(".subckt t a b s vdd\nm1 a b s s nmos\nm2 b a s s nmos\nm3 a vdd s s nmos\n.ends t\n")
    by = {d.name.lower(): d for d in c.devices}
    assert cross_coupled(by["m1"], by["m2"])
    assert not cross_coupled(by["m1"], by["m3"])


@need
def test_split_stacks_adder():
    from probe.m3.place import split_stacks
    assert split_stacks(_ctx("cdb_wl_adder")) == (("MN0", "MN1"), ("MP1", "MP0"))


@need
def test_reference_mirrors():
    from n2s.intent import reference_mirrors
    for name, want in [("cdb_lfa_five_transistor_ota", [["xn3", ["xn2"]]]),
                       ("cdb_tb_single_ended_ota_testbench_2s_ota", [["m4", ["m5", "m6"]]]),
                       ("ex_telescopic_ota", [["m1", ["m2"]]])]:
        ctx = _ctx(name)
        assert reference_mirrors(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground)) == want, name
    ctx = _ctx("cdb_wl_adder")                       # no diode-connected reference
    assert reference_mirrors(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground)) == []


def test_canonical_size_signature():
    from n2s.mirror_pairs import _sig
    c = _parse(".subckt t a b s\nm5 a a s s nmos w='m5_w*1' l=m5_l\nm7 b a s s nmos w='m7_w*1' l=m7_l\n.ends t\n")
    by = {d.name.lower(): d for d in c.devices}
    assert _sig(by["m5"]) != _sig(by["m7"])
    assert _sig(by["m5"], canon=True) == _sig(by["m7"], canon=True)


@need
def test_detect_r7_adds_testbench_pairs():
    from n2s.intent import rule_intent
    from n2s.mirror_pairs import detect
    ctx = _ctx("cdb_tb_single_ended_ota_testbench_cm_ota")
    roles = rule_intent(ctx, "r5").port_roles
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    old = set(detect(ctx.c, rails, roles)["pairs"])
    new = set(detect(ctx.c, rails, roles, r7=True)["pairs"])
    assert old <= new and {("m5", "m7"), ("m10", "m6")} <= new


@need
def test_load_mirror_and_series_stacks():
    from n2s.intent import _load_mirror_linked, series_stacks
    ctx = _ctx("cdb_lfa_current_mirror_ota")
    stacks = series_stacks(ctx)
    assert stacks and all(len(p) == 2 for p in stacks)
    st = ctx.h.stage_ids
    linked = [(a, b) for i, a in enumerate(st) for b in st[i + 1:]
              if _load_mirror_linked(ctx, ctx.h.units[a].devices, ctx.h.units[b].devices)]
    assert linked                                    # the PMOS load mirror joins the input and output stages


def _intent(**kw):
    from n2s.intent import Intent
    return Intent(**kw)


def test_objective_reference_terms():
    from n2s.designer_fidelity import Layout
    from n2s.designer_objective import designer_cost_layout
    it = _intent(references=[["r", ["o"]]])
    ok = Layout(centers={"r": (0, 0), "o": (100, 0)}, gate_side={"r": "right", "o": "left"})
    t = designer_cost_layout(ok, it, {})
    assert t["ref_miss"] == 0 and t["face_miss"] == 0
    away = Layout(centers={"r": (0, 0), "o": (100, 0)}, gate_side={"r": "left", "o": "left"})
    assert designer_cost_layout(away, it, {})["face_miss"] == 1
    right = Layout(centers={"r": (200, 0), "o": (100, 0)}, gate_side={"r": "left", "o": "right"})
    assert designer_cost_layout(right, it, {})["ref_miss"] == 1
    below = Layout(centers={"r": (0, 300), "o": (100, 0)})
    assert designer_cost_layout(below, it, {})["ref_miss"] == 1


def test_objective_flow_and_axis_per_pair():
    from n2s.designer_fidelity import Layout
    from n2s.designer_objective import designer_cost_layout
    it = _intent(stacks=[["t", "b"]])
    up = Layout(centers={"t": (0, 0), "b": (0, 100)})
    down = Layout(centers={"t": (0, 100), "b": (0, 0)})
    assert designer_cost_layout(up, it, {})["flow_miss"] == 0
    assert designer_cost_layout(down, it, {})["flow_miss"] == 1
    assert "flow_miss" not in designer_cost_layout(down, _intent(), {})
    # three pairs of one axis group: two about x=0, one about x=1000 -> one cluster extra, one pair off the axis
    groups = [{"id": "S1", "name": "core", "devices": ["a1", "b1", "a2", "b2", "a3", "b3"]}]
    lay = Layout(centers={"a1": (-100, 0), "b1": (100, 0), "a2": (-200, 100), "b2": (200, 100),
                          "a3": (900, 200), "b3": (1100, 200)})
    base = dict(groups=groups, pairs=[["a1", "b1"], ["a2", "b2"], ["a3", "b3"]], axis_groups=[["S1"]])
    assert designer_cost_layout(lay, _intent(**base), {})["axis_excess"] == 1
    assert designer_cost_layout(lay, _intent(axis_per_pair=True, **base), {})["axis_excess"] == 1
    groups4 = [{"id": "S1", "name": "core", "devices": ["a1", "b1", "a2", "b2", "a3", "b3", "a4", "b4"]}]
    lay4 = Layout(centers={"a1": (-100, 0), "b1": (100, 0), "a2": (-200, 100), "b2": (200, 100),
                           "a3": (900, 200), "b3": (1100, 200), "a4": (800, 300), "b4": (1200, 300)})
    base4 = dict(groups=groups4, pairs=[["a1", "b1"], ["a2", "b2"], ["a3", "b3"], ["a4", "b4"]],
                 axis_groups=[["S1"]])
    assert designer_cost_layout(lay4, _intent(**base4), {})["axis_excess"] == 1      # one extra axis
    assert designer_cost_layout(lay4, _intent(axis_per_pair=True, **base4), {})["axis_excess"] == 2   # two pairs off


def test_label_f1_ignores_nets_the_reference_does_not_draw():
    """Round 7 metric fix: a label on a net that touches only devices the official drawing omits is not scored."""
    from n2s.designer_fidelity import Layout, Reference, score
    ref_lay = Layout(centers={"m1": (0, 0), "m2": (100, 0)}, kinds={"m1": "nmos", "m2": "nmos"})
    ref = Reference(circuit="t", layout=ref_lay, pairs=[], groups=[], merges={}, subckts=set(), rails=set(),
                    port_sides={}, abstract_kinds={}, net_devices={"a": {"m1"}, "hidden": {"m9"}})
    gen = Layout(centers={"m1": (0, 0), "m2": (100, 0), "m9": (200, 0)}, kinds={"m1": "nmos", "m2": "nmos"},
                 label_nets={"hidden"})
    assert score(gen, ref)["label_f1"] is None          # only an undrawn net is labelled: nothing to compare
    gen.label_nets = {"hidden", "a"}
    assert score(gen, ref)["label_f1"] == 0.0           # a drawn net labelled where the reference wires it
