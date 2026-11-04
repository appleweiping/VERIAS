# Claude branch migration and history audit

Read-only audit on 2026-11-04. Actual model: gpt-6.1-sol. Same-family review; historical acceptance claims remain provisional. No checkout, merge, reset, source edit, ref update, fetch, or other Git mutation was performed by this reviewer. Parent fetched the remote refs before inspection. This audit did not repeat the completed ngspice or presentation campaign.

## Conclusion

**The discovered Claude branch is advanced relative to main, but parallel to the current GPT continuation. It contains substantial unmigrated work.** The current GPT checkout is not the latest Claude development line. Preserve both histories and inspect/integrate selected work; do not replace the GPT checkout wholesale or describe the Claude work as already migrated.

| Reference | Exact commit | Relationship |
|---|---|---|
| `origin/main` | `3e9bdd54d6757851122bb9365990a87f4333b502` | Common base |
| `origin/claude/stoic-goodall-lxvczv` | `6500929526dac6924d11de2425cdc0eb2f6342cd` | 99 commits after main |
| `gpt/align-review-open-pdk-20261104` / local `work` | `09d4ca21e6f19c2f122e9ee874fced20f59b2e36` | Separate 16 commits after main |

`git merge-base main Claude` and `git merge-base Claude GPT` both identify main's commit above. `git rev-list --left-right --count main...Claude` = **0 / 99**; `Claude...GPT` = **99 / 16**. Thus neither tip contains the other. `git cherry GPT Claude` returns **99 `+`**, zero patch-equivalent commits; this is a patch comparison, not proof that independently implemented ideas never overlap. No local `main` head exists in the inspected checkout; “main” here means `origin/main`.

Timing note: the inventories compare immutable tips named above, not the live index. At the initial read the working tree was clean at GPT tip. A final read-only status check showed a concurrent merge in progress, with newly staged Claude paths and unresolved shared files. This reviewer did not initiate or resolve that merge. Consequently, “absent from GPT” means absent from commit `09d4ca21`, not absent from the subsequently changing working tree.

Current `AGENTS.md` was read. Its instructions preserve source evidence, frozen R2 behavior, actual saved/native validation, and separate image/readability/numerical obligations. The branch's historical `CLAUDE.md` instead points to round 7; the current GPT `CLAUDE.md` still points to round 5. That documentation difference explains why main-only takeover notes missed the later line. The earlier takeover claim that only main was present must not be generalized to all prior Claude work.

## Exact scope and inventories

Main → Claude has **3,782 changed paths: 3,742 added, 40 modified**, no deletions with rename detection disabled. Among Claude paths changed from base, **3,741 are absent at GPT tip; 41 exist with different blob bytes; zero are byte-identical**. This does not mean zero conceptual overlap: both lines fix saved selection, singleton nets, label anchors, parameters, and native checks using different implementations.

Absent-at-GPT paths by top-level directory: `data` 150, `refine-logs` 15, `results` 3,526, `scripts` 28, `src` 6, `tests` 16.

Complete exact inventories (not abbreviated by result directory):

- [All 99 Claude commits, chronological, full SHA/date/subject](/workspace/n2s-cloud/claude-history-audit/claude-commits.txt).
- [Main → Claude name/status for every changed file](/workspace/n2s-cloud/claude-history-audit/main-to-claude-files.tsv).
- [Claude → GPT full name/status](/workspace/n2s-cloud/claude-history-audit/claude-to-gpt-files.tsv).
- [Every Claude added path absent in GPT](/workspace/n2s-cloud/claude-history-audit/claude-added-not-in-gpt.txt).
- [Every Claude changed path whose blob differs in GPT](/workspace/n2s-cloud/claude-history-audit/claude-modified-different-in-gpt.txt).
- [Identical migrated changed paths: empty](/workspace/n2s-cloud/claude-history-audit/claude-changes-identical-in-gpt.txt).

The inventories use immutable commit objects and explicit no-rename diff semantics. The reviewer copied relevant historical documents and small reports to [remote-documents](/workspace/n2s-cloud/claude-history-audit/remote-documents/) for review without a checkout. These are audit copies, not new current implementation or delivery artifacts.

## What Claude actually did after the shared base

### Round 5: 39-pair generation and two layout-review iterations

