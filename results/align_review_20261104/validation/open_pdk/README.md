# Actual saved-file SKY130 witness — 2026-11-04

This package accompanies the Claude/GPT integration continuation based on GPT
`09d4ca21` and Claude `65009295`. The exact working source, tool and symbol
fingerprints used by this fresh replay are in `evidence/EXECUTION_RECEIPT.json`.
It is a separate **synthetic open-PDK** inverter witness. It does not change
original ALIGN PDK status, strict source-admission counts or official-image
correspondence, and does not establish foundry signoff or PVT robustness.

See [reproduction instructions](../../docs/open-pdk-review.md). The runner's
repository-relative default model entry is included under `models/sky130/`:
seven unchanged upstream runtime files, an include-only scoped entry, an exact
32-line upstream fragment, and the upstream Apache-2.0 license. The default
closure's ten files are checked against its provenance manifest before use.
No network download of foundry models is required to replay this witness.
The existing cloud installer supplies the separately pinned xschem symbols and
EDA executables; this package contains no executable binaries or full PDK.

`RUN_INDEX.json` supplies portable package-relative entry points. `SHA256SUMS.json`
lists the delivered files. Original source/saved/native/ngspice evidence is copied
unchanged into `evidence/`, including every failed control and raw plot. Captured
absolute runtime strings remain in those original files as execution provenance.
The reproduction command creates correct runtime include paths after relocation;
the portable index does not silently rewrite executed decks or original reports.

The main drawing is `evidence/inverter.drawio` with SVG/PNG previews. Validation
reads those exact saved bytes, exports a real native bundle, and independently
runs xschem in LVS and simulation modes. The raw simulation output is preserved
separately from the two-line boundary activation needed to instantiate its actual
top under the common bench. Every actual raw vector, including PDK internals,
is compared with the existing numerical tolerances. `response.png` plots those
preserved observations; `plot_response.py` regenerates the plot without simulation
or numerical resampling.

The run includes separate nf=2/m=3 and asymmetric terminal-attribute positives.
Mutation evidence covers width, nf, model identity/removal, an actual gate tied
to existing vdd, displaced geometry, a deleted real conductor, removed model
include, and deleted/changed drain area. The main width mutation also runs actual
ngspice and must disagree numerically without simulator errors. Missing models
and includes fail without fallback models.

Model origin: `google/skywater-pdk-libs-sky130_fd_pr`, commit
`f62031a1be9aefe902d6d54cddd6f59b57627436`, nominal 1.8 V NFET/PFET TT, native
BSIM4 level 54, 27 C. Source X-call wrapper pin order is D/G/S/B. Upstream
`.option scale=1u` makes the unsuffixed W=1/2 and L=0.15 dimensions micrometres.
The main bench uses 1.8 V supply, DC 0.9 V / AC 1 V pulse input, 10 fF external
load and the existing complete OP/AC/transient analysis contract.

Earlier external attempts remain at their original paths. In particular the
previous `open-pdk-review-04` plus its bounded presentation/gate supplements are
not relabelled as this final-source replay. Semantic review remains same-family
provisional under pinned ARIS; the deterministic execution checks have the
specific recorded scope above.

## Completed final-source replay

| Obligation | Recorded result |
| --- | --- |
| Actual final saved drawing, ordered ports, named pins and complete attributes | Passed |
| Actual xschem LVS and separately actual simulation-mode native readback | Passed |
| Main OP / AC / transient completion | 1 / 19 / 139 points; finite, complete analyses |
| Full actual-vector comparison | 1907 values compared; passed; no surrogates |
| Maximum AC transfer magnitude | 11.7668 V/V |
| Transient output span | 1.88932 V |
| Width mutation OP output difference | 0.414891 V; numerical comparison failed as required |
| Actual-file negative controls | 12 rejected |
| Complete nf=2/m=3 positive | Full native and OP/AC/transient comparison passed |
| Asymmetric ad/as/pd/ps positive | Both actual native modes and OP comparison passed |
| Focused regression command | 71 passed; see tests.log |

The additional terminal-attribute OP check does not replace the main witness's
complete dynamic analyses. All captured decks, process exit codes, stdout/stderr,
raw plots, native files and saved mutations are retained under `evidence/`.

After the full replay, the binding checker gained an explicit rejection of
ambiguous visible names in its `ports_bound` count. The delivered drawing was
then read again under that latest code, with complete actual native and numerical
checks, without regeneration or repetition of the mutation campaign. This passed;
`final_binding_closure/CLOSURE.json` and its unchanged execution receipt record
the exact final binding SHA and the same delivered drawing SHA.
`LATEST_SOURCE_CLOSURE.json` provides the final source fingerprints. The original
full-run receipt and `SOURCE_SNAPSHOT.json` retain their actual earlier binding
hash rather than being rewritten.

## Current native physical-profile closure

`CURRENT_SOURCE_NATIVE_CLOSURE.json` records the later current-code check of the
same delivered `evidence/inverter.drawio`, without diagram generation or a repeat
of the twelve-control campaign. Actual xschem LVS and simulation modes both pass
the added physical-instance/format/arity guard. OP, AC and transient raw outputs
are finite and complete; all 1907 actual values agree after the recorded net
rename. The actual source/native AC magnitude is 11.7668 V/V and transient span
1.88932 V. The unchanged authentic TT model closure is used.

`current_native_physical_closure/` retains the new actual native bundle, separate
raw native modes, process/startup receipts, raw vectors and exact executed-source
fingerprints. Its raw capture paths remain unchanged; the portable index gives
repository-relative entry points. Older full-run and binding-only receipts remain
untouched, and predecessor delivery metadata is retained under
`PRIOR_NATIVE_PROFILE_*`. This later positive check does not relabel the earlier
mutation evidence or claim additional original ALIGN PDK admission.

## Authorized-alias export closure

The current pointer was advanced again after the bounded explicit-alias export
fix. `authorized_alias_native_closure/` records a fresh check of the identical
delivered drawing, model closure and exact same bench. Both actual native modes
and all 1907 finite OP/AC/transient values pass under the new exporter/harness
fingerprints. This does not implicitly alias Spectre GND to zero: only recorded
authorized aliases apply to actually observed names, while actual native parsing
remains canonical. The previous current pointer and its unchanged raw run are
retained as `PRIOR_AUTHORIZED_ALIAS_SOURCE_NATIVE_CLOSURE.json` and
`current_native_physical_closure/`; preceding metadata is also preserved.
