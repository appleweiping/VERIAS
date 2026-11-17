# Round-7 benchmark (frozen split, 2026-11-17)

6,295 netlist → official drawing pairs. Built by `scripts/r7/build_benchmark.py` (deterministic). The manifest is
`manifest.json`; the test lock is `TEST_LOCK.json`; the pre-registered model-in-the-loop subset is
`TEST_SUBSETS.json`; the circuits seen in rounds 2–6 are listed in `seen_hashes.json`.

| Source | Reference | Pairs | License |
|---|---|---|---|
| analog-canvas Gallery redraws of AnalogGenie / CircuitThink / AMS-Net / AnalogRetriever / Image2Net figures | exact geometry, transcribed "number for number" from the official figure | 6,020 | MIT / Apache-2.0 / GPL-3.0 / MIT / Apache-2.0 (data kept out of git) |
| Circuits-LTSpice | exact geometry, human-drawn (round-2 human set, seen → dev/val only) | 62 | no license file |
| round-6 annotated pairs (ALIGN 39, AnalogGenie, AMSbench, Image2Net) | approximate: an agent transcription of the official figure (seen → dev/val only) | 213 | BSD-3 / MIT / – / Apache-2.0 |

## Generation input and reference

- **Input (`input.sp`).** The original netlist, keeping models, parameters, sub-circuit definitions and hierarchy.
  Layout hints are removed from the top cell only: device cards are shuffled with a per-pair seed, and auto-generated
  net names are renamed. Device names (M1, Q2, …) and named nets (Vin, VB1, …) stay, as in a designer's deck.
- **Reference (`reference.json`).** The official drawing in our drawing IR, renamed to the input's names. Only the
  evaluation reads it.

## Split (frozen)

- **Unit:** the family.
  - A circuit with at least 4 active devices is grouped by its skeleton topology hash (active devices only).
    Variants that differ only in passives or bias sources therefore never straddle splits.
  - Smaller circuits are grouped by their exact topology hash.
- **Assignment.** `split = f(sha256("n2s-r7-split-v1|" + family))` in proportions 40/20/40 dev/val/test.
  - It is stable: adding data never moves an existing family.
  - Families containing any circuit seen in rounds 2–6 are restricted to dev/val.
- **Leakage audit:** 0 families and 0 exact topologies in more than one split; 0 seen circuits in test.
- **Use of the splits:**
  - dev: development (learned prior, house-rule statistics, prompt work);
  - val: checks;
  - test: read once, at the frozen tag (`scripts/r7/run7.py` refuses `--split test` without `--i-am-frozen`).

## Counts

| | dev | val | test |
|---|---|---|---|
| pairs | 2,681 | 1,418 | 2,196 |
| complex (> 25 devices) | 233 | 126 | 186 |
| medium (11–25) | 664 | 343 | 550 |
| simple (3–10) | 1,784 | 949 | 1,460 |
| hierarchical | 573 | 273 | 488 |

The model-in-the-loop test subset holds 573 pairs: 25% of each (source × complexity) stratum, ordered by
sha256(id), at least 8 pairs per stratum, and every circuit type topped up to 10 pairs.
