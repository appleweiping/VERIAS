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
- **Done:**
  - **Engine readability** (dev, plan arm, vs round 6, same checker):
    - warnings 7.4 -> 2.2;
    - text collisions 5.0 -> 0.09;
    - area per device -19%;
    - port-edge misses -> 0;
    - all-label fallbacks 2 -> 1;
    - DF and exactness unchanged.
  - **Capability:** horizontal switches.
  - **One framework:** workbench, ops, feedback, CLI, MCP, agents, generated skill.
  - **Fair direct baseline.**
  - **Provenance:** code_version stamped on every record; plan_loop drawn first per pair (shared first plan).
  - **Arms:** plan_bo4 control; plan_loop_planonly ablation (the round-6 loop).
- **Running:** live mini-run M1 (plan_loop, 4 dev pairs, `runs/r6b_dev/m1`).
- **Next:**
  1. Inspect M1: how the model uses ops; fix by cause.
  2. M2 = all arms on dev, live (rules, rules_x2, rules_fix, review, plan_loop, plan_loop_planonly, noimg,
     norules, nobrief, plan_bo4, direct, direct_loop, elk; plan / last / housesel / rules_redraw derived by
     `scripts/r6_reselect.py`).
  3. Then evaluate, gate, dev visual audit and fixes.
  4. Freeze; one test run of all arms under one code version.
  5. Then the PPT and the paper.
- **Open:**
  - The cdb_lfa SC filter top cell: net vbiasp1 cannot reach its pin on the OTA cell symbol, so the cell falls back
    to all labels.
  - Black-box pin sides (RF).
  - Comparators gain little DF.
  - Annotations come from the same model family (human-audited subset needed for the paper).
