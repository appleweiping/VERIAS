# Round 3 — acceptance manifest (tests that define "done" per work package)

Kept by WP0 (`ROUND3_PLAN.md` §3.3 last row, §3.5). Governing documents: `refine-logs/ROUND3_DECISIONS.md` (wins over
everything), `refine-logs/ROUND3_PLAN.md`. Written 2026-10-14 at the `r3-skeleton` candidate (HEAD d107a95 + WP0).

Conventions
- Node ids are relative to the repository root. `name[*]` = every parametrization of the test.
- A WP is done when every node id in its row is green **minus the superseded assertions** listed below. Superseded
  assertions are never silently skipped: the owner edits the assertion as stated here (or skip-marks the test with
  `pytest.mark.skip(reason="superseded: ACCEPTANCE.md <id>")`) in the same change that turns the rest green.
- "(with WP-x)" = joint acceptance; the first-named WP integrates. "harness" = a gate that is a server run, not a
  pytest node; its command and log location are recorded when it is run.
- Items marked **[WP0 assignment]** are tests §3.5 names for no package; WP0 assigned them by subject. Items marked
  **[conflict]** need a decision by the lead before the owner can make them green.
- Server environment for every gate (R-5): `PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2`, N2S_ABL unset,
  python `/media/lenovo/data2/anaconda3/envs/n2s/bin/python`, no live LLM/VLM call (no keys in the test environment).

Status at WP0 (measured on the server, untouched round-2 tree vs WP0 tree, same run): no test went from passed to
not passed; 19 went from failed to passed: the 15 I5 config-mapping cases (implemented by WP0), the two structural I4
"imports only the netlist IR" checks (the stub `comprehension.py` imports nothing), the I4 determinism GUARD (load
flake on the round-2 engine, K8; green on both trees when re-run at lower load) and one vacuous pass (K7); plus the 85
new WP0 tests. Every other round-3 contract
test still fails, now on `NotImplementedError` where it used to fail on `ImportError`. Logs:
`/media/lenovo/data2/netlist2schematic/r3/wp0/compare_tests.out`.

---------------------------------------------------------------------------------------------------------------------

## WP0 — skeleton & integration

| Gate | Node ids / command |
|---|---|
| all stub modules import; stubs raise `NotImplementedError`; IR defaults; config; schema; verdict | `tests/round3/test_WP0_skeleton.py` (all) |
| round-2 regression tests | `tests/test_round2_fixes.py` (all; the Weave/ELK tests skip without node) |
| I1 Weave-reader GUARD | `tests/round3/test_I1_final_contract.py::test_GUARD_ltspice_reference_ir_matches_weave_reader` |
| I2 unedited-drawing GUARD | `tests/round3/test_I2_final_r3b.py::test_GUARD_unedited_drawing_verifies` |
| I3 A16, C1, C3 | `tests/round3/test_I3_contract_r3.py::test_A16_GUARD_rules_bonl_is_the_unchanged_legacy_row`, `::test_C1_GUARD_planner_prompt_still_hits_the_saved_response_cache`, `::test_C3_GUARD_margin_source_seed_blocks_are_reproducible` |
| I4 default-score and determinism guards | `tests/round3/test_I4_selection_score_v2.py::test_default_reproduces_published_scores`, `tests/round3/test_I4_stimuli_toggle.py::test_regenerating_a_logged_candidate_is_deterministic` |
| I7 four GUARDs | `tests/round3/test_I7_input_completeness.py::test_I7_GUARD_meg_and_milli_suffixes`, `tests/round3/test_I7_identity_and_names.py::test_I7_GUARD_uncoupled_passives_stay_orientation_free`, `::test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader`, `tests/round3/test_I7_tiers.py::test_I7_GUARD_every_test_has_exactly_one_tier` |
| every other GUARD-named test stays green (they pass on round 2 and must keep passing) | `test_I1_contract_r3.py::test_GUARD_spectre_1M_equals_spice_1meg`, `::test_GUARD_spice_scale_factors_are_case_insensitive`, `::test_GUARD_drain_source_swap_with_areas_swapped_is_equivalent`, `::test_GUARD_multiplier_is_not_parallel_devices`, `::test_GUARD_drawio_resave_still_verifies` (skips without the draw.io app); `test_I1_param_equivalence.py::test_GUARD_equal_values_in_different_spellings_stay_equivalent`, `::test_GUARD_mos_drain_source_symmetry_kept`; `test_I2_contract_r3.py::test_GUARD_node0_as_unlabeled_ground_verifies`, `::test_GUARD_swap_of_identical_devices_is_accepted`, `::test_GUARD_translated_drawing_verifies`, `::test_GUARD_mirrored_drawing_verifies`, `::test_GUARD_markup_around_names_verifies`, `::test_GUARD_free_note_is_not_a_net_name`, `::test_GUARD_reference_side_relabelings_verify`, `::test_GUARD_equivalent_ignores_internal_net_names`; `test_I6_final_contract.py::test_legacy_hint_text_frozen` |
| `profile='r2'` bit-identical | harness: 12 smoke circuits (AG-dev S/M/L/XL `ag2390 ag2504 ag0469 ag0205`; ALIGN `al_five_transistor_ota al_telescopic_ota al_double_tail_sense_amplifier al_switched_capacitor_filter`; LTspice `lt_A_class_amplifier_bjt lt_Example_of_mutually_coupled_inductors lt_Double_stage_common_emitter_amplifier lt_Common_emitter_amplifier_design`) × {`rules`, `rules_bon`}: every `.drawio`, every `.cands.json` and every metric row (minus wall time) byte-identical between the untouched round-2 tree and the candidate tree. Script `r3/wp0/smoke_wp0.py`, comparison `r3/wp0/compare_smoke.sh` (server). Result at WP0 (`r3/wp0/run_smoke3.sh`, load ≈ 6-12): 36/36 artifacts and all 24 metric rows byte-identical, 0 of 95 CP-SAT solves at the wall cap. Two pitfalls measured at WP0: (1) never launch a gate with `python -I`/`-E`: they ignore `PYTHONHASHSEED`, string hashing is then randomized per run and the round-2 engine (set iteration in placement and VF2 mappings) stops being reproducible across runs (the harness now asserts `sys.flags.hash_randomization == 0`); (2) under heavy load (≈ 130 on 40 cores) CP-SAT solves can exceed the 120 s wall-clock safety cap that `place.py` sets even in deterministic mode (I5 §5.4.4) and then differ between identical runs; compare such circuits at low load or with the harness flag `WP0_NOCAP=1` (lifts the cap identically in both trees; `WP0_SOLVELOG` logs every solve). Re-run the smoke for every later change to `netlist.py`/`schematic.py` until R-3 takes over. |

