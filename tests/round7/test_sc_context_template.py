"""The complete SC bench is one circuit; regions are layout-only partitions."""
from copy import copy, deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from n2s.align_inputs import prepare_pair, registry_for, source_parse_context
from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import _page_circuit
from n2s.place import Placement, analyze_devices
from n2s.sc_context_template import analyze_sc_context, compose_sc_context, place_sc_context
from n2s.sc_template import detect, layout, placement


ROOT = Path(__file__).resolve().parents[2]
CASE = "cdb_lfa_switched_capacitor_filter"
RAILS = {"0", "agnd", "vss", "vdd", "vdd!"}
CORE = {"xi0", "m0", "m3", "m4", "m5", "m6", "m7", "m8", "m9", "m10", "m11", "m12", "m14",
        *("c" + str(i) for i in range(10))}
CONTEXT = {"i5", "xi3", "xi13", "v0", "v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11"}
CUTS = {"agnd", "id", "phi1", "phi2", "vbiasn", "vbiasp1", "vbiasp2", "vdd", "vinn", "vinp", "voutn", "voutp", "vss"}


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    out = tmp_path_factory.mktemp("sc-context-source")
    row = prepare_pair(ROOT / "data/align_pairs" / CASE,
                       {"id": CASE, "images": [], "primary_netlist": "2019_06_19_SC_Filter_testbench.sp"}, out)
    assert row["input_status"] == "parsed", row
    design = parse_design(Path(row["normalized_path"]).read_text(), CASE, top=row["top"],
                          title=False, registry=registry_for(row), **source_parse_context(row))
    return design, _page_circuit(design.view(()))


def test_actual_source_partition_retains_every_root_context_and_leaf(source):
    design, c = source
    original = deepcopy(c)
    a = analyze_sc_context(c, RAILS)
    assert a["core"] == CORE
    assert a["context"] == CONTEXT
    assert not a["core"] & a["context"]
    assert a["core"] | a["context"] == {d.name for d in c.devices}
    assert a["report"]["root_devices"] == 38
    assert len(design.instances) == 14
    assert len(design.flatten().devices) == 76
    assert sum(len(d.pins) for d in design.flatten().devices) == 254
    assert a["report"]["analysis_input_boundaries"] == ["vinn", "vinp"]
    assert set(a["report"]["cut_net_incidence"]) == CUTS
    assert c == original
    assert c.interface.ports == [] and c.ports == []
    assert detect(c, RAILS) is None


def test_cut_incidence_preserves_repeated_id_roles_and_distinct_rails(source):
    _, c = source
    a = analyze_sc_context(c, RAILS)
    cut = a["report"]["cut_net_incidence"]
    assert cut["id"]["core"] == [{"device": "xi0", "role": "D1"},
                                  {"device": "xi0", "role": "vbiasnd"}]
    for net, row in cut.items():
        for region in ("core", "context"):
            expected = [{"device": d.name, "role": role} for d in sorted(c.devices, key=lambda d: d.name)
                        if d.name in a[region] for role, actual in d.pins.items() if actual == net]
            assert row[region] == expected
    by = {d.name: d for d in c.devices}
    assert by["v8"].pins == {"p": "vss", "n": "0"}
    assert by["v9"].pins["p"] == "vdd" and by["v11"].pins["p"] == "vdd!"
    assert by["v5"].pins["p"] == "vbias_cm"


def test_source_statement_reordering_does_not_change_regions_or_incidence(source):
    _, c = source
    reordered = copy(c)
    reordered.devices = list(reversed(c.devices))
    a, b = analyze_sc_context(c, RAILS), analyze_sc_context(reordered, RAILS)
    assert a["report"] == b["report"]
    assert layout(a["structure"]) == layout(b["structure"])


def context_for(c):
    infos, _ = analyze_devices(c)
    return SimpleNamespace(c=c, by={d.name: d for d in c.devices}, infos=infos,
                           rm=SimpleNamespace(supply={"vdd", "vdd!"}, ground={"0", "agnd", "vss"}))


