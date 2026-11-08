# Round 6 handoff: engineer-in-the-loop framework on xschem (read this first)

Started 2026-11-07 in a cloud Claude Code session (container with apt xschem 3.4.4, Netgen 1.5.133, ngspice 42).
The user's request is verbatim in §1. Keep §5 and §6 current after every step; dated facts go in §6.

## 1. The user's request (verbatim, 2026-11-07)

> 我们的idea design schematic generation from netlist ... 我们现在要对这个framework进行重构，模型接入要支持独立、可配置的API接口
> ... 我们自己开发和做实验时，先使用现有Claude订阅中的Claude Code，统一用opus5.5 ... 把模型接入与framework中的电路分析、编辑器操作、
> 检查修改和结果记录分开，两种接入方式共用同一套framework ... 使用Xschem作为原理图编辑器，让Claude Code通过项目的命令和工具生成并执行
> 编辑器脚本 ... 把开发数据中的高质量原图、对应网表和修复经验里的专业制图习惯整理出来 ... 每次修改后保存并重新打开实际原理图，通过Xschem
> 重新导出网表，核对与输入是否一致 ... 你现在设计的几个component，取消掉看看效果 ... 分清工程修复、增加搜索和llm各自带来的提升。使用多个
> 顶会论文采用或发布的数据集和benchmark来做验证 ... 开发集和测试集分开 ... 按数据集、电路类型和复杂度分别报告电气保真、原图结构一致性、
> 专业可读性、成功率和运行成本 ... 选取相关且有竞争力的方法做baseline ... 投DAC ... 最后把网表、改进前后的生成图、对应官方原图按数据集和
> 电路类型整理成PPT，复杂图放大细节 ... 本地、github（记得commit push）

