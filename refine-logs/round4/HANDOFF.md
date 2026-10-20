# Round 4 handoff record (read this first when taking over)

Maintained by the round-4 executor (Claude Opus 5.5, Claude Code). Last update: 2026-10-18 (local time; the
experiment server clock is ~13 h ahead). Every change of this round is listed in §8 with its reason; keep appending.

**中文摘要（给用户）**：本轮（第 4 轮）目标见 `GOAL.md`。我们建立了设计师参考集 ALIGN-Ref（9 个电路的设计师原图，
由 LLM 代理双标注+裁决，**不是人工标注**，需人工抽查）和设计师一致度指标 DF；诊断了旧版 LLM 无效的原因（H1/H2）；
重新设计了 LLM 的角色（设计意图 → 校验 → 技能 → 编译成求解器提案 + 无参考设计师目标），并保持每张图都通过证书和
独立的 xschem/Netgen 检查。2026-10-18 起新增：所有内部节点自动标注网络名（蓝色斜体，不参与连接，reverify 会检查
标注是否标在正确的网络上）。最终实验在服务器上运行中；结果、论文表格和提交在 §6 的待办里。

## 1. Where things are

| What | Where |
|---|---|
| Goal (verbatim, governs the round) | `refine-logs/round4/GOAL.md` (also referenced from `CLAUDE.md`) |
| Pre-registered plan, split, metric amendments | `refine-logs/round4/PLAN.md` |
| Dated research log (facts; interpretations marked) | `refine-logs/round4/LOG.md` |
| This handoff | `refine-logs/round4/HANDOFF.md` |
| Code-reading notes (9 readers + synthesis) | `refine-logs/round4/understand/*.md`, `SYNTHESIS.md` |
| Literature survey + positioning | `refine-logs/round4/survey/*.md`, `POSITIONING.md` |
| Raw annotator / adjudicator files | `refine-logs/round4/gt_annotation/*.annotatorN.json` |
| ALIGN-Ref references (frozen) | `data/raw/align_reference_schematics/` (`images/`, `images_cdb/` + `PROVENANCE.json`, `netlists/`, `annotations/*.json`, `FREEZE.json` sha256, `LICENSE` BSD-3) |
| Paper draft (round 4) | `paper/r4/` (`main.tex`, `sections/*.tex`, `figs/`, `refs.bib`; build on the server, see §3) |
| Round-4 LLM intents + ledgers | `results/round4_llm/` (`intents_k`, `intents_nok`, `intents_k_anon`, `anon_inputs/`, `cache/`, `llm_ledger*.jsonl`) |
| E1 scores of earlier outputs | `results/round4_eval/existing_all/` (all 9 refs), `existing/` (DEV only) |
| Round-4 tests | `tests/round4/test_r4_designer.py`, `tests/round4/test_net_annotations.py` |

Key modules added this round: `src/n2s/designer_fidelity.py` (DF metric), `src/n2s/intent.py` (intent schema,
validator, skills S1–S3, rule intent), `src/n2s/designer_objective.py` (reference-free designer cost DC),
`src/n2s/knowledge/analog_schematic_style.md` (17 textbook rules), `probe/m3/designer_search.py` (intent compiler +
designer search), `probe/m3/reviewer.py` (gated Reviewer + random/more controls), `src/n2s/net_annotations.py`
(node names). Round-4 scripts are `scripts/r4_*.py`; server helpers `scripts/server/{setup_seeta.sh,
restore_eda_seeta.sh, env_seeta.sh, r4_final.sh, r4_summary_config.json}`.

## 2. Environment

* Local hub: `E:\DAC_ANCHOR\Netlist2Schematic` (Windows). Local Python can import `n2s` but has **no OR-Tools**, so
  placement, the full verifier and most tests run only on the server. Do not compile LaTeX locally (MiKTeX pops up
  installers); build on the server.
* **No server is running (2026-10-19, evening): the user shut `n2s-seeta2` down after the extra examples.** On a new
  server: clone from `origin`, `setup_seeta.sh` + `restore_eda_seeta.sh`, unpack the local archives (§8), `apt` TeX Live
  for paper builds, `~/.n2s_env` by hand only if new LLM calls are needed.
