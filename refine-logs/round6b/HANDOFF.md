# Round 6b handoff (dev-only readability, open defects, one framework)

Taking over? Read this file, then `LOG.md` (dated facts) in this folder. Round 6 (`refine-logs/round6/HANDOFF.md`)
is the base; its test results stay as they are (round-6 code); round 6b re-runs everything under one new code version.

## 1. The user's request (2026-11-08, verbatim)
"先在dev上解决复杂图的可读性问题和已有问题和缺陷，先别急着写ppt和paper这个留到framework和实验都做完善再说，然后也不用做内部对比吧，
就是什么意思现在是提供了不用api和用api的framework吗，如果能同时改进这两个framework，并且让他们成为一个framework"

Reading:
- Readability of complex drawings and the known defects are fixed on the DEV split first; the test split stays locked
  until one final run.
- PPT and paper wait until framework and experiments are complete.
- No subscription-vs-API comparison.
- The "two frameworks" (batch loop vs interactive Claude Code + CLI) become ONE framework.

The overall goal of round 6 (verbatim in round-6 handoff §1) still governs.

### 1b. The user's direction of 2026-11-08 (later the same day, verbatim)
"我要交代的还有一点就是，如果说你跑出来比方说在多个benchmark都不是sota，就需要升级我们的framework，你可以多弄几个component，然后也不是说
component效果在一个数据集或者一类电路上差了就要删去了，总体performance设计出来超过其他顶会baseline就行，尽量sota。继续推进目标。然后你别在论文里写
跟我们原来设计的版本比了，不要有内部的baseline，baseline就是performance我们的framework对比用的就是外部基线，外部的这些framework，那几个近期顶会的
framework。继续推进目标，你最要保证的就是你的framework能直接画出netlist背后所对应的官方图，这个是最实际的价值。"

Reading:
- The primary target is reproducing the official drawing behind each netlist (structure agreement with the reference:
  DF and its terms, plus exactness and readability).
- If not SOTA across benchmarks, strengthen the framework with more components; a component weak on one dataset or
  circuit class may stay if the overall result beats the external baselines.
- The paper compares only against EXTERNAL published frameworks (EEschematic 2025, Weave 2026 / ELK layered, LLM
  direct editor scripting, ...); no internal versions or internal baselines in the paper (ablations of our own
  components may still be reported as ablations, not as baselines).

## 2. Environment
- Run `source scripts/env_local.sh` in the same shell before any python. It sets xschem/netgen/PYTHONHASHSEED; the
  bench runner refuses to start without it.
- Model: `claude -p` (Opus 5.5, subscription) through the `claude-code-opus` profile. API providers are tested with
  scripted and request-body tests only (no purchase).
- Dev runs live under `runs/r6b_dev/` (gitignored):
  - **Engine-only stages** replay the round-6 dev replies: `runs/r6b_dev/run_stage.sh STAGE ARMS` (cache `runs/r6_dev_final/model_cache`, read-only).
  - **Live runs**: `runs/r6b_dev/run_live.sh RUN ARMS [--ids ...]`.
- Metrics and gates (always re-score the baseline with the current checker):
  - `scripts/r6b_metrics.py --run R --arms A --split dev --out results/r6b/X.jsonl`
  - `scripts/r6b_gate.py --base B --new N --arm A`
- Visual audit:
  1. Build batches: `scripts/r6b_audit_batches.py --before RUN:ARM --after RUN:ARM --out results/r6b/audit/NAME/batches.json`.
  2. Run the workflow `scripts/workflows/r6b_visual_audit.js` with args `{batch_file, n_batches}`.
  3. Aggregate: `scripts/r6b_audit_aggregate.py`.

## 3. Architecture after round 6b (one framework)
- **Model layer** `n2s.model`: providers claude_code / anthropic / openai_compat / scripted. Native tool calling
  (ToolSpec / ToolCall / ToolResult), replay cache and ledger. `ClaudeCodeClient.run_agent` runs a headless
  `claude -p` with an MCP config.
