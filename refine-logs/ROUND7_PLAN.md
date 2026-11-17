# Round 7 plan: from the round-2 product to the full goal, using analog-canvas and virtuoso-bridge-lite

Date: 2026-11-17. Base: round-2 final state (main `28e6c614`). Dev branch: `claude/netlist2schematic-refactor-ibuvmv`.
Round 6 stays on `archive/round6-refactor`; we port pieces from it on purpose, not wholesale.
User direction (2026-11-17): do not chase the 2026-11-18 deadline; complete the full goal.

The reading notes behind this plan (six readers plus a critic) are summarised in `refine-logs/round7/REFERENCE_STUDY.md`.

## 1. Goal and what counts as done

The goal is a SPICE netlist → an editable, verified analog schematic in xschem that reproduces how the designer drew it.

1. **Connected right.** The drawing preserves:
   - every device, connection, model, parameter and the hierarchy;
   - checked after every change: save → reopen → re-netlist → verify, twice.
2. **Reads like the designer's drawing.** This is the primary metric. It is fidelity to the official drawing, on held-out circuits, reported by dataset, type and complexity.
3. **Compact and legible.**
   - Targets are calibrated on official dev drawings, not hand-picked.
   - Structural defects are gates.
   - Visual observations are reported but are never the objective.

## 2. What we take from the two reference repos

**analog-canvas (AGPL-3.0)**: ideas, rules, numbers and data only; no code.

| Take | Use in n2s |
|---|---|
| Gallery: exact-geometry redraws of 5 datasets' official figures ("number for number"), each with the dataset netlist, the original figure and a verdict | The benchmark's ground truth for "reproduce the official drawing" (~5,000 comparisons). Data licenses: AnalogGenie MIT, CircuitThink Apache-2.0, AMS-Net GPL-3.0, AnalogRetriever MIT, Image2Net Apache-2.0 |
| "Done = connected + compact + reads like the source" | Our three-part definition above |
| Pitch table; compactness triple: utilisation U, nearest neighbour NN, strip ratio | Recalibrate on our dev official drawings; use as metrics and as soft placement terms |
| Reviewer micro-checks: jog, near-row/column miss, misaligned or close dots, wire loop, same-net overlap, wire through symbol, terminal on a foreign route, label clearance/run-on | Checker rules, each with its object ids, for the look → fix step |
| Severity / category / gateEligible | Only structural, gate-eligible errors block |
| `route-net`: trunk + T-taps, never moves a device; distant-net rule (> ~4 pitches across empty sheet → label pair); same-side entries → one port + joining wire | Router and label policy; also a rule-based label baseline |
| Transaction model: revisions, atomic batches, receipts, refusals listing every bad action | MCP tool layer for xschem |
| Batch harness (`claude -p` + MCP): reference self-grade (`ungradable`), second independent redraw (agreeing mismatch ⇒ dataset suspect), Wilson CIs, scripted agent, resume | Our run harness. Unlike AC, errors and timeouts stay in the denominator |
| Verdict taxonomy (match / notation / error / unclear / figure-only); blind review flags and boxes; pairwise vote with "both bad" | Benchmark curation and the human study |
| RNL 0.4 (the RNL language and runtime are MIT) | Optional open export of our drawings |

**virtuoso-bridge-lite (MIT)**: code may be adapted, with attribution in THIRD_PARTY.md and in each file header.

| Take | Use in n2s |
|---|---|
| Axis-equality exact-geometry solver plus geometry audit (`exact_geometry.py`), with an overlap/order audit we add ourselves | Transfer official drawings into our xschem symbol set, keeping every horizontal and vertical relation exact. Gives exemplar templates and an oracle-placement upper-bound arm |
| Partition-bijection verify (split/merged nets with terminals) plus parameter comparison | Error reports that name the failing terminals, for the fix loop |
| Stage → check → verify → re-check (identical) → install with backup | Every version follows this sequence |
| Hard/soft rules with RELAXED/CONFLICT diagnostics | CP-SAT soft literals report which rules were relaxed; assumption cores name hard conflicts |
| MCP conventions: evidence-labelled results, constant tool list, annotations, no silent replay, capped output | Our MCP server |
| Label-everything grid planner (from the Virtuoso-Bridge paper) | External baseline |
| Random-node regexes, netlist checker | "Never label" prior and dataset hygiene |

## 3. Our contributions (paper)

- **C1. Conventions learned from official drawings.**
  - A data-driven layout prior learned from exact dev drawings. It covers:
    - pairwise relative placement and alignment;
    - orientation and mirroring;
    - the label-vs-wire decision per net;
    - port side and supply/ground placement.
  - The prior enters CP-SAT as soft terms.
  - Template transfer: when a dev drawing matches a (sub)topology, the exact solver maps its geometry onto the target.
- **C2. The LLM as the engineer in xschem.** Claude, through our MCP tools:
  - decides the function grouping and floor plan, and which nets become labels (the ANCHOR finding);
  - reviews the render together with the checker's boxed findings, and fixes them with editor operations.
  - Every operation passes the netlist-authority gate with localized blame.
