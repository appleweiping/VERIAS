"""Opt-in root coverage and source-safe actual-page name annotations."""
from copy import deepcopy
from dataclasses import replace

import pytest

from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import _page_circuit, render_hierarchy
from n2s.schematic import TEXT_ROLES
from scripts.r4_run_designer import build_arm
from scripts.run_sc_hierarchy_review import annotate_gate_output_names, root_placement


INV = """.global 0
.subckt inv GND VDD VIN VOUT
M0 VOUT VIN GND GND nmos w=1u l=1u
M1 VOUT VIN VDD VDD pmos w=2u l=1u
.ends inv
"""
MIXED = INV + "XI1 GND VDD IN MID inv\nR1 MID OUT 1k\nC1 OUT GND 1p\n"
LOOP = INV + "XI1 GND VDD CLK A inv\nXI2 GND VDD A B inv\nXI3 GND VDD B A inv\n"


def context(text):
    design = parse_design(text, "root", title=False, ground_aliases=False)
    circuit = _page_circuit(design.view())
    ctx, cfg, _, _ = build_arm({"id": "root", "circuit": circuit}, "rules+r5+r7", 0)
    return design, circuit, ctx, cfg


def test_mixed_source_requires_explicit_root_opt_in_without_invented_formals():
    _, circuit, ctx, cfg = context(MIXED)
    original = deepcopy(circuit)
    with pytest.raises(ValueError, match="no existing source-connectivity"):
        root_placement(ctx, cfg)
    assert root_placement(ctx, cfg, generic_root_r7=True) == (None, "generic_R7")
    assert circuit == original
    assert circuit.ports == circuit.interface.ports == []
    assert circuit.interface.source == "inferred"


def test_opt_in_does_not_replace_an_existing_logic_template():
    _, before_c, before_ctx, before_cfg = context(LOOP)
    _, after_c, after_ctx, after_cfg = context(LOOP)
    before, old_kind = root_placement(before_ctx, before_cfg)
    after, new_kind = root_placement(after_ctx, after_cfg, generic_root_r7=True)
    assert old_kind == new_kind == "logic_loop"
    assert before.row == after.row and before.col == after.col
    assert before_c == after_c


@pytest.fixture
def actual_page():
    design = parse_design(MIXED, "root", title=False, ground_aliases=False)
    bundle = render_hierarchy(design, time_limit=.1)
    return _page_circuit(design.view()), bundle.pages["top"].schematic


def physical(schematic):
    return ({k: v for k, v in schematic.insts.items() if v.role not in TEXT_ROLES},
            schematic.wires, schematic.dots, schematic.hports)


def test_actual_node_annotations_preserve_every_physical_terminal_and_source(actual_page):
    source, schematic = actual_page
    old_source, old_physical = deepcopy(source), deepcopy(physical(schematic))
    report = annotate_gate_output_names(schematic, source, all_nodes=True)
    assert report["requested_output_nets"] == ["MID"]
    assert report["all_gate_outputs_named"]
    assert not report["missing_gate_output_names"]
    assert physical(schematic) == old_physical
    assert source == old_source and not source.ports


def test_source_schema_cannot_restore_a_missing_actual_gate_output_pin(actual_page):
    source, schematic = actual_page
    instance = next(i for i in schematic.insts.values() if i.dev == "XI1")
    pins = dict(instance.sym.pins)
    del pins["VOUT"]
    instance.sym = replace(instance.sym, pins=pins)
    with pytest.raises(ValueError, match="actual saved gate output role unavailable"):
        annotate_gate_output_names(schematic, source, all_nodes=True)


def test_sink_gate_side_cli_requires_both_explicit_convergence_opt_ins(monkeypatch):
    from scripts import run_sc_hierarchy_review as runner
    calls = []
    monkeypatch.setattr(runner, "run", lambda *a, **kw: calls.append(kw) or {
        "status": "strict_structure_passed_layout_review_pending"})
    base = ["--manifest", "unused.json", "--out", "unused-out"]
    for flags in (["--convergence-sink-gate-side"],
                  ["--generic-root-r7", "--convergence-sink-gate-side"]):
        with pytest.raises(SystemExit) as exc:
            runner.main(base + flags)
        assert exc.value.code == 2
    assert not calls
    assert runner.main(base) == 0
    assert calls[-1]["convergence_sink_gate_side"] is False
    assert calls[-1]["annotation_position_fallback"] is None
    assert runner.main(base + ["--generic-root-r7", "--infer-undeclared-convergence",
                              "--convergence-sink-gate-side"]) == 0
    assert calls[-1]["convergence_sink_gate_side"] is True
    assert runner.main(base + ["--annotation-position-fallback", "thirds"]) == 0
    assert calls[-1]["annotation_position_fallback"] == "thirds"


def test_annotation_fallback_is_explicit_and_forwarded_without_changing_default(actual_page, monkeypatch):
    from n2s import net_annotations
    source, schematic = actual_page
    original = net_annotations.annotate_net_names
    calls = []
    def spy(sch, nets=None, **kwargs):
        calls.append(kwargs)
        return original(sch, nets=nets)
    monkeypatch.setattr(net_annotations, "annotate_net_names", spy)
    annotate_gate_output_names(schematic, source, all_nodes=True)
    annotate_gate_output_names(schematic, source, all_nodes=True, position_fallback="thirds")
    assert calls == [{}, {"position_fallback": "thirds"}]
