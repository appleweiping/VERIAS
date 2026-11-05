"""A109 source-defined placement controls; no official coordinates or routing oracle."""
from copy import deepcopy
from types import SimpleNamespace
import hashlib

import pytest

from n2s.place import Placement
from n2s.netlist import Device
from probe.m3.place import compensation_bridge, placement, placement_hash
from r4_run_designer import build_arm
from test_single_ended_gain_stage import circuit
from test_complete_gain_stage import dual


def context(c=None, enabled=True, gain=True):
    return build_arm({"id": "source-bridge-control", "circuit": c or circuit()},
                     single_ended_gain_stage=gain, preserve_complete_gain_stage=True,
                     compensation_bridge=enabled)


def slots(ctx):
    # A source-derived layout control with separated driver/output regions.
    if "m7" in ctx.by:
        row = {"m2": 0, "m3": 0, "m7": 0, "m0": 2, "m1": 2,
               "m5": 4, "m4": 4, "m6": 4, "c0": 2, "r0": 3}
        col = {"m2": 0, "m0": 0, "m3": 2, "m1": 2, "m5": 1,
               "m4": 0, "m7": 4, "m6": 4, "c0": 4, "r0": 4}
    else:
        row = {"M401": 0, "M402": 0, "M403": 0, "M404": 2,
               "M405": 2, "M406": 0, "M407": 2, "M408": 0, "C409": 1}
        col = {"M401": 0, "M402": 2, "M403": 1, "M404": 0,
               "M405": 2, "M406": 3, "M407": 5, "M408": 5, "C409": 4}
        # Bias outside the interstage gap: it is not a third active region.
        col["M406"] = 0; row["M406"] = 1
    pl = Placement(row=row, col=col, info=deepcopy(ctx.infos), n_rows=max(row.values()) + 1,
                   n_cols=max(col.values()) + 1, status="SOURCE_CONTROL")
    pl.flipH = {d: False for d in row}; pl.flipV = {d: False for d in row}
    return pl, {"flat": (0, pl.n_cols - 1)}, {d: "flat" for d in row}


def facts(pl):
    return {k: deepcopy(v) for k, v in pl.__dict__.items()
            if k != "compensation_bridge_report"}


@pytest.mark.parametrize("single", [False, True])
def test_proved_chain_has_one_row_source_order_and_unchanged_nonpath_geometry(single):
    ctx, _, _, _ = context(dual() if single else None)
    old, geom, groups = slots(ctx); before = facts(old); source = deepcopy(ctx.c)
    pl, geom2, groups2 = compensation_bridge(ctx, old, geom, groups)
    r = pl.compensation_bridge_report
    assert r["applied"] and ctx.c == source and facts(old) == before
    path = r["path"]; boundary = r["insertion_boundary"]
    assert len(path) == (1 if single else 2)
    assert len({pl.row[d] for d in path}) == 1
    assert [pl.col[d] for d in path] == list(range(boundary + 1, boundary + 1 + len(path)))
    for d in set(old.row) - set(path):
        assert pl.row[d] == old.row[d]
        assert pl.col[d] == old.col[d] + (len(path) if old.col[d] > boundary else 0)
        assert pl.flipH[d] == old.flipH[d] and pl.flipV[d] == old.flipV[d]
        assert pl.info[d] == old.info[d]
    assert len({(pl.row[d], pl.col[d]) for d in pl.row}) == len(pl.row)
    for d in path:
        assert not pl.info[d].vertical
        left, right = pl.rung_dirs[d]
        assert set(ctx.by[d].pins.values()) == {left, right}
        assert pl.flipH[d] == (ctx.by[d].pins["p"] != left)
        assert groups2[d] == "compensation_bridge"
    assert geom2["flat"] == (min(pl.col[d] for d in groups2 if groups2[d] == "flat"),
                              max(pl.col[d] for d in groups2 if groups2[d] == "flat"))
    again = compensation_bridge(ctx, pl, geom2, groups2)
    assert again == (pl, geom2, groups2) and placement_hash(again[0]) == placement_hash(pl)


@pytest.mark.parametrize("change", ["diode", "middle_branch", "extra_pin", "formal_middle", "unknown", "same_gate"])
def test_current_source_is_reproved_instead_of_trusting_old_success(change):
    ctx, _, _, _ = context(); pl, geom, group = slots(ctx)
    if change == "diode":
        ctx.by["m4"].pins["g"] = "bad"
    elif change == "middle_branch":
        ctx.c.devices.append(Device("extra", "res", {"p": "net2", "n": "vss"}))
    elif change == "extra_pin":
        ctx.by["c0"].pins["extra"] = "vss"
    elif change == "formal_middle":
        from n2s.netlist import PortDecl
        ctx.c.interface.ports.append(PortDecl("net2", 6, source="declared"))
    elif change == "unknown":
        ctx.c.devices.append(Device("extra", "subckt", {"p": "net3", "n": "vout"}))
    else:
        ctx.by["m7"].pins["g"] = "ibias"
    before = facts(pl); source = deepcopy(ctx.c)
    result = compensation_bridge(ctx, pl, geom, group)
    assert result == (pl, geom, group) and facts(pl) == before and ctx.c == source
    assert not pl.compensation_bridge_report["applied"]


