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
- **Done (merged on the branch):** engine readability s1-s9, one framework, fair direct baseline, provenance, arms
  plan_bo4 / plan_loop_planonly / judge / exemplars (M2, M3, M4 on dev: the floor plan +.14 DF over the rule search;
  four plans + house selection +.03-.04 over the loop; loop, picture, brief, ops, structure selection, judge and
  exemplars: no measurable effect on dev).
- **Dev visual audit of M2** (results/r6b/audit/m2): better 12 / mixed 7 / same 2 / worse 1; acceptable 2/22.
- **In progress (worktrees, not yet merged):**
  - `.claude/worktrees/dev` (r6b-dev): picture tiles for large drawings (all drivers), arm plan_bo2_loop2, code
    version from src/probe tree hashes.
  - `.claude/worktrees/fix2` (r6b-fix2; `fix` = r6b-fix fast-forwarded to it for stage runs): fixes of the defect
    diagnosis workflow (scratchpad diag_*.json): ports (outer-contour rule, labelled port nets, auto ports, interface
    column), text (TEXT_GAP 6, mirrored boxes, cell names by pin rows, pin names, legend trim), checker v3 (R2 contour,
    device-text clearance, R6 islands / needless labels), label pieces, rollback-neutral variant ranking, rule search
    selecting under round6_text_geometry() with the round-6b switches off (then redrawn by the current engine).
  - `.claude/worktrees/bulk` (r6b-bulk) and `.claude/worktrees/route` (r6b-route): two implementation agents
    (bulk/rail clutter; routing quality), branched from r6b-fix2 831069c.
  - Dev stage s12 (`runs/r6b_dev/s12_fix`, engine-only replay, arms plan,rules) on r6b-fix 831069c; baseline
    `runs/r6b_dev/s10_base` (r6b-dev code). Compare with scripts/r6b_metrics.py + r6b_gate.py using fix2's checker.
- **Next:**
  1. Merge bulk + route branches into fix2, space fixes (diagnosis pending), stage + gate vs s10_base.
  2. Merge dev + fix2 into the branch; live M5 on dev: plan_loop (with tiles), plan_bo2_loop2, plan_bo4, noimg; then
     the dev visual audit again.
  3. Decide the method configuration from dev evidence; freeze; one test run of all arms; then PPT and paper.
- **Open:**
  - The loop's feedback adds no measurable DF; transcripts show the model accepting or arguing defects away
    (KEEP_STRUCTURE) and an unreadable downscaled picture (now tiled). If M5 still shows no effect, the method of
    record is the sampled plans with house selection and the loop is reported as such.
  - Black-box pin sides (RF); comparators gain little DF; annotations from the same model family.
