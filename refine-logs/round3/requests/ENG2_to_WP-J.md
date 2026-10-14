# ENG2 (WP-F config, WP-G realize) -> WP-J (owner of `src/n2s/labels.py`, `src/n2s/agent.py`, `src/n2s/search.py`)

1. **Label gate from the single source (WP0 verifier note).** `labels.current_gate()` reads `N2S_LABEL_GATE` directly
   and ignores the profile (under `N2S_PROFILE=r3` it returns `g_name` while `config.profile('r3').label_gate` is
   `g_free`). Please make it
   ```python
   def current_gate() -> str:
       from .config import EngineConfig
       return EngineConfig.current_label_gate()      # N2S_LABEL_GATE if set, else the active profile's gate
   ```
   (`tests/round3/test_ENG2_config.py::test_label_gate_follows_the_profile_and_the_override` pins the config side;
   the I3 tests that set `N2S_LABEL_GATE` keep working.)
2. **Pass the configuration through.** `agent._realize_intent` / `realize_intent` / the method code should hand `cfg`
   (and, for factorial cells, `router=` / `representation=`) to `realize(...)`; with `cfg=None` realize uses
   `EngineConfig.active()` (env), which is what round-2 callers get today.
3. **METHOD_V3 fields now in `EngineConfig`** (one N2S_ABL token per §3 row, `config.M3_FLAGS`): `place_mode`
   (`m3_flat`), `align_rows` (`m3_localrows`), `arr_slots` (`onearr8`), `zs_slot` (`nozsslot`), `moves`
   (`moves_reassign`), `label_stage` (`labels_reassign`), `tie_break` (`notie`, `tie_prelabel`), `decorate`
   (`nodecorate`, `satonly`), `score` (`score=published`; r3 = `xl`), `llm_dir` / `llm_pairs` / `llm_tie`
   (`llm_dir=zsrc`, `llm_pairs=off`, `llm_tie=zsrc`), `gate='rung0'` (M14: rung 0 only under the round-2 gate),
   `direction_norm` (M16, `nodir`), `bulk_rule='bulk4'` (M6). Please read them from `cfg`.
4. **Direction normalization (M16).** `realize.normalize(sch, direction)` (direction = anything with `.seeds` /
   `.sinks`, e.g. `hierarchy.Direction`) mirrors the routed drawing iff the seeds' mean x exceeds the sinks'; X, B and
   connectivity are unchanged, text is not mirrored; it sets `sch.meta['dir_mirrored']`. Call it after selection when
   `cfg.direction_norm`, then re-verify the emitted file (METHOD_V3 §2.6).
5. **`realize_intent(wire_label_nets=...)`** (`test_I4_stimuli_toggle.py::test_label_toggle_keeps_placement_and_wires_the_label_nets`)
   is agent-side; realize already takes any `label_nets` set.
6. `_optimize_flips` runs only for `cfg.gate_side == 'heuristic+local'` (absent in the r3 profile, METHOD_V3 §3.3);
   `test_M3_drawing.py::test_gate_side_local_search_absent_in_r3` can spy on `realize._optimize_flips`
   (`tests/round3/test_ENG2_engine.py::test_gate_side_local_search_absent_in_r3` does).