- **C3. Dual-semantics verification after every change.**
  - Declared connectivity, plus xschem's position-based re-netlist, plus a name-bound comparison of devices, models, parameters and hierarchy, plus Netgen LVS.
  - Staged twice before acceptance.
- **C4. Benchmark and metric.**
  - A multi-dataset, exact-geometry benchmark of netlist → official drawing: the 5 Gallery datasets plus LTspice human drawings plus ALIGN.
  - Topology-deduplicated, family-disjoint dev/val/test splits.
  - Dataset-suspect audit.
  - DF-X fidelity suite, validated against human judgment when raters are available.

## 4. Work plan (phases and gates)

### P1 Data
1. Harvest the Gallery: comparisons list, entry project with its netlist, the dataset's own netlist, and the original figure.
   - Stored gzipped outside git under `data/external/` (gitignored).
   - A manifest with sha256 values is committed.
2. Parse the analog-canvas project format into our drawing IR: devices (kind, ref, position, rotation, mirror, pins), wires (polylines and net), junctions, net labels, ports and rails.
3. Pairing and QA.
   - Keep verdict `match`, and `notation` where it can be normalized.
   - Device correspondence by role-labelled graph isomorphism; symmetric devices are scored under the best automorphism.
   - Self-grade gate: references that fail are `ungradable`, with the reason recorded.
4. Add the existing sets.
   - Circuits-LTSpice human `.asc` drawings: exact geometry, human-drawn.
   - ALIGN and the round-6 figure pairs: approximate geometry.
   - AnalogGenie round-2 sets, kept for continuity.
5. Split.
   - Topology hash and family across all sets, so the same circuit can never land in both dev and test.
   - dev / val / test, stratified by dataset × type × complexity.
   - The test manifest is hash-locked and never read before the freeze.

### P2 Metrics
1. DF-X, comparing against the official drawing:
   - order agreement (Kendall τ on x and y);
   - row/column ARI;
   - orientation agreement, invariant to automorphisms;
   - Procrustes position error and PCK;
   - mirror-pair recall;
   - port side;
   - label-decision F1;
   - wire-level ratios: crossings, bends and label count versus the official drawing.
2. Compactness triple and micro-defects, with human distributions taken from the dev official drawings.
3. Validation.
   - Official vs perturbed drawings; random and content-free baselines.
   - Reference-noise estimate: our round-6 annotations vs Gallery redraws of the same figure.
   - Correlation with human preference once raters exist.

### P3 Platform
1. Model layer, ported from round 6. Default provider: the Claude Code subscription (`claude -p`). API providers are configurable; keys are referenced only by environment-variable name.
2. Drawing IR, with writers and readers:
   - writers: xschem `.sch`, draw.io (round 2) and RNL (optional);
   - readers: `.sch`, analog-canvas project, LTspice `.asc`;
   - SVG/PNG render.
3. Verification v2 (§3, C3):
   - name-bound comparison;
   - partition-bijection blame;
   - Netgen LVS;
   - anonymous isomorphism with the "auto" body rule, plus deviceTypeF1 / connectionF1;
   - stage twice.
4. Exact-geometry solver (adapted from VB) with our overlap and order audit.
5. One tool registry for the CLI, the MCP server and the API tool-calling agent.
6. Batch harness: headless Claude, scripted agent, resume, process-group timeouts, token/turn ledger.

### P4 Method (dev only; gates after each step)
1. Port the round-2 engine (CP-SAT placement + router) to the IR and xschem.
2. Learned prior (C1), plus reified soft rules with RELAXED diagnostics.
3. Router upgrades: trunk + taps, distant-net label rule, foreign-terminal audit with dogleg repair.
4. LLM plan and label decisions, then the look → fix loop on findings (at most 2 review rounds, as AC does). Fixed-step and agentic drivers share one registry.
5. Template transfer.
6. Ablate each component; keep only what helps on dev.

### P5 Baselines (external only in the paper)
1. Weave (official CLI). Re-running it needs permission; round-2 outputs are reused where the set matches.
2. ELK.
3. EEschematic (re-implemented).
4. LLM-direct: Claude writes xschem directly.
5. VB label-everything planner (adapted MIT code).
6. analog-canvas import shelf (re-implemented rule).
7. analog-canvas agent through its own MCP: **needs the user's permission to run AGPL code locally**.

### P6 Final
1. Freeze code at a tag; one run on test.
2. Tables by dataset / type / complexity, with paired statistics (Wilcoxon–Holm, bootstrap CIs).
3. Human-study package: pairwise vote with "both bad", plus edit effort to acceptance. It needs at least 5 raters.

### P7 Deliverables
1. DAC paper.
2. PPT: for each case, the netlist, our drawing before and after, and the official drawing; organised by dataset and type; complex circuits enlarged.
3. Editable `.sch` gallery, code and results.
4. README.
5. Commit and push.

## 5. Rules
- **No tuning on test.** Exemplar retrieval and prompts never see test families. A code version is stamped on every run.
- **Exactness.** A non-exact drawing is never delivered; it is reported as a failure, and failures stay in every denominator.
- **No silent caps.** Any sampling or subset is logged with its reason.
- **Compute.** Claude subscription only (no API credits). Deterministic arms run on the full test; LLM arms run on the full test if quota allows, otherwise on a pre-registered stratified subset.

