# ALIGN-public designer constraints (MP gold)

Mirror of every example constraint file (`*.const.json`, and its numbered variants `*.const.<k>.json`) of
[ALIGN-public](https://github.com/ALIGN-analoglayout/ALIGN-public) at the pinned commit
`8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18` (2026-09-15), the same commit as the ALIGN benchmark netlists in
`data/raw/align_examples/` (`THIRD_PARTY.md`). Licence: BSD-3-Clause (`LICENSE`, copied from the same commit).

Purpose: gold for the mirrored-pair outcome MP (METHOD_V3 §4.1, §4.2 MP panel; ROUND3_DECISIONS §2 "designer
agreement ... against designer drawings and ALIGN constraints"). The files are designer-written layout constraints;
they are never read by the method (METHOD_V3 §4.3: outcomes the method never sees).

## Reproduce

```
python extract_align_gold.py --repo E:\DAC_ANCHOR\refs\ALIGN-public
```

Every byte is read from the git object store at the pinned commit (`git cat-file blob`), so a sparse or edited
checkout cannot change the output; re-running reproduces every file byte for byte. `MANIFEST.json` lists every file
with its sha256, git blob id, constraint kinds and the symmetry pairs derived by the loader rule below.

Selection: `examples/**/<cell>.const*.json` (38 files) and `align/pdk/*/examples/**/<cell>.const*.json` (4 files of
2 PDK example cells, with their `.sp` netlists copied next to them because they are not part of
`data/raw/align_examples/`).

## Counts (commit 8d3cc2e)

| | files | circuits |
|---|---|---|
| constraint files | 42 | 40 loader keys (38 example files, 2 PDK example cells; `comparator` has 2 numbered variants) |
| `PowerPorts` / `GroundPorts` only (no placement intent) | 18 | |
| declare symmetry (`SymmetricBlocks` / `SymmetricNets`) | 4 | 3: `high_speed_comparator` (benchmark), `comparator` and `niwc_opamp` (finfet PDK examples) |
| symmetry pairs (device level) | 26 over 4 files | 19 distinct: high_speed_comparator 7, comparator 7 (identical in `.const.1`/`.const.2`), niwc_opamp 5 |
| `GroupBlocks` without symmetry | 2 | `vga_stage` (xdp = M00/M01), `VCO_type2_65` (xtop/xbot) |

Consequence for the MP panel: of the 33 ALIGN benchmark designs only `high_speed_comparator` carries ALIGN gold pairs
(7). The `GroupBlocks`-only groups are recorded (`groups`) but are not symmetry gold.

## Loader rule (`n2s.datasets.align_const_pairs`, `align_gold`, `align_gold_pairs`)

- `SymmetricBlocks` entry `[a, b]` of two devices -> pair (a, b).
- `[g1, g2]` of two `GroupBlocks` groups of equal size -> their members paired by position (e.g. `xinv_n = [mp11,
  mn13]`, `xinv_p = [mp12, mn14]` -> (mp11, mp12), (mn13, mn14)).
- `[g]` of one 2-member group -> its two members are a mirrored pair (the group is self-symmetric).
- `[d]` of one device (or a larger group) -> on the axis (`self_symmetric`), no pair.
- `SymmetricNets` `pins1[i]` / `pins2[i]` -> pair of their devices (self pairs ignored); this confirms the
  `SymmetricBlocks` pairs on `high_speed_comparator`.
- `align_gold_pairs(item)` maps pair members to the IR device names of an ALIGN benchmark item (case-insensitive).
