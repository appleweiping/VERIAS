# VER-G -> WP-A (owner of `src/n2s/netlist.py`, `src/n2s/spice/{lexer,grammar,params,ledger}.py`)

The graph engine (`src/n2s/graph.py`, branch `r3/VERG`) reads the round-3 IR fields below. The WP-B acceptance tests
that still fail on the engine side only because the round-2 parser does not fill them are listed per item.

1. **`Device.dialect` per statement.** Values are read by `semantics` in `Device.dialect` (None = SPICE). Until you
   set it, graph.py infers `'spectre'` ONLY for round-2-parsed devices (dialect None) whose model token is a Spectre
   primitive master (`resistor capacitor inductor vsource isource vcvs vccs cccs ccvs`; only Spectre instance syntax
   produces those in the round-2 parser): `graph.value_dialect`. This keeps the GUARD
   `test_I1_contract_r3.py::test_GUARD_spectre_1M_equals_spice_1meg` green now that equivalence compares values. Once
   `Device.dialect` is set by the front end the inference is never used (an explicit dialect always wins).
2. **K couplings** as devices: `Device(kind='coupling', letter='K', pins={}, refs={'l': [DevRef, DevRef, ...], 'k':
   Canon})`. graph.py turns them into `kref:<L>` pseudo-nets and keeps the coupled inductors' p/n order (dot
   convention). Needed by `test_I7_identity_and_names.py::test_I7_reversed_transformer_winding_is_not_equivalent` and
   `test_I1_contract_r3.py::test_k_coupling_is_part_of_the_circuit` (both pass with hand-built K devices in
   `tests/round3/test_VERG_engine.py::test_k_coupling_orientation_and_coefficient`).
3. **Typed references.** F/H/W `refs={'ctrl': DevRef}` (round-2 `params['ctrl']` is still read); B/E/G VALUE
   `refs={'v_nodes': [...], 'i_branches': [...]}`; parse-time check with `semantics.ref_problems(c)` raising
   `ValueError` (`test_I1_final_contract.py::test_ctrl_reference_must_resolve_to_a_voltage_source[*]`).
4. **Interface.** graph's default anchors for two netlists (`graph.interface_names`) take `Interface.ports` first,
   then the round-2 `Circuit.ports` of a `.subckt` top, else ports inferred by `recognize.classify_port`; rails from
   `Interface.rails`, node 0, `Circuit.globals`, the name classes and `Interface.aliases`. Please fill
   `Interface.ports` / `rails` / `aliases` and `Circuit.net_origin` ('hier' / 'generated' nets are never inferred
   ports) so the anchors follow the declared interface.
5. Cards: `Circuit.params`, `.models`, `.directives`, `.subckts` (SubcktDef) are compared through
   `semantics.ctx_items` / `expr_items` when both circuits carry them.
