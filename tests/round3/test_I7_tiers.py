"""I7 test tiers -- keeps the test files and the MVP table of refine-logs/round3/I7_design.md (section 5.3) in step.

Tiers
  GUARD        passes on HEAD and must keep passing
  MVP          must pass when the MVP lands (by correct support OR by an explicit file:line rejection)
  MVP-native   MVP, needs the xschem install (decision 1); the netlister test skips without the binary
  MVP-stretch  MVP if time allows (parameter-only ECO)
  FULL         full fix only; skipped in the MVP

`pytest -q test_I7_tiers.py` checks that every test function in the I7 files has exactly one tier.
`python test_I7_tiers.py MVP` prints the node ids of a tier (use with: pytest -q $(python test_I7_tiers.py MVP)).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ("test_I7_input_completeness.py", "test_I7_output_fidelity.py", "test_I7_identity_and_names.py")

TIERS = {
    # ---- test_I7_input_completeness.py
    "test_I7_user_counterexample_six_statements_not_silently_truncated": "MVP",
    "test_I7_truncated_parse_is_not_reported_as_verified": "MVP",
    "test_I7_element_letter_not_silently_dropped": "MVP",          # B S W J Z T generic box, K typed, A N O U rejected
    "test_I7_control_block_and_text_after_end_create_no_devices": "MVP",
    "test_I7_declared_title_is_consumed_and_recorded": "MVP",
    "test_I7_title_line_never_becomes_a_phantom_device_by_default": "MVP",
    "test_I7_auto_title_policy_rejects_an_ambiguous_first_line": "MVP",
    "test_I7_auto_title_policy_consumes_a_non_element_first_line": "MVP",
    "test_I7_no_title_policy_keeps_the_first_element": "MVP",
    "test_I7_ledger_covers_every_physical_line_and_token": "MVP",
    "test_I7_tokens_bound_to_declared_roles_or_rejected": "MVP",
    "test_I7_param_precedence_follows_the_dialect": "MVP",
    "test_I7_param_precedence_collision_without_dialect_is_rejected": "MVP",
    "test_I7_option_scale_is_applied_or_rejected": "MVP",            # MVP: rejected (no benchmark uses scale)
    "test_I7_temp_directive_is_applied_not_dropped": "MVP",
    "test_I7_unclassified_semantic_directive_is_rejected_in_strict_mode": "MVP",
    "test_I7_GUARD_meg_and_milli_suffixes": "GUARD",
    "test_I7_backslash_continuation_keeps_instances_and_ports": "MVP",
    "test_I7_align_vco_flattens_to_reference_device_count": "MVP",
    "test_I7_spectre_subckt_definition_is_not_leaked_into_top": "MVP",  # MVP: rejected with line; FULL: expanded
    "test_I7_spectre_model_statement_resolves_device_type": "MVP",      # MVP: rejected with line; FULL: applied
    "test_I7_unresolved_include_is_flagged": "MVP",
    "test_I7_param_and_instance_parameters_are_resolved_on_flatten": "MVP",
    "test_I7_global_declaration_survives_flatten": "MVP",
    "test_I7_local_net_named_like_a_rail_is_not_merged_across_instances": "MVP",
    "test_I7_blackbox_instance_does_not_vanish_on_flatten": "MVP",
    "test_I7_brace_expression_with_spaces_does_not_rebind_pins": "MVP",
    "test_I7_bjt_substrate_node_and_model_are_kept": "MVP",
    "test_I7_ltspice_mutual_inductance_directive_not_dropped": "MVP",
    "test_I7_ltspice_device_values_are_kept": "MVP",
    # ---- test_I7_output_fidelity.py
    "test_I7_spice_writer_roundtrip_preserves_models_and_parameters": "MVP",
    "test_I7_drawio_file_renetlists_with_models_and_values": "MVP",
    "test_I7_drawio_shows_values_models_and_sizes": "MVP",           # with I1 display.py (distinguish + legend)
    "test_I7_stale_visible_text_is_flagged": "MVP",
    "test_I7_value_typed_into_the_label_is_caught": "MVP",
    "test_I7_value_changed_in_edit_data_is_caught": "MVP",
    "test_I7_device_added_in_the_editor_is_named_by_reverification": "MVP",
    "test_I7_renamed_control_source_leaves_a_dangling_reference": "MVP",
    "test_I7_explicit_label_conflict_is_a_hard_error": "MVP",
    "test_I7_free_text_annotation_is_not_connectivity": "MVP",
    "test_I7_compressed_drawio_file_is_read": "MVP",
    "test_I7_xschem_schematic_carries_values_and_models": "MVP-native",
    "test_I7_xschem_netlister_reproduces_the_source_attribute_exactly": "MVP-native",
    "test_I7_native_ltspice_output_roundtrips_with_values": "FULL",
    "test_I7_incremental_update_keeps_unchanged_devices_in_place": "FULL",
    "test_I7_weave_adapter_keeps_distinct_ground_nets": "MVP",
    "test_I7_prompt_view_is_frozen_byte_identical": "MVP",
    "test_I7_current_prompt_keeps_model_size_and_control_source": "MVP",
    # ---- test_I7_identity_and_names.py
    "test_I7_inline_comment_on_continuation_line_is_stripped": "MVP",
    "test_I7_duplicate_instance_names_are_rejected": "MVP",
    "test_I7_spice_writer_round_trip_keeps_instance_identity": "MVP",
    "test_I7_renetlisted_drawing_reproduces_every_source_net_name": "MVP",
    "test_I7_reversed_transformer_winding_is_not_equivalent": "MVP",   # with I1 verify (oriented passives)
    "test_I7_capacitor_with_initial_condition_is_oriented": "MVP",     # with I1 verify
    "test_I7_GUARD_uncoupled_passives_stay_orientation_free": "GUARD",
    "test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader": "GUARD",
    "test_I7_ltspice_values_match_an_independent_symattr_scan": "MVP",
    "test_I7_parameter_only_update_keeps_geometry_and_reverifies": "MVP-stretch",
}


def _functions(fname):
    tree = ast.parse((HERE / fname).read_text(encoding="utf-8"))
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]


def test_I7_GUARD_every_test_has_exactly_one_tier():
    found = {f: fn for fn in FILES for f in _functions(fn)}
    untiered = sorted(set(found) - set(TIERS))
    stale = sorted(set(TIERS) - set(found))
    assert not untiered and not stale, f"untiered: {untiered}; tier entries without a test: {stale}"
    assert set(TIERS.values()) <= {"GUARD", "MVP", "MVP-native", "MVP-stretch", "FULL"}


if __name__ == "__main__":
    want = set(sys.argv[1:]) or {"MVP"}
    for fn in FILES:
        for f in _functions(fn):
            if TIERS.get(f) in want:
                print(f"{fn}::{f}")
