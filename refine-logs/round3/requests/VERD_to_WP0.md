# VER-D (WP-D) -> WP0 / integrator / lead (owner of `tests/round3/ACCEPTANCE.md`)

## Status of the WP-D row (branch `r3/VERD`)

Measured on the server (sandbox `r3/wp/VERD`), environment R-5:

| WP-D node | profile r2 (default) | profile r3, joint tree (r3/VERD + r3/ENG1 + r3/ENG2, throwaway WP-C shims) |
|---|---|---|
| `test_I6_review2_contract.py::test_object_wrapped_cells_keep_id_and_label` | pass | pass |
| `::test_free_text_is_an_annotation_not_a_net_label` | pass | pass |
| `::test_edge_waypoints_inside_a_container_are_parent_relative` | pass | fails in the test's own lookup (K9 below) |
| `test_I7_output_fidelity.py::test_I7_drawio_file_renetlists_with_models_and_values` | fails: the r2 writer stores no values (by design) | pass |
| `::test_I7_value_changed_in_edit_data_is_caught`, `::test_I7_stale_visible_text_is_flagged`, `::test_I7_value_typed_into_the_label_is_caught` | fail (r2 writer) | wait on WP-E `reverify` |
| `::test_I7_free_text_annotation_is_not_connectivity`, `::test_I7_compressed_drawio_file_is_read` | pass | pass |
| `test_I7_identity_and_names.py::test_I7_renetlisted_drawing_reproduces_every_source_net_name` | fails: round-2 extractor naming (kept for r2 bit-identity) | pass |
| `test_I1_final_contract.py::test_edit_data_wrap_is_benign`, `::test_benign_label_html_rewrite`, F group | fail | wait on WP-K `evaluate` (exact_full / visible_full) with WP-B `verify` and display |
| `::test_circuit_directives_are_carried_and_compared` | fails | waits on WP-A (cards in the IR: `c.params/models/sim_context/directives`), then WP-G writes the box and WP-K reports `ctx_*`/`tb_*`; the box itself is written and re-read by WP-D |
| `test_I1_contract_r3.py::test_object_wrapped_cells_are_read` | pass | pass |
| `test_I6_final_contract.py::test_edge_on_container_is_rejected` | pass | pass |

The profile split is inherent: the I7 rows need the object writer (profile r3), while profile r2 must keep the round-2
bytes. I read the WP-D row as "green under profile r3 once WP-E/WP-K/WP-A land" and "green under profile r2 where the
test does not need the object model".

## K9 (new conflict) — tests that edit draw.io XML by `mxCell@id`

`test_I6_review2_contract.py::test_edge_waypoints_inside_a_container_are_parent_relative` (WP-D row) and
`test_I6_hierarchy_recognition.py::_group` (`test_grouped_drawio_reads_back_identically`, WP-H) build
`{x.get("id"): x for x in rt.iter("mxCell")}` and edit geometry through it. Under the object writer (profile r3; I7
§4.5, I1 §4.8 — ids and data on the `<object>` wrapper, the inner mxCell has no id, exactly as draw.io stores it) the
lookup finds no device cell (StopIteration / AttributeError) before the reader is exercised. Wires and junction dots
stay bare `mxCell id="w<k>"` / `dot<k>` in the object writer (needed by WP-C's fixtures, see below), so only vertex
lookups break.

Proposed resolution (owner of the tests to apply): these tests check format-independent reader behaviour
(parent-relative geometry), so write with `to_drawio(sch, writer="r2")`, or look cells up through
`drawio.cell_index(root)` (returns `(holder, mxCell)` for both encodings). Same remark for any other test helper that
keys cells by `mxCell@id` (`test_I2_contract_r3.py::with_hidden_wire_nets` keeps working: wires are still bare cells
with `n2snet=` in the style).