## WP-A — strict front end & IR behaviour

- `tests/round3/test_I7_input_completeness.py` — all MVP-tier tests (`python tests/round3/test_I7_tiers.py MVP` lists
  them; 51 cases with parametrizations; Spectre beyond instance syntax passes by explicit rejection):
  `test_I7_user_counterexample_six_statements_not_silently_truncated`, `test_I7_truncated_parse_is_not_reported_as_verified`,
  `test_I7_element_letter_not_silently_dropped[*]`, `test_I7_control_block_and_text_after_end_create_no_devices`,
  `test_I7_declared_title_is_consumed_and_recorded`, `test_I7_title_line_never_becomes_a_phantom_device_by_default`,
  `test_I7_auto_title_policy_rejects_an_ambiguous_first_line`, `test_I7_auto_title_policy_consumes_a_non_element_first_line`,
  `test_I7_no_title_policy_keeps_the_first_element`, `test_I7_ledger_covers_every_physical_line_and_token`,
  `test_I7_tokens_bound_to_declared_roles_or_rejected[*]`, `test_I7_param_precedence_follows_the_dialect[*]`,
  `test_I7_param_precedence_collision_without_dialect_is_rejected`, `test_I7_option_scale_is_applied_or_rejected`,
  `test_I7_temp_directive_is_applied_not_dropped`, `test_I7_unclassified_semantic_directive_is_rejected_in_strict_mode[*]`,
  `test_I7_backslash_continuation_keeps_instances_and_ports`, `test_I7_align_vco_flattens_to_reference_device_count[*]`,
  `test_I7_spectre_subckt_definition_is_not_leaked_into_top`, `test_I7_spectre_model_statement_resolves_device_type`,
  `test_I7_unresolved_include_is_flagged`, `test_I7_param_and_instance_parameters_are_resolved_on_flatten`,
  `test_I7_global_declaration_survives_flatten`, `test_I7_local_net_named_like_a_rail_is_not_merged_across_instances`,
  `test_I7_blackbox_instance_does_not_vanish_on_flatten`, `test_I7_brace_expression_with_spaces_does_not_rebind_pins`,
  `test_I7_bjt_substrate_node_and_model_are_kept`; the two LTspice tests (`test_I7_ltspice_mutual_inductance_directive_not_dropped`,
  `test_I7_ltspice_device_values_are_kept`) are WP-E (with WP-I)
- `tests/round3/test_I7_identity_and_names.py::test_I7_inline_comment_on_continuation_line_is_stripped[*]` (×2),
  `::test_I7_duplicate_instance_names_are_rejected[*]` (×2), `::test_I7_spice_writer_round_trip_keeps_instance_identity[*]`
  (×2, with WP-E `write_spice`)