## 6. Items added by the complete reference coverage (2026-11-17)

Source: `refine-logs/round7/REFERENCE_COVERAGE.md`. That file inventories every subsystem of both repositories:
analog-canvas 79, virtuoso-bridge-lite 63, plus 13 found by the completeness audit. The 28 new items below are
merged into the phases in priority order. "AC" = analog-canvas (ideas only); "VB" = virtuoso-bridge-lite (MIT code).

### Phase P1 / P2: data, metrics, hygiene
- **Licences and attribution (now).**
  - THIRD_PARTY.md rows for virtuoso-bridge-lite (MIT, c07f3e4, copyright line, adapted files) and for analog-canvas (AGPL; ideas only).
  - The Gallery usage policy and each dataset's licence.
- **Topology similarity.**
  - Re-implement AC's name- and layout-insensitive closeness (WL multiset Dice + bounded correspondence) from its published rule.
  - Quarantine test items with similarity ≥ 0.9 to any dev item.
  - Also used for exemplar retrieval and for device correspondence.
- **Benchmark metadata.** AC's Gallery taxonomy (187 tags) as a second opinion on circuit-type labels; AC's review-issue kinds for QA.
- **Netlist-only robustness tier** (no official drawing): large hierarchical SKY130-style decks, re-authored rather than copied.
- **Parameter-text display prior.** Learn per class and dataset whether official drawings show W/L or values.
- **AC example drawings as metric sanity anchors.** Read at evaluation time, never copied.

### Phase P3: platform
- **Parser conformance and a preservation contract.** Spectre/CDL dialects (VB netlist.md): `subckt` without a dot, `parameters`, buses.
- **Verifier hardening.** A geometry-free electrical hash, asserted unchanged after every presentation-only operation and before the xschem re-netlist.
- **Canonical symbol registry.** One JSON per symbol: pins with name, role, offset and outward direction; variants.
  - Generates the xschem `.sym`, the IR pin offsets and the VB process-map entry together.
- **MOS bulk policy.**
  - Hide B on the default rail; show it when routed, tied to S or on another net.
  - Explicit in the IR and verified.
- **IR additions.** Multiple occurrences per logical port; display-only power-rail tails (VB); explicit no-connects.
- **Regression census.** The reader, writer, verify and metrics run over all harvested drawings, base vs head; any new failure or changed netlist fails the gate.
  - This is the "do not break other types" check.
- **`n2s doctor`** (read-only environment check, after VB).
- **MCP ergonomics (AC).**
  - Compact receipts (every error, one example per warning code).
  - A name resolver with case suggestions and ground aliases.
  - `review_delivery`.
  - Tool descriptions ≤ 900 characters.

### Phase P4: method
- **Functional symbols** for sub-circuit calls: inverter, NAND/NOR, transmission gate, op-amp, comparator, fully differential amp, clocked switch.
  - Bound by the usual port names.
- **Evidence-ordered structure brief (AC circuit-reading + VB netlist skill).**
  - Facts, hypotheses and drawing choices are kept apart.
  - Every recognised structure carries its evidence and confidence.
- **Hierarchy drawing rules** plus a checker for generated cell symbols (pin sides and order from the child drawing).
- **Look-fix loop records.** Plan-adherence readback after each operation (VB `verify_readback` codes) feeds the decision ledger.
- **RouteGraph-style `wire_net(graph)` tool (AC).** Claude states one net's wiring (endpoints, taps, bends, label anchors); the tool validates it and draws it.
- **`transform_group` editor op.** Rigid rotation or mirror of a selection with its wires.
- **Label placement defaults.** AC label geometry and VB's MOS-aware stub directions, recalibrated on dev.

### Phase P5: baselines
- External candidates found in the references: net-painting-converter (SPICE→schematic; check its licence and get permission) and Cadence `spiceIn` + `conn2Sch` (VB; needs a Virtuoso lab).

### Virtuoso (the goal's pending item; we have no Virtuoso)
- **Offline handoff.**
  - A writer from the IR to VB's `virtuoso-bridge-exact-schematic-v1` manifest.
  - A process-map template generated from our canonical symbols.
  - An adapted, MIT-attributed offline preflight (axis solve, geometry audit, pin-offset audit).
- **Lab kit.** Runbook `docs/VIRTUOSO_HANDOFF.md` and `lab_import.py`:
  - VB `import_manifest` with verify, validate_masters and no overwrite;
  - capture;
  - netlist export, then our verify.

  This runs the moment a Virtuoso environment is available.
- **Lab harvest** of designer-drawn Virtuoso schematics as private ground truth (needs lab time).

### Phase P6 / P7: deliverables
- **Per-case HTML pages, hash-stamped.** Netlist, our drawing before and after, official drawing, Virtuoso capture when it exists.
- **PPT.** SVG panels, with the `.sch` and netlist text attached to each slide.
- **Claims hygiene (AC CODING_STANDARDS).** "Exact" means netlist equivalence (name-bound + LVS), never "electrically verified" without a simulation.