(full text: the session's /goal; also quoted in CLAUDE.md "Current task".)

## 2. Architecture (what is where)

| Layer | Package | Role |
|---|---|---|
| Model access (independent) | `src/n2s/model/` | `ModelRequest`/`ModelResponse`; providers: `claude_code` (`claude -p`, subscription, Opus 5.5), `anthropic`, `openai_compat` (DeepSeek, proxies), `scripted`; replay cache + JSONL ledger; profiles in `configs/models.toml` |
| Editor (xschem) | `src/n2s/xs/` | `house.py` engine drawing -> house-style xschem objects + Tcl build script; `editor.py` headless sessions (build / apply edit script / save / reopen check / netlist); `tcl_lib.py` edit helpers; `read.py` .sch/.sym reader; `render.py` picture of the saved file; `verify.py` xschem netlist vs input (name-bound exact + Netgen) |
| Framework | `src/n2s/engineer/` | `analysis.py` brief; `knowledge/house_rules.md`; `plan.py` floor plan DSL -> engine placement; `engine.py` adapter (rule search, plan drawing, fidelity); `checks.py` executable house rules; `session.py` hash-tied versions; `prompts.py`; `loop.py` arms; `design.py` hierarchy; `cells.py` cell symbols; `loader.py` black boxes; `evaluate.py` reference consistency; `cli.py` commands |
| Engine (round 4, reused) | `src/n2s/realize.py`, `probe/m3/*` | placement search, routing, certificate; round 6 adds plan port sides, edge ports, cell-symbol registry, switch glyphs |

Two access modes, one framework:
- **Claude Code operating the editor** (interactive): `.claude/skills/n2s-engineer/SKILL.md`; commands
  `python -m n2s.engineer brief|rules|start|plan|edit|show|status|finalize`.
- **Automated loop with any model** (experiments): `python -m n2s.engineer run DECK --arm ARM --model PROFILE --out DIR`
  or `scripts/r6_run_bench.py`. Default profile `claude-code-opus` (Claude Code CLI, subscription; no API key).

## 3. How to run

```bash
source scripts/env_local.sh                    # PYTHONPATH, deterministic settings, xschem/netgen paths
python scripts/r6_run_bench.py --run runs/r6_main --arms rules,plan_loop --split test --workers 4
python scripts/r6_evaluate.py --run runs/r6_main --versions
python scripts/r6_report.py --eval runs/r6_main/eval.jsonl --out results/r6/report --base rules --split test
python scripts/r6_make_ppt.py --before runs/r6_main:rules --after runs/r6_main:plan_loop --eval runs/r6_main/eval.jsonl --out results/r6/review_deck.pptx
```

## 4. Benchmark and conventions

- `data/r6_bench/` (118 pairs; README, manifest, ANNOTATION_SPEC). Split by family: dev 22 (ALIGN ex_* families +
  11 external alternates), test 96. Rules, prompts and fixes are developed on dev only; test is run once per
  frozen configuration.
- Electrical success = the delivered saved file is name-bound exact (devices, kinds, models, all parameters, pin
  nets through one injective mapping, ports) AND Netgen MATCH (MATCH_EXPR = unevaluated .param expressions only;
  SKIPPED_BLACKBOX = undefined macros, Netgen 1.5.133 segfaults on black boxes - those pairs are listed separately)
  AND the file re-opens to identical bytes.
- Reference consistency = designer fidelity DF (`n2s.designer_fidelity`) vs `reference_annotation.json`
  (Claude Opus 5.5 annotators, one per batch, validated by `scripts/r6_annotation_check.py`; 6 pairs reuse round-4
  adjudicated, human-audited annotations). Not human ground truth: report as such.

## 5. State (update after every step)

- Framework, xschem layer, model layer, hierarchy, black boxes, baselines (direct, direct_loop, elk): done, committed.
- Benchmark + annotations: done, committed (940f567).
- Development runs (dev split only, mixed code versions while fixing): `runs/r6_main` (rules, stopped),
  `runs/r6_dev` (plan_loop, first review prompt + house-score selection), `runs/r6_dev2` (6 pairs, frozen prompt +
  structure selection). Not committed (runs/ is gitignored); findings in §6.
- FROZEN for the test evaluation: commit 1115606 (2026-11-08). `scripts/r6_final.sh` -> `runs/r6_final`
  (test split, 96 pairs; arms rules, elk, plan_loop, review, direct_loop, rules_fix, rules_x2; plan,
  plan_loop_housesel and plan_loop_last derived from plan_loop's versions by `scripts/r6_reselect.py`; ablations
  noimg / norules / nobrief / tcl / direct on the 31-pair stratified subset `refine-logs/round6/ablation_subset.txt`).
  Three electrical framework faults found during the test run and fixed by cause (§6: PDK passive models, cell text
  on the output pin escape, cell model tokens + Netgen fallback); affected pairs re-run in every arm
  (`requeue_testfix1.txt`, `requeue_testfix2.txt`). The chain is resumable; rules_fix/rules_x2 run in parallel with
  the model arms (`/tmp/claude-0/r6/cpu_arms.sh`); the frozen dev-split run `runs/r6_dev_final` (rules, elk,
  plan_loop) is queued after it. After the run: `scripts/r6_reverify.py` (final-code verdict of every delivered
  drawing), `r6_evaluate.py --versions`, `r6_report.py`, `r6_make_tables.py`, `r6_make_ppt.py`, `r6_export.py`.
- Not available in this environment: Weave (executing the cloned repository was not permitted), Virtuoso.

## 6. Log (newest last)

- 2026-11-07: environment (apt xschem/netgen/ngspice, pip ortools); Claude Code CLI `claude -p` works with Opus 5.5.
- 2026-11-07: model layer, xschem house style + Tcl build + reopen check + name-bound/Netgen check, floor plan,
  analysis, checks, loop, CLI. First Claude loop runs on the telescopic OTA and the comparator (dev): DF 0.794 -> 0.919
  and 0.848 -> 0.943 vs the rule engine.
- 2026-11-07: hierarchy (cells children-first, cell symbols, hierarchical xschem netlist), switch glyphs, black boxes,
  PDK passive models; baselines direct / direct_loop / elk; benchmark (118 pairs) and annotations.
- 2026-11-08 (dev): framework faults found by the rules arm and fixed by cause: xschem '+' continuation lines;
  declared port rails without a pin glyph (pin column joined by name); 4-terminal BJTs lost their substrate pin
  (new npn4/pnp4 symbols, substrate on the bottom edge); model tokens that the canonical form drops ('nmos4',
  'cap', 'npn') were not written back (Netgen class mismatch; loader keeps `bare_model`); nested hierarchies
  repeated grandchild definitions as cards; one-line cell labels blocked the top supply pin (unrouted VDD);
  xschem wire helpers were off by one (`wire_coord` / `select wire` are 0-based; index 0 read from the file).
- 2026-11-08 (dev, LLM loop): on 17 flat dev pairs with all versions scored, delivered DF by selection policy: first
  plan 0.771, lowest house score 0.705, last 0.702, best available 0.792. The review rounds improved house-rule
  readability but sometimes rearranged the planned structure (ag_389: two stacked S/H channels put side by side,
  DF 0.71 -> 0.006; i2n_096 0.87 -> 0.20). Fix (dev-tuned, reference-free): review prompt keeps the planned
  structure; selection = lowest house score among exact versions whose arrangement agrees with the plan
  (position terms of DF with the plan as reference) >= 0.6. Offline on the 17 pairs: 0.786. Re-run of 6 dev pairs:
  mean DF 0.454 -> 0.671 (ag_389 0.711, i2n_096 0.867), loop still improves on the plan where it is weak.
- 2026-11-08: interactive-mode demo (results/r6/interactive_demo): Claude Code drew the double-tail amplifier with
  the CLI; an editor script exposed the wire-index bug (rejected by the check, never delivered).
- 2026-11-08 (test run, freeze 1115606): two electrical failures in the first 35 test jobs, both in the framework
  and both hitting the model-free rules arm as well, fixed by cause (not by tuning on test drawings):
  (1) a PDK passive written with a model and no value (`C0 a b mimcap lt=5u wt=5u`, charge pump) lost the model in
  the xschem netlist (house writer emitted `@model` for passives only from the bare source token); now the model
  text is emitted for R/C/L after the value. Only this pair changes (checked over all 118 decks).
  (2) the two-line text of a cell / black-box instance was centred beside the symbol, on the output pin's escape:
  no cell output could be routed or labelled (non-overlapping clock generator: 10/10 outputs unattached on every
  rung and in the all-label fallback). The text now sits in the outer top corner (engine box, draw.io style and the
  xschem symbol text agree); the drawing then certifies on the first pitch rung. Affects the 9 hierarchical and 10
  black-box test pairs: all their jobs (every arm) were deleted and re-run with the fix; running RF jobs were
  stopped. Regression tests: tests/round6 `test_cell_text_leaves_every_pin_escape_free`,
  `test_pdk_passive_model_is_drawn` (both fail on the freeze, pass now).
- 2026-11-08: `plan`, `plan_loop_housesel` and `plan_loop_last` are derived from plan_loop's kept versions
  (scripts/r6_reselect.py; same loop, prompts and replay cache, so a separate run rebuilds identical versions and
  only the delivered one differs). r6_final.sh step 3 now calls it; the chain was restarted (resumable) and the
  frozen dev-split run (runs/r6_dev_final: rules, elk, plan_loop) is queued after it.
- 2026-11-08 (test run, second by-cause fix): the re-run of ag_393 (rules) failed Netgen. Cause: cells of a
  hierarchical design are drawn from the hierarchy view, whose devices never received the bare source tokens the
  flat loader keeps ('nmos4', 'pmos4', 'capacitor', 'resistor' in AnalogGenie decks), so xschem wrote `nmos` / no
  model. Child cells had still passed because a Netgen MISMATCH against the original deck fell back to our own
  normalized export, which drops the same token. Fixes: tokens are read per definition block and attached to each
  cell view (`_keep_bare_models(view, text, cell=...)`); a mismatch against a readable original deck is now a
  failure (normalized export kept as a diagnostic field). Before the fix, 4 of 108 delivered cell drawings relied
  on the fallback (all ag_393 / ag_395 child cells); every other one matched the original deck. Drawn output
  changes only for the 6 AnalogGenie hierarchical test pairs (ag_393, ag_395, ag_602, ag_1044, ag_400, ag_1052),
  whose jobs were deleted and re-run in every arm. Tests: `test_hierarchical_cells_keep_source_model_tokens`,
  `test_netgen_mismatch_against_the_original_deck_is_not_overruled` (fail before, pass now).
- 2026-11-08: the name-bound check now also compares model tokens the canonical form drops ('nmos4', 'capacitor'),
  on both flat and hierarchical drawings (black-box designs have no Netgen verdict, so it must see them itself).
  Replayed over the 121 delivered flat drawings so far: no verdict changes. scripts/r6_reverify.py re-checks every
  delivered drawing with the final code (reopen, xschem netlist, name-bound, Netgen vs the original deck);
  r6_evaluate counts a drawing as exact only if it also passes this re-verification.
- 2026-11-08: older suites vs the pre-round-6 code (3e9bdd5, same environment): round 3 has 135 failures on both
  (environment: data and tools of the original server), the same set except one test in each direction. The new
  failure asserted the old limitation (BJT substrate pins cannot be drawn); round 6 draws them (npn4/pnp4) and the
  round-3 binding layer now keeps the substrate pin as `extract` does, so that drawing verifies; the test states
  the new behaviour. The other changed test (PDK converter) now passes thanks to the passive-model grammar fix.
- 2026-11-08 (test run, third round of by-cause fixes): (a) the strengthened name-bound check read drawn model
  tokens by the source names, but xschem writes 'Mxm44<1>' as 'Mxm44_1_' and a flattened 'xi29/Rxr3' as
  'R.xi29.Rxr3' -> false failures on the RF decks (ELK arm); tokens are now read by the emitted names (an
  unresolvable lookup is counted as unchecked, never as a mismatch; 0 unresolved over all 382 saved flat versions).
  (b) the strict Netgen verdict exposed a Netgen weakness: xschem names unlabelled nets net1..netN, which collided
  with source names of other nets in a symmetric ring (ag_406, ELK arm, name-bound exact) and misled Netgen's
  name-based symmetry resolution; automatic names that are not labels or ports are hidden from Netgen
  ('n2s_auto_netK'). (c) the first plan of the SC DC-DC converter used 4-terminal switch glyphs; their text box
  covered the bulk pin (the 4-terminal text shift applied to nmos4/pmos4 only), so no switch bulk reached its rail
  and every rung failed; the shift now applies to every MOS symbol with a bulk pin (MOS_4T). Only that job drew a
  4-terminal switch. Jobs re-run: ag_406, cdb_rf_bandpass_filter, cdb_rf_mixer, cdb_rf_oscillator (elk) and
  cdb_pm_sc_dc_dc_converter_3_1 (plan_loop). Tests: `test_drawn_tokens_are_read_by_the_emitted_names`,
  `test_xschem_auto_net_names_do_not_mislead_netgen`, `test_mos_text_leaves_every_pin_escape_free` (each fails
  without its fix).
- 2026-11-08: full suites (round 3 + 4 + 6) after the fixes: 1420 passed, 134 failed, 78 skipped; versus the
  pre-round-6 code in the same container: no new failure, one fixed (PDK converter). The 134 remaining failures
  are pre-existing and environmental (original server data / tools).
- 2026-11-08: rules-arm budget audit (engine.json budget_status): 94 cell searches reached the 24-candidate target,
  16 stopped at the attempt limit (small circuits with few distinct candidates), 3 hit the time limit under CPU
  contention (cdb_rf_mixer 4 candidates, cdb_rf_oscillator 8, cdb_rf_bandpass_filter 9; the mixer's draft was not
  certified). These three rules jobs are re-run alone after the chain (same budget, no concurrent jobs), and the
  re-run is the reported result.
- 2026-11-08 (test run, engine capability): the RF mixer could not be drawn by any arm using the engine (rules,
  rules_fix: certificate failed; a default plan as well): devices tied to one rail at both ends (dummy MOS with
  d=g=s=b=vdd, dummy resistors vdd-vdd). The stub glyph of the second terminal faced away from its pin (a vdd glyph
  connects at its bottom; the pin pointed down), the wire could not wrap around it, and every rung failed. Such a
  pin now gets no stub glyph: a rail label at the pin or a glyph nearby (existing fallbacks). Scope: the 4 test
  pairs with same-rail devices (cdb_rf_lna, cdb_rf_mixer, cdb_rf_oscillator, amsb_easy_14) and 1 dev pair
  (i2n_007); no saved version of any non-ELK arm contained such a glyph (detector over 410 saved versions), and ELK
  places its own rails. Those 4 test pairs are re-run in every engine arm; their CPU arms (rules, rules_fix,
  rules_x2) are run alone after the chain (they hit the time limit under contention). Test:
  `test_device_tied_to_one_rail_at_both_ends_is_drawn` (needed the all-label fallback before).
- 2026-11-08 (test run, engine certificate): even with the same-rail fix the RF mixer did not certify. Its device
  names are bus-indexed (Mxm44<1> .. Mxm44<8>, Rxr1<k>, Rxr5<k>); the draw.io writer put names into the HTML label
  through a %n2s_name% placeholder, '<1>' read back as a tag, the names no longer bound in the name-bound
  certificate and no candidate or rung could ever be certified (this also explains the rules search exhausting its
  time on this pair). Fields with HTML-special characters are now written literally (escaped). Only this deck has
  such names. Test: `test_bus_indexed_device_names_survive_the_engine_certificate`. (Debugging note: n2s.graph
  `equivalent` switches to the round-2 anonymous isomorphism when called from `__main__`, so ad-hoc checks from a
  script can disagree with the engine's certificate.)
- 2026-11-08: independent integrity review (workflow: 6 subsystem reviewers + 6 adversarial verifiers; 47 of 67
  findings confirmed; /tmp review records summarised here). The runs were stopped and these were fixed before any
  further job ran:
  * verification: a renamed or extra drawn port passed the name-bound check, and Netgen 1.5.133 reports pin
    renames only in its pin table ('**Mismatch**', '(no matching pin)') which the wrapper ignored -> both now fail
    (drawn pins must equal the source ports, up to the writer's own legal spelling); ground-alias ports ('gnd',
    'GND') were drawn as '0' (4 test pairs: Netgen pin tables showed it) -> the source spelling is kept
    (`keep_port_spelling`); label/rail/port instance names could collide case-insensitively with device names
    (xschem renames the later one) -> 'n2s_' prefix; numeric parameter comparison never ran (`_num` called
    parse_number without dialect); Netgen UNAVAILABLE no longer counts as exact. Replays over all 961 saved
    versions: no previously exact version changes verdict except the ground-spelling pairs (re-run).
  * loop: a failed build / Tcl edit left a version without a drawing and the next review crashed the whole job
    -> reviews continue from the last built drawing with a note; transient model errors are retried (2x), and a
    failed plan call is recorded as `model_failed` (evaluated as a failure of the model arm, never as its result).
  * ablations: plan_loop_nobrief got the brief in review round 1 (now: the netlist); plan_loop_norules also
    dropped the floor-plan semantics and kept rule findings (now: conventions and findings removed, semantics kept);
    plan_loop_tcl changed the first-plan prompt (now identical to plan_loop's, so its v0 is paired).
  * direct baseline: clean system prompt (no plan/engine text), the same round-1 circuit information as our
    loop, and a malformed drawing is a failed version instead of a crashed job.
  * model layer: the claude_code provider may read only its request directory (`Read(./**)`; verified: outside
    reads are denied); served model and permission denials are recorded. Audit of all 553 past model sessions
    (scripts/r6_audit_model_reads.py): 410 reads, all of the request's own image; no reference was ever opened.
  Tests: 5 new regression tests (ports, ground spelling + instance names, failed edit, ablation contents).
- 2026-11-08 (integrity review, engine and deliverables): (1) draw.io stores a symbol by name only, so the
  presentation round trip returned cell / black-box symbols without body and pin map; hierarchical drawings were
  built and reviewed with bodiless cell symbols -> restored from the drawing they were written from. (2) the
  presentation (node names, junctions, bus cleanup) required the r3 certificate, which does not model black boxes,
  so every black-box design was delivered without it -> it uses the engine's own 'bbstrict' gate before and after.
  (3) amplifier symbols marked both inputs '+' for ports ordered (inn, inp) -> sign by name, always opposite.
  (4) the rules draft was exported with every port 'left'/'right' (= outer edge), so each repair / review redraw
  moved all ports -> exported as 'auto'; the repair and review arms now also record the UNMODIFIED redraw of the
  draft ('redraw' version; the derived arm rules_redraw = best of draft and redraw), so their gains split into
  redraw / repair / review. Not changed in the frozen loop: the plan fidelity report (it is shown to the model);
  its overstatement (unhonourable 'up', port edge fallbacks) is measured offline for the paper instead.
  Re-run: review, rules_fix, rules_x2, direct_loop (all pairs); rules, elk, plan_loop for the 9 hierarchical, 10
  black-box and ground-spelling pairs (requeue_testfix5.txt).
- 2026-11-08 (integrity review, evaluation): DF layouts, house checks and the structure selection matched drawn
  instances by IR name, but the writer spells flattened paths 'M.xi11.Mxm0' and bus names 'Mxm44_1_' -> for the
  three flat RF decks DF and the house score saw part of the devices (cdb_rf_oscillator: none); now mapped back
  (`evaluate.drawn_names`), DF coverage is recorded, and those pairs are re-run. Denominators: every test pair
  counts in every arm (missing / crashed / eval-error = failure). A failed model call fails the model arm.
  Cost = list price of every call the arm needs (replays included); wall = standalone equivalent (a replayed call
  counts with its original latency). Paired statistics are also reported family-clustered (same-circuit pairs
  averaged first). One Wilcoxon procedure (scipy default) in report and tables. Re-verification verdicts carry
  the SHA-256 of the delivered file and are matched to it. Revisions record their parent; loop statistics compare
  each revision with the drawing it revised. Plan fidelity: offline strict audit (scripts/r6_fidelity_audit.py).
  Ablation subset regenerated by a seeded stratified generator before any ablation ran.
- 2026-11-08 (integrity review, remaining confirmed findings: disposition). Fixed: rule-based repair read cascode
  roles from an alphabetically sorted list (now from the message); delivered bundle carried the last build's
  sidecar (now the selected version's). Documented, not changed (frozen loop or no effect on reported results):
  'structure' selection anchors on the first EXACT version (= the plan unless the plan failed); the review prompt
  states the structure delivery rule in every arm; the netlist_commands code block is netlisted verbatim; K
  couplings are not compared (no deck in the benchmark has one); a model the source never had is accepted (the
  writer never adds one); Netgen's top-cell choice differs from the loader's for decks with several unused
  subckts (none in the benchmark); the cell name shown to the model is the pair id, which for the cdb_* pairs names
  the circuit function as the deck's own subckt name usually does (paper: limitation); the test split contains
  same-circuit pairs (family-clustered statistics reported) and the ALIGN pairs of the round-4 test whose generated
  drawings informed the port_bar fix and lesson L1 (paper: disclosed); fixes were made after test drawings were
  seen (paper: stated, every fix is an electrical-correctness fix applied to all arms and all affected jobs re-run).
  Rejected by the verifiers (not real): 8 findings, listed in the review record.
- 2026-11-08 (visual audit, test split; scripts/workflows/r6_visual_audit.js, results/r6/visual_audit.{json,md}):
  Claude agents compared BEFORE (rules) / AFTER (plan_loop) / OFFICIAL for 91 test pairs (the 5 re-run later were
  not yet available); a second agent re-checked every regression / defect / 'worse' claim (508 of 531 held).
  AFTER better than BEFORE on 72, mixed 13, same 2, worse 4. Acceptable to a designer without rework: 43 of 91
  (simple 26/36, medium 17/40, complex 0/15). Remaining defects (pairs): sparse / over-wide layouts 66, labels 56,
  jogs 52, long wires / detours 46, port placement 44, crossings 41, text overlaps 30, bulk wires 19, symmetry 14.
  Most are engine readability limits, not misreadings of the circuit: next-round work (on the dev split):
  compaction, local input labels instead of long edge wires, text-collision avoidance for gate labels and port
  text, bulk ties kept off gate height, supply ports out of the signal-port side. Not changed in this round
  (test drawings must not tune readability).
- 2026-11-08 (final run, verification): a transmission gate (parallel NMOS/PMOS between the same two nets) drawn
  with drain and source swapped on both devices failed the name-bound check although Netgen matched: devices whose
  d/s orientation was still ambiguous were all bound 'straight' at once and contradicted each other. Now: forced
  orientations are propagated and ambiguous ones resolved by backtracking. Replay over 1919 saved versions: no
  previously exact version changes. Affected jobs (some version falsely failing, so the loop saw a false 'FAIL'):
  ag_400 plan_loop (+ derived arms), plan_loop_noimg, review; ag_393 review; cdb_pm_sc_dc_dc_converter_3_1 review -
  re-run. Test: `test_ambiguous_drain_source_swaps_are_resolved_consistently` (fails on the previous code).
- 2026-11-08: operational slip (no code change): one parallel ablation runner was started without
  scripts/env_local.sh (shell grouping of `source ... && A & B`), so Netgen was 'unavailable' and the deterministic
  settings were missing in its jobs. It had completed 2 plan_loop_tcl jobs and was running 2; all 4 were deleted and
  re-run with the environment (every other running job was checked for the environment). Correctly, an unavailable
  Netgen now fails the drawing instead of passing it.