- `tests/round3/test_I1_final_contract.py` group K (parser ×4): `::test_x_params_keyword_is_not_a_pin`,
  `::test_behavioural_source_is_rejected_or_kept_never_dropped`, `::test_bjt_polarity_is_not_guessed_silently`,
  `::test_drain_source_areas_on_one_net_compare_as_a_multiset` (with WP-B); group G
  `::test_spectre_instance_syntax_sets_dialect_without_simulator_line`; scoped-param flatten
  `::test_scoped_param_flatten_keeps_expression_and_per_scope_value` (with WP-B)
- `tests/round3/test_I8_pdk_hierarchy_inputs.py` (all 7)
- `tests/round3/test_I8_final_contract.py::test_flatten_binds_subckt_defaults_instance_overrides_and_params`,
  `::test_xschem_sim_mode_primitives_are_typed_devices[*]` (×3, with WP-I `pdk.py`)
- `tests/round3/test_I2_final_r3b.py::test_global_directive_is_honoured_by_flatten`
- `tests/round3/test_I2_contract_r3.py` group F: `::test_flatten_keeps_an_undeclared_local_rail_name_local`,
  `::test_ngspice_ground_alias_gnd_is_node_0`, `::test_bjt_substrate_node_is_kept` **[WP0 assignment]** (parser
  pieces of the reference, I2 §4.3 "implemented by I7"; WP-C accepts the file as a whole)
- `tests/round3/test_I1_param_equivalence.py` group D (parser losses): `::test_param_with_space_after_equals`,
  `::test_resistor_model_name_is_not_its_value`, `::test_dotparam_inside_subckt_is_resolved_on_flatten`,
  `::test_subckt_instance_parameter_override_on_flatten`, `::test_subckt_instance_multiplier_on_flatten`
  **[WP0 assignment]** (WP-B accepts the file as a whole)
- harness: conformance corpus agrees with ngspice where ngspice accepts (V1-lite, with WP-V)

## WP-B — semantics & verification engine

- `tests/round3/test_I1_final_contract.py` group B except the Weave adapter: `::test_ctrl_relation_is_a_pseudo_net_and_graph_stays_bipartite`,
  `::test_ctrl_reference_must_resolve_to_a_voltage_source[*]`; group C `::test_parametric_expression_is_kept_and_its_definition_is_in_the_file`
  (with WP-G), `::test_scoped_param_flatten_keeps_expression_and_per_scope_value` (with WP-A); group D (compare)
  `::test_circuit_directives_are_carried_and_compared` (with WP-D), `::test_header_edit_is_detected`; group E
  `::test_edit_data_wrap_is_benign`, `::test_stored_data_must_match_visible_text`, `::test_benign_label_html_rewrite`
  (with WP-D); group F (with WP-D) `::test_hidden_styles_do_not_count_as_visible[*]`,
  `::test_text_moved_next_to_another_symbol_is_not_owned`; group H `::test_text_swap_between_same_kind_devices_is_rejected`,
  `::test_unnamed_drawing_never_reaches_full`
- `tests/round3/test_I1_param_equivalence.py` (all except `::test_weave_adapter_passes_true_values`, superseded;
  attribute cases read as `exact_full is False`, see superseded assertions S1)
- `tests/round3/test_I1_contract_r3.py` (all except `::test_weave_adapter_true_values_and_polarity` (WP-F) and the
  superseded S2/S3)
- `tests/round3/test_I2_final_r3b.py` group E `::test_orbit_is_reported_and_the_convention_score_is_its_minimum` (with
  WP-C), `::test_undecided_is_never_verified` (with WP-C), `::test_fast_path_and_anchored_vf2_agree_under_random_relabelings`
  (with WP-C); group F (modes) `::test_equivalence_modes_are_explicit`
- `tests/round3/test_I2_contract_r3.py::test_topo_equivalent_keeps_the_round2_semantics` **[WP0 assignment]**
  (`graph.topo_equivalent`)
- `tests/round3/test_I7_identity_and_names.py::test_I7_reversed_transformer_winding_is_not_equivalent`,
  `::test_I7_capacitor_with_initial_condition_is_oriented`
- harness: WL-pruned verdicts identical on all saved drawings; `al_test_vga` verification < 10 s

## WP-C — name-bound binding contract

- `tests/round3/test_I2_final_r3b.py` groups A (`::test_GUARD_unedited_drawing_verifies`,
  `::test_bulk_only_rail_is_drawn_by_name` (with WP-G), `::test_three_terminal_mos_without_a_drawn_bulk_rail_is_not_verified`,
  `::test_three_terminal_nmos_with_two_drawn_low_rails_is_not_verified`, `::test_generator_and_verifier_share_one_implied_bulk_rule`
  (with WP-G)), B (`::test_hidden_bulk_attribute_does_not_make_an_undrawn_rail_visible`,
  `::test_hidden_device_name_disagreeing_with_the_visible_text_is_an_error`), C
  (`::test_untyped_text_is_never_an_anchor_and_never_connects`), D (`::test_textless_supply_glyph_is_not_a_name`;
  `::test_global_directive_is_honoured_by_flatten` with WP-A)