* Last server (2026-10-19): ssh alias `n2s-seeta2` (`root@connect.westc.seetacloud.com -p 41116`, key
  `~/.ssh/id_ed25519_seetacloud` installed by the user; git remote `seeta2`). Same layout and scripts as below; set up
  with `setup_seeta.sh` + `restore_eda_seeta.sh` and the local archive unpacked into `/root/autodl-tmp/n2s` (frozen
  runs, R3b pools, LLM cache). Same 16-CPU quota. No `~/.n2s_env` yet (needed only for new LLM calls: Reviewer re-runs,
  new intents); the user creates it. The first server `n2s-seeta` (below) was shut down on 2026-10-19.
* Experiment server (2026-10-18 to 2026-10-19; the old `lenovo@8.133.245.52` rejects every key): AutoDL container, ssh alias
  **`n2s-seeta`** (`root@connect.westb.seetacloud.com -p 22098`, key auth installed by the user). Work root
  `/root/autodl-tmp/n2s`: `repo/` (git remote `seeta`, `receive.denyCurrentBranch=updateInstead`), `runs/`, `logs/`,
  `tools/` (pinned xschem 3.4.5, Netgen 1.5.272, ngspice 41 restored by `restore_eda_seeta.sh`), `paper_build/`,
  `cache/llm`. Source `scripts/server/env_seeta.sh` (copied to `/root/autodl-tmp/n2s/env_seeta.sh`) before any run.
* CPU quota is **16 CPUs** (the machine shows 128): never run more than 6 search jobs at once (2 CP-SAT workers each).
  Oversubscription (48 workers) made R3b jobs hit their 900 s admission boundary and changed results (LOG.md).
* LLM: every round-4 call uses `claude-opus-5-5` through the OpenAI-compatible endpoint in the server's
  `~/.n2s_env` (chmod 600). Keys never go into git, logs, memory or chat. Ledgers record tokens per call.
* Git remotes: `origin` (GitHub, private), `seeta` (server checkout). Commit only verified changes; push to both.
  **Do not push to `seeta` while a frozen run is reading the checkout** unless the change is outside its code path
  (see §4); scratch copies for testing live in `/root/autodl-tmp/n2s/dev*/` (not git).
* Long jobs: `setsid nohup bash script.sh > logs/x.log 2>&1 < /dev/null &`. When launching over ssh, wrap the
  background part in `( ... & )` and add a `timeout`, otherwise the ssh call hangs. `pgrep -f <name>` also matches
  shells whose command line contains the name (this bit us once).

## 3. How to run (commands)

```bash
# on the server
source /root/autodl-tmp/n2s/env_seeta.sh && cd /root/autodl-tmp/n2s/repo
python scripts/r4_score_existing.py --split all                     # E1: score earlier outputs on ALIGN-Ref
python scripts/r4_pool_dump.py --out RUN --arms anchor_v3_twinE,anchor_v3 --seeds 0,100 --workers 6   # R3b replay
python scripts/r4_analyze_pools.py --run RUN --split all            # per-candidate DF, oracle, tau, repro
python scripts/r4_reselect.py --run RUN --intent rules --tag rules --split all   # DC reselection of R3b pools
python scripts/r4_llm_intent.py --out DIR --variant k [--experience LIB]       # LLM intents (Opus 5.5)
python scripts/r4_run_designer.py --out RUN --arms "rules,DIR+skills,DIR+skills+e:nosym" --seeds 0,100,200 --workers 6
python scripts/r4_run_review.py --out RUN --intents DIR --knowledge --skills --workers 4 --seeds 0,100,200
python scripts/r4_lvs_selected.py --run RUN --out OUT --workers 6     # xschem + Netgen + name-bound check
python scripts/r4_summarize.py --config scripts/server/r4_summary_config.json --out OUT/summary
python scripts/r4_score_review.py --run RUN/review --split all
python scripts/r4_make_tables.py --summary OUT/summary.json --pools RUN_POOLS --designer RUN/designer \
       --review RUN/review --lvs RUN/lvs_designer/lvs.jsonl RUN/lvs_review/lvs.jsonl --out paper/r4/tables
OUT=/root/autodl-tmp/n2s/runs/r4_final bash scripts/server/r4_final.sh   # the frozen final evaluation (A..E)
# paper: copy paper/r4 to /root/autodl-tmp/n2s/paper_build and run `latexmk -pdf main.tex` there
```

