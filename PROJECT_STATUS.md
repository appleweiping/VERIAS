# ANCHOR integration status — 2026-10-15

The current user request takes priority over the older research schedule: finish and verify the framework, test
DeepSeek on a practical representative subset of ALIGN-public/examples, and synchronize local/GitHub/server.
Do not automatically expand this effort to NSX or AnalogGenie experiments or optimize on test results.

## Starting state

Local main, origin/main and the server checkout all started at `1880d4c`. Main had merged FE1, DATA and EVAL-A;
eight substantial implementation branches were still separate. The old main pipeline therefore still used the
round-2 topology/name-presence test. Skeleton test passes were not evidence of completed implementation.

## Integration in this session

Merged without conflicts: FE2 `94ddd23`, VERG `8e41e45`, VERC `7ee15ff`, VERD `d41f221`, EDA `18f3d23`,
ENG1 `923bf13`, ENG2 `5afbc9f`, M3 `65f2a15`. Original worktrees and their uncommitted edits are preserved.
Reviewed pending fixes are copied into main explicitly; no worktree is reset or cleaned.

The integration joins strict parsing/input accounting, parameter/reference/card preservation, name-bound
file verification, visible attribute rendering, conflict-resolved recognition, hierarchy/block placement,
xschem/SPICE export and edit/reverify utilities. A production arrangement-search bridge replaces the probe's
topology-only acceptance with the full r3 contract. Round-2 reproduction remains explicitly separate.

## Verified implementation

The production path is `scripts/run_align_deepseek.py` -> `n2s.search.run_arrangement` -> the arrangement engine
with `production=True` -> round-3 drawing and saved-file verification. This is distinct from the old round-2
runner and retired label-search skeletons. The implementation branches are now called from this path.

The consolidated acceptance suite passed **865 tests, with 2 explicit legacy/probe skips and 1 XPASS**.
It covers strict input accounting, parameter scopes, bound device/port/power identities, reference validation,
saved-file edits, the integrated arrangement engine and native EDA adapters. A later reader fix preserves the
original XML while processing free annotations; its focused regression passed separately. The frozen benchmark
source is archived, and the final reader is checked against its saved output separately.

The final expanded acceptance collected 931 cases: **927 passed, 2 skipped, 1 XPASS, and one stale test
expectation failed**. The stale assertion expected the now-protected M8/M9 mirror loads to be softened.
Only that test was migrated, with additional protection-evidence, enforcement, shared-axis and orientation
assertions. The complete affected blockwise and matched-symmetry files then passed **21/21**. Production
source was unchanged. The original failing log and the focused passing log are both retained in
`results/round3_release_acceptance`; the complete suite was not rerun or reported as a fictitious clean run.

All 39 available ALIGN decks pass strict parsing; the fixed 12-case sample passes semantic SPICE preflight.
This does not assert support for all SPICE dialects: unsupported elements, unresolved references and unsupported
rendering cases fail explicitly. The complete certificate is stronger than legacy `exact_strict` topology.
Geometric visibility remains a separately reported level; semantic preservation does not mean every label is
comfortably readable.

The actual xschem -> native netlist round trip passes the full preservation check. Netgen reports MATCH. A small
explicit level-1 MOS model circuit agrees at 639 DC/AC/transient values in ngspice; a changed resistor is detected.
This is model-limited independent EDA evidence, not real-PDK validation. See `results/round3_native`.

## Explicit hierarchy and native backend

`n2s.design_hierarchy` preserves original definitions, ordered interfaces, paths, local/global nets, defaults and
instance overrides independently from inferred functional groups. Nested/repeated scope and controlled expansion
tests pass. The small five-page hierarchy passes actual saved-page extraction and reconstructed whole-circuit
verification. ALIGN VCO preserves 4 definitions, 26 child instances and 144 flattened devices; its source-scope
audit passes, while its full drawing remains unverified because 3 of 27 macro/leaf pages fail routing/binding.
The other 24 pages pass. This limitation is retained in `results/round3_hierarchy`, not hidden by a partial score.

`n2s.eda.virtuoso` and `scripts/export_virtuoso.py` deliver portable electrical/geometry data, explicit mapping
templates, native SKILL generation, hierarchy references and a post-check database audit. Small flat and five-cell
hierarchical handoff packages are in `results/round3_virtuoso`. **Native execution and native netlist verification
have not run**: the user confirms no Virtuoso/PDK/license environment is available. Measured masters, coordinate
fits, property/CDF maps and lab netlisting must be supplied; unsupported native context is rejected explicitly.
See `docs/VIRTUOSO_PROTOTYPE.md`. xschem results do not replace this acceptance.

## DeepSeek experiment

The frozen experiment is complete: 80 search rows, 12 one-shot rule diagnostics and 6 latency-allowance rows.
The reviewed interpretation is in `results/round3_align_deepseek/REVIEWED_RESULTS.md`, with per-circuit CSVs,
requests, responses, candidate traces, drawings, source archive and hashes. Do not use the unqualified automatic
report as the final interpretation: it overstated soft-pair consumption and averaged time over successes only.

On the 11 jointly verified seed-0 cases, DeepSeek versus strong twin has J=3.182 versus 2.909 and
win/tie/loss=1/8/2. The twelfth case failed in every frozen arm because the verifier mishandled preserved OPTION
cards. The independent two-file repair passes all five original saved outputs and five repeated searches;
the repeated J values are DeepSeek/twin/proxy/beam/level=21/21/20/26/26. Original failed rows remain intact.