- `tests/round3/test_I2_port_binding.py` (all 15; `exact_strict` read as `verified`, `ports_named` as `ports_bound`)
- `tests/round3/test_I2_contract_r3.py` (all except the superseded column-name test S4)
- harness: regression R-2 (production `binding.verify_file` reproduces I2's v3 prototype on all 3,693 drawings field
  by field: `sound`, `cause`, `complete`, `orbit_size`)

## WP-D — file layer: draw.io & extraction

- `tests/round3/test_I6_review2_contract.py::test_object_wrapped_cells_keep_id_and_label`,
  `::test_free_text_is_an_annotation_not_a_net_label`, `::test_edge_waypoints_inside_a_container_are_parent_relative`
- `tests/round3/test_I7_output_fidelity.py::test_I7_drawio_file_renetlists_with_models_and_values` (draw.io
  re-netlist), `::test_I7_value_changed_in_edit_data_is_caught` (Edit-Data value, with WP-E),
  `::test_I7_stale_visible_text_is_flagged` (stale text), `::test_I7_value_typed_into_the_label_is_caught` (typed value,
  with WP-E), `::test_I7_free_text_annotation_is_not_connectivity` (free text), `::test_I7_compressed_drawio_file_is_read`
  (compressed)
- `tests/round3/test_I7_identity_and_names.py::test_I7_renetlisted_drawing_reproduces_every_source_net_name`
- `tests/round3/test_I1_final_contract.py` group E (`::test_edit_data_wrap_is_benign`, `::test_benign_label_html_rewrite`)
  and D (directives box present: `::test_circuit_directives_are_carried_and_compared`); group F with WP-B
- `tests/round3/test_I1_contract_r3.py::test_object_wrapped_cells_are_read` **[WP0 assignment]** (with WP-B)
- `tests/round3/test_I6_final_contract.py::test_edge_on_container_is_rejected` **[WP0 assignment]** (reader rejects
  edges on containers, I6 §4.13 read)
- note: `test_I6_final_contract.py` imports `n2s.drawio.view_check`; WP-D re-exports `containers.view_check` (WP-H)

## WP-E — EDA I/O & re-verification

- `tests/round3/test_I7_output_fidelity.py::test_I7_spice_writer_roundtrip_preserves_models_and_parameters` (writer
  round trip); reverify ×4: `::test_I7_value_typed_into_the_label_is_caught`, `::test_I7_value_changed_in_edit_data_is_caught`,
  `::test_I7_device_added_in_the_editor_is_named_by_reverification`, `::test_I7_renamed_control_source_leaves_a_dangling_reference`;
  plus `::test_I7_explicit_label_conflict_is_a_hard_error` **[WP0 assignment]** (reverify lint); xschem MVP-native ×2:
  `::test_I7_xschem_schematic_carries_values_and_models`, `::test_I7_xschem_netlister_reproduces_the_source_attribute_exactly`
  (skip only without the xschem binary)
- `tests/round3/test_I7_identity_and_names.py::test_I7_ltspice_values_match_an_independent_symattr_scan`;
  MVP-stretch `::test_I7_parameter_only_update_keeps_geometry_and_reverifies` (ECO, ROUND3_DECISIONS amendment 8)
- `tests/round3/test_I7_input_completeness.py::test_I7_ltspice_mutual_inductance_directive_not_dropped`,
  `::test_I7_ltspice_device_values_are_kept` (with WP-I)
- FULL tier (skip-marked in the file; not required before the deadline): `test_I7_output_fidelity.py::test_I7_native_ltspice_output_roundtrips_with_values`,
  `::test_I7_incremental_update_keeps_unchanged_devices_in_place`
- to be written by WP-E: randomized `parse(write_spice(c)) ≅ c` round trip; extractor differential test (draw.io
  extraction vs xschem netlist on identical geometry, 20 circuits)

## WP-F — engine factorization & baseline adapters

- `tests/round3/test_I5_component_attribution.py::test_engine_config_maps_every_ablation_flag[*]` (15; `config.py`
  mapping implemented by WP0, green at the skeleton), `::test_router_registry_has_an_external_level` (registries are
  empty at WP0 on purpose), `::test_rail_representation_is_a_controlled_factor`,
  `::test_placement_routing_and_representation_are_composable` (with WP-K),
  `::test_crossing_counter_decomposes_rail_crossings_and_resolves_netless_wires` (with WP-K)
- `tests/round3/test_I5_final_contract.py::test_contact_audit_counts_contacts_between_different_nets`,
  `::test_from_drawing_reports_fidelity_and_threshold`
