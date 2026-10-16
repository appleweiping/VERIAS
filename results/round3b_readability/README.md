# R3b readability development evidence

These are fixed DEV4 diagnostics, not the final paired experiment. The final twelve-case, two-seed comparison lives in `../round3b_final` and must be read independently of these rows.

The saved-file failures led to four bounded changes in the common R3 engine:

1. draw.io label offsets and router text boxes use the same geometry, including vertical passives.
2. Facing parameter labels reserve additional row/column spacing before routing; the affine expansion preserves rows, ordering and symmetry axes.
3. Local rail glyphs keep the original text clearance. Key-node labels use their actual font geometry and avoid real branch dots.
4. A final text-only move of at most 12 px repairs a failed multiline device label only if the global defect count improves and no other text line acquires a new failure reason. Wire, pin and junction geometry remain unchanged by this step.

The G1–G6 acceptance thresholds are unchanged. `visible_full` still fails on conservative margin warnings. Separate `visual_severe` and `visual_warnings` fields distinguish overlap/blocked text from a positive but insufficient G4 margin. The frozen selection policy bounds J, labels, bends, length and area before prioritizing severe defects; its exact limits are in `src/n2s/selection_quality.py` and the final preregistration.

`out/` is the first N=8 unique-candidate control run: all four files preserve the circuit, but ring_oscillator has four conservative margin warnings. `refine_out/` reruns those same four diagnostics with the bounded text repair: all four pass electrical and full visual checks. Their selected geometric metrics are unchanged:

| Case | X | Lw | J | Bends | Wire length | Area |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| five_transistor_ota | 0 | 0 | 0 | 4 | 1240 | 286200 |
| linear_equalizer | 1 | 0 | 1 | 36 | 5210 | 830000 |
| ring_oscillator | 2 | 0 | 2 | 33 | 5550 | 312000 |
| telescopic_ota_with_bias | 3 | 0 | 3 | 33 | 15960 | 3496800 |

The final extra guard against transferring an overlap to another label was added after this diagnostic. Its actual-file counterexample and regression are in `../round3b_text_refinement`; all formal rows are regenerated under that guarded implementation. No diagnostic row is substituted into the formal table.

`margin_out/` and `margin.log` retain a rejected experiment that expanded every routing text obstacle uniformly. It blocked legitimate transistor pin exits; the two long-running unfinished jobs were stopped. That implementation was reverted. The corresponding failed VCO trial is retained under `../round3b_hierarchy/vco_dot_clearance`.

`reader_tasks/` contains nine source-checked signal-tracing, feedback and structure questions with an answer key. These are preparation for mentor evaluation, not participant observations. Final task packets are generated against the final saved diagrams with `scripts/prepare_reader_tasks.py`. Neither geometric visibility nor these questions establish faster or more accurate human circuit understanding.

`reader_tasks_final/` is the delivered packet generated from the actual frozen
`formal_v4` strong-control seed-0 files for 5T OTA, ring oscillator and linear
equalizer. All nine sets of terminal facts were checked against the fixed source
netlists. The answer key records both input and drawing SHA-256 hashes. This
packet replaces neither the original development evidence nor a human study.