Commits `94b5e720` through `3a6b935a` add source preparation, a Spectre translator, generic ALIGN primitive admission, kept gate/OTA hierarchy, switch and multi-pin passive symbols, unused declared terminals, row rail buses, port direction conventions, selected-drawing preservation, saved-label anchor fixes, and native verification alignment. `refine-logs/round5/REVIEW_1.md` records causes C1–C13; `REVIEW_2.md` records the subsequent layout work. Official-image annotations and a layout-fidelity metric/gate are new evidence/tools.

Historical artifacts are **835 files** under `results/round5/`: three PPTs (`ALIGN_review_round5_v1.pptx`, `v2`, `v3`), baseline, three runs, three deliverable sets, and fidelity reports. They are absent from the GPT line's historical result namespace. They should be retained as historical artifacts, not substituted for the current audited 76-page GPT deck.

Source-contract difference matters: Claude's recipes explicitly use DUT-only decks, omit testbench sources, retain drawn loads/bias sources, and sometimes infer pins from the official drawing; generic primitive/model conventions admit all 39. GPT's current canonical preparation instead records 32 admitted/7 source blockers and preserves original/bench evidence separately. The historical 39/39 result does not by itself invalidate the current blockers or justify copying normalized inputs/registries unchanged.

### Round 6: 16 additional ALIGN pairs and generic ngspice checks

Commits `32dbdb46` through `308c23fe` extend the dataset from 39 to 55 pairs and add more cell-template, passive, switch, and topology conventions. The additional pairs are:

- Thirteen `prim_*`: `switch`, `dcl`, `dp`, `ccp_s`, `ccp`, `cm`, `cmfb`, `cmc`, `cmc_s`, `ls`, `dummy`, `dummy1`, `decap`.
- `cdb_lfa_comparator_clocked_alt`.
- `a2019_telescopic_ota_visio` and `a2019_telescopic_ota_virtuoso`.

`refine-logs/round6/PAIRS.md` and `scripts/r6_build_pairs.py` record source Git blobs/crops and version-specific template choices, including older template variants where modern bulk pins differ. These are valuable candidates for a separate admission/image audit. The dummy reference's ambiguous dotless crossing is explicitly recorded as “near,” rather than silently exact. Unlicensed Website screenshots and eight historical testbench images were investigated but not added; those investigations are also useful prior work.

There are **394 result files** under `results/round6/`, including a 59-slide deck, 55-pair run/deliverables, gate/fidelity reports and ngspice records. Historical handoff reports 55/55 certified/name-bound and equivalent, with 973/973 mutation outcomes. Those counts are archived claims rather than fresh replay in this audit.

**PDK limit, directly confirmed in source:** `scripts/r6_ngspice_check.py` says both sides receive generic level-1 MOS models, passive defaults, and deterministic factors for unresolved parameter text; it generates its own port-vector DC/AC bench. Therefore those numerical counts establish a diagnostic generic comparison, not original-PDK simulation. `scripts/r7_nsx/fetch_pdk.sh` installs xschem/netgen symbol/setup subsets and explicitly omits ngspice model libraries. This is immediately relevant to the new open-PDK work.

### Round 7: broad layout rules, NSX tooling, and a failed first generality test

Commits `5fe91009` through `65009295` add family-level placement rules behind `R7_FLAGS`, diagnostics C41–C66, and 16 new round-5/6/7 test files in total. New rules include mirror facing/reference placement, source-aware size comparison, series-current flow, replica stages, inverter-column layout, switched-capacitor ladders, Gilbert quads, passive chains, logic-loop/converging-path layout, bias blocks, consistent body-tied symbols, rail fallbacks, bounded search evaluation, and TG/channel-free-MOS exclusions.

`results/round7/gate_r7.md` actually contains 55 pair rows, mean DF 0.701→0.849, 30 improvements and zero drops beyond tolerance 0.02. This is an annotation-derived metric, not whole-reference pin equivalence or universal readability. The actual table includes a -0.02 DTSA change inside tolerance. The historical log also preserves failed g10 and explicitly reverts V4/V5; these were not universally successful fixes.