- `tests/round3/test_I1_contract_r3.py::test_weave_adapter_true_values_and_polarity`
- `tests/round3/test_I1_final_contract.py::test_weave_adapter_never_fabricates_a_controlling_source`
- `tests/round3/test_I7_output_fidelity.py::test_I7_weave_adapter_keeps_distinct_ground_nets`
- harness: libavoid gate result recorded (10-24)

## WP-G — realization & symbols

- `tests/round3/test_I2_final_r3b.py::test_bulk_only_rail_is_drawn_by_name`, `::test_generator_and_verifier_share_one_implied_bulk_rule`
- `tests/round3/test_I1_final_contract.py::test_parametric_expression_is_kept_and_its_definition_is_in_the_file`
  (expression + `.param` in the header)
- `tests/round3/test_I7_output_fidelity.py::test_I7_drawio_shows_values_models_and_sizes`
- `tests/round3/test_I6_review2_contract.py::test_boundary_ports_bind_every_crossing_net`,
  `::test_containers_are_disjoint_and_hold_only_their_members` (with WP-H)
- `tests/round3/test_I6_final_contract.py::test_emitted_containers_are_expanded_and_read_back` **[WP0 assignment]**
  (with WP-H, WP-D)
- `tests/round3/test_I4_stimuli_toggle.py::test_label_toggle_keeps_placement_and_wires_the_label_nets` (realized set,
  with WP-J)
- `tests/round3/test_I1_param_equivalence.py` group B (emitted file shows values) with WP-B
- harness: R-3 byte-identical AG renders under `profile='r2'`

## WP-H — roles, recognition & hierarchy

- `tests/round3/test_I6_review2_contract.py` roles ×4 (`::test_rolemap_is_explicit_and_survives_worker_threads`,
  `::test_stimulus_source_is_not_a_rail`, `::test_bulk_only_net_is_a_body_net_not_a_supply_domain`,
  `::test_passive_output_hub_is_not_a_rail`), odd-node composite (`::test_losing_device_of_an_odd_node_is_recorded_on_the_composite`),
  block-size control (`::test_block_size_control`), one owner (`::test_every_device_has_exactly_one_owner`), containers
  quotient (`::test_boundary_ports_bind_every_crossing_net`, with WP-G)
- `tests/round3/test_I6_hierarchy_recognition.py` (all except the superseded S10; `::test_flatten_keeps_instance_hierarchy`
  is green vacuously at the skeleton and must be strengthened, K7)
- `tests/round3/test_I6_final_contract.py` (all; group D placement tests `::test_no_fallback_and_relaxations_reported`,
  `::test_label_set_does_not_change_placement` with WP-P; group E with WP-D/WP-G; container view
  `::test_collapsed_container_is_a_view_with_ports`); see conflict K1 for `::test_flatten_keeps_path_and_instance_parameters`
- `tests/round3/test_I8_eval_noncircular.py::test_symmetry_ground_truth_is_a_consistent_matching` (recognizer
  matching)
- harness: prototype oracle 26/26; renaming invariance (AnalogGenie 2914 identical + 3 up to ties)

## WP-P — placement

- `tests/round3/test_I6_review2_contract.py::test_budget_exhaustion_keeps_hard_symmetry`,
  `::test_out_of_range_plan_targets_do_not_disable_symmetry`, `::test_symmetry_survives_column_compaction`,
  `::test_placement_cache_solves_once_per_seed_not_per_label_set`
- `tests/round3/test_I5_final_contract.py::test_unknown_status_is_not_a_symmetry_fallback` (UNKNOWN),
  `::test_ambiguous_clique_enforces_no_pair_and_records_why` (the "K4-clique" of §3.5; integrator day-1 check (a)),
  `::test_orientation_levels_are_explicit[*]` **[WP0 assignment]** (gate_side levels in `_choose_orientations`)
- `tests/round3/test_I5_component_attribution.py::test_noflip_removes_all_gate_side_selection`,
  `::test_convention_penalties_have_an_ablation_switch`, `::test_conflicting_symmetry_is_accounted_for_not_silently_dropped`,
  `::test_placer_keeps_consistent_pairs_and_drops_conflicting_ones` (integrator day-1 check (b)),
  `::test_deterministic_mode_has_no_wall_clock_cap`
- `tests/round3/test_I8_revised_acceptance.py::test_layout_does_not_depend_on_device_line_order[*]`
- `tests/round3/test_I6_hierarchy_recognition.py` group B (`::test_no_silent_whole_island_symmetry_fallback`,
  `::test_valid_pairs_keep_mirror_symmetry_and_tail_on_axis`) and C (partition) with WP-H
- harness: R-3
- note (I5 §5.3): N2S_ABL `noflip` now means gate_side=`none`; the round-2 Table-IV "noflip" arm is `noflipls`
  (gate_side=`heuristic`). `profile='r2'` reproduction of that arm uses `noflipls`.

