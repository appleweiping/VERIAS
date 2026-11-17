# Round 7 studio: interfaces (the engineer's workbench)

Purpose: Claude operates the xschem editor like an analog engineer. It understands the netlist, plans, draws, looks
at the real drawing, finds what is wrong, fixes it with editor scripts or layout-interface operations, and verifies.
Following the mentor's "Analog Schematic Synthesis with Claude", the house rules and professional experience are
always supplied. Two access modes share one framework:

- **Claude Code** on the subscription, through MCP or the CLI;
- **any model API**, through the n2s.model tool-calling providers.

Model access (`n2s.model`) is separate from:
- circuit analysis (`brief`);
- editor operations (`ops`);
- check/modify (`session` gate + `drawcheck`);
- result recording (`session` versions + `ledger`).

## Fixed pieces (already in the repository)

| Piece | Module | What it does |
|---|---|---|
| Session | `src/n2s/studio/session.py` | See below |
| Engine | `src/n2s/engine7.py realize_plan(c, plan, time_limit, seed, st) -> Realized` | Realises a plan |
| Drawing IR | `src/n2s/drawing.py` | Editor-neutral drawing |
| xschem I/O | `src/n2s/io/xschem.py` | `write_xschem`, `read_xschem`, `resave`, `run_tcl`, `netlist_xschem`, `xschem_circuit` |
| Render | `src/n2s/io/render.py` | `render_sch` |
| Verification | `src/n2s/verify.py` | `compare_named` / `iso` |
| Drawing checker | `src/n2s/drawcheck.py` | Findings with codes, objects and boxes |
| Fidelity | `src/n2s/fidelity.py` | Evaluation only: never visible to a generator |
| Learned prior | `src/n2s/prior.py LayoutPrior` | `.relations(c, st, tau)` and `.predict_pairs(c, st)`; trained model in `models/r7/layout_prior.pkl` |
| Model layer | `src/n2s/model/` | `get_client(profile)`, `ClaudeCodeClient` (claude -p, optional MCP), API clients, `ScriptedClient`, `CachedClient`, `LedgerClient` |

The `Session` API:
- `Session(deck_text, out_dir, name)`;
- `.from_plan(plan, tag, parent, seed)`;
- `.from_drawing(dr, tag, parent, ops)`;
- `.from_sch(path, tag, parent, ops)`;
- `.stage(...)`;
- `.versions[i]`, a `Version` with `plan`, `sch`, `sha`, `png`, `checks`, `metrics`, `deliverable`, `rung`;
- `.drawing(i)`, `.deliverable()`, `.finalize(i)`.

## The engine plan (the single currency of every decision source)

```
{"relations":  [[a, op, b] | [a, op, b, w]],   # op: left_of right_of above below same_row same_col
 "rows": {dev: r}, "cols": {dev: c},           # soft slot targets
 "blocks": [{"name": str, "devices": [..]}], "block_order": [name, ...],
 "label_nets": [net, ...],                     # nets drawn as labels (not one wire tree)
 "orient": {dev: {"gate": "L"|"R", "flip_v": bool}},   # NEW (ops builder adds it to place/realize)
 "port_side": {net: "L"|"R"|"T"|"B"}}          # NEW (ops builder adds it to realize)
```

## Modules to build

### `ops.py` (+ engine support), builder A
- **Operation registry.** `OPS: dict[name -> OpSpec(name, kind: "plan"|"edit", schema, help)]`.
  `apply_ops(session, base: int, ops: list[dict]) -> (Version, list[OpResult])`.
  `OpResult = {op, status: applied|refused|failed, reason, blame}`.
- **Plan ops.** Each copies the base version's plan, edits it and calls `session.from_plan`:
  - `relate(a, op, b)`, `place(dev, row, col)`;
  - `group(name, devices)`, `order_groups([...])`;
  - `mirror_pair(a, b)` (same row, symmetric about an axis, opposite gate sides), `stack(upper, lower)` (same column, adjacent rows);
  - `orient(dev, gate, flip_v)`;
  - `label_net(net)`, `wire_net(net)`;
  - `port_side(net, side)`.