The **2,297 files** under `results/round7/` include ALIGN run/deliverables/PPT, ngspice/fidelity reports, a 52-slide NSX one-shot deck, 727 files in `nsx_test`, and 843 files in `nsx_test_after`. New locked markers/manifests record both freezes and both samples.

The NSX tooling is substantial reusable work: pinned symbol acquisition, mirrored design closures, independent sim/LVS netlisting, C-raw input construction, geometry annotations, actual xschem designer rendering, input/drawing correspondence checks, full/tiled review images, measured statistics, subprocess timeouts, and a sample driver. Its README contains stale early-development statements (“nothing under src changed,” “no commit/push”); interpret these as historical paragraphs, not the final branch state.

Exact historical outcomes must stay distinct:

| Evidence | Observed stored status |
|---|---|
| First freeze `dae82b50`; sample 1 = 51 cells | Committed one-shot reports exist |
| `nsx_test/STATS.json` | 44/51 ingested; 35 certified/reverified/name-bound; 35 generic ngspice equivalent; mutants **629/630**; independent C-raw/map-back 34; DF mean .438; `designer_quality_claim_allowed=false` |
| Sample 1 after fixes | Stored STATS: 46/51 ingested/certified/name-bound; Netgen 44; generic ngspice 46; independent C-raw/map-back 45; DF mean .432; `designer_quality_claim_allowed=false` |
| Mutation-count discrepancy | `GENERALITY_RESULTS.md` / handoff prose says **827/827**, but committed `nsx_test_after/STATS.json` says **825/827**. Preserve both; resolve from raw records before reporting success. |
| Second freeze `c5f16e71`; sample 2 = 49 cells | `r7_freeze2.json` and `r7_sample2.json` committed; tip says second run and sample-1 rerun were started |
| Sample-2 final results | **No `results/round7/nsx_test2` or `nsx_test_after2` paths are committed at 65009295.** The old `/tmp/claude-0` running-status note does not establish a live/current process or recoverable final output. |

Post-first-run defects/fixes worth reviewing include per-terminal D/S parameter swapping (`ad/as`, `pd/ps`, `nrd/nrs`), unresolved multiplicity preservation, bus-list splitting/deduplication, continuation-line ports, IHP RF primitive aliases, independent C-raw checks, and saved-render label alignment. The failed first generality test must not be relabeled as a successful new-source validation after later fixes.

**Important explicit open item P6:** the NSX README says original PDK X-called devices are converted to generic primitives, passive body pins may survive only as `n2s_b=` text, and drawings simulate only with generic models. It specifically identifies keeping original X form through the strict front end/PDK registry as future work. That is not already solved in Claude's branch. This fact was sent directly to the current open-PDK design agent.

## New source and script files absent from GPT

Six new source modules:

- `src/n2s/cell_symbols.py`
- `src/n2s/cell_template.py`
- `src/n2s/logic_template.py`
- `src/n2s/mirror_pairs.py`
- `src/n2s/sc_template.py`
- `src/n2s/spice/spectre.py`

Twenty-eight new script files (including README/patch artifacts):

- `scripts/align_pairs_inputs.py`
- `scripts/r5_annotation/grid.py`
- `scripts/r5_annotation/overlay.py`
- `scripts/r5_gate.py`
- `scripts/r5_layout_fidelity.py`
- `scripts/r5_make_review_deck.py`
- `scripts/r5_review_table.py`
- `scripts/r6_build_pairs.py`
- `scripts/r6_ngspice_check.py`
- `scripts/r7_nsx/README.md`
- `scripts/r7_nsx/annotate_from_sch.py`
- `scripts/r7_nsx/check_craw.py`
- `scripts/r7_nsx/diag_rungs.py`
- `scripts/r7_nsx/draw_r7.py`
- `scripts/r7_nsx/fetch_pdk.sh`
- `scripts/r7_nsx/layout_fidelity.py`
- `scripts/r7_nsx/make_deck.py`
- `scripts/r7_nsx/make_inputs.py`
- `scripts/r7_nsx/mirror_cells.py`
- `scripts/r7_nsx/netlist_cells.py`
- `scripts/r7_nsx/ngspice_diag.py`
- `scripts/r7_nsx/r6_ngspice_check.proposed.patch`
- `scripts/r7_nsx/r7common.py`
- `scripts/r7_nsx/render_sch.py`
- `scripts/r7_nsx/results_stats.py`
- `scripts/r7_nsx/review_tiles.py`
- `scripts/r7_nsx/run_sample.sh`
- `scripts/r7_nsx/summarize.py`

