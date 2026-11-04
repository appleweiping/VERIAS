# ANCHOR status — round 5 continuation (2026-11-04)

Current engineering continuation: [takeover record](refine-logs/round5/CODEX_TAKEOVER.md),
[implementation and assumptions](implement-stage/BUILD_NOTE.md), and
[39-case review deliverables](results/round5_review/README.md).
The original 39 ALIGN pairs are preserved. Saved/native structure, official-image
correspondence, human readability and numerical simulation are reported separately.
ARIS is pinned in `.aris/aris-version.json`; sol executes/reviews and astra designs.
Paper writing and new baseline campaigns are paused by the user.

The round-4 and round-3 records below are historical results, not the validation
scope or claimed outcome of this continuation.

# ANCHOR status — round 4 (2026-10-18); historical

**Read `refine-logs/round4/HANDOFF.md` first** (environment, conventions, run state, open tasks, changelog). Goal:
`refine-logs/round4/GOAL.md`; plan and amendments: `refine-logs/round4/PLAN.md`; dated facts: `refine-logs/round4/LOG.md`.

* **Evaluation.** ALIGN-Ref: nine ALIGN-public circuits with designer drawings, digitized and adjudicated by Claude
  Opus 5.5 agents and audited by the user (4 corrections, `scripts/r4_apply_audit.py`; overlays in
  `data/raw/align_reference_schematics/overlays/`), re-frozen
  by hash; designer fidelity DF (`src/n2s/designer_fidelity.py`). Earlier exact outputs reach DF 0.50–0.56; a second
  designer drawing of one circuit 0.82; ELK/Weave < 0.1.
* **Method.** Designer-aware search (`probe/m3/designer_search.py`): a designer intent (`src/n2s/intent.py`, rules or
  LLM) compiled into proposals + a reference-free designer cost (`src/n2s/designer_objective.py`); same budget and
  certificate as R3b. Final run (`scripts/server/r4_final.sh`, frozen commit `52910b8`), re-run on 2026-10-19 with
  port glyphs kept off gate bars (mentor request; `scripts/server/r4_portbar.sh`; frozen results in
  `results/round4_final/pre_portbar/`), seeds 0/100/200: rule intent (a planned secondary arm) DF 0.626 vs R3b 0.550
  (+0.076 [0.030, 0.128], 7/2/0 circuits, unadjusted p = 0.016), positive under 12 alternative DF definitions
  (+0.051..+0.107) but larger on the 3 terms the designer cost shares with DF; most of it comes from designer-cost
  selection (rule intent with J selection 0.588, without intent proposals 0.609). The pre-declared primary LLM arm
  (intent + knowledge + skills) 0.588: null vs rule intent (3/1/5, p = 0.31), +0.04 over R3b (p = 0.25), and the null
  holds for three independent intent samples (0.588/0.601/0.582). Knowledge text, skills, experience and the
  verifier-gated Reviewer (frozen run, not re-run) add no DF. With names removed rule intent drops to 0.570
  (p = 0.031) while one LLM intent sample does not (0.617; +0.047 over rules, p = 0.22, not significant). Engine
  ablations (E3): gate-side heuristic and pair symmetry are essential (-0.14, -0.12), rail rows help (-0.05), row
  order and rip-up/reroute keep crossings/visibility, satellite/band decoration shows no effect. No selected or
  candidate drawing of the re-run has a port on a gate bar (0 of 8640; frozen run: 13-15 of 36 selections per arm).
  Results: `results/round4_final/`.
* **Correctness.** All selected drawings certified; independent xschem + Netgen + name-bound check of 504 round-4
  drawings: 504/504 name-bound, Netgen MATCH 378 (rest: CTLE hierarchy, VGA identical cells, DC-DC expressions). Found
  and fixed: lost port glyph of labelled port nets (`Repr.label_port='keep'`), xschem unnamed-ground export bug,
  reverify false VisibleTextMismatch on heuristic-kind decks.
* **Node names.** Delivered display copies name the internal nodes (`src/n2s/net_annotations.py`; production display copy
  `junctions.write_presentation`; checked by `n2s.reverify`: NetAnnotationMismatch / NetAnnotationDetached).
* **Deliverables.** Rule-intent seed-0 drawings of all twelve circuits with node names:
  `results/round4_final/deliverables_rules_s0/` (12/12 verified, re-verified, independently name-bound).
* **Paper.** `paper/r4/` (compiled `paper/r4/build/main.pdf`, 6 pages + references), audited against the results.
* **Pending** (HANDOFF §6): optional follow-ups only. Pre-audit numbers are kept in `results/round4_final/pre_audit/`.

# ANCHOR integration status — 2026-10-16 (R3b, historical)

