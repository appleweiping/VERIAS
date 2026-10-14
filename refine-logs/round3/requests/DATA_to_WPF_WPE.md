# Request DATA (WP-I) -> WP-F (`src/n2s/baselines/weave.py`) and WP-E (`src/n2s/eda/ltspice.py: read_asc`)

## Finding: the Weave `.asc` reader mirrors mirrored symbols twice

`baselines.weave.asc_to_schematic` computes a mirrored symbol's pins with `_rot(p, code)` (mirror included) **and** sets
`Inst(flipH=code.startswith("M"))`, so `Inst.pin_xy` (Symbol.pin flips px -> w - px) mirrors a second time; the
renderer does the same with the already-mirrored artwork. Consequences on the pinned Circuits-LTSpice snapshot
(pw-server, `r3/wp/DATA/scratch/t_ltm.py`):
- every one of the 14 drawings rejected by `datasets.circuits_ltspice` for "unattached pins" contains a mirrored symbol,
  and **none** of the 54 included drawings contains one: the round-2 LTspice benchmark silently excludes every human
  drawing that uses a mirrored symbol (a selection effect on the human-reference set, and designer-mirrored pairs are
  absent from it by construction);
- `datasets.fix_asc_mirror` (clear `flipH` on device instances whose pins are already mirrored) recovers 13 of the 14
  (`Common-emitter-BJT` keeps 4 unattached pins for another reason); test
  `tests/round3/test_DATA_designer_gold.py::test_round2_weave_reader_double_mirrors_pins_and_fix_asc_mirror_restores_them`.

## Requests

- **WP-E `read_asc`**: store each instance's pins once in drawn coordinates (no `flipH` on top of pre-mirrored pins), so
  the r3 LTspice set includes the mirrored drawings. `datasets.circuits_ltspice` switches to `read_asc` under
  `N2S_PROFILE=r3` as soon as it stops raising `NotImplementedError` (until then the r3 default is `weave_fixed`).
- **WP-F `weave.py`**: Weave's own outputs pass through the same reader (`postprocess`); if Weave emits mirrored symbols
  their pins are wrong in our IR too (connectivity of Weave drawings, `fair_render`). Under `profile='r3'` the reader
  should not set `flipH` for pre-mirrored pins (profile r2 unchanged; byte identity of the round-2 tables).