def region_placements(c):
    a = analyze_sc_context(c, RAILS)
    ctx = context_for(c)
    core_ctx = copy(ctx)
    core_ctx.c = a["core_circuit"]
    core_pl = placement(core_ctx, a["structure"])
    names = sorted(a["context"])
    cp = Placement(row={n: 20 + i // 5 for i, n in enumerate(names)},
                   col={n: 30 + i % 5 for i, n in enumerate(names)},
                   info={n: ctx.infos[n] for n in names},
                   flipH={n: i % 2 == 0 for i, n in enumerate(names)},
                   flipV={n: i % 3 == 0 for i, n in enumerate(names)},
                   status="TEST_EXISTING_CONTEXT_PLACEMENT")
    return a, core_pl, cp


def test_composition_preserves_core_geometry_actual_flips_and_wired_cut_pieces(source):
    _, c = source
    a, core, cp = region_placements(c)
    pl = compose_sc_context(c, a, core, cp)
    assert set(pl.row) == CORE | CONTEXT == set(pl.info)
    assert len(set(zip(pl.row.values(), pl.col.values()))) == 38
    moved = {r["device"]: r for r in pl.sc_context_report["sc_provisional_slot_normalization"]}
    assert set(moved) == {"c2", "c5", "c8", "c9"}
    assert {n: pl.row[n] for n in CORE - set(moved)} == {n: core.row[n] for n in CORE - set(moved)}
    assert pl.row["c2"] == pl.row["c8"] == core.row["xi0"] - 1
    assert pl.row["c5"] == pl.row["c9"] == core.row["xi0"] + 1
    assert {n: pl.col[n] for n in CORE} == core.col
    assert pl.align == core.align
    for n in CONTEXT:
        assert pl.flipH[n] == cp.flipH[n] and pl.flipV[n] == cp.flipV[n]
    assert min(pl.row[n] for n in CONTEXT) == max(pl.row[n] for n in CORE) + 3
    assert set(pl.split_nets) == CUTS - RAILS - {"phi1", "phi2"}
    assert pl.split_wired == set(pl.split_nets)
    assert pl.sc_context_report["single_core_pin_source_stubs"] == ["vbiasn", "vbiasp1", "vbiasp2"]
    for net, names in pl.split_nets.items():
        assert set(names) == (CORE if net in {"vbiasn", "vbiasp1", "vbiasp2"} else CONTEXT)
    assert pl.auto_labels == set()
    assert pl.sc_context_report["reference_inputs"] == []


@pytest.mark.parametrize("target", ["v5", "i5", "v8", "xi3", "xi13"])
def test_composition_rejects_omitted_context_placement_devices(source, target):
    _, c = source
    a, core, cp = region_placements(c)
    cp.row.pop(target)
    with pytest.raises(ValueError, match="exact source region"):
        compose_sc_context(c, a, core, cp)


def test_composition_rejects_overlapping_region_slots_and_duplicate_identities(source):
    _, c = source
    a, core, cp = region_placements(c)
    cp.row["xi13"], cp.col["xi13"] = cp.row["xi3"], cp.col["xi3"]
    with pytest.raises(ValueError, match="overlapping slots"):
        compose_sc_context(c, a, core, cp)
    duplicate = copy(c)
    duplicate.devices = c.devices + [next(d for d in c.devices if d.name == "v8")]
    with pytest.raises(ValueError, match="unique source device identities"):
        analyze_sc_context(duplicate, RAILS)
    a["context"] = a["context"] - {"i5"}
    with pytest.raises(ValueError, match="partition every actual root device"):
        compose_sc_context(c, a, core, cp)


def test_composition_rejects_stale_or_incomplete_actual_cut_incidence(source):
    _, c = source
    a, core, cp = region_placements(c)
    a["report"]["cut_net_incidence"]["id"]["core"].pop()
    with pytest.raises(ValueError, match="every actual source pin role"):
        compose_sc_context(c, a, core, cp)
    a, core, cp = region_placements(c)
    changed = deepcopy(c)
    next(d for d in changed.devices if d.name == "v5").pins["p"] = "vbiasn"
    with pytest.raises(ValueError, match="every actual source pin role"):
        compose_sc_context(changed, a, core, cp)


def test_reject_ambiguous_ota_and_unsupported_core_channel(source):
    _, c = source
    ambiguous = deepcopy(c)
    extra = deepcopy(next(d for d in c.devices if d.name == "xi0"))
    extra.name = "another_actual_ota"
    ambiguous.devices.append(extra)
    assert analyze_sc_context(ambiguous, RAILS) is None
    unsupported = deepcopy(c)
    next(d for d in unsupported.devices if d.name == "m6").pins["g"] = "not_a_clock"
    assert analyze_sc_context(unsupported, RAILS) is None


def test_actual_existing_context_leaf_placer_retains_full_root(source):
    from scripts.r4_run_designer import build_arm
    _, c = source
    ctx, cfg, _, _ = build_arm({"id": "sc_context_contract", "circuit": c}, "rules+r5+r7", 0)
    original = deepcopy(ctx.c)
    pl = place_sc_context(ctx, cfg=cfg)
    assert pl.status == "SC_CONTEXT_TEMPLATE"
    assert set(pl.row) == CORE | CONTEXT
    assert set(pl.info) == CORE | CONTEXT
    assert ctx.c == original
    assert ctx.c.interface.ports == []
    assert pl.sc_context_report["source_circuit_unchanged"] is True
    assert pl.sc_context_report["source_interface_ports"] == []
    assert pl.sc_context_report["source_port_list"] == []
    assert pl.sc_context_report["source_pin_roles"] == sum(len(d.pins) for d in c.devices)
    assert pl.sc_context_report["context_placement"]["n_solves"] >= 1
    assert pl.sc_context_report["context_placement"]["requested_deterministic_seconds"] == 1
