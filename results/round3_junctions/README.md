# Connected branch dots and key node names

The user requested visible connection dots and original names for key nodes. The shared
`n2s.junctions` implementation and `scripts/annotate_schematic.py` produce a **post-selection
presentation copy**, with an explicit input/output path. They do not change the frozen
experiment, candidate selection, placement or wire geometry.

The audit considers actual wire ends, symbol pins, hierarchy ports and existing dots.
Three or more incident arms require a visible dot. A bare interior/interior crossing is
not a connection, even when two wires carry the same hidden route name. A real symbol pin
at such a crossing does connect in extraction and is therefore included. Conflicting
route identities are reported and never automatically repaired by adding a dot.

Key names are source nodes with at least three device-pin incidences, an actual branching
point and no existing visible port/rail/net name. A name is placed once per net at an
existing branch; all four text quadrants are checked against symbols, text and wires.
If no space exists, the omitted name and reason are reported. Names never replace wires.
The CLI rejects an unverified input, re-reads the written output for complete verification,
and fails if a previously fully visible drawing becomes not fully visible.

The fixed primary twelve DeepSeek drawings all pass the repaired semantic verifier after
this display operation. Wires, X and Lw are unchanged in all twelve. Four retain a full
visibility pass; the remaining drawings keep their existing visibility limitations.
The original 98-file audit finds no missing legitimate junction dots; eleven conflicting
contacts occur in three already-failed one-shot rule-default drawings. They are retained
as errors, not labeled as eleven successfully repaired connections.

`summary.json`, `original_audit.json`, per-circuit `.json`, actual `.drawio` and `.svg`
files contain the evidence. PNG previews cover the small OTA, telescopic OTA and comparator.
Four regressions cover a bare crossing, a real T, conflicting identities, and a crossing
joined by an actual label pin. `junction_tests.log` records the executed tests.

```bash
PYTHONPATH=src:. python -m pytest -q tests/round3/test_junction_presentation.py
PYTHONPATH=src:. python scripts/annotate_schematic.py \
  results/round3_align_deepseek/inputs/five_transistor_ota.sp \
  results/round3_align_deepseek/artifacts/al_five_transistor_ota__anchor_v3__s0.drawio \
  /tmp/ota_named.drawio --keep-route
```

The twelve-case batch can be reproduced with `run.py EXPERIMENT_DIRECTORY NEW_OUTPUT_DIRECTORY`.
These files use the post-OPTION-fix reader; the original failed filter certificate is not
retroactively changed in the frozen experiment. Label placement is a bounded display rule,
not a human-readability study or a general crowded-label optimizer.

After the user pointed out the 5T common-source bus's 10 px step, the default production
display operation also gained conservative bus cleanup before annotation. `--keep-route`
reproduces this directory's annotation-only scope. The cleanup has separate actual-file
evidence; its geometric changes must not be described as unchanged wires or silently
substituted into these original measurements.