Order actually used on the server (all launchers are in `scripts/server/`; they expect the layout of §2 and, for the
post-freeze ones, the `dev2/` mirror = repo symlinks + the newer `scripts/r4_run_designer.py`/`r4_llm_intent.py`/
`r4_robustness.py`/`r4_score_existing.py` as real files):
1. before the freeze, `runs/r4_pools` was built with `r4_pool_dump.py` (arms anchor_v3_twinE, anchor_v3,
   random_plan:0/1/2 at seeds 0/100, rule_default at seed 0; several invocations); 33 jobs first ran at 48 workers
   and were rerun at 6 (LOG.md), so use `--workers 6`;
2. `r4_final.sh` (frozen evaluation A–E; reads `runs/r4_pools` built in step 1);
3. `r4_after.sh` (R3b seed 200) → `r4_after2.sh` (DC reselection, summary, Reviewer scoring, tables; uses `dev/`
   copies of the analysis scripts) → `r4_after3.sh` (E3) → `r4_after4.sh` (intent-sampling variance) →
   `r4_after5.sh` (rule-intent attribution); each waits for the previous `*_DONE` marker;
4. summaries: `r4_summarize.py --config scripts/server/r4_{summary,e3,var,rulesabl}_config.json`; robustness:
   `r4_robustness.py --config scripts/server/r4_summary_config.json --versus "Rule intent,R3b control (J),LLM intent"`;
5. node names: `scripts/server/r4_test_node_names.py OUTDIR` (36-drawing check incl. negative tests);
   deliverables: `scripts/r4_export_deliverables.py --run runs/r4_final/designer --arm-suffix rules --seed 0`;
   independent re-check with the extra-instance guard: `scripts/server/r4_relvs.py designer|review`.

Arm syntax of `r4_run_designer.py`: `<intent>[+flag...]`, intent = `rules` or a folder of intent records; flags
`skills`, `coax`, `noctrl`, `noprop`, `nolabels`, `jsel`, `dropport`, and `e:<probe flag>` (E3 engine ablation,
any key of `probe.m3.config.FLAGS`, applied before the context is built).

## 4. Conventions (keep them)

* **Split**: DEV = telescopic_ota, high_speed_comparator, double_tail_sense_amplifier, switched_capacitor_filter
  (may be inspected); TEST = telescopic_ota_with_bias, current_mirror_ota, cascode_current_mirror_ota,
  five_transistor_ota, sc_dc_dc_converter (scored only by the frozen final run); no reference = linear_equalizer,
  variable_gain_amplifier, ring_oscillator. Never tune on TEST; record every amendment in PLAN.md *before* scoring.
* **Primary arm** (declared 2026-10-18, before any TEST scoring): `LLM intent + skills` (= `intents_k+skills`,
  knowledge text on, designer-objective selection, intent proposals added to the control's, intent labels, coaxial
  off, `label_port='keep'`). Every other arm is secondary/ablation.
* **Frozen final run**: commit `52910b8`, launched with `scripts/server/r4_final.sh`, seeds 0/100/200, ≤ 6 jobs. The
  server checkout was later moved to `8da878f` (exporter fix + name-bound LVS + paper only: phases A–D unaffected,
  phase E uses the fixed exporter; documented in LOG.md). Post-freeze additions (E3 engine ablation arms, node
  names, reverify fixes, analysis scripts) are separate and must not alter frozen arms.
