# Benchmark source data

`data/raw/` contains the source files from which all benchmarks are drawn. Benchmark membership is deterministic: it is
fixed by `src/n2s/datasets.py` and `scripts/run_bench.py:load_set`. The exact netlist of every benchmark circuit, as
seen by all methods, is exported to `examples/all_outputs_round2/netlists/`. Sources, versions and licenses are given
in `THIRD_PARTY.md`.

| Path | Content | Benchmarks |
|---|---|---|
| `raw/analoggenie.jsonl` | 2,950 AnalogGenie circuits as chat records: a textual description (user turn) and the SPICE netlist (assistant turn). This is the file distributed in the Masala-CHAI repository (commit `fc61c04`), byte-identical | AG-dev (`ag_main`), AG-test (`ag_test`), anonymized (`anon`, `anon_test`), ablation subset (`ag_abl`) |
| `raw/align_examples/` | 39 SPICE netlists from `examples/` of ALIGN-public (commit `8d3cc2e`) | ALIGN (`align_main`: 33 designs with ≤ 500 devices; the 978-device stress case is `align_xxl`) ; round 8: benchmark B3, `r8_align/manifest.json` (split `align`, reference-free; 39 designs as shipped + 11 flattened views; `scripts/r8/import_align.py`) |
| `raw/circuits_ltspice/` | Snapshot of the Circuits-LTSpice repository (commit `e370cfe`), with 131 LTspice `.asc` drawings. Netlists are extracted from the drawings, which serve as human references | Circuits-LTSpice (`ltspice`: 52 distinct circuits using only basic symbols) |

## Selection rules

| Benchmark | Rule |
|---|---|
| AG-dev | Circuits without sub-circuit instances, stratified by device count with seed 0: 30 each with ≤ 10 (S), 11–25 (M) and 26–45 (L) devices, plus all 17 with 46–72 devices (XL); 107 circuits |
| AG-test | Remaining circuits, stratified with seed 1, 30 per tier S–L; disjoint from AG-dev; 90 circuits |
| Anonymized | First 15 circuits per tier S–L of AG-dev and of AG-test. Every net is renamed `n1, n2, …` (ground `0`), device lines are shuffled, and the textual descriptions are kept |
| ALIGN core | Designs with ≥ 6 devices, one per graph-isomorphism class; 21 designs, listed in `examples/all_outputs_round2/align_core.json` |