## WP-J — agent, labels & selection

- `tests/round3/test_I3_contract_r3.py` (34 cases: groups A, B, C; the GUARDs A16/C1/C3 are also WP0 gates)
- `tests/round3/test_I4_selection_score_v2.py` (all 3)
- `tests/round3/test_I4_selection_score.py::test_wire_replacing_labels_are_charged`,
  `::test_label_exchange_rate_is_an_explicit_calibratable_parameter` **[WP0 assignment]** (v2 keeps them valid)
- `tests/round3/test_I4_stimuli_toggle.py` (both)
- toggle part of `tests/round3/test_I4_stimuli_factorial.py`: `::test_per_net_toggle_keeps_placement_and_other_labels`,
  `::test_wire_label_nets_true_is_the_full_toggle`
- `tests/round3/test_I5_final_contract.py::test_selection_score_can_exclude_the_reported_outcome`
- `tests/round3/test_I8_final_contract.py::test_llm_prompt_carries_no_circuit_title[*]`
- I8 name-gate test (`g_free`): `tests/round3/test_I8_revised_acceptance.py::test_llm_label_gate_is_name_independent`
- `tests/round3/test_I7_output_fidelity.py::test_I7_prompt_view_is_frozen_byte_identical`
- harness: R-4 (AG-test planner prompts hit the response cache 90/90)
- METHOD_V3 (`refine-logs/round3/METHOD_V3.md`, being designed): its acceptance tests are added here when frozen
  (ROUND3_DECISIONS U3 and amendment 3: LLM-guided verified search; `greedy_all_cap` and zero-LLM local search at the
  LLM's budget are primary controls). Until then new components travel as `EngineConfig.flags` / `params`.

## WP-K — evaluation, schema & runners

- `tests/round3/test_I2_final_r3b.py::test_result_schema_3_fields`
- `tests/round3/test_I1_final_contract.py` group A minus the `exact_strict` key (S5):
  `::test_exact_strict_keeps_round2_topology_meaning`, `::test_exact_full_is_na_without_attributes`,
  `::test_full_level_is_strict_bulk_only`; group L `::test_secondary_metrics_stay_topological`
- `tests/round3/test_I1_contract_r3.py::test_result_levels_are_separate_and_na_without_attributes` (levels; see S3)
- `evaluate(gt=)`: `tests/round3/test_I8_revised_acceptance.py::test_evaluate_with_ground_truth_does_not_call_generator_components`;
  `tests/round3/test_I8_eval_noncircular.py::test_port_classifier_does_not_call_internal_nets_inputs[*]` (with WP-H;
  `classify_port` excludes hier/generated nets)
- `tests/round3/test_I2_contract_r3.py::test_evaluate_reports_both_contracts_in_new_columns` is superseded (S4);
  `::test_ports_bound_counts_correct_bindings_only` and `::test_rail_like_declared_ports_are_required_rails` are WP-C
- `tests/round3/test_WP0_skeleton.py` group D (schema 3) stays green while WP-K takes `schema.py` over
- harness: schema-2 shim (`schema.normalize_row`) reproduces the round-2 paper tables; nightly R-1…R-5 green

## WP-I — benchmarks, conditions & NSX lock

- `tests/round3/test_I8_benchmark_protocol.py` (all 4)
- `tests/round3/test_I8_final_contract.py` conditions ×3 (`::test_raw_condition_strips_title_comments_and_path_and_keeps_port_directions`,
  `::test_raw_condition_is_order_free_shuffles_lines_and_renumbers_auto_names`,
  `::test_anon_condition_names_carry_no_port_identity_and_ports_stay_structured`), own-slot τ-b
  (`::test_reported_order_agreement_has_zero_expectation_under_own_slot_permutation[*]`), pin-geometry mirrors
  (`::test_mirrored_pairs_are_defined_by_pin_geometry_not_flip_flags`), terminal order
  (`::test_terminal_order_agreement_uses_pin_identity_only`), `nsx_tools` imports nothing from n2s
  (`::test_pre_freeze_nsx_tools_exist_and_import_nothing_from_n2s`)
- `tests/round3/test_I8_revised_acceptance.py::test_anonymized_condition_keeps_typed_rails_drops_description_and_identity`,
  `::test_order_agreement_metric_is_chance_corrected`
- `tests/round3/test_I1_final_contract.py::test_ltspice_k_and_function_circuits_are_flagged`
- `tests/round3/test_I1_contract_r3.py::test_k_coupling_is_part_of_the_circuit`, `::test_ltspice_benchmark_keeps_k_couplings`
  **[WP0 assignment]** (with WP-A/WP-E: K kept in the benchmark IR)
- harness: gates G0–G3

## WP-L — reader evidence (VLM battery; no human study, ROUND3_DECISIONS U2)

- `tests/round3/test_I4_task_ground_truth.py`, `test_I4_task_ground_truth_v2.py`, `test_I4_task_ground_truth_v3.py`
  (all; the "imports only the netlist IR" checks are already green on the stub)
- `tests/round3/test_I4_readback_v2.py`, `test_I4_readback_scoring.py` (all)
- `tests/round3/test_I4_reselect_report.py` (all; label-weight analysis is kept, DECISIONS §4)
- editor part of `tests/round3/test_I4_stimuli_factorial.py`: `::test_drawing_editor_changes_only_the_target_net`
- `tests/round3/test_I4_study_design_v2.py`, `test_I4_study_design_v3.py`: see S9 (human-study instrument; U2)

## WP-V — oracles & validation harness

- oracles run on fixtures; the frozen operator list `refine-logs/round3/I5_E3_operators.md` is committed before any V3
  run; GUARD Weave `verify.js` 53/54 = `tests/round3/test_I7_identity_and_names.py::test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader`
  and `tests/round3/test_I1_final_contract.py::test_GUARD_ltspice_reference_ir_matches_weave_reader` (already WP0 gates)
- `tests/round3/test_I1_contract_r3.py::test_GUARD_drawio_resave_still_verifies` runs (not skips) once the draw.io
  desktop oracle is wired on the hub

## WP-M — paper, results, docs

- claims audit table complete; no sentence from the §1.3 forbidden list; page limit; anonymity (no pytest nodes)

---------------------------------------------------------------------------------------------------------------------

## Superseded assertions (ROUND3_PLAN §3.5, plus ROUND3_DECISIONS)

| Id | Node / line | Superseded by | Owner action |
|---|---|---|---|
| S1 | `test_I1_param_equivalence.py:189`, `:202` (`evaluate(...)["exact_strict"]`) and `test_I1_contract_r3.py:149` | `exact_strict` keeps round-2 topology meaning (D-9) | read as `evaluate(...)["exact_full"] is False` (WP-B) |
| S2 | `test_I1_param_equivalence.py::test_weave_adapter_passes_true_values` | I1 §6.1 / plan §2.5 #12 (true netlist for fidelity, polarity-safe for readability) | retire; `test_I1_contract_r3.py::test_weave_adapter_true_values_and_polarity` replaces it (WP-F) |
| S3 | `test_I1_contract_r3.py::test_result_levels_are_separate_and_na_without_attributes` | rev-1 key names (plan §3.5) | WP-K reads it against §2.4. Note: every key it requires (`exact_topo`, `exact_bound`, `exact_attr`, `verify_level`, `attr_total`, `attr_preserved`) exists in the schema-3 registry (`schema.FIELDS`), so WP-K may keep it as-is |
| S4 | `test_I2_contract_r3.py::test_evaluate_reports_both_contracts_in_new_columns` (column names `exact_topo_strict`, `verified_sound`, `verified_complete`) | `test_I2_final_r3b.py::test_result_schema_3_fields` (r3b F) | retire (WP-C/WP-K) |
| S5 | the `exact_strict` key in `test_I1_final_contract.py::test_exact_full_is_na_without_attributes` and `::test_exact_strict_keeps_round2_topology_meaning` | D-9: schema 3 does not emit `exact_strict` | read as `exact_topo` (WP-K) |
| S6 | `test_I3_label_controls.py`, `test_I3_saved_runs.py`, `test_I3_final_contract.py` (whole files) | `test_I3_contract_r3.py` | retired: delete or skip-mark in the WP-J implementation change. Their C1 GUARD copy (`test_I3_final_contract.py::test_C1_GUARD_planner_prompt_still_hits_the_saved_response_cache`) duplicates the contract_r3 C1 GUARD |
| S7 | `test_I4_selection_score.py::test_single_name_tags_are_not_charged_as_wire_replacing_labels` | `test_I4_selection_score_v2.py` (decision (a): default stays the published score) | retire (WP-J) |
| S8 | the "all five task types" (`::test_study_contains_comprehension_tasks_with_ground_truth`) and "paired with rules_bon" (`::test_study_items_pair_conditions_that_isolate_the_label_decision`) assertions of `test_I4_human_study_instrument.py` | `test_I4_study_design_v2.py` | retire those two; `::test_analysis_reports_accuracy_and_response_time` see S9 |
| S9 | `test_I4_human_study_instrument.py` (rest), `test_I4_study_design_v2.py`, `test_I4_study_design_v3.py` | **ROUND3_DECISIONS U2**: the human comprehension study is not run and WP-N is removed | **[conflict]** plan §3.5 still lists study_design v2/v3 under WP-L. WP0 reading of U2: these files test the human-study key (`human_study/comprehension_key.json`, participants, timing) and are retired; any assertion that carries over to the VLM task battery (ground-truth sources, positive control, small-n "never equivalent") is re-written by WP-L in a new `test_I4_vlm_battery.py`. Lead to confirm |
| S10 | `test_I6_hierarchy_recognition.py::test_grouped_drawio_reads_back_identically[True]` | I6 container emission (expanded containers, hports) | retire the `True` case (WP-H/WP-D) |
| S11 | `test_I8_eval_noncircular.py::test_convention_score_does_not_rank_rules_above_the_human_reference` | I8 §4.8 (`convention_score_internal`, appendix only) | retire (WP-K) |

## Conflicts found while building the skeleton (need the lead)

| Id | Where | Conflict | WP0 skeleton choice |
|---|---|---|---|
| K1 | `test_I6_final_contract.py::test_flatten_keeps_path_and_instance_parameters` vs ROUND3_PLAN §2.2 / I7 §4.1 | the test expects `Device.path == ("X1",)` (instance path WITHOUT the device) and `c.hierarchy["X1"]["cell"]` (string key, dict value); §2.2 defines `path` as the device identity (`('xI0', 'MN0')`, `name == '/'.join(path)`) and `hierarchy: dict[tuple, HInst]` | IR follows §2.2 (`Device.path = ()` default, `Circuit.hierarchy = {}` of `HInst`). WP-A/WP-H: adapt the test to `d.path[:-1] == ("X1",)` and `hier[("X1",)].cell == "ota"`, or change §2.2 |
| K2 | I6 §4.2 `roles.RailDecl(ground, supply, source)` vs §2.2 `netlist.RailDecl(net, kind, source, domain)` | two classes with one name | `roles.DeclaredRails` for I6's S1 record; `netlist.RailDecl` per §2.2 |
| K3 | `Device.model` / `Device.params` types | §2.2 `model: Canon | None`, `params: dict[str, Canon]`; round 2 stores raw strings and every round-2 consumer (and the frozen prompt view) reads them | kept as round-2 `str` / `dict[str, str]`; `params_raw` added; switching the types is WP-A/WP-B's migration (behind `profile`) |
| K4 | `quotient_check` / `view_check` location | I6 §4.15 puts them in `drawio.py`; plan §3.3 in `containers.py` (WP-H); the test imports `n2s.drawio.view_check` | stubs in `containers.py`; WP-D re-exports from `drawio.py` |
| K5 | result key `schema` vs I1 §3.2 `schema_version` | plan §2.4 (`schema`) wins | `schema.SCHEMA_VERSION = 3` under key `schema` |
| K6 | `Repr.label_fallback` default | I5 §5.3 writes `False` (factorial cells); round 2 draws the all-label ladder rungs | default `True` (= round 2); the factorial runner sets `False` explicitly |
| K7 | `test_I6_hierarchy_recognition.py::test_flatten_keeps_instance_hierarchy` | it asserts only `getattr(c, "hierarchy", None) is not None`; the skeleton field `Circuit.hierarchy = {}` makes it pass **vacuously** (green at WP0 although nothing is filled) | not counted as done for WP-A/WP-H: the owner strengthens it (non-empty `hierarchy` keyed by path, `Device.path` set on every flattened device) in the change that implements flatten |
| K8 | `test_I4_stimuli_toggle.py::test_regenerating_a_logged_candidate_is_deterministic` (I4 determinism GUARD) | load-sensitive on the round-2 engine: CP-SAT solves that exceed the 120 s wall-clock safety cap (`place.py` deterministic mode) return whatever was found at the cap. Measured at WP0: in the full-suite run at load ≈ 120-140 on 40 cores the GUARD failed on the **untouched** round-2 tree (crossings 12 vs logged 11) and passed on the WP0 tree; re-run alone at load ≈ 25-45 it passed on both trees, with and without the cap lifted (4/4) | gates that compare placements run at low load or with the harness plugin that lifts the cap identically in both trees (`pytest -p wp0_nocap_plugin`, `r3/wp0/wp0_nocap_plugin.py`); WP-P removes the wall cap in `profile='r3'` (I5 §5.4.4, `EngineConfig.wall_cap_factor=None`) |

## Integrator checks on day 1 (ROUND3_PLAN §3.5)

(a) `test_I5_final_contract.py::test_ambiguous_clique_enforces_no_pair_and_records_why` (FOUR_TAIL, 4 equal branches on
one tail) must agree with I6's bank rule (expected: bank, no pair enforced, reason `bank:tail`);
(b) `test_I5_component_attribution.py::test_placer_keeps_consistent_pairs_and_drops_conflicting_ones` vs I6's joint
selection (I6 semantics win; adjust the I5 assertion if it encodes the greedy subset);
(c) I3 `g_name` default vs I8 `g_free` (I3 tests pass both gates explicitly; the default flips at the freeze:
`config.profile('r3').label_gate == 'g_free'`).