* **Statistics**: average seeds per circuit first; compare arms on per-circuit means; circuit bootstrap 95% CI and
  exact Wilcoxon on the nine circuits only (n = 4 or 5 cannot reach p < 0.05; report signs there).
* **Correctness claims**: "verified" = the project certificate (`pipeline.evaluate`, profile r3) on the saved
  bytes; "independent check" = `scripts/r4_native_lvs.py` (drawing → own attributes → xschem → Netgen vs the
  original deck + name-bound comparison). `n2s.reverify` is the file-level re-verification tool (now also checks
  node names). Never relabel one as the other.
* **Writing**: no number in the paper is typed by hand (use `r4_make_tables.py`); every claim must point to LOG.md,
  a results file or code. Ultracode/ARIS: reviewer = Opus 5.5 subagent fed file paths only.

## 5. State of the experiments (update as they finish)

* DONE `runs/r4_final` (frozen): all phases, 0 failed jobs. Results copied to `results/round4_final/`
  (`summary.md/json`, `robustness.*`, `tables/`, `existing_all/`, `reselect_rules.csv`, `r4_pools_jobs.csv`); facts in
  LOG.md "final evaluation results" and "human audit". Headline after the audit: rule intent 0.614 vs R3b 0.550
  (+0.064, 6/2/1, p = 0.047); primary LLM arm 0.580 (null vs rule intent); Reviewer null on DF; names removed: rules
  drop, LLM does not (n.s.). Pre-audit outputs: `results/round4_final/pre_audit/`.
* **CURRENT RESULTS (2026-10-19): `runs/r4_portbar` (port glyphs off gate bars, mentor request) replaced the frozen
  ones in `results/round4_final/`; the frozen ones are in `results/round4_final/pre_portbar/`.** Rule intent 0.626 vs
  R3b 0.550 (+0.076 [0.030, 0.128], 7/2/0, p = 0.016); primary arm 0.588 (vs rule 3/1/5, p = 0.31; vs R3b +0.038,
  p = 0.25); names removed: rules 0.570 (p = 0.031), LLM 0.617 (LLM - rules +0.047, p = 0.22). All 504 drawings
  name-bound, Netgen MATCH 378; 304/305 node names; 0 of 8640 candidates with a port on a gate bar. The Reviewer and
  R3b were not re-run. Paper, TEST deck and 37-slide talk use these numbers. Server data: `n2s-seeta2`
  `/root/autodl-tmp/n2s/{runs/r4_portbar, results_r4_portbar}`, archived to
  `E:\DAC_ANCHOR\local_archive\round4_portbar_runs_2026-10-19.tar.gz` (80 MB, sha256
  0b6783aa9b0e8a78ba3278b83c2c486ad1ee5c5416241968503da06b983b111b; runs/r4_portbar, results_r4_portbar, logs).
* DONE extra examples (2026-10-19): 17 simple ALIGN-public decks, rule intent seed 0, in `results/round4_extra/`;
  15 shown in the TEST deck (§8). In git: inputs, MANIFEST, drawings (drawio/svg/png/json, png3000). Gone with the
  server (not archived): the raw search runs (`runs/r4_extra`, 24 candidates per circuit) and the xschem/Netgen work
  files (`native/`); both are reproducible with `scripts/server/r4_extra_examples.sh` (seed 0, pinned OR-Tools).
* DONE `r4_after.sh` (R3b seed 200) and `r4_after2.sh` (DC reselection, summary, Reviewer scoring, tables).
* DONE (post-freeze, bounded; `dev2/` runner + frozen `repo/src`): E3 engine ablations (`runs/r4_e3`,
  `results/round4_final/e3_summary.md`), intent-sampling variance (`runs/r4_var`, `var_summary.md`), rule-intent
  attribution (`runs/r4_rulesabl`, `rulesabl_summary.md`); configs `scripts/server/r4_{e3,var,rulesabl}_config.json`.
  Facts in LOG.md. No server job is running.
* Tests: full suite on the post-freeze code = 144 failed / 1423 passed, identical failing set to the frozen code
  (144 failed / 1418 passed; all legacy/skeleton tests outside the curated acceptance selection); the 5 new
  node-name tests pass. Curated acceptance (`scripts/server/verify_round3b.sh`) on the changed code: see LOG.md.
