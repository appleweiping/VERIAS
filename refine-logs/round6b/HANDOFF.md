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
  - `workbench.py`: the tools (brief, rules, draw_plan, apply_ops, show, status, finalize, expert edit_tcl), the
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