Existing code/script paths changed on Claude and different at GPT:

- `probe/m3/_vendor/common_I6r.py`
- `probe/m3/_vendor/proto_I6.py`
- `probe/m3/config.py`
- `probe/m3/context.py`
- `probe/m3/designer_search.py`
- `probe/m3/drawing.py`
- `probe/m3/hierarchy.py`
- `probe/m3/place.py`
- `probe/m3/roles.py`
- `probe/m3/search.py`
- `probe/m3/unique_search.py`
- `scripts/oracles/netgen_lvs.py`
- `scripts/r4_export_deliverables.py`
- `scripts/r4_native_lvs.py`
- `scripts/r4_run_designer.py`
- `src/n2s/binding.py`
- `src/n2s/config.py`
- `src/n2s/datasets.py`
- `src/n2s/designer_fidelity.py`
- `src/n2s/designer_objective.py`
- `src/n2s/display.py`
- `src/n2s/drawio.py`
- `src/n2s/eda/spice_out.py`
- `src/n2s/eda/xschem.py`
- `src/n2s/extract.py`
- `src/n2s/intent.py`
- `src/n2s/metrics.py`
- `src/n2s/netlist.py`
- `src/n2s/place.py`
- `src/n2s/realize.py`
- `src/n2s/render.py`
- `src/n2s/reverify.py`
- `src/n2s/route.py`
- `src/n2s/spice/grammar.py`
- `src/n2s/symbols.py`
- `src/n2s/wpi/pdk.py`

The exhaustive file inventories above additionally include data, annotations, all 16 tests and all 3,526 result paths absent from GPT.

## Migration recommendation

1. **Retain the Claude remote ref and both parallel commit histories as separate authoritative histories.** The parent already fetched it. Do not reset/switch the current GPT branch to Claude or treat newer round numbers as automatic acceptance.
2. **First bring forward history and evidence visibility:** summarize rounds 5–7 and link historical decks, annotations, results, failed gates, freezes, the failed NSX one-shot, mutation discrepancy, and missing sample-2 completion. Correct main-only takeover claims. Keep historical artifacts namespaced; do not overwrite the current audited 39-pair source manifest or current delivery evidence.
3. **Audit the 16 additional pairs for current admission and exact source/image scope**, preserving their original blobs and crop/version provenance. This can extend user review with simple/medium cases without discarding the existing 39. Their historical “exact” annotation is evidence to review, not automatic current acceptance.
4. **Port framework changes in bounded feature groups**, starting with reusable cell symbols/templates, safe rail/placement conventions, mirror/replica rules, and bus/terminal-parameter correctness. Compare with GPT equivalents before porting duplicated fixes. Re-run relevant current source-preservation, saved/native, mutation and frozen-R2 checks only when implementation is actually undertaken.
5. **Reuse NSX infrastructure deliberately**, not as a request to restart a campaign. Preserve locked-frame/sample rules and distinguish development, first one-shot, post-fix reruns, and missing second-sample outcomes. Recover uncommitted old-cloud artifacts only if separately available; they are not proven recoverable from Git.
6. **For real open-PDK work, extend the currently approved contract.** Reuse pinned symbol/library provenance and independent checking ideas, but retain actual PDK opaque X/model identity, real pin geometry and simulation-mode netlists. Do not transplant generic-model defaults, unresolved-value text factors, inferred boundaries, or property filtering as original-PDK acceptance.
7. **Avoid an unreviewed bulk merge.** Forty-one changed paths diverge, including shared verification, realization, parser and export code. Whole-file replacement could lose GPT's fail-closed incomplete-simulation checks, saved-artifact provenance, explicit admission blockers, canonical aliases, immutable-source handling and review scope. Current GPT evidence remains valid for its frozen commit and cannot automatically validate the Claude or combined framework.

This is a historical/migration inventory, not a code correctness endorsement of all 99 commits. No old experiments were rerun. No paper work was resumed. A valuable, much larger Claude continuation was found; preserving it and selectively reviewing it is necessary to understand all available prior work.