* The server `n2s-seeta` was shut down by the user on 2026-10-19 after the local backup (§8); the `seeta` remote is
  unreachable, so commits since then are on `origin` only. On a new server, clone from `origin` (§8, 2026-10-19).
  `n2s-seeta2` was shut down the same evening; its last pushed commit was b8c8993, and the `seeta2` remote is now
  unreachable too (push to `origin` only).

## 6. Open tasks (in order)

1. DONE: final run, seed-200 replay, summaries/tables, robustness, E3, intent-sampling variance, rule-intent
   attribution, review verification, paper rewrite (no red tbd placeholders left), named deliverables (12/12 verified).
2. DONE: adversarial paper audit applied (6 pages + references).
3. DONE: human audit of ALIGN-Ref by the user (4 corrections, `scripts/r4_apply_audit.py`, FREEZE.json re-frozen
   with history); all scores recomputed by `scripts/server/r4_rescore.sh` (no search re-run). For any future
   annotation change: same procedure (correct with a script, re-freeze, rescore, regenerate tables, update text).
4. Optional, not started: drop the satellite/band decoration from the default configuration (E3: no measurable
   effect), with a regression run; a human readability study; a non-ALIGN source with designer drawings.

Recommended configuration for new outputs: designer-aware search with rule intent (`r4_run_designer.py --arms rules`),
display copy with node names (`junctions.write_presentation`). Use LLM intent when net names do not state roles.

## 7. Known limitations (do not hide them)

* ALIGN-Ref annotations were produced by Claude Opus 5.5 agents (two annotators + adjudicator per drawing), the same
  model family as the method's LLM; agreement measures LLM-to-LLM consistency. One human audit (2026-10-18) found and
  corrected four errors; a broader human check would still be stronger.
* Nine references, one independent second drawing (current-mirror OTA family); DEV circuits were seen in design.
* The LLM intent cannot change rails, stages or hard pairs (they come from the recognizer); H3 remains open.
* The intent validator does not check relation consistency (cycles) and silently drops rail label nets.
* DF averages the defined terms only (label F1 undefined on 3 references when nothing is labelled; DC-DC has 5 terms).
* No Virtuoso / real PDK; native check uses generic device classes.
* The xschem export renames bracketed pin names (`on_d[7]` -> `on_d_7_`), so the name-bound comparison fails on such
  decks although Netgen finds the circuits equal (powertrain_thermo, extra examples). Open: map the names back.

## 8. Changelog of this round (newest last)

* 2026-10-18 — server replaced (`n2s-seeta`), environment restored, R3b baseline reproduced (LOG.md).
* 2026-10-18 — ALIGN-Ref built, annotated, frozen; DF metric with two pre-TEST amendments (PLAN.md).
* 2026-10-18 — E1/E2 diagnosis; intent / skills / compiler / designer objective / Reviewer implemented; E4 DEV pass.
* 2026-10-18 — E5 native check: lost-port defect → `Repr.label_port='keep'`; xschem unnamed-ground export bug fixed.
* 2026-10-18 — configuration frozen at `52910b8`; final run launched; R3b deliverables checked (8/48 interface defects:
  SC filter 4/4 and telescopic-with-bias 2/4 outputs, VGA 2/4 inputs; connectivity correct in all 48).
* 2026-10-18 — paper draft `paper/r4` (Fig. 1 layout fixed; Table I overflow fixed; method text aligned with the
  frozen configuration: coaxial composition off, S2 two-colouring rule).
* 2026-10-18 — `scripts/r4_make_tables.py` (tables and macros from the summary JSON), `scripts/r4_score_review.py`,
  `scripts/server/r4_summary_config.json`; qualitative figure panels `paper/r4/figs/dtsa_*` + `figs/qual.tex`.