A separate candidate-admission defect discarded different soft constraints sharing one arrangement key.
The minimal repair makes the comparator's actual LLM edits reach placement, changing DeepSeek J=7 to 4 while
twin remains 4. This is an implementation correction, not a new unseen win. The post-hoc equal-count DEV4
supplement has 8 pairs, J=2.000/2.125 and 1/6/1 wins/ties/losses; bends, wirelength and area do not improve.
Six latency-allowance control runs do not change the twin's J. No stable model advantage is established.

The original request alias was `deepseek-chat`: two new responses identify `deepseek-flash`, while ten cached
responses lack a provider model version. Thinking mode was not explicitly locked in that experiment. Current
CLI configuration freezes model and optional thinking/effort separately and records response metadata; historical
unknowns are not filled in retrospectively. The new explicit-mode smoke is a separate interface check.

Server staging tree: `/media/lenovo/data2/netlist2schematic/r3/codex_20261015/tree`.
Test logs: the sibling `logs/` directory. Archived experiment evidence is now in `results/round3_*`.
Python: `/media/lenovo/data2/anaconda3/envs/n2s/bin/python`.

The source is ALIGN-public commit `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`. The 12 circuits were selected for
family/size coverage before outcome inspection. Four development cases are repeated at seed block 100; all 12
use seed block 0. Five arms share 8/12/8 arrangement/move/label caps, paired seeds, de-duplication and selection.
Actual evaluation counts and exhaustion are recorded, not assumed equal. A rule-default diagnostic and three
fixed development cases with latency-derived extra no-LLM budget are reported separately. This is familiar-source
engineering acceptance, not unseen-source generalization or a professional comprehension experiment.

## Final source compatibility and mentor display requirements

The current-source production closure is complete: independent strong no-LLM search regenerates the same
preselected twelve ALIGN inputs, and three paired DeepSeek/twin cases exercise valid current-context plans.
All **18/18 raw outputs and 18/18 display copies pass actual saved-file verification**. Display certificates,
raw/display hashes, real-junction audits and consumed proposal fields are retained in
`results/round3_production_display`. No final-source acceptance result is substituted into the frozen pilot.
Full visibility passes for 5/12 independent outputs; the other seven retain their certificate warnings.
The largest filter case finishes at J=25 (X=15, Lw=10) in about 440 seconds. Complex-case readability and
runtime are still limitations, distinct from the now-passing electrical preservation contract.

The final source replayed 122 saved experiment files without re-searching them: no previously verified or
fully visible file regresses, and no geometric metric changes. The five original OPTION failures now pass;
five known rule-default failures remain. Thus 117/122 verify electrically and 52/122 are fully visible.
Main-search saved files are 80/80 verified under the repaired contract. Original result rows remain intact;
see `results/round3_release_gate` for complete certificates and source hashes.

Protected matched MOS branches now propagate conservatively from high-confidence seeds, with exact model,
effective parameter and terminal-role agreement plus unique reciprocal matching. Known cascode/reset pairs
cannot be removed by either search arm. Four saved engineering replays pass electrical and actual symmetry
checks; the telescopic pair retains its small text-margin warning. Old plans made partial by the changed stage
structure are not treated as valid new-method comparisons. Evidence: `results/round3_symmetry`.

Every successful production search writes a separately checked `.display.drawio/.json/.svg`. Real junctions
receive dots and sparse original node names; bare crossings never become connections. A conservative cleanup
straightens an existing matched common-source bus only if all geometric and circuit partitions are preserved.
The actual 5T tail is now one horizontal line with its central dot: X/Lw/length stay 0/0/1240 and bends drop 4 to 3.
Search geometry/scores remain separate. See `results/round3_wire_cleanup` and `results/round3_junctions`.

The final current-source three-case paired check uses valid plans under the repaired symmetry context:
5T J=0/0, telescopic J=0/0, high-speed comparator J=5/5 (DeepSeek/strong twin). All six raw and display files
verify; four are fully visible. Comparator planning contributes six distinct LLM-source candidates and selects
`llm0`, while twin selects `beam`: the semantic proposal is consumed, but does not beat strong search here.
The other two cases add no unique model-source geometry after deduplication. This bounded repair acceptance
does not replace the frozen twelve-case comparison. Two fresh requests explicitly use `deepseek-flash`,
thinking enabled, high effort and a pre-fixed 8192-token cap, with exactly one attempt each. Together with
prior calls the task records 17 successful responses, 20,525 input and 23,786 output tokens; old retry counts
and unknown historical model prices remain unavailable.

## Synchronization

Local hub: `E:/DAC_ANCHOR/Netlist2Schematic`; GitHub: `origin`; server: `server` / `pw-server`.
Push reviewed commits only after checks, without force or reset. Do not overwrite unrelated server work.
A four-hour app heartbeat is configured but is currently `PAUSED`; this session performs explicit synchronization.
Its paused state is preserved. Credentials remain in the existing ignored environment configuration.

The completed bounded stage is frozen as `freeze-r3-align-20261015`. Subsequent mentor datasets and actual
Virtuoso/PDK execution are separate validation work, not prerequisites silently claimed complete here.