- **Edit ops** (xschem editor scripting on the base version's saved .sch). Each is compiled to Tcl, run headless by xschem on a copy, saved, then staged with `session.from_sch`:
  - `move(dev, dx, dy)`, which stretches the attached wires;
  - `flip(dev)`;
  - `swap(a, b)`;
  - `align(devs, axis)`;
  - `nudge_wire(net, at, dx, dy)`;
  - `move_label(net, dx, dy)`;
  - `tcl(script)`, raw and expert-only.

  An edit that changes connectivity is caught by the gate. The OpResult then carries the gate's blame:
  split/merged nets with terminals.
- **Plan adherence readback.** Following virtuoso-bridge `verify_readback`:
  `adherence(plan, drawing) -> list[{decision, honoured: bool, detail}]`, one entry per plan decision.
  This feeds the decision ledger.
- **Engine support.** `plan["orient"]` and `plan["port_side"]` honoured in `place.py` / `realize.py`. Plan ops that
  the engine cannot honour must be reported, never silently dropped.

### `brief.py` + `knowledge/`, builder B
- **`brief(session) -> str` and `brief_data(session) -> dict`.** The netlist analysis is evidence-ordered:
  - facts: ports and directions, rails, devices with models and parameters, hierarchy;
  - recognised structures, each with its evidence and a confidence (high when names and topology agree, low when only one of them is present). Structures: differential pairs, mirrors with reference and outputs, cascodes, tails, loads, bias branches, CMFB, switches and clocks;
  - the main signal path from the inputs to the outputs, and feedback paths;
  - weak inferences, stated as hypotheses.

  Same order as the virtuoso-bridge netlist skill and the analog-canvas circuit-reading guide.
- **`house_rules() -> str`.** The professional drawing conventions, in our own words:
  - function grouping; device orientation; mirror and differential structures; bias branches; main signal and feedback paths; labels vs wires; ports; supplies; compactness; text clearance.
  - Each rule carries its numeric target where one exists, CALIBRATED on the dev official drawings. Computed statistics go to `knowledge/learned_conventions.json`, produced by `scripts/r7/learn_conventions.py` over the dev split of `data/r7_bench/manifest.json` (references in `data/external/r7_bench/<id>/reference.json`). Examples: PMOS-above-NMOS rate, gate-facing rates, mirrored-pair rate, label rate by net class, port side by class, pitch ratios, compactness distribution.
  - Sources: analog-canvas `docs/agent/circuit-style-knowledge.md` (ideas only, no text copied); round-6 `knowledge/house_rules.md` (`git show origin/archive/round6-refactor:src/n2s/engineer/knowledge/house_rules.md`).
- **`propose(session, prior) -> dict`.** The learned prior's plan, as plan relations with confidences, plus a short rationale per decision, so the LLM edits a proposal rather than writing from scratch.
- **`exemplars(session, k)`.** The k dev official drawings closest in topology, as compact slot grids (device → row, col, orientation) plus their label nets. Similarity: a re-implementation of analog-canvas's WL multiset Dice (rounds 0/1/2 weighted 0.2/0.3/0.5), in `src/n2s/topo_sim.py`. It never returns val/test pairs.

### `tools.py` + `mcp_server.py` + `cli.py` + `drivers.py` + `ledger.py` + `prompts.py`, builder C
- **`Workbench(session, budget)`.** One tool registry. `call(name, args) -> ToolOutput(text, images, version, is_error, data)`. Every call is logged to `tools.jsonl`. Tools:
  - `brief`, `house_rules`, `propose`, `exemplars`;
  - `draw_plan(plan)`, `apply_ops(base, ops)`, `edit_tcl(base, script)` (expert);
  - `show(version)`: the PNG rendered from the saved file, with the drawcheck findings listed with ids and boxes;
  - `status`;
  - `finalize(version)`.

  The tool list is constant. Every result says what it is evidence of: a picture is not a check. Errors only when an operation failed; a non-deliverable version is a normal result.
- **`mcp_server.py`.** MCP stdio server over the Workbench for one job (`--deck`, `--out`). It follows the virtuoso-bridge conventions:
  - sorted constant tool list with annotations;
  - text ≤ 12k characters;
  - image size caps;
  - stdout reserved for JSON-RPC;
  - no silent replay.

  Usable from `claude -p --mcp-config ... --allowedTools mcp__n2s__*`.
- **`cli.py`.** `python -m n2s.studio <tool> ...` over the same registry.
- **`prompts.py`.** The engineer system prompt (role, workflow, the house rules from `brief.house_rules()`, the tool contract). `SKILL.md` is generated from the same text; a test checks they are identical.
- **`drivers.py`.** All drivers use the same tools:
  - `run_fixed(session, client, arm, budget)`: the framework calls the model at fixed steps (plan edits, then up to 2 look→fix rounds). Arms:
    - `rules`, `prior`, `prior_bon(k)` (no model);
    - `llm_plan` (prior + LLM edits), `llm_loop` (+ look/fix rounds);
    - `random_edits` (control: same number of edits as `llm_plan`, random);
    - `oracle` (plan read from the reference, evaluation only).
  - `run_agent_api(session, client, budget)`: native tool calling.
  - `run_agent_claude_code(deck, out, budget)`: `claude -p` with the MCP server.
- **Selection.** Over deliverable versions, by a selection score that uses no reference. Default: drawcheck penalties + compactness close to the dev human distribution + prior log-likelihood. Record the score of every version.
- **`ledger.py`.** `record_decisions(version) -> list[dict]` (from the plan and ops, with source rules|prior|llm). `evaluate_ledger(decisions, delivered_drawing, reference) -> table` with the bits honoured × correct (evaluation-time only).
- **Tests.**
  - A scripted model drives `run_fixed` and `run_agent_api` to identical versions (parity).
  - MCP initialize, list and call.
  - The prompt and SKILL.md are equal.
  - No test calls a real model.

## Rules for builders
- Exclusive file ownership; do not edit other files. Report needed shared changes instead.
- No real model calls; use ScriptedClient.
- Never read test-split references. Use dev only, and val only for checks.