* 2026-10-18 — primary arm declared before TEST scoring (§4; PLAN.md amendment).
* 2026-10-18 — independent review of the draft (Opus 5.5 reviewer) and a 6-agent verification workflow of its claims;
  verdicts recorded in LOG.md.
* 2026-10-18 — `scripts/r4_run_designer.py`: `e:<flag>` engine-ablation arms (E3); existing arms unchanged.
* 2026-10-18 — **node names** (user/mentor request): `src/n2s/net_annotations.py` names every internal wired net
  (text cell, role `annot`, `n2s_annot=net`; never connectivity); draw.io writer and SVG renderer style them blue
  italic; `junctions.write_presentation` (the production display copy written by `run_arrangement`) adds them after
  the existing ≥3-pin junction labels and checks them; on 36 real drawings 304/305 internal nets named (rails excluded), all still
  verified and fully visible, DF inputs unchanged.
* 2026-10-18 — `reverify` fixes: (a) `stored_device` now restores `n2s_kind_source` — before, every ALIGN deck with
  heuristic MOS kinds (models `n`/`p`) gave a false `VisibleTextMismatch` (30 of 36 tested files, including the
  frozen R3b deliverables, which the certificate had correctly verified); (b) node-name check
  (`NetAnnotationMismatch`, `NetAnnotationDetached`, new error codes in `verdict.py`) using the device-name-pinned
  net correspondence; (c) `binding._view_from_schematic` no longer reports typed text cells as `UntypedText`.
* 2026-10-18 — final evaluation finished; results in `results/round4_final/` (summary, robustness, tables); paper
  `paper/r4` rewritten around the results (title "Designer-Aware Search"; ALIGN-Ref annotator disclosure; chance |tau_x|
  0.19; ceiling 0.82 with the port map, one circuit; LLM reach, validator and diagnosis numbers corrected; Reviewer and
  LLM nulls reported; residual risk 504/504 name-bound).
* 2026-10-18 — `scripts/r4_robustness.py` (12 alternative DF definitions + targeted/position split),
  `scripts/r4_score_existing.py` ceiling port map (`CEILING_PORTS`), `scripts/r4_llm_intent.py --temperature --sample`
  (defaults reproduce the frozen cache keys), `scripts/r4_annotation_overlays.py` (human audit overlays),
  `scripts/r4_make_tables.py` primary-arm label.
* 2026-10-18 — post-freeze runs queued: E3 (done), intent-sampling variance, rule-intent attribution.
* 2026-10-18 - final paper audit (3 Opus 5.5 auditors) applied: headline framed as planned secondary comparison,
  unadjusted p, cost-shared vs position terms, H4 single-sample caveat, method text aligned with code; name-bound
  extra-instance guard (504/504 re-checked); launchers in scripts/server/; README/PROJECT_STATUS/CLAUDE.md wording.
* 2026-10-18 - human audit of ALIGN-Ref applied (4 corrections; scripts/r4_apply_audit.py; re-frozen), all scores
  recomputed (scripts/server/r4_rescore.sh), paper and status docs updated (rule intent vs R3b +0.064, p = 0.047).
* 2026-10-19 - server data backed up locally before shutdown: `E:\DAC_ANCHOR\local_archive\round4_server_runs_2026-10-19.tar.gz`
  (128 MB, sha256 76adba71b99ca616476fe0e3b3560b283c06c5622c3d54983ce07487183a8669; runs/, logs/, cache/, results_r4/,
  render folders, launcher copies; no key files). Everything else needed is in git. To resume on a new server:
  clone the repo, `scripts/server/setup_seeta.sh` + `restore_eda_seeta.sh`, unpack the archive into the work root
  (`/root/autodl-tmp/n2s`), recreate `~/.n2s_env` (API key, chmod 600) by hand.
* 2026-10-19 - slides of the five TEST circuits (netlist left, generated schematic right, detail slide for the
  36-device circuit, summary table): `scripts/r4_make_slides.py` -> `E:\DAC_ANCHOR\slides\Netlist2Schematic_R4_TEST_examples.pptx`
  (local slides folder; 3000 px renders in `results/round4_final/deliverables_rules_s0/png3000/`; rebuild with
  `python scripts/r4_make_slides.py --img-dir results/round4_final/deliverables_rules_s0/png3000 --out DECK.pptx`).
