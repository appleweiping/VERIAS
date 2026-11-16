# Netlist2Schematic: ANCHOR

**ANCHOR: Design-Preserving Analog Schematic Generation from SPICE Netlists**

This repository contains the implementation, benchmarks, complete experiment outputs, analysis scripts and paper
sources of ANCHOR. ANCHOR converts the SPICE netlist of an analog circuit into an editable schematic diagram in
diagrams.net (draw.io) format, with native xschem and SPICE export in the round-3 framework. The round-3 contract
checks parsed input completeness, fixed interface bindings, device attributes, references, circuit cards and visible
file content. This is a structural and semantic preservation check, not a proof of identical simulator behaviour.
The task is the inverse of schematic-image-to-netlist extraction such as
Masala-CHAI ([arXiv:2411.14299](https://arxiv.org/abs/2411.14299)). The work is being prepared for the DAC 2027 Research
Track.

> **Status (2026-11-16, round 6b final: method v4, final test split test3).**
> *One framework, any model, one drawing format.* Model access (`src/n2s/model/`, `configs/models.toml`: Claude Code
> CLI on a subscription - every experiment, Opus 5.5 -, the Anthropic API, any OpenAI-compatible endpoint), the xschem
> editor layer (`src/n2s/xs/`) and the engineering layer (`src/n2s/engineer/`) are separate. One tool registry
> (`engineer/workbench.py`: brief, rules, draw_plan, apply_ops, **get_drawing / set_drawing**, show, status, finalize,
> cells) serves the fixed loop (`python -m n2s.engineer run DECK --arm v4 --model PROFILE`), the API tool-calling
> agent, the MCP server for Claude Code (`.mcp.json`) and the CLI (`drawing` / `setdrawing` for script finishing;
> skill `.claude/skills/n2s-engineer/SKILL.md`). Your own API: add a profile to `configs/models.toml`, key in `.env`.
> *Method v4* (`loop.py` arm `v4`): exact analysis brief + house rules + two retrieved designer exemplars; 4
> independent floor plans, each realised exactly by the engine in xschem (saved, re-opened, re-netlisted, name-bound
> + Netgen); reference-free consensus; review loop on the saved drawing; **script finishing**: the delivered drawing is
> written in the editor drawing format and Claude edits it like a designer finishing by hand (designer checklist, up to
> 3 rounds), every revision rebuilt and re-verified; v3 engine presentation (ports wired, loop-avoiding variants, house
> checks choosing among the engine's variants). Frozen at d46757d (local tag r6b-v4-final).
> *Protocol.* Development data: dev (22) + the retired original test split (96); validation: test2 (48; its blind
> audit drove v3/v4); final test: **test3**, 47 fresh pairs (`data/r6_bench/TEST3_*.json`: seeded stratified selection
> disjoint from every earlier pair and candidate, 18 broken source netlists rejected, every annotation re-checked by a
> second agent), run once.
> **Results (test3, `results/r6b/test3/`, paper tables `paper/r6b/tables/`):** ours 47/47 electrically exact, DF 0.696;
> LLM editor scripting with the same check-and-fix loop 47/47, 0.700 (ours -0.003, 95% CI [-0.037, +0.029]: parity);
> one-shot scripting 44/47, 0.657 (+0.040 [-0.018, +0.108]); EEschematic 3/47; ELK 0.22; the engine alone 0.49 (the
> LLM adds +0.205 [+0.152, +0.256]). Fewest house-rule warnings (0.7 vs 1.2 per drawing). Best on amplifiers,
> comparators, power management, hierarchical designs and Image2Net; behind on RF (0.51 vs 0.66, textbook signal-flow
> figures) and the two current mirrors. **Blind audit vs scripting + loop (`results/r6b/test3/pref/`): accepted
> without rework by both judges 31 vs 32 of 47, but preferred head-to-head 14 vs 26 (closer to official) and 15 vs 25
> (readability)** - judges cite spacing (empty areas), label stubs and detours. **Script finishing** (finished vs the
> same drawing unfinished, `pref_finish/`): closer to official 25-19-3, more readable 35-9-3, accepted 43 vs 23 - the
> component that closed most of the presentation gap (DF unchanged). Ablations: plan +0.18 over the engine, loop
> +0.013, house rules +0.020 and 3x fewer warnings; sampling/consensus, exemplars, picture and brief within noise on
> this split. *Components pooled over test2 + test3 (95 circuits, each ablation run while its split was unseen;
> `results/r6b/components_pooled.json`):* model plan +0.166 DF [+0.126, +0.206]; review loop and house rules -0.58
> and -0.72 warnings per drawing (significant) at equal DF; script finishing (test3 audit) 35-3 readability; four
> samples +0.014 [-0.004, +0.035]; exemplars, brief, picture not distinguishable from zero; **consensus selection
> failed** (0.000 vs the house pick, +1.1 warnings; confirmed offline on 87 development circuits,
> `results/r6b/selection_study_dev.json`) and is replaced by the house-score pick in v5 (`loop.py` arms `v5*`, with
> band compaction `src/n2s/compact.py`). *Validation split test2* (48 pairs, 10 complex; `results/r6b/test2_v4/`, external runs unchanged): ours
> 48/48, DF 0.688 vs 0.652 for scripting + loop (+0.037 [+0.006, +0.070]) and 0.624 one-shot (+0.064), complex
> circuits 0.61 vs 0.54; blind audit accepted 25 vs 27, head-to-head 12 vs 29 (official) / 14 vs 27 (readability) -
> the judges weigh compactness and wiring that DF does not see. Review decks: `results/r6b/deck/review_deck_test3.pptx` (netlist | Script+L | ours | official, complex
> circuits enlarged) and `review_deck_test3_finishing.pptx` (ours before | after finishing | official); development
> evidence for v3/v4: `results/r6b/v3dev/`, `results/r6b/v4dev/`. No Virtuoso environment was available: native
> import into Virtuoso remains unvalidated (offline adapter prototype only).
>
> **Status (2026-11-15, round 6b: one framework, revised method v2, fresh test split).**
> *One framework, any model.* The model access layer (`src/n2s/model/`, profiles in `configs/models.toml`: Claude
> Code CLI on a subscription - used for every experiment, Opus 5.5 -, the Anthropic API, any OpenAI-compatible
> endpoint such as DeepSeek or a proxy; replay cache, cost ledger) is separate from the xschem editor layer
> (`src/n2s/xs/`) and the engineering layer (`src/n2s/engineer/`). One tool registry (`engineer/workbench.py`:
> brief, rules, draw_plan, apply_ops, show, status, finalize, cells) serves four drivers: the fixed loop used for the
> experiments (`python -m n2s.engineer run DECK --arm v2 --model PROFILE`), a tool-calling agent for API models
> (`engineer/agent.py`), an MCP server through which Claude Code operates xschem interactively (`.mcp.json`,
> `engineer/mcp_server.py`; skill `.claude/skills/n2s-engineer/SKILL.md`) and the CLI. To run with your own API, add a
> profile to `configs/models.toml` with your key in `.env` and pass `--model <profile>`.
> *Method v2.* Claude reads the netlist with an exact analysis brief, the house rules and two retrieved designer
> exemplars (official drawings of the most similar development circuits, other families only, in the plan
> language), plans the floor plan 4 times independently; each plan is realised exactly by the engine in xschem
> (saved, re-opened, re-netlisted, name-bound + Netgen check); a reference-free consensus keeps the plan the samples
> agree on; Claude reviews the saved drawing and revises it (arm `v2`, `src/n2s/engineer/loop.py`,
> `consensus.py`, `exemplars.py`).
> *Protocol.* The first frozen version (round 6b v1) was run on the original 96-pair test split; it showed its
> dev-mined house rules and marked review picture not carrying over, so that split became development data and
> the framework was revised; v2 was frozen (commit be248da) and run once on **test2**, 48 fresh pairs from families
> disjoint from every other pair (`data/r6_bench/TEST2_*.json`: seeded stratified selection, drawing review with 10
> rejected broken source netlists, annotations verified by a second agent).
> **Results (test2, 48 pairs; `results/r6b/test2/`, paper tables `paper/r6b/tables/`):** ours 48/48 electrically
> exact, agreement with the official drawings DF 0.682 (failure = 0), house-rule warnings 1.9 per drawing; LLM editor
> scripting with the same check-and-fix loop 48/48, 0.652 (ours +0.031, 95% CI [+0.001, +0.060]); one-shot editor
> scripting 45/48, 0.624 (+0.058 [+0.003, +0.124]); EEschematic (ISCAS 2026, re-implemented) 4/48, 0.065; ELK
> layered drawing 0.187; our engine without the LLM 0.515 (the LLM adds +0.167 [+0.113, +0.227]). The margin grows
> with complexity (complex 0.62 vs 0.54 for the best external method). **But a blind pairwise audit (two Claude judges per
> circuit, X/Y swapped, `results/r6b/test2/pref/`) prefers the scripted drawings with the loop: closer to the official
> drawing 30 vs 12 (6 ties), more readable 33 vs 10, accepted without rework 33 vs 17** - the judges object to our
> engine's presentation (ports as separate edge pins joined by labels, nets looped around the drawing, sparse
> spacing), not to the arrangement; this is the main open problem. Components: samples + consensus +0.021,
> exemplars +0.018, brief +0.023 (each within its CI), review loop -30% warnings at equal DF, house-rule text no
> measurable effect on the new sources. Review decks: `results/r6b/deck/review_deck_test2.pptx` (netlist | external
> baseline | ours | official, complex circuits enlarged) and `review_deck_origtest_before_after.pptx` (round-6 vs
> round-6b framework on the original split); paper: `paper/r6b/main.pdf`; records:
> [`refine-logs/round6b/HANDOFF.md`](refine-logs/round6b/HANDOFF.md), `refine-logs/round6b/LOG.md`.
>
> **Status (2026-11-08, round 6: engineer-in-the-loop on xschem).** The framework now has three separated layers:
> a configurable **model access layer** (`src/n2s/model/`, `configs/models.toml`: Claude Code CLI on a subscription,
> Anthropic API, any OpenAI-compatible endpoint, replay cache, cost ledger), an **xschem editor layer**
> (`src/n2s/xs/`: every drawing is built by an xschem Tcl script, saved, re-opened, re-netlisted by xschem and
> checked name-bound + Netgen against the input; edits are xschem scripts) and the **engineering layer**
> (`src/n2s/engineer/`: analysis brief, house rules as text + executable checks, device-level floor plan compiled
> exactly into the engine, review loop, structure-preserving selection, preserved hierarchy, black boxes). A coding
> agent operates it through `python -m n2s.engineer ...` (skill: `.claude/skills/n2s-engineer/SKILL.md`); the same
> loop runs with any configured model (`python -m n2s.engineer run DECK --arm plan_loop --model PROFILE`).
> Benchmark: `data/r6_bench/` (118 netlist + official drawing pairs from ALIGN, AnalogGenie, Image2Net, AMSbench;
> family split dev 22 / test 96; reference annotations). Records: [`refine-logs/round6/HANDOFF.md`](refine-logs/round6/HANDOFF.md);
> results: `results/r6/`; paper draft: `paper/r6/`.
> **Results (test, 96 pairs; [`refine-logs/round6/RESULTS.md`](refine-logs/round6/RESULTS.md)):** Claude plan + review
> loop delivers 96/96 electrically exact drawings and raises agreement with the official drawings (DF) from 0.54
> (rule-based designer search) to 0.71 (+0.174, 95% CI [0.135, 0.213]); 2x search and rule-based repair change
> nothing, a Claude review of the rule drawing gains +0.10; Claude drawing everything itself is exact on 65/96.
> Review decks: `results/r6/review_deck_test.pptx`, `review_deck_dev.pptx`; editable xschem drawings:
> `results/r6/drawings/`. Open problem: readability of complex circuits (0/15 acceptable without rework in a visual
> audit).
>
> **Status (2026-10-19, round 4).** Designer-referenced evaluation (ALIGN-Ref, designer fidelity DF) and a
> designer-aware search: at equal budget, DF rises from 0.55 (R3b) to 0.63 with a rule intent, with every drawing
> certified and independently re-netlisted; an LLM intent does not beat a rule intent on named ALIGN decks (a
> non-significant edge when names are removed). The delivered display copies name the internal nodes, and port glyphs
> stay off gate bars so the gates of a mirrored pair are joined by one straight wire (mentor request; all search arms
> re-run). See [`PROJECT_STATUS.md`](PROJECT_STATUS.md) and
> [`refine-logs/round4/HANDOFF.md`](refine-logs/round4/HANDOFF.md); paper draft in `paper/r4/`.
>
> **Status (2026-10-16, R3b; engine `825cbc2`).** The production framework includes actual-unique candidate accounting,
> bounded visibility selection, a verified 27-page ALIGN hierarchy and independent native xschem evidence.
> The frozen implementation passed **1004 tests, with 2 legacy skips and 1 XPASS**; see
> [acceptance evidence](results/round3b_acceptance/README.md) and [`PROJECT_STATUS.md`](PROJECT_STATUS.md).
> **`formal_v4` is complete: all 48 primary jobs reached 24 unique candidates and passed saved-file preservation
> and full visibility.** The 12 rule-default diagnostics preserve the design; 11 pass full visibility.
> DeepSeek has **4 wins / 19 ties / 1 loss** on J across 24 paired searches, a small improvement with higher bend
> count, not a general LLM advantage. Its 12 fresh responses contain 10 valid plans and 2 length-truncated failures.
> The fixed source is
> **ALIGN-public/examples**. DeepSeek proposes functional arrangements and legal soft constraints; the engine
> controls placement, routing, labels and verification.
>
> **Historical results below are round 2 (`freeze-v2.1`).** Their `exact` values mean anonymous topology agreement,
> not the stronger round-3 contract. The old label-only comparison does not establish a unique LLM contribution.
> The paper PDF and older method sections are archived results and have not been updated to claim new outcomes.

The current comparison entry point is `scripts/run_align_final.py`
(`prepare`, `plans`, `run`, `latency`, `report`). Its manifest freezes inputs, requests, runtime and budget before
execution; search workers make no API calls. The [R3b protocol and current report](results/round3b_final/README.md)
define the current comparison. `n2s.search.run_arrangement` exposes it with an explicit `UniqueBudget` and the
shared visibility filter. Omitting that budget retains the historical R3 8/12/8 path used by
`scripts/run_align_deepseek.py`; `scripts/run_bench.py` remains the round-2 reproduction runner.
The current effort is an ALIGN development evaluation; it makes no unseen-source or human-comprehension claim.
The interrupted `formal_v2` and `formal_v3` runs are retained as defect diagnostics; their rows are excluded
from the `formal_v4` primary table. A response shared across layout seeds measures search variation, not
independent model sampling.
The [separate saved-plan replay](results/round3b_replay_smoke/README.md) reproduces 24 unique 5T candidates from
the delivered frozen runtime with zero API calls; its actual raw/display files verify and are fully visible.

Each current primary arm targets **24 distinct routed outcomes**, requiring both a new
placement/effective-label-set key and a new drawing hash. Duplicate refills and proxy-only work are logged but
cannot fill that budget; distinct failed-verification outcomes do count as spent work. The shared limits are
256 attempts and 900 seconds before another evaluation, with a 1020-second job deadline. Exhausted rows remain
reported; an equal-budget comparison requires both arms to reach the target and verify. The fixed strong control
never reads the model plan and uses the same legal proposal/move/label space and protected constraints.

`verified` means the actual saved file preserves the parsed design and its visible semantic content;
`visible_full` separately checks geometric readability under unchanged G1–G6 rules. A verified drawing may still
have crowded text. R3b selects fewer severe visibility defects only within fixed limits on J, labels, area,
wire length and bends; it does not redefine an electrical or visibility failure as success. J remains X + Lw.

The [final reviewed comparison](results/round3b_final/REVIEWED_RESULTS.md) reports:

| Mean over 24 equal-budget pairs | DeepSeek | Strong no-model control |
|---|---:|---:|
| J, raw and display | 4.833 | 4.958 |
| Final display bends | 34.417 | 32.500 |
| Search wall seconds, excluding API | 94.043 | 94.415 |

The wall-time difference is too small to establish a speed benefit and excludes model requests.
An [independent audit](results/round3b_final/file_audit/README.md) verifies all 120 primary/default raw and display
files: 118 are fully visible, and all 60 display junction checks pass. Both non-visible files are copies of the
rule-default filter, with three severe text-ownership defects each. Full visibility does not itself measure
understanding: the selected strong-control filter uses 20 wire-replacement labels, while lower-label candidates
trade a higher J for fewer labels.

The six separate extra-budget no-model jobs all preserve the design and pass full visibility. Four reached 48
unique outcomes; both 5T jobs stopped at 44/48 under the attempt cap. The extra-budget ring scores 0/1 versus
DeepSeek's 1/2, and linear equalizer scores 1/0 versus 1/2. This routing-time allowance is not equal end-to-end
time. It reinforces a limited, case-dependent model benefit rather than general superiority.
The [consumption audit](results/round3b_final/CONSUMPTION_AUDIT_v4.json) traces 23 valid proposals into 54 new
candidates; 8 of 24 model-arm final drawings descend from model proposals. All model soft-pair verdict lists
are empty, so the formal comparison does not establish a benefit from model soft-constraint edits.

The [reviewed round-3 results](results/round3_align_deepseek/REVIEWED_RESULTS.md) separate the frozen experiment
from subsequent defect replays. They do **not** establish a consistent LLM advantage over strong search.
The [equal-count supplement](results/round3_equal_candidates/README.md) and
[OPTION-context repair](results/round3_options_fix/README.md) retain their own inputs and provenance.
The preceding R3 [source acceptance](results/round3_production_display/README.md) regenerated the fixed twelve
circuits with strong no-LLM search and three paired DeepSeek/twin cases: all 18 raw drawings and their display
copies pass saved-file verification. This is separate from the frozen main comparison. The final three pairs
tie on J; no stable model advantage is claimed. The [regression record](results/round3_release_acceptance/README.md)
and [122-file compatibility gate](results/round3_release_gate/README.md) preserve failures and repair evidence.
Model identity and thinking mode are separate controls. The current `run_align_final.py prepare --model deepseek-flash`
freezes thinking enabled, high effort and a 16384-token output cap in its manifest. The historical
`run_align_deepseek.py` exposes separate `--thinking` and `--reasoning-effort` flags. Historical cached responses with an unknown provider
version are explicitly marked as such rather than assigned a guessed model version.
Production satellite attachments accept only host-local left/right (L/R), before block/final mirroring;
top/bottom placement uses arrangement bands. Unknown sides are rejected and logged while valid bands remain.
The [interface regression](results/round3b_side_contract/README.md) preserves the raw response and actual
placement/serialization evidence; the corrected prompt required all twelve `formal_v4` responses to be fresh.

For the requested presentation convention, successful `run_arrangement` exports also include a separately
verified `.display.drawio`/`.display.json`/`.display.svg`. The same operation is available as
`scripts/annotate_schematic.py SOURCE.sp SELECTED.drawio NEW.drawio`: it conservatively straightens small
common-source bus jogs, adds real branch dots and names each previously unnamed branching node once.
Use `--keep-route` for annotation only. It first verifies the source drawing, then re-reads and verifies the
actual new file. Bare crossings never acquire a connection dot; conflicting contacts fail rather than being
decorated into an apparent success. The search metrics and display metrics remain separate. See the
[twelve-circuit display evidence](results/round3_junctions/README.md). This separate display copy does not alter
the frozen benchmark or its selection metrics.
The [actual 5T bus correction](results/round3_wire_cleanup/README.md) shows the requested single horizontal tail
line with the connection dot and original node name, verified from the saved file.

Explicit source hierarchy has separate entry points: `scripts/audit_design_hierarchy.py` audits definitions,
instance scopes and controlled expansion; `scripts/render_design_hierarchy.py` creates linked per-instance pages
and verifies the actual saved bundle. These source modules are distinct from inferred functional drawing groups.
The full [public ALIGN VCO](results/round3b_hierarchy/README.md) now passes all **27 saved pages**, full visibility
and actual parent-child composition: 4 source definitions, 26 child instances and 144 transistor leaves.
Macro signal nets use physical channels; selected supply/bias/clock nets use explicit local named stubs.
The final `vco_flat_buses` output has horizontal common-source buses on all 8 repeated leaf pages, preserving
device/pin positions and junction dots; all page, visibility and composition gates still pass.
Deleting a signal branch or adding a false crossing dot is rejected.

`scripts/run_native_smoke.py` and `scripts/run_hierarchy_native_smoke.py` exercise xschem, Netgen and ngspice.
The [actual native hierarchy](results/round3b_native/README.md) preserves 5 cells, 12 leaves, repeated local scopes
and different effective overrides. Its numeric-reference Netgen comparison passes; the raw symbolic hierarchy's
Netgen mismatch remains documented. The original hierarchical source and xschem output agree on 1,151
DC/AC/transient values using explicit level-1 models, with value/port edits rejected. This is not PDK validation.
The [text-only environment recovery package](results/round3b_environment/README.md) documents portable wrapper
configuration, required environment variables and the exact native entry points without shipping credentials or binaries.

`scripts/export_virtuoso.py` prepares a native-backend package. The [measured-master adapter and offline packages](results/round3b_virtuoso/README.md)
use pin/bbox measurements for local placement and routing, without requiring rigid agreement with draw.io symbols.
**Actual Virtuoso execution is still pending laboratory tools, a PDK mapping and approved netlisting**; synthetic
offline fixtures do not establish it. See [the handoff instructions](docs/VIRTUOSO_PROTOTYPE.md).

## Contents

1. [Overview](#1-overview)
2. [Main results](#2-main-results)
3. [Quick links](#3-quick-links)
4. [Method](#4-method)
5. [Repository structure](#5-repository-structure)
6. [Benchmarks and data](#6-benchmarks-and-data)
7. [Installation and configuration](#7-installation-and-configuration)
8. [Usage](#8-usage)
9. [Reproducing the paper results](#9-reproducing-the-paper-results)
10. [Experiment outputs, logs and LLM records](#10-experiment-outputs-logs-and-llm-records)
11. [Paper](#11-paper)
12. [Research process and reviews](#12-research-process-and-reviews)
13. [Infrastructure and synchronization](#13-infrastructure-and-synchronization)
14. [Third-party components](#14-third-party-components)
15. [Material not included in this repository](#15-material-not-included-in-this-repository)
16. [Limitations and open items](#16-limitations-and-open-items)
17. [Citation and license](#17-citation-and-license)

## 1. Overview

Two kinds of tool now produce SPICE netlists: LLM-based analog design assistants, and readers that recover netlists
from schematic images. Designers, however, review circuits as schematic diagrams. Existing automatic generators fall
short in one of two ways. Generic graph-layout tools produce drawings that are correct but hard to read. LLMs that
draw end to end produce drawings that are rarely electrically correct and are not verified.

ANCHOR addresses both problems:

* **Conventions as constraints.** A rule-based engine encodes analog drawing conventions as constraints and
  objectives of a CP-SAT placement problem: current flows from top to bottom, supply and ground rails form rows,
  transistor stacks are aligned, and differential pairs and current mirrors are mirror-symmetric. A grid router
  connects the pins under explicit junction rules.
* **Verification of the deliverable.** Every production candidate is serialized to draw.io and independently read
  back. The round-3 certificate checks input accounting, named device/port/rail bindings, models, effective
  parameters, references, circuit context and displayed-text consistency. Geometric visibility and hierarchy-view
  consistency have separate reported levels. Only candidates passing the design-preservation contract are eligible.
* **A bounded LLM proposal role.** The current pilot uses DeepSeek to propose functional groupings, arrangements
  and signal direction. The engine places, routes, selects labels and verifies the result. Strong zero-LLM controls
  use the same candidate budget and acceptance gate; the experiment determines whether the proposals help.
  The historical round-2 label-only results below do not establish that contribution for the current method.

Outputs include editable `.drawio`, native xschem `.sch` bundles and SPICE. Flattened exports specialize scoped
parameters to their effective values; source expressions and scope provenance remain in the source IR. SPICE flat
exports record ordered interface metadata in comments. Native xschem uses actual port symbols. PNG and PDF exports
can be produced by draw.io itself.

## 2. Historical round-2 results

The figures below are taken from the paper and from [`results/RESULTS_v2.md`](results/RESULTS_v2.md), which is
generated by `scripts/analyze_v2.py`. Crossings count wire crossings without a junction dot and are averaged over
circuits.

| Benchmark | Circuits | ANCHOR exact | Mean crossings: ANCHOR / Weave / ELK | Remarks |
|---|---|---|---|---|
| AG-dev (development) | 107 | 107/107 | 10.03 / 61.79 / 106.45 | Weave and ELK are also exact on all 107 |
| AG-test (held out) | 90 | 90/90 | 4.73 / 29.06 / 52.23 | 84 % fewer crossings than Weave, 91 % fewer than ELK |
| ALIGN core (real designs) | 21 | 21/21 | 5.33 / 158.37 / 323.43 | medians 1 / 10 / 18; Weave is exact on 19/21 |
| Circuits-LTSpice (human-drawn) | 52 | 52/52 | 0.23 / 0.10 / 3.56 | human drawings: 0.35; see [Table T7](results/RESULTS_v2.md) |

Further findings:

* **Exactness.** Every ANCHOR drawing of all 372 benchmark netlists is exact: graph-isomorphic to its netlist, with
  every named port visible.
* **VLM preference.** In blind pairwise comparison on the held-out set, a VLM judge prefers ANCHOR over Weave in 88
  and over ELK in 87 of 90 cases. The judges were validated against human LTspice drawings.
* **The LLM's contribution.** At equal budget, the LLM's label choices remove 16 % more crossings than a name-based
  label policy (control *Rules-BoN+L*). The cost is more label symbols, which VLM judges rate as neutral. Richer
  intents (geometric hints, full intent, a VLM critique loop) do not improve on the label-only configuration (Tables
  T2 and T8).
* **Cost.** ANCHOR needs one LLM call per schematic, with 1–2 k input tokens (Table T6). Isolated runtimes are in
  Table T11.

All statistical comparisons are paired over circuits on which both drawings are exact. They use the Wilcoxon
signed-rank test with Holm correction and report Hodges–Lehmann estimates with bootstrap 95 % confidence intervals.

## 3. Quick links

| What | Where |
|---|---|
| Current R3b protocol and `formal_v4` report | [`results/round3b_final/README.md`](results/round3b_final/README.md) |
| Complete public hierarchy and actual native hierarchy | [`round3b_hierarchy`](results/round3b_hierarchy/README.md), [`round3b_native`](results/round3b_native/README.md) |
| Virtuoso measured-master handoff, native execution pending | [`round3b_virtuoso`](results/round3b_virtuoso/README.md) |
| Example gallery (netlist, ANCHOR, Weave and ELK side by side) | [`examples/README.md`](examples/README.md) |
| Every final experiment output (all methods and benchmarks) | [`examples/all_outputs_round2/README.md`](examples/all_outputs_round2/README.md) |
| Aggregate tables and statistics (T1–T11) | [`results/RESULTS_v2.md`](results/RESULTS_v2.md) |
| Paper draft (PDF) | [`paper/main.pdf`](paper/main.pdf) |
| Pre-registered configuration choice and its outcome | [`refine-logs/SELECTION.md`](refine-logs/SELECTION.md) |
| Human-rater study (instrument and protocol) | [`human_study/README.md`](human_study/README.md) |
| Third-party components and licenses | [`THIRD_PARTY.md`](THIRD_PARTY.md) |

`.drawio` files open in a browser at <https://app.diagrams.net> via *File → Open from → Device*.

## 4. Historical round-2 method

### 4.1 Pipeline

| Stage | Description | Module(s) |
|---|---|---|
| Parsing | SPICE parsing: sub-circuit flattening, case-insensitive node names (first spelling kept), implied bulk connections | `src/n2s/netlist.py` |
| Structure recognition | Rails, ports, differential pairs, current mirrors, stacks, cascodes, functional groups | `src/n2s/recognize.py` |
| Schematic intent (LLM) | One LLM call proposes rails, ports, label nets, symmetry, blocks, relations and a coarse sketch. The intent is validated against the netlist; the final configuration keeps only the label nets | `src/n2s/agent.py` |
| Placement | CP-SAT slot placement with conventions as constraints and weighted objectives; island decomposition; gate-side search | `src/n2s/place.py` |
| Routing | Grid A* routing with junction rules and up to four rounds of rip-up and reroute | `src/n2s/route.py`, `src/n2s/realize.py` |
| Emission | draw.io XML with a dedicated symbol library | `src/n2s/drawio.py`, `src/n2s/symbols.py`, `src/n2s/schematic.py` |
| Verification | Re-read the emitted file, extract the netlist, check graph isomorphism (strict and bulk-agnostic), check port names | `src/n2s/extract.py`, `src/n2s/graph.py`, `src/n2s/pipeline.py` |
| Metrics | Crossings, bends, label symbols, wirelength, area, convention scores | `src/n2s/metrics.py` |
| Rendering | Fast SVG/PNG rendering for VLM evaluation (CairoSVG); draw.io CLI for figures | `src/n2s/render.py`, `scripts/drawio_export.sh` |

### 4.2 Candidate pool, selection and fallback

ANCHOR realizes the LLM intent with three CP-SAT placement seeds and adds the rules-only default, giving four
candidates. Each candidate is verified. Among the exact candidates, the one with the lowest fixed selection score
(defined a priori in `src/n2s/agent.py:score`) is returned:

```
score = X + 0.2·B + 0.001·WL + 10·(1 − C) + 5·H + 0.3·L + 2·10⁻⁶·A·n
```

| Symbol | Meaning |
|---|---|
| X | wire crossings |
| B | bends |
| WL | wirelength |
| C | convention score in [0, 1] |
| H | hard defects: symbol overlaps, wires through symbols, collinear overlaps, dangling ends |
| L | net labels |
| A | area per device |
| n | number of devices |

If no exact drawing is found, a fallback ladder applies:

1. Increase the routing pitch, in four rungs.
2. Draw all signal nets as label pairs.
3. Connect the rails by name.

### 4.3 Determinism

CP-SAT runs with a deterministic time limit, two workers and fixed seeds (`N2S_CPSAT_DET=1`). Tie-breaks in placement
and routing do not depend on `PYTHONHASHSEED`. LLM responses are cached by request (model, messages, parameters,
sample index), so a run can be replayed exactly without API access (Section 9).

### 4.4 Baselines and controls

| Name | Description | Module |
|---|---|---|
| Weave | Official Weave CLI (LTspice `.asc`), converted to draw.io without changing geometry | `src/n2s/baselines/weave.py` |
| ELK | Eclipse Layout Kernel, layered layout with orthogonal routing (elkjs) | `src/n2s/baselines/elk.py`, `scripts/elk_layout.js` |
| EEschematic | Re-implementation from the official notebooks, using our LLM endpoint | `src/n2s/baselines/eeschematic.py` |
| LLM-direct | The LLM draws the full schematic over our symbol library | `src/n2s/baselines/llm_direct.py` |
| Rules | Our engine, one candidate | `scripts/run_bench.py` |
| Rules-BoN | Our engine, four seeds, same selection score (ANCHOR's budget) | `scripts/run_bench.py` |
| Rules-BoN+L | As Rules-BoN, but half of the seeds use a name-based label set (input, bias and clock nets with fan-out ≥ 3) | `scripts/run_bench.py` |

For a fair visual comparison, Weave and ELK drawings receive LTspice-style junction dots and one name label per port
net where space allows (`src/n2s/baselines/annotate.py`); every such edit is re-verified.

## 5. Repository structure

```
Netlist2Schematic/
├── README.md                 this document
├── THIRD_PARTY.md            third-party code, data and tools: sources, pinned commits, licenses
├── RESEARCH_BRIEF.md         original problem statement and constraints
├── CLAUDE.md                 project state and operating notes for the AI research assistant
├── requirements.txt          pinned Python dependencies of the experiment environment
├── src/n2s/                  implementation (Section 4); baselines in src/n2s/baselines/
├── scripts/                  experiment drivers, evaluation, analysis, export and launch scripts
│   └── server/               helper scripts used on the experiment server during round 2
├── tests/                    regression tests (test_round2_fixes.py, test_eeschematic_offline.py), smoke and debug tools
├── data/                     benchmark source data (see data/README.md)
├── cache/                    LLM response cache (archive) and token/cost ledger (see cache/README.md)
├── examples/                 example gallery and every experiment output (Section 10)
├── results/                  aggregate result tables and statistics; results/logs/ = run logs of round 2
├── figures/                  figure generators and the method-overview drawing
├── paper/                    LaTeX sources, tables, figures and the compiled PDF
├── human_study/              blinded pairwise-preference study for human raters
├── idea-stage/               literature survey, idea report and round-0 idea review
├── refine-logs/              experiment plan, reviews, pre-registered selection, paper plan
└── .aris/tools/              helper tools of the ARIS research workflow
```

## 6. Benchmarks and data

| Benchmark | Circuits | Description | Selector (`--set`) |
|---|---|---|---|
| AG-dev | 107 | AnalogGenie topologies without sub-circuit instances: 30 each with ≤ 10 (S), 11–25 (M) and 26–45 (L) devices, plus all 17 with 46–72 devices (XL). Used for development; tiers S–L for the configuration choice | `ag_main` (`ag_main_sl`, `ag_main_xl`) |
| AG-test | 90 | Further AnalogGenie circuits (30 per tier S–L), drawn with a different seed, disjoint from AG-dev; evaluation only | `ag_test` |
| ALIGN | 33 (21 core) | Example designs of the ALIGN layout flow (OTAs, comparators, equalizer, VGAs, switched-capacitor filter and converter, ring oscillator; up to 156 devices). *Core* = designs with ≥ 6 devices, one per isomorphism class | `align_main` |
| Circuits-LTSpice | 52 | Distinct human-drawn LTspice circuits using only basic symbols; netlists are extracted from the drawings, which serve as human references | `ltspice` |
| Anonymized | 45 + 45 | First 15 circuits per tier S–L of AG-dev and of AG-test, with every net renamed `n1, n2, …` (ground `0`) and device lines shuffled | `anon`, `anon_test` |
| Ablation subset | 45 | First 15 circuits per tier S–L of AG-dev | `ag_abl` |

In total there are 372 benchmark netlists. The source files are in [`data/raw/`](data/README.md):

* `analoggenie.jsonl`: AnalogGenie descriptions and netlists, as distributed in the Masala-CHAI repository.
* `align_examples/`: ALIGN-public example netlists.
* `circuits_ltspice/`: the Circuits-LTSpice drawings.

The benchmark samples are drawn deterministically by `src/n2s/datasets.py` and `scripts/run_bench.py:load_set`. The
exact input netlist of every benchmark circuit is also exported to
[`examples/all_outputs_round2/netlists/`](examples/all_outputs_round2/netlists/).

## 7. Installation and configuration

### 7.1 Experiment environment

The reported experiments ran on the following machine and software:

| Item | Value |
|---|---|
| Machine | Ubuntu 20.04.6 LTS (Linux 5.15), Intel Xeon Silver 4210 (40 threads); no GPU needed |
| Python | 3.11.17 in a conda environment `n2s` |
| Python packages | see [`requirements.txt`](requirements.txt): OR-Tools 9.15, NetworkX 3.6, NumPy 2.4, SciPy 1.17, pandas 3.0, Matplotlib 3.11, CairoSVG 2.9, Pillow 12.3 |
| Node.js | v22.20.0; elkjs 0.9.3, used by the ELK baseline |
| Weave | official CLI, commit `31532c9`; Weave baseline only |
| draw.io desktop | 31.7.0 (AppImage), run headless through `xvfb-run`, for PNG/PDF export of figures and the gallery |
| LaTeX | TeX Live (pdfTeX, `latexmk`), for the paper |

### 7.2 Python environment

```bash
conda create -n n2s python=3.11 -y
conda activate n2s
pip install -r requirements.txt
export PYTHONPATH=$PWD/src        # the scripts also add src/ to sys.path themselves
```

### 7.3 LLM access

The LLM client (`src/n2s/llm.py`) calls an OpenAI-compatible chat-completions endpoint for Claude, GPT and Grok
models, and the DeepSeek API for DeepSeek models. Credentials are read from environment variables, or from
`~/.n2s_env` (one `KEY=VALUE` per line; restrict access with `chmod 600`). **API keys must never be committed.**

```bash
export OPENAI_BASE_URL=https://<openai-compatible-endpoint>/v1
export OPENAI_API_KEY=<key>
export DEEPSEEK_API_KEY=<key>          # only for the DeepSeek backbone
export N2S_CACHE=/path/to/cache/llm    # response cache directory (Section 9)
export N2S_LEDGER=/path/to/cache/llm_ledger.jsonl
```

### 7.4 Machine-specific paths

The code was developed for the experiment server. A few absolute paths are module-level constants and must be
adjusted on another machine:

| Constant | File | Purpose |
|---|---|---|
| `DATA` | `src/n2s/datasets.py` | root of the data directory; the benchmarks are read from `DATA/raw/` |
| `CACHE_DIR`, `LEDGER` | `src/n2s/llm.py` | defaults for `N2S_CACHE` and `N2S_LEDGER` |
| `WEAVE_DIR` | `src/n2s/baselines/weave.py` | Weave CLI directory (Weave baseline) |
| elkjs path | `scripts/elk_layout.js` | location of `elk.bundled.js` (ELK baseline) |
| `DRAWIO` | `src/n2s/render.py` | draw.io binary; used only if CairoSVG is unavailable |
| `PY=` | `scripts/launch_*.sh` | Python interpreter of the conda environment |

The launch scripts expect to run from a code checkout (`dev/`) whose parent directory holds `runs/`, `logs/`,
`results_v2/` and `cache/`.

### 7.5 Further environment variables

| Variable | Effect |
|---|---|
| `N2S_CPSAT_DET` | `1` (default): deterministic CP-SAT search |
| `N2S_CPSAT_WORKERS` | CP-SAT worker threads (2 in all reported runs) |
| `N2S_SEED_OFFSET` | `k` selects a disjoint block of placement seeds and LLM sample indices (independent repeats); artifacts get the suffix `__s<k>` |
| `N2S_ABL` | component ablations: `nosym`, `norrr`, `noflip`, `noislands`, `norails`, `noblocks`, `nocap`, `nohint`, and `declports` (alternative label rule for anonymized netlists) |
| `N2S_DROP` | drop the listed intent keys (diagnostics) |

## 8. Usage

### 8.1 Converting a single netlist

Current R3b strong no-LLM search (set `PYTHONPATH=src:.` on Linux or `src;.` on Windows):

```python
from pathlib import Path
from n2s.netlist import parse_top
from n2s.search import run_arrangement
from n2s.selection_quality import filter_candidates
from probe.m3.unique_search import UniqueBudget

c = parse_top(Path("input.sp").read_text(), "cell", profile="r3", title=False)
row = run_arrangement(
    {"id": "local_cell", "source": "local", "caption": None, "circuit": c},
    method="anchor_v3_twinE", seed_block=0,
    unique_budget=UniqueBudget(target=24, max_attempts=256, max_seconds=900),
    selection_filter=filter_candidates, artifact_stem="work/cell",
)
print(row["verified"], row["visible_full"], row["n_unique"], row["budget_status"])
```

This writes the raw drawing, actual-file certificate/candidate traces and separately verified display copy.
The display copy names the internal nodes (round 4): nodes with three or more pins get a wired name label at a
branch point, every other unnamed internal net gets its netlist name as a blue italic text beside its own wire
(`n2s.net_annotations`). The names carry no connectivity, and `python -m n2s.cli reverify file.drawio --against
deck.sp` fails if a node name sits beside a wire of another net (`NetAnnotationMismatch`) or beside no wire
(`NetAnnotationDetached`). To name the nodes of any drawing:

```python
from n2s.drawio import read_drawio, to_drawio
from n2s.net_annotations import annotate_net_names
sch = read_drawio(Path("cell.drawio").read_text(), "cell")
print(annotate_net_names(sch))            # {'placed': {net: cell}, 'unplaced': [...], 'skipped_named': n}
Path("cell.named.drawio").write_text(to_drawio(sch), encoding="utf-8")
```
The API never silently calls a model. Use the frozen `prepare` → `plans` → `run` workflow in
`scripts/run_align_final.py` for model comparisons; an explicit plan record is supplied to the model arm.

**Historical R2 API below** (for the archived experiment, with profile `r2`):

```python
import sys; sys.path.insert(0, "src")
from pathlib import Path
from n2s.netlist import parse_netlist
from n2s.recognize import recognize
from n2s.agent import realize_intent
from n2s.drawio import to_drawio

c = parse_netlist(Path("examples/al_five_transistor_ota/netlist.sp").read_text(), name="ota5")
sch, ev = realize_intent(c, recognize(c), {}, seed=0)        # placement, routing and verification
Path("ota5.drawio").write_text(to_drawio(sch), encoding="utf-8")
print(ev["exact_strict"], ev["crossings"], ev["bends"])
```

Historical ANCHOR label-only configuration (one LLM call, four candidates, as `agent_labels` in `run_bench.py`):

```python
from n2s.agent import run_agent
from n2s.render import to_png

sch, ev, intent, log = run_agent(c, "claude-sonnet-5", n_samples=1, rounds=0, visual=False,
                                 render_fn=to_png, plan_seeds=3, keep=("label_nets",))
Path("ota5_anchor.drawio").write_text(to_drawio(sch), encoding="utf-8")
```

### 8.2 Historical round-2 benchmark runner

```bash
python scripts/run_bench.py --set ag_test --methods rules,rules_bon,agent_labels,weave,elk \
       --model claude-sonnet-5 --out ../runs/my_run --workers 8 --png
```

`run_bench.py` writes `results.jsonl` (one row of metrics per circuit and method) and `artifacts/`. Artifact names
follow the pattern `<circuit>__<method>__<model>[__s<k>]`, with the extensions `.drawio`, `.png`, `.intent.json`
(LLM intent and candidate log) and `.cands.json` (candidate pool of the controls). Weave's native `.asc` output is
also saved. Finished rows are skipped, so interrupted runs resume where they stopped.

| Method tag | Meaning |
|---|---|
| `agent_labels` | **ANCHOR**: the LLM decides the label nets; rules-based placement and routing; four candidates |
| `agent_roles`, `agent_seeds`, `agent_plan`, `agent_vis` | variants: roles + labels + symmetry; full intent; plan + default; plan + VLM critique (round-1 method) |
| `rules`, `rules_bon`, `rules_bonl` | no-LLM controls (Section 4.4) |
| `weave`, `elk`, `eeschematic`, `direct` | baselines |
| `human` | human LTspice drawing (Circuits-LTSpice only) |

### 8.3 VLM evaluations

`scripts/run_evals.py` evaluates the PNG artifacts of a run in two ways:

* **Visual round trip** (`--vrt-methods`, `--reader`): a VLM reads only the image and writes a netlist, which is
  scored by connection F1.
* **Blind pairwise preference** (`--pairs a:b,...`, `--judges`): a VLM compares two drawings, presented in both
  orders.

Results are appended to `evals.jsonl` in the run directory. The exact invocations used for the paper are in
`scripts/launch_v2_stage3.sh`.

### 8.4 Analysis, tables and figures

| Script | Purpose |
|---|---|
| `scripts/select_final.py` | applies the pre-registered selection rule to the development runs |
| `scripts/analyze_v2.py` | aggregates all round-2 runs into `RESULTS_v2.md` (tables T1–T11, paired statistics) |
| `scripts/make_tables_v2.py` | generates the LaTeX table bodies of the paper (no hand-typed numbers) |
| `scripts/rescore.py` | re-scores saved artifacts with the current extractor and metrics |
| `figures/make_figures.py`, `figures/make_pipeline.py` | paper figures (teaser panels exported by draw.io, scalability plot, method overview) |
| `scripts/make_gallery.py`, `scripts/export_outputs_v2.py` | example gallery and full export of all outputs |
| `scripts/make_human_study.py`, `scripts/analyze_human_study.py` | build the human-rater study and analyze returned answers |
| `scripts/analyze.py`, `scripts/export_outputs.py`, `scripts/paper_stats.py`, `scripts/stats.py`, `scripts/summarize.py`, `scripts/label_ablation.py` | round-1 analysis tools, kept for the round-1 outputs |

### 8.5 Tests

```bash
pytest -q tests/test_round2_fixes.py tests/test_eeschematic_offline.py
```

`test_round2_fixes.py` covers the round-2 corrections: node-name case folding, sub-circuit scoping, bulk connections
on declared supplies, port names, fallbacks, cross-process reproducibility, fair baseline rendering, and the
held-out bandgap case `ag2897`. The other files in `tests/` are smoke tests and debugging tools.

## 9. Reproducing the paper results

1. **Check out the final code.** Use tag `freeze-v2.1`. Tag `freeze-v2` holds the round-2 fixes; `freeze-v1` and
   `freeze-v1.1` hold round 1.
2. **Restore the LLM cache.** This replays every LLM response used in the paper without API access:
   ```bash
   mkdir -p ../cache && tar -xzf cache/llm_cache.tar.gz -C ../cache    # creates ../cache/llm/
   export N2S_CACHE=$PWD/../cache/llm N2S_LEDGER=$PWD/../cache/llm_ledger.jsonl
   ```
3. **Stage 1: development runs, baselines and controls.**
   ```bash
   bash scripts/launch_v2_stage1.sh
   ```
4. **Configuration choice.** Run `scripts/select_final.py` on `A3_dev`. The rule and its outcome are in
   [`refine-logs/SELECTION.md`](refine-logs/SELECTION.md); the result is `FINAL=agent_labels`.
5. **Stage 2: final configuration on all remaining benchmarks.** This stage runs the ablations, LLM backbones,
   independent repeats and isolated runtime measurement.
   ```bash
   FINAL=agent_labels bash scripts/launch_v2_stage2.sh
   ```
   For the paper, stage 2 was executed in three parts:
   * `launch_v2_stage2.sh`, blocks 1–2;
   * `launch_v2_stage2b.sh`, blocks 3–6, started without waiting for the slowest XL circuit;
   * `launch_v2_resume.sh`, which completed the remaining jobs after a server restart (finished rows are skipped).
6. **Stage 3: VLM evaluations.**
   ```bash
   bash scripts/launch_v2_stage3.sh
   ```
7. **Analysis and tables.** Run from the runs directory:
   ```bash
   python ../dev/scripts/analyze_v2.py --out ../results_v2
   python ../dev/scripts/make_tables_v2.py --out ../results_v2/tex
   ```

The run directories produced by these stages are listed in Section 10. Placement and routing are deterministic per
seed, so with the restored cache the drawings are reproduced exactly. Wall-clock times naturally vary.

## 10. Experiment outputs, logs and LLM records

* [`examples/all_outputs_round2/`](examples/all_outputs_round2/README.md) contains every output behind the paper's
  numbers: all drawings, metrics and VLM evaluations of the 24 round-2 run directories, plus all input netlists.

  | Run directory | Content |
  |---|---|
  | `A3_dev`, `A3_devxl`, `A3_devxl_final` | AG-dev: all configurations, controls and baselines |
  | `A3_test` | AG-test (held out), including VLM round trip and preference (`evals.jsonl`) |
  | `A3_align` | ALIGN |
  | `D3_lt` | Circuits-LTSpice, including judge validation against the human drawings |
  | `E3_anon*` | anonymized netlists, with both label rules |
  | `C3_abl_*` | component and prompt ablations |
  | `B3_backbones*` | LLM backbones |
  | `R3_*` | independent repeats |
  | `T3_time` | isolated runtime |

* [`examples/`](examples/README.md): a curated gallery of nine circuits (held-out AnalogGenie, ALIGN and
  Circuits-LTSpice) with ANCHOR, Weave and ELK drawings and their metrics.
* [`examples/all_outputs/`](examples/all_outputs/README.md) and [`examples/round1_gallery/`](examples/round1_gallery/README.md):
  outputs of the first development round (code tag `freeze-v1.1`). They are superseded and kept for traceability.
* [`results/RESULTS_v2.md`](results/RESULTS_v2.md) holds the final tables. `RESULTS_v2_stage1.md` is the stage-1
  snapshot used for the selection. `RESULTS.md` and `PAPER_STATS.txt` belong to round 1.
* [`results/logs/`](results/logs/README.md): console logs of all round-2 runs and evaluations.
* [`cache/`](cache/README.md) holds the LLM records:
  * `llm_cache.tar.gz`: every cached LLM response.
  * `llm_ledger.jsonl`: model, tokens, latency and estimated cost of every LLM call made by the project.

## 11. Paper

`paper/main.tex` uses the IEEE conference template (`IEEEtran`) of the DAC 2027 Research Track: 6 pages of content
plus 1 page of references, double-blind. Its sections are in `paper/sections/`. The table bodies in
`paper/tables/tab_*.tex` are generated by `scripts/make_tables_v2.py`, the figures in `paper/figs/` by `figures/`,
and the bibliography is `paper/refs.bib` (every entry verified against its source).

Build:

```bash
cd paper && latexmk -pdf main.tex
```

The PDF metadata is anonymized: no creation date, producer banner or trailer ID. The macro `\tbd{}` marks numbers
still to be confirmed and must not occur in the submitted version. `sections/experiments.tex`,
`tables/main_rows.tex`, `tables/ablation_rows.tex` and the `teaser_agent_vis`, `teaser_elk` and `teaser_rulesbon`
figures are from round 1. `main.tex` no longer includes them.

## 12. Research process and reviews

The project follows the ARIS workflow ([Auto-claude-code-research-in-sleep](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)):
idea discovery, then experiments, then an automated review loop, then paper writing. The AI executor and reviewers
are Claude models.

| Stage | Records |
|---|---|
| Problem statement | [`RESEARCH_BRIEF.md`](RESEARCH_BRIEF.md) |
| Literature survey and idea selection; round-0 idea review (Claude Fable 5.1) | [`idea-stage/`](idea-stage/) |
| Experiment plan | [`refine-logs/EXPERIMENT_PLAN.md`](refine-logs/EXPERIMENT_PLAN.md) |
| Round-1 review: reviewer panel, claim audit and compliance check; resulting fix plan | [`refine-logs/REVIEW_round1_reports.json`](refine-logs/REVIEW_round1_reports.json), [`refine-logs/REVIEW_round1_plan.md`](refine-logs/REVIEW_round1_plan.md) |
| Code review of the round-2 fixes | [`refine-logs/CODE_REVIEW_round2.json`](refine-logs/CODE_REVIEW_round2.json) |
| Pre-registered configuration choice and result | [`refine-logs/SELECTION.md`](refine-logs/SELECTION.md), [`refine-logs/SELECTION_RESULT.txt`](refine-logs/SELECTION_RESULT.txt) |
| Paper plan (round 2) | [`refine-logs/PAPER_PLAN_round2.md`](refine-logs/PAPER_PLAN_round2.md) |
| Round-2 review (in progress; reviewers: Claude Opus 5.5) | to be added to `refine-logs/` |

The response to the round-1 review is summarized in the paper plan. Its main changes were held-out evaluation, the
pre-registered configuration choice, matched-budget and label controls, fair baseline rendering, deterministic
placement and routing, independent repeats, isolated runtime and judge validation.

## 13. Infrastructure and synchronization

The project is kept in three synchronized places:

| Place | Role |
|---|---|
| Local working copy | Hub for editing and committing |
| GitHub (private, remote `origin`) | Shared copy |
| Experiment server (remote `server`) | All experiments run here. Contents: a repository that accepts pushes into its checked-out branch (`receive.denyCurrentBranch=updateInstead`); a development checkout `dev/` updated with `scripts/sync.sh`; and the run, log, cache, data and tool directories next to them |

The three copies are kept at the same commit. Outputs produced on the server are exported into `examples/` (Section
10) and committed from the local copy.

## 14. Third-party components

[`THIRD_PARTY.md`](THIRD_PARTY.md) lists every external repository, dataset and tool with its URL, pinned commit or
version, and license. In brief:

| Component | Use |
|---|---|
| AnalogGenie (via Masala-CHAI) | data |
| ALIGN-public | data |
| Circuits-LTSpice | data |
| Weave | baseline |
| ELK / elkjs | baseline |
| EEschematic | baseline; prompts in `src/n2s/baselines/eeschematic_assets/` with their MIT license |
| draw.io | export |
| OR-Tools | placement solver |
| ARIS | research workflow |

Some datasets carry no explicit license. Their redistribution rights must be checked before this repository, or any
artifact derived from it, is made public.

## 15. Material not included in this repository

| Material | Reason / location |
|---|---|
| API keys (`.env`, `~/.n2s_env`) | secrets; never committed |
| Clones of third-party repositories, the draw.io AppImage (147 MB, above GitHub's file-size limit) | referenced by URL, commit and checksum in `THIRD_PARTY.md` |
| Superseded and pilot runs, smoke tests and sanity checks (≈ 320 MB); their logs; transfer bundles | not needed to reproduce the reported results; kept on the experiment server (`runs/`) and in a local archive |
| Development scratch files (early renders, ad-hoc probes such as `scripts/_api_probe*.py`) | trivial; kept locally |
| Working files of the automated research sessions (ad-hoc analysis scripts, workflow transcripts) | kept locally |

## 16. Limitations and open items

* **Current model conclusion.** The completed `formal_v4` comparison shows a small J benefit (4/19/1 paired
  wins/ties/losses) with higher bend count; extra no-model search can match or exceed model outcomes. This is
  neither general superiority nor professional comprehension evidence. Interrupted trials, earlier repairs,
  development runs and historical R2 tables are excluded from its primary table.
* **Native scope.** Independent xschem/Netgen/ngspice checks use explicit level-1 models. Real PDK validation and
  actual Virtuoso execution remain pending; raw symbolic-hierarchy Netgen compatibility remains limited.
* **Readability.** Strict preservation and visibility are separate. The full VCO is verified and visible but its
  macro pages remain wide; no optimal placement or professional comprehension benefit is established.
* **Human study.** It is prepared but needs at least five raters ([`human_study/README.md`](human_study/README.md)).
  Until then the paper reports VLM-based readability only.
* **Paper review.** The paper is in its second round of internal review, and the resulting revisions are pending.
* **Absolute paths.** The code contains absolute paths of the experiment server (Section 7.4).
* **Licensing.** The third-party data licensing must be resolved before any public release.

## 17. Citation and license

The paper is under double-blind preparation, and citation information will be added after the review period. A
license for the code in this repository has not yet been chosen; until then all rights are reserved by the authors.
Third-party components remain under their own licenses (`THIRD_PARTY.md`).