@pytest.mark.parametrize("change", ["fixed", "alignment", "rung", "missing", "reverse", "no_overlap", "third_active", "overlap"])
def test_unproved_geometry_is_retained_without_partial_shift(change):
    ctx, _, _, _ = context(); pl, geom, group = slots(ctx)
    if change == "alignment":
        pl.align = [("pin_to_pin", "c0", "p", "m7", "g")]
    elif change == "rung":
        pl.rung_dirs = {"c0": ("net3", "net2")}
    elif change == "missing":
        del pl.row["m7"]
    elif change == "reverse":
        pl.col["m7"] = pl.col["m6"] = 1
    elif change == "no_overlap":
        pl.row["m7"] = pl.row["m6"] = 5; pl.n_rows = 6
    elif change == "third_active":
        pl.col["m4"] = 3
    elif change == "overlap":
        pl.col["m4"] = pl.col["m5"]
    before = facts(pl)
    result = compensation_bridge(ctx, pl, geom, group, fixed=change == "fixed")
    assert result == (pl, geom, group) and facts(pl) == before
    assert not pl.compensation_bridge_report["applied"]


@pytest.mark.parametrize("mode", ["off", "dependency", "r2", "a105"])
def test_default_and_other_source_paths_keep_legacy_hash(mode):
    c = circuit("cdb_lfa_comparator_not_clocked") if mode == "a105" else circuit()
    if mode == "r2":
        c.dialect = None
    ctx, _, _, _ = context(c, enabled=mode != "off", gain=mode != "dependency")
    if mode == "a105":
        pl = Placement(row={d: i for i, d in enumerate(ctx.by)}, col={d: 0 for d in ctx.by},
                       info=deepcopy(ctx.infos), n_rows=len(ctx.by), n_cols=1)
        geom, group = {"flat": (0, 0)}, {d: "flat" for d in pl.row}
    else:
        pl, geom, group = slots(ctx)
    oldhash = placement_hash(pl); before = facts(pl)
    compensation_bridge(ctx, pl, geom, group)
    assert facts(pl) == before and placement_hash(pl) == oldhash
    if mode == "off":
        assert not hasattr(pl, "compensation_bridge_report")


def test_source_path_order_and_physical_reflection_do_not_exchange_source_roles():
    c = circuit(); by = {d.name: d for d in c.devices}
    by["r0"].pins = {"p": "net2", "n": "net3"}
    by["c0"].pins = {"p": "vout", "n": "net2"}
    ctx, _, _, _ = context(c); pl, geom, group = slots(ctx); before = deepcopy(ctx.c)
    out, _, _ = compensation_bridge(ctx, pl, geom, group)
    assert out.compensation_bridge_report["path"] == ["r0", "c0"]
    assert out.rung_dirs == {"r0": ("net3", "net2"), "c0": ("net2", "vout")}
    assert out.flipH["r0"] and out.flipH["c0"] and ctx.c == before


def test_applied_hash_binds_horizontal_directions_and_refuses_repeated_width_change():
    ctx, _, _, _ = context(); pl, geom, group = compensation_bridge(ctx, *slots(ctx))
    original = placement_hash(pl)
    changed = deepcopy(pl); changed.info["c0"].vertical = True
    assert placement_hash(changed) != original
    changed = deepcopy(pl); changed.rung_dirs["c0"] = tuple(reversed(changed.rung_dirs["c0"]))
    assert placement_hash(changed) != original
    pl.col["m7"] += 1; pl.n_cols += 1; before = facts(pl)
    compensation_bridge(ctx, pl, geom, group)
    assert facts(pl) == before and not pl.compensation_bridge_report["applied"]


@pytest.mark.parametrize("kind", ["intent_flat", "proxy0", "flat"])
def test_common_placement_and_evaluator_cache_use_same_processed_geometry(monkeypatch, kind):
    import probe.m3.place as place
    import probe.m3.search as search
    ctx, cfg, _, _ = context(); original = slots(ctx)
    monkeypatch.setattr(place, "compose", lambda *a, **kw: deepcopy(original))
    monkeypatch.setattr(place, "orient", lambda *a, **kw: None)
    state = SimpleNamespace(fixed=None, conv=True, flat=kind == "flat", arr=SimpleNamespace(source=kind))
    pl, _, group = placement(ctx, state, cfg)
    assert pl.compensation_bridge_report["applied"]
    calls = []
    monkeypatch.setattr(search, "draw", lambda ctx, pl, labels, cfg: (calls.append(placement_hash(pl)) or {}, 0, True, ""))
    monkeypatch.setattr(search, "measure", lambda *args: {"verified": True})
    monkeypatch.setattr(search, "crossing_nets", lambda *args: set())
    evaluator = search.Evaluator()
    first = evaluator(ctx, state, frozenset(), cfg)
    second = evaluator(ctx, state, frozenset(), cfg)
    assert first is second and first.ph == placement_hash(pl) and first.block_of == group
    assert calls == [first.ph] and evaluator.n_computed == 1


def test_default_hash_is_exact_legacy_payload():
    ctx, _, _, _ = context(enabled=False); pl, _, _ = slots(ctx)
    items = sorted((d, pl.row[d], pl.col[d], bool(pl.flipH.get(d))) for d in pl.row)
    assert placement_hash(pl) == hashlib.sha256(repr(items).encode()).hexdigest()[:16]