* 2026-10-19 - **full research talk** (37 slides, user request: every component, flow, idea, contributions, data,
  drawings, metric, baselines, ablations, examples; speaker notes for every slide, English then Chinese, written to be
  read aloud): `scripts/r4_make_talk.py` -> `E:\DAC_ANCHOR\slides\Netlist2Schematic_R4_full_talk.pptx`. Rebuild:
  `python scripts/r4_make_talk.py --out TALK.pptx` (defaults: `--jobs results/round4_final/designer_jobs.csv`, a copy of
  the server's `runs/r4_final/designer/analysis/jobs.csv` now kept in git; `--img-dir .../png3000`). Every number is read
  from `results/round4_final/` (summary, tables_data, e3/var/rulesabl summaries, robustness_rows, lvs, MANIFEST,
  baselines) and the paper figures `paper/r4/figs/dtsa_*`; nothing typed by hand except quoted round-3 facts (slide 4)
  and the 304/305 node-name count (LOG.md). An independent Opus 5.5 review (facts vs files and paper, notes, layout)
  found 2 high and 12 medium issues, all fixed: E3 "direction mirror"/"flat" bars removed (those flags are inactive in
  the designer search, LOG.md), the +0.064 result labelled the planned secondary comparison with the primary arm vs R3b
  (+0.030, p = 0.46) beside it, "with rule intent" added wherever 0.55 -> 0.61 is stated, LLM arm labels state the
  knowledge text, DC-DC notes (LLM arms 0.42), DTSA slide shows the rule-intent drawing (0.44) next to the LLM one,
  names-removed caveats (one sample; +0.116 cost-shared vs +0.002 position), validator gap stated, readable detail crop
  of the 36-device drawing; Chinese terms unified (面向设计师的搜索, 从图中重新提取网表, 按网名对应的比对). The TEST deck footnote
  was corrected the same way (name-bound = connectivity; the certificate checks parameter expressions). Rendering for
  checks: PowerPoint COM export (no window); `validate.py` of the pptx skill passes on both decks.
* 2026-10-19 - **talk condensed to 25 slides** (user: "控制在25页以内"). `scripts/r4_make_talk.py` now builds 25 slides
  into the same file; the 37-slide build is kept as `E:\DAC_ANCHOR\slides\Netlist2Schematic_R4_full_talk_37slides.pptx`
  (and is reproducible from commit a0ce161). Merges: problem + round-3 starting point; dataset + ALIGN-Ref annotation;
  components 1, 2, 6 (the engine kept from round 3) on one slide; components 4-5 (skills/knowledge/experience +
  compiler); component 9 (node names) + the independent check and its R3b findings (was the correctness slide); setup
  folded into the results slide; method-component ablation table + engine ablation chart on one slide; conclusion +
  limitations + next steps. TEST part: the drawing-reading slide (current-mirror OTA, with its facts), one netlist-in/
  schematic-out example (cascode current-mirror OTA), the 36-device telescopic OTA as whole drawing + readable crop +
  facts, and the five-circuit table; all five with netlists stay in the separate TEST-examples deck. Slide order:
  1 title, 2 outline, 3 problem/start, 4 idea+contributions, 5 data, 6 DF metric, 7 baselines, 8 diagnosis, 9 flow,
  10 engine (C1/2/6), 11 intent (C3), 12 skills+compiler (C4/5), 13 designer cost (C7), 14 Reviewer (C8), 15 node names
  + independent check (C9), 16 setup+results, 17 gain attribution + robustness, 18 DTSA qualitative, 19 what the LLM
  adds, 20 ablations, 21 reading a drawing, 22 cascode example, 23 telescopic detail, 24 TEST table, 25 conclusion.
  **Superseded the same day:** the user prefers the 37-slide talk; `scripts/r4_make_talk.py` is back to the 37-slide
  version (commit 6a5d083) and `Netlist2Schematic_R4_full_talk.pptx` is the 37-slide deck again. Use that one.
* 2026-10-19 - **gate bars drawn straight (mentor request, user screenshot of telescopic_ota_with_bias):** port `d1` sat
  on the straight run between the facing gates of m15 and m12, so the router detoured m15's gate wire around it. Cause:
  `realize.add_port` anchors an input port at the leftmost pin that exits left and `_place_port` tries the pin's own
  row first. Fix: `Repr.port_bar` (default False = rounds 2/3 and the frozen run unchanged) makes a wired port's
  terminal and text avoid `_bar_corridors` (the free straight runs between facing pins of its net on one row); if no
  position off the bar exists the old position is kept (`sch.meta['port_on_bar']`) so the port pin is never lost.
  On in `scripts/r4_run_designer.py` (flag `noportbar` = frozen) and `scripts/r4_run_review.py` (`--legacy-ports`).
  Detector `scripts/r4_check_gate_bars.py` (reads saved .drawio only): 6 of 12 deliverables and 14-20 of 36 selected
  drawings per arm of r4_final had a port on a gate bar. Tests: `tests/round4/test_port_bar.py` (5). Experiments are
  re-run with the fix by `scripts/server/r4_portbar.sh` into `runs/r4_portbar` (configs `r4_portbar_*_config.json`;
  phase 0 first checks that `rules+noportbar` reproduces two frozen jobs byte for byte). R3b pools and the Reviewer
  (needs new LLM calls) are not re-run.
  **Done the same day:** phase 0 REPRO_OK (both jobs identical in all 24 candidate hashes and the selection); all
  phases finished without errors; follow-up `scripts/server/r4_portbar_after.sh` (tables, node-name check) and
  `scripts/server/r4_portbar_deliverables.sh` (12/12 deliverables verified, re-verified, name-bound; DTSA panels).
  Detector refined (skips pairs with another device between them: no straight bar possible, e.g. current-mirror OTA
  vbiasnd between m11 and m10). Results swapped into `results/round4_final/` (see §5), paper numbers/tables updated
  (+ setup disclosure, method clause; still 6 pages + references, built on n2s-seeta2 with apt TeX Live), talk and TEST
  deck regenerated with every example value read from files (talk router card and setup table mention the rule).
* 2026-10-19 - **extra simple ALIGN-public examples for the mentor** (user: about 15 simple ALIGN circuits, netlist
  left, drawing right, added to the TEST-examples deck). 17 decks copied from ALIGN-public examples (same commit as
  ALIGN-Ref; provenance `results/round4_extra/inputs_manifest.json`) into `results/round4_extra/inputs/`; run on
  `n2s-seeta2` by `scripts/server/r4_extra_examples.sh` (designer-aware search, rule intent, seed 0, same budget; no
  LLM call - the recommended configuration needs none), then `scripts/r4_export_deliverables.py --inputs ...` (display
  copy with node names, `reverify`, xschem + Netgen + name-bound) and the gate-bar detector (0 ports on gate bars).
  Outputs in `results/round4_extra/deliverables_rules_s0/` (+ `png3000/` renders). 14 of 17 pass every check;
  powertrain_thermo (16 devices) is certified and re-verified, Netgen finds devices and nets equal, but the xschem export
  renames the bracketed pins `on_d[7]` -> `on_d_7_`, so the name-bound comparison cannot pair pins (PIN_MISMATCH; shown
  with a note); fixed_height (empty logic cells) and VCO_type2_65 (32 devices): selected drawing not certified, no
  deliverable (the exporter now records this in MANIFEST.json instead of aborting). Netgen cannot pair the hierarchical
  single_to_differential_converter and adder (MISMATCH; name-bound OK); guard-ring telescopic OTA: MATCH_PROPERTY_ERRORS
  (expressions). TEST deck: `scripts/r4_make_slides.py` `extra_section` adds a divider, 15 example slides sorted by
  device count (1 to 16 devices) and a summary table: 26 slides in all. Same rebuild command as above.