The current user request takes priority over the older research schedule: finish and verify the framework, test
DeepSeek on a practical representative subset of ALIGN-public/examples, and synchronize local/GitHub/server.
Do not automatically expand this effort to NSX or AnalogGenie experiments or optimize on test results.

## Current R3b production state

The implementation is frozen at `825cbc25dd5df3b630c17757b33f57cf19bdf862`. The complete final selection passed
**1004 tests, 2 unchanged legacy skips and 1 XPASS, with no failures**, in 345.59 seconds. This is one complete
run, not combined counts from separate runs. Source hashes, logs and the command
`bash scripts/server/verify_round3b.sh . /new/acceptance` are in
[the acceptance record](results/round3b_acceptance/README.md).

The current entry point is `scripts/run_align_final.py`; programmatic callers pass an explicit `UniqueBudget`
and `n2s.selection_quality.filter_candidates` to `n2s.search.run_arrangement`. Omitting the new budget preserves
the historical R3 runner, so old tables are not silently reinterpreted under a new search policy.

The budget now counts actual distinct routed outcomes: a new placement/effective-label-set key **and** a new
drawing hash are required. Input deduplication retains actual stage bindings, hard/soft constraint fingerprints
and seed. Failed-verification distinct outcomes still consume work; duplicates and proxy-only work are separately
logged. Both primary arms target 24 unique outcomes, with 256 attempts, a 900-second admission boundary and a
1020-second process deadline. Exhaustion is reported; only pairs where both arms complete and verify qualify as
equal-budget comparisons. The strong control does not load a model plan or use model-selected pair counts,
ordering or direction. Both arms share the same legal refill/move/label space and protected constraints.

Electrical preservation and geometric quality remain separate. `verified` checks the actual saved file's
input completeness, bound devices/ports/rails, attributes, references, cards and semantic text.
`visible_full` and the severe/warning diagnostics report actual text geometry under unchanged G1–G6 thresholds.
The shared quality filter permits only preregistered increases relative to the K/S anchor (J, labels, area,
wire length and bends) before preferring fewer severe defects. The bounded text-only refinement moves no
device, pin, wire or junction and cannot introduce a new failure on another text cell. The actual-file
counterexample and focused repair tests are retained in `results/round3b_text_refinement`.

The explicit public ALIGN `vco_dtype_12_hierarchical` now passes **27/27 saved pages, 27/27 full visibility,
and reconstructed parent-child composition**: 4 original definitions, 26 child instances, 144 transistor leaves
and 27 ordered top ports. Macro signal nets use real channels; supply/bias/clock stubs remain explicitly named.
Deleting a signal branch or adding a false crossing dot fails. The final `vco_flat_buses` output also makes the
common-source buses on all 8 repeated `diff2sing_v1` leaf pages literally horizontal, with devices, pins and
junction dots unchanged. All 27 pages, full visibility and composition pass after that wire cleanup.
See `results/round3b_hierarchy/README.md`; earlier guard-only, 24/27 and rejected route-padding trials remain archived.

Actual native hierarchy evidence now covers three levels, 5 saved xschem cells and 12 flattened devices, including
repeated local scopes and differing effective resistor overrides. Native netlist attributes and ordered interfaces
pass; Netgen reports MATCH against the resolved numeric source, while its raw symbolic-hierarchy mismatch remains
documented. Original symbolic hierarchy versus actual xschem netlist agrees on **1,151 DC/AC/transient values**
with explicit level-1 MOS models, maximum normalized error 0, no surrogate substitution. A resistor-value edit
and a deleted top port are rejected. See `results/round3b_native/README.md`. This is not real-PDK acceptance.

The Virtuoso backend now adapts measured pin/bbox geometry through local placement and routing instead of demanding
an exact rigid fit to draw.io symbols. Measurement import, actual DB pin/master auditing, source-context sidecars
and a strict external-netlist interface are implemented. Final-source flat and 5-page hierarchy handoff packages
pass source-drawing and offline geometry gates (`results/round3b_virtuoso/final_mirror_source`); the hierarchy explicitly
uses a named-stub fallback for top `vss`. Masters are labelled synthetic fixtures. The new environment check still
finds no configured Virtuoso/PDK/netlister: **native execution and native netlist verification remain not run**.

## Formal R3b model comparison — `formal_v4` complete

The fixed protocol is `results/round3b_final/PREREGISTRATION.md`. The formal **48 primary jobs**
(12 inputs × seeds 0/100 × model/control) and **12 rule-default diagnostics are complete** on the frozen engine.
All 48 primary jobs reached N=24 unique outcomes and pass actual raw/display preservation and full visibility.
All 12 defaults preserve the design; 11/12 pass full visibility. The independent audit of their 120 raw/display
files gives 120 verified, 118 fully visible and 60/60 display junction checks passed. Both non-visible files are
the default filter copies with three severe text-ownership failures each.
The explicit model configuration is `deepseek-flash`, thinking enabled, high effort, 16384 output-token cap.
Two layout seeds share one frozen model response per circuit; they do not measure response-sampling variation.
Failed plans, exhausted budgets and failed files remain in coverage denominators. The separate latency allowance
is bounded and must not be presented as equal end-to-end wall time.