- **Editor layer** `n2s.xs`: house writer (device text at the engine's box, label font), Tcl build and helpers
  (`n2s_flip_at`), verify, render, read (in-memory symbols).
- **Engineering layer** `n2s.engineer`:
  - `workbench.py`: the tools (brief, rules, draw_plan, apply_ops, show, status, finalize, get_drawing / set_drawing
    for script finishing (v4), expert edit_tcl), the
    budget, `tools.jsonl`, and `Job` (an on-disk job; hierarchical decks are drawn cell by cell).
  - `ops.py`: plan operations and saved-drawing operations.
  - `feedback.py`: one version text shared by every driver.
  - Drivers:
    - fixed loop `loop.run` (the arms; the driver of record for experiments);
    - `agent.py`: API tool loop, cell_runner, and Claude Code headless over MCP;
    - `mcp_server.py` (stdio, `.mcp.json` server "n2s");
    - the CLI (`python -m n2s.engineer ...`).
  - `SKILL.md` is generated from `prompts.py` (`python -m n2s.engineer skill --write`).
- **Parity:** the fixed loop and the API agent, given the same plan and operations, produce byte-identical
  versions (`tests/round6b/test_agent_parity.py`).

## 4. Status (see LOG.md for numbers)
- **2026-11-16 14:15 UTC: STOPPED by the subscription's WEEKLY limit (resets 2026-11-21 21:00 UTC).** Round 6c
  (compactness, the judges' main complaint) is in progress:
  - code: `src/n2s/compact.py` (band compaction, exact, tested in tests/round6b/test_r6c_compact.py), Workbench tool
    `compact`, loop option `compact` (before/after finishing + area target in the finishing prompt), dev arm
    `plan_ex_p3f3c`; snapshot .claude/worktrees/v5dev (commit with the compaction code).
  - dev run runs/r6b_v4dev/f3c stopped at 11/24 (all exact; STOPPED_USAGE_LIMIT; remove it and re-run the same
    command - finished jobs are skipped): on the 4 pairs scored so far area/device -22 % at equal DF (too few to judge).
  - test4 (third fresh split, 47 pairs, data/r6_bench/TEST4_SELECTION.json, folders built) - NO annotation yet: the
    six annotation agents died on the limit (prompts: scratchpad t4_prompt_b1..6, same brief as test3 + "missing
    supply net"). Nobody has looked at test4 drawings.
  - Component verdicts (pooled test2 + test3, results/r6b/components_pooled.json; offline selection study on 87
    dev circuits, results/r6b/selection_study_dev.json, scripts/r6c_selection_study.py): plan, loop (warnings), house
    rules (warnings), finishing (audit) useful; sampling borderline; exemplars / brief / picture not shown; consensus
    FAILED -> v5 selects by house score. v5 arms defined in loop.py (v5, v5_noex, v5_nobrief, v5_norules, v5_noimg,
    v5_nocompact; derived v5_noloop / v5_first / v5_nofinish in r6_reselect.py).
  - Resume order: finish the f3c dev run -> blind audits vs direct_loop and vs plan_ex_p3f3 (24 dev pairs) -> if
    better: add test3 to the exemplar pool (r6b_build_exemplars SPLITS), check v5 end to end on a few dev pairs, freeze, test4
    annotation + verification + rebuild, `bash scripts/r6b_test3.sh`-style run on test4 (v5, ablations incl.
    derived w/o compaction, externals), finalize, tables, audits, deck, paper.
- **2026-11-16 (morning): v4 frozen (d46757d, local tag r6b-v4-final; snapshot .claude/worktrees/v4final) and run once
  on test3 (runs/r6b_test3; results/r6b/test3; paper tables paper/r6b/tables).** 47/47 exact; DF .696 vs Script+L
  .700 (-.003 [-.037, +.029], parity), Script .657 (+.040 [-.018, +.108]), EEschematic 3/47, ELK .22, engine alone .49
  (LLM +.205). Warnings 0.7 (Script+L 1.2), crossings 1.5 (1.1), cost $1.64 vs $0.95. Groups: ahead on amplifiers,
  comparators, power, hierarchical, Image2Net; behind on RF (.51 vs .66) and 2 current mirrors. Blind audit vs
  Script+L: official 14/7/26, readable 15/7/25, accepted 31 vs 32. Finishing (finished vs unfinished): 25/19/3,
  35/9/3, accepted 43 vs 23. Ablations: loop +.013, house rules +.020 (warnings 2.4 without), finishing 0 DF; the
  rest within noise. One usage-limit stop (02:55-04:30 UTC, 15 jobs moved to runs/r6b_test3/_ratelimited_0258 and
  re-run; no finished session carries a limit message). Decks: results/r6b/deck/review_deck_test3.pptx,
  review_deck_test3_finishing.pptx. Validation run of v4 on test2 (runs/r6b_test2, arm v4; externals from the v2
  run, baseline code unchanged) for a split with 10 complex circuits.
- **Validation (test2, v4 only; results/r6b/test2_v4):** 48/48 exact; DF .688 vs Script+L .652 (+.037 [+.006, +.070]),
  Script .624 (+.064 [+.011, +.132]); complex .61 vs .54. Audit vs Script+L: official 12/7/29, readable 14/7/27,
  accepted 25 vs 27 (v2 on the same split: 17 vs 33).
- **Open:** presentation spacing (judges' main complaint: empty areas / stretched layouts, label stubs, detours);
  RF signal-flow figures; few complex circuits in test3; Virtuoso import unvalidated (no environment).
- **2026-11-16 (night): v3 + v4 on development data; test3 ready.**
  - **v3 presentation (merged):** ports wired to their nets (no standalone edge pins joined by labels), outer-band
    routing variants (no wire loops around the drawing), house checks v4 (floating port = warning, wired interior
    port = info) steering the choice among the engine's variants (so the house-rules ablation also removes that
    choice). Dev check on the same pinned first plans (results/r6b/v3dev): DF .730 vs .729, warnings 3.61 -> 2.08;
    blind audit v3 vs v2 17-3-4 on both criteria (24 pairs, judges agree 88-100 %); but v3 (one plan, no loop) vs
    direct_loop still 8-2-14 (official) / 5-3-16 (readable), mostly medium circuits.
  - **v4 = v3 + script finishing (merged, commit 3f01034; run snapshot .claude/worktrees/v4run):** the delivered
    engine drawing is written in the editor drawing format (llm_direct.from_schematic: pin-exact mirroring, glyphs
    by pin point, labels by connection point, wires with their nets), the model revises it like a designer finishing
    a drawing by hand (up to 2 rounds, picture + electrical + house checks each time), every revision is built,
    re-opened, re-netlisted and verified; the last exact one is delivered (origin 'finish', delivered by name only).
    Workbench tools get_drawing / set_drawing = CLI `drawing` / `setdrawing` = MCP tools = the loop's step. Round
    trip of the 24 audit pairs' engine drawings: all exact. Dev check running: runs/r6b_v4dev/f (arm plan_ex_p3f,
    cache runs/r6b_v4dev/cache in mode replay_plan), then blind audits vs direct_loop and vs p3.
  - **test3 (fresh split, final test):** 47 pairs (scripts/r6b_test2_select.py --tag test3; AnalogGenie 33,
    Image2Net 14; amplifier 14, oscillator 7, RF 7, comparator 6, power 6, hierarchical 4, mirror 2, SC 1; medium
    31 / simple 13 / complex 3 - few complex candidates were left after test2). 18 candidates rejected by the drawing
    review as broken or mismatched source netlists (reasons in TEST3_SELECTION.json), replaced in rank order; the
    complex-oscillator stratum ran out (47, not 48). Every annotation re-checked by an independent verifier
    (TEST3_VERIFICATION.json: 11 fixes in 8 pairs, no name swap). test2 is now validation data (its audit drove v3)
    and joins the exemplar pool (164 drawings).
  - **Next:** decide v4 on the dev audits; freeze; `bash scripts/r6b_test3.sh` (edit the arm list to v4 if adopted);
    `M=v4 R=runs/r6b_test3 OUT=results/r6b/test3 SPLIT=test3 bash scripts/r6b_finalize_v2.sh`; tables with
    `--method v4`; blind audit vs the strongest external; test3 deck; paper (test2 = validation, test3 = final).
- **2026-11-15 evening: v2 frozen (commit be248da, local tag r6b-v2-final, code t10d5a770ec1d) and run once on
  test2 (runs/r6b_test2; results/r6b/test2; paper tables paper/r6b/tables).** Ours (v2) 48/48 exact, DF_all .682;
  direct_loop .652 (+.031 [+.001, +.060]); direct .624 (+.058 [+.003, +.124]); EEschematic 4/48 (.065); ELK .187;
  engine alone .515. Ablations (ours minus variant): loop -.003 (warnings 2.8 -> 1.9), consensus vs house pick
  +.012, samples+consensus vs first plan +.021, exemplars +.018, brief +.023, picture +.003, house rules -.001
  (each within its CI); LLM vs engine +.167 [+.113, +.227]. Groups: ahead on complex (+.08), medium (+.03),
  comparators, SC, oscillators, RF, hierarchical; behind on current mirrors, power, filters (3-5 circuits each).
  Decks: results/r6b/deck/review_deck_test2.pptx, review_deck_origtest_before_after.pptx. Paper paper/r6b (6 pages).
  Blind pairwise audit (ours vs direct_loop; results/r6b/test2/pref/summary.json; key verified against the image
  hashes): closer to the official drawing ours 12 / tie 6 / baseline 30, more readable 10 / 5 / 33, accepted by both
  judges 17 vs 33; judges agree 85-90 %. Their reasons: our ports as separate edge pins joined by labels ("floating
  ports"), nets looped around the drawing, sparse spacing. DF (arrangement) and the audit (presentation) disagree;
  the engine's presentation is the main open problem (next round: wire ports directly, no loops beyond the rails,
  compact spacing - developed on development data, measured on a NEW untouched split; test2 is now used).
- **Open:** house-rule TEXT has no measurable effect on new sources (redesign: rules derived from many more
  drawings, or folded into exemplars); readability of large circuits (1.6x the bends of scripted drawings);
  external arms on the retired split partly rate-limited and not re-run (results/r6b/final/README.md).
- **2026-11-15: protocol change - the original test split is development data from now on; a fresh locked split
  `test2` measures the revised framework (v2) once.** Why: the frozen run (runs/r6b_final, code r6b-final) showed,
  on the first 48 complete test pairs, plan_loop DF .699 vs direct_loop .723 (exact pairs) and EVERY own ablation
  above the full method; first plans: house rules -.021 (dev-mined conventions did not carry over), marked review
  picture -.011, exemplars +.020; bo4 oracle .787 vs house-selected .743. That split was then used to diagnose and
  revise the framework, so it cannot also be the test. test2 = 48 pairs (scripts/r6b_test2_select.py,
  data/r6_bench/TEST2_SELECTION.json: AnalogGenie tier A + Image2Net, families and topologies disjoint from all
  118 pairs and from every earlier round; strata by category x complexity; 7 pairs rejected by the drawing review
  because the source netlist is broken or not the drawn circuit, replaced in rank order). Annotations by Claude
  annotators (spec data/r6_bench/ANNOTATION_SPEC.md) + an independent verification pass; nobody looks at test2
  drawings for design.
- **v2 work (branch r6b-v2, worktree .claude/worktrees/v2):** consensus (MBR) selection among independent plan
  samples (n2s/engineer/consensus.py, Session policy 'consensus'; offline on dev2 bo4: .748 vs house .738); exemplar
  pool from all 117 development drawings (dev + original test; leave-family-out); plan-only knowledge arms
  plan_ex / plan_norules_ex (E1: runs/r6b_v2dev/e1); derived arms v2_noloop / v2_house / v2_first
  (scripts/r6_reselect.py); PNG side cap (a 38000-px one-row drawing crashed cairo in the frozen run).
- **Rate limit (2026-11-15 12:15-14:00 UTC):** the subscription's 5-hour limit stopped every call; 155 frozen-run
  jobs and 47 E1 jobs that recorded the limit message were moved to runs/_ratelimited/ and re-run (failed replies
  are never cached). cdb_rf_oscillator / plan_loop_nobrief fails deterministically (cairo, see above): reported.
- **Frozen at commit 1d01510 (local tag r6b-final; the remote refused the tag push).** Test run running:
  `TAG=r6b-final bash scripts/r6b_final.sh` -> runs/r6b_final (logs runs/r6b_final.{model,ext,cpu}.log; end marker
  R6B_FINAL_RUN_DONE in runs/r6b_final.launch.log). Arms: plan_loop (method; derived plan), plan_loop_noimg,
  plan_loop_plainimg, plan_loop_norules, plan_loop_nobrief, plan_loop_ex, plan_bo4; external eeschematic, direct,
  direct_loop, elk; rules (no model).
- **After the run:** `R=runs/r6b_final OUT=results/r6b/final SPLIT=test W=3
  ARMS=rules,plan,plan_loop,plan_loop_housesel,plan_loop_last,plan_loop_noimg,plan_loop_plainimg,plan_loop_norules,plan_loop_nobrief,plan_loop_ex,plan_bo4,eeschematic,direct,direct_loop,elk
  bash scripts/r6b_finalize_dev.sh` (reverify, eval with versions, metrics, paired comparisons, per-group report);
  then the deck (`scripts/r6_make_ppt.py --before runs/r6_final:plan_loop --after runs/r6b_final:plan_loop`, by
  dataset and type, complex pairs enlarged) and the paper (paper/r6b: method rewritten; results, abstract,
  conclusion to write from results/r6b/final; external baselines only).
- **Dev evidence (M7/M8):** see LOG.md; method plan_loop .833 (M8), vs direct_loop +.047 [+.018, +.077] (M7).

### Earlier status
- **Merged on the branch (4ab1cc5, 184 tests):** everything of §4 below plus the components toward the official
  drawing (worktree branch r6b-sota): fully differential amplifier polarity (+ input / - output on top), designer
  label convention (anonymous internal nodes wired; ablation arm plan_loop_nolabelpol), structure-aware exemplar
  retrieval, cell rail pins by connectivity, rail rule R3 (no supply domain fed through a resistor from a node),
  brief fixes from the diagnosis workflow (DC branches, numbered port twins, cell channel, diode-first mirrors, hint
  order is no placement, stage hint removed), house rule R3.2 polarity wording, findings marked on the picture
  (ids shared with the list; ablation plan_loop_plainimg), EEschematic arm (agent branch r6b-eesch; calls keyed per
  circuit).
- **M6 (dev, live, code 270dc22+, results/r6b/m6):** plan_loop .750, plan .756, ops .754, bo4 .761, noimg .746,
  norules .725, nobrief .799, direct_loop .722, rules .624, review .710, elk .219; brief -.049 [-.107, +.005]
  (redesigned), picture +.005 DF but warnings 1.18 vs .86 (redesigned: marks), house rules +.025 DF and warnings
  -1.2, loop: readability (warnings 1.18 vs 1.59), bo4 best warnings (.41).
- **s18 (live, merged code, 4 first plans):** both SC filters now upright in every sample (tau_y +.71..+.94, was
  -.85..-.89), DF .68-.72 / .62-.71 (was .41-.50).
- **Running:** M7 = runs/r6b_dev/m7.sh (method candidates plan_loop / plan_loop_ex / plan_bo4_ex, ablations
  nolabelpol / plainimg / noimg / nobrief / norules; EXTERNAL baselines eeschematic, direct, direct_loop, elk; rules);
  M7_DONE in m7_model.log. Then: R=runs/r6b_dev/m7 OUT=results/r6b/m7 bash scripts/r6b_finalize_dev.sh (add the new
  arms to its --arms list and to r6b_compare PAIRS), decide the method, freeze, test run (scripts/r6b_final.sh with
  the external baselines), PPT and paper (external baselines only).

### Earlier status
- **Merged on the branch (270dc22):** engine readability s1-s9; one framework; fair direct baseline; provenance; the
  dev-audit defect fixes (diagnosis workflow: ports, text, labels, bulk/rails, routing, space), checker v3, certificate
  false-alarm fixes, baselines (ELK, direct) under the engine's symbol rules, the 32 confirmed findings of the
  independent review, picture tiles for large drawings (all drivers), arm plan_bo2_loop2, code version from tree hashes.
  163 tests (tests/round6b + tests/round6).
- **Dev evidence so far:** M2/M3/M4 (live, older code): the floor plan +.14 DF over the rule search; four plans + house
  selection +.03-.04 over the loop; loop, picture, brief, ops, selection, judge, exemplars: no measurable effect.
  Engine-only stage s16 (replayed first plans, final checker on both sides): plan DF .729 -> .754, warnings 15.8 -> 1.1,
  bends -25%, area -11%, exact 22/22.
- **Running:** M5 = all arms on dev, live, one committed code version (`runs/r6b_dev/m5.sh`, logs m5_model.log /
  m5_cpu.log; M5_DONE marks the end).
- **Next:**
  1. After M5: `scripts/r6_reselect.py` for the derived arms (plan, plan_loop_housesel, plan_loop_last,
     rules_redraw); `scripts/r6b_metrics.py --run runs/r6b_dev/m5 ...`; `scripts/r6b_compare.py` (DF,
     warnings_common, crossings) by category and complexity; component verdicts (loop with tiles, picture, brief,
     house rules, edit ops, samples, samples+review).
  2. Dev visual audit (M2 plan_bo4 vs M5 best arm vs reference) with scripts/workflows/r6b_visual_audit.js.
  3. Decide the method configuration from dev; freeze at a tag; one test run of all arms (`scripts/r6b_final.sh`);
     evaluate; then the PPT and the paper.
- **Open:**
  - Crossings rose slightly (1.7 -> 1.9 on dev) where loops/detours were traded for crossings by the routing
    findings; the visual audit decides.
  - ex_double_tail plans put a ground-terminated device above a supply-terminated one (R1.4, plan cause).
  - Black-box pin sides (RF); comparators gain little DF; annotations come from the same model family (a human-audited
    subset is needed for the paper).
  - house.objects_to_tcl passes lab= as xschem's 'pos' argument (saved wires carry no lab); cosmetic, needs its own
    re-verification if changed.