All twelve responses are fresh under the corrected production satellite contract: ten valid plans and two
length-truncated failures. Attachments accept only host-local left/right (L/R), before host/final mirroring;
top/bottom is an independent band choice. Invalid sides reject the attachment, preserve valid bands, and retain
raw/effective interpretation and precedence in plan/row repair audits. The actual placement and serialization
regressions are in `results/round3b_side_contract`.

Across 24 equal-budget pairs, DeepSeek/strong-control mean J is **4.833/4.958**, with **4 wins, 19 ties and 1 loss**.
Final display bends are **34.417/32.500**; mean search wall time is **94.043/94.415 seconds**, excluding model HTTP
time. The small timing difference is not a speed claim. This is a modest, case-dependent geometric benefit,
not general model superiority or measured comprehension. The strong filter's chosen 20 labels also illustrate
the trade between the frozen J objective and connection-tracing burden; full visibility alone does not settle it.

All six extra-budget no-model jobs executed and pass raw/display preservation and visibility. Both 5T jobs
exhausted the attempt cap at 44/48; the other four reached 48. Extra-budget ring J is 0/1 versus model 1/2;
linear equalizer is 1/0 versus model 1/2. This supplement grants a routing-time allowance rather than identical
end-to-end wall time and remains separate from the primary comparison.

The independent `CONSUMPTION_AUDIT_v4.json` checks all 48 primary traces and actual-file hashes: the 23 valid
proposals yield 54 model-source unique candidates, with 30 geometry-duplicate and 8 input-duplicate attempts.
Eight model-arm final drawings have model-proposal ancestry. Model direction is used in 14 rows and semantic
tie-breaking changes the selected drawing in two; these are consumption facts, not isolated causal gains.
All original soft-pair verdict lists are empty, so model soft-edit benefit remains untested. No plan/trace/file
consistency failure was found. One unknown SC-DC stage is explicitly dropped; side/precedence repairs are zero.

The interrupted `formal_v2` renderer trial and `formal_v3` attachment trial remain diagnostic archives, excluded
from the final primary table. Their rows and prior responses are not reused. See the
[reviewed final report](results/round3b_final/REVIEWED_RESULTS.md) and [reproduction commands](results/round3b_final/RUN.md).
Previous R3 diagnoses and repairs, fixed-DEV4 work, and the R2 paper tables are historical evidence, not the final
R3b model comparison. The following sections
preserve that historical integration record.

## Historical R3 starting state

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

## Historical R3 implementation and acceptance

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

## Historical R3 hierarchy and native backend

`n2s.design_hierarchy` preserves original definitions, ordered interfaces, paths, local/global nets, defaults and
instance overrides independently from inferred functional groups. Nested/repeated scope and controlled expansion
tests pass. The small five-page hierarchy passes actual saved-page extraction and reconstructed whole-circuit
verification. ALIGN VCO preserves 4 definitions, 26 child instances and 144 flattened devices; its source-scope
audit passed, while that stage's drawing remained unverified because 3 of 27 macro/leaf pages failed routing/binding.
The other 24 pages passed. That historical limitation remains in `results/round3_hierarchy`; the current 27/27
result is separately documented above.

`n2s.eda.virtuoso` and `scripts/export_virtuoso.py` deliver portable electrical/geometry data, explicit mapping
templates, native SKILL generation, hierarchy references and a post-check database audit. Small flat and five-cell
hierarchical handoff packages are in `results/round3_virtuoso`. **Native execution and native netlist verification
have not run**: the user confirms no Virtuoso/PDK/license environment is available. Measured masters, coordinate
fits, property/CDF maps and lab netlisting must be supplied; unsupported native context is rejected explicitly.
See `docs/VIRTUOSO_PROTOTYPE.md`. xschem results do not replace this acceptance.

## Historical R3 DeepSeek experiment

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

## Historical R3 source compatibility and mentor display requirements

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

The preceding bounded R3 stage is frozen as `freeze-r3-align-20261015`. R3b uses its own source/request manifest
at implementation `825cbc2` and does not overwrite that experiment. The completed run is `formal_v4` under
`/media/lenovo/data2/netlist2schematic/r3/codex_20261015b/experiment`; its own archived runtime, input hashes and
request hashes govern reproduction. Native tool recovery is documented in `results/round3b_environment`.
Actual Virtuoso/PDK execution remains separate validation work, not
a prerequisite silently claimed complete here.
